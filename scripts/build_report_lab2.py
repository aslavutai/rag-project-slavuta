# -*- coding: utf-8 -*-
"""Збирає reports/lab-2/report.html зі статистики стадій (щоб цифри у звіті не переписувались вручну).

Запуск: python scripts/build_report_lab2.py
PDF: Edge/Chrome headless (див. README розділ «Звіти») з вимкненими колонтитулами.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "reports" / "lab-2" / "artifacts"
sub = json.loads((A / "subset_stats.json").read_text(encoding="utf-8"))
cl = json.loads((A / "cleaning_stats.json").read_text(encoding="utf-8"))
ch = json.loads((A / "chunk_stats.json").read_text(encoding="utf-8"))
missing = len([l for l in (A / "missing_titles.txt").read_text(encoding="utf-8").splitlines() if l.strip()])
first = json.loads((ROOT / "data" / "chunks" / "chunks.jsonl").open(encoding="utf-8").readline())
first["text"] = first["text"][:90] + " …"
css = re.search(r"<style>.*?</style>", (ROOT / "reports" / "lab-1" / "report.html").read_text(encoding="utf-8"), re.S).group(0)


def n(x):
    return f"{x:,}".replace(",", " ")


def rows(items):
    return "\n".join(f"<tr><td>{i}</td><td>{w}</td><td>{n(c)}</td></tr>" for i, (w, c) in enumerate(items, 1))


roots = "\n".join(
    f"<tr><td>{r}</td><td>{v['subcats_kept']} з {v['subcats_total']}</td><td>{v['raw_articles']}</td><td>{v['new_unique']}</td></tr>"
    for r, v in sub["roots"].items())

review = [  # (назва, до, після, спостереження) — з reports/lab-2/artifacts/manual_review_sample.md
    ("Parts per million", 292, 248, "прибрано два рядки назв категорій; основний текст цілий"),
    ("Pollination", 11720, 11639, "прибрано References і п'ять категорій"),
    ("Sex", 6424, 6253, "прибрано Related pages, References і категорію"),
    ("Tar pit", 2477, 2421, "прибрано References і чотири категорії"),
    ("Ideal gas", 653, 625, "прибрано категорії; формула змінних (n, T, R, V, P) збережена"),
    ("Sagittarius (constellation)", 811, 681, "прибрано References і категорії; разом із ними втрачено короткий список «Deep-sky objects» (побічна втрата евристики)"),
    ("Ecliptic", 421, 386, "прибрано References і категорію"),
    ("Ditch", 1181, 1165, "прибрано категорії; вступну примітку «For use of the ditch…» збережено"),
    ("Rhizodeposition", 2643, 2633, "прибрано категорію «Soil»; бібліографічний список без заголовка залишився в тексті"),
    ("Scratch and sniff", 404, 393, "прибрано категорію «Chemistry»"),
]
review_rows = "\n".join(
    f"<tr><td>{i}</td><td>{t}</td><td>{b}</td><td>{a}</td><td>{o}</td></tr>"
    for i, (t, b, a, o) in enumerate(review, 1))

CHUNK_CODE = '''def chunk_document(text, size, overlap):
    spans = [(m.start(), m.end()) for m in WORD.finditer(text)]
    n = len(spans)
    if n == 0:
        return []
    step = max(1, round(size * (1 - overlap)))
    out, start = [], 0
    while True:
        end = min(start + size, n)
        out.append((spans[start][0], spans[end - 1][1], end - start))
        if end == n:
            return out
        start += step'''

TAIL_CODE = '''def cut_tail(text, tail_headings):
    headings = {h.lower() for h in tail_headings}
    lines = text.split("\\n")
    for i, ln in enumerate(lines):
        if ln.strip().lower() in headings:
            lines = lines[:i]
            break
    text = "\\n".join(lines).rstrip()
    paras = re.split(r"\\n\\s*\\n", text)
    if len(paras) > 1:
        last = [l.strip() for l in paras[-1].split("\\n") if l.strip()]
        if last and all(len(l.split()) <= 4 and not l.endswith(SENT_END) for l in last):
            paras = paras[:-1]
    return "\\n\\n".join(paras)'''

html = """<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<title>Звіт з лабораторної роботи №2</title>
%CSS%
</head>
<body>

