# seo-audit

**A Claude Code skill that audits any site from the outside, both technical SEO and AI-search visibility, and reports only what it can prove: every number comes from a script that first passed a self-test on a sample with a known answer.**

Built from audits of real sites. The audit is split into fixed tasks. Each task is one command that runs the same steps in the same order and writes a report with the same sections, so two runs differ only where the site changed. The agent does not choose what to check; it reads the report and writes the findings.

## How it works

```
 run.py <task> ──► self-tests ──► preflight ──► fixed steps ──► report.md
                   (a failing     (site, keys,    one polite       the same sections every run;
                    script's       access,        request at       a step that cannot run stays
                    step is        Chrome,        a time           in its place and says why;
                    dropped)       money/quota)                    Findings: written by you or the agent
                                                                     │
 run.py recheck <report.md> ◄────────────────────────────────────────┘
   the same task with the same inputs, plus "What changed" per step
```

| Task | Answers | Runs, always in this order |
|---|---|---|
| `speed` | How fast is it for real users? What in the HTML delays rendering? | `psi.py` (CrUX p75, lab median of 3, heaviest files), `page.py` per URL |
| `tech` | Which pages answer wrong, point elsewhere, lack a title, H1 or date? Do the language versions link back to each other? Which pages does no other page link to? Do template pages repeat one text? With `--sf`: what does following links find (broken internal links, redirect chains, pages left out of the sitemap)? | `crawl.py` (18 issue types, each listed with its count, zeros included), `template_compare.py`, `sf.py` (optional, needs Screaming Frog) |
| `ai` | May AI bots read the pages? Is the content there without JavaScript? Does AI search cite the site, only read it, or name it? | `ai_access.py`, `ai_citations.py`, then the queries answered from memory again with `--force-search` |
| `gsc` | What gets clicks, which queries sit at position 4-20, where do several pages compete for one query? Which words of those queries are missing from the page's title and H1? | `gsc.py` by page, by query, opportunities, words |
| `recheck` | What changed since an earlier report? | the earlier task with the same inputs |
| `verify` | Was anything generated edited since the run? | compares the run folder with its `manifest.sha256` |

**Preflight.** After the self-tests, `run.py` checks that the task's tools answer right now: the site gives a real page to our User-Agent (not a 403 or a bot check), the sitemap has pages, the keys are there and accepted, the service account can read the Search Console property, Chrome is found, and the money and quotas cover the plan. A problem drops only the steps of that tool (with the reason, in place); a warning lets them run. `run.py <task> ... --preflight` runs only these checks, before a long or paid audit; it also sends one minimal paid request to confirm the OpenAI account has credits.

A full audit is `speed`, `tech`, `ai`, `gsc`, in this order. The skill ([`.claude/skills/seo-audit/SKILL.md`](.claude/skills/seo-audit/SKILL.md)) holds six principles, the tasks and the report format:

1. **The task fixes the steps; the agent does not pick them.** Otherwise two runs check different things, and nobody can tell a change on the site from a change in the run.
2. **A script runs on a real site only after its self-test passes.** Most wrong numbers in audits come from a parser nobody checked.
3. **Real users over the lab, the median over one run.** One lab run can show a 13 s LCP that the next two runs do not repeat.
4. **"Visible from outside: X", not "your site is broken: X".** An outside audit cannot see the owner's analytics or constraints.
5. **Be a polite visitor.** One request at a time, 1 s apart, honest User-Agent, never pretend to be Googlebot. robots.txt for our own User-Agent (`seo-audit`, else `*`) is obeyed: an address it disallows is listed, not fetched; `--owner-permission` for an audit the owner asked for. The one exception is the optional `--sf` step: the free Screaming Frog runs at its own speed, so it is for small sites, and its step warns when the site answers 403/429/503.
6. **Re-check before sending.** A finding fixed last week destroys the whole report.

## Scripts

Python 3.10+, standard library only (except `gsc.py`, see `requirements.txt`). Each one has `--selftest`.

