# Orchestration implementation log

Baseline b2e41ce on main, clean worktree. Recent hybrid retrieval (80574cc), navigation and preflight caching (b2e41ce) are present. The supervisor runs six roles sequentially with early returns. Generation retries internally. Existing job leases and JSON reports provide persistence. Missing pieces are typed transitions, shared correction accounting, event timings and agent evaluation.

Plan: replace agents/supervisor.py with a compiled StateGraph, reuse generation, retrieval, formulation and nutrition services, extend schemas, API, report and Flutter details, add offline evaluation tools and regression tests. Preserve the six summary rows, historical JSON defaults, job identity and preflight boundaries. Check mock, fault-injected and real cached model paths independently. Watch Render dependency size and cold start. No deployment.

Baseline: Python 3.13.7, Windows, default auto retrieval with BM25 + dense fallback, extractive. 353 passed / 80 opt-in skipped in 34.60 s, Flutter 45 passed in ~7 s, safety 18/18. See benchmarks/orchestration for machine and artifact metadata. No baseline node timers or scientific panel labels.

For subsequent main integration see the [correction report](ORCHESTRATION_CORRECTION_REPORT.md).

## Initial implementation and review map

Branch codex/agentic-orchestration-upgrade starts at b2e41ce. Local commits follow the six upgrade boundaries. Nothing was pushed or deployed.

| Change | Files and purpose |
|---|---|
| f145d3b baseline | tools/benchmark_agents.py runs local timings. benchmarks/orchestration/scenarios.json fixes inputs and baseline.json records the original run. This log records scope and results. |
| b876c60 graph | pyproject.toml pins langgraph 1.3.5 and uv.lock resolves its dependencies. services/algamask/agents/supervisor.py compiles the graph and creates invocation state. |
| b1cc546 roles and routing | supervisor.py restricts transitions and validates role outputs. tests/algamask/test_orchestration.py covers contracts and negative paths. |
| 9518871 correction | services/algamask/agents/chemistry.py and generation.py support one provider call per graph step. The supervisor manages the shared budget. |
| 12b9bfd tracing | services/algamask/schemas.py adds event models. api.py aligns job IDs and persists attempts. run_store.py reads failure events from JSON. report.py renders HTML events with a legacy fallback. apps/flutter/lib/src/algamask/report_view.dart displays the timeline. apps/flutter/test/report_view_test.dart covers rendering. |
| c63f72a evaluation | tools/evaluate_agents.py runs fault injection. benchmarks/orchestration/probes.json contains events and upgraded.json contains measured timings. apps/flutter/test/live_screening.dart exercises real HTTP with an isolated submission key. Expanded orchestration tests and formatted Python changes. |
| Documentation | README.md links the guide. services/algamask/showcase/sections.json updates the bundled architecture description. docs/AGENTIC_ARCHITECTURE.md covers roles and diagrams, AGENT_WORKFLOW.md covers operations and routing, AGENT_EVALUATION.md covers tests, ORCHESTRATION_BENCHMARKS.md covers measurements and ORCHESTRATION_IMPLEMENTATION_LOG.md records the branch and submission copy. |

The default backend finished with 376 passes and 80 opt-in skips in 30.36 s. Enabling reviewed model tests yielded 456 passes with zero skips in 61.34 s. The baseline reviewed suite passed 80 in 26.48 s and a standalone upgraded run passed 80 in 30.02 s, 3.54 s slower (13.4%). The runs used different concurrent workloads. This is a regression in observed suite time with no established cause. See [verification](AGENT_EVALUATION.md) and [benchmarks](ORCHESTRATION_BENCHMARKS.md).

Only LangGraph was directly added. No direct dependency was removed. uv.lock contains exact versions for transitive graph, serialization, HTTP and SDK libraries. These increase installation footprint. No hosted LangSmith service or additional model is required. uv lock --check, Python compilation and the locked rag-onnx sync dry run succeeded. Rebuild the backend from the lockfile and the web client with the correct API URL. Validate hosted memory and ONNX startup before rollout. Existing edited documentation editions may require manual reconciliation. No schema migration or index rebuild is needed. Review concurrent edits to the supervisor, run store, API, Flutter report and dependency lock before merging.

## Hackathon copy

1. **Agent Frameworks and Orchestration**
   AlgaMask uses a compiled LangGraph StateGraph to coordinate six Python roles. A typed state carries the experiment, evidence, candidate formulas, checks and decisions through each run.

2. **Agentic Frameworks Used**
   LangGraph handles conditional routing and bounded re-entry. Deterministic Python functions retain authority over recipe eligibility and nutrition calculations.

3. **Workflow Automation**
   A user submission initiates evidence retrieval, explanation validation, formulation screening and reporting. Idempotent jobs preserve the saved result when a submission is replayed.

4. **Evaluation and Quality Measurement**
   We ran 456 Python tests including 80 local model integration cases, 46 Flutter tests and a live client smoke test. Offline retrieval found the intended evidence in the top three for 55 of 56 queries.

5. **Guardrails, Safety and Privacy**
   The workflow checks claims against retrieved text and source metadata, blocks missing evidence and enforces user constraints. Event summaries omit raw provider responses. Sensory effects remain unmeasured.

6. **Open Source Tools and Libraries**
   FastAPI serves requests, LangGraph routes stages, Pydantic validates data, FAISS supports dense retrieval, SQLite stores runs and Flutter presents results.

7. **RAG Architecture**
   Local MiniLM embeddings and FAISS complement BM25 lexical retrieval. Required evidence groups gate downstream screening. Explanations remain tied to the versioned dataset and retrieved chunk IDs. The measured run used extractive generation.

8. **Technical Documentation**
   The repository contains workflow and data-flow diagrams, a responsibility matrix, correction rules, setup instructions, paired benchmarks and reproducible fault traces.

9. **Demo Video Narration**
   Choose an algae source and set your nutrition targets. AlgaMask retrieves supporting evidence, checks the citations and screens possible recipes. Open the timeline to see which checks ran and why the workflow accepted or blocked a result.

10. **Agent Execution Tracing**
    Each attempt records sequence, timing, decision, next stage and correction status. Saved reports retain the event history and older reports remain readable.

11. **Failure Recovery**
    The Critic can request one corrected explanation or rebuild mismatched recipe controls. Repeated failures stop without relaxing constraints or substituting unsupported scientific claims.

Select LangGraph under agent frameworks and workflow automation, hybrid search, vector database (FAISS as a local vector index where accepted), rule engine or heuristics and relational storage (SQLite). Use custom entries for FastAPI, Flutter and SQLite if required. No evidence from these runs supports checking MCP, autonomous multi-agent debate, hosted observability, a local generative LLM, fine-tuning, cross-encoder execution or human taste validation.
