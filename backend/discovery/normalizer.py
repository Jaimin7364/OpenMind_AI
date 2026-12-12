
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

from backend.discovery.url_validator import is_valid_url


TRACKING_PARAMETERS = {
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
}


def normalize_url(url: str) -> str | None:
    """
    Normalize a URL to help identify duplicates.
    """

    if not is_valid_url(url):
        return None

    try:
        parsed = urlsplit(url.strip())

        scheme = parsed.scheme.lower()
        hostname = parsed.hostname.lower().rstrip(".")

        # Remove default ports
        port = parsed.port

        if port and port not in (80, 443):
            return None

        netloc = hostname

        if port and (
            (scheme == "http" and port != 80)
            or (scheme == "https" and port != 443)
        ):
            netloc = f"{hostname}:{port}"

        # Remove tracking parameters
        query_params = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query, keep_blank_values=True
            )
            if key.lower() not in TRACKING_PARAMETERS
            and not key.lower().startswith("utm_")
        ]

        query = urlencode(query_params, doseq=True)

        path = parsed.path or "/"

        return urlunsplit((
            scheme,
            netloc,
            path,
            query,
            ""  # Remove fragment
        ))

    except ValueError:
        return None


def remove_duplicate_urls(results: list) -> list:
    """
    Keep only the first occurrence of each normalized URL.
    """

    unique_results = []
    seen_urls = set()

    for result in results:

        original_url = result.get("url", "")
        normalized = normalize_url(original_url)

        if not normalized:
            continue

        if normalized in seen_urls:
            continue

        seen_urls.add(normalized)

        result["url"] = normalized
        unique_results.append(result)

    return unique_results
