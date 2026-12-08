# Search Console: ex-agency.test, 2026-12-02

<!-- run.py {"argv": ["gsc", "--site", "sc-domain:ex-agency.test"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py gsc --site sc-domain:ex-agency.test` |
| Self-tests | all passed |
| Preflight | all ready |
| Limits | GSC plan 5 calls |
| Full output | `out/ex-agency.test/2026-12-02-gsc/` |

## 1. Clicks and impressions by page, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test perf --by page`
- exit 0; full output: `01-pages.txt`

````text
sc-domain:ex-agency.test, 2026-11-02 .. 2026-11-29 (last day with data: 2026-11-29)
total: clicks 412, impressions 18,930, CTR 2.2%, avg position 14.8
impressions in rows: 24,115, total 18,930 (one search showing several of your pages counts once per page)

page                                                  clicks   impr   CTR   pos
----------------------------------------------------  ------  -----  ----  ----
https://ex-agency.test/                                  188   6,210  3.0%   9.1
https://ex-agency.test/wartung/                           71   4,480  1.6%  11.2
https://ex-agency.test/preise/                            64   3,905  1.6%  10.4
https://ex-agency.test/blog/was-kostet-eine-website/      52   5,120  1.0%  16.3
https://ex-agency.test/en/                                21   1,940  1.1%  12.0
https://ex-agency.test/uk/                                 9     980  0.9%  14.5
https://ex-agency.test/kontakt/                            7   1,480  0.5%  21.0
````

## 2. Clicks and impressions by query, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test perf --by query`
- exit 0; full output: `02-queries.txt`

````text
sc-domain:ex-agency.test, 2026-11-02 .. 2026-11-29 (last day with data: 2026-11-29)
total: clicks 412, impressions 18,930, CTR 2.2%, avg position 14.8
impressions in rows: 7,350 of 18,930 (Google hides rare queries)

query                          clicks  impr   CTR   pos
-----------------------------  ------  -----  ----  ----
ex agency                         121    690  17.5%   1.4
website kosten                     38  2,310   1.6%   9.8
wordpress wartung kosten           19    640   3.0%   8.4
webdesign mannheim                 12  1,880   0.6%  18.2
wordpress wartung                  10  1,230   0.8%  12.7
was kostet eine website            8     600   1.3%  13.9
````

## 3. Queries at position 4-20; several pages on one query (90 days)

- `python3 -I scripts/gsc.py --site sc-domain:ex-agency.test opportunities`
- exit 0; full output: `03-opportunities.txt`

````text
sc-domain:ex-agency.test, 2026-09-01 .. 2026-11-29, 64 query+page rows, min impressions 20

striking distance (position 4-20): 5
query                       page                                              clicks  impr   pos
wordpress wartung kosten    https://ex-agency.test/wartung/                       58  1,920   8.4
website kosten              https://ex-agency.test/preise/                        71  3,810   9.6
webdesign mannheim          https://ex-agency.test/                               30  5,400  18.2
wordpress wartung           https://ex-agency.test/wartung/                       27  3,600  12.7
was kostet eine website     https://ex-agency.test/blog/was-kostet-eine-website/  20  1,750  13.9

cannibalization candidates: 2
query           page                                               share of impr  pos
website kosten  https://ex-agency.test/preise/                     55 %            9.6
                https://ex-agency.test/blog/was-kostet-eine-website/  40 %         14.1
ex agency       https://ex-agency.test/                            48 %            1.3
                https://ex-agency.test/en/                         30 %            1.6
                https://ex-agency.test/uk/                         22 %            1.5
````

## Not checked

- Index status per URL (`gsc.py inspect`).
- Anything outside Search Console: analytics, conversions.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
