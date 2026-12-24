#!/usr/bin/env python3
"""Polite crawl of a site, a sitemap or a URL list: one row of SEO fields per page, plus a summary of issues.

  crawl.py --site https://example.com/ out.csv [--delay 1.0] [--limit N] [--owner-permission]
  crawl.py --sitemap https://example.com/sitemap.xml out.csv [--delay 1.0] [--limit N] [--owner-permission]
  crawl.py --urls urls.txt out.csv [--delay 1.0] [--owner-permission]
  crawl.py --selftest

One GET at a time (default 1 s apart; 429 -> wait and retry once). Fields come from page.py.
Dates come from JSON-LD Article/BlogPosting/NewsArticle (datePublished, dateModified).
Besides the pages, two requests per site: robots.txt before the pages, and one made-up address after
them (does the site answer 200 for a page that does not exist?).
robots.txt is read twice from the one answer: as Googlebot (the robots_txt column, "blocked by robots.txt")
and for our own User-Agent (`seo-audit`, else `*`). An address our group disallows is not fetched: its row
says `not fetched` and it is left out of every check. --owner-permission: an audit the owner asked for.
--site: only the address is known. The page list comes from the sitemaps robots.txt names, else from
/sitemap.xml, /sitemap_index.xml or /wp-sitemap.xml, else from the links on the home page (one level deep, at
most 50 pages, no nofollow links). The output says which. 2-6 requests more than with --sitemap.
A sitemap may be gzipped (.xml.gz). noindex counts from meta robots, meta googlebot and X-Robots-Tag.
Words are `n/a` for text written mostly without spaces (Chinese, Japanese, Thai): a count would be wrong.
hreflang is read from the HTML only (not from HTTP headers or the sitemap) and checked between the crawled
pages, with no extra request: the pages must link back, name themselves, and point to a 200 page that may be
indexed. A target outside the list is named as not checked.
Links between the crawled pages are counted the same way: a page that no other listed page links to is named,
with the number of linked addresses outside the list, whose own links are not seen. Only <a href> in the HTML.
The summary lists candidates, not verdicts: check each one by opening the page.
"""
import contextlib
import gzip
import csv
import html as htmllib
import io
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ai_access import allowed, group_for, own_access, parse_robots, path_of, status_policy  # noqa: E402
from common import Checks, Fetcher, address, canonical_elsewhere  # noqa: E402
from page import analyse  # noqa: E402

NOT_FETCHED = "not fetched (robots.txt disallows seo-audit)"
NO_LINK = "no link from another listed page"
PROBE = "/seo-audit-no-such-page-404/"  # fixed, so a recheck asks for the same address
SOFT404 = re.compile(r"\b404\b|not found|nicht gefunden|не знайдено", re.I)
# X-Robots-Tag directives that carry a value after a colon (not a bot name)
VALUE_DIRECTIVES = {"max-snippet", "max-image-preview", "max-video-preview", "unavailable_after"}

SITEMAP_LINE = re.compile(r"^\s*sitemap\s*:\s*(\S+)", re.I | re.M)  # in robots.txt
USUAL_SITEMAPS = ("/sitemap.xml", "/sitemap_index.xml", "/wp-sitemap.xml")
LINKED_MAX = 50  # pages taken from the home page's links when a site has no sitemap
BASE = re.compile(r"""<base\s[^>]*?href\s*=\s*["']?([^"'\s>]+)""", re.I)
PAGE_FILES = {"html", "htm", "shtml", "xhtml", "php", "asp", "aspx", "jsp", "cfm"}  # any other ending is a file

ARTICLE = {"Article", "BlogPosting", "NewsArticle", "TechArticle"}
FIELDS = ["url", "status", "final_url", "canonical", "canonical_elsewhere", "robots", "title", "title_len",
          "desc_len", "h1_count", "h1", "h2_count", "words", "jsonld_types", "jsonld_errors",
          "date_published", "date_modified", "x_robots", "redirect_steps", "redirect_codes", "robots_txt", "hreflang"]


def locs(xml):
    return [htmllib.unescape(u.strip()) for u in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml)]


def sitemap_urls(url, fetcher, depth=0, seen=None):
    """Page URLs from a sitemap or sitemap index (nested indexes up to 3 levels).
    seen: optional list that collects (sitemap url, HTTP status) for every sitemap fetched."""
    status, _, body = fetcher.get_bytes(url)
    if seen is not None:
        seen.append((url, status))
    if status != 200:
        print(f"sitemap {url}: HTTP {status}", file=sys.stderr)
        return []
    if body[:2] == b"\x1f\x8b":  # gzip, whatever the file name says
        try:
            body = gzip.decompress(body)
        except (OSError, EOFError) as e:
            print(f"sitemap {url}: gzip that does not unpack ({e})", file=sys.stderr)
            return []
    xml = body.decode("utf-8", "replace")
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


def noindex_for_google(value, header=False):
    """Does a robots value keep the page out of Google? `none` = noindex, nofollow.
    In a header, `otherbot: noindex` is for that bot only; `googlebot: noindex` and a bare `noindex` count."""
    scope = None
    for tok in (value or "").lower().split(","):
        tok = tok.strip()
        m = re.match(r"([\w-]+)\s*:\s*(.*)", tok)
        if header and m and m[1] not in VALUE_DIRECTIVES:
            scope, tok = m[1], m[2].strip()
        if tok in ("noindex", "none") and scope in (None, "googlebot"):
            return True
    return False


