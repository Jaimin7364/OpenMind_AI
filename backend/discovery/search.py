
import os

import requests

from backend.discovery.normalizer import (
    remove_duplicate_urls
)


SEARXNG_URL = os.getenv("SEARXNG_URL", "http://localhost:8080/search")


def search_web(query: str, limit: int = 10) -> list:
    """
    Search the web using SearXNG,
    normalize results and remove duplicates.
    """

    if not isinstance(query, str) or not query.strip():
        return []

    if not isinstance(limit, int) or not 1 <= limit <= 20:
        raise ValueError("Limit must be between 1 and 20")

    params = {
        "q": query.strip(),
        "format": "json",
        "language": "en"
    }

    try:
        response = requests.get(
            SEARXNG_URL,
            params=params,
            timeout=(5, 15)
        )

        response.raise_for_status()

        data = response.json()

        raw_results = []

        for item in data.get("results", []):

            raw_results.append({
                "title": item.get("title") or "",
                "url": item.get("url") or "",
                "content": item.get("content") or "",
                "published_date": item.get("publishedDate")
            })

        # Validate and remove duplicate URLs
        clean_results = remove_duplicate_urls(raw_results)

        return clean_results[:limit]

    except requests.RequestException as error:
        print(f"SearXNG connection error: {error}")
        return []

    except ValueError as error:
        print(f"Search response error: {error}")
        return []


if __name__ == "__main__":

    query = "What is cloud computing?"

    results = search_web(query, limit=5)

    print(f"\nSearch Query: {query}")
    print(f"Total Results: {len(results)}")

    for index, result in enumerate(results, start=1):

        print(f"\nResult {index}")
        print("Title:", result["title"])
        print("URL:", result["url"])
        print("Description:", result["content"])
