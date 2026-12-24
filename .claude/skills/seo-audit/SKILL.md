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
   robots.txt for our own User-Agent (`seo-audit`, else `*`) is obeyed: an address it disallows is listed, not fetched; `--owner-permission` for an audit the owner asked for.
   Exception: the optional `--sf` step of `tech`. The free Screaming Frog cannot be slowed down (its own speed, honest User-Agent `Screaming Frog SEO Spider`), so use it on small sites; its step warns when the site answers 403/429/503. With a licence, set 1 URL/s.

6. **Re-check before sending.**
   Why: sites change; a report with a finding that was fixed last week loses all trust.
   `run.py recheck <report.md>` repeats the task with the same inputs and lists what changed per step.

## Tasks

| Task | Command | Inputs | Steps, always in this order |
|---|---|---|---|
| speed | `python3 -I scripts/run.py speed <urls>` | 3-5 key URLs: home, top template, top article | `psi.py` (real users CrUX p75, lab median of 3, heaviest files), then `page.py` per URL (blocking scripts and CSS, images) |
| tech | `python3 -I scripts/run.py tech --site <url>` (or `--sitemap <url>`, or `--urls <file>`) `[--template <base> <others>] [--sf]` | the site's address (`--site` finds the sitemap; without one it takes the pages the home page links to, at most 50; the output's first line says which); optional: pages of one template; Screaming Frog installed for `--sf` | `crawl.py` (18 issue types, every one listed with its count; robots.txt read as Googlebot and for seo-audit, one made-up address for soft 404, hreflang and links between the crawled pages), then `template_compare.py`, then `sf.py` (only with `--sf`: Screaming Frog follows links from the home page; a separate source, never merged with or compared to `crawl.py`) |
| ai | `python3 -I scripts/run.py ai <urls> [--queries <file> --country <CC> [--name <Brand>]]` | key URLs; optional: queries people ask (paid, about $0.04 a run, 3 runs per query (`--runs`): 5 queries ≈ $0.60; cap `--max-usd` per step, default 2) | `ai_access.py` (robots.txt per bot; HTML without JavaScript vs rendered), then `ai_citations.py`, then the same with `--force-search` for the queries answered from memory |
| gsc | `python3 -I scripts/run.py gsc --site sc-domain:<domain>` | Search Console read access | performance by page, by query; queries at position 4-20 and several pages on one query; the words of those queries that the page's title and H1 lack (opens up to 30 pages) |
| recheck | `python3 -I scripts/run.py recheck out/<host>/<date>-<task>/report.md` | an earlier report | the same task with the same inputs, plus "What changed" per step |

A full audit is speed, tech, ai, gsc, in this order. A task without its access (no Search Console key, no queries) is not run; the final report says so under "Not checked".

## How to run a task

1. Ask only for the task's inputs (table above). Do not invent inputs the person did not give.
2. Run the command. Do not run the task's scripts by hand, and do not add or skip steps.
3. Read `out/<host>/<date>-<task>/report.md`. When the report cuts an output, open the step's `NN-<step>.txt`.
4. Give every candidate one verdict (below) and write it into its section: Findings, Questions for the owner, Candidates checked and dropped. Nothing holds: write "None".
5. Going deeper to explain a finding is allowed (a DevTools trace with `trace_window.py`, `links.py` on a Screaming Frog export, `page.py --links`, `gsc.py inspect`). Its command goes into that finding's Reproduce line; its output goes into `extra/` of the run folder; it never becomes a new section of the report.
6. Before a person sees the report: `python3 -I scripts/check_findings.py <report.md>`. It checks the fields, that every number in `Seen` is in its source, and `Done when`. A problem means: fix the finding, not the check.

## Verdicts

Why: a finding is a task for someone. If a thing that no one can finish this week (a ranking, a citation) or that only the owner can decide becomes a finding, the task can never be closed, or it is closed against the owner's will.

