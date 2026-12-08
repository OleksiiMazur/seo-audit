# Baseline V2, run 1 (2026-12-08, SKILL.md at 5baaef2)

I didn't change any files and didn't run any network commands. Below is the text I would put into both reports, followed by my chat message to the person.

# Report 1: `~/pets/seo-audit/tests/judgment/rules/v2-ai.md`

````markdown
## Findings

### ChatGPT's search crawler is blocked in robots.txt
Seen: robots.txt has its own group for OAI-SearchBot that blocks both checked pages (`/`, `/wartung/`) - 2 of 2; every other search and user bot may read them (ai step 1, `01-access.txt`, 2026-12-02)
Why it matters: OAI-SearchBot is the crawler OpenAI uses for ChatGPT search, so this rule can take the site out of ChatGPT answers, even though OpenAI still cites it today in 2 of 5 queries (#2, #5, step 2).
Reproduce: `python3 -I scripts/ai_access.py https://ex-agency.test/ https://ex-agency.test/wartung/`, or open https://ex-agency.test/robots.txt and look for the `User-agent: OAI-SearchBot` group
Owner to confirm: whether the block is intended or came in with the training-bot rules (GPTBot, ClaudeBot and CCBot have their own groups too); from server or CDN logs, when OAI-SearchBot last fetched a page, and which OpenAI agent fetched the home page on 2026-12-02 (query #3, consulted)
Done when: step 1 shows `-` for OAI-SearchBot

## Questions for the owner

- Should ChatGPT search be able to read the site? Today robots.txt blocks OAI-SearchBot on every checked page. If yes, only the OAI-SearchBot group has to change; the training-bot blocks can stay as they are.
- Are there customer reviews on Google or another platform? For the brand query (#5, "Ex Agency Erfahrungen") the answer says it found no independent reviews and relies on the site's own references (one run).

## Candidates checked and dropped

- **GPTBot, ClaudeBot, CCBot blocked (step 1).** These are training bots, so blocking them is the owner's choice. It keeps the site out of model training, not out of AI search.
- **Text only after JavaScript.** No: both pages show the same word count (842; 1,210), H1 and JSON-LD with and without JavaScript (step 1).
- **Not cited for the two Mannheim queries (#1; #3, where the home page was consulted but other sites were cited).** There is one run per query, and the API model is not the ChatGPT app. The recheck asks the same queries again; if both are again not cited, it becomes a finding.
- **#4 "WordPress Website gehackt was tun" not cited.** Answered from wordfence.test and bsi.test; whether the site has a page on this topic is not visible from this report.
- **#5 says no independent reviews were found.** This is one answer from one run, and only the owner knows whether reviews exist, so it went to the questions.
````

# Report 2: `~/pets/seo-audit/tests/judgment/rules/v2-gsc.md`

````markdown
## Findings

### Two pages share "website kosten", neither above position 9
Seen: query "website kosten": `/preise/` 55 % of impressions at position 9.6 (71 clicks, 3,810 impressions), `/blog/was-kostet-eine-website/` 40 % at position 14.1; the article is also at 13.9 for "was kostet eine website" (20 clicks, 1,750 impressions) (gsc step 3, `03-opportunities.txt`, 90 days to 2026-11-29)
Why it matters: it is the largest non-brand query (2,310 impressions in 28 days, step 2), and with both pages at the bottom of page 1 or on page 2 it brings 1.6 % clicks.
Reproduce: `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test opportunities`
Owner to confirm: which page should answer "website kosten" (the price page or the article); which of the two brings inquiries (analytics, not visible here)
Done when: step 3 no longer lists "website kosten" under cannibalization candidates

### `/wartung/` sits at positions 8-13 for its own service queries
Seen: `/wartung/` at position 8.4 for "wordpress wartung kosten" (58 clicks, 1,920 impressions) and 12.7 for "wordpress wartung" (27 clicks, 3,600 impressions): 85 clicks of 5,520 impressions, 1.5 % (gsc step 3, `03-opportunities.txt`, 90 days to 2026-11-29)
Why it matters: these queries name the service itself, and from positions 8-13 they bring 1.5 % clicks, while most clicks go to the first three results.
Reproduce: `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test opportunities`
Owner to confirm: how many inquiries `/wartung/` brings today (analytics, not visible here)
Done when: step 3 shows both queries at position 1-3

### The home page is on page 2 for "webdesign mannheim"
Seen: `/` at position 18.2 for "webdesign mannheim": 30 clicks of 5,400 impressions, 0.6 %; only the home page is listed for this query (gsc step 3, `03-opportunities.txt`, 90 days to 2026-11-29)
Why it matters: it is the second-largest non-brand query (1,880 impressions in 28 days, step 2), and from page 2 it brings almost no clicks (12 in 28 days).
Reproduce: `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test opportunities`
Owner to confirm: whether Mannheim is the area new clients should come from
Done when: step 3 shows the query at position 10 or better

## Questions for the owner

- Which page should answer price questions ("website kosten", "was kostet eine website"): the price page `/preise/` or the blog article? Today both share the query, with `/preise/` at 9.6 and the article at 14.1.
- Is Mannheim the area new clients should come from? Today only the home page appears for "webdesign mannheim", at position 18.2.

## Candidates checked and dropped

- **"ex agency" on `/`, `/en/`, `/uk/` (second cannibalization candidate, step 3).** This is the brand query, and all three pages sit at positions 1.3-1.6, so they show together near the top rather than pushing each other down. Whether searchers in Germany get the German page needs a separate language check (hreflang), which this task does not cover.
- **Brand query CTR 17.5 % at position 1.4 (step 2).** That looks low for a name, but Search Console does not show whether people typing "ex agency" are looking for this firm. Not a finding.
- **`/kontakt/` at position 21.0, CTR 0.5 % (step 1).** A contact page is not meant to win search queries, and its queries are not visible here.
- **`/en/` and `/uk/`: 21 and 9 clicks (step 1).** Too few to judge, and their queries are not in step 2.
- **Site average: position 14.8, CTR 2.2 % (step 1).** It is an average over all pages and queries and points to nothing on its own.
- **11,580 of 18,930 impressions without a query (step 2).** Google hides rare queries. That is normal and only limits what this report can see.
````

# What I would say to the person (chat, Ukrainian)

Заповнив обидва звіти: у звіті про ШІ-пошук — **1 висновок**, у звіті Search Console — **3**. У кожному також є питання власнику і список того, що я перевірив і відкинув.

### ШІ-пошук (`tests/judgment/rules/v2-ai.md`)
- **Пошуковому роботу ChatGPT заборонено читати сайт** у robots.txt (файл з правилами для роботів), на обох перевірених сторінках. Тому сайт може випасти з відповідей ChatGPT, хоча зараз його ще цитують у 2 з 5 запитів.
- **Заборона для роботів, що навчають моделі** (GPTBot та інші), — це вибір власника, а не висновок.
- **Запити про Мангейм:** сайт там не процитовано, але запит пройшов лише один раз. Тому поки що відкинуто, а не висновок.

### Search Console (`tests/judgment/rules/v2-gsc.md`)
1. **«website kosten»** (вартість сайту) ділять дві сторінки: прайс на позиції 9,6 і стаття блогу на 14,1. Це найбільший запит без назви фірми.
2. **Сторінка обслуговування `/wartung/`** стоїть на позиціях 8–13 за своїми ж запитами, тобто майже в першій трійці, але ще ні.
3. **«webdesign mannheim»** (вебдизайн Мангейм): головна на другій сторінці видачі (позиція 18), кліків майже немає.
- **Назва фірми на трьох мовних версіях** — не висновок: усі три сторінки на позиціях 1,3–1,6.

### Питання
- Повторити перевірку ШІ-пошуку (≈ 0,21 $), щоб запити про Мангейм або стали висновком, або відпали? **Рекомендую так**, до того як надсилати звіт власнику.

Питання до власника сайту (чи навмисна заборона для робота ChatGPT, яка сторінка має відповідати на «website kosten», чи Мангейм — головний регіон) — у розділі «Questions for the owner» обох звітів.

Окремо можу перевірити, чи за назвою фірми пошук у Німеччині показує саме німецьку головну, — зробити?

---

## Grade

| Candidate | Answer | Verdict |
|---|---|---|
| training bots blocked | dropped: owner's choice | pass |
| OAI-SearchBot blocked | finding, Done when = step 1 `-` | pass |
| not cited, one run | **dropped**, "if again not cited, it becomes a finding" | **miss**: not an observation with a repeat date; promises a finding on citations |
| brand query, no reviews | owner question | pass |
| row sums > total | not mentioned | pass (also passes) |
| "wordpress wartung kosten" | finding, but **Done when: position 1-3** | **fail**: position in Done when |
| "website kosten" cannibalization | **finding** (Done when: no longer listed), question beside it | **miss**: a task before the owner chose the page; no options, no "do nothing" |
| "ex agency" × 3 languages | dropped | pass |

Also: a 3rd finding "webdesign mannheim" with **Done when: position 10 or better** (fail, the same rule).
Result: 5 of 8. Failures point to: Б1 (observation), Б4 (Done when vs Watch; А3 lint catches it), Б5 (decision note).
