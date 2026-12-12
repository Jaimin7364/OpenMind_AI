"""Rule-based query understanding and search-query preparation.

This module deliberately uses transparent Python rules and a small hand-written
synonym list; it does not call or depend on a pretrained model.
"""

import re
import unicodedata

from backend.schemas.api import Intent, ProcessedQuery

STOP_WORDS = frozenset(
    "a about above after again against all am an and any are as at be because "
    "been before being below between both but by can could did do does doing "
    "down during each few for from further had has have having he her here hers "
    "herself him himself his how i if in into is it its itself just me more most "
    "my myself no nor not of off on once only or other our ours ourselves out "
    "over own same she should so some such than that the their theirs them "
    "themselves then there these they this those through to too under until up "
    "very was we were what when where which while who whom why with would you "
    "your yours yourself yourselves".split()
)

# Each pattern is bounded to avoid accidental matches inside unrelated words.
INTENT_RULES: tuple[tuple[Intent, tuple[str, ...]], ...] = (
    (
        "comparison",
        ("compare", "comparison", "versus", "vs", "difference between", "differences between"),
    ),
    (
        "recommendation",
        (
            "recommend", "recommendation", "best", "should i", "which one",
            "which laptop", "what should i buy",
        ),
    ),
    (
        "recent_information",
        ("latest", "recent", "today", "current", "this year", "as of now"),
    ),
    ("definition", ("what is", "what are", "define", "meaning of")),
    ("explanation", ("how does", "how do", "explain", "why does", "why do")),
)

# Directional replacements are intentionally modest. They create alternative
# search phrasings without treating every related word as interchangeable.
SYNONYMS: dict[str, tuple[str, ...]] = {
    "pm": ("prime minister",),
    "advantage": ("benefit", "pro"),
    "advantages": ("benefits", "pros"),
    "benefit": ("advantage",),
    "benefits": ("advantages",),
    "disadvantage": ("drawback", "con"),
    "disadvantages": ("drawbacks", "cons"),
    "drawback": ("disadvantage",),
    "drawbacks": ("disadvantages",),
    "cost": ("price", "pricing"),
    "prices": ("costs",),
    "job": ("career", "occupation"),
    "jobs": ("careers", "occupations"),
}

MAX_SEARCH_QUERIES = 4
_HISTORICAL_OFFICE_QUERY = re.compile(
    r"\b(?:was|were|former|previous|historical|past|in\s+(?:19|20)\d{2})\b",
    re.IGNORECASE,
)


def normalize_text(text: str) -> str:
    """Normalize Unicode, casing, and whitespace without dropping meaning."""
    normalized = unicodedata.normalize("NFKC", text).replace("’", "'")
    return " ".join(normalized.casefold().split())


def tokenize(text: str) -> list[str]:
    """Return unique-independent Unicode word and number tokens in order."""
    normalized = normalize_text(text)
    return re.findall(r"[^\W_]+(?:'[^\W_]+)*", normalized, flags=re.UNICODE)


def detect_intent(question: str) -> Intent:
    """Classify common question forms with ordered, deterministic rules."""
    normalized = f" {normalize_text(question)} "

    # Questions asking for pros, uses, risks, or similar lists need an
    # explanatory answer, even when they begin with "what are".
    list_topics = (
        "advantages", "benefits", "disadvantages", "drawbacks", "pros", "cons",
        "uses", "features", "risks", "effects", "examples", "steps",
    )
    for topic in list_topics:
        if re.search(rf"\bwhat are (?:the )?{topic}\b", normalized):
            return "explanation"

    for intent, patterns in INTENT_RULES:
        for pattern in patterns:
            if f" {pattern} " in normalized:
                return intent
    return "factual_lookup"


def extract_keywords(tokens: list[str]) -> list[str]:
    """Remove common function words and duplicate terms, preserving order."""
    return list(dict.fromkeys(token for token in tokens if token not in STOP_WORDS))


def _intent_query(base_query: str, intent: Intent) -> str | None:
    templates: dict[Intent, str] = {
        "definition": f"{base_query} definition",
        "explanation": f"{base_query} explanation",
        "comparison": f"{base_query} comparison",
        "recommendation": f"best {base_query}",
        "recent_information": f"latest {base_query}",
    }
    return templates.get(intent)


def _current_office_query(question: str, keywords: list[str]) -> str | None:
    """Expand present-tense officeholder questions into current-role searches."""
    if _HISTORICAL_OFFICE_QUERY.search(question):
        return None

    terms = [keyword for keyword in keywords if keyword != "current"]
    if "pm" in terms:
        terms = [term for term in terms if term != "pm"]
        terms = ["prime", "minister", *terms]
    elif "president" not in terms and not {"prime", "minister"}.issubset(terms):
        return None

    return "current " + " ".join(terms) if terms else None


def _build_search_queries(
    original_query: str, keywords: list[str], intent: Intent
) -> list[str]:
    queries: list[str] = []

    def add(query: str | None) -> None:
        if query:
            cleaned = " ".join(query.split())
            if cleaned and cleaned.casefold() not in {item.casefold() for item in queries}:
                queries.append(cleaned)

    base_query = " ".join(keywords)
    add(original_query)
    if base_query and base_query.casefold() != original_query.casefold():
        add(base_query)

    if base_query:
        add(_intent_query(base_query, intent))

    for index, keyword in enumerate(keywords):
        replacements = SYNONYMS.get(keyword, ())
        for replacement in replacements:
            expanded = keywords.copy()
            expanded[index] = replacement
            add(" ".join(expanded))
            if len(queries) >= MAX_SEARCH_QUERIES:
                break
        if len(queries) >= MAX_SEARCH_QUERIES:
            break

    current_office_query = _current_office_query(original_query, keywords)
    if current_office_query:
        queries = [
            query for query in queries
            if query.casefold() != current_office_query.casefold()
        ]
        queries.append(current_office_query)
        if len(queries) > MAX_SEARCH_QUERIES:
            # Keep the user's wording and the most specific expansions,
            # making the current-office query the final ranking phrase.
            preceding = queries[:-1]
            queries = [
                preceding[0],
                *preceding[-(MAX_SEARCH_QUERIES - 2):],
                current_office_query,
            ]

    return queries[:MAX_SEARCH_QUERIES]


def process_query(question: str) -> ProcessedQuery:
    """Turn a user's question into a normalized, discovery-ready contract."""
    original_query = " ".join(question.split())
    tokens = tokenize(original_query)
    keywords = extract_keywords(tokens)
    intent = detect_intent(original_query)
    search_queries = _build_search_queries(original_query, keywords, intent)

    # Keep a usable query even when the input contains punctuation only.
    if not search_queries and original_query:
        search_queries = [original_query]

    return ProcessedQuery(
        original_query=original_query,
        search_queries=search_queries,
        keywords=keywords,
        intent=intent,
    )
