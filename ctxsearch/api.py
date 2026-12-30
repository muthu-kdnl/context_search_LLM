"""uvicorn ctxsearch.api:app --reload"""
import os
from functools import lru_cache

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from .engine import Engine

app = FastAPI(title="Context Search")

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
