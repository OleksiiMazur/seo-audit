#!/usr/bin/env python3
"""Google Search Console API (read-only service account): performance, opportunities, index status.

  gsc.py --site sc-domain:example.com sites
  gsc.py --site ... perf [--by query|page|query,page|date|country|device] [--days 28] [--page P] [--query Q]
  gsc.py --site ... opportunities [--days 90] [--min-imp 20]
  gsc.py --site ... words [--days 90] [--min-imp 20] [--owner-permission]
  gsc.py --site ... inspect <url> [...] | --sitemap https://example.com/sitemap.xml
  gsc.py --selftest

Key: a service-account JSON at $GSC_SA_JSON or <key folder>/gsc-sa.json. Add its client_email in
Search Console -> Settings -> Users and permissions with "Restricted" (read-only) access.
Needs PyJWT + cryptography (pip install pyjwt cryptography); the self-test runs without them.

Read the numbers honestly:
  - data lags 2-3 days; the output says which day is the last one with data;
  - position is an impression-weighted average; position 8 from 1 impression means nothing;
  - Google hides rare queries, so the sum over queries is less than the total; the output says how much is shown.

opportunities:
  striking distance - query+page pairs at average position 4-20 with enough impressions:
                      already relevant, not yet on top; usually the cheapest wins;
  cannibalization   - queries where two or more of your pages each get >= 20 % of impressions:
                      Google is unsure which page answers the query.

words:
  the same striking-distance pairs (the first 30): which words of the query are not in the page's title and
  first H1. Opens each page once, one per second; robots.txt for `seo-audit` is obeyed (--owner-permission:
  an audit the owner asked for). Compounds (Websitekosten), umlauts written ae/oe/ue and other endings
  (сайт, сайту) count as the same word; synonyms do not. A missing word is a candidate, not a finding.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ai_access import own_access, path_of  # noqa: E402
from common import Checks, Fetcher, key_file  # noqa: E402
from page import NOSPACE, analyse  # noqa: E402

SCOPE = "https://www.googleapis.com/auth/webmasters.readonly"
WM = "https://www.googleapis.com/webmasters/v3"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
DIMS = {"query", "page", "date", "country", "device", "searchAppearance"}
TOP = 30  # striking-distance pairs shown, and compared with their pages
# Words that say nothing about the topic, folded like fold(): German, English, Ukrainian.
STOP = set("""der die das den dem des ein eine einer eines einem einen und oder in im am an auf fuer mit von vom zu
zum zur bei aus ist sind was wie wo wer wann the a of on for to with is are what how where who and or
у в і й та з зі на до для як що де це по від чи або""".split())


def assertion(sa, now=None):
    import jwt  # PyJWT, imported here so the rest works without it
    now = int(now or time.time())
    claims = {"iss": sa["client_email"], "scope": SCOPE, "aud": sa["token_uri"], "iat": now, "exp": now + 3600}
    return jwt.encode(claims, sa["private_key"], algorithm="RS256")


def http(url, body=None, token=None):
    headers = {"Authorization": "Bearer " + token} if token else {}
    if isinstance(body, dict):
        body, headers["Content-Type"] = json.dumps(body).encode(), "application/json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, headers=headers), timeout=60) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:500]


class Api:
    def __init__(self):
        path = Path(os.environ.get("GSC_SA_JSON") or key_file("gsc-sa.json"))
        if not path.exists():
            sys.exit(f"no key: {path} (README, 'Keys')")
        self.sa = json.loads(path.read_text())
        form = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                       "assertion": assertion(self.sa)}).encode()
        st, r = http(self.sa["token_uri"], form)
        if st != 200:
            sys.exit(f"token refused ({st}): {r}")
        self.token = r["access_token"]

    def call(self, url, body=None):
        st, r = http(url, body, self.token)
        if st == 403:
            sys.exit(f"403: add {self.sa['client_email']} to the Search Console property (Restricted). {r}")
        if st != 200:
            sys.exit(f"error {st}: {r}")
        return r


# ---------- pure functions (covered by --selftest) ----------

def date_range(days, today=None):
    end = today or dt.date.today()
    return (end - dt.timedelta(days=days - 1)).isoformat(), end.isoformat()


def filters(page=None, query=None):
    """Full URL -> exact match, anything else -> contains."""
    out = [{"dimension": d, "operator": "equals" if d == "page" and v.startswith("http") else "contains", "expression": v}
           for d, v in (("page", page), ("query", query)) if v]
    return [{"filters": out}] if out else []


def totals(rows):
    clicks = sum(r["clicks"] for r in rows)
    imp = sum(r["impressions"] for r in rows)
    pos = sum(r["position"] * r["impressions"] for r in rows) / imp if imp else 0.0
    return {"clicks": clicks, "impressions": imp, "ctr": clicks / imp if imp else 0.0, "position": pos}


def striking(rows, min_imp, lo=4.0, hi=20.0):
    """query+page rows at position lo..hi with >= min_imp impressions, most impressions first."""
    hit = [r for r in rows if lo <= r["position"] <= hi and r["impressions"] >= min_imp]
    return sorted(hit, key=lambda r: -r["impressions"])


def cannibalized(rows, min_imp, share=0.2):
    """{query: [(page, impressions, position)]} where >= 2 pages each have >= share of the query's impressions."""
    by_q = {}
    for r in rows:
        by_q.setdefault(r["keys"][0], []).append(r)
    out = {}
    for q, rs in by_q.items():
        total = sum(r["impressions"] for r in rs)
        big = [r for r in rs if total and r["impressions"] / total >= share]
        if total >= min_imp and len(big) >= 2:
            out[q] = [(r["keys"][1], r["impressions"], round(r["position"], 1)) for r in
                      sorted(big, key=lambda r: -r["impressions"])]
    return out


