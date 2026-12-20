# AlgaMask Research MCP

Run from the repository root with Python 3.12, uv and the same cached MiniLM
ONNX assets used by the development API. The MCP extra installs the Python SDK
separately from the default web deployment.

## Start in PowerShell

```powershell
$env:ALGAMASK_MODE = "development"
$env:ALGAMASK_EMBEDDING_BACKEND = "onnx"
$env:ALGAMASK_GENERATION_PROVIDER = "extractive"
uv run --locked --python 3.12 --extra mcp --extra rag-onnx python -m algamask.mcp_server
```

Connect a trusted MCP client using **Streamable HTTP** and
`http://127.0.0.1:8765/mcp`. Leave the terminal running. Stop with Ctrl+C.
The server calls the same FastAPI handlers in-process. It needs no separate
API process. It uses the same dataset, index and SQLite configuration as the
application, including `ALGAMASK_RUN_DB` (default `var/runs.sqlite3`).

This single-user local service has no authentication. Local clients can read
known run IDs and create experiments. Keep it on loopback and do not forward
the port. Connect only trusted clients and require confirmation for screening.

## Tools and example arguments

| Tool | Example JSON arguments | Effect |
|---|---|---|
| `search_evidence` | `{"query":{"query":"spirulina grassy off-flavour","top_k":3}}` | Returns evidence and citation metadata |
| `preflight_formulation` | `{"formulation":{"algae":"spirulina"}}` | Checks feasibility without saving |
| `screen_formulations` | `{"formulation":{"algae":"spirulina"},"idempotency_key":"a8f0ed57-f93c-48ca-9829-506b3c74fb6f"}` | Screens and saves one experiment |
| `get_run` | `{"run_id":"<returned UUID>"}` | Returns structured results with stage events |
| `get_report` | `{"run_id":"<returned UUID>"}` | Returns the existing HTML report as text |

Generate a fresh UUID for each new experiment. Retry the same inputs with the
same key if the connection drops or the job is pending. Changing inputs under
the same key causes a conflict. Check the returned status and evidence
limitations before using a result. Screening does not validate taste or safety.

## Verify

The smoke test starts its own loopback server on a free port, uses a temporary
database and exercises all five tools with real local retrieval. Run it in a
separate terminal from the repository root.

```powershell
uv run --locked --python 3.12 --extra mcp --extra rag-onnx python tools/check_mcp.py
uv run --locked --python 3.12 --extra dev --extra mcp --extra rag-onnx python -m pytest tests/algamask/test_mcp_server.py
```
