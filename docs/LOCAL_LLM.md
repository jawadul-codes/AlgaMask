# Local evidence selection

## Inspection of d8b7e59

|Capability|Existing implementation|Gap and risk|Change to verify|
|---|---|---|---|
|01 Readiness|Tags before inference|Health cannot distinguish a missing model from a stopped server|Probe tags and resident models separately|
|02 Llama 3.2|Local HTTP chat, default latest|Mutable tags and unchecked configuration|Restrict application settings, verify digest and response identity|
|03 Selection|Copy entire notes into JSON|Copying can change quantities or omit caveats|Constrain IDs by evidence group and reconstruct exact notes|
|04 Graph|Six roles, sealed rows, independent Critic|Generic Chemistry summary hides which method ran|Expose provider, model and validated count in existing event|
|05 Recovery|One Critic correction|Malformed transport can look like an internal error|Separate infrastructure failures from invalid selections|
|06 Performance|8192 context, 1800 output, seed 42, temperature zero|Long answers and repeated copies|Measure original vs compact schema, keep retrieval unchanged|
|07 Provenance|Digest, prompt hash and attempts persisted|No per-response timings|Whitelist Ollama counters and durations in existing JSON|
|08 Evaluation|Offline RAG and simulated providers|No paired model measurements|Run identical scenarios, validate citations and compare recipes and nutrition|

## Data flow

```mermaid
flowchart TD
  R[Experiment request] --> P[Profile] --> H[Retrieval · BM25 and FAISS with selective reranking]
  H -->|missing required evidence| N[Insufficient data]
  H --> S[EvidenceSeal] --> C[Chemistry]
  C --> E[Extractive]
  C --> O[Loopback Ollama] --> L[Llama 3.2] --> D[Resolve selected IDs]
  D --> V[Validate exact claims and citations]
  E --> V
  S --> V
  V -->|valid| F[Recipe · deterministic formulation and nutrition] --> K[Critic]
  V -->|blocked| K
  S --> K
  K -->|one correctable draft| C
  K -->|one control repair within shared budget| F
  K -->|terminal or exhausted| B[Generation failed]
  K -->|checked| I[Impact] --> A[Final validation]
  B --> A
  N --> A
  A --> Q[(SQLite)] --> T[JSON and HTML reports]
```

The screening request never selects a server or changes model options. Only Chemistry can call Ollama. Preflight, eligibility, dose, exclusions, controls and nutrition stay in Python. The six stages share one correction budget. A blocked draft reaches Critic before Recipe. The original request, retrieved snapshot and final report are checked independently. A technical workflow exception leaves a failed attempt instead of a report.

## Run locally in PowerShell

Use the reviewed dataset and cached embedding and reranker assets described in [local retrieval](LOCAL_RETRIEVAL.md). From the repository root install the locked extras once.

```powershell
uv sync --frozen --extra dev --extra rag --extra mcp
$env:OLLAMA_HOST='127.0.0.1:11434'
$env:OLLAMA_NO_CLOUD='1'
ollama --version
ollama serve
```

