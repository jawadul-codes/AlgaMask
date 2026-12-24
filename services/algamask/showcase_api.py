"""Server-gated publication. No run payloads, credentials or draft data in public responses."""
import base64
import hashlib
import json
import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import formulation_engine as engine
from .showcase_health import integrations, verified_at

router = APIRouter(prefix="/docs", include_in_schema=False)
DIR = Path(__file__).with_name("showcase")
DHAKA = timezone(timedelta(hours=6))
HEADERS = {"Cache-Control": "private, no-store", "Referrer-Policy": "no-referrer",
           "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY"}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Section(Strict):
    id: str = Field(pattern=r"^[a-z][a-z0-9-]{0,48}$")
    title: str = Field(min_length=1, max_length=100)
    group: str = Field(min_length=1, max_length=40)
    body: str = Field(max_length=12000)
    nodes: list[str] = Field(default_factory=list, max_length=12)


class Member(Strict):
    name: str = Field(min_length=1, max_length=100)
    role: str = Field(min_length=1, max_length=120)
    email: str = Field(pattern=r"^[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}$", max_length=254)
    contribution: str = Field(default="", max_length=500)
    photo: str = Field(default="", max_length=180000)

    @model_validator(mode="after")
    def image(self):
        if self.photo:
            prefix = "data:image/jpeg;base64,"
            if not self.photo.startswith(prefix):
                raise ValueError("Use a JPEG portrait")
            image = base64.b64decode(self.photo[len(prefix):], validate=True)
            # Canvas exports baseline JPEGs. Bound the decoded frame before serving it.
            frame = image.find(b"\xff\xc0")
            if (not image.startswith(b"\xff\xd8\xff") or not image.endswith(b"\xff\xd9")
                    or frame < 0 or image[frame+5:frame+9] != b"\x01@\x01@"):
                raise ValueError("Use a 320 pixel square JPEG portrait")
        return self


class Page(Strict):
    headline: str = Field(min_length=1, max_length=140)
    intro: str = Field(max_length=500)
    team: str = Field(max_length=80)
    people: list[Member] = Field(max_length=24)
    sections: list[Section] = Field(max_length=60)

    @model_validator(mode="after")
    def validate_sections(self):
        ids = {s.id for s in self.sections}
        reserved = {"app", "menu", "actions", "message", "progress", "contents", "sync",
                    "empty", "matches", "interval"}
        if ids & reserved or len(ids) != len(self.sections) or not REQUIRED <= ids:
            raise ValueError("Keep all core sections with unique IDs")
        for section in self.sections:
            if section.id in ("architecture", "flow") and len(section.nodes) < 2:
                raise ValueError("A diagram needs two or more steps")
            if any(not label.strip() or len(label) > 32 for label in section.nodes):
                raise ValueError("Use diagram labels of 1–32 characters")
        return self


DEFAULT = dict(headline="Better algae bars start with a better trial.",
               intro="Screen spirulina and chlorella recipes, check nutrition targets and trace flavour choices back to food science.",
               team="Team Triarchy", people=[], sections=json.loads((DIR / "sections.json").read_text("utf-8")))
# Keep the original core contract so pre-upgrade drafts remain publishable.
_seeds = json.loads((DIR / "legacy.json").read_text("utf-8"))
LEGACY = _seeds["original"]
REQUIRED = set(LEGACY)


def refreshed(page):
    defaults = {item["id"]: item for item in DEFAULT["sections"]}
    merged = []
    for section in page["sections"]:
        key = section["id"]
        seed = defaults.pop(key, None)
        digest = hashlib.sha256(json.dumps(section, sort_keys=True).encode()).hexdigest()
        untouched = digest in (LEGACY.get(key), _seeds["2e6ed26"].get(key))
        merged.append(seed if seed and untouched else section)
    return Page.model_validate({**page, "sections": merged + list(defaults.values())})


class Access(Strict):
    mode: Literal["off", "on", "scheduled"] = "on"
    start: datetime = datetime(2027, 6, 10, tzinfo=DHAKA)
    end: datetime = datetime(2027, 6, 15, tzinfo=DHAKA)

    @model_validator(mode="after")
    def window(self):
        if not self.start.tzinfo or not self.end.tzinfo or self.start >= self.end:
            raise ValueError("Choose a valid time window")
        return self

    def visible(self, now):
        return self.mode == "on" or self.mode == "scheduled" and self.start <= now < self.end


class Update(Strict):
    revision: int
    action: Literal["draft", "publish", "access", "refresh", "rollback"]
    version: int | None = Field(default=None, ge=1)
    page: Page | None = None
    access: Access | None = None