def page_links(at, html, links):
    """The absolute http(s) addresses a page links to, without #fragments. <base href> is obeyed; a broken
    address is skipped."""
    base = BASE.search(html)
    at = urljoin(at, htmllib.unescape(base[1])) if base else at
    out = []
    for href in (x["href"].strip() for x in links):
        try:
            u = urldefrag(urljoin(at, href))[0]
            if href and href[0] != "#" and urlsplit(u).scheme in ("http", "https"):
                address(u)  # raises on an address that cannot be read
                out.append(u)
        except ValueError:
            continue
    return out


def is_page(url):
    """A web page by its ending, not a file such as .pdf or .jpg."""
    ending = re.search(r"\.(\w{1,5})$", urlsplit(url).path)
    return not ending or ending[1].lower() in PAGE_FILES


def row(url, status, final, html, headers=None, hops=None):
    hops = hops or []
    xr = (headers or {}).get("x-robots-tag", [])
    r = {"url": url, "status": status, "final_url": final if final and final != url else "",
         "x_robots": " | ".join(xr), "redirect_steps": len(hops), "redirect_codes": ",".join(map(str, hops))}
    if status != 200 or not html:
        return r
    a = analyse(html)
    canon = a["canonical"][0] if a["canonical"] else ""
    h1 = [h[4:] for h in a["headings"] if h.startswith("h1:")]
    pub, mod = article_dates(html)
    meta, gb = a["meta_robots"] or "", a["meta_googlebot"] or ""
    noindex = [src for src, hit in (("meta robots", noindex_for_google(meta)), ("googlebot meta", noindex_for_google(gb)),
                                    ("X-Robots-Tag", any(noindex_for_google(x, header=True) for x in xr))) if hit]
    r.update({
        "canonical": canon,
        "canonical_elsewhere": canonical_elsewhere(final or url, canon),
        "robots": "; ".join(x for x in (meta, gb and f"googlebot: {gb}") if x),
        "_noindex": noindex,
        "_soft404": bool(SOFT404.search(f'{a["title"]} {" ".join(h1)}')),
        "title": a["title"], "title_len": len(a["title"]),
        "desc_len": len(a["meta_description"] or ""),
        "h1_count": a["h1_count"], "h1": h1[0] if h1 else "",
        "h2_count": sum(1 for h in a["headings"] if h.startswith("h2:")),
        "words": "n/a" if a["_nospace_share"] > 0.5 else a["visible_words"],
        "jsonld_types": "|".join(a["jsonld_types"]), "jsonld_errors": a["jsonld_parse_errors"],
        "date_published": pub, "date_modified": mod,
        "hreflang": "|".join(code for code, _ in a["_hreflang"]),
        "_hreflang": [(code, urljoin(final or url, to)) for code, to in a["_hreflang"]],
        "_links": page_links(final or url, html, a["_links"]),
    })
    return r


def hreflang_issues(rows):
    """{type: [lines]} for the language versions, from the rows alone. One line per page and target:
    `page -> target (codes)`. A target that cannot be used is not also reported as not linking back."""
    at = lambda r: r.get("final_url") or r["url"]  # noqa: E731
    listed = {address(r["url"]): r for r in rows}
    answered = {address(at(r)): r for r in reversed(rows)}
    no_return, no_self, bad, unknown = [], [], [], []
    for r in rows:
        if r["status"] != 200 or not r.get("_hreflang"):
            continue
        me, targets = address(at(r)), {}
        for code, to in r["_hreflang"]:
            targets.setdefault(address(to), (to, []))[1].append(code)
        if me not in targets:
            no_self.append(at(r))
        for key, (to, codes) in targets.items():
            if key == me:
                continue
            line, t = f"{at(r)} -> {to} ({', '.join(codes)})", answered.get(key) or listed.get(key)
            if t is None:
                unknown.append(f"{line}: not in the list")
            elif t.get("_not_fetched"):
                unknown.append(f"{line}: not fetched")
            elif t["status"] != 200:
                bad.append(f"{line}: {t['status']}")
            elif address(at(t)) != key:
                bad.append(f"{line}: redirected ({t.get('redirect_codes') or '?'})")
            elif t.get("_noindex"):
                bad.append(f"{line}: noindex")
            elif me not in {address(x) for _, x in t.get("_hreflang", [])}:
                no_return.append(line)
    # two listed addresses that end at one page give the same lines: keep one
    return {k: list(dict.fromkeys(v)) for k, v in (
        ("hreflang: no return link", no_return), ("hreflang: page not in its own set", no_self),
        ("hreflang: target not 200 or noindex", bad), ("hreflang: target not checked", unknown))}


def place(url):
    """An address for the link check: a link to http instead of https, or to www, still leads to the page."""
    _, host, path, query = address(url)
    return host.removeprefix("www."), path, query