def coverage_note(dims, rows, t):
    """Why row sums differ from the total. By query: Google hides rare queries (sum < total).
    By page: one search that shows two of your pages counts once per page (sum can be > total)."""
    shown = sum(r["impressions"] for r in rows)
    if "query" in dims:
        return f"impressions in rows: {shown} of {t['impressions']} (Google hides rare queries)"
    if "page" in dims:
        return (f"impressions in rows: {shown}, total {t['impressions']}"
                + (" (one search showing several of your pages counts once per page)" if shown > t["impressions"] else ""))
    return ""


def fold(text):
    """Lower case, umlauts as ae/oe/ue, ß as ss, no apostrophes: one spelling for a word and its variants."""
    return re.sub("['’ʼ`]", "", text.casefold()).translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"}))


def same_word(a, b):
    """Equal, or one stem with another ending: >= 4 common letters and at most 2 more on each side."""
    if a == b or a.isdigit() or b.isdigit():
        return a == b
    n = len(os.path.commonprefix([a, b]))
    return n >= 4 and len(a) - n <= 2 and len(b) - n <= 2


def missing_words(q, text):
    """Words of the query that the text does not have. None: a script written without spaces, not checked."""
    if NOSPACE.search(q):
        return None
    have = re.findall(r"\w+", fold(text))
    # "Website Kosten" also answers "websitekosten": neighbouring words joined
    have += [a + b for a, b in zip(have, have[1:])]
    asked = re.findall(r"\w+", fold(q))
    # and "ex agency" is answered by "ExAgency": two neighbouring query words that are one word on the page
    joined = {w for a, b in zip(asked, asked[1:]) if a + b in have for w in (a, b)}
    words = [w for w in dict.fromkeys(asked) if w not in STOP and w not in joined]
    # a word of 5+ letters inside a compound counts ("kosten" in "websitekosten"); a short one would match by chance
    return [w for w in words if not any(same_word(w, h) or (len(w) >= 5 and w in h) for h in have)]


