from rag.ingest.clean import clean_text, cut_tail, normalize_encoding, strip_html

TAILS = ["references", "related pages", "other websites"]


def test_normalize_encoding_replaces_exotic_spaces_and_control_chars():
    assert normalize_encoding("a\u00a0b\u200bc\x07d") == "a bcd"


def test_strip_html_removes_ref_with_content_and_tags():
    text, had = strip_html('Water<ref name="x">source text</ref> is <b>wet</b> &amp; clear.')
    assert had and text == "Water is wet & clear."


def test_strip_html_noop_on_plain_text():
    assert strip_html("plain text") == ("plain text", False)


def test_cut_tail_removes_service_sections_and_categories():
    text = "Body sentence.\n\nRelated pages\n Heat\n\nReferences\n\nBasic physics ideas"
    out, cut = cut_tail(text, TAILS)
    assert cut and out == "Body sentence."


def test_cut_tail_removes_trailing_category_block_without_headings():
    out, cut = cut_tail("Eridanus is a constellation.\n\nConstellations\nStars", TAILS)
    assert cut and out == "Eridanus is a constellation."


def test_cut_tail_keeps_ordinary_last_paragraph():
    text = "First paragraph.\n\nLast paragraph is a full sentence."
    assert cut_tail(text, TAILS) == (text, False)


def test_clean_text_whitespace_normalised():
    out, _ = clean_text("A  b\u00a0c\n\n\n\nD.", TAILS)
    assert out == "A b c\n\nD."
