import sys
import os
import sqlite3
import logging
import re
from hashlib import sha256
from hmac import compare_digest
from secrets import token_hex
from datetime import date, datetime, timedelta, timezone
from threading import Event, Thread
from uuid import uuid4
from typing import Annotated, Literal
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pydantic import BaseModel, Field

from scoring import placeholder

from .agents.supervisor import run_workflow
from .report import render_report
from .schemas import RunRequest, RunResult
from . import formulation_engine
from .runtime import RetrievalRuntime, RetrievalUnavailable, Settings
from .search_schemas import SearchRequest, SearchResult
from .run_store import RunStore, SubmissionConflict, LeaseLost
from .preflight import check_inputs

app = FastAPI(title="AlgaMask API", version="0.2.0")
app.state.retrieval_runtime = RetrievalRuntime(Settings.from_env())
app.add_middleware(CORSMiddleware, allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?", allow_methods=["GET", "POST"], allow_headers=["Content-Type", "Idempotency-Key"])
app.state.beta_code = os.getenv("ALGAMASK_BETA_CODE", "")
app.state.public_screening = os.getenv("ALGAMASK_PUBLIC_SCREENING") == "1"
database_url = os.getenv("ALGAMASK_DATABASE_URL")
if os.getenv("RENDER") and (not database_url or (not app.state.public_screening and len(app.state.beta_code) < 32)):
    raise RuntimeError("Hosted screening requires PostgreSQL and either public screening or a strong beta code")
if database_url:
    from .postgres_store import PostgresRunStore
    app.state.run_store = PostgresRunStore(database_url)
else:
    app.state.run_store = RunStore(Path(os.environ.get("ALGAMASK_RUN_DB", ROOT / "var/runs.sqlite3")))


def beta_session(code: str) -> str:
    return sha256(f"algamask-beta-session-v1:{code}".encode()).hexdigest()


@app.middleware("http")
async def screening_access(request: Request, call_next):
    if request.app.state.public_screening:
        cookie_name = "__Host-algamask-browser"
        token = request.cookies.get(cookie_name, "")
        new_browser = not re.fullmatch(r"[0-9a-f]{64}", token)
        if new_browser:
            token = token_hex(32)
        request.state.browser_owner = sha256(token.encode()).hexdigest()
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        if new_browser and request.url.path.startswith("/runs"):
            response.set_cookie(cookie_name, token, secure=True, httponly=True,
                                samesite="strict", path="/", max_age=90 * 24 * 60 * 60)
        return response
    code = request.app.state.beta_code
    if code and request.url.path not in {"/health", "/beta/session"}:
        session = request.cookies.get("__Host-algamask-beta", "")
        if not compare_digest(sha256(session.encode()).digest(), sha256(beta_session(code).encode()).digest()):
            return JSONResponse({"detail": "Enter the beta invite code."}, status_code=401,
                                headers={"Cache-Control": "no-store"})
    response = await call_next(request)
    if code:
        response.headers["Cache-Control"] = "no-store"
    return response


class BetaLogin(BaseModel):
    code: str = Field(min_length=1, max_length=256)


@app.post("/beta/session")
def beta_login(payload: BetaLogin, request: Request):
    if request.app.state.public_screening:
        raise HTTPException(404, "No invite code required.")
    code = request.app.state.beta_code
    if not code or not compare_digest(beta_session(code), beta_session(payload.code)):
        raise HTTPException(401, "Invalid beta invite code.")
    response = JSONResponse({"status": "ready"})
    response.set_cookie("__Host-algamask-beta", beta_session(code), secure=True,
                        httponly=True, samesite="strict", path="/")
    return response


def storage(operation, *args):
    try:
        return operation(*args)
    except (sqlite3.Error, OSError, ValueError) as exc:
        logging.getLogger(__name__).exception("Run storage operation failed")
        raise HTTPException(503, detail={"code": "storage_unavailable", "message": "Run storage is unavailable; no durable success was confirmed."}) from exc


@app.get("/health")
def health(request: Request):
    runtime = request.app.state.retrieval_runtime
    return {"status": "ok", "mode": runtime.settings.mode, "version": "0.2.0", "retrieval": runtime.status}


def configured_search(request: Request):
    try:
        return request.app.state.retrieval_runtime.get_search()
    except RetrievalUnavailable as exc:
        raise HTTPException(503, detail={"code": "retrieval_unavailable", "message": str(exc)}) from exc


@app.get("/rag/ready")
def rag_ready(request: Request):
    search = configured_search(request)
    return {"status": "ready", **{key: search.manifest[key] for key in
                                  ("dataset_version", "dataset_hash", "index_version", "development_only")}}


@app.post("/rag/search", response_model=SearchResult)
def rag_search(query: SearchRequest, request: Request):
    search = configured_search(request)
    try:
        return search.search(query)
    except (ValueError, RuntimeError, OSError) as exc:
        raise HTTPException(503, detail={"code": "retrieval_failed", "message": "Evidence search failed; no mock fallback was used."}) from exc


class Day1Request(BaseModel):
    inclusion_pct: float = Field(default=5, gt=0, le=15)
    exclusions: list[str] = Field(default_factory=list)
    flavour: str = "cocoa-spice"


@app.post("/day1/preview")
def day1_preview(request: Day1Request):
    """Read the local sprint CSVs and return two hard-coded cards."""
    return placeholder(request.inclusion_pct, request.exclusions, request.flavour)


def execution_context(request):
    context = request.app.state.retrieval_runtime.settings.model_dump(mode="json")
    context["search_version"] = formulation_engine.ACTIVE_SEARCH_VERSION
    owner = getattr(request.state, "browser_owner", None)
    if owner is not None:
        context["browser_owner"] = owner
    return context


def job_runtime(context, request):
    """Retries use the saved dataset, index and generation settings as well as policy."""
    current = request.app.state.retrieval_runtime
    settings = Settings.model_validate(context) if context else current.settings
    return current if settings == current.settings else RetrievalRuntime(settings)


def existing_job_response(job, request):
    if job['state'] == 'completed':
        return get_run(job['job_id'], request)
    if job['state'] in ('queued', 'running'):
        return JSONResponse(status_code=202, content={'job': job}, headers={'Retry-After': '3'})
    return JSONResponse(status_code=503, content={'detail': {'code': job['error_code'],
        'message': 'Execution did not complete. Inspect this attempt in history and retry explicitly.', 'job': job}})


def execute(job, token, request, runtime=None):
    if token is None:
        return existing_job_response(job, request)
    store = request.app.state.run_store
    runtime = runtime or job_runtime(job['context'], request)
    job_id = job['job_id']
    stopped = Event()

    def renew():
        while not stopped.wait(5):
            try:
                store.heartbeat(job_id, token)
            except Exception:
                logging.getLogger(__name__).exception('Execution heartbeat failed')
                return

    worker = None
    try:
        storage(store.start, job_id, token)
        worker = Thread(target=renew, daemon=True)
        worker.start()
        payload = RunRequest.model_validate(job['request'])
        search = None if runtime.settings.mode == 'mock' else runtime.get_search()
        result = run_workflow(payload, search, runtime.generation_provider() if search else None,
                              formulation_engine.bound_search_version(job["context"]))
        result = result.model_copy(update={'run_id': job_id, 'created_at': job['created_at']})
        storage(store.finish, job_id, token, result)
        return result
    except LeaseLost:
        return existing_job_response(storage(store.job, job_id), request)
    except Exception as exc:
        logging.getLogger(__name__).exception('Execution failed')
        code = exc.detail.get('code', 'run_failed') if isinstance(exc, HTTPException) and isinstance(exc.detail, dict) else 'run_failed'
        try:
            storage(store.finish, job_id, token, None, code)
        except LeaseLost:
            pass
        return existing_job_response(storage(store.job, job_id), request)
    finally:
        stopped.set()
        if worker is not None:
            worker.join(timeout=6)


@app.post('/runs/preflight')
def preflight(payload: RunRequest, request: Request):
    return preflight_with_runtime(payload, request.app.state.retrieval_runtime)


def preflight_with_runtime(payload, runtime, version=None):
    if runtime.settings.mode != 'development':
        return {'can_run': False, 'messages': ['Select the development backend to check real ingredient data.'],
                'margins': {}, 'notes': [], 'candidate_count': 0}
    try:
        search = runtime.get_search()
    except RetrievalUnavailable as exc:
        raise HTTPException(503, detail={'code': 'retrieval_unavailable', 'message': str(exc)}) from exc
    result = check_inputs(payload, search.snapshot, version=version)
    result['dataset_hash'] = search.manifest['dataset_hash']
    if result['can_run']:
        from .agents.retrieve import run as retrieve
        try:
            _, searches = retrieve(payload, search)
        except (ValueError, RuntimeError, OSError) as exc:
            raise HTTPException(503, detail={'code': 'retrieval_failed'}) from exc
        if not all(item['result']['hits'] for item in searches):
            result['can_run'] = False
            result['messages'].append('Required evidence context is missing for this configuration. Change the configuration or add the missing evidence.')
    return result


def require_feasible(payload, request, runtime=None, version=None):
    runtime = runtime or request.app.state.retrieval_runtime
    # Legacy mock API remains available for fixture tests; the UI preflight blocks it.
    if runtime.settings.mode == 'mock':
        if payload.experiment == 'spirulina-proof-v1':
            raise HTTPException(422, detail={'code': 'configuration_blocked', 'message': 'Fixed experiments require development retrieval.'})
        if payload.protein_source != 'auto':
            raise HTTPException(422, detail={'code': 'configuration_blocked', 'message': 'Protein source selection requires development retrieval.'})
        return
    result = preflight_with_runtime(payload, runtime, version)
    if not result['can_run']:
        raise HTTPException(422, detail={'code': 'configuration_blocked', 'preflight': result})


@app.post("/runs", response_model=RunResult)
def create_run(payload: RunRequest, request: Request,
               idempotency_key: Annotated[str | None, Header(pattern=r'^[A-Za-z0-9_-]{16,128}$')] = None):
    key = idempotency_key or str(uuid4())
    context = execution_context(request)
    if "browser_owner" in context:
        key = sha256(f"{context['browser_owner']}:{key}".encode()).hexdigest()
    try:
        job, token = storage(request.app.state.run_store.reserve, key, payload, context,
                             lambda: require_feasible(payload, request))
    except SubmissionConflict as exc:
        raise HTTPException(409, detail={'code': 'submission_conflict', 'message': str(exc)}) from exc
    return execute(job, token, request)


@app.get('/jobs/{job_id}')
def get_job(job_id: str, request: Request):
    job = storage(request.app.state.run_store.job, job_id)
    owner = getattr(request.state, "browser_owner", None)
    if job is None or (owner is not None and job['context'].get('browser_owner') != owner):
        raise HTTPException(404, 'Execution not found.')
    return job


class RetryRequest(BaseModel):
    expected_attempt: int = Field(ge=1)


@app.post('/jobs/{job_id}/retry', response_model=RunResult)
def retry_job(job_id: str, payload: RetryRequest, request: Request):
    saved = get_job(job_id, request)
    context = saved['context']
    runtime = job_runtime(context, request)
    version = formulation_engine.bound_search_version(context)
    job, token = storage(request.app.state.run_store.retry, job_id, payload.expected_attempt, context,
                         lambda original: require_feasible(original, request, runtime, version))
    if job is None:
        raise HTTPException(404, 'Execution not found.')
    return execute(job, token, request, runtime=runtime)


@app.get('/storage/ready')
def storage_ready(request: Request):
    return storage(request.app.state.run_store.ready)


@app.get("/runs")
def history(request: Request, limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
            status: Literal['queued','running','failed','interrupted','report_ready','insufficient_data','generation_failed'] | None = None,
            algae: Literal['spirulina','chlorella','blend'] | None = None, since: date | None = None, until: date | None = None):
    if since and until and since > until:
        raise HTTPException(422, 'Start date must be before end date.')
    if until == date.max:
        raise HTTPException(422, 'End date is outside supported range.')
    lower = datetime.combine(since, datetime.min.time(), timezone.utc).isoformat() if since else None
    upper = datetime.combine(until + timedelta(days=1), datetime.min.time(), timezone.utc).isoformat() if until else None
    owner = getattr(request.state, "browser_owner", None)
    return {"runs": storage(request.app.state.run_store.history, limit, offset, status, algae, lower, upper, owner), "limit": limit, "offset": offset}


@app.get("/runs/{run_id}", response_model=RunResult)
def get_run(run_id: str, request: Request):
    if request.app.state.public_screening:
        get_job(run_id, request)
    result = storage(request.app.state.run_store.get, run_id)
    if result is None:
        raise HTTPException(404, "Run not found.")
    from .report_interpretation import interpret
    return result.model_copy(update={'interpretation': interpret(result)})


@app.get("/runs/{run_id}/report", response_class=HTMLResponse)
def report(run_id: str, request: Request):
    return render_report(get_run(run_id, request))
