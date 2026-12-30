# Context Search API. Build: docker build -t context-search-api .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# CPU-only torch first: the default wheel pulls in several GB of CUDA libraries.
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

# Bake the embedding model into the image so containers start offline.
ARG CTX_EMBED_MODEL=all-MiniLM-L6-v2
ENV CTX_EMBED_MODEL=${CTX_EMBED_MODEL}
RUN python -c "import os; from sentence_transformers import SentenceTransformer as S; S(os.environ['CTX_EMBED_MODEL'])"

RUN useradd --create-home --uid 1000 app \
    && mkdir -p /app/docs /app/data \
    && chown -R app:app /app/data /app/.cache
# Explicit modes: don't depend on the permissions of the files on the build host.
COPY --chown=root:root --chmod=u=rwX,go=rX ctxsearch ./ctxsearch
USER app

ENV CTX_DOCS_DIR=/app/docs \
    CTX_DATA_DIR=/app/data \
    HF_HUB_OFFLINE=1

EXPOSE 8000
# Index whatever is mounted at /app/docs, then serve.
CMD ["sh", "-c", "python -m ctxsearch.cli ingest && exec uvicorn ctxsearch.api:app --host 0.0.0.0 --port 8000"]
