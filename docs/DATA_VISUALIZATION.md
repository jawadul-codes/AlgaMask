# Data visualization and analytics

Implemented on main from baseline `9b456e6`, using Flutter-native components and MIT-licensed fl_chart 1.3.2. No subscriptions, external trackers, new databases or paid services. Production deployment is outside this change.

## Features and data mapping

| Upgrade | Presentation | Authoritative source |
|---|---|---|
| DV-01 | Protein/energy/sugar bar views, exact values and original comparison table | `impact.nutrition[formulation_id].per_serving` |
| DV-02 | Target indicators and signed margins | `request` targets and nutrition estimates |
| DV-03 | Selectable ingredient doughnut with complete text list | `formulations[].ingredients`, `total_g` |
| DV-04 | Evidence counts, categories, applicability distribution and filtered notes | `evidence`, `generation.claims`, `interpretation.evidence` |
| DV-05 | History Analytics tab, count indicators and refresh | SQLite unique-run relation shared with History |
| DV-06 | Duration bars with event/attempt/status labels and recorded total | `timeline` |
| DV-07 | Outcome/algae distributions, activity and available candidate audit | History summary and `impact.screening` |
| DV-08 | Date/algae/status filters, responsive wrapping, accessible numeric equivalents | Read-only existing data |
| DV-09 | Calculation/API/responsive/regression tests and benchmarks | Isolated local fixtures and recorded RAG report |

`analytics/` separates deterministic extraction/calculations from report widgets, dashboard and shared chart components. Existing report integration is one expandable Visual analytics section. Tables, detailed timelines, original citations and Smart Sourcing remain available.

## Metric dictionary

| Metric | Calculation | Unit / limitation |
|---|---|---|
| Protein, energy, sugar | Backend estimate unchanged | g, kcal, g; unknown is unavailable |
| Protein margin | actual − minimum | g; display rounding does not decide eligibility |
| Energy/sugar margin | maximum − actual | kcal / g; nonnegative meets numeric target |
| Ingredient share | grams / sum of input grams × 100 | % input mass, never % finished-product nutrition |
| Evidence notes | Retrieved record count | Notes are not independent studies |
| Identified unique sources | Distinct recorded source ID, falling back to URL | Missing identifiers excluded; aliases are not inferred |
| Selected claims | Recorded generation claim count | Does not imply proven recipe effectiveness |
| Evidence distribution | Counts by recorded category or trusted interpretation label | Missing metadata stays unclassified |
| Experiment count | One job or legacy run per run ID | Retry attempts do not create experiments |
| Reports ready | Stored completed report_ready status | Historical malformed records are not independently re-screened |
| Insufficient data | Stored insufficient_data status | Scientific outcome, not technical failure |
| Technical failures | Failed or interrupted jobs | Separate from generation_failed |
| Processing | Queued or running jobs with a current lease | An expired lease counts as interrupted, including before History persists that transition |
| Algae distribution | Counts by recorded species | Unknown retained |
| Activity | Counts by UTC date/week/month | Missing timestamps excluded and disclosed |
| Recorded processing time | Sum of finite stored event durations | ms; partial coverage includes the timed and total event counts. No durations displays unavailable. A measured zero remains zero |
| Correction cycles | Maximum recorded correction_attempt | Distinct from job retry attempt |
| Candidate audit | Existing scalar audit metadata | Unselected does not imply rejected |

History and Analytics apply inclusive UTC calendar-date filters. Both exclude malformed dates from date-filtered results. The summary reads a committed SQLite snapshot, including legacy runs, and can run alongside a reserved writer. A missing database produces an empty summary without creating storage. Corrupt or unsupported stores return a storage error.

Ingredient percentages require complete positive finite masses and a sum within the existing 0.001 g tolerance of total_g. Zero targets have numeric margins but no ratio indicator. Missing targets are never invented. Bars begin at zero; nutrition units use separate views. Exact numeric alternatives are always present. Charts do not modify scientific records, rerun RAG or generate new recipes.

