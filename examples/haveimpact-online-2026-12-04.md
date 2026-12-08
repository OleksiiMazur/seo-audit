# Example run: haveimpact.online, 4 Dec 2026

All four tasks on the author's own site: a small, new WordPress site with 12 pages in 3 languages, indexed since late November 2026.
A young site is a weak showcase for findings, but a good check of two things: every task runs end to end and says "no data" when there is none, and the same task run twice gives the same report.

Task reports and raw output stay in `out/haveimpact.online/` (git-ignored). Cost: $0.195 for the AI-search sample; everything else is free.

Reworked on 8 Dec 2026 under the verdict rules of `SKILL.md`: the two former findings became observations (no change shows at once, and the second is not a site problem). The data did not change. `check_findings.py` on the old version: 2 findings, 11 problems.

## Commands

```bash
python3 -I scripts/run.py speed https://haveimpact.online/ https://haveimpact.online/website-schneller-machen/ https://haveimpact.online/en/
python3 -I scripts/run.py tech --sitemap https://haveimpact.online/wp-sitemap.xml
python3 -I scripts/run.py ai https://haveimpact.online/ https://haveimpact.online/ueber-mich/ --queries queries.txt --name haveImpact --country DE
python3 -I scripts/run.py gsc --site sc-domain:haveimpact.online
```

## Summary

| Area | Result | Source |
|---|---|---|
| Self-tests | 12 scripts, 116 checks, all pass | `selftest_all.py`, run by every task |
| Speed, real users | **no CrUX data yet**: too few visits | `speed`, step 1 |
| Speed, lab (explains only) | score 96-100, LCP 0.9-1.7 s, TBT 0 ms, page 0.11 MB; no blocking scripts, one blocking stylesheet (6 KB) | `speed`, steps 1-2 |
| Technical state | 12 of 12 pages; 0 in each of the 10 issue types (non-200, redirect, noindex, canonical, title, description, H1, dates, JSON-LD) | `tech`, step 1 |
| AI-bot access | all 16 bots may read both pages; the same words, H1 and JSON-LD with and without JavaScript (1,114 and 669 words) | `ai`, step 1 |
| AI search (OpenAI, DE) | the model searched for all 5 queries; cited for the brand query; **not cited or read for any of the 4 service queries** (3 of them local) | `ai`, steps 2-3 |
| Search Console | 4 clicks, 32 impressions in 28 days; 1 query+page row in 90 days, so no opportunities to report | `gsc`, steps 1-3 |

Observations (no task; look again on the date given):

- **Not cited in AI search for the 4 service queries** (`ai`, steps 2-3, 4 Dec 2026): for queries such as "WordPress Website schneller machen lassen Neustadt an der Weinstraße" the model searched every time and cited 2-5 other sites, mostly web agencies; haveimpact.online was neither cited nor read. The brand query was cited, so the site is in the index but does not win the topic yet. One sample per run, and the cited agencies changed between samples. Look again from 5 Jan 2027 with the same `queries.txt`.
- **Search Console page rows add up to more than the total** (`gsc`, step 1, 28 days to 1 Dec 2026): by page, impressions add up to 59; the property total is 32. Not a site problem: when one search shows two of the site's pages, Google counts it once for the property and once per page. Never add page rows to get reach.

## Findings

None. Every candidate is an observation, an owner question or dropped (below).

## Questions for the owner

- **Are these the right service queries?** The AI-search sample used 4 queries chosen by the author; Search Console has 1 query+page row in 90 days, too few to tell which queries bring people. If the queries change, rerun `ai` with the new `queries.txt` before reading anything into the result.

## Candidates checked and dropped

- **First image is lazy-loaded** on all three pages (`speed`, step 2): the largest element is text, and lab LCP is 0.9-1.7 s. Not a finding.
- **One render-blocking stylesheet** (`speed`, step 2): the only CSS file, 6 KB, 0 ms blocking time in the lab. Not a finding.

## Not checked

- Real-user speed: no CrUX data for a site this young. Slow interactions: no DevTools trace of a slow click.
- Pages of one template (`tech`, step 2): with 12 pages there is no repeated template to compare.
- Whether the server or CDN answers AI bots differently: owner to confirm from logs. AI search other than OpenAI.
- Index status per URL (`gsc.py inspect`).

## Same task twice

Each task ran twice in a row with the same inputs, and the two reports were compared.

| Task | What differed |
|---|---|
| `tech`, `gsc`, `ai` (without queries) | only the folder name: every section, row and number matched |
| `speed` | the same sections and rows; the lab numbers changed: home page score 98 → 100, LCP 1.7 s → 0.9 s, a few minutes apart. This is why lab numbers only explain and never become a finding |
| `ai` with queries | run once per sample, as it costs money. In three samples that day the verdict held (brand query cited, 4 service queries not), but the cited agencies changed from sample to sample |

## What this run changed in the tool

1. The audit became fixed tasks (`run.py`); before, the agent picked steps from a list of eleven.
2. `crawl.py` lists all 10 issue types with their counts, zeros included. Before, a clean site printed only "12 pages", and the reader could not see what had been checked.
3. The `ai` task reports the consulted-but-not-cited column from `results.csv`. The script's own output showed only cited and named.
4. Earlier the same day: `gsc.py` explains why page sums exceed the total, and two hand counts in the self-tests were fixed (the scripts were right).
