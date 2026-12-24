# Demonstrate automated screening

An authenticated caller can submit a formulation once, recover its saved result after a network interruption and check that a report is available. A successful screen is computational evidence. Taste, safety and production feasibility still need independent evaluation.

## Service boundaries

```mermaid
flowchart LR
  Caller -->|Header plus request ID| Hook[n8n webhook]
  Hook -->|Preflight and keyed submission| API[FastAPI]
  API --> Graph[LangGraph screening]
  Graph --> RAG[Reviewed evidence]
  Graph -. optional selection .-> LLM[Local Ollama]
  API --> Runs[(Run store)]
  Hook --> Receipts[(Local execution metadata)]
  Client[MCP client] --> MCP[MCP server]
  MCP --> Runs
  MCP --> Graph
```

n8n handles delivery, validation and retries. LangGraph coordinates the scientific stages inside the screening service. The combined test submits through the webhook and separately uses MCP to replay and reopen the same experiment. For this test leave the optional screening gateway disabled. Routing the worker back into the gateway would recurse.

## Workflow decisions

```mermaid
flowchart TD
  A[Authenticated POST] --> B{Valid envelope?}
  B -->|No| Reject[Reject before screening]
  B -->|Yes| C[Check development service and storage]
  C --> D{Preflight feasible?}
  D -->|No| Block[Return blocked with reasons]
  D -->|Yes| E[Submit with original key]
  E -->|202| F[Wait and read job]
  F -->|Running within budget| F
  F -->|Budget exhausted| Pending[Return pending with IDs]
  F -->|Finished| G[Read and verify saved result]
  E -->|Finished| G
  E -->|Changed payload on existing key| Conflict[Return conflict]
  G -->|Report ready and requested| H{HTML verified?}
  H -->|Yes| Done[Completed]
  H -->|No| Partial[Partial with saved run ID]
  G -->|No report expected| Status[Preserve scientific status]
```

