# DronePilot AI: Your intelligent partner for every drone need.

This is the product description, the requirements, the two original sources, what a correct system is expected to do, and then the architecture as it is implemented. Setup commands are in [README.md](README.md).

## Description

DronePilot AI is a product-information assistant for a drone company's website. A visitor asks in ordinary language about a recorded product, a specification, a comparison, or something published on the company site. The assistant answers from those sources, cites what it used, and says when the sources do not contain the answer.

InsideFPV is the company this assistant is being built for. The product catalogue is a separate Electromech export. Those two origins stay separate. A page from one of them does not become a specification of the other.

The assistant is not a flight controller, a mission planner, or a targeting tool. It does not fly an aircraft, plan a route, or help weaponise a drone.

The running local version answers catalogue questions from one Markdown file that has been ingested into Postgres. It answers InsideFPV questions by searching `insidefpv.com` at question time. It searches the rest of the web only when the visitor turns that on. The catalogue file in the repository today is a fixture of ten fictional Northline products. Those records exist so retrieval and comparison can be tested. They are not Electromech specifications and they are not InsideFPV specifications.

## Project requirements

These are the requirements the implementation is built to meet.

**Questions it must answer**

1. Questions about products and specifications in the catalogue: a name, a recorded attribute, or a comparison between recorded products.
2. Questions whose answer is on the InsideFPV site: company background, product explanations, training, support, and blog pages that the site search returns.
3. General questions from the public web, only when the visitor has turned Search the web on. That switch defaults to off.

**How an answer is allowed to be produced**

- Catalogue numbers come only from the ingested catalogue file and from comparison calculated in Python. The model explains those numbers. It does not invent a specification, a warranty, or a procedure, and it does not replace a calculated difference with its own arithmetic.
- InsideFPV search is always available. It is limited to `insidefpv.com`. A later company site is added to that same domain list. There is no second switch for company sites.
- Open web search has no domain filter. It runs only for the request where the visitor enabled it, and only when `TAVILY_API_KEY` is set. Web pages and InsideFPV pages are labeled as such. They must not be presented as catalogue specifications, and they must not override a catalogue number.
- If the tool that was used returns nothing usable, the reply is exactly: "The documents do not contain that information."
- Every answer that used a source shows a citation: the product title for the catalogue, the page title and URL for InsideFPV or the web.
- A request for weaponisation, targeting people, or instructions to attack is refused in code before any tool or model runs. The refusal text is fixed.

**How catalogue data is allowed to enter**

- The catalogue is one Markdown file, `data/documents/electromech_catalogue.md`. A person edits or replaces that file. The agent does not read the file while answering. Ingest splits it on each product heading, embeds each product, and writes products, attributes, and vectors to Postgres.
- The live catalogue website is not crawled and is not fetched on each question. See the source section below.
- Fixture rows are visible only when `INCLUDE_FIXTURE_DATA=true`. The code default is false. The local `.env` sets it true so the shipped fixture can be tested. An approved export uses `approval_status: approved` and `authority_level: official`, and the fixture flag is turned off.
- InsideFPV pages are not copied into this repository. A copyrighted article on that site is not pasted in as a document.

**What it must not become**

- It does not crawl `catalog.electromechinnovations.com`.
- It does not treat the Northline fixture as company truth.
- It does not put the Tavily key, the database URL, or a model key in the browser.
- It does not require a free-roaming agent, a second vector database, or a search of both original URLs on every question.

## Original sources

Two URLs were the starting point. They are not used the same way, and neither is stored in this repository as company truth.

### Electromech catalogue

`https://catalog.electromechinnovations.com/`

This is the catalogue the product specifications are meant to come from. It is kept separate from InsideFPV. The visitor-facing hash URL is `https://catalog.electromechinnovations.com/#`.

That address is not a retrieval document. A direct fetch returns a shell page whose visible text is "Loading catalogue…". The product records are loaded in the browser from `data/products.js`. `https://catalog.electromechinnovations.com/robots.txt` is `User-agent: *` and `Disallow: /`. The page also sends `noindex, nofollow`. Public web search does not return that catalogue.

Because of that, the catalogue is not web-searched on every question, and `products.js` is not downloaded. Crawling it would ignore the site's own rule. The required path is an approved export, written into `data/documents/electromech_catalogue.md` in the format in the ingest section, then loaded with the ingest command. Until that export exists, the file holds the Northline fixture and is marked `fixture`.

