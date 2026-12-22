"""Opt-in live fault and concurrency tests. Only terminate the private server we start."""
import multiprocessing
import os
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient

from algamask.api import app
from algamask.run_store import RunStore
from algamask.runtime import RetrievalRuntime, Settings

pytestmark = pytest.mark.skipif(not os.getenv("ALGAMASK_TEST_OLLAMA_EXE"), reason="needs isolated Ollama server")


def submit_in_worker(settings, path, sent):
    from http.client import HTTPConnection
    from unittest.mock import patch

    app.state.run_store = RunStore(path)
    app.state.retrieval_runtime = RetrievalRuntime(settings)
    request = HTTPConnection.request

    def observe(connection, method, url, *args, **kwargs):
        request(connection, method, url, *args, **kwargs)
        if url == "/api/chat":
            sent.set()

    with patch.object(HTTPConnection, "request", observe):
        TestClient(app).post("/runs", json={}, headers={"Idempotency-Key": "lifecycle-worker-restart"})


def interrupt_worker(settings, client):
    context = multiprocessing.get_context("spawn")
    sent = context.Event()
    worker = context.Process(target=submit_in_worker, args=(settings, app.state.run_store.path, sent))
    worker.start()
    try:
        assert sent.wait(120) and worker.is_alive()
    finally:
        worker.terminate()
        worker.join(15)
    headers = {"Idempotency-Key": "lifecycle-worker-restart"}
    replay = client.post("/runs", json={}, headers=headers)
    assert replay.status_code == 202
    job_id = replay.json()["job"]["job_id"]
    time.sleep(RunStore.lease_seconds + 1)
    replay = client.post("/runs", json={}, headers=headers)
    assert replay.status_code == 503
    job = replay.json()["detail"]["job"]
    assert job["state"] == "interrupted" and job["job_id"] == job_id and job["attempt"] == 1