This shows the main decisions. The [retry policy](../automation/n8n/README.md#corrections-and-policies) also applies to transient failures. Inspect both automation and screening status before presenting a result.

## Prepare before the demo

Follow [setup](../automation/n8n/README.md#setup) in two PowerShell terminals from the repository root. Use a disposable database. With n8n stopped, the first command below imports credentials, imports the workflow and publishes it. The second starts the published workflow. Skip both if you already used `start`.

```powershell
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py provision
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py serve
```

In a third terminal, prepare the following helper. Keep credential values out of slides, screen recordings and shell history.

```powershell
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py status
var/reviewpull/Scripts/python.exe automation/n8n/scripts/runtime.py warm
$config = Get-Content automation/n8n/.env -Raw | ConvertFrom-StringData
$headers = @{ 'X-AlgaMask-Key' = $config.ALGAMASK_WEBHOOK_SECRET }
function Invoke-AlgaScreen([string]$RequestId, [hashtable]$Brief) {
    $body = @{request_id=$RequestId; formulation=$Brief; include_report=$true} | ConvertTo-Json -Depth 8
    Invoke-RestMethod -Uri 'http://127.0.0.1:5678/webhook/algamask/screen' -Method Post -Headers $headers -Body $body -ContentType 'application/json' -SkipHttpErrorCheck
}
$id = [guid]::NewGuid().ToString()
$brief = @{algae='spirulina'; inclusion_pct=7; serving_g=44; flavour='citrus'; min_protein_g=8; max_energy_kcal=150}
$first = Invoke-AlgaScreen $id $brief
$first | Format-List automation_status,screening_status,run_id,error_code
```

Use PowerShell 7 for `-SkipHttpErrorCheck`. Wait for a completed, report-ready run before the timed presentation. A cold model load can exceed the demo window.

## 40-second presentation

1. **0–10 seconds** Show the 18-node workflow in the local editor and the prepared brief. Explain that preflight checks feasibility before a screen starts.
2. **10–20 seconds** Show the saved run ID and report availability. Describe the result as an experimental comparison.
3. **20–30 seconds** Replay the identical submission. Show the matching ID.
4. **30–40 seconds** Request 50 g of protein in a 44 g bar. Show the blocked status and that screening was never submitted.

```powershell
$again = Invoke-AlgaScreen $id $brief
if (!$first.run_id -or $first.run_id -ne $again.run_id) { throw 'Replay did not confirm the original run' }
$again | Format-List run_id,screening_status,@{Name='ReportAvailable';Expression={$_.report.available}}
$blocked = Invoke-AlgaScreen ([guid]::NewGuid().ToString()) @{min_protein_g=50; serving_g=44}
$blocked | Format-List automation_status,error_code,screening_submitted
var/reviewpull/Scripts/python.exe automation/n8n/scripts/history.py
```

The history command reads local metadata receipts. Full execution payloads are disabled. Stop each foreground service with Ctrl+C and close the credential terminal after the demo.

## Recovery and combined verification

- **401 or 403** Check the header against the disposable instance's own configuration. After rotating a key, stop n8n and provision again.
- **404 at the webhook** Confirm the workflow is published and use the production webhook path on loopback, not the editor's temporary test URL.
- **Backend unavailable** Restore FastAPI on the configured port. Check `/health`, `/storage/ready` and `/rag/ready`. Retry the identical body and ID.
- **Pending or partial** Keep the original IDs. Check the saved job or report before considering a new experiment.
- **Combined check fails** Verify Ollama's model identity, shared database path and independent MCP listener. A successful extractive demo alone cannot establish model inference.

Run [isolated acceptance](N8N_LIVE.md) separately. Its harness starts its own backend. For the combined check use the setup environment in both API and MCP terminals, then set the following **before** starting either service. Use the same new database path in both terminals.

```powershell
$env:ALGAMASK_RUN_DB = "$PWD/var/demo-combined.sqlite3"
$env:ALGAMASK_GENERATION_PROVIDER = 'ollama'
$env:ALGAMASK_GENERATION_MODEL = 'llama3.2:latest'
ollama list
# Warm the same context used by AlgaMask before the timed test.
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:11434/api/generate -ContentType application/json -Body '{"model":"llama3.2:latest","keep_alive":"15m","stream":false,"options":{"num_ctx":5120}}' -TimeoutSec 600 | Select-Object model,done
ollama ps
# Terminal A
var/reviewpull/Scripts/python.exe -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
# Terminal B
var/reviewpull/Scripts/python.exe -m algamask.mcp_server
# Terminal C, with local n8n active on 5678
var/reviewpull/Scripts/python.exe tools/check_combined_stack.py
```

Use [the model setup guide](LOCAL_LLM.md) if the model is missing. Require the final PASS line. The check verifies real inference counters, cited claims, six roles, replay consistency and report identity. It writes a real local experiment. Never point it at shared data.

## Verification on 3763850

**PASS for local automation and combined screening.** A disposable n8n 2.50.17 instance served one published workflow on loopback. The acceptance harness and combined services used port 8000 sequentially with separate databases. No production endpoint was exercised.

| Check | Observed result |
|---|---|
| Editor and access | Editor HTTP 200. Missing and invalid keys returned 403. Malformed JSON returned 422. |
| Duplicate handling | Replay preserved the run ID, concurrent duplicates returned one result, changed input returned 409. |
| Controlled failures | An injected unavailable backend returned 503 after two retries. The next healthy request completed. A missing report preserved the saved result as partial. |
| Execution receipts | 28 receipts with zero missing execution IDs before the retention exercise. The newest 50 were retained. |
| Extractive timing | First request 3,713.4 ms. Six warm requests had a median of 2,470.45 ms and a maximum of 2,561.7 ms. |
| Combined stack | All five MCP tools passed. The webhook completed in 7.73 seconds with three candidates. The checker verified inference, citation text, six roles, matching saved results and the report ID. |
| Demo commands | A separate submission and replay returned the same ID and an available report. A 50 g protein minimum in a 44 g serving returned PREFLIGHT_BLOCKED without submission. |

The first real model test failed during a cold context reload at the 45-second client timeout. Warming llama3.2:latest (digest prefix a80c4f17acd5) with the application's 5,120-token context resolved it. The opt-in real screening test then passed. Allow startup time before the demonstration. These timings exclude installation and model loading.

Local verification logs reside under `var/member1-live/` in `live.log`, `warm.log` and `combined.log`. Keep that directory private because it also contains credentials and local databases.
