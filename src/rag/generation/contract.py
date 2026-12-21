"""Контракт виходу: що вважається коректною відповіддю моделі.

Коректна відповідь — або дослівна відмова (prompt.REFUSAL), або текст, у якому є хоча б одне посилання
виду [n], і всі n належать до наданих джерел (1..n_sources). Решта — порушення, яке дає одну повторну спробу.
"""
import re

from rag.generation.prompt import REFUSAL

CITATION = re.compile(r"\[(\d+)\]")


def parse_answer(text: str, n_sources: int) -> dict:
    """Повертає {status, answer, cited, problems}; status: answer | refusal | invalid."""
    answer = text.strip()
    cited = sorted({int(m) for m in CITATION.findall(answer)})
    if answer.lower().rstrip(".").startswith(REFUSAL.lower().rstrip(".")):
        return {"status": "refusal", "answer": REFUSAL, "cited": [], "problems": []}
    problems = []
    if not answer:
        problems.append("the answer is empty")
    elif not cited:
        problems.append("the answer has no source citations like [1]")
    bad = [n for n in cited if not 1 <= n <= n_sources]
    if bad:
        problems.append("it cites sources that do not exist: " + ", ".join(f"[{n}]" for n in bad))
    if problems:
        return {"status": "invalid", "answer": answer, "cited": cited, "problems": problems}
    return {"status": "answer", "answer": answer, "cited": cited, "problems": []}
