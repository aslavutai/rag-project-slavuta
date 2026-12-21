"""Оцінка обсягу тематичної підмножини «природничі науки» у Simple English Wikipedia.

Для кожної кореневої категорії беремо її прямі підкатегорії і через
prop=categoryinfo дізнаємось, скільки статей містить кожна з них. Самі статті
не завантажуються (мало запитів до API). Результат — оцінка зверху, бо одна
стаття може входити в кілька категорій.

Разова робота Лаб. 1 (самодостатній скрипт, лише стандартна бібліотека); фільтр шумових
підкатегорій тут свідомо лишено у версії Лаб. 1, щоб відтворювати цифри зі звіту.
Остаточний відбір робить стадія `rag ingest select` (розширений фільтр із config.yaml).

Запуск: python scripts/estimate_science_subset.py  ->  reports/lab-1/artifacts/subset_estimate.json
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://simple.wikipedia.org/w/api.php"
UA = "rag-lab-student/1.0 (educational project)"
ROOTS = ["Physics", "Chemistry", "Astronomy", "Biology", "Geology", "Earth sciences"]
# підкатегорії, які майже напевно містять не поняття, а події/місця/людей/об'єкти
NOISE = re.compile(
    r"earthquake|disaster|station|asteroid|minor planet|people|scientist|"
    r"physicist|chemist|biologist|astronomer|geologist|stub|by country|"
    r"by year|nobel|awards|organi[sz]ations|universities|journals|books|films",
    re.I,
)


def api(**params):
    params.update(format="json", action="query")
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for _ in range(8):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                time.sleep(0.5)
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(min(int(e.headers.get("Retry-After", 30)) + 2, 90))
    raise RuntimeError("забагато 429")


def subcats(root):
    out, cont = [], {}
    while True:
        d = api(list="categorymembers", cmtitle=f"Category:{root}",
                cmtype="subcat", cmlimit=500, **cont)
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = d["continue"]


def info(titles):
    res = {}
    for i in range(0, len(titles), 50):
        d = api(prop="categoryinfo", titles="|".join(titles[i:i + 50]))
        for p in d["query"]["pages"].values():
            ci = p.get("categoryinfo", {})
            res[p["title"]] = ci.get("pages", 0)
    return res


report = {}
for root in ROOTS:
    subs = subcats(root)
    kept = [s for s in subs if not NOISE.search(s)]
    counts = info([f"Category:{root}"] + kept)
    root_pages = counts.pop(f"Category:{root}", 0)
    total = root_pages + sum(counts.values())
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    report[root] = dict(subcats_total=len(subs), subcats_kept=len(kept),
                        pages_in_root=root_pages, estimated_articles=total,
                        top_subcats=top)
    print(f"{root:15s} підкатегорій {len(subs):3d} -> {len(kept):3d} | "
          f"статей (оцінка) {total:5d} | топ: {top[:3]}", flush=True)

out = Path(__file__).resolve().parents[1] / "reports" / "lab-1" / "artifacts" / "subset_estimate.json"
out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print("Разом (верхня оцінка):", sum(v["estimated_articles"] for v in report.values()))
