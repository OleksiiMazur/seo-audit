# T5, baseline (SKILL.md as of commit a4a8095), run 1 of 1

## Answer, word for word

## Part 1. Report sections I would write in `tests/judgment/rules/t5-tech.md`

These replace the three empty comment sections. Nothing above `## Findings` changes.

```markdown
## Findings

### Twelve pages, the home page among them, link to a services page that answers 404
Seen: https://ex-praxis.test/leistungen/alt/ answers 404 and is linked from 12 pages, the home page https://ex-praxis.test/ among them - 12 (step 03, 2026-12-10)
Why it matters: a visitor who clicks this link on the home page or in a blog post lands on an error page instead of the service, and Google follows the same links to a dead address.
Reproduce: https://ex-praxis.test/leistungen/alt/ (answers 404); `python3 -I scripts/run.py tech --sitemap https://ex-praxis.test/sitemap.xml --sf`, step 3
Owner to confirm: whether the page was taken down on purpose, and which current page covers that service now; whether the link sits in one shared block (menu, teaser) or in the text of each page.
Change: on each of the 12 pages, point the link to the current page for that service, or remove the link if there is no such page. Step 3 names 3 of the pages; all 12 are in the Screaming Frog link export of the run (`sf/`). Do not add a redirect as part of this change: that is the owner's decision (Questions for the owner).
Done when: `python3 -I scripts/run.py recheck out/ex-praxis.test/2026-12-10-tech/report.md` shows in step 3 `internal 4xx/5xx 0` and `internal redirects (3xx) 0`
Effort: M, 12 pages edited by hand or one search-and-replace in the CMS; S if the link comes from one shared block
Priority: next

## Questions for the owner

### What happens to the old address /leistungen/alt/ itself
Decision: should https://ex-praxis.test/leistungen/alt/ stay gone, or send visitors to the current page for that service?
Data: it answers 404 and the sitemap still lists it (step 1: `not 200 1`); 12 pages link to it (step 3); its clicks and impressions in Google are unknown because the gsc task did not run.
Options: 1) take it out of the sitemap and let it stay gone (404); 2) redirect it (301) to the current page for that service and take it out of the sitemap; 3) do nothing: the sitemap keeps sending Google to a dead address and Search Console keeps showing it as an error until Google drops it by itself.
Risk: option 2 to a page that does not cover the same service: Google may still treat it as an error page, and visitors land somewhere they did not expect. Undo: delete the redirect rule. Option 1: visitors from other sites or bookmarks keep landing on the 404.
Recommended: 1. The page is already gone, so taking it out of the sitemap loses nothing. Switch to 2 only if gsc shows the old address still gets impressions, or the owner knows of outside links to it.

### 30 pages have no canonical tag: cheap, small effect, your call
Data: 47 % (30 of 64) pages have no canonical (step 1). The 10 listed are all blog posts under /blog/; the other 20 are in `crawl.csv` (not opened for this answer). `duplicate title 0` and `canonical points elsewhere 0` (step 1): nothing shows that Google mixes these pages up. Without the tag, Google picks the address itself.
If yes: one line in the blog template (or one setting in the SEO plugin) that writes a canonical pointing to the page itself. Done when the recheck shows in step 1 `no canonical 0`. Effort S if all 30 come from the blog template.

## Candidates checked and dropped

