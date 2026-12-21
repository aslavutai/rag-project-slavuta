"""Формує reports/lab-2/data-card.md з файлів статистики (Лабораторна 2, завдання 5).

Запуск: python scripts/make_data_card.py
Вимагає артефакти стадій ingest у reports/lab-2/artifacts/ (rag ingest select|download|clean|chunk).
"""
import json

from rag.config import load_config, path_of

cfg = load_config()
A = path_of(cfg, "artifacts_lab2")           # вхід: статистика стадій
R = A.parent                                 # вихід: reports/lab-2/data-card.md
sub = json.loads((A / "subset_stats.json").read_text(encoding="utf-8"))
cl = json.loads((A / "cleaning_stats.json").read_text(encoding="utf-8"))
ch = json.loads((A / "chunk_stats.json").read_text(encoding="utf-8"))
missing = len([l for l in (A / "missing_titles.txt").read_text(encoding="utf-8").splitlines() if l.strip()])


def n(x):
    return f"{x:,}".replace(",", " ")


def table(rows):
    return "\n".join(f"| {i} | {w} | {n(c)} |" for i, (w, c) in enumerate(rows, 1))


roots = "\n".join(
    f"| {name} | {v['subcats_kept']} з {v['subcats_total']} | {v['raw_articles']} | {v['new_unique']} |"
    for name, v in sub["roots"].items())

md = f"""# Data card: корпус «Природничі науки (Simple English Wikipedia)»

## 1. Загальні відомості

| Параметр | Значення |
|---|---|
| Призначення | RAG-помічник з пояснення наукових понять (сценарій Лаб. 1) |
| Мова | англійська (Simple English) |
| Джерело | Hugging Face Hub: `wikimedia/wikipedia`, конфігурація `20231101.simple` (знімок Wikipedia від 1 листопада 2023 р.); перелік статей підмножини — за категоріями API simple.wikipedia.org |
| Ліцензія | CC BY-SA 3.0 та GFDL (https://dumps.wikimedia.org/legal.html); дозволено повторне поширення з указанням авторства та тією самою ліцензією. URL статті збережено в кожному чанку |
| Формат | JSONL, один чанк на рядок: `data/chunks/chunks.jsonl` |

## 2. Відбір підмножини

Корені: Physics, Chemistry, Astronomy, Biology, Geology, Earth sciences; беруться статті
кореня та його прямих підкатегорій, окрім шумових (особи, події, шаблони, заготовки,
географія тощо). Заголовки зі списків, дат та іменованих астероїдів відкинуто.

| Корінь | Підкатегорій (відібрано з усіх) | Статей у категоріях | Нових унікальних |
|---|---|---|---|
{roots}

Унікальних заголовків до фільтра за назвою: {n(sub['unique_before_title_filter'])}; після: **{n(sub['final'])}**
(статей, що входять до кількох категорій: {sub['multi_category_articles']}).

## 3. Розмір корпусу до та після очищення

| Етап | Документів | Символів |
|---|---|---|
| Повний датасет `20231101.simple` | 241 787 | — |
| Відібрані заголовки | {n(sub['final'])} | — |
| Знайдено в датасеті (необроблені) | {n(cl['raw_docs'])} | {n(cl['chars_before_total'])} |
| Після очищення (≥ {cl['min_chars_threshold']} символів) | **{n(cl['kept_docs'])}** | {n(cl['chars_after_total'])} |

Не знайдено в датасеті: {missing} заголовків (імовірно, переважно перенаправлення та статті, створені
після знімка). Відкинуто як коротші за {cl['min_chars_threshold']} символів: {cl['dropped_short']} документів.
Очищення: Unicode NFC та прибирання керівних символів; видалення HTML ({cl['docs_with_html_or_entities']} документів);
відрізання службових розділів References / Related pages / Other websites та блоку назв категорій
({n(cl['docs_with_tail_removed'])} документів); нормалізація пробілів.
Довжина документа після очищення: медіана {cl['median_words']} слів, середня {cl['mean_words']} слів
(коротші за 500 символів: {cl['under_500']} із {n(cl['kept_docs'])}).

## 4. Чанки

Чанкування фіксованого розміру за словами: вікно **{ch['chunk_size_words']} слів**, перекриття
**{int(ch['overlap_ratio']*100)}%** (крок {ch['step_words']} слів). Метадані чанка: `chunk_id`
(`<doc_id>-<номер>`), `doc_id`, `title`, `url`, `chunk_index`, `n_chunks`, `n_words`, `char_start`, `char_end`.

| Показник | Значення |
|---|---|
| Кількість чанків | **{n(ch['chunks'])}** |
| Середній розмір чанка | **{ch['mean_chunk_words']} слів** (медіана {ch['median_chunk_words']}, мін. {ch['min_chunk_words']}, макс. {ch['max_chunk_words']}) |
| Чанків повного розміру ({ch['chunk_size_words']} слів) | {n(ch['chunks_full_size'])} |
| Документів з одним чанком / з кількома | {n(ch['docs_single_chunk'])} / {n(ch['docs_multi_chunk'])} (макс. {ch['max_chunks_per_doc']} чанків на документ) |
| Усього слів / словник | {n(ch['total_words'])} / {n(ch['vocabulary'])} |

## 5. Найчастотніші слова (топ-20)

Токени: латинські слова з малих літер, довжиною ≥ 2.

| № | Усі слова | Кількість |
|---|---|---|
{table(ch['top20_words_raw'])}

Без стоп-слів:

| № | Слово | Кількість |
|---|---|---|
{table(ch['top20_words_no_stopwords'])}

Без стоп-слів лідирують `energy`, `used`, `called`, `earth`, `water`, `light`, `mass`, що
відповідає тематиці природничих наук.

## 6. Відомі обмеження

- **Тематичні домішки.** Відбір за категоріями не ідеальний: трапляються статті, що лише
  дотично стосуються науки (наприклад, *Taung Child*, *Mating system*, *Red mercury*).
- **Неповнота.** {missing} відібраних заголовків відсутні в датасеті; охоплення за категоріями
  обмежене прямими підкатегоріями, тому глибші теми можуть бракувати.
- **Короткі статті.** {cl['under_500']} із {n(cl['kept_docs'])} документів коротші за 500 символів;
  {n(ch['docs_single_chunk'])} документів дають лише один чанк, тож реальний середній розмір чанка
  ({ch['mean_chunk_words']} слів) помітно менший за цільовий ({ch['chunk_size_words']}).
- **Евристика очищення.** Відрізання завершального блоку коротких рядків може видаляти короткі
  списки назв (наприклад, переліки туманностей); бібліографії без заголовка References залишаються
  в тексті.
- **Втрата структури.** У текстовій версії датасету відсутні таблиці та частина формул; заголовки
  розділів — звичайні рядки без розмітки.
- **Мова й упередження.** Лише англійська; Simple English Wikipedia — спрощений виклад, тому
  можливі неточності й узагальнення; зміст відображає редакційні практики Wikipedia.
- **Актуальність.** Знімок станом на 1 листопада 2023 р.; пізніші зміни статей не враховані.
- **Ліцензійні вимоги.** CC BY-SA вимагає зберігати посилання на джерело та поширювати похідні
  матеріали на тих самих умовах.
"""
(R / "data-card.md").write_text(md, encoding="utf-8")
print("data-card.md записано,", len(md), "символів")
