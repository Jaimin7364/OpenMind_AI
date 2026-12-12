"""Shared interface between Member 1's API and Member 2's discovery module."""

from typing import Protocol

from backend.schemas.api import Document, ProcessedQuery


class DiscoveryClient(Protocol):
    """Return a bounded set of fetched, readable pages for a processed query."""

    async def search(self, query: ProcessedQuery) -> list[Document]:
        """Search and fetch permitted public pages for the supplied query."""
