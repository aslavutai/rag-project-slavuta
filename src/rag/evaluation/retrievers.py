"""Стадія `compare`: порівняння ретриверів dense / bm25 / hybrid на оцінювальному наборі (Лаб. 4).

Для кожного ретривера обчислюються Recall@5, Recall@10 та MRR (на глибині 10) і позиція релевантного
чанка для кожного запиту. Набір і метрики ті самі, що в Лаб. 3 (tests/eval-set.jsonl), тому результати порівнянні.

Вихід: <artifacts_lab4>/retrievers.json та таблиця в консолі.
Запуск: rag compare
"""
import json

from rag import retrieval
from rag.config import path_of
from rag.embeddings import store
from rag.evaluation.recall import KS, first_rank, load_eval, recall_at_k


def run(cfg: dict) -> None:
    items = load_eval(cfg)
    relevant = [it["relevant_chunk_ids"] for it in items]
    depth = max(KS)
    col = store.get_collection(cfg)
    print(f"  запитів: {len(items)}", flush=True)

    rows, ranks = [], {}
    for name in retrieval.RETRIEVERS:
        if name == "hybrid":
            from rag.retrieval import hybrid
            ranked = [[h["chunk_id"] for h in hybrid.search(cfg, it["query"], depth, collection=col)] for it in items]
        else:
            ranked = [[h["chunk_id"] for h in retrieval.search(cfg, it["query"], name, depth)] for it in items]
        pos = [first_rank(r, rel) for r, rel in zip(ranked, relevant)]
        rows.append({"retriever": name, **{f"recall@{k}": recall_at_k(ranked, relevant, k) for k in KS},
                     "mrr": sum(1 / p for p in pos if p) / len(pos)})
        ranks[name] = dict(zip([it["id"] for it in items], pos))

    print(f"\n  {'ретривер':10s} Recall@5  Recall@10    MRR")
    for r in rows:
        print(f"  {r['retriever']:10s} {r['recall@5']:7.0%}  {r['recall@10']:8.0%}  {r['mrr']:7.3f}")
    print("\n  Позиція релевантного чанка (— = не знайдено у top-10):")
    print(f"   {'':4s} " + " ".join(f"{n:>7s}" for n in retrieval.RETRIEVERS))
    for it in items:
        cells = " ".join(f"{'—' if ranks[n][it['id']] is None else ranks[n][it['id']]:>7}" for n in retrieval.RETRIEVERS)
        print(f"   {it['id']} {cells}  {it['query']}")

    out = path_of(cfg, "artifacts_lab4") / "retrievers.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"queries": len(items), "rows": rows, "first_rank": ranks},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n  записано: {out}")
