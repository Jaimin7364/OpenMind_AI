
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from dateutil import parser as date_parser
from backend.discovery.normalizer import normalize_url


def normalize_date(value):
    """Convert a date into ISO 8601 format."""

    if not value:
        return None

    try:
        parsed_date = date_parser.parse(value)

        if parsed_date.tzinfo is None:
            parsed_date = parsed_date.replace(
                tzinfo=__import__("datetime").timezone.utc
            )

        return parsed_date.isoformat()

    except (ValueError, TypeError, OverflowError):
        return None


def parse_html(html: bytes, page_url: str) -> dict:
    """Extract webpage metadata."""

    soup = BeautifulSoup(html, "lxml")

    title = ""

    if soup.title:
        title = soup.title.get_text(strip=True)

    # Extract canonical URL
    canonical_url = None

    canonical = soup.find(
        "link",
        rel=lambda value: value and "canonical" in value
    )

    if canonical and canonical.get("href"):
        candidate = urljoin(
            page_url,
            canonical["href"]
        )

        canonical_url = normalize_url(candidate)

    # Find publication date
    published_date = None

    selectors = [
        {"property": "article:published_time"},
        {"property": "og:published_time"},
        {"name": "datePublished"},
        {"itemprop": "datePublished"},
        {"name": "pubdate"}
    ]

    for selector in selectors:

        element = soup.find("meta", attrs=selector)

        if element and element.get("content"):
            published_date = normalize_date(
                element["content"]
            )

            if published_date:
                break

    # Remove unwanted elements
    for element in soup([
        "script",
        "style",
        "noscript",
        "header",
        "footer",
        "nav"
    ]):
        element.decompose()

    text = soup.get_text(
        separator=" ",
        strip=True
    )

    return {
        "title": title,
        "url": page_url,
        "canonical_url": canonical_url,
        "published_date": published_date,
        "text": text
    }
