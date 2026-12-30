from pathlib import Path

import numpy as np


class FaissStore:
    """Exact (flat) inner-product index. Swap IndexFlatIP for HNSW/IVF when
    the corpus outgrows brute-force search."""

    def __init__(self, directory: Path, dim: int):
        import faiss
        # faiss-cpu and torch each bundle their own OpenMP runtime; on macOS a
        # multi-threaded faiss search in the same process as torch segfaults.
        # A flat single-query search gains nothing from threads anyway.
        faiss.omp_set_num_threads(1)
        self.faiss = faiss
        directory.mkdir(parents=True, exist_ok=True)
        self.path = directory / "index.faiss"
        if self.path.exists():
            self.index = faiss.read_index(str(self.path))
        else:
            self.index = faiss.IndexIDMap2(faiss.IndexFlatIP(dim))

    def add(self, ids: list[int], vectors: np.ndarray) -> None:
        self.index.add_with_ids(vectors.astype("float32"), np.asarray(ids, dtype="int64"))

    def delete(self, ids: list[int]) -> None:
        if ids:
            self.index.remove_ids(np.asarray(ids, dtype="int64"))

    def search(self, vector: np.ndarray, k: int) -> list[tuple[int, float]]:
        k = min(k, self.count())
        if k == 0:
            return []
        scores, ids = self.index.search(vector.reshape(1, -1).astype("float32"), k)
        return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]

    def count(self) -> int:
        return self.index.ntotal

    def persist(self) -> None:
        self.faiss.write_index(self.index, str(self.path))
