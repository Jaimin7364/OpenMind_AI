"""Small, transparent query processor for the initial API skeleton."""

import re

from backend.schemas.api import Intent, ProcessedQuery

STOP_WORDS = {
    "a", "an", "and", "are", "the", "is", "of", "on", "or", "to",
    "was", "what", "when", "where", "which", "who", "why", "how",
}

INTENT_RULES: tuple[tuple[Intent, tuple[str, ...]], ...] = (
    ("comparison", ("compare", "comparison", " versus ", " vs ", "difference between")),
    ("recommendation", ("recommend", "best", "should i", "which one")),
    ("recent_information", ("latest", "recent", "today", "current", "this year")),
    ("definition", ("what is", "what are", "define", "meaning of")),
    ("explanation", ("how does", "how do", "explain", "why does", "why do")),
)


def tokenize(text: str) -> list[str]:
    """Lowercase and split text into alphanumeric tokens."""
    return re.findall(r"[a-z0-9]+", text.lower())


def detect_intent(question: str) -> Intent:
    normalized = f" {question.lower()} "
    for intent, patterns in INTENT_RULES:
        if any(pattern in normalized for pattern in patterns):
            return intent
    return "factual_lookup"


def process_query(question: str) -> ProcessedQuery:
    tokens = tokenize(question)
    keywords = list(dict.fromkeys(token for token in tokens if token not in STOP_WORDS))
    query = " ".join(keywords) or question.strip()
    return ProcessedQuery(
        original_query=question.strip(),
        search_queries=[query],
        keywords=keywords,
        intent=detect_intent(question),
    )