## Backend contract

`GET /analytics/summary?since=YYYY-MM-DD&until=YYYY-MM-DD&algae=spirulina&status=report_ready&grouping=auto`

Optional filters use History statuses/species. Dates are inclusive UTC calendar days. Invalid ranges and unsupported values return 422. Explicit grouping supports daily, weekly (Monday start), monthly. Auto chooses daily through 90 days, weekly through 365 days and monthly thereafter. All locally accessible history is the default.

The typed response contains total, outcomes, algae, activity(period/count), missing_timestamps, grouping, timezone, scope and generated_at. SQL aggregates the shared History relation; only summary counts are returned. No full-report N+1 requests. SQL values are parameterized. Dashboard changes issue one summary GET; stale responses are ignored. Recipe interactions issue no requests. Refresh and remount update data; no streaming claim is made.

This endpoint inherits main's local single-user deployment scope. It is not a cross-user hosted analytics service. Do not expose main's API publicly without its separate hosted access controls. The query does not expire jobs or write run records; stored states reflect the last job lifecycle update. Existing connection initialization may create/migrate a newly configured SQLite database.

```mermaid
flowchart LR
  R[Existing screening results] --> V[Flutter report adapters]
  E[Scientific evidence and interpretation] --> V
  L[LangGraph recorded timeline] --> V
  S[SQLite jobs and saved runs] --> A[FastAPI analytics summary]
  F[Date algae outcome filters] --> A
  A --> D[History Analytics dashboard]
  V --> C[Deterministic chart values]
  C --> U[Interactive charts and numeric alternatives]
  D --> U
```

## Run and demonstrate

Start with `python3 tools/dev.py` after the repository's normal local RAG setup. Run a screening, or reopen one from History. Expand **Visual analytics**, switch Protein/Energy/Sugar, select a recipe, inspect target margins, ingredient shares, evidence categories and recorded stage durations. Full citation details remain in the existing Sources section. Open History → Analytics; filter algae/outcome/date, reset or refresh, then return to Experiments to reopen the report.

Tests: `cd apps/flutter && flutter test`; `flutter analyze`; `flutter build web --release`. Backend: `uv run --extra dev --extra rag --extra mcp pytest tests/algamask`.

For a 20-second demonstration: compare metrics (0–4s), targets/ingredients (4–8s), evidence (8–12s), agent timings (12–16s), History filters (16–20s). Use actual results and identify test fixtures. Suggested narration: “Compare formulation estimates, inspect ingredient composition and review cited evidence. Recorded workflow timings and filtered experiment history make each screening easier to inspect.”

## Verification and limitations

Baseline: 87 Flutter tests passed; release build 73,004 KiB. After: 103 Flutter tests passed; release build 73,132 KiB (+128 KiB, about 0.18%), including populated report tests at 320/390/768/1440/1920 px and empty historical report tests at every requested width. Backend: 494 passed, 82 skipped (optional real-model/LLM checks); MCP included. Static analysis retains the pre-existing information-level warning in preflight_test.dart:21; no new findings. See machine-readable results under `docs/analytics/`.

A real offline MiniLM screening used spirulina 7%, 44 g, citrus, minimum protein 8 g and energy limit 150 kcal. It returned report_ready in 9.64 seconds, three formulations and eight evidence notes. Reopening preserved impact data exactly. Summary counted one experiment. Browser verification confirmed History reopening, metric switching and unavailable sugar. First option: 15.49 g protein, 149.55 kcal, unknown sugar; ingredient mass shares 25/7/2/30/36% total 100%. These are estimates, not sensory or manufacturing validation.

Isolated aggregation benchmarks cover 0/1/20/105/1000 records (approximately 0.6–1.0 ms on this machine; single samples, not guarantees). Dashboard requires one summary request; chart interactions require none. No trustworthy baseline browser rendering timing was captured, so no rendering speedup is claimed. User engagement and scientific accuracy improvements were not measured.

