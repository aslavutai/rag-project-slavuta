"""Стадія `metamorphic`: метаморфні тести інваріантності до перефразування запиту (Лаб. 5).

Метаморфне відношення: перефразування не змінює змісту запиту, тож результати мають бути близькими.
Для кожного запиту з tests/paraphrases.jsonl (оригінал + 2 перефразування) порівнюються:
  1. Recall@5: влучання релевантного чанка в top-5 для оригіналу та перефразувань;
  2. перетин top-5 (коефіцієнт Жаккара) між оригіналом і перефразуванням;
  3. перетин множин цитованих чанків (Жаккар) і збіг статусу (відповідь / відмова).
Результати оригіналів беруться з gold_run.json (стадія `rag gold`), перефразувань — запускаються
і кешуються в <artifacts_lab5>/metamorphic_run.json.

Запуск: rag metamorphic
"""
import json

from rag import retrieval
from rag.config import ROOT, path_of
from rag.evaluation.gold import TOP, load_gold
from rag.generation import ask


def jaccard(a, b) -> float:
    a, b = set(a), set(b)
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def load_paraphrases() -> list:
    with (ROOT / "tests" / "paraphrases.jsonl").open(encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def compare(gold: dict, orig: dict, para_runs: list) -> dict:
    """gold — запис золотого набору, orig — прогін оригіналу, para_runs — прогони перефразувань одного запиту."""
    rel = set(gold["relevant_chunk_ids"])
    rows = []
    for p in para_runs:
        rows.append({
            "hit_orig": bool(rel & set(orig["top5"])), "hit_para": bool(rel & set(p["top5"])),
            "top5_jaccard": jaccard(orig["top5"], p["top5"]),
            "cited_jaccard": jaccard(orig["cited"], p["cited"]) if orig["status"] == "answer" and p["status"] == "answer" else None,
            "same_status": orig["status"] == p["status"],
        })
    return {"id": gold["id"], "pairs": rows}


def summarize(results: list) -> dict:
    pairs = [r for res in results for r in res["pairs"]]
    n = len(pairs)
    cj = [r["cited_jaccard"] for r in pairs if r["cited_jaccard"] is not None]
    return {
        "queries": len(results), "pairs": n,
        "recall@5_original": sum(r["hit_orig"] for r in pairs) / n,
        "recall@5_paraphrase": sum(r["hit_para"] for r in pairs) / n,
        "recall_same_outcome": sum(r["hit_orig"] == r["hit_para"] for r in pairs) / n,
        "top5_jaccard_mean": sum(r["top5_jaccard"] for r in pairs) / n,
        "cited_jaccard_mean": sum(cj) / len(cj) if cj else None, "cited_pairs": len(cj),
        "cited_identical": sum(1 for x in cj if x == 1.0) / len(cj) if cj else None,
        "same_status": sum(r["same_status"] for r in pairs) / n,
    }


def run(cfg: dict, retriever: str = "hybrid") -> None:
    art = path_of(cfg, "artifacts_lab5")
    gold_run = json.loads((art / "gold_run.json").read_text(encoding="utf-8"))
    if gold_run.get("retriever") != retriever:
        raise SystemExit("gold_run.json зроблено для іншого ретривера; спочатку виконайте: rag gold")
    orig = {r["id"]: r for r in gold_run["runs"]}
    gold = {g["id"]: g for g in load_gold(cfg)}
    out = art / "metamorphic_run.json"
    cache = json.loads(out.read_text(encoding="utf-8"))["paraphrase_runs"] if out.exists() else {}

    results = []
    for item in load_paraphrases():
        runs = []
        for k, q in enumerate(item["paraphrases"], 1):
            key = f"{item['id']}.p{k}"
            if key not in cache:
                top = [h["chunk_id"] for h in retrieval.search(cfg, q, retriever, TOP)]
                res = ask.answer(cfg, q, retriever)
                cache[key] = {"query": q, "top5": top, "status": res["status"], "answer": res["answer"],
                              "cited": [c["chunk_id"] for c in res["citations"]], "seconds": res["seconds"]}
                print(f"  {key} {res['status']:8s} {res['seconds']:5.1f} с  {q}", flush=True)
                out.write_text(json.dumps({"paraphrase_runs": cache}, ensure_ascii=False, indent=1), encoding="utf-8")
            runs.append(cache[key])
        results.append(compare(gold[item["id"]], orig[item["id"]], runs))

    s = summarize(results)
    out.write_text(json.dumps({"paraphrase_runs": cache, "results": results, "summary": s}, ensure_ascii=False, indent=1), encoding="utf-8")
    pct = lambda x: "—" if x is None else f"{x:.0%}"  # noqa: E731
    print(f"\n  Запитів {s['queries']}, пар «оригінал — перефразування» {s['pairs']}")
    print(f"  Recall@5: оригінали {pct(s['recall@5_original'])}, перефразування {pct(s['recall@5_paraphrase'])}; "
          f"однаковий результат у {pct(s['recall_same_outcome'])} пар")
    print(f"  Перетин top-5 (Жаккар), середнє: {s['top5_jaccard_mean']:.2f}")
    cj = "—" if s["cited_jaccard_mean"] is None else f"{s['cited_jaccard_mean']:.2f}"
    print(f"  Перетин цитованих чанків (Жаккар), середнє: {cj} (пар із двома відповідями: {s['cited_pairs']}); "
          f"збіг цитованих множин у {pct(s['cited_identical'])}")
    print(f"  Збіг статусу (відповідь/відмова): {pct(s['same_status'])}")
    print(f"\n  записано: {out}")
