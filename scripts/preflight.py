#!/usr/bin/env python3
"""Preflight: are the tools of a task ready right now? Keys, access, Chrome, the site itself.

Self-tests prove the code counts right; the preflight proves the tools answer before a long or paid run.
It adds 1-2 requests to the site. Key values are never printed: only "there / missing / rejected".

Each check gives (tool, level, message), level = ok | warning | problem.
run.py drops the steps whose tool has a problem (they keep their place in the report with the reason)
and runs the rest. A warning lets the step run.

  preflight.py --selftest
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import Checks, Fetcher, key_file  # noqa: E402

# Titles of bot-check / block pages: our request got the gate, not the site.
# Lower case, compared to the whole <title>. Source: see the preflight task notes (to be checked on real pages).
CHALLENGE_TITLES = (
    "just a moment...",
    "attention required! | cloudflare",
    "access denied",
    "ddos-guard",
    "sucuri website firewall - access denied",
)
MIN_WORDS = 50  # fewer visible words on a home page: maybe a gate or an empty shell; a warning, not a problem
OPENAI_MODELS = "https://api.openai.com/v1/models"
GSC_SITES = "https://www.googleapis.com/webmasters/v3/sites"

# Which scripts a tool gates: a problem with the tool drops these steps.
GATES = {
    "site": {"page.py", "crawl.py", "ai_access.py", "template_compare.py"},
    "sitemap": {"crawl.py"},
    "OpenAI": {"ai_citations.py"},
    "PSI": {"psi.py"},
    "GSC": {"gsc.py"},
    "Chrome": set(),  # without Chrome ai_access runs without the rendered comparison and exits 2
}


def has_key(name, env):
    return bool(env and os.environ.get(env)) or key_file(name).exists()


def key_value(name, env):
    if env and os.environ.get(env):
        return os.environ[env].strip()
    return key_file(name).read_text().strip()


def http_get(url, headers=None, timeout=30):
    """(status, text); network errors -> ("ERR <reason>", "")."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:500]
    except Exception as e:  # noqa: BLE001 - DNS, TLS, timeout
        return f"ERR {type(e).__name__}", ""


def check_site(url, fetch):
    """fetch(url) -> (status, final_url, html), with our honest User-Agent."""
    import page
    home = "{0.scheme}://{0.netloc}/".format(urlsplit(url))
    status, _, html = fetch(home)
    if status != 200:
        return "site", "problem", f"{home} answers HTTP {status} to our User-Agent"
    r = page.analyse(html)
    if r["title"].strip().lower() in CHALLENGE_TITLES:
        return "site", "problem", f"{home} shows a bot-check page to our User-Agent (title '{r['title']}')"
    if r["visible_words"] < MIN_WORDS:
        return "site", "warning", f"{home} has only {r['visible_words']} visible words: a gate or an empty page?"
    return "site", "ok", f"{home} HTTP 200, {r['visible_words']} words"


def check_sitemap(url, fetch):
    """The sitemap gives pages. An index: only its first child is fetched (1-2 requests, not the whole tree)."""
    status, _, xml = fetch(url)
    if status != 200:
        return "sitemap", "problem", f"0 pages from the sitemap: {url}: HTTP {status}"
    locs = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", xml)
    if "<sitemapindex" in xml and locs:
        st, _, child = fetch(locs[0])
        n = len(re.findall(r"<loc>", child)) if st == 200 else 0
        if not n:
            return "sitemap", "problem", f"0 pages in the first child sitemap {locs[0]} (HTTP {st})"
        return "sitemap", "ok", f"index of {len(locs)} sitemaps, the first has {n} pages"
    if not locs:
        return "sitemap", "problem", "0 pages from the sitemap: no <loc> in it"
    return "sitemap", "ok", f"{len(locs)} pages"


