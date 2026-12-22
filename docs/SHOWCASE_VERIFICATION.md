# Field guide verification · 22 December 2026

## Production release · 16:32 UTC

**PASS for the deployed guide and routing checks.** The [public guide](https://algamask.vercel.app/docs?view=guide&lang=en#ai) now opens [the expected Render page](https://algamask-api-svqk.onrender.com/docs?view=guide&lang=en#ai). This release supersedes the earlier partial verdicts below.

**Root cause.** Authenticated inspection identified the verified domain owner as [triarchy/algamask](https://vercel.com/triarchy/algamask). Its Git connection tracks `closed-gates/algamask` on main. The successful checks for `triarchy1/alga-mask` and `triarchy1/alga-mask-yskz` belonged to separate projects. The production alias had remained on the December 15 deployment from the other repository.

| Check | Before | Verified production result |
|---|---|---|
| Frontend source | closed-gates/algamask at 019e2f8 | [jawadul-codes/AlgaMask at 88b5f90](https://github.com/jawadul-codes/AlgaMask/commit/88b5f9070e0fbd88340a7b00533ed0bf8f137ed8) |
| Vercel deployment | [AtRZfAfMqr2hxu2LCEZEanYmUogE](https://vercel.com/triarchy/algamask/AtRZfAfMqr2hxu2LCEZEanYmUogE) | [A6Cq8ciARo2LaHjAysMrHzHtH2ub](https://vercel.com/triarchy/algamask/A6Cq8ciARo2LaHjAysMrHzHtH2ub), READY, alias lookup matched the promoted ID |
| main.dart.js | 2,909,071 bytes, SHA-256 `10800555b7cb1fb99f6ddb0327838afd125f066905dcfe1ced425c687d8187ab` | 3,107,532 bytes, SHA-256 `a1361038afae2ce9783eb017ad8a9066bfa29f235f473d3fde747217d2a74b1f` on both candidate and public domain |
| Desktop and mobile Chrome | 6/18 passed, six lost queries and six 404s | 18/18 passed in fresh contexts with no authentication, network interception or retries |
| Reader and admin | Slash variants failed | Both forms of /docs and /docs/admin worked. All 14 reader loads showed 33 sections with one data request each. Four admin loads reached sign-in. Anonymous state access returned 401 |
| Queries and history | Only the fragment survived | Single, combined, repeated, encoded and empty values survived. Reload, back and forward retained the query. A separate next parameter naming another site stayed on the trusted API |
| Median timings | 10 loads, frontend headers 153.5 ms, Render HTML 154.5 ms, data 81 ms, visible content 1,650.5 ms | 14 loads including recovered slash routes, frontend headers 163.5 ms, Render HTML 149.5 ms, data 73.5 ms, visible content 2,019 ms (1,525–2,641 ms) |

The production build used the tracked Flutter inputs, both repository build scripts and vercel.json from the commit above, with the build cache disabled. The deployment metadata records sourceRepository and sourceCommit. It was staged without assigning domains, tested and promoted after approval. The temporary credential Vercel CLI created during protected verification was revoked and the project protection setting verified before promotion. No application logic, public content or access schedule changed for this rollout.

**Availability caveat.** Four initial candidate loads timed out. A direct trace observed Render returning 502 for the HTML before reader JavaScript could execute. A subsequent health request took 17.4 seconds and returned 200. All four cases passed on retry. The evidence does not establish the infrastructure cause. No public load timed out after promotion. The two timing samples cover different route mixes.

**Regression evidence.** Native Chrome preserved the full link while hidden, made zero initial data requests, then one on activation and one on return. The homepage and Meet the algae navigation rendered. The independent Flutter release passed 10 routing checks and 187 default tests. The optional saved-run test passed separately using the existing two fixtures. The 11 scoped documentation tests and separate reader, migration and validation checks passed again. The prior 494 other backend passes and 82 opt-in skips are recorded below. The production health, status, access and analytics route observations remained consistent.

**Current release process.** Push reviewed changes to this repository's main branch. The private **Hourly AlgaMask sync** timer is configured to call **Sync AlgaMask main** once an hour. GitHub can delay or drop scheduled events. Multiple pushes between checks are combined into one snapshot. If nothing changed, the workflow skips the commit and build.

The private snapshot triggers the existing triarchy/algamask Vercel project. For release verification, compare the source revision in the workflow summary with the intended public commit, then check that Vercel serves the corresponding private commit on [the production domain](https://algamask.vercel.app/docs?view=guide&lang=en#ai). A successful sync alone does not establish a successful deployment. The owner can use **Run workflow** in the private repository for urgent updates. Collaborators need only push to this repository.

---

## Production reliability follow-up · 15:08–15:18 UTC

**PARTIAL.** The updated reader from [23bfce8](https://github.com/jawadul-codes/AlgaMask/commit/23bfce817f1cec69ed31e61a057c6a761dd64a10) was observed on Render at 15:14 UTC. The complete app.js matched the inline script after normalizing line endings. The public frontend still served older JavaScript. The earlier reviews below are historical. The current acceptance scope excludes profile work.

| Check | Baseline at 24c2115 | After both builds completed at 23bfce8 |
|---|---|---|
| Production revision | GitHub default branch main. Both Vercel checks green, alias SHA unknown | Render HTML includes both new guards. Vercel alias SHA still unverified |
| Frontend asset | 2,909,071 bytes, Last-Modified 07:49:36 UTC | Same bytes and SHA-256, including cache-busted GET |
| URL matrix, fresh desktop and mobile Chrome | 6 passed, 6 dropped queries, 6 returned 404 | Same result. Direct Render links preserved query and hash, including reload, back and forward |
| Old response after suspension | Delayed 403 or aborted fallback access check closed the reader, two local reproductions timed out | Both regression cases recover and current access denials still close the reader |
| Vercel HTML headers, median | 157 ms | 153.5 ms |
| Render HTML complete, median | 145 ms | 154.5 ms |
| Guide data request, median | 71.5 ms | 81 ms |
| Navigation to visible AI section | Median 1,521.5 ms, range 1,251–1,704 | Median 1,650.5 ms, range 1,254–2,390 |
| Documentation regressions | 11 unmodified tests plus scoped Chrome checks passed before injecting the two errors | 11 passed plus separate reader, validation and upgrade checks. 494 other backend tests passed, 82 skipped. Flutter 140 passed, compiled redirects 10 passed |

Each measurement round used fresh browser contexts, five successful reader loads per viewport, no network interception and no retries. Timing includes the Flutter hop. The HTML and data timings use the final document's navigation and resource timings. An intermediate run after Render updated had the same route outcomes and a 1,567 ms median to visible content. All 30 reader loads across three rounds rendered 33 sections with one initial data request. No timeout or confirmed infrastructure cold start occurred in this sample. The repair addresses a reproducible lifecycle race. It does not establish a speed improvement or explain every prior timeout.

Both GitHub checks for 23bfce8 completed successfully by 15:17:55 UTC. The final live test began at 15:18:02 UTC. Compare the domain assignment for [alga-mask](https://vercel.com/triarchy1/alga-mask/pr8m7TSvWodYfvXAvrYSTbaGRPfi) and [alga-mask-yskz](https://vercel.com/triarchy1/alga-mask-yskz/HeWYWcE7Yw65gFZTswCRouK37H5z) against the deployment returned for algamask.vercel.app. Project names and successful checks alone cannot establish ownership.

**Route evidence.** Both viewports passed /docs, /docs#ai and /docs/admin. They lost ?view=guide, ?view=guide&lang=en#ai and ?x=a%20b%2Fc&x=two&empty=#ai before the first Render request. Fragments survived. Vercel returned 404 for /docs/, /docs/admin/ and /docs/?view=guide&lang=en. The homepage and Meet the algae navigation worked. Native Chrome background navigation issued zero data requests until activation, one on activation and one revalidation on return. Direct [Render navigation](https://algamask-api-svqk.onrender.com/docs?view=guide&lang=en#ai) passed on desktop and mobile. Search and widths 320, 375, 390, 768, 1024, 1366 and 1920 passed.

**Cause and scope.** The old bundle passes only a fragment to the launcher. Vercel received the full query and Render received none. No worker served the response. Live SHA-256 was `10800555b7cb1fb99f6ddb0327838afd125f066905dcfe1ced425c687d8187ab`. The fresh Flutter 3.47.7 release was 3,106,918 bytes, SHA-256 `0b419991bef0118ca53cd52f4a6fa7b5a732307d73259a3717e8f108dc5fa5f2`. Vercel scripts pin 3.47.5, so compare behavior and commit metadata as well as bytes. The source already preserves query and fragment and has all four exact rewrites. No redirect, build, caching or polling change was needed.

**Access and verification.** Both [alga-mask](https://vercel.com/triarchy1/alga-mask/ArnGTa3dRDJ2gAsrwAw1KUYmUMbo) and [alga-mask-yskz](https://vercel.com/triarchy1/alga-mask-yskz/EDdsRY4itB5si6nVPbZkbzst6ngt) deployment records for 24c2115 required login. Vercel's unauthenticated alias lookup returned 403. The project owner can use [vercel inspect](https://vercel.com/docs/cli/inspect) with `vercel inspect https://algamask.vercel.app --scope triarchy1` and confirm the exact domain under project settings. If the alias belongs to another scope, check that scope. Follow [production rollout](#production-rollout) using the existing owning project and main containing 23bfce8. Check the preview URL before [promoting](https://vercel.com/docs/deployments/promoting-a-deployment). No new project, credential, alias or setting was created or changed manually.

**Test scope.** Three mixed tests were deselected and their relevant portions exercised separately in temporary fixtures. These covered draft migration, input validation, reader and editor authentication, publication, rollback, expiry, hidden tabs, recovery, rapid refresh and export access. Private draft text and the temporary credential were absent from Markdown and the 18-page PDF. All 33 headings and 14 Markdown operation summaries were checked. Skips comprise 80 opt-in RAG checks and two Ollama checks. Public /docs/admin/state returned 401. The status snapshot below remained accurate. No production data changes or model runs were used for verification.

---

## Earlier verification at 596f2ce

**Production acceptance remains open.** The public frontend lost queries and returned 404 for trailing slashes during the 14:13–14:16 UTC review of main at `596f2ce`. Team Triarchy edition 1 had 33 sections and zero members. No approved profiles or publication authorization were supplied. The checks made no production edits, sign-ins, screening requests or configuration changes.

## Assignment B comparison

| Test | Previous behavior | Updated observation | Expected behavior | Result | Environment | Evidence |
|---|---|---|---|---|---|---|
| Reader and editor | Both opened | Both reached Render, 33 reader sections and a sign-in form | Open the correct page | Pass | Production | Fresh Chrome at /docs and /docs/admin, anonymous state request 401 |
| Trailing slash | Earlier local replay stripped slashes before rule lookup | /docs/, /docs/admin/ and /docs/?view=guide&lang=en returned 404 | Reach the corresponding page | Fail | Production | Vercel NOT_FOUND before Flutter started |
| Exact slash rewrites | No exact slash rules | Both added alongside existing rules | Match shell before Dart normalizes the path | Pass | Local | test_frontend_routes and compiled Chrome replay |
| Fragment and history | Anchor worked | #ai restored about 98 px from top after reload, back to #ai, forward to #demo | Preserve anchors | Pass | Production | Desktop and mobile Chrome emulation |
| Single and combined query | Query dropped | ?view=guide disappeared, ?view=guide&lang=en#ai became #ai | Keep the full query through reload and navigation | Fail | Production | First Render document request already lacked the query, both viewport modes for combined case |
| Encoded, repeated and empty values | Untested on host in prior review | x=a%20b%2Fc&x=two&empty= also disappeared | Keep order, encoding and empty values | Fail | Production | Desktop document request trace |
| Compiled redirect | Flutter source already preserved both URI components | Eight desktop and two mobile cases passed using exact rewrites, including a destination-like query value | Keep trusted origin, path, query and hash across reload and history | Pass | Local | tests/showcase_redirect.cjs, production API base, intercepted destination |
| Access and editions | 14 baseline tests passed | On, Off, inclusive start, exclusive end, two roles, stale revision rejection, publish and restore verified | Respect access, authorization and independent private draft | Pass | Local | tests/test_showcase.py, fresh SQLite and temporary keys |
| Startup and recovery | Repaired by ee5809c | Zero hidden requests, one activation request, 33 sections, rapid switching and retry worked | Recover after offline, timeout, 403, 500 and 502 | Pass | Local | visibilityChecks, recoveryChecks and accessChecks in Chrome |
| Navigation and accessibility | Earlier keyboard coverage | Search, Enter, Escape, focus return and deep links worked | Keyboard access and no reported violations | Pass | Local | axe-core on reader, drawer, login and editor, native zoom 100/125/150/200% without horizontal overflow |
| Team preview | New check reproduced one column at 768 px against a two-column reader | Editor grid rule scoped to the form. Preview matched reader breakpoints | Same columns, equal widths and row heights, 12 px gaps and consistent typography | Pass | Local | Three private sample cards, widths 320, 360, 375, 390, 768, 1024, 1366, 1440 and 1920 px |
| Profile management | Existing single-card workflow | Add, edit, reorder, remove, persist and refresh draft, replace/remove photo, reject oversized input, initials and preview checked | Center crop and readable contacts | Pass | Local | 960 × 320 stripe image to 320 × 320 JPEG, edge pixel checks and 80 px portraits |
| Draft privacy and exports | Basic draft and export checks | Profile absent from signed-out HTML, DOM, data, access, unauthorized state, Markdown and print content | Only published content exported | Pass | Local | Signed-out Chrome, all 33 titles in 18-page A4 PDF, extracted text and links checked, 33 section bodies and 14 operations in Markdown |
| Approved profile publication | No profiles | No member records published. Browser-only response exercised a populated mail link and Markdown. Publication and rollback used a team label only | Publish approved contacts and verify signed out | Blocked | Production | Owner approval and content pending, see [procedure](SHOWCASE.md#team-approval-checklist) |
| Live status | Unloaded retrieval and no configured integrations | Same values in rendered status and API snapshots | Report only observable state | Pass | Production | /health, /docs/data, /docs/access and rendered status, details below |

## Production rollout

[Reproduction](https://algamask.vercel.app/docs?view=guide&lang=en#ai) must land at [the trusted API URL](https://algamask-api-svqk.onrender.com/docs?view=guide&lang=en#ai). Vercel served the shell with the query intact. The next document request was a direct 200 from Render at /docs. There was no intervening HTTP redirect. The fragment stayed client-side. Fresh Chrome reported zero service worker registrations and no service-worker responses. A cache-busted script request also returned the same Vercel cache hit.

The served main.dart.js was 2,909,071 bytes, SHA-256 `10800555b7cb1fb99f6ddb0327838afd125f066905dcfe1ced425c687d8187ab`, Last-Modified 07:49:36 UTC. Its redirect supplied only the fragment. Commit `2e6ed26` added query preservation at 08:46:16 UTC. The fresh build supplied both values. The existing Flutter launcher uses the configured API base and a fixed documentation path. No second redirect or user-controlled destination was added.

GitHub reported both alga-mask and alga-mask-yskz completed for `596f2ce` after cancellations for `ee5809c`. Neither status identifies which deployment served algamask.vercel.app. Public version.json contains no Git SHA. The evidence identifies an older served artifact. Distinguishing an outdated domain assignment from a stale build or edge cache requires the owner's deployment dashboard.

1. In Vercel, locate the project that owns **algamask.vercel.app** under Settings → Domains. Compare the active Production deployment's source SHA with the pushed main commit. Confirm the connected repository is jawadul-codes/AlgaMask, production branch main and project root the repository root.
2. Verify Production `API_BASE_URL=https://algamask-api-svqk.onrender.com` and the repository's vercel.json settings. Install with `bash tools/vercel_install.sh`, build with `bash tools/vercel_build.sh` and serve `apps/flutter/build/web`. The scripts use Flutter 3.47.5 and compile the API base into JavaScript.
3. If the correct commit is absent, create a deployment from its Git SHA. If already present but stale, redeploy that commit without the existing build cache. Verify its preview, promote the verified build to Production when authorized and confirm the public domain points to it. Do not redeploy an older revision. For the preview-grid correction, verify the Render API release includes the updated packaged showcase CSS and retains the existing data volume and credentials.
4. In fresh desktop and mobile Chrome, disable cache, preserve the network log and repeat the route matrix above. Confirm /docs/ and /docs/admin/ resolve, no credentials appear in URLs, the first Render request has the original query, #ai scrolls into view and reload/back/forward retain it. Check the served bundle and source SHA again if the alias differs from the deployment. Production acceptance requires this live check.

## Status evidence and dependencies

- The API responded 200 in development mode with retrieval policy auto, runtime not_loaded and extractive explanation provider. No inference ran. The public configuration does not establish model availability.
- Ollama, MCP and n8n each reported **Not configured**. The gateway flag was false, so the page displayed direct backend screening. Workflow execution and prior integrated verification were unknown. Configuring a service or reaching its health endpoint alone cannot establish a successful workflow. An operator's dated check is historical evidence only.
- GET /analytics/summary appeared among 14 registered operations. Run statistics were null, matching “Run storage unavailable or uninitialized.” The cause and live analytics results are unknown. The owner can check the persistent run database, permissions and initialized tables independently of frontend deployment. Integration owners should verify runtime configuration and service reachability separately if those features are intended for this deployment.

## Assignment B regression record

- **Passed** — 14/14 documentation tests before and after, including Chrome. Backend 508 passed including the documentation suite, Flutter 140 passed, offline n8n 28 passed. Release build succeeded. The ten compiled navigation cases are separate from the Flutter unit tests. See [reproduction commands](SHOWCASE.md#regression-checks).
- **Failed** — zero final local test failures. Hosted slash routes and query preservation failed as listed above. Flutter analysis returned one existing informational diagnostic at `test/preflight_test.dart:21:13` about braces.
- **Skipped** — 82 backend tests, comprising 80 opt-in reviewed RAG checks and two Ollama-dependent checks.
- **Blocked** — identifying the exact live alias SHA, any necessary dashboard changes and approved profile publication. No fictional member was published. Real workflow execution, model inference and production writes were outside this review.
- **Files** — vercel.json, services/algamask/showcase/style.css, tests/test_showcase.py, tests/showcase_browser.cjs, tests/showcase_redirect.cjs, docs/SHOWCASE.md and docs/SHOWCASE_VERIFICATION.md.

---

## Earlier reliability review through 596f2ce

**PARTIAL for public submission.** The local fixes are verified. The observed Vercel bundle is older than the source fix. No public team profiles were supplied. No production publication, deployment, visibility or credential change was made.

## Comparison with 2e6ed26

The clean main branch was fast-forwarded to 52a322f before implementation. The next Smart Sourcing commit 0486e51 was fast-forwarded before delivery. Both changes were confined to sourcing. A final fetch brought in 1ec076a through 32e4c36. The unpublished guide commit was rebased and synchronized with the new analytics implementation. This review supersedes the readiness assessment below, which is retained for historical comparison.

| Check | Before | Current observation |
|---|---|---|
| Initially hidden | 0 data requests and 0 sections after activation. Stuck at “Opening field guide…” | 1 real request, 33 sections and the requested AI anchor after activation |
| Recovery | First hidden load could never resume. Initial error screen had a reload link | Browser retried after offline, timeout, 403, 500 and 502 responses |
| Route and query | Hosted /docs?view=guide#ai reached /docs#ai | Local release with production API base retained both. Hosted rollout pending |
| Public content | 33 sections, 0 profiles on the hosted guide | 33 local defaults, 0 real profiles. Existing installations require draft review |
| Status | Configuration and historic inference only | Cached local discovery, prior checks, unknowns, gateway configuration and analytics capability |
| Refresh | 30 or 60 seconds, hidden suspend with faulty startup | Same cadence, no hidden polling. Revalidate on return and ignore superseded responses |
| Sourcing | Brief overview | Reviewed through 0486e51, including price precision, availability, forms and incomplete baskets |
| Analytics | Unknown | Implemented locally. The report and History views are documented and GET /analytics/summary is detected from route metadata |
| PDF | 17 pages with dark cover. Two pages inspected in prior review | All 18 A4 pages rendered and visually inspected. Light cover, grouped diagrams and intact benchmark table |
| Markdown | Download and benchmarks checked | All 33 titles and bodies, diagram alternatives, references, limitations, 14 API summaries, runtime context and isolated team data verified |
| Responsive and accessibility | Eight widths and CSS zoom | Same widths, landscape, native Chrome zoom 100/125/150/200%, keyboard and automated axe checks |
| Authentication and publishing | Two key roles, drafts, conflict handling, revisions and rollback | Existing HTTP checks passed. Added profile editing, private refresh, publish and restore in disposable storage |
| Scheduling | On, off and exclusive end checked | Exact boundaries retained. Hidden expiry, manual disable, version changes and both export gates checked |
| Documentation suite | 10 passed in Chrome. New hidden regression failed before correction | 14 passed with Chrome, including the center-crop pixel check and previous-seed upgrade. The earlier 13-test revision also passed with the Edge executable override |

## Root causes and deployment handoff

The original refresh skipped hidden documents, then visibilitychange required a model that could only be populated by that skipped request. The handler now requests data on activation regardless of initialization. A generation counter rejects responses from before suspension or closure. The reader hides the previous edition until the server checks it again. The request guard prevents overlap. An expired timer clears the page and access is always rechecked before app exports. Browser history restoration reloads the document.

In a fresh Chrome session, [the public URL](https://algamask.vercel.app/docs?view=guide#ai) reached the Vercel shell with its query. The first request to Render already lacked the query. The resulting browser URL retained #ai. Both frontend responses were cache hits. Hosted main.dart.js reported a Last-Modified time of 07:49:36 UTC, before 2e6ed26 at 08:46:16 UTC. Its compiled redirect supplied one URI component. The new release passes both query and fragment. This isolates the discrepancy to the served frontend artifact. The observation cannot distinguish an old deployment from edge caching.

The compiled release was exercised with local Vercel rewrite replay and the outbound API navigation mapped to disposable FastAPI. It preserved /docs, #ai, ?view=guide#ai, ?view=technical, /docs/admin, repeated keys, encoded spaces and slashes, empty values and trailing slash normalization. Reload, copy, back and forward were checked. Empty, relative invalid and loopback HTTP API bases were simulated in the compiled bundle under HTTPS. None navigated away. No Flutter or rewrite changes were needed.

**Lead action.** Redeploy current main to Vercel with the intended HTTPS API_BASE_URL. Verify the production alias and bundle age, then open the public URL in a clean browser and confirm the first backend request contains the query. Deploy the matching API and showcase files together. Back up SQLite, refresh defaults in the private editor, review changes and approve separately. No hosted fix is claimed here.

## Monitoring and team handoff

- A temporary loopback Ollama instance reported the model available and unloaded. A stateless MCP test instance answered initialization and listed all five tools. Search stayed unloaded and no run database was created. No tool execution or generation was requested. The test used an ephemeral MCP port by substituting the test connection only.
- Automated fixtures checked the fixed n8n readiness request, cached simultaneous visitors, sanitized outages and last success, model states, disabled access and analytics route presence and absence. A service check cannot prove webhook execution. No live n8n workflow or end-to-end gateway execution was performed in this review.
- Duplicate ingredient IDs suppress the sourcing action, and the updated preview explicitly disclaims GPS collection and stock guarantees. Teammate 3’s latest catalogues use Shwapno, Meena Bazar and Agora as simulated examples only. The guide describes the checklist, incomplete basket rules and three fictional alternatives. The verification has no partnership or stock implications.
- Teammate 4’s report visualizations and [History → Analytics](DATA_VISUALIZATION.md#run-and-demonstrate) use stored results and local aggregates. We reviewed the ingredient doughnut, nutrition and timing bars, target margins, evidence filters and UTC history grouping. The guide links to the walkthrough because the Flutter tab has no dedicated web route. The status adapter reads the registered operation without querying history. No parallel analytics implementation was created. Coordination with the two owners is documented here for handoff. No direct messages were sent.
- The lead must supply an approved name, role, public email, contribution and display order per person. Include a consented portrait or select initials. Confirm the team label and permission to publish each profile. No profile details were inferred from repository history.

## Verification record

- Python with the Chrome suite enabled passed 508, failed 0 and skipped 82. The 82 opt-in tests require reviewed retrieval or live model fixtures. Their historical results below are separate from this run. No blocked core checks.
- Node n8n tests passed 28/28. Flutter passed 115 tests before integration, 124 after 0486e51 and 140 after the analytics merge. The new saved-run test needs local files in var/smart-sourcing-review. Two development API screens using disposable storage produced eligible reports for that test. These ignored fixtures are excluded from Git. The release build succeeded. **FAIL** for clean Flutter analysis due to the existing curly_braces_in_flow_control_structures diagnostic in test/preflight_test.dart at line 21.
- Simulated visibility covered five minutes hidden, repeated transitions, in-flight activation, a burst of refresh clicks, real HTTP data, scheduled closure and a persisted pageshow event. These are controlled browser events, not a guarantee of browser-specific cache admission. Normal load and actual hosted navigation were checked separately.
- Browser checks used 320, 360, 390, 768, 1024, 1366, 1440 and 1920 px plus 844 × 390 landscape. Fresh temporary Chrome profiles reported device pixel ratios of 1, 1.25, 1.5 and 2. Viewport and scroll widths matched. Long names, emails, titles and unbroken technical text were tested. Axe reported no violations on desktop, mobile drawer, sign-in and editor after fixes. Search, Escape focus return and keyboard selection were exercised. Native dialogs remain browser managed. No screen-reader certification or exhaustive assistive-technology audit.
- With an active search and closed sections, both app exports rechecked access. Chrome printed with disclosures expanded. All PDF headings were present, no extracted words fell outside page bounds and no private editor controls appeared. Page groups 1–6 cover the pitch and architecture, 7–12 cover the diagrams, technical guide and status, 13–18 cover benchmarks, governance, team, API and history. No blank, clipped or overlapping pages were observed. Markdown comparisons accounted for escaped angle brackets. Both export controls were blocked on closure, expiry and failed verification. A newer version caused a reload instead of exporting stale content.
- Local QA artifacts live outside Git in the workspace sibling directory ../docs-check. Open review-comparison.html for before/after captures, hosted.png for the routing capture, and review-exports/ for guide.pdf, guide.md, three page contact sheets and section screenshots.

## Changed files in this review

- services/algamask/showcase_health.py and services/algamask/showcase_api.py implement monitoring and the publication recheck.
- services/algamask/showcase/app.js, index.html and style.css cover activation, accessibility, monitoring and print.
- services/algamask/showcase/sections.json and legacy.json update seed text and recognize untouched previous defaults. There is no schema migration.
- tests/test_showcase.py and tests/showcase_browser.cjs add protocol, recovery, profile, export and access checks.
- docs/SHOWCASE.md and docs/SHOWCASE_VERIFICATION.md contain the runbook and results.

---

## Historical review of 2e6ed26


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
