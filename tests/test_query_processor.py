import pytest

from backend.intelligence.query_processor import (
    MAX_SEARCH_QUERIES,
    detect_intent,
    extract_keywords,
    normalize_text,
    process_query,
    tokenize,
)


def test_normalize_text_handles_case_unicode_and_whitespace():
    assert normalize_text("  STRAẞE\tCafe\u0301  ") == "strasse café"


def test_tokenize_handles_punctuation_numbers_and_apostrophes():
    assert tokenize("What’s OpenMind AI 2.0?") == ["what's", "openmind", "ai", "2", "0"]


def test_tokenize_empty_and_punctuation_only_inputs():
    assert tokenize("") == []
    assert tokenize("?! ...") == []


def test_extract_keywords_removes_stop_words_and_preserves_order():
    assert extract_keywords(["what", "are", "docker", "docker", "benefits"]) == [
        "docker", "benefits"
    ]


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("What is Docker?", "definition"),
        ("How does Docker work?", "explanation"),
        ("What are the advantages of Docker?", "explanation"),
        ("Python vs Java", "comparison"),
        ("Which laptop should I buy?", "recommendation"),
        ("What is the latest Python version?", "recent_information"),
        ("When was Docker released?", "factual_lookup"),
    ],
)
def test_detect_intent(question, expected):
    assert detect_intent(question) == expected


def test_process_query_retains_original_keywords_and_expands_terms():
    result = process_query("What are the advantages of Docker?")

    assert result.original_query == "What are the advantages of Docker?"
    assert result.keywords == ["advantages", "docker"]
    assert result.intent == "explanation"
    assert result.search_queries[0] == result.original_query
    assert "advantages docker explanation" in result.search_queries
    assert "benefits docker" in result.search_queries


def test_search_queries_are_unique_and_bounded():
    result = process_query("What are the advantages and benefits of Docker?")

    assert len(result.search_queries) <= MAX_SEARCH_QUERIES
    assert len({query.casefold() for query in result.search_queries}) == len(
        result.search_queries
    )


def test_unknown_synonyms_keep_original_query_and_make_intent_variant():
    result = process_query("Tell me about photosynthesis")

    assert result.search_queries[0] == "Tell me about photosynthesis"
    assert "tell photosynthesis" in result.search_queries
    assert result.intent == "factual_lookup"


def test_common_initialism_expands_for_discovery():
    for question in (
        "Who is PM of India?",
        "Who is current PM of India?",
        "Who is prime minister of India?",
    ):
        result = process_query(question)
        assert "current prime minister india" in result.search_queries


def test_president_queries_search_for_current_officeholder():
    for question in (
        "Who is president of India?",
        "Who is current president of India?",
    ):
        result = process_query(question)
        assert result.search_queries[-1] == "current president india"


def test_historical_officeholder_questions_do_not_get_current_query():
    result = process_query("Who was prime minister of India in 2014?")

    assert "current prime minister india" not in result.search_queries
