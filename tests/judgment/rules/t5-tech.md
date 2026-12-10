# Technical state: ex-praxis.test, 2026-12-10

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-praxis.test/sitemap.xml", "--sf"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-praxis.test/sitemap.xml --sf` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-praxis.test/2026-12-10-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-praxis.test/sitemap.xml out/ex-praxis.test/2026-12-10-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
64 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        1
  redirected                     0
  noindex                        0
  canonical points elsewhere     0
  no canonical                   30
  duplicate title                0
  no meta description            0
  h1 count is not 1              0
  article without dateModified   0
  broken JSON-LD                 0
  soft 404                       0
  blocked by robots.txt          0
  not fetched (robots.txt disallows seo-audit) 0

not 200: 1
  https://ex-praxis.test/leistungen/alt/ (404)

no canonical: 30
  https://ex-praxis.test/blog/rueckenschmerzen-im-buero/
  https://ex-praxis.test/blog/nackenverspannung-loesen/
  https://ex-praxis.test/blog/knie-nach-dem-joggen/
  https://ex-praxis.test/blog/kiefergelenk-und-haltung/
  https://ex-praxis.test/blog/schulter-nach-op/
  https://ex-praxis.test/blog/bandscheibenvorfall-uebungen/
  https://ex-praxis.test/blog/sitzen-im-homeoffice/
  https://ex-praxis.test/blog/faszien-was-stimmt/
  https://ex-praxis.test/blog/sport-nach-kreuzband/
  https://ex-praxis.test/blog/kopfschmerzen-und-nacken/
  ... 20 more in <out>/crawl.csv
````

## 2. Text shared by pages of one template

Not run: no --template given.

## 3. Screaming Frog: what following links finds (a separate source)

- `python3 -I scripts/sf.py crawl https://ex-praxis.test/ out/ex-praxis.test/2026-12-10-tech/sf --sitemap https://ex-praxis.test/sitemap.xml`
- exit 0; full output: `03-sf.txt`

````text
$ sf.sh --headless --crawl https://ex-praxis.test/ --output-folder <out>/sf --overwrite --export-format csv --export-tabs Internal:All --bulk-export Links:All Outlinks
tool version: Screaming Frog SEO Spider 25.1
export: 82 rows: 64 HTML, 18 other files, 0 without a response
status codes: 200: 81, 404: 1
free-version limit of 500 URLs: not reached (82 of 500 rows)
answers 403/429/503: 0
sitemap: 64 pages (https://ex-praxis.test/sitemap.xml)

found by following links:
  internal 4xx/5xx                     1
  internal redirects (3xx)             0
  redirect chains or loops (2+ hops)   0
  blocked by robots.txt                0
  indexable HTML not in the sitemap    0

internal 4xx/5xx: 1
  404  https://ex-praxis.test/leistungen/alt/  linked from 12 pages: https://ex-praxis.test/, https://ex-praxis.test/blog/bandscheibenvorfall-uebungen/, https://ex-praxis.test/blog/faszien-was-stimmt/ +9 more
````

## Not checked

- Pages that are not in the sitemap or the URL list (with --sf: those Screaming Frog reaches by links are in its step).
- Links by destination (`links.py`): needs a Screaming Frog export.
- hreflang between language versions: a separate named check (SKILL.md, Casebook).
- robots.txt for bots other than Googlebot: the ai task.
- Soft 404 worded otherwise: only a title or H1 with 404, not found, nicht gefunden, не знайдено counts, plus one made-up address per site.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
