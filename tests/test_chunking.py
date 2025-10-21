from ingest.chunking import split_text_by_type


def test_split_text_by_type_returns_chunks():
    text = "Lorem ipsum dolor sit amet." * 200
    chunks = list(split_text_by_type(text))
    assert chunks, "Chunks should not be empty"
    assert all(isinstance(chunk, str) for chunk in chunks)
