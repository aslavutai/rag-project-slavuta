"""Гібридний пошук: dense + BM25, злиття RRF (Reciprocal Rank Fusion), Лаб. 4.

RRF: score(чанк) = сума по списках 1 / (k + rank), rank = позиція чанка в списку (з 1), k = retrieval.rrf_k (60).
Використовуються лише позиції, а не оцінки, бо шкали косинусної близькості та BM25 несумісні.
З кожного ретривера береться пул retrieval.pool кандидатів (типово 50), з об'єднання беруться top-k.

Запуск: rag search "запит" --retriever hybrid
"""


def rrf_fuse(rankings: list, k: int = 60) -> list:
    """rankings — список списків chunk_id (кожен упорядкований від найкращого).
    Повертає [(chunk_id, rrf_score)] за спаданням; за рівності — за порядком першої появи."""
    scores, first_seen = {}, {}
    for ranking in rankings:
        for rank, cid in enumerate(ranking, 1):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(cid, len(first_seen))
    return sorted(scores.items(), key=lambda kv: (-kv[1], first_seen[kv[0]]))


def search(cfg: dict, query: str, k: int = None, collection=None) -> list:
    from rag.retrieval import dense, sparse
    r = cfg["retrieval"]
    k = k or r["top_k"]
    pool = r.get("pool", 50)
    d_hits = dense.search(cfg, query, pool, collection=collection)
    s_hits = sparse.search(cfg, query, pool)
    by_id = {h["chunk_id"]: h for h in s_hits}
    by_id.update({h["chunk_id"]: h for h in d_hits})
    d_rank = {h["chunk_id"]: i for i, h in enumerate(d_hits, 1)}
    s_rank = {h["chunk_id"]: i for i, h in enumerate(s_hits, 1)}
    fused = rrf_fuse([[h["chunk_id"] for h in d_hits], [h["chunk_id"] for h in s_hits]], r["rrf_k"])[:k]
    out = []
    for cid, score in fused:
        h = dict(by_id[cid])
        h["score"] = score
        h["dense_rank"] = d_rank.get(cid)
        h["bm25_rank"] = s_rank.get(cid)
        out.append(h)
    return out
