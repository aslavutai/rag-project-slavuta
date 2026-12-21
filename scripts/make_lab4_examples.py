"""Приклади для звіту Лаб. 4: (1) top-3 від dense / bm25 / hybrid, (2) повні відповіді системи.

Запит набір фіксований заздалегідь (не підганяється під результат): запитання з оцінювального набору, де
ретривери відрізняються, та два запитання, відповіді на які в корпусі немає (перевірка відмови).
Запуск (з кореня): PYTHONPATH=src python scripts/make_lab4_examples.py
Вихід: reports/lab-4/artifacts/retrieval_examples.json, answers.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.stdout.reconfigure(encoding="utf-8")

from rag import retrieval  # noqa: E402
from rag.config import load_config, path_of  # noqa: E402
from rag.generation import ask  # noqa: E402

RETRIEVAL_QUERIES = [
    "Why do ocean levels rise and fall every day?",
    "What is the difference between covalent and ionic bonds?",
    "How is momentum calculated?",
    "What happens to an oceanic plate when it meets a continental plate?",
]
ANSWER_QUERIES = [
    "Why can nothing travel faster than light?",
    "What is the difference between covalent and ionic bonds?",
    "Why do ocean levels rise and fall every day?",
    "How is a neutron star formed?",
    "What does entropy measure?",
    "How does photosynthesis work in plants?",
    "Who won the 2018 FIFA World Cup?",
]


def main():
    cfg = load_config()
    out = path_of(cfg, "artifacts_lab4")
    out.mkdir(parents=True, exist_ok=True)

    ex = []
    for q in RETRIEVAL_QUERIES:
        row = {"query": q}
        for name in retrieval.RETRIEVERS:
            row[name] = [{"chunk_id": h["chunk_id"], "title": h["title"], "score": round(h["score"], 4)}
                         for h in retrieval.search(cfg, q, name, 3)]
        ex.append(row)
    (out / "retrieval_examples.json").write_text(json.dumps(ex, ensure_ascii=False, indent=2), encoding="utf-8")
    print("retrieval_examples.json записано", flush=True)

    answers = []
    for q in ANSWER_QUERIES:
        res = ask.answer(cfg, q, "hybrid")
        answers.append(res)
        print(f"- {q} -> {res['status']} ({res['seconds']} с, спроб {len(res['attempts'])})", flush=True)
        (out / "answers.json").write_text(json.dumps(answers, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