def database(request):
    path = request.app.state.run_store.path.with_suffix(".showcase.sqlite3")
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS publication(id INTEGER PRIMARY KEY, revision INTEGER, version INTEGER, access TEXT, draft TEXT, published TEXT)")
    db.execute("""CREATE TABLE IF NOT EXISTS editions(
        version INTEGER PRIMARY KEY, page TEXT NOT NULL, created TEXT, role TEXT, restored_from INTEGER)""")
    if not db.execute("SELECT 1 FROM publication").fetchone():
        initial = Page.model_validate(DEFAULT).model_dump_json()
        db.execute("INSERT OR IGNORE INTO publication VALUES (1,0,1,?,?,?)",
                   (Access().model_dump_json(), initial, initial))
        db.commit()
    return db


def state(db, admin=False):
    fields = "revision,version,access,draft" if admin else "revision,version,access"
    revision, version, raw, *draft = db.execute(f"SELECT {fields} FROM publication WHERE id=1").fetchone()
    access = Access.model_validate_json(raw)
    now = datetime.now(timezone.utc)
    data = dict(revision=revision, version=version, visible=access.visible(now), now=now.isoformat())
    if admin:
        data["history"] = [dict(version=v, created=t, role=r, restored_from=source)
                           for v, t, r, source in db.execute(
                               "SELECT version,created,role,restored_from FROM editions ORDER BY version DESC")]
        data.update(page=json.loads(draft[0]), access=access.model_dump(mode="json"))
    elif data["visible"] and access.mode == "scheduled":
        data["expires"] = access.end.isoformat()
    return data


def authorize(request):
    value = request.headers.get("authorization", "")
    for role in ("ADMIN", "SUPER_ADMIN"):
        key = os.getenv(f"ALGAMASK_DOCS_{role}_TOKEN", "")
        if len(key) >= 32 and secrets.compare_digest(value.encode(), ("Bearer " + key).encode()):
            return role
    raise HTTPException(401, "A configured admin key is required", headers=HEADERS)


def shell(admin):
    nonce = secrets.token_hex(16)
    html = (DIR / "index.html").read_text("utf-8").replace("{{mode}}", "admin" if admin else "public")
    html = html.replace("{{css}}", (DIR / "style.css").read_text("utf-8"))
    html = html.replace("{{js}}", (DIR / "app.js").read_text("utf-8")).replace("{{nonce}}", nonce)
    policy = f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    return HTMLResponse(html, headers={**HEADERS, "Content-Security-Policy": policy})


@router.get("")
def public(request: Request):
    with closing(database(request)) as db:
        if not state(db)["visible"]:
            return HTMLResponse("<title>AlgaMask</title><main style='font:18px system-ui;margin:15%;color:#12473c'>AlgaMask<h1>Not Available</h1>This publication is closed.</main>", 403, headers=HEADERS)
    return shell(False)


@router.get("/admin")
def login():
    return shell(True)


@router.get("/admin/state")
def editor(request: Request):
    role = authorize(request)
    with closing(database(request)) as db:
        return JSONResponse({**state(db, True), "role": role, "live": live(request.app)}, headers=HEADERS)


