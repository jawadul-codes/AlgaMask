"""Offline backend acceptance probes. Run in a separate process from repository root."""
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient


def exercise(client):
    from algamask.api import app

    results = {}

    def check(key, ok, actual):
        results[key] = ("PASS " if ok else "FAIL ") + str(actual)

    health = client.get("/health").json()
    check("A06", health["status"] == "ok", health["status"])
    readiness = client.get("/rag/ready")
    check("A07", readiness.status_code == 200 and client.get("/health").json()["retrieval"] == "ready",
          readiness.status_code)
    standard = dict(algae="spirulina")
    preference = dict(exclusions=["milk", "soy"], exclusion_mode="ingredient_preference")
    for index, payload in enumerate([
        standard, dict(algae="chlorella"), dict(algae="blend"),
        dict(min_protein_g=12), dict(max_energy_kcal=170), dict(max_sugar_g=9),
        preference, dict(min_protein_g=12, max_energy_kcal=200, max_sugar_g=10),
        dict(min_protein_g=50), dict(serving_g=1), dict(inclusion_pct=99), dict(flavour="invalid")
    ], 1):
        response = client.post("/runs/preflight", json=payload)
        value = response.json().get("can_run") if index < 10 else response.status_code
        check(f"C{index:02}", value == (index < 9 if index < 10 else 422), value)

    search = app.state.retrieval_runtime.get_search()
    with patch("algamask.agents.retrieve.run", return_value=([], [{"required": True, "result": {"hits": []}}])):
        result = client.post("/runs/preflight", json=standard).json()
        check("C13", result["can_run"] is False, result["can_run"])

    payload = dict(**standard, **preference, min_protein_g=5, max_sugar_g=15, max_energy_kcal=250)
    key = str(uuid4())

    def submit(token, body=payload):
        return client.post("/runs", json=body, headers={"Idempotency-Key": token})

    with patch.object(search, "search", wraps=search.search) as lookup:
        first = submit(key)
        run = first.json()
        assert first.status_code == 200, first.status_code
        calls = lookup.call_count
        run_id = run["run_id"]
        replay = [submit(key).json()["run_id"] for _ in range(3)]
        check("H09", calls == lookup.call_count, f"{lookup.call_count-calls} extra replay lookups")
    check("D01", run["status"] == "report_ready", run["status"])
    check("E01", replay[0] == run_id, "same ID" if replay[0] == run_id else "different")
    check("E07", replay[-1] == run_id, "same ID" if replay[-1] == run_id else "different")
    conflict = submit(key, standard)
    check("E02", conflict.status_code == 409, conflict.status_code)
    check("E04", len(client.get("/runs").json()["runs"]) == 1, len(client.get("/runs").json()["runs"]))
    new = str(uuid4())
    with ThreadPoolExecutor(2) as pool:
        responses = list(pool.map(submit, [new, new]))
    ids = {r.json().get("run_id") or r.json().get("job", {}).get("job_id") for r in responses}
    check("E05", len(ids) == 1 and None not in ids and len(client.get("/runs").json()["runs"]) == 2,
          [r.status_code for r in responses])
    check("E06", run_id not in ids and None not in ids, len(ids | {run_id}))
    saved = client.get("/runs/" + run_id).json()
    report = client.get("/runs/" + run_id + "/report")
    check("F01", saved == run, saved == run)
    check("F02", report.status_code == 200 and "<html" in report.text.lower(), report.status_code)
    check("F07", run_id in report.text, run_id in report.text)
    check("F12", any(r.get("run_id") == run_id or r.get("job_id") == run_id
                     for r in client.get("/runs").json()["runs"]), "history lookup")
    for field, keys in [("request", ["D12"]), ("formulations", ["D13"]), ("evidence", ["H01", "F08"]),
                        ("limitations", ["F09"]), ("interpretation", ["F10"])]:
        for case in keys:
            check(case, bool(run[field]) and saved[field] == run[field], f"{field} equal={saved[field] == run[field]}")
    check("D14", bool(saved["impact"]["nutrition"]) and saved["impact"]["nutrition"] == run["impact"]["nutrition"],
          "nutrition comparison")
    check("D15", len(saved["timeline"]) == 6 and run["timeline"] == saved["timeline"], len(saved["timeline"]))
    for case, fields in [("H03", ["min_protein_g","max_energy_kcal","max_sugar_g"]),
                         ("H04", ["exclusions","exclusion_mode"])]:
        check(case, all(saved["request"][k] == payload[k] for k in fields), "request match")
    check("H08", run["generation"]["method"] == "extractive" and run["generation"]["attempts"] == 1,
          run["generation"]["method"])
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        os.environ.update(ALGAMASK_MODE="development", ALGAMASK_EMBEDDING_BACKEND="onnx",
                          HF_HUB_OFFLINE="1", ALGAMASK_GENERATION_PROVIDER="extractive",
                          ALGAMASK_RUN_DB=str(Path(tmp) / "runs.sqlite3"))
        from algamask.api import app
        with TestClient(app) as client:
            results = exercise(client)
        print(json.dumps(results, indent=2))
        if any(v.startswith("FAIL") for v in results.values()):
            raise SystemExit(1)
