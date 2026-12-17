import os
from typing import Protocol

# Small local corpus: avoid competing native thread pools on macOS.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIMENSIONS = 384


class EmbeddingProvider(Protocol):
    """Local model boundary; implementations must identify their exact configuration."""

    identity: dict

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class LocalSentenceEmbeddings:
    identity = {"model": MODEL_ID, "revision": MODEL_REVISION, "dimensions": DIMENSIONS,
                "normalized": True, "device": "cpu"}

    def __init__(self, *, allow_download: bool = False):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(MODEL_ID, revision=MODEL_REVISION, device="cpu",
                                         trust_remote_code=False, local_files_only=not allow_download)

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return self.model.encode(texts, batch_size=32, normalize_embeddings=True,
                                 show_progress_bar=False, convert_to_numpy=True).tolist()


class OnnxSentenceEmbeddings:
    """Run the same pinned MiniLM encoder with one unpadded sequence at a time."""
    identity = LocalSentenceEmbeddings.identity

    def __init__(self, *, allow_download: bool = False):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        def artifact(name):
            return hf_hub_download(MODEL_ID, name, revision=MODEL_REVISION,
                                   cache_dir="var/minilm", local_files_only=not allow_download)

        self.tokenizer = Tokenizer.from_file(artifact("tokenizer.json"))
        self.tokenizer.no_padding()
        self.tokenizer.enable_truncation(max_length=256)
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        self.model = ort.InferenceSession(artifact("onnx/model.onnx"), options,
                                          providers=["CPUExecutionProvider"])

    def embed(self, texts: list[str]) -> list[list[float]]:
        import numpy as np

        result = []
        for text in texts:
            tokens = self.tokenizer.encode(text)
            inputs = {"input_ids": tokens.ids, "attention_mask": tokens.attention_mask,
                      "token_type_ids": tokens.type_ids}
            hidden = self.model.run(None, {k: np.asarray([v], dtype=np.int64)
                                           for k, v in inputs.items()})[0]
            vector = hidden[0].mean(axis=0)
            result.append((vector / np.linalg.norm(vector)).tolist())
        return result


class LocalReranker:
    identity = {"model": "cross-encoder/ms-marco-MiniLM-L6-v2",
                "revision": "233902d25c440f23af6f7d6e94d2946bac0bee0a", "precision": "float64"}

    def __init__(self, *, allow_download: bool = False):
        from sentence_transformers import CrossEncoder
        import torch

        self.model = CrossEncoder(self.identity["model"], revision=self.identity["revision"],
                                  device="cpu", trust_remote_code=False, local_files_only=not allow_download,
                                  model_kwargs={"torch_dtype": torch.float32, "attn_implementation": "eager"})
        # Float32 inference yielded NaNs on the target macOS native runtime.
        self.model.model.double()

    def score(self, query: str, passages: list[str]) -> list[float]:
        return self.model.predict([(query, passage) for passage in passages], batch_size=32,
                                  show_progress_bar=False).tolist()


class OnnxReranker:
    """Pinned MS MARCO cross-encoder, offline by default, with bounded CPU usage."""
    identity = {**LocalReranker.identity, "precision": "float32", "backend": "onnx"}

    def __init__(self, *, allow_download=False):
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        def artifact(name):
            return hf_hub_download(self.identity["model"], name, revision=self.identity["revision"],
                                   cache_dir="var/minilm", local_files_only=not allow_download)

        self.tokenizer = Tokenizer.from_file(artifact("tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512)
        self.tokenizer.no_padding()
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        self.model = ort.InferenceSession(artifact("onnx/model.onnx"), options,
                                          providers=["CPUExecutionProvider"])

    def score(self, query, passages):
        import numpy as np

        scores = []
        for passage in passages:
            pair = self.tokenizer.encode(query, passage)
            feed = {"input_ids": pair.ids, "attention_mask": pair.attention_mask,
                    "token_type_ids": pair.type_ids}
            logits = self.model.run(None, {k: np.asarray([v], dtype=np.int64) for k, v in feed.items()})
            scores.append(float(logits[0].item()))
        return scores
