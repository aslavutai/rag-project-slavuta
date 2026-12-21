"""BM25-пошук за ключовими словами (Лаб. 4) на бібліотеці rank_bm25.

Токенізація: нижній регістр, слова з літер і цифр, без стоп-слів (той самий список, що в ingest/chunk.py).
Індекс будується в пам'яті з chunks.jsonl при першому запиті (2 383 чанки — кілька секунд) і не зберігається.
Формат результату такий самий, як у dense.search, щоб ретривери були взаємозамінні.

Запуск: rag search "who invented the telephone" --retriever bm25
"""
import json
import re

from rag.config import path_of
from rag.ingest.chunk import STOP

TOKEN = re.compile(r"[a-z0-9]+")
_CACHE = {}


def tokenize(text: str) -> list:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


def _load(cfg: dict) -> dict:
    path = path_of(cfg, "chunks")
    key = str(path)
    if key not in _CACHE:
        from rank_bm25 import BM25Okapi  # імпорт тут, щоб решта пакета працювала без rank_bm25
        chunks = []
        with path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    chunks.append(json.loads(line))
        if not chunks:
            raise SystemExit(f"Файл чанків порожній: {path}. Спочатку виконайте: rag ingest chunk")
        _CACHE[key] = {"chunks": chunks, "bm25": BM25Okapi([tokenize(c["text"]) for c in chunks])}
    return _CACHE[key]


def search(cfg: dict, query: str, k: int = None) -> list:
    """Top-k чанків за BM25; чанки з нульовою оцінкою (жодного спільного слова) не повертаються."""
    k = k or cfg["retrieval"]["top_k"]
    idx = _load(cfg)
    scores = idx["bm25"].get_scores(tokenize(query))
    order = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
    hits = []
    for i in order:
        if scores[i] <= 0:
            break
        c = idx["chunks"][i]
        hits.append({"chunk_id": c["chunk_id"], "score": float(scores[i]), "title": c["title"], "url": c["url"],
                     "chunk_index": c["chunk_index"], "n_chunks": c["n_chunks"], "text": c["text"]})
    return hits
