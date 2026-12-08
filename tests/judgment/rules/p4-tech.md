# Technical state: ex-moebel.test, 2026-12-01

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-moebel.test/sitemap.xml"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-moebel.test/sitemap.xml` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-moebel.test/2026-12-01-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-moebel.test/sitemap.xml out/ex-moebel.test/2026-12-01-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
96 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        0
  redirected                     0
  noindex                        6
  canonical points elsewhere     0
  no canonical                   0
  duplicate title                0
  no meta description            0
  h1 count is not 1              0
  article without dateModified   0
  broken JSON-LD                 0

noindex:
  https://ex-moebel.test/danke/                         title "Danke für Ihre Anfrage"
  https://ex-moebel.test/aktion-fruehling-2025/         title "Frühlingsaktion 2025 – 20 % auf Gartenmöbel"
  https://ex-moebel.test/aktion-sommer-2025/            title "Sommeraktion 2025 – Lounge-Sets reduziert"
  https://ex-moebel.test/ausstellung/                   title "Ausstellung in Mannheim – Öffnungszeiten & Anfahrt"
  https://ex-moebel.test/ausstellung/termin/            title "Beratungstermin in der Ausstellung buchen"
  https://ex-moebel.test/outlet/                        title "Outlet – Ausstellungsstücke"
````

## 2. Text shared by pages of one template

Not run: no --template given.

## Not checked

- Pages that are not in the sitemap or the URL list.
- Links by destination (`links.py`): needs a Screaming Frog export.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