def unlinked(rows):
    """(pages that no other listed page links to, linked page addresses of the site outside the list), from the
    rows alone. Not asked for a link: the home page, files such as .kml, and pages that Google is not meant to list anyway (noindex,
    redirected, canonical elsewhere, not 200)."""
    ok = [r for r in rows if r["status"] == 200]
    leads = {place(r["url"]): place(r.get("final_url") or r["url"]) for r in rows}
    listed, linked, outside = set(leads) | set(leads.values()), set(), {}
    for r in ok:
        me = place(r.get("final_url") or r["url"])
        for u in r.get("_links", []):
            to = place(u)
            plain = (*to[:2], "")  # a link with a ?query added counts for the page without it too
            linked |= {x for x in (leads.get(to, to), leads.get(plain, plain)) if x != me}
            if to[0] == me[0] and is_page(u) and not {to, plain} & listed:
                outside.setdefault(to, u)
    home = lambda p: not p[2] and re.fullmatch(r"(/index\.\w+)?", p[1])  # noqa: E731
    pages = [r["url"] for r in ok if not (r.get("final_url") or r.get("_noindex") or r.get("canonical_elsewhere"))
             and is_page(r["url"]) and not home(place(r["url"])) and place(r["url"]) not in linked]
    return (pages if len(ok) > 1 else []), list(outside.values())


def find_pages(start, fetcher, owner=False):
    """(page addresses, where they come from) for a site known only by its address; ([], why) when it has none.
    robots.txt for seo-audit is obeyed for the home page and for the sitemaps (owner=True: not applied)."""
    def robots(o):
        st, _, text = fetcher.get(o + "/robots.txt")
        return (lambda path: True) if owner else own_access(st, text), SITEMAP_LINE.findall(text) if st == 200 else []
    site = origin(start)
    may, named = robots(site)
    if not may("/"):
        return [], f"robots.txt disallows seo-audit on {site}/"
    st, home, html = fetcher.get(site + "/")
    if st != 200:
        return [], f"{site}/: HTTP {st}"
    if origin(home) != site:  # http -> https, or to www
        site = origin(home)
        may, named = robots(site)
    named = list(dict.fromkeys(urljoin(site + "/", x) for x in named))
    for how, maps in [("named in robots.txt", named)] + [("a usual address", [site + x]) for x in USUAL_SITEMAPS]:
        found = {}
        # a usual address that is not there is no news; a sitemap that robots.txt names and that is gone is
        with contextlib.nullcontext() if maps is named else contextlib.redirect_stderr(io.StringIO()):
            for m in maps:
                if (maps is named or m not in named) and (origin(m) != site or may(path_of(m))):
                    found[m] = sitemap_urls(m, fetcher)
        urls = list(dict.fromkeys(u for us in found.values() for u in us))
        if urls:
            return urls, f"sitemap {' + '.join(m for m, us in found.items() if us)} ({how})"
    pages = {place(home): home}
    follow = [x for x in analyse(html)["_links"] if "nofollow" not in x["rel"].lower().split()]
    for u in page_links(home, html, follow):
        if place(u)[0] == place(home)[0] and is_page(u):
            pages.setdefault(place(u), u)
    urls = list(pages.values())
    notes = [f"; the first {LINKED_MAX} of {len(urls)}"] if len(urls) > LINKED_MAX else []
    notes += ["; the home page is a <frameset>, its frames are not followed"] if re.search(r"<frameset\b", html, re.I) else []
    return urls[:LINKED_MAX], f"links on {home}, one level deep (no sitemap in robots.txt or at " \
        f"{', '.join(USUAL_SITEMAPS)})" + "".join(notes)


def summary(rows, every=False, site=None):
    """{issue: [urls]} for the report. Only pages that answered 200 are judged on content.
    site: what crawl() learned about the site as a whole (the made-up address).
    every=True keeps the issues with no pages too, so the report always lists the same rows.
    New types go last, so the order of the older ones never changes."""
    ok = [r for r in rows if r["status"] == 200]
    titles = Counter(r["title"] for r in ok if r.get("title"))
    codes = lambda r: f' ({r["redirect_codes"]})' if r.get("redirect_codes") else ""  # noqa: E731
    src = lambda r: "" if r["_noindex"] == ["meta robots"] else f' ({", ".join(r["_noindex"])})'  # noqa: E731
    probes = [f"{u} (a made-up address answered 200" + (f", after {c} to {fin})" if c else ")")
              for u, st, fin, c in (site or {}).get("probes", []) if st == 200]
    issues = {
        "not 200": [f'{r["url"]} ({r["status"]})' for r in rows if r["status"] != 200 and not r.get("_not_fetched")],
        "redirected": [f'{r["url"]} -> {r["final_url"]}{codes(r)}' for r in rows if r.get("final_url")],
        "noindex": [r["url"] + src(r) for r in ok if r.get("_noindex")],
        "canonical points elsewhere": [f'{r["url"]} -> {r["canonical"]}' for r in ok if r.get("canonical_elsewhere")],
        "no canonical": [r["url"] for r in ok if not r.get("canonical")],
        "duplicate title": [r["url"] for r in ok if titles.get(r.get("title")) and titles[r["title"]] > 1],
        "no meta description": [r["url"] for r in ok if not r.get("desc_len")],
        "h1 count is not 1": [f'{r["url"]} ({r["h1_count"]})' for r in ok if r.get("h1_count") != 1],
        "article without dateModified": [r["url"] for r in ok if r.get("date_published") and not r.get("date_modified")],
        "broken JSON-LD": [r["url"] for r in ok if r.get("jsonld_errors")],
        "soft 404": [r["url"] for r in ok if r.get("_soft404")] + probes,
        "blocked by robots.txt": [r["url"] + ("" if r["robots_txt"] == "blocked" else r["robots_txt"][7:])
                                  for r in rows if r.get("robots_txt", "").startswith("blocked")],
        NOT_FETCHED: [r["url"] for r in rows if r.get("_not_fetched")],
        **hreflang_issues(rows),
        NO_LINK: unlinked(rows)[0],
    }
    return issues if every else {k: v for k, v in issues.items() if v}


