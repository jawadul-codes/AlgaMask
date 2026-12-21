# Orchestration verification

For the opt-in Ollama test and paired real-model benchmark, see
[local verification](LOCAL_LLM.md#verification) and [results](LOCAL_LLM_RESULTS.md).

From the root after [setup](AGENT_WORKFLOW.md), run in PowerShell. Benchmark output goes under benchmarks/orchestration. Use a new filename to preserve the reference runs. The probe command refreshes probes.json with new timestamps and run IDs.

```powershell
$env:HF_HUB_OFFLINE='1'
$env:ALGAMASK_TEST_REVIEWED_RAG='1'
.venv/Scripts/python.exe -m pytest -q --junitxml=var/allgraph.xml
.venv/Scripts/python.exe tools/evaluate_rag_safety.py --report var/safety.json
.venv/Scripts/python.exe tools/evaluate_agents.py
.venv/Scripts/python.exe tools/benchmark_agents.py replay.json
Set-Location apps/flutter
flutter test --no-pub -r expanded
flutter analyze --no-pub
flutter build web --no-pub --release --no-wasm-dry-run --dart-define=API_BASE_URL=http://127.0.0.1:8148 --output=build/graph-preview
```

Baseline harness is at f145d3b. Compare on the same device, model cache, data and provider with the [paired results](ORCHESTRATION_BENCHMARKS.md). For production supply the actual HTTPS backend URL. This preview targets loopback.

For current verification see the [correction report](ORCHESTRATION_CORRECTION_REPORT.md).

## Initial results at e13b858

Subsets overlap. Times for Python subsets sum the JUnit case durations. The opt-in integration test uses real cached embeddings. The separate Flutter HTTP smoke uses a session key double and the real backend, bypassing device persistence. No automated browser click-through was performed.

| Check | Total | Passed | Failed | Skipped | Seconds |
|---|---:|---:|---:|---:|---:|
| Full Python with reviewed integration |456|456|0|0|61.34|
| Graph-specific |23|23|0|0|1.082|
| Correction budget, controls, stale state and target |7|7|0|0|0.225|
| Failure persistence and invalid impact |2|2|0|0|0.092|
| Generation and grounding |24|24|0|0|0.289|
| Formulation |45|45|0|0|0.424|
| Nutrition coverage |25|25|0|0|1.182|
| RAG, evaluation and workflow |65|65|0|0|7.155|
| Reviewed model integration |80|80|0|0|35.839|
| Retrieval safety |18|18|0|0|unrecorded|
| Simulated probes |10|10|0|0|2.73|
| Flutter |46|46|0|0|~7|
| Flutter HTTP |1|1|0|0|~13|
| Flutter analysis |1|1|0|0|11.4|
| Flutter web release |1|1|0|0|39.3|

## Scenario coverage

- T01–07. Parameterized eligible profiles exercise both species, protein, energy, sugar, combined targets and milk omission with independent formula checks.
- T08–12. Impossible targets, nutrition coverage tests, invalid model bypass, missing diagnosis probe and retrieval safety cases.
- T13–18. Generation validation, citation tampering, numeric and qualification preservation, duplicate checks and the untrusted-text routing test. These checks cannot establish arbitrary prompt-injection immunity.
- T19–24. Critic budget fixtures, retrieval failure, offline provider, citation metadata and snapshot mismatch tests.
- T25–30. Repeatability, concurrent species, recursion guard, legacy report fixtures, report export and ordered event checks.
- T31–36. Live replay, reviewed integration, exhausted budget, stale output clearing, invalid target and Flutter HTTP preflight through history reload. Widget rendering is tested separately.

## Failure demonstrations

[Full structured events](../benchmarks/orchestration/probes.json) come from injected search and provider responses with the actual graph and recipe engine. Each line below condenses one case. The two isolated requests ran in parallel with distinct IDs.

| Case | Execution | Outcome |
|---|---|---|
| success | Profile → Retrieval → Chemistry → Recipe → Critic → Impact | report_ready |
| insufficient | Profile → Retrieval missing diagnosis | insufficient_data |
| corrected | Profile → Retrieval → Chemistry blocked → Critic request → Chemistry corrected → Recipe → Critic → Impact | report_ready |
| exhausted | Profile → Retrieval → Chemistry blocked → Critic request → Chemistry blocked → Critic stop | generation_failed |
| impossible | Profile → Retrieval → Chemistry → Recipe empty → Critic rejected → Impact blocked | insufficient_data |
| citation | Invented ID rejected twice, Critic stops before Recipe | generation_failed |
| outage | Provider failed once, Critic stops before Recipe | generation_failed |
| retrieval failure | Profile → Retrieval exception | retrieval_failed |
| isolated spirulina and chlorella | Six events each, separate request state | both report_ready |

The individual Recipe control-repair test also verifies a single screen call and regenerated matched controls. No human panel data is used.
