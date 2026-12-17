"""Version-bound local vector retrieval. Candidate mode requires explicit opt-in."""
import json
import math
import re
import shutil
import tempfile
from pathlib import Path

from .embeddings import EmbeddingProvider
from .hybrid import BM25, fuse, scope_flags, reformulate

import faiss
import numpy as np

from .dataset import load_dataset
from .evidence_scope import TOPICS, matches_species, missing_measurement, query_variants
from .publication import canonical, digest, verify
from .search_schemas import EvidenceHit, SearchRequest, SearchResult

TEXT_VERSION = "claim-source-location-matrix-species-v2"


def documents(dataset: Path, development: bool) -> list[dict]:
    snapshot = load_dataset(dataset / "reviewed")
    sources = {s.source_id: s for s in snapshot.records("sources")}
    materials = {m.material_id: m for m in snapshot.records("algae_materials")}
    result = []
    seen = set()
    for chunk in sorted(snapshot.records("evidence_chunks"), key=lambda c: c.chunk_id):
        source = sources[chunk.source_id]
        allowed = {"approved", "verified", "extracted"} if development else {"approved"}
        if chunk.review_status not in allowed or source.review_status not in allowed:
            continue
        if not all((chunk.claim_summary, chunk.source_location, chunk.matrix, chunk.support_class, chunk.evidence_type, chunk.evidence_status, source.title)):
            raise ValueError(f"Incomplete retrieval provenance: {chunk.chunk_id}")
        key = (chunk.source_id, chunk.source_location, chunk.claim_summary)
        if key in seen:
            raise ValueError(f"Duplicate evidence: {chunk.chunk_id}")
        seen.add(key)
        species = sorted({materials[key].species_material for key in chunk.related_material_ids or ()})
        text = (f"{chunk.claim_summary}\nSource: {source.title}\nLocation: {chunk.source_location}"
                f"\nMatrix: {chunk.matrix}\nSpecies: {', '.join(species)}")
        result.append(dict(chunk_id=chunk.chunk_id, source_id=source.source_id, source_title=source.title,
                           source_url=source.url, source_location=chunk.source_location, claim_summary=chunk.claim_summary,
                           chunk_tag=chunk.chunk_tag, matrix=chunk.matrix, species=species, review_status=chunk.review_status,
                           source_review_status=source.review_status, support_class=chunk.support_class,
                           evidence_type=chunk.evidence_type, evidence_status=chunk.evidence_status, text=text))
    return result


def vectors(provider: EmbeddingProvider, texts: list[str]) -> np.ndarray:
    values = np.asarray(provider.embed(texts), dtype="float32")
    if values.shape != (len(texts), provider.identity["dimensions"]) or not np.isfinite(values).all():
        raise ValueError("Embedding provider returned invalid dimensions or nonfinite values")
    norms = np.linalg.norm(values, axis=1)
    if (norms <= 0).any():
        raise ValueError("Embedding provider returned a zero vector")
    values = np.ascontiguousarray(values / norms[:, None], dtype="float32")
    return values


def build_index(dataset: Path, output: Path, version: str, provider: EmbeddingProvider, *, development: bool = False) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", version):
        raise ValueError("Invalid index version")
    release = verify(dataset, require_release=not development)
    docs = documents(dataset, development)
    if not docs:
        raise ValueError("No eligible evidence to index")
    values = vectors(provider, [d["text"] for d in docs])
    index = faiss.IndexFlatIP(values.shape[1])
    index.add(values)
    output.mkdir(parents=True, exist_ok=True)
    destination = output / version
    lock = output / f".{version}.lock"
    with lock.open("x"):
        pass
    temporary = None
    try:
        if destination.exists():
            raise FileExistsError(f"Index version already exists: {version}")
        temporary = Path(tempfile.mkdtemp(prefix=f".{version}-", dir=output))
        (temporary / "documents.json").write_bytes(canonical(docs))
        faiss.write_index(index, str(temporary / "vectors.faiss"))
        hashes = {name: digest((temporary / name).read_bytes()) for name in ("documents.json", "vectors.faiss")}
        manifest = {"format_version": 1, "index_version": version, "dataset_version": release["dataset_version"],
                    "dataset_hash": release["content_hash"], "embedding": provider.identity, "text_version": TEXT_VERSION,
                    "development_only": development, "count": len(docs), "metric": "cosine", "index_type": "IndexFlatIP",
                    "files": hashes, "content_hash": digest(canonical(hashes))}
        (temporary / "manifest.json").write_bytes(canonical(manifest))
        temporary.rename(destination)
        temporary = None
        return destination
    finally:
        if temporary:
            shutil.rmtree(temporary)
        lock.unlink()


