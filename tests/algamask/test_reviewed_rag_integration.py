"""Opt-in checks against the real cached model and corrected rc.4/dev.3 pair.

Run with ALGAMASK_TEST_REVIEWED_RAG=1; no model downloads or live database writes.
"""
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from algamask.api import app
from algamask.runtime import RetrievalRuntime, Settings
from algamask.search_schemas import SearchRequest

pytestmark = pytest.mark.skipif(
    os.environ.get("ALGAMASK_TEST_REVIEWED_RAG") != "1",
    reason="Opt in to the real offline rc.4/dev.3 integration checks",
)
ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module", params=[
    ('0.1.0-rc.4', '0.1.0-dev.3'), ('0.1.0-rc.5', '0.1.0-dev.4'),
    ('0.1.0-rc.6', '0.1.0-dev.5'), ('0.1.0-rc.8', '0.1.0-dev.7'),
    ('0.1.0-rc.9', '0.1.0-dev.8'), ('0.1.0-rc.10', '0.1.0-dev.9'),
    ('0.1.0-rc.11', '0.1.0-dev.10'),
    ('0.1.0-rc.12', '0.1.0-dev.11'),
])
def reviewed_runtime(request):
    runtime = RetrievalRuntime(Settings(
        mode="development",
        embedding_backend=os.getenv("ALGAMASK_EMBEDDING_BACKEND", "torch"),
        retrieval_policy=os.getenv("ALGAMASK_RETRIEVAL_POLICY", "auto"),
        dataset_path=ROOT / "data/candidates" / request.param[0],
        index_path=ROOT / "indexes/reviewed_evidence" / request.param[1],
    ))
    runtime.get_search()
    return runtime


@pytest.mark.parametrize("query,source,chunk,qualification", [
    ("cinnamon powder spirulina cookies flakes noodles", "SRC-JFS-2018-35546",
     "CHK-CIN-OTHER-FOODS", "does not validate 1% cinnamon"),
    ("hexanal green grassy relative area", "SRC-FOODS-2024-1257",
     "CHK-SPI-HEXANAL", "not measured sensory responses"),
    ("geosmin methylisoborneol FD factor", "SRC-IJMS-2025-6767",
     "CHK-GEOSMIN-GAP", "does not establish its absence"),
    ("recipe quantities 100 g percentage denominator", "SRC-ITEPA-2024",
     "CHK-BOUND-LIMIT", "cannot be treated as confirmed"),
])
def test_corrected_claims_retrievable(reviewed_runtime, query, source, chunk, qualification):
    result = reviewed_runtime.get_search().search(SearchRequest(
        query=query, species="spirulina", source_ids=[source], top_k=5))
    hit = next(hit for hit in result.hits if hit.chunk_id == chunk)
    assert qualification in hit.claim_summary
    assert hit.review_status == "extracted"
    assert result.development_only
    assert result.dataset_version == reviewed_runtime.settings.dataset_path.name
    assert result.index_version == reviewed_runtime.settings.index_path.name


