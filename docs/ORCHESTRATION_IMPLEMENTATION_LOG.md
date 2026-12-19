# Orchestration implementation log

Baseline b2e41ce on main, clean worktree. Recent hybrid retrieval (80574cc), navigation and preflight caching (b2e41ce) are present. The supervisor runs six roles sequentially with early returns. Generation retries internally. Existing job leases and JSON reports provide persistence. Missing pieces are typed transitions, shared correction accounting, event timings and agent evaluation.

Plan: replace agents/supervisor.py with a compiled StateGraph, reuse generation, retrieval, formulation and nutrition services, extend schemas, API, report and Flutter details, add offline evaluation tools and regression tests. Preserve the six summary rows, historical JSON defaults, job identity and preflight boundaries. Check mock, fault-injected and real cached model paths independently. Watch Render dependency size and cold start. No deployment.

Baseline: Python 3.13.7, Windows, default auto retrieval with BM25 + dense fallback, extractive. 353 passed / 80 opt-in skipped in 34.60 s, Flutter 45 passed in ~7 s, safety 18/18. See benchmarks/orchestration for machine and artifact metadata. No baseline node timers or scientific panel labels.
