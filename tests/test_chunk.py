from rag.ingest.chunk import chunk_document


def words(n):
    return " ".join(f"w{i}" for i in range(n))


def test_short_document_gives_single_chunk():
    text = words(50)
    assert chunk_document(text, 300, 0.15) == [(0, len(text), 50)]


def test_empty_document_gives_no_chunks():
    assert chunk_document("   \n ", 300, 0.15) == []


def test_window_and_overlap():
    text = words(700)
    parts = chunk_document(text, 300, 0.15)
    assert [p[2] for p in parts] == [300, 300, 190]          # кроки по 255 слів
    first, second = (text[a:b].split() for a, b, _ in parts[:2])
    assert first[-45:] == second[:45]                        # перекриття 15% = 45 слів


def test_chunks_cover_whole_document_and_preserve_text():
    text = "Para one is here.\n\n" + words(400) + "\n\nLast para."
    parts = chunk_document(text, 100, 0.2)
    assert parts[0][0] == 0 and parts[-1][1] == len(text)
    assert all(text[a:b].split() for a, b, _ in parts)
    assert "\n\n" in text[parts[0][0]:parts[0][1]]           # переноси рядків збережено


def test_no_chunk_exceeds_size():
    assert max(p[2] for p in chunk_document(words(1234), 200, 0.1)) <= 200
