# Speed: ex.test, 2026-12-01

## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

````text
https://ex.test/  users LCP 3.6 s (needs improvement)  lab LCP 2.9 s
````

## 2. What the HTML loads

| page | blocking scripts | blocking css | preconnect | preload | img | lazy | first img lazy | no size |
|---|---|---|---|---|---|---|---|---|
| / | 0 | 1 | 1 | 0 | 6 | 6 | yes | 0 |

## Findings

### The first photo on the home page loads last
Seen: first image lazy = yes on / (page.py, 2026-12-01); users LCP 3.6 s (CrUX p75, 28 days to 2026-11-29)
Done when: page.py - first img lazy = no
Watch: users LCP (CrUX p75, 28 days)
Why it matters: the biggest picture on the first screen waits for the browser to scroll-check it, so the page looks empty longer.
Reproduce: python3 -I scripts/run.py speed https://ex.test/
Owner to confirm: none.
