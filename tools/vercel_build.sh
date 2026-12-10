#!/usr/bin/env bash
set -euo pipefail

sdk_dir="${TMPDIR:-/tmp}/algamask-flutter-3.47.5"
project_root="$(pwd)"
node tools/vercel_routes.mjs
cd apps/flutter
build_args=(build web --release --output "$project_root/.vercel/output/static")
if [[ -n "${ALGAMASK_RENDER_ORIGIN:-}" ]]; then
  build_args+=(--dart-define=API_BASE_URL=/api)
elif [[ -n "${API_BASE_URL:-}" ]]; then
  build_args+=("--dart-define=API_BASE_URL=$API_BASE_URL")
else
  echo "API_BASE_URL is unset: the web UI will build, but screening requires a reachable backend."
fi
"$sdk_dir/bin/flutter" "${build_args[@]}"
