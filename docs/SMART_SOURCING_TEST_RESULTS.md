# Smart Sourcing test results

Recorded on 22 December 2026, Asia/Dhaka. Commands were run from
`apps/flutter` with Flutter 3.47.5 and Dart 3.13.4.

## Baseline before implementation

| Check | Result |
| --- | --- |
| Git commit | `592fd21fae04961f4791557fe4fe9207167b752a` |
| Flutter tests | 46 passed |
| Flutter analyze | No issues |
| Release web build | Succeeded, `build/baseline-web` 74,543,993 bytes |

## After implementation

| Suite | Total | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| Existing Flutter tests | 46 | 46 | 0 | 0 |
| Smart Sourcing logic tests | 20 | 20 | 0 | 0 |
| Smart Sourcing widget tests | 17 | 17 | 0 | 0 |
| Full Flutter suite | 83 | 83 | 0 | 0 |
| Flutter analyze | — | No issues | 0 | 0 |
| Release web build | — | Succeeded | 0 | 0 |
| Live frontend-to-backend screening | 1 | 1 | 0 | 0 |

## After review fixes (22 December 2026)

Recorded from `9b456e6` on `main`. The independent review defects were
reproduced first, then corrected.

| Check | Before fix | After fix |
| --- | --- | --- |
| Unknown-price fixture recommendation | Shwapno, known subtotal BDT 280 | Meena Bazar, fully priced known subtotal BDT 610 |
| Decimal package price BDT 320.75 | Parsed as 32,100 poisha | Parsed as 32,075 poisha |
| Decimal basket total for one 500 g oats pack at BDT 320.75 | Would have used 32,100 poisha | 32,075 poisha; usage 1,283 poisha; two packs 64,150 poisha |
| Orange peel mapping | Dried orange peel / dried | Raw orange peel / raw |
| Ingredient compatibility | Dried peel / oil / extract could match `IF-ORANGE-PEEL` | Declared form and family must match the raw-peel mapping |
| Full Flutter suite | 87 passed | 139 passed after remaining edge-case tests (analytics merge included) |
| Flutter analyze | Unrelated `preflight_test.dart` info from `23e9dda` | Same unrelated info; no new Smart Sourcing findings |
| Release web build | Succeeded | Succeeded; catalogue asset 13,157 bytes; current build 74,753,122 bytes |

| Suite | Total | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| Smart Sourcing logic tests | 20 | 20 | 0 | 0 |
| Smart Sourcing regression tests | 28 | 28 | 0 | 0 |
| Smart Sourcing widget tests | 21 | 21 | 0 | 0 |
| Decimal money tests (Dart VM) | 4 | 4 | 0 | 0 |
| Decimal money on compiled Flutter web | 9 cases | 9 | 0 | 0 |
| Full Flutter suite | 139 | 139 | 0 | 0 |

The required citrus revalidation run `97a79367-9ce6-46f7-9d73-adca7d8bbaf0`
used spirulina, 7% inclusion, 44 g, citrus, protein ≥ 8 g and energy ≤ 150 kcal.
All three recipe options exposed sourcing, extracted stored IDs and grams,
kept raw orange peel missing from every example catalogue, and returned three
illustrative alternative markets.

The live screening check used the local development backend at
`http://127.0.0.1:8000` and `test/live_screening.dart`.

A real citrus screening run `5f7b4255-66ce-4422-9f80-2baa33dead19` returned
three recipe options. Smart Sourcing extracted the stored ingredient IDs and
grams, marked raw orange peel missing from all three simulated catalogues, and
suggested the three alternative markets.

A cocoa-spice run `bb61d3f1-090f-48d6-bc47-fc8efe665481` produced complete
example baskets. For recipe `S25-1-PF30`, Meena Bazar was the lowest complete
illustrative basket at BDT 5,440.

## Mandatory case coverage

Logic tests cover extraction A01–A16, catalogue B01–B15, calculations C01–C20,
recommendation D01–D15 and availability/markets E01–E13. Widget tests cover
shopping-list interactions, history entry, navigation, disclosure, responsive
widths, empty/error states and scientific-result preservation.

Individual outcomes are listed in
[smart_sourcing_test_results.json](smart_sourcing_test_results.json).

## Remaining-gap verification (22 December 2026, Asia/Dhaka)

Code for duplicate ingredient IDs, GPS/live-inventory wording, and dedicated
edge-case tests is on `main` from `0486e51`. Documentation in this file was
updated after live UI verification. Nothing in this documentation pass was
committed.

| Defect | Input | Expected | Before | After | Result |
| --- | --- | --- | --- | --- | --- |
| Unknown-price ranking | Oats 20 g, dates 10 g, peel 1 g; Shwapno oats price null | Fully priced partial basket wins | Shwapno, BDT 280 + 1 unknown | Meena Bazar, BDT 610 | pass |
| Decimal package price | BDT 320.75 | 32,075 poisha | 32,100 poisha | 32,075 poisha | pass |
| Decimal basket total | One 500 g oats pack at BDT 320.75 | Purchase 32,075 poisha | Would have used 32,100 | 32,075; usage 1,283; two packs 64,150 | pass |
| Orange peel mapping | `IF-ORANGE-PEEL` | Raw orange peel / raw | Dried orange peel / dried | Raw orange peel / raw | pass |
| Ingredient compatibility | Dried peel or citrus oil mapped to `IF-ORANGE-PEEL` | Rejected | Could match | Unmatched / unavailable | pass |

