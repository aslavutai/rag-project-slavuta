"""Стадія `eval`: Recall@5 / Recall@10 та експерименти з параметрами пошуку.

Recall@k = частка запитів, для яких принаймні один релевантний чанк (з tests/eval-set.jsonl)
потрапив у перші k результатів. Вектори чанків беруться з уже побудованого індексу, тому
перекодовувати корпус не треба; кодуються лише 20 запитів.

Експерименти (на тому самому індексі):
  * exact   — точний повний перебір (numpy): верхня межа для ANN-індексу HNSW;
  * hnsw    — Chroma HNSW з різним ef_search;
  * префікс запиту: без префікса / інструкція bge для пошуку.

Вихід: <artifacts_lab3>/recall.json та таблиця в консолі.
Запуск: rag eval
"""
import json

import numpy as np

from rag.config import path_of
from rag.embeddings import encoder, store

BGE_PREFIX = "Represent this sentence for searching relevant passages: "
KS = (5, 10)
EF_SEARCH = (10, 50, 200)


def load_eval(cfg: dict) -> list:
    with path_of(cfg, "eval_set").open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def recall_at_k(ranked: list, relevant: list, k: int) -> float:
    """Частка запитів, у яких релевантний чанк є серед перших k (ranked[i] — список id для запиту i)."""
    hits = sum(1 for r, rel in zip(ranked, relevant) if set(rel) & set(r[:k]))
    return hits / len(ranked)


def first_rank(ranked_ids: list, relevant_ids: list):
    """Позиція (з 1) першого релевантного чанка у видачі або None."""
    for i, cid in enumerate(ranked_ids, 1):
        if cid in relevant_ids:
            return i
    return None


def _queries(cfg, items, prefix):
    c = {**cfg, "embeddings": {**cfg["embeddings"], "query_prefix": prefix}}
    return encoder.encode(c, [it["query"] for it in items], is_query=True)


def _exact(vectors, ids, q, depth):
    order = np.argsort(-(q @ vectors.T), axis=1)[:, :depth]
    return [[ids[j] for j in row] for row in order]


def _hnsw(col, q, depth):
    res = col.query(query_embeddings=q.tolist(), n_results=depth)
    return res["ids"]


def run(cfg: dict) -> None:
    items = load_eval(cfg)
    relevant = [it["relevant_chunk_ids"] for it in items]
    col = store.get_collection(cfg)
    got = col.get(include=["embeddings"], limit=col.count())
    ids, vectors = list(got["ids"]), np.asarray(got["embeddings"], dtype="float32")
    depth = max(KS)
    print(f"  запитів: {len(items)}, векторів в індексі: {len(ids)}", flush=True)

    rows, detail = [], {}
    for pname, prefix in (("без префікса", ""), ("bge-інструкція", BGE_PREFIX)):
        q = _queries(cfg, items, prefix)
        variants = [("exact (повний перебір)", _exact(vectors, ids, q, depth))]
        for ef in EF_SEARCH:
            col.modify(configuration={"hnsw": {"ef_search": ef}})
            variants.append((f"HNSW ef_search={ef}", _hnsw(col, q, depth)))
        for vname, ranked in variants:
            row = {"query_prefix": pname, "search": vname, **{f"recall@{k}": recall_at_k(ranked, relevant, k) for k in KS}}
            rows.append(row)
            detail[f"{pname} | {vname}"] = [first_rank(r, rel) for r, rel in zip(ranked, relevant)]
    col.modify(configuration={"hnsw": {"ef_search": cfg["vector_store"]["hnsw"]["ef_search"]}})

    print(f"\n  {'префікс запиту':16s} {'пошук':24s} Recall@5  Recall@10")
    for r in rows:
        print(f"  {r['query_prefix']:16s} {r['search']:24s} {r['recall@5']:7.0%}  {r['recall@10']:8.0%}")

    base = detail["без префікса | HNSW ef_search=%d" % cfg["vector_store"]["hnsw"]["ef_search"]]
    print("\n  Позиція релевантного чанка (без префікса, поточні параметри); — = не знайдено у top-10:")
    for it, rank in zip(items, base):
        print(f"   {it['id']} {'—' if rank is None else rank:>2}  {it['query']}")

    out = path_of(cfg, "artifacts_lab3") / "recall.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"queries": len(items), "vectors": len(ids), "rows": rows,
                               "first_rank": {k: dict(zip([i["id"] for i in items], v)) for k, v in detail.items()}},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n  записано: {out}")
