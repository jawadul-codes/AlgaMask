"""Retrieval policy, correction bounds and evidence provenance."""
import pytest

from algamask.hybrid import BM25, fuse, reformulate, scope_flags
from algamask.search_schemas import SearchRequest


def test_lexical_ranking_and_fusion():
    model = BM25([{"text": t} for t in ["bar", "bar hexanal", "bar bar", "hexanal"]])
    scores = model.scores("Hexanal", [0, 1, 2, 3])
    assert scores[3] > scores[1] > scores[0] == scores[2] == 0
    ranked, values = fuse([(.8, 0), (.7, 1)], scores)
    assert ranked == [(.7, 1), (.8, 0)]
    assert values[1] == pytest.approx(1/62 + 1/61)
    assert 3 not in values
    assert fuse(ranked, {0: 0, 1: 0})[0] == ranked


def test_scope_does_not_confuse_parallel_arms_with_blends():
    doc = dict(species=["spirulina", "chlorella"], matrix="cookie", chunk_id="parallel")
    assert scope_flags(doc, "blend", "protein bar") == ["species_mismatch", "different_matrix"]
    assert not scope_flags(doc, "spirulina", "Cookie")
    assert reformulate("astronomy") is None


def test_new_intervention_is_indirect():
    from algamask.dataset import load_dataset
    from algamask.runtime import Settings
    snapshot = load_dataset(Settings().dataset_path / "reviewed")
    pasta = next(r for r in snapshot.records("evidence_chunks") if r.chunk_id == "CHK-PASTA")
    assert pasta.support_class == "indirect"
    assert pasta.review_status == "extracted"
    assert "does not establish" in pasta.claim_summary


def test_bounded_correction_and_filters():
    pytest.importorskip("faiss")
    from algamask.rag import EvidenceSearch
    from algamask.runtime import Settings
    from algamask.embeddings import LocalSentenceEmbeddings

    class Fixed:
        identity = LocalSentenceEmbeddings.identity

        def embed(self, texts):
            return [[1] + [0]*383 for _ in texts]

    cfg = Settings()
    search = EvidenceSearch(cfg.dataset_path, cfg.index_path, Fixed(), development=True, hybrid=True)
    request = SearchRequest(query="Does lemon mask the smell of algae?", topic="flavour",
                            target_matrix="protein bar", target_species="chlorella",
                            source_ids=["SRC-PASTA"], min_score=-1)
    result = search.search(request)
    assert len(result.hits) == 1
    assert result.retry_query == reformulate(request.query)
    assert not result.retry_accepted
    hit = result.hits[0]
    assert hit.scope_flags == ["species_mismatch", "different_matrix"]
    assert hit.bm25_score > 0 and hit.fusion_score > 0
    for change in ({"species": "chlorella"}, {"matrix": "protein bar"}, {"min_score": 1}):
        result = search.search(request.model_copy(update=change))
        assert not result.hits and not result.retry_query
    result = search.search(request.model_copy(update={"query": "How fishy was our finished bar?"}))
    assert result.related_hits and not result.hits and not result.retry_query


def test_retry_requires_stronger_original_evidence(monkeypatch):
    pytest.importorskip("faiss")
    from types import SimpleNamespace
    from algamask.rag import EvidenceSearch

    search = object.__new__(EvidenceSearch)
    search.lexical = True
    calls = []

    def run(request, original_scores, original=None):
        calls.append((request, original))
        score = .24 if original is None else .32
        return SimpleNamespace(hits=[SimpleNamespace(score=score, scope_flags=[])],
                               missing_evidence=None, retry_accepted=False)

    monkeypatch.setattr(search, "_search", run)
    request = SearchRequest(query="fishy smell", species="spirulina", matrix="protein bar")
    result = search.search(request)
    assert result.retry_accepted and result.hits[0].score == .32
    assert len(calls) == 2
    assert calls[1] == (request.model_copy(update={"query": reformulate(request.query)}), request.query)


def test_auto_falls_back_but_required_reranker_fails(monkeypatch):
    pytest.importorskip("faiss")
    from algamask import embeddings
    from algamask.runtime import RetrievalRuntime, RetrievalUnavailable, Settings

    def unavailable():
        raise FileNotFoundError("no cached weights")

    class Offline:
        identity = embeddings.LocalSentenceEmbeddings.identity

    monkeypatch.setattr(embeddings, "OnnxSentenceEmbeddings", Offline)
    monkeypatch.setattr(embeddings, "OnnxReranker", unavailable)
    cfg = Settings(mode="development", embedding_backend="onnx")
    search = RetrievalRuntime(cfg).get_search()
    assert search.lexical and search.reranker is None
    with pytest.raises(RetrievalUnavailable):
        RetrievalRuntime(cfg.model_copy(update={"retrieval_policy": "rerank"})).get_search()

