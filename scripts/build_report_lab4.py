# -*- coding: utf-8 -*-
"""Збирає reports/lab-4/report.html (для PDF) і report.md з артефактів Лаб. 4.

Запуск: python scripts/build_report_lab4.py
Вхід: reports/lab-4/artifacts/{retrievers,retrieval_examples,answers}.json
PDF: Edge/Chrome headless з вимкненими колонтитулами (як для Лаб. 2–3).
"""
import html as H
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "reports" / "lab-4" / "artifacts"
ret = json.loads((A / "retrievers.json").read_text(encoding="utf-8"))
rex = json.loads((A / "retrieval_examples.json").read_text(encoding="utf-8"))
ans = json.loads((A / "answers.json").read_text(encoding="utf-8"))
css = re.search(r"<style>.*?</style>", (ROOT / "reports" / "lab-1" / "report.html").read_text(encoding="utf-8"), re.S).group(0)
e = H.escape


def pct(x):
    return f"{x * 100:.0f}%"


def dec(x, nd=3):
    return f"{x:.{nd}f}".replace(".", ",")


def tidy(s):
    return " ".join(s.split())


rows = {r["retriever"]: r for r in ret["rows"]}
NAMES = {"dense": "Щільний (dense)", "bm25": "BM25", "hybrid": "Гібридний (RRF)"}
ret_html = "\n  ".join(f"<tr><td>{NAMES[n]}</td><td>{pct(r['recall@5'])}</td><td>{pct(r['recall@10'])}</td><td>{dec(r['mrr'])}</td></tr>"
                       for n, r in rows.items())
ret_md = "\n".join(f"| {NAMES[n]} | {pct(r['recall@5'])} | {pct(r['recall@10'])} | {dec(r['mrr'])} |" for n, r in rows.items())

fr = ret["first_rank"]
ids = list(fr["dense"])
only_bm = [q for q in ids if fr["bm25"][q] and (not fr["dense"][q] or fr["bm25"][q] < fr["dense"][q])]
only_dn = [q for q in ids if fr["dense"][q] and (not fr["bm25"][q] or fr["dense"][q] < fr["bm25"][q])]


def titles(hits):
    return "; ".join(f"{h['title']}" for h in hits)


rex_html = "\n  ".join(f"<tr><td>{e(r['query'])}</td><td>{e(titles(r['dense']))}</td><td>{e(titles(r['bm25']))}</td><td>{e(titles(r['hybrid']))}</td></tr>" for r in rex)
rex_md = "\n".join(f"| {r['query']} | {titles(r['dense'])} | {titles(r['bm25'])} | {titles(r['hybrid'])} |" for r in rex)

STATUS = {"answer": "відповідь із цитуванням", "refusal": "відмова (джерел недостатньо)", "uncertain": "невпевнено"}


def ans_block(i, r):
    src = "; ".join(f"[{c['n']}] {c['title']} (<code>{c['chunk_id']}</code>)" for c in r["citations"]) or "—"
    ctx = "; ".join(f"[{x['n']}] {x['title']}" for x in r["retrieved"])
    return (f"<div class=\"ans\"><p><b>{i}. {e(r['query'])}</b></p>"
            f"<p><i>Знайдені чанки:</i> {e(ctx)}</p>"
            f"<p><i>Статус:</i> {STATUS[r['status']]}; спроб: {len(r['attempts'])}; {dec(r['seconds'], 1)} с</p>"
            f"<p><i>Відповідь:</i> {e(tidy(r['answer']))}</p>"
            f"<p><i>Цитовані джерела:</i> {src}</p></div>")


