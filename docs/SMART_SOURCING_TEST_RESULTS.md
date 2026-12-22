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
| Orange peel mapping | Dried orange peel / dried | Raw orange peel / raw |
| Full Flutter suite | 87 passed | 115 passed |
| Flutter analyze | Unrelated `preflight_test.dart` info from `23e9dda` | Same unrelated info; no new Smart Sourcing findings |
| Release web build | Succeeded | Succeeded, catalogue asset present |

| Suite | Total | Passed | Failed | Skipped |
| --- | --- | --- | --- | --- |
| Smart Sourcing logic tests | 20 | 20 | 0 | 0 |
| Smart Sourcing regression tests | 25 | 25 | 0 | 0 |
| Smart Sourcing widget tests | 20 | 20 | 0 | 0 |
| Full Flutter suite | 115 | 115 | 0 | 0 |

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

## Unavailable or limited checks

- Browser GPS and live map checks were not applicable; those services are not
  implemented.
- MCP compatibility was not re-run as a separate live server check. Smart
  Sourcing does not modify MCP code.
- Backend unit tests were not required because no backend files changed.
- End-to-end browser clicking of Smart Sourcing on the compiled web client was
  not automated. Widget tests exercised the sourcing screens at 320, 360, 390,
  768, 1024, 1280, 1366 and 1920 px. The release web home screen loaded at
  desktop and 390 px.
- MCP compatibility was not re-run as a separate live server check.

## Build size

| Artifact | Bytes |
| --- | --- |
| Baseline release web | 74,543,993 |
| Upgraded release web | 74,616,787 |
| Review-fix release web | 74,621,410 |
| Smart Sourcing catalogue assets | 13,157 |

The upgraded release build is 72,794 bytes larger than the baseline build.