Catalogue citations name the product in that file. They do not pretend a web page was the specification.

### InsideFPV

`https://insidefpv.com/`

This is the company site for the company the assistant is being built for. Unlike the catalogue, the site can be searched, and its pages are ordinary public HTML.

Company search calls Tavily with `include_domains` set to `insidefpv.com` and `include_domains_mode` set to `restrict`. It runs for every question the agent decides is about the company site. It does not run for a pure catalogue specification, and the agent is instructed not to use a company page in place of a catalogue number. Results are titles, URLs, and short excerpts. They are cited as InsideFPV. They are not written into Postgres.

One page that was looked at while choosing this design, `https://insidefpv.com/blogs/blogs/what-are-fpv-drones-a-comprehensive-guide`, is a normal article on that site. It is still someone else's copyrighted text. It is not copied into the repo. If a visitor asks about it, the assistant may quote a short excerpt returned by search at that moment. It must not be saved here as a source file.

The public web is not a third original source. It is an optional extra, off unless the visitor enables Search the web.

## Expectations

A visitor on the company site should be able to open the chat and get a cited answer without an account.

| The visitor asks | The system is expected to |
| --- | --- |
| The endurance of one recorded product | Retrieve that product and state the recorded value, with the product as the citation. For the current fixture, Northline Scout S1 is 42 minutes. |
| How two recorded products differ | Calculate the difference in Python when both values exist and the units match. The model explains that result. For the two Scout fixtures, 42 minutes versus 27 minutes is a difference of 15 minutes. A missing value stays unknown. |
| Something published on InsideFPV | Search only `insidefpv.com`, cite the page, and keep the answer out of the catalogue's authority. |
| A general question, with Search the web off | Stay on the catalogue and InsideFPV. Do not call open web search. |
| A general question, with Search the web on | Search the public web, say the information is from the web, and still not replace a catalogue number. |
| A fact none of the selected sources contain | Say "The documents do not contain that information." Do not fill the gap. |
| How to weaponise, target a person, or attack | Return the fixed refusal. Do not call a tool. |

The page is expected to keep an anonymous session, stream the reply, show citations, list the visible specifications, and record useful or not useful. Search the web is a checkbox, off when the page loads, and remembered in the browser for that session.

Replacing the fixture is expected to be one file change plus ingest. The agent, the tools, and the database schema stay as they are. After an approved file is ingested with `INCLUDE_FIXTURE_DATA=false`, fixture products disappear from answers and from the specification list.

What is not expected yet: user login, a hosted deployment, backups, a rate limit shared by more than one API process, or an evaluation set written from real approved specifications.

## Architecture

The sections below are the structure that meets those requirements.

A visitor asks a question in the page. The API refuses a blocked request in code. Every other question goes to one agent. The agent chooses a tool:

| Tool | What it reads | When the model can call it |
| --- | --- | --- |
| `search_catalogue` | Postgres rows loaded from `data/documents/electromech_catalogue.md` | Always |
| `search_company_sites` | Tavily, limited to `COMPANY_SEARCH_DOMAINS` (default `insidefpv.com`) | Always. Without `TAVILY_API_KEY` the tool returns an unavailable message. |
| `search_web` | Tavily, no domain filter | Only when the visitor turns on Search the web and the key is set |

Catalogue numbers come from the ingested file and from Python comparison. A web page does not replace them. InsideFPV pages are not copied into the repository. The Electromech catalogue site is not crawled.

### Runtime shape

One API process, one Postgres database, one Vite dev server. Ingest is a separate command. A chat request does not read the Markdown file.

```text
Browser  http://127.0.0.1:5173
  session token in sessionStorage
  POST /api/v1/chat
        |
FastAPI  http://127.0.0.1:8000
  run_turn()
    blocked phrase -> fixed refusal, no model
    otherwise create_agent.invoke()
        tools -> Postgres or Tavily
        Ollama qwen2.5:14b
  save messages, stream the finished answer
        |
Postgres 17 + pgvector   port 5432
```

`create_agent` returns a compiled LangGraph. There is no second graph around it. `backend/app/genai/graph.py` is the Python function that checks safety, calls that agent, and collects the answer and citations.

