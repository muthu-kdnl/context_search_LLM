"""SQLite holds documents and chunk text; vector stores hold only ids + vectors."""
import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id     INTEGER PRIMARY KEY,
    path   TEXT UNIQUE NOT NULL,
    sha256 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
    id     INTEGER PRIMARY KEY,
    doc_id INTEGER NOT NULL REFERENCES documents(id),
    ord    INTEGER NOT NULL,
    text   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
"""


class MetadataDB:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        with self.lock:
            self.conn.executescript(SCHEMA)

    def get_document(self, path: str):
        with self.lock:
            return self.conn.execute(
                "SELECT * FROM documents WHERE path = ?", (path,)
            ).fetchone()

    def all_paths(self) -> list[str]:
        with self.lock:
            return [r["path"] for r in self.conn.execute("SELECT path FROM documents")]

    def add_document(self, path: str, sha256: str, chunks: list[str]) -> list[int]:
        """Insert a document and its chunks; return the new chunk ids."""
        with self.lock:
            cur = self.conn.execute(
                "INSERT INTO documents (path, sha256) VALUES (?, ?)", (path, sha256)
            )
            doc_id, ids = cur.lastrowid, []
            for ord_, text in enumerate(chunks):
                c = self.conn.execute(
                    "INSERT INTO chunks (doc_id, ord, text) VALUES (?, ?, ?)",
                    (doc_id, ord_, text),
                )
                ids.append(c.lastrowid)
            self.conn.commit()
            return ids

    def delete_document(self, path: str) -> list[int]:
        """Remove a document; return the chunk ids to delete from the vector store."""
        with self.lock:
            doc = self.conn.execute(
                "SELECT * FROM documents WHERE path = ?", (path,)
            ).fetchone()
            if doc is None:
                return []
            ids = [
                r["id"]
                for r in self.conn.execute(
                    "SELECT id FROM chunks WHERE doc_id = ?", (doc["id"],)
                )
            ]
            self.conn.execute("DELETE FROM chunks WHERE doc_id = ?", (doc["id"],))
            self.conn.execute("DELETE FROM documents WHERE id = ?", (doc["id"],))
            self.conn.commit()
            return ids

    def get_chunks(self, ids: list[int]) -> dict[int, sqlite3.Row]:
        if not ids:
            return {}
        with self.lock:
            marks = ",".join("?" * len(ids))
            rows = self.conn.execute(
                f"SELECT c.id, c.ord, c.text, d.path FROM chunks c "
                f"JOIN documents d ON d.id = c.doc_id WHERE c.id IN ({marks})",
                ids,
            )
            return {r["id"]: r for r in rows}

    def counts(self) -> dict:
        with self.lock:
            docs = self.conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            chunks = self.conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            return {"documents": docs, "chunks": chunks}