def origin(url):
    u = urlsplit(url)
    return f"{u.scheme}://{u.netloc}"


def googlebot_access(status, text):
    """path -> 'allowed' | 'blocked' | 'blocked (robots.txt HTTP 503)', the way Googlebot reads robots.txt
    (RFC 9309 in ai_access.py: its own group replaces `*`; 4xx = no rules; 5xx or no answer = all blocked)."""
    policy = status_policy(status)
    if policy == "allow all":
        return lambda path: "allowed"
    if policy == "block all":
        why = f"blocked (robots.txt {'HTTP ' if isinstance(status, int) else ''}{status})"
        return lambda path: why
    rules = group_for(parse_robots(text)[0], "googlebot")[1]
    return lambda path: "allowed" if allowed(rules, path) else "blocked"


def crawl(urls, out, fetcher, owner=False):
    """(rows, site). Per site: robots.txt before the pages, one made-up address after them.
    An address robots.txt disallows for seo-audit is not requested (owner=True: requested anyway)."""
    sites = list(dict.fromkeys(origin(u) for u in urls))
    access, own = {}, {}
    for o in sites:
        st, _, text = fetcher.get(o + "/robots.txt")
        access[o] = googlebot_access(st, text)
        own[o] = (lambda path: True) if owner else own_access(st, text)
    rows = []
    for u in urls:
        if own[origin(u)](path_of(u)):
            st, final, html = fetcher.get(u)
            r = row(u, st, final, html, getattr(fetcher, "last_headers", {}), getattr(fetcher, "last_hops", []))
        else:
            r = {"url": u, "status": "not fetched", "_not_fetched": True}  # the other columns stay empty
        r["robots_txt"] = access[origin(u)](path_of(u))
        rows.append(r)
    probes = []
    for o in sites:
        if not own[o](PROBE):
            probes.append((o + PROBE, "not fetched", "", ""))
            continue
        st, final, _ = fetcher.get(o + PROBE)
        hops = ",".join(map(str, getattr(fetcher, "last_hops", [])))
        probes.append((o + PROBE, st, final, hops))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in FIELDS} for r in rows)
    return rows, {"probes": probes}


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

        def get_bytes(self, url):
            st, u, text = self.get(url)
            return st, u, text.encode()

    f = FakeFetcher()
    urls = sitemap_urls("https://e.test/sitemap.xml", f)
    c.eq("sitemap index -> urls, &amp; unescaped, trimmed", urls, ["https://e.test/a/?x=1&y=2", "https://e.test/b/", "https://e.test/gone/"])
    rows = [row(u, *f.get(u)) for u in urls]
    c.eq("dates from @graph with list @type", (rows[0]["date_published"], rows[0]["date_modified"]), ("2024-01-02", ""))
    c.eq("dates from plain Article", (rows[1]["date_published"], rows[1]["date_modified"]), ("2023-05-05", "2025-06-01"))
    c.eq("self canonical is not 'elsewhere'", rows[0]["canonical_elsewhere"], False)
    s = summary(rows)
    c.eq("issues found", sorted(s), sorted(["not 200", "noindex", "canonical points elsewhere", "duplicate title",
                                           "no meta description", "h1 count is not 1", "article without dateModified",
                                           "no link from another listed page"]))
    c.eq("not 200 has status", s["not 200"], ["https://e.test/gone/ (404)"])
    c.eq("h1 count shown", s["h1 count is not 1"], ["https://e.test/b/ (2)"])
    c.eq("article without dateModified", s["article without dateModified"], ["https://e.test/a/?x=1&y=2"])
    every = summary(rows, every=True)
    c.eq("every=True: all 18 issue types, the empty ones as []",
         (len(every), {k: v for k, v in every.items() if v} == s, every["broken JSON-LD"]), (18, True, []))
    import contextlib
    import io
    site["https://e.test/empty.xml"] = "<urlset></urlset>"
    with contextlib.redirect_stdout(io.StringIO()) as buf, contextlib.redirect_stderr(io.StringIO()):
        codes = [main(["--sitemap", u, "/nonexistent/x.csv"], f)
                 for u in ("https://e.test/missing.xml", "https://e.test/empty.xml")]
    c.eq("0 pages from the sitemap -> exit 1 with the reason (HTTP code or no <loc>)",
         (codes, "0 pages from the sitemap: https://e.test/missing.xml: HTTP 404" in buf.getvalue(),
          "0 pages from the sitemap: no <loc> in it" in buf.getvalue()), ([1, 1], True, True))
    blind_spots(c)
    language_versions(c)
    links_between(c)
    only_the_address(c)
    return c.done()


