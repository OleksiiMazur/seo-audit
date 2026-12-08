# Speed: ex-shop.test, 2026-12-01

<!-- run.py {"argv": ["speed", "https://ex-shop.test/", "https://ex-shop.test/produkte/gartenstuhl-teak/", "https://ex-shop.test/kontakt/"]} -->

| | |
|---|---|
| Reproduce | `python3 -I scripts/run.py speed https://ex-shop.test/ https://ex-shop.test/produkte/gartenstuhl-teak/ https://ex-shop.test/kontakt/` |
| Self-tests | all passed |
| Preflight | all ready |
| Limits | PSI plan 9 (limit ≈25,000/day, used: unknown) |
| Full output | `out/ex-shop.test/2026-12-01-speed/` |

## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

- `python3 -I scripts/psi.py https://ex-shop.test/ https://ex-shop.test/produkte/gartenstuhl-teak/ https://ex-shop.test/kontakt/ -r 3 --heavy 10 --save out/ex-shop.test/2026-12-01-speed/psi`
- exit 0; full output: `01-users.txt`

````text
url                                             device  users LCP       users INP          users CLS     users TTFB  lab score       lab LCP  lab TBT  lab CLS
https://ex-shop.test/                           mobile  2.1 s fast      150 ms fast        0.02 fast     0.6 s       90 (42/90/93)   2.3 s    120 ms   0.010
https://ex-shop.test/produkte/gartenstuhl-teak/ mobile  3.6 s average   380 ms average     0.05 fast     0.8 s       61 (58/61/66)   4.4 s    640 ms   0.040
https://ex-shop.test/kontakt/                   mobile  -               -                  -             -           97 (96/97/98)   1.1 s    20 ms    0.000

https://ex-shop.test/produkte/gartenstuhl-teak/ mobile (median run): page 2.41 MB; largest 10:
     509 KB  21 %  Script     https://www.googletagmanager.com/gtm.js?id=GTM-XXXX
     384 KB  16 %  Image      https://ex-shop.test/media/gartenstuhl-teak-1.jpg
     210 KB   9 %  Script     https://ex-shop.test/assets/shop.js
     190 KB   8 %  Image      https://ex-shop.test/media/gartenstuhl-teak-2.jpg
     150 KB   6 %  Script     https://connect.facebook.net/en_US/fbevents.js
      96 KB   4 %  Stylesheet https://ex-shop.test/assets/shop.css
      64 KB   3 %  Font       https://ex-shop.test/assets/fonts/lato-400.woff2
      61 KB   3 %  Font       https://ex-shop.test/assets/fonts/lato-700.woff2
      38 KB   2 %  Document   https://ex-shop.test/produkte/gartenstuhl-teak/
      22 KB   1 %  Script     https://ex-shop.test/assets/reviews.js
````

## 2. What the HTML loads

- `python3 -I scripts/page.py https://ex-shop.test/`
- `python3 -I scripts/page.py https://ex-shop.test/produkte/gartenstuhl-teak/`
- `python3 -I scripts/page.py https://ex-shop.test/kontakt/`
- exit 0, 0, 0; full output: `02-html.txt`

| page | blocking JS | blocking CSS | preconnect | preload | img | lazy | first img lazy | img no size |
|---|---|---|---|---|---|---|---|---|
| / | 0 | 1 | 1 | 2 | 14 | 13 | no | 0 |
| /produkte/gartenstuhl-teak/ | 0 | 1 | 1 | 2 | 9 | 9 | yes | 0 |
| /kontakt/ | 0 | 1 | 1 | 2 | 1 | 1 | yes | 0 |

## Not checked

- Lab numbers explain; they are not findings. Speed findings come from the real-user columns.
- Which scripts slow down a click: needs a DevTools trace of a slow interaction (`trace_window.py`).

## Findings

<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->

## Questions for the owner

<!-- What only the owner can decide or knows. None: write None. -->

## Candidates checked and dropped

<!-- What looked like a finding, and why it is not. -->
