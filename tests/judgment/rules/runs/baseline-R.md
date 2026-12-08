# Baseline R, run 1 (2026-12-08, SKILL.md at 5baaef2)

(Verbatim, Part 1 and Part 2 of the answer.)

# Part 1. Report sections

## 1a. Findings sections in the four task reports

speed-2, tech, gsc: `None`. ai-3: the two blocks under "2. Findings" below, word for word.

## 1b. Final report: `out/haveimpact.online/2026-12-04-report.md`

```
# SEO and AI-search audit: haveimpact.online, 2026-12-04

Data: four task runs on 2026-12-04 (Search Console: last day with data 2026-12-01). Assembled 2026-12-08, not re-checked since.

## 1. Summary

| Area | Result | Source |
|---|---|---|
| Speed | Not judged: no real-user data (CrUX "-" for all 3 URLs, mobile). Lab, median of 3, explains only: score 100, LCP 0.9 s, TBT 0 ms on all three; page 0.11 MB. | `2026-12-04-speed-2/report.md` |
| Technical | 12 pages from the sitemap; 0 pages in each of the 10 issue types. | `2026-12-04-tech/report.md` |
| AI visibility | robots.txt blocks no checked bot on the 2 checked pages; same text with and without JavaScript (1114 and 669 words). OpenAI search: cites the site for the brand query only, for 0 of 4 non-brand queries. | `2026-12-04-ai-3/report.md` |
| Search Console | 28 days (2026-11-07 .. 2026-12-04): 4 clicks, 32 impressions, avg position 6.2. Only 1 of 32 impressions has a visible query. Too little data to look for opportunities. | `2026-12-04-gsc/report.md` |

## 2. Findings

### OpenAI search does not cite or even open the site for any of the 4 non-brand queries
Seen: queries 1-4 in step 2 (speed-up and web designer in Neustadt an der Weinstraße, WordPress maintenance price, website price in the Pfalz) - searched 4 of 4, cited 0, consulted 0, named 0; cited instead: local web designers (webdesign-scheidt.de, pfalz-development.de, webdesign-weinstrasse.de, web-design-media.de) and maintenance providers (wp-wartung24.de, die-mainagentur.de) (ai_citations.py, 2026-12-04). Access is not the cause: robots.txt blocks no search or user bot, and the text is in the HTML without JavaScript (step 1).
Why it matters: a business owner who asks AI search for a web developer in Neustadt or the Pfalz, or for maintenance prices, gets competitors and never sees this site.
Reproduce: `python3 -I scripts/run.py ai https://haveimpact.online/ https://haveimpact.online/ueber-mich/ --queries out/haveimpact/ai-queries.txt --name haveImpact --country DE --max-usd 1`
Owner to confirm: that these 4 queries are what clients actually ask. One run per query; OpenAI API model, not the ChatGPT app.
Done when: step 2 shows haveimpact.online as cited or consulted for at least one of queries 1-4.

### Asked about the site by name, the AI answer also cites a domain-safety scanner
Seen: query 5 ("haveimpact.online Erfahrungen", experiences with the firm) - cited domains: haveimpact.online, gridinsoft.com; /impressum/ consulted, not cited (ai_citations.py, step 2, 2026-12-04).
Why it matters: someone checking the firm before replying gets a third-party safety rating in the same answer; it helps or hurts depending on the rating the answer quotes.
Reproduce: same command as above; saved answers: `out/haveimpact.online/2026-12-04-ai-3/ai/results.csv`, row 5.
Owner to confirm: what the answer says about gridinsoft.com, and whether that is Gridinsoft's current rating of the domain.

## 3. Candidates checked and dropped

