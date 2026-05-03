import hashlib
import math
import re
from typing import Protocol

from app.core.config import settings


TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9]+")


class EmbeddingModel(Protocol):
    name: str

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        pass


class HashingEmbeddingModel:
    """Small deterministic embedder used for tests and fallback-only development."""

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


class SentenceTransformerEmbeddingModel:
    """Local sentence embedding model backed by sentence-transformers."""

    def __init__(self, model_name: str, *, local_files_only: bool = False) -> None:
        self.model_name = model_name
        self.local_files_only = local_files_only
        self._model = None

    @property
    def name(self) -> str:
        return f"sentence-transformers:{self.model_name}"

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        model = self._load_model()
        embeddings = model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [embedding.astype(float).tolist() for embedding in embeddings]

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
            except ImportError as exc:
                raise RuntimeError(
                    "sentence-transformers is not installed. Run `uv sync` in backend/."
                ) from exc

            self._model = SentenceTransformer(
                self.model_name,
                local_files_only=self.local_files_only,
            )
        return self._model


_embedding_model_override: EmbeddingModel | None = None
_cached_embedding_model: EmbeddingModel | None = None


def set_embedding_model_override(model: EmbeddingModel | None) -> None:
    global _embedding_model_override
    _embedding_model_override = model


def get_embedding_model() -> EmbeddingModel:
    global _cached_embedding_model
    if _embedding_model_override is not None:
        return _embedding_model_override

    if _cached_embedding_model is None:
        if settings.embedding_backend == "sentence_transformers":
            _cached_embedding_model = SentenceTransformerEmbeddingModel(
                settings.sentence_transformer_model,
                local_files_only=settings.sentence_transformer_local_files_only,
            )
        elif settings.embedding_backend == "hashing":
            _cached_embedding_model = HashingEmbeddingModel()
        else:
            raise ValueError(f"Unsupported embedding backend: {settings.embedding_backend}")

    return _cached_embedding_model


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
