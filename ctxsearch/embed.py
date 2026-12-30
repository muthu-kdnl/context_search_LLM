"""Embeddings. Vectors are L2-normalised so inner product equals cosine similarity."""
import hashlib
import re

import numpy as np


class SentenceTransformerEmbedder:
    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)
        self.dim = self.model.get_sentence_embedding_dimension()

    def encode(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(
            texts, normalize_embeddings=True, show_progress_bar=False
        ).astype("float32")


class HashEmbedder:
    """Bag-of-words hashing. NOT semantic: only for testing the pipeline
    without downloading a model (CTX_EMBED_MODEL=hash)."""

    dim = 512

    def encode(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype="float32")
        for row, text in enumerate(texts):
            for word in re.findall(r"\w+", text.lower()):
                h = int(hashlib.md5(word.encode()).hexdigest(), 16)
                out[row, h % self.dim] += 1.0
        norms = np.linalg.norm(out, axis=1, keepdims=True)
        return out / np.where(norms == 0, 1, norms)


def get_embedder(model_name: str):
    return HashEmbedder() if model_name == "hash" else SentenceTransformerEmbedder(model_name)