def check_openai(model, prices, get=http_get):
    if not has_key("openai-key", "OPENAI_API_KEY"):
        return "OpenAI", "problem", f"no OpenAI key: set $OPENAI_API_KEY or put it in {key_file('openai-key')}"
    if model not in prices:
        return "OpenAI", "problem", f"no price for the model {model}: cost cannot be capped"
    status, _ = get(OPENAI_MODELS, {"Authorization": "Bearer " + key_value("openai-key", "OPENAI_API_KEY")})
    if status == 200:
        return "OpenAI", "ok", "key accepted (model list)"
    return "OpenAI", "problem", f"OpenAI key rejected ({status})" if status in (401, 403) else \
        f"OpenAI API not reachable ({status})"


def check_psi():
    if has_key("psi-key", "PSI_API_KEY"):
        return "PSI", "ok", "key there (not called; a live call takes 15-30 s)"
    return "PSI", "problem", f"no PageSpeed Insights key: set $PSI_API_KEY or put it in {key_file('psi-key')}"


def check_gsc(site, sites=None):
    """sites() -> the service account's property list; raises SystemExit with the reason when it cannot."""
    path = Path(os.environ.get("GSC_SA_JSON") or key_file("gsc-sa.json"))
    if sites is None and not path.exists():
        return "GSC", "problem", f"no Search Console key: {path}"
    try:
        listed = (sites or gsc_sites)()
    except SystemExit as e:
        return "GSC", "problem", f"Search Console: {e.code}"
    if site not in listed:
        return "GSC", "problem", f"no access to {site}: add the service account to that property"
    return "GSC", "ok", f"access to {site}"


def gsc_sites():
    import gsc
    return [s["siteUrl"] for s in gsc.Api().call(GSC_SITES).get("siteEntry", [])]


def check_chrome(find=None):
    if find is None:
        from ai_access import find_chrome as find
    c = find()
    if c:
        return "Chrome", "ok", c
    return "Chrome", "warning", "Chrome not found (set $CHROME): the page is not compared with JavaScript on"


def checks(a, fetch=None, get=http_get, sites=None, find=None):
    """The preflight of one task (run.py's parsed args)."""
    fetch = fetch or Fetcher(delay=1.0).get
    out = []
    if a.task in ("speed", "ai"):
        out.append(check_site(a.urls[0], fetch))
    if a.task == "tech":
        first = a.sitemap or next(x.strip() for x in open(a.urls, encoding="utf-8")
                                  if x.strip() and not x.startswith("#"))
        out.append(check_site(first, fetch))
        if a.sitemap:
            out.append(check_sitemap(a.sitemap, fetch))
    if a.task == "speed":
        out.append(check_psi())
    if a.task == "ai":
        out.append(check_chrome(find))
        if a.queries:
            from ai_citations import PRICES
            out.append(check_openai("gpt-6.1-terra", PRICES, get))
    if a.task == "gsc":
        out.append(check_gsc(a.site, sites))
    return out


def row(results):
    """The report's | Preflight | cell."""
    probs = [f"{t}: {m}" for t, lv, m in results if lv == "problem"]
    warns = [f"{t}: {m}" for t, lv, m in results if lv == "warning"]
    if not probs and not warns:
        return "all ready"
    parts = []
    if probs:
        parts.append(f"{len(probs)} problem{'s' if len(probs) > 1 else ''}: " + "; ".join(probs))
    if warns:
        parts.append(f"{len(warns)} warning{'s' if len(warns) > 1 else ''}: " + "; ".join(warns))
    return " · ".join(parts)


def blocked(results):
    """script -> reason, for the steps a problem drops."""
    out = {}
    for t, lv, m in results:
        if lv == "problem":
            for s in GATES[t]:
                out.setdefault(s, f"not run: preflight: {t}: {m}")
    return out


