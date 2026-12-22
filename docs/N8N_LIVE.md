# Live n8n verification

Use a disposable copy of the runtime. The harness sends real requests, including intentionally malformed bodies, to the authenticated local webhook. It creates a temporary backend database and starts FastAPI itself. Leave the backend port free. Never target a shared n8n environment.

## Reproduction from the repository root

Keep the metadata port (N8N_PORT + 11) free as well. Use a new empty folder for each independent build. For a paired run, populate the first folder with the scripts and workflows from d8b7e59. Use the corrected files in the second. Use the same local ONNX assets, Python 3.12, Node 24 and pinned n8n 2.50.17 for both.

```powershell
$env:TEST_N8N_ROOT = "$PWD/var/n8n-review"
$env:N8N_PORT = "5689"
$env:ALGAMASK_API_BASE_URL = "http://127.0.0.1:8156"
New-Item -Type Directory $env:TEST_N8N_ROOT
Copy-Item -Recurse automation/n8n/scripts,automation/n8n/workflows,automation/n8n/.env.example $env:TEST_N8N_ROOT
python "$env:TEST_N8N_ROOT/scripts/runtime.py" start
```

Repeat the first three environment settings in another terminal, then run

```powershell
$env:CHECK_RETENTION = "1"
$env:UV_PROJECT_ENVIRONMENT = 'var/reviewpull'
uv run --locked --python 3.12 --extra rag-onnx --extra dev --extra mcp python -u automation/n8n/tests/live.py
```

The runner reads the disposable webhook key from the generated configuration. Do not override the key externally. Output columns give scenario, HTTP status, automation status, scientific status, error code, retries, polls, client elapsed ms, summed backend middleware ms and presence of a stackTrace marker. Backend timings exclude network transport and body streaming. Concurrent requests share the timing buffer, so exclude those lines from timing analysis. Compare the first screening separately from six new warm runs. For six observations nearest-rank p95 is the maximum. The difference between client and backend timings includes loopback and transport overhead.

The middleware injects HTTP faults for missing reports, health gateway errors, throttling, storage and retrieval failures. The pending test wraps a completed submission in a synthetic 202 and follows the real job lookup. These exercise real n8n routing with controlled backend responses. The ordinary screening, replay, concurrent submissions and authenticated requests use the actual FastAPI routes. Stop n8n and use the same runtime directory with the serve command to check restart persistence without importing again.

## Recorded results

**Live verification passed for the scenarios below.** See [sanitized measurements](../benchmarks/automation/webhook.json), [paired node checks](../benchmarks/automation/corrections.json) and the [99-case matrix](N8N_ACCEPTANCE.md). The baseline used the original export, with the same f86f8f3 backend and ONNX configuration as the corrected run. The original backend-only baseline.json remains unchanged.

| Check | Earlier export | Corrected export |
|---|---|---|
| A01–05, A09 | Started, editor HTTP 200, imported, published and reached FastAPI | Same, using isolated configured ports |
| A08 | No independent restart trial | Restarted with serve and no reimport. Fifty receipts remained. The published workflow returned 200 after three polls and one retry. |
| B01 | 502 on valid input | 200 report_ready with verified HTML |
| B02, B03 | 403 each | 403 each |
| B04–06, B09–10 | 422 | 422 |
| B07, B08 | 422 malformed JSON, 404 GET | Same |
| B11, B12 | 413 with declared length, 415 wrong media type | Same. The separate missing-length Unicode probe now also returns 413. |
| Warm completion and report verification | 0/6 | 6/6 |
| Duplicate pair | Neither request completed | Two completed responses, one shared run ID |
| Replay and changed inputs | First submission failed | Identical ID on replay, changed input rejected with 409 |
| Simulated pending through real transport | Failed before screening | Completed after one poll |
| Missing report | Failed before screening | Partial result, screening stayed report_ready |
| Gateway and throttling | Failed after retry | Both recovered with one retry each |
| Repeated gateway failure | 503 after two retries | Same, next healthy request completed |
| Missing history IDs before retention exercise | 13 | 0 of 28 |

The first valid request took 5,422 ms including 4,684.2 ms in backend middleware. Six independent warm requests measured 2,424.8 ms median and 2,680.1 ms p95. Backend sums measured 1,977.1 and 2,025.7 ms. Per-request differences measured 458.65 and 654.4 ms. The baseline failed before screening, so its shorter response times cannot establish a performance regression or improvement. Timings exclude n8n installation and startup.

The original HTTP text nodes returned data while the inspector read body. Each HTTP node now sets the output property explicitly. An intermediate trial during startup returned two 502s before subsequent successes. Wait for publication and editor readiness before running the smoke test. Static history lost alternating IDs even with concurrency limited. The final local receipt writer uses an independent SQLite transaction for each execution. The harness checked 28 IDs including concurrent requests and then submitted 51 invalid envelopes to confirm the newest 50 persisted. The corrected startup, webhook and restart logs and export did not contain either generated secret. No response contained a stackTrace marker.

For the restart check stop the isolated runtime, restart using serve with the same environment, set CHECK_RESTART=1 and repeat the live.py command. The middleware injects 202, then 429 with a four-second delay, then a running state before allowing the real completed job lookup. This checks Dispatch pairing across waits. No test killed a live job during a wait. The exact 120-second edge, 40-poll cap, 60-second delay, HTTP dates and chunked header cases used a simulated clock or node inputs. The optional live Ollama test had no installed model. No remote services or user experiment databases were used for screening.

Backend verification used 556 passing tests with one optional skip, including 80 reviewed retrieval cases. Five MCP tools passed a live smoke check. All 46 Flutter tests passed, analysis was clean and web release compilation succeeded. The JavaScript suite passed 28 tests. The original 11 tests passed before correction despite the seven independently reproduced defects. The receipt concurrency test also passed.
