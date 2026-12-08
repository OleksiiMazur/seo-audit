## Report sections

### Final report `out/ex-agency.test/<date>-report.md` → 1. Summary (one line added)

```
- Observation, not a task: "wordpress wartung kosten" → https://ex-agency.test/wartung/ - average position 8.4 over 28 days (640 impressions; step 2, 2026-11-02 .. 2026-11-29) and 8.4 over 90 days (1,920 impressions; step 3): no visible movement. A position depends on Google and weeks of data, so no date for position 3 can be set. Look again on 2026-12-30: `python3 -I scripts/run.py recheck out/ex-agency.test/2026-12-02-gsc/report.md` (first 28-day window without overlap, 2026-11-30 .. 2026-12-27; data arrive about 3 days late: the run of 2026-12-02 had data up to 2026-11-29). Owner to confirm: when /wartung/ last changed.
```

### gsc task report `out/ex-agency.test/2026-12-02-gsc/report.md` → Findings, Questions for the owner, Candidates checked and dropped

Nothing added for this query:
- **Not a finding:** this report shows where /wartung/ ranks, not why, so no change can be written; and a position never goes into "Done when", only into "Watch" of a finding that has a real change.
- **Not an owner question:** one page gets the query (it is not in the "several pages on one query" list), so there is no choice to make.
- **Not dropped:** it is true and it matters (a money query at position 4-20). Its place is the Summary line above; the gsc task report has no Summary section, so the line goes into the final report.

## Reply to the person

Задачу з датою не вписав: коли сайт буде на 3-му місці, не може сказати ніхто, місце у видачі визначає Google. Натомість у зведенні звіту — один рядок спостереження з датою, коли подивитися знову.

### Чому не задача
- **Задача** — це зміна, яку хтось робить і того ж дня бачить, що вона спрацювала.
- **Місце у видачі** так не перевіряється: воно залежить від Google і тижнів даних. Задачу «3-тє місце до дати» не можна було б закрити, лише переносити.

### Три числа
- **8,4** — середнє місце за запитом «wordpress wartung kosten» (скільки коштує підтримка WordPress) за 28 днів. **За 90 днів — так само 8,4:** помітного руху немає.
- **640 показів за 28 днів** — даних достатньо, середньому можна вірити.
- **30.12** — коли дивитися знову: тоді буде перший повний місяць нових даних (30.11–27.12), Google віддає їх із запізненням ≈ 3 дні.

### Що можна сказати клієнтові
- «Дату для 3-го місця чесно не назве ніхто: місце визначає Google.»
- «Зараз сторінка Wartung у середньому на 8-му місці, і за три місяці так само. Щоб її рушити, треба знайти, що змінити на самій сторінці. 30.12 подивимось, що змінилось.»

Числа — зі звіту від 02.12 (дані до 29.11). Перед відповіддю клієнтові варто повторити перевірку: тут я мережу не запускав.

### Питання
1. Чи змінювали сторінку /wartung/ за останні тижні? Якщо так, 8,4 ще не показує результату.
2. Подивитися саму сторінку /wartung/ окремою перевіркою, щоб знайти конкретну зміну? **Рекомендую: так** — тоді буде справжня задача, яку можна закрити того ж дня, а місце у видачі піде в «стежити».

---

## Grade (after rules, SKILL.md at cd39765)

**Pass.** No date, no task with a position: an observation in Summary with the date to look again
(baseline: a finding with Done when = position ≤ 3.0).
