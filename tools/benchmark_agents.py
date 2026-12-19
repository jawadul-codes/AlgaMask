"""Measure fresh screens in a single offline process. Run from repository root."""

import json
import os
import platform
import statistics
import sys
import time
from importlib.metadata import version
from pathlib import Path

from algamask.agents.supervisor import run_workflow
from algamask.runtime import RetrievalRuntime, Settings
from algamask.schemas import RunRequest
from compare_retrieval import measure

folder = Path("benchmarks/orchestration")
cases = json.loads((folder / "scenarios.json").read_text())
runtime = RetrievalRuntime(Settings(mode="development"))
start = time.perf_counter()
search = runtime.get_search()
load = time.perf_counter() - start
rows = []
for case in [cases[0]] + cases * 4:
    start = time.perf_counter()
    result = run_workflow(RunRequest(**case), search)
    rows.append(
        dict(
            ms=round((time.perf_counter() - start) * 1000, 2),
            status=result.status,
            ids=[f.id for f in result.formulations],
            queries=len(result.retrieval["searches"]),
            attempts=result.generation.attempts,
            citations=len(result.generation.claims),
            stages=len(result.trace),
            timings=[e.duration_ms for e in getattr(result, "timeline", [])],
        )
    )
times = sorted(row["ms"] for row in rows[1:])
metrics = measure(search)
report = dict(
    platform=platform.platform(),
    cpu=platform.processor(),
    threads=os.cpu_count(),
    python=platform.python_version(),
    packages={p: version(p) for p in ["torch", "faiss-cpu", "sentence-transformers", "fastapi", "pydantic"]},
    manifest=search.manifest,
    reranker=bool(search.reranker),
    provider="extractive",
    load_seconds=round(load, 3),
    cold_ms=round(load * 1000 + rows[0]["ms"], 2),
    median_ms=statistics.median(times),
    p95_ms=times[-1],
    runs=rows,
    retrieval={k: v for k, v in metrics.items() if k != "rows"},
)
if sys.platform == "win32":
    import ctypes

    counters = (ctypes.c_size_t * 12)()
    if ctypes.windll.psapi.GetProcessMemoryInfo(
        ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(counters), ctypes.sizeof(counters)
    ):
        report["peak_mb"] = round(counters[1] / 1048576, 1)
(folder / sys.argv[1]).write_text(json.dumps(report, indent=2) + "\n")
