# Original n8n acceptance matrix

The original AlgaMask automation assignment (aaa.txt, A01 through H12) defines these 99 cases. Expected results are condensed. The before column covers d8b7e59 exported Code nodes. A dash means no separate earlier measurement. The current backend at f86f8f3 was exercised independently. Passing one layer does not certify the other layers.
Additional defect probes are separate from the original cases. See [before/after boundary and scientific checks](../benchmarks/automation/corrections.json), [API checks](../automation/n8n/tests/acceptance_api.py), [exported workflow checks](../automation/n8n/tests/workflow.test.cjs), [extra probes](../automation/n8n/tests/acceptance.test.cjs) and [deadline checks](../automation/n8n/tests/reliability.test.cjs).


- API uses real local FastAPI in-process with cached ONNX and disposable SQLite via python automation/n8n/tests/acceptance_api.py. Set PYTHONPATH to services and the repository root. C13 substitutes a missing family. E05 submits twice concurrently. F08–F10 compare saved JSON against the submitted result.
- JS uses node --test automation/n8n/tests/workflow.test.cjs with simulated node inputs. JS-extra uses acceptance.test.cjs in the same directory. E03 checks the same key and pending-job recovery path. B11 here covers oversized ASCII. D09 here checks the timeout branch. Additional boundary cases are separate.
- Python test names refer to tests/algamask. H10 covers the complete ONNX run with ALGAMASK_TEST_REVIEWED_RAG=1. The optional Ollama test was skipped. H12 covers widget tests, static analysis and release compilation.
- Live means the local n8n runtime. The live run confirms startup, publication, authentication, normal screening, waits, replay, conflict, report failures and restart. Other cases use the specific layers listed below. Where a scenario is exercised at several layers this table identifies the specific evidence used. No pass count across layers represents live workflow coverage.

