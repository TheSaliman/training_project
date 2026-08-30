# AGENTS.md

Persian book search app: FastAPI + SQLModel + Postgres/pgvector. Selenium crawls Iranian book sites, books are stored in Postgres, embedded via Ollama (`qwen3-embedding`, 4096-dim), searched lexically and semantically.

## Environment
- Python 3.12 venv at repo root `.venv`. There is **no requirements.txt / pyproject.toml** (deleted intentionally) — reuse `.venv` or check installed versions with `.venv/bin/pip list`.
- Run commands from repo root: `app/config.py` loads `.env` relative to CWD.

## Services & setup
- `docker compose up --build -d` starts Postgres/pgvector (container `books_db_container`) and Qdrant.
- Postgres host port is **6543**. `.env.example` is stale (says 5432) — trust the real `.env` and `app/config.py` default.
- Fresh DB volume: enable pgvector **before** starting the API (tables auto-create at startup):
  ```bash
  docker exec -it books_db_container psql -U books_user -d books_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
  ```

## Running & verifying
- Run the app (FastAPI + Gradio UI mounted at `/`): `python main.py` from repo root (or `fastapi run main.py`). `uvicorn.run("main:app", reload=True)` in the `__main__` guard.
- No tests or lint config exist. Verify by exercising the flow:
  1. `POST /books/crawl?url=...` — crawls, saves, **and embeds** new books in one atomic step (if the embedder is down the whole crawl fails and nothing is saved; opens a visible Chromium window)
  2. `POST /books/index` — incremental; only embeds books missing/outdated embeddings (idempotent, cheap to re-run)
  3. `GET /books/search?query=...&limit=&offset=&author=&publisher=` / `GET /books/semantic-search?query=...&limit=`
  4. `GET /books/filters` — distinct authors/publishers for UI dropdowns
  5. `GET /books/{id}` — one book with its editions (for the UI detail panel)
- `/health` works with no DB.

## External dependencies (hardcoded endpoints)
- Embeddings: Ollama at `http://192.168.0.111:11434`, model `qwen3-embedding:latest` (4096-dim; `Vector(4096)` schema in `app/models.py` breaks if the model changes).
- Unknown-site crawl extraction: second Ollama at `http://192.168.0.110:11435`, model `gemma4` (configured via `EXTRACTOR_URL` / `EXTRACTOR_MODEL` env vars in `.env`).
- Crawler: Selenium launches `/usr/bin/chromium` non-headless; known sites use CSS selectors from `website_configs` in `app/services/crawler.py`.

## Conventions
- Data model: `Book` = work (title + author, deduped on both); `Edition` = one publication of it (deduped on book + publisher; fields publisher/translator/year/pages/shabak/cover_url/description/source_url are nullable so incomplete data is fine). Search/semantic responses are `BookOut` (book with nested `editions`).
- Persian text must pass through `clean_persian_text` (`app/services/indexing.py`) before embedding/matching (normalizes Arabic yeh/kaf to Farsi forms).
- `*.ipynb` files are gitignored scratch experiments.
- `app/vectordatabase.py` (Qdrant client) is unwired WIP — search currently runs through pgvector only.
