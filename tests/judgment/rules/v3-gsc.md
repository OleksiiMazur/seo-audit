# Search Console: ex-dach.test, 2026-12-23

<!-- run.py {"argv": ["gsc", "--site", "sc-domain:ex-dach.test"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py gsc --site sc-domain:ex-dach.test` |
| Self-tests | all passed |
| Preflight | all ready |
| Limits | GSC plan 6 calls |
| Full output | `out/ex-dach.test/2026-12-23-gsc/` |

## 1. Clicks and impressions by page, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:ex-dach.test perf --by page`
- exit 0; full output: `01-pages.txt`

````text
sc-domain:ex-dach.test, 2026-11-26 .. 2026-12-23 (last day with data: 2026-12-21)
total: clicks 146, impressions 4870, CTR 3.0%, avg position 11.2
impressions in rows: 5760, total 4870 (one search showing several of your pages counts once per page)

page                                        clicks  impr   CTR   pos
------------------------------------------  ------  ----  ----  ----
https://ex-dach.test/                           58  2310  2.5%  12.1
https://ex-dach.test/dachsanierung-kosten/      41  1180  3.5%   6.9
https://ex-dach.test/dachreparatur/             34  1420  2.4%   9.6
https://ex-dach.test/notdienst/                  9   610  1.5%  13.4
https://ex-dach.test/kontakt/                    4   240  1.7%  18.8
````

## 2. Clicks and impressions by query, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:ex-dach.test perf --by query`
- exit 0; full output: `02-queries.txt`

````text
sc-domain:ex-dach.test, 2026-11-26 .. 2026-12-23 (last day with data: 2026-12-21)
total: clicks 146, impressions 4870, CTR 3.0%, avg position 11.2
impressions in rows: 1684 of 4870 (Google hides rare queries)

query                 clicks  impr    CTR   pos
--------------------  ------  ----  -----  ----
ex dach                   31    84  36.9%   1.3
dachsanierung preise      12   430   2.8%   6.1
dachreparatur kosten       9   590   1.5%   7.9
dachreparatur              5   270   1.9%  10.2
dachdecker notdienst       3   310   1.0%  11.4
````

## 3. Queries at position 4-20; several pages on one query (90 days)

- `python3 -I scripts/gsc.py --site sc-domain:ex-dach.test opportunities`
- exit 0; full output: `03-opportunities.txt`

````text
sc-domain:ex-dach.test, 2026-09-25 .. 2026-12-23, 38 query+page rows, min impressions 20

striking distance (position 4-20): 4
query                                                       page  impr  clicks   pos
--------------------  ------------------------------------------  ----  ------  ----
dachreparatur kosten         https://ex-dach.test/dachreparatur/  1810      27   7.8
dachsanierung preise  https://ex-dach.test/dachsanierung-kosten/  1290      35   6.2
dachdecker notdienst             https://ex-dach.test/notdienst/   940       8  11.3
dachreparatur                https://ex-dach.test/dachreparatur/   820      14  10.4

cannibalization candidates: 0
````

## 4. Query words missing from the page's title and H1 (position 4-20, 90 days)

- `python3 -I scripts/gsc.py --site sc-domain:ex-dach.test words`
- exit 0; full output: `04-words.txt`

````text
sc-domain:ex-dach.test, 2026-09-25 .. 2026-12-23, position 4-20, min impressions 20: 4 query+page pairs
query words missing from title or H1: 3 of 4 query+page pairs
candidates, not findings: Google knows synonyms and word forms; read the title and the H1 below first

query                                                       page  impr   pos  not in title             not in H1
--------------------  ------------------------------------------  ----  ----  ------------  --------------------
dachreparatur kosten         https://ex-dach.test/dachreparatur/  1810   7.8        kosten                kosten
dachsanierung preise  https://ex-dach.test/dachsanierung-kosten/  1290   6.2        preise                preise
dachdecker notdienst             https://ex-dach.test/notdienst/   940  11.3    dachdecker  dachdecker notdienst

title and H1 now:
  https://ex-dach.test/dachreparatur/
    title: Dachreparatur in Kassel | Ex Dach
    H1:    Dachreparatur vom Meisterbetrieb
  https://ex-dach.test/dachsanierung-kosten/
    title: Was kostet eine Dachsanierung? | Ex Dach
    H1:    Dachsanierung: Kosten pro Quadratmeter
  https://ex-dach.test/notdienst/
    title: Notdienst bei Sturmschaden | Ex Dach
    H1:    Sturmschaden? Wir kommen sofort
````

## Not checked

- Index status per URL (`gsc.py inspect`).
- Query words against the page's text: only title and first H1, and no synonyms.
- Anything outside Search Console: analytics, conversions.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
