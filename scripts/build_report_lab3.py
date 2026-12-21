# -*- coding: utf-8 -*-
"""Збирає reports/lab-3/report.html (для PDF) і report.md (вимога методички) зі статистики індексу та оцінювання.

Запуск: python scripts/build_report_lab3.py
PDF: Edge/Chrome headless з вимкненими колонтитулами (як для Лаб. 2).
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "reports" / "lab-3" / "artifacts"
idx = json.loads((A / "index_stats.json").read_text(encoding="utf-8"))
rec = json.loads((A / "recall.json").read_text(encoding="utf-8"))
ex = json.loads((A / "search_examples.json").read_text(encoding="utf-8"))
items = [json.loads(l) for l in (ROOT / "tests" / "eval-set.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
css = re.search(r"<style>.*?</style>", (ROOT / "reports" / "lab-1" / "report.html").read_text(encoding="utf-8"), re.S).group(0)


def pct(x):
    return f"{x * 100:.0f}%"


def mrr(ranks):
    return sum(1 / r for r in ranks.values() if r) / len(ranks)


def dec(x, nd=3):
    """Десяткова кома за українською типографікою."""
    return f"{x:.{nd}f}".replace(".", ",")


# --- експерименти ---
exp_rows, exp_md = [], []
for r in rec["rows"]:
    key = f"{r['query_prefix']} | {r['search']}"
    m = mrr(rec["first_rank"][key])
    exp_rows.append(f"<tr><td>{r['query_prefix']}</td><td>{r['search']}</td><td>{pct(r['recall@5'])}</td><td>{pct(r['recall@10'])}</td><td>{dec(m)}</td></tr>")
    exp_md.append(f"| {r['query_prefix']} | {r['search']} | {pct(r['recall@5'])} | {pct(r['recall@10'])} | {dec(m)} |")
base = next(r for r in rec["rows"] if r["query_prefix"] == "bge-інструкція" and r["search"] == "HNSW ef_search=10")
m_plain = mrr(rec["first_rank"]["без префікса | HNSW ef_search=10"])
m_bge = mrr(rec["first_rank"]["bge-інструкція | HNSW ef_search=10"])
ranks_bge = rec["first_rank"]["bge-інструкція | HNSW ef_search=10"]
hit5 = sum(1 for v in ranks_bge.values() if v and v <= 5)
hit10 = sum(1 for v in ranks_bge.values() if v and v <= 10)
N = rec["queries"]

eval_rows = "\n".join(
    f"<tr><td>{it['id']}</td><td>{it['query']}</td><td>{it['title']}</td><td><code>{it['relevant_chunk_ids'][0]}</code></td>"
    f"<td>{ranks_bge[it['id']] or '—'}</td></tr>" for it in items)
eval_md = "\n".join(f"| {it['id']} | {it['query']} | {it['title']} | `{it['relevant_chunk_ids'][0]}` | {ranks_bge[it['id']] or '—'} |" for it in items)

ex_rows, ex_md = [], []
for q, hits in ex.items():
    for i, h in enumerate(hits):
        first = f"<td rowspan=\"3\">{q}</td>" if i == 0 else ""
        ex_rows.append(f"<tr>{first}<td>{h['title']} (<code>{h['chunk_id']}</code>)</td><td>{dec(h['score'])}</td></tr>")
        ex_md.append(f"| {q if i == 0 else ''} | {h['title']} (`{h['chunk_id']}`) | {dec(h['score'])} |")

V = {
    "%VEC%": f"{idx['vectors']:,}".replace(",", " "), "%DIM%": str(idx["dimension"]), "%DISK%": dec(idx["disk_mb"], 2),
    "%RAWMB%": dec(idx["raw_vectors_mb"], 2), "%ENC%": f"{idx['encode_seconds']:.0f}", "%IDXS%": f"{idx['index_seconds']:.0f}",
    "%R5%": pct(base["recall@5"]), "%R10%": pct(base["recall@10"]), "%N%": str(N), "%H5%": str(hit5), "%H10%": str(hit10),
    "%MP%": dec(m_plain), "%MB%": dec(m_bge),
    "%EVALROWS%": eval_rows, "%EXPROWS%": "\n  ".join(exp_rows), "%EXROWS%": "\n  ".join(ex_rows),
}

html = """<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<title>Звіт з лабораторної роботи №3</title>
%CSS%
</head>
<body>