<div class="title">
  <p>МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ</p>
  <p>ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ</p>
  <p>Кафедра програмної інженерії</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p><b>ЗВІТ</b></p>
  <p>з лабораторної роботи № 2</p>
  <p>з дисципліни «Технології розробки гібридних систем штучного інтелекту»</p>
  <p>на тему: «Розроблення RAG-системи. Збір даних»</p>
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
<p>Метою роботи є отримання, очищення та підготовка корпусу даних для подальшого індексування у RAG-системі: отримання даних із публічних джерел з документуванням ліцензії та походження, реалізація пайплайну очищення тексту, вибір і реалізація стратегії чанкування, документування корпусу у форматі data card.</p>
<p>Завдання роботи: (1) завантажити корпус, обраний у Лабораторній 1, обмеживши його 500–10 000 документів, та задокументувати джерело й ліцензію; (2) реалізувати очищення — нормалізація кодування до UTF-8, видалення HTML-розмітки, фільтрація документів коротших за 100 символів, ручна перевірка десяти випадкових документів; (3) реалізувати чанкування фіксованого розміру (200–500 токенів) з перекриттям 10–20% та метаданими; (4) зберегти корпус у форматі JSONL; (5) підготувати data card у файлі <code>reports/lab-2/data-card.md</code>.</p>

<h1>2 Стислі теоретичні відомості</h1>
<p>Підготовка даних для RAG-системи складається з чотирьох послідовних етапів: отримання, очищення, чанкування та збереження. Чанкуванням називають поділ довгих документів на семантично цілісні фрагменти, що індексуються незалежно. Найпростіша стратегія — чанкування фіксованого розміру: текст ділиться на блоки заздалегідь визначеної кількості токенів (зазвичай 200–500) із невеликим перекриттям сусідніх блоків (10–20% довжини чанка), яке зменшує ризик розірвати думку на межі блоків. Кожен чанк має зберігати метадані, достатні для пошуку й цитування: ідентифікатор документа-джерела, позицію в документі та стабільний ідентифікатор чанка.</p>
<p>Data card — стислий структурований документ, що описує набір даних із позицій придатності до використання. Підхід розвиває ідеї Model Cards [1] та Datasheets for Datasets [2]; розширену форму Data Cards запропоновано в [3].</p>

<h1>3 Хід виконання роботи</h1>

<h2>3.1 Завантаження корпусу</h2>
<p>Корпус — Simple English Wikipedia, знімок від 1 листопада 2023 р. (Hugging Face Hub, <code>wikimedia/wikipedia</code>, конфігурація <code>20231101.simple</code>, 241 787 статей). Ліцензія — CC BY-SA 3.0 та GFDL: вони дозволяють повторне поширення з указанням авторства та тією самою ліцензією, тому URL статті зберігається в метаданих кожного чанка.</p>
<p>Датасет не містить категорій, тому тематичну підмножину «природничі науки» відібрано за категоріями Simple Wikipedia через її API (стадія <code>rag ingest select</code>): для коренів Physics, Chemistry, Astronomy, Biology, Geology, Earth sciences взято статті кореня та його прямих підкатегорій, окрім шумових (особи, події, шаблони, заготовки, географія тощо). Заголовки зі списків, дат та іменованих астероїдів відкинуто. Результат за коренями наведено в таблиці 1.</p>
<p class="cap">Таблиця 1 — Відбір підмножини за категоріями</p>
<table>
  <tr><th>Корінь</th><th>Підкатегорій (відібрано з усіх)</th><th>Статей</th><th>Нових унікальних</th></tr>
  %ROOTS%
  <tr><td><b>Разом після дедуплікації та фільтра</b></td><td></td><td></td><td><b>%FINAL%</b></td></tr>
</table>
<p>Тексти завантажено стадією <code>rag ingest download</code>, що стрімить датасет і зберігає лише відібрані статті. У датасеті знайдено %RAW% із %FINAL% заголовків; решта (%MISSING%) відсутні (імовірно, це перенаправлення та статті, створені після знімка). Перелік наведено у файлі <code>reports/lab-2/artifacts/missing_titles.txt</code>. Обсяг робочого корпусу (%KEPT% документів після очищення) вкладається в обмеження 500–10 000.</p>

