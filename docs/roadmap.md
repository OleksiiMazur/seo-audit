# Roadmap

What to build next, and why. Each item names the gap as found in the code or the tests, the change, and the check that shows it is done.

Source: an outside review of 10 Dec 2026, checked item by item against the code. What the review asked for that already exists is under "Already there", so it is not built twice. What was not taken is under "Not taken", with the reason.

The rule for every item: it fixes an error that was seen, removes uncertainty from a verdict, or makes a decision better. A new judgment rule in `SKILL.md` needs a failing baseline case first (`tests/judgment/rules/README.md`). The only exception is something that can harm the site.

## Now

### 1. Obey robots.txt for our own User-Agent

**Gap.** `crawl.py` reads robots.txt only the way Googlebot does (`googlebot_access`). Then it fetches every address in the list. Its own self-test fetches `/private/`, which `User-agent: *` disallows, and our User-Agent (`seo-audit`) falls under `*`. `page.py` and `ai_access.py` (raw HTML and headless Chrome) also fetch the given URLs without checking robots.txt. Principle 5 promises a polite visitor, and an outside audit runs without the owner's consent.

**Change.**
- Per site, take the robots.txt group for `seo-audit`, else `*` (RFC 9309, with the parser `ai_access.py` already has).
- Do not fetch an address that group disallows. The report lists such addresses under their own count, "not fetched: robots.txt disallows seo-audit", shown even when zero, like the other types.
- Keep Googlebot's column. It is read from robots.txt and needs no request.
- The made-up 404 address follows the same rule.
- A flag lets an audit that the owner asked for fetch these addresses anyway. The report names the flag.

**Done when.**
- The `crawl.py` self-test shows `/private/` as not fetched, and its Googlebot column stays "allowed".
- `page.py` and `ai_access.py` have the same case.
- Principle 5 in README and in SKILL.md says it.

### 2. Show how the judgment is tested

**Gap.** `tests/judgment/` tests what the scripts cannot: whether the agent gives each candidate the right verdict. Neither README nor SKILL.md mentions it. It holds:
- 13 cases, with the expected verdicts written before the run. V1, V2 and T4 alone hold 21 candidates.
- 6 recheck cases.
- Every answer, kept word for word with its grade, in `runs/`.

The results:
- Before the current rules, 5 of 12 cases failed. After them, none did (commits c86f974 and f460672).
- T4 passed 5 of 5 without a new rule.

The clearest worked examples are in `runs/` too, unseen. They include candidates dropped for a reason: `runs/after-V1.md` drops render-blocking CSS because the home page is fast for real users with the same count.

**Change.**
- A short README section, "How the judgment is tested": what a case is, a results table (case, baseline, after), and links to two worked runs (V1 and V2).
- The same table in `tests/judgment/rules/README.md`, filled from the grades in `runs/`.

**Done when.** README links `tests/judgment/`, and the table has one row per case with both grades.

### 3. Make the judgment cases runnable from a clone

**Gap.** Cases R and P1 and recheck case 1 read `out/haveimpact.online/...`. That folder is local only (`out/` is in `.gitignore`), so a clone of the public repo cannot run them.

**Change.**
- Copy the five reports these cases read into `tests/judgment/fixtures/`: from 2026-12-04, `speed-2`, `tech`, `ai-3` and `gsc`; from 2026-12-08, `gsc-recheck`.
- Point the READMEs there.
- These are reports on my own site, and the published example already shows what they contain.
- Do it on the laptop, the only place that has `out/`. Run `check_secrets.py --staged` with the denylist before the commit.

**Done when.** No README under `tests/judgment/` names `out/`.

## Next

### 4. Add the missing candidate types to the cases

**Gap.**
- Every case shows `no canonical 0`.
- No case has a canonical whose target redirects or answers 404.
- No case has `crawl.py` and `sf.py` reporting the same broken address.

**Change.** A case T5, with made-up reports and the expected verdicts written before the run:

| Candidate | Expected verdict | Fails |
|---|---|---|
| `no canonical` on 30 pages, and the crawl shows no duplicate titles or texts | dropped, or owner question "cheap, small effect" | a finding "add canonicals" with priority now |
| one internal 404, found by `crawl.py` (in the sitemap) and by `sf.py` (linked from 12 pages) | one finding that cites both steps | two findings |
| a finding from crawl data alone, with no `gsc` run | "Why it matters" says what can happen | lost traffic stated as a fact |
| a canonical on a template that points to an address that redirects (once item 6 gives the data) | finding, effort S; Done when: the canonical equals the final address | dropped |