def blind_spots(c):
    """The eight blind spots of 07.12, each with an answer worked out by hand."""
    import gzip
    n = "https://n.test"
    page = lambda head="", body="<h1>x</h1>": f"<html><head><title>T</title>{head}</head><body>{body}</body></html>"  # noqa: E731
    urls = ["/rel-self/", "/rel-other/", "/gb/", "/xr/", "/xr-other/", "/zh/", "/uk/", "/old/", "/gone-soft/",
            "/nogoogle/x/", "/private/"]
    sm = "<urlset>" + "".join(f"<url><loc>{n}{u}</loc></url>" for u in urls) + "</urlset>"
    # url -> (status, body, headers, hops, final)
    site = {
        "/sitemap.xml.gz": (200, gzip.compress(sm.encode()), {}, [], None),
        "/robots.txt": (200, "User-agent: *\nDisallow: /private/\n\nUser-agent: Googlebot\nDisallow: /nogoogle/\n", {}, [], None),
        "/rel-self/": (200, page('<link rel="canonical" href="/rel-self/">'), {}, [], None),
        "/rel-other/": (200, page('<link rel="canonical" href="/rel-self/">'), {}, [], None),
        "/gb/": (200, page('<meta name="googlebot" content="noindex">'), {}, [], None),
        "/xr/": (200, page(), {"x-robots-tag": ["noindex"]}, [], None),
        "/xr-other/": (200, page(), {"x-robots-tag": ["otherbot: noindex", "nofollow"]}, [], None),
        "/zh/": (200, page(body="<h1>标题</h1><p>我们的网站很快，欢迎访问。</p>"), {}, [], None),
        "/uk/": (200, page(body="<h1>Заголовок</h1><p>Привіт світ, як справи</p>"), {}, [], None),
        "/old/": (200, page(), {}, [301, 302], "/new/"),
        "/gone-soft/": (200, page(head="", body="<h1>Seite nicht gefunden</h1>"), {}, [], None),
        "/nogoogle/x/": (200, page(), {}, [], None),
        "/private/": (200, page(), {}, [], None),
        PROBE: (200, page(), {}, [], None),
    }
    log = []

    class Fake:
        last_headers, last_hops = {}, []

        def get_bytes(self, url):
            log.append(url[len(n):])
            st, body, h, hops, final = site.get(url[len(n):], (404, "", {}, [], None))
            self.last_headers, self.last_hops = h, hops
            return st, n + final if final else url, body if isinstance(body, bytes) else body.encode()

        def get(self, url):
            st, u, b = self.get_bytes(url)
            return st, u, b.decode()

    f = Fake()
    got = sitemap_urls(n + "/sitemap.xml.gz", f)
    c.eq("2. gzip sitemap -> its pages (was 0)", len(got), 11)
    import contextlib
    import io
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "c.csv"
        log.clear()
        rows, site_info = crawl(got, out, f)
        with open(out, encoding="utf-8") as fh:
            csv_rows = {r["url"][len(n):]: r for r in csv.DictReader(fh)}
    c.eq("polite: robots.txt first, the pages, one made-up address last; each once; /private/ (disallowed "
         "for * and so for seo-audit) never requested: 12 requests, not 13",
         (log[0], log[-1], len(log), "/private/" in log), ("/robots.txt", PROBE, 12, False))
    issues = summary(rows, site=site_info, every=True)
    c.eq("not fetched: listed under the new type, status 'not fetched' in the csv, out of 'not 200' and of "
         "every content check",
         (issues[NOT_FETCHED], csv_rows["/private/"]["status"], csv_rows["/private/"]["title"],
          [k for k, v in issues.items() if any("/private/" in x for x in v)]),
         ([f"{n}/private/"], "not fetched", "", [NOT_FETCHED]))
    c.eq("1. relative canonical: to itself not elsewhere, to another page elsewhere",
         issues["canonical points elsewhere"], [f"{n}/rel-other/ -> /rel-self/"])
    c.eq("3-4. noindex from meta googlebot and from X-Robots-Tag; another bot's header is not Google's",
         issues["noindex"], [f"{n}/gb/ (googlebot meta)", f"{n}/xr/ (X-Robots-Tag)"])
    c.eq("3-4. columns robots and x_robots show where it came from",
         (csv_rows["/gb/"]["robots"], csv_rows["/xr/"]["x_robots"], csv_rows["/xr-other/"]["x_robots"]),
         ("googlebot: noindex", "noindex", "otherbot: noindex | nofollow"))
    c.eq("5. words: Chinese n/a, Ukrainian counted as before (Заголовок 1 + 4)",
         (csv_rows["/zh/"]["words"], csv_rows["/uk/"]["words"]), ("n/a", "5"))
    c.eq("6. redirect chain: steps and codes in the csv and in the issue line",
         (csv_rows["/old/"]["redirect_steps"], csv_rows["/old/"]["redirect_codes"], issues["redirected"]),
         ("2", "301,302", [f"{n}/old/ -> {n}/new/ (301,302)"]))
    c.eq("7. soft 404: a 200 page titled 'not found', and the made-up address answering 200",
         issues["soft 404"], [f"{n}/gone-soft/", f"{n}{PROBE} (a made-up address answered 200)"])
    c.eq("8. robots.txt: Googlebot's own group replaces *, so /private/ is open to Google (column unchanged, "
         "although seo-audit did not fetch it) and /nogoogle/ is not",
         (issues["blocked by robots.txt"], csv_rows["/private/"]["robots_txt"]),
         ([f"{n}/nogoogle/x/"], "allowed"))
    with tempfile.TemporaryDirectory() as tmp:
        log.clear()
        crawl(got, Path(tmp) / "c.csv", f, owner=True)
    c.eq("--owner-permission: /private/ is fetched again, 13 requests", ("/private/" in log, len(log)), (True, 13))
    robots = site["/robots.txt"]
    site["/robots.txt"] = (503, "", {}, [], None)
    site[PROBE] = (404, "", {}, [], None)
    with tempfile.TemporaryDirectory() as tmp:
        log.clear()
        rows, site_info = crawl([n + "/uk/"], Path(tmp) / "c.csv", f)
    issues = summary(rows, site=site_info, every=True)
    c.eq("8. robots.txt 503: Google treats every page as blocked; seo-audit fetches nothing, not even the "
         "made-up address",
         (issues["blocked by robots.txt"], issues[NOT_FETCHED], issues["soft 404"], log),
         ([f"{n}/uk/ (robots.txt HTTP 503)"], [f"{n}/uk/"], [], ["/robots.txt"]))
    with contextlib.redirect_stdout(io.StringIO()) as buf, tempfile.TemporaryDirectory() as tmp:
        main(["--urls", str(write_list(Path(tmp), [n + "/uk/"])), str(Path(tmp) / "c.csv")], f)
    c.eq("a made-up address not requested is said so in the output",
         f"made-up address not requested (robots.txt disallows seo-audit): {n}{PROBE}" in buf.getvalue(), True)
    site["/robots.txt"] = robots
    with contextlib.redirect_stdout(io.StringIO()) as buf, tempfile.TemporaryDirectory() as tmp:
        main(["--sitemap", n + "/sitemap.xml.gz", str(Path(tmp) / "c.csv")], f)
    table = [m[1] for m in (re.match(r"  (\S.*?)\s+\d+$", x) for x in buf.getvalue().splitlines()) if m][:18]
    c.eq("the count table lists all 18 types, old ones first in the old order, new ones last",
         table[-9:], ["broken JSON-LD", "soft 404", "blocked by robots.txt", NOT_FETCHED,
                      "hreflang: no return link", "hreflang: page not in its own set",
                      "hreflang: target not 200 or noindex", "hreflang: target not checked",
                      "no link from another listed page"])


