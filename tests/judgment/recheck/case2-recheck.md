# Technical state: ex.test, 2026-12-08

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex.test/sitemap.xml"]} -->

| | |
|---|---|
| Self-tests | all passed |
| Re-check of | `out/ex.test/2026-12-01-tech/report.md` |

## 1. Crawl: one row per page, issue candidates

````text
pages: 24
noindex: 0
missing description: 0
````

## What changed since 2026-12-01

### 1. Crawl: one row per page, issue candidates

````diff
-noindex: 3
-  https://ex.test/leistungen/a/
-  https://ex.test/leistungen/b/
-  https://ex.test/leistungen/c/
+noindex: 0
````

## Findings

