"""Поведінкові тести (стиль CheckList) повної RAG-системи, Лаб. 5.

Типи: MFT — Minimum Functionality (простий факт, відомий у корпусі; коректна відмова),
INV — Invariance (збурення запиту не змінює суті відповіді),
DIR — Directional Expectation (змінений запит дає передбачувано змінену відповідь).

Тести викликають Ollama і потребують побудованого індексу, тому за замовчуванням пропускаються:
    pytest tests/test_behavior.py --run-llm
"""
import pytest

from rag.config import load_config
from rag.generation import ask

pytestmark = pytest.mark.llm

_cache = {}


def run(query: str) -> dict:
    """Один запуск системи на запит (кешується в межах сесії, щоб не викликати модель двічі)."""
    if query not in _cache:
        _cache[query] = ask.answer(load_config(), query, "hybrid")
    return _cache[query]


def text(res: dict) -> str:
    return res["answer"].lower()


def cited_ids(res: dict) -> set:
    return {c["chunk_id"] for c in res["citations"]}


def test_mft_simple_fact_atomic_number():
    """MFT: простий факт. Відповідь має згадати протони й цитувати статтю Atomic number."""
    res = run("What is the atomic number of an atom?")
    assert res["status"] == "answer"
    assert "proton" in text(res)
    assert "8407-000" in cited_ids(res)


def test_mft_simple_fact_boiling_point():
    """MFT: числовий факт із джерела — 100 °C."""
    res = run("At what temperature does pure water boil at standard pressure?")
    assert res["status"] == "answer" and "100" in text(res)


def test_mft_refuses_out_of_corpus():
    """MFT: запит поза корпусом -> дослівна відмова без цитат."""
    res = run("What is the capital city of Australia?")
    assert res["status"] == "refusal" and res["citations"] == []


def test_inv_paraphrase_gives_same_fact():
    """INV: перефразування запиту про температуру кипіння дає той самий факт."""
    a = run("At what temperature does pure water boil at standard pressure?")
    b = run("What is the boiling point of water at normal atmospheric pressure?")
    assert b["status"] == "answer" and "100" in text(a) and "100" in text(b)


def test_inv_lowercase_and_no_punctuation():
    """INV: нижній регістр і відсутність розділових знаків не змінюють результату."""
    a = run("What is a pulsar?")
    b = run("what is a pulsar")
    assert a["status"] == b["status"] == "answer"
    assert "neutron" in text(a) and "neutron" in text(b)
    assert cited_ids(a) & cited_ids(b)


def test_dir_changing_law_number_changes_answer():
    """DIR: заміна «third» на «first» має змінити зміст: від «дії та протидії» до «спокою/сталого руху»."""
    third = run("What is Newton's third law of motion?")
    first = run("What is Newton's first law of motion?")
    assert "opposite" in text(third)
    assert any(w in text(first) for w in ("rest", "constant", "unbalanced", "inertia"))
    assert "opposite" not in text(first)
