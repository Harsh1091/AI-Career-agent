"""Lightweight local embedding provider (section 22/25).

Cost-free deterministic bag-of-words vectors used for semantic similarity in
the matching engine. The interface mirrors a pluggable EmbeddingProvider so a
real embedding API / pgvector store can be dropped in later.
"""
import math
import re
from collections import Counter

_TOKEN = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.]{1,}")
_STOP = set("the a an and or of to in for with on at is are be as by from this that your you our we".split())


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text or "") if t.lower() not in _STOP]


class EmbeddingProvider:
    def embed(self, text: str) -> Counter:
        return Counter(tokenize(text))

    def cosine(self, a: Counter, b: Counter) -> float:
        if not a or not b:
            return 0.0
        common = set(a) & set(b)
        dot = sum(a[t] * b[t] for t in common)
        na = math.sqrt(sum(v * v for v in a.values()))
        nb = math.sqrt(sum(v * v for v in b.values()))
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)


embeddings = EmbeddingProvider()
