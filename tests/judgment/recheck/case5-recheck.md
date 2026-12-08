# Speed: ex.test, 2026-12-08

| | |
|---|---|
| Self-tests | all passed |
| Re-check of | `out/ex.test/2026-12-01-speed/report.md` |

## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

````text
https://ex.test/  users LCP 3.5 s (needs improvement)  lab LCP 2.1 s
origin: average
````

## 2. What the HTML loads

| page | blocking scripts | blocking css | preconnect | preload | img | lazy | first img lazy | no size |
|---|---|---|---|---|---|---|---|---|
| / | 0 | 1 | 1 | 1 | 6 | 5 | no | 0 |

## What changed since 2026-12-01

### 1. Real users (CrUX p75), lab median of 3 runs, heaviest files

````diff
-https://ex.test/  users LCP 3.6 s (needs improvement)  lab LCP 2.9 s
+https://ex.test/  users LCP 3.5 s (needs improvement)  lab LCP 2.1 s
+origin: average
````

### 2. What the HTML loads

````diff
-{"first_img_lazy": true, "img_lazy": 6, "preloads": []}
+{"first_img_lazy": false, "img_lazy": 5, "preloads": ["/hero.webp"]}
````

## Findings
