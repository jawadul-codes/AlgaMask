# Hybrid retrieval · 18 December 2026

## Running the application

Install the locked rag-onnx and dev extras. From the repository root, run
`python tools/render_build.py` with the project installed to cache both pinned ONNX models.
Set `ALGAMASK_MODE=development` and `ALGAMASK_EMBEDDING_BACKEND=onnx` before starting FastAPI.
Check `GET /rag/ready` for the loaded index, hybrid flag and cross-encoder identity.
The default mock application mode does not run real retrieval.

The new `ALGAMASK_RETRIEVAL_POLICY` setting accepts four values.

- `auto` (default) loads the matching local cross-encoder when cached. Otherwise it logs a warning and runs hybrid search.
- `rerank` requires the local model and fails readiness if unavailable.
- `hybrid` skips the cross-encoder.
- `dense` retains the previous vector ranking for comparison and historical jobs.

The Torch backend uses the existing local cross-encoder. To cache both Torch models explicitly use
`python tools/rag.py evaluate --development --dataset data/candidates/0.1.0-rc.12 --index indexes/reviewed_evidence/0.1.0-dev.11 --hybrid --rerank --download-model`.
Runtime queries never request model downloads.

## Ranking and evidence limits

1. Apply hard source, topic, species, matrix, purpose and nutrition filters. Retain the strongest FAISS cosine across existing query variants. The configured cosine minimum remains mandatory for all results.
2. BM25 scores the filtered documents using corpus statistics, k1 = 1.5 and b = 0.75. Reciprocal rank fusion adds 1/(60 + rank) for each list. Zero lexical matches receive only the dense contribution.
3. When lexical and dense leaders disagree, score up to five candidates with MS MARCO MiniLM. Include both leaders and the top three fused results. The resulting order can differ from the original cosine order.
4. Soft target_species and target_matrix fields prefer fewer mismatches. Matrix comparison uses exact case-insensitive labels, so even related bar varieties can be flagged. Hard filters remain unchanged. Separate treatment arms cannot establish a blend effect.
5. If the leader is indirect or below 0.35 cosine, try one domain-specific expansion when available. Require both original and expanded cosine floors. Compare scope first and original cosine second. Never retry empty filters or missing project measurements. These are engineering heuristics without calibrated scientific confidence.

Search traces include the ranking strategy, lexical and fusion scores, original cosine, optional cross-encoder score, scope flags and retry outcome. Only selected claims enter generation. The existing masking limitation remains mandatory. The encapsulation topic groups three related-food studies for targeted searches.

## Reproducing the comparison

Run `python tools/compare_retrieval.py var/comparison.json` offline after caching the ONNX models.
See [per-query results](../output/rag/hybrid-comparison.json). Each run uses a warm-up query and a timed pass on CPU.
The 38 existing questions retain their filters. The [18 additional paraphrases](../tests/fixtures/rag_transfer.json) have no filters.
Each question has one designated passage. Top-three hit rate therefore equals recall@3 for these labels.
MRR uses the first 20 returned hits. NDCG@3 uses binary relevance.

| Index | Policy | First | Top three | MRR | NDCG@3 | Median ms | p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| dev.10 | Dense | 53 | 55 | .9653 | .9690 | 6.84 | 9.45 |
| dev.10 | Hybrid | 54 | 55 | .9777 | .9756 | 6.94 | 9.24 |
| dev.10 | Hybrid + reranker | 56 | 56 | 1 | 1 | 7.57 | 182.99 |
| dev.11 | Dense | 53 | 55 | .9653 | .9690 | 6.86 | 19.98 |
| dev.11 | Hybrid | 54 | 55 | .9777 | .9756 | 7.60 | 17.74 |
| dev.11 | Hybrid + reranker | 56 | 56 | 1 | 1 | 7.69 | 195.46 |

All six runs passed 18 safety cases. The original 38 remained first throughout. The new questions improved from 15 to 18 first-place results with reranking. Hybrid alone moved the schoolchildren question from second to fourth. The cross-encoder restored it to first. Time varies with host load, and these measurements exclude model startup and full recipe execution.

These development cases informed tuning, including treatment of joint blends. They do not establish held-out performance, clinical or sensory validity, or an independent benefit from corrective retries. The added pasta passage is separately checked for provenance and indirect status. The two-index comparison isolates corpus changes from ranking changes.

