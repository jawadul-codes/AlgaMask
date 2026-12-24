# Local screening automation

See the [architecture, live demo and recovery guide](../../docs/N8N_DEMO.md) for a timed walkthrough, replay and blocked-request examples, and combined-stack checks.

The n8n workflow runs separately from Flutter and the MCP server. An authenticated POST checks the local development backend and storage, preflights a formulation, submits it once per request ID and reads the saved result. For a queued job it polls the original job ID. The workflow verifies the HTML report only for eligible results. FastAPI remains responsible for scientific screening and nutrition calculations.

## Setup

Use Node 24 with npm, uv and Python 3.12. The launcher installs n8n 2.50.17 under the ignored .local directory. From the repository root in PowerShell, prepare a separate development environment with the cached ONNX models described in the project README.

```powershell
$env:UV_PROJECT_ENVIRONMENT = 'var/reviewpull'
uv sync --locked --python 3.12 --extra dev --extra mcp --extra rag-onnx
$env:ALGAMASK_MODE = 'development'
$env:ALGAMASK_EMBEDDING_BACKEND = 'onnx'
$env:ALGAMASK_GENERATION_PROVIDER = 'extractive'
$env:ALGAMASK_RUN_DB = 'var/n8n-dev.sqlite3'
var/reviewpull/Scripts/python.exe -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

In a second terminal run these commands from the root.

```powershell
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py install
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py start
```

The first launch generates independent local secrets in automation/n8n/.env. You can instead use .env.example as a template with two independent random secrets of at least 24 characters. Protect the encryption key across restarts. The start command imports the header credential and generated workflow, publishes the fixed workflow ID and serves the editor on loopback port 5678. Use provision while stopped to import changes, serve to restart without importing, and status from another terminal to check readiness. Avoid using this launcher against a shared instance. Credentials and databases stay outside the export.

### Check the runner before a live demonstration

After FastAPI and n8n start, run `var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py warm`. This optional authenticated check waits up to 120 seconds for a deliberately infeasible preflight, verifies its receipt and creates no experiment. It adds one local execution receipt. The ordinary `status` command only checks n8n readiness. For Ollama, also warm the model as shown in the demo guide.

## Authenticated request

Replace the placeholder locally. Keep the same request ID for transport retries. Hyphenated UUIDs are case insensitive. If old records contain multiple spellings of the same UUID, review those records before retrying. Other idempotency keys retain their original case. For older browser gateway requests the original spelling was hashed before forwarding. Check history before replaying a pre-upgrade uppercase gateway key. Use JSON numbers or decimal strings for numeric inputs. Booleans and strings with digit separators are rejected before submission. Use a fresh UUID for a new experiment.

```powershell
$headers = @{ 'X-AlgaMask-Key' = '<local webhook secret>' }
$body = @{ request_id = [guid]::NewGuid().ToString()
           formulation = @{ algae = 'spirulina' }
           include_report = $true } | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5678/webhook/algamask/screen -Method Post -ContentType application/json -Headers $headers -Body $body
