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

Docker Compose starts the backend and the Member 4 Next.js frontend together. It gives teammates the same Python and Node runtime dependencies. Install Docker Desktop with Compose support, then run:

```sh
docker compose up --build
```

Open `http://127.0.0.1:3000` for the chat UI, `http://127.0.0.1:8000/health` for the health check, and `http://127.0.0.1:8000/docs` for the interactive API docs. The frontend's server-side API route forwards requests to the backend without exposing backend configuration to the browser. Stop the stack with `Ctrl+C`; run `docker compose down` to remove the containers. Docker reduces environment differences, but every teammate still needs Docker Desktop, and local port conflicts or network restrictions can still affect startup.

The `/api/ask` endpoint currently validates the request, runs Member 1's initial query processor, and returns `pipeline_not_connected` until the other modules are integrated. The Member 4 answer builder and frontend integration boundary are documented in `docs/ui-notes.md`. A local Python setup is also possible, but Docker Compose is the team default.

## Team workflow

Use `main` for stable releases and `develop` for integrated work. Work on a feature branch and open a pull request into `develop`; do not commit secrets or merge unreviewed work directly into `main`.
