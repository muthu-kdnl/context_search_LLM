from pathlib import Path

import numpy as np


class ChromaStore:
    def __init__(self, directory: Path, dim: int):
        import chromadb
        directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(directory))
        self.col = self.client.get_or_create_collection(
            "chunks", metadata={"hnsw:space": "cosine"}
        )

    def add(self, ids: list[int], vectors: np.ndarray) -> None:
        # We supply our own embeddings; Chroma's built-in embedder is not used.
        self.col.add(ids=[str(i) for i in ids], embeddings=vectors.tolist())

    def delete(self, ids: list[int]) -> None:
        if ids:
            self.col.delete(ids=[str(i) for i in ids])

    def search(self, vector: np.ndarray, k: int) -> list[tuple[int, float]]:
        k = min(k, self.count())
        if k == 0:
            return []
        res = self.col.query(query_embeddings=[vector.tolist()], n_results=k)
        # Chroma returns cosine distance; convert to similarity.
        return [(int(i), 1.0 - float(d)) for i, d in zip(res["ids"][0], res["distances"][0])]

    def count(self) -> int:
        return self.col.count()

    def persist(self) -> None:
        pass  # PersistentClient writes to disk as it goes
