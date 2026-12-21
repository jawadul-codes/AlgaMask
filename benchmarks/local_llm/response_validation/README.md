# Ollama response validation review

Reviewed commit f86f8f3f48dd5c56eec908ec1467462dbeec3d10 on main. The [older study](../../../docs/LOCAL_LLM_RESULTS.md) compares the original text-copying provider with identifier selection. Its unequal samples and two legacy runs are preserved. Here both model versions use the same identifier-selection prompt and options. The intervening changes are response checks and a second identity probe.

## Reproduction and corrections

The baseline on this checkout was 31 passed and one live test skipped for test_local_llm.py in 7.92 s. The default backend suite passed 476 and skipped 81 in 67.07 s. These skips were 80 real retrieval cases and one live Ollama case. The independent review reported 472 and 82. We did not change discovery to reproduce those counts.

Four new wire regressions failed before production edits in 4.67 s. They exercise HTTP-success payloads with the existing graph fixture. Each now blocks after one attempt, without claims, recipes or exposed provider text.

|Probe|Before and cause|After|
|---|---|---|
|Valid selection plus error|Complete because the envelope ignored errors|Any error key stops processing before selection, including empty or malformed values|
|done_reason error|Complete because only length was special-cased|Only a normal stop or omitted reason with boolean done true passes. Length retains capacity semantics|
|User message|Complete because only content was inspected|Only explicit assistant messages with nonblank text pass|
|10 to the power 400 decoded tokens|Internal failure converting an unbounded count to floating point|Strict bounded validation classifies invalid telemetry as INVALID_PROVIDER_RESPONSE|

