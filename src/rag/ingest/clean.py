"""Стадія `clean`: очищення корпусу.

Кроки для кожного документа:
 1. нормалізація кодування: Unicode NFC, прибирання керівних символів,
    заміна нерозривних та інших «екзотичних» пробілів;
 2. видалення HTML (теги <ref>…</ref> разом із вмістом, решта тегів — через
    beautifulsoup4) та HTML-сутностей;
 3. видалення службового хвоста: розділів References / Related pages / Other
    websites тощо (cleaning.tail_headings) та завершального блоку назв категорій;
 4. нормалізація пробілів і порожніх рядків;
 5. фільтрація документів коротших за cleaning.min_chars символів.

Вхід: paths.raw. Вихід: paths.clean, <artifacts_lab2>/cleaning_stats.json,
<artifacts_lab2>/manual_review_sample.md.

Запуск: rag ingest clean   |   python -m rag.ingest.clean
"""
import html
import json
import random
import re
import statistics
import unicodedata
import warnings

from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning

from rag.config import path_of

warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

TAG = re.compile(r"<[A-Za-z/][^>]*>")
ENTITY = re.compile(r"&(?:[a-zA-Z]+|#\d+);")
REF = re.compile(r"<ref\b[^>]*?(?:/>|>.*?</ref\s*>)", re.S | re.I)
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u200b\u200e\u200f\ufeff]")
SENT_END = (".", "!", "?", ":", ";", ",")


def normalize_encoding(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = CTRL.sub("", text)
    # будь-які пробільні символи Unicode (nbsp, thin space тощо), крім \n, -> звичайний пробіл
    return "".join(" " if (ch.isspace() and ch != "\n") else ch for ch in text)


def strip_html(text: str):
    """Повертає (текст без HTML, чи були HTML/сутності)."""
    had = bool(TAG.search(text)) or bool(ENTITY.search(text))
    if not had:
        return text, False
    text = REF.sub("", text)
    if TAG.search(text):
        text = BeautifulSoup(text, "html.parser").get_text()
    return html.unescape(text), True


def cut_tail(text: str, tail_headings):
    """Відрізає службові розділи та завершальний блок назв категорій. Повертає (текст, чи відрізано)."""
    headings = {h.lower() for h in tail_headings}
    lines = text.split("\n")
    cut = False
    for i, ln in enumerate(lines):
        if ln.strip().lower() in headings:
            lines, cut = lines[:i], True
            break
    text = "\n".join(lines).rstrip()
    # завершальний абзац з лише коротких рядків без розділових знаків — назви категорій
    paras = re.split(r"\n\s*\n", text)
    if len(paras) > 1:
        last = [l.strip() for l in paras[-1].split("\n") if l.strip()]
        if last and all(len(l.split()) <= 4 and not l.endswith(SENT_END) for l in last):
            paras, cut = paras[:-1], True
    return "\n\n".join(paras), cut


def normalize_ws(text: str) -> str:
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" ?\n ?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_text(text: str, tail_headings):
    """Повний ланцюжок очищення одного тексту. Повертає (текст, {'html': bool, 'tail': bool})."""
    flags = {}
    text = normalize_encoding(text)
    text, flags["html"] = strip_html(text)
    text, flags["tail"] = cut_tail(text, tail_headings)
    return normalize_ws(text), flags


def run(cfg: dict) -> None:
    c = cfg["cleaning"]
    min_chars = c["min_chars"]
    raw_path, clean_path = path_of(cfg, "raw"), path_of(cfg, "clean")
    art = path_of(cfg, "artifacts_lab2")

    rows = [json.loads(l) for l in raw_path.open(encoding="utf-8")]
    kept, dropped, n_html, n_tail = [], [], 0, 0
    for r in rows:
        text, flags = clean_text(r["text"], c["tail_headings"])
        n_html += flags["html"]
        n_tail += flags["tail"]
        rec = dict(id=r["id"], url=r["url"], title=r["title"], text=text)
        (kept if len(text) >= min_chars else dropped).append(rec)

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    with clean_path.open("w", encoding="utf-8") as f:
        for rec in kept:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    lens = [len(r["text"]) for r in kept]
    words = [len(r["text"].split()) for r in kept]
    art.mkdir(parents=True, exist_ok=True)
    stats = dict(
        raw_docs=len(rows), kept_docs=len(kept), dropped_short=len(dropped),
        dropped_titles=[d["title"] for d in dropped],
        docs_with_html_or_entities=n_html, docs_with_tail_removed=n_tail,
        chars_before_total=sum(len(r["text"]) for r in rows), chars_after_total=sum(lens),
        median_chars=int(statistics.median(lens)), mean_chars=int(statistics.mean(lens)),
        median_words=int(statistics.median(words)), mean_words=int(statistics.mean(words)),
        under_300=sum(l < 300 for l in lens), under_500=sum(l < 500 for l in lens),
        min_chars_threshold=min_chars,
    )
    (art / "cleaning_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")

    # вибірка для ручного огляду (до / після)
    seed, k = c["review_seed"], c["review_sample_size"]
    raw_by_id = {r["id"]: r for r in rows}
    md = [f"# Ручний огляд {k} випадкових документів (seed={seed})\n"]
    for i, rec in enumerate(random.Random(seed).sample(kept, k), 1):
        raw = raw_by_id[rec["id"]]["text"]
        md.append(f"## {i}. {rec['title']} (id {rec['id']})\n")
        md.append(f"Довжина: до очищення {len(raw)} символів, після {len(rec['text'])}.\n")
        md.append("**Початок після очищення:**\n\n```\n" + rec["text"][:350] + "\n```\n")
        md.append("**Кінець до очищення:**\n\n```\n" + raw[-250:] + "\n```\n")
        md.append("**Кінець після очищення:**\n\n```\n" + rec["text"][-250:] + "\n```\n")
    (art / "manual_review_sample.md").write_text("\n".join(md), encoding="utf-8")
    print(f"  було {len(rows)}; залишилось {len(kept)}; відкинуто коротких {len(dropped)}; "
          f"HTML у {n_html}; хвіст відрізано у {n_tail}")


if __name__ == "__main__":
    from rag.cli import stage_main
    stage_main("ingest", "clean")
