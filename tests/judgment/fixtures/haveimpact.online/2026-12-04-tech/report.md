# Technical state: haveimpact.online, 2026-12-04

<!-- run.py {"argv": ["tech", "--sitemap", "https://haveimpact.online/wp-sitemap.xml"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://haveimpact.online/wp-sitemap.xml` |
| Self-tests | all passed |
| Full output | `out/haveimpact.online/2026-12-04-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://haveimpact.online/wp-sitemap.xml out/haveimpact.online/2026-12-04-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
12 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        0
  redirected                     0
  noindex                        0
  canonical points elsewhere     0
  no canonical                   0
  duplicate title                0
  no meta description            0
  h1 count is not 1              0
  article without dateModified   0
  broken JSON-LD                 0
````

## 2. Text shared by pages of one template

Not run: no --template given.

## Not checked

- Pages that are not in the sitemap or the URL list.
- Links by destination (`links.py`): needs a Screaming Frog export.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->
