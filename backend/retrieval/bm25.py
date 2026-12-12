"""BM25 lexical ranking implementation."""

from collections import Counter
from typing import Iterable

import numpy as np

from .preprocessing import preprocess_text


class BM25Ranker:
    """BM25Okapi-style ranker with configurable k1 and b parameters."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        if k1 <= 0:
            raise ValueError("k1 must be greater than zero")
        if not 0.0 <= b <= 1.0:
            raise ValueError("b must be between zero and one")
        self.k1 = k1
        self.b = b
        self.corpus_: list[list[str]] = []
        self.document_frequencies_: Counter[str] = Counter()
        self.average_document_length_: float = 0.0

    def fit(self, documents: Iterable[str | None]) -> "BM25Ranker":
        self.corpus_ = [preprocess_text(document) for document in documents]
        self.document_frequencies_ = Counter()
        for tokens in self.corpus_:
            self.document_frequencies_.update(set(tokens))
        if self.corpus_:
            self.average_document_length_ = sum(map(len, self.corpus_)) / len(self.corpus_) 
        else:
            self.average_document_length_ = 0.0
        return self

    def inverse_document_frequency(self, term: str) -> float:
        document_count = len(self.corpus_)
        frequency = self.document_frequencies_.get(term, 0)
        if document_count == 0:
            return 0.0
        numerator = document_count - frequency + 0.5
        denominator = frequency + 0.5
        return float(np.log(1.0 + (numerator / denominator)))

    def score(self, query: str | None, document_index: int) -> float:
        if document_index < 0 or document_index >= len(self.corpus_):
            return 0.0
        query_tokens = preprocess_text(query)
        document_tokens = self.corpus_[document_index]
        if not query_tokens or not document_tokens:
            return 0.0

        term_counts = Counter(document_tokens)
        document_length = len(document_tokens)
        average_length = self.average_document_length_ or 1.0
        length_ratio = document_length / average_length
        total = 0.0

        for term in set(query_tokens):
            frequency = term_counts.get(term, 0)
            if frequency == 0:
                continue
            idf = self.inverse_document_frequency(term)
            denominator = frequency + self.k1 * (1.0 - self.b + self.b * length_ratio)
            total += idf * ((frequency * (self.k1 + 1.0)) / denominator)
        return float(total)

    def scores(self, query: str | None) -> np.ndarray:
        if not self.corpus_:
            return np.zeros(0, dtype=float)
        return np.array([self.score(query, index) for index in range(len(self.corpus_))])

    def rank(self, query: str | None) -> list[tuple[int, float]]:
        scored = [(index, float(score)) for index, score in enumerate(self.scores(query))]
        return sorted(scored, key=lambda item: (-item[1], item[0]))
