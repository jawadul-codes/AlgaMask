# Five-component screening demo

Use a single persistent Linux host with enough RAM for the model, retrieval,
n8n and the Python processes. The Windows test machine experienced memory
pressure running multiple test suites at once. Measure peak memory before
choosing a hosting plan. Keep the existing deployment available during staging.

## Prerequisites

- Install the project with the `rag-onnx` and `mcp` extras, Python 3.12,
  Node 24 with npm, Bash, setsid, curl and Ollama. Provision n8n with
  `python automation/n8n/scripts/runtime.py install` as the service user.
- Preload the reviewed index and ONNX assets and the approved
  `llama3.2:latest` in the service user's model directory. Startup uses
  offline retrieval. Verify the model digest against the reviewed version.
- Provide persistent writable storage for the run database and
  `automation/n8n/.local`. Back up existing data before switching hosts.
- Set `ALGAMASK_RUN_DB` to an absolute SQLite path, `OLLAMA_MODELS` to the
  model directory, and `ALGAMASK_ALLOWED_ORIGINS` to the exact frontend origin.
  Supply independent random values for `N8N_ENCRYPTION_KEY` and
  `ALGAMASK_WEBHOOK_SECRET` through the hosting secret store. Keep them stable
  across restarts and out of Flutter builds.

## Staging and rollback

Run `bash deploy/stack.sh` under a supervisor that restarts failed processes.
Allow startup time for n8n imports and RAG loading. Expose only the gateway
port over HTTPS behind an authenticated, rate-limited demo proxy. The API
provides shared experiment history and has no per-user isolation. Keep
ports 8000, 5678, 5689, 8765 and 11434 private. The worker on 8000 must
have the gateway flag unset to prevent n8n from calling itself.

Check `/health`, `/storage/ready`, `/rag/ready` and `/generation/ready`.
Discovery alone does not verify a completed screening. Submit a test brief
through the gateway with a fresh Idempotency-Key, check the saved run for
Ollama inference and evidence, then replay with the same key. Confirm the
same run ID and a 409 for a changed brief. Verify a corresponding n8n receipt.
Exercise the browser from its actual allowed origin, including after restart.

Only after these checks, point Vercel's `API_BASE_URL` at the HTTPS gateway
and rebuild. Roll back by restoring the previous API base and frontend build.
Do not replay outstanding submissions against a different database.
