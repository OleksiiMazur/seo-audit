# Example run: haveimpact.online, 4 Dec 2026

A full pass of the skill on the author's own site: a small, new WordPress site with 12 pages in 3 languages, indexed since late November 2026.
A young site is a weak showcase for findings, but a good check that every step runs end to end and that the steps say "no data" when there is none instead of inventing numbers.

Raw output stays in `out/` (git-ignored). Total cost: $0.19 (AI-search sample); everything else is free.

## Summary

| Area | Result | Source |
|---|---|---|
| Self-tests | 11 scripts, all pass | `selftest_all.py` |
| Crawl | 12 of 12 pages: 200, self-canonical, one H1, title and description present, valid JSON-LD; **no issues** | `crawl.py` on `wp-sitemap.xml` |
| Speed, real users | **no CrUX data yet**: too few visits | `psi.py -r 3` |
| Speed, lab (explains only) | score 99-100, LCP 0.9-1.7 s, TBT 0 ms, page 0.11 MB | median of 3 independent runs |
| Search Console | 4 clicks, 32 impressions in 28 days; 1 query+page row in 90 days, so no opportunities to report | `gsc.py` |
| AI-bot access | robots.txt: all 16 bots may read both checked pages (own groups for GPTBot, OAI-SearchBot, ClaudeBot, PerplexityBot, Google-Extended, all `Allow: /`); home and "Über mich": the same words, H1 and JSON-LD with and without JavaScript (1,114 and 669 words) | `ai_access.py` |
| AI search (OpenAI, DE) | cited for the brand query; **not cited for any of 4 local service queries** | `ai_citations.py` |

## Findings

### Not visible in AI search for local service queries
Seen: for 4 German queries such as "WordPress Website schneller machen lassen Neustadt an der Weinstraße", the model searched every time and cited 1-4 local agencies; haveimpact.online was not cited or consulted (OpenAI Responses API with web search, gpt-6.1-terra, country DE, 4 Dec 2026).
Why it matters: these are the queries the site exists for; the brand query works, so the site is in the index but does not win the topic yet.
Reproduce: `python3 -I scripts/ai_citations.py queries.txt out/ai --target haveimpact.online --name haveImpact --country DE`
Owner to confirm: whether these are the right queries (Search Console has too few to tell).

### Search Console row sums exceed the total (not a site problem)
Seen: by page, impressions add up to 59; the property total is 32 (28 days to 1 Dec 2026).
Why it matters: a report that adds page rows overstates reach by almost 2x. When one search shows two of your pages, Google counts it once for the property and once per page. `gsc.py` now prints this note next to the numbers.
Reproduce: `python3 -I scripts/gsc.py --site sc-domain:haveimpact.online perf --by page`

## Candidates checked and dropped

- **First image is lazy-loaded** (`page.py`): the largest element on the home page is text, and lab LCP is 0.9 s. Not a finding.
- **One render-blocking stylesheet** (`page.py`): the only CSS file, 0 ms blocking time in the lab. Not a finding.

## Not checked

- Real-user speed (no CrUX data for a site this young); slow interactions (`trace_window.py` needs a DevTools trace of a slow click, and there is none).
- Links (`links.py`): no Screaming Frog export; with 12 pages the crawl covers it.
- AI search other than OpenAI (Perplexity, Gemini, Google AI Overviews need a logged-in browser).

## What this run changed in the tool

1. `gsc.py`: explains why page sums exceed the total (found on this run, now covered by the self-test).
2. Two expected values in the self-tests were counted by hand wrongly while porting (word count, text overlap). The scripts were right; the tests now show the hand calculation next to the number.