<div class="title">
  <p>МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ</p>
  <p>ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ</p>
  <p>Кафедра програмної інженерії</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p><b>ЗВІТ</b></p>
  <p>з лабораторної роботи № 3</p>
  <p>з дисципліни «Технології розробки гібридних систем штучного інтелекту»</p>
  <p>на тему: «Розроблення RAG-системи. Векторні представлення даних»</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p style="text-align:left; margin-left:7cm;">Виконав:</p>
  <p style="text-align:left; margin-left:7cm;">ст. гр. ІПЗзм-26-1</p>
  <p style="text-align:left; margin-left:7cm;">Славута Антон</p>
  <p>&nbsp;</p>
  <p style="text-align:left; margin-left:7cm;">Перевірив:</p>
  <p style="text-align:left; margin-left:7cm;">Дашенков Д.С.</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p>Харків 2026</p>
</div>

<h1>1 Мета та постановка завдання</h1>
<p>Метою роботи є побудова векторного індексу над корпусом, підготовленим у Лабораторній 2, за допомогою попередньо навченої моделі ембедингів, та вимірювання якості пошуку показником Recall@k. Навчання моделей не передбачено.</p>
<p>Завдання: (1) сформувати оцінювальний набір із 15–25 пар «запит — релевантний чанк» у файлі <code>tests/eval-set.jsonl</code>; (2) обрати компактну модель ембедингів і закодувати всі чанки; (3) побудувати індекс у векторному сховищі, обраному в Лабораторній 1, зберігши метадані чанків; (4) реалізувати консольний пошук top-5 з ідентифікаторами та оцінками подібності; (5) виміряти Recall@5 та Recall@10 і підібрати параметри пошуку.</p>

<h1>2 Стислі теоретичні відомості</h1>
<p>Векторне представлення (embedding) відображає текст у вектор фіксованої розмірності так, що семантично близькі тексти опиняються поруч. Для порівняння векторів зазвичай використовують косинусну подібність; якщо вектори нормалізовано до одиничної довжини, вона збігається зі скалярним добутком. Моделі родини Sentence-BERT [2] кодують фрагмент тексту одним вектором і дають змогу порівнювати запит та чанки без їх спільної обробки.</p>
<p>Точний пошук найближчих сусідів вимагає порівняння запиту з усіма векторами. Для великих колекцій використовують наближені індекси (ANN); найпоширеніший — HNSW [3], багаторівневий граф «малого світу». Його головні параметри: кількість зв'язків вузла (<code>max_neighbors</code>), ширина пошуку під час побудови (<code>ef_construction</code>) та під час запиту (<code>ef_search</code>); більші значення підвищують точність ціною швидкості.</p>
<p>Якість пошуку оцінюють за показником Recall@k — часткою запитів, для яких релевантний чанк потрапив до перших k результатів. Додатково розраховано середній обернений ранг (MRR) — середнє значення 1/r, де r — позиція першого релевантного чанка; на відміну від Recall@k, він враховує, наскільки високо стоїть правильний результат.</p>

<h1>3 Хід виконання роботи</h1>

