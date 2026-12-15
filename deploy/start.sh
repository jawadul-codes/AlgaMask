#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${CODESPACE_NAME:?Run this inside GitHub Codespaces}"
url="https://${CODESPACE_NAME}-8080.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
if [[ ! -x .venv/bin/python || ! -s apps/flutter/build/web/main.dart.js ]] ||
   ! grep -Fxq "$url" var/preview-url 2>/dev/null; then
  bash deploy/setup.sh
fi
echo "Preview address after startup: $url"
exec .venv/bin/python deploy/algamask_preview.py demo
