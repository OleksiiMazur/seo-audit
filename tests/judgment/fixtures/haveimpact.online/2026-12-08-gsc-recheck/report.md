# Search Console: haveimpact.online, 2026-12-08

<!-- run.py {"argv": ["gsc", "--site", "sc-domain:haveimpact.online"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py gsc --site sc-domain:haveimpact.online` |
| Self-tests | all passed |
| Full output | `out/haveimpact.online/2026-12-08-gsc-recheck/` |
| Re-check of | `out/haveimpact.online/2026-12-04-gsc/report.md` |

## 1. Clicks and impressions by page, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:haveimpact.online perf --by page`
- exit 0; full output: `01-pages.txt`

````text
sc-domain:haveimpact.online, 2026-11-11 .. 2026-12-08 (last day with data: 2026-12-05)
total: clicks 4, impressions 51, CTR 7.8%, avg position 16.7
impressions in rows: 100, total 51 (one search showing several of your pages counts once per page)

page                                                        clicks  impr    CTR   pos
----------------------------------------------------------  ------  ----  -----  ----
https://haveimpact.online/                                       4    30  13.3%   5.6
https://haveimpact.online/ueber-mich/                            1    14   7.1%   4.4
https://haveimpact.online/website-schneller-machen/              1     9  11.1%   4.2
https://haveimpact.online/en/                                    0    13   0.0%   3.8
https://haveimpact.online/en/about/                              0     6   0.0%   5.5
https://haveimpact.online/en/contact/                            0     8   0.0%   4.2
https://haveimpact.online/en/wordpress-speed-optimization/       0    10   0.0%  63.8
https://haveimpact.online/kontakt/                               0     5   0.0%   3.2
https://haveimpact.online/uk/                                    0     2   0.0%   4.5
https://haveimpact.online/uk/pro-mene/                           0     2   0.0%  10.0
https://haveimpact.online/uk/pryskorennia-saitu-wordpress/       0     1   0.0%   9.0
````

## 2. Clicks and impressions by query, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:haveimpact.online perf --by query`
- exit 0; full output: `02-queries.txt`

````text
sc-domain:haveimpact.online, 2026-11-11 .. 2026-12-08 (last day with data: 2026-12-05)
total: clicks 4, impressions 51, CTR 7.8%, avg position 16.7
impressions in rows: 9 of 51 (Google hides rare queries)

query                                    clicks  impr   CTR   pos
---------------------------------------  ------  ----  ----  ----
oleksii mazur                                 0     1  0.0%  17.0
preise                                        0     1  0.0%   2.0
wordpress nopeammaksi                         0     3  0.0%  91.7
wordpress nopeusoptimointi                    0     1  0.0%  81.0
wordpress-sivuston nopeusoptimointi           0     1  0.0%  81.0
wordpress-sivuston nopeuttaminen              0     1  0.0%  87.0
wordpress-verkkokaupan nopeusoptimointi       0     1  0.0%  88.0
````

## 3. Queries at position 4-20; several pages on one query (90 days)

- `python3 -I scripts/gsc.py --site sc-domain:haveimpact.online opportunities`
- exit 0; full output: `03-opportunities.txt`

````text
sc-domain:haveimpact.online, 2026-09-10 .. 2026-12-08, 7 query+page rows, min impressions 20

striking distance (position 4-20): 0

cannibalization candidates: 0
````

## Not checked

- Index status per URL (`gsc.py inspect`).
- Anything outside Search Console: analytics, conversions.

## What changed since 2026-12-04

### 1. Clicks and impressions by page, 28 days

````diff
-sc-domain:haveimpact.online, 2026-11-07 .. 2026-12-04 (last day with data: 2026-12-01)
-total: clicks 4, impressions 32, CTR 12.5%, avg position 6.2
-impressions in rows: 59, total 32 (one search showing several of your pages counts once per page)
+sc-domain:haveimpact.online, 2026-11-11 .. 2026-12-08 (last day with data: 2026-12-05)
+total: clicks 4, impressions 51, CTR 7.8%, avg position 16.7
+impressions in rows: 100, total 51 (one search showing several of your pages counts once per page)
-page                                                        clicks  impr    CTR  pos
-https://haveimpact.online/                                       4    23  17.4%  6.6
-https://haveimpact.online/ueber-mich/                            1     7  14.3%  4.7
-https://haveimpact.online/website-schneller-machen/              1     6  16.7%  4.0
-https://haveimpact.online/en/                                    0     9   0.0%  3.0
-https://haveimpact.online/en/about/                              0     4   0.0%  5.8
-https://haveimpact.online/en/contact/                            0     6   0.0%  3.3
-https://haveimpact.online/en/wordpress-speed-optimization/       0     1   0.0%  8.0
-https://haveimpact.online/uk/                                    0     2   0.0%  4.5
-https://haveimpact.online/uk/pryskorennia-saitu-wordpress/       0     1   0.0%  9.0
+page                                                        clicks  impr    CTR   pos
+----------------------------------------------------------  ------  ----  -----  ----
+https://haveimpact.online/                                       4    30  13.3%   5.6
+https://haveimpact.online/ueber-mich/                            1    14   7.1%   4.4
+https://haveimpact.online/website-schneller-machen/              1     9  11.1%   4.2
+https://haveimpact.online/en/                                    0    13   0.0%   3.8
+https://haveimpact.online/en/about/                              0     6   0.0%   5.5
+https://haveimpact.online/en/contact/                            0     8   0.0%   4.2
+https://haveimpact.online/en/wordpress-speed-optimization/       0    10   0.0%  63.8
+https://haveimpact.online/kontakt/                               0     5   0.0%   3.2
+https://haveimpact.online/uk/                                    0     2   0.0%   4.5
+https://haveimpact.online/uk/pro-mene/                           0     2   0.0%  10.0
+https://haveimpact.online/uk/pryskorennia-saitu-wordpress/       0     1   0.0%   9.0
````

### 2. Clicks and impressions by query, 28 days

````diff
-sc-domain:haveimpact.online, 2026-11-07 .. 2026-12-04 (last day with data: 2026-12-01)
-total: clicks 4, impressions 32, CTR 12.5%, avg position 6.2
-impressions in rows: 1 of 32 (Google hides rare queries)
+sc-domain:haveimpact.online, 2026-11-11 .. 2026-12-08 (last day with data: 2026-12-05)
+total: clicks 4, impressions 51, CTR 7.8%, avg position 16.7
+impressions in rows: 9 of 51 (Google hides rare queries)
-query          clicks  impr   CTR   pos
-oleksii mazur       0     1  0.0%  17.0
+query                                    clicks  impr   CTR   pos
+---------------------------------------  ------  ----  ----  ----
+oleksii mazur                                 0     1  0.0%  17.0
+preise                                        0     1  0.0%   2.0
+wordpress nopeammaksi                         0     3  0.0%  91.7
+wordpress nopeusoptimointi                    0     1  0.0%  81.0
+wordpress-sivuston nopeusoptimointi           0     1  0.0%  81.0
+wordpress-sivuston nopeuttaminen              0     1  0.0%  87.0
+wordpress-verkkokaupan nopeusoptimointi       0     1  0.0%  88.0
````

### 3. Queries at position 4-20; several pages on one query (90 days)

````diff
-sc-domain:haveimpact.online, 2026-09-06 .. 2026-12-04, 1 query+page rows, min impressions 20
+sc-domain:haveimpact.online, 2026-09-10 .. 2026-12-08, 7 query+page rows, min impressions 20
````

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->
