# Running and inspecting screenings

Use Python 3.11+ and uv from the project root. Follow the [repository setup](../README.md) for the local reviewed index and cached models. The benchmark used the rag extra with Torch. Use a separate environment for the lightweight rag-onnx deployment profile.

```powershell
uv sync --locked --extra dev --extra rag
$env:ALGAMASK_MODE='development'
$env:HF_HUB_OFFLINE='1'
$env:ALGAMASK_RUN_DB='var/graph-integration.sqlite3'
.venv/Scripts/python.exe -m uvicorn algamask.api:app --host 127.0.0.1 --port 8148
```

In another terminal run the following from apps/flutter.

```powershell
flutter pub get
flutter test test/live_screening.dart --dart-define=API_BASE_URL=http://127.0.0.1:8148
flutter run -d chrome --dart-define=API_BASE_URL=http://127.0.0.1:8148
```

The opt-in client test writes a screening. Use a disposable local database. For manual review choose spirulina with default targets and open Agent Execution Timeline in report details. Reopen via History. The API keeps the latest step for each of six legacy trace rows, filling blocked rows for unexecuted stages. Timeline records only actual attempts. Flutter labels omitted stages skipped and hides the timeline for historical results without events. Stage duration totals exclude API, queue and storage overhead.

| Condition | Route or outcome | Budget |
|---|---|---|
| Invalid request or blocked preflight | Stop before graph | None |
| Missing diagnosis or intervention evidence | Retrieval ends with insufficient_data | None |
| Provider unavailable, connection failure, missing model or timeout | Critic blocks generation | None |
| Invalid draft or unknown chunk | Critic requests exact notes and valid IDs from Chemistry, then checks again | One shared attempt |
| Changed validated citation metadata | Critic ends with generation_failed | None |
| Mismatched grid controls | Critic sends Recipe the verified first candidate for control reconstruction | Same shared attempt |
| Empty feasible set | Critic rejects, Impact records blocked result, insufficient_data | None |
| Exhausted draft | generation_failed, no formulation | No retry |
| Invalid selection, corrupted nutrition, unsafe transition or service exception | Technical failure, sanitized node code | No automatic graph retry |

Correction clears controls and impact. Chemistry runs before screening. Recipe repair retains the verified candidates and audit and avoids a second search. The recursion limit of 12 is a backstop. A manual job retry is a new invocation. No adjustments to nutrition limits or exclusions are permitted.

Events include job identity, sequence, agent, attempt, UTC start and finish, monotonic duration, decision, summaries, counts, next agent and correction or error metadata. Failure events are stored in existing attempt JSON and separated on read. There is no migration. Events describe decisions without prompts or provider response bodies. Access controls and retention remain those of the host application. A crash before persistence can lose in-flight events.

Mock mode remains synthetic. Development evidence supports contextual explanations only. Neither screening nor correction establishes flavour masking, safe dosage, allergen clearance or physical product performance.
