# rag-project-slavuta

RAG-система (Retrieval-Augmented Generation) — **помічник з пояснення наукових понять**.
Користувач ставить англійською запитання на кшталт *«Why is the sky blue?»*, система знаходить
релевантні уривки в корпусі Simple English Wikipedia (тематика «природничі науки») і формує коротку
відповідь із посиланнями на джерела; якщо відповіді в корпусі немає, вона відмовляється.
Навчальний проєкт з дисципліни «Технології розробки гібридних систем штучного інтелекту» (ХНУРЕ).
Повний опис сценарію — [reports/lab-1/scenario.md](reports/lab-1/scenario.md).

## Стан

| Лабораторна | Що зроблено | Тег | Де |
|---|---|---|---|
| 1. Проєктування | сценарій, корпус, стек, архітектура | `lab-1` | [reports/lab-1/](reports/lab-1/) |
| 2. Збір даних | відбір, завантаження, очищення, чанкування, data card | `lab-2` | [reports/lab-2/](reports/lab-2/), `src/rag/ingest/` |
| 3. Ембединги | векторний індекс, Recall@k | — | `src/rag/embeddings/` (заплановано) |
| 4. Пошук і генерація | dense + BM25 + RRF, Ollama, цитати | — | `src/rag/retrieval/`, `src/rag/generation/` (заплановано) |
| 5. Тестування | gold-set, поведінкові й метаморфні тести | — | `src/rag/evaluation/` (заплановано) |

## Архітектура

![Архітектурна діаграма](reports/lab-1/architecture.svg)

Опис компонентів — [reports/lab-1/architecture.md](reports/lab-1/architecture.md).

## Стек (безкоштовний, локальний)

Python 3.9+ · Chroma · `BAAI/bge-small-en-v1.5` (sentence-transformers) · `rank_bm25` ·
Llama 3.2 3B через Ollama · корпус `wikimedia/wikipedia` `20231101.simple` (CC BY-SA 3.0 / GFDL).
Обґрунтування — [reports/lab-1/corpus-and-stack.md](reports/lab-1/corpus-and-stack.md).

## Встановлення

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

Для наступних лабораторних: `pip install -e ".[embeddings,retrieval,generation]"` та
[Ollama](https://ollama.com/download) з моделлю `ollama pull llama3.2:3b`.

> Якщо шлях до теки містить не-ASCII символи (кирилицю) і Python старіший за 3.10, `pip install -e` може
> зламати запуск Python. Тоді замість встановлення користуйтеся `rag.cmd` або `python -m rag` із
> `PYTHONPATH=src` (див. нижче): вони не потребують встановлення пакета.

## Запуск стадій конвеєра з консолі

Кожна стадія запускається окремо; вихід однієї — вхід наступної (шляхи в `config/config.yaml`).

```powershell
rag ingest select      # відібрати заголовки за категоріями (мережа, повільно; результат у git)
rag ingest download    # завантажити тексти відібраних статей з Hugging Face
rag ingest clean       # очистити: UTF-8, HTML, службовий хвіст, фільтр ≥ 100 символів
rag ingest chunk       # чанки по 300 слів із перекриттям 15%
rag ingest all         # download + clean + chunk
rag status             # які артефакти вже створено
```

Те саме без встановлення пакета:

```powershell
.\rag.cmd ingest clean                      # Windows
python -m rag.ingest.clean                  # окремий модуль (потрібен PYTHONPATH=src)
rag --config інший.yaml ingest chunk        # інша конфігурація
```

Допоміжні разові інструменти — у [scripts/](scripts/) (`corpus_preview.py`, `estimate_science_subset.py`,
`make_data_card.py`). Тести: `pytest`.

## Структура репозиторію

```
config/config.yaml     єдине джерело параметрів (шляхи, чанкування, моделі, пошук)
data/                  дані стадій (див. data/README.md); у git лише відбір заголовків і чанки
src/rag/
  cli.py, config.py    команда `rag`, завантаження конфігурації
  ingest/              select → download → clean → chunk                       (Лаб. 2)
  embeddings/          ембединги та векторний індекс                           (Лаб. 3)
  retrieval/           щільний пошук, BM25, злиття RRF                         (Лаб. 4)
  generation/          промпт, виклик LLM, перевірка цитат                     (Лаб. 4)
  evaluation/          метрики, gold-set, тести                                (Лаб. 3, 5)
scripts/               разові інструменти (огляд корпусу, генерація data card)
tests/                 автотести (pytest)
reports/lab-N/         те, що здається: звіт, data card; artifacts/ — статистика стадій
rag.cmd                запуск `rag` без встановлення пакета (Windows)
```
