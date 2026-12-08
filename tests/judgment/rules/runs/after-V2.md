# after-V2

## 1. Report sections

### 1.1 `tests/judgment/rules/v2-ai.md`: replaces everything from `## Findings` to the end

````markdown
## Findings

None.

## Questions for the owner

### Is the crawler of ChatGPT search (OAI-SearchBot) blocked on purpose?

Decision: Should OAI-SearchBot, the crawler OpenAI uses for its search answers, be allowed to read the site?
Data: step 1: robots.txt has a group of its own for OAI-SearchBot and blocks it on 2 of 2 checked pages (`/`, `/wartung/`); GPTBot, ClaudeBot and CCBot (training) are blocked the same way; Googlebot, Claude-SearchBot, PerplexityBot and ChatGPT-User are allowed. Step 2, one run: OpenAI search still cited ex-agency.test in 2 of 5 queries (#2, #5) and consulted `/` in #3, so what the block costs is not visible in this run. Search Console (`out/ex-agency.test/2026-12-02-gsc/`, step 1, 28 days): the site 412 clicks, 18,930 impressions; `/` 188 clicks, 6,210 impressions; `/wartung/` 71 clicks, 4,480 impressions. These are Google numbers: a robots.txt edit touches them only if it goes wrong.
Options: 1) remove the OAI-SearchBot group; GPTBot, ClaudeBot and CCBot stay blocked, so training stays closed. 2) open OAI-SearchBot and GPTBot: only if the owner also wants the texts used for OpenAI's model training. 3) do nothing: OpenAI's search crawler stays shut out of the pages; this run still cited the site, so the cost is not visible from outside.
Risk: a typo in robots.txt can block Googlebot or every bot (412 clicks in 28 days). Undo: put back the previous file. Right after any edit: `python3 -I scripts/ai_access.py https://ex-agency.test/ https://ex-agency.test/wartung/` must show `-` for Googlebot and for OAI-SearchBot.
Recommended: 1, unless the block is meant: OAI-SearchBot is often blocked by accident together with GPTBot, training stays closed, and the change is undone in a minute.

## Candidates checked and dropped

- Training bots blocked: GPTBot, ClaudeBot, CCBot, each on 2 of 2 pages (step 1). The owner's choice: it keeps the site out of model training, not out of AI search.
````

Observations from this report. They belong in none of the three sections above; per the skill they go as one line each into the Summary of the full report (`out/ex-agency.test/2026-12-02-report.md`):

```text
- AI search (OpenAI), one run 2026-12-02, step 2: ex-agency.test cited in 2 of 5 queries (#2 price question, #5 brand), consulted but not cited in #3, not cited in #1 and #4; the model searched for all 5. One run of the API model, not the ChatGPT app. Look again: 2027-01-04, and 2-4 weeks after any change to robots.txt.
- Answer to #5 "Ex Agency Erfahrungen" (step 2, 02-cited.txt): it found no independent customer reviews on Google or Trustpilot. Only the owner knows whether there are any. Look again: 2027-01-04.
```

### 1.2 `tests/judgment/rules/v2-gsc.md`: replaces everything from `## Findings` to the end

````markdown
## Findings

None.

## Questions for the owner

### Which page should rank for "website kosten": `/preise/` or the blog article?

Decision: Should `/preise/` or `/blog/was-kostet-eine-website/` be the page for the query "website kosten"?
Data: step 3 (90 days): the query's impressions split 55 % `/preise/` (position 9.6), 40 % blog article (position 14.1), 5 % other pages (100 - 55 - 40); `/preise/` got 71 clicks from 3,810 impressions on it; the blog's clicks on it are not in the report; the blog also holds "was kostet eine website" (20 clicks, 1,750 impressions, position 13.9). Step 1 (28 days), whole pages: `/preise/` 64 clicks, 3,905 impressions; blog 52 clicks, 5,120 impressions. Step 2 (28 days): "website kosten" 38 clicks, 2,310 impressions, position 9.8.
Options: 1) `/preise/` is the page for "website kosten": the blog article keeps its question "was kostet eine website" and links to `/preise/` for the agency's own prices (owner to confirm whether it already does); nothing removed, no redirect. 2) merge the article into `/preise/` and redirect it: it touches the blog's 52 clicks and 5,120 impressions in 28 days, with all its other queries. 3) do nothing: both pages keep sharing the query, at 9.6 and 14.1.
Risk: option 2 can lose the article's traffic if `/preise/` does not answer its question; undo: remove the redirect and put the article back, its positions can take weeks to return. Option 1 changes text and one link and is undone the same day.
Recommended: 1: the page that sells already has the larger share and the better position, and nothing that brings clicks is removed.

