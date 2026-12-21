"""Швидкий огляд кандидатів на корпус для RAG (Лабораторна 1).

Стрімить лише N перших записів кожного набору — нічого великого не качає.
Разова допоміжна робота. Запуск: python scripts/corpus_preview.py [N]
"""
import statistics
import sys

from datasets import load_dataset

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300

# (назва, аргументи load_dataset, поле з текстом, поле-заголовок, ліцензія зі сторінки датасету)
CANDIDATES = [
    ("Simple English Wikipedia",
     dict(path="wikimedia/wikipedia", name="20231101.simple", split="train", streaming=True),
     "text", "title", "CC BY-SA 3.0 / GFDL"),
    ("arXiv abstracts (усі категорії, 2021)",
     dict(path="gfissore/arxiv-abstracts-2021", split="train", streaming=True),
     "abstract", "title", "CC0 (метадані arXiv)"),
    ("StackExchange (title+body+best answer)",
     dict(path="flax-sentence-embeddings/stackexchange_titlebody_best_voted_answer_jsonl",
          name="cooking", split="train", streaming=True),
     "body", "title", "CC BY-SA (Stack Exchange dump)"),
]


def preview(name, kwargs, text_f, title_f, lic):
    print("=" * 78)
    print(f"{name}  |  ліцензія: {lic}")
    try:
        ds = load_dataset(**kwargs)
        rows = []
        for r in ds:
            rows.append(r)
            if len(rows) >= N:
                break
    except Exception as e:  # noqa: BLE001
        print("  НЕ ВДАЛОСЯ:", type(e).__name__, str(e)[:300])
        return
    if not rows:
        print("  порожньо")
        return
    print("  поля:", list(rows[0].keys()))
    lens = [len(r[text_f] or "") for r in rows]
    words = [len((r[text_f] or "").split()) for r in rows]
    short = sum(1 for l in lens if l < 100)
    print(f"  вибірка: {len(rows)} записів")
    print(f"  символів: min={min(lens)} медіана={int(statistics.median(lens))} "
          f"середнє={int(statistics.mean(lens))} max={max(lens)}")
    print(f"  слів: медіана={int(statistics.median(words))}; коротших за 100 символів: {short}")
    for r in rows[:3]:
        t = (r.get(title_f) or "").replace("\n", " ")[:70]
        body = (r[text_f] or "").replace("\n", " ")[:300]
        print(f"  --- {t}\n      {body}...")


for c in CANDIDATES:
    preview(*c)
