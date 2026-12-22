#!/usr/bin/env bash
# Single-host demo. Only the gateway binds to the platform's public port.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ALGAMASK_RUN_DB:?Set an absolute persistent SQLite path}"
: "${ALGAMASK_ALLOWED_ORIGINS:?Set the HTTPS frontend origin}"
: "${ALGAMASK_WEBHOOK_SECRET:?Set a private webhook key}"
: "${N8N_ENCRYPTION_KEY:?Set a separate persistent encryption key}"
: "${OLLAMA_MODELS:?Set the preloaded model directory}"
export PYTHONPATH="$PWD/services" ALGAMASK_MODE=development
export ALGAMASK_EMBEDDING_BACKEND=onnx ALGAMASK_GENERATION_PROVIDER=ollama
export OLLAMA_HOST=127.0.0.1:11434 OLLAMA_NO_CLOUD=1 HF_HUB_OFFLINE=1
export ALGAMASK_OLLAMA_URL=http://127.0.0.1:11434
export ALGAMASK_API_BASE_URL=http://127.0.0.1:8000 N8N_PORT=5678
unset ALGAMASK_SCREENING_GATEWAY
children=()
cleanup() {
  for pid in "${children[@]}"; do kill -TERM -- "-$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 1' TERM INT
launch() {
  setsid "$@" &
  children+=("$!")
}
launch ollama serve
launch python -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
launch python -m algamask.mcp_server
launch python automation/n8n/scripts/runtime.py start
ready() {
  curl -fsS --max-time 4 http://127.0.0.1:5678/healthz/readiness >/dev/null &&
  curl -fsS --max-time 4 http://127.0.0.1:8000/storage/ready >/dev/null &&
  curl -fsS --max-time 12 http://127.0.0.1:8000/generation/ready |
    python -c 'import json,sys; sys.exit(json.load(sys.stdin).get("generation_ready") is not True)' &&
  curl -fsS --max-time 60 http://127.0.0.1:8000/rag/ready >/dev/null &&
  python -c 'import socket; socket.create_connection(("127.0.0.1",8765),3).close()'
}
deadline=$((SECONDS+240))
until ready; do
  if (( SECONDS >= deadline )); then echo "Stack readiness timed out" >&2; exit 1; fi
  sleep 3
done
launch env ALGAMASK_SCREENING_GATEWAY=1 python -m uvicorn algamask.api:app --host 0.0.0.0 --port "${PORT:-8081}"
wait -n || true
echo "A stack process exited. Restart the service." >&2
exit 1
