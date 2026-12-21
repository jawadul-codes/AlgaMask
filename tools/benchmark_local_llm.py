"""Run from the repository root, with the same script on both revisions."""
import argparse
import io
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from benchmark_integrity import rss
from algamask.agents.supervisor import run_workflow
from algamask.generation import critique_explanation
from algamask.runtime import RetrievalRuntime, Settings
from algamask.schemas import RunRequest

CASES = [
    dict(algae="spirulina", inclusion_pct=7, serving_g=44, flavour="citrus",
         min_protein_g=8, max_energy_kcal=150),
    dict(algae="spirulina"), dict(algae="chlorella"), dict(algae="blend"),
    dict(flavour="vanilla", serving_g=50), dict(min_protein_g=12),
    dict(max_energy_kcal=150, serving_g=40), dict(max_sugar_g=5),
    dict(exclusions=["milk"], exclusion_mode="ingredient_preference"),
    dict(experiment="spirulina-proof-v1", algae="spirulina", inclusion_pct=2),
]


def measure(runtime, search, case):
    provider = runtime.generation_provider()
    metrics = []
    if provider.name == "ollama":
        # Capture the same public wire metrics even on the original implementation.
        open_url = provider._opener.open

        def observe(request, timeout):
            start = perf_counter()
            sample = {"route": "tags" if isinstance(request, str) else "chat"}
            metrics.append(sample)
            try:
                with open_url(request, timeout=timeout) as response:
                    raw = response.read(1_000_001)
            finally:
                sample["ms"] = round((perf_counter() - start) * 1000, 2)
            data = json.loads(raw)
            for key in ("load_duration", "prompt_eval_count", "prompt_eval_duration",
                        "eval_count", "eval_duration", "total_duration"):
                if key in data:
                    sample[key] = data[key]
            return io.BytesIO(raw)

        provider._opener.open = observe
    with patch.object(search, "search", wraps=search.search) as lookup:
        start = perf_counter()
        result = run_workflow(RunRequest(**CASES[case]), search, provider)
        elapsed = round((perf_counter() - start) * 1000, 2)
    g = result.generation
    valid = bool(g and not critique_explanation(g, result.evidence, search.manifest["dataset_hash"]))
    row = dict(case=case, run=result.run_id, status=result.status, screening_ms=elapsed,
               chemistry_ms=round(sum(e.duration_ms for e in result.timeline if e.agent == "Chemistry"), 2),
               retrieval_calls=lookup.call_count, peak_mib=rss()[1], transport=metrics,
               evidence=[h["chunk_id"] for h in result.evidence], grounded=valid,
               selected=[c.citation.chunk_id for c in g.claims] if g else [],
               attempts=g.attempts if g else 0, errors=g.validation_errors if g else [],
               digest=g.model_digest if g else None, prompt=g.prompt_version if g else None,
               recipes=[f.id for f in result.formulations], nutrition=result.impact.get("nutrition", {}))
    if case == 0:
        row.update(timeline=[e.model_dump() for e in result.timeline], limitations=result.limitations,
                   screened=sum(len(e.output.get("verdicts", {})) for e in result.trace if e.agent == "Recipe"))
    return row


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    runtime = RetrievalRuntime(Settings.from_env().model_copy(update={"mode": "development"}))
    search = runtime.get_search()
    provider = runtime.generation_provider()
    with args.output.open("x", encoding="utf8") as file:
        print(json.dumps(dict(provider=provider.name, model=provider.model, cases=CASES,
                              dataset=search.manifest["dataset_hash"], index=search.manifest["index_version"])),
              file=file, flush=True)
        for case in [0] + list(range(len(CASES))) * args.repeats:
            row = measure(runtime, search, case)
            print(json.dumps(row), file=file, flush=True)
            print(case, row["status"], row["chemistry_ms"], row["errors"], flush=True)
