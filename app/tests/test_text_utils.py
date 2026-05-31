from app.util.text_utils import chunk_text


def test_chunk_text_basic():
    text = "uno dos tres cuatro cinco seis siete ocho nueve diez"
    chunks = chunk_text(text, chunk_size=4, chunk_overlap=1, metadata={"url": "u", "title": "t"})
    assert len(chunks) >= 2
    assert chunks[0]["text"]
    assert chunks[0]["url"] == "u"
