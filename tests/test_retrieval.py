"""Тести злиття RRF і токенізації BM25 (не потребують ні моделі, ні індексу, ні rank_bm25)."""
import pytest

from rag.retrieval.hybrid import rrf_fuse
from rag.retrieval.sparse import tokenize


def test_rrf_formula():
    fused = dict(rrf_fuse([["A", "B", "C"], ["C", "A"]], k=60))
    assert fused["A"] == pytest.approx(1 / 61 + 1 / 62)
    assert fused["B"] == pytest.approx(1 / 62)
    assert fused["C"] == pytest.approx(1 / 63 + 1 / 61)


def test_rrf_chunk_in_both_lists_wins():
    order = [cid for cid, _ in rrf_fuse([["A", "B"], ["C", "A"]], k=60)]
    assert order[0] == "A"


def test_rrf_tie_keeps_first_seen_order():
    order = [cid for cid, _ in rrf_fuse([["A"], ["B"]], k=60)]
    assert order == ["A", "B"]


def test_rrf_empty():
    assert rrf_fuse([[], []]) == []


def test_tokenize_lowercase_no_stopwords_no_punctuation():
    assert tokenize("The Sun, is a STAR (G2V)!") == ["sun", "star", "g2v"]