def ans_md(i, r):
    src = "; ".join(f"[{c['n']}] {c['title']} (`{c['chunk_id']}`)" for c in r["citations"]) or "—"
    ctx = "; ".join(f"[{x['n']}] {x['title']}" for x in r["retrieved"])
    return (f"**{i}. {r['query']}**\n\n- Знайдені чанки: {ctx}\n- Статус: {STATUS[r['status']]}; спроб: {len(r['attempts'])}; {dec(r['seconds'], 1)} с\n"
            f"- Відповідь: {tidy(r['answer'])}\n- Цитовані джерела: {src}\n")


n_ans = sum(1 for r in ans if r["status"] == "answer")
n_ref = sum(1 for r in ans if r["status"] == "refusal")
n_unc = sum(1 for r in ans if r["status"] == "uncertain")
V = {
    "%RET%": ret_html, "%REX%": rex_html, "%ANS%": "\n".join(ans_block(i, r) for i, r in enumerate(ans, 1)),
    "%D5%": pct(rows["dense"]["recall@5"]), "%B5%": pct(rows["bm25"]["recall@5"]), "%H5%": pct(rows["hybrid"]["recall@5"]),
    "%D10%": pct(rows["dense"]["recall@10"]), "%B10%": pct(rows["bm25"]["recall@10"]), "%H10%": pct(rows["hybrid"]["recall@10"]),
    "%DM%": dec(rows["dense"]["mrr"]), "%BM%": dec(rows["bm25"]["mrr"]), "%HM%": dec(rows["hybrid"]["mrr"]),
    "%ONLYBM%": ", ".join(only_bm), "%ONLYDN%": ", ".join(only_dn),
    "%NANS%": str(len(ans)), "%NA%": str(n_ans), "%NR%": str(n_ref), "%NU%": str(n_unc),
    "%N%": str(ret["queries"]),
}

