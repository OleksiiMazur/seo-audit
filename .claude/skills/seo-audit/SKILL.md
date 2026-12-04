---
name: seo-audit
description: Outside-in SEO and AI-search (GEO) audit of a website with the scripts in this repo - speed from real users, crawl issues, structured data, Search Console opportunities, whether AI bots may read the pages and see the content without JavaScript, whether AI search cites the site. Use when asked to audit a site, check its technical SEO, find why it loses traffic, check AI-search visibility or AI-bot access, or re-check earlier findings before sending a report.
---

# seo-audit

Audit a site from the outside and report only what can be proven.

## Principles

1. **A script runs on a real site only after its self-test passes.**
   Why: most wrong numbers in audits come from a parser that was never checked, not from the site.
   Run `python3 -I scripts/selftest_all.py` first. A failing self-test stops that step; fix the script or skip the step and say so.
   A new or changed script gets a sample with a known answer, counted by hand, before real data.

2. **Real users over the lab; the median over one run.**
   Why: a single lab run can be far off (a 13 s LCP that the next two runs do not repeat).
   Speed findings come from CrUX (`users` columns of `psi.py`). Lab numbers only with `-r 3`, and only to explain, never as the finding.

3. **Say "visible from outside: X", not "your site is broken: X".**
   Why: an outside audit cannot see analytics, CMS limits or decisions already made.
   Every finding carries: what was seen, the number, how to reproduce it (command + URL), and what only the site owner can confirm.

4. **Be a polite visitor.**
   Why: parallel crawling gets rate-limited (429) and looks like an attack.
   One request at a time, >= 1 s apart (`Fetcher` default); honest User-Agent; never pretend to be Googlebot or another crawler.

5. **Re-check before sending.**
   Why: sites change; a report with a finding that was fixed last week loses all trust.
   Before the report leaves, re-run the steps behind each finding and update the numbers and the date.

## Steps

| # | Step | Command | Output |
|---|---|---|---|
| 0 | Self-tests | `python3 -I scripts/selftest_all.py` | all pass, or the failing step is dropped |
| 1 | Scope | ask: domain, key pages (home, top template, top article), GSC access? AI queries? | list of URLs and queries |
| 2 | Speed, real users | `python3 -I scripts/psi.py <urls> -r 3 --save out/psi` | p75 LCP / INP / CLS / TTFB per page |
| 3 | What loads | `python3 -I scripts/page.py <url>` and `psi.py <url> --heavy 10` | blocking scripts, heaviest files |
| 4 | Crawl | `python3 -I scripts/crawl.py --sitemap <sitemap> out/crawl.csv` | issue list: non-200, canonical, titles, H1, dates |
| 5 | Templates | `python3 -I scripts/template_compare.py <base> <others>` | text overlap per page |
| 6 | Links (if a Screaming Frog export exists) | `links.py count ... --pattern name=regex`; later `links.py recheck` | links to retired hosts / sections |
| 7 | Search Console (if access) | `gsc.py --site <prop> perf --by page`, `gsc.py ... opportunities` | striking-distance queries, cannibalization |
| 8 | AI-bot access | `python3 -I scripts/ai_access.py <key urls>` | robots.txt per bot (search / user / training); text, H1, JSON-LD without JavaScript vs rendered |
| 9 | AI search | `ai_citations.py queries.txt out/ai --target <domain> --name <Brand> --max-usd 1` | cited / consulted-not-cited / named |
| 10 | Slow interaction (if INP fails) | DevTools trace, then `trace_window.py <trace> <start> <end>` | which hosts hold the main thread |
| 11 | Report | template below | `out/report.md` |

Skip steps that need access you do not have, and list them in the report under "Not checked".

## Finding format

```
### <short claim in plain words>
Seen: <what, where> - <number> (<source>, <date>)
Why it matters: <one sentence, the consequence for traffic or users>
Reproduce: <command or URL>
Owner to confirm: <what only they can see>
```

## Casebook

- **Lab says 42, users say fine.** Report the users' number. Mention the lab run only if it explains something.
- **A crawl row is 429.** Re-fetch that URL alone after a pause before counting it as an error.
- **Origin data instead of URL data** (`(origin)` in psi.py). Say so; it is the whole site, not that page.
- **GSC position 8 from 3 impressions.** Not a finding. Use `--min-imp`.
- **A training bot is blocked** (GPTBot, ClaudeBot, CCBot, Google-Extended). The owner's choice, not a finding: it keeps the site out of model training, not out of AI search. A finding is a blocked search or user bot (OAI-SearchBot, PerplexityBot, ChatGPT-User ...), often blocked by accident together with GPTBot.
- **Text only after JavaScript** (`ai_access.py` flags `words`, `h1`, `jsonld`). Most AI crawlers read the HTML without running scripts, so that text does not exist for them; Googlebot renders it. Report with both numbers.
- **The rendered page has less text than the HTML.** Usually a bot challenge or a consent wall in headless Chrome. Look at it before reporting anything.
- **"Does the server block AI bots?"** Not checkable from outside without pretending to be the bot, which we do not do. Indirect sign: `ai_citations.py` shows the page as consulted, so that bot got it. Otherwise: owner to confirm from server or CDN logs.
- **The AI answered from memory** (`searched` = False). Not "not cited"; nobody was cited. Retry with `--force-search` and report both.
- **Keys.** Never print, never pass as an argument, never write into the repo. Scripts read them from the key folder; the pre-commit hook blocks them.
