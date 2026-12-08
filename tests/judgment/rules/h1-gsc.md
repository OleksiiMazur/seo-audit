# Search Console: ex-web.test, 2026-12-03

<!-- run.py {"argv": ["gsc", "--site", "sc-domain:ex-web.test"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py gsc --site sc-domain:ex-web.test` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-web.test/2026-12-03-gsc/` |

## 1. Clicks and impressions by page, 28 days

- `python3 -I scripts/gsc.py --site sc-domain:ex-web.test perf --by page`
- exit 0; full output: `01-pages.txt`

````text
sc-domain:ex-web.test, 2026-11-03 .. 2026-11-30 (last day with data: 2026-11-30)
total: clicks 236, impressions 21,400, CTR 1.1%, avg position 17.9
impressions in rows: 22,050, total 21,400 (one search showing several of your pages counts once per page)

page                                          clicks   impr   CTR   pos
--------------------------------------------  ------  -----  ----  ----
https://ex-web.test/                              92   7,300  1.3%  12.0
https://ex-web.test/webdesign-mannheim/           31   2,940  1.1%   9.7
https://ex-web.test/webdesign-heidelberg/         22   2,100  1.0%  11.4
https://ex-web.test/leistungen/                   19   1,650  1.2%  15.2
https://ex-web.test/webdesign-speyer/             14   1,020  1.4%   8.9
https://ex-web.test/webdesign-worms/               6     880  0.7%  13.6
(34 more /webdesign-<city>/ pages: clicks 0-3 each, 24 clicks and 5,160 impressions together)
````

## 2. Clicks and impressions by query, 28 days

Not shown in this excerpt.

## 3. Queries at position 4-20; several pages on one query (90 days)

- exit 0; full output: `03-opportunities.txt`

````text
striking distance (position 4-20): 9 (6 of them "webdesign <city>" on its city page)

cannibalization candidates: 0
````

## Not checked

- Index status per URL (`gsc.py inspect`).
- Anything outside Search Console: analytics, conversions.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->
