# AlgaMask orchestration

The [local generation diagram](LOCAL_LLM.md#data-flow) expands the Chemistry node.
Its existing timeline event carries provider, model, validated count or blocked status,
elapsed time and attempt number. No other agent calls the model.

[Evidence sealing](EVIDENCE_INTEGRITY.md) isolates the original records for the Critic and final validation.

FastAPI retains request validation, preflight, job identity, storage and retry ownership. The supervisor compiles one in-process LangGraph StateGraph. Each invocation starts with fresh state and passes the existing search instance, generation provider and search version as runtime context. No graph checkpoint store or external tracing service is required. These six roles are Python nodes. Only explanation drafting can use an optional generative provider.

```mermaid
flowchart TD
  Start --> Profile --> Retrieval
  Retrieval -->|required evidence| Chemistry
  Retrieval -->|missing| Insufficient
  Chemistry -->|valid| Recipe --> Critic
  Chemistry -->|blocked draft| Critic
  Critic -->|one draft repair| Chemistry
  Critic -->|one control repair| Recipe
  Critic -->|checked candidates or no match| Impact
  Critic -->|unrecoverable or exhausted draft| Blocked
  Impact -->|accepted| Ready
  Impact -->|no match| Insufficient
  AnyNode[Exception in any node] --> Failure[Failed job attempt]
```

| Agent | Reads | Produces and checks |
|---|---|---|
| Profile | Validated RunRequest | Sensory categories labelled unmeasured, settings and warnings |
| Retrieval | Species, flavour, local index | Evidence hits and query metadata, required evidence groups and snapshot identifiers |
| Chemistry | Retrieved notes and dataset hash | Extractive or provider-selected claims checked against exact notes and citations |
| Recipe | Request and snapshot | Deterministic grid or fixed experiment, selection audit and matched controls |
| Critic | Claims, audit, formulas, controls | Revalidates provenance, selection, mass, inclusion, user targets and controls. Decides correction or continuation |
| Impact | Accepted formulas, controls, snapshot | Recomputes nutrition, checks coverage and attaches screening audit |

The typed State groups run_id, request, mode, limitations, sensory, evidence, metadata, generation, provenance_error, candidates, formulas, controls, audit, impact, status, route, correction, trace and timeline. Typed request, formulation, generation and event models bound the core data. Some internal audit and evidence payloads remain dictionaries. AgentOutput validates legacy step envelopes. Routing is restricted by an edge allowlist. Retrieved text cannot specify graph edges.

```mermaid
flowchart LR
 Flutter --> Preflight
 Flutter --> Runs[POST /runs]
 Runs --> Jobs[(SQLite jobs)]
 Jobs --> Graph[LangGraph invocation]
 Index[Local FAISS and BM25] --> Graph
 Snapshot[Versioned data] --> Graph
 Provider[Extractive or configured provider] --> Graph
 Graph --> Result[RunResult and interpretation]
 Result --> Store[(SQLite JSON)]
 Graph -->|technical failure events| Jobs
 Store --> History[Flutter history and timeline]
 Store --> HTML[HTML export]
```

See [workflow](AGENT_WORKFLOW.md), [evaluation](AGENT_EVALUATION.md), [benchmarks](ORCHESTRATION_BENCHMARKS.md) and [implementation log](ORCHESTRATION_IMPLEMENTATION_LOG.md).