def selftest():
    c = Checks()
    words = " ".join(["word"] * 60)
    pages = {
        "https://ok.test/": (200, f"<html><head><title>Bakery</title></head><body><p>{words}</p></body></html>"),
        "https://cf.test/": (200, "<html><head><title>Just a moment...</title></head><body>Checking</body></html>"),
        "https://thin.test/": (200, "<html><head><title>Home</title></head><body><p>Hello there</p></body></html>"),
        "https://no.test/": (403, ""),
        "https://ok.test/sitemap.xml": (200, "<urlset><url><loc>https://ok.test/a</loc></url>"
                                              "<url><loc>https://ok.test/b</loc></url></urlset>"),
        "https://ok.test/empty.xml": (200, "<urlset></urlset>"),
        "https://ok.test/index.xml": (200, "<sitemapindex><sitemap><loc>https://ok.test/sitemap.xml</loc></sitemap>"
                                            "<sitemap><loc>https://ok.test/s2.xml</loc></sitemap></sitemapindex>"),
    }
    fetch = lambda u: (pages.get(u, (404, ""))[0], u, pages.get(u, (404, ""))[1])  # noqa: E731
    c.eq("site: 200 normal / 403 / bot-check title / few words",
         [check_site(u, fetch)[1] for u in ("https://ok.test/x", "https://no.test/", "https://cf.test/",
                                             "https://thin.test/")],
         ["ok", "problem", "problem", "warning"])
    c.eq("sitemap: 2 <loc> / empty / 404 with the code / index with its first child",
         [check_sitemap(u, fetch)[1:] for u in ("https://ok.test/sitemap.xml", "https://ok.test/empty.xml",
                                                 "https://ok.test/gone.xml", "https://ok.test/index.xml")],
         [("ok", "2 pages"), ("problem", "0 pages from the sitemap: no <loc> in it"),
          ("problem", "0 pages from the sitemap: https://ok.test/gone.xml: HTTP 404"),
          ("ok", "index of 2 sitemaps, the first has 2 pages")])

    old = {k: os.environ.get(k) for k in ("OPENAI_API_KEY", "SEO_AUDIT_KEYS")}
    empty = HERE.parent / "out" / ".preflight-selftest-keys"
    empty.mkdir(parents=True, exist_ok=True)
    try:
        os.environ["SEO_AUDIT_KEYS"] = str(empty)
        os.environ.pop("OPENAI_API_KEY", None)
        none = check_openai("m", {"m": 1}, lambda u, h: (200, ""))
        os.environ["OPENAI_API_KEY"] = "sk-test-not-a-key"
        seen = []
        got = [check_openai("m", {"m": 1}, lambda u, h: (seen.append(h), (st, ""))[1])[1:]
               for st in (200, 401)]
        c.eq("OpenAI: no key / 200 / 401 / model without a price",
             [none[1], got, check_openai("x", {"m": 1}, lambda u, h: (200, ""))[1]],
             ["problem", [("ok", "key accepted (model list)"), ("problem", "OpenAI key rejected (401)")], "problem"])
        c.eq("OpenAI: the key goes in the header only, never in a message",
             ("sk-test" in seen[0]["Authorization"], any("sk-test" in m for _, _, m in [none] + [
                 check_openai("m", {"m": 1}, lambda u, h: (401, ""))])), (True, False))
        os.environ.pop("PSI_API_KEY", None)
        c.eq("PSI: no key -> problem with where to put it", check_psi()[1], "problem")
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        empty.rmdir()

    c.eq("GSC: property listed / not listed / token refused",
         [check_gsc("sc-domain:ok.test", lambda: ["sc-domain:ok.test"])[1],
          check_gsc("sc-domain:ok.test", lambda: ["https://other.test/"])[2],
          check_gsc("sc-domain:ok.test", lambda: sys.exit("token refused (400)"))[2]],
         ["ok", "no access to sc-domain:ok.test: add the service account to that property",
          "Search Console: token refused (400)"])
    c.eq("Chrome missing -> warning, not problem", check_chrome(lambda: None)[1], "warning")

    res = [("site", "ok", "x"), ("OpenAI", "problem", "no key"), ("Chrome", "warning", "not found")]
    c.eq("row and blocked steps: the problem drops only its tool's step; a warning drops nothing",
         (row(res), blocked(res)),
         ("1 problem: OpenAI: no key · 1 warning: Chrome: not found",
          {"ai_citations.py": "not run: preflight: OpenAI: no key"}))
    c.eq("all ready", row([("site", "ok", "x")]), "all ready")
    return c.done()


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(__doc__)