<h2 class="pb">3.2 Очищення</h2>
<p>Очищення реалізовано в модулі <code>src/rag/ingest/clean.py</code> (стадія <code>rag ingest clean</code>) і складається з кроків: (1) нормалізація кодування — Unicode NFC, прибирання керівних символів, заміна нерозривних та інших пробілів на звичайний; (2) видалення HTML — теги <code>&lt;ref&gt;…&lt;/ref&gt;</code> разом із вмістом та решта тегів через <code>beautifulsoup4</code>, HTML-сутності; (3) видалення службового хвоста; (4) нормалізація пробілів і порожніх рядків; (5) фільтрація документів коротших за %MINCH% символів.</p>
<p>Крок (3) не вимагається методичними вказівками, але необхідний: текст датасету завершується розділами References, Related pages, Other websites (у %TAILDOCS% із %RAW% документів) та блоком назв категорій, які не є змістом статті й додавали б шум у пошук. Службові розділи відрізаються за заголовком, а завершальний абзац із коротких рядків без розділових знаків вважається переліком категорій:</p>
<pre>%TAILCODE%</pre>
<p>Результати очищення наведено в таблиці 2.</p>
<p class="cap">Таблиця 2 — Результати очищення</p>
<table>
  <tr><th>Показник</th><th>Значення</th></tr>
  <tr><td>Документів до очищення</td><td>%RAW%</td></tr>
  <tr><td>Документів після очищення</td><td>%KEPT%</td></tr>
  <tr><td>Відкинуто як коротші за %MINCH% символів</td><td>%DROPPED%</td></tr>
  <tr><td>Документів із HTML або сутностями</td><td>%HTMLDOCS%</td></tr>
  <tr><td>Документів із відрізаним службовим хвостом</td><td>%TAILDOCS%</td></tr>
  <tr><td>Символів до / після</td><td>%CHB% / %CHA%</td></tr>
  <tr><td>Довжина документа: медіана / середня</td><td>%MEDW% / %MEANW% слів</td></tr>
  <tr><td>Документів коротших за 500 символів</td><td>%U500% із %KEPT%</td></tr>
</table>
<p><b>Ручний огляд.</b> Для перевірки якості очищення випадково обрано десять документів; файл <code>reports/lab-2/artifacts/manual_review_sample.md</code> містить початок і кінець кожного з них до та після очищення. Спостереження подано в таблиці 3.</p>
<p class="cap">Таблиця 3 — Ручний огляд десяти випадкових документів</p>
<table>
  <tr><th>№</th><th>Стаття</th><th>Символів до</th><th>Символів після</th><th>Спостереження</th></tr>
  %REVIEW%
</table>
<p>У десяти з десяти документів службовий хвіст і назви категорій прибрано, основний текст збережено. Виявлено два недоліки очищення: короткий перелік назв наприкінці статті може бути видалений разом із категоріями (у статті Sagittarius втрачено список «Deep-sky objects» — Trifid Nebula, NGC 6559 та ін.); бібліографія без заголовка References не розпізнається й залишається в тексті (у статті Rhizodeposition лишився список літератури з посиланнями DOI).</p>

<h2 class="pb">3.3 Чанкування</h2>
<p>Застосовано чанкування фіксованого розміру за словами (модуль <code>src/rag/ingest/chunk.py</code>): вікно <b>%SIZE% слів</b> (у межах 200–500), перекриття <b>%OVL%%</b> (крок %STEP% слів). Межі вікон визначаються за словами, але текст чанка береться з оригіналу за символьними зсувами, тому абзаци й переноси рядків зберігаються:</p>
<pre>%CHUNKCODE%</pre>
<p>Кожен чанк зберігає ідентифікатор документа-джерела (<code>doc_id</code>), порядковий номер у документі (<code>chunk_index</code>, з 0) та стабільний глобальний ідентифікатор <code>chunk_id</code> у форматі <code>&lt;doc_id&gt;-&lt;номер, 3 цифри&gt;</code>; додатково — заголовок, URL, кількість чанків документа, кількість слів і символьну позицію в очищеному тексті. Параметри чанкування задаються у <code>config/config.yaml</code>.</p>

<h2>3.4 Збереження у форматі JSONL</h2>
<p>Корпус збережено у файлі <code>data/chunks/chunks.jsonl</code> — один JSON-об'єкт на рядок. Розмір файлу ≈ 3,2 МБ, що значно менше за ліміт GitHub (100 МБ), тому файл закомічено в репозиторій. Приклад запису (текст скорочено):</p>
<pre>%EXAMPLE%</pre>

<h2>3.5 Data card</h2>
<p>Data card підготовлено у файлі <code>reports/lab-2/data-card.md</code>. Вона містить джерело та ліцензію, розмір корпусу до та після очищення, кількість чанків і середній розмір чанка, найчастотніші слова (топ-20, із стоп-словами й без них), відомі обмеження корпусу. Картку генерує скрипт <code>scripts/make_data_card.py</code> зі статистики стадій, тому цифри в ній збігаються з цим звітом.</p>

