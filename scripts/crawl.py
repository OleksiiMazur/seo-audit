#!/usr/bin/env python3
"""Polite crawl of a URL list or a sitemap: one row of SEO fields per page, plus a summary of issues.

  crawl.py --sitemap https://example.com/sitemap.xml out.csv [--delay 1.0] [--limit N]
  crawl.py --urls urls.txt out.csv [--delay 1.0]
  crawl.py --selftest

One GET at a time (default 1 s apart; 429 -> wait and retry once). Fields come from page.py.
Dates come from JSON-LD Article/BlogPosting/NewsArticle (datePublished, dateModified).
The summary lists candidates, not verdicts: check each one by opening the page.
"""
import csv
import html as htmllib
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Checks, Fetcher  # noqa: E402
from page import analyse  # noqa: E402

ARTICLE = {"Article", "BlogPosting", "NewsArticle", "TechArticle"}
FIELDS = ["url", "status", "final_url", "canonical", "canonical_elsewhere", "robots", "title", "title_len",
          "desc_len", "h1_count", "h1", "h2_count", "words", "jsonld_types", "jsonld_errors",
          "date_published", "date_modified"]


def locs(xml):
    return [htmllib.unescape(u.strip()) for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml)]


def sitemap_urls(url, fetcher, depth=0, seen=None):
    """Page URLs from a sitemap or sitemap index (nested indexes up to 3 levels).
    seen: optional list that collects (sitemap url, HTTP status) for every sitemap fetched."""
    status, _, xml = fetcher.get(url)
    if seen is not None:
        seen.append((url, status))
    if status != 200:
        print(f"sitemap {url}: HTTP {status}", file=sys.stderr)
        return []
    if "<sitemapindex" in xml and depth < 3:
        return [u for part in locs(xml) for u in sitemap_urls(part, fetcher, depth + 1, seen)]
    return locs(xml)


def no_pages(seen):
    """Why a sitemap gave 0 pages, with the HTTP codes."""
    bad = [f"{u}: HTTP {st}" for u, st in seen if st != 200]
    return "0 pages from the sitemap: " + ("; ".join(bad) if bad else "no <loc> in it")


def article_dates(html):
    pub = mod = ""
    for block in re.findall(r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", html, flags=re.S | re.I):
        try:
            d = json.loads(block)
        except ValueError:
            continue
        stack = [d]
        while stack:
            n = stack.pop()
            if isinstance(n, list):
                stack += n
            elif isinstance(n, dict):
                t = n.get("@type")
                if set([t] if isinstance(t, str) else t or []) & ARTICLE:
                    pub = pub or str(n.get("datePublished", ""))[:10]
                    mod = mod or str(n.get("dateModified", ""))[:10]
                stack += [v for v in n.values() if isinstance(v, (dict, list))]
    return pub, mod


def row(url, status, final, html):
    r = {"url": url, "status": status, "final_url": final if final and final != url else ""}
    if status != 200 or not html:
        return r
    a = analyse(html)
    canon = a["canonical"][0] if a["canonical"] else ""
    h1 = [h[4:] for h in a["headings"] if h.startswith("h1:")]
    pub, mod = article_dates(html)
    r.update({
        "canonical": canon,
        "canonical_elsewhere": bool(canon) and canon.rstrip("/") != (final or url).rstrip("/"),
        "robots": a["meta_robots"] or "",
        "title": a["title"], "title_len": len(a["title"]),
        "desc_len": len(a["meta_description"] or ""),
        "h1_count": a["h1_count"], "h1": h1[0] if h1 else "",
        "h2_count": sum(1 for h in a["headings"] if h.startswith("h2:")),
        "words": a["visible_words"],
        "jsonld_types": "|".join(a["jsonld_types"]), "jsonld_errors": a["jsonld_parse_errors"],
        "date_published": pub, "date_modified": mod,
    })
    return r


def summary(rows, every=False):
    """{issue: [urls]} for the report. Only pages that answered 200 are judged on content.
    every=True keeps the issues with no pages too, so the report always lists the same rows."""
    ok = [r for r in rows if r["status"] == 200]
    titles = Counter(r["title"] for r in ok if r.get("title"))
    issues = {
        "not 200": [f'{r["url"]} ({r["status"]})' for r in rows if r["status"] != 200],
        "redirected": [f'{r["url"]} -> {r["final_url"]}' for r in rows if r.get("final_url")],
        "noindex": [r["url"] for r in ok if "noindex" in r.get("robots", "").lower()],
        "canonical points elsewhere": [f'{r["url"]} -> {r["canonical"]}' for r in ok if r.get("canonical_elsewhere")],
        "no canonical": [r["url"] for r in ok if not r.get("canonical")],
        "duplicate title": [r["url"] for r in ok if titles.get(r.get("title")) and titles[r["title"]] > 1],
        "no meta description": [r["url"] for r in ok if not r.get("desc_len")],
        "h1 count is not 1": [f'{r["url"]} ({r["h1_count"]})' for r in ok if r.get("h1_count") != 1],
        "article without dateModified": [r["url"] for r in ok if r.get("date_published") and not r.get("date_modified")],
        "broken JSON-LD": [r["url"] for r in ok if r.get("jsonld_errors")],
    }
    return issues if every else {k: v for k, v in issues.items() if v}


def crawl(urls, out, fetcher):
    rows = [row(u, *fetcher.get(u)) for u in urls]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)
    return rows


