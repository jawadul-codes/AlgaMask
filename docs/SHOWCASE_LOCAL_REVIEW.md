# AlgaMask field guide review at fdc57cc

**PARTIAL overall. PASS for the local guide suite.** This review covers working tree changes. The public checks cover the previously deployed edition only.

## Audit and changes

The existing 33 sections already included the pitch, screening walkthrough, evidence, system status, team controls, publication history and exports. The architecture steps described a separate gateway in prose. The API list stopped at the request model name. A pending mobile layout event could close search immediately after pressing /.

The updated reader presents direct and gateway paths together, with links to integration details and live status. API disclosures distinguish required and optional top-level JSON fields. Markdown carries the paths, response codes and field descriptions. The breakpoint handler preserves active mobile search. Chrome now exercises the real public schema while keeping screening handlers out of the test server.

## Files and boundaries

- `services/algamask/showcase/app.js` renders the paths, API disclosures, export and focus handling.
- `services/algamask/showcase/style.css` lays out desktop, mobile and print paths.
- `services/algamask/showcase_api.py` projects field names, types and required flags from OpenAPI.
- `tests/test_showcase.py` supplies the schema.
- `tests/showcase_browser.cjs` checks the diagrams and fields and optionally captures screenshots.
- `docs/SHOWCASE.md` and `docs/SHOWCASE_LOCAL_REVIEW.md` cover maintenance and delivery.

No migration, seed replacement or edition change is needed. Renderer extensions preserve existing editable text. Dynamic schema strings are HTML escaped. No actual request values, model examples, secrets or user records are added to the guide. The editor and publication gates are unchanged.

## Evidence and limits

- PASS. 14 guide tests including Chrome, reader and editor flows, visibility and search. Layout widths were 320, 360, 375, 390, 768, 1024, 1366, 1440 and 1920 pixels. Local screenshots are in `var/guide-review` with hero, route-map and analytics pairs. Test data is illustrative.
- PASS. Ten local redirect checks. Fourteen public desktop and mobile navigation cases reached the Render paths from Vercel. A direct Render request timed out once and returned 200 on retry. Anonymous admin state returned 401.
- PARTIAL. Backend regression run had 605 passes, two Ollama skips and two failures creating the Windows-incompatible filename `legacy #?.sqlite3` before the analytics assertions. Recheck on Linux. Earlier Flutter checks recorded a successful web build, 194 passes, one skip and one analyzer style finding at preflight_test.dart line 21. These are baseline checks, not a fresh post-pull Flutter certification.
- Remaining limits include nested API constraints in Swagger only, manual diagram maintenance, and no production deployment of this revision.

## Operator handoff

Follow [Start locally](SHOWCASE.md#start-locally) for the exact PowerShell environment and temporary key. Open http://127.0.0.1:8000/docs/admin, paste the clipboard key, clear the clipboard and choose Preview. Test publishing only in the disposable database. Open http://127.0.0.1:8000/docs to compare the reader.

For release, back up the existing guide database as described in [Upgrade and recovery](SHOWCASE.md#upgrade-and-recovery). After owner review and delivery to the connected branch, deploy the reviewed revision on Render with the existing database mount and secrets. Verify the deployed revision, /docs#architecture, /docs#api and unauthenticated /docs/admin/state. Repeat through https://algamask.vercel.app/docs and confirm query and hash preservation. No Flutter rebuild or visibility toggle is required for these server assets. Roll back the Render revision if the guide fails.

Teammate 3 should compare the sourcing walkthrough with current ranked fixtures and provenance before changing supplier examples. Teammate 4 should cross-check aggregate labels against /analytics/summary and the [Flutter visualization walkthrough](DATA_VISUALIZATION.md). Keep test counts separate from production activity.