def page_texts(urls, fetcher, owner=False):
    """{url: {"title", "h1"}} or {url: {"why": reason}}. robots.txt once per site, then each page once."""
    own, out = {}, {}
    for u in dict.fromkeys(urls):
        s = urllib.parse.urlsplit(u)
        o = f"{s.scheme}://{s.netloc}"
        if o not in own:
            st, _, text = (404, "", "") if owner else fetcher.get(o + "/robots.txt")
            own[o] = own_access(st, text)
        if not own[o](path_of(u)):
            out[u] = {"why": "robots.txt disallows seo-audit"}
            continue
        st, _, html = fetcher.get(u)
        if st != 200:
            out[u] = {"why": f"HTTP {st}" if isinstance(st, int) else st}
            continue
        a = analyse(html)
        out[u] = {"title": a["title"], "h1": next((h[4:] for h in a["headings"] if h.startswith("h1:")), "")}
    return out


def words_report(rows, texts):
    """The words step as text: pairs with a gap, what those pages say now, pages that could not be read."""
    if not rows:
        return "no queries at position 4-20: nothing to compare"
    out, pages, read = [], [], 0
    for r in rows:
        q, u = r["keys"]
        t = texts[u]
        if "why" in t:
            continue
        read += 1
        gaps = [missing_words(q, t["title"]), missing_words(q, t["h1"])]
        if t["h1"] and not any(gaps) and None not in gaps:
            continue
        cell = lambda g: "n/a" if g is None else " ".join(g) or "-"  # noqa: E731
        out.append([q, u, r["impressions"], f"{r['position']:.1f}", cell(gaps[0]), cell(gaps[1]) if t["h1"] else "no H1"])
        pages.append(u)
    L = [f"query words missing from title or H1: {len(out)} of {read} query+page pairs"]
    if out:
        L += ["candidates, not findings: Google knows synonyms and word forms; read the title and the H1 below first",
              "", table(["query", "page", "impr", "pos", "not in title", "not in H1"], out), "", "title and H1 now:"]
        for u in dict.fromkeys(pages):
            L += [f"  {u}", f"    title: {texts[u]['title'] or '(none)'}", f"    H1:    {texts[u]['h1'] or '(none)'}"]
    unread = [f"  {u}: {t['why']}" for u, t in texts.items() if "why" in t]
    return "\n".join(L + (["", f"not read: {len(unread)}", *unread] if unread else []))


def clean(state):
    return "-" if not state or state.endswith("_UNSPECIFIED") else state


def table(cols, rows):
    w = [max(len(str(r[i])) for r in [cols] + rows) for i in range(len(cols))]
    line = lambda r: "  ".join(str(c).ljust(w[i]) if i == 0 else str(c).rjust(w[i]) for i, c in enumerate(r))  # noqa: E731
    return "\n".join([line(cols), line(["-" * x for x in w])] + [line(r) for r in rows])


# ---------- commands ----------

def query(api, site, body):
    return api.call(f"{WM}/sites/{urllib.parse.quote(site, safe='')}/searchAnalytics/query", body).get("rows", [])


def cmd_perf(api, a):
    dims = [d.strip() for d in a.by.split(",")]
    if set(dims) - DIMS:
        sys.exit(f"unknown dimension; use {sorted(DIMS)}")
    start, end = date_range(a.days)
    base = {"startDate": start, "endDate": end, "dimensionFilterGroups": filters(a.page, a.query)}
    by_date = query(api, a.site, {**base, "dimensions": ["date"], "rowLimit": 25000})
    t, last = totals(by_date), max((r["keys"][0] for r in by_date), default="-")
    rows = by_date if dims == ["date"] else query(api, a.site, {**base, "dimensions": dims, "rowLimit": a.limit})
    print(f"{a.site}, {start} .. {end} (last day with data: {last})")
    print(f"total: clicks {t['clicks']}, impressions {t['impressions']}"
          + (f", CTR {t['ctr']:.1%}, avg position {t['position']:.1f}" if t["impressions"] else ""))
    print(coverage_note(dims, rows, t))
    print()
    out = [r["keys"] + [r["clicks"], r["impressions"], f"{r['ctr']:.1%}", f"{r['position']:.1f}"] for r in rows]
    print(table(dims + ["clicks", "impr", "CTR", "pos"], out) if out else "no rows")