Saved-run engine revalidation (9 files, 27 recipes) passed. Citrus run
`97a79367-9ce6-46f7-9d73-adca7d8bbaf0` kept raw orange peel missing, recommended
Shwapno for `S25-2-MW30` as a partial basket (BDT 5,450 known subtotal), and
returned three alternative markets.

Live browser verification used the compiled web client against
`http://127.0.0.1:8000`. Find ingredients opened Smart Sourcing from that
saved citrus report. Disclosures named simulated prices/stock, no live
inventory, no GPS collection, and that suggested markets do not guarantee
stock. Shopping-list checkboxes, supermarket switching, in-app back, and
browser back all returned to the original report. Widths 320, 360, 390, 768,
1024, 1366 and 1920 px showed wrapping names, separate `৳` / `BDT` labels, and
no overlapping prices. `flutter test --platform chrome` hung because the test
server 404s CanvasKit; decimal identity was instead confirmed on compiled
Flutter web (`DECIMAL_WEB_PASS cases=9`).

## Unavailable or limited checks

- Browser GPS and live map checks were not applicable; those services are not
  implemented.
- MCP compatibility was not re-run as a separate live server check. Smart
  Sourcing does not modify MCP code.
- Backend unit tests were not required because no backend files changed.
- `flutter test --platform chrome` did not complete: CanvasKit files 404 from
  the Flutter test server on this Windows SDK. Decimal money was checked on
  compiled Flutter web instead.
- `tmp_actual_runs_test.dart` listed gitignored `var/smart-sourcing-review`
  and failed on a clean checkout. It is replaced by committed fixtures under
  `apps/flutter/test/fixtures/smart_sourcing/` and
  `sourcing_recipe_compatibility_test.dart`. An optional integration test
  reads local saved runs only when `ALGAMASK_SOURCING_SAVED_RUNS=1`.

## Build size

| Artifact | Bytes |
| --- | --- |
| Baseline release web | 74,543,993 |
| Upgraded release web | 74,616,787 |
| Review-fix release web | 74,621,410 |
| Remaining-gap release web | 74,753,122 |
| Ranking-and-fixture release web | 74,753,426 |
| Smart Sourcing catalogue assets | 13,157 |

The upgraded release build is 72,794 bytes larger than the baseline build.

## Ranking determinism and portable fixtures (22 December 2026, Asia/Dhaka)

Recorded from `24c2115` on `main`. Failing permutation tests were added
before the ranking change. Nothing in this pass was committed.

Independent reproduction used three partial quotes: A oats 900, B dates 100,
C oats 100. A and C have the same fully priced ingredient set, so A must never
outrank C. Before the fix, `List.sort` mixed cost comparison with name
comparison and was not transitive.

| Quote order | Before | After |
| --- | --- | --- |
| ABC | A | B |
| ACB | C | B |
| BAC | A | B |
| BCA | B | B |
| CAB | C | B |
| CBA | B | B |

After the fix, dates (`IF-DATE-DRIED`) sorts before oats as a canonical
available set, so B wins every permutation. Pairwise, C still outranks A.
Input quote lists are not mutated.

| Check | Before fix | After fix |
| --- | --- | --- |
| Six A/B/C permutations | A, C, A, B, C, B | B, B, B, B, B, B |
| A versus C | C cheaper, but A could still win from other orders | C always outranks A |
| `tmp_actual_runs_test.dart` | Failed on clean checkout (`Directory.listSync` of `var/smart-sourcing-review`) | Removed; committed fixtures under `test/fixtures/smart_sourcing/` |
| Default Flutter suite | 139 passed with that file deleted locally; the committed temp test still depended on local `var/` | 157 passed, 1 skipped (optional saved-run integration) |
| Optional saved runs | Required local `var/` files | `ALGAMASK_SOURCING_SAVED_RUNS=1` passed locally (9 files); skipped by default |
| Flutter analyze | Unrelated `preflight_test.dart` info from `23e9dda` | Same unrelated info; no new Smart Sourcing findings |
| Release web build | 74,753,122 bytes | 74,753,426 bytes; catalogue asset 13,157 bytes |
| `flutter test --platform chrome` | Hung (CanvasKit 404) | Hung again; killed after 45s; not claimed as a pass |

| Suite | Total | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| Ranking permutation / policy tests | 11 | 11 | 0 | 0 |
| Committed recipe fixtures | 7 | 7 | 0 | 0 |
| Smart Sourcing regression tests | 28 | 28 | 0 | 0 |
| Smart Sourcing logic tests | 20 | 20 | 0 | 0 |
| Optional saved-run integration | 1 | 1 when enabled | 0 | 1 by default |
| Full Flutter suite | 158 | 157 | 0 | 1 |
