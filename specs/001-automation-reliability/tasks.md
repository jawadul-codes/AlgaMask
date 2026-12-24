# Verification tasks
- [x] Test input validation, replay and historical keys.
- [x] Exercise nutrition, citations, time and HTML checks in generated nodes.
- [x] Run cold generation, outage, parallel requests and recovery.
- [x] Verify the live export and backend regressions.

## Local results

- The standard backend suite passed 633 tests with reviewed RAG and ONNX. The two opt-in tests passed separately against real Ollama, including cold start, interruption, recovery and concurrent submissions.
- All 32 Node tests and 38 API acceptance checks passed. The mutation sweep checks structured responses, not scientific truth. Targeted assertions reject invalid mass, unit conversion, time order, citations, candidate status and report identity.
- Live n8n rejected all three malformed inputs with HTTP 422 and zero inserted runs. Uppercase and lowercase UUID submissions shared a single row. Four simultaneous identical requests shared one result. A conflicting payload returned 409. All 32 expected receipts were recorded before the retention check, which preserved the latest 50.
- The combined local test returned three candidates through the webhook and verified MCP replay, evidence, model inference and report identity. The authenticated warm command recorded a blocked preflight without a screening.
- Run the commands in [automation setup](../../automation/n8n/README.md) and [live checks](../../docs/N8N_LIVE.md) with disposable data. Reimport the updated export before testing an existing installation. No historical jobs were deleted or merged. Earlier gateway requests made with uppercase UUIDs were hashed before normalization and cannot be reconstructed from their stored hashes. Reconcile those historical submissions before retrying them.
