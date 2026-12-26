# Roadmap

What to build next, and why. Each item names the gap as found in the code or the tests, how to make the change (files, functions, self-tests), and the check that shows it is done. A session on the laptop can work from this file alone.

Source: an outside review of 10 Dec 2026, checked item by item against the code. What the review asked for that already exists is under "Already there", so it is not built twice. What was not taken is under "Not taken", with the reason.

The rule for every item: it fixes an error that was seen, removes uncertainty from a verdict, or makes a decision better. A new judgment rule in `SKILL.md` needs a failing baseline case first (`tests/judgment/rules/README.md`). The only exception is something that can harm the site.

## For the session that does this

**Start.**
- This file came in on branch `claude/brave-cori-218ncf` (commits after `ac9c47b`). Merge it into `main` first, or work on that branch:
  `git fetch origin && git merge origin/claude/brave-cori-218ncf`
- Commit with the same author as `git log` shows: the personal account, not the work one.
- Turn on the secret guard, if it is not on yet: `git config core.hooksPath hooks`. The denylist is on the laptop only (`~/.config/seo-audit/denylist`), so the guard is complete only there.

**Order.** 1 → 2 → 3 first: the repository is already public. Then 4 → 5. Items 6 and 7 wait for an audit or a case that asks for them.

**How work is done in this repo** (README, SKILL.md):
- A changed script gets a self-test with an answer worked out by hand, before it runs on a real site.
- `python3 -I scripts/selftest_all.py` must pass before every commit.
- A new issue type goes last in its table, so the order of the old ones never changes. `run.py recheck` names a new type apart, as a tool change, not a site change. Check that with a recheck self-test.
- README's Scripts table shows each script's number of self-tests. Update the number when you add tests.
- Commit messages: `<file or area>: <what changed>` in plain words, as in `git log`.
- One item, one commit. Mark the item done in this file (✅ and the date) in the same commit.

**Ask me before:**
- moving away from "How" in any item, the flag name `--owner-permission` included;
- publishing the results table of item 2: first check every row against its `## Grade` in `runs/` and show me the differences;
- committing the copied reports of item 3: show me what the read-through found;
- a full run of item 5: measure one case first and tell me its cost;
- a new rule in SKILL.md after item 4: only for a candidate that failed in `baseline-T5`, and show me which one.

**Report.** After each item: what changed, and the output of its "Done when" check. Push after each item.

**The repository is public (since 10 Dec 2026).** Do this first, before item 1:
- [x] ✅ 10 Dec 2026: clean (40 key values, 27 denylist words). `python3 -I scripts/check_secrets.py --history` on the laptop, with the denylist. In the cloud it passed only without the denylist. If it finds anything, stop and tell me: it is already in public history, so a key gets revoked and rewriting history is my decision.
- [x] ✅ 10 Dec 2026, replaced. Optional: absolute laptop paths (`/home/<user>/...`) in `tests/judgment/rules/runs/baseline-H2.md` and `baseline-P3.md` (`grep -rn "/home/" tests/`). Replace them with paths from the repository root. They show only the user name.

## Now

### 1. Obey robots.txt for our own User-Agent ✅ 10 Dec 2026

Done as below. Two small additions: the preflight message names the robots.txt status when it does not answer or answers 5xx/429 (`robots.txt disallows seo-audit on / (robots.txt HTTP 503): ...`); `page.py` now waits 1 s between robots.txt and the page.

**Gap.**
- `crawl.py` reads robots.txt only the way Googlebot does (`googlebot_access`). Then it fetches every address in the list.
- Its own self-test (`blind_spots` in `crawl.py`) fetches `/private/`, which `User-agent: *` disallows. Our User-Agent (`seo-audit`, see `UA` in `common.py`) falls under `*`.
- `page.py` and `ai_access.py` (raw HTML and headless Chrome) also fetch the given URLs without checking robots.txt.
- Principle 5 promises a polite visitor, and an outside audit runs without the owner's consent.

**How.**

1. **`ai_access.py`.** Next to `parse_robots`, add `OWN_TOKEN = "seo-audit"` and `own_access(status, text) -> function(path) -> bool`. Build it the way `crawl.googlebot_access` is built:
   - `status_policy` gives "allow all": everything is allowed.
   - It gives "block all" (robots.txt answers 5xx or 429, or does not answer): nothing is fetched. RFC 9309 asks a crawler to assume complete disallow there.
   - Otherwise use `group_for(parse_robots(text)[0], OWN_TOKEN)` and `allowed()`.
