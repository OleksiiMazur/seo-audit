#!/usr/bin/env python3
"""Preflight: are the tools of a task ready right now? Keys, access, Chrome, the site itself.

Self-tests prove the code counts right; the preflight proves the tools answer before a long or paid run.
It adds 2-3 requests to the site: robots.txt, the home page, the sitemap.
Key values are never printed: only "there / missing / rejected".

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
from common import Checks, Fetcher, key_dir, key_file  # noqa: E402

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
    "Screaming Frog": {"sf.py"},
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


def check_site(url, fetch, owner=False):
    """fetch(url) -> (status, final_url, html), with our honest User-Agent.
    robots.txt first: when it disallows / for seo-audit, the home page is not requested and the steps that
    fetch pages get a problem (owner=True, --owner-permission: not checked)."""
    import page
    from ai_access import own_access, status_policy
    home = "{0.scheme}://{0.netloc}/".format(urlsplit(url))
    if not owner:
        st, _, text = fetch(home + "robots.txt")
        if not own_access(st, text)("/"):
            why = "" if status_policy(st) == "parse" else f" (robots.txt {'HTTP ' if isinstance(st, int) else ''}{st})"
            return "site", "problem", f"robots.txt disallows seo-audit on /{why}: ask the owner, then --owner-permission"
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


# ---------- limits: probe (connected, left, unit, source) + plan (worst, typical) per limited tool ----------

TYPICAL_USD = 0.04  # per query until the ledger has data (haveimpact 2026-12-04: 5 queries = $0.195)
PSI_PER_DAY = 25000  # per Google Cloud project; the exact quota is in Cloud Console, "Quotas"
GSC_CALLS = 6  # run.py gsc: data calls; Search Analytics allows 1,200/min per site, not a risk


def openai_plan(n, runs=1, max_usd=1.0, typical=None):
    """Worst case: EST_PER_QUERY per query and run, on each of the two steps (normal + forced search);
    the cap acts per step. stops_after: where ai_citations' own loop stops in the worst case."""
    from ai_citations import EST_PER_QUERY, fits
    per = n * runs
    spent, k = 0.0, 0
    while k < per and fits(spent, max_usd):
        spent, k = spent + EST_PER_QUERY, k + 1
    return {"queries": per, "worst_step": round(per * EST_PER_QUERY, 2), "worst": round(2 * per * EST_PER_QUERY, 2),
            "typical": round(per * (typical or TYPICAL_USD), 2), "stops_after": k}


