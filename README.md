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
| 3. Ембединги | векторний індекс, пошук, Recall@k | `lab-3` | [reports/lab-3/](reports/lab-3/), `src/rag/embeddings/`, `src/rag/retrieval/dense.py`, `src/rag/evaluation/` |
| 4. Пошук і генерація | dense + BM25 + RRF, Ollama, цитати, контракт виходу | `lab-4` | [reports/lab-4/](reports/lab-4/), `src/rag/retrieval/`, `src/rag/generation/` |
| 5. Тестування | золотий набір, поведінкові й метаморфні тести, проби ін'єкції | `lab-5` | [reports/lab-5/](reports/lab-5/), `src/rag/evaluation/`, `tests/` |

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

Для Лаб. 3: `pip install -e ".[embeddings]"` (sentence-transformers, chromadb). Для наступних: `".[retrieval,generation]"` та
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

### Векторний індекс і пошук (Лаб. 3)

Потрібні пакети `sentence-transformers` та `chromadb`; чанки мають бути створені (`rag ingest chunk`).

```powershell
rag index                          # закодувати чанки (bge-small) і побудувати індекс Chroma з метаданими
rag search "what is an atom?"      # top-5 чанків з ідентифікаторами та оцінками подібності
rag search "why do we have tides?" -k 10
rag eval                           # Recall@5/@10 і MRR на tests/eval-set.jsonl; порівняння параметрів
```

Перший `rag index` завантажує ваги моделі (~130 МБ) і кодує 2 383 чанки (~3–4 хв на CPU). Параметри (модель,
префікс запиту, HNSW) — у розділах `embeddings` та `vector_store` файлу `config/config.yaml`. Індекс Chroma
не зберігається в git; його каталог — `vector_store.path`, а для шляхів із не-ASCII символами (Windows) —
`~/.rag-project/chroma` (або змінна `RAG_CHROMA_PATH`).

### Пошук і генерація (Лаб. 4)

Додатково потрібні `rank_bm25` та `ollama`, а також запущена [Ollama](https://ollama.com/) із моделлю `llama3.2:3b`
(`ollama pull llama3.2:3b`).

```powershell
rag search "who invented the telephone" --retriever bm25     # dense (типово) | bm25 | hybrid
rag search "why do we have tides?" --retriever hybrid -k 5   # dense + BM25, злиття RRF (k = 60)
rag ask "Why can nothing travel faster than light?"          # пошук -> Ollama -> відповідь із цитатами
rag ask "How is a neutron star formed?" --json out.json      # додатково записати структурований результат
rag ask "How does photosynthesis work?" --retriever none  # чиста модель без пошуку (для порівняння з RAG)
rag compare                                                  # Recall@5/@10 і MRR для dense / bm25 / hybrid
```

Модель, кількість чанків у промпті, температура та вікно контексту — розділ `generation` у `config/config.yaml`;
`k` для RRF і розмір пулу кандидатів — розділ `retrieval`. Відповідь має посилатися на джерела як `[n]`; контракт
(`generation/contract.py`) перевіряє, що номери існують, робить одну повторну спробу, інакше повертає «невпевнено».

### Тестування (Лаб. 5)

```powershell
rag gold                                   # золотий набір (38 запитів): Recall@5, валідні цитати, коректні відмови
rag metamorphic                            # інваріантність до перефразування (tests/paraphrases.jsonl)
pytest tests/test_behavior.py --run-llm    # поведінкові тести (MFT / INV / DIR), викликають Ollama
python scripts/run_injection_probes.py     # проби ін'єкції промпта без захисту й із захистом
```

Звичайний `pytest` пропускає тести з викликом моделі; з `--run-llm` вони виконуються (~1 хв). Прогін `rag gold`
займає 10–15 хв і кешується по запитах (`--fresh` — почати заново). Фільтри ін'єкцій — `generation/guard.py`
(`generation.guard` у конфігурації).

Допоміжні разові інструменти — у [scripts/](scripts/) (`corpus_preview.py`, `estimate_science_subset.py`,
`make_data_card.py`, `make_search_examples.py`, `make_lab4_examples.py`, `build_report_lab2.py`, `build_report_lab3.py`, `build_report_lab4.py`, `run_injection_probes.py`, `build_report_lab5.py`). Тести: `pytest`.

## Структура репозиторію

```
config/config.yaml     єдине джерело параметрів (шляхи, чанкування, моделі, пошук)
data/                  дані стадій (див. data/README.md); у git лише відбір заголовків і чанки
src/rag/
  cli.py, config.py    команда `rag`, завантаження конфігурації
  ingest/              select → download → clean → chunk                       (Лаб. 2)
  embeddings/          кодування чанків, індекс Chroma (`rag index`)           (Лаб. 3)
  retrieval/           dense.py, sparse.py (BM25), hybrid.py (RRF) — `rag search` (Лаб. 3–4)
  generation/          промпт, виклик Ollama, контракт виходу, `rag ask`       (Лаб. 4)
  evaluation/          recall, retrievers (`rag compare`), gold, metamorphic    (Лаб. 3–5)
scripts/               разові інструменти (огляд корпусу, генерація data card)
tests/                 автотести (pytest), eval-set.jsonl (Лаб. 3), gold-set.jsonl і paraphrases.jsonl (Лаб. 5)
reports/lab-N/         те, що здається: звіт, data card; artifacts/ — статистика стадій
docs/mindmap.html      mind map архітектури, технологій і термінів (відкрити в браузері)
rag.cmd                запуск `rag` без встановлення пакета (Windows)
```

> **Після кожної лабораторної:** перевірити, що нові компоненти, технології, терміни й абревіатури
> додано в [docs/mindmap.html](docs/mindmap.html) (масив `DATA` у `<script>`), і оновити статус вузлів.
