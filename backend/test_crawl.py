from backend.crawler import crawl_page

url = "https://www.python.org"

result = crawl_page(url)

if result:
    print("\nCRAWLING SUCCESSFUL")

    print("Title:", result["title"])
    print("URL:", result["url"])
    print("Published:", result["published_date"])

    print("\nExtracted Content:")
    print(result["content"][:1000])

else:
    print("Crawling failed.")