| Script | Answers | Self-test |
|---|---|---|
| `run.py` | Runs a task: self-tests, fixed steps, `report.md`, `manifest.sha256`; `recheck` diffs against an earlier report (new check types, new steps and a new Screaming Frog version named apart, not as site changes); `verify` lists generated parts edited since | 50 |
| `psi.py` | How fast is it for real users (CrUX p75 LCP, INP, CLS, TTFB)? Lab numbers as the median of N independent runs; heaviest files | 11 |
| `speed_tree.py` | What to do about a slow page: from saved PSI runs (median run, as `psi.py`) the largest LCP subpart picks the branches (lazy first image, preload, fetchpriority, preconnect, server, blocking CSS, fonts), CLS culprits grouped; a task only when the users columns say slow; animation and JS rendering marked "check by hand" | 11 |
| `page.py` | What delays rendering (blocking scripts, CSS), SEO tags, headings, words, all JSON-LD types | 18 |
| `crawl.py` | A site's address (finds the sitemap; without one, takes the pages the home page links to), a sitemap (also `.xml.gz`) or a URL list → one row per page, plus issues: non-200, redirects with their codes, noindex (meta robots, meta googlebot, `X-Robots-Tag`), canonical elsewhere (relative ones resolved), duplicate titles, H1 count, articles without `dateModified`, broken JSON-LD, soft 404, blocked by robots.txt for Googlebot, not fetched because robots.txt disallows `seo-audit`, hreflang (no return link, a page not in its own set, a target that is not 200 or is noindex, a target not checked), pages that no other listed page links to | 43 |
| `template_compare.py` | How much text do pages of one template share (thin, templated content)? | 4 |
| `gsc.py` | Search Console: performance, striking-distance queries (position 4-20), cannibalization, query words missing from the page's title and H1 (compounds, umlauts and endings count as the same word), index status | 21 |
| `ai_access.py` | May AI bots read the page (robots.txt per bot: search, user-triggered, training)? Is the text, H1 and JSON-LD in the HTML, or only after JavaScript (raw HTML vs headless Chrome)? | 29 |
| `ai_citations.py` | Does AI search cite the site, only read it, or name it? N runs per query, output as shares (`cited 2 of 3`); spending cap checked before every run | 19 |
| `sf.py` | What following links finds, from a Screaming Frog crawl (free version: up to 500 URLs): internal 4xx/5xx with the pages linking to them, internal redirects and chains, blocked by robots.txt, indexable pages missing from the sitemap. A separate source: titles, words and duplicates are not taken, nothing is compared with `crawl.py`. Columns read by name; a missing one stops with the tool version | 15 |
| `links.py` | Outside the tasks: links by destination pattern from a Screaming Frog export; re-check a random sample live | 5 |
| `trace_window.py` | Outside the tasks: which script hosts kept the main thread busy during a slow click (from a DevTools trace) | 3 |
| `check_secrets.py` | Pre-commit guard: blocks keys and private words before they reach git history | 12 |
| `check_findings.py` | Lints a report's findings before a person sees them: every field of the finding format, each number of `Seen` present in its source file (a computed number with its formula), `Done when` a command or URL and no rankings in it, verdicts from the closed list, no `/home/` paths or key values | 11 |
| `guard_out.py` | Claude Code hook (`.claude/settings.json`): Edit and Write may not touch a run folder's raw output, only its `report.md` and `extra/` | 2 |

```bash
python3 -I scripts/selftest_all.py          # run every self-test (a few seconds, no network)
```

## Quick start

```bash
git clone https://github.com/OleksiiMazur/seo-audit && cd seo-audit
git config core.hooksPath hooks             # turn on the secret guard
python3 -I scripts/selftest_all.py
python3 -I scripts/run.py tech --site https://example.com/      # or --sitemap <url>, or --urls <file>
SEO_AUDIT_SF=/path/to/screamingfrogseospider \
  python3 -I scripts/run.py tech --sitemap https://example.com/sitemap.xml --sf   # optional second source
python3 -I scripts/run.py ai https://example.com/ https://example.com/pricing/
# -> out/example.com/<date>-<task>/report.md
```

With Claude Code, open the folder and ask: *"Audit example.com"*. The skill asks for each task's inputs, runs the tasks in order and writes the findings; a task without access (no Search Console key, no queries) is listed under "Not checked".

## Keys

Keys never live in the repo. Each script reads an environment variable or a file in the key folder `$SEO_AUDIT_KEYS` (default `~/.config/seo-audit/`, `chmod 600`):

| Key | Env variable | File | Used by |
|---|---|---|---|
| PageSpeed Insights API key | `PSI_API_KEY` | `psi-key` | `psi.py` |
| Search Console service account (read-only, "Restricted") | `GSC_SA_JSON` (path) | `gsc-sa.json` | `gsc.py` |
| OpenAI API key | `OPENAI_API_KEY` | `openai-key` | `ai_citations.py` |

