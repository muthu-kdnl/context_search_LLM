"""uvicorn ctxsearch.api:app --reload"""
import os
from functools import lru_cache
import threading
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .engine import Engine
from .extract import supported
from .llm import OllamaClient
from .rag import answer_question

_debug = os.getenv("CTX_DEBUG") == "1"
app = FastAPI(
    title="Context Search",
    docs_url="/docs" if _debug else None,
    redoc_url="/redoc" if _debug else None,
)
_chat_semaphore = threading.Semaphore(
    int(os.getenv("CTX_MAX_CONCURRENT_CHAT", "4"))
)

# Only needed when a page on another origin calls the API directly (e.g. the
# chat widget embedded in another app). Comma-separated, e.g.
# CTX_CORS_ORIGINS=https://intranet.example.com,http://localhost:3000
_origins = [o.strip() for o in os.getenv("CTX_CORS_ORIGINS", "").split(",") if o.strip()]
if _origins:
    app.add_middleware(CORSMiddleware, allow_origins=_origins,
                       allow_methods=["GET", "POST"], allow_headers=["*"])


@lru_cache
def engine() -> Engine:
    return Engine()


@lru_cache
def llm_client() -> OllamaClient:
    return OllamaClient(engine().s.llm_base_url, engine().s.llm_model)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., max_length=2000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    k: int = Field(5, ge=1, le=50)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=10)


# Plain `def` endpoints run in FastAPI's thread pool, so model inference
# does not block the event loop.
@app.get("/health")
def health():
    return engine().stats()


@app.get("/search")
def search(q: str = Query(..., min_length=1), k: int = Query(5, ge=1, le=50)):
    return {"query": q, "results": engine().search(q, k)}


@app.post("/ingest")
def ingest():
    return engine().ingest()


@app.post("/chat")
def chat(req: ChatRequest):
    if not _chat_semaphore.acquire(timeout=2.0):
        raise HTTPException(status_code=429, detail="Too many concurrent chat requests")
    try:
        return answer_question(
            req.message,
            engine(),
            llm_client(),
            req.k,
            history=[m.model_dump() for m in req.history],
        )
    finally:
        _chat_semaphore.release()


@app.get("/files/{file_path:path}")
def files(file_path: str):
    docs_dir = engine().s.docs_dir.resolve()
    candidate = docs_dir / file_path
    if candidate.is_symlink():
        raise HTTPException(status_code=403, detail="Symlink files are not allowed")
    resolved = candidate.resolve()
    try:
        resolved.relative_to(docs_dir)
    except ValueError:
        raise HTTPException(status_code=403, detail="File is outside the documents directory")
    if resolved == docs_dir:
        raise HTTPException(status_code=403, detail="File is outside the documents directory")
    if not resolved.is_file() or not supported(resolved):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(resolved)