@pytest.mark.parametrize("algae", ["spirulina", "chlorella", "blend"])
def test_real_api_generation_reports_and_persistence(reviewed_runtime, monkeypatch, algae):
    monkeypatch.setattr(app.state, "retrieval_runtime", reviewed_runtime)
    client = TestClient(app)
    assert client.get("/rag/ready").json()["index_version"] == reviewed_runtime.settings.index_path.name
    response = client.post("/runs", json={"algae": algae, "inclusion_pct": 2})
    assert response.status_code == 200
    run = response.json()
    assert run["status"] == "report_ready"
    assert len(run["trace"]) == 6
    assert run["mode"] == "rag_development"
    assert run["generation"]["method"] == "extractive"
    assert run["generation"]["claims"]
    evidence = {row["chunk_id"]: row for row in run["evidence"]}
    if reviewed_runtime.settings.dataset_path.name in {"0.1.0-rc.11", "0.1.0-rc.12"}:
        ids = {c["citation"]["chunk_id"] for c in run["generation"]["claims"]}
        assert "CHK-NO-MASK" in ids
        assert ("CHK-NUTR-BLEND-WHEAT" in ids) == (algae == "blend")
        if algae != "spirulina":
            assert "CHK-NUTR-FANARI" in ids
            assert ids & {"CHK-FANARI-GRASS", "CHK-FANARI-CHL"}
        if algae != "chlorella":
            assert ids & {"CHK-FANARI-SPI", "CHK-FANARI-SWEET"}
            assert "CHK-CIN-OTHER-FOODS" in ids
    if reviewed_runtime.settings.dataset_path.name in {"0.1.0-rc.9", "0.1.0-rc.10"}:
        cited = [evidence[c["citation"]["chunk_id"]] for c in run["generation"]["claims"]]
        comparisons = [row for row in cited if row["chunk_id"].startswith("CHK-NUTR-")]
        if reviewed_runtime.settings.dataset_path.name == "0.1.0-rc.10":
            assert ("CHK-NUTR-BLEND-WHEAT" in evidence) == (algae == "blend")
            if algae == "blend":
                assert comparisons[0]["chunk_id"] == "CHK-NUTR-BLEND-WHEAT"
        assert {s for row in comparisons for s in row["species"]} == (
            {"spirulina", "chlorella"} if algae == "blend" else {algae})
        assert any(row["chunk_tag"] == "intervention" and row not in comparisons for row in cited)
    for claim in run["generation"]["claims"]:
        row = evidence[claim["citation"]["chunk_id"]]
        assert claim["text"] == row["claim_summary"]
        assert claim["citation"]["source_id"] == row["source_id"]
    assert client.get(f"/runs/{run['run_id']}").json() == run
    report = client.get(f"/runs/{run['run_id']}/report")
    assert report.status_code == 200
    for text in [reviewed_runtime.settings.dataset_path.name, reviewed_runtime.settings.index_path.name, "Development data",
                 "not production eligible", "Sensory change: unknown", "NUT-OAT-DRY"]:
        assert text in report.text
    assert run["impact"]["dataset_hash"] == run["retrieval"]["dataset_hash"]


def test_corrected_pair_rejects_production_and_old_index(reviewed_runtime):
    from algamask.rag import EvidenceSearch
    provider = reviewed_runtime.get_search().provider
    settings = reviewed_runtime.settings
    with pytest.raises(ValueError, match="approved runtime"):
        EvidenceSearch(settings.dataset_path, settings.index_path, provider)
    with pytest.raises(ValueError, match="version mismatch"):
        EvidenceSearch(settings.dataset_path, ROOT / "indexes/reviewed_evidence/0.1.0-dev.2",
                       provider, development=True)


def test_unknown_source_returns_no_evidence(reviewed_runtime):
    result = reviewed_runtime.get_search().search(SearchRequest(
        query="spirulina", source_ids=["DOES-NOT-EXIST"]))
    assert result.status == "insufficient_evidence"
    assert not result.hits


def test_fixed_experiment_api_report_and_history(reviewed_runtime, monkeypatch):
    monkeypatch.setattr(app.state, "retrieval_runtime", reviewed_runtime)
    client = TestClient(app)
    payload = dict(experiment="spirulina-proof-v1", algae="spirulina", inclusion_pct=2,
                   serving_g=45, flavour="cocoa-spice")
    response = client.post('/runs', json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result['status'] == 'report_ready'
    assert [f['id'] for f in result['controls'] + result['formulations']] == ['B0', 'A0', 'A1']
    assert result['impact']['screening']['search_version'] == 'spirulina-proof-v1'
    assert client.get(f"/runs/{result['run_id']}").json() == result
    report = client.get(f"/runs/{result['run_id']}/report").text
    assert 'Experiment: spirulina-proof-v1' in report
    assert 'not verified finished serving' in report
    assert 'Not approved for physical testing' in report
    assert client.post('/runs', json={**payload, 'inclusion_pct': 5}).status_code == 422
    blocked = client.post('/runs', json={**payload, 'max_sugar_g': 5})
    assert blocked.status_code == 422
    assert not blocked.json()['detail']['preflight']['can_run']
