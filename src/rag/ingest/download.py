"""Стадія `download`: завантаження текстів відібраних статей.

Стрімить датасет з Hugging Face (corpus.hf_dataset / hf_config) і зберігає лише
статті зі списку paths.selection.
Вхід: paths.selection. Вихід: paths.raw та <artifacts_lab2>/missing_titles.txt.

Запуск: rag ingest download   |   python -m rag.ingest.download
"""
import json

from rag.config import path_of


def run(cfg: dict) -> None:
    from datasets import load_dataset  # імпорт тут, щоб тести не вимагали datasets

    corpus = cfg["corpus"]
    titles = set(path_of(cfg, "selection").read_text(encoding="utf-8").splitlines())
    out = path_of(cfg, "raw")
    out.parent.mkdir(parents=True, exist_ok=True)

    ds = load_dataset(corpus["hf_dataset"], corpus["hf_config"], split="train", streaming=True)
    found, seen = set(), 0
    with out.open("w", encoding="utf-8") as f:
        for row in ds:
            seen += 1
            if row["title"] in titles:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                found.add(row["title"])
            if seen % 50000 == 0:
                print(f"  переглянуто {seen}, знайдено {len(found)}", flush=True)

    missing = sorted(titles - found)
    art = path_of(cfg, "artifacts_lab2")
    art.mkdir(parents=True, exist_ok=True)
    (art / "missing_titles.txt").write_text("\n".join(missing) + "\n", encoding="utf-8")
    print(f"  переглянуто {seen}; у списку {len(titles)}; знайдено {len(found)}; відсутні: {len(missing)}")


if __name__ == "__main__":
    from rag.cli import stage_main
    stage_main("ingest", "download")
