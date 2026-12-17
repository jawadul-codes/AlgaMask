"""Lexical rank, reciprocal rank fusion and conservative evidence checks."""
from collections import Counter
import math
import re

from .evidence_scope import matches_species


def terms(text):
    words = re.findall(r"[^\W_]+(?:\.\d+)?", text.casefold())
    stop = {"a", "an", "are", "at", "by", "did", "for", "from", "how", "in", "is", "of",
            "on", "the", "to", "was", "were", "what", "which", "with"}
    return [word for word in words if word not in stop]


class BM25:
    """Robertson BM25 with positive IDF over the verified index."""
    def __init__(self, documents):
        self.rows = [Counter(terms(doc["text"])) for doc in documents]
        self.lengths = [sum(row.values()) for row in self.rows]
        self.mean = sum(self.lengths) / max(1, len(documents)) or 1
        df = Counter(word for row in self.rows for word in row)
        self.idf = {word: math.log1p((len(documents)-n+.5)/(n+.5)) for word, n in df.items()}

    def scores(self, query, eligible):
        words = sorted(set(terms(query)))
        scores = {}
        for i, index in enumerate(eligible):
            row = self.rows[index]
            norm = 1.5 * (.25 + .75 * self.lengths[index] / self.mean)
            scores[i] = sum(self.idf[w] * row[w] * 2.5 / (row[w] + norm)
                            for w in words if w in row)
        return scores


def fuse(ranked, lexical):
    """Preserve cosine as the admission threshold. Fuse ranks, never raw scores."""
    sparse = sorted((i for _, i in ranked if lexical[i] > 0), key=lambda i: -lexical[i])
    scores = {i: 1 / (60 + rank) for rank, (_, i) in enumerate(ranked, 1)}
    for rank, i in enumerate(sparse, 1):
        scores[i] += 1 / (60 + rank)
    return sorted(ranked, key=lambda pair: -scores[pair[1]]), scores


def scope_flags(doc, species, matrix):
    flags = []
    if species and not matches_species(species, doc["chunk_id"], doc["species"]):
        flags.append("species_mismatch" if doc["species"] else "species_unspecified")
    if matrix and doc["matrix"].casefold() != matrix.casefold():
        flags.append("different_matrix")
    return flags


def reformulate(query):
    """Expand specific food-science terms only. Avoid making unrelated requests match."""
    phrases = []
    for pattern, expansion in (
        (r"\b(both algae|both powders|joint treatment|50:50)\b", "spirulina chlorella blend"),
        (r"\b(odour|odor|smell|stink|fishy|musty)\b", "volatile aroma compounds off-notes"),
        (r"\b(stiff|firm|firming|tough|harden|chewy)\b", "hardness texture cutting force"),
        (r"\b(tasters|tasting|palatability|liked)\b", "sensory panel acceptability"),
        (r"\b(mask|masking|hide|disguise)\b", "flavour masking sensory evidence"),
    ):
        if re.search(pattern, query, re.I):
            phrases.append(expansion)
    return " ".join([query, *phrases]) if phrases else None

