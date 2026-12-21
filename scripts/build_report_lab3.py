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

<div class="title" style="min-height:245mm; display:flex; flex-direction:column;">
  <p>МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ</p>
  <p>ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ</p>
  <p>Кафедра програмної інженерії</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p><b>ЗВІТ</b></p>
  <p>з лабораторної роботи № 3</p>
  <p>з дисципліни «Технології розробки гібридних систем штучного інтелекту»</p>
  <p>на тему: «Розроблення RAG-системи. Векторні представлення даних»</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p style="text-align:left; margin-left:9.5cm;">Виконав:</p>
  <p style="text-align:left; margin-left:9.5cm;">ст. гр. ІПЗзм-26-1</p>
  <p style="text-align:left; margin-left:9.5cm;">Славута Антон</p>
  <p>&nbsp;</p>
  <p style="text-align:left; margin-left:9.5cm;">Перевірив:</p>
  <p style="text-align:left; margin-left:9.5cm;">Дашенков Д.С.</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p style="margin-top:auto;">Харків 2026</p>
</div>

<h1>1 Мета та постановка завдання</h1>
<p>Метою роботи є побудова векторного індексу над корпусом із Лабораторної 2 за допомогою попередньо навченої моделі ембедингів та вимірювання якості пошуку показником Recall@k.</p>
<p>Завдання: (1) скласти оцінювальний набір із 15–25 пар «запит — релевантний чанк» (<code>tests/eval-set.jsonl</code>); (2) обрати модель ембедингів і закодувати чанки; (3) побудувати індекс у сховищі з Лабораторної 1 разом із метаданими; (4) реалізувати консольний пошук top-5; (5) виміряти Recall@5 і Recall@10 та підібрати параметри пошуку.</p>

<h1>2 Стислі теоретичні відомості</h1>
<p>Векторне представлення (embedding) відображає текст у вектор фіксованої розмірності так, що близькі за змістом тексти опиняються поруч. Вектори порівнюють косинусною подібністю; для нормалізованих векторів вона збігається зі скалярним добутком. Моделі родини Sentence-BERT [2] кодують запит і чанки незалежно, кожен одним вектором.</p>
<p>Точний пошук порівнює запит з усіма векторами, тому для великих колекцій застосовують наближені індекси (ANN). Найпоширеніший — HNSW (Hierarchical Navigable Small World) [3], багаторівневий граф «малого світу». Його параметри: кількість зв'язків вузла (<code>max_neighbors</code>), ширина пошуку під час побудови (<code>ef_construction</code>) і під час запиту (<code>ef_search</code>); більші значення підвищують точність ціною швидкості.</p>
<p>Recall@k — частка запитів, для яких релевантний чанк є серед перших k результатів. Додатково обчислено MRR (Mean Reciprocal Rank, середній обернений ранг): середнє значення 1/r, де r — позиція першого релевантного чанка; він показує, наскільки високо стоїть правильний результат.</p>

<h1>3 Хід виконання роботи</h1>

<h2>3.1 Вибір моделі ембедингів і сховища</h2>
<p>Обрано модель <b>BAAI/bge-small-en-v1.5</b> [1] (бібліотека sentence-transformers [4]): вектор розмірності %DIM%, близько 33 млн параметрів, контекст до 512 токенів, працює на CPU. Методичка рекомендує all-MiniLM-L6-v2 або аналогічну; вона обмежує вхід 256 токенами, а наші чанки сягають 300 слів (близько 400 токенів), тож у bge-small вони кодуються без обрізання. Корпус і запити англійські, тому англомовна модель доречна. Для запитів (не для чанків) автори bge радять префікс-інструкцію «Represent this sentence for searching relevant passages: »; її вплив перевірено в розділі 3.5. Порівняння моделей — у таблиці лідерів MTEB [6].</p>
<p>Сховище — Chroma [5] у локальному режимі, як обрано в Лабораторній 1. Усі параметри задано в <code>config/config.yaml</code>.</p>

