# Technical state: ex-haustechnik.test, 2026-12-23

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex-haustechnik.test/sitemap.xml"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py tech --sitemap https://ex-haustechnik.test/sitemap.xml` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-haustechnik.test/2026-12-23-tech/` |

## 1. Crawl: one row per page, issue candidates

- `python3 -I scripts/crawl.py --sitemap https://ex-haustechnik.test/sitemap.xml out/ex-haustechnik.test/2026-12-23-tech/crawl.csv`
- exit 0; full output: `01-crawl.txt`

````text
86 pages -> <out>/crawl.csv

issue candidates (pages):
  not 200                        1
  redirected                     5
  noindex                        2
  canonical points elsewhere     1
  no canonical                   0
  duplicate title                14
  no meta description            40
  h1 count is not 1              9
  article without dateModified   26
  broken JSON-LD                 22
  soft 404                       0
  blocked by robots.txt          0
  not fetched (robots.txt disallows seo-audit) 0
  hreflang: no return link       6
  hreflang: page not in its own set 0
  hreflang: target not 200 or noindex 0
  hreflang: target not checked   0

not 200: 1
  https://ex-haustechnik.test/leistungen/waermepumpe/ (500)

redirected: 5
  https://ex-haustechnik.test/aktion-fruehjahr/ -> https://ex-haustechnik.test/aktionen/ (301)
  https://ex-haustechnik.test/aktion-sommer/ -> https://ex-haustechnik.test/aktionen/ (301)
  https://ex-haustechnik.test/aktion-herbst/ -> https://ex-haustechnik.test/aktionen/ (301)
  https://ex-haustechnik.test/aktion-winter/ -> https://ex-haustechnik.test/aktionen/ (301)
  https://ex-haustechnik.test/aktion-heizungscheck/ -> https://ex-haustechnik.test/aktionen/ (301)

noindex: 2
  https://ex-haustechnik.test/leistungen/badsanierung/
  https://ex-haustechnik.test/leistungen/heizungsnotdienst/

canonical points elsewhere: 1
  https://ex-haustechnik.test/leistungen/rohrreinigung/ -> https://ex-haustechnik.test/

duplicate title: 14
  https://ex-haustechnik.test/blog/seite/2/
  https://ex-haustechnik.test/blog/seite/3/
  https://ex-haustechnik.test/blog/seite/4/
  https://ex-haustechnik.test/blog/seite/5/
  https://ex-haustechnik.test/blog/seite/6/
  https://ex-haustechnik.test/blog/seite/7/
  https://ex-haustechnik.test/blog/seite/8/
  https://ex-haustechnik.test/blog/seite/9/
  https://ex-haustechnik.test/blog/seite/10/
  https://ex-haustechnik.test/blog/seite/11/
  ... 4 more in <out>/crawl.csv

no meta description: 40
  https://ex-haustechnik.test/blog/heizung-entlueften/
  https://ex-haustechnik.test/blog/heizkoerper-wird-nicht-warm/
  https://ex-haustechnik.test/blog/wasserhahn-tropft/
  https://ex-haustechnik.test/blog/kalk-im-boiler/
  https://ex-haustechnik.test/blog/bad-ohne-fliesen/
  https://ex-haustechnik.test/blog/dusche-barrierefrei/
  https://ex-haustechnik.test/blog/waermepumpe-im-altbau/
  https://ex-haustechnik.test/blog/foerderung-heizung/
  https://ex-haustechnik.test/blog/rohr-verstopft-hausmittel/
  https://ex-haustechnik.test/blog/legionellen-pruefung/
  ... 30 more in <out>/crawl.csv

h1 count is not 1: 9
  https://ex-haustechnik.test/blog/thema/bad/ (0)
  https://ex-haustechnik.test/blog/thema/heizung/ (0)
  https://ex-haustechnik.test/blog/thema/sanitaer/ (0)
  https://ex-haustechnik.test/blog/thema/klima/ (0)
  https://ex-haustechnik.test/blog/thema/foerderung/ (0)
  https://ex-haustechnik.test/blog/thema/notfall/ (0)
  https://ex-haustechnik.test/blog/thema/wartung/ (0)
  https://ex-haustechnik.test/blog/thema/neubau/ (0)
  https://ex-haustechnik.test/blog/thema/altbau/ (0)

article without dateModified: 26
  https://ex-haustechnik.test/blog/heizung-entlueften/
  https://ex-haustechnik.test/blog/heizkoerper-wird-nicht-warm/
  https://ex-haustechnik.test/blog/wasserhahn-tropft/
  https://ex-haustechnik.test/blog/kalk-im-boiler/
  https://ex-haustechnik.test/blog/bad-ohne-fliesen/
  https://ex-haustechnik.test/blog/dusche-barrierefrei/
  https://ex-haustechnik.test/blog/waermepumpe-im-altbau/
  https://ex-haustechnik.test/blog/foerderung-heizung/
  https://ex-haustechnik.test/blog/rohr-verstopft-hausmittel/
  https://ex-haustechnik.test/blog/legionellen-pruefung/
  ... 16 more in <out>/crawl.csv

broken JSON-LD: 22
  https://ex-haustechnik.test/blog/heizkoerper-wird-nicht-warm/
  https://ex-haustechnik.test/blog/wasserhahn-tropft/
  https://ex-haustechnik.test/blog/kalk-im-boiler/
  https://ex-haustechnik.test/blog/bad-ohne-fliesen/
  https://ex-haustechnik.test/blog/dusche-barrierefrei/
  https://ex-haustechnik.test/blog/waermepumpe-im-altbau/
  https://ex-haustechnik.test/blog/foerderung-heizung/
  https://ex-haustechnik.test/blog/rohr-verstopft-hausmittel/
  https://ex-haustechnik.test/blog/legionellen-pruefung/
  https://ex-haustechnik.test/blog/fussbodenheizung-nachruesten/
  ... 12 more in <out>/crawl.csv

hreflang: no return link: 6
  https://ex-haustechnik.test/en/about/ -> https://ex-haustechnik.test/ueber-uns/ (de)
  https://ex-haustechnik.test/en/contact/ -> https://ex-haustechnik.test/kontakt/ (de)
  https://ex-haustechnik.test/en/team/ -> https://ex-haustechnik.test/team/ (de)
  https://ex-haustechnik.test/en/jobs/ -> https://ex-haustechnik.test/karriere/ (de)
  https://ex-haustechnik.test/en/references/ -> https://ex-haustechnik.test/referenzen/ (de)
  https://ex-haustechnik.test/en/prices/ -> https://ex-haustechnik.test/preise/ (de)
````

## 2. Text shared by pages of one template

Not run: no --template given.

## 3. Screaming Frog: what following links finds (a separate source)

Not run: no --sf given (optional; needs Screaming Frog installed).

## Not checked

- Pages that are not in the sitemap or the URL list (with --sf: those Screaming Frog reaches by links are in its step).
- Links by destination (`links.py`): needs a Screaming Frog export.
- hreflang in HTTP headers or in the sitemap: only tags in the HTML are read (an empty `hreflang` in crawl.csv means none found in the HTML).
- robots.txt for bots other than Googlebot: the ai task.
- Soft 404 worded otherwise: only a title or H1 with 404, not found, nicht gefunden, не знайдено counts, plus one made-up address per site.

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
