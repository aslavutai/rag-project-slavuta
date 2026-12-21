"""Стадія `index`: ембединги чанків -> векторний індекс Chroma з метаданими.

Вхід: paths.chunks (Лаб. 2). Вихід: колекція в vector_store.path та
<artifacts_lab3>/index_stats.json (кількість векторів, розмірність, розмір на диску, час).
Колекція перебудовується з нуля, тому запуск повторюваний.

Запуск: rag index   |   python -m rag.embeddings.index
"""
import json
import time

from rag.config import path_of
from rag.embeddings import encoder, store

META_FIELDS = ["doc_id", "title", "url", "chunk_index", "n_chunks", "n_words", "char_start", "char_end"]


def read_chunks(cfg: dict) -> list:
    with path_of(cfg, "chunks").open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def dir_size(path) -> int:
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def run(cfg: dict) -> None:
    chunks = read_chunks(cfg)
    print(f"  чанків: {len(chunks)}; модель: {cfg['embeddings']['model']}", flush=True)

    t = time.time()
    vectors = encoder.encode(cfg, [c["text"] for c in chunks], show_progress=True)
    t_encode = time.time() - t
    dim = int(vectors.shape[1])
    if dim != cfg["embeddings"]["dimension"]:
        raise ValueError(f"розмірність {dim} не збігається з config.embeddings.dimension")

    client = store.open_client(cfg)
    name = cfg["vector_store"]["collection"]
    if name in [c.name if hasattr(c, "name") else c for c in client.list_collections()]:
        client.delete_collection(name)
    col = client.create_collection(name, configuration=store.hnsw_config(cfg))
    t = time.time()
    step = 1000
    for i in range(0, len(chunks), step):
        part = chunks[i:i + step]
        col.add(
            ids=[c["chunk_id"] for c in part],
            embeddings=vectors[i:i + step].tolist(),
            documents=[c["text"] for c in part],
            metadatas=[{k: c[k] for k in META_FIELDS} | {"chunk_id": c["chunk_id"]} for c in part],
        )
    t_index = time.time() - t

    vs = cfg["vector_store"]
    disk = dir_size(store.chroma_path(cfg))
    stats = {
        "model": cfg["embeddings"]["model"], "vector_store": vs["kind"], "collection": name,
        "vectors": col.count(), "dimension": dim, "normalized": cfg["embeddings"]["normalize"],
        "hnsw": vs["hnsw"], "query_prefix": cfg["embeddings"]["query_prefix"],
        "disk_bytes": disk, "disk_mb": round(disk / 1024 / 1024, 2),
        "raw_vectors_mb": round(len(chunks) * dim * 4 / 1024 / 1024, 2),
        "encode_seconds": round(t_encode, 1), "index_seconds": round(t_index, 1),
        "metadata_fields": [*META_FIELDS, "chunk_id"],
    }
    out = path_of(cfg, "artifacts_lab3") / "index_stats.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  векторів: {stats['vectors']}, розмірність: {dim}, на диску: {stats['disk_mb']} МБ; "
          f"кодування {stats['encode_seconds']} с, індекс {stats['index_seconds']} с", flush=True)
