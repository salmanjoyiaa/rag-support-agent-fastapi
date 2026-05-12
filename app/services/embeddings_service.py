from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable

from langchain_core.embeddings import Embeddings


class HashingEmbeddings(Embeddings):
    def __init__(self, dimension: int = 256):
        self._dimension = dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)

    def _embed(self, text: str) -> list[float]:
        values = [0.0] * self._dimension
        tokens = self._tokenize(text)
        if not tokens:
            return values

        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % self._dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            values[bucket] += sign

        norm = math.sqrt(sum(value * value for value in values))
        if norm == 0:
            return values
        return [value / norm for value in values]

    @staticmethod
    def _tokenize(text: str) -> Iterable[str]:
        return re.findall(r"[a-z0-9]+", text.lower())
