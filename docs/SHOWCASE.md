# Publishing the AlgaMask field guide

The API serves the guide at `/docs`, the editor sign-in at `/docs/admin`, and Swagger at `/api/docs`. The public URL returns 403 outside its publication window. Use Preview inside the editor for private review.

## Start locally

Use Python 3.11+ and uv from the repository root. For an isolated PowerShell session, create a new data directory and temporary key. Keep the terminal open. Skip the run path override when intentionally connecting to an existing local installation.

```powershell
uv sync --locked --extra dev --extra rag --extra mcp
. .venv/Scripts/Activate.ps1
$env:ALGAMASK_RUN_DB = "var/guide-$([guid]::NewGuid())/runs.sqlite3"
$env:ALGAMASK_DOCS_ADMIN_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(36))"
$env:ALGAMASK_DOCS_ADMIN_TOKEN | Set-Clipboard
python -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

Open [the editor](http://127.0.0.1:8000/docs/admin), paste the key and clear the clipboard. The example uses the application's default mock mode. Use the usual development environment and run database for real retrieval and activity. A temporary key can be replaced on restart without losing the edition. In production inject a persistent random secret using the hosting environment. Never put a key in Flutter, a URL or version control.

The API accepts independent `ALGAMASK_DOCS_ADMIN_TOKEN` and `ALGAMASK_DOCS_SUPER_ADMIN_TOKEN` values of at least 32 characters. Both can edit and publish. Missing or short keys fail closed. Sign out clears the in-memory key. Rotate keys by changing the environment and restarting the service. No user accounts are created.

## Review and publish

1. Review the proposed business model, roadmap, market and customer assumptions. Add only team profiles approved for publication. The browser center-crops images into 320 px square JPEGs. Missing photos use initials.
2. Edit text in place, drag sections or use the arrows, and edit diagram steps separated by |. Preview shows unsaved content. Save draft keeps it private. Publish replaces the public edition and increments its number. The archive records the edition number, server time, role and any restoration source. The first archived legacy page has no known publication timestamp. Another editor's save causes a conflict and requires reloading.
3. Apply access separately. On or Off immediately overrides scheduling. Scheduled defaults to June 10, 2027 00:00 through June 14, 2027 23:59 Dhaka time. This is a one-time window. The API uses an exclusive end at midnight on June 15. The duration field computes an end time from the selected start.
4. Check [the reader](http://127.0.0.1:8000/docs) in a signed-out window. Use / to search, the section links to share, Markdown to download, or PDF to open Print and select Save as PDF.

New databases make the first edition public immediately. Existing databases keep their saved visibility. Publishing does not override Off. Access changes affect new requests immediately. The reader polls every 30 or 60 seconds, pauses in hidden tabs and rechecks on return. A scheduled page sets its own expiry timer. A request times out after ten seconds. After a refresh failure the reader displays stale data for up to two minutes between checks only if /docs/access confirms the same always-open edition. Failed access checks close the page. Manual closure can take until the next check to clear an open tab. Both export buttons recheck access. Downloaded or copied materials cannot be recalled.

## Hosting and data boundaries

Use durable storage next to `ALGAMASK_RUN_DB`. The guide uses the same basename with a `.showcase.sqlite3` suffix. Back up both databases separately. Public responses include configured index metadata, route summaries, aggregate run and job counts and the latest job timestamp. They omit private run payloads and draft content. There is no user registry. The app's OpenAPI schema is cached and each refresh requests full content only on edition changes.

The local launcher redirects the frontend paths to the API. On Vercel the Flutter entry point requires a reachable HTTPS `API_BASE_URL` to open the guide. Static deployment alone cannot serve SQLite or enforce the schedule. Prefer a same-origin reverse proxy routing /docs and its subpaths directly to FastAPI. Forward Authorization, disable caching, enforce HTTPS and rate-limit sign-ins. Restrict admin routes to your team when possible. Do not expose the local run history or screening API publicly. The interactive Swagger link requires separate trusted access to /api/docs and /openapi.json.

The editor supports additional text sections. Developers can extend the trusted renderer registry in `services/algamask/showcase/app.js`. Escape every editor-provided value. Default changes in sections.json apply immediately to new installations. The existing edition stays intact on upgrade.

## Upgrade and recovery

1. Back up both databases before deployment. Stop writers or use SQLite online backup. In the activated PowerShell session above, this example makes a new private copy of the guide. Set ALGAMASK_RUN_DB to the intended path first. Use the run path itself for a separate experiment backup.

```powershell
python -c "import os,sqlite3,uuid,pathlib; p=pathlib.Path(os.environ['ALGAMASK_RUN_DB']).with_suffix('.showcase.sqlite3').resolve(); src=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True); dst=sqlite3.connect(p.with_name(str(uuid.uuid4())+'.backup.sqlite3')); src.backup(dst); print(dst.execute('PRAGMA integrity_check').fetchone()); dst.close(); src.close()"
```

2. Deploy the API and packaged showcase directory together. The only new table is editions. Creation is repeatable. Reading the guide does not change existing publication rows. The first publish archives the prior public JSON in the same transaction. History is local to this database and has no automatic deletion policy. Protect backups like private drafts.
3. Save edits first. Choose **Refresh default sections** to update the private draft. The legacy.json digests identify untouched original sections from 9b456e6 and revised sourcing, visualization and status defaults from 2e6ed26. Edited sections, existing order, profiles and custom sections survive. Missing topics append at the end. Repeating refresh keeps the same content but advances the editor revision. Check for duplicate navigation groups, move additions into place, review team identity and preview before publishing. The original team label stays on existing installations. The 60-section limit still applies.
4. **Restore edition** republishes that archived page as a new version and leaves the saved draft and access controls alone. Verify contact approvals before restoring. Only published editions have history. For an earlier draft, stop the service, preserve the current files, verify the backup in a separate directory with SQLite integrity_check and start an isolated copy against the restored pair. Check both editor and public views before switching the service path. Never point an older build at the new format without checking compatibility.

## Operational checks

- Use [the setup guide](../README.md) for the Flutter client and [retrieval preparation](HYBRID_RETRIEVAL.md) for cached models. The [evidence review](EVIDENCE_INTEGRITY.md), [generation rules](GROUNDED_GENERATION.md), [six roles](AGENTIC_ARCHITECTURE.md), [data publication gates](DATASET_PUBLICATION.md) and [screening checks](ORCHESTRATION_BENCHMARKS.md) define the technical scope.
- For local inference use [Ollama setup](LOCAL_LLM.md). Follow [MCP](MCP.md), [n8n](../automation/n8n/README.md) and [the private integrated stack](../deploy/STACK.md) only on trusted infrastructure. Set ALGAMASK_SCREENING_GATEWAY=1 on the browser-facing gateway alone. Keep the private worker in direct mode. A successful guide refresh never checks the webhook or executes an experiment.
- A 401 means the key was absent, too short or rejected. A 403 on public routes means access is closed. On 409 retain your pending edits separately and reconcile against a fresh draft. For 422 check IDs, required sections, dates and profile formats. On 413 reduce draft size. Unknown counts can mean missing or inaccessible storage. A 200 HTML shell at /docs/data indicates a rewrite error.
- In staging, use a durable API volume and the project Vercel build with an HTTPS API_BASE_URL. Check /docs?view=guide#architecture after navigation and reload, the JSON edition at /docs/data, private access at /docs/admin, Swagger at /api/docs and the schema at /openapi.json. A locked publication should return 403. Test window changes only against temporary data.
- Keep the stable section IDs sourcing and visualization for the respective product teams. Change reviewed descriptions and feature labels together. For future metrics expose approved aggregate fields from live() only. Never forward experiment bodies, model addresses or webhook secrets.

## Read-only system status

The browser receives observations with the existing /docs/data response. The server checks publication visibility before reading metrics and rechecks after discovery. The editor can also review metrics while the public edition is closed. Three worker threads per process share in-flight requests and a 45-second cache. A snapshot waits at most 1.5 seconds for discovery. Slower checks remain pending in the background. The client flags observations over 90 seconds old. A timestamp records a check, not a successful experiment.

| Integration | How to enable | Meaning |
|---|---|---|
| Ollama | Use the application's existing local Ollama provider configuration | Existing inventory and residency checks use the configured loopback service. Previous inference refers to this API process. No model loading, pulls or generation. |
| MCP | Integrated gateway or `ALGAMASK_DOCS_CHECK_MCP=1` | Stateless local initialization and tool listing only. Discovery requires the five expected names. |
| n8n | Integrated gateway or `ALGAMASK_DOCS_CHECK_N8N=1` | Local readiness endpoint only. Neither a webhook nor workflow credentials are used. |
| Gateway | Existing browser-facing gateway deployment | Route registration means configured. Reachable dependencies cannot establish execution success. |
| Analytics | Existing GET /analytics/summary registration | The guide reads OpenAPI metadata only. Use [History → Analytics](DATA_VISUALIZATION.md#run-and-demonstrate) in the trusted Flutter client. Never publish private history for a demo. |

The two optional switches accept only the literal value 1. Destinations are fixed to the local stack in deploy/stack.sh. Do not enable them on a host where those ports belong to other applications. A service address or an error body is never included in the public status. After an independently verified workflow or integrated run the lead may supply `ALGAMASK_DOCS_N8N_VERIFIED_AT` or `ALGAMASK_DOCS_GATEWAY_VERIFIED_AT` as an ISO 8601 timestamp with offset. These are historical operator attestations. Leave them unset without evidence. Unknown does not mean a failed screening.

## Team approval checklist

1. Obtain the owner's approved team label, display order and each member's public name, role, contribution, contact email and consent. Request a consented photograph or approval to use initials. Keep profile details out of Git.
2. Open [the protected editor](https://algamask-api-svqk.onrender.com/docs/admin) over HTTPS. Enter the administrator credential only in the sign-in form. Record the public edition and draft revision. Coordinate with the draft owner before editing. Stop and reconcile if a newer revision appears or unrelated changes await publication.
3. In Team, choose **Add member**. Complete the fields and optionally select a JPEG, PNG or WebP up to 10 MB. The browser center-crops to 320 × 320 JPEG. **Remove photo** restores initials. Check spelling, order, email links, wrapping and crops in **Preview** on phone and desktop. Return to the editor and **Save draft**.
4. Obtain approval for the entire saved edition, including any existing edits, contacts and their inclusion in downloadable exports. With explicit publication authorization, choose **Publish** and confirm. Leave access and scheduling unchanged. When access is open, check the signed-out guide, Markdown and printed PDF. Record the new edition number and sign out.
5. For an authorized rollback, confirm that the previous edition's contacts are still approved. Choose **Restore edition** for the recorded version, confirm and recheck the public result. Restoration creates a new public edition. The saved draft and access settings stay in place. Already downloaded copies remain outside the site's control.

## Regression checks

Run the isolated HTTP regression tests with `python -m unittest discover -s tests -p test_showcase.py`.

For the optional headless reader/editor check use Node 22+, Chrome and Playwright Core outside the project. Run in the activated environment. The test starts its own HTTP fixture. To use another installed Chromium browser, set ALGAMASK_TEST_CHROMIUM to its executable path. Chrome remains the default. Enable the browser flag below to run the browser suite. Missing prerequisites then fail the test.

```powershell
$qa = Join-Path $env:TEMP ("guide-qa-" + [guid]::NewGuid())
npm install --prefix $qa playwright-core --no-audit --no-fund
$env:NODE_PATH = Join-Path $qa node_modules
$env:ALGAMASK_TEST_DOCS_BROWSER = "1"
python -m unittest discover -s tests -p test_showcase.py
python -m pytest -q
node --test automation/n8n/tests/*.test.cjs
```

To exercise the compiled Flutter redirect, use the same Node setup and Chrome. From the repository root with Flutter on PATH, run

```powershell
Push-Location apps/flutter
try {
  flutter build web --release --dart-define=API_BASE_URL=https://algamask-api-svqk.onrender.com
  if ($LASTEXITCODE) { throw "Flutter web build failed" }
} finally { Pop-Location }
node tests/showcase_redirect.cjs
```

This checks the local release using the exact rewrite paths in `vercel.json` and a browser-only destination. Repeat the [production checks](SHOWCASE_VERIFICATION.md#production-rollout) on the deployed domain.

## Maintaining the technical walkthrough

Begin at [the screening demo](http://127.0.0.1:8000/docs#demo). Follow the brief through [the architecture](http://127.0.0.1:8000/docs#architecture), check [live availability](http://127.0.0.1:8000/docs#analytics), then inspect [the API](http://127.0.0.1:8000/docs#api). The optional gateway diagram explains the integration even when that stack is offline.

The two route diagrams live in the trusted renderer in `services/algamask/showcase/app.js`. Update them when worker or storage boundaries change. Edit explanatory steps through the draft editor. Request fields and required flags come from FastAPI's public OpenAPI definitions. Swagger at `/api/docs` supplies nested constraints. Keep examples, credentials and stored requests out of the contract summary.

For a reproducible visual review, set `$env:ALGAMASK_GUIDE_ARTIFACTS = "$PWD/var/guide-review"` before the Chrome regression checks. The test saves reader screenshots at 390 and 1440 pixels using a disposable edition. See the [local review](SHOWCASE_LOCAL_REVIEW.md).
