"""Temporary AlgaMask Codespaces preview. Run from the repo root with .venv/bin/python."""
import getpass
import os
import re
import secrets
import sqlite3
import sys
import tomllib
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "var" / "codespaces-demo"
WEB = ROOT / "apps/flutter/build/web"
DB = DATA / "runs.sqlite3"
GUIDE = DB.with_suffix(".showcase.sqlite3")
os.environ.update(ALGAMASK_MODE="development", ALGAMASK_GENERATION_PROVIDER="extractive",
                  ALGAMASK_RUN_DB=str(DB), HF_HUB_OFFLINE="1", OMP_NUM_THREADS="1")
for key in ("ALGAMASK_DOCS_ADMIN_TOKEN", "ALGAMASK_DOCS_SUPER_ADMIN_TOKEN",
            "ALGAMASK_DATASET_PATH", "ALGAMASK_INDEX_PATH"):
    os.environ.pop(key, None)
sys.path[:0] = [str(ROOT), str(ROOT / "services")]
extras = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["optional-dependencies"]
os.environ["ALGAMASK_EMBEDDING_BACKEND"] = "onnx" if "rag-onnx" in extras else "torch"

def backup():
    import tempfile
    target = DATA / datetime.now(timezone.utc).strftime("backup-%Y%m%d-%H%M%S.zip")
    if not any(p.exists() for p in (DB, GUIDE)):
        raise SystemExit("No demo databases found.")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED) as z:
        for path in (DB, GUIDE):
            if path.exists():
                from contextlib import closing
                dest = Path(tmp) / path.name
                with closing(sqlite3.connect(path)) as src, closing(sqlite3.connect(dest)) as copy:
                    src.backup(copy)
                    if copy.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                        raise RuntimeError("Failed database integrity check")
                z.write(dest, path.name)
                print("Backed up", path.name)
    print("Download privately:", target)

def protect(app, password):
    from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
    from fastapi.staticfiles import StaticFiles
    from starlette.exceptions import HTTPException
    token = secrets.token_urlsafe(32)
    cookie = "__Host-amdemo"
    allowed = re.compile(r"/(?:docs(?:/data)?|runs(?:/[A-Za-z0-9_-]+(?:/report)?)?|jobs/[A-Za-z0-9_-]+(?:/retry)?|rag/search)")
    page = """<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
    <title>AlgaMask preview</title><main style="font:18px system-ui;max-width:28rem;margin:12vh auto;padding:1rem;color:#144d39">
    <h1>AlgaMask</h1><h2>Judge preview</h2><p>This demo shares one experiment history. Use sample inputs only.</p>
    <form method="post" action="/_login"><label>Preview password <input required type="password" name="key" maxlength="128"></label>
    <button>Enter</button></form></main>"""
    files = StaticFiles(directory=str(WEB), html=True)
    @app.middleware("http")
    async def guard(request, call_next):
        path = request.url.path
        method = request.method
        if path == "/_login" and method == "POST":
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 1024:
                    return PlainTextResponse("Too large", 413)
            key = parse_qs(body.decode(errors="replace")).get("key", [""])[0]
            if not secrets.compare_digest(key.encode(), password.encode()):
                return HTMLResponse(page + "<p>Incorrect password.</p>", 401)
            response = RedirectResponse("/", 303)
            response.set_cookie(cookie, token, secure=True, httponly=True, samesite="lax", max_age=14400)
        elif not secrets.compare_digest(request.cookies.get(cookie, "").encode(), token.encode()):
            response = HTMLResponse(page, 401) if path == "/" else RedirectResponse("/", 303)
        elif path == "/_logout":
            response = RedirectResponse("/", 303)
            response.delete_cookie(cookie, secure=True, httponly=True)
        elif method == "POST" and request.headers.get("sec-fetch-site") == "cross-site":
            response = PlainTextResponse("Forbidden", 403)
        elif allowed.fullmatch(path):
            response = await call_next(request)
        elif path.startswith(("/docs", "/api", "/openapi", "/redoc", "/health", "/storage", "/rag", "/day1")):
            response = PlainTextResponse("Not found", 404)
        elif method in ("GET", "HEAD"):
            try:
                response = await files.get_response(files.get_path(request.scope), request.scope)
            except HTTPException as exc:
                response = PlainTextResponse("Unavailable", exc.status_code)
        else:
            response = PlainTextResponse("Not found", 404)
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Frame-Options"] = "DENY"
        return response

def main():
    if not (ROOT / "services/algamask/api.py").is_file():
        raise SystemExit("Run from the AlgaMask repository root.")
    os.umask(0o077)
    DATA.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode == "backup":
        return backup()
    if mode not in ("editor", "demo", "check"):
        raise SystemExit("Choose check, editor, demo or backup.")
    if mode == "editor":
        os.environ["ALGAMASK_DOCS_ADMIN_TOKEN"] = secrets.token_urlsafe(36)
        print("Private editor token for this process only:", os.environ["ALGAMASK_DOCS_ADMIN_TOKEN"])
    from algamask.api import app
    import uvicorn
    if mode == "editor":
        return uvicorn.run(app, host="127.0.0.1", port=8000)
    search = app.state.retrieval_runtime.get_search()
    print("Retrieval:", {k: search.manifest[k] for k in ("dataset_version","index_version","development_only")})
    print("Storage:", app.state.run_store.ready())
    if mode == "check":
        return
    if not (WEB / "main.dart.js").exists():
        raise SystemExit("Build the Flutter web client first.")
    if not sys.stdin.isatty():
        raise SystemExit("Start the demo in an interactive terminal.")
    password = getpass.getpass("Paste a random demo password (16 to 128 characters, hidden): ")
    if not 16 <= len(password) <= 128 or password != getpass.getpass("Repeat password: "):
        raise SystemExit("Length or confirmation failed.")
    protect(app, password)
    uvicorn.run(app, host="127.0.0.1", port=8080, access_log=False)

if __name__ == "__main__":
    main()
