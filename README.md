# AlgaMask

## Development lifecycle

Agents start with [AGENTS.md](AGENTS.md). Feature work follows GitHub Spec-Kit:
see [specs/README.md](specs/README.md) and the
[constitution](.specify/memory/constitution.md). Reusable development prompts
are in [prompts/README.md](prompts/README.md). Scientific and coding rules are
in [scientific validation and coding guidelines](docs/SCIENTIFIC_VALIDATION_AND_CODING_GUIDELINES.md).

## Local n8n automation

See the [workflow setup and webhook contract](automation/n8n/README.md), [acceptance matrix](docs/N8N_ACCEPTANCE.md) and [live verification notes](docs/N8N_LIVE.md).

## Local MCP server

The [AlgaMask Research MCP guide](docs/MCP.md) covers evidence search, preflight,
screening and saved reports over Streamable HTTP at `http://127.0.0.1:8765/mcp`.

## Team preview in GitHub Codespaces

1. In GitHub choose **Code → Codespaces → Create codespace** on the branch containing this setup.
   Wait for automatic installation, model verification and Flutter compilation.
2. Open a Bash terminal and run `bash deploy/start.sh`. Enter a unique random password
   (16–128 characters) twice. Leave the terminal running.
3. In **Ports**, open **8080** in a browser tab, sign in and try a sample run.
   For invited judges only, set 8080 to Public if permitted and share its HTTPS address
   and password separately. All visitors share one history. Use synthetic data only.
   Open `/_logout` to sign out. Restarting resets sessions.
4. Return 8080 to Private, press Ctrl+C, then run `bash deploy/backup.sh`.
   Download the ZIP from `var/codespaces-demo/` before stopping or deleting the codespace.
   Stop it from https://github.com/codespaces to end compute usage.

Each teammate has a separate URL, quota and SQLite files. Resume your own codespace
and run the same start command. After pulling changes or if installation fails, rerun
`bash deploy/setup.sh`. Existing codespaces can run setup manually or rebuild the container.
This preview uses real development retrieval and extractive generation.

To publish the guide, stop the demo, run `.venv/bin/python deploy/algamask_preview.py editor`,
manually forward **8000 privately**, and open `/docs/admin` with the temporary token.
Publish and enable access, then stop the editor and restart the demo. Never share port 8000.

### Quick Start
```sh
python3 tools/dev.py
```

AlgaMask is a local Flutter + FastAPI application for experimental algae-bar
formulation screening. It supports source-grounded evidence explanations, exact-form
nutrition estimates, constraint checks, matched controls, reports and saved history.
Current formulations are computational experiments; manufacturing/sensory validation
and scientific dataset publication remain incomplete. New screening runs use
`protein-source-grid-v3`: 90 options covering no powder, USDA beverage whey,
Myprotein AU unflavoured whey, and Myprotein UK unflavoured pea–fava.
Powder levels are 10/20/30% of ingredient input, replacing oats. Older nine-
and 27-option policies remain available for saved jobs and retries. See
`docs/HIGHER_PROTEIN_SCREENING.md` for API inputs and product limitations.

## Start locally

### One-command launch (macOS/Linux)

After the dependencies and local RAG model are installed, run this from any terminal
(including Antigravity):

```sh
python3 /AlgaMask/tools/dev.py
```

On another computer, replace the path with your checkout location. From the repository
root, the shorter command is `python3 tools/dev.py`.

The launcher finds available loopback ports, checks the backend's real RAG and storage,
builds Flutter with the matching API URL, and prints the app URL. It does not use the
Flutter browser debugger or stop existing servers. Keep the terminal open; Ctrl+C
stops only the services it started. Restart the launcher after code changes.

To require specific ports instead of automatic selection:

```sh
python3 tools/dev.py --api-port 8124 --web-port 3001
```

An occupied explicit port produces an error without killing its owner. Logs and each
isolated compiled build are retained under `var/dev/session-*` (ignored by Git).
See [local launcher](docs/LOCAL_LAUNCHER.md) for setup and troubleshooting.

### Manual launch / initial setup

Requirements: Python 3.11+, uv and Flutter. Install dependencies:

```sh
uv sync --extra dev --extra rag --locked
```

For the real local evidence workflow, configure the cached model/index described in
[Local retrieval](docs/LOCAL_RETRIEVAL.md), then start:

```sh
ALGAMASK_MODE=development uv run --extra rag uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

Omitting `ALGAMASK_MODE` selects the explicit mock workflow. No hosted API key is
needed for default extractive explanations. Optional local Ollama generation is
documented in [Grounded generation](docs/GROUNDED_GENERATION.md).
See [local Llama 3.2 setup and demonstration](docs/LOCAL_LLM.md) and
[measured results](docs/LOCAL_LLM_RESULTS.md). Check `GET /generation/ready`
separately from retrieval health.

In another terminal:

```sh
cd apps/flutter
flutter pub get
flutter run -d chrome --web-port 3000 --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

