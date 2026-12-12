
from backend.discovery.search import search_web
from backend.crawler.service import crawl_page


def research_web(query: str, search_limit: int = 5) -> dict:
    """
    Search the internet, crawl permitted webpages,
    and return normalized documents for the retrieval engine.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(search_limit, int) or not 1 <= search_limit <= 10:
        raise ValueError("Search limit must be between 1 and 10.")

    print(f"\nSearching for: {query}")

    # Step 1: Discover webpages
    search_results = search_web(query, limit=search_limit)

    if not search_results:
        print("No search results found.")
        return {"query": query, "documents": []}

    print(f"Found {len(search_results)} search results.")

    documents = []
    seen_urls = set()

    # Step 2: Crawl each discovered webpage
    for index, result in enumerate(search_results, start=1):
        url = result.get("url")

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)

        print(f"\nCrawling result {index}: {url}")

        try:
            crawled = crawl_page(url)

            if not crawled:
                print("Skipping: webpage could not be crawled.")
                continue

            # Step 3: Prepare document for Member 3
            document = {
                "title": crawled.get("title") or result.get("title", ""),
                "url": crawled.get("url") or url,
                "content": crawled.get("content", ""),
                "published_date": crawled.get("published_date")
            }

            if not document["content"].strip():
                print("Skipping: extracted content is empty.")
                continue

            documents.append(document)
            print("Document added successfully.")

        except Exception as error:
            print(f"Error crawling {url}: {error}")
            continue

    # Step 4: Return normalized documents
    print(f"\nResearch completed. Documents collected: {len(documents)}")

    return {
        "query": query,
        "documents": documents
    }


if __name__ == "__main__":
    result = research_web(
        query="What is cloud computing?",
        search_limit=3
    )

    print("\n========== FINAL OUTPUT ==========")
    print(result)
