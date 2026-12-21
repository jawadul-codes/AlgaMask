# Evidence integrity

At e13b858 the Chemistry stage and Critic shared mutable dictionaries. A test changed a source ID during generation and received a report_ready response citing the forged source. Checking a claim against the modified list validated both sides of the same mistake.

## Trust boundary

After manifest verification, Retrieval seals the selected records and search metadata in two immutable JSON strings. The frozen, write-once EvidenceSeal belongs to one invocation's Services object. It lives outside the graph's mutable result channels. Each read reconstructs detached values. Repeated IDs are rejected at capture after normal retrieval deduplication. Inputs are JSON-domain model dumps. Sorted keys stabilize comparisons, array order and nulls are preserved, and non-finite floats fail serialization.

```mermaid
flowchart TD
    Profile --> Retrieval
    Retrieval -->|missing evidence| Stop
    Retrieval -->|verified| Seal[Per-run evidence snapshot]
    Seal -->|fresh working rows| Chemistry
    Seal -->|original rows| Critic
    Chemistry -->|grounded| Recipe --> Critic
    Chemistry -->|failed validation| Critic
    Critic -->|one correctable draft| Chemistry
    Critic -->|one control repair| Recipe
    Critic -->|corruption or outage| Stop
    Critic -->|checked| Impact --> Final[Final validation]
    Seal --> Final
    Final -->|valid| Save[Report or no match]
    Final -->|invalid| Failure[Failure history with timeline]
```

Only score, rerank_score, bm25_score and fusion_score may vary on working rows. Changes to scientific text, source fields, units, scope flags, species or any other selected field invalidate the work. Search and dataset provenance are checked separately, including nested metadata. A changed working record blocks the draft with EVIDENCE_INTEGRITY_MISMATCH. The original rows remain available to the report. The Critic reconstructs claims from the sealed evidence and checks cited IDs, exact text, evidence families, source metadata and the dataset hash. A single correction shares its budget with control repair. Every Chemistry attempt receives a new working copy.

Invalid drafts, malformed structured output, unsupported claims, missing selections and wrong citation choices can trigger one correction. Timeouts, connection errors, absent models, unavailable providers, internal faults and corrupted provenance terminate without scientific regeneration. There is no added network retry. A generation failure returns generation_failed with a sanitized failure code. A technical workflow error records a failed attempt.

Final assembly revalidates nested models and serialized JSON, checks identity, status, nutrition and the evidence and generation trace against the validated report. A failure appends a Finalization event to the six-stage history with FINAL_VALIDATION_FAILED. It is a terminal event, not an additional agent. API serialization precedes successful storage. SQLite retains failed attempt events in the existing JSON contract.

## Limits

This protects against unintended downstream mutation within a trusted Python process. It cannot certify the truth of source documents, isolate hostile executable code, or authenticate a database edited outside the application. The timeline records stage decisions and sanitized errors. It cannot recover from a process loss before persistence. Physical sensory outcomes remain unknown.

See [correction report](ORCHESTRATION_CORRECTION_REPORT.md) and [paired measurements](INTEGRITY_RESULTS.md).

## Local selection boundary

The [Ollama adapter](LOCAL_LLM.md) derives its JSON schema from detached evidence.
It requires one identifier per available group. The masking limitation has its
own group. The adapter rejects unexpected keys, duplicate fields, missing groups
and IDs from the wrong group before rebuilding exact claims. The existing Critic
and final seal still check the result against the independent snapshot.