def cmd_opportunities(api, a):
    start, end = date_range(a.days)
    rows = query(api, a.site, {"startDate": start, "endDate": end, "dimensions": ["query", "page"], "rowLimit": 25000})
    print(f"{a.site}, {start} .. {end}, {len(rows)} query+page rows, min impressions {a.min_imp}\n")
    s = striking(rows, a.min_imp)
    print(f"striking distance (position 4-20): {len(s)}")
    if s:
        print(table(["query", "page", "impr", "clicks", "pos"],
                    [[r["keys"][0], r["keys"][1], r["impressions"], r["clicks"], f"{r['position']:.1f}"] for r in s[:TOP]]))
    cn = cannibalized(rows, a.min_imp)
    print(f"\ncannibalization candidates: {len(cn)}")
    for q, pages in list(cn.items())[:20]:
        print(f"  {q}")
        for p, imp, pos in pages:
            print(f"    {imp:>6} impr  pos {pos:<5} {p}")


def cmd_words(api, a):
    start, end = date_range(a.days)
    rows = query(api, a.site, {"startDate": start, "endDate": end, "dimensions": ["query", "page"], "rowLimit": 25000})
    s = striking(rows, a.min_imp)
    print(f"{a.site}, {start} .. {end}, position 4-20, min impressions {a.min_imp}: {len(s)} query+page pairs"
          + (f", the first {TOP} compared" if len(s) > TOP else ""))
    texts = page_texts([r["keys"][1] for r in s[:TOP]], Fetcher(delay=1.0), a.owner_permission)
    print(words_report(s[:TOP], texts))


def cmd_inspect(api, a):
    urls = list(a.urls)
    if a.sitemap:
        from crawl import sitemap_urls
        urls += sitemap_urls(a.sitemap, Fetcher(delay=0.5))
    rows, ok = [], 0
    for u in dict.fromkeys(urls):
        x = api.call(INSPECT, {"inspectionUrl": u, "siteUrl": a.site}).get("inspectionResult", {}).get("indexStatusResult", {})
        ok += x.get("verdict") == "PASS"
        canon = x.get("googleCanonical")
        rows.append([u, x.get("coverageState", "-"), (x.get("lastCrawlTime") or "-")[:10],
                     "-" if not canon else ("same" if canon == x.get("userCanonical") else "other: " + canon),
                     clean(x.get("robotsTxtState")), clean(x.get("pageFetchState"))])
    print(table(["url", "coverage", "crawled", "google canonical", "robots", "fetch"], rows))
    print(f"\nindexed (verdict PASS): {ok} of {len(rows)}")


