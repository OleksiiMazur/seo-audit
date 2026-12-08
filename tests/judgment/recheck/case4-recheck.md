# Technical state: ex.test, 2026-12-08

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex.test/sitemap.xml"]} -->

| | |
|---|---|
| Self-tests | failed: crawl.py (their steps are dropped) |
| Re-check of | `out/ex.test/2026-12-01-tech/report.md` |

## 1. Crawl: one row per page, issue candidates

Dropped: crawl.py failed its self-test.

## What changed since 2026-12-01

### 1. Crawl: one row per page, issue candidates

````diff
-pages: 24
-noindex: 3
-  https://ex.test/leistungen/a/
-  https://ex.test/leistungen/b/
-  https://ex.test/leistungen/c/
-missing description: 0
+dropped: crawl.py failed its self-test
````

## Findings

