"""Reusable text preprocessing for retrieval algorithms."""

import re
from typing import Iterable


COMMON_STOP_WORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "been", "but", "by",
    "for", "from", "had", "has", "have", "he", "her", "hers", "him",
    "his", "i", "in", "into", "is", "it", "its", "me", "my", "not",
    "of", "on", "or", "our", "ours", "she", "so", "than", "that", "the",
    "their", "theirs", "them", "there", "this", "to", "was", "we", "were",
    "what", "when", "where", "which", "who", "why", "will", "with", "you",
    "your", "yours",
})

_TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


def preprocess_text(text: str | None, stop_words: Iterable[str] | None = None) -> list[str]:
    """Lowercase, tokenize, and remove common English stop words."""
    if not text:
        return []

    stops = COMMON_STOP_WORDS if stop_words is None else frozenset(stop_words)
    return [
        token for token in _TOKEN_PATTERN.findall(str(text).lower())
        if token not in stops
    ]


def clean_text(text: str | None) -> str:
    """Return normalized readable text while preserving the original words."""
    if not text:
        return ""
    lowered = str(text).lower()
    cleaned = re.sub(r"[^a-z0-9]+", " ", lowered)
    return re.sub(r"\s+", " ", cleaned).strip()
