"""Стадія `chunk`: чанкування фіксованого розміру за словами.

Документ ділиться на вікна по chunking.size_words слів із перекриттям
chunking.overlap_ratio. Межі ставляться за словами, але текст чанка береться з
оригіналу за символьними зсувами, тому абзаци й переноси рядків зберігаються.

Поля чанка:
  chunk_id     — стабільний глобальний ідентифікатор "<doc_id>-<номер, 3 цифри>"
  doc_id, title, url
  chunk_index  — порядковий номер у документі (з 0); n_chunks — кількість чанків документа
  n_words, char_start, char_end — розмір і позиція в очищеному документі
  text

Вхід: paths.clean. Вихід: paths.chunks та <artifacts_lab2>/chunk_stats.json.

Запуск: rag ingest chunk   |   python -m rag.ingest.chunk
"""
import json
import re
import statistics
from collections import Counter

from rag.config import path_of

WORD = re.compile(r"\S+")
TOKEN = re.compile(r"[a-z][a-z'\-]+")
STOP = set("""a about after all also an and any are as at be because been but by can could did do does each for from had has
have he her his how if in into is it its may more most much no not of on one or other our over she so some such than that the
their them then there these they this those to was we were what when where which who will with would you your""".split())


def chunk_document(text: str, size: int, overlap: float):
    """Повертає список (char_start, char_end, n_words) для вікон по `size` слів із перекриттям `overlap`."""
    spans = [(m.start(), m.end()) for m in WORD.finditer(text)]
    n = len(spans)
    if n == 0:
        return []
    step = max(1, round(size * (1 - overlap)))
    out, start = [], 0
    while True:
        end = min(start + size, n)
        out.append((spans[start][0], spans[end - 1][1], end - start))
        if end == n:
            return out
        start += step


def run(cfg: dict) -> None:
    size, overlap = int(cfg["chunking"]["size_words"]), float(cfg["chunking"]["overlap_ratio"])
    src, dst, art = path_of(cfg, "clean"), path_of(cfg, "chunks"), path_of(cfg, "artifacts_lab2")
    docs = [json.loads(l) for l in src.open(encoding="utf-8")]
    dst.parent.mkdir(parents=True, exist_ok=True)

    sizes, per_doc, ids = [], [], set()
    with dst.open("w", encoding="utf-8") as f:
        for d in docs:
            parts = chunk_document(d["text"], size, overlap)
            per_doc.append(len(parts))
            for i, (a, b, nw) in enumerate(parts):
                cid = f"{d['id']}-{i:03d}"
                assert cid not in ids, f"дублікат chunk_id {cid}"
                ids.add(cid)
                sizes.append(nw)
                rec = dict(chunk_id=cid, doc_id=d["id"], title=d["title"], url=d["url"],
                           chunk_index=i, n_chunks=len(parts), n_words=nw,
                           char_start=a, char_end=b, text=d["text"][a:b])
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    words_all = Counter(w for d in docs for w in TOKEN.findall(d["text"].lower()))
    doc_words = [len(d["text"].split()) for d in docs]
    stats = dict(
        docs=len(docs), chunks=len(sizes), chunk_size_words=size, overlap_ratio=overlap,
        step_words=max(1, round(size * (1 - overlap))),
        mean_chunk_words=round(statistics.mean(sizes), 1), median_chunk_words=int(statistics.median(sizes)),
        min_chunk_words=min(sizes), max_chunk_words=max(sizes),
        chunks_full_size=sum(s == size for s in sizes),
        docs_single_chunk=sum(c == 1 for c in per_doc), docs_multi_chunk=sum(c > 1 for c in per_doc),
        max_chunks_per_doc=max(per_doc),
        total_words=sum(doc_words), mean_doc_words=round(statistics.mean(doc_words), 1),
        top20_words_raw=words_all.most_common(20),
        top20_words_no_stopwords=[(w, c) for w, c in words_all.most_common() if w not in STOP][:20],
        vocabulary=len(words_all),
    )
    art.mkdir(parents=True, exist_ok=True)
    (art / "chunk_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  документів {len(docs)} -> чанків {len(sizes)}; середній розмір {stats['mean_chunk_words']} слів")


if __name__ == "__main__":
    from rag.cli import stage_main
    stage_main("ingest", "chunk")