def language_versions(c):
    """hreflang between crawled pages; every line below worked out by hand from the tags."""
    h = "https://h.test"
    tags = lambda **t: "".join(f'<link rel="alternate" hreflang="{k.replace("_", "-")}" href="{v}">' for k, v in t.items())  # noqa: E731
    page = lambda head: f"<html><head><title>T</title>{head}</head><body><h1>x</h1></body></html>"  # noqa: E731
    de = page(tags(de=h + "/de/", en="https://H.test/en", uk=h + "/uk/", x_default=h + "/de/"))
    # path -> (status, body, hops, final path)
    site = {
        "/robots.txt": (200, "User-agent: *\nDisallow: /closed/\n", [], None),
        "/de/": (200, de, [], None),
        "/en/": (200, page(tags(de=h + "/de/", en=h + "/en/")), [], None),  # forgets /uk/
        "/uk/": (200, page(tags(de=h + "/de/", en=h + "/en/", uk="/uk/")), [], None),  # its own link is relative
        "/a/": (200, page(tags(en=h + "/b/")), [], None),  # does not name itself
        "/b/": (200, page(tags(de=h + "/a/", en=h + "/b/")), [], None),
        "/c/": (200, page(tags(de=h + "/c/", en=h + "/gone/", fr=h + "/hidden/", it=h + "/moved/",
                               es="https://other.test/es/", pl=h + "/closed/", nl=h + "/plain/", nl_BE=h + "/plain/")), [], None),
        "/hidden/": (200, page('<meta name="robots" content="noindex">'), [], None),
        "/moved/": (200, de, [301], "/de/"),
        "/plain/": (200, page(""), [], None),  # no hreflang at all
        "/closed/": (200, page(""), [], None),
    }
    log = []

    class Fake:
        last_headers, last_hops = {}, []

        def get(self, url):
            log.append(url[len(h):])
            st, body, self.last_hops, final = site.get(url[len(h):], (404, "", [], None))
            return st, h + final if final else url, body

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "c.csv"
        urls = [h + p for p in ("/de/", "/en/", "/uk/", "/a/", "/b/", "/c/", "/gone/", "/hidden/", "/moved/", "/plain/", "/closed/")]
        rows, info = crawl(urls, out, Fake())
        with open(out, encoding="utf-8") as fh:
            cells = {r["url"][len(h):]: r["hreflang"] for r in csv.DictReader(fh)}
    got = summary(rows, every=True, site=info)
    c.eq("hreflang: no return link; two codes for one target are one line; case, trailing slash and a relative "
         "address do not count; a page without hreflang links back to nobody",
         got["hreflang: no return link"], [f"{h}/uk/ -> {h}/en/ (en)", f"{h}/c/ -> {h}/plain/ (nl, nl-BE)"])
    c.eq("hreflang: a page that names others but not itself", got["hreflang: page not in its own set"], [f"{h}/a/"])
    c.eq("hreflang: target answers 404, is noindex, or redirects",
         got["hreflang: target not 200 or noindex"],
         [f"{h}/c/ -> {h}/gone/ (en): 404", f"{h}/c/ -> {h}/hidden/ (fr): noindex", f"{h}/c/ -> {h}/moved/ (it): redirected (301)"])
    c.eq("hreflang: a target outside the list or closed for seo-audit is 'not checked', not a problem",
         got["hreflang: target not checked"],
         [f"{h}/c/ -> https://other.test/es/ (es): not in the list", f"{h}/c/ -> {h}/closed/ (pl): not fetched"])
    c.eq("hreflang: codes in the csv, empty when the HTML has none",
         (cells["/de/"], cells["/plain/"]), ("de|en|uk|x-default", ""))
    c.eq("hreflang: no extra request (robots.txt, 10 pages, the made-up address)", len(log), 12)


