"""Combined retrieval and ranking pipeline."""

from collections.abc import Mapping
from typing import Any, Iterable

import numpy as np

from .bm25 import BM25Ranker
from .cosine import cosine_similarity
from .deduplication import deduplicate_documents, deduplicate_passages
from .sentence_ranking import flatten_sentence_results
from .tfidf import TfidfRanker


DEFAULT_WEIGHTS = {
    "tfidf": 0.25,
    "bm25": 0.20,
    "cosine": 0.25,
    "sentence": 0.30,
}


def _as_dict(value: Any) -> dict:
    if isinstance(value, Mapping):
        return dict(value)
    if hasattr(value, "model_dump"):
        return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    return {}


def _query_text(query: Any) -> str:
    query_data = _as_dict(query)
    if not query_data:
        return "" if query is None else str(query).strip()

    search_query = query_data.get("search_query")
    if isinstance(search_query, str) and search_query.strip():
        return search_query.strip()

    search_queries = query_data.get("search_queries")
    if isinstance(search_queries, list):
        # Query processing stores the most specific synonym-expanded search
        # phrase last; prefer it over the original wording for ranking.
        for item in reversed(search_queries):
            if isinstance(item, str) and item.strip():
                return item.strip()

    original = query_data.get("original_query")
    if isinstance(original, str) and original.strip():
        return original.strip()

    keywords = query_data.get("keywords")
    if isinstance(keywords, list):
        return " ".join(str(keyword) for keyword in keywords if str(keyword).strip())
    return ""


def _min_max(values: np.ndarray) -> np.ndarray:
    if values.size == 0:
        return np.zeros(0, dtype=float)
    minimum = float(np.min(values))
    maximum = float(np.max(values))
    if maximum == minimum:
        return np.ones(values.size, dtype=float) if maximum != 0.0 else np.zeros(values.size, dtype=float)
    return (values - minimum) / (maximum - minimum)


def retrieve_and_rank(
    query: Any,
    documents: Iterable[Any] | None,
    top_k: int = 10,
    weights: Mapping[str, float] | None = None,
    passage_dedup_threshold: float = 0.85,
    min_sentence_words: int = 3,
) -> dict[str, list[dict]]:
    """Run the complete deterministic retrieval pipeline."""
    if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 0:
        raise ValueError("top_k must be a non-negative integer")
    if not 0.0 <= passage_dedup_threshold <= 1.0:
        raise ValueError("passage_dedup_threshold must be between zero and one")

    query_text = _query_text(query)
    if not query_text:
        return {"ranked_evidence": []}

    document_values = [_as_dict(document) for document in (documents or [])]
    document_values = [document for document in document_values if document]
    document_values = deduplicate_documents(document_values)
    if not document_values:
        return {"ranked_evidence": []}

    contents = [str(document.get("content") or "") for document in document_values]

    tfidf = TfidfRanker().fit(contents)
    tfidf_scores = tfidf.query_scores(query_text, contents)

    bm25 = BM25Ranker(k1=1.5, b=0.75).fit(contents)
    bm25_scores = bm25.scores(query_text)

    query_vector = tfidf.transform(query_text)
    cosine_scores = np.array([
        cosine_similarity(query_vector, tfidf.transform(content))
        for content in contents
    ], dtype=float)

    normalized_tfidf = _min_max(tfidf_scores)
    normalized_bm25 = _min_max(bm25_scores)
    normalized_cosine = _min_max(cosine_scores)

    url_to_document_index: dict[str, int] = {}
    for index, document in enumerate(document_values):
        url = str(document.get("url") or "")
        url_to_document_index.setdefault(url, index)

    passages = flatten_sentence_results(
        query_text,
        document_values,
        min_words=min_sentence_words,
    )

    relevant_passages = [
        passage for passage in passages
        if float(passage.get("sentence_score", 0.0)) > 0.0
    ]

    ranking_weights = dict(DEFAULT_WEIGHTS)
    if weights:
        for name in ranking_weights:
            if name in weights:
                ranking_weights[name] = float(weights[name])
    if any(value < 0.0 for value in ranking_weights.values()):
        raise ValueError("ranking weights cannot be negative")
    weight_sum = sum(ranking_weights.values())
    if weight_sum == 0.0:
        raise ValueError("ranking weights must not sum to zero")
    ranking_weights = {name: value / weight_sum for name, value in ranking_weights.items()}

    sentence_scores = np.array([
        float(passage["sentence_score"])
        for passage in relevant_passages
    ], dtype=float)
    normalized_sentences = _min_max(sentence_scores)

    evidence: list[dict] = []
    for position, passage in enumerate(relevant_passages):
        url = str(passage.get("source_url") or "")
        document_index = url_to_document_index.get(url)
        if document_index is None:
            document_tfidf = 0.0
            document_bm25 = 0.0
            document_cosine = 0.0
        else:
            document_tfidf = float(normalized_tfidf[document_index])
            document_bm25 = float(normalized_bm25[document_index])
            document_cosine = float(normalized_cosine[document_index])

        sentence_score = float(normalized_sentences[position])
        relevance = (
            ranking_weights["tfidf"] * document_tfidf
            + ranking_weights["bm25"] * document_bm25
            + ranking_weights["cosine"] * document_cosine
            + ranking_weights["sentence"] * sentence_score
        )

        evidence.append({
            "text": str(passage["text"]),
            "source_url": url,
            "source_title": str(passage.get("source_title") or ""),
            "relevance_score": round(float(relevance), 8),
            "tfidf_score": round(document_tfidf, 8),
            "bm25_score": round(document_bm25, 8),
            "cosine_similarity": round(document_cosine, 8),
            "document_score": round(float((document_tfidf + document_bm25 + document_cosine) / 3.0), 8),
            "sentence_score": round(float(passage["sentence_score"]), 8),
        })

    evidence = deduplicate_passages(evidence, threshold=passage_dedup_threshold)

    evidence.sort(key=lambda item: (
        -float(item["relevance_score"]),
        str(item["source_url"]),
        str(item["text"]),
    ))

    if top_k == 0:
        evidence = []
    elif len(evidence) > top_k:
        evidence = evidence[:top_k]

    return {"ranked_evidence": evidence}
