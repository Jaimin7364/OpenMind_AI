"""Deterministic, evidence-grounded answer construction."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from ipaddress import ip_address
from math import isfinite
from urllib.parse import urlsplit

from backend.schemas.api import AskResponse, Intent, RankedEvidence, Source

MAX_SELECTED_EVIDENCE = 5
MAX_CLAIM_LENGTH = 1200

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does",
    "for", "from", "how", "in", "is", "it", "of", "on", "or", "that",
    "the", "this", "to", "was", "what", "when", "where", "which",
    "who", "why", "with",
}
_TOKEN_PATTERN = re.compile(r"[a-z0-9]+")
_SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+")
_PREDICATE_PATTERN = re.compile(
    r"\b(?:am|is|are|was|were|be|been|being|has|have|had|can|could|will|"
    r"would|may|might|must|should|provides?|offers?|supports?|uses?|enables?|"
    r"allows?|includes?|requires?|contains?|consists?|refers?|means?|defines?|"
    r"represents?|creates?|runs?|stores?|connects?|delivers?|helps?|makes?|"
    r"costs?|differs?|depends?)\b",
    re.IGNORECASE,
)
_NUMBER_PATTERN = re.compile(r"\b\d+(?:[,.]\d+)*(?:\s?%|\s?[a-zA-Z]+)?\b")

_HEADINGS: dict[Intent, str] = {
    "definition": "Definition evidence",
    "explanation": "Summary of retrieved evidence",
    "comparison": "Comparison evidence",
    "recommendation": "Evidence relevant to your choice",
    "recent_information": "Recent-information evidence",
    "factual_lookup": "Retrieved facts",
    "unknown": "Retrieved evidence",
}


def build_answer(
    question: str,
    ranked_evidence: Sequence[RankedEvidence],
    *,
    intent: Intent = "unknown",
    evidence_query: str | None = None,
    source_metadata: Mapping[str, Source] | None = None,
) -> AskResponse:
    """Build a cautious answer using only relevant retrieved passages.

    ``source_metadata`` is keyed by the exact ``source_url`` used by retrieval.
    A source is cited only when a selected evidence item contains that URL.
    """
    normalized_question = question.strip()
    if not normalized_question:
        raise ValueError("question must not be empty")

    current_office_lookup = _is_current_office_lookup(normalized_question)
    matching_query = (
        evidence_query if current_office_lookup and evidence_query else normalized_question
    )
    query_terms = _query_terms(matching_query)
    if not query_terms:
        return _insufficient_evidence()
    minimum_query_overlap = min(2, len(query_terms))

    metadata = source_metadata or {}
    candidates: list[tuple[float, int, str, str]] = []
    for position, item in enumerate(ranked_evidence):
        source_url = _validated_http_url(item.source_url)
        text = item.text.strip()
        if source_url is None or not text or not isfinite(item.relevance_score):
            continue
        if current_office_lookup and "current" not in _terms(text):
            continue
        if len(query_terms.intersection(_terms(text))) < minimum_query_overlap:
            continue
        candidates.append((item.relevance_score, position, source_url, text))

    candidates.sort(key=lambda candidate: (-candidate[0], candidate[1]))
    selected: list[tuple[str, str]] = []
    source_counts: dict[str, int] = {}
    excerpts_truncated = False
    max_selected_evidence = 1 if current_office_lookup else MAX_SELECTED_EVIDENCE
    max_claims_per_source = 1 if current_office_lookup else 2
    for _, _, source_url, text in candidates:
        identity = _url_identity(source_url)
        if identity is None or source_counts.get(identity, 0) >= max_claims_per_source:
            continue
        for sentence in _split_sentences(text):
            claim = sentence.strip()
            if not _is_declarative_claim(claim):
                continue
            if len(claim) > MAX_CLAIM_LENGTH:
                marker = " [excerpt truncated]"
                claim = claim[:MAX_CLAIM_LENGTH - len(marker)].rsplit(" ", 1)[0]
                claim = f"{claim.rstrip(' ,;:')}{marker}"
                excerpts_truncated = True
            if not claim or _is_duplicate(claim, (entry[0] for entry in selected)):
                continue
            selected.append((claim, source_url))
            source_counts[identity] = source_counts.get(identity, 0) + 1
            break
        if len(selected) >= max_selected_evidence:
            break

    if not selected:
        return _insufficient_evidence()

    sources: list[Source] = []
    source_indexes: dict[str, int] = {}
    cited_claims: list[str] = []
    for claim, source_url in selected:
        identity = _url_identity(source_url)
        if identity is None:
            continue
        if identity not in source_indexes:
            source_indexes[identity] = len(sources) + 1
            sources.append(_source_for(source_url, metadata))
        cited_claims.append(f"- {claim} [{source_indexes[identity]}]")

    conflicts_detected = _has_potential_conflict(selected)
    answer = f"{_HEADINGS[intent]}:\n\n" + "\n".join(cited_claims)
    limitations: list[str] = []
    if excerpts_truncated:
        limitations.append("evidence_excerpt_truncated")
    if conflicts_detected:
        answer += (
            "\n\nPotential conflict: closely related numeric claims differ "
            "across independent sources. Check the cited passages before "
            "treating either value as settled."
        )
        limitations.append("potential_conflicting_evidence")

    return AskResponse(
        answer=answer,
        status="answered",
        sources=sources,
        limitations=limitations,
        conflicts_detected=conflicts_detected,
    )


def _insufficient_evidence() -> AskResponse:
    return AskResponse(
        answer=(
            "I couldn't find enough relevant retrieved evidence to answer "
            "this question."
        ),
        status="insufficient_evidence",
        limitations=["insufficient_evidence"],
    )


def _validated_http_url(value: str) -> str | None:
    if (
        not value
        or len(value) > 2048
        or any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F for char in value)
    ):
        return None
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        parsed.port
    except ValueError:
        return None
    if (
        parsed.scheme.lower() not in {"http", "https"}
        or not parsed.netloc
        or hostname is None
        or parsed.username is not None
        or parsed.password is not None
    ):
        return None
    normalized_host = hostname.rstrip(".").lower()
    if normalized_host in {"localhost", "local", "internal"} or normalized_host.endswith(
        (".localhost", ".local", ".internal")
    ):
        return None
    try:
        address = ip_address(normalized_host)
    except ValueError:
        numeric_host = re.fullmatch(
            r"(?:0x[0-9a-f]+|[0-9]+)(?:\.(?:0x[0-9a-f]+|[0-9]+))*",
            normalized_host,
        )
        if numeric_host:
            return None
    else:
        if not address.is_global:
            return None
    return value


def _url_identity(value: str) -> str | None:
    try:
        parsed = urlsplit(value)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        return None
    if hostname is None:
        return None
    scheme = parsed.scheme.lower()
    normalized_host = hostname.lower()
    if port is not None and not (
        (scheme == "http" and port == 80)
        or (scheme == "https" and port == 443)
    ):
        normalized_host = f"{normalized_host}:{port}"
    return f"{scheme}://{normalized_host}{parsed.path or '/'}?{parsed.query}"


def _source_for(source_url: str, metadata: Mapping[str, Source]) -> Source:
    identity = _url_identity(source_url)
    source = metadata.get(source_url)
    if (
        identity is not None
        and source is not None
        and _url_identity(source.url) == identity
        and source.title.strip()
    ):
        return Source(
            title=source.title.strip(),
            url=source_url,
            published_date=source.published_date,
        )
    hostname = urlsplit(source_url).hostname or source_url
    return Source(title=hostname, url=source_url)


def _terms(text: str) -> set[str]:
    return {
        token[:-1] if len(token) > 4 and token.endswith("s") else token
        for token in _TOKEN_PATTERN.findall(text.lower())
        if token not in _STOP_WORDS
    }


def _query_terms(text: str) -> set[str]:
    """Include role expansions for officeholder questions."""
    terms = _terms(text)
    if _is_current_office_lookup(text):
        terms.add("current")
        if "pm" in terms:
            terms.update({"prime", "minister"})
    return terms


def _is_current_office_lookup(text: str) -> bool:
    has_office = bool(re.search(r"\b(?:pm|president|prime minister)\b", text, re.IGNORECASE))
    is_historical = bool(
        re.search(
            r"\b(?:was|were|former|previous|historical|past|in\s+(?:19|20)\d{2})\b",
            text,
            re.IGNORECASE,
        )
    )
    return has_office and not is_historical


def _split_sentences(text: str) -> list[str]:
    sentences = [sentence.strip() for sentence in _SENTENCE_BOUNDARY.split(text)]
    return [sentence for sentence in sentences if sentence]


def _is_declarative_claim(text: str) -> bool:
    """Exclude question-like snippets and headings without a predicate."""
    if text.rstrip().endswith("?"):
        return False
    if re.match(r"\s*(?:learn|discover|find out|read more|click|explore)\b", text, re.IGNORECASE):
        return False
    return bool(_PREDICATE_PATTERN.search(text))


def _is_duplicate(claim: str, previous_claims: Iterable[str]) -> bool:
    claim_terms = _terms(claim)
    for previous in previous_claims:
        previous_terms = _terms(previous)
        union = claim_terms | previous_terms
        if union and len(claim_terms & previous_terms) / len(union) >= 0.88:
            return True
    return False


def _has_potential_conflict(claims: Sequence[tuple[str, str]]) -> bool:
    for index, (first_claim, first_url) in enumerate(claims):
        first_identity = _url_identity(first_url)
        first_values = _number_values(first_claim)
        if first_identity is None or not first_values:
            continue
        first_terms = _claim_terms(first_claim)
        for second_claim, second_url in claims[index + 1:]:
            if first_identity == _url_identity(second_url):
                continue
            second_values = _number_values(second_claim)
            if not second_values or first_values == second_values:
                continue
            second_terms = _claim_terms(second_claim)
            union = first_terms | second_terms
            if union and len(first_terms & second_terms) / len(union) >= 0.65:
                return True
    return False


def _number_values(text: str) -> set[str]:
    return {
        re.sub(r"\s+", " ", value.lower().replace(",", ""))
        for value in _NUMBER_PATTERN.findall(text)
    }


def _claim_terms(text: str) -> set[str]:
    return {
        token[:-1] if token.endswith("s") and len(token) > 4 else token
        for token in _terms(_NUMBER_PATTERN.sub(" ", text))
    }
