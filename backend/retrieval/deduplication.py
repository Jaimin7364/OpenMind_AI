"""Document and passage deduplication utilities."""

from typing import Iterable

from .preprocessing import preprocess_text


def token_jaccard(left: str | None, right: str | None) -> float:
    left_tokens = set(preprocess_text(left))
    right_tokens = set(preprocess_text(right))
    if not left_tokens and not right_tokens:
        return 1.0
    if not left_tokens or not right_tokens:
        return 0.0
    union = left_tokens | right_tokens
    return len(left_tokens & right_tokens) / len(union)


def normalize_url(url: str | None) -> str:
    if not url:
        return ""
    return str(url).strip().lower().rstrip("/")


def deduplicate_documents(documents: Iterable[dict], exact_content: bool = True) -> list[dict]:
    """Remove duplicate URLs and exact duplicate content, keeping first representatives."""
    unique: list[dict] = []
    seen_urls: set[str] = set()
    seen_content: set[str] = set()

    for document in documents:
        if not isinstance(document, dict):
            continue
        url = normalize_url(document.get("url"))
        content = str(document.get("content") or "").strip()
        normalized_content = " ".join(preprocess_text(content))

        if url and url in seen_urls:
            continue
        if exact_content and normalized_content and normalized_content in seen_content:
            continue

        if url:
            seen_urls.add(url)
        if normalized_content:
            seen_content.add(normalized_content)
        unique.append(document)
    return unique


def deduplicate_passages(passages: Iterable[dict], threshold: float = 0.85) -> list[dict]:
    """Remove exact and near-identical passages while keeping the highest-scored copy."""
    if not 0.0 <= threshold <= 1.0:
        raise ValueError("threshold must be between zero and one")

    representatives: list[dict] = []

    for passage in passages:
        text = str(passage.get("text") or "").strip()
        if not text:
            continue
        normalized = " ".join(preprocess_text(text))
        if not normalized:
            continue

        similar_index = None
        for index, representative in enumerate(representatives):
            existing_normalized = " ".join(preprocess_text(representative.get("text", "")))
            if normalized == existing_normalized:
                similar_index = index
                break
            if token_jaccard(text, representative.get("text", "")) >= threshold:
                similar_index = index
                break

        if similar_index is None:
            representatives.append(dict(passage))
            continue

        existing = representatives[similar_index]
        passage_score = float(passage.get("relevance_score", passage.get("sentence_score", 0.0)))
        existing_score = float(existing.get("relevance_score", existing.get("sentence_score", 0.0)))
        if passage_score > existing_score:
            representatives[similar_index] = dict(passage)

    return representatives
