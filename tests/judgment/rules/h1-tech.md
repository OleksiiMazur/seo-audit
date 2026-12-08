# Technical state: ex-web.test, 2026-12-03

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-web.test/sitemap.xml", "--template", "https://ex-web.test/webdesign-mannheim/", "https://ex-web.test/webdesign-heidelberg/", "https://ex-web.test/webdesign-speyer/", "https://ex-web.test/webdesign-worms/"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-web.test/sitemap.xml --template https://ex-web.test/webdesign-mannheim/ https://ex-web.test/webdesign-heidelberg/ https://ex-web.test/webdesign-speyer/ https://ex-web.test/webdesign-worms/` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-web.test/2026-12-03-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-web.test/sitemap.xml out/ex-web.test/2026-12-03-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
58 pages -> <out>/crawl.csv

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

pages under /webdesign-<city>/: 40 (words 380-420 each)
````

## 2. Text shared by pages of one template

- `python3 -I scripts/template_compare.py https://ex-web.test/webdesign-mannheim/ https://ex-web.test/webdesign-heidelberg/ https://ex-web.test/webdesign-speyer/ https://ex-web.test/webdesign-worms/`
- exit 0; full output: `02-templates.txt`

````text
base https://ex-web.test/webdesign-mannheim/  402 words
  https://ex-web.test/webdesign-heidelberg/   shared 88 %   own words 48
  https://ex-web.test/webdesign-speyer/       shared 91 %   own words 36
  https://ex-web.test/webdesign-worms/        shared 90 %   own words 40
the shared text: intro, 3 service blocks, FAQ; only the city name and one sentence differ
````

## Not checked

- Pages that are not in the sitemap or the URL list.
- Links by destination (`links.py`): needs a Screaming Frog export.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
