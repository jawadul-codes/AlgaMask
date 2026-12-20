"""Offline workflow fault probes using test retrieval responses and the real recipe engine."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "services"), str(root / "tests/algamask")]
from algamask.agents.supervisor import WorkflowFailure, run_workflow
from algamask.formulation_engine import check_formula
from algamask.generation import critique_explanation
from algamask.schemas import RunRequest
from test_orchestration import DraftProvider, SearchDouble


def probe(name, expected, *, fault=None, missing=False, unavailable=False, **options):
    request = RunRequest(**options)
    search = SearchDouble(empty_tag="diagnosis" if missing else None, fail=unavailable)
    provider = DraftProvider(fault) if fault else None
    try:
        result = run_workflow(request, search, provider)
    except WorkflowFailure as exc:
        assert unavailable and exc.code == expected
        events = exc.timeline
    else:
        assert result.request == request and result.status == expected
        events = result.timeline
        if expected == "report_ready":
            assert 1 <= len(result.formulations) <= 3
            assert not critique_explanation(
                result.generation, result.evidence, search.manifest["dataset_hash"]
            )
            assert all(not check_formula(f, request, search.snapshot) for f in result.formulations)
        else:
            assert not result.formulations
        if fault:
            assert provider.calls == (1 if fault == "offline" else 2)
        if missing:
            assert result.generation is None
    assert [e.sequence for e in events] == list(range(1, len(events) + 1))
    assert sum(e.decision == "CORRECTION_REQUESTED" for e in events) <= 1
    return dict(
        case=name,
        outcome=expected,
        algae=request.algae.value,
        events=[e.model_dump(exclude_none=True) for e in events],
    )


if __name__ == "__main__":
    rows = [
        probe("success", "report_ready"),
        probe("insufficient", "insufficient_data", missing=True),
        probe("corrected", "report_ready", fault="recover"),
        probe("exhausted", "generation_failed", fault="repeat"),
        probe("impossible", "insufficient_data", min_protein_g=50),
        probe("citation", "generation_failed", fault="citation"),
        probe("outage", "generation_failed", fault="offline"),
        probe("retrieval failure", "retrieval_failed", unavailable=True),
    ]
    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(
            lambda name: probe("isolated " + name, "report_ready", algae=name), ["spirulina", "chlorella"]
        )
    assert a["events"][0]["run_id"] != b["events"][0]["run_id"]
    rows.extend([a, b])
    Path("benchmarks/orchestration/probes.json").write_text(json.dumps(rows, indent=2) + "\n")
    print("Passed", len(rows), "simulated probes")
