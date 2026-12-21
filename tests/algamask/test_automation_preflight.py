"""FastAPI boundary checks for automation, isolated from n8n and real retrieval."""

import pytest
from fastapi.testclient import TestClient

from algamask.api import app
from algamask.run_store import RunStore
from algamask.runtime import RetrievalRuntime, Settings


KEY = {"Idempotency-Key": "automation-test-0001"}


@pytest.fixture(autouse=True)
def mock_runtime(monkeypatch):
    monkeypatch.setattr(app.state, "retrieval_runtime", RetrievalRuntime(Settings(mode="mock")))


def test_keyed_preflight_does_not_claim_key_or_create_history():
    client = TestClient(app)
    response = client.post("/runs/preflight", json={"min_protein_g": 50}, headers=KEY)
    assert response.status_code == 200
    assert not response.json()["can_run"]
    with app.state.run_store.connection() as db:
        for table in ("jobs", "attempts", "runs"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone() == (0,)
    assert client.post("/runs", json={}, headers=KEY).status_code == 200


def test_replay_uses_existing_submission_identity_after_restart(monkeypatch):
    client = TestClient(app)
    payload = {"exclusions": ["milk", "soy"]}
    original = client.post("/runs", json=payload, headers=KEY)
    assert original.status_code == 200
    monkeypatch.setattr(app.state, "run_store", RunStore(app.state.run_store.path))
    replay = {"exclusions": ["soy", "milk", "soy"], "protein_source": "auto"}
    assert client.post("/runs/preflight", json=replay, headers=KEY).status_code == 200
    assert client.post("/runs", json=replay, headers=KEY).json() == original.json()
    assert len(client.get("/runs").json()["runs"]) == 1


@pytest.mark.parametrize("change", [{"min_protein_g": 50}, {"flavour": "citrus"}])
def test_conflict_precedes_feasibility_checks(monkeypatch, change):
    client = TestClient(app)
    assert client.post("/runs", json={}, headers=KEY).status_code == 200
    monkeypatch.setattr("algamask.api.preflight_with_runtime", lambda *_: pytest.fail("unexpected screening"))
    for path in ("/runs/preflight", "/runs"):
        reply = client.post(path, json=change, headers=KEY)
        assert reply.status_code == 409
        assert reply.json()["detail"]["code"] == "submission_conflict"
    assert len(client.get("/runs").json()["runs"]) == 1


def test_preflight_header_is_optional_and_validated():
    client = TestClient(app)
    assert client.post("/runs/preflight", json={}).status_code == 200
    invalid = {"Idempotency-Key": "short"}
    assert client.post("/runs/preflight", json={}, headers=invalid).status_code == 422