class EvidenceSearch:
    def __init__(self, dataset: Path, index_path: Path, provider: EmbeddingProvider, *, development: bool = False,
                 reranker=None, hybrid=False):
        release = verify(dataset, require_release=not development)
        manifest = json.loads((index_path / "manifest.json").read_text(encoding="utf-8"))
        if manifest["format_version"] != 1 or manifest["text_version"] != TEXT_VERSION or manifest["index_type"] != "IndexFlatIP" or manifest["metric"] != "cosine":
            raise ValueError("Unsupported index configuration")
        if manifest["dataset_hash"] != release["content_hash"] or manifest["dataset_version"] != release["dataset_version"]:
            raise ValueError("Dataset/index version mismatch")
        if manifest["embedding"] != provider.identity:
            raise ValueError("Embedding model/revision mismatch")
        if not development and manifest["development_only"]:
            raise ValueError("Development index cannot serve production retrieval")
        hashes = {name: digest((index_path / name).read_bytes()) for name in ("documents.json", "vectors.faiss")}
        if hashes != manifest["files"] or digest(canonical(hashes)) != manifest["content_hash"]:
            raise ValueError("Index integrity mismatch")
        docs = json.loads((index_path / "documents.json").read_text(encoding="utf-8"))
        if docs != documents(dataset, manifest["development_only"]):
            raise ValueError("Index metadata does not match dataset")
        index = faiss.read_index(str(index_path / "vectors.faiss"))
        if not isinstance(index, faiss.IndexFlatIP) or index.d != provider.identity["dimensions"] or index.ntotal != len(docs) or len(docs) != manifest["count"]:
            raise ValueError("Invalid index shape/type")
        values = index.reconstruct_n(0, index.ntotal)
        if not np.isfinite(values).all() or not np.allclose(np.linalg.norm(values, axis=1), 1, atol=1e-5):
            raise ValueError("Invalid normalized index vectors")
        self.documents, self.values, self.manifest, self.provider = docs, values, manifest, provider
        self.reranker = reranker
        self.lexical = BM25(docs) if hybrid else None
        # Retain the exact verified dataset for downstream numerical work.
        self.snapshot = load_dataset(dataset / "reviewed")

    def search(self, request: SearchRequest) -> SearchResult:
        original_scores = {}
        result = self._search(request, original_scores)
        if not self.lexical or result.missing_evidence or not result.hits:
            return result
        first = result.hits[0]
        if first.score >= .35 and not first.scope_flags:
            return result
        rewrite = reformulate(request.query)
        if not rewrite or len(rewrite) > 2000:
            return result
        # One retry, constrained to evidence that clears the original cosine floor.
        retry = self._search(request.model_copy(update={"query": rewrite}), original_scores, original=request.query)
        if retry.hits:
            new = retry.hits[0]
            if (len(new.scope_flags), -new.score) < (len(first.scope_flags), -first.score):
                result = retry
                result.retry_accepted = True
        result.retry_query = rewrite
        return result

    def _search(self, request, original_scores, original=None):
        eligible = [i for i, d in enumerate(self.documents)
                    if (request.chunk_tag is None or d["chunk_tag"] == request.chunk_tag)
                    and (request.nutrition_comparison is None
                         or d["chunk_id"].startswith("CHK-NUTR-") == request.nutrition_comparison)
                    and (request.topic is None or d["chunk_id"] in TOPICS[request.topic])
                    and matches_species(request.species, d["chunk_id"], d["species"])
                    and (request.matrix is None or d["matrix"].casefold() == request.matrix.casefold())
                    and (not request.source_ids or d["source_id"] in request.source_ids)]
        hits = []
        strategy = "hybrid" if self.lexical else "dense"
        target = request.target_species
        limitations = []
        if eligible:
            # Filter before ranking: exact cosine search over only eligible rows.
            subset = faiss.IndexFlatIP(self.values.shape[1])
            subset.add(np.ascontiguousarray(self.values[eligible]))
            scores, ids = subset.search(vectors(self.provider, query_variants(request.query)), len(eligible))
            # Retain the strongest cosine per document across the query variants.
            best = {}
            for score, index in zip(scores.flat, ids.flat):
                best[index] = max(score, best.get(index, -1.0))
            ranked = sorted(((score, i) for i, score in best.items()),
                            key=lambda pair: (-float(pair[0]), self.documents[eligible[pair[1]]]["chunk_id"]))
            ranked = [(score, i) for score, i in ranked if float(score) >= request.min_score]
            lexical, fusion = {}, {}
            candidates = ranked
            if self.lexical:
                if original:
                    ranked = [(s, i) for s, i in ranked if i in original_scores]
                else:
                    original_scores.update((i, s) for s, i in ranked)
                lexical = self.lexical.scores(request.query, eligible)
                dense = ranked
                ranked, fusion = fuse(ranked, lexical)
                # Resolve disagreements between the two signals without cross-encoding
                # the entire library. Keep both the semantic and lexical leaders.
                sparse = sorted(dense, key=lambda pair: -lexical[pair[1]])
                candidates = []
                if dense and dense[0] != sparse[0]:
                    candidates = list(dict.fromkeys(ranked[:3] + dense[:1] + sparse[:1]))
            rerank_scores = {}
            if candidates and self.reranker:
                passages = [self.documents[eligible[i]]["text"] for _, i in candidates]
                values = self.reranker.score(original or request.query, passages)
                if len(values) != len(candidates) or not np.isfinite(values).all():
                    raise ValueError("Invalid reranker scores")
                rerank_scores = {int(i): float(value) for (_, i), value in zip(candidates, values)}
                ranked.sort(key=lambda pair: -rerank_scores.get(pair[1], -math.inf))
                strategy += "+cross-encoder"
            if self.lexical:
                # Papers with parallel arms do not establish a joint treatment.
                if not target and re.search(r"\bboth (algae|powders)\b", request.query, re.I) and re.search(
                        r"\b(together|equal|mixed|combined|mixture|blend)\b", request.query, re.I):
                    target = "blend"

                def penalty(pair):
                    doc = self.documents[eligible[pair[1]]]
                    return len(scope_flags(doc, target, request.target_matrix))

                if target or request.target_matrix:
                    ranked.sort(key=penalty)
            for score, i in ranked:
                if original:
                    score = original_scores[i]
                data = {k: v for k, v in self.documents[eligible[i]].items() if k != "text"}
                flags = scope_flags(data, target, request.target_matrix)
                hits.append(EvidenceHit(**data, scope_flags=flags, bm25_score=lexical.get(i),
                                        fusion_score=fusion.get(i), score=float(np.clip(score, -1, 1)),
                                        rerank_score=rerank_scores.get(int(i))))
                if len(hits) == request.top_k:
                    break
        missing = missing_measurement(request.query)
        if any(h.scope_flags for h in hits):
            limitations.append("Species or food matrix differs or is unspecified. Treat flagged notes as indirect context.")
        if re.search(r"\bmask\w*|\b(hide|reduce|suppress)\w*.*(taste|flavou?r|odou?r|off.note)", request.query, re.I):
            limitations.append("No matched AlgaMask trial establishes flavour masking. "
                               "Liking and ingredient odour cannot establish off-note reduction.")
        return SearchResult(strategy=strategy, status="evidence_found" if hits and not missing else "insufficient_evidence",
                            hits=[] if missing else hits, missing_evidence=missing, limitations=limitations,
                            related_hits=hits if missing else [],
                            dataset_version=self.manifest["dataset_version"], dataset_hash=self.manifest["dataset_hash"],
                            index_version=self.manifest["index_version"], development_only=self.manifest["development_only"],
                            reranker=self.reranker.identity if self.reranker else None)
