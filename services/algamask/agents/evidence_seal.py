"""Per-invocation, write-once retrieval record. Only detached JSON values escape."""
import json
from dataclasses import dataclass, field

from ..generation import critique_explanation

RANKING = frozenset(("score", "rerank_score", "bm25_score", "fusion_score"))


def scientific(rows):
    return [{k: v for k, v in row.items() if k not in RANKING} for row in rows]


def encode(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":"))


@dataclass(frozen=True, slots=True)
class EvidenceSeal:
    _record: tuple[str, str] | None = field(default=None, init=False, repr=False)

    def capture(self, evidence, metadata):
        if self._record is not None:
            raise ValueError("Evidence already sealed")
        if len({row["chunk_id"] for row in evidence}) != len(evidence):
            raise ValueError("DUPLICATE_EVIDENCE_ID")
        object.__setattr__(self, "_record", (encode(evidence), encode(metadata)))

    def read(self):
        if self._record is None:
            raise ValueError("Missing evidence seal")
        return self.rows(), json.loads(self._record[1])

    def rows(self):
        if self._record is None:
            raise ValueError("Missing evidence seal")
        return json.loads(self._record[0])

    def unchanged(self, evidence):
        return encode(scientific(self.rows())) == encode(scientific(evidence))

    def matches(self, evidence, metadata):
        return self.unchanged(evidence) and encode(metadata) == self._record[1]

    def validate_result(self, result):
        if self._record is None:
            if result.mode != "mock":
                raise ValueError("Missing evidence seal")
            return
        original, metadata = self.read()
        if not self.matches(result.evidence, result.retrieval):
            raise ValueError("EVIDENCE_INTEGRITY_MISMATCH")
        stored = result.trace[1].output
        if not self.matches(stored["chunks"], {k: v for k, v in stored.items() if k != "chunks"}):
            raise ValueError("EVIDENCE_SNAPSHOT_MISMATCH")
        if result.generation and result.trace[2].output != result.generation.model_dump(mode="json"):
            raise ValueError("CITATION_PROVENANCE_MISMATCH")
        if result.status == "report_ready" or (result.generation and result.generation.claims):
            if not result.generation or critique_explanation(result.generation, original, metadata["dataset_hash"]):
                raise ValueError("CITATION_PROVENANCE_MISMATCH")