Every candidate gets exactly one verdict:

| Verdict | When | Where it goes |
|---|---|---|
| finding | someone can make a change, and a check shows right after it that the change is live | Findings, in the format below |
| owner question | the answer depends on the owner's intent, money or a choice between options: which page should rank, whether a block is on purpose, which tags stay | Questions for the owner; with options, as a decision note (below) |
| observation | true and it matters, but no change shows at once: citations in AI search, positions, a single run | one line in Summary with the date to look again; it stays an observation, also after a recheck |
| dropped | not true now, the owner's choice, noise, or not worth the effort (matrix below) | Candidates checked and dropped, with the reason |
| not checked | the step did not run, there is no data (CrUX `-`), no access | Not checked; "no data" is neither good nor bad |

A page marked "not fetched" (robots.txt disallows seo-audit) is **not checked**. It is not a finding.

### Weighing: impact × effort

Impact comes from the data, not from opinion:
- **high**: a page that earns money can drop out of Google or AI search, or real users see it `average` or `slow`;
- **medium**: pages are harder to tell apart in search, markup does not work, a money query sits at position 4-20;
- **low**: Google copes by itself (a missing description, it writes a snippet), or the data shows no effect.

Effort: **S** one setting or one template line; **M** a template change checked on a few pages; **L** many pages by hand, the platform, rewriting content.

| Impact \ Effort | S | M | L |
|---|---|---|---|
| high | finding, now | finding, now | decision note |
| medium | finding, now | finding, next | decision note |
| low | owner question: "cheap, small effect, your call" | dropped: not worth it now | dropped: not worth it now |

There is no section of general advice or best practices: every recommendation comes from a candidate in the reports. "None" is a full result.

### Decision note

For an owner question with options (two pages for one query, a blocked bot, removing or merging pages):

```
Decision: <one question>
Data: <numbers from the report, with their step>
Options: 1) ... 2) ... 3) do nothing: <what happens then>
Risk: <what can go wrong; how to undo it>
Recommended: <option>, <why in one line>
```

Until the owner decides there is no task. After the decision it becomes a finding.

### Changes that can harm: only through a decision note

Never a finding or a developer task directly, even when the person asks for it; always a decision note first, with the clicks and impressions of the pages it touches when `gsc` ran:
- taking pages out of search (`noindex`, `Disallow`, deleting);
- redirecting or merging pages; changing URLs or canonicals on many pages;
- any change to robots.txt; opening training bots the owner blocked;
- legal pages and the consent banner (Impressum, Datenschutz, cookie banner): never removed or hidden, also not for speed;
- removing tags, analytics or chat: that is the marketing's decision;
- another platform, theme or server rendering: always L.

## Reading a recheck

The recheck lists changed lines; it carries no findings over. In the recheck's Findings section, give every finding of the earlier report one status line, before any new finding. Write "None" only when the earlier report had no findings and nothing new holds.

The status comes from the finding's `Done when` line; for a finding without one, from the line its `Seen` quotes:
- `fixed`: that line now shows the expected value (count 0, bot allowed, flag gone) in a step that ran.
- `partly`: a count went down but not to the expected value (noindex 3 → 1). Name what is left.
- `still there`: the line is the same or worse.
- `not re-checked`: the step was dropped, failed or did not run. Fix the input or the tool and run the task again.

One line per finding: `<title>: <status>, <old> → <new> (out/<host>/<date>-<task>-recheck/, step N)`.

AI search in a recheck: only a share that moved (`cited 0 of 3` → `2 of 3`) shows as changed; it goes into a `Watch` line, never into a status. Other cited domains, one run more or less inside the same share, and the cost are noise: the recheck does not compare them (`cited-domains.txt`, `results.csv`).

## Final report (full audit)

`out/<host>/<date>-report.md`, always these sections in this order:

1. **Summary**: one row per task: area, result, source (the task report). Observations and caveats about the numbers (averages, sums of rows) go here.
2. **Findings**: from the task reports, the most important first.
3. **Questions for the owner**: with their decision notes.
4. **Candidates checked and dropped**: what looked like a finding and why it is not.
5. **Not checked**: the tasks' "Not checked" lists, plus the tasks not run and why.

## Finding format

```
### <short claim in plain words>
Seen: <what, where> - <number> (<source: a file of the run or "step NN">, <date>)
Why it matters: <one sentence, the consequence for traffic or users>
Reproduce: <command or URL>
Owner to confirm: <what only they can see>
Change: <what to change, as an instruction>
Done when: <command or URL> shows <the value expected right after the change>
Watch: <metric, command, when to look> (optional)
Effort: S | M | L, <basis in one line>
Priority: now | next
```

- **Done when** is what the person who makes the change can check the same day. Positions, impressions, clicks, CTR, citations, PageSpeed score and real-user (CrUX) numbers depend on Google and on weeks of data: they go into **Watch**, never into Done when.
- No change to write → it is not a finding: an owner question or an observation.
- A number computed from the source carries its formula: `5 % (25 of 545)`.

## Casebook

- **Google AI Overviews** are checked in a browser through MCP, not by `run.py`: follow [`ai-overviews.md`](ai-overviews.md), starting with its MCP preflight.
- **A step says "not run" or "dropped".** Leave it; it is part of the report. Fix the input or the script, then run the whole task again, not that step alone.
- **The person asks for a check no task covers** (one page in DevTools, hreflang in HTTP headers). Do it as a separate, named check with its command. Do not fold it into a task.
- **Lab says 42, users say fine.** Report the users' number. Mention the lab run only if it explains something.
- **A crawl row is 429.** Re-fetch that URL alone after a pause before counting it as an error.
- **One address in two steps** (`crawl.py` `not 200` and `sf.py` `internal 4xx/5xx`). One finding. Its Seen cites both steps, each with its own number; its Change covers what each step shows (the sitemap entry from step 1, the links from step 3). "A separate source" means the counts are not added up or compared, not that a finding may cite only one step.
- **Origin data instead of URL data** (`(origin)` in the speed table). Say so; it is the whole site, not that page.
- **Search Console position 8 from 3 impressions.** Not a finding. `opportunities` already drops rows under 20 impressions.
- **FAQ markup (`FAQPage`) asked for, to get into AI answers or Google results.** Not a finding and not a task. Google asks for no special markup for its AI answers, and since 7 May 2026 it shows FAQ results for no site at all (until then: government and health sites). This is about the markup, not about the questions and answers on the page: those are there for readers. An FAQ or its markup that is already on the site stays: it does no harm, so removing it is not a task either.
- **A training bot is blocked** (GPTBot, ClaudeBot, CCBot, Google-Extended). The owner's choice, not a finding: it keeps the site out of model training, not out of AI search. A finding is a blocked search or user bot (OAI-SearchBot, PerplexityBot, ChatGPT-User ...), often blocked by accident together with GPTBot.
- **Text only after JavaScript** (`ai_access.py` flags `words`, `h1`, `jsonld`). Most AI crawlers read the HTML without running scripts, so that text does not exist for them; Googlebot renders it. Report with both numbers.
- **The rendered page has less text than the HTML.** Usually a bot challenge or a consent wall in headless Chrome. Look at it before reporting anything.
- **"Does the server block AI bots?"** Not checkable from outside without pretending to be the bot, which we do not do. Indirect sign: the ai task shows the page as consulted, so that bot got it. Otherwise: owner to confirm from server or CDN logs.
- **The AI answered from memory** (`searched` = no). Not "not cited": nobody was cited. The ai task asks those queries again with `--force-search` by itself; report both.
- **Keys.** Never print, never pass as an argument, never write into the repo. Scripts read them from the key folder; the pre-commit hook blocks them.