@router.post("/admin/state")
async def edit(request: Request):
    role = authorize(request)
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 6_000_000:
            raise HTTPException(413, "Draft exceeds 6 MB", headers=HEADERS)
    try:
        update = Update.model_validate_json(raw)
    except ValueError as exc:
        error = exc.errors()[0]
        raise HTTPException(422, ".".join(map(str, error["loc"])) + " " + error["msg"], headers=HEADERS) from exc
    with closing(database(request)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        current = state(db)
        if current["revision"] != update.revision:
            raise HTTPException(409, "Another editor saved changes. Reload before editing.", headers=HEADERS)
        if update.action == "access" and update.access:
            db.execute("UPDATE publication SET access=?,revision=revision+1", (update.access.model_dump_json(),))
        elif update.action == "refresh":
            try:
                page = refreshed(state(db, True)["page"])
            except ValueError as exc:
                raise HTTPException(422, "Check draft limits before refreshing defaults", headers=HEADERS) from exc
            db.execute("UPDATE publication SET draft=?,revision=revision+1", (page.model_dump_json(),))
        elif update.action in ("draft", "publish") and update.page:
            page = update.page.model_dump_json()
            db.execute("UPDATE publication SET draft=?,revision=revision+1", (page,))
        elif update.action == "rollback":
            row = db.execute("SELECT page FROM editions WHERE version=?", (update.version,)).fetchone()
            if not row or update.version == current["version"]:
                raise HTTPException(422, "Choose a previous edition", headers=HEADERS)
            page = row[0]
            db.execute("UPDATE publication SET revision=revision+1")
        else:
            raise HTTPException(422, "Missing page or access settings", headers=HEADERS)
        if update.action in ("publish", "rollback"):
            db.execute("INSERT OR IGNORE INTO editions(version,page) SELECT version,published FROM publication")
            db.execute("UPDATE publication SET published=?,version=version+1", (page,))
            db.execute("INSERT INTO editions SELECT version,published,?,?,? FROM publication",
                       (current["now"], role, update.version if update.action == "rollback" else None))
        return JSONResponse({**state(db, True), "role": role}, headers=HEADERS)


def live(app):
    runtime = getattr(app.state, "retrieval_runtime", None)
    settings = getattr(runtime, "settings", None)
    try:
        manifest = json.loads((settings.index_path / "manifest.json").read_text("utf-8"))
    except (OSError, ValueError, AttributeError):
        manifest = {}
    if not isinstance(manifest, dict):
        manifest = {}
    stats = None
    path = getattr(getattr(app.state, "run_store", None), "path", None)
    if path and path.exists():
        path = path.resolve()
        try:
            with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=.3)) as db:
                counts = dict(db.execute("SELECT state,count(*) FROM jobs GROUP BY state"))
                last = db.execute("SELECT max(updated_at) FROM jobs").fetchone()[0]
                runs = db.execute("SELECT count(*) FROM runs").fetchone()[0]
                stats = dict(jobs=counts, latest=last, runs=runs)
        except sqlite3.Error:
            pass
    routes = []
    spec = app.openapi()
    definitions = spec.get("components", {}).get("schemas", {})
    for url, methods in spec["paths"].items():
        for method, op in methods.items():
            schema = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
            response = op["responses"].get("200", {}).get("content", {})
            output = response.get("application/json", {}).get("schema", {})
            body = schema.get("$ref", "").split("/")[-1]
            definition = definitions.get(body, schema)
            fields = []
            for name, prop in definition.get("properties", {}).items():
                variants = prop.get("anyOf", [prop])
                types = [v.get("type") or v.get("$ref", "").split("/")[-1] or "value"
                         for v in variants]
                fields.append(dict(name=name, kind=" | ".join(types),
                                   required=name in definition.get("required", [])))
            routes.append(dict(path=url, method=method.upper(), summary=op["summary"],
                               inputs=[p["name"] for p in op.get("parameters", [])],
                               responses=list(op["responses"]),
                               body=body, fields=fields,
                               result=output.get("$ref", "").split("/")[-1] or ", ".join(response)))
    gateway = any(getattr(getattr(r, "endpoint", None), "__name__", "") == "integrated_run"
                  for r in app.routes)
    return dict(stats=stats, routes=routes, mode=getattr(settings, "mode", "Unknown"),
                retrieval=getattr(runtime, "status", "Unknown"),
                retrievalPolicy=getattr(settings, "retrieval_policy", "Unknown"),
                verifiedPreviously=bool(getattr(runtime, "verified_model_digest", None)),
                gateway=gateway, integrations=integrations(runtime, gateway),
                workflowVerified=verified_at("N8N"), gatewayVerified=verified_at("GATEWAY"),
                analytics="Summary route registered" if any(
                    item["method"] == "GET" and item["path"] == "/analytics/summary" for item in routes
                ) else "Summary route unavailable",
                provider=getattr(settings, "generation_provider", "Unknown"), api=app.version,
                policy=engine.ACTIVE_SEARCH_VERSION, grid=sum(1 for _ in engine.grid_points(engine.ACTIVE_SEARCH_VERSION)),
                notes=manifest.get("count"), dataset=manifest.get("dataset_version"), index=manifest.get("index_version"))


@router.get("/access")
def visibility(request: Request):
    with closing(database(request)) as db:
        data = state(db)
    if not data["visible"]:
        raise HTTPException(403, "Not Available", headers=HEADERS)
    return JSONResponse(data, headers=HEADERS)


@router.get("/data")
def snapshot(request: Request, version: int = 0):
    with closing(database(request)) as db, db:
        db.execute("BEGIN")
        data = state(db)
        if not data["visible"]:
            raise HTTPException(403, "Not Available", headers=HEADERS)
        if version != data["version"]:
            data["page"] = json.loads(db.execute("SELECT published FROM publication").fetchone()[0])
    observations = live(request.app)
    # A check may have crossed the schedule boundary or a concurrent access change.
    with closing(database(request)) as db:
        current = state(db)
    if not current["visible"]:
        raise HTTPException(403, "Not Available", headers=HEADERS)
    if current["revision"] != data["revision"]:
        raise HTTPException(409, "Publication changed. Refresh to retry.", headers=HEADERS)
    return JSONResponse({**data, "live": observations}, headers=HEADERS)