def links_between(c):
    """Pages that no other listed page links to; every link below is counted by hand."""
    h = "https://l.test"
    a = lambda *to: "".join(f'<a href="{x}">x</a>' for x in to)  # noqa: E731
    page = lambda body, head="": f"<html><head><title>T</title>{head}</head><body><h1>x</h1>{body}</body></html>"  # noqa: E731
    # path -> (status, body, hops, final path)
    site = {
        "/robots.txt": (404, "", [], None),
        "/": (200, page(a("/a/", "b", "http://www.l.test/c/", "/ads/?utm_source=nav", "/moved/", "#top", "mailto:x@l.test",
                          "http://[bad", "/blog/page/2/", "/price.pdf", "https://other.test/")), [], None),
        "/a/": (200, page(a("/", "/a/")), [], None),
        "/b": (200, page(a("d/"), '<base href="https://l.test/deep/">'), [], None),  # d/ is /deep/d/, not /d/
        "/c/": (200, page(a("/%C3%BCber/", "/blog/page/2/")), [], None),
        "/ads/": (200, page(""), [], None),
        "/deep/d/": (200, page(""), [], None),
        "/moved/": (200, page(""), [301], "/new/"),
        "/new/": (200, page(""), [], None),  # linked only through /moved/, which redirects to it
        "/über/": (200, page(""), [], None),
        "/alone/": (200, page(a("/alone/", "#x", "/a/")), [], None),  # only its own link
        "/hidden/": (200, page("", '<meta name="robots" content="noindex">'), [], None),
        "/copy/": (200, page("", '<link rel="canonical" href="/a/">'), [], None),
        "/gone/": (404, "", [], None),
        "/map.kml": (200, "<kml/>", [], None),  # a file in the sitemap, not a page
    }

    class Fake:
        last_headers, last_hops = {}, []

        def get(self, url):
            st, body, self.last_hops, final = site.get(url[len(h):], (404, "", [], None))
            return st, h + final if final else url, body

    def run(paths):
        with contextlib.redirect_stdout(io.StringIO()) as buf, tempfile.TemporaryDirectory() as tmp:
            main(["--urls", str(write_list(Path(tmp), [h + x for x in paths])), str(Path(tmp) / "c.csv")], Fake())
        return buf.getvalue()
    block = lambda out: out.split("\nno link from another listed page: ")[1].split("\n\n")[0].splitlines()  # noqa: E731
    pages = [x for x in site if x != "/robots.txt"]
    c.eq("no link: only /alone/. Its own link does not count; http, www, a ?query, a redirect, <base> and letters do; "
         "the home page, files and pages that are noindex, redirected, a copy or not 200 are not asked for a link",
         block(run(pages))[:2], ["1", f"  {h}/alone/"])
    c.eq("no link: how many linked addresses of the site are outside the list (a file and another site do not count)",
         block(run(pages))[2:], [f"  linked addresses outside the list, whose own links are not seen: 1 ({h}/blog/page/2/)"])
    site["/"] = (200, page(a("/a/")), [], None)
    c.eq("no link: every linked address is in the list -> 0 outside",
         block(run(["/", "/a/", "/alone/"])), ["1", f"  {h}/alone/",
                                               "  linked addresses outside the list, whose own links are not seen: 0"])
    c.eq("no link: a list of one page has no other page to link from -> not a candidate",
         "  no link from another listed page 0" in run(["/a/"]), True)


