# Лабораторна робота № 3. Векторні представлення даних

Студент: Славута Антон, ст. гр. ІПЗзм-26-1. Повний звіт для здачі — `reports/lab-3/report.pdf` (генерується з `report.html`).

## Модель і сховище

- Модель: `BAAI/bge-small-en-v1.5` (`sentence-transformers`), розмірність 384, контекст 512 токенів, CPU. Чанки до 300 слів не обрізаються (у all-MiniLM-L6-v2 ліміт 256 токенів).
- Сховище: Chroma (persistent), косинусна подібність, HNSW (`max_neighbors` 16, `ef_construction` 100, `ef_search` 10).
- Префікс запиту для bge: `Represent this sentence for searching relevant passages: `.

## Статистика індексу

| Показник | Значення |
|---|---|
| Векторів | 2 383 |
| Розмірність | 384 |
| Розмір на диску | 27,54 МБ |
| Кодування чанків (CPU) | 213 с |
| Побудова індексу | 4 с |

## Результати (20 запитів)

Остаточна конфігурація: **Recall@5 = 85%**, **Recall@10 = 95%**.

| Префікс запиту | Пошук | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
| без префікса | exact (повний перебір) | 85% | 95% | 0,685 |
| без префікса | HNSW ef_search=10 | 85% | 95% | 0,685 |
| без префікса | HNSW ef_search=50 | 85% | 95% | 0,685 |
| без префікса | HNSW ef_search=200 | 85% | 95% | 0,685 |
| bge-інструкція | exact (повний перебір) | 85% | 95% | 0,750 |
| bge-інструкція | HNSW ef_search=10 | 85% | 95% | 0,750 |
| bge-інструкція | HNSW ef_search=50 | 85% | 95% | 0,750 |
| bge-інструкція | HNSW ef_search=200 | 85% | 95% | 0,750 |

Висновки: `ef_search` (10–200) не змінює результату, HNSW = точний перебір на 2 383 векторах; інструкція bge підвищує MRR (0,685 → 0,750), але не recall. Різниця між варіантами в межах шуму (один запит = 5 п.п.).

## Приклади пошуку (top-3)

| Запит | Результат | Подібність |
|---|---|---|
| what is an atom? | Atom (`47-000`) | 0,834 |
|  | Electron (`4006-001`) | 0,781 |
|  | Atomic number (`8407-000`) | 0,777 |
| why is the sky blue? | Sky (`2004-000`) | 0,833 |
|  | Night sky (`862155-000`) | 0,692 |
|  | Extraterrestrial sky (`704788-004`) | 0,675 |
| what is a volcano? | Hotspot (geology) (`252622-000`) | 0,708 |
|  | Cryovolcano (`445665-000`) | 0,693 |
|  | Island arc (`975985-000`) | 0,688 |
| how do plants make food from sunlight? | Life (`425-003`) | 0,687 |
|  | Planet (`639-001`) | 0,685 |
|  | Pollination (`38118-002`) | 0,668 |
| what causes tides? | Tidal force (`56179-000`) | 0,865 |
|  | Tide (`56178-000`) | 0,830 |
|  | Tide (`56178-001`) | 0,734 |

## Оцінювальний набір (`tests/eval-set.jsonl`) і позиція релевантного чанка

| № | Запит | Стаття | Чанк | Позиція |
|---|---|---|---|---|
| q01 | Why do ocean levels rise and fall every day? | Tide | `56178-000` | 7 |
| q02 | What is the difference between a mineral and a rock? | Mineral | `4668-001` | 1 |
| q03 | Which layer absorbs most of the sun's ultraviolet radiation, and what damaged it? | Ozone layer | `164244-000` | 1 |
| q04 | What are intrusive rocks and how do they form? | Igneous rock | `13500-000` | 2 |
| q05 | Why can nothing travel faster than light? | Speed of light | `4322-002` | 2 |
| q06 | What does Fourier's law say about heat transfer through a material? | Heat conduction | `54964-001` | 1 |
| q07 | How do hydrogen bonds keep the two strands of DNA together? | Hydrogen bond | `72680-001` | 1 |
| q08 | What happens to an oceanic plate when it meets a continental plate? | Plate tectonics | `60789-002` | 5 |
| q09 | Why does the temperature fall with height in the mesosphere? | Atmosphere of Earth | `4464-002` | 1 |
| q10 | How is a neutron star formed? | Neutron star | `26182-000` | 1 |
| q11 | How does the Sun produce energy by fusing hydrogen? | Nuclear fusion | `28699-000` | — |
| q12 | What does entropy measure? | Entropy | `41462-000` | 1 |
| q13 | What is the difference between covalent and ionic bonds? | Chemical bond | `42963-000` | 6 |
| q14 | How is momentum calculated? | Momentum | `15743-000` | 1 |
| q15 | How many electrons can each electron sub-shell hold? | Electron shell | `59420-001` | 1 |
| q16 | Which two belts have most of the world's earthquakes? | Earthquake | `2081-001` | 1 |
| q17 | How does the water cycle begin? | Water cycle | `4056-000` | 1 |
| q18 | How can one kind of rock change into another kind? | Rock cycle | `294909-000` | 1 |
| q19 | What is gravity erosion and what are examples of it? | Erosion | `277882-002` | 1 |
| q20 | How does the periodic table divide elements into metals, metalloids and nonmetals? | Periodic table | `637-001` | 2 |

## Обмеження

- Малий набір (20 запитів), один релевантний чанк на запит (через перекриття 15% відповідь іноді є й у сусідньому чанку).
- У корпусі немає частини базових статей (*DNA*, *Volcano*, *Photosynthesis*) — вони виключені з набору.
- На Windows Chroma не записує індекс у каталог з не-ASCII символами в шляху; код автоматично використовує ASCII-каталог (`RAG_CHROMA_PATH`).
- Запити англійською, модель англомовна.

## Відтворення

```
rag index      # побудова індексу (потрібен data/chunks/chunks.jsonl)
rag search "what is an atom?" -k 5
rag eval       # Recall@5/@10 і експерименти
```