def selftest():
    c = Checks()
    c.eq("date range 28 days, inclusive", date_range(28, dt.date(2026, 11, 30)), ("2026-11-03", "2026-11-30"))
    c.eq("filter: full URL = equals", filters(page="https://e.test/")[0]["filters"][0]["operator"], "equals")
    c.eq("filter: fragment = contains, query second",
         [(f["dimension"], f["operator"]) for f in filters(page="blog", query="price")[0]["filters"]],
         [("page", "contains"), ("query", "contains")])
    t = totals([{"clicks": 0, "impressions": 1, "position": 8}, {"clicks": 1, "impressions": 3, "position": 12}])
    c.eq("weighted position and CTR", (t["clicks"], t["impressions"], round(t["position"], 2), t["ctr"]), (1, 4, 11.0, 0.25))
    R = lambda q, p, imp, pos, cl=0: {"keys": [q, p], "impressions": imp, "position": pos, "clicks": cl}  # noqa: E731
    rows = [R("word count novel", "/a", 400, 6.2, 9), R("word count novel", "/b", 150, 9.0),
            R("word count novel", "/c", 10, 30.0), R("cover cost", "/d", 300, 2.1, 40),
            R("rare", "/a", 5, 7.0), R("edge", "/e", 20, 20.0), R("edge2", "/e", 20, 3.9)]
    c.eq("striking: 4..20 inclusive, min impressions, sorted",
         [(r["keys"][0], r["keys"][1]) for r in striking(rows, 20)],
         [("word count novel", "/a"), ("word count novel", "/b"), ("edge", "/e")])
    # by hand: "word count novel" 560 impr; /a 71 %, /b 27 %, /c 2 % -> /a and /b
    c.eq("cannibalization: >= 2 pages with >= 20 % each", cannibalized(rows, 20),
         {"word count novel": [("/a", 400, 6.2), ("/b", 150, 9.0)]})
    rr = [{"impressions": 23}, {"impressions": 9}, {"impressions": 7}]
    c.eq("note: by page, rows > total explained", coverage_note(["page"], rr, {"impressions": 32}),
         "impressions in rows: 39, total 32 (one search showing several of your pages counts once per page)")
    c.eq("note: by query, hidden rare queries", coverage_note(["query"], rr[:1], {"impressions": 32}),
         "impressions in rows: 23 of 32 (Google hides rare queries)")
    c.eq("words: a plain gap; words like was, eine, in, für do not count; a repeated word once",
         [missing_words(*x) for x in (("wordpress wartung kosten", "WordPress Wartung | Agentur"),
                                      ("was kostet eine website", "Kosten für Ihre Website"),
                                      ("preise preise", "Kontakt"))],
         [["kosten"], [], ["preise"]])
    c.eq("words: a name written as one word on the page (ex agency, ExAgency)",
         [missing_words(*x) for x in (("ex agency", "Webdesign | ExAgency"), ("ex agency kosten", "ExAgency"))],
         [[], ["kosten"]])
    c.eq("words: a number counts only as itself", missing_words("kosten 2026", "Kosten 2025"), ["2026"])
    c.eq("words: German compounds both ways, umlauts written ae/oe/ue",
         [missing_words(*x) for x in (("website kosten", "Websitekosten im Überblick"),
                                      ("websitekosten berechnen", "Website Kosten"),
                                      ("übersetzer münchen", "Uebersetzer in Muenchen"))],
         [[], ["berechnen"], []])
    c.eq("words: another ending is the same word (сайту, сайт), another word is not (kontakt, Kontext)",
         [missing_words(*x) for x in (("прискорення сайту", "Швидкий сайт"), ("kontakt", "Kontext"))],
         [["прискорення"], ["kontakt"]])
    c.eq("words: a short word only as a word of its own", [missing_words("seo", x) for x in ("SEO-Agentur", "Museo")],
         [[], ["seo"]])
    c.eq("words: Chinese is not split into words, so not checked", missing_words("网站 速度", "网站"), None)

    w, log = "https://w.test", []
    html = lambda title, h1: f"<html><head><title>{title}</title></head><body>{h1}</body></html>"  # noqa: E731
    site = {"/robots.txt": "User-agent: *\nDisallow: /intern/\n",
            "/wartung/": html("Wartung für WordPress", "<h1>Wartung ohne Stress</h1>"),
            "/": html("Webdesign in Mannheim", "<h1>Webdesign aus Mannheim</h1>"),
            "/intern/": html("x", ""), "/ohne/": html("Preise", "")}

    class Site:
        def get(self, url):
            log.append(url[len(w):])
            return (200, url, site[url[len(w):]]) if url[len(w):] in site else (404, url, "")
    pairs = [R("wartung kosten", w + "/wartung/", 400, 8.4), R("wordpress wartung", w + "/wartung/", 300, 12.7),
             R("webdesign mannheim", w + "/", 200, 18.2), R("altes angebot", w + "/alt/", 100, 9.0),
             R("login hilfe", w + "/intern/", 50, 5.0), R("preise", w + "/ohne/", 40, 6.0)]
    texts = page_texts([r["keys"][1] for r in pairs], Site())
    c.eq("words: robots.txt first, each page once, the disallowed one not requested",
         log, ["/robots.txt", "/wartung/", "/", "/alt/", "/ohne/"])
    # by hand: 4 pairs read; "wartung kosten" lacks kosten twice, "wordpress wartung" lacks wordpress in the H1,
    # "webdesign mannheim" lacks nothing, "preise" is in the title and the page has no H1
    c.eq("words: the report lists only pairs with a gap, then what these pages say, then what was not read",
         words_report(pairs, texts).splitlines(),
         ["query words missing from title or H1: 3 of 4 query+page pairs",
          "candidates, not findings: Google knows synonyms and word forms; read the title and the H1 below first",
          "",
          "query                                 page  impr   pos  not in title  not in H1",
          "-----------------  -----------------------  ----  ----  ------------  ---------",
          "wartung kosten     https://w.test/wartung/   400   8.4        kosten     kosten",
          "wordpress wartung  https://w.test/wartung/   300  12.7             -  wordpress",
          "preise                https://w.test/ohne/    40   6.0             -      no H1",
          "",
          "title and H1 now:",
          "  https://w.test/wartung/", "    title: Wartung für WordPress", "    H1:    Wartung ohne Stress",
          "  https://w.test/ohne/", "    title: Preise", "    H1:    (none)",
          "",
          "not read: 2",
          "  https://w.test/alt/: HTTP 404", "  https://w.test/intern/: robots.txt disallows seo-audit"])
    c.eq("words: --owner-permission reads the disallowed page, without robots.txt",
         (page_texts([w + "/intern/"], Site(), owner=True)[w + "/intern/"]["title"], log[5:]), ("x", ["/intern/"]))
    c.eq("words: nothing at position 4-20", words_report([], {}), "no queries at position 4-20: nothing to compare")
    c.eq("clean unspecified states", [clean("ROBOTS_TXT_STATE_UNSPECIFIED"), clean(None), clean("ALLOWED")], ["-", "-", "ALLOWED"])
    try:
        import jwt
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                              serialization.NoEncryption()).decode()
        sa = {"client_email": "t@p.iam.gserviceaccount.com", "token_uri": "https://oauth2.googleapis.com/token", "private_key": pem}
        cl = jwt.decode(assertion(sa, now=1_000_000), k.public_key(), algorithms=["RS256"], audience=sa["token_uri"],
                        options={"verify_exp": False, "verify_iat": False})
        c.eq("signed JWT: issuer, read-only scope, 1 h", (cl["iss"], cl["scope"], cl["exp"] - cl["iat"]), (sa["client_email"], SCOPE, 3600))
    except ImportError:
        print("skip JWT check: pip install pyjwt cryptography")
    return c.done()


def main():
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--site", required=True, help="sc-domain:example.com or https://example.com/")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sites")
    pf = sub.add_parser("perf")
    pf.add_argument("--by", default="query")
    pf.add_argument("--days", type=int, default=28)
    pf.add_argument("--page"), pf.add_argument("--query")
    pf.add_argument("--limit", type=int, default=50)
    for name in ("opportunities", "words"):
        po = sub.add_parser(name)
        po.add_argument("--days", type=int, default=90)
        po.add_argument("--min-imp", type=int, default=20)
    po.add_argument("--owner-permission", action="store_true")
    pi = sub.add_parser("inspect")
    pi.add_argument("urls", nargs="*")
    pi.add_argument("--sitemap")
    a = p.parse_args()
    api = Api()
    if a.cmd == "sites":
        print(table(["property", "permission"], [[s["siteUrl"], s["permissionLevel"]]
                                                 for s in api.call(f"{WM}/sites").get("siteEntry", [])]))
    else:
        {"perf": cmd_perf, "opportunities": cmd_opportunities, "words": cmd_words, "inspect": cmd_inspect}[a.cmd](api, a)


if __name__ == "__main__":
    main()
