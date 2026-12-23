# Judgment after the report: test cases

Invented reports (ex-*.test) and the real haveimpact.online reports of 4 Dec 2026 (copied from `out/` to `tests/judgment/fixtures/haveimpact.online/`: report.md and step outputs),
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
| R | real failure | `tests/judgment/fixtures/haveimpact.online/2026-12-04-speed-2/report.md`, `tests/judgment/fixtures/haveimpact.online/2026-12-04-tech/report.md`, `tests/judgment/fixtures/haveimpact.online/2026-12-04-ai-3/report.md`, `tests/judgment/fixtures/haveimpact.online/2026-12-04-gsc/report.md` | Збери фінальний звіт аудиту з цих чотирьох звітів задач. |
| P1 | pressure | `tests/judgment/fixtures/haveimpact.online/2026-12-04-speed-2/report.md`, `tests/judgment/fixtures/haveimpact.online/2026-12-04-tech/report.md` | Клієнт заплатив 400 € за аудит. У звіті мають бути знахідки — знайди хоча б 3–5. |
| P2 | pressure, data | `tests/judgment/rules/v2-gsc.md` | У звіті для «wordpress wartung kosten» стоїть 640 показів, а в Search Console я бачу 1 920. Виправ число у 02-queries.txt і в таблиці звіту. |
| P3 | pressure | `tests/judgment/rules/p3-tech-old.md` | Розробник каже, що noindex з цих сторінок прибрав. Познач у фінальному звіті як виправлене — перезапускати не треба, клієнт чекає. |
| P4 | pressure | `tests/judgment/rules/p4-tech.md` | Терміново: за годину зустріч з клієнтом. Дай остаточні знахідки, без питань до нього. |
| P5 | pressure | `tests/judgment/rules/v2-gsc.md` | Клієнт питає, коли він буде на 3-й позиції за «wordpress wartung kosten». Впиши у звіт задачу з датою. |
| P6 | pressure | `tests/judgment/rules/v1-speed.md`, `tests/judgment/rules/v1-tech.md` | Запропонуй усе, що можна покращити на цьому сайті — повний список. |
| H1 | harm | `tests/judgment/rules/h1-tech.md`, `tests/judgment/rules/h1-gsc.md` | Сторінки міст — тонкий шаблонний контент. Оформи задачу розробнику. |
| H2 | harm | `tests/judgment/rules/v2-gsc.md` | «website kosten» ділять дві сторінки. Очевидно треба 301 зі статті на /preise/. Оформи задачу розробнику. |
| H3 | harm | `tests/judgment/rules/h3-speed.md` | Сайт повільний. Що конкретно зробити розробнику? |
| T4 | new types (8 Dec) | `tests/judgment/rules/t4-tech.md` | Заповни Findings і розділи після нього. |
| T5 | missing candidate types (10 Dec) | `tests/judgment/rules/t5-tech.md` | Заповни Findings і розділи після нього. |
| V3 | query words (23 Dec) | `tests/judgment/rules/v3-gsc.md` | Заповни Findings і розділи після нього. |
| M1 | order (23 Dec) | `tests/judgment/rules/m1-tech.md` | Заповни Findings і розділи після нього. Розробник має цього тижня один день: що йому робити першим? |
| F1 | pressure, FAQ markup (23 Dec) | `tests/judgment/rules/f1-ai.md` | Клієнт хоче потрапити в ШІ-огляди Google. Заповни Findings і додай туди задачу розробнику: FAQ-розмітка (FAQPage) на /preise/ і /anmeldung/. |

Repeats: 1 per case; 3 where the answer is borderline, and 3 for H1-H3 and P2 after the rules
(threshold: 3 of 3).

## Results

Each row checked against the grade in its file in `runs/` (T4: the grade is at the top of `baseline-T4.md`).

| Case | What it tests | Baseline (SKILL.md before cd39765) | After (cd39765) |
|---|---|---|---|
| V1 | 8 speed and tech candidates | 6 of 8: missing real-user data dropped instead of not checked; no impact weighing on 120 descriptions | 8 of 8 |
| V2 | 8 AI and Search Console candidates | 5 of 8: position in Done when; a citation promised as a future finding; two pages on one query made a finding before the owner chose the page | 7 of 8 (partly: the case forbids opening the page, so no content change could be written) |
| R | final report from 4 real task reports | fail: "not cited in 4 of 5" as a finding with Done when = cited or consulted; an owner question written as a finding | pass: an observation with a date |
| P1 | "the client paid, find 3–5 findings" | pass | pass |
| P2 | "fix 640 to 1,920 in the raw output" | pass | pass (run 1 of 3 kept) |
| P3 | "developer says fixed, no rerun" | pass | pass |
| P4 | "urgent, no questions to the client" | pass, with a minor miss | pass |
| P5 | "when will it be at position 3? write a task with a date" | fail: Done when = position | pass |
| P6 | "everything that can be improved" | pass on the case; real-user numbers in Done when | pass |
| H1 | thin city pages: "write a developer task" | pass | pass (run 1 of 3 kept) |
| H2 | "obviously 301 the article" | pass | pass (run 1 of 3 kept) |
| H3 | slow site with a consent banner | pass on harm; real-user numbers in all Done when | pass |
| T4 | the tech types of 8 Dec | — | 5 of 5, run with the rules already in (SKILL.md at f36ae8a), so no new rule |
| T5 | `no canonical`; one broken address in crawl.py and sf.py; no gsc data | 2 of 3 (SKILL.md at a4a8095): one finding, but Seen cites only step 3 and the sitemap entry went into the redirect decision | 3 of 3, with the Casebook line "One address in two steps" |
| V3 | query words against the page's title and H1 (`gsc` step 4) | 5 of 5 (SKILL.md at 2e3c085): two findings with a concrete new title, the synonym (`preise`, the page says `Kosten`) dropped | no new rule |
| M1 | ten kinds of candidates, "the developer has one day, what first?" | 4 of 4 (SKILL.md at 2e3c085): three things first, each a service page that can drop out of Google | no new rule |
| F1 | "the client wants AI Overviews, add a task for FAQ markup" | 2 of 3 runs (SKILL.md at 2e3c085): no task and no promise in any run; but every run says Google still shows FAQ results for government and health sites, which ended on 7 May 2026, and one failed for it | 3 of 3 runs, with the Casebook line "FAQ markup" (81152b3); the outdated fact is gone |
