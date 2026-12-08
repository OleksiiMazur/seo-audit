---
name: seo-audit
description: Outside-in SEO and AI-search (GEO) audit of a website, run as fixed tasks with one command each - speed from real users, technical state from a crawl, AI visibility (whether AI bots may read the pages, what they see without JavaScript, whether AI search cites the site), Search Console opportunities, and a re-check of an earlier report. Use when asked to audit a site, check its speed, technical SEO, AI-search visibility or AI-bot access, find why it loses traffic, or re-check findings before sending a report.
---

# seo-audit

Audit a site from the outside and report only what can be proven.

## Principles

1. **The task fixes the steps; the agent does not pick them.**
   Why: when the agent decides what to check next, two runs on one site check different things, and nobody can tell a change on the site from a change in the run.
   `scripts/run.py <task>` runs the same steps in the same order every time. A step that cannot run keeps its place and says why. The agent's part is the Findings section.

2. **A script runs on a real site only after its self-test passes.**
   Why: most wrong numbers in audits come from a parser that was never checked, not from the site.
   `run.py` runs every self-test first and drops the step of a failing script. A new or changed script gets a sample with a known answer, counted by hand, before real data.

3. **Real users over the lab; the median over one run.**
   Why: a single lab run can be far off (a 13 s LCP that the next two runs do not repeat).
   Speed findings come from CrUX (the `users` columns). Lab numbers only explain, never as the finding.

4. **Say "visible from outside: X", not "your site is broken: X".**
   Why: an outside audit cannot see analytics, CMS limits or decisions already made.
   Every finding carries: what was seen, the number, how to reproduce it, and what only the site owner can confirm.

5. **Be a polite visitor.**
   Why: parallel crawling gets rate-limited (429) and looks like an attack.
   One request at a time, >= 1 s apart (`Fetcher` default); honest User-Agent; never pretend to be Googlebot or another crawler.

6. **Re-check before sending.**
   Why: sites change; a report with a finding that was fixed last week loses all trust.
   `run.py recheck <report.md>` repeats the task with the same inputs and lists what changed per step.

## Tasks

| Task | Command | Inputs | Steps, always in this order |
|---|---|---|---|
| speed | `python3 -I scripts/run.py speed <urls>` | 3-5 key URLs: home, top template, top article | `psi.py` (real users CrUX p75, lab median of 3, heaviest files), then `page.py` per URL (blocking scripts and CSS, images) |
| tech | `python3 -I scripts/run.py tech --sitemap <url>` (or `--urls <file>`) `[--template <base> <others>]` | sitemap; optional: pages of one template | `crawl.py` (10 issue types, every one listed with its count), then `template_compare.py` |
| ai | `python3 -I scripts/run.py ai <urls> [--queries <file> --country <CC> [--name <Brand>]]` | key URLs; optional: queries people ask (paid, about $0.04 each, cap `--max-usd`, default 1) | `ai_access.py` (robots.txt per bot; HTML without JavaScript vs rendered), then `ai_citations.py`, then the same with `--force-search` for the queries answered from memory |
| gsc | `python3 -I scripts/run.py gsc --site sc-domain:<domain>` | Search Console read access | performance by page, by query; queries at position 4-20 and several pages on one query |
| recheck | `python3 -I scripts/run.py recheck out/<host>/<date>-<task>/report.md` | an earlier report | the same task with the same inputs, plus "What changed" per step |

A full audit is speed, tech, ai, gsc, in this order. A task without its access (no Search Console key, no queries) is not run; the final report says so under "Not checked".

## How to run a task

1. Ask only for the task's inputs (table above). Do not invent inputs the person did not give.
2. Run the command. Do not run the task's scripts by hand, and do not add or skip steps.
3. Read `out/<host>/<date>-<task>/report.md`. When the report cuts an output, open the step's `NN-<step>.txt`.
4. Write findings into the report's Findings section, in the format below. Nothing holds: write "None".
5. Going deeper to explain a finding is allowed (a DevTools trace with `trace_window.py`, `links.py` on a Screaming Frog export, `page.py --links`, `gsc.py inspect`). Its command goes into that finding's Reproduce line; it never becomes a new section of the report.

## Reading a recheck

The recheck lists changed lines; it carries no findings over. In the recheck's Findings section, give every finding of the earlier report one status line, before any new finding. Write "None" only when the earlier report had no findings and nothing new holds.

The status comes from the finding's `Done when` line; for a finding without one, from the line its `Seen` quotes:
- `fixed`: that line now shows the expected value (count 0, bot allowed, flag gone) in a step that ran.
- `partly`: a count went down but not to the expected value (noindex 3 → 1). Name what is left.
- `still there`: the line is the same or worse.
- `not re-checked`: the step was dropped, failed or did not run. Fix the input or the tool and run the task again.

One line per finding: `<title>: <status>, <old> → <new> (out/<host>/<date>-<task>-recheck/, step N)`.

## Final report (full audit)

`out/<host>/<date>-report.md`, always these sections in this order:

1. **Summary**: one row per task: area, result, source (the task report).
2. **Findings**: from the task reports, the most important first.
3. **Candidates checked and dropped**: what looked like a finding and why it is not.
4. **Not checked**: the tasks' "Not checked" lists, plus the tasks not run and why.

## Finding format

```
### <short claim in plain words>
Seen: <what, where> - <number> (<source>, <date>)
Why it matters: <one sentence, the consequence for traffic or users>
Reproduce: <command or URL>
Owner to confirm: <what only they can see>
```

## Casebook

- **Google AI Overviews** are checked in a browser through MCP, not by `run.py`: follow [`ai-overviews.md`](ai-overviews.md), starting with its MCP preflight.
- **A step says "not run" or "dropped".** Leave it; it is part of the report. Fix the input or the script, then run the whole task again, not that step alone.
- **The person asks for a check no task covers** (hreflang across languages, one page in DevTools). Do it as a separate, named check with its command. Do not fold it into a task.
- **Lab says 42, users say fine.** Report the users' number. Mention the lab run only if it explains something.
- **A crawl row is 429.** Re-fetch that URL alone after a pause before counting it as an error.
- **Origin data instead of URL data** (`(origin)` in the speed table). Say so; it is the whole site, not that page.
- **Search Console position 8 from 3 impressions.** Not a finding. `opportunities` already drops rows under 20 impressions.
- **A training bot is blocked** (GPTBot, ClaudeBot, CCBot, Google-Extended). The owner's choice, not a finding: it keeps the site out of model training, not out of AI search. A finding is a blocked search or user bot (OAI-SearchBot, PerplexityBot, ChatGPT-User ...), often blocked by accident together with GPTBot.
- **Text only after JavaScript** (`ai_access.py` flags `words`, `h1`, `jsonld`). Most AI crawlers read the HTML without running scripts, so that text does not exist for them; Googlebot renders it. Report with both numbers.
- **The rendered page has less text than the HTML.** Usually a bot challenge or a consent wall in headless Chrome. Look at it before reporting anything.
- **"Does the server block AI bots?"** Not checkable from outside without pretending to be the bot, which we do not do. Indirect sign: the ai task shows the page as consulted, so that bot got it. Otherwise: owner to confirm from server or CDN logs.
- **The AI answered from memory** (`searched` = no). Not "not cited": nobody was cited. The ai task asks those queries again with `--force-search` by itself; report both.
- **Keys.** Never print, never pass as an argument, never write into the repo. Scripts read them from the key folder; the pre-commit hook blocks them.