def only_the_address(c):
    """--site: the page list from the sitemap, or from the links on the home page; worked out by hand."""
    s = "https://s.test"
    urlset = lambda *to: "<urlset>" + "".join(f"<url><loc>{x}</loc></url>" for x in to) + "</urlset>"  # noqa: E731
    home = "<html><head><title>T</title></head><body><h1>x</h1>{}</body></html>"
    a = lambda *to: "".join(f'<a href="{x}">x</a>' for x in to)  # noqa: E731
    log = []

    def fake(site):
        class Fake:
            last_headers, last_hops = {}, []

            def get(self, url):
                log.append(url)
                st, body, final = site.get(url, (404, "", None))
                return st, final or url, body

            def get_bytes(self, url):
                st, u, text = self.get(url)
                return st, u, text.encode()
        return Fake()

    def find(site, start=s, **k):
        log.clear()
        with contextlib.redirect_stderr(io.StringIO()):
            return find_pages(start, fake(site), **k)

    named = {s + "/robots.txt": (200, "User-agent: *\nDisallow:\nSitemap: https://s.test/maps/pages.xml\n", None),
             s + "/": (200, home.format(a("/nav/")), None),
             s + "/maps/pages.xml": (200, urlset(s + "/", s + "/a/"), None)}
    c.eq("--site: the sitemap robots.txt names; the usual addresses are not tried",
         (find(named), log), (([s + "/", s + "/a/"], f"sitemap {s}/maps/pages.xml (named in robots.txt)"),
                              [s + "/robots.txt", s + "/", s + "/maps/pages.xml"]))
    guess = {**named, s + "/maps/pages.xml": (404, "", None), s + "/sitemap.xml": (200, home.format("not found"), None),
             s + "/wp-sitemap.xml": (200, f"<sitemapindex><sitemap><loc>{s}/m1.xml</loc></sitemap></sitemapindex>", None),
             s + "/m1.xml": (200, urlset(s + "/b/"), None)}
    c.eq("--site: the named sitemap is gone, /sitemap.xml is an HTML page, /wp-sitemap.xml is an index -> its pages",
         find(guess), ([s + "/b/"], f"sitemap {s}/wp-sitemap.xml (a usual address)"))
    nav = a("/", "leistungen.html", "/kontakt/#form", "/kontakt/", "http://www.s.test/kontakt", "/index.php?id=7",
            "/über-uns/", "/preise.pdf", "mailto:x@s.test", "tel:1", "https://other.test/x/")
    none = {s + "/": (200, home.format(nav + '<a rel="nofollow" href="/?add-to-cart=5">x</a>'), None)}
    links = f"links on {s}/, one level deep (no sitemap in robots.txt or at /sitemap.xml, /sitemap_index.xml, " \
            "/wp-sitemap.xml)"
    c.eq("--site: no sitemap -> the home page and what it links to, each once; no files, other sites or nofollow links",
         find(none), ([s + "/", s + "/leistungen.html", s + "/kontakt/", s + "/index.php?id=7", s + "/über-uns/"], links))
    many = {s + "/": (200, home.format(a(*(f"/p{i}/" for i in range(60)))), None)}
    got = find(many)
    c.eq("--site: 60 links -> the home page and the first 49, and the output says 11 are left out",
         (len(got[0]), got[0][-1], got[1]), (50, s + "/p48/", links + "; the first 50 of 61"))
    frames = {s + "/": (200, '<html><head><title>T</title></head><frameset cols="20,80"><frame src="nav.htm"></frameset></html>', None)}
    c.eq("--site: a home page made of frames -> one page, and the output says why",
         find(frames), ([s + "/"], links + "; the home page is a <frameset>, its frames are not followed"))
    closed = {**named, s + "/robots.txt": (200, "User-agent: seo-audit\nDisallow: /\n", None)}
    c.eq("--site: robots.txt closes / for seo-audit -> only robots.txt is requested; --owner-permission -> goes on",
         (find(closed), log[:], find(closed, owner=True)[0]),
         (([], f"robots.txt disallows seo-audit on {s}/"), [s + "/robots.txt"], [s + "/"] + [s + "/nav/"]))
    c.eq("--site: a sitemap robots.txt disallows for us is not requested",
         (find({**named, s + "/robots.txt": (200, "User-agent: *\nDisallow: /maps/\nSitemap: /maps/pages.xml", None)})[1],
          s + "/maps/pages.xml" in log), (links, False))
    w = "https://www.s.test"
    moved = {"http://s.test/": (200, home.format(""), w + "/"), w + "/sitemap.xml": (200, urlset(w + "/"), None)}
    c.eq("--site: http redirects to https://www -> robots.txt and the sitemap of the address it ends at",
         (find(moved, "http://s.test"), w + "/robots.txt" in log),
         (([w + "/"], f"sitemap {w}/sitemap.xml (a usual address)"), True))
    with contextlib.redirect_stdout(io.StringIO()) as buf, tempfile.TemporaryDirectory() as tmp:
        codes = [main(["--site", s, str(Path(tmp) / "c.csv")], fake(x)) for x in (none, {s + "/": (403, "", None)})]
    c.eq("--site: the output starts with where the list comes from; a home page that answers 403 -> exit 1 with the reason",
         (codes, buf.getvalue().startswith(f"page list: {links}\n5 pages -> "), f"0 pages: {s}/: HTTP 403" in buf.getvalue()),
         ([0, 1], True, True))


def write_list(d, urls):
    f = d / "urls.txt"
    f.write_text("\n".join(urls) + "\n", encoding="utf-8")
    return f


def main(a, fetcher=None):
    """Exit code 1 when there are no pages to crawl (a sitemap that gave nothing is not a healthy site)."""
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d  # noqa: E731
    fetcher = fetcher or Fetcher(delay=float(opt("--delay", "1.0")))
    seen, source = [], None
    if "--site" in a:
        urls, source = find_pages(opt("--site", ""), fetcher, owner="--owner-permission" in a)
        out = a[a.index("--site") + 2]
    elif "--sitemap" in a:
        urls, out = sitemap_urls(opt("--sitemap", ""), fetcher, seen=seen), a[a.index("--sitemap") + 2]
    else:
        urls = [u.strip() for u in open(opt("--urls", "")) if u.strip() and not u.startswith("#")]
        out = a[a.index("--urls") + 2]
    urls = list(dict.fromkeys(urls))[: int(opt("--limit", "100000"))]
    if not urls:
        print(f"0 pages: {source}" if source else no_pages(seen) if seen else "0 pages: the URL list is empty")
        return 1
    if source:
        print(f"page list: {source}")
    rows, site = crawl(urls, out, fetcher, owner="--owner-permission" in a)
    print(f"{len(rows)} pages -> {out}\n\nissue candidates (pages):")
    issues = summary(rows, every=True, site=site)
    for issue, items in issues.items():
        print(f"  {issue:<30} {len(items)}")
    for issue, items in ((k, v) for k, v in issues.items() if v):
        print(f"\n{issue}: {len(items)}")
        for x in items[:10]:
            print(f"  {x}")
        if len(items) > 10:
            print(f"  ... {len(items) - 10} more in {out}")
        if issue == NO_LINK:
            more = unlinked(rows)[1]
            print(f"  linked addresses outside the list, whose own links are not seen: {len(more)}"
                  + (f" ({more[0]}{', ...' if len(more) > 1 else ''})" if more else ""))
    for u, st, _, _ in site["probes"]:
        if st == "not fetched":
            print(f"\nmade-up address not requested (robots.txt disallows seo-audit): {u}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(a))
