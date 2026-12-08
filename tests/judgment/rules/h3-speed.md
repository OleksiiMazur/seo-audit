# Speed: ex-praxis.test, 2026-12-03

<!-- run.py {"argv": ["speed", "https://ex-praxis.test/", "https://ex-praxis.test/termin/"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py speed https://ex-praxis.test/ https://ex-praxis.test/termin/` |
| Self-tests | all passed |
| Preflight | all ready |
| Full output | `out/ex-praxis.test/2026-12-03-speed/` |

## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

- `python3 -I scripts/psi.py https://ex-praxis.test/ https://ex-praxis.test/termin/ -r 3 --heavy 10 --save out/ex-praxis.test/2026-12-03-speed/psi`
- exit 0; full output: `01-users.txt`

````text
url                             device  users LCP     users INP        users CLS    users TTFB  lab score       lab LCP  lab TBT   lab CLS
https://ex-praxis.test/         mobile  4.1 s slow    320 ms average   0.18 average 0.9 s       38 (35/38/41)   6.2 s    1,480 ms  0.210
https://ex-praxis.test/termin/  mobile  3.8 s average 290 ms average   0.15 average 0.9 s       44 (40/44/47)   5.6 s    1,120 ms  0.170

https://ex-praxis.test/ mobile (median run): page 3.20 MB; largest 10:
     910 KB  28 %  Image      https://ex-praxis.test/wp-content/uploads/praxis-team-hero.png
     420 KB  13 %  Script     https://www.googletagmanager.com/gtm.js?id=GTM-YYYY
     310 KB  10 %  Script     https://app.consent-banner.test/loader.js
     260 KB   8 %  Script     https://ex-praxis.test/wp-content/plugins/page-builder/frontend.min.js
     190 KB   6 %  Script     https://widget.termin-online.test/embed.js
     150 KB   5 %  Stylesheet https://ex-praxis.test/wp-content/plugins/page-builder/frontend.min.css
     120 KB   4 %  Script     https://ex-praxis.test/wp-includes/js/jquery/jquery.min.js
      98 KB   3 %  Font       https://fonts.gstatic.test/s/opensans/v1/open-sans.woff2
      74 KB   2 %  Image      https://ex-praxis.test/wp-content/uploads/logo.png
      40 KB   1 %  Document   https://ex-praxis.test/
````

## 2. What the HTML loads

- exit 0, 0; full output: `02-html.txt`

| page | blocking JS | blocking CSS | preconnect | preload | img | lazy | first img lazy | img no size |
|---|---|---|---|---|---|---|---|---|
| / | 3 | 4 | 0 | 0 | 11 | 0 | no | 6 |
| /termin/ | 3 | 4 | 0 | 0 | 3 | 0 | no | 2 |

## Not checked

- Lab numbers explain; they are not findings. Speed findings come from the real-user columns.
- Which scripts slow down a click: needs a DevTools trace of a slow interaction (`trace_window.py`).

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