|ID|Original scenario|Expected|Before|After / status|Method or evidence|
|---|---|---|---|---|---|
|A01|n8n starts successfully.|Start|Pass|Pass|Live A01 in N8N_LIVE.md and webhook.json|
|A02|n8n editor becomes locally accessible.|Editor opens|Pass|Pass|Live A02 in N8N_LIVE.md and webhook.json|
|A03|Workflow JSON imports successfully.|Import workflow|Pass|Pass|Live A03 in N8N_LIVE.md and webhook.json|
|A04|Workflow activates or publishes successfully.|Publish|Pass|Pass|Live A04 in N8N_LIVE.md and webhook.json|
|A05|n8n can reach FastAPI.|Connect to API|Pass|Pass|Live A05 in N8N_LIVE.md and webhook.json|
|A06|Backend health endpoint responds.|Healthy|—|PASS ok|API|
|A07|Retrieval readiness is correctly recognized.|Detect readiness|—|PASS 200|API|
|A08|Persistent workflow survives service restart.|Retain workflow|Unmeasured|Pass|Live A08 in N8N_LIVE.md and webhook.json|
|A09|Environment configuration loads correctly.|Load settings|Pass|Pass|Live A09 in N8N_LIVE.md and webhook.json|
|A10|Exported workflow contains no real credentials.|No embedded keys|—|Pass|JS export inspection|
|B01|Valid authenticated webhook request.|Screen|Fail 502|Pass|Live B01 in N8N_LIVE.md and webhook.json|
|B02|Missing authentication header.|Deny|Pass|Pass|Live B02 in N8N_LIVE.md and webhook.json|
|B03|Invalid authentication header.|Deny|Pass|Pass|Live B03 in N8N_LIVE.md and webhook.json|
|B04|Missing request_id.|Reject|Pass|Pass|JS|
|B05|Invalid request_id format.|Reject|Pass|Pass|JS|
|B06|Missing formulation object.|Reject|Pass|Pass|JS|
|B07|Invalid JSON.|Reject|Pass|Pass|Live B07 in N8N_LIVE.md and webhook.json|
|B08|Unsupported HTTP method.|Reject|Pass|Pass|Live B08 in N8N_LIVE.md and webhook.json|
|B09|Unsupported automation envelope fields.|Reject|Pass|Pass|JS|
|B10|Attempt to override internal API destination.|Reject|Pass|Pass|JS|
|B11|Excessively large request body.|Reject|Fail on UTF-8 size|Pass|JS + corrections.json|
|B12|Wrong content type.|Reject|Pass|Pass|JS|
|C01|Standard spirulina experiment.|Eligible|—|PASS True|API|
|C02|Standard chlorella experiment.|Eligible|—|PASS True|API|
|C03|Valid blend experiment where supported.|Eligible|—|PASS True|API|
|C04|High-protein experiment.|Eligible at 12 g|—|PASS True|API|
|C05|Low-calorie experiment.|Eligible at 170 kcal|—|PASS True|API|
|C06|Low-sugar experiment.|Eligible at 9 g|—|PASS True|API|
|C07|Ingredient exclusions.|Eligible preferences|—|PASS True|API|
|C08|Multiple simultaneous constraints.|Eligible combined|—|PASS True|API|
|C09|Impossible protein target.|Block 50 g|—|PASS False|API|
|C10|Invalid serving size.|422|—|PASS 422|API|
|C11|Invalid algae inclusion.|422|—|PASS 422|API|
|C12|Unsupported flavour.|422|—|PASS 422|API|
|C13|Missing required scientific evidence.|Block|—|PASS False|API + injected empty evidence|
|C14|Preflight timeout.|Bound retries|Pass|Pass|JS|
|C15|Blocked preflight prevents screening submission.|Stop before submission|Pass|Pass|JS|
|D01|Successful screening.|Ready|—|PASS report_ready|API|
|D02|Valid no-match outcome.|No recipes|Pass|Pass|test_no_match_and_repeatability + corrections.json|
|D03|Insufficient scientific evidence.|Withhold|Pass|Pass|JS status routing only|
|D04|Controlled generation failure.|Withhold|Pass|Pass|JS status routing only|
|D05|Queued experiment.|Poll|Pass|Pass|JS|
|D06|Running experiment.|Poll|Pass|Pass|JS|
|D07|Completed experiment.|Load result|Pass|Pass|JS|
|D08|Failed experiment.|Stop|Pass|Pass|JS|
|D09|Job polling timeout.|Return pending|Fail on late completion|Pass|JS + corrections.json|
|D10|Missing job identifier.|Reject|Pass|Pass|JS|
|D11|Invalid backend response.|Reject|Fail on empty ready|Pass|JS-extra + corrections.json|
|D12|Original formulation constraints preserved.|Same request|—|PASS request equal=True|API|
|D13|Ingredient quantities preserved.|Same ingredients|—|PASS formulations equal=True|API|
|D14|Estimated nutrition preserved.|Same nutrition|—|PASS nutrition comparison|API|
|D15|Six-agent execution trace preserved.|Six stages|—|PASS 6|API|
|E01|Identical request_id and identical payload.|Same ID|—|PASS same ID|API|
|E02|Identical request_id and different payload.|409|—|PASS 409|API|
|E03|Network timeout after backend submission.|Recover same key|Pass|Pass|JS-extra|
|E04|Repeated webhook delivery.|Single history row|—|PASS 1|API (same key replay only)|
|E05|Concurrent identical webhook requests.|One job|—|PASS [200, 202]|API|
|E06|Different request IDs with identical formulations.|Two IDs|—|PASS 2|API|
|E07|Retry after successful screening.|Reuse run|—|PASS same ID|API|
|E08|Retry after failed scientific execution.|No rerun|Pass|Pass|JS|
|F01|Successful saved run retrieval.|Exact roundtrip|—|PASS True|API|
|F02|Successful HTML report retrieval.|HTML 200|—|PASS 200|API|
|F03|Report retrieval disabled by caller.|No report stage|Pass|Pass|JS status routing only|
|F04|Missing report.|Partial|Pass|Pass|JS|
|F05|Report retrieval timeout.|Partial|Pass|Pass|JS|
|F06|Report retrieval failure after successful screening.|Retain result|Pass|Pass|JS|
|F07|Correct report associated with original run ID.|Match ID|—|PASS True|API|
|F08|Scientific source references preserved.|Same sources|—|PASS evidence equal=True|API|
|F09|Scientific limitations preserved.|Same caveats|—|PASS limitations equal=True|API|
|F10|Scientific interpretation consistency preserved.|Same interpretation|—|PASS interpretation equal=True|API|
|F11|Invalid report content type.|Partial|Pass|Pass|JS|
|F12|Existing experiment history remains readable.|Old run present|—|PASS history lookup|API|
|G01|Backend unavailable.|Bounded failure|Pass|Pass|JS-extra|
|G02|Retrieval service unavailable.|Stop|Pass|Pass|JS|
|G03|Storage unavailable.|Stop|Pass|Pass|JS|
|G04|Temporary gateway failure.|Retry|Pass|Pass|JS|
|G05|HTTP 429 response.|Honor delay|Fail on 60 s delay|Pass|JS + corrections.json|
|G06|HTTP 422 validation failure.|Stop|Pass|Pass|JS|
|G07|HTTP 409 conflict.|Conflict|Pass|Pass|JS|
|G08|HTTP 503 response.|No blind retry|Pass|Pass|JS|
|G09|Generation-provider outage.|No retry|Pass|Pass|JS + test_provider_failure_is_terminal_and_sanitized|
|G10|Malformed backend JSON.|Reject|Pass|Pass|JS|
|G11|Retry budget exhausted.|Stop|Pass|Pass|JS|
|G12|Unauthorized retry prevention.|No retry|Pass|Pass|JS|
|G13|No infinite polling.|Bounded|Pass|Pass|JS-extra|
|G14|Structured error response.|Structured error|Pass|Pass|JS|
|G15|Secret redaction.|No secret|Pass|Pass|JS|
|H01|Original evidence metadata preserved.|Same evidence|—|PASS evidence equal=True|API|
|H02|Scientific citation consistency.|Reject altered citation|—|Pass|test_citation_metadata_cannot_be_repaired|
|H03|Original nutrition constraints preserved.|Same targets|—|PASS request match|API|
|H04|Original ingredient exclusions preserved.|Same exclusions|—|PASS request match|API|
|H05|Existing EvidenceSeal protection remains active.|Reject changes|—|Pass|test_chemistry_mutation|
|H06|Contradictory scientific interpretation rejected by existing backend validation where implemented.|Reject contradictions|—|Pass|test_untrusted_display_scope_is_rejected|
|H07|No independent nutrition calculations inside n8n.|Pass through|—|Pass|JS result equality and inspect.js review|
|H08|No additional unauthorized LLM calls.|Extractive only|—|PASS extractive|API|
|H09|No unintended repeated retrieval.|No replay search|—|PASS 0 extra replay lookups|API|
|H10|Existing backend behaviour preserved.|Regression clean|—|Pass|556 passed, one optional skip|
|H11|Existing MCP functionality preserved.|All five tools|—|Pass|check_mcp.py live loopback|
|H12|Existing Flutter application remains operational.|Web checks clean|—|Pass|46 tests + analysis + web build|
