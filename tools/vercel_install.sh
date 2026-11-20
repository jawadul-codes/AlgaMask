#!/usr/bin/env bash
set -euo pipefail

# Match the Flutter version used to validate this client locally.
sdk_dir="${TMPDIR:-/tmp}/algamask-flutter-3.47.5"
if [[ ! -x "$sdk_dir/bin/flutter" ]]; then
  git clone --depth 1 --branch 3.47.5 https://github.com/flutter/flutter.git "$sdk_dir"
fi
"$sdk_dir/bin/flutter" config --no-analytics
cd apps/flutter
"$sdk_dir/bin/flutter" pub get
