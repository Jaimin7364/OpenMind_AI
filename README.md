# OpenMind AI

OpenMind AI is a modular, evidence-based web research and answer engine. The first version uses custom query processing, web retrieval, lexical ranking, and evidence-based answer templates. It does not use pretrained AI models, external LLM APIs, or model training.

## Project layout

- `backend/`: FastAPI service and shared backend schemas
- `backend/intelligence/`: Member 1 query processing
- `backend/discovery/` and `backend/crawler/`: Member 2 search and safe page extraction
- `backend/retrieval/`: Member 3 ranking and evidence selection
- `backend/answering/`: Member 4 answer construction
- `frontend/`: Member 4 Next.js chat UI and same-origin API proxy
- `docs/api-contracts.md`: shared module and API contracts
- `tests/`: shared tests (each owner adds tests for their module)
- `storage/`: local cache/database data; contents are ignored by Git

## Start the application (team default)

Docker Compose starts the backend, SearXNG search service, and Member 4 Next.js frontend together. It gives teammates the same Python and Node runtime dependencies. Install Docker Desktop with Compose support, then run:

```sh
docker compose up --build
```

Open `http://127.0.0.1:3000` for the chat UI, `http://127.0.0.1:8000/health` for the health check, and `http://127.0.0.1:8000/docs` for the interactive API docs. The frontend's server-side API route forwards requests to the backend without exposing backend configuration to the browser. Stop the stack with `Ctrl+C`; run `docker compose down` to remove the containers. Docker reduces environment differences, but every teammate still needs Docker Desktop, and local port conflicts or network restrictions can still affect startup.

The backend pipeline connects Member 1's query processing, Member 2's SearXNG discovery and safe crawler, Member 3's retrieval/ranking, and Member 4's evidence-based answer builder. Discovery checks up to three query variants and three page results per query, while honoring site access rules. The answer builder skips question fragments and headings that do not state a claim. The frontend is included in Docker Compose and forwards questions to the backend. A local Python setup is also possible, but Docker Compose is the team default.

## Run the tests

Build the backend image with the crawler dependencies, then run all Python tests without making live web requests:

```sh
docker compose build backend
docker compose run --rm --no-deps backend pytest -q
```

The live crawler demo is separate from pytest; run `python -m backend.test_crawl` only when you intentionally want to fetch a public page.

## Team workflow

Use `main` for stable releases and `develop` for integrated work. Work on a feature branch and open a pull request into `develop`; do not commit secrets or merge unreviewed work directly into `main`.
