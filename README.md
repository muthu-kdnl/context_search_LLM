# context_search

A minimal, fully local semantic search over a folder of documents.
Same pipeline, two interchangeable vector backends (Chroma and FAISS), with a
command line, an HTTP API, and a React chat UI that can be embedded in other apps.

    docs/ -> extract (pdf, docx, txt, md) -> chunk -> embed -> Chroma | FAISS
                                              chunk text + file paths -> SQLite

## Setup

Requires Python 3.10+ (tested on 3.12, macOS).

    git clone https://github.com/ottlin/context_search.git
    cd context_search
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt

The first run downloads the `all-MiniLM-L6-v2` embedding model (about 90 MB)
once; after that everything runs offline. Run all commands below from the
repo root with the virtualenv active.

## Usage

### 1. Add documents

Copy `.pdf`, `.docx`, `.txt` or `.md` files into `docs/`; subfolders are fine.
Other file types are ignored. `docs/samples/` already has six sample files,
so you can try everything below straight after setup.

### 2. Build the index

    python -m ctxsearch.cli ingest

    {"added": 6, "updated": 0, "unchanged": 0, "removed": 0, "skipped": 0}

Run it again whenever `docs/` changes. It is incremental: unchanged files are
skipped, edited files are re-indexed, and deleted files are dropped from the
index. Files with no extractable text (empty files, scanned PDFs) are reported
as `skipped`.

### 3. Search from the command line

    python -m ctxsearch.cli search "time off after having a baby" -k 3

    [0.395] samples/leave_policy.md (chunk 0)
        # Leave Policy Full-time employees get 20 days of paid vacation per ...

Each hit shows the similarity score (higher is closer, max 1.0), the file,
which chunk of the file matched, and the first 200 characters of that chunk.
Queries are matched on meaning, so they need not share words with the text.

    python -m ctxsearch.cli stats     # backend, model, document/chunk counts

### 4. Search over HTTP

    uvicorn ctxsearch.api:app --reload          # http://localhost:8000

| Method | Path                    | Returns                                      |
|--------|-------------------------|----------------------------------------------|
| GET    | `/health`               | Backend, model and index counts              |
| GET    | `/search?q=...&k=5`     | Top `k` hits (1 to 50) with score, path, chunk, text |
| POST   | `/ingest`               | Re-index `docs/`; same counts as the CLI     |

    curl "localhost:8000/search?q=parental%20leave&k=2"

    {"query": "parental leave",
     "results": [{"score": 0.5732, "path": "samples/leave_policy.md",
                  "chunk": 0, "text": "# Leave Policy ..."}, ...]}

An empty `q` or a `k` above 50 returns HTTP 422. Interactive docs are at
`http://localhost:8000/docs`.

### 5. Search in the browser

    streamlit run ui.py                         # http://localhost:8501

Type a question, pick how many results to show, and expand a hit to read the
matching text. The sidebar button re-ingests `docs/`.

### 6. Chat in the browser (React)

Needs Node 20+. With the API from step 4 running:

    cd web
    npm install
    npm run dev                                 # http://localhost:5173

Ask a question or click a suggestion. Each answer lists the matching passages
with file, chunk and score; click one to read it. Enter sends, Shift+Enter
adds a new line. URL options: `?mock` tries the UI with no API running, and
`?floating` shows the corner-button version of the widget.

The dev server forwards `/api/*` to `http://localhost:8000`; set
`CTX_API_URL=http://host:port` before `npm run dev` to point it elsewhere.

## Chat widget: embedding it in another app

`web/src/chat/` is self-contained: copy the folder into any React 18+ app.

    import { ChatWidget, contextSearchAdapter } from "./chat";

    <ChatWidget
      adapter={contextSearchAdapter({ baseUrl: "https://search.example.com", k: 5 })}
      title="Ask HR"
      variant="floating"          // corner button that opens a panel; "inline" fills its parent
      suggestions={["How much parental leave do we get?"]}
    />

| Prop          | Default                | Meaning                                    |
|---------------|------------------------|--------------------------------------------|
| `adapter`     | required               | What answers the messages (see below)      |
| `variant`     | `"inline"`             | `"inline"` or `"floating"`                 |
| `title`       | `"Ask the documents"`  | Header text                                |
| `placeholder` | `"Ask a question…"`    | Input placeholder                          |
| `welcome`     | short intro            | Shown while the conversation is empty      |
| `suggestions` | `[]`                   | Clickable example questions                |
| `className`   | `""`                   | Extra class on the root element            |