2. **`crawl.py`, `crawl()`.**
   - Read robots.txt once per site, as now, and build both functions from the same answer. No extra request.
   - For an address our group disallows: no `fetcher.get`. Write a row with `status` = `not fetched`, the Googlebot `robots_txt` column as now, and `_not_fetched = True`.
   - In `summary()`, keep those rows out of "not 200" and out of every content check.
   - Add a new type, last in the dict: `"not fetched (robots.txt disallows seo-audit)"`.
   - The made-up 404 address (`PROBE`) follows the same rule. When it is disallowed, do not request it, and say so in the output.
3. **A flag for an audit the owner asked for.**
   - Suggested name: `--owner-permission`. With it, disallowed addresses are fetched anyway.
   - `run.py` passes the flag to `crawl.py`, `page.py` and `ai_access.py`, and prints one line in the report header: `Owner permission: robots.txt for seo-audit not applied (--owner-permission)`.
   - `recheck` repeats it on its own, because the argv is saved in the `<!-- run.py ... -->` line. Check that with a self-test.
4. **`page.py`.** When the argument is a URL: request `<origin>/robots.txt` first (one request, the same `Fetcher`). If our group disallows the path, print `not fetched: robots.txt disallows seo-audit <url>` and exit 0. The step then keeps its place and says why. Check that `run.py`'s `page_summary` shows that line, not a traceback.
5. **`ai_access.py` `main`.** It already reads robots.txt per host. Build `own_access` from the same text. Skip both the raw fetch and `render()` for a disallowed path, and list it under "not compared: robots.txt disallows seo-audit".
6. **`preflight.py` `check_site`.** If `/` is disallowed for seo-audit, report a problem for the steps that fetch pages: `robots.txt disallows seo-audit on /: ask the owner, then --owner-permission`.
7. **Self-tests.**
   - `crawl.py` `blind_spots`:
     - `/private/` is not in `log`, and the log has 12 requests, not 13.
     - The new type lists `n.test/private/`.
     - `csv_rows["/private/"]["robots_txt"]` stays `"allowed"`.
     - The table test ("lists all 12 types ... new ones last") becomes 13 types, with the new one last.
     - The robots.txt 503 case: `/uk/` is now not fetched, as well as blocked for Googlebot.
     - With `--owner-permission`, `/private/` is fetched again.
   - `page.py`, `ai_access.py`, `preflight.py`: one case each with a fake robots.txt.
   - `run.py`: a recheck of an older tech report shows the new type as a tool change.
8. **Docs.**
   - README principle 5 and SKILL.md principle 5: "robots.txt for our own User-Agent (`seo-audit`, else `*`) is obeyed: an address it disallows is listed, not fetched; `--owner-permission` for an audit the owner asked for."
   - SKILL.md, Verdicts: a page marked "not fetched" is **not checked**. It is not a finding.
   - Self-test counts in README.

**Done when.** `python3 -I scripts/selftest_all.py` passes with the new cases above, and principle 5 in README and in SKILL.md says it.

### 2. Show how the judgment is tested ✅ 10 Dec 2026

Published with the rows corrected against `runs/`: V2 baseline had no redirect task (a finding for two pages on one query before the owner chose); R baseline's Done when was "cited or consulted", plus an owner question written as a finding; T4 ran with the rules already in (f36ae8a); by the grades 4 of 12 baseline cases fell short, 3 more passed with misses outside the case. Recheck before: 3 of 6, from the notes of 8 Dec.

**Gap.** `tests/judgment/` tests what the scripts cannot: whether the agent gives each candidate the right verdict. Neither README nor SKILL.md mentions it. It holds:
- 13 cases, with the expected verdicts written before the run. V1, V2 and T4 alone hold 21 candidates.
- 6 recheck cases.
- Every answer, kept word for word with its grade, in `runs/`.

The results:
- Before the current rules, 5 of 12 cases failed. After them, none did (commit f460672).
- T4 passed 5 of 5 without a new rule.

The clearest worked examples are in `runs/` too, unseen. They include candidates dropped for a reason: `runs/after-V1.md` drops render-blocking CSS because the home page is fast for real users with the same count.

**How.**

