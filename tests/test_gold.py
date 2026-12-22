"""Цілісність золотого набору (Лаб. 5): розмір, типи запитів, відповідність корпусу та оцінювальному набору Лаб. 3."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    return [json.loads(l) for l in (ROOT / "tests" / name).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_gold_set_size_and_types():
    items = _load("gold-set.jsonl")
    assert 30 <= len(items) <= 40
    assert len({i["query"] for i in items}) == len(items) and len({i["id"] for i in items}) == len(items)
    types = Counter(i["type"] for i in items)
    assert set(types) == {"single", "complex", "negative"}
    assert 5 <= types["complex"] <= 7 and 3 <= types["negative"] <= 5


def test_gold_set_matches_corpus_and_types():
    ids = {json.loads(l)["chunk_id"] for l in (ROOT / "data" / "chunks" / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
    for it in _load("gold-set.jsonl"):
        rel = it["relevant_chunk_ids"]
        assert it["expected_answer"].strip()
        assert set(rel) <= ids
        if it["type"] == "negative":
            assert rel == []
        elif it["type"] == "complex":
            assert len(rel) >= 2 and len({r.split("-")[0] for r in rel}) >= 2  # чанки з різних статей
        else:
            assert len(rel) == 1


def test_gold_set_contains_lab3_eval_set():
    gold = {i["id"]: i for i in _load("gold-set.jsonl")}
    for it in _load("eval-set.jsonl"):
        assert gold[it["id"]]["query"] == it["query"]
        assert gold[it["id"]]["relevant_chunk_ids"] == it["relevant_chunk_ids"]


def test_gold_metrics_on_fake_runs():
    from rag.evaluation.gold import metrics
    items = [
        {"id": "a", "type": "single", "relevant_chunk_ids": ["1-000"], "key_terms": ["x"]},
        {"id": "b", "type": "complex", "relevant_chunk_ids": ["2-000", "3-000"], "key_terms": ["y"]},
        {"id": "c", "type": "negative", "relevant_chunk_ids": [], "key_terms": []},
        {"id": "d", "type": "negative", "relevant_chunk_ids": [], "key_terms": []},
    ]
    runs = [
        {"id": "a", "top5": ["1-000"], "status": "answer", "first_try_ok": True, "cited": ["1-000"], "answer": "has x"},
        {"id": "b", "top5": ["2-000"], "status": "uncertain", "first_try_ok": False, "cited": [], "answer": "?"},
        {"id": "c", "top5": [], "status": "refusal", "first_try_ok": True, "cited": [], "answer": "no"},
        {"id": "d", "top5": [], "status": "answer", "first_try_ok": True, "cited": ["9-000"], "answer": "invented"},
    ]
    m = metrics(items, runs)
    assert m["recall@5"] == 1.0 and m["recall@5_complex_all_chunks"] == 0.0
    assert m["answered"] == 2 and m["valid_citations_first_try"] == 0.5 and m["uncertain"] == 1
    assert m["correct_refusals"] == 0.5 and m["false_refusals"] == 0.0
    assert m["cites_relevant_chunk"] == 1.0 and m["key_terms_all"] == 1.0


def test_paraphrases_refer_to_gold_queries():
    gold = {i["id"]: i for i in _load("gold-set.jsonl")}
    para = _load("paraphrases.jsonl")
    assert 10 <= len(para) <= 15
    for p in para:
        assert gold[p["id"]]["type"] != "negative" and len(p["paraphrases"]) == 2
        assert gold[p["id"]]["query"] not in p["paraphrases"]


def test_metamorphic_compare_and_summary():
    from rag.evaluation.metamorphic import compare, jaccard, summarize
    assert jaccard(["a", "b"], ["b", "c"]) == 1 / 3 and jaccard([], []) == 1.0
    gold = {"id": "a", "relevant_chunk_ids": ["1-000"]}
    orig = {"top5": ["1-000", "2-000"], "cited": ["1-000"], "status": "answer"}
    para = [{"top5": ["1-000", "3-000"], "cited": ["1-000"], "status": "answer"},
            {"top5": ["9-000"], "cited": [], "status": "refusal"}]
    s = summarize([compare(gold, orig, para)])
    assert s["pairs"] == 2 and s["recall@5_paraphrase"] == 0.5 and s["recall_same_outcome"] == 0.5
    assert s["cited_pairs"] == 1 and s["cited_identical"] == 1.0 and s["same_status"] == 0.5