`contextSearchAdapter` options: `baseUrl` (default `/api`), `k` (results,
default 5) and `minScore` (hide hits below a score, default 0). There is no
good universal `minScore`: on the samples, some wrong files score 0.37 while
some right passages score under 0.1, so tune it on your own documents.

**Plugging in a different backend.** The widget only talks to a `ChatAdapter`
(`web/src/chat/types.ts`):

    interface ChatAdapter {
      send(text: string, history: Message[], signal: AbortSignal): Promise<Reply>;
    }
    // Reply = { text: string; sources?: { title, snippet, score?, detail? }[] }

Return a `Reply` to show an answer, throw to show an error. `history` is the
conversation so far, for backends that need context (an LLM, for example), and
`signal` fires when the user clears the chat. `mockAdapter()` is a working
example in a dozen lines.

**Theming.** All classes start with `csc-`, so they will not clash with the
host app. Override the CSS variables on `.csc` (and `.csc-launcher` for the
floating button), e.g. `.csc { --csc-accent: #0a7d55; --csc-radius: 4px; }`.
Dark mode follows the system setting.

**Calling the API from another origin.** If the host page is not served from
the same origin as the API, allow it with `CTX_CORS_ORIGINS` (below).

## Deploy with Docker

    docker compose up --build -d

| URL                     | What                                     |
|-------------------------|------------------------------------------|
| `http://localhost:8080` | Chat UI (nginx; `/api/*` goes to the API) |
| `http://localhost:8000` | API directly (bound to localhost only)    |

- **Documents:** `./docs` is mounted read-only and indexed every time the API
  container starts. After changing documents, run
  `docker compose restart api` or `curl -X POST localhost:8080/api/ingest`.
- **Index:** kept in the `ctx-data` volume, so restarts only re-index changed
  files. `docker compose down -v` deletes it.
- **Model:** baked into the API image at build time, so containers need no
  internet. To use another model: `docker compose build --build-arg CTX_EMBED_MODEL=<name> api`,
  then `docker compose down -v` and start again (a new model needs a new index).
- **Settings:** `CTX_BACKEND`, `CTX_CORS_ORIGINS` and `CTX_WEB_PORT` (default
  8080) are read from your shell or a `.env` file next to `docker-compose.yml`.
- **Logs:** `docker compose logs -f api`.

The API image is about 3.3 GB (CPU-only PyTorch plus the model); the first build
takes several minutes. The UI image is a small nginx image.

Deploying the two images separately: run the API image with your documents
mounted at `/app/docs` and a volume at `/app/data`, and set `CTX_API_UPSTREAM`
on the web image to the API's URL (default `http://api:8000`).

There is no authentication. Put both behind your own login or VPN before
exposing them beyond your machine or network.

## Settings (environment variables)

| Variable            | Default            | Meaning                                  |
|---------------------|--------------------|------------------------------------------|
| `CTX_BACKEND`       | `chroma`           | `chroma` or `faiss`                      |
| `CTX_DOCS_DIR`      | `./docs`           | Source documents                         |
| `CTX_DATA_DIR`      | `./data`           | Indexes and metadata                     |
| `CTX_EMBED_MODEL`   | `all-MiniLM-L6-v2` | Any sentence-transformers model, or `hash` |
| `CTX_CHUNK_SIZE`    | `1000`             | Characters per chunk                     |
| `CTX_CHUNK_OVERLAP` | `150`              | Characters of overlap                    |
| `CTX_CORS_ORIGINS`  | (none)             | Comma-separated origins allowed to call the API from a browser |

Each backend keeps its own index under `data/<backend>/`, so to compare them:

    CTX_BACKEND=chroma python -m ctxsearch.cli ingest
    CTX_BACKEND=faiss  python -m ctxsearch.cli ingest
    CTX_BACKEND=faiss  python -m ctxsearch.cli search "..."

`CTX_EMBED_MODEL=hash` is a keyword-hashing stand-in for testing the pipeline
without a model download. It is not semantic.

If you change the embedding model or chunk settings, delete `data/` and
ingest again: vectors from different models cannot share an index.

## Testing

