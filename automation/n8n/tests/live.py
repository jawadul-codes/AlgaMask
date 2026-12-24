"""Real webhook checks. Requires a dedicated, already provisioned test runtime."""
import concurrent.futures
import json
import os
import statistics
import sqlite3
from contextlib import closing
import tempfile
import threading
import time
import uuid
from pathlib import Path

import httpx
import uvicorn
from fastapi.responses import JSONResponse


def main():
    root = Path(os.environ["TEST_N8N_ROOT"])
    config = dict(line.split("=", 1) for line in (root / ".env").read_text().splitlines()
                  if line and not line.startswith("#"))
    key = config["ALGAMASK_WEBHOOK_SECRET"]
    origin = "http://127.0.0.1:" + str(int(os.environ["N8N_PORT"]))
    base = os.environ["ALGAMASK_API_BASE_URL"]
    port = int(base.removeprefix("http://127.0.0.1:"))
    assert base == f"http://127.0.0.1:{port}"
    os.environ.update(ALGAMASK_MODE="development", ALGAMASK_EMBEDDING_BACKEND="onnx",
                      ALGAMASK_GENERATION_PROVIDER="extractive", HF_HUB_OFFLINE="1",
                      ALGAMASK_RUN_DB=str(Path(tmp) / "test.sqlite3"))
    from algamask.api import app
    fault = ""
    durations = []
    incidents = []

    @app.middleware("http")
    async def inject(request, call_next):
        path = request.url.path
        if fault == "multi" and path.startswith("/jobs/"):
            if "first" not in incidents:
                incidents.append("first")
                return JSONResponse({}, status_code=429, headers={"Retry-After":"4"})
            if "second" not in incidents:
                incidents.append("second")
                return JSONResponse({"job_id":path.split("/")[-1],"state":"running"})
        if fault == "down" and path == "/health":
            return JSONResponse({}, status_code=502)
        if fault in ("throttle", "gateway") and path == "/health" and fault not in incidents:
            incidents.append(fault)
            return JSONResponse({}, status_code=429 if fault == "throttle" else 502,
                                headers={"Retry-After": "1"})
        if fault in ("storage", "malformed", "retrieval"):
            if path == "/storage/ready" and fault == "storage":
                return JSONResponse({}, status_code=503)
            if path == "/health" and fault == "malformed":
                from fastapi.responses import PlainTextResponse
                return PlainTextResponse("{")
            if path == "/health" and fault == "retrieval":
                return JSONResponse({"status": "ok", "mode": "development", "retrieval": "failed"})
        if fault == "report" and path.endswith("/report"):
            return JSONResponse({}, status_code=500)
        start = time.perf_counter()
        result = await call_next(request)
        durations.append((time.perf_counter() - start) * 1000)
        if fault in ("pending", "multi") and path == "/runs" and request.method == "POST":
            obj = json.loads(b"".join([part async for part in result.body_iterator]))
            return JSONResponse({"job": {"state": "running", "job_id": obj["run_id"]}}, status_code=202)
        return result

    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(.1)
    assert server.started
    client = httpx.Client(timeout=180, trust_env=False)
    print("editor", client.get(origin).status_code, flush=True)
    verified = []
    payload = {"request_id": str(uuid.uuid4()), "formulation": {"algae": "spirulina"}}

    def post(label, body=None, auth=key, method="POST", mime="application/json", expected=None):
        headers = {"Content-Type": mime}
        if auth:
            headers["X-AlgaMask-Key"] = auth
        if body is None:
            body = {**payload, "request_id": str(uuid.uuid4())}
        durations.clear()
        r = client.request(method, origin + "/webhook/algamask/screen", headers=headers,
                           content=body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False))
        assert key not in r.text
        try:
            obj = r.json()
        except ValueError:
            obj = {}
        if not isinstance(obj, dict):
            obj = {}
        if expected is not None:
            assert r.status_code == expected, (label, r.status_code)
            if expected == 422:
                assert obj["screening_submitted"] is False and obj["error_code"] == "INVALID_REQUEST"
        meta = obj.get("automation", {})
        if meta.get("execution_id"):
            verified.append(meta["execution_id"])
        elapsed = round(r.elapsed.total_seconds() * 1000, 1)
        print(label, r.status_code, obj.get("automation_status"), obj.get("screening_status"),
              obj.get("error_code"), meta.get("retry_count"), meta.get("polling_count"), elapsed,
              round(sum(durations), 1), "stackTrace" in r.text, flush=True)
        return obj.get("run_id"), elapsed

    if os.environ.get("CHECK_RESTART"):
        with closing(sqlite3.connect((root.resolve()/".local"/"receipts.sqlite3").as_uri()+"?mode=ro", uri=True)) as db:
            assert db.execute("SELECT count(*) FROM events").fetchone()[0] == 50
        fault = "multi"
        run_id, _ = post("restart-multi")
        assert run_id and "second" in incidents
        server.should_exit = True
        thread.join(timeout=10)
        client.close()
        return

    # Check the database as well as HTTP status. A failed response used to hide a write.
    def run_count():
        with app.state.run_store.connection() as db:
            return db.execute("SELECT count(*) FROM runs").fetchone()[0]

    before = run_count()
    for field, value in (("inclusion_pct", True), ("min_protein_g", True), ("serving_g", "4_5")):
        post("reject-" + field, {"request_id": str(uuid.uuid4()), "formulation": {field: value}},
             expected=422)
        assert run_count() == before
    first, _ = post("B01", payload, expected=200)
    alias, _ = post("case-replay", {**payload, "request_id": payload["request_id"].upper()}, expected=200)
    assert first and alias == first and run_count() == before + 1
    assert post("replay", payload)[0] == first
    print("same_run", True)
    post("conflict", {**payload, "formulation": {"algae": "chlorella"}})
    post("B02", auth="")
    post("B03", auth="invalid")
    post("B04", {"formulation": {}})
    post("B05", {**payload, "request_id": "bad"})
    post("B06", {"request_id": payload["request_id"]})
    post("B07", b"{")
    post("B08", method="GET")
    post("B09", {**payload, "extra": True})
    post("B10", {**payload, "url": "http://example.invalid"})
    post("B11", {**payload, "formulation": {"x": "\u20ac"*6000}})
    post("B12", mime="text/plain")
    post("blocked", {"request_id": str(uuid.uuid4()), "formulation": {"min_protein_g": 50}})
    pair = {**payload, "request_id": str(uuid.uuid4())}
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        a, b = pool.map(lambda n: post("duplicate", pair)[0], range(2))
        assert a and a == b
        print("one_result", True)
    for fault in ("pending", "report", "storage", "retrieval", "malformed",
                  "gateway", "throttle", "down", ""):
        post(fault or "recovery")
    warm = [post("warm")[1] for _ in range(6)]
    print("warm median, p95", statistics.median(warm), max(warm))
    def history():
        file = root.resolve() / ".local" / "receipts.sqlite3"
        with closing(sqlite3.connect(file.as_uri() + "?mode=ro", uri=True)) as db:
            raw = [row[0] for row in db.execute("SELECT payload FROM events ORDER BY rowid DESC")]
        assert all(key not in v and "x-algamask-key" not in v.lower() for v in raw)
        return [json.loads(v) for v in raw]
    time.sleep(1)
    saved = history()
    print("history count, missing IDs", len(saved), len(set(verified) - {v["execution_id"] for v in saved}))
    if os.environ.get("CHECK_RETENTION"):
        for _ in range(51):
            post("retention", {})
        time.sleep(1)
        retained = history()
        assert len(retained) == 50 and retained[0]["execution_id"] == verified[-1]
        print("retention", len(retained), True)
    server.should_exit = True
    thread.join(timeout=10)
    client.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        main()
