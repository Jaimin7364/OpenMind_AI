"""Adapter from Member 2's synchronous search/crawl pipeline to the API."""

from starlette.concurrency import run_in_threadpool

from backend.discovery.normalizer import normalize_url
from backend.discovery.pipeline import research_web
from backend.schemas.api import Document, ProcessedQuery

MAX_DISCOVERY_QUERIES = 3
RESULTS_PER_QUERY = 3
MAX_DISCOVERED_DOCUMENTS = MAX_DISCOVERY_QUERIES * RESULTS_PER_QUERY


class SearXNGDiscoveryClient:
    """Run a bounded set of expanded searches and return unique page records."""

    async def search(self, query: ProcessedQuery) -> list[Document]:
        return await run_in_threadpool(self._search, query)

    @staticmethod
    def _search(query: ProcessedQuery) -> list[Document]:
        search_queries = query.search_queries
        if len(search_queries) > MAX_DISCOVERY_QUERIES:
            # Search both the user's wording and the most specific expansions.
            queries = [search_queries[0], *search_queries[-(MAX_DISCOVERY_QUERIES - 1):]]
        else:
            queries = search_queries
        if not queries:
            queries = [query.original_query]

        documents: list[Document] = []
        seen_urls: set[str] = set()

        for search_query in queries:
            result = research_web(search_query, search_limit=RESULTS_PER_QUERY)
            for raw_document in result.get("documents", []):
                try:
                    document = Document.model_validate(raw_document)
                except Exception:
                    continue

                url = normalize_url(document.url)
                if not url or url in seen_urls or not document.content.strip():
                    continue

                seen_urls.add(url)
                documents.append(document.model_copy(update={"url": url}))
                if len(documents) >= MAX_DISCOVERED_DOCUMENTS:
                    return documents

        return documents