<h2>3.2 Побудова індексу</h2>
<p>Стадія <code>rag index</code> (<code>src/rag/embeddings/index.py</code>) кодує чанки з <code>chunks.jsonl</code> батчами по 32 з L2-нормалізацією та записує в колекцію Chroma з косинусною подібністю. До кожного вектора додано метадані чанка з Лабораторної 2 (<code>chunk_id</code>, <code>doc_id</code>, <code>title</code>, <code>url</code>, <code>chunk_index</code>, <code>n_chunks</code>, <code>n_words</code>, <code>char_start</code>, <code>char_end</code>); текст зберігається як документ колекції. Статистику наведено в таблиці 1.</p>
<p class="cap">Таблиця 1 — Статистика індексу</p>
<table>
  <tr><th>Показник</th><th>Значення</th></tr>
  <tr><td>Кількість векторів</td><td>%VEC%</td></tr>
  <tr><td>Розмірність вектора</td><td>%DIM%</td></tr>
  <tr><td>Розмір на диску</td><td>%DISK% МБ (вектори float32 — %RAWMB% МБ, решта — тексти, метадані, граф)</td></tr>
  <tr><td>Параметри індексу HNSW</td><td>косинусна відстань, max_neighbors = 16, ef_construction = 100, ef_search = 10</td></tr>
  <tr><td>Час кодування чанків (CPU)</td><td>%ENC% с</td></tr>
  <tr><td>Час побудови індексу</td><td>%IDXS% с</td></tr>
</table>

<h2 class="pb">3.3 Консольний пошук</h2>
<p>Команда <code>rag search "запит" [-k N]</code> кодує запит тією ж моделлю й виводить top-k чанків з ідентифікатором, заголовком, номером чанка та оцінкою подібності (1 − косинусна відстань). Приклади — у таблиці 2.</p>
<p class="cap">Таблиця 2 — Приклади пошуку (top-3)</p>
<table>
  <tr><th>Запит</th><th>Результат (чанк)</th><th>Подібність</th></tr>
  %EXROWS%
</table>
<p>Для запитів про атом, небо й припливи перший результат відповідає темі. На «what is a volcano?» знайдено суміжні статті (<i>Hotspot</i>, <i>Cryovolcano</i>, <i>Island arc</i>), бо статті <i>Volcano</i> у корпусі немає. Для запиту про фотосинтез відповіді в корпусі також немає (<i>Photosynthesis</i> відсутня), тож подібність низька (0,69), а результати нерелевантні. Причина — відбір за прямими підкатегоріями в Лабораторній 2.</p>

<h2 class="pb">3.4 Оцінювальний набір</h2>
<p>Набір містить %N% запитів (<code>tests/eval-set.jsonl</code>: <code>id</code>, <code>query</code>, <code>relevant_chunk_ids</code>, <code>title</code>) англійською за сценарієм «пояснення наукових понять»: визначення, порівняння, причини явищ, деталі з середини статті. Кандидатами були лише теми, наявні в корпусі. Релевантний чанк визначався за змістом корпусу, а не за результатами пошуку, щоб оцінка не була круговою; набір зафіксовано до експериментів і не змінювався. Його узгодженість із корпусом перевіряє <code>tests/test_eval.py</code>. Набір і позиція релевантного чанка за остаточних параметрів — у таблиці 3.</p>
<p class="cap">Таблиця 3 — Оцінювальний набір і позиція релевантного чанка (— означає відсутність у top-10)</p>
<table>
  <tr><th>№</th><th>Запит</th><th>Стаття</th><th>Релевантний чанк</th><th>Позиція</th></tr>
  %EVALROWS%
</table>

<h2 class="pb">3.5 Вимірювання та підбір параметрів</h2>
<p>Команда <code>rag eval</code> (<code>src/rag/evaluation/recall.py</code>) обчислює Recall@5, Recall@10 і MRR (середній обернений ранг) за векторами вже побудованого індексу. Порівнювано префікс запиту (без префікса / інструкція bge) і спосіб пошуку: точний повний перебір (верхня межа для наближеного індексу) та HNSW з <code>ef_search</code> = 10, 50, 200. Результати — у таблиці 4.</p>
<p class="cap">Таблиця 4 — Результати експериментів (%N% запитів)</p>
<table>
  <tr><th>Префікс запиту</th><th>Пошук</th><th>Recall@5</th><th>Recall@10</th><th>MRR</th></tr>
  %EXPROWS%
</table>