Known limitations: chronological activity shows observed buckets rather than invented intermediate activity; very long histories render many activity rows and may need future display pagination. Source aliases with different identifiers are not automatically merged. Older schemas with absent fields show unavailable data. Comprehensive screen-reader, enlarged-text and manual touch-device certification remains outstanding. Screenshots are actual local application captures, stored under ignored `var/analytics-screenshots/`; no production screenshots or data were modified.

Hackathon claims supported: interactive data visualization, deterministic nutrition analytics, experiment dashboards, recorded workflow observability, source lineage and automated evaluation. These charts do not constitute predictive ML, evidence-quality scoring or a business intelligence platform.

Deployment settings verified in the signed-in dashboards on 2026-12-22: Vercel's algamask-beta project explicitly reports no connected Git repository and no deploy hooks. Render's algamask-api service builds codex/hosted-beta, with live commit 6ab7717. Pushing main therefore does not update either live service. Deployment settings were inspected without modification. Before pushing, the three newer upstream main commits through 0486e51 were merged to preserve teammate changes.

Post-merge verification before push: 140 Flutter tests passed and the release web build succeeded; static analysis retains only the existing preflight_test.dart informational warning. Backend plus showcase tests: 503 passed, 83 skipped. The teammate saved-run integration test required an ignored local fixture directory; it was populated with the recorded real analytics screening, without changing the test or production history.


## Correctness follow-up — 2026-12-22

Starting revision: `23bfce817f1cec69ed31e61a057c6a761dd64a10`, safely synchronized on existing main. The working tree contained only unrelated untracked artifacts, which were preserved. No dependencies, screening logic, scientific records or deployment settings were changed.

Three reproduced defects were corrected:

1. The dashboard's intrinsic-width outcome DropdownButton exceeded its 264 px content area by 35 px at a 320 px viewport with 28 px horizontal padding. History's filter card exposed the same issue in the actual navigation flow (75 px overflow in its narrower inner content area). Both now use available-width constraints, expanded dropdown content and variable-height menu rows. KPI labels use wrapping text containers and chart labels/values wrap independently, including enlarged text and large counts. Font sizes and numeric data remain intact.
2. **Reports ready** counts stored `report_ready` experiments, not individual formulations. One stored report counts once whether it has one or three recipe options. No full-report queries, multiplication by three or screening changes were introduced.
3. SQLite accepts dates such as year zero which Python cannot represent, and some SQLite versions normalize invalid calendar days. SQL now groups by both original calendar-date prefix and extracted UTC date. Each pair is validated once; only representable calendar dates contribute to scope and activity. Unfiltered summaries retain invalid-date experiment/outcome/algae counts and disclose them through missing_timestamps. Any date filter excludes unassignable dates. Date filtering follows validation of grouped counts, avoiding normalization into the wrong period. No historical records are rewritten; real SQLite errors still follow the existing 503 storage_unavailable path.

### Before and after evidence

