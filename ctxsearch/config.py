"""All settings come from environment variables so nothing is hard-coded."""
import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    docs_dir: Path      # folder of source documents
    data_dir: Path      # where indexes and metadata live
    backend: str        # "chroma" or "faiss"
    embed_model: str    # sentence-transformers model name, or "hash" for offline smoke tests
    chunk_size: int     # characters per chunk
    chunk_overlap: int  # characters shared between neighbouring chunks
    llm_base_url: str   # Ollama server base URL
    llm_model: str      # Ollama model name
    min_score: float    # minimum semantic-search score accepted by RAG

    @property
    def store_dir(self) -> Path:
        # Each backend keeps its own index and metadata, so you can ingest
        # into both and compare them side by side.
        return self.data_dir / self.backend


def get_settings() -> Settings:
    backend = os.getenv("CTX_BACKEND", "chroma").lower()
    if backend not in ("chroma", "faiss"):
        raise ValueError(f"CTX_BACKEND must be 'chroma' or 'faiss', got {backend!r}")
    return Settings(
        docs_dir=Path(os.getenv("CTX_DOCS_DIR", ROOT / "docs")),
        data_dir=Path(os.getenv("CTX_DATA_DIR", ROOT / "data")),
        backend=backend,
        embed_model=os.getenv("CTX_EMBED_MODEL", "all-MiniLM-L6-v2"),
        chunk_size=int(os.getenv("CTX_CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CTX_CHUNK_OVERLAP", "150")),
        llm_base_url=os.getenv("CTX_LLM_BASE_URL", "http://localhost:11434"),
        llm_model=os.getenv("CTX_LLM_MODEL", "llama3.2:3b"),
        min_score=float(os.getenv("CTX_MIN_SCORE", "0.30")),
    )