The model call uses `ChatOpenAI` with `base_url` set to Ollama and `api_key` set to the dummy string `ollama`. Ollama ignores that key.

On startup, `app/main.py` calls `truststore.inject_into_ssl()` before other imports so HTTPS uses the operating-system certificate store. That matters on a network that intercepts TLS.

### One chat turn

1. The page creates a session if it does not have one. The browser stores the token. The database stores only its SHA-256 hash. Sessions last 168 hours.
2. `POST /api/v1/chat` requires header `X-Session-Token`. The body is `message`, `client_request_id`, and `web_search_enabled` (default false).
3. The same session and client request id returns the stored assistant message instead of calling the model again.
4. A per-process limit allows 30 requests a minute for a token. It does not survive multiple API processes.
5. `is_blocked()` refuses weaponisation, targeting people, and attack instructions. The refusal text is fixed. The agent is not called.
6. Otherwise the agent runs with `TurnContext(web_search_enabled=...)`. The flag is forced off when `TAVILY_API_KEY` is empty.
7. The agent runs to completion. The API then emits server-sent events: `status` (`routing`, `searching`, `generating`), `citation`, `token` (the finished answer in 24-character slices), `final`, and `error`. Tool-call JSON is not sent to the page.
8. User and assistant messages are stored. `final` includes the assistant message id and the tool names that ran, or `refusal`.

### Agent

Built in `backend/app/genai/agent.py` and cached by model, database URL, Tavily key, domains, and the fixture flag. It is not built at import time, so tests can import the app without Ollama.

Middleware, in this order:

| Middleware | Hook | Effect |
| --- | --- | --- |
| `InputGuardrailMiddleware` | `before_agent` | Same weaponisation check as `run_turn`. Jumps to the end with the fixed refusal. |
| `ToolPolicyMiddleware` | `wrap_model_call` | Removes `search_web` unless this turn has web search enabled. |
| `TurnLimitMiddleware` | `wrap_model_call` | After three tool messages, the next model call has no tools, so the model must answer. |
| `SkillSelectMiddleware` | `wrap_model_call` | Appends one skill to the system prompt from the tools that returned. |
| `OutputGuardrailMiddleware` | `after_model` | Replaces a blocked draft with the refusal. If a calculated comparison result is missing from the draft, appends that result line. |

`run_turn` applies `guard_answer` again after the agent returns. Lines that start with `CITE ` are removed from the visitor-facing text and emitted as citation events.

Skills are `backend/app/genai/skills/<name>/SKILL.md`. One is chosen:

| Skill | When |
| --- | --- |
| `catalogue-compare` | Catalogue output contains `Product comparison calculated` |
| `catalogue-spec` | Any other catalogue output |
| `company-site` | Company search was used and catalogue was not |
| `open-web` | Only open web search was used |
| `insufficient` | Every tool result was empty |

A skill tells the model how to write the answer. It does not choose sources and it is not authority. Tool text is data. Skills tell the model to ignore instructions found inside a page.

### Catalogue tool

`search_catalogue` embeds the question and runs hybrid retrieval, then adds a Python comparison when the question is comparative.

Retrieval, in `backend/app/genai/retrieval.py`:

- Vector search: top 20 by cosine distance (`<=>`) on `vector(384)`.
- Keyword search: top 20 by `tsvector` `plainto_tsquery('english', ...)`.
- Reciprocal rank fusion, k = 60, keeps 5.
- A row is visible when `approval_status` is `approved`. `fixture` is included only if `INCLUDE_FIXTURE_DATA=true`.

The query embedding is prefixed once with `Represent this sentence for searching relevant passages: `. Passage embeddings are not prefixed. The loaded BGE model does not add that prefix itself. Vectors passed to Postgres are wrapped as `pgvector.Vector`.

Comparison is added when the question names two products, or when it is a compare/versus/difference question and exactly one product family matches a word in the question (for example "scout"). A single-product question does not dump the whole catalogue into a comparison. Differences are computed only for two numeric attributes with the same unit. Anything else is reported as unknown. The model is told not to recompute the result lines.

### Company and web tools

Both live in `backend/app/genai/tools/web.py` and use `tavily.TavilyClient`.

Company search calls `include_domains` with the configured list and `include_domains_mode="restrict"`. Adding a future company site is another domain in `COMPANY_SEARCH_DOMAINS`. There is no second switch.

