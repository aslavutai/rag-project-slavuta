"""Єдина консольна точка входу: команда `rag`.

Кожна стадія конвеєра запускається окремо, коли потрібно:

  rag ingest select      # відібрати заголовки за категоріями Simple Wikipedia (мережа, повільно)
  rag ingest download    # завантажити тексти відібраних статей з Hugging Face
  rag ingest clean       # очистити тексти
  rag ingest chunk       # розбити на чанки
  rag ingest all         # download + clean + chunk (за наявного відбору)
  rag index              # ембединги чанків -> векторний індекс Chroma (Лаб. 3)
  rag search "запит"     # top-k найближчих чанків для запиту (Лаб. 3)
  rag eval               # Recall@5/@10 на tests/eval-set.jsonl та експерименти з параметрами (Лаб. 3)
  rag status             # показати, які артефакти стадій уже існують

Те саме без встановлення пакета: `python -m rag.ingest.clean`, `python -m rag.ingest chunk`.
Нові стадії (embeddings, retrieval, ask, eval) підключаються додаванням запису в STAGES.
"""
import argparse
import importlib
import sys
import time

from rag.config import ROOT, load_config, path_of

# група -> {стадія: "модуль:функція"}; усі стадії мають сигнатуру run(cfg)
STAGES = {
    "ingest": {
        "select": "rag.ingest.select_subset:run",
        "download": "rag.ingest.download:run",
        "clean": "rag.ingest.clean:run",
        "chunk": "rag.ingest.chunk:run",
    },
    "index": {"index": "rag.embeddings.index:run"},
    "eval": {"eval": "rag.evaluation.recall:run"},
    "compare": {"compare": "rag.evaluation.retrievers:run"},
}
ALL = {"ingest": ["download", "clean", "chunk"]}


def _utf8_stdout() -> None:
    """Українські повідомлення не мають падати в консолі/перенаправленні з cp1252."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


def run_stage(group: str, stage: str, cfg: dict) -> None:
    mod, func = STAGES[group][stage].split(":")
    t = time.time()
    print(f"> {group} {stage}", flush=True)
    getattr(importlib.import_module(mod), func)(cfg)
    print(f"ok {group} {stage} ({time.time() - t:.1f} с)", flush=True)


def stage_main(group: str, stage: str, argv=None) -> None:
    """Для запуску окремого модуля: python -m rag.ingest.clean [--config файл]."""
    p = argparse.ArgumentParser(prog=f"python -m rag.{group}.{stage}")
    p.add_argument("--config", help="шлях до YAML-конфігурації (типово config/config.yaml)")
    args = p.parse_args(argv)
    _utf8_stdout()
    run_stage(group, stage, load_config(args.config))


def status(cfg: dict) -> None:
    items = [("selection", "відбір"), ("raw", "завантажено"), ("clean", "очищено"), ("chunks", "чанки")]
    for key, label in items:
        p = path_of(cfg, key)
        if p.exists():
            n = sum(1 for _ in p.open(encoding="utf-8"))
            print(f"  [+] {label:12s} {p.relative_to(ROOT)}  ({p.stat().st_size / 1024:.0f} КБ, {n} рядків)")
        else:
            print(f"  [ ] {label:12s} {p.relative_to(ROOT)}  — ще не створено")
    from rag.embeddings.store import chroma_path
    ch = chroma_path(cfg)
    print(f"  [{'+' if (ch / 'chroma.sqlite3').exists() else ' '}] {'індекс':12s} {ch}" + ("" if (ch / "chroma.sqlite3").exists() else "  — ще не створено"))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="rag", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="шлях до YAML-конфігурації (типово config/config.yaml)")
    sub = p.add_subparsers(dest="group", required=True, metavar="група")
    ing = sub.add_parser("ingest", help="отримання, очищення та чанкування корпусу (Лаб. 2)")
    ing.add_argument("stage", choices=[*STAGES["ingest"], "all"])
    sub.add_parser("index", help="побудувати векторний індекс над чанками (Лаб. 3)")
    se = sub.add_parser("search", help="знайти top-k чанків за запитом (Лаб. 3–4)")
    se.add_argument("query")
    se.add_argument("--retriever", choices=["dense", "bm25", "hybrid"], default="dense",
                    help="dense (Лаб. 3, типово), bm25 або hybrid = dense + BM25 через RRF (Лаб. 4)")
    se.add_argument("-k", type=int, help="скільки результатів (типово retrieval.top_k)")
    sub.add_parser("eval", help="виміряти Recall@5/@10 і порівняти параметри пошуку (Лаб. 3)")
    ak = sub.add_parser("ask", help="відповісти на запитання за знайденими чанками з цитуванням (Лаб. 4)")
    ak.add_argument("query")
    ak.add_argument("--retriever", choices=["dense", "bm25", "hybrid", "none"], default="hybrid",
                    help="none — чиста модель без пошуку й джерел (для порівняння з RAG)")
    ak.add_argument("-n", type=int, help="скільки чанків передати моделі (типово generation.n_chunks)")
    ak.add_argument("--json", help="додатково записати структурований результат у цей JSON-файл")
    gd = sub.add_parser("gold", help="наскрізне оцінювання на золотому наборі tests/gold-set.jsonl (Лаб. 5)")
    gd.add_argument("--retriever", choices=["dense", "bm25", "hybrid"], default="hybrid")
    gd.add_argument("--fresh", action="store_true", help="не використовувати кеш попереднього прогону")
    sub.add_parser("metamorphic", help="метаморфні тести: інваріантність до перефразування запитів (Лаб. 5)")
    sub.add_parser("compare", help="порівняти dense / bm25 / hybrid на оцінювальному наборі (Лаб. 4)")
    sub.add_parser("status", help="показати наявні артефакти стадій")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    _utf8_stdout()
    cfg = load_config(args.config)
    if args.group == "status":
        status(cfg)
        return 0
    if args.group == "search":
        from rag import retrieval
        retrieval.run(cfg, args.query, args.retriever, args.k)
        return 0
    if args.group == "ask":
        from rag.generation import ask
        ask.run(cfg, args.query, args.retriever, args.n, args.json)
        return 0
    if args.group == "gold":
        from rag.evaluation import gold
        gold.run(cfg, args.retriever, args.fresh)
        return 0
    if args.group == "metamorphic":
        from rag.evaluation import metamorphic
        metamorphic.run(cfg)
        return 0
    if args.group in ("index", "eval", "compare"):
        run_stage(args.group, args.group, cfg)
        return 0
    stages = ALL[args.group] if args.stage == "all" else [args.stage]
    for st in stages:
        run_stage(args.group, st, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
