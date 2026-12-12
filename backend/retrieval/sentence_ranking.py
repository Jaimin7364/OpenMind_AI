"""Sentence-level extraction and relevance ranking."""

import re
from typing import Iterable

from .cosine import cosine_similarity
from .preprocessing import preprocess_text
from .tfidf import TfidfRanker


_SENTENCE_PATTERN = re.compile(r"(?<=[.!?])\s+|\n+")


def split_sentences(text: str | None) -> list[str]:
    """Split text into original, stripped sentence passages."""
    if not text:
        return []

    parts = _SENTENCE_PATTERN.split(str(text).strip())
    return [part.strip() for part in parts if part.strip()]


def rank_sentences(query: str | None, text: str | None, min_words: int = 3) -> list[dict[str, float | str]]:
    """Rank each meaningful sentence against a query using TF-IDF cosine similarity."""
    if not query:
        return []

    sentences = [
        sentence for sentence in split_sentences(text)
        if len(preprocess_text(sentence)) >= min_words
    ]
    if not sentences:
        return []

    ranker = TfidfRanker().fit(sentences)
    query_vector = ranker.transform(query)
    ranked: list[dict[str, float | str]] = []
    for index, sentence in enumerate(sentences):
        similarity = cosine_similarity(query_vector, ranker.transform(sentence))
        ranked.append({"text": sentence, "sentence_score": similarity, "index": float(index)})

    ranked.sort(key=lambda item: (-float(item["sentence_score"]), int(item["index"])))
    return ranked


def flatten_sentence_results(
    query: str | None,
    documents: Iterable[dict],
    min_words: int = 3,
) -> list[dict]:
    """Create ranked passage records with source metadata."""
    passages: list[dict] = []
    for document in documents:
        if not isinstance(document, dict):
            continue
        title = str(document.get("title") or "")
        url = str(document.get("url") or "")
        for sentence in rank_sentences(query, document.get("content"), min_words=min_words):
            passages.append({
                "text": str(sentence["text"]),
                "source_url": url,
                "source_title": title,
                "sentence_score": float(sentence["sentence_score"]),
            })
    return passages