<h1>4 Результати та їх аналіз</h1>
<p>Остаточна конфігурація: bge-small-en-v1.5 з інструкцією для запитів, косинусна подібність, HNSW з <code>ef_search</code> = 10. <b>Recall@5 = %R5%</b> (%H5% із %N% запитів), <b>Recall@10 = %R10%</b> (%H10% із %N%).</p>
<p>Зміна <code>ef_search</code> від 10 до 200 нічого не змінила: HNSW збігається з точним перебором, бо колекція мала (%VEC% векторів). Інструкція bge не змінила recall, але підвищила MRR з %MP% до %MB%: правильний чанк частіше стоїть вище. Оскільки один запит дорівнює 5 п.п. recall, різницю в recall між варіантами слід вважати відсутньою, а перевагу інструкції за MRR — орієнтовною; префікс залишено, бо його радить автор моделі й він не погіршив підсумкових показників.</p>
<p>Запит q11 («How does the Sun produce energy by fusing hydrogen?») не знайдено в top-10: пошук повертає статті про Сонячну систему та зорі, а в обраному чанку <i>Nuclear fusion</i> про Сонце сказано коротко. Частково це наслідок розмітки з єдиним релевантним чанком. Запит q13 (ковалентний та іонний зв'язок) знайдено на 6-й позиції, q01 (припливи) — на 8-й. Через перекриття 15% відповідь іноді є й у сусідньому чанку, який не зараховано, що трохи занижує recall.</p>
<p><b>Обмеження.</b> Малий набір (%N% запитів), один релевантний чанк на запит, неповне охоплення тем корпусом (немає <i>DNA</i>, <i>Volcano</i>, <i>Photosynthesis</i>; такі запити виключено), англомовні запити й модель.</p>

<h1>Висновки</h1>
<p>Побудовано векторний індекс над %VEC% чанками (розмірність %DIM%, %DISK% МБ) на основі bge-small-en-v1.5 і Chroma; реалізовано команди <code>rag index</code>, <code>rag search</code>, <code>rag eval</code>. На наборі з %N% запитів Recall@5 = %R5%, Recall@10 = %R10%. Наближений індекс HNSW не поступається точному пошуку, а інструкція для запитів покращує ранжування (MRR %MP% → %MB%), але не recall. Основні обмеження — малий набір, одна релевантна відповідь на запит і неповне охоплення тем корпусом.</p>

<h1>Посилання на репозиторій</h1>
<p>Репозиторій GitHub: <code>https://github.com/aslavutai/rag-project-slavuta</code>, тег <code>lab-3</code>.</p>

<h1>Декларація щодо використання інструментів штучного інтелекту</h1>
<ol>
  <li><b>Сервіс і роль.</b> Claude Sonnet 5.5 (claude-sonnet-5-5, Anthropic) у середовищі Claude Code: код індексації, пошуку й оцінювання, автотести, чернетка оцінювального набору та цього звіту.</li>
  <li><b>Охоплені фрагменти.</b> Код у <code>src/rag/</code>, <code>scripts/</code>, <code>tests/</code>; запити й розмітка в <code>tests/eval-set.jsonl</code> запропоновані ШІ за текстом корпусу й затверджені автором; розділи звіту.</li>
  <li><b>Перевірка.</b> Індекс і пошук запущено на реальних даних; виконано 15 автотестів; HNSW зіставлено з точним перебором. Релевантність чанків і формулювання запитів автору слід перевіряти самостійно, бо від них залежить Recall.</li>
  <li><b>Спостереження.</b> ШІ швидко будує типовий конвеєр, але якість розмітки оцінювального набору виявляється лише на реальних даних.</li>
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
- Сховище: Chroma (persistent), косинусна подібність, HNSW (Hierarchical Navigable Small World; `max_neighbors` 16, `ef_construction` 100, `ef_search` 10).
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

| Префікс запиту | Пошук | Recall@5 | Recall@10 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|---|
%EXPMD%

Висновки: `ef_search` (10–200) не змінює результату, HNSW збігається з точним перебором на %VEC% векторах; інструкція bge підвищує MRR (середній обернений ранг) з %MP% до %MB%, але не recall. Різниця між варіантами в межах шуму (один запит = 5 п.п.).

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