| Scenario | Previous behavior | Current / expected behavior | Result and evidence |
|---|---|---|---|
| 320 px dashboard | Reproduced 35 px right overflow | Controls wrap within actual available width | Pass; dashboard width tests and browser capture |
| 1440 px desktop | Original desktop flow did not overflow; new label assertion failed | Desktop layout retained; correct metric | Pass; widget test and browser capture |
| All requested widths | New regression suite failed before correction | Standalone and History flow pass at 320/360/375/390/412/600/768/1024/1280/1440/1920 | Pass; 22 permanent width cases |
| One report, three recipes | Report count labelled Recipe options | Reports ready: 1 | Pass; backend fixture tests and dashboard metric tests |
| One report, one recipe | Same misleading label | Reports ready: 1 | Pass; fixture reduced only inside isolated test |
| Multiple / zero ready reports | Same misleading label | Reports ready: 10 / 0 | Pass; mocked summary tests, no report downloads |
| Year-zero date plus valid date | Reproduced HTTP 503 from ValueError | HTTP 200, total 2, one unavailable date, one activity record | Pass; FastAPI regression |
| Valid / UTC / midnight-crossing dates | Existing offset regression passed | Original UTC grouping preserved | Pass; timestamp parameter cases |
| Invalid calendar/leap dates | Not individually measured before | No normalization into fabricated activity; counts preserved | Pass; direct summary cases |
| All invalid dates / no history | Empty-history baseline passed; invalid-date cases newly tested | Empty activity, honest missing count and scope | Pass; direct/API checks |
| Date filters | Existing simple UTC test passed | Invalid dates excluded; picker uses inclusive UTC date strings; refresh preserves filters, reset clears | Pass; direct/API/widget tests |
| Daily / weekly / monthly | Simple daily/weekly baseline passed; boundaries not separately run before fix | 90 days daily; 91/365 weekly; 366 monthly; year transitions correct | Pass; permanent grouping tests |
| Retry deduplication | Existing regression passed | One experiment across retry attempts | Pass; unchanged retry regression |
| Report visualizations | Existing report tests passed | Nutrition, composition, evidence and timings preserved | Pass; analytics/history/report and full Flutter suites |
| Storage failure | Newly tested explicitly | Genuine corrupt SQLite returns HTTP 503 storage_unavailable | Pass; API regression |
| Release web build | Earlier implementation built successfully | Corrected implementation builds successfully | Pass; local release build |

Tests ran on macOS ARM64, Flutter 3.47.5/Dart 3.13.4 and Python 3.14.5, using isolated SQLite stores, mocked HTTP/service responses and the existing recorded RAG fixture. See [individual test outcomes](analytics/2026-12-22-corrections.json).

Baseline: 4 backend analytics tests, 494 full backend tests passed with 82 skipped; 140 Flutter tests passed. Added: 26 backend cases and 30 dashboard tests. Final: 30 backend analytics tests and 170 full Flutter tests pass; the full backend suite passes 520 tests with 82 skipped. Zero newly introduced failures or infrastructure-blocked checks. Original 16 report analytics tests remain included. Targeted analytics/history/report suites passed (30 tests). The full Flutter suite ran sequentially. Dependencies restored with --enforce-lockfile. Static analysis reports only the existing informational preflight_test.dart:21 warning. Release web build succeeded.

The teammate tmp_actual_runs_test.dart was not edited or deleted. Its ignored local fixture directory was already present from earlier real-screening verification, so it passed here; environments without that directory may still encounter the separately documented external fixture issue.

Browser verification used a fresh local origin to avoid the older cached Flutter bundle. Actual corrected dashboard captures at 320 px and 1440 px are retained in ignored var/analytics-fixes/screenshots/. Both show Reports ready and readable chart values. Browser summary data came from existing local test history; malformed timestamp behavior was independently exercised through FastAPI TestClient, not production history. Full screen-reader certification and physical-device touch testing remain outside this verification. Summary activity remains an aggregation of stored records, not live telemetry or a measure of recipe effectiveness.


### Upstream synchronization before delivery

While verification ran, upstream advanced to `01e2815`. It was merged without conflicts in `59d8a89`, preserving the analytics fix commit `313f7b3` and teammate changes. The upstream Smart Sourcing update itself removed tmp_actual_runs_test.dart and replaced it with committed compatibility fixtures/tests; this analytics assignment did not delete or modify that test. Full sequential Flutter verification after merging passes **188 tests** (30 new dashboard tests plus the expanded upstream suite). Backend production code did not change in this merge; the 520 passed / 82 skipped backend result still applies. Static analysis still has just the original informational warning.

Files changed by this assignment: analytics_screen.dart (responsive filters/count label), charts.dart (wrapping labels/values), history_screen.dart (bounded History filter controls), analytics.py (validated grouped dates), analytics_dashboard_test.dart (30 dashboard regressions), test_analytics.py (26 additional backend cases), DATA_VISUALIZATION.md and the separate 2026-12-22-corrections.json evidence record. No dependency or deployment changes.
