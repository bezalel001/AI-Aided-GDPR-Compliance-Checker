import hashlib
import math
import re
from typing import Protocol


TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9]+")


class EmbeddingModel(Protocol):
    name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        pass


class HashingEmbeddingModel:
    """Small local embedder used until a sentence-transformer backend is plugged in."""

    name = "hashing-token-embedding"

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in texts]

    def _embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in tokenize(text):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        return normalize_vector(vector)


def tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in TOKEN_PATTERN.finditer(text)]


def normalize_vector(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Vectors must have the same dimensions")
    return sum(left_value * right_value for left_value, right_value in zip(left, right))
