# Field guide verification · 22 December 2026

**PARTIAL — local release candidate.** Baseline main 9b456e6. No production deployment, publication or visibility change was attempted. The application has no verified public analytics service or supermarket inventory feed. Local browser measurements describe this machine only.

## What changed

| Area | Baseline and gap | Change and check |
|---|---|---|
| Routing | Vercel rewrites two paths to Flutter. Both Flutter and the local HTTP handler dropped queries. | Preserve query and fragment through redirect. Chrome reached the reader and sign-in using the compiled web build with locally replayed Vercel rules, bundled CanvasKit and the default API port mapped to an isolated server. Back and forward worked. External Roboto was unavailable in the replay. |
| Publication | SQLite held one editable draft and one published JSON page. Seed changes never reached existing editions. | Opt-in digest comparison updates the private draft. The editions table archives publications. Rollback creates a new publication and keeps the saved draft. Tested original seed text, edits, custom order, contacts, version conflicts and repeat refresh in temporary SQLite. |
| Reader | Basic filtering, static diagrams, print and Markdown, five-second polling. | Collapsible groups, progress, highlighted search, per-section copying, native disclosures and mobile navigation. Versioned snapshots every 30 or 60 seconds with visibility checks and a stale indicator. |
| Evidence | Short stack description omitted current ranking and optional deployments. | Added the reviewed implementation narrative, development comparison and sanitized cold timeline. The sourcing and visualization sections have stable IDs. Keep preview status until evidence changes. |
| Admin | Plain-text editing, drag, preview, optimistic saves and JPEG cropping. | Added contribution, removal and ordering controls, revision list, restoration, discard and next transition. Formatting is deliberately limited to escaped text and subheading syntax. No arbitrary HTML. |

The reader uses the existing FastAPI, SQLite and JavaScript stack. No additional runtime dependencies. The public adapter reads configuration, cached OpenAPI, the local manifest and aggregate SQL. It does not call model discovery or search. The published page, data and export authorization check share server-side visibility. Draft previews run inside the authenticated editor. The archive records a role, not a personal identity. Retain and restrict both databases. Older API-created nonstandard images or identifiers that collide with controls may need correction before saving. Existing stored rows remain intact.

## Before and after

| Measurement | Before | After |
|---|---:|---:|
| Default sections | 26 | 33 |
| Guide tests passed / failed / skipped with available browser checks | 2 / 0 / 0 | 10 / 0 / 0 |
| GET /docs median ms | 4.36 | 5.05 |
| GET /docs/data median ms | 3.45 | 4.12 |
| Shell / initial JSON bytes | 25,475 / 10,003 | 38,243 / 22,490 |
| Navigation to visible problem section, one observation in ms | 149 | 204 |
| Print pages, A4 | 9 | 17 |
| Viewport widths with page overflow | 0 of 8 | 0 of 8 |

Seven warmed local loopback fetches per route, median wall time including response body, uncompressed bytes excluding headers. Measurements used the mock API and disposable storage. Larger documents transferred more bytes. Host load varied and a single navigation is insufficient to infer a speed change. An initial baseline attempt timed out opening the editor under load. Repeating with a longer test wait succeeded. An initial search traversal error was corrected and retested.

Local artifacts are outside Git in the workspace sibling directory `../docs-check`. Open `comparison.html` for matching before and final captures. Both folders contain home, problem, architecture, ai, analytics, features, team, editor, drawer and print PNGs, plus guide.pdf and guide.md. Chrome used 1366 × 840 and 390 × 840 for the drawer. PDFs were generated with print media and disclosures expanded. All 33 headings were extracted. No words fell outside page coordinates or matched the checked private editor labels. The first page and benchmark table were visually reviewed. Remaining page breaks were not individually inspected.

## Regression runs