Use loopback for this single-user development service. Open the
[live field guide](http://127.0.0.1:8000/docs) (public by default) or
use the [admin editor](http://127.0.0.1:8000/docs/admin) to preview and publish it.
See [publishing instructions](docs/SHOWCASE.md) for credentials, draft upgrades,
scheduling and edition recovery. Existing publications retain their content until
an editor refreshes the private draft and publishes it. Review the
[verification report](docs/SHOWCASE_VERIFICATION.md) for local results and deployment limits.
[Swagger API reference](http://127.0.0.1:8000/api/docs) is available separately.
Publishing controls apply only to the guide. Keep screening APIs on a trusted network.

On Windows, `tools/dev.py` stops immediately and does not claim a one-command
launch. Use the manual commands above in PowerShell, with `flutter run -d web-server`
when Chrome is not installed:

```powershell
$env:ALGAMASK_MODE = "development"
$env:HF_HUB_OFFLINE = "1"
$env:ALGAMASK_GENERATION_PROVIDER = "extractive"
uv run --extra rag uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

Saved runs go to `var/runs.sqlite3` unless `ALGAMASK_RUN_DB` points somewhere else.
`GET /health` reports `"mode":"development"` for real data and `"mode":"mock"` when
that variable is omitted. Mock mode is a synthetic fixture. It does not silently
replace a failed retrieval setup.

## Use the app

Choose algae, serving size, inclusion, flavour, exclusions and optional nutrition
targets, then run an experiment. Inspect candidates, controls, cited evidence,
estimated nutrition and screening reasons. The report records the dataset/index
used. Missing nutrient values stay unknown and block any target needing them.

Use the history icon to filter/reopen saved results or inspect failed/interrupted
attempts. An explicit retry preserves earlier attempts. Submission keys protect
same-input network retries; completed reports survive backend restarts. Copy JSON
or open the printable HTML report. See [Run persistence](docs/RUN_PERSISTENCE.md)
for exact retry, retention, migration, backup and restore behavior.

Eligible recipe cards include **Find ingredients**, which opens the
[Smart Sourcing](docs/SMART_SOURCING.md) concept preview. That screen uses the
selected recipe’s actual ingredients and quantities with a local simulated
supermarket catalogue. Prices, availability and market distances are illustrative.

Evidence retrieval and numeric calculations use the versioned dataset. Sensory
profiles remain illustrative; the engineering search grid is not a validated recipe
space. Full allergen coverage, ingredient/process bounds, nutrient gaps and panel
results remain open. See [Formulation engine](docs/FORMULATION_ENGINE.md).

## Verify

```sh
uv run --extra rag --extra dev python tools/check_release.py
```

This checks backend tests, Flutter analysis/tests/build, dataset/index integrity,
real retrieval workflows and database backup/restore. Add `--mode production` to
check production gates; the current candidate correctly fails that check.

See the [evidence integrity guide](docs/EVIDENCE_INTEGRITY.md) and [correction report](docs/ORCHESTRATION_CORRECTION_REPORT.md).

## Project map

- `apps/flutter/`: local web client and tests.
- `services/algamask/`: API, [six-stage LangGraph workflow](docs/AGENTIC_ARCHITECTURE.md), retrieval, generation, screening and storage.
- `data/candidates/` holds immutable data snapshots. The current candidate is `0.1.0-rc.12`.
- `indexes/reviewed_evidence/` holds the local embedding index, currently `0.1.0-dev.11`. See the [hybrid retrieval benchmark and setup](docs/HYBRID_RETRIEVAL.md) and [research brief](docs/ALGAE_FOOD_RESEARCH.md).
- `tools/`: dataset/index operations, database recovery and release verification.
- `var/`: ignored local databases and verification artifacts.
- [Implementation progress](docs/IMPLEMENTATION_PROGRESS.md): completed work and remaining gates.

## Vercel web client

Import this repository with Root Directory set to the repository root and
Framework Preset set to Other. The checked-in `vercel.json` installs Flutter
3.47.5, builds the client and serves `apps/flutter/build/web`.

Set Vercel's `API_BASE_URL` environment variable to your separately hosted HTTPS
FastAPI service and redeploy to connect screening and saved runs. The backend
must allow the frontend origin through its CORS configuration. Without this
variable, the client retains its local-development API default; deploying the
frontend alone does not host the API, database or retrieval model.

No scientific publication is implied by a successful local run or web build.

Total-sugar and chlorella-energy estimates are now available for vanilla and
cocoa-spice recipes. Chlorella uses the explicitly named Algomed powder label,
not a generic species composition. Citrus sugar still lacks a supported raw-peel
value and blocks requested sugar targets. See [nutrition coverage](docs/NUTRITION_COVERAGE.md).

## Visualization and analytics

Expand **Visual analytics** in a screening report to compare estimates, targets, ingredient input, evidence categories and recorded agent timings. History → **Analytics** summarizes accessible local experiments with UTC date, algae and outcome filters. Uses free Flutter components and fl_chart, with no external tracking. See [data visualization](docs/DATA_VISUALIZATION.md) for metrics, tests and limitations.
