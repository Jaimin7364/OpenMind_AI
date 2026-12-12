"""TF-IDF implementation using NumPy."""

from collections import Counter
from typing import Iterable

import numpy as np

from .preprocessing import preprocess_text


def calculate_term_frequency(tokens: Iterable[str]) -> dict[str, float]:
    """Calculate normalized term frequency for a token sequence."""
    token_list = list(tokens)
    if not token_list:
        return {}
    counts = Counter(token_list)
    total = len(token_list)
    return {term: count / total for term, count in counts.items()}


class TfidfRanker:
    """A small, deterministic TF-IDF vectorizer."""

    def __init__(self) -> None:
        self.vocabulary_: dict[str, int] = {}
        self.idf_: dict[str, float] = {}

    def fit(self, documents: Iterable[str | None]) -> "TfidfRanker":
        tokenized = [preprocess_text(document) for document in documents]
        document_frequency: Counter[str] = Counter()
        for tokens in tokenized:
            document_frequency.update(set(tokens))

        terms = sorted(document_frequency)
        self.vocabulary_ = {term: index for index, term in enumerate(terms)}
        document_count = len(tokenized)
        self.idf_ = {
            term: float(np.log((1.0 + document_count) / (1.0 + document_frequency[term])) + 1.0)
            for term in terms
        }
        return self

    def transform(self, text: str | None) -> np.ndarray:
        if not self.vocabulary_:
            return np.zeros(0, dtype=float)

        vector = np.zeros(len(self.vocabulary_), dtype=float)
        frequencies = calculate_term_frequency(preprocess_text(text))
        for term, frequency in frequencies.items():
            index = self.vocabulary_.get(term)
            if index is not None:
                vector[index] = frequency * self.idf_[term]
        return vector

    def fit_transform(self, documents: Iterable[str | None]) -> np.ndarray:
        document_list = list(documents)
        self.fit(document_list)
        if not document_list:
            return np.zeros((0, len(self.vocabulary_)), dtype=float)
        return np.vstack([self.transform(document) for document in document_list])

    def query_scores(self, query: str | None, documents: Iterable[str | None]) -> np.ndarray:
        document_list = list(documents)
        if not document_list:
            return np.zeros(0, dtype=float)
        self.fit(document_list)
        query_vector = self.transform(query)
        document_vectors = np.vstack([self.transform(document) for document in document_list])
        scores = np.array([self._dot(query_vector, vector) for vector in document_vectors])
        return scores

    @staticmethod
    def _dot(left: np.ndarray, right: np.ndarray) -> float:
        denominator = float(np.linalg.norm(left) * np.linalg.norm(right))
        if denominator == 0.0:
            return 0.0
        return float(np.dot(left, right) / denominator)
