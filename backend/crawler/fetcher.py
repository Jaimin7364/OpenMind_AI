import requests
from urllib.parse import urljoin, urlsplit

from backend.discovery.url_validator import is_valid_url
from backend.crawler.network_safety import is_public_host
from backend.crawler.robots import can_fetch
from backend.crawler.rate_limiter import wait_before_request


# Configuration
MAX_RESPONSE_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_REDIRECTS = 5
REQUEST_TIMEOUT = (5, 15)

HEADERS = {
    "User-Agent": "OpenMindAI/0.1 (Educational Research Bot)",
    "Accept": "text/html,application/xhtml+xml"
}


def fetch_page(url: str) -> dict | None:
    """
    Fetch a public webpage with security and crawling rules.

    Features:
    - HTTP/HTTPS validation
    - Public IP validation
    - Robots.txt compliance
    - Crawl rate limiting
    - Redirect handling
    - Response size limits
    - Content-type validation
    - Error handling
    """

    print(f"\nFetching: {url}")

    if not is_valid_url(url):
        print("ERROR: Invalid or unsafe URL.")
        return None

    session = requests.Session()
    session.trust_env = False

    current_url = url

    try:

        for redirect_count in range(MAX_REDIRECTS + 1):

            parsed = urlsplit(current_url)
            hostname = parsed.hostname

            # Validate hostname and IP
            if not hostname or not is_public_host(hostname):
                print(f"ERROR: Blocked destination: {hostname}")
                return None

            # Check website robots.txt
            if not can_fetch(current_url):
                print("ERROR: Robots.txt disallows crawling.")
                return None

            # Respect crawl delay
            wait_before_request(current_url)

            print(f"Connecting to: {current_url}")

            try:
                response = session.get(
                    current_url,
                    headers=HEADERS,
                    timeout=REQUEST_TIMEOUT,
                    stream=True,
                    allow_redirects=False
                )

            except requests.RequestException as error:
                print(
                    f"HTTP ERROR: {type(error).__name__}: {error}"
                )
                return None

            # Handle redirects manually
            if response.status_code in (301, 302, 303, 307, 308):

                location = response.headers.get("Location")
                response.close()

                if not location:
                    print("ERROR: Redirect location missing.")
                    return None

                if redirect_count >= MAX_REDIRECTS:
                    print("ERROR: Maximum redirects exceeded.")
                    return None

                next_url = urljoin(current_url, location)

                if not is_valid_url(next_url):
                    print("ERROR: Unsafe redirect:", next_url)
                    return None

                current_url = next_url

                print("Redirecting to:", current_url)
                continue

            # Accept successful responses
            if response.status_code != 200:
                print("ERROR: HTTP status:", response.status_code)
                response.close()
                return None

            # Check content type
            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if not (
                "text/html" in content_type
                or "application/xhtml+xml" in content_type
            ):
                print("ERROR: Unsupported content type:", content_type)
                response.close()
                return None

            # Check declared response size
            content_length = response.headers.get("Content-Length")

            if content_length:

                try:
                    if int(content_length) > MAX_RESPONSE_SIZE:
                        print("ERROR: Response exceeds 2 MB.")
                        response.close()
                        return None

                except ValueError:
                    print("ERROR: Invalid Content-Length.")
                    response.close()
                    return None

            # Download response in chunks
            content = bytearray()

            try:
                for chunk in response.iter_content(
                    chunk_size=8192
                ):

                    if not chunk:
                        continue

                    content.extend(chunk)

                    if len(content) > MAX_RESPONSE_SIZE:
                        print("ERROR: Download exceeds 2 MB.")
                        response.close()
                        return None

            except requests.RequestException as error:
                print("DOWNLOAD ERROR:", error)
                response.close()
                return None

            status_code = response.status_code
            response.close()

            print("SUCCESS: Webpage downloaded.")
            print("Final URL:", current_url)
            print("Status:", status_code)
            print("Downloaded bytes:", len(content))

            return {
                "url": current_url,
                "html": bytes(content),
                "status_code": status_code,
                "content_type": content_type
            }

        print("ERROR: Redirect limit reached.")
        return None

    finally:
        session.close()


if __name__ == "__main__":

    test_urls = [
        "https://example.com",
        "https://www.python.org",
        "https://www.wikipedia.org",
        "https://google.com"
    ]

    for test_url in test_urls:

        result = fetch_page(test_url)

        if result:
            print("CRAWLING SUCCESSFUL")
        else:
            print("CRAWLING FAILED")

        print("-" * 50)
