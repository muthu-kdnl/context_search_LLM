"""Wires the pieces together: one Engine per backend."""
import hashlib
from pathlib import Path
from urllib.parse import quote

from .chunk import chunk_text
from .config import Settings, get_settings
from .embed import get_embedder
from .extract import extract_text, supported
from .metadata import MetadataDB
from .stores import get_store


class Engine:
    def __init__(self, settings: Settings | None = None):
        self.s = settings or get_settings()
        self.embedder = get_embedder(self.s.embed_model)
        self.db = MetadataDB(self.s.store_dir / "meta.sqlite")
        self.store = get_store(self.s.backend, self.s.store_dir, self.embedder.dim)

    def ingest(self) -> dict:
        """Index new and changed files; drop files that have been removed."""
        stats = {"added": 0, "updated": 0, "unchanged": 0, "removed": 0, "skipped": 0}
        seen = set()
        for path in sorted(self.s.docs_dir.rglob("*")):
            if not path.is_file() or not supported(path):
                continue
            key = str(path.relative_to(self.s.docs_dir))
            seen.add(key)
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            existing = self.db.get_document(key)
            if existing and existing["sha256"] == sha:
                stats["unchanged"] += 1
                continue
            try:
                chunks = chunk_text(extract_text(path), self.s.chunk_size, self.s.chunk_overlap)
            except Exception as exc:  # one bad file should not stop the run
                print(f"skip {key}: {exc}")
                stats["skipped"] += 1
                continue
            if not chunks:  # e.g. a scanned PDF with no text layer
                print(f"skip {key}: no extractable text")
                stats["skipped"] += 1
                continue
            if existing:
                self.store.delete(self.db.delete_document(key))
            ids = self.db.add_document(key, sha, chunks)
            self.store.add(ids, self.embedder.encode(chunks))
            stats["updated" if existing else "added"] += 1
        for key in set(self.db.all_paths()) - seen:
            self.store.delete(self.db.delete_document(key))
            stats["removed"] += 1
        self.store.persist()
        return stats

    def search(self, query: str, k: int = 5) -> list[dict]:
        hits = self.store.search(self.embedder.encode([query])[0], k)
        rows = self.db.get_chunks([i for i, _ in hits])
        return [
            {"score": round(score, 4), "path": rows[i]["path"],
             "chunk": rows[i]["ord"], "text": rows[i]["text"],
             "url": f"/files/{quote(rows[i]['path'])}"}
            for i, score in hits if i in rows
        ]

    def stats(self) -> dict:
        return {"backend": self.s.backend, "embed_model": self.s.embed_model,
                "vectors": self.store.count(), **self.db.counts()}