`docs/samples/` holds six small documents (a contract, a leave policy, an
outage postmortem, an office move notice, an IT onboarding note, and a long
quarterly review that splits into several chunks). `tests/eval_queries.py`
runs 13 queries against them and checks that the right file comes back.

### 1. Smoke test, no model download

    rm -rf data
    CTX_EMBED_MODEL=hash python -m ctxsearch.cli ingest   # expect "added": 6
    CTX_EMBED_MODEL=hash python -m ctxsearch.cli search "parking new office"
    CTX_EMBED_MODEL=hash python tests/eval_queries.py

This only proves the pipeline runs: expect about 3/13 at rank 1 and 6/13 in
the top 3. `hash` matches individual words, not meaning, so low scores here
are normal.

### 2. Semantic quality

    rm -rf data
    python -m ctxsearch.cli ingest
    python tests/eval_queries.py

Expected with `all-MiniLM-L6-v2`: hit@1 12/13, hit@3 13/13 on both backends.
The one miss at rank 1 is "dependence on a single big customer": its answer is
in the middle of the long quarterly review and comes back third. Queries to try by hand:

| Query                                                  | Should return             |
|--------------------------------------------------------|---------------------------|
| `when do we get paid and how many days does the client have` | `atlas_contract.md`  |
| `time off after having a baby`                         | `leave_policy.md`         |
| `too many workers exhausted the database connections`  | `db_outage_postmortem.md` |
| `which building are we moving to`                      | `office_move.txt`         |
| `dependence on a single big customer`                  | `quarterly_review.md` (the Risks chunk, not chunk 0) |

### 3. Compare backends

    CTX_BACKEND=chroma python -m ctxsearch.cli ingest
    CTX_BACKEND=faiss  python -m ctxsearch.cli ingest
    CTX_BACKEND=chroma python tests/eval_queries.py
    CTX_BACKEND=faiss  python tests/eval_queries.py

Both should return the same files, with near-identical scores.

### 4. Incremental ingest

    python -m ctxsearch.cli ingest            # "unchanged": 6
    echo "Bonus: 2 extra wellness days per year." >> docs/samples/leave_policy.md
    python -m ctxsearch.cli ingest            # "updated": 1
    python -m ctxsearch.cli search "wellness days"
    mv docs/samples/office_move.txt /tmp/
    python -m ctxsearch.cli ingest            # "removed": 1, then `stats` shows 5 documents
    mv /tmp/office_move.txt docs/samples/ && python -m ctxsearch.cli ingest   # "added": 1

Revert the `leave_policy.md` edit afterwards.

### 5. API and UI

    uvicorn ctxsearch.api:app --reload
    curl localhost:8000/health
    curl "localhost:8000/search?q=parental%20leave&k=3"
    curl "localhost:8000/search?q="            # 422: empty query rejected
    curl "localhost:8000/search?q=x&k=100"     # 422: k is capped at 50
    curl -X POST localhost:8000/ingest

    streamlit run ui.py                        # search, and try "Re-ingest docs folder"

### 6. Edge cases

- Put an empty `.txt` file in `docs/` → it shows up as `"skipped"`.
- A scanned PDF with no text layer → also skipped (no OCR yet).
- An unsupported file such as `.png` → ignored, not counted.
- Add a `.pdf` and a `.docx` of your own to check those extractors.

## Layout

    ctxsearch/
      config.py      settings from env vars
      extract.py     file -> text (one function per format)
      chunk.py       text -> overlapping chunks
      embed.py       chunks -> normalised vectors
      metadata.py    SQLite: documents and chunk text
      stores/        base.py (interface), chroma_store.py, faiss_store.py
      engine.py      ingest() and search(), ties it all together
      cli.py         command line
      api.py         FastAPI
    ui.py            Streamlit
    web/             React chat UI (Vite + TypeScript)
      src/chat/      the embeddable widget: ChatWidget, types, adapters/
      src/App.tsx    demo page that uses it
      Dockerfile, nginx.conf
    Dockerfile       API image
    docker-compose.yml  API + chat UI
    docs/samples/    sample documents for testing
    tests/eval_queries.py  scores search results against docs/samples

## Not included yet

Authentication, per-user document permissions, OCR for scanned PDFs, email
(.eml/.pst) parsing, summarisation, keyword/hybrid search, and re-ranking.