<h2>3.6 Структура проєкту та запуск стадій</h2>
<p>Код організовано як пакет <code>rag</code>; кожна стадія запускається з консолі окремо:</p>
<pre>rag ingest select | download | clean | chunk | all
rag status
python -m rag.ingest.clean        # без встановлення пакета (PYTHONPATH=src)</pre>
<p>Параметри (шляхи, чанкування, пороги) зібрано в <code>config/config.yaml</code>; для стадій <code>clean</code> і <code>chunk</code> написано автотести (<code>pytest</code>, 12 тестів). Повторний запуск конвеєра з нуля дав файли, ідентичні за контрольною сумою SHA-256.</p>

<h1>4 Результати</h1>
<p class="cap">Таблиця 4 — Підсумкові показники корпусу</p>
<table>
  <tr><th>Показник</th><th>Значення</th></tr>
  <tr><td>Документів у корпусі</td><td>%KEPT%</td></tr>
  <tr><td>Чанків</td><td>%CHUNKS%</td></tr>
  <tr><td>Середній / медіанний розмір чанка</td><td>%MEANC% / %MEDC% слів (мін. %MINC%, макс. %MAXC%)</td></tr>
  <tr><td>Чанків повного розміру (%SIZE% слів)</td><td>%FULL%</td></tr>
  <tr><td>Документів з одним чанком / з кількома</td><td>%SINGLE% / %MULTI% (макс. %MAXPD% чанків на документ)</td></tr>
  <tr><td>Усього слів / словник</td><td>%TOTW% / %VOCAB%</td></tr>
</table>
<p>Через те що більшість статей короткі (медіана %MEDW% слів), %SINGLE% документів дають лише один чанк, тому середній розмір чанка (%MEANC% слів) помітно менший за цільовий (%SIZE%). Це слід враховувати в Лабораторній 3: короткі чанки дають точніші, але менш контекстні вектори.</p>
<p class="cap">Таблиця 5 — Двадцять найчастотніших слів без стоп-слів</p>
<table>
  <tr><th>№</th><th>Слово</th><th>Кількість</th></tr>
  %TOPWORDS%
</table>
<p>Лідирують слова <code>energy</code>, <code>used</code>, <code>called</code>, <code>earth</code>, <code>water</code>, <code>light</code>, <code>mass</code>, що відповідає тематиці природничих наук. Повний перелік (зі стоп-словами) наведено в data card.</p>

<h1>Висновки</h1>
<p>У роботі реалізовано повний конвеєр підготовки даних для RAG-системи: відбір тематичної підмножини Simple English Wikipedia за категоріями (%FINAL% заголовків), завантаження (%RAW% статей), очищення (залишилось %KEPT% документів) та чанкування (%CHUNKS% чанків по %SIZE% слів із перекриттям %OVL%%). Окремо від вимог методички введено відрізання службового хвоста статей, що зменшило шум у тексті; ручний огляд десяти документів підтвердив коректність очищення та виявив два обмеження евристики. Корпус збережено у форматі JSONL з метаданими, достатніми для цитування, і задокументовано у data card. Основне обмеження корпусу — короткі статті: %U500% із %KEPT% документів коротші за 500 символів, тому реальний середній розмір чанка (%MEANC% слів) менший за цільовий. Код організовано як пакет із консольними стадіями, параметрами в єдиному конфігураційному файлі та автотестами, а відтворюваність підтверджено збігом контрольних сум після повторного запуску.</p>

<h1>Посилання на репозиторій</h1>
<p>Репозиторій GitHub: <code>https://github.com/aslavutai/rag-project-slavuta</code>, тег <code>lab-2</code>.</p>

<h1>Декларація щодо використання інструментів штучного інтелекту</h1>
<ol>
  <li><b>Сервіси та моделі.</b> Claude Sonnet 5.5 (ідентифікатор claude-sonnet-5-5, Anthropic) у середовищі Claude Code.</li>
  <li><b>Роль.</b> Розробка коду стадій відбору, завантаження, очищення та чанкування; написання автотестів; реструктуризація репозиторію (пакет, консольна команда, конфігурація); генерація data card зі статистики; підготовка чернетки цього звіту; діагностика проблем (обмеження частоти запитів до API, кодування шляху на Windows).</li>
  <li><b>Охоплені фрагменти.</b> Увесь код у <code>src/rag/</code>, <code>scripts/</code>, <code>tests/</code>, файли <code>reports/lab-2/data-card.md</code> та розділи цього звіту; спостереження в таблиці 3 сформульовано за участі ШІ.</li>
  <li><b>Перевірка.</b> Усі стадії запущено на реальних даних; виконано 12 автотестів; повторний запуск конвеєра з нуля порівняно за SHA-256 (збіг для файлів відбору, завантаження, очищення та чанків); кількість статей і розмір датасету звірено з відповіддю API Hugging Face; для перевірки очищення створено вибірку з десяти документів (до/після). Виявлені та виправлені помилки: перший обхід категорій на глибину 2 дав занадто «шумний» результат (23 446 статей, серед них землетруси й станції метро), тому підхід змінено на прямі підкатегорії зі списком виключень.</li>
  <li><b>Спостереження.</b> ШІ швидко створює структуру проєкту й типовий код, але евристики обробки даних (відбір за категоріями, відрізання хвоста) потребують перевірки на реальних зразках: саме огляд вибірки виявив побічні втрати. Твердження ШІ про дані й ліцензії слід звіряти з першоджерелами.</li>
