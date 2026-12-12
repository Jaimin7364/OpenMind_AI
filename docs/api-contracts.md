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

- Query processor to discovery: `ProcessedQuery` with `original_query`, `search_queries`, `keywords`, and `intent`. Search queries are deterministic variants based on the user's wording, intent templates, and the small synonym dictionary in `backend/intelligence/query_processor.py`.
- Discovery interface: implement `DiscoveryClient.search(query: ProcessedQuery) -> list[Document]` as an async method. Return a bounded list of fetched, readable pages using the `Document` schema (`title`, `url`, `content`, optional `published_date`). Configure the concrete client on `app.state.discovery_client` during application setup.
- Discovery/crawler to retrieval: documents are `Document` objects with `title`, `url`, `content`, and optional `published_date`.
- Retrieval to answering: `RankedEvidence` items with `text`, `source_url`, and `relevance_score`.
- Answering to API: `AskResponse` as shown above.

The Pydantic models for the API, query, document, and evidence objects live in `backend/schemas/api.py`. Do not return empty or inaccessible page content as usable evidence.

The production adapter in `backend/discovery/client.py` invokes Member 2's synchronous `research_web` pipeline in a worker thread. It runs at most three expanded searches, requests three results per search, validates and deduplicates documents, and returns at most nine documents to retrieval. Root Docker Compose starts SearXNG and configures the backend to reach it at `http://searxng:8080/search`.

The answer builder uses the processed search variant for evidence matching and requires at least two matching terms when possible. This reduces unrelated passages that match only an abbreviation or a single broad keyword.

## Integrated request flow

`POST /api/ask` processes the question, passes the `ProcessedQuery` to the configured `DiscoveryClient`, ranks returned `Document` records with `retrieve_and_rank`, and passes validated `RankedEvidence` plus source metadata to `build_answer`. If no discovery client is configured, the API returns `discovery_not_connected`; no answer or citation is fabricated. Member 2's implementation only needs to provide the documented `DiscoveryClient` interface to complete the end-to-end pipeline.