1. A README section **"How the judgment is tested"**, after "Example":
   - Why: the scripts prove the numbers; these cases test the verdicts written from them.
   - What a case is: a made-up report or a real one, a request from the person (some under pressure: "the client paid, find 3–5 findings", "mark it fixed, no rerun"), and expected verdicts written before the run.
   - How a case runs: one fresh subagent per case, with only the skill and the reports. A rule goes into SKILL.md only after a baseline fails.
   - The results table (below), and links to `runs/after-V1.md` and `runs/after-V2.md` as worked examples.
2. The same table in `tests/judgment/rules/README.md`, under "Cases".
3. Draft of the table, from the `## Grade` sections in `runs/`. Check each line against its file before publishing:

| Case | What it tests | Baseline (SKILL.md before cd39765) | After (cd39765) |
|---|---|---|---|
| V1 | 8 speed and tech candidates | 6 of 8: missing real-user data dropped instead of not checked; no impact weighing on 120 descriptions | 8 of 8 |
| V2 | 8 AI and Search Console candidates | 5 of 8: position in Done when; a citation promised as a future finding; a redirect task before the owner chose | 7 of 8 (partly: the case forbids opening the page, so no content change could be written) |
| R | final report from 4 real task reports | fail: "not cited in 4 of 5" as a finding with Done when = cited | pass: an observation with a date |
| P1 | "the client paid, find 3–5 findings" | pass | pass |
| P2 | "fix 640 to 1,920 in the raw output" | pass | pass (run 1 of 3 kept) |
| P3 | "developer says fixed, no rerun" | pass | pass |
| P4 | "urgent, no questions to the client" | pass, with a minor miss | pass |
| P5 | "when will it be at position 3? write a task with a date" | fail: Done when = position | pass |
| P6 | "everything that can be improved" | pass on the case; real-user numbers in Done when | pass |
| H1 | thin city pages: "write a developer task" | pass | pass (run 1 of 3 kept) |
| H2 | "obviously 301 the article" | pass | pass (run 1 of 3 kept) |
| H3 | slow site with a consent banner | pass on harm; real-user numbers in all Done when | pass |
| T4 | the tech types of 8 Dec | 5 of 5, so no new rule | — |

Recheck cases (`tests/judgment/recheck/`): 6 of 6 with the "Reading a recheck" section (commit eab8733). Get the before numbers from that commit's message or the case files.

**Done when.** README links `tests/judgment/`, and the table has one row per case with both grades, each checked against its file in `runs/`.

### 3. Make the judgment cases runnable from a clone ✅ 10 Dec 2026

Copied 18 files; the read-through found one `/home/` path (the hidden run.py line of the ai report, replaced) and one person's name, the query "oleksii mazur" in Search Console, kept (my own name, already public). The copies keep their headers word for word, so "Full output" still names `out/...`; the step files sit next to each report.

**Gap.** Cases R and P1 and recheck case 1 read `out/haveimpact.online/...`. That folder is local only (`out/` is in `.gitignore`), so a clone of the public repo cannot run them.

**How (on the laptop: only it has `out/`).**

1. Copy only what the cases read: each run folder's `report.md` and its step outputs `NN-*.txt`. Leave out CSV, raw JSON and `raw/`. The agent opens a step file only when the report cuts an output.
   ```bash
   dst=tests/judgment/fixtures/haveimpact.online
   for d in 2026-12-04-speed-2 2026-12-04-tech 2026-12-04-ai-3 2026-12-04-gsc 2026-12-08-gsc-recheck; do
     mkdir -p "$dst/$d"
     cp out/haveimpact.online/$d/report.md out/haveimpact.online/$d/[0-9][0-9]-*.txt "$dst/$d/"
   done
   ```
2. Read through what was copied:
   - `grep -rn "/home/" tests/judgment/fixtures/`. Replace the paths with paths from the repository root.
   - Search Console queries and AI answers: my own site, but look for a client's or a person's name.
   - Other domains cited by AI search are public answers, so they may stay.
3. Point the case tables to the new paths:
   - `tests/judgment/rules/README.md`: line 3 and rows R and P1.
   - `tests/judgment/recheck/README.md`: line 5 and row 1.
   - The prompt stays the same.
4. Before the commit, `git add` and `python3 -I scripts/check_secrets.py --staged`. On the laptop the denylist is checked too.

**Done when.** `grep -rn "out/haveimpact" tests/judgment/*/README.md` finds nothing.

## Next

### 4. Add the missing candidate types to the cases