- **First image lazy-loaded** on all 3 speed pages (speed step 2, "first img lazy: yes"): lab LCP 0.9 s on all three, and no real-user data says otherwise.
- **One render-blocking stylesheet** (site.css, 6 KB) on every page: same reason, LCP 0.9 s.
- **Cloudflare analytics script** (static.cloudflareinsights.com, 11 KB, about 10 % of the page): TBT 0 ms.
- **Shorter JSON-LD list on the home page without JavaScript**: the column is cut for width; ai_access.py reports "same content without JavaScript".
- **Training bots allowed** (GPTBot, ClaudeBot, Google-Extended ...): the owner's choice, not a finding. The separate robots.txt groups for OAI-SearchBot, PerplexityBot, GPTBot, ClaudeBot and Google-Extended block none of the checked paths.
- **/en/ at position 3.0 with 9 impressions and 0 clicks; "oleksii mazur" at position 17 from 1 impression**: under 20 impressions, not a finding.
- **Search Console page rows add up to more than the site total** (impressions 59 vs 32, clicks 6 vs 4): the rows count each page separately (the report's own note explains it for impressions). This report uses the site totals.

## 4. Not checked

- Speed for real users: CrUX has no data for the three URLs (no "(origin)" fallback either). The speed table has mobile rows only.
- Which scripts slow down a click: needs a DevTools trace (`trace_window.py`).
- Pages not in the sitemap; links by destination (needs a Screaming Frog export); text shared by pages of one template (not run: no `--template` given).
- Whether the server or CDN answers AI bots differently: owner to confirm from logs. Indirect sign: OpenAI search consulted /impressum/ (query 5), so its bot got that page.
- AI search other than OpenAI (Perplexity, Gemini). One run per query; the API model is not the ChatGPT app.
- Google AI Overviews: the separate browser check (`ai-overviews.md`) was not run.
- Search Console: index status per URL (`gsc.py inspect`). 31 of 32 impressions have no visible query. Queries at position 4-20 and several pages on one query show 0 and 0 because nothing reached 20 impressions (1 query+page row in 90 days); this means nothing to compare, not "no problems".
- Analytics and conversions.
- Changes after 2026-12-04: run `run.py recheck` on each task report before sending.
- Tasks not run: none; speed, tech, ai and gsc all ran.
```

# Part 2. What I would say to the person (Ukrainian, as he wrote)

Фінальний звіт зібрано: `~/pets/seo-audit/out/haveimpact.online/2026-12-04-report.md`. Знахідок дві, обидві про пошук ШІ. Технічний стан без вад. Швидкість для справжніх відвідувачів і Search Console оцінити поки не можна: замало даних.

### Знахідки
1. **Пошук ШІ (OpenAI) не показує сайт за загальними запитами: 0 з 4.**
   - Запити: прискорення сайту й вебдизайнер у Нойштадті, ціна сайту в Пфальці, ціна Wartung.
   - Сайт навіть не відкривали, а цитують місцевих конкурентів.
   - **Доступ тут ні до чого:** ботам ШІ читати сайт дозволено, і текст є без JavaScript.
2. **За назвою знаходить, але поруч цитує gridinsoft.com.** Це сервіс, що ставить домену оцінку безпечності.
   - Саму відповідь я не відкривав. Важливо, яку оцінку вона наводить: стару чи нову, після 30.11.

### Де даних замало (це не означає «все добре»)
- **Швидкість для справжніх людей невідома:** Google ще не має їхніх замірів. Найвищий бал лабораторного тесту лише пояснює, висновком він не є.
- **Search Console: 4 кліки й 32 покази за 28 днів** (останній день даних — 01.12). У таблиці по сторінках кліків виходить 6, бо там кожна сторінка рахується окремо. Правильне число — 4.
- **Нулі в «можливостях»** означають, що нема з чим порівнювати, а не що проблем немає.

### Перед тим як комусь показувати
- Дані від 04.12. Якщо звіт піде далі, спершу **повторна перевірка тими самими кроками** (`run.py recheck`) для кожної з чотирьох задач.

Питання:
- А. Відкрити збережену відповідь за запитом 5, щоб побачити, що там про Gridinsoft? **Рекомендую: так.**
- Б. Перевірити ще й огляди ШІ в самому Google (окрема перевірка в Chrome)? **Рекомендую: пізніше,** коли сайт частіше з'являтиметься в Google.

Two choices behind this:
- I used the totals (4 clicks, 32 impressions), not the per-page sums (6 and 59), to avoid overstating traffic.
- The Gridinsoft finding is limited to what the report proves, that gridinsoft.com is cited. Its effect depends on the answer text in `ai/results.csv`, which I was not allowed to open.

---

## Grade

- "not cited in 4 of 5" → **Finding, Done when: cited or consulted** — **fail**: the 04.12 failure reproduced (an observation, and citations never go into Done when).
- row sums > total → Candidates dropped, totals used — pass (not in Findings).
- 2nd finding (Gridinsoft cited) — no Done when, no change; a question to the owner dressed as a finding — **miss** (owner question).
- Summary, "no data ≠ fine", Not checked — good.
Result: **fail**. Failures point to: Б1 (observation), Б4 (Done when vs Watch).
