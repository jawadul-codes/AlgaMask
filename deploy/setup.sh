#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CODESPACE_NAME:?Run this inside GitHub Codespaces}"
export API_BASE_URL="https://${CODESPACE_NAME}-8080.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
mkdir -p var
sudo apt-get update
sudo apt-get install -y curl git unzip xz-utils zip libglu1-mesa libgomp1
python -m venv var/uv-tools
var/uv-tools/bin/python -m pip install 'uv==0.13.7'
unset HF_HUB_OFFLINE
# Prefer the lightweight CPU runtime on branches that include it.
if grep -q '^rag-onnx =' pyproject.toml; then
  var/uv-tools/bin/uv sync --locked --extra rag-onnx --python 3.12
  .venv/bin/python tools/render_build.py
else
  var/uv-tools/bin/uv sync --locked --extra rag --python 3.12
  .venv/bin/python -c 'from algamask.embeddings import LocalSentenceEmbeddings; LocalSentenceEmbeddings(allow_download=True)'
fi
.venv/bin/python deploy/algamask_preview.py check
bash tools/vercel_install.sh
bash tools/vercel_build.sh
test -s apps/flutter/build/web/main.dart.js
printf '%s\n' "$API_BASE_URL" > var/preview-url
echo 'Ready. Run bash deploy/start.sh'