<h2>3.1 Вибір моделі ембедингів і сховища</h2>
<p>Обрано модель <b>BAAI/bge-small-en-v1.5</b> [1] (бібліотека <code>sentence-transformers</code> [4]): вектор розмірності %DIM%, близько 33 млн параметрів, контекст до 512 токенів, виконується на CPU. Методичні вказівки рекомендують all-MiniLM-L6-v2 «або аналогічну»; моделі мають однакову розмірність вектора, проте MiniLM обмежує вхід 256 токенами, тоді як наші чанки сягають 300 слів (приблизно 400 токенів), тому в bge-small чанк кодується без обрізання. Корпус і запити англійські, тож англомовна модель доречна. Для bge рекомендовано додавати до запитів (але не до чанків) інструкцію «Represent this sentence for searching relevant passages: »; її вплив перевірено експериментально (розділ 3.5). Результати порівняння моделей за пошуковими задачами наведено в таблиці лідерів MTEB [6].</p>
<p>Векторне сховище — Chroma [5] у локальному persistent-режимі, як і було обрано в Лабораторній 1: не потребує сервера, зберігає метадані разом із векторами. Усі параметри (модель, розмірність, параметри HNSW, префікс запиту, шляхи) задано в <code>config/config.yaml</code>.</p>

<h2>3.2 Побудова індексу</h2>
<p>Стадія <code>rag index</code> (модуль <code>src/rag/embeddings/index.py</code>) читає <code>data/chunks/chunks.jsonl</code>, кодує текст чанків батчами по 32 з L2-нормалізацією та записує їх у колекцію Chroma з метою косинусної подібності. До кожного вектора додано метадані чанка з Лабораторної 2: <code>chunk_id</code>, <code>doc_id</code>, <code>title</code>, <code>url</code>, <code>chunk_index</code>, <code>n_chunks</code>, <code>n_words</code>, <code>char_start</code>, <code>char_end</code>; сам текст зберігається як документ колекції. Колекція перебудовується з нуля, тому запуск повторюваний. Статистику індексу наведено в таблиці 1.</p>
<p class="cap">Таблиця 1 — Статистика індексу</p>
<table>
  <tr><th>Показник</th><th>Значення</th></tr>
  <tr><td>Кількість векторів</td><td>%VEC%</td></tr>
  <tr><td>Розмірність вектора</td><td>%DIM%</td></tr>
  <tr><td>Розмір на диску</td><td>%DISK% МБ (чисті вектори float32 — %RAWMB% МБ; решта — тексти, метадані, граф HNSW, SQLite)</td></tr>
  <tr><td>Параметри HNSW</td><td>косинусна відстань, max_neighbors = 16, ef_construction = 100, ef_search = 10</td></tr>
  <tr><td>Час кодування чанків (CPU)</td><td>%ENC% с</td></tr>
  <tr><td>Час побудови індексу</td><td>%IDXS% с</td></tr>
</table>
<p><b>Виявлена проблема.</b> На Windows нативний рушій HNSW бібліотеки Chroma не зміг записати файли індексу в каталог, шлях до якого містить кирилицю: індекс створювався, але перший запит завершувався помилкою «Error loading hnsw index». Невеликі колекції цього не виявляють, бо ще перебувають у журналі, а не в графі. Тому в коді (<code>src/rag/embeddings/store.py</code>) каталог індексу автоматично переноситься в ASCII-шлях у домашньому каталозі користувача; його також можна задати змінною середовища <code>RAG_CHROMA_PATH</code>.</p>

<h2>3.3 Консольний пошук</h2>
<p>Команда <code>rag search "запит" [-k N]</code> (модуль <code>src/rag/retrieval/dense.py</code>) кодує запит тією ж моделлю, виконує пошук у Chroma та виводить top-k чанків із ідентифікатором, заголовком статті, номером чанка й оцінкою подібності (1 − косинусна відстань). Приклади для п'яти запитів — у таблиці 2.</p>
<p class="cap">Таблиця 2 — Приклади пошуку (top-3)</p>
<table>
  <tr><th>Запит</th><th>Результат (чанк)</th><th>Подібність</th></tr>
  %EXROWS%
