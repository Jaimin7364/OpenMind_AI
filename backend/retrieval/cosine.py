"""Cosine similarity utilities for TF-IDF vectors."""

import numpy as np


def cosine_similarity(left: np.ndarray, right: np.ndarray) -> float:
    """Return deterministic cosine similarity, or zero for a zero vector."""
    left_vector = np.asarray(left, dtype=float).reshape(-1)
    right_vector = np.asarray(right, dtype=float).reshape(-1)
    if left_vector.shape != right_vector.shape:
        raise ValueError("Vectors must have the same length")

    left_magnitude = float(np.linalg.norm(left_vector))
    right_magnitude = float(np.linalg.norm(right_vector))
    if left_magnitude == 0.0 or right_magnitude == 0.0:
        return 0.0

    score = float(np.dot(left_vector, right_vector) / (left_magnitude * right_magnitude))
    score = max(0.0, min(1.0, score))
    if abs(score - 1.0) < 1e-12:
        return 1.0
    if abs(score) < 1e-12:
        return 0.0
    return score
