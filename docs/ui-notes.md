# Member 4: Answering and chat UI

## Answer-builder contract

`backend.answering.build_answer` accepts the user's question and Member 3's
`Sequence[RankedEvidence]`. It returns the shared `AskResponse` Pydantic model.
The optional `intent` comes from Member 1's `ProcessedQuery`.

Member 2's document metadata can be supplied as `source_metadata`, keyed by the
exact `source_url` used by a ranked evidence item. Each value is the shared
`Source` model (`title`, `url`, and optional `published_date`). Only sources
referenced by selected evidence appear in the response. When metadata is
unavailable, the URL hostname is used as a display label; no publication date,
claim, or citation URL is inferred.

The answer builder selects relevant passages deterministically, removes
near-duplicates, and quotes bounded sentence-sized excerpts with numbered
citations. Long excerpts are visibly marked as shortened. Its numeric
disagreement check is deliberately conservative and reports *potential*
conflicts; it cannot establish which source is correct.
It uses no pretrained model or external AI API.

## API integration

Member 1 owns `backend/main.py` and the shared schemas. The `/api/ask` handler
now passes processed queries to the discovery client, runs Member 3's
`retrieve_and_rank`, and passes ranked evidence and source metadata to Member
4's `build_answer`. It returns the shared `AskResponse` model. Keep this
contract in `backend/schemas/api.py`; do not create a second response schema.

Member 2's `research_web` pipeline is connected through
`SearXNGDiscoveryClient`. Root Docker Compose starts SearXNG alongside the
backend and frontend. If search returns no accessible pages, the API returns
`no_search_results`; it never fabricates an answer or citation.

## Frontend/API boundary

The Next.js browser UI posts only the question to its same-origin `/api/ask`
route. The route validates the JSON body and question length, limits the body
size, applies an upstream timeout, and forwards to the configured backend URL.
`OPENMIND_API_URL` is server-only: use `http://127.0.0.1:8000` for local
development or `http://backend:8000` in Docker Compose. Do not put backend
credentials or private addresses in a `NEXT_PUBLIC_*` variable.

The browser validates the response shape and allows source links only for
absolute HTTP(S) URLs without credentials. Retrieved text is rendered as plain
React text, never as HTML. Clicked source links open in a new tab with
`noopener noreferrer`.

## Running the UI

From the repository root, start both services with:

```sh
docker compose up --build
```

Open `http://127.0.0.1:3000`. To run only the frontend locally, install its
locked dependencies in `frontend/`, set `OPENMIND_API_URL` to the reachable
FastAPI base URL, then run `npm run dev`. The frontend keeps the current
conversation in page state only; it does not persist questions in browser
storage.