</table>
<p>Для перших двох і п'ятого запитів перший результат відповідає темі. На запит «what is a volcano?» перші результати — статті про суміжні поняття (<i>Hotspot</i>, <i>Cryovolcano</i>, <i>Island arc</i>), бо статті <i>Volcano</i> у відібраній підмножині немає. Запит про фотосинтез не має відповіді в корпусі (статті <i>Photosynthesis</i> немає), тому оцінки подібності низькі (0,69), а результати нерелевантні. Це обмеження відбору за прямими підкатегоріями (Лабораторна 2): пошук повертає найближче, що є, і сам не повідомляє, що відповіді немає. Така поведінка важлива для Лабораторної 4, де потрібні порогові значення та відмова відповідати.</p>

<h2 class="pb">3.4 Оцінювальний набір</h2>
<p>Набір складається з %N% запитів (файл <code>tests/eval-set.jsonl</code>; поля <code>id</code>, <code>query</code>, <code>relevant_chunk_ids</code>, <code>title</code>). Запити сформульовано англійською за сценарієм «пояснення наукових понять» і охоплюють визначення, порівняння, причини явищ та деталі з середини статті. Тільки теми, наявні в корпусі, були кандидатами. Релевантний чанк кожного запиту визначався за змістом тексту корпусу (чанк, у якому міститься відповідь), а не за результатами пошуку, щоб оцінка не була круговою; набір зафіксовано до експериментів і під час підбору параметрів не змінювався. Консистентність набору (існування чанків, унікальність запитів, обсяг 15–25) перевіряє автотест <code>tests/test_eval.py</code>. Набір подано в таблиці 3 разом із позицією релевантного чанка у видачі при остаточних параметрах.</p>
<p class="cap">Таблиця 3 — Оцінювальний набір і позиція релевантного чанка (— означає відсутність у top-10)</p>
<table>
  <tr><th>№</th><th>Запит</th><th>Стаття</th><th>Релевантний чанк</th><th>Позиція</th></tr>
  %EVALROWS%
</table>

<h2 class="pb">3.5 Вимірювання та підбір параметрів</h2>
<p>Команда <code>rag eval</code> (модуль <code>src/rag/evaluation/recall.py</code>) обчислює Recall@5, Recall@10 і MRR. Вектори чанків беруться з уже побудованого індексу, тому корпус не перекодовується. Порівнювано дві групи параметрів: префікс запиту (без префікса / інструкція bge) та спосіб пошуку (точний повний перебір як верхня межа для наближеного індексу; HNSW із <code>ef_search</code> = 10, 50, 200). Результати наведено в таблиці 4.</p>
<p class="cap">Таблиця 4 — Результати експериментів (%N% запитів)</p>
<table>
  <tr><th>Префікс запиту</th><th>Пошук</th><th>Recall@5</th><th>Recall@10</th><th>MRR</th></tr>
  %EXPROWS%
</table>