def test_live_lifecycle(monkeypatch):
    exe = os.environ["ALGAMASK_TEST_OLLAMA_EXE"]
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        host = f"127.0.0.1:{sock.getsockname()[1]}"
    env = dict(os.environ, OLLAMA_HOST=host, OLLAMA_NO_CLOUD="1")
    settings = Settings(mode="development", generation_provider="ollama", ollama_url="http://" + host,
                        embedding_backend=os.getenv("ALGAMASK_EMBEDDING_BACKEND", "torch"))
    runtime = RetrievalRuntime(settings)
    monkeypatch.setattr(app.state, "retrieval_runtime", runtime)
    client = TestClient(app)
    citrus = dict(algae="spirulina", inclusion_pct=7, serving_g=44, flavour="citrus",
                  min_protein_g=8, max_energy_kcal=150)

    def ready():
        return client.get("/generation/ready").json()

    def post(key, payload=citrus):
        response = client.post("/runs", headers={"Idempotency-Key": "lifecycle-test-" + key}, json=payload)
        if response.status_code != 422:
            response.raise_for_status()
        return response

    def start():
        process = subprocess.Popen([exe, "serve"], env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for _ in range(100):
            if process.poll() is not None:
                pytest.fail("Private server exited")
            if ready()["generation_ready"]:
                return process
            time.sleep(.2)
        process.terminate()
        process.wait(timeout=10)
        pytest.fail("Private Ollama not ready")

    def unload():
        subprocess.run([exe, "stop", settings.generation_model], env=env, check=True,
                       timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            if ready()["model_loaded"] is False:
                return
            time.sleep(.2)
        pytest.fail("Model still loaded")

    assert ready()["status"] == "unavailable"
    server = start()
    try:
        assert not ready()["inference_verified"]
        assert ready()["model_loaded"] is False
        first = post("live-citrus").json()
        assert first["status"] == "report_ready" and ready()["inference_verified"]
        assert first["generation"]["inference"][0]["eval_count"] > 0
        digest = first["generation"]["model_digest"]
        assert post("live-citrus").json()["run_id"] == first["run_id"]
        impossible = post("impossible", {"min_protein_g": 50})
        assert impossible.status_code == 422 and impossible.json()["detail"]["code"] == "configuration_blocked"
        missing = RetrievalRuntime(settings.model_copy(update={"generation_model": "llama3.2:1b"}))
        missing._search = runtime.get_search()
        with monkeypatch.context() as local:
            local.setattr(app.state, "retrieval_runtime", missing)
            assert ready()["status"] == "model_missing"
            absent = post("missing").json()
            assert absent["generation"]["failure_code"] == "MODEL_UNAVAILABLE"
            assert absent["generation"]["attempts"] == 1
        unload()
        assert ready()["previously_verified"]
        server.terminate()
        server.wait(timeout=10)
        assert ready()["status"] == "unavailable" and ready()["previously_verified"]
        failed = post("outage").json()
        assert failed["generation"]["failure_code"] == "PROVIDER_CONNECTION_FAILED"
        assert not ready()["inference_verified"]
        server = start()
        assert ready()["generation_ready"] and not ready()["model_loaded"]
        assert client.get("/runs/" + first["run_id"]).json()["generation"] == first["generation"]

        # Force a real socket timeout on chat only, without waiting for the normal 45 s budget.
        provider = runtime.generation_provider()
        original = provider._opener.open
        with monkeypatch.context() as local:
            local.setattr(runtime, "generation_provider", lambda: provider)
            local.setattr(provider._opener, "open", lambda req, timeout:
                          original(req, timeout=timeout if isinstance(req, str) else .001))
            timed = post("short-deadline").json()
            assert timed["generation"]["failure_code"] == "PROVIDER_TIMEOUT"

        with ThreadPoolExecutor(max_workers=3) as pool:
            plant = dict(algae="chlorella", protein_source="plant", flavour="vanilla")
            milk = dict(algae="blend", protein_source="milk", serving_g=50)
            tasks = [pool.submit(post, "plant", plant), pool.submit(post, "plant", plant),
                     pool.submit(post, "milk", milk)]
            assert ready()["model_available"]
            responses = [task.result() for task in tasks]
        ids = [r.json()["job"]["job_id"] if r.status_code == 202 else r.json()["run_id"] for r in responses]
        assert ids[0] == ids[1] != ids[2]
        for key, source in [(ids[0], "plant"), (ids[2], "milk")]:
            saved = client.get("/runs/" + key).json()
            assert saved["request"]["protein_source"] == source and saved["status"] == "report_ready"
            assert saved["generation"]["model_digest"] == digest
            assert len(saved["generation"]["inference"]) == saved["generation"]["attempts"]
        print("Verified concurrent submissions", [r.status_code for r in responses])
        interrupt_worker(settings, client)

        # Interrupt an active request and recreate the backend runtime against the same isolated store.
        started = Event()
        provider = runtime.generation_provider()
        original = provider._opener.open

        def signal_chat(req, timeout):
            if not isinstance(req, str):
                started.set()
            return original(req, timeout=timeout)

        monkeypatch.setattr(provider._opener, "open", signal_chat)
        monkeypatch.setattr(runtime, "generation_provider", lambda: provider)
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(post, "interrupted")
            assert started.wait(30)
            time.sleep(.15)
            assert not pending.done()
            server.terminate()
            server.wait(timeout=10)
            interrupted = pending.result().json()
        assert interrupted["status"] == "generation_failed" and not interrupted["formulations"]
        assert interrupted["generation"]["attempts"] == 1
        monkeypatch.setattr(app.state, "retrieval_runtime", RetrievalRuntime(settings))
        assert not ready()["previously_verified"]
        assert client.get("/runs/" + interrupted["run_id"]).json()["generation"] == interrupted["generation"]
        assert digest in client.get("/runs/" + first["run_id"] + "/report").text
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=10)
