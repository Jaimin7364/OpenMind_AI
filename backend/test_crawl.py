"""Manual crawler smoke-test command; kept out of pytest collection."""

from backend.crawler.service import crawl_page


def main() -> None:
    result = crawl_page("https://www.python.org")
    if result:
        print("\nCRAWLING SUCCESSFUL")
        print("Title:", result["title"])
        print("URL:", result["url"])
        print("Published:", result["published_date"])
        print("\nExtracted Content:")
        print(result["content"][:1000])
    else:
        print("Crawling failed.")


if __name__ == "__main__":
    main()
