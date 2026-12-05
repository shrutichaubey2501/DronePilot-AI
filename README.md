# DronePilot AI: Your intelligent partner for every drone need.

A website chat for product questions. It answers from a local catalogue file, can search the company website, and can search the public web when the visitor turns that on. Answers cite the source they used. Comparison numbers are calculated in Python.

The catalogue shipped in this repository is fictional fixture data. It is not an Electromech or InsideFPV specification. The assistant is not a flight controller, a mission planner, or a targeting tool.

Technical design, data model, and request flow are in [project_architecture.md](project_architecture.md).

## Tech stack

| Purpose | What runs it |
| --- | --- |
| Page | React 19, TypeScript, Vite 8, Tailwind 4. Node 24.22.1 (`frontend/.node-version`). |
| API | FastAPI and Uvicorn. Python 3.12, managed by uv. |
| Chat model | Ollama `qwen2.5:14b`, called through `langchain-openai` at `http://127.0.0.1:11434/v1`. |
| Agent | LangChain `create_agent`, which compiles a LangGraph tool loop. |
| Catalogue retrieval | PostgreSQL 17 with pgvector. Vector search plus full-text search. |
| Embeddings | `BAAI/bge-small-en-v1.5` through sentence-transformers. 384 dimensions, CPU. |
| Company and web search | Tavily, called from the API. The key stays in `.env`. |
| Database process | Docker image `pgvector/pgvector:pg17`. Docker does not run Ollama. |

## What to install first

1. [Docker Desktop](https://www.docker.com/products/docker-desktop/). Leave it running.
2. [Ollama](https://ollama.com/). Then pull the chat model:

   ```bash
   ollama pull qwen2.5:14b
   ```

3. [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs Python 3.12 for this project. Do not use a different Python.
4. Node 24.22.1. `frontend/.node-version` records that version.
5. A [Tavily](https://tavily.com/) API key. Catalogue answers work without it. InsideFPV search and the web switch need it.

## Set up

Run these from the repository root unless a step says otherwise. Compose reads `.env` from the current directory. Running it from your home directory fails.

```bash
cp .env.example .env
```

Open `.env` and paste your key after `TAVILY_API_KEY=`. Do not commit `.env`.

Leave `INCLUDE_FIXTURE_DATA=true` while the shipped catalogue file is the fixture. That file is `data/documents/electromech_catalogue.md`.

Start the database:

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml up -d
```

Install the backend, create the tables, and load the catalogue. The first ingest downloads the embedding model. No Hugging Face account is required.

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.knowledge.ingest
```

Install the page:

```bash
cd ../frontend
npm install
```

## Run

Use two terminals.

API, from `backend`:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Page, from `frontend`:

```bash
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`. The page proxies `/api` to port 8000.

Ollama must already be running. A catalogue question such as "What is the endurance of the Northline Scout S1?" should answer 42 minutes. "Compare the two scout airframes" should report 42 minutes and 27 minutes, a difference of 15. **Search the web** starts off.

Stop the database from the repository root:

```bash
docker compose --env-file .env -f infrastructure/docker-compose.yml down
```

`down -v` also deletes the database volume.

## Tests

From `backend`, with Postgres running:

```bash
uv run pytest
```

## Replace the catalogue

Edit `data/documents/electromech_catalogue.md`, or replace that file with an approved export in the same format. Each product is a `## Product:` section. The format is in [project_architecture.md](project_architecture.md). Then, from `backend`:

```bash
uv run python -m app.knowledge.ingest
```

When the file is an approved catalogue, set `approval_status` and `authority_level` to `approved` and `official`, set `INCLUDE_FIXTURE_DATA=false`, and ingest again.

## If something fails

| What you see | What to do |
| --- | --- |
| `couldn't find env file` | Run Compose from the repository root, not your home directory. |
| Port 5432 is in use | Stop the other Postgres, or change `POSTGRES_PORT` and the port in `DATABASE_URL` together. |
| Ready check returns 503 | Docker Desktop is not running, or the container is not healthy yet. |
| Products list is empty | `INCLUDE_FIXTURE_DATA` is false, or ingest has not been run. |
| Chat hangs, then fails | Ollama is not running, or `qwen2.5:14b` is not pulled. |
| Company or web search says it is unavailable | `TAVILY_API_KEY` is empty. Catalogue answers still work. |
