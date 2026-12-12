# OpenMind AI

OpenMind AI is a modular, evidence-based web research and answer engine. The first version uses custom query processing, web retrieval, lexical ranking, and evidence-based answer templates. It does not use pretrained AI models, external LLM APIs, or model training.

## Project layout

- `backend/`: FastAPI service and shared backend schemas
- `backend/intelligence/`: Member 1 query processing
- `backend/discovery/` and `backend/crawler/`: Member 2 search and safe page extraction
- `backend/retrieval/`: Member 3 ranking and evidence selection
- `backend/answering/`: Member 4 answer construction
- `frontend/`: Member 4 chat UI (to be initialized)
- `docs/api-contracts.md`: shared module and API contracts
- `tests/`: shared tests (each owner adds tests for their module)
- `storage/`: local cache/database data; contents are ignored by Git

## Start the backend (team default)

The backend runs in Docker so teammates use the same Python version and pinned Python dependencies. Install Docker Desktop with Compose support, then run:

```sh
docker compose up --build
```

Open `http://127.0.0.1:8000/health` for the health check and `http://127.0.0.1:8000/docs` for the interactive API docs. Stop it with `Ctrl+C`; run `docker compose down` to remove the container.

The current Compose setup runs the backend only. As the team builds the frontend and search service, add those services to the same Compose file so the whole application can be started consistently. Docker reduces environment differences, but every teammate still needs Docker Desktop, and local port conflicts or network restrictions can still affect startup.

The `/api/ask` endpoint validates and processes a question, then calls the configured discovery interface when available. Until Member 2's discovery client is connected, it returns `discovery_not_connected`; after discovery, retrieval and answer construction are still needed. A local Python setup is also possible, but Docker Compose is the team default.

## Run backend tests

Tests run in the same Docker environment:

```sh
docker compose build backend
docker compose run --rm backend pytest -q
```

The API and query processor are owned by Member 1. Discovery is exposed through the async `DiscoveryClient` interface; the actual search/crawler implementation belongs to Member 2. Retrieval and answer construction remain separate modules until their owners integrate them.

## Team workflow

Use `main` for stable releases and `develop` for integrated work. Work on a feature branch and open a pull request into `develop`; do not commit secrets or merge unreviewed work directly into `main`.