Use the official [Windows distribution](https://docs.ollama.com/windows). Skip serve if the loopback service already runs. With the portable distribution, put its directory on your session PATH and set OLLAMA_MODELS to the downloaded model directory before starting the server. In another terminal inspect tags. Only when the model is absent, explicitly run `ollama pull llama3.2:latest` online. The application never pulls models.

```powershell
ollama list
Invoke-RestMethod http://127.0.0.1:11434/api/tags | ConvertTo-Json -Depth 5
$env:ALGAMASK_MODE='development'
$env:ALGAMASK_GENERATION_PROVIDER='ollama'
$env:ALGAMASK_GENERATION_MODEL='llama3.2:latest'
$env:ALGAMASK_OLLAMA_URL='http://127.0.0.1:11434'
$env:ALGAMASK_RUN_DB=Join-Path $env:TEMP ("alga-" + [guid]::NewGuid() + ".sqlite3")
.venv/Scripts/python -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

In a third terminal run the demonstration.

```powershell
$api='http://127.0.0.1:8000'
Invoke-RestMethod "$api/generation/ready"
Invoke-RestMethod "$api/rag/ready"
$body='{"algae":"spirulina","inclusion_pct":7,"serving_g":44,"flavour":"citrus","protein_source":"auto","min_protein_g":8,"max_energy_kcal":150,"exclusions":[]}'
$r=Invoke-RestMethod "$api/runs" -Method Post -ContentType application/json -Body $body
$r.timeline | Format-Table agent,attempt,duration_ms,output_summary
$r.generation | ConvertTo-Json -Depth 6
$r.formulations | Select-Object id,name
$r.impact.nutrition
ollama ps
Invoke-RestMethod "$api/runs/$($r.run_id)"
Start-Process "$api/runs/$($r.run_id)/report"
```

To revert, stop Uvicorn, set `$env:ALGAMASK_GENERATION_PROVIDER='extractive'` and restart. No change to hosted deployment, MCP tools or Flutter settings is necessary. Mock mode bypasses generation. For private local use keep both servers on loopback. Reports persist selected claims, request details and provenance. Local inference does not make an exposed application private.

## Contract and troubleshooting

- The dedicated readiness route never calls chat. [Tags](https://docs.ollama.com/api/tags) identify installed models. [Running models](https://docs.ollama.com/api/ps) identify residency. An installed but unloaded model can accept a request. Some versions omit loading models from the running list, so loading can only be distinguished when explicitly reported. A successful API screening pins the digest for this runtime. `inference_verified` means a validated run with that digest was saved in this process. It is historical, not a guarantee of the next request.
- If disabled, switch from mock to development. If unavailable, check the server and port. If missing, check the exact tag. If degraded, inspect the local service and retry the probe. A changed digest blocks generation. Inspect the replacement before restarting. Supported application tags are latest and local 1b or 3b variants of llama3.2. Unknown provider names fail settings validation. An invalid URL or model reports invalid configuration. Only HTTP on localhost, 127.0.0.1 or [::1] is accepted, with no paths, redirects, credentials or proxies.
- The [chat request](https://docs.ollama.com/api/chat) uses a per-request [JSON schema](https://docs.ollama.com/capabilities/structured-outputs). Each key has an enum of retrieved IDs. One diagnosis and one intervention are required when present, plus CHK-NO-MASK as a separate limitation when retrieved. Selection order follows the retrieved groups. Python rejects missing, extra, duplicate and misplaced selections. It never fills missing fields. The model receives the experiment and compact rows of group, ID, matrix and complete summary. Exact claims and source fields come from the backend. Retrieval and independent validation keep all eight notes.
- Version evidence-selection-v2 uses temperature 0, seed 42, 5120 context, 256 predicted tokens and 5m keep-alive. A conservative input byte bound reserves output and template space. An over-budget input or length cutoff blocks generation. Socket timeouts are 5 s for discovery and 95 s for initial chat including cold loading and 45 s for correction. The discovery and chat byte caps are 1,000,000 and 256,000. Cold starts can exceed the timeout. Warm the model explicitly before a demo, then repeat the real test. No retry occurs for provider, configuration, identity, capacity or transport faults.
- Invalid generated JSON and invalid scientific selections can go through one Critic correction. Two failures end in generation_failed. Inspect generation.failure_code, validation_errors and timeline reason codes. No failed model run switches to extractive. Each completed message can contribute whitelisted inference counters. Durations are nanoseconds in inference, milliseconds in the timeline. The latter includes discovery and validation. Missing counters remain unavailable. The digest comes from discovery, since chat does not attest the weights independently.

## Provider response contract

The adapter uses non-streaming [Ollama chat](https://docs.ollama.com/api/chat).
Treat any [error field](https://docs.ollama.com/api/errors) as a failed operation,
including HTTP 200 with empty, null or malformed error values. Only boolean true
can complete a response. A missing done_reason is tolerated for older envelopes
when all other checks pass. If present it must be stop. Length means capacity
exhaustion. Unknown reasons, cancellation and incomplete completion are terminal.
The message must explicitly identify the assistant, contain nonblank text and
have no tool calls. An omitted role cannot authenticate the speaker.

|Failure|Examples|Action|
|---|---|---|
|PROVIDER_UNAVAILABLE|Error field, unsuccessful stop, HTTP 429 or server failure|Inspect local service and retry manually|
|INVALID_PROVIDER_RESPONSE|Duplicate envelope keys, truncated body, invalid role, malformed inventory or counters|Check local API version and logs|
|MODEL_UNAVAILABLE / MODEL_IDENTITY_CHANGED|Missing tag or HTTP 404, unexpected name, digest mismatch|Inspect local tags and running models before restart|
|MODEL_CAPACITY_EXCEEDED|HTTP 413, length cutoff or input budget|Review evidence size without dropping mandatory groups|
|PROVIDER_TIMEOUT / PROVIDER_CONNECTION_FAILED|Socket timeout, HTTP 408 or 504, refused connection|Check loopback service and loading time|
|INVALID_GENERATED_JSON or invalid selection|Assistant content cannot be parsed or grounded|Critic may authorize one correction|

No raw provider error or generated text is copied into a failure. Discovery
checks the local tag before each attempt and again before accepting a selection.
Digest changes or removal observed across the request block it. These two
observations cannot detect a swap reversed between probes. The new
`previously_verified` field records prior success in this backend runtime,
even while disconnected. `inference_verified` additionally requires a ready
probe matching that digest. Neither field asserts a new inference after an
Ollama restart. Check model_loaded separately. A fresh backend forgets the
in-memory verification but SQLite preserves older reports.

Telemetry is optional. Missing or null counters are unknown. Integer durations
must fit nonnegative signed 64-bit nanoseconds. Prompt and output counts are
bounded by the configured context and prediction budgets. Numeric strings,
bools, fractional counts, negative or nonfinite values fail closed. An optional
rate must be finite and bounded. The stored rate always comes from count and
duration. Zero elapsed time gives an unknown rate. Zero tokens over positive
time gives zero. Counters never influence the evidence or formulation.

## Verification

See [matched measurements and exact reproduction steps](../benchmarks/local_llm/response_validation/README.md).

Use fresh output filenames. These commands assume the repository root, a running Ollama and the cached Torch assets. Set the local test flag only for intentional inference.

```powershell
$env:ALGAMASK_MODE='development'
$env:ALGAMASK_EMBEDDING_BACKEND='torch'
$env:ALGAMASK_GENERATION_PROVIDER='extractive'
$env:ALGAMASK_TEST_REVIEWED_RAG='1'
$env:ALGAMASK_TEST_LOCAL_LLM='0'
.venv/Scripts/python tools/check_mcp.py
.venv/Scripts/python tools/evaluate_rag_safety.py --report var/local-safety.json
.venv/Scripts/python tools/benchmark_local_llm.py var/extractive.jsonl
$env:ALGAMASK_TEST_LOCAL_LLM='1'
$env:ALGAMASK_MODE='mock'
.venv/Scripts/python -m pytest -q
$env:ALGAMASK_MODE='development'
.venv/Scripts/python tools/check_mcp.py
$env:ALGAMASK_GENERATION_PROVIDER='ollama'
ollama stop llama3.2:latest
.venv/Scripts/python tools/benchmark_local_llm.py var/upgraded.jsonl
.venv/Scripts/python tools/compare_local_llm.py var/extractive.jsonl var/original.jsonl var/upgraded.jsonl
$env:ALGAMASK_TEST_LOCAL_LLM='0'
$env:ALGAMASK_GENERATION_PROVIDER='extractive'
```

For the original log, export commit d8b7e59 into a separate plain directory with `git archive` and copy the benchmark script into its tools folder. Use the same dependencies, cached models, dataset and hardware. Run with the original services on PYTHONPATH, generation provider ollama, after unloading the model. Use `--repeats 1` for the shorter original measurement. Copy the resulting original.jsonl to var before comparison. Avoid concurrent benchmark processes. The script measures one initial request then repeated ten-case cycles, without writing experiment history. Peak memory uses the repository's Windows or Linux process counter.

## 40-second demonstration

Show ollama list and generation readiness for five seconds. Submit the citrus request and show the model resident in ollama ps. Spend fifteen seconds on Retrieval, Chemistry and Critic in the timeline. Open the evidence section and compare a selected ID, text and citation with its retrieved record. End with three candidates, the digest, elapsed time and the masking limitation. Prepare a warm server before recording and use the actual timings from that run.
