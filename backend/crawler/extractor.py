
import trafilatura


def extract_content(html: bytes) -> str:
    """
    Extract clean readable content from HTML.
    """

    try:
        downloaded_html = html.decode(
            "utf-8",
            errors="replace"
        )

        content = trafilatura.extract(
            downloaded_html,
            include_comments=False,
            include_tables=True,
            favor_precision=True
        )

        if content:
            return content.strip()

        return ""

    except Exception as error:
        print(f"Content extraction error: {error}")
        return ""


if __name__ == "__main__":

    sample_html = """
    <html>
      <head><title>Cloud Computing</title></head>
      <body>
        <nav>Home About Contact</nav>
        <article>
          <h1>Cloud Computing</h1>
          <p>Cloud computing delivers computing services
          over the internet.</p>
          <p>It provides scalable infrastructure.</p>
        </article>
        <footer>Copyright 2026</footer>
      </body>
    </html>
    """

    result = extract_content(sample_html.encode("utf-8"))

    print(result)
