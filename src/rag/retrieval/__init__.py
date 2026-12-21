"""Пошук по корпусу: dense (Лаб. 3), BM25 і гібрид RRF (Лаб. 4) з єдиним інтерфейсом `search`."""

RETRIEVERS = ("dense", "bm25", "hybrid")


def search(cfg: dict, query: str, retriever: str = "hybrid", k: int = None) -> list:
    """Повертає список чанків (dict) для запиту обраним ретривером."""
    if retriever == "dense":
        from rag.retrieval import dense
        return dense.search(cfg, query, k)
    if retriever == "bm25":
        from rag.retrieval import sparse
        return sparse.search(cfg, query, k)
    if retriever == "hybrid":
        from rag.retrieval import hybrid
        return hybrid.search(cfg, query, k)
    raise ValueError(f"Невідомий ретривер: {retriever}. Доступні: {', '.join(RETRIEVERS)}")


def run(cfg: dict, query: str, retriever: str = "hybrid", k: int = None, preview: int = 220) -> None:
    """Друкує результати пошуку в консоль."""
    for rank, h in enumerate(search(cfg, query, retriever, k), 1):
        extra = ""
        if retriever == "hybrid":
            extra = f"  (dense #{h['dense_rank'] or '-'}, bm25 #{h['bm25_rank'] or '-'})"
        snippet = " ".join(h["text"].split())[:preview]
        print(f"{rank}. [{h['score']:.4f}] {h['chunk_id']}  {h['title']} ({h['chunk_index'] + 1}/{h['n_chunks']}){extra}")
        print(f"   {snippet}...")
