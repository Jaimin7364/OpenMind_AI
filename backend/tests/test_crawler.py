
from backend.crawler.parser import parse_html
from backend.crawler.extractor import extract_content


SAMPLE_HTML = """
<html>
<head>
    <title>Cloud Computing Guide</title>
    <link rel="canonical"
          href="https://example.com/cloud">
    <meta property="article:published_time"
          content="2026-12-01">
</head>
<body>
    <nav>Home About Contact</nav>
    <article>
        <h1>Cloud Computing</h1>
        <p>Cloud computing provides computing
        services over the internet.</p>
    </article>
    <footer>Copyright information</footer>
</body>
</html>
"""


def test_html_parser():

    result = parse_html(
        SAMPLE_HTML.encode("utf-8"),
        "https://example.com/cloud"
    )

    assert result["title"] == "Cloud Computing Guide"

    assert result["canonical_url"] == (
        "https://example.com/cloud"
    )

    assert result["published_date"] == "2026-12-01T00:00:00+00:00"


def test_content_extraction():

    result = extract_content(
        SAMPLE_HTML.encode("utf-8")
    )

    assert "Cloud computing" in result

    assert len(result) > 0
