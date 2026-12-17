"""Offline paired retrieval regression. No network, database or model downloads."""
import json
import math
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services"))

from algamask.embeddings import OnnxSentenceEmbeddings, OnnxReranker
from algamask.rag import EvidenceSearch, SearchRequest
from algamask.rag_evaluation import evaluate_cases


def measure(search):
    cases = []
    for row in search.snapshot.records("retrieval_evaluations"):
        query = SearchRequest(query=row.question, chunk_tag=row.chunk_tag, top_k=20,
                              **json.loads(row.filters or "{}"))
        cases.append((row.eval_id, query, set(row.expected_chunk_ids.split(";"))))
    original = len(cases)
    extra = json.loads((ROOT / "tests/fixtures/rag_transfer.json").read_text("utf8"))
    for key, text in extra.items():
        cases.append((key, SearchRequest(query=text, top_k=20), {key}))
    search.search(cases[0][1])
    rows = []
    for key, query, expected in cases:
        start = time.perf_counter()
        response = search.search(query)
        elapsed = (time.perf_counter() - start) * 1000
        ids = [h.chunk_id for h in response.hits]
        rank = next((i for i, cid in enumerate(ids, 1) if cid in expected), 0)
        rows.append(dict(id=key, rank=rank, top3=ids[:3], ms=round(elapsed, 2),
                         retry=bool(getattr(response, "retry_query", None))))

    def metrics(group):
        ranks = [r["rank"] for r in group]
        times = sorted(r["ms"] for r in group)
        return dict(n=len(group), first=ranks.count(1), top3=sum(0 < r <= 3 for r in ranks),
                    mrr=round(statistics.mean(1/r if r else 0 for r in ranks), 4),
                    ndcg3=round(statistics.mean(1/math.log2(1+r) if 0 < r <= 3 else 0 for r in ranks), 4),
                    median_ms=round(statistics.median(times), 2), p95_ms=times[math.ceil(.95*len(times))-1])

    safety = evaluate_cases(search, json.loads((ROOT / "tests/fixtures/rag_safety_cases.json").read_text()))
    return dict(index=search.manifest["index_version"], dataset_hash=search.manifest["dataset_hash"],
                original=metrics(rows[:original]), additional=metrics(rows[original:]), combined=metrics(rows),
                safety_passed=safety["passed"], safety_total=safety["case_count"],
                failures=[r["id"] for r in safety["results"] if not r["passed"]], rows=rows)


if __name__ == "__main__":
    encoder = OnnxSentenceEmbeddings()
    reranker = OnnxReranker()
    results = {}
    for version, label in [(10, "original"), (11, "expanded")]:
        for mode in ("dense", "hybrid", "rerank"):
            search = EvidenceSearch(ROOT / f"data/candidates/0.1.0-rc.{version+1}",
                                    ROOT / f"indexes/reviewed_evidence/0.1.0-dev.{version}",
                                    encoder, development=True, hybrid=mode != "dense",
                                    reranker=reranker if mode == "rerank" else None)
            result = measure(search)
            print(label, mode, result["combined"], result["failures"],
                  [(x["id"], x["rank"]) for x in result["rows"] if x["rank"] != 1], flush=True)
            results[f"{label}_{mode}"] = result
    Path(sys.argv[1]).write_text(json.dumps(results, indent=2) + "\n")

