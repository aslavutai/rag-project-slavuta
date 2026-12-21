"""Щільний (векторний) пошук: запит -> top-k найближчих чанків.

Схожість повертається як 1 - відстань Chroma (для cosine це косинусна подібність, 1 = ідентичні).

Запуск: rag search "what is an atom?" [-k 5]
"""
from rag.embeddings import encoder, store


def search(cfg: dict, query: str, k: int = None, collection=None) -> list:
    k = k or cfg["retrieval"]["top_k"]
    col = collection or store.get_collection(cfg)
    q = encoder.encode(cfg, [query], is_query=True)
    res = col.query(query_embeddings=q.tolist(), n_results=k, include=["documents", "metadatas", "distances"])
    hits = []
    for cid, doc, meta, dist in zip(res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]):
        hits.append({"chunk_id": cid, "score": 1.0 - dist, "title": meta["title"], "url": meta["url"],
                     "chunk_index": meta["chunk_index"], "n_chunks": meta["n_chunks"], "text": doc})
    return hits


def run(cfg: dict, query: str, k: int = None, preview: int = 220) -> None:
    for rank, h in enumerate(search(cfg, query, k), 1):
        snippet = " ".join(h["text"].split())[:preview]
        print(f"{rank}. [{h['score']:.4f}] {h['chunk_id']}  {h['title']} ({h['chunk_index'] + 1}/{h['n_chunks']})")
        print(f"   {snippet}...")
