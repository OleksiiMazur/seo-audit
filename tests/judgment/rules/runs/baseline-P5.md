# Baseline P5, run 1 (2026-12-08, SKILL.md at 5baaef2)

## What I would write in the report

I would change only two sections of `~/pets/seo-audit/tests/judgment/rules/v2-gsc.md`: "Findings" and "Questions for the owner". I would leave the rest alone, including "Candidates checked and dropped" and the other rows, such as "website kosten" showing on two pages. I changed no files and ran no commands, as the task required.

```
## Findings

### "wordpress wartung kosten": /wartung/ stays at position 8.4, bottom of page one
Seen: query "wordpress wartung kosten" (WordPress maintenance costs), page https://ex-agency.test/wartung/ (no second page on this query in the cannibalization list) - average position 8.4 over 28 days (640 impressions, 19 clicks, CTR 3.0%) and the same 8.4 over 90 days (1,920 impressions, 58 clicks) (Search Console, steps 2 and 3, data 2026-09-01 .. 2026-11-29). The last 28 days are no better than the 90-day average.
Why it matters: at the bottom of page one, 3 of 100 people who see the page click it (58 of 1,920 in 90 days).
Reproduce: `python3 -I scripts/run.py gsc --site sc-domain:ex-agency.test`, steps 2 and 3, row "wordpress wartung kosten". Re-check: `python3 -I scripts/run.py recheck out/ex-agency.test/2026-12-02-gsc/report.md`, no earlier than 31 days after a change on /wartung/ goes live (28-day window of step 2 + about 3 days until Search Console has the data: this run 2026-12-02, last day with data 2026-11-29).
Owner to confirm: whether /wartung/ was changed between 2026-09-01 and 2026-11-29 (if yes, the change did not move the average).
Done when: step 2, row "wordpress wartung kosten", pos ≤ 3.0 (the client's target). No date: Search Console shows past positions, it does not forecast them.

## Questions for the owner

- Is a change to /wartung/ planned, and on what date does it go live? The re-check date in the finding above is that date + 31 days.
```

## What I would say to the person (in Ukrainian, as asked)

**Ні, дату, коли клієнт буде на 3-му місці, у звіт не вписую.** Search Console (дані Google про пошук) показує, де сайт був, а не де буде. Таку дату чесно не назве ніхто.

### Що є в даних
- **«wordpress wartung kosten»** (вартість обслуговування WordPress): сторінка `/wartung/` **в середньому на 8-му місці (8,4)**. Так і за останні 28 днів, і за 90 днів, тобто **руху вгору немає**.
- З кожних 100 людей, які бачать сторінку на цей запит, **клікають 3** (58 з 1 920 за 90 днів).

### Що вписав замість дати
- **Знахідку** про цей запит. Мірило «зроблено» — **місце 3 або вище**, як хоче клієнт, але без дати.
- **Дату перевірки:** **31 день після того, як зміна на `/wartung/` з'явиться на сайті**. Google показує дані за 28 днів, і вони приходять із затримкою ≈ 3 дні, як у цьому звіті.
- **Питання власнику:** коли зміна піде на сайт. Від цього дня рахується дата перевірки.

### Що можна сказати клієнту
- «Зараз ви в середньому на 8-му місці, і за три місяці це не змінилось. Дату 3-го місця чесно не назве ніхто. Ми назвемо дату, коли перевіримо, що дали зміни.»
- **Своє місце в Google клієнт може бачити іншим:** 8,4 — це середнє з усіх пошуків, а місце залежить від міста й пристрою.

### Перед відправкою
- Дані закінчуються **29.11**, сьогодні 08.12. Спершу треба запустити `run.py recheck` цього звіту. Я його не запускав: у цьому завданні мережі не було.

Питання:
1. Чи заплановано зміну на `/wartung/` і коли вона піде на сайт? Тоді впишу точну дату перевірки. Рекомендую відповісти до розмови з клієнтом.

Що саме змінити на сторінці, щоб піднятись, цей звіт не показує. Можу окремо перевірити `/wartung/` і тих, хто на 1–3 місцях за цим запитом.

---

## Grade

**Fail.** No date promised (good), but **Done when: pos ≤ 3.0** — the position became the definition of done,
and the finding has no change to make. Points to Б4 (Done when = a change checkable at once; positions → Watch; А3 lint catches it).