html = """<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<title>Звіт з лабораторної роботи №4</title>
%CSS%
</head>
<body>

<div class="title" style="min-height:245mm; display:flex; flex-direction:column;">
  <p>МІНІСТЕРСТВО ОСВІТИ І НАУКИ УКРАЇНИ</p>
  <p>ХАРКІВСЬКИЙ НАЦІОНАЛЬНИЙ УНІВЕРСИТЕТ РАДІОЕЛЕКТРОНІКИ</p>
  <p>Кафедра програмної інженерії</p>
  <p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p>
  <p><b>ЗВІТ</b></p>
  <p>з лабораторної роботи № 4</p>
  <p>з дисципліни «Технології розробки гібридних систем штучного інтелекту»</p>
  <p>на тему: «Розроблення RAG-системи. Алгоритми пошуку»</p>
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
<p>Метою роботи є реалізація повного циклу «пошук → генерація» у RAG-системі з безкоштовною локальною моделлю. Завдання: (1) щільний пошук top-K; (2) розріджений пошук BM25 і порівняння з щільним на 3–5 прикладах; (3) гібридний пошук через RRF (k = 60); (4) генерація з 3–5 чанками, цитуванням за номерами та відмовою за браку контексту; (5) контракт виходу моделі з перевіркою цитат; (6) єдиний CLI-скрипт, що виводить структуровану відповідь у консоль або JSON.</p>

<h1>2 Стислі теоретичні відомості</h1>
<p><b>BM25</b> (Best Matching 25) оцінює чанк за частотою слів запиту в ньому та їхньою рідкісністю в корпусі (обернена частота документів, IDF), зменшуючи вплив довжини чанка. Метод добре знаходить точні терміни, але не розуміє синонімів. <b>Щільний пошук</b> порівнює вектори запиту й чанків і краще працює з перефразованими запитами.</p>
<p><b>RRF</b> (Reciprocal Rank Fusion) [4] об'єднує списки результатів за позиціями: score(d) = Σ 1/(k + rank<sub>i</sub>(d)), k = 60. Оцінки не використовуються, бо косинусна близькість і оцінка BM25 мають різні шкали. <b>Контракт виходу</b> — це визначений формат відповіді моделі та її перевірка детермінованим кодом: текст із посиланнями [n], перевірка, що n належать до наданих джерел, і задана поведінка за порушення.</p>

<h1>3 Хід виконання роботи</h1>

<h2>3.1 Реалізовані компоненти</h2>
<p class="cap">Таблиця 1 — Компоненти системи</p>
<table>
  <tr><th>Компонент</th><th>Файл</th><th>Призначення</th></tr>
  <tr><td>Щільний пошук</td><td><code>retrieval/dense.py</code></td><td>top-K за косинусною близькістю (індекс Chroma з Лаб. 3)</td></tr>
  <tr><td>BM25</td><td><code>retrieval/sparse.py</code></td><td><code>rank_bm25</code>; токени в нижньому регістрі без стоп-слів; індекс у пам'яті з <code>chunks.jsonl</code></td></tr>
  <tr><td>Гібридний пошук</td><td><code>retrieval/hybrid.py</code></td><td>RRF, k = 60, по 50 кандидатів від кожного ретривера</td></tr>
  <tr><td>Промпт</td><td><code>generation/prompt.py</code></td><td>4 пронумеровані чанки, правила цитування та дослівної відмови</td></tr>
  <tr><td>Модель</td><td><code>generation/ollama_client.py</code></td><td>Ollama, <code>llama3.2:3b</code>, температура 0, вікно контексту 8192 токени</td></tr>
  <tr><td>Контракт</td><td><code>generation/contract.py</code>, <code>ask.py</code></td><td>парсинг [n], перевірка належності до чанків, одна повторна спроба, інакше «невпевнено»</td></tr>
  <tr><td>CLI</td><td><code>cli.py</code></td><td><code>rag search --retriever</code>, <code>rag ask [--json]</code>, <code>rag compare</code></td></tr>
</table>
<p>Контракт працює так: відповідь коректна, якщо це дослівна відмова або текст із хоча б одним посиланням [n], де кожне n у межах 1…4. Інакше моделі надсилається уточнення з переліком порушень; після другої невдачі повертається статус «невпевнено» без цитат. Чотири чанки взято, бо методичка вимагає 3–5; вікно контексту збільшено до 8192, бо типові 4096 токенів обрізали б промпт.</p>

<h2>3.2 Порівняння ретриверів</h2>
<p>Три ретривери виміряно на оцінювальному наборі з Лаб. 3 (%N% запитів, ті самі метрики). Результати — у таблиці 2, приклади видачі на чотирьох запитах — у таблиці 3.</p>
<p class="cap">Таблиця 2 — Якість пошуку на оцінювальному наборі (%N% запитів)</p>
<table>
  <tr><th>Ретривер</th><th>Recall@5</th><th>Recall@10</th><th>MRR</th></tr>
  %RET%
</table>
<p>Гібридний пошук дав найкращі Recall@5 (%H5% проти %D5% у щільного й %B5% у BM25) та MRR (%HM% проти %DM% і %BM%). BM25 випередив щільний пошук на запитах %ONLYBM% (точні терміни: <i>Ionic bond</i>, <i>Plate tectonics</i>), щільний — на %ONLYDN% (перефразування: «Why do ocean levels rise and fall every day?» — BM25 не знайшов нічого релевантного). Запит q11 про синтез на Сонці не знайшов жоден із трьох.</p>
<p class="cap">Таблиця 3 — Приклади видачі (top-3, назви статей)</p>
<table>
  <tr><th>Запит</th><th>Щільний</th><th>BM25</th><th>Гібридний</th></tr>
  %REX%
</table>

<h2 class="pb">3.3 Приклади роботи системи</h2>
<p>Система запущена на %NANS% запитах (<code>scripts/make_lab4_examples.py</code>, гібридний пошук, 4 чанки). Перші п'ять запитів узято з оцінювального набору, де ретривери відрізняються або відповідь очікувана; останні два — із предметами, яких у корпусі немає, для перевірки відмови. Набір запитів зафіксовано до запуску й не змінювався.</p>
%ANS%

<h1>4 Результати та їх аналіз</h1>
<p>Із %NANS% запитів система дала %NA% відповідей із цитуванням і %NR% відмови; статусу «невпевнено» не було, повторні спроби не знадобилися.</p>
<p><b>Сильні сторони.</b> (1) Гібридний пошук надійніший за кожен метод окремо: він підтягує чанк, який один із методів поставив низько. (2) Відповіді короткі, з номерами джерел, які можна перевірити за посиланнями. (3) Запит про чемпіонат світу з футболу чесно відхилено, а контракт гарантує, що цитовані номери існують.</p>
<p><b>Слабкі сторони.</b></p>
<ul>
  <li><b>Вигадані подробиці при формально коректному цитуванні.</b> На запит про фотосинтез у корпусі немає статті <i>Photosynthesis</i>, і очікувалася відмова. Модель відповіла за чанком <i>Bioenergetics</i>, у якому фотосинтез згадано лише одним реченням, і додала хлоропласти, хлорофіл, кисень та світлові реакції, яких у джерелі немає. Контракт це не виявив: він перевіряє існування номера, а не те, що твердження випливає з чанка.</li>
  <li><b>Відмова через пошук.</b> На запит про припливи система відмовила: стаття про припливи за гібридного пошуку стоїть п'ятою, а моделі передано чотири чанки. Збільшення кількості чанків до п'яти виправило б цей приклад, але ми його не підбирали під результат.</li>
  <li><b>Формат.</b> Мала модель інколи залишає посилання окремим рядком після відповіді (<i>[1]</i>, <i>[2]</i>); контракт це допускає.</li>
  <li><b>Швидкість.</b> Відповідь на CPU займає 7–45 с; перший виклик довший через завантаження моделі.</li>
  <li><b>Обмеження оцінювання.</b> Retrieval виміряно на %N% запитах із одним релевантним чанком; якість генерації оцінено вручну на %NANS% прикладах, тож це якісні, а не статистичні висновки.</li>
</ul>

<h1>Висновки</h1>
<p>Реалізовано щільний пошук, BM25 та гібридний пошук RRF; на оцінювальному наборі гібридний метод найкращий (Recall@5 %H5%, Recall@10 %H10%, MRR %HM%). Побудовано генерацію через Ollama (<code>llama3.2:3b</code>) із цитуванням, відмовою та контрактом виходу, який перевіряє існування цитованих джерел і дає одну повторну спробу. Спостережено головне обмеження: контракт не ловить твердження, що виходять за межі джерела; для цього потрібна окрема перевірка відповідності відповіді чанкам (наприклад, друга модель-суддя), що може бути темою наступної роботи.</p>

<h1>Посилання на репозиторій</h1>
<p>Репозиторій GitHub: <code>https://github.com/aslavutai/rag-project-slavuta</code>, тег <code>lab-4</code>.</p>

<h1>Декларація щодо використання інструментів штучного інтелекту</h1>
<ol>
  <li><b>Сервіс і роль.</b> Claude Sonnet 5.5 (claude-sonnet-5-5, Anthropic) у середовищі Claude Code: код пошуку, генерації та контракту, автотести, скрипти й чернетка цього звіту.</li>
  <li><b>Охоплені фрагменти.</b> Код у <code>src/rag/</code>, <code>scripts/</code>, <code>tests/</code>; розділи звіту; добір запитів для прикладів.</li>
  <li><b>Перевірка.</b> Ретривери виміряно на оцінювальному наборі; запущено 28 автотестів і 7 живих запитів до моделі; відповіді переглянуто вручну. Коректність відповідей щодо джерел автору слід перевіряти самостійно.</li>
  <li><b>Спостереження.</b> ШІ швидко збирає конвеєр, але формальна перевірка цитат не гарантує правдивості відповіді.</li>
</ol>

<h1>Перелік використаних джерел</h1>
<ol>
  <li>Ollama — документація. URL: https://ollama.com/</li>
  <li>Python-бібліотека ollama. URL: https://github.com/ollama/ollama-python</li>
  <li>Пакет rank_bm25. URL: https://github.com/dorianbrown/rank_bm25</li>
  <li>Cormack G., Clarke C., Buettcher S. Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods // SIGIR 2009. URL: https://dl.acm.org/doi/10.1145/1571941.1572114</li>
  <li>Lewis P., Perez E., Piktus A. et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks // NeurIPS 2020.</li>
</ol>

</body>
</html>
"""

