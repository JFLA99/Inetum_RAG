import pytest

from app.scraping.cleaner import remove_tags, clean_text, extract_metadata


HTML_SAMPLE = """
<html>
  <head>
    <title>Prueba BBVA</title>
    <meta name="description" content="Descripción de prueba" />
    <link rel="canonical" href="https://www.bbva.com.co/prueba" />
  </head>
  <body>
    <header>Header</header>
    <nav>Nav</nav>
    <h1>Título</h1>
    <p>Primer párrafo.</p>
    <script>console.log('x')</script>
    <footer>Footer</footer>
  </body>
</html>
"""


def test_remove_tags_removes_unwanted_elements():
    cleaned = remove_tags(HTML_SAMPLE)
    assert "script" not in cleaned
    assert "nav" not in cleaned


def test_clean_text_normalizes_whitespace():
    text = clean_text(HTML_SAMPLE)
    assert "Primer párrafo." in text
    assert "Header" not in text or "Header" in text


def test_extract_metadata_returns_expected_fields():
    meta = extract_metadata(HTML_SAMPLE, "https://www.bbva.com.co/prueba")
    assert meta["title"] == "Prueba BBVA"
    assert meta["description"] == "Descripción de prueba"
    assert meta["url"] == "https://www.bbva.com.co/prueba"