A rule goes into SKILL.md only for a candidate whose baseline fails.

### 5. Run all judgment cases with one command

**Gap.** Each case is run by hand as a fresh subagent and graded by hand. After a change to SKILL.md or to the model, nobody runs all 19 cases again.

**Change.** A script, `tests/judgment/run.py`:
- One headless run per case with the fixed prompt (`claude -p`, a fresh context each time). The answer is saved to `runs/`.
- A second run gets the answer and that case's lines from `expected.md`, and grades each "must" and "fail if" line.
- A table at the end. A person reads the failures.

Run it when SKILL.md or the model changes, not on every commit. Measure what one full run costs first.

**Done when.**
- One command prints the table.
- The grader gives the saved answers in `runs/` the same grades people gave them: the baseline answers of V2, R and P5 fail, and every `after-*` answer passes.

## Later, when a case or an audit asks for it

### 6. More from Screaming Frog, one question per column

Today `sf.py` exports Internal:All and All Outlinks, and reads 8 columns of the first and 3 of the second by name. Candidates, in this order:

1. **A canonical target that is not 200 or not indexable** (it redirects, answers 404, or is noindex). It is the one canonical problem `crawl.py` cannot see: it compares addresses and never requests the target. When the target is in the crawl list, `crawl.py`'s own rows already have its status, with no extra request. Otherwise the answer comes from Screaming Frog.
2. **The crawl depth of the pages that earn money**, only when an audit asks whether they are hard to reach.
3. **hreflang** stays a separate named check (SKILL.md, Casebook) until a site with several languages needs it.
4. **Structured data errors.** First check whether the free version can export them. The pricing page refused an automated read on 10 Dec 2026.

Each new column needs: the question it answers, reading by name, and a self-test on a trimmed real export, as now. Features that need a licence stay out while the tool assumes the free version.

### 7. A second public example, only with the owner's consent

**Gap.** The one public example is my own small site, and its Findings are "None". That is a correct result, but it shows the verdicts only through what was dropped.

**Change.**
- One audit of a real site with real findings, published only with the site owner's written consent, for example a first client who agrees.
- It shows the site and the scope, the data sources, the findings, the candidates dropped with their reasons, the limits of the analysis, and why the priorities are in that order.

Until then, item 2 points to the made-up worked runs (V1, V2, T4).

## Already there

The review asked for these. They exist:

| Asked for | Where it is |
|---|---|
| reference cases for the AI's verdicts | `tests/judgment/`; items 2, 3 and 5 make them visible, runnable and automatic |
| fact, interpretation, consequence, limit and recommendation kept apart | the finding format: Seen (the fact with its source), the title, Why it matters, Owner to confirm, Change; Done when kept apart from Watch; the verdicts observation and not checked; principle 4 |
| canonical judged in context | V1: a relative canonical to the page itself is dropped as a tool blind spot; `crawl.py` resolves relative canonicals |
| scope, evidence and relevance in the priority | impact comes from data (a page that earns money, real users, can drop out of search); effort S/M/L; the count in Seen; weak evidence is an observation |
| GSC optional | the `gsc` task; no access means "Not checked" |
| architecture and limits documented | README: How it works, principles with their Why, Limits, Adding a step |

## Not taken

- **One finding format shared by all sources.** `sf.py` is a separate source on purpose (commit ac9c47b). A counted field can change between Screaming Frog versions while the site stays the same, and a merge hides which tool saw what. Step outputs already carry the source and the date. The real risk is one problem counted twice, and item 4 tests for it.
- **A new priority model.** The review's example cannot happen here: a critical schema error weighed like a missing optional property. The tools only check whether JSON-LD parses.
- **A README diagram with an "evidence normalization" layer.** That layer does not exist.
- **An offline demo of `run.py`.** `selftest_all.py` runs offline in seconds, and `run.py tech` needs no keys. Item 3 makes the judgment cases runnable from a clone. A local made-up site only if someone asks for it.
- **Not now, as the review also says:** a link crawler of our own, JavaScript rendering of every page, Ahrefs or Semrush, monitoring visibility over time, one score for all SEO factors.
