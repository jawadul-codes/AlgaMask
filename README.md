# AlgaMask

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

In another terminal:

```sh
cd apps/flutter
flutter pub get
flutter run -d chrome --web-port 3000 --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

Use loopback for this single-user development service. API docs are available at
http://127.0.0.1:8000/docs. Hosted access controls are not configured.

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

## Project map

- `apps/flutter/`: local web client and tests.
- `services/algamask/`: API, six-agent workflow, retrieval, generation, screening and storage.
- `data/candidates/`: immutable data snapshots; current candidate is `0.1.0-rc.6`.
- `indexes/reviewed_evidence/`: local embedding index, currently `0.1.0-dev.5`.
- `tools/`: dataset/index operations, database recovery and release verification.
- `var/`: ignored local databases and verification artifacts.
- [Implementation progress](docs/IMPLEMENTATION_PROGRESS.md): completed work and remaining gates.

## Vercel web client

Import this repository with Root Directory set to the repository root and
Framework Preset set to Other. The checked-in `vercel.json` installs Flutter
3.47.5 and builds the client into Vercel's `.vercel/output` directory.

For the invite-only web beta, deploy `render.yaml` to a **Free** Render web
service. Use a dedicated **Free** Supabase project and enter its PostgreSQL
**session pooler** connection string with `sslmode=require` as Render's
`ALGAMASK_DATABASE_URL`. Set `ALGAMASK_BETA_CODE` in Render to a random invite
code of at least 32 characters. Keep both secrets out of Git and Vercel.
The backend initializes its own private PostgreSQL schema on first use. It
starts with fresh history. All invited testers can see that shared history.

On Vercel, set `ALGAMASK_RENDER_ORIGIN` to `https://<service>.onrender.com`
with no trailing slash and deploy. This serves `/api` through the same domain
as the site, so the invite session and printable reports work in the browser.
Render builds a separate quantized MiniLM index from the same evidence and
runs the retrieval evaluation during the build. A sleeping free Render
instance may take about a minute to answer the first request. Supabase can
pause an inactive free project. Verify by joining the beta, running an
experiment, and reopening it from history after a Render restart.

Set `ALGAMASK_PUBLIC_SCREENING=1` on Render to allow screening without an
invite. New reports and retries are tied to an anonymous browser cookie.
Reopen them from History on the same browser within 90 days of the cookie
being issued. Clearing site data or switching browsers starts a new history.
Existing invite-only records stay in PostgreSQL and are hidden in public mode.

For an independently configured backend without the beta invite flow, set
Vercel's `API_BASE_URL` environment variable to the separately hosted HTTPS
FastAPI service and redeploy to connect screening and saved runs. The backend
must allow the frontend origin through its CORS configuration. Without this
variable, the client retains its local-development API default; deploying the
frontend alone does not host the API, database or retrieval model.

No scientific publication is implied by a successful local run or web build.

Total-sugar and chlorella-energy estimates are now available for vanilla and
cocoa-spice recipes. Chlorella uses the explicitly named Algomed powder label,
not a generic species composition. Citrus sugar still lacks a supported raw-peel
value and blocks requested sugar targets. See [nutrition coverage](docs/NUTRITION_COVERAGE.md).
