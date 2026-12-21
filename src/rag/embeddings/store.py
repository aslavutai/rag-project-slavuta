"""Доступ до колекції Chroma (persistent-режим)."""
import os
import sys
from pathlib import Path

from rag.config import ROOT


def chroma_path(cfg: dict) -> Path:
    """Каталог індексу Chroma.

    Нативний HNSW-рушій Chroma на Windows не вміє записувати файли індексу в каталог із
    не-ASCII символами в шляху (запит падає з «Error loading hnsw index»). Тому:
      1) змінна середовища RAG_CHROMA_PATH має найвищий пріоритет;
      2) інакше vector_store.path відносно кореня репозиторію;
      3) якщо отриманий шлях не ASCII — індекс переноситься в ~/.rag-project/chroma
         (не %LOCALAPPDATA%: десктопний застосунок Claude віртуалізує цю папку, і термінал користувача її не бачить).
    """
    p = Path(os.environ.get("RAG_CHROMA_PATH") or ROOT / cfg["vector_store"]["path"])
    if not str(p).isascii():
        fb = Path.home() / ".rag-project" / "chroma"
        print(f"  ! шлях {p} містить не-ASCII символи; індекс Chroma зберігається в {fb}", file=sys.stderr)
        p = fb
    return p


def open_client(cfg: dict):
    import chromadb
    path = chroma_path(cfg)
    path.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(path))


def hnsw_config(cfg: dict) -> dict:
    h = cfg["vector_store"]["hnsw"]
    return {"hnsw": {"space": h["space"], "max_neighbors": h["max_neighbors"],
                     "ef_construction": h["ef_construction"], "ef_search": h["ef_search"]}}


def get_collection(cfg: dict):
    """Існуюча колекція (для пошуку); якщо індексу ще немає — зрозуміла помилка замість traceback."""
    name = cfg["vector_store"]["collection"]
    try:
        return open_client(cfg).get_collection(name)
    except Exception as e:  # chromadb.errors.NotFoundError (тип залежить від версії)
        if "does not exist" in str(e):
            raise SystemExit(f"Індекс «{name}» ще не побудовано. Спочатку виконайте: rag index") from None
        raise
