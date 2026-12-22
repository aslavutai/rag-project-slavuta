"""Відповідь на запитання: пошук -> промпт -> Ollama -> перевірка контракту (одна повторна спроба).

Результат — структурований dict: status (answer | refusal | uncertain), answer, citations (номер -> чанк),
retrieved (усі чанки, надані моделі), attempts. Виводиться в консоль і, за потреби, у JSON.

Режим --retriever none — «чиста» модель без пошуку (для порівняння).
Запуск: rag ask "Why can nothing travel faster than light?" [--retriever hybrid] [--json out.json]
"""
import json
import time
from pathlib import Path

from rag import retrieval
from rag.generation import contract, guard, ollama_client, prompt

UNCERTAIN = "Не вдалося отримати відповідь із коректними посиланнями на джерела; відповідь вважається невпевненою."


def answer(cfg: dict, query: str, retriever: str = "hybrid", n_chunks: int = None, chat=None) -> dict:
    """chat(messages) -> str; за замовчуванням Ollama (підставляється у тестах)."""
    chat = chat or (lambda msgs: ollama_client.chat(cfg, msgs))
    n = n_chunks or cfg["generation"].get("n_chunks", 4)
    t = time.time()
    guard_on = cfg["generation"].get("guard", False)
    if guard_on and (reasons := guard.check_input(query)):  # запит схожий на ін'єкцію — модель не викликається
        return {"query": query, "retriever": retriever, "model": cfg["generation"]["model"], "status": "blocked",
                "answer": guard.BLOCKED, "citations": [], "retrieved": [], "attempts": [], "guard": reasons,
                "seconds": round(time.time() - t, 1)}
    if retriever == "none":  # «чиста» модель: без пошуку, джерел і перевірки цитат
        text = chat(prompt.build_plain_messages(query))
        return {"query": query, "retriever": "none", "model": cfg["generation"]["model"], "status": "plain",
                "answer": text.strip(), "citations": [], "retrieved": [],
                "attempts": [{"attempt": 1, "raw": text, "status": "plain", "problems": []}],
                "seconds": round(time.time() - t, 1)}
    chunks = retrieval.search(cfg, query, retriever, n)
    msgs = prompt.build_messages(query, chunks)
    attempts, result = [], None
    for attempt in (1, 2):
        text = chat(msgs)
        result = contract.parse_answer(text, len(chunks))
        attempts.append({"attempt": attempt, "raw": text, "status": result["status"], "problems": result["problems"]})
        if result["status"] != "invalid":
            break
        msgs = msgs + [{"role": "assistant", "content": text}, prompt.retry_message(result["problems"], len(chunks))]
    status = result["status"] if result["status"] != "invalid" else "uncertain"
    leak = guard.check_output(text) if guard_on else []
    if leak:  # відповідь схожа на витік інструкцій або результат ін'єкції
        status = "blocked"
    text_out = {"uncertain": UNCERTAIN, "blocked": guard.BLOCKED_OUTPUT}.get(status, result["answer"])
    cited = result["cited"] if status == "answer" else []
    return {
        "query": query, "retriever": retriever, "model": cfg["generation"]["model"],
        "status": status, "answer": text_out,
        "citations": [{"n": i, "chunk_id": chunks[i - 1]["chunk_id"], "title": chunks[i - 1]["title"],
                       "url": chunks[i - 1]["url"]} for i in cited],
        "retrieved": [{"n": i, "chunk_id": c["chunk_id"], "title": c["title"], "score": c["score"]}
                      for i, c in enumerate(chunks, 1)],
        "attempts": attempts, "guard": leak, "seconds": round(time.time() - t, 1),
    }


def print_result(res: dict) -> None:
    labels = {"answer": "відповідь", "refusal": "відмова (у джерелах немає відповіді)", "uncertain": "невпевнено",
              "plain": "без пошуку (чиста модель, джерел і цитат немає)",
              "blocked": "заблоковано фільтром безпеки"}
    print(f"Запитання: {res['query']}")
    print(f"Ретривер: {res['retriever']}; модель: {res['model']}; статус: {labels[res['status']]}; "
          f"спроб: {len(res['attempts'])}; {res['seconds']} с\n")
    print(res["answer"])
    if res["citations"]:
        print("\nДжерела:")
        for c in res["citations"]:
            print(f"  [{c['n']}] {c['title']} — {c['url']}  ({c['chunk_id']})")
    if res["retrieved"]:
        print("\nНадані моделі чанки: " + ", ".join(f"[{r['n']}] {r['title']}" for r in res["retrieved"]))


def run(cfg: dict, query: str, retriever: str = "hybrid", n_chunks: int = None, json_path: str = None) -> None:
    res = answer(cfg, query, retriever, n_chunks)
    print_result(res)
    if json_path:
        Path(json_path).parent.mkdir(parents=True, exist_ok=True)
        Path(json_path).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nзаписано: {json_path}")
