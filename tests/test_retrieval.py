import numpy as np

from backend.retrieval import (
    BM25Ranker,
    TfidfRanker,
    cosine_similarity,
    deduplicate_documents,
    deduplicate_passages,
    preprocess_text,
    rank_sentences,
    retrieve_and_rank,
)


def test_preprocessing_handles_text_and_stop_words():
    assert preprocess_text("Cloud-API, Computing!!!") == ["cloud-api", "computing"]
    assert preprocess_text(None) == []
    assert preprocess_text("") == []


def test_tfidf_vectors_and_query_scores():
    documents = ["cloud computing services", "cooking recipes", ""]
    ranker = TfidfRanker().fit(documents)
    vectors = ranker.fit_transform(documents)
    assert vectors.shape == (3, len(ranker.vocabulary_))
    scores = ranker.query_scores("cloud computing", documents)
    assert scores[0] > scores[1]
    assert np.isfinite(scores).all()


def test_bm25_ranking_and_empty_query():
    documents = ["cloud computing guide", "cooking recipe", "cloud security"]
    ranker = BM25Ranker(k1=1.5, b=0.75).fit(documents)
    ranking = ranker.rank("cloud")
    assert ranking[0][0] in (0, 2)
    assert all(score >= 0.0 for _, score in ranker.rank("cloud"))
    assert np.all(ranker.scores(None) == 0.0)


def test_cosine_similarity_zero_safe_and_deterministic():
    assert cosine_similarity(np.array([0.0, 0.0]), np.array([1.0, 0.0])) == 0.0
    assert cosine_similarity(np.array([1.0, 1.0]), np.array([1.0, 1.0])) == 1.0


def test_sentence_ranking_preserves_order_and_text():
    text = "The sky is blue. Cloud computing delivers services over the internet. Clouds gather rain."
    ranked = rank_sentences("cloud computing internet", text)
    assert ranked
    assert ranked[0]["text"] == "Cloud computing delivers services over the internet."


def test_duplicate_documents_are_removed():
    documents = [
        {"title": "A", "url": "https://example.com/a", "content": "Cloud computing guide"},
        {"title": "A duplicate", "url": "https://example.com/a", "content": "Different content"},
        {"title": "B", "url": "https://example.com/b", "content": "Cloud computing guide"},
    ]
    unique = deduplicate_documents(documents)
    assert len(unique) == 1


def test_duplicate_passages_keep_highest_score():
    passages = [
        {"text": "Cloud computing provides internet services.", "source_url": "a", "sentence_score": 0.2},
        {"text": "Cloud computing provides internet services.", "source_url": "b", "sentence_score": 0.8},
    ]
    unique = deduplicate_passages(passages, threshold=0.85)
    assert len(unique) == 1
    assert unique[0]["source_url"] == "b"


def test_pipeline_ranks_relevant_passage_first_and_is_deterministic():
    query = {
        "original_query": "What is cloud computing?",
        "search_queries": ["cloud computing definition"],
        "keywords": ["cloud", "computing", "definition"],
        "intent": "definition",
    }
    documents = {
        "documents": [
            {"title": "Cloud Guide", "url": "https://example.com/cloud", "content": "Cloud computing is the delivery of computing services over the internet.", "published_date": None},
            {"title": "Weather", "url": "https://example.com/weather", "content": "Clouds gather water vapor and produce rain.", "published_date": None},
        ]
    }

    first = retrieve_and_rank(query, documents["documents"], top_k=5)
    second = retrieve_and_rank(query, documents["documents"], top_k=5)

    evidence = first["ranked_evidence"]
    assert evidence
    assert evidence == second["ranked_evidence"]
    assert evidence[0]["source_url"] == "https://example.com/cloud"
    assert set(evidence[0]).issuperset({"text", "source_url", "relevance_score"})


def test_pipeline_uses_last_synonym_expansion_for_ranking():
    query = {
        "original_query": "Who is PM of India?",
        "search_queries": [
            "Who is PM of India?",
            "pm india",
            "current prime minister india",
        ],
        "keywords": ["pm", "india"],
        "intent": "factual_lookup",
    }
    documents = [
        {
            "title": "PM Cares",
            "url": "https://example.com/fund",
            "content": "The PM Cares Fund supports relief work.",
        },
        {
            "title": "Prime Minister",
            "url": "https://example.com/pm",
            "content": "Narendra Modi is the current Prime Minister of India.",
        },
    ]

    evidence = retrieve_and_rank(query, documents, top_k=5)["ranked_evidence"]

    assert evidence
    assert evidence[0]["source_url"] == "https://example.com/pm"


def test_pipeline_handles_empty_query_documents_and_top_k_zero():
    assert retrieve_and_rank({"original_query": "", "search_queries": []}, []) == {"ranked_evidence": []}
    assert retrieve_and_rank("cloud computing", [], top_k=10) == {"ranked_evidence": []}
    documents = [{"title": "A", "url": "a", "content": "cloud computing guide"}]
    assert retrieve_and_rank("cloud", documents, top_k=0) == {"ranked_evidence": []}
