"""Late failures must retain the trace even after all six stages completed."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from algamask import api, report_interpretation
from algamask.agents import supervisor
from algamask.run_store import RunStore
from algamask.schemas import RunRequest, RunResult
from test_orchestration import DraftProvider, SearchDouble


def fail(*args, **kwargs):
    raise RuntimeError("private-failure")


@pytest.mark.parametrize("field", ["label", "notes", "recipe_validated"])
def test_untrusted_display_scope_is_rejected(monkeypatch, field):
    assemble = supervisor.assemble_result

    def corrupt(*args):
        result = assemble(*args)
        scope = next(iter(result.interpretation["evidence"].values()))
        scope[field] = {"label": "Validated", "notes": ["Unverified override"], "recipe_validated": True}[field]
        return result

    monkeypatch.setattr(supervisor, "assemble_result", corrupt)
    with pytest.raises(supervisor.WorkflowFailure, match="final_validation_failed"):
        supervisor.run_workflow(RunRequest(), SearchDouble())


@pytest.mark.parametrize("fault", [
    lambda s: setattr(s["request"], "min_protein_g", 50),
    lambda s: s["request"].exclusions.append("oats"),
    lambda s: setattr(s["formulas"][0], "total_g", 999),
    lambda s: setattr(s["formulas"][0].ingredients[0], "ingredient_id",
                      s["formulas"][0].ingredients[1].ingredient_id),
    lambda s: setattr(s["formulas"][0].ingredients[0], "grams", -1),
    lambda s: s.pop("limitations"),
    lambda s: setattr(s["generation"].claims[0], "citation", None),
    lambda s: s["impact"].update(panel_size=100),
    lambda s: s["impact"].update(nutrition=None),
    lambda s: setattr(s["controls"][0], "total_g", 10),
    lambda s: s["metadata"].update(dataset_hash="fake"),
], ids=["target", "exclusions", "F01", "F02", "F03", "F04", "F05", "F06", "F07", "F10", "F11"])
def test_reject_invalid_final_state(monkeypatch, fault):
    invoke = supervisor.WORKFLOW.invoke
    original = []

    def inject(*args, **kwargs):
        state = invoke(*args, **kwargs)
        original.extend(state["timeline"])
        fault(state)
        return state

    monkeypatch.setattr(supervisor.WORKFLOW, "invoke", inject)
    with pytest.raises(supervisor.WorkflowFailure, match="final_validation_failed") as failure:
        supervisor.run_workflow(RunRequest(), SearchDouble(), DraftProvider("recover"))
    events = failure.value.timeline
    assert events[:-1] == original
    assert any(e.decision == "CORRECTION_REQUESTED" for e in events)
    assert events[-1].error_code == "FINAL_VALIDATION_FAILED"
    assert len({e.run_id for e in events}) == 1
    assert [e.sequence for e in events] == list(range(1, len(events) + 1))
    assert all(e.duration_ms >= 0 for e in events)


@pytest.mark.parametrize("fault", ["interpretation", "serialization"])
def test_failure_history_and_retry(monkeypatch, fault):
    """F08/F09, F13-F17. Exercise durable API attempts and duplicate replay."""
    client = TestClient(api.app)
    key = {"Idempotency-Key": "finalization-replay-1234"}
    with monkeypatch.context() as patch:
        if fault == "interpretation":
            patch.setattr(report_interpretation, "interpret", fail)
        else:
            original = api.JSONResponse

            def render(*args, **kwargs):
                if "run_id" in kwargs["content"]:
                    fail()
                return original(*args, **kwargs)

            patch.setattr(api, "JSONResponse", render)
        response = client.post("/runs", json={}, headers=key)
        assert response.status_code == 503 and "private-failure" not in response.text
        job = response.json()["detail"]["job"]
        job_id = job["job_id"]
        assert job["error_code"] == "final_validation_failed"
        events = job["attempts"][0]["timeline"]
        assert len(events) == 7 and events[-1]["status"] == "failed"
        assert all(e["run_id"] == job_id for e in events)
        assert client.get(f"/runs/{job_id}").status_code == 404
        assert client.post("/runs", json={}, headers=key).json()["detail"]["job"] == job
    monkeypatch.setattr(api.app.state, "run_store", RunStore(api.app.state.run_store.path))
    assert client.get(f"/jobs/{job_id}").json() == job
    assert client.get("/runs").json()["runs"][0]["state"] == "failed"
    retry = client.post(f"/jobs/{job_id}/retry", json={"expected_attempt": 1})
    assert retry.status_code == 200 and retry.json()["run_id"] == job_id
    attempts = client.get(f"/jobs/{job_id}").json()["attempts"]
    assert [a["attempt"] for a in attempts] == [1, 2]
    assert attempts[0]["timeline"] == events and attempts[1]["state"] == "completed"


def test_historical_report():
    data = supervisor.run_workflow(RunRequest()).model_dump()
    data.pop("timeline")
    assert RunResult.model_validate(data).timeline == []


def test_concurrent_failure_isolation(monkeypatch):
    monkeypatch.setattr(report_interpretation, "interpret", fail)

    def run(_):
        with pytest.raises(supervisor.WorkflowFailure) as exc:
            supervisor.run_workflow(RunRequest())
        return {e.run_id for e in exc.value.timeline}

    with ThreadPoolExecutor(2) as pool:
        one, two = pool.map(run, range(2))
    assert len(one) == len(two) == 1 and one.isdisjoint(two)