[Provider rules](../../../docs/LOCAL_LLM.md#provider-response-contract) also cover duplicate wire keys, short reads, identity checks, telemetry and retry limits. The wire suite injects faults. Real measurements below do not use simulated inference. Provider rejections are terminal even following a correctable draft. Selection validity, the independent Critic, original request integrity and EvidenceSeal remain separate checks.

## Matched results

[Summary](comparison.json) and [per-run measurements](measurements.jsonl) contain three blocks. Each starts with configuration and ten unchanged scenarios, then sequence zero and 30 subsequent requests in the same order. Nutrition hashes cover the entire sorted JSON object. Comparisons were made on the original objects before compact export. The tool rejects mismatched sample counts in matched mode and checks scenario definitions, evidence ID order, dataset, index, model tag and digest.

|Measure|Extractive|Before fix|After fix|
|---|---:|---:|---:|
|Validated on first attempt|31/31|31/31|31/31|
|Initial Chemistry / screening (s)|0.001 / 2.186|27.853 / 32.797|10.773 / 13.315|
|Warm Chemistry median / P95 (s)|0.00107 / 0.00130|1.895 / 5.787|1.890 / 5.773|
|Warm screening median / P95 (s)|0.518 / 2.149|3.728 / 7.170|3.793 / 7.225|
|Peak Python working set (MiB)|771.66|775.44|776.16|
|Median prompt / decoded tokens|n/a|1067.5 / 45|1067.5 / 45|
|Median decode tokens/s|n/a|28.92|28.72|
|Generation attempts / search queries|31 / 235|31 / 235|31 / 235|
|Corrections / timeouts / provider failures|0 / 0 / 0|0 / 0 / 0|0 / 0 / 0|
|Ready / legitimate no match|28 / 3|28 / 3|28 / 3|
|Recipe IDs, nutrition and final status equal to reference|31/31|31/31|31/31|

Warm screening median increased 64.5 ms (1.7%). The additional discovery call took a median 5.18 ms across all fixed runs. This sample cannot attribute the entire difference to validation. There were no live corrections so recovery rate is undefined. The initial model loads differed substantially (21.96 vs 5.18 s). Each model was unloaded before its series and retained between calls, but driver and OS caches were not flushed. We ran before, extractive and after sequentially. Other system activity was not controlled. Do not infer a cold-start improvement. P95 uses nearest rank. Timing includes failed attempts if present, excludes retrieval initialization, database writes and HTTP client overhead outside the graph.

All 31 paired model selections were identical and included the masking limitation. Exact wording and citations were validated. This is fidelity, not a relevance or scientific accuracy score. In the ten distinct scenarios, the six blend cases used a spirulina diagnosis and a wheat-bread blend intervention. These are indirect comparisons. The other four scenarios used bar evidence matching the requested algae. None establishes sensory efficacy or food safety.

Windows 11 Pro, i5-8400, 16 GiB RAM, GTX 1650 SUPER 4 GiB, Python 3.13.6, Ollama 0.40.25, llama3.2:latest 3.2B Q4_K_M. Digest a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72. Context 5120, output budget 256, seed 42, temperature 0, keep-alive 5m. Both used Torch MiniLM, FAISS/BM25 and auto reranking, rc.12 and dev.11. See the measurement headers for the dataset hash and requests.

## Verification and limits

**PARTIAL overall.** All four fixes passed. Live n8n integration was blocked. No n8n CLI or project-local installation was present, Docker was unavailable and the local n8n health endpoint refused connections. The JavaScript tests exercised polling, retries, terminal errors and payload handling in isolation. Live n8n latency, failure recovery, duplicate prevention and saved-report delivery remain unverified. No automation files were changed.

|Run|Passed|Failed|Skipped|Time|
|---|---:|---:|---:|---:|
|Backend with reviewed retrieval|565|0|2|107.33 s|
|Local provider and response tests with live API enabled|41|0|0|27.84 s|
|Private Ollama lifecycle|1|0|0|150.85 s|
|Retrieval safety|18|0|0|unavailable|
|Flutter|46|0|0|13.93 s|
|n8n JavaScript|11|0|0|0.31 s|

The two skipped live cases passed separately. The focused suite overlaps the backend suite. The backend includes 80 real retrieval cases, 23 orchestration cases, 32 seal cases, 18 finalization cases, 12 generation failure cases, eight execution cases and two MCP server cases. Both loopback MCP checks exercised all five tools and verified replay, saved run and HTML. Flutter analysis and the release web build passed.

The live test used a separate Ollama process, an ephemeral port, existing weights and isolated SQLite. It verified model unload, restart, missing 1b tag, outage, timeout via a shortened client deadline, impossible protein preflight, independent milk and plant submissions, readiness during generation and duplicate responses of 202 and 200 for one ID. Stopping a test backend worker after sending chat left a pending job that became interrupted after lease expiry. Terminating the private model server during another request produced a stored generation failure. Saved reports remained readable. Digest replacement and malformed responses used wire fixtures. No weights were replaced on disk. A changed tag restored between discovery checks cannot be detected.

## Reproduction on Windows

Start in the fixed repository root with the [cached retrieval assets and local Ollama setup](../../../docs/LOCAL_LLM.md). Use a fresh PowerShell session. Adjust the portable paths for another installation. The lifecycle test expects the latest tag installed and 1b absent. It stops only its private server and test worker. The explicit model unload commands below release the shared local model before measurement.

```powershell
uv sync --frozen --extra dev --extra rag --extra mcp
$py=(Resolve-Path .venv/Scripts/python.exe).Path
$ollama=(Resolve-Path ../ollama/ollama.exe).Path
$env:OLLAMA_MODELS=(Resolve-Path ../ollama-models).Path
$env:OLLAMA_HOST='127.0.0.1:11434'
$env:ALGAMASK_OLLAMA_URL='http://127.0.0.1:11434'
$env:ALGAMASK_GENERATION_MODEL='llama3.2:latest'
$env:ALGAMASK_EMBEDDING_BACKEND='torch'
$env:ALGAMASK_RETRIEVAL_POLICY='auto'
$env:ALGAMASK_GENERATION_PROVIDER='extractive'
$env:ALGAMASK_MODE='mock'
$out=New-Item -ItemType Directory (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$env:ALGAMASK_RUN_DB="$out/test.sqlite3"
& $ollama list
git archive --format=zip -o "$out/before.zip" f86f8f3
Expand-Archive "$out/before.zip" "$out/before"
Push-Location "$out/before"
$env:PYTHONPATH="$PWD/services"
& $py -m pytest -q tests/algamask/test_local_llm.py
& $py -m pytest -q
Pop-Location
Copy-Item tests/algamask/test_ollama_response.py "$out/before/tests/algamask/"
Push-Location "$out/before"
# Expect four failures on the original provider.
& $py -m pytest -q tests/algamask/test_ollama_response.py -k review_regressions
$env:ALGAMASK_GENERATION_PROVIDER='ollama'
& $ollama stop llama3.2:latest
Start-Sleep 3
& $py tools/benchmark_local_llm.py "$out/b.jsonl"
Pop-Location
$env:PYTHONPATH="$PWD/services"
$env:ALGAMASK_GENERATION_PROVIDER='extractive'
& $py tools/benchmark_local_llm.py "$out/a.jsonl"
$env:ALGAMASK_GENERATION_PROVIDER='ollama'
& $ollama stop llama3.2:latest
Start-Sleep 3
& $py tools/benchmark_local_llm.py "$out/c.jsonl"
& $py tools/compare_local_llm.py --matched --measurements "$out/measurements.jsonl" "$out/a.jsonl" "$out/b.jsonl" "$out/c.jsonl" > "$out/comparison.json"
$env:ALGAMASK_GENERATION_PROVIDER='extractive'
$env:ALGAMASK_TEST_REVIEWED_RAG='1'
& $py -m pytest -q
& $py tools/evaluate_rag_safety.py --report "$out/safety.json"
& $py tools/check_mcp.py
& $ollama stop llama3.2:latest
$env:ALGAMASK_TEST_OLLAMA_EXE=$ollama
& $py -m pytest -q -s tests/algamask/test_ollama_lifecycle.py
Remove-Item Env:ALGAMASK_TEST_OLLAMA_EXE
$env:ALGAMASK_TEST_LOCAL_LLM='1'
& $py tools/check_mcp.py
& $py -m pytest -q tests/algamask/test_local_llm.py tests/algamask/test_ollama_response.py
node --test automation/n8n/tests/workflow.test.cjs
Push-Location apps/flutter
flutter test --no-pub
flutter analyze --no-pub
flutter build web --release --no-pub --no-wasm-dry-run
Pop-Location
```
