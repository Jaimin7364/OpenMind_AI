"""Shared API and module contracts for the first pipeline version."""

from typing import Literal

from pydantic import BaseModel, Field, field_validator

Intent = Literal[
    "definition", "explanation", "comparison", "recommendation",
    "recent_information", "factual_lookup", "unknown",
]


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)

    @field_validator("question")
    @classmethod
    def question_must_contain_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("question must contain non-whitespace text")
        return cleaned


class ProcessedQuery(BaseModel):
    original_query: str
    search_queries: list[str]
    keywords: list[str]
    intent: Intent


class Document(BaseModel):
    """Accessible page content returned by Member 2's discovery/crawler stage."""

    title: str
    url: str
    content: str
    published_date: str | None = None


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
