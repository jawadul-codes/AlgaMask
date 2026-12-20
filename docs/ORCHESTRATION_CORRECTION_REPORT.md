# Scientific integrity correction report

Local main advanced from b2e41ce to e13b858 by fast-forward, preserving the seven orchestration commits and earlier preflight changes. Corrections 4fc8127 and benchmark commit a76083b were made directly on main. No separate development branch was created.

## Review findings and fixes

| Issue | Cause | Correction and verification |
|---|---|---|
| Mutable citations | Chemistry and validation shared one list | The [evidence seal](EVIDENCE_INTEGRITY.md) isolates the original. All nine paired mutations were blocked, including source ID, URL, location and claim summary. |
| Unverified final output | Assembly could fail after the graph returned | Final checks validate nested models, serialized output, claims, trace and nutrition. Both injected final failures now retain the timeline. |
| Outage retried as a draft | Technical and scientific errors used the same route | Provider failures are classified and stop immediately. The recoverable draft still succeeds in one correction. |
| Missing measurements | The initial harness lacked reliable peak counters and paired failure data | [Full tables](INTEGRITY_RESULTS.md) include OS working set, per-agent timings, 24 controlled scenarios and 40 labelled claim sets. |

## Verification

| Suite | Initial | Corrected | Failures | Skips |
|---|---:|---:|---:|---:|
| Python 3.13.7 Torch |456|513|0|0|
| Python 3.12.15 ONNX |unmeasured|513|0|0|
| Reviewed retrieval within each suite |80|80|0|0|
| New evidence / finalization / provider tests |0|32 / 13 / 12|0|0|
| Flutter |46|46|0|0|
| Flutter live HTTP replay |1|1|0|0|
| Offline RAG safety |18|18|0|0|

Initial baseline used a complete git archive of e13b858 after an incomplete archive omitted data files and caused fixture setup errors. Final Torch took 54.39 s and ONNX took 52.62 s. Run the two profiles separately. The 513 cases overlap. Flutter analysis and release web build passed. The HTTP test submits twice and reopens saved results. A separate locked Python 3.12 Windows environment passed ten local API checks including readiness, docs, history and HTML export. No browser walkthrough, live hosted deployment or hosted memory check was performed.

For reproduction use [setup and Flutter commands](AGENT_WORKFLOW.md), [test commands](AGENT_EVALUATION.md) and [paired benchmark commands](ORCHESTRATION_BENCHMARKS.md). For the second profile use a separate uv environment with Python 3.12 and locked dev and rag-onnx extras. Run tools/render_build.py to cache the pinned ONNX encoder and reranker before offline checks. Set ALGAMASK_EMBEDDING_BACKEND=onnx, ALGAMASK_TEST_REVIEWED_RAG=1 and HF_HUB_OFFLINE=1 for pytest. Use torch in the rag environment. The paired benchmark deliberately uses hybrid MiniLM plus BM25, FAISS and extractive generation. Model and index hashes are in the raw benchmark JSON.

The timings were collected before the last Chemistry trace comparison was added. CPU contention affected the samples. Chemistry and Critic median durations rose by about 0.55 and 0.80 ms respectively. One outage probe rose from 164 to 277 ms despite fewer calls. Peak working set through the probes rose 0.37%. These runs cannot establish a speedup or hosted capacity. The local Ollama service listed no models. The configured llama3.2:latest check stopped with MODEL_UNAVAILABLE before chat, without a correction. No generative model was downloaded. No physical taste tests were performed.

## Demonstrations

[Paired fault records](../benchmarks/orchestration/integrity_after.json) and [simulated event histories](../benchmarks/orchestration/probes.json) show success, corruption, correction, repeated errors, outage, impossible targets and isolated requests. [Earlier probe histories](../benchmarks/orchestration/probes_before_correction.json) preserve the previous policy. The finalization API tests verify durable failure events, retry and duplicate replay. No schema or dependency changes were necessary for these corrections.

## Submission copy

1. **Agent Frameworks and Orchestration** — Six LangGraph nodes share a typed screening state. The Critic can request one controlled correction.
2. **Guardrails, Safety and Privacy** — We reject unsupported scientific drafts and return sanitized error codes. User constraints remain in force throughout screening.
3. **Evaluation and Quality Measurement** — The same 513 tests passed on both Torch and ONNX. Our paired benchmark detected all nine injected evidence mutations.
4. **RAG Architecture** — AlgaMask combines lexical BM25 retrieval with MiniLM embeddings and FAISS. The expected record appeared in the first three results for 55 of 56 queries.
5. **Scientific Evidence Integrity** — Each workflow retains an independent record of the retrieved evidence for citation and final result validation.
6. **Data Quality and Governance** — Versioned data and index metadata accompany the retrieved notes. Required evidence groups gate the screening process.
7. **Lineage and Observability** — Saved reports connect the selected sources, dataset hash, formulation choices and stage decisions.
8. **Agent Execution Tracing** — Each event records stage, sequence, duration and outcome. Final validation errors preserve completed events.
9. **Failure Recovery** — Correctable drafts receive one retry. Unavailable providers and altered evidence stop generation.
10. **Technical Documentation** — The repository includes workflow diagrams, executable fault probes, reproducible measurement commands and before-and-after results.