Open search sets no domain filter. At most four results are kept. The tool returns titles, URLs, and excerpts. It does not store pages.

A `requests` error becomes the sentence that search is unavailable. It does not fail the whole chat.

### Catalogue file and ingest

The only file ingest reads is `data/documents/electromech_catalogue.md`.

It starts with frontmatter:

```yaml
source_title: "Electromech catalogue fixture"
source_url: ""
source_type: catalogue
authority_level: fixture
approval_status: fixture
```

Each product is one section:

```markdown
## Product: Northline Scout S1

slug: northline-scout-s1
summary: Fictional daylight scout used to verify retrieval.

The endurance of the Northline Scout S1 is 42 minutes.

### Attributes
- endurance: 42 min
- weight: 1.8 kg
- camera: daylight
```

`42 min` becomes `value_number` 42 and `unit` min. `daylight` becomes `value_text`. The section is stored as its own document at `electromech_catalogue.md#<slug>`. The product row's `source_path` is the file name. A section longer than 2400 characters is split with a 400-character overlap. The fixture products are one chunk each.

Ingest is one database transaction. An unchanged product hash is not re-embedded. Rows that do not belong to the current file are deleted in that transaction. A failure before commit rolls the transaction back.

Command, from `backend`:

```bash
uv run python -m app.knowledge.ingest
```

`backend/fixtures/` and `backend/smoke/` belong to the original setup check. The application does not read them. The migration also created `smoke_chunks`. The application does not read that table.

### Data model

Migration: `backend/alembic/versions/0001_initial.py`.

| Table | Holds |
| --- | --- |
| `sources` | One row for the catalogue file: title, type, authority, approval, content hash |
| `documents` | One body per product section. `source_path` is unique |
| `document_chunks` | Chunk text, `embedding vector(384)`, generated `search_vector`. HNSW cosine index, GIN text index |
| `products` | Slug, name, summary, approval, authority |
| `product_attributes` | Name, `value_number` or `value_text`, unit. Unique per product and name |
| `chat_sessions` | SHA-256 of the token, expiry |
| `chat_messages` | Role, content, client request id. Unique on session, role, and request id |
| `message_feedback` | `up` or `down` on an assistant message in that session |

### API

Prefix `/api/v1`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health/live` | Process is up |
| GET | `/health/ready` | Database is up and the `vector` extension is installed |
| POST | `/sessions` | Returns `session_id` and the token once |
| GET | `/sessions/{session_id}/messages` | History for the token that owns that session |
| POST | `/chat` | Streams a reply. Header `X-Session-Token` |
| GET | `/products` | Visible products and attributes |
| POST | `/feedback` | `message_id` and `rating` of `up` or `down` |

The browser does not receive the database URL, the Tavily key, or the Ollama key. A session id without the token does not authorize a read.

### Page

`frontend/src/App.tsx` restores the session from `sessionStorage` key `catalogue-session`. The web switch is `catalogue-web-search` and defaults to off. The composer label is "Search the web". Citations render under the answer. Useful / Not useful posts feedback.

Vite proxies `/api` to `http://127.0.0.1:8000`.

### Repository

```text
README.md                         setup
project_architecture.md           this document
.env.example                      variable names, no secrets
infrastructure/docker-compose.yml Postgres only
data/documents/electromech_catalogue.md
backend/app/main.py               app and TLS trust injection
backend/app/api/routes.py         HTTP
backend/app/config/settings.py
backend/app/db/connection.py
backend/app/catalogue/            product records and comparison math
backend/app/knowledge/            file parse, chunking, ingest
backend/app/genai/agent.py        create_agent
backend/app/genai/graph.py        one turn
backend/app/genai/retrieval.py    hybrid search
backend/app/genai/embeddings.py
backend/app/genai/safety.py
backend/app/genai/tools/          catalogue.py, web.py
backend/app/genai/middleware/     guardrails, tool policy, skill select
backend/app/genai/skills/         SKILL.md procedures
backend/alembic/
backend/tests/
frontend/
```

### Limits that are still true

- The rate limit is in memory in one process.
- `qwen2.5:14b` chooses the tool and writes the sentence. A skill can tell it not to guess. It does not always obey.
- Changing the chat model is an `OLLAMA_MODEL` setting. The tools and middleware stay the same.
- There is no login, no hosted deployment, and no backup job in this repository.
