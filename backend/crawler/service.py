
from backend.crawler.fetcher import fetch_page
from backend.crawler.parser import parse_html
from backend.crawler.extractor import extract_content
from backend.crawler.freshness import check_freshness


def crawl_page(url: str) -> dict | None:
    """
    Fetch a webpage, extract its content and metadata,
    and return a normalized document.
    """

    print(f"\nStarting complete crawl: {url}")

    # Step 1: Fetch webpage
    page = fetch_page(url)

    if not page:
        print("Crawl stopped: webpage could not be fetched.")
        return None

    # Step 2: Parse metadata
    metadata = parse_html(
        page["html"],
        page["url"]
    )

    # Step 3: Extract main content
    content = extract_content(page["html"])

    if not content:
        print("Crawl stopped: no content extracted.")
        return None

    # Step 4: Check content freshness
    freshness = check_freshness(
        metadata["published_date"]
    )

    # Step 5: Return normalized document
    document = {
        "title": metadata["title"],
        "url": page["url"],
        "canonical_url": metadata["canonical_url"],
        "content": content,
        "published_date": freshness["published_date"],
        "age_days": freshness["age_days"],
        "freshness": freshness["freshness"]
    }

    print("Complete crawling successful!")

    return document