```

Illustrative response excerpts omit the full result, timestamps and other fields.

```json
[
  {"automation_status":"completed","screening_status":"report_ready","report":{"available":true}},
  {"automation_status":"blocked","screening_status":null,"error_code":"PREFLIGHT_BLOCKED","screening_submitted":false},
  {"automation_status":"pending","error_code":"JOB_POLLING_TIMEOUT","request_id":"<original UUID>","job_id":"<job UUID>","retryable":true},
  {"automation_status":"partial","screening_status":"report_ready","error_code":"REPORT_RETRIEVAL_FAILED","report":{"available":false}}
]
```

Use the launcher rather than importing the raw export alone. It configures the receipt URL at provision time. A completed automation can return insufficient_data or generation_failed. Neither yields a recommendation or report. Compare the screening status independently. A partial result preserves the saved experiment.

## Corrections and policies

| Earlier failure | Current rule |
|---|---|
| Empty report accepted | Check provenance, source-scoped claims, interpretation, timeline and status at submission and reopening. |
| Incomplete recipe accepted | Check IDs, quantities, mass, controls, nutrition keys, record mapping and explicit missing values. No new nutrient estimates are calculated. |
| Failed screening with recipes accepted | Disallow dependent outputs and inconsistent trace paths. |
| Reordered exclusions rejected | Materialize request defaults and compare sorted unique exclusions. Keep targets, mode, species and protein source distinct. |
| Unicode counted in UTF-16 units | Count UTF-8 bytes of compact parsed JSON and check declared length separately. |
| Late job approved | Check the deadline on scheduling, dispatch and receipt. Bound the poll request timeout by remaining milliseconds. |
| Valid 60-second retry refused | Use the larger of the minimum interval and the server delay when the polling budget allows it. |

The parsed envelope limit is 16,384 bytes inclusive. Oversize yields 413. The launcher also sets a 1 MiB n8n transport cap. Parsed JSON loses whitespace and original escapes, so chunked bodies without Content-Length can exceed 16 KiB on the wire while remaining within the parsed limit. A malformed HTTP frame may be rejected before the workflow.

Polling starts at the first 202 response. Wait at least three seconds, dispatch at most 40 polls and stop at 120 seconds inclusive. A valid response to poll 40 may finish before the deadline. A pending response preserves the original IDs. Network errors and HTTP 429, 502 or 504 allow one retry on preflight or submission and two on other requests. A normal running response resets the consecutive attempt count. Integer or HTTP-date Retry-After is honored for polls. Outside polling a delay over 30 seconds returns an error instead of retrying early. Never switch keys on a retry.

| Error | Action |
|---|---|
| INVALID_REQUEST | Check JSON, size, content type, UUID and formulation. |
| SUBMISSION_CONFLICT | Use the original formulation or start a distinct experiment. |
| UNSUPPORTED_RUNTIME, RETRIEVAL_UNAVAILABLE, STORAGE_UNAVAILABLE | Check development mode, cached models and database access. |
| BACKEND_UNAVAILABLE, PREFLIGHT_TIMEOUT, SCREENING_TIMEOUT | Check API port and service readiness. Retry with the original key. |
| PREFLIGHT_BLOCKED | Read the feasibility messages before changing the experiment. |
| INVALID_BACKEND_RESPONSE | Investigate the API contract. The workflow withholds malformed results. |
| SCREENING_FAILED, RESULT_RETRIEVAL_FAILED | Check job history and storage. |
| JOB_POLLING_TIMEOUT | Keep the job ID and resume via an identical submission. |
| REPORT_RETRIEVAL_FAILED | Retrieve the saved report later. |

## Privacy and verification

Keep the service local. Header authentication protects the webhook. Full success, error and manual execution storage and progress saves are disabled. The launcher runs a loopback-only receipt endpoint on N8N_PORT + 11 (5689 by default). It uses the same header credential. Provision through the launcher so the export targets the correct local port. Keep both ports private and stop n8n with the launcher. The workflow writes only selected metadata before responding. SQLite in .local/receipts.sqlite3 retains 50 records, deduplicated by execution ID. If the recorder fails, history_recorded is false and the scientific result is preserved. This replaces workflow static data, which lost alternating entries during live tests. Old static history is not migrated. Use scripts/history.py to inspect the local records. Avoid logging headers, payloads or the .env file.

```powershell
var/reviewpull/Scripts/python.exe automation/n8n/workflows/build.py
node --test automation/n8n/tests/*.test.cjs
node automation/n8n/tests/compare.cjs
var/reviewpull/Scripts/python.exe automation/n8n/tests/receipts.py
var/reviewpull/Scripts/python.exe automation/n8n/tests/acceptance_api.py
$env:ALGAMASK_TEST_REVIEWED_RAG='1'
$env:ALGAMASK_EMBEDDING_BACKEND='onnx'
$env:HF_HUB_OFFLINE='1'
var/reviewpull/Scripts/python.exe -m pytest -q
var/reviewpull/Scripts/python.exe tools/check_mcp.py
Set-Location apps/flutter
flutter test --no-pub
flutter analyze --no-pub
flutter build web --release --no-pub --no-wasm-dry-run
```

The [paired simulation](../../benchmarks/automation/corrections.json) compares the original d8b7e59 export with regenerated nodes using identical inputs. Three invalid scientific responses were previously accepted and all three now fail. Reordered exclusions now pass. The three normal status controls still complete. [Acceptance cases](../../docs/N8N_ACCEPTANCE.md) distinguish API checks from simulated workflow tests. See [live execution and limitations](../../docs/N8N_LIVE.md) for transport evidence.
