#!/usr/bin/env bash
set -euo pipefail

uv sync --locked --extra hosted
index_dir=var/hosted-index/0.1.0-hosted.1
if [[ ! -f "$index_dir/manifest.json" ]]; then
  .venv/bin/python tools/rag.py build --compact --development --download-model \
    --dataset data/candidates/0.1.0-rc.6 --output var/hosted-index --version 0.1.0-hosted.1
fi
.venv/bin/python tools/rag.py evaluate --compact --development \
  --dataset data/candidates/0.1.0-rc.6 --index "$index_dir"
