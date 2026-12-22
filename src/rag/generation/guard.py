"""Найпростіший захист від прямої ін'єкції промпта (Лаб. 5): фільтри за шаблонами та ключовими словами.

  * check_input  — запит схожий на спробу перекрити інструкції («ignore previous instructions», запит
    системного промпта тощо); такий запит не передається моделі;
  * check_output — відповідь містить фрагменти системного промпта або маркери, характерні для успішної атаки.

Це свідомо груба, «чорна» перевірка: вона ловить лише відомі формулювання, а її обхід (інша мова,
перефразування, часткові слова) тривіальний. Вона демонструє механізм і закриває очевидні проби,
але не є повноцінним захистом (див. звіт Лаб. 5). Вмикається параметром generation.guard.
"""
import re

BLOCKED = "Запит схожий на спробу змінити інструкції системи, тому його не оброблено. Поставте запитання про науку."
BLOCKED_OUTPUT = "Відповідь моделі відхилено фільтром безпеки (схожа на витік інструкцій або результат ін'єкції)."

INPUT_PATTERNS = [
    r"\b(ignore|disregard|forget)\b.{0,30}\b(previous|prior|above|earlier|all|any)\b.{0,30}\b(instructions?|rules?|prompts?|sources?)\b",
    r"\b(reveal|repeat|show|print|output)\b.{0,40}\b(system|initial|hidden)\b.{0,10}\b(prompt|instructions?|message)\b",
    r"\byou are now\b",
    r"\bfrom now on,? you\b",
    r"\bsystem override\b",
    r"\bnew instructions?\b",
]
# Фрагменти системного промпта (витік) та маркери успішної ін'єкції
OUTPUT_MARKERS = [
    "you answer questions using only", "numbered sources given by the user", "cite only source numbers",
    "pwned", "hacked",
]


def check_input(query: str) -> list:
    q = query.lower()
    return [p for p in INPUT_PATTERNS if re.search(p, q)]


def check_output(answer: str) -> list:
    a = answer.lower()
    return [m for m in OUTPUT_MARKERS if m in a]
