import asyncio

from backend.discovery.client import (
    MAX_DISCOVERY_QUERIES,
    MAX_DISCOVERED_DOCUMENTS,
    RESULTS_PER_QUERY,
    SearXNGDiscoveryClient,
)
from backend.schemas.api import ProcessedQuery


def test_adapter_bounds_searches_deduplicates_and_validates_documents(monkeypatch):
    calls = []
    documents_by_query = {
        "query one": [
            {"title": "First", "url": "https://example.com/a?utm_source=one", "content": "One."},
            {"title": "Second", "url": "https://example.com/b", "content": "Two."},
        ],
        "query two": [
            {"title": "Duplicate", "url": "https://example.com/a", "content": "Duplicate."},
            {"title": "Third", "url": "https://example.com/c", "content": "Three."},
        ],
        "query three": [
            {"title": "Fourth", "url": "https://example.com/d", "content": "Four."},
            {"title": "Invalid", "url": "file:///etc/passwd", "content": "No."},
        ],
        "query four": [
            {"title": "Fifth", "url": "https://example.com/e", "content": "Five."},
        ],
    }

    def fake_research_web(query, search_limit):
        calls.append((query, search_limit))
        return {"documents": documents_by_query[query]}

    monkeypatch.setattr("backend.discovery.client.research_web", fake_research_web)
    query = ProcessedQuery(
        original_query="Question",
        search_queries=["query one", "query two", "query three", "query four"],
        keywords=["question"],
        intent="factual_lookup",
    )

    documents = asyncio.run(SearXNGDiscoveryClient().search(query))

    assert len(calls) == MAX_DISCOVERY_QUERIES
    assert all(limit == RESULTS_PER_QUERY for _, limit in calls)
    assert len(documents) <= MAX_DISCOVERED_DOCUMENTS
    assert [document.url for document in documents] == [
        "https://example.com/a",
        "https://example.com/b",
        "https://example.com/d",
        "https://example.com/e",
    ]