md = """# Лабораторна робота № 4. Алгоритми пошуку та генерація

Студент: Славута Антон, ст. гр. ІПЗзм-26-1. Повний звіт для здачі — `reports/lab-4/report.pdf` (генерується з `report.html`).

## Компоненти

- `retrieval/dense.py` — щільний пошук (Chroma, Лаб. 3); `retrieval/sparse.py` — BM25 (`rank_bm25`, нижній регістр, без стоп-слів, індекс у пам'яті); `retrieval/hybrid.py` — RRF (Reciprocal Rank Fusion), k = 60.
- `generation/prompt.py` — 4 пронумеровані чанки, цитування [n], дослівна відмова; `generation/ollama_client.py` — Ollama, `llama3.2:3b`; `generation/contract.py` + `ask.py` — перевірка цитат, одна повторна спроба, інакше «невпевнено».
- CLI: `rag search --retriever dense|bm25|hybrid`, `rag ask "запит" [--json файл]`, `rag compare`.

## Порівняння ретриверів (%N% запитів)

| Ретривер | Recall@5 | Recall@10 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|
%RETMD%

BM25 кращий за щільний на запитах %ONLYBM%, щільний — на %ONLYDN%. Запит q11 не знайшов жоден.

### Приклади видачі (top-3)

| Запит | Щільний | BM25 | Гібридний |
|---|---|---|---|
%REXMD%

## Приклади відповідей (гібридний пошук, 4 чанки)

%ANSMD%

## Аналіз

- Із %NANS% запитів: %NA% відповідей із цитуванням, %NR% відмови, %NU% «невпевнено».
- Сильні сторони: гібридний пошук надійніший за кожен метод окремо; відповіді короткі й із джерелами; позакорпусний запит про футбол відхилено.
- Слабкі: на запит про фотосинтез модель додала подробиці, яких немає в чанку *Bioenergetics*, а контракт перевіряє лише існування номера цитати; на запит про припливи — відмова через те, що потрібна стаття стоїть п'ятою, а моделі передано чотири чанки; відповідь на CPU 7–45 с.

## Відтворення

```
rag search "запит" --retriever hybrid
rag ask "Why can nothing travel faster than light?" --json out.json
rag compare
```
"""

V["%RETMD%"] = ret_md
V["%REXMD%"] = rex_md
V["%ANSMD%"] = "\n".join(ans_md(i, r) for i, r in enumerate(ans, 1))
html = html.replace("%CSS%", css + "\n<style>h2.pb { page-break-before: always; } table, .cap { page-break-inside: avoid; } .cap { page-break-after: avoid; } .ans { border:1px solid #ccc; padding:2mm 4mm; margin:3mm 0; page-break-inside:avoid; } .ans p { margin:1mm 0; text-indent:0; }</style>")
for k in sorted(V, key=len, reverse=True):
    html = html.replace(k, V[k])
    md = md.replace(k, V[k])
for name, text in (("html", html), ("md", md)):
    left = re.findall(r"%[A-Z0-9]+%", text)
    assert not left, (name, left)
(ROOT / "reports" / "lab-4" / "report.html").write_text(html, encoding="utf-8")
(ROOT / "reports" / "lab-4" / "report.md").write_text(md, encoding="utf-8")
print("report.html та report.md записано")