</ol>

<h1>Перелік використаних джерел</h1>
<ol>
  <li>Mitchell M., Wu S., Zaldivar A. et al. Model Cards for Model Reporting // Proceedings of the Conference on Fairness, Accountability, and Transparency. New York : ACM, 2019. С. 220–229.</li>
  <li>Gebru T., Morgenstern J., Vecchione B. et al. Datasheets for Datasets // Communications of the ACM. 2021. Т. 64, № 12. С. 86–92.</li>
  <li>Pushkarna M., Zaldivar A., Kjartansson O. Data Cards: Purposeful and Transparent Dataset Documentation for Responsible AI. URL: https://doi.org/10.48550/arXiv.2204.01075</li>
  <li>Hugging Face. wikimedia/wikipedia — картка набору даних. URL: https://huggingface.co/datasets/wikimedia/wikipedia</li>
  <li>Hugging Face Datasets — документація. URL: https://huggingface.co/docs/datasets/loading</li>
  <li>LangChain Text Splitters — довідник стратегій чанкування. URL: https://python.langchain.com/docs/concepts/text_splitters/</li>
</ol>

</body>
</html>
"""

example = json.dumps(first, ensure_ascii=False, indent=1)
repl = {
    "%CSS%": css + "\n<style>h2.pb { page-break-before: always; }</style>", "%ROOTS%": roots, "%REVIEW%": review_rows, "%TOPWORDS%": rows(ch["top20_words_no_stopwords"]),
    "%TAILCODE%": TAIL_CODE.replace("<", "&lt;").replace(">", "&gt;"),
    "%CHUNKCODE%": CHUNK_CODE.replace("<", "&lt;").replace(">", "&gt;"),
    "%EXAMPLE%": example.replace("<", "&lt;").replace(">", "&gt;"),
    "%FINAL%": n(sub["final"]), "%RAW%": n(cl["raw_docs"]), "%MISSING%": str(missing),
    "%KEPT%": n(cl["kept_docs"]), "%DROPPED%": str(cl["dropped_short"]), "%MINCH%": str(cl["min_chars_threshold"]),
    "%HTMLDOCS%": str(cl["docs_with_html_or_entities"]), "%TAILDOCS%": n(cl["docs_with_tail_removed"]),
    "%CHB%": n(cl["chars_before_total"]), "%CHA%": n(cl["chars_after_total"]),
    "%MEDW%": str(cl["median_words"]), "%MEANW%": str(cl["mean_words"]), "%U500%": str(cl["under_500"]),
    "%SIZE%": str(ch["chunk_size_words"]), "%OVL%": str(int(ch["overlap_ratio"] * 100)), "%STEP%": str(ch["step_words"]),
    "%CHUNKS%": n(ch["chunks"]), "%MEANC%": str(ch["mean_chunk_words"]), "%MEDC%": str(ch["median_chunk_words"]),
    "%MINC%": str(ch["min_chunk_words"]), "%MAXC%": str(ch["max_chunk_words"]), "%FULL%": n(ch["chunks_full_size"]),
    "%SINGLE%": n(ch["docs_single_chunk"]), "%MULTI%": n(ch["docs_multi_chunk"]), "%MAXPD%": str(ch["max_chunks_per_doc"]),
    "%TOTW%": n(ch["total_words"]), "%VOCAB%": n(ch["vocabulary"]),
}
for k in sorted(repl, key=len, reverse=True):
    html = html.replace(k, repl[k])
left = re.findall(r"%[A-Z0-9]+%", html)
assert not left, left
(ROOT / "reports" / "lab-2" / "report.html").write_text(html, encoding="utf-8")
print("report.html записано,", len(html), "символів")