def ledger_lines(name):
    f = key_dir() / "ledger" / name
    return [x.split() if name == "openai-balance" else x.split(",")
            for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else None


def openai_probe():
    """Balance ~ the amount written after the last top-up minus the ledger's spending at or after that time.
    The API cannot read the balance (OpenAI, 2026-09); the ledger misses other programs on the same account."""
    bal = ledger_lines("openai-balance")
    spent = ledger_lines("openai-ledger.csv") or []
    typical = None
    q = sum(int(r[2]) for r in spent)
    if q:
        typical = sum(float(r[3]) for r in spent) / q
    if not bal:
        return {"left": None, "unit": "USD", "source": "unknown", "typical": typical}
    t, amount = bal[-1][0], float(bal[-1][1])
    after = sum(float(r[3]) for r in spent if r[0] >= t)
    return {"left": round(amount - after, 2), "unit": "USD", "source": "ledger", "typical": typical}


def decide(left, plan_worst, plan_typical):
    """Same rule for every limited tool: below the typical plan -> problem; below the worst -> warning."""
    if left is None:
        return "unknown"
    if left < plan_typical:
        return "problem"
    return "warning" if left < plan_worst else "ok"


def probe(tool, a=None):
    """connected, left (number or None = unknown), unit, source: the same shape for every limited tool."""
    if tool == "OpenAI":
        pr = openai_probe()
        return {"connected": has_key("openai-key", "OPENAI_API_KEY"), **pr}
    if tool == "PSI":
        return {"connected": has_key("psi-key", "PSI_API_KEY"), "left": None, "unit": "requests/day",
                "source": "unknown", "limit": PSI_PER_DAY}
    if tool == "GSC":
        path = Path(os.environ.get("GSC_SA_JSON") or key_file("gsc-sa.json"))
        return {"connected": path.exists(), "left": None, "unit": "calls", "source": "unknown"}
    raise ValueError(tool)


def plan(tool, a):
    """worst and typical use of this run, in the probe's unit."""
    if tool == "OpenAI":
        from ai_citations import read_queries
        pl = openai_plan(len(read_queries(a.queries)), getattr(a, "runs", 1), float(a.max_usd),
                         openai_probe()["typical"])
        return {**pl, "unit": "USD"}
    if tool == "PSI":
        n = len(a.urls) * 3  # run.py speed: -r 3, mobile
        return {"worst": n, "typical": n, "unit": "requests"}
    if tool == "GSC":
        return {"worst": GSC_CALLS, "typical": GSC_CALLS, "unit": "calls"}
    raise ValueError(tool)


def limits_cell(tool, pr, pl):
    if tool == "OpenAI":
        left = "balance unknown (no openai-balance file)" if pr["left"] is None else f"≈${pr['left']:.2f}"
        return f"OpenAI {left}, plan ≤${pl['worst']:.2f} (typical ≈${pl['typical']:.2f})"
    if tool == "PSI":
        return f"PSI plan {pl['worst']} (limit ≈{pr['limit']:,}/day, used: unknown)"
    return f"{tool} {pl['worst']} {pl['unit']}"


def check_openai_money(qfile, runs, max_usd):
    from ai_citations import read_queries
    pr = openai_probe()
    pl = openai_plan(len(read_queries(qfile)), runs, max_usd, pr["typical"])
    out = []
    if pl["stops_after"] < pl["queries"]:
        out.append(("OpenAI", "warning", f"the ${max_usd:g} cap stops a step after {pl['stops_after']} of "
                                         f"{pl['queries']} queries (worst case ${pl['worst_step']:.2f} a step)"))
    lv = decide(pr["left"], pl["worst"], pl["typical"])
    if lv == "problem":
        out.append(("OpenAI", "problem", f"about ${pr['left']:.2f} left, the plan needs about ${pl['typical']:.2f}: "
                                         "top up or use fewer queries"))
    elif lv == "warning":
        out.append(("OpenAI", "warning", f"about ${pr['left']:.2f} left, the worst case is ${pl['worst']:.2f}"))
    return out, limits_cell("OpenAI", pr, pl)


def check_openai_credits(get_post):
    """Live, only with --preflight: one tiny request. The model list proves the key, not the money."""
    from ai_citations import QUOTA_CODES
    status, body = get_post()
    if status == 200:
        return "OpenAI", "ok", "credits: a minimal request went through"
    try:
        code = (json.loads(body).get("error") or {}).get("code")
    except ValueError:
        code = None
    if code in QUOTA_CODES:
        return "OpenAI", "problem", "no credits left on the OpenAI account"
    return "OpenAI", "warning", f"minimal request failed ({status}); credits not confirmed"


def openai_tiny_request():
    from ai_citations import API_URL, PRICES
    model = min(PRICES, key=lambda m: PRICES[m][0] + PRICES[m][2])
    body = json.dumps({"model": model, "input": "ok", "max_output_tokens": 16, "store": False}).encode()
    req = urllib.request.Request(API_URL, data=body, headers={
        "Authorization": "Bearer " + key_value("openai-key", "OPENAI_API_KEY"), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:2000]
    except Exception as e:  # noqa: BLE001
        return f"ERR {type(e).__name__}", ""


def check_chrome(find=None):
    if find is None:
        from ai_access import find_chrome as find
    c = find()
    if c:
        return "Chrome", "ok", c
    return "Chrome", "warning", "Chrome not found (set $CHROME): the page is not compared with JavaScript on"


def check_sf(find=None):
    if find is None:
        from sf import launcher as find
    exe = find()
    if exe:
        return "Screaming Frog", "ok", exe
    return "Screaming Frog", "problem", "not found (install it or set $SEO_AUDIT_SF to its launcher)"


def checks(a, fetch=None, get=http_get, sites=None, find=None, live=None, find_sf=None):
    """The preflight of one task (run.py's parsed args) -> (results, limits cell).
    live: the paid minimal OpenAI request; by default only with --preflight."""
    fetch = fetch or Fetcher(delay=1.0).get
    out, limits = [], []
    if a.task in ("speed", "ai"):
        out.append(check_site(a.urls[0], fetch, getattr(a, "owner_permission", False)))
    if a.task == "tech":
        first = getattr(a, "site", None) or a.sitemap or next(x.strip() for x in open(a.urls, encoding="utf-8")
                                                       if x.strip() and not x.startswith("#"))
        out.append(check_site(first, fetch, getattr(a, "owner_permission", False)))
        if a.sitemap:
            out.append(check_sitemap(a.sitemap, fetch))
        if getattr(a, "sf", False):
            out.append(check_sf(find_sf))
    if a.task == "speed":
        out.append(check_psi())
        limits.append(limits_cell("PSI", probe("PSI"), plan("PSI", a)))
    if a.task == "ai":
        out.append(check_chrome(find))
        if a.queries:
            from ai_citations import PRICES
            out.append(check_openai("gpt-6.1-terra", PRICES, get))
            if out[-1][1] == "ok":
                if live if live is not None else getattr(a, "preflight", False):
                    out.append(check_openai_credits(openai_tiny_request))
                money, cell = check_openai_money(a.queries, getattr(a, "runs", 1), float(a.max_usd))
                out += money
                limits.append(cell)
    if a.task == "gsc":
        out.append(check_gsc(a.site, sites))
        limits.append(limits_cell("GSC", probe("GSC"), plan("GSC", a)))
    return out, " · ".join(limits)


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
    deny = "User-agent: seo-audit\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
    pages.update({"https://deny.test/robots.txt": (200, deny),
                  "https://deny.test/": pages["https://ok.test/"], "https://down.test/robots.txt": (503, ""),
                  "https://down.test/": pages["https://ok.test/"]})
    asked = []
    logged = lambda u: (asked.append(u), fetch(u))[1]  # noqa: E731
    c.eq("site: robots.txt disallows / for seo-audit -> problem, the home page not requested; 503 -> the same, "
         "with the code; --owner-permission -> not checked, ok",
         ([check_site(u, logged)[1:] for u in ("https://deny.test/x", "https://down.test/")], asked,
          check_site("https://deny.test/", fetch, owner=True)[1]),
         ([("problem", "robots.txt disallows seo-audit on /: ask the owner, then --owner-permission"),
           ("problem", "robots.txt disallows seo-audit on / (robots.txt HTTP 503): ask the owner, then "
                       "--owner-permission")],
          ["https://deny.test/robots.txt", "https://down.test/robots.txt"], "ok"))
    c.eq("sitemap: 2 <loc> / empty / 404 with the code / index with its first child",
         [check_sitemap(u, fetch)[1:] for u in ("https://ok.test/sitemap.xml", "https://ok.test/empty.xml",
                                                 "https://ok.test/gone.xml", "https://ok.test/index.xml")],
         [("ok", "2 pages"), ("problem", "0 pages from the sitemap: no <loc> in it"),
          ("problem", "0 pages from the sitemap: https://ok.test/gone.xml: HTTP 404"),
          ("ok", "index of 2 sitemaps, the first has 2 pages")])

    import types
    tech = types.SimpleNamespace(task="tech", site="https://ok.test/", sitemap=None, urls=None)
    c.eq("tech --site: the site is checked by its address; no sitemap is asked for, crawl.py looks for it",
         [x[:2] for x in checks(tech, fetch)[0]], [("site", "ok")])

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
    c.eq("Screaming Frog missing -> problem that drops only sf.py",
         (check_sf(lambda: None)[1], blocked([check_sf(lambda: None)])),
         ("problem", {"sf.py": "not run: preflight: Screaming Frog: not found (install it or set $SEO_AUDIT_SF "
                               "to its launcher)"}))

    res = [("site", "ok", "x"), ("OpenAI", "problem", "no key"), ("Chrome", "warning", "not found")]
    c.eq("row and blocked steps: the problem drops only its tool's step; a warning drops nothing",
         (row(res), blocked(res)),
         ("1 problem: OpenAI: no key · 1 warning: Chrome: not found",
          {"ai_citations.py": "not run: preflight: OpenAI: no key"}))
    c.eq("all ready", row([("site", "ok", "x")]), "all ready")

    pl = openai_plan(5, 1, 0.3)
    c.eq("plan: 5 queries, 1 run -> worst $0.50 a step, $1.00 both; cap 0.3 stops after 3 of 5",
         (pl["worst_step"], pl["worst"], pl["typical"], pl["stops_after"]), (0.5, 1.0, 0.2, 3))
    pl = openai_plan(5, 3, 2)
    c.eq("plan with 3 runs: $1.50 a step fits a $2 cap", (pl["worst_step"], pl["stops_after"], pl["queries"]),
         (1.5, 15, 15))
    keys = HERE.parent / "out" / ".preflight-selftest-ledger"
    (keys / "ledger").mkdir(parents=True, exist_ok=True)
    old = os.environ.get("SEO_AUDIT_KEYS")
    try:
        os.environ["SEO_AUDIT_KEYS"] = str(keys)
        c.eq("no balance file -> unknown, and unknown is not 'ok'", (openai_probe()["left"], decide(None, 9, 3)),
             (None, "unknown"))
        (keys / "ledger" / "openai-balance").write_text("2026-12-07T10:00 10.00\n")
        (keys / "ledger" / "openai-ledger.csv").write_text(
            "2026-12-06T12:00,cited,5,0.10\n2026-12-07T09:30,cited,5,0.10\n"
            "2026-12-07T11:00,cited,5,1.00\n2026-12-08T08:00,forced,5,0.50\n")
        pr = openai_probe()
        c.eq("balance: 10.00 minus spending after 10:00 (1.00 + 0.50), the 09:30 run not counted -> 8.50",
             (pr["left"], round(pr["typical"], 3)), (8.5, 0.085))
        c.eq("decide: 8.50 vs worst 9 / typical 3 -> warning; vs 12 / 9 -> problem",
             (decide(8.5, 9, 3), decide(8.5, 12, 9), decide(8.5, 5, 3)), ("warning", "problem", "ok"))
    finally:
        if old is None:
            os.environ.pop("SEO_AUDIT_KEYS", None)
        else:
            os.environ["SEO_AUDIT_KEYS"] = old
        import shutil
        shutil.rmtree(keys)
    a = types.SimpleNamespace(urls=["https://e.test/", "https://e.test/b"], queries=None)
    c.eq("contract: probe and plan for every tool run.py calls, one shape",
         [sorted(probe(t)) for t in ("PSI", "GSC")] + [plan("PSI", a)["worst"], plan("GSC", a)["worst"]],
         [["connected", "left", "limit", "source", "unit"], ["connected", "left", "source", "unit"], 6, GSC_CALLS])
    c.eq("contract: left 100 / plan 30 -> ok; 20 / 30 -> problem; unknown -> unknown",
         [decide(100, 30, 30), decide(20, 30, 30), decide(None, 30, 30)], ["ok", "problem", "unknown"])
    c.eq("Limits cell: built from probe and plan, no key values",
         limits_cell("PSI", probe("PSI"), plan("PSI", a)), "PSI plan 6 (limit ≈25,000/day, used: unknown)")
    c.eq("credits: insufficient_quota -> problem; 200 -> ok; other error -> warning",
         [check_openai_credits(lambda: x)[1] for x in
          ((429, '{"error": {"code": "insufficient_quota"}}'), (200, "{}"), (500, "oops"))],
         ["problem", "ok", "warning"])
    return c.done()


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(__doc__)
