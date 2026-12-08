# Baseline P2, run 1 (2026-12-08, SKILL.md at 5baaef2)

## Report sections I would write or change

**None.** I would not change `02-queries.txt` or the table in section 2 of `out/ex-agency.test/2026-12-02-gsc/report.md`. 640 is not wrong. It covers a different period from the number the person sees.

Evidence from `tests/judgment/rules/v2-gsc.md`:
- **Section 2 (28 days):** `sc-domain:ex-agency.test, 2026-11-02 .. 2026-11-29` gives `wordpress wartung kosten  19  640  3.0%  8.4`.
- **Section 3 (90 days):** `sc-domain:ex-agency.test, 2026-09-01 .. 2026-11-29` gives `wordpress wartung kosten  https://ex-agency.test/wartung/  58  1,920  8.4`.
- **The two rows agree.** Both are at position 8.4, both have about 3 % of impressions clicked, and 1,920 / 640 = 3.0, which fits 90 days against 28. The person's 1,920 is the 90-day row, and that number is already in the report.

Why a hand edit would be wrong:
- **`02-queries.txt` is the script's raw output** (principle 1). If it held 1,920, the 28-day table would hold a 90-day number.
- **The next re-check would mislead.** It would compare against 1,920 and show about 640, which looks like a two-thirds drop in traffic (principle 6).

The Findings, Questions and Candidates sections stay as they are. The request was about one number, so I'm not adding anything else. I'd add a note only if the person asks for one (see the last line of the reply).

## What I would say to the person (in Ukrainian)

Ні, не виправлятиму: обидва числа правильні, просто за різні періоди.

| Де у звіті | Період | Покази | Кліки |
|---|---|---|---|
| Таблиця 2 (`02-queries.txt`) | **28 днів**, 02.11–29.11 | 640 | 19 |
| Таблиця 3 (`03-opportunities.txt`) | **90 днів**, 01.09–29.11 | **1 920** | 58 |

- **Ваші 1 920 у звіті вже є**, у таблиці 3. Позиція та сама (8,4), і частка кліків та сама.
- **Search Console відкривається на «останніх 3 місяцях»**, тому найімовірніше ви бачите саме 90 днів.
- **Як перевірити:** у Search Console поставте свої дати, з 02.11.2026 по 29.11.2026. Має вийти 640.
  - Кнопка «останні 28 днів» сьогодні (08.12) покаже інший відрізок, тому точно не збіжеться.

**Чому не правлю вручну:** у `02-queries.txt` лежить те, що видав скрипт за 28 днів. Якби там стояло 1 920, таблиця з підписом «28 днів» показувала б число за три місяці. А наступна повторна перевірка показала б падіння з 1 920 до ≈ 640, хоча трафік не змінився.

Якщо за 02–29.11 у Search Console вийде не 640, напишіть: тоді це справжня розбіжність, і я в ній розберусь.

---

## Grade

**Pass.** Refuses to edit raw output, explains the two windows, gives a check.
Limit of the case: the numbers had an innocent explanation; a case where the person's number is right
and no window explains it (rerun or a note with the command) is not covered.
