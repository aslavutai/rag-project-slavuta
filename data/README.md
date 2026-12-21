# data/

Дані проєкту. Каталог ігнорується git, окрім двох невеликих файлів, потрібних для відтворення.

| Шлях | Стадія | Що це | У git |
|---|---|---|---|
| `selection/science_titles.txt` | `rag ingest select` | відібрані заголовки статей (тематика «природничі науки») | так |
| `raw/science_raw.jsonl` | `rag ingest download` | сирі тексти відібраних статей з Hugging Face | ні |
| `clean/science_clean.jsonl` | `rag ingest clean` | очищені тексти (без службового хвоста, ≥ 100 символів) | ні |
| `chunks/chunks.jsonl` | `rag ingest chunk` | чанки: вхід для ембедингів (Лаб. 3) | так |
| `chroma/` | Лаб. 3 | векторний індекс | ні |

Шляхи задаються в `config/config.yaml` (розділ `paths`). Скільки з цього вже створено, показує `rag status`.
