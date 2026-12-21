import json
from pathlib import Path

from rag.evaluation.recall import first_rank, recall_at_k

ROOT = Path(__file__).resolve().parents[1]


def test_recall_at_k():
    ranked = [["a", "b", "c"], ["x", "y", "z"], ["p", "q", "r"]]
    relevant = [["a"], ["z"], ["nope"]]
    assert recall_at_k(ranked, relevant, 1) == 1 / 3
    assert recall_at_k(ranked, relevant, 3) == 2 / 3


def test_first_rank():
    assert first_rank(["a", "b", "c"], ["c"]) == 3
    assert first_rank(["a", "b"], ["z"]) is None


def test_eval_set_is_consistent_with_chunks():
    """Кожен релевантний chunk_id з оцінювального набору існує в корпусі; запити унікальні; 15–25 пар."""
    items = [json.loads(l) for l in (ROOT / "tests" / "eval-set.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert 15 <= len(items) <= 25
    assert len({i["query"] for i in items}) == len(items)
    chunks = ROOT / "data" / "chunks" / "chunks.jsonl"
    ids = {json.loads(l)["chunk_id"] for l in chunks.read_text(encoding="utf-8").splitlines() if l.strip()}
    for it in items:
        assert it["relevant_chunk_ids"] and set(it["relevant_chunk_ids"]) <= ids
