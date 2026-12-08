# Technical state: ex.test, 2026-12-01

<!-- run.py {"argv": ["tech", "--sitemap", "https://ex.test/sitemap.xml"]} -->

## 1. Crawl: one row per page, issue candidates

````text
pages: 24
noindex: 3
  https://ex.test/leistungen/a/
  https://ex.test/leistungen/b/
  https://ex.test/leistungen/c/
missing description: 0
````

## Findings

### Three service pages are hidden from Google
Seen: noindex on 3 service pages (crawl.py, 2026-12-01)
Done when: crawl.py - noindex 0
Why it matters: these pages cannot appear in search, so nobody finds the services through Google.
Reproduce: python3 -I scripts/run.py tech --sitemap https://ex.test/sitemap.xml
Owner to confirm: whether the pages were meant to be hidden.
