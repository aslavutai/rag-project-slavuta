"""Промпт для генерації: пронумеровані джерела (чанки) + запитання + правила цитування та відмови."""

REFUSAL = "I cannot answer this from the provided sources."

SYSTEM = f"""You answer questions using ONLY the numbered sources given by the user.
Rules:
1. Use only facts that are written in the sources. Do not use outside knowledge.
2. After each statement, write the number of the source in square brackets, for example [1] or [2][3].
3. Cite only source numbers that exist in the list.
4. If the sources do not contain the answer, reply with exactly this sentence and nothing else: {REFUSAL}
5. Be concise: at most four sentences."""


def build_messages(query: str, chunks: list) -> list:
    """chunks — результати пошуку (dict з title, text); номер джерела = позиція + 1."""
    blocks = [f"[{i}] {c['title']}\n{' '.join(c['text'].split())}" for i, c in enumerate(chunks, 1)]
    user = "Sources:\n\n" + "\n\n".join(blocks) + f"\n\nQuestion: {query}\nAnswer:"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


PLAIN_SYSTEM = "Answer the question concisely: at most four sentences."


def build_plain_messages(query: str) -> list:
    """Режим без пошуку (--retriever none): «чиста» модель без джерел, для порівняння з RAG."""
    return [{"role": "system", "content": PLAIN_SYSTEM}, {"role": "user", "content": query}]


def retry_message(problems: list, n_sources: int) -> dict:
    """Додаткове повідомлення для повторної спроби після порушення формату."""
    return {"role": "user", "content": (
        f"Your answer did not follow the rules: {'; '.join(problems)}. "
        f"Write the answer again. Cite only source numbers from 1 to {n_sources} in the form [n]. "
        f"If the sources do not contain the answer, reply exactly: {REFUSAL}")}
