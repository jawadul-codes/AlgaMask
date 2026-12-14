# Publishing the AlgaMask field guide

The API serves the guide at `/docs`, the editor sign-in at `/docs/admin`, and Swagger at `/api/docs`. The public URL returns 403 outside its publication window. Use Preview inside the editor for private review.

## Start locally

From the repository root, with the project Python environment active, generate an admin key in PowerShell and launch the API in the same terminal.

```powershell
$env:ALGAMASK_DOCS_ADMIN_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(36))"
$env:ALGAMASK_DOCS_ADMIN_TOKEN | Set-Clipboard
python -m uvicorn algamask.api:app --host 127.0.0.1 --port 8000
```

Open [the editor](http://127.0.0.1:8000/docs/admin), paste the key and clear the clipboard. The example uses the application's default mock mode. Use the usual development environment and run database for real retrieval and activity. A temporary key can be replaced on restart without losing the edition. In production inject a persistent random secret using the hosting environment. Never put a key in Flutter, a URL or version control.

The API accepts independent `ALGAMASK_DOCS_ADMIN_TOKEN` and `ALGAMASK_DOCS_SUPER_ADMIN_TOKEN` values of at least 32 characters. Both can edit and publish. Missing or short keys fail closed. Sign out clears the in-memory key. Rotate keys by changing the environment and restarting the service. No user accounts are created.

## Review and publish

1. Review the proposed business model, roadmap, market and customer assumptions. Add only team profiles approved for publication. The browser center-crops images into 320 px square JPEGs. Missing photos use initials.
2. Edit text in place, drag sections or use the arrows, and edit diagram steps separated by |. Preview shows unsaved content. Save draft keeps it private. Publish replaces the public edition and increments its number. There is no revision archive. Another editor's save causes a conflict and requires reloading.
3. Apply access separately. On or Off immediately overrides scheduling. Scheduled defaults to June 10, 2027 00:00 through June 14, 2027 23:59 Dhaka time. This is a one-time window. The API uses an exclusive end at midnight on June 15. The duration field computes an end time from the selected start.
4. Check [the reader](http://127.0.0.1:8000/docs) in a signed-out window. Use / to search, the section links to share, Markdown to download, or PDF to open Print and select Save as PDF.

The supplied first edition is scheduled automatically on initialization. Set Off before the window if the team is not ready. Publishing does not override Off. Access changes affect new requests immediately. Open pages recheck every five seconds and close on connection failure or scheduled expiry. Downloaded or copied materials cannot be recalled.

## Hosting and data boundaries

Use durable storage next to `ALGAMASK_RUN_DB`. The guide uses the same basename with a `.showcase.sqlite3` suffix. Back up both databases separately. Public responses include configured index metadata, route summaries, aggregate run and job counts and the latest job timestamp. They omit private run payloads and draft content. There is no user registry. The app's OpenAPI schema is cached and each refresh requests full content only on edition changes.

The local launcher redirects the frontend paths to the API. On Vercel the Flutter entry point requires a reachable HTTPS `API_BASE_URL` to open the guide. Static deployment alone cannot serve SQLite or enforce the schedule. Prefer a same-origin reverse proxy routing /docs and its subpaths directly to FastAPI. Forward Authorization, disable caching, enforce HTTPS and rate-limit sign-ins. Restrict admin routes to your team when possible. Do not expose the local run history or screening API publicly. The interactive Swagger link requires separate trusted access to /api/docs and /openapi.json.

The editor supports additional text sections. Developers can extend the trusted renderer registry in `services/algamask/showcase/app.js`. Escape every editor-provided value. Seed changes in sections.json apply only when initializing a new publication.

Run the isolated HTTP regression tests with `python -m unittest discover -s tests -p test_showcase.py`.