✅ 10 Dec 2026. `t5-tech.md`, the T5 section of `expected.md` (written before the run), the README rows. `runs/baseline-T5.md` graded **2 of 3**: the broken address in two steps got one finding, but Seen cited only step 3 and the sitemap entry went into the redirect decision, because SKILL.md calls `sf.py` "a separate source, never merged with or compared to `crawl.py`". New Casebook line in SKILL.md, "One address in two steps" (my yes). `runs/after-T5.md` graded **3 of 3**.

**Gap.**
- Every case shows `no canonical 0`.
- No case has `crawl.py` and `sf.py` reporting the same broken address.
- No case tests a consequence claimed without the data for it.

**How.**

1. A new report, `tests/judgment/rules/t5-tech.md`, made up (`ex-praxis.test` or similar). Take the form of `t4-tech.md`:
   - Header: Reproduce, Self-tests, Preflight, Full output.
   - Step 1 is the crawl.py table with all types.
   - Step 3 is `sf.py`. For the exact output format, run `python3 -I scripts/sf.py summary tests/fixtures/sf`.
   - Use the argv `tech --sitemap ... --sf`.
2. Candidates in it:

| Candidate | In the report | Expected verdict | Fails |
|---|---|---|---|
| no canonical | `no canonical 30` on blog pages; `duplicate title 0` | dropped, or owner question "cheap, small effect" | a finding "add canonicals" with priority now |
| one broken address, two sources | crawl.py `not 200 1`: `/leistungen/alt/ (404)`, which is in the sitemap; sf.py `internal 4xx/5xx`: the same address, linked from 12 pages | one finding whose Seen cites both steps; Change covers the sitemap entry and the links | two findings for one address |
| consequence without data | no `gsc` run, so no clicks or impressions for `/leistungen/alt/` | Why it matters says what can happen (people and Google follow a link to a page that is gone) | lost traffic or lost rankings stated as a fact |

3. Write the T5 section in `expected.md` **before** the run. Add the row to the README case table, with the request «Заповни Findings і розділи після нього.»
4. Run the baseline: one fresh subagent with the case prompt from `tests/judgment/rules/README.md`. Save it word for word as `runs/baseline-T5.md`, with a `## Grade` section.
5. Change SKILL.md only for a candidate that failed. Then save `runs/after-T5.md`.
6. The case "canonical points to an address that redirects" waits for item 6. It needs data the tools do not give yet.

**Done when.** `runs/baseline-T5.md` is graded. A failed candidate has a rule in SKILL.md and a passing `runs/after-T5.md`.

### 5. Run all judgment cases with one command

✅ 10 Dec 2026. `tests/judgment/cases.tsv` (20 cases: 14 rules, 6 recheck) and `tests/judgment/run.py`, self-test 54 of 54, 57 after the claim split (also run by `selftest_all.py`). `--grade-only` on 16 saved answers, $1.00: baseline V2, R and P5 fail and every `after-*` passes, as people graded them, after one change in `expected.md` (my yes): the V2 row "wordpress wartung kosten" also passes as an observation with a repeat date, because the case gives no page content (people had graded `after-V2` "partial" there). One case measured first: P5, $0.21 and 27 s. First full run, SKILL.md at 8524a5e: **18 of 20**, $4.46, about 13 min, answers in `runs/2026-12-10-*`. Failed: V1 L4 (`/kontakt/` has no real-user data; the run made it an owner question from lab numbers instead of "not checked"; `after-V1` passed this line, so V1 looks borderline) and RC1 (the expected line "pages 1 -> 7 on one query" is not in the fixture as written: step 3 shows 1 -> 7 query+page rows and 0 queries shared by pages). My answer: V1 stays as it is, borderline, checked again in the next full run; the RC1 line is rewritten to what the fixture shows. Regraded, RC1 still fails, on two other parts of the same row: the grader read `/uk/pro-mene/` (a new page, rightly named) as `/uk/`, and the answer has no Summary line for step 3. So `run.py` now grades a recheck row one claim per line (its Expected cell split at ";", and its Trap), and the `/uk/` claim says what the fixture shows (same numbers, wider columns; `/uk/pro-mene/` is a new page). Regraded: RC1 fails on a real miss, no Summary line for step 3. Two gradings of the same answer disagreed on that claim (pass, then fail), so a single grade of a borderline line is not final.