- Baseline workflow and run-store tests passed 21 cases. An initial path probe for test_api.py collected nothing because that file does not exist.
- Python pytest with the Chrome option enabled passed 500 and skipped 82 optional retrieval and model tests. Those opt-in suites ran separately below.
- Separate offline reviewed RAG run passed 80. Isolated live Ollama lifecycle passed 1. Local LLM suite with live screening passed 32, including tests also present in the default suite. Do not add these counts together.
- The five-tool MCP smoke check passed with local Llama, including replay, persisted timeline and HTML. Node passed 28 n8n JavaScript tests. No new live n8n deployment was performed.
- Flutter passed 87 tests and the web release build. **FAIL** for clean analysis, with one existing curly_braces_in_flow_control_structures diagnostic at test/preflight_test.dart line 21. That file was left unchanged.

## Acceptance case ledger

Ranges include every intervening ID. PASS describes the local checks named here. PARTIAL identifies a narrower verification scope. H and G include manual source review. No independent security, scientific or accessibility certification is implied.

| Cases | Result | Method and scope |
|---|---|---|
| A01–A05, A07–A08 | PASS | HTTP, rendered Chrome reload and deep link, Swagger and OpenAPI paths, missing path 404 |
| A06 | PARTIAL | Compiled Flutter and local rewrite replay passed. Hosted Vercel untested |
| B01–B09, B11 | PASS | HTTP and time-boundary checks including final minute, manual override and invalid windows |
| B10 | PASS | Chrome 3 hours from midnight displayed 02:59 inclusive |
| B12–B13 | PASS | Expiry cleared the open reader. Page, data and the check used by both exports returned 403 |
| C01–C09 | PASS | Missing, short, rejected and both accepted roles, logout, public JSON and export inspection |
| D01–D07 | PASS | Browser edit, custom section, arrow reorder, draft round trip, preview and publish |
| D08–D13 | PASS | Stale revision, history, second restoration, version and private draft assertions, unload warning and rejected content |
| E01–E11 | PASS | Browser profile fields, removal, PNG crop to 320 px, initials, move, invalid SVG, size and email rejection, retained legacy profile |
| F01–F05, F08–F09, F12–F14 | PASS | Manifest comparison, aggregate run and job fixtures, absent runtime/storage, unknowns, patched model factories and private sentinel checks |
| F06–F07 | PARTIAL | Verified local model and MCP separately. Dashboard exposes configuration and prior verification only. No downstream health probes |
| F10–F11 | PASS | Delayed snapshot beyond 10 seconds, successful access recheck and visible stale label |
| G01–G09 | PASS | Source review against snapshot, graph, gateway, model options, benchmark reports, Flutter sourcing and analytics scope. No independent lab testing |
| H01–H04 | PASS | Browser script, SVG and unsafe-link text remained inert. Invalid portrait type rejected |
| H05–H12 | PASS | HTTP malformed and oversized bodies, rejected writes, private response inspection, no-store, IDs and member checks |
| I01–I05 | PASS | Title and body highlighting, empty search, slash, Enter, Escape and copied query plus hash |
| I06–I10 | PASS | Chrome print and Markdown, Unicode, expanded diagram text and access checks |
| J01–J08, J11–J14 | PASS | Chrome widths 320, 360, 390, 768, 1024, 1366, 1440, 1920. Responsive diagrams, long text, scroll width and reduced-motion emulation |
| J09–J10 | PARTIAL | CSS zoom 125% and keyboard workflows checked. Native browser zoom and screen-reader audit outstanding |

## Files and handoff

- README.md, docs/SHOWCASE.md and docs/SHOWCASE_VERIFICATION.md cover setup, verified limits and this report.
- apps/flutter/lib/main.dart and tools/dev.py preserve documentation navigation.
- services/algamask/showcase_api.py and services/algamask/showcase/{app.js,index.html,style.css,sections.json,legacy.json} implement the reader, editor, upgrade and archive.
- tests/test_showcase.py and tests/showcase_browser.cjs cover isolated HTTP and Chrome regressions.

Follow [local startup, administrator access, recovery, deployment checks and integration instructions](SHOWCASE.md). The lead should verify durable storage, private routing and actual hosted content before announcing availability. Review the upgraded draft and contact approvals before any publication.
