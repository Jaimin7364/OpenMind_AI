# API and module contracts (v0.1)

These shared contracts are the integration boundary for the four modules. Changes should be reviewed by Member 1 and each affected module owner.

## Public API

### `GET /health`

Returns `{"status":"healthy"}` when the backend process is available.

### `POST /api/ask`

Request:

```json
{"question":"What is cloud computing?"}
```

Response:

```json
{
  "answer":"...",
  "status":"answered",
  "sources":[{"title":"...","url":"https://example.org/page","published_date":null}],
  "limitations":[],
  "conflicts_detected":false
}
```

Statuses are `answered`, `insufficient_evidence`, or `error`. Sources must come from retrieved metadata; the answer module must not invent citations.

## Internal module data

- Query processor to discovery: `ProcessedQuery` with `original_query`, `search_queries`, `keywords`, and `intent`.
- Discovery/crawler to retrieval: documents with `title`, `url`, `content`, and optional `published_date`.
- Retrieval to answering: `RankedEvidence` items with `text`, `source_url`, and `relevance_score`.
- Answering to API: `AskResponse` as shown above.

The Pydantic models for the API and query/evidence objects live in `backend/schemas/api.py`. The document record can be formalized with Member 2 when their module is implemented.