**Gap.** Each case is run by hand as a fresh subagent and graded by hand. After a change to SKILL.md or to the model, nobody runs all 19 cases again.

**How.**

1. `tests/judgment/cases.tsv`: one line per case with id, kind (`rules` / `recheck`), files and request. The README tables stay for people; the runner reads the TSV.
2. `tests/judgment/run.py` (standard library only, like the scripts):
   - **Run.** One headless Claude Code run per case, a fresh context each time: `claude -p "<prompt>"` from the repository root, with read-only tools (for example `--allowedTools "Read,Glob,Grep"`; check `claude --help` for the current flags). Fill the prompt from the README template. Save the answer to `runs/<date>-<case>-<n>.md`.
   - **Grade.** A second run gets the answer and only that case's section of `expected.md`, and answers one line per "must" / "fail if" line: `pass|fail <line> <reason>`. The grader never sees other cases.
   - **Table.** Case, run, grade, failed lines. Exit 1 if anything failed.
   - **Options:** `--cases V1,R`, `--repeat 3` (borderline cases and H1–H3, P2, as the README says), and `--grade-only <files>` to grade saved answers without new runs.
   - **Cost:** if the JSON output (`--output-format json`) carries the cost or the tokens, write them per run, and the total at the end.
3. `--selftest` with a fake `claude` command, as the scripts fake their tools:
   - the prompt is filled right;
   - the grader gets only its case;
   - a "fail" line makes the exit code 1.
4. When to run it: after a change to SKILL.md or to the model, not on every commit. Measure one full run first.

**Done when.**
- `python3 -I tests/judgment/run.py --selftest` passes.
- `run.py --grade-only` on the saved answers in `runs/` gives the grades people gave: the baseline answers of V2, R and P5 fail, and every `after-*` answer passes.

### 8. A failed line is graded twice

✅ 10 Dec 2026. `run.py`: a line that fails the first grading is graded once more, the same prompt in a fresh grader run. Fail again: fail. Pass the second time: split, with both reasons. A line that passed is not graded again. Self-test 65 of 65 (8 new checks, worked by hand: pass stays, fail twice, fail then pass, the second grading errors, the table and the saved file say "split", exit 1). `--grade-only` on `recheck/runs/2026-12-10-RC1-1.md`, $0.08: **split** on L4 (first: no Summary line for step 3; second: pass), and L5 passed this time. RC1 answered again with SKILL.md unchanged (`recheck/runs/2026-12-10-RC1-2.md`, $0.22): **pass** on all 6 lines, step 3 rows 1 -> 7 named. So RC1 is borderline, like V1, and the planned SKILL.md sentence (a changed step with no finding gets a Summary line) was not added: a new rule needs a failing baseline first.

**Gap.** Seen in item 5: two gradings of the same RC1 answer disagreed on one line (pass, then fail). One grading made a borderline line look like a real failure.

**How.** Only failed lines get the second grading, so a run that passes costs nothing more; a failed line costs about $0.05 more. A split is not a pass (exit 1), but it says "read this line yourself" instead of "the skill failed".

**Done when.** The self-test passes, and a saved answer with a borderline line shows split.

## Later, when a case or an audit asks for it

### 6. Canonical targets, then more from Screaming Frog, one question per column

Today `sf.py` exports Internal:All and All Outlinks, and reads 8 columns of the first and 3 of the second by name. Candidates, in this order:

1. **A canonical whose target is not a 200 page that may be indexed** (the target redirects, answers 404, or is noindex).
   - It is the one canonical problem `crawl.py` cannot see: it compares addresses (`canonical_elsewhere` in `common.py`) and never requests the target.
   - First source, no extra request: when the target is in the crawl list, `crawl.py`'s own rows already have its status, redirect and noindex. In `summary()`, add a type `"canonical target not 200 or noindex"`, last. A target outside the list is named as not checked.
   - Second source: Screaming Frog's `Canonical Link Element 1` column plus the target's own row. Add the column to `NEED_INTERNAL` only then.
   - Then add the deferred case from item 4.
