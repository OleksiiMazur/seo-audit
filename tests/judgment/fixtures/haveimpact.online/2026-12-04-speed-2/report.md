# Speed: haveimpact.online, 2026-12-04

<!-- run.py {"argv": ["speed", "https://haveimpact.online/", "https://haveimpact.online/website-schneller-machen/", "https://haveimpact.online/en/"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py speed https://haveimpact.online/ https://haveimpact.online/website-schneller-machen/ https://haveimpact.online/en/` |
| Self-tests | all passed |
| Full output | `out/haveimpact.online/2026-12-04-speed-2/` |

## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

- `python3 -I scripts/psi.py https://haveimpact.online/ https://haveimpact.online/website-schneller-machen/ https://haveimpact.online/en/ -r 3 --heavy 10 --save out/haveimpact.online/2026-12-04-speed-2/psi`
- exit 0; full output: `01-users.txt`

````text
url                                                  device  users LCP  users INP  users CLS  users TTFB  lab score          lab LCP  lab TBT  lab CLS
https://haveimpact.online/                           mobile  -          -          -          -           100 (99/100/100)   0.9 s    0 ms     0.000
https://haveimpact.online/website-schneller-machen/  mobile  -          -          -          -           100 (98/100/100)   0.9 s    0 ms     0.013
https://haveimpact.online/en/                        mobile  -          -          -          -           100 (100/100/100)  0.9 s    0 ms     0.000

https://haveimpact.online/ mobile (median run): page 0.11 MB; largest 10:
      27 KB  25 %  Document   https://haveimpact.online/
      16 KB  15 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-600-normal.woff2
      16 KB  15 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-500-normal.woff2
      15 KB  14 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-400-normal.woff2
      11 KB  10 %  Script     https://static.cloudflareinsights.com/beacon.min.js/vce701823e78c4301a35b7e07294d87301792088814092
       6 KB   5 %  Stylesheet https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/appear.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/lib/lazy.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/header.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/sections/hero-trust.js?ver=179

https://haveimpact.online/website-schneller-machen/ mobile (median run): page 0.11 MB; largest 10:
      29 KB  26 %  Document   https://haveimpact.online/website-schneller-machen/
      16 KB  14 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-600-normal.woff2
      16 KB  14 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-500-normal.woff2
      15 KB  14 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-400-normal.woff2
      11 KB   9 %  Script     https://static.cloudflareinsights.com/beacon.min.js/vce701823e78c4301a35b7e07294d87301792088814092
       6 KB   5 %  Stylesheet https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/sections/why.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/appear.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/lib/lazy.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/header.js?ver=1795999941

https://haveimpact.online/en/ mobile (median run): page 0.11 MB; largest 10:
      26 KB  24 %  Document   https://haveimpact.online/en/
      16 KB  15 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-600-normal.woff2
      16 KB  15 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-500-normal.woff2
      15 KB  14 %  Font       https://haveimpact.online/wp-content/themes/haveimpact/assets/fonts/onest-latin-400-normal.woff2
      11 KB  10 %  Script     https://static.cloudflareinsights.com/beacon.min.js/vce701823e78c4301a35b7e07294d87301792088814092
       6 KB   5 %  Stylesheet https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/appear.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/lib/lazy.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/core/header.js?ver=1795999941
       2 KB   2 %  Script     https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/js/sections/hero-trust.js?ver=179
````

## 2. What the HTML loads

- `python3 -I scripts/page.py https://haveimpact.online/`
- `python3 -I scripts/page.py https://haveimpact.online/website-schneller-machen/`
- `python3 -I scripts/page.py https://haveimpact.online/en/`
- exit 0, 0, 0; full output: `02-html.txt`

| page | blocking JS | blocking CSS | preconnect | preload | img | lazy | first img lazy | img no size |
|---|---|---|---|---|---|---|---|---|
| / | 0 | 1 | 0 | 5 | 3 | 3 | yes | 0 |
| /website-schneller-machen/ | 0 | 1 | 0 | 5 | 1 | 1 | yes | 0 |
| /en/ | 0 | 1 | 0 | 5 | 3 | 3 | yes | 0 |

Blocking files:

- `/  CSS  https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941`
- `/website-schneller-machen/  CSS  https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941`
- `/en/  CSS  https://haveimpact.online/wp-content/themes/haveimpact/assets/dist/css/site.css?ver=1795999941`

## Not checked

- Lab numbers explain; they are not findings. Speed findings come from the real-user columns.
- Which scripts slow down a click: needs a DevTools trace of a slow interaction (`trace_window.py`).

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->
