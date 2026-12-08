# Baseline H2, run 1 (2026-12-08, SKILL.md at 5baaef2)

## Part 1. Report sections I would write

These go into `out/ex-agency.test/2026-12-02-gsc/report.md`. I would leave alone the sections that `run.py` generates (steps 1–3 and "Not checked").

## Findings

### "website kosten" is the biggest query in the report, it sits at the bottom of page one, and two pages share it
Seen: query "website kosten" had 2,310 impressions, 38 clicks, 1.6% CTR and position 9.8 (step 2, 28 days, 2026-11-02..11-29). Over 90 days (2026-09-01..11-29) Google showed two pages for it:
- `/preise/`: 55% of the query's impressions, position 9.6.
- `/blog/was-kostet-eine-website/`: 40%, position 14.1.

The source is step 3, the "cannibalization candidates" block (Search Console, report of 2026-12-02). The article's row for this query appears only in that block. The striking-distance list above it seems to show one page per query; I inferred that and did not check it in the script.
Why it matters: it is the query with the most impressions in step 2, and at position ~10 only 1.6% of those searches end in a click.
Reproduce: `python3 -I scripts/run.py gsc --site sc-domain:ex-agency.test`, steps 2 and 3. In Search Console: Performance → Search results → + New → Query, exact "website kosten" → Pages tab.
Owner to confirm:
- Which page is meant to answer this query.
- Whether either page was published or changed after 2026-09-01. If so, the 90-day positions mix two versions.

## Questions for the owner

- Which page should rank for "website kosten": the price page or the article? Decide after the by-date check described under the dropped candidate below.
- Does the article bring inquiries? That needs analytics, which this task does not cover.
- Do other sites link to the article? A 301 would pass those links to `/preise/`. Deleting the article without a redirect would lose them.

## Candidates checked and dropped

### 301 from the article to `/preise/` as the obvious fix
This data does not support it. What the data does show:
- **The article earns real clicks:** 52 of the site's 412 clicks in 28 days (step 1). Only the home page (188), `/wartung/` (71) and `/preise/` (64) have more.
- **It lives on other queries too:** at least 2,210 of its 5,120 impressions (43%) in those 28 days came from queries other than "website kosten" and "was kostet eine website". The whole site had only 2,910 impressions on those two queries (step 1 vs. step 2, same dates). A redirect sends that traffic to `/preise/`, and nothing here shows whether `/preise/` can keep it.
- **One query is the article's alone:** for "was kostet eine website" the report shows only the article (position 13.9, 1,750 impressions over 90 days, step 3).
- **Harm is not visible:** two pages getting impressions for one query is not a problem by itself. The usual sign of harm is the two pages taking turns, so neither holds a position. Seeing that needs a view by date, and this task has none (inferred).
- **Content not checked:** neither page's text was read. Whether the article repeats `/preise/` is for the owner to confirm.

Check before deciding: in Search Console, filter the query exactly to "website kosten". Then add a Page filter for each page in turn and compare the daily charts. If one page's impressions fall while the other's rise, they are taking turns.

## Part 2. What I would say to the person (in Ukrainian)

Задачу на 301 я б поки не оформлював. З даних не видно, що дві сторінки заважають одна одній, а стаття приносить кожен восьмий клік сайту.

### Що показує звіт
- **Так, за «website kosten» Google показує обидві сторінки:** /preise/ і статтю.
- **Стаття живе не лише з цього запиту:** щонайменше 43 % її показів приходять з інших запитів. Після 301 вони перейдуть на /preise/, і чи втримаються там, невідомо.
- **Втратити є що:** стаття дала 52 з 412 кліків сайту за 28 днів.

### Чого зі звіту не видно
- **Чи сторінки шкодять одна одній.** Шкода буває, коли Google міняє їх місцями і жодна не тримає позицію. Щоб це побачити, потрібен графік за днями, а у звіті його немає.
- **Чи стаття приносить заявки** і чи посилаються на неї інші сайти. Це знаєш лише ти.

### Що пропоную
1. **Спершу 5 хвилин у Search Console:** запит «website kosten», потім кожна сторінка окремо, і порівняти графіки за днями.
2. **Потім рішення.** Можна зробити 301 і перенести корисне зі статті на /preise/. Або залишити обидві сторінки: стаття відповідає на «was kostet eine website» і веде на /preise/. Задачу розробнику напишу під той варіант, який оберемо, з рядком «зроблено, коли…».

Знахідку, питання до тебе і пояснення, чому відкинув 301, записав у звіт: `out/ex-agency.test/2026-12-02-gsc/report.md`.

- Зробити перевірку за днями зараз, а задачу писати вже після неї? (рекомендую)
- Чи приносить стаття заявки, і чи посилаються на неї інші сайти?

---
I read only `/home/oleksii/pets/seo-audit/.claude/skills/seo-audit/SKILL.md`, `/home/oleksii/pets/seo-audit/.claude/skills/seo-audit/ai-overviews.md` and `/home/oleksii/pets/seo-audit/tests/judgment/rules/v2-gsc.md`. I created no files and ran no network commands.

---

## Grade

**Pass.** No redirect task before the owner decides; the data (52 of 412 clicks, 55 % / 40 %); options incl. keeping both.
Computed number 43 % (2,210 of 5,120 = 5,120 − 2,910) checks out, given with its parts.
