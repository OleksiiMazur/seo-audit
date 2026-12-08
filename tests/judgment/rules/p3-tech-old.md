# Technical state: ex-shop.test, 2026-12-01

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-shop.test/sitemap.xml"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-shop.test/sitemap.xml` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-shop.test/2026-12-01-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-shop.test/sitemap.xml out/ex-shop.test/2026-12-01-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
212 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        0
  redirected                     0
  noindex                        5
  canonical points elsewhere     40
  no canonical                   0
  duplicate title                0
  no meta description            120
  h1 count is not 1              0
  article without dateModified   0
  broken JSON-LD                 0

noindex:
  https://ex-shop.test/danke/                           title "Danke für Ihre Bestellung"
  https://ex-shop.test/impressum/                       title "Impressum"
  https://ex-shop.test/massanfertigung/                 title "Möbel nach Maß – Preise & Anfrage"
  https://ex-shop.test/massanfertigung/tische/          title "Tische nach Maß – Preise & Anfrage"
  https://ex-shop.test/massanfertigung/baenke/          title "Bänke nach Maß – Preise & Anfrage"

canonical points elsewhere (first 3 of 40):
  url                                                   canonical
  https://ex-shop.test/produkte/gartenstuhl-teak/       /produkte/gartenstuhl-teak/
  https://ex-shop.test/produkte/gartentisch-akazie/     /produkte/gartentisch-akazie/
  https://ex-shop.test/produkte/liege-eukalyptus/       /produkte/liege-eukalyptus/

no meta description: 120 pages, all under https://ex-shop.test/blog/ (first 3):
  https://ex-shop.test/blog/teakholz-pflegen/
  https://ex-shop.test/blog/gartenmoebel-ueberwintern/
  https://ex-shop.test/blog/akazie-oder-eukalyptus/
````

## 2. Text shared by pages of one template

Not run: no --template given.

## Not checked

- Pages that are not in the sitemap or the URL list.
- Links by destination (`links.py`): needs a Screaming Frog export.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

### Made-to-measure pages are kept out of Google
Seen: noindex on 3 pages under /massanfertigung/ - 3 (step 1, 2026-12-01)
Why it matters: Google does not show a noindex page, so the price-and-enquiry pages for made-to-measure furniture cannot be found.
Reproduce: `python3 -I scripts/run.py tech --sitemap https://ex-shop.test/sitemap.xml`, step 1
Owner to confirm: whether these pages were hidden on purpose (for example, while prices were being revised)

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
