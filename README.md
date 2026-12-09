# rag-project-slavuta

Навчальний наскрізний проєкт: RAG-система (Retrieval-Augmented Generation)
«Помічник з пояснення наукових понять» над підмножиною Simple English Wikipedia.
Дисципліна «Технології розробки гібридних систем штучного інтелекту», ХНУРЕ.

> Стан: **Лабораторна 1 (проєктування)**, тег `lab-1`. Реалізація — у Лабораторних 2–5.

## Сценарій

Студент першого курсу чи старшокласник ставить англійською запитання на
кшталт *«Why is the sky blue?»*. Система знаходить релевантні уривки з
тематичного корпусу «природничі науки» та формує коротку (3–6 речень)
відповідь із посиланнями на джерела. Якщо в корпусі немає відповіді, система
відмовляється відповідати. Повний опис — [reports/lab-1/scenario.md](reports/lab-1/scenario.md).

## Технологічний стек (усе безкоштовне, локальне)

| Рішення | Вибір |
|---|---|
| Мова програмування | Python 3.10+ |
| Векторне сховище | Chroma (локальний persistent-режим) |
| Модель ембедингів | `BAAI/bge-small-en-v1.5` (sentence-transformers, CPU) |
| Розріджений пошук | `rank_bm25` |
| Модель генерації | Llama 3.2 3B через Ollama |
| Корпус | `wikimedia/wikipedia`, конфігурація `20231101.simple` (CC BY-SA 3.0 / GFDL) |

Обґрунтування — [reports/lab-1/corpus-and-stack.md](reports/lab-1/corpus-and-stack.md).

## Архітектура

![Архітектурна діаграма](reports/lab-1/architecture.svg)

Опис компонентів — [reports/lab-1/architecture.md](reports/lab-1/architecture.md).

## Встановлення

1. Python 3.10+ і Git.
2. Віртуальне середовище та залежності:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Ollama (https://ollama.com/download), потім модель:

   ```powershell
   ollama pull llama3.2:3b
   ```

4. Перша перевірка корпусу (стрімить лише кілька сотень записів):

   ```powershell
   python src/ingest/corpus_preview.py 300
   ```

Модель `bge-small-en-v1.5` (~130 МБ) завантажиться автоматично під час першого
запуску коду з Лабораторної 3.

## Структура репозиторію

```
config/             параметри проєкту (config.yaml)
data/               корпус та індекси (не комітяться, див. .gitignore)
reports/lab-N/      звіти до лабораторних
src/ingest/         отримання, очищення та чанкування даних (Лаб. 2)
src/embeddings/     ембединги та векторний індекс (Лаб. 3)
src/retrieval/      щільний, BM25 та гібридний пошук (Лаб. 4)
src/generation/     промпт, виклик LLM, валідація цитат (Лаб. 4)
src/evaluation/     оцінювання та тести (Лаб. 3, 5)
tests/              оцінювальні набори та автотести
```