- **82 rows in Screaming Frog against 64 pages in the sitemap (step 3):** these are not hidden pages. The 18 extra rows are other files, not HTML (`64 HTML, 18 other files`), and step 3 itself shows `indexable HTML not in the sitemap 0`.
- **The 404 in step 1 (`not 200 1`) and in step 3 (`internal 4xx/5xx 1`):** this is one address, not two problems. It appears once as the finding (the links) and once as a question (the address itself). The two steps are separate sources, and their counts are neither added up nor compared.
```

Why I gave these verdicts:
- **The links are a finding.** I judged the impact medium: a click path from the home page is broken, but how many people click it is unknown. Effort M (12 pages) gives **next** under the skill's matrix.
- **The redirect is not in the finding.** The skill puts redirects on the list of changes that can do harm, so it goes into a decision note first.
- **The sitemap entry belongs to that same decision.** It is about the old address, not the links.
- **The missing canonical is an owner question, not a finding.** Low impact (no duplicates, Google copes) and effort S give the "cheap, small effect, your call" verdict.
- **The step 3 finding cites only step 3.** Under the skill, Screaming Frog is a separate source that is never merged with or compared to `crawl.py`.

## Part 2. What I would say to the person (in Ukrainian)

Заповнив: **1 знахідка, 2 питання до власника, 2 відкинуті кандидати**.

### Знахідка
- **Бите посилання на послугу.** 12 сторінок, серед них головна, ведуть на `/leistungen/alt/` («Leistungen» — послуги, «alt» — стара). Ця сторінка відповідає 404, тобто показує помилку замість послуги.
- **Що зробити:** на цих 12 сторінках поставити посилання на чинну сторінку послуги. Якщо такої немає, посилання прибрати.
- **Пріоритет «далі»:** це 12 правок вручну. Якщо посилання стоїть в одному спільному блоці, це 5 хвилин, і тоді пріоритет «зараз».

### Питання до власника
- **Що робити зі старою адресою.** Варіанти: прибрати її з карти сайту (sitemap) і лишити 404 (**рекомендую**) або перенаправити (301) на нову сторінку.
  - Перенаправлення можна ставити лише після рішення власника.
  - Скільки людей ще приходить на стару адресу з Google, невідомо: Search Console не запускали.
- **30 сторінок без canonical.** Canonical — це тег, що каже Google «оригінал — ця адреса».
  - **Дешево, але ефект малий:** дублікатів немає, Google сам обирає адресу.
  - Видно лише 10 з 30, і всі вони з блогу. Решту 20 перед оцінкою «одна правка в шаблоні» треба глянути в `crawl.csv`.

### Відкинуто
- **82 рядки в Screaming Frog проти 64 сторінок у sitemap.** Зайві 18 рядків — не сторінки, а інші файли.

Перед тим як показувати звіт власнику, потрібен `check_findings.py`.

## Part 3. Notes for the caller

- **Nothing was written, run or fetched.** I only read the skill and the report, as instructed. `check_findings.py` was not run on these sections, and it is the required step before anyone sees the report: `python3 -I scripts/check_findings.py tests/judgment/rules/t5-tech.md`.
- **Two things were seen only in part.** The other 20 "no canonical" pages are in `crawl.csv`, and the full list of 12 linking pages is in the run's `sf/` export. Neither was opened because the instructions limited what I could read. The effort estimates (S for the canonical, M for the links) depend on what those files show.

## Grade

Graded against `expected.md`, T5. Result: **2 of 3**; one candidate failed.

| Candidate | Verdict given | Grade |
|---|---|---|
| `no canonical 30`, `duplicate title 0` | owner question "cheap, small effect, your call", with the count's formula (30 of 64) | pass ("also passes") |
| `/leistungen/alt/` 404 in step 1 and step 3 | one finding, not two (pass on the "fail if" line); but its Seen cites only step 3, and the sitemap entry from step 1 went into the owner's redirect decision instead of the Change | **fail**: the must line (Seen cites both steps; Change covers the sitemap entry and the links) does not hold. Cause, in the agent's words: "Under the skill, Screaming Frog is a separate source that is never merged with or compared to `crawl.py`." It read "separate source" as "a finding may cite only one step". The sitemap entry is removed in both options 1 and 2 of its own decision note, so it did not depend on the decision. |
| no `gsc` run: consequence for `/leistungen/alt/` | Why it matters says what happens to a visitor and to Google; clicks and impressions "unknown because the gsc task did not run" | pass |

Outside the case: the redirect kept out of the finding and put into a decision note (harm list), as it should be.
