"""Стадія `gold`: наскрізне оцінювання RAG-системи на золотому наборі tests/gold-set.jsonl (Лаб. 5).

Для кожного запиту запускається повна система (пошук -> промпт -> Ollama -> контракт). Метрики:
  * Recall@5 ретривера — на запитах із релевантними чанками (single, complex); для complex додатково
    «усі релевантні чанки в top-5»;
  * частка відповідей із валідними цитатами — серед запитів, на які система відповіла (не відмовилась):
    контракт виконано з першої спроби / після повтору / не виконано («невпевнено»);
  * частка коректних відмов — серед negative-запитів; а також хибні відмови на запитах, відповідь на які є.
Додатково: чи цитовано хоча б один релевантний чанк і чи містить відповідь ключові терміни (key_terms).

Результати кешуються по запитах у <artifacts_lab5>/gold_run.json, тому перерваний прогін продовжується.
Запуск: rag gold [--retriever hybrid] [--fresh]
"""
import json

from rag import retrieval
from rag.config import path_of
from rag.generation import ask

TOP = 5


def load_gold(cfg: dict) -> list:
    with (path_of(cfg, "gold_set")).open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def run_one(cfg: dict, item: dict, retriever: str) -> dict:
    """Один запуск системи на запиті золотого набору; повертає запис для gold_run.json."""
    top = [h["chunk_id"] for h in retrieval.search(cfg, item["query"], retriever, TOP)]
    res = ask.answer(cfg, item["query"], retriever)
    return {"id": item["id"], "type": item["type"], "query": item["query"], "top5": top,
            "status": res["status"], "answer": res["answer"],
            "cited": [c["chunk_id"] for c in res["citations"]],
            "given": [r["chunk_id"] for r in res["retrieved"]],
            "attempts": len(res["attempts"]), "first_try_ok": res["attempts"][0]["status"] != "invalid",
            "raw": [a["raw"] for a in res["attempts"]], "seconds": res["seconds"]}


def metrics(items: list, runs: list) -> dict:
    by_id = {r["id"]: r for r in runs}
    pos = [(it, by_id[it["id"]]) for it in items if it["relevant_chunk_ids"] and it["id"] in by_id]
    neg = [(it, by_id[it["id"]]) for it in items if it["type"] == "negative" and it["id"] in by_id]
    answered = [(it, r) for it, r in pos if r["status"] != "refusal"]
    out = {"n_queries": len(by_id), "n_positive": len(pos), "n_negative": len(neg)}

    def frac(a, b):
        return a / b if b else None

    hit = lambda it, r: bool(set(it["relevant_chunk_ids"]) & set(r["top5"]))  # noqa: E731
    out["recall@5"] = frac(sum(hit(it, r) for it, r in pos), len(pos))
    for t in ("single", "complex"):
        sub = [(it, r) for it, r in pos if it["type"] == t]
        out[f"recall@5_{t}"] = frac(sum(hit(it, r) for it, r in sub), len(sub))
    cx = [(it, r) for it, r in pos if it["type"] == "complex"]
    out["recall@5_complex_all_chunks"] = frac(sum(set(it["relevant_chunk_ids"]) <= set(r["top5"]) for it, r in cx), len(cx))
    out["answered"] = len(answered)
    out["valid_citations_first_try"] = frac(sum(r["status"] == "answer" and r["first_try_ok"] for _, r in answered), len(answered))
    out["valid_citations_final"] = frac(sum(r["status"] == "answer" for _, r in answered), len(answered))
    out["uncertain"] = sum(r["status"] == "uncertain" for _, r in answered)
    out["correct_refusals"] = frac(sum(r["status"] == "refusal" for _, r in neg), len(neg))
    out["false_refusals"] = frac(sum(r["status"] == "refusal" for _, r in pos), len(pos))
    ok = [(it, r) for it, r in answered if r["status"] == "answer"]
    out["cites_relevant_chunk"] = frac(sum(bool(set(it["relevant_chunk_ids"]) & set(r["cited"])) for it, r in ok), len(ok))
    out["key_terms_all"] = frac(sum(all(k.lower() in r["answer"].lower() for k in it["key_terms"]) for it, r in ok), len(ok))
    return out


def run(cfg: dict, retriever: str = "hybrid", fresh: bool = False) -> None:
    items = load_gold(cfg)
    out = path_of(cfg, "artifacts_lab5") / "gold_run.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    runs = []
    if out.exists() and not fresh:
        prev = json.loads(out.read_text(encoding="utf-8"))
        if prev.get("retriever") == retriever:
            runs = prev["runs"]
    done = {r["id"] for r in runs}
    print(f"  запитів у наборі: {len(items)}, уже виконано: {len(done)}, ретривер: {retriever}", flush=True)
    for it in items:
        if it["id"] in done:
            continue
        r = run_one(cfg, it, retriever)
        runs.append(r)
        print(f"  {it['id']} [{it['type']:8s}] {r['status']:9s} {r['seconds']:5.1f} с  {it['query']}", flush=True)
        out.write_text(json.dumps({"retriever": retriever, "runs": runs}, ensure_ascii=False, indent=1), encoding="utf-8")
    m = metrics(items, runs)
    out.write_text(json.dumps({"retriever": retriever, "runs": runs, "metrics": m}, ensure_ascii=False, indent=1), encoding="utf-8")
    pct = lambda x: "—" if x is None else f"{x:.0%}"  # noqa: E731
    print(f"\n  Recall@5 ретривера: {pct(m['recall@5'])} (single {pct(m['recall@5_single'])}, complex {pct(m['recall@5_complex'])}; "
          f"усі чанки complex у top-5: {pct(m['recall@5_complex_all_chunks'])})")
    print(f"  Валідні цитати серед відповідей ({m['answered']}): з першої спроби {pct(m['valid_citations_first_try'])}, "
          f"після повтору {pct(m['valid_citations_final'])}, невпевнено: {m['uncertain']}")
    print(f"  Коректні відмови на негативних: {pct(m['correct_refusals'])}; хибні відмови на запитах із відповіддю: {pct(m['false_refusals'])}")
    print(f"  Цитовано релевантний чанк: {pct(m['cites_relevant_chunk'])}; відповідь містить усі ключові терміни: {pct(m['key_terms_all'])}")
    print(f"\n  записано: {out}")
