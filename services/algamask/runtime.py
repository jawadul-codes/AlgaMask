"""Explicit retrieval configuration and one offline model/index instance per process."""
import logging
import os
import re
from pathlib import Path
from threading import Lock
from typing import Literal

from pydantic import BaseModel, ConfigDict

ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True)
    mode: Literal["mock", "development", "production"] = "mock"
    embedding_backend: Literal["torch", "onnx"] = "torch"
    retrieval_policy: Literal["dense", "hybrid", "auto", "rerank"] = "auto"
    dataset_path: Path = ROOT / "data/candidates/0.1.0-rc.12"
    index_path: Path = ROOT / "indexes/reviewed_evidence/0.1.0-dev.11"
    generation_provider: Literal["extractive", "ollama"] = "extractive"
    generation_model: str = "llama3.2:latest"
    ollama_url: str = "http://127.0.0.1:11434"

    @classmethod
    def from_env(cls):
        values = {field: os.environ[key] for field, key in (
            ("embedding_backend", "ALGAMASK_EMBEDDING_BACKEND"),
            ("retrieval_policy", "ALGAMASK_RETRIEVAL_POLICY"),
            ("mode", "ALGAMASK_MODE"), ("dataset_path", "ALGAMASK_DATASET_PATH"),
            ("index_path", "ALGAMASK_INDEX_PATH"), ("generation_provider", "ALGAMASK_GENERATION_PROVIDER"),
            ("generation_model", "ALGAMASK_GENERATION_MODEL"), ("ollama_url", "ALGAMASK_OLLAMA_URL")) if key in os.environ}
        return cls(**values)


class RetrievalUnavailable(RuntimeError):
    pass


class RetrievalRuntime:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._search = None
        self.verified_model_digest = None
        self._lock = Lock()
        self.status = "disabled" if settings.mode == "mock" else "not_loaded"

    def generation_provider(self):
        from .generation import ExtractiveProvider, OllamaProvider, InvalidConfiguration
        if self.settings.generation_provider == "extractive":
            return ExtractiveProvider()
        if not re.fullmatch(r"llama3\.2:(?:latest|[13]b(?:-instruct(?:-q[0-9a-z_]+|-fp16)?)?)", self.settings.generation_model):
            return InvalidConfiguration()
        try:
            provider = OllamaProvider(self.settings.generation_model, self.settings.ollama_url)
            provider.model_digest = self.verified_model_digest
            return provider
        except ValueError:
            return InvalidConfiguration()

    def get_search(self):
        if self.settings.mode == "mock":
            raise RetrievalUnavailable("Real retrieval is disabled in mock mode")
        with self._lock:
            if self._search is None:
                try:
                    from .embeddings import LocalSentenceEmbeddings, OnnxSentenceEmbeddings
                    from .rag import EvidenceSearch
                    encoder = OnnxSentenceEmbeddings if self.settings.embedding_backend == "onnx" else LocalSentenceEmbeddings
                    policy = self.settings.retrieval_policy
                    reranker = None
                    if policy in ("auto", "rerank"):
                        from .embeddings import LocalReranker, OnnxReranker
                        try:
                            reranker = (OnnxReranker if self.settings.embedding_backend == "onnx" else LocalReranker)()
                        except (ImportError, OSError, RuntimeError, ValueError):
                            if policy == "rerank":
                                raise
                            logger.warning("Local cross-encoder unavailable. Using BM25 and FAISS.")
                    self._search = EvidenceSearch(self.settings.dataset_path, self.settings.index_path,
                                                  encoder(), hybrid=policy != "dense", reranker=reranker,
                                                  development=self.settings.mode == "development")
                except Exception as exc:
                    self.status = "unavailable"
                    logger.exception("Retrieval initialization failed")
                    raise RetrievalUnavailable("Local retrieval is unavailable; check dataset, index and cached model configuration") from exc
                self.status = "ready"
            return self._search
