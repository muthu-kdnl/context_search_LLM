from pathlib import Path


def get_store(backend: str, directory: Path, dim: int):
    """Imports are lazy so you only need the library for the backend you use."""
    if backend == "chroma":
        from .chroma_store import ChromaStore
        return ChromaStore(directory / "chroma", dim)
    if backend == "faiss":
        from .faiss_store import FaissStore
        return FaissStore(directory, dim)
    raise ValueError(f"unknown backend {backend!r}")
