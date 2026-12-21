# Local Llama 3.2 evaluation

See [setup, architecture and commands](LOCAL_LLM.md) and the [benchmark directory](../benchmarks/local_llm/).

## Environment and method

Baseline d8b7e59918712f5846b9cef56a19759d8f797e65 on main included the n8n workflow. Windows 11 Pro, Python 3.13.6, Intel Core i5-8400, 15.94 GiB visible RAM (6.30 GiB free at inspection), GTX 1650 SUPER with 4 GiB VRAM (3.2 GiB available at discovery). No machine identifiers, model weights or databases are in these results.

Ollama 0.40.25 from the official Windows portable archive ran with cloud disabled. The sole model was llama3.2:latest, 3.2B, GGUF Q4_K_M, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`. Tags advertise 131072 tokens. Actual configured contexts were 8192 and 5120. Temperature 0 and seed 42 were unchanged. Before and after used the same GPU and CPU, with automatic placement of 21 and 24 of 29 layers on CUDA respectively. An independent CPU-only API test passed using the same weights, 927 input and 47 output tokens, 19.74 s prompt evaluation and 6.19 s decoding. It is excluded from GPU comparisons.

All three modes used development data 0.1.0-rc.12, SHA-256 `0c10164b9fa0c1cfb747aeeae2f1f172e47a43351a003419c35489381b9b2e4a`, index 0.1.0-dev.11, Torch CPU sentence-transformers/all-MiniLM-L6-v2, FAISS, BM25, auto policy and cross-encoder/ms-marco-MiniLM-L6-v2. Search initialization precedes the timer. Each sample runs a full graph, checks the final claims against returned evidence, and records Chemistry wall time including validation and any correction. Screening excludes HTTP and database overhead. Retrieval calls count search queries inside one Retrieval stage.

One initial request precedes each cycle of ten [scenarios](../benchmarks/local_llm/scenarios.json). A and C ran three cycles. The original provider exhausted its timeout in every initial-series screening, so further identical cycles were stopped after one. An explicit empty-message preload took about 100 seconds during that series. A separate original-provider replay measured one cycle after driver initialization using the original generation module from Git. The replay excludes first-use GPU setup effects. The two original series are separate. The comparison includes failed attempts. It does not estimate successful legacy inference latency from timeouts. Ollama can reuse prompt prefixes, particularly on repeated cycles. No application-level generation cache was added.

## Before and after

This table pairs the first eleven requests per mode. The original column uses the replay with initialized GPU drivers. Time percentiles and per-response token medians exclude the initial request. Time percentiles use nearest rank for P95. Only complete transport responses supply token metrics. Peak working set covers the Python process and excludes the Ollama server. Ollama size and VRAM are residency snapshots, not peak system memory.

|Metric|Extractive|Original Ollama|Upgraded Ollama|Interpretation|
|---|---:|---:|---:|---|
|Initial Chemistry (s)|0.0017|27.984|13.734|Original includes correction|
|Subsequent Chemistry median / P95 (s)|0.0011 / 0.0016|25.030 / 43.940|6.015 / 7.374|19.015 s lower median to a terminal decision|
|Screening median / P95 (s)|0.585 / 2.315|25.590 / 46.171|7.047 / 7.925|Includes failed screenings|
|Prompt / output tokens|n/a|2677 / 53|1067.5 / 45|Timed-out responses have no usage counts|
|Decode tokens per second|n/a|13.37|25.43|Automatic offload differs|
|Calls / corrections|11 / 0|17 / 6|11 / 0|Six fewer calls|
|Successful corrections|n/a|0 of 6|n/a|No upgraded correction needed|
|First-pass validated|11|0|11|All successful selections retained full wording|
|Timeout / other terminal failure|0 / 0|8 / 3|0 / 0|No fallback|
|Required groups and citations verified|11|0|11|Includes mandatory limitation|
|Selected / available notes|88 / 88|0 / 88|33 / 88|Narrower explanation|
|Search queries|83|83|83|One retrieval stage each|
|Ollama size / VRAM (GB)|n/a|3.41 / 2.30|3.05 / 2.28|Decimal GB from running models API|
|Recipe and nutrition agreement|Reference|Unavailable|11 of 11|No original report passed validation|

All 30 subsequent upgraded screenings had median Chemistry time 2.148 s, P95 6.548 s, median total 3.866 s and P95 7.717 s. Across the initial and subsequent runs, Python peak working sets were 769.3 MiB extractive, 769.6 MiB original replay and 774.1 MiB upgraded. All 31 upgraded runs matched the extractive recipes and full nutrition objects. Each selected three of eight notes and passed exact equality checks including numbers, units and caveats. Initial-series original Chemistry median was 25.023 s across the ten subsequent attempts, including failed cold loads. None of its eleven runs validated. CPU utilization was not sampled systematically.

We reduced the context allocation after observing GPU memory pressure and approximately 2700 input tokens with the full original notes. Compact inputs fit a conservative 5120-token budget. Limiting output to 256 tokens leaves headroom over observed ID selections. The CPU test took nearly 26 seconds for evaluation and decoding alone, supporting the increase from 25 to 45 seconds per chat. Two discovery and chat attempts nominally fit within Flutter's 120-second write timeout before other work. Socket timeouts are not a whole-job deadline. A very slow first GPU initialization may still require preloading. Differences combine schema, prompt, context, timeout, driver state and prefix reuse. No individual change can be credited with the entire gain.

## Demonstration

In run `878815d5-9eea-46de-999b-a93889544743`, the upgraded provider took 13.734 s in Chemistry, including 7.897 s reported load time, with 16.053 s total graph duration. The model used 927 prompt and 47 output tokens. It selected CHK-FANARI-SPI, CHK-NO-MASK and CHK-NUTR-IJAERS-2021-31 from eight notes for the 7% spirulina citrus case with 44 g input, auto protein, minimum 8 g protein and maximum 150 kcal. The Critic checked the reconstructed words and citations. Of 90 screened candidates the same three were returned as in extractive run `4847c82e-d66b-4a37-a480-011101fc7a5a`.

|Candidate|Estimated protein (g)|Estimated energy (kcal)|
|---|---:|---:|
|S25-2-MW30|15.487736|149.5472|
|S25-1-PF30|14.878996|146.9600|
|S25-3-MW30|15.436476|148.3064|

Values use input mass. Missing sugar data remain unknown. The evidence does not establish masking efficacy, a safe dose or sensory acceptance. Dataset review remains incomplete. The high-protein and low-energy cases are screening constraints. The low-sugar case correctly found no verified candidate. The model selects a smaller subset, so validated coverage of mandatory groups does not imply exhaustive coverage or better scientific relevance.

## Regression and scenario evidence

The first Windows baseline had 8 failures and 30 setup errors because files protected by manifest hashes had CRLF checkout conversion. Restoring 159 files only after verifying that LF normalization reproduced their Git blobs restored the baseline to 525 passing tests in 98.50 s. No manifest, dataset or index changes were committed. An intermediate collection attempt included the new tests before their failure codes existed. The clean baseline ran only the original suite. The final suite included both real-test flags.

|Suite|Total|Passed|Failed|Skipped|Seconds|
|---|---:|---:|---:|---:|---:|
|Backend including the following subsets|557|557|0|0|151.39|
|Local adapter, readiness, wire formats and corrections|32|32|0|0|47.739|
|Real FastAPI model scenario within those 32|1|1|0|0|44.712|
|Generation and grounding|24|24|0|0|0.159|
|Generation failures|12|12|0|0|0.759|
|EvidenceSeal|32|32|0|0|1.920|
|Final validation|18|18|0|0|1.430|
|Orchestration|23|23|0|0|1.457|
|Real reviewed RAG|80|80|0|0|62.617|
|MCP server|2|2|0|0|0.568|
|Flutter|46|46|0|0|16.008|
|RAG safety|18|18|0|0|unavailable|

Subset times sum JUnit case times. Flutter also passed 46 tests before changes, static analysis found no issues and the release web build succeeded. Flutter widget tests use fixture responses. There was no manual Flutter-to-Ollama session. The live loopback MCP check passed with both providers for search, preflight, screening, duplicate replay, saved run and report. Its local model response contained the expected digest and token usage. Both accuracy runs ranked the reference first for 56/56 queries. Retrieval median was 15.12 ms before and 25.20 ms after under concurrent checks. These timings are not isolated performance measurements.

- [Individual outcomes](../benchmarks/local_llm/tests.csv) list test names, actual outcomes and available times. A01–15, D01–16 and E01–15 use test_local_llm, test_generation, test_generation_failures and test_orchestration. The wire tests inject malformed or oversized messages, duplicate fields, missing groups, changed identities and truncated generation. The repair fixture offers a valid second choice or repeats the invalid choice, verifying recovery or terminal rejection. The runtime loading flag is simulated.
- [Screenings](../benchmarks/local_llm/screenings.csv) cover B01–18. Cases 1, 2 and 3 cover each algae profile, 0 and 4 add citrus and vanilla, 5–8 vary constraints, 9 is the proof experiment. Case 0 also combines constraints. Each record includes run ID, inputs by case, selected IDs, attempts, errors, time and available transport metrics. [Example timelines](../benchmarks/local_llm/demonstrations.json) include the citrus runs. These are measured comparisons, separate from automated test counts.
- C01–36 use the [40 labelled claim checks](../benchmarks/local_llm/grounding.json), EvidenceSeal, finalization and generation tests. All labelled outcomes agreed with expectations. Modified numbers, units, negatives, qualifications, unsupported conclusions and citation changes were rejected. This tests fidelity to the supplied record, not the truth of a scientific study.
- F01–18 use [paired summaries](../benchmarks/local_llm/comparison.json), per-call counters and targeted tests. Median discovery took 6.30 ms on the replay and 5.94 ms after. Simulations cover single-note input, context overflow and concurrent independent providers. No concurrent real GPU stress test or timed keep-alive expiry test was performed. All ten real scenarios supplied eight records. No live load was inferred from a health response.
- G01–20 use the real API test, graph, persistence, preflight, Flutter and MCP checks. A historical fixture without inference metrics rendered correctly. Live temporary SQLite run `46b1a17b-64f5-49bb-9520-eb7b0738a4a1` returned a validated report and changed readiness from unverified to verified. Its selected sources were SRC-FANARI, SRC-FOODS-2024-1257 and SRC-IJAERS-2021-31. Ollama reported 2.294 s, 927 prompt and 47 decoded tokens. Run `ec146bda-de30-41bd-8b59-22255f072f24` requested an absent 1b tag and stopped with MODEL_UNAVAILABLE. Run `4379a138-7c4d-43b1-b98d-57485e10c46f` used a closed loopback port and stopped with PROVIDER_CONNECTION_FAILED. Both took one attempt. Extractive run `72ebbcb8-3f39-4239-bc61-d0a0653b7bf5` succeeded without consulting Ollama. Each was read back from storage.

## Hackathon wording

Use the local LLM, open source libraries, orchestration, RAG, evaluation, guardrails and model serving categories when those labels are available. Leave fine-tuning, custom training, cloud inference, additional runtimes and other model families unchecked. The following copy describes the local development workflow.

|Field|Ready-to-paste text|
|---|---|
|Local / on-device LLMs|We ran Llama 3.2 3B locally through Ollama to choose evidence identifiers for algae snack bar experiments.|
|Open source tools and libraries|Our stack uses Python, FastAPI, Pydantic, LangGraph, Ollama, Sentence Transformers, FAISS, SQLite and Flutter.|
|Agent frameworks and orchestration|Six LangGraph roles separate profiling, retrieval, evidence selection, formulation, independent review and impact estimation.|
|Fine-tuning / adaptation|We used pretrained weights unchanged. A versioned prompt and request-specific JSON schema constrain selection.|
|RAG architecture|Hybrid lexical and vector retrieval with selective reranking supplies the evidence. A sealed snapshot protects its original wording and provenance.|
|Evaluation and quality measurement|We measured ten formulation scenarios, verified citations and compared selected recipes and nutritional estimates across generation modes.|
|Guardrails, safety and privacy|The local adapter blocks redirects and remote endpoints. Python reconstructs exact evidence and rejects unsupported drafts. Local reports contain experiment data.|
|AI and ML insights|Asking the model to select identifiers avoids copying scientific quantities and caveats. Deterministic checks still decide whether the result can proceed.|
|Embeddings and model serving|MiniLM embeddings and a cross-encoder support retrieval. Ollama serves the generative Llama model over loopback.|
|Cost and performance|Local execution avoids per-request hosted inference charges and consumes local memory and compute. Extractive mode remains the faster default.|
|Technical architecture|Flutter submits experiments to FastAPI. LangGraph coordinates evidence and deterministic screening, and SQLite preserves the report and timeline.|
|Video narration|Here is Llama 3.2 running locally. We ask for a 44 gram citrus bar with 7 percent spirulina. Chemistry selects three evidence notes. The Critic checks each citation, including the missing masking trial. The formulation engine screens 90 candidates and returns three options with estimated nutrition. These are candidates for testing.|