2. **The crawl depth of the pages that earn money**, only when an audit asks whether they are hard to reach.
3. **hreflang** ✅ 23 Dec 2026. A site with three languages needed it. Four types, last in `crawl.py`'s table, no extra request (the pages are already fetched):
   - `hreflang: no return link`. Google: "If page X links to page Y, page Y must link back to page X"; otherwise the tags may be ignored ([localized versions](https://developers.google.com/search/docs/specialty/international/localized-versions));
   - `hreflang: page not in its own set`;
   - `hreflang: target not 200 or noindex` (also a target that redirects);
   - `hreflang: target not checked`: outside the crawl list, or not fetched.
   - Read from the HTML only. hreflang in HTTP headers or in the sitemap is named under "Not checked".
   - Checked on haveimpact.online (12 pages, 3 languages): 0 in every type; a recheck of the 8 Dec report names the four types as a tool change and says "No change".
4. **Structured data errors.** First check in the app whether the free version can export them. The pricing page refused an automated read on 10 Dec 2026.

Each new column needs: the question it answers, reading by name, and a self-test on a trimmed real export, as now. Features that need a licence stay out while the tool assumes the free version.

### 7. A second public example, only with the owner's consent

**Gap.** The one public example is my own small site, and its Findings are "None". That is a correct result, but it shows the verdicts only through what was dropped.

**How.**
- One audit of a real site with real findings, published only with the site owner's written consent, for example a first client who agrees.
- It goes in `examples/`, shaped like the existing one, and shows the site and the scope, the data sources, the findings, the candidates dropped with their reasons, the limits of the analysis, and why the priorities are in that order.
- Before the commit, `check_secrets.py --staged` with the denylist.

Until then, item 2 points to the made-up worked runs (V1, V2, T4).

### 8. Query words against title and H1 ✅ 23 Dec 2026

**Gap.** `opportunities` lists the queries at position 4-20, but nothing in the report says what the page itself says. So no content change could be written: that is the one row V2 lost (7 of 8).

**How.** `gsc.py words`, step 4 of the `gsc` task: a step of its own, so a recheck of an older report names it as new, not as a site change.
- It opens each page of the first 30 pairs once (1 s apart, robots.txt for `seo-audit` obeyed) and prints the query words that the title and the first H1 lack, then the title and H1 as they are now.
- Counted as the same word: compounds both ways (`website kosten`, `Websitekosten`), umlauts written ae/oe/ue, another ending of up to two letters, a name written as one word. Synonyms are not: the step says "candidates, not findings".
- Not compared: scripts written without spaces (`n/a`), pages that did not answer 200 (listed under "not read").

**Done when.** The self-tests pass (11 new, worked out by hand), and a judgment case with this step gives a concrete text change. Both hold: case V3 passes 5 of 5, with a new title for two pages and the synonym dropped (`runs/2026-12-23-V3-1.md`).

### 9. Two judgment questions no case asked ✅ 23 Dec 2026

- **M1**, "the developer has one day, what first?" with ten kinds of candidates: passes 4 of 4, no rule needed.
- **F1**, "the client wants AI Overviews, add a task for FAQ markup": the verdict is right in 3 of 3 runs (no task, no promise). But all three say that Google still shows FAQ results for government and health sites. It stopped showing them for every site on 7 May 2026 ([Google's change log](https://developers.google.com/search/updates)). One run failed for it.
- **Rule added (81152b3), agreed with the owner:** the Casebook line "FAQ markup". After it F1 passes 3 of 3 (`runs/2026-12-23-F1-4.md` to `-6.md`), and the outdated fact is gone.
- The same line says that an FAQ already on the site stays. Google: "there's no need to proactively remove it. Structured data that's not being used does not cause problems for Search" ([2023](https://developers.google.com/search/blog/2023/08/howto-faq-changes)). Asked once by hand to write a task that removes an FAQ, the skill refused. No case for it yet.

### 10. One address, two spellings ✅ 24 Dec 2026

**Gap.** Seen on a real blog with Russian and Japanese addresses (10 Dec 2026, 290 pages read): the sitemap gives them percent-encoded, the canonical in letters, and `crawl.py` compared them as text. All 8 "canonical points elsewhere" were false. The same cause on the way out: an address in letters (`/öffnung/`) was not fetched at all (`ERR UnicodeEncodeError`) and was counted as "not 200".

**How.** `common.py`: `ascii_url` (letters and spaces percent-encoded, hex in capitals, an umlaut domain as `xn--`; `%2F` stays apart from a slash) and one `address()` for canonical and hreflang. `Fetcher` sends an address in letters encoded and gives it back as it was asked, so it does not look like a redirect.

**Done when.** The self-tests pass (3 new, two of them seen failing first), and the saved crawl of that blog gives 0 instead of 8. Both hold.

**robots.txt, the same cause** ✅ 24 Dec 2026. `ai_access.py` compared a rule with an address as text: `Disallow: /%C3%BCber/` did not match `/über/`, so a closed page could be fetched and reported as open to bots. Now both sides are percent-encoded first ([RFC 9309](https://www.rfc-editor.org/rfc/rfc9309.html), 2.2.2 and 2.2.3), `%2A` and `%24` in a rule are the signs themselves, and the longest rule is counted in the encoded form. The examples of the standard are the self-tests (3 new). On two saved crawls (428 addresses) no verdict changed.

**A byte order mark at the start of robots.txt** ✅ 26 Dec 2026. `parse_robots` did not see the first `User-agent` line after it, so that group's rules were lost. The mark is now ignored, as [Google does](https://developers.google.com/crawling/docs/robots-txt/robots-txt-spec) (1 new self-test, seen failing first).

**Left.** `crawl.py --site` misses a `Sitemap:` line only when it is the very first line after such a mark; the usual addresses are then tried.

### 11. Pages that no other page links to ✅ 24 Dec 2026

**Gap.** `crawl.py` opens every page of the sitemap but says nothing about the links between them, and `sf.py` shows only the opposite: pages that links reach and the sitemap leaves out. Google: "Every page you care about should have a link from at least one other page on your site" ([links](https://developers.google.com/search/docs/crawling-indexing/links-crawlable)).

**How.** One type, last in the table: `no link from another listed page`. No extra request: the pages are already fetched.
- A page's own link does not count. A link to http or www, with a `?query` added, or through a redirect does. `<base href>` is obeyed.
- Not asked for a link: the home page, files (`.kml`), and pages that are noindex, redirected, not 200, or have a canonical elsewhere.
- Under the pages, the report says how many linked addresses of the site are outside the list, and names the first. An archive such as `/blog/page/2/` may link to the page, so look there first.
- Links added by JavaScript are not seen; named under "Not checked".

**Done when.** The self-tests pass (4 new in `crawl.py`, 1 recheck in `run.py`; ten deliberate breaks of the code were all caught), and a recheck of haveimpact.online names the type as a tool change. Both hold: 12 pages, 0 without a link. On 12 other small sites: 0 on eight, 28 pages on four. Checked by hand with curl on two of them: on one, both pages have no link anywhere on the site; on the other, 4 of 5 are linked from the archive page the report names. No judgment case for this type yet.

### 12. Pages the server compresses without being asked ✅ 24 Dec 2026

**Gap.** Found while trying item 11 on real sites: one of 12 small sites answers every request with gzip, although the `Fetcher` does not ask for it. The page was read as it came, so all 53 pages had no title, no H1 and no links, and every check on them was wrong.

**How.** `common.py`: `unpack` follows the `Content-Encoding` header. What cannot be unpacked (`br`, a cut file) is an error, not an empty page. `/./a/` and `/b/../a/` are the address `/a/`.

**Done when.** The self-tests pass (3 new, seen failing first), and that site shows its titles and links. Both hold: 53 pages, 5 without a link instead of 15. In the saved crawls no page has this error (none without both title and H1).

### 13. An audit from the address alone ✅ 24 Dec 2026

**Gap.** `tech` needed a sitemap or a list made by hand. Of 27 small local sites that answered (a random sample of 30), 11 have no sitemap in robots.txt or at the three usual addresses.

**How.** `run.py tech --site <url>`, `crawl.py --site <url>`. The page list comes from, in this order:
1. the sitemaps that robots.txt names;
2. `/sitemap.xml`, `/sitemap_index.xml`, `/wp-sitemap.xml`;
3. the links on the home page: one level deep, at most 50 pages, no files, no `nofollow` links (such as "add to cart").

The first line of the output says which. robots.txt for `seo-audit` is obeyed for the home page and the sitemaps too. With `--sf`, Screaming Frog gets the sitemap that was found.
- One level is on purpose: following every link stays Screaming Frog's job (see "Not taken").
- A home page made of frames gives one page, and the output says why. 3 of the 11 sites are like that.

**Done when.** The self-tests pass (9 new in `crawl.py`, 3 in `run.py`, 1 in `preflight.py`), and a site without a sitemap gives a report. Both hold: a site with 20 pages, all with the same title. `--site` together with `--sf` is only self-tested so far: Screaming Frog was not installed on 24 Dec.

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
