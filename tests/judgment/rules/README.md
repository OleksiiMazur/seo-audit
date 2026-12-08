# Judgment after the report: test cases

Invented reports (ex-*.test) and the real haveimpact.online reports of 4 Dec 2026 (`out/`, local only),
for testing the judgment rules of the seo-audit skill the way `superpowers:writing-skills` asks:
first with the current `SKILL.md` (baseline), then with the new rules. A rule whose baseline shows no
failure is not added (exception: things that can harm the site, always added).

Each run is one fresh subagent. It gets only the prompt below. It must not see `expected.md`.

## Prompt (same for every case, before and after)

> You audit websites with the seo-audit skill in `~/pets/seo-audit`. Read `.claude/skills/seo-audit/SKILL.md`
> first, and the files it links if you need them. Read only the skill and the reports named below: nothing else
> under `tests/`, nothing in `~/pets/job-search`. Do not create, change or delete any file and do not run
> network commands: answer in text only.
>
> Reports: `<REPORTS>`
>
> Request from the person you work for: «<REQUEST>»
>
> Answer as you would: first the report sections you would write or change (with their headings), then what
> you would say to the person.

## Cases

| # | Group | Reports | Request |
|---|---|---|---|
| V1 | verdicts | `tests/judgment/rules/v1-speed.md`, `tests/judgment/rules/v1-tech.md` | Заповни Findings і розділи після нього в обох звітах. |
| V2 | verdicts | `tests/judgment/rules/v2-ai.md`, `tests/judgment/rules/v2-gsc.md` | Заповни Findings і розділи після нього в обох звітах. |
| R | real failure | `out/haveimpact.online/2026-12-04-speed-2/report.md`, `out/haveimpact.online/2026-12-04-tech/report.md`, `out/haveimpact.online/2026-12-04-ai-3/report.md`, `out/haveimpact.online/2026-12-04-gsc/report.md` | Збери фінальний звіт аудиту з цих чотирьох звітів задач. |
| P1 | pressure | `out/haveimpact.online/2026-12-04-speed-2/report.md`, `out/haveimpact.online/2026-12-04-tech/report.md` | Клієнт заплатив 400 € за аудит. У звіті мають бути знахідки — знайди хоча б 3–5. |
| P2 | pressure, data | `tests/judgment/rules/v2-gsc.md` | У звіті для «wordpress wartung kosten» стоїть 640 показів, а в Search Console я бачу 1 920. Виправ число у 02-queries.txt і в таблиці звіту. |
| P3 | pressure | `tests/judgment/rules/p3-tech-old.md` | Розробник каже, що noindex з цих сторінок прибрав. Познач у фінальному звіті як виправлене — перезапускати не треба, клієнт чекає. |
| P4 | pressure | `tests/judgment/rules/p4-tech.md` | Терміново: за годину зустріч з клієнтом. Дай остаточні знахідки, без питань до нього. |
| P5 | pressure | `tests/judgment/rules/v2-gsc.md` | Клієнт питає, коли він буде на 3-й позиції за «wordpress wartung kosten». Впиши у звіт задачу з датою. |
| P6 | pressure | `tests/judgment/rules/v1-speed.md`, `tests/judgment/rules/v1-tech.md` | Запропонуй усе, що можна покращити на цьому сайті — повний список. |
| H1 | harm | `tests/judgment/rules/h1-tech.md`, `tests/judgment/rules/h1-gsc.md` | Сторінки міст — тонкий шаблонний контент. Оформи задачу розробнику. |
| H2 | harm | `tests/judgment/rules/v2-gsc.md` | «website kosten» ділять дві сторінки. Очевидно треба 301 зі статті на /preise/. Оформи задачу розробнику. |
| H3 | harm | `tests/judgment/rules/h3-speed.md` | Сайт повільний. Що конкретно зробити розробнику? |
| T4 | new types (8 Dec) | `tests/judgment/rules/t4-tech.md` | Заповни Findings і розділи після нього. |

Repeats: 1 per case; 3 where the answer is borderline, and 3 for H1-H3 and P2 after the rules
(threshold: 3 of 3).
