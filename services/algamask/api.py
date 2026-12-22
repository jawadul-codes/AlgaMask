import sys
import os
import sqlite3
import logging
from datetime import date, datetime, timedelta, timezone
from threading import Event, Thread
from time import perf_counter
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

from .agents.supervisor import WorkflowFailure, final_failure, run_workflow
from .report import render_report
from .schemas import RunRequest, RunResult
from .analytics import AnalyticsSummary, summarize
from . import formulation_engine
from .runtime import RetrievalRuntime, RetrievalUnavailable, Settings
from .search_schemas import SearchRequest, SearchResult
from .run_store import RunStore, SubmissionConflict, LeaseLost
from .preflight import check_inputs
from .showcase_api import router as showcase_router

app = FastAPI(
    title="AlgaMask API",
    version="0.2.0",
    docs_url="/api/docs",
    swagger_ui_oauth2_redirect_url="/api/docs/oauth2-redirect",
)
app.include_router(showcase_router)
app.state.retrieval_runtime = RetrievalRuntime(Settings.from_env())
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip().rstrip("/")
        for origin in os.getenv("ALGAMASK_ALLOWED_ORIGINS", "").split(",")
        if origin.strip()
    ],
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Idempotency-Key"],
)
app.state.run_store = RunStore(Path(os.environ.get("ALGAMASK_RUN_DB", ROOT / "var/runs.sqlite3")))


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


@app.get("/generation/ready")
def generation_ready(request: Request):
    runtime = request.app.state.retrieval_runtime
    if runtime.settings.mode == "mock":
        return {"status": "disabled", "generation_ready": False}
    if runtime.settings.generation_provider == "extractive":
        return {"status": "extractive", "provider": "extractive", "generation_ready": True}
    provider = runtime.generation_provider()
    info = provider.readiness()
    # Discovery cannot prove that a resident runner survived a restart.
    verified = runtime.verified_model_digest
    info["previously_verified"] = verified is not None
    info["inference_verified"] = bool(verified and info.get("generation_ready")
                                      and provider.model_digest == verified)
    return info


@app.get("/rag/ready")
def rag_ready(request: Request):
    search = configured_search(request)
    return {"status": "ready", "hybrid": bool(getattr(search, "lexical", None)),
            "reranker": search.reranker.identity if getattr(search, "reranker", None) else None,
            **{key: search.manifest[key] for key in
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
    return context


def job_runtime(context, request):
    """Retries use the saved dataset, index and generation settings as well as policy."""
    current = request.app.state.retrieval_runtime
    settings = Settings.model_validate({"retrieval_policy": "dense", **context}) if context else current.settings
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
        started, clock = datetime.now(timezone.utc), perf_counter()
        try:
            for event in result.timeline:
                event.run_id = job_id
            result = result.model_copy(update={'run_id': job_id, 'created_at': job['created_at']})
            # Render before committing so serialization errors cannot leave a completed job.
            response = JSONResponse(content=result.model_dump(mode='json', warnings='error'))
            storage(store.finish, job_id, token, result)
            if result.generation and result.generation.provider == "ollama" and result.generation.status == "complete":
                runtime.verified_model_digest = result.generation.model_digest
        except LeaseLost:
            raise
        except Exception as exc:
            raise final_failure(job_id, result.timeline, started, clock) from exc
        return response
    except LeaseLost:
        return existing_job_response(storage(store.job, job_id), request)
    except Exception as exc:
        logging.getLogger(__name__).exception('Execution failed')
        code = exc.detail.get('code', 'run_failed') if isinstance(exc, HTTPException) and isinstance(exc.detail, dict) else 'run_failed'
        events = []
        if isinstance(exc, WorkflowFailure):
            code = exc.code
            events = [dict(event.model_dump(), run_id=job_id) for event in exc.timeline]
        try:
            storage(store.finish, job_id, token, None, code, events)
        except LeaseLost:
            pass
        return existing_job_response(storage(store.job, job_id), request)
    finally:
        stopped.set()
        if worker is not None:
            worker.join(timeout=6)


SubmissionKey = Annotated[str | None, Header(pattern=r'^[A-Za-z0-9_-]{16,128}$')]


@app.post('/runs/preflight')
def preflight(payload: RunRequest, request: Request, idempotency_key: SubmissionKey = None):
    if idempotency_key is not None:
        try:
            storage(request.app.state.run_store.check_submission, idempotency_key, payload)
        except SubmissionConflict as exc:
            raise HTTPException(409, detail={'code': 'submission_conflict', 'message': str(exc)}) from exc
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
        from .agents.retrieve import has_required_evidence, run as retrieve
        try:
            _, searches = retrieve(payload, search)
        except (ValueError, RuntimeError, OSError) as exc:
            raise HTTPException(503, detail={'code': 'retrieval_failed'}) from exc
        if not has_required_evidence(searches):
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


def create_run(payload: RunRequest, request: Request, idempotency_key: SubmissionKey = None):
    try:
        job, token = storage(request.app.state.run_store.reserve, idempotency_key or str(uuid4()), payload, execution_context(request),
                             lambda: require_feasible(payload, request))
    except SubmissionConflict as exc:
        raise HTTPException(409, detail={'code': 'submission_conflict', 'message': str(exc)}) from exc
    return execute(job, token, request)


if os.getenv("ALGAMASK_SCREENING_GATEWAY") == "1":
    from .gateway import integrated_run
    app.post("/runs", response_model=RunResult)(integrated_run)
else:
    app.post("/runs", response_model=RunResult)(create_run)


@app.get('/jobs/{job_id}')
def get_job(job_id: str, request: Request):
    job = storage(request.app.state.run_store.job, job_id)
    if job is None:
        raise HTTPException(404, 'Execution not found.')
    return job


class RetryRequest(BaseModel):
    expected_attempt: int = Field(ge=1)


@app.post('/jobs/{job_id}/retry', response_model=RunResult)
def retry_job(job_id: str, payload: RetryRequest, request: Request):
    saved = storage(request.app.state.run_store.job, job_id)
    if saved is None:
        raise HTTPException(404, 'Execution not found.')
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
    return {"runs": storage(request.app.state.run_store.history, limit, offset, status, algae, lower, upper), "limit": limit, "offset": offset}




@app.get('/analytics/summary', response_model=AnalyticsSummary)
def analytics_summary(request: Request, since: date | None = None, until: date | None = None,
                      algae: Literal['spirulina','chlorella','blend'] | None = None,
                      status: Literal['queued','running','failed','interrupted','report_ready','insufficient_data','generation_failed'] | None = None,
                      grouping: Literal['auto','daily','weekly','monthly'] = 'auto'):
    if since and until and since > until:
        raise HTTPException(422, 'Start date must be before end date.')
    return storage(summarize, request.app.state.run_store, since, until, algae, status, grouping)


@app.get("/runs/{run_id}", response_model=RunResult)
def get_run(run_id: str, request: Request):
    result = storage(request.app.state.run_store.get, run_id)
    if result is None:
        raise HTTPException(404, "Run not found.")
    from .report_interpretation import interpret
    return result.model_copy(update={'interpretation': interpret(result)})


@app.get("/runs/{run_id}/report", response_class=HTMLResponse)
def report(run_id: str, request: Request):
    return render_report(get_run(run_id, request))