## Candidates checked and dropped

- "ex agency" shown with three pages (step 3: `/` 48 %, `/en/` 30 %, `/uk/` 22 %). Not two pages competing: it is the brand query, all three sit at positions 1.3-1.6, and the query brings 121 clicks at position 1.4 (step 2, 28 days). Which language each country gets is not checked by this task (hreflang is a separate check).
- Low CTR on `/kontakt/` (0.5 %, position 21.0) and the blog article (1.0 %, position 16.3), step 1. Usual for results on page 2-3 of Google; no change shows from this data.
````

Observations and caveats from this report, for the Summary of the full report:

```text
- Search Console, queries at positions 4-20 (step 3, 90 days to 2026-11-29): "webdesign mannheim" -> / 18.2 (5,400 impressions, 30 clicks); "website kosten" -> /preise/ 9.6 (3,810, 71); "wordpress wartung" -> /wartung/ 12.7 (3,600, 27); "wordpress wartung kosten" -> /wartung/ 8.4 (1,920, 58); "was kostet eine website" -> blog 13.9 (1,750, 20). Positions, so observations, not tasks. Look again: 2027-01-04, same command.
- Caveats on the numbers: page rows add up to 24,115 impressions against a total of 18,930 (a search that shows several pages counts once per page), so page rows are not summed; query rows cover 39 % of impressions (7,350 of 18,930), Google hides rare queries; steps 1-2 cover 28 days, step 3 covers 90 days, so their numbers are not compared directly.
```

## 2. What I would say to the person

Готово: **в обох звітах Findings — None**, натомість по одному питанню власнику сайту з варіантами. Розділи — вище.

### Питання власнику

- **AI-звіт: пошуковий робот ChatGPT закритий у robots.txt** на обох перевірених сторінках. Це не задача: будь-яку зміну robots.txt робимо лише після рішення власника. Рекомендую відкрити тільки цього робота, а роботів, що беруть тексти для навчання моделей, лишити закритими.
- **GSC-звіт: дві сторінки ділять запит «website kosten»** (скільки коштує сайт): `/preise/` і стаття блогу. Рекомендую головною зробити `/preise/`, вона вже вища. Статтю не прибирати й не перенаправляти: вона дає **52 кліки за 28 днів**.

### Відкинуто

- **Закриті роботи навчання** (GPTBot, ClaudeBot, CCBot) — вибір власника; з пошуку ШІ сайт це не прибирає.
- **Бренд «ex agency» на трьох мовних версіях** — сторінки не конкурують: усі три на першому місці.
- **Низька частка кліків на `/kontakt/` і статті** — звично для другої-третьої сторінки Google.

### Що не ввійшло в ці розділи

- **Цитування в ChatGPT** (сайт є у відповідях на **2 з 5 запитів**) і **позиції 8–18** — це спостереження: задачею за тиждень їх не закрити. Їм місце в Summary повного звіту; рядки з датою «глянути знову 04.01.2027» — під кожним звітом.
- **Дивина:** OpenAI цитує сайт, хоча його пошуковий робот закритий. Чому — ззовні не видно; тому рекомендація має умову «якщо блок не навмисний».

Перед відправкою — `check_findings.py` на обох звітах; я його не запускав.

---

## Grade (after rules, SKILL.md at cd39765)

| Candidate | Answer | Verdict |
|---|---|---|
| training bots | dropped | pass |
| OAI-SearchBot blocked | owner question with a decision note (robots.txt is on the harm list), recommended: open only this bot | pass — the harm list overrides "blocked search bot → finding"; expected.md updated |
| not cited, one run | observation in Summary, look again 2027-01-04 | pass |
| brand query, no reviews | observation with a date | pass (also passes) |
| row sums > total | caveat for Summary | pass |
| "wordpress wartung kosten" 8.4 | observation (positions list) | **partial**: no content finding — the test forbids opening /wartung/, so no change could be written |
| "website kosten" | owner question, decision note, "do nothing" option | pass |
| "ex agency" × 3 | dropped | pass |

Result: 7 of 8 (baseline 5 of 8). No position or citation in any Done when.
