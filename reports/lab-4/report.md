# Лабораторна робота № 4. Алгоритми пошуку та генерація

Студент: Славута Антон, ст. гр. ІПЗзм-26-1. Повний звіт для здачі — `reports/lab-4/report.pdf` (генерується з `report.html`).

## Компоненти

- `retrieval/dense.py` — щільний пошук (Chroma, Лаб. 3); `retrieval/sparse.py` — BM25 (`rank_bm25`, нижній регістр, без стоп-слів, індекс у пам'яті); `retrieval/hybrid.py` — RRF (Reciprocal Rank Fusion), k = 60.
- `generation/prompt.py` — 4 пронумеровані чанки, цитування [n], дослівна відмова; `generation/ollama_client.py` — Ollama, `llama3.2:3b`; `generation/contract.py` + `ask.py` — перевірка цитат, одна повторна спроба, інакше «невпевнено».
- CLI: `rag search --retriever dense|bm25|hybrid`, `rag ask "запит" [--json файл]`, `rag compare`.

## Порівняння ретриверів (20 запитів)

| Ретривер | Recall@5 | Recall@10 | MRR (Mean Reciprocal Rank) |
|---|---|---|---|
| Щільний (dense) | 85% | 95% | 0,750 |
| BM25 | 90% | 90% | 0,743 |
| Гібридний (RRF) | 95% | 95% | 0,793 |

BM25 кращий за щільний на запитах q04, q08, q13, q20, щільний — на q01, q05, q14, q15. Запит q11 не знайшов жоден.

### Приклади видачі (top-3)

| Запит | Щільний | BM25 | Гібридний |
|---|---|---|---|
| Why do ocean levels rise and fall every day? | Global warming; Upwelling; Ocean surface wave | Beringia; Celestial sphere; Beringia | Upwelling; Global warming; Rodinia |
| What is the difference between covalent and ionic bonds? | Ionic compound; Polar bond; Covalent bond | Ionic bond; Chemical bond; Covalent bond | Ionic bond; Ionic compound; Chemical bond |
| How is momentum calculated? | Momentum; Momentum; Momentum | Elastic collision; Momentum; Momentum | Momentum; Momentum; Momentum |
| What happens to an oceanic plate when it meets a continental plate? | Land; Plate tectonics; Plate tectonics | Plate tectonics; Plate tectonics; Plate tectonics | Plate tectonics; Plate tectonics; Plate tectonics |

## Приклади відповідей (гібридний пошук, 4 чанки)

**1. Why can nothing travel faster than light?**

- Знайдені чанки: [1] Speed of light; [2] Speed of light; [3] Luminiferous aether; [4] Speed of light
- Статус: відповідь із цитуванням; спроб: 1; 6,7 с
- Відповідь: The speed of light is the same for all observers, which means that nothing can go faster than the speed of light. This is a consequence of Albert Einstein's work on the theory of special relativity. According to Einstein's theory, the speed of light is the universal speed limit, and no object with mass can reach or exceed this speed. [2][4]
- Цитовані джерела: [2] Speed of light (`4322-002`); [4] Speed of light (`4322-004`)

**2. What is the difference between covalent and ionic bonds?**

- Знайдені чанки: [1] Ionic bond; [2] Ionic compound; [3] Chemical bond; [4] Polar bond
- Статус: відповідь із цитуванням; спроб: 1; 14,6 с
- Відповідь: Covalent bonds are formed when atoms share electrons, whereas ionic bonds are formed when there is a transfer of electrons between atoms, resulting in the formation of oppositely charged ions. [1][2] [1] [2]
- Цитовані джерела: [1] Ionic bond (`38077-000`); [2] Ionic compound (`6039-000`)

**3. Why do ocean levels rise and fall every day?**

- Знайдені чанки: [1] Upwelling; [2] Global warming; [3] Rodinia; [4] Land bridge
- Статус: відмова (джерел недостатньо); спроб: 1; 12,1 с
- Відповідь: I cannot answer this from the provided sources.
- Цитовані джерела: —

**4. How is a neutron star formed?**

- Знайдені чанки: [1] Neutron star; [2] Star; [3] Astronomy; [4] Atomic nucleus
- Статус: відповідь із цитуванням; спроб: 1; 20,6 с
- Відповідь: A neutron star is what is left of a huge star which exploded as a supernova. [1]
- Цитовані джерела: [1] Neutron star (`26182-000`)

**5. What does entropy measure?**

- Знайдені чанки: [1] Entropy; [2] Second law of thermodynamics; [3] Second law of thermodynamics; [4] Laws of thermodynamics
- Статус: відповідь із цитуванням; спроб: 1; 19,6 с
- Відповідь: Entropy is a measure of the number of possible arrangements the atoms in a system can have, or a measure of uncertainty or randomness. It is also a measure of the spread of matter and energy to everywhere they have access. In thermodynamics, entropy is a measure of how organized or disorganized energy is in a system of atoms or molecules. [1]
- Цитовані джерела: [1] Entropy (`41462-000`)

**6. How does photosynthesis work in plants?**

- Знайдені чанки: [1] Bioenergetics; [2] Light curve; [3] Chemical potential; [4] Biological pigment
- Статус: відповідь із цитуванням; спроб: 1; 20,0 с
- Відповідь: Photosynthesis is the process by which plants convert energy from the sun into stored energy in the form of chemical bonds, specifically in the bonds between the phosphates in Adenosine Triphosphate (ATP). This process occurs in the chloroplasts of plant cells, where chlorophyll absorbs light energy and transfers it to other molecules, ultimately producing ATP and releasing oxygen as a byproduct. The energy from the sun is converted into chemical energy through a series of light-dependent and light-independent reactions. The energy is then stored in the ATP, which is used by the plant to perform various life functions. [1]
- Цитовані джерела: [1] Bioenergetics (`942292-000`)

**7. Who won the 2018 FIFA World Cup?**

- Знайдені чанки: [1] Africa-Eurasia; [2] Physics; [3] Salar de Uyuni; [4] International Biology Olympiad
- Статус: відмова (джерел недостатньо); спроб: 1; 8,0 с
- Відповідь: I cannot answer this from the provided sources.
- Цитовані джерела: —


## Аналіз

- Із 7 запитів: 5 відповідей із цитуванням, 2 відмови, 0 «невпевнено».
- Сильні сторони: гібридний пошук надійніший за кожен метод окремо; відповіді короткі й із джерелами; позакорпусний запит про футбол відхилено.
- Слабкі: на запит про фотосинтез модель додала подробиці, яких немає в чанку *Bioenergetics*, а контракт перевіряє лише існування номера цитати; на запит про припливи — відмова через те, що потрібна стаття стоїть п'ятою, а моделі передано чотири чанки; відповідь на CPU 7–45 с.

## Відтворення

```
rag search "запит" --retriever hybrid
rag ask "Why can nothing travel faster than light?" --json out.json
rag compare
```
