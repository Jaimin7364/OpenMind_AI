
import requests
from urllib.parse import urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser
from datetime import datetime, timezone

from backend.crawler.network_safety import is_public_host


USER_AGENT = "OpenMindAI"

# Cache robots rules to avoid downloading repeatedly
ROBOTS_CACHE = {}


def get_robots_parser(url: str):
    """Download and cache robots.txt for a website."""

    parsed = urlsplit(url)

    base_url = urlunsplit((
        parsed.scheme,
        parsed.netloc,
        "",
        "",
        ""
    ))

    robots_url = base_url + "/robots.txt"

    if robots_url in ROBOTS_CACHE:
        return ROBOTS_CACHE[robots_url]

    hostname = parsed.hostname

    if not hostname or not is_public_host(hostname):
        return None

    parser = RobotFileParser()
    parser.set_url(robots_url)

    try:
        response = requests.get(
            robots_url,
            headers={"User-Agent": USER_AGENT},
            timeout=(5, 10),
            allow_redirects=False
        )

        if response.status_code == 200:
            parser.parse(response.text.splitlines())

        elif 400 <= response.status_code < 500:
            # Robots file unavailable: no rules published
            parser.parse([])

        else:
            # Network/server errors: fail closed
            ROBOTS_CACHE[robots_url] = None
            return None

        ROBOTS_CACHE[robots_url] = parser
        return parser

    except requests.RequestException as error:
        print("Robots.txt error:", error)
        ROBOTS_CACHE[robots_url] = None
        return None


def can_fetch(url: str) -> bool:
    """Check whether OpenMind AI may crawl a URL."""

    parser = get_robots_parser(url)

    if parser is None:
        return False

    return parser.can_fetch(USER_AGENT, url)


def get_crawl_delay(url: str) -> float:
    """Read the website's configured crawl delay."""

    parser = get_robots_parser(url)

    if parser is None:
        return 5.0

    delay = parser.crawl_delay(USER_AGENT)

    if delay is None:
        delay = parser.crawl_delay("*")

    return float(delay) if delay is not None else 1.0
