"""Стадія `select`: відбір тематичної підмножини «природничі науки».

Для кожного кореня з config.corpus.roots беруться статті самого кореня та його
прямих підкатегорій (окрім шумових за corpus.noise_subcategory_pattern).
Вхід: мережа (API Simple Wikipedia).
Вихід: paths.selection (список заголовків) та <artifacts_lab2>/subset_stats.json.

Запуск: rag ingest select   |   python -m rag.ingest.select_subset
"""
import json
import re

from rag.config import path_of
from rag.ingest.wiki_api import members, subcats


def run(cfg: dict) -> None:
    corpus = cfg["corpus"]
    noise = re.compile(re.sub(r"\s+", "", corpus["noise_subcategory_pattern"]), re.I)
    bad_title = re.compile(corpus["bad_title_pattern"], re.I)

    by_title, stats = {}, {}
    for root in corpus["roots"]:
        subs = subcats(root)
        kept = [s for s in subs if not noise.search(s)]
        n_before, raw = len(by_title), 0
        for cat in [root, *kept]:
            arts = members(cat, "page")
            raw += len(arts)
            for t in arts:
                by_title.setdefault(t, []).append(f"{root}/{cat}")
        stats[root] = dict(subcats_total=len(subs), subcats_kept=len(kept),
                           dropped_subcats=sorted(set(subs) - set(kept)), raw_articles=raw,
                           new_unique=len(by_title) - n_before)
        print(f"  {root:15s} підкатегорій {len(subs):3d} -> {len(kept):3d} | статей {raw:5d} | "
              f"нових унікальних {len(by_title) - n_before:5d}", flush=True)

    titles = sorted(t for t in by_title if not bad_title.search(t))
    removed = sorted(set(by_title) - set(titles))
    sel = path_of(cfg, "selection")
    sel.parent.mkdir(parents=True, exist_ok=True)
    sel.write_text("\n".join(titles) + "\n", encoding="utf-8")

    out = path_of(cfg, "artifacts_lab2")
    out.mkdir(parents=True, exist_ok=True)
    summary = dict(roots=stats, unique_before_title_filter=len(by_title),
                   removed_by_title_filter=len(removed), final=len(titles),
                   removed_examples=removed[:40],
                   multi_category_articles=sum(1 for t in titles if len(by_title[t]) > 1))
    (out / "subset_stats.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  унікальних до фільтра: {len(by_title)}; видалено {len(removed)}; залишилось {len(titles)}")


if __name__ == "__main__":
    from rag.cli import stage_main
    stage_main("ingest", "select")