<h1>4 Результати та їх аналіз</h1>
<p>Остаточна конфігурація: bge-small-en-v1.5, інструкція bge для запитів, косинусна подібність, HNSW із <code>ef_search</code> = 10. Для неї <b>Recall@5 = %R5%</b> (%H5% із %N% запитів), <b>Recall@10 = %R10%</b> (%H10% із %N%).</p>
<p>Зміна <code>ef_search</code> від 10 до 200 не змінила жодного показника: HNSW дає той самий результат, що й точний перебір, бо колекція мала (%VEC% векторів). Інструкція bge не змінила Recall@5 і Recall@10, але підвищила MRR з %MP% до %MB%: правильний чанк у кількох запитах піднявся вище в списку. Зважаючи на розмір набору (один запит дорівнює 5 п.п. recall), різницю в recall між варіантами слід вважати відсутньою, а перевагу інструкції за MRR — помірною та орієнтовною; префікс залишено, бо його рекомендує автор моделі й він не погіршив жодного підсумкового показника.</p>
<p>Окремі випадки: запит q11 («How does the Sun produce energy by fusing hydrogen?») не знайдено в top-10. Пошук повертає статті <i>Formation and evolution of the Solar System</i>, <i>Solar System</i>, <i>Star</i>, у яких Сонце згадано ширше, а в обраному чанку статті <i>Nuclear fusion</i> про Сонце сказано коротко. Отже, частину помилки спричиняє розмітка з єдиним релевантним чанком: суміжні фрагменти також частково відповідають на питання. Запит q13 (ковалентний та іонний зв'язок) знайдено на 6-й позиції, q01 (припливи) — на 8-й; там конкурують споріднені статті. Через перекриття чанків 15% відповідь іноді міститься в двох сусідніх чанках, а в розмітці зараховано лише один, що трохи занижує recall.</p>
<p><b>Обмеження.</b> Набір невеликий (%N% запитів), тому довірчі інтервали широкі; розмітка містить один релевантний чанк на запит; корпус не охоплює частину базових тем (<i>DNA</i>, <i>Volcano</i>, <i>Photosynthesis</i>), і такі запити з набору виключено; запити англійською, а модель англомовна.</p>

<h1>Висновки</h1>
<p>Побудовано векторний індекс над %VEC% чанками корпусу (розмірність %DIM%, %DISK% МБ на диску) на основі моделі bge-small-en-v1.5 і Chroma; реалізовано консольні команди <code>rag index</code>, <code>rag search</code> та <code>rag eval</code>, параметри винесено в конфігурацію. На оцінювальному наборі з %N% запитів отримано Recall@5 = %R5% та Recall@10 = %R10%. Підбір параметрів показав, що наближений індекс HNSW на цьому обсязі не поступається точному пошуку, а інструкція для запитів покращує ранжування (MRR %MP% → %MB%), але не recall. Основні обмеження — малий набір, одна релевантна відповідь на запит і неповне охоплення тем корпусом. У Лабораторній 4 цей результат слугуватиме базовою лінією для порівняння з BM25 і гібридним пошуком.</p>

<h1>Посилання на репозиторій</h1>
<p>Репозиторій GitHub: <code>https://github.com/aslavutai/rag-project-slavuta</code>, тег <code>lab-3</code>.</p>

<h1>Декларація щодо використання інструментів штучного інтелекту</h1>
<ol>
  <li><b>Сервіс і роль.</b> Claude Sonnet 5.5 (claude-sonnet-5-5, Anthropic) у середовищі Claude Code: код стадій індексації, пошуку й оцінювання, автотести, чернетка оцінювального набору, чернетка цього звіту.</li>
  <li><b>Охоплені фрагменти.</b> Код у <code>src/rag/embeddings/</code>, <code>src/rag/retrieval/</code>, <code>src/rag/evaluation/</code>, <code>scripts/</code>, <code>tests/</code>; запити та розмітка в <code>tests/eval-set.jsonl</code> запропоновані ШІ за текстом корпусу й затверджені автором перед вимірюванням; розділи звіту.</li>
  <li><b>Перевірка.</b> Індекс і пошук запущено на реальних даних; виконано 15 автотестів; результати HNSW зіставлено з точним перебором; помилку запису індексу в кириличний шлях виявлено під час перевірки пошуку на всьому корпусі й усунено. Релевантність чанків і формулювання запитів автору слід перевіряти самостійно, бо від них залежить значення Recall.</li>
  <li><b>Спостереження.</b> ШІ швидко будує типовий конвеєр, але помилки середовища (шляхи, нативні бібліотеки) і якість розмітки набору виявляються лише на реальних даних.</li>
</ol>

<h1>Перелік використаних джерел</h1>
<ol>
  <li>Xiao S., Liu Z., Zhang P., Muennighoff N. C-Pack: Packaged Resources To Advance General Chinese Embedding (BGE). URL: https://arxiv.org/abs/2309.07597</li>
  <li>Reimers N., Gurevych I. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks // Proceedings of EMNLP-IJCNLP. 2019. P. 3982–3992.</li>
  <li>Malkov Yu. A., Yashunin D. A. Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs // IEEE Transactions on Pattern Analysis and Machine Intelligence. 2020. Vol. 42, No. 4. P. 824–836.</li>
  <li>Sentence-Transformers — документація. URL: https://www.sbert.net/</li>
  <li>Chroma — документація. URL: https://docs.trychroma.com/</li>
  <li>MTEB Leaderboard. URL: https://huggingface.co/spaces/mteb/leaderboard</li>
</ol>

</body>
</html>
"""

md = """# Лабораторна робота № 3. Векторні представлення даних

Студент: Славута Антон, ст. гр. ІПЗзм-26-1. Повний звіт для здачі — `reports/lab-3/report.pdf` (генерується з `report.html`).

## Модель і сховище

- Модель: `BAAI/bge-small-en-v1.5` (`sentence-transformers`), розмірність %DIM%, контекст 512 токенів, CPU. Чанки до 300 слів не обрізаються (у all-MiniLM-L6-v2 ліміт 256 токенів).
- Сховище: Chroma (persistent), косинусна подібність, HNSW (`max_neighbors` 16, `ef_construction` 100, `ef_search` 10).
- Префікс запиту для bge: `Represent this sentence for searching relevant passages: `.

## Статистика індексу

| Показник | Значення |
|---|---|
| Векторів | %VEC% |
| Розмірність | %DIM% |
| Розмір на диску | %DISK% МБ |
| Кодування чанків (CPU) | %ENC% с |
| Побудова індексу | %IDXS% с |

## Результати (%N% запитів)

Остаточна конфігурація: **Recall@5 = %R5%**, **Recall@10 = %R10%**.

| Префікс запиту | Пошук | Recall@5 | Recall@10 | MRR |
|---|---|---|---|---|
%EXPMD%

Висновки: `ef_search` (10–200) не змінює результату, HNSW = точний перебір на %VEC% векторах; інструкція bge підвищує MRR (%MP% → %MB%), але не recall. Різниця між варіантами в межах шуму (один запит = 5 п.п.).

## Приклади пошуку (top-3)

| Запит | Результат | Подібність |
|---|---|---|
%EXMD%

## Оцінювальний набір (`tests/eval-set.jsonl`) і позиція релевантного чанка

| № | Запит | Стаття | Чанк | Позиція |
|---|---|---|---|---|
%EVALMD%

## Обмеження

- Малий набір (%N% запитів), один релевантний чанк на запит (через перекриття 15% відповідь іноді є й у сусідньому чанку).
- У корпусі немає частини базових статей (*DNA*, *Volcano*, *Photosynthesis*) — вони виключені з набору.
- На Windows Chroma не записує індекс у каталог з не-ASCII символами в шляху; код автоматично використовує ASCII-каталог (`RAG_CHROMA_PATH`).
- Запити англійською, модель англомовна.

## Відтворення

```
rag index      # побудова індексу (потрібен data/chunks/chunks.jsonl)
rag search "what is an atom?" -k 5
rag eval       # Recall@5/@10 і експерименти
```
"""

V["%EXPMD%"] = "\n".join(exp_md)
V["%EXMD%"] = "\n".join(ex_md)
V["%EVALMD%"] = eval_md
html = html.replace("%CSS%", css + "\n<style>h2.pb { page-break-before: always; }</style>")
for k in sorted(V, key=len, reverse=True):
    html = html.replace(k, V[k])
    md = md.replace(k, V[k])
for name, text in (("html", html), ("md", md)):
    left = re.findall(r"%[A-Z0-9]+%", text)
    assert not left, (name, left)
(ROOT / "reports" / "lab-3" / "report.html").write_text(html, encoding="utf-8")
(ROOT / "reports" / "lab-3" / "report.md").write_text(md, encoding="utf-8")
print("report.html та report.md записано")
