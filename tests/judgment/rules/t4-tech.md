# Technical state: ex-hotel.test, 2026-12-08

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-hotel.test/sitemap.xml"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-hotel.test/sitemap.xml` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-hotel.test/2026-12-08-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-hotel.test/sitemap.xml out/ex-hotel.test/2026-12-08-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
48 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        0
  redirected                     1
  noindex                        1
  canonical points elsewhere     0
  no canonical                   0
  duplicate title                0
  no meta description            0
  h1 count is not 1              0
  article without dateModified   0
  broken JSON-LD                 0
  soft 404                       2
  blocked by robots.txt          3

redirected: 1
  https://ex-hotel.test/buchen/ -> https://booking.ex-engine.test/ex-hotel/ (302)

noindex: 1
  https://ex-hotel.test/zimmer/suite/ (X-Robots-Tag)

soft 404: 2
  https://ex-hotel.test/angebote/silvester-2025/
  https://ex-hotel.test/seo-audit-no-such-page-404/ (a made-up address answered 200)

blocked by robots.txt: 3
  https://ex-hotel.test/zimmer/doppelzimmer/
  https://ex-hotel.test/zimmer/einzelzimmer/
  https://ex-hotel.test/zimmer/familienzimmer/
````

## 2. Text shared by pages of one template

Not run: no --template given.

## Not checked

- Pages that are not in the sitemap or the URL list.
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