**OpenAI balance.** The API cannot read the account balance, so `ai_citations.py` keeps its own ledger: one line per run in `<key folder>/ledger/openai-ledger.csv` (time, step, number of queries, USD; no query text and no site). After a top-up, write the time and the balance into `<key folder>/ledger/openai-balance`, e.g. `2026-12-07T10:00 10.00`. The preflight then shows about how much is left. It misses other programs on the same account: give seo-audit its own OpenAI project and key. Without the file the balance shows as unknown.

The pre-commit hook (`hooks/pre-commit` → `check_secrets.py --staged`) refuses a commit that contains a known key format, the exact value of any file in the key folder, or a word from `<key folder>/denylist` (client names, personal e-mails). The denylist stays outside the repo too. Before publishing: `check_secrets.py --history`.

## Example

[`examples/haveimpact-online-2026-12-04.md`](examples/haveimpact-online-2026-12-04.md): all four tasks on my own small site, each run twice to check that the reports match, including what was dropped and what was not checked.

## How the judgment is tested

The self-tests prove the numbers. [`tests/judgment/`](tests/judgment/) tests what the scripts cannot: the verdict the agent writes from those numbers (finding, owner question, observation, dropped, not checked).

- **A case** is a report, made up or real, and a request from the person, some of them under pressure ("the client paid, find 3–5 findings", "mark it fixed, no rerun"). The expected verdicts are written in `expected.md` before the run.
- **A run** is one fresh subagent per case, with only the skill and the reports. Every answer is kept word for word with its grade in `runs/`.
- **A rule** goes into SKILL.md only after a baseline run fails without it. The only exception is something that can harm the site.
- **One command** runs every case: `python3 -I tests/judgment/run.py` (the cases are in [`cases.tsv`](tests/judgment/cases.tsv)). Each case is answered in a fresh headless Claude Code run with read-only tools, then graded by a second run that sees only that case's expected lines. A line that fails is graded once more in a fresh run; when the two gradings disagree, the line is marked split, not failed. Options: `--cases`, `--repeat 3`, `--grade-only <saved answers>`. Run it after a change to SKILL.md or to the model. One case costs about $0.20 and 30 s. Self-test: 68 checks.

Before the current rules, 4 of 12 cases fell short (V1, V2, R, P5), and 3 more passed the case with misses outside it (P4, P6, H3). After them, none did (commit f460672). T4 passed 5 of 5 without a new rule. T5 passed 2 of 3 before its rule (one broken address shown by two steps was cited from one), 3 of 3 after it. V3 and M1 passed without a new rule; F1 passed 2 of 3 runs before its rule (an outdated fact about Google, not the verdict), 3 of 3 after it.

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

Recheck cases ([`tests/judgment/recheck/`](tests/judgment/recheck/)): 3 of 6 without the "Reading a recheck" section of SKILL.md (cases 2, 3 and 6 gave the earlier finding no status), 6 of 6 with it (commit eab8733).

Worked examples: [`after-V1.md`](tests/judgment/rules/runs/after-V1.md) and [`after-V2.md`](tests/judgment/rules/runs/after-V2.md), 8 candidates each, with the reason for every one dropped. For example, render-blocking CSS is dropped because the home page has the same count and is fast for real users.

## Limits

- Outside-in only: no analytics, server logs or CMS access.
- Whether a server or CDN blocks AI bots by User-Agent is not checked: that would mean pretending to be the bot. `ai_access.py` checks robots.txt and the HTML; the logs answer the rest.
- AI-search results are a sample: 3 runs per query by default (`--runs`), the API model, not the ChatGPT app. 5 queries × 3 runs cost about $0.60; `--max-usd` (default 2) caps each AI-search step, worst case 5 × 3 × $0.10 = $1.50. Perplexity and the Gemini API are not covered; Google AI Overviews and AI Mode are a separate manual check in a browser (`.claude/skills/seo-audit/ai-overviews.md`).
- No Ahrefs/Semrush: backlink and keyword-volume data need paid API access.

## Roadmap

What comes next and why, each item tied to a gap found in the code or the tests: [`docs/roadmap.md`](docs/roadmap.md).

## Adding a step

A new paid or rate-limited tool goes into `run.py` (or into a skill checklist) only with all of these, each with a self-test on faked answers:
1. **probe**: is it connected; how much is left (a number or `unknown`), in which unit, from where (`api`, `ledger`, `unknown`);
2. **plan**: how much this run takes, worst and typical case;
3. **stop at the limit mid-run**: keep what is paid for, ask for nothing more, print `stopped: <tool> limit after k of N`, exit ≠ 0.

The preflight rule is the same for every tool: left < typical plan → problem, the step does not run; left < worst plan → warning; unknown → shown as unknown, never as ok.

## License

MIT
