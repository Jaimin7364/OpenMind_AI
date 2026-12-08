"""Shared API and module contracts for the first pipeline version."""

from typing import Literal

from pydantic import BaseModel, Field

Intent = Literal[
    "definition", "explanation", "comparison", "recommendation",
    "recent_information", "factual_lookup", "unknown",
]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class ProcessedQuery(BaseModel):
    original_query: str
    search_queries: list[str]
    keywords: list[str]
    intent: Intent


class Source(BaseModel):
    title: str
    url: str
    published_date: str | None = None


class RankedEvidence(BaseModel):
    text: str
    source_url: str
    relevance_score: float


class AskResponse(BaseModel):
    answer: str
    status: Literal["answered", "insufficient_evidence", "error"]
    sources: list[Source] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    conflicts_detected: bool = False
