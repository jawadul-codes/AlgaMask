# Evidence integrity correction benchmarks

See [complete measured tables](INTEGRITY_RESULTS.md), [before](../benchmarks/orchestration/integrity_before.json) and [after](../benchmarks/orchestration/integrity_after.json). These measurements supersede the initial memory limitation below.

Run from the root using the existing rag environment and offline MiniLM cache. Use an empty var/base222 directory. No separate Git branch is required.

```powershell
git archive --format=zip --output=var/base222.zip e13b858 services
Expand-Archive var/base222.zip var/base222
.venv/Scripts/python.exe tools/benchmark_integrity.py before
.venv/Scripts/python.exe tools/benchmark_integrity.py after
.venv/Scripts/python.exe tools/summarize_integrity.py
```

Both fresh Python processes use the same local CPU, default screening request, development data, index, hybrid search, extractive provider and 30 uncached warm screenings. One cold measurement includes graph imports and encoder initialization. The benchmark bypasses API caching. No generative LLM is measured. Nearest-rank P95 uses the 29th observation after sorting 30 samples. Each fault has one run with controlled injection and real retrieval. Concurrent processes and filesystem caches can affect wall time. An initial baseline cold run took 51.59 s during parallel testing and was repeated to reduce contention. Single probe times cannot establish speedups.

Windows GetProcessMemoryInfo measures current and peak process working set in MiB, including native libraries. Linux reproduction uses /proc/self/status. Memory pairs are current RSS and lifetime peak. Each run also samples RSS at entry, exit and approximately every 5 ms. Samples may miss short spikes. OS peaks are cumulative through each phase. These figures exclude hosted platform overhead and other processes. Measurements stop before separate retrieval accuracy checks. Warm growth includes retained benchmark rows.

The independent mutation schedule in tools/benchmark_integrity.py uses reviewed development notes CHK-FST-2020-06719-SPI and CHK-NO-MASK with one targeted claim per trial. The suite tests 40 labelled sets containing 62 claim occurrences including repeats, 20 single-target trials and 20 with a valid companion. Two duplicate trials add a second copy. Labels follow explicit edits to values, qualifications, negative findings, units or citation fields. Raw claim validator fidelity stayed unchanged. The corrected graph now rejects changes to the evidence used for validation itself. These regression checks do not establish general scientific accuracy.

The 24 workflow rows record fault name, expected readiness, outcome, recovery, execution time, calls and trace. Events contain agent, decision, status, reason codes and duration. Missing agents were skipped. During warm screening all six stages completed once in order. The sole recoverable case repairs the second draft. Persistent invalid drafts exhaust one correction. Mutation during correction injects corruption on that second attempt. Only Chemistry repeats under the injected draft scenarios, followed by Critic revalidation. Classification scores exact reason codes for eight predefined selection, draft, exhaustion, outage, citation and missing-evidence cases. Withheld results include valid no-match and raw baseline exceptions. Trace retention is scored separately. Percentages on fractions use percentage points.

# Paired offline benchmark

[Before](../benchmarks/orchestration/baseline.json) and [after](../benchmarks/orchestration/upgraded.json) include hardware, package versions, manifest hashes and raw timings. Same Windows CPU host, Python 3.13.7, Torch MiniLM CPU, BM25 + FAISS, rc.12 and dev.11, extractive generation. The optional cross-encoder was unavailable on both runs. The first screen includes model initialization and excludes module imports. Four repetitions of three requests then produce 12 warm observations. Nearest-rank p95 is their maximum. These are single process samples without HTTP or concurrency. Timing variation cannot establish a speedup.

| Metric | Before | After | Delta | Change | Interpretation |
|---|---:|---:|---:|---:|---|
| Default Python passes |353|376|+23|+6.5%|New tests |
| Flutter passes |45|46|+1|+2.2%|New timeline test |
| Warm median ms |169.99|163.33|-6.66|-3.92%|Lower sample |
| Warm p95 ms |186.98|176.18|-10.80|-5.78%|Lower sample |
| Cold ms |12389.66|12304.87|-84.79|-0.68%|Single pair |
| Model load s |12.189|12.121|-0.068|-0.56%|Dominates cold start |
| Retrieval median ms |16.11|15.58|-0.53|-3.29%|56 queries |
| Retrieval p95 ms |19.50|19.22|-0.28|-1.44%|56 queries |
| Top 1 |54/56|54/56|0|0%|Two misses |
| Recall@3 |55/56|55/56|0|0%|One target per query |
| MRR |0.9777|0.9777|0|0%|Depth 20 |
| nDCG@3 |0.9756|0.9756|0|0%|Unchanged |
| Safety cases |18/18|18/18|0|0%|Software checks |
| Mean searches |7.33|7.33|0|0%|88 warm searches |
| Mean generation attempts |1|1|0|0%|Extractive, zero LLM calls |
| Claims returned |96|96|0|0%|Counts only |
| Recipe ID consistency |12/12|12/12|0|0%|Within repeated scenarios |
| Workflow termination |12/12|12/12|0|0%|8 ready, 4 no match |
| Timed events |0/72|72/72|+72|n/a|Six stages per run |

All 13 paired rows match on status, IDs, queries, attempts, claims count and summary length. Original 38 queries retain 38 first hits and the 18 transfer queries retain 16 first hits and 17 top-three hits. The transfer p95 changed from 192.97 to 28.15 ms, a single slowest sample in each group.

| Agent | Median ms | p95 ms | Executed without exception | Technical failures |
|---|---:|---:|---:|---:|
| Profile |0.036|0.062|12/12|0|
| Retrieval |140.231|153.632|12/12|0|
| Chemistry |0.380|0.407|12/12|0|
| Recipe |22.057|24.481|12/12|0|
| Critic |0.618|0.927|12/12|0|
| Impact |1.238|1.407|12/12|0|

Four valid no-match decisions are included in completed executions. There are no baseline per-node timers. Peak memory counters were unavailable. Search counts exclude internal encoder operations. No provider throughput, production cold start, scientific accuracy or human sensory outcomes were measured.

[Fault probes](../benchmarks/orchestration/probes.json) use doubles. All four report-ready probes passed independent formula and citation checks. No invalid report was accepted among six expected non-ready cases. One of four injected draft failures recovered, the sole recoverable one. Repeated invalid text, invalid citation and provider outage stayed blocked. These deliberately chosen cases give no field failure rate. No paired baseline recovery or independent per-claim rejection rate was collected. See [evaluation](AGENT_EVALUATION.md) for reproduction.