def selftest():
    c = Checks()
    site = {
        "https://e.test/sitemap.xml": "<sitemapindex><sitemap><loc>https://e.test/s1.xml</loc></sitemap></sitemapindex>",
        "https://e.test/s1.xml": "<urlset><url><loc> https://e.test/a/?x=1&amp;y=2 </loc></url>"
                                 "<url><loc>https://e.test/b/</loc></url><url><loc>https://e.test/gone/</loc></url></urlset>",
        "https://e.test/a/?x=1&y=2": '<html><head><title>Same</title><meta name="description" content="Hi">'
                                     '<link rel="canonical" href="https://e.test/a/?x=1&y=2"></head>'
                                     '<script type="application/ld+json">{"@graph":[{"@type":["BlogPosting"],'
                                     '"datePublished":"2024-01-02T10:00:00Z"}]}</script><body><h1>A</h1><h2>x</h2></body></html>',
        "https://e.test/b/": '<html><head><title>Same</title><meta name="robots" content="noindex">'
                             '<link rel="canonical" href="https://e.test/a/"></head><body><h1>B</h1><h1>B2</h1>'
                             '<script type="application/ld+json">{"@type":"Article","datePublished":"2023-05-05",'
                             '"dateModified":"2025-06-01"}</script></body></html>',
    }

    class FakeFetcher:
        def get(self, url):
            return (200, url, site[url]) if url in site else (404, url, "")

    f = FakeFetcher()
    urls = sitemap_urls("https://e.test/sitemap.xml", f)
    c.eq("sitemap index -> urls, &amp; unescaped, trimmed", urls, ["https://e.test/a/?x=1&y=2", "https://e.test/b/", "https://e.test/gone/"])
    rows = [row(u, *f.get(u)) for u in urls]
    c.eq("dates from @graph with list @type", (rows[0]["date_published"], rows[0]["date_modified"]), ("2024-01-02", ""))
    c.eq("dates from plain Article", (rows[1]["date_published"], rows[1]["date_modified"]), ("2023-05-05", "2025-06-01"))
    c.eq("self canonical is not 'elsewhere'", rows[0]["canonical_elsewhere"], False)
    s = summary(rows)
    c.eq("issues found", sorted(s), sorted(["not 200", "noindex", "canonical points elsewhere", "duplicate title",
                                           "no meta description", "h1 count is not 1", "article without dateModified"]))
    c.eq("not 200 has status", s["not 200"], ["https://e.test/gone/ (404)"])
    c.eq("h1 count shown", s["h1 count is not 1"], ["https://e.test/b/ (2)"])
    c.eq("article without dateModified", s["article without dateModified"], ["https://e.test/a/?x=1&y=2"])
    every = summary(rows, every=True)
    c.eq("every=True: all 10 issue types, the empty ones as []",
         (len(every), {k: v for k, v in every.items() if v} == s, every["broken JSON-LD"]), (10, True, []))
    import contextlib
    import io
    site["https://e.test/empty.xml"] = "<urlset></urlset>"
    with contextlib.redirect_stdout(io.StringIO()) as buf, contextlib.redirect_stderr(io.StringIO()):
        codes = [main(["--sitemap", u, "/nonexistent/x.csv"], f)
                 for u in ("https://e.test/missing.xml", "https://e.test/empty.xml")]
    c.eq("0 pages from the sitemap -> exit 1 with the reason (HTTP code or no <loc>)",
         (codes, "0 pages from the sitemap: https://e.test/missing.xml: HTTP 404" in buf.getvalue(),
          "0 pages from the sitemap: no <loc> in it" in buf.getvalue()), ([1, 1], True, True))
    return c.done()


def main(a, fetcher=None):
    """Exit code 1 when there are no pages to crawl (a sitemap that gave nothing is not a healthy site)."""
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d  # noqa: E731
    fetcher = fetcher or Fetcher(delay=float(opt("--delay", "1.0")))
    seen = []
    if "--sitemap" in a:
        urls, out = sitemap_urls(opt("--sitemap", ""), fetcher, seen=seen), a[a.index("--sitemap") + 2]
    else:
        urls = [u.strip() for u in open(opt("--urls", "")) if u.strip() and not u.startswith("#")]
        out = a[a.index("--urls") + 2]
    urls = list(dict.fromkeys(urls))[: int(opt("--limit", "100000"))]
    if not urls:
        print(no_pages(seen) if seen else "0 pages: the URL list is empty")
        return 1
    rows = crawl(urls, out, fetcher)
    print(f"{len(rows)} pages -> {out}\n\nissue candidates (pages):")
    issues = summary(rows, every=True)
    for issue, items in issues.items():
        print(f"  {issue:<30} {len(items)}")
    for issue, items in ((k, v) for k, v in issues.items() if v):
        print(f"\n{issue}: {len(items)}")
        for x in items[:10]:
            print(f"  {x}")
        if len(items) > 10:
            print(f"  ... {len(items) - 10} more in {out}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(a))
