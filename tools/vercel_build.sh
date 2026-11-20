#!/usr/bin/env bash
set -euo pipefail

sdk_dir="${TMPDIR:-/tmp}/algamask-flutter-3.47.5"
cd apps/flutter
build_args=(build web --release)
if [[ -n "${API_BASE_URL:-}" ]]; then
  build_args+=("--dart-define=API_BASE_URL=$API_BASE_URL")
else
  echo "API_BASE_URL is unset: the web UI will build, but screening requires a reachable backend."
fi
"$sdk_dir/bin/flutter" "${build_args[@]}"
