#!/usr/bin/env python3
"""Can AI crawlers reach a page, and what do they see without JavaScript?

  ai_access.py <url> [<url> ...] [--no-render] [--chrome PATH] [--owner-permission]
  ai_access.py --selftest

Two checks, both from the outside:
  1. robots.txt, per bot. Search bots (they decide whether AI search can show the page),
     user fetchers (open a page when a person asks) and training bots (model training only)
     are reported apart. Blocking training is a choice; blocking search usually is a mistake.
     Rules follow RFC 9309: the group named for the bot replaces `*`; the longest matching
     rule wins; on a tie, Allow wins; `*` and `$` wildcards.
  2. The page as raw HTML (what most AI crawlers read: they do not run JavaScript) against
     the page rendered in headless Chrome (what a person and Googlebot see): words, H1,
     JSON-LD types, title, canonical, meta robots.

Not checked: whether the server or CDN answers AI bots differently (firewall, "block AI bots"
switch). Seeing that from outside means pretending to be the bot, which this tool never does.
The site owner can confirm it from server or CDN logs.

robots.txt for our own User-Agent (`seo-audit`, else `*`) is obeyed: a page it disallows is listed under
"not compared", not fetched and not rendered. --owner-permission: an audit the owner asked for; fetch anyway.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, UA, Checks, Fetcher, percent  # noqa: E402
from page import analyse  # noqa: E402

BOTS = [  # (robots.txt token, kind, what a block stops)
    ("Googlebot", "search", "Google Search, including AI Overviews and AI Mode"),
    ("Bingbot", "search", "Bing and Copilot"),
    ("OAI-SearchBot", "search", "ChatGPT search results"),
    ("Claude-SearchBot", "search", "Claude search results"),
    ("PerplexityBot", "search", "Perplexity results"),
    ("Applebot", "search", "Siri and Spotlight suggestions"),
    ("ChatGPT-User", "user", "ChatGPT opening the page when a user asks"),
    ("Claude-User", "user", "Claude opening the page when a user asks"),
    ("Perplexity-User", "user", "Perplexity opening the page when a user asks"),
    ("GPTBot", "training", "training OpenAI models"),
    ("ClaudeBot", "training", "training Claude models"),
    ("CCBot", "training", "Common Crawl, an open dataset many models train on"),
    ("Google-Extended", "training", "Gemini training and grounding in Gemini apps (a control token, not a crawler)"),
    ("Applebot-Extended", "training", "training Apple models (a control token)"),
    ("Meta-ExternalAgent", "training", "training Meta models"),
    ("Bytespider", "training", "training ByteDance models"),
]
OWN_TOKEN = "seo-audit"  # the product token of our User-Agent (common.UA)
CHROMES = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]


# ---------- robots.txt ----------

def parse_robots(text):
    """({agent token (lowercase): [(allow, pattern)]}, [Content-Signal values]).
    Groups for the same agent are merged; Sitemap, Crawl-delay and unknown lines do not end a group."""
    groups, signals, agents, in_rules = {}, [], [], False
    for line in text.removeprefix("\ufeff").splitlines():  # a byte order mark is not part of the first line
        line = line.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = (s.strip() for s in line.split(":", 1))
        k = k.lower()
        if k == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            token = v.split("/")[0].strip().lower()
            agents.append(token)
            groups.setdefault(token, [])
        elif k in ("allow", "disallow"):
            if not agents:
                continue
            in_rules = True
            if v:  # an empty Disallow means "nothing disallowed"
                for a in agents:
                    groups[a].append((k == "allow", v))
        elif k == "content-signal":
            signals.append(v)
    return groups, signals


def group_for(groups, bot):
    """(group used, rules): the bot's own group, else `*`, else none (everything allowed)."""
    if bot.lower() in groups:
        return bot, groups[bot.lower()]
    if "*" in groups:
        return "*", groups["*"]
    return "none", []


def matches(pattern, path):
    rx = re.escape(pattern).replace(r"\*", ".*")
    if rx.endswith(r"\$"):
        rx = rx[:-2] + "$"
    return re.match(rx, path) is not None


def allowed(rules, path):
    """Longest matching pattern wins; Allow wins a tie; no match = allowed. Both sides are compared
    percent-encoded (RFC 9309, 2.2.2 and 2.2.3): in a rule `*` and a final `$` are wildcards, in the address
    they are signs, written %2A and %24."""
    path = percent(path).replace("*", "%2A").replace("$", "%24")
    best = None  # (length, allow)
    for allow, pattern in rules:
        pattern = percent(pattern)
        pattern = pattern[:-1].replace("$", "%24") + pattern[-1:]
        if matches(pattern, path):
            cand = (len(pattern), allow)
            if best is None or cand > best:
                best = cand
    return True if best is None else best[1]


def status_policy(status):
    """What a crawler does with the robots.txt answer (RFC 9309, section 2.3.1)."""
    if status == 200:
        return "parse"
    if isinstance(status, int) and 400 <= status < 500 and status != 429:
        return "allow all"  # no robots.txt: no restrictions
    return "block all"  # 429, 5xx, network error: unreachable, crawlers assume everything is disallowed


def own_access(status, text):
    """path -> bool: may seo-audit fetch it? Built like crawl.googlebot_access: robots.txt 4xx = no rules;
    5xx, 429 or no answer = nothing is fetched (RFC 9309 asks to assume complete disallow); otherwise our own
    group, else `*`."""
    policy = status_policy(status)
    if policy == "allow all":
        return lambda path: True
    if policy == "block all":
        return lambda path: False
    rules = group_for(parse_robots(text)[0], OWN_TOKEN)[1]
    return lambda path: allowed(rules, path)


def path_of(url):
    u = urlsplit(url)
    return (u.path or "/") + (f"?{u.query}" if u.query else "")


def robots_table(status, text, paths):
    """[(bot, kind, means, group, blocked paths)] for every bot in BOTS."""
    policy = status_policy(status)
    groups = parse_robots(text)[0] if policy == "parse" else {}
    out = []
    for bot, kind, means in BOTS:
        if policy == "parse":
            group, rules = group_for(groups, bot)
            blocked = [p for p in paths if not allowed(rules, p)]
        else:
            group, blocked = f"({policy})", (list(paths) if policy == "block all" else [])
        out.append((bot, kind, means, group, blocked))
    return out


# ---------- raw HTML vs rendered ----------

def compare(raw_html, rendered_html):
    """Numbers for both versions and the list of differences that matter to a crawler without JS."""
    a, b = analyse(raw_html), analyse(rendered_html)
    flags = []
    w_raw, w_ren = a["visible_words"], b["visible_words"]
    if w_ren and w_raw < 0.5 * w_ren:
        flags.append(("words", f"only {w_raw} of {w_ren} words are in the HTML; the rest appears after JavaScript"))
    if w_raw and w_ren < 0.5 * w_raw:
        flags.append(("less_rendered", f"the rendered page has fewer words ({w_ren}) than the HTML ({w_raw}): "
                                       "a bot challenge or consent wall? Check by eye"))
    if a["h1_count"] == 0 and b["h1_count"] > 0:
        flags.append(("h1", "the H1 appears only after JavaScript"))
    only_js = sorted(set(b["jsonld_types"]) - set(a["jsonld_types"]))
    if only_js:
        flags.append(("jsonld", f"JSON-LD only after JavaScript: {', '.join(only_js)}"))
    for key, label in (("title", "title"), ("canonical", "canonical"), ("meta_robots", "meta robots")):
        if a[key] != b[key]:
            flags.append((key, f"{label} changes after JavaScript: {a[key]!r} -> {b[key]!r}"))
    return {"raw": a, "rendered": b, "flags": flags}


def find_chrome(explicit=None):
    """A path given (--chrome or $CHROME) is the only one tried: missing file -> None, no search in PATH,
    so "no Chrome" can be checked on a machine that has one."""
    given = explicit or os.environ.get("CHROME")
    if given:
        return shutil.which(given)
    return next((shutil.which(c) for c in CHROMES if shutil.which(c)), None)


def render(url, chrome, budget_ms=10000, timeout=90):
    """DOM after JavaScript, from headless Chrome with a throwaway profile and the honest User-Agent."""
    with tempfile.TemporaryDirectory(prefix="seo-audit-chrome-") as prof:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
               "--disable-extensions", "--mute-audio", f"--user-data-dir={prof}", f"--user-agent={UA}",
               f"--virtual-time-budget={budget_ms}", "--dump-dom", url]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return None
    return r.stdout if r.returncode == 0 and r.stdout.strip() else None


# ---------- CLI ----------

def short(s, n=60):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def main(argv):
    urls = [a for a in argv if a.startswith(("http://", "https://"))]
    if not urls:
        sys.exit(__doc__)
    no_render = "--no-render" in argv
    owner = "--owner-permission" in argv
    chrome = None if no_render else find_chrome(argv[argv.index("--chrome") + 1] if "--chrome" in argv else None)
    f = Fetcher()

    by_host = {}
    for u in urls:
        s = urlsplit(u)
        by_host.setdefault(f"{s.scheme}://{s.netloc}", []).append(path_of(u))
    problems, tool, own, skipped = [], [], {}, []
    for host, paths in by_host.items():
        status, _, text = f.get(host + "/robots.txt")
        own[host] = (lambda path: True) if owner else own_access(status, text)
        policy = status_policy(status)
        print(f"robots.txt  {host}/robots.txt  HTTP {status} -> {policy}"
              + (f", {len(text.splitlines())} lines" if policy == "parse" else ""))
        signals = parse_robots(text)[1] if policy == "parse" else []
        for s in signals:
            print(f"  Content-Signal: {s}")
        print(f"  {'kind':<9}{'bot':<20}{'group':<16}blocked among {len(paths)} checked path(s)")
        rows = robots_table(status, text, paths)
        for bot, kind, means, group, blocked in rows:
            print(f"  {kind:<9}{bot:<20}{group:<16}{', '.join(blocked) if blocked else '-'}")
            if blocked and kind in ("search", "user"):
                problems.append(f"{bot} is blocked on {len(blocked)} page(s) of {host}: stops {means}")
        trained = [bot for bot, kind, _, _, blocked in rows if kind == "training" and blocked]
        if trained:
            print(f"  training bots blocked: {', '.join(trained)} (a choice; it does not remove the site from AI search)")
        print()

    for u in urls:
        s = urlsplit(u)
        if not own[f"{s.scheme}://{s.netloc}"](path_of(u)):
            print(f"page  {u}  not fetched: robots.txt disallows seo-audit\n")
            skipped.append(u)
            continue
        status, final, raw = f.get(u)
        print(f"page  {u}  HTTP {status}" + (f" -> {final}" if final and final != u else ""))
        if status != 200:
            problems.append(f"{u}: HTTP {status}, no page to compare")
            print()
            continue
        if not chrome:
            r = analyse(raw)
            print(f"  raw HTML: {r['visible_words']} words, H1 {r['h1_count']}, JSON-LD {', '.join(r['jsonld_types']) or '-'}")
            print("  rendered: not checked (" + ("--no-render" if no_render else "no Chrome found; set $CHROME") + ")\n")
            tool += [] if no_render else [f"{u}: not compared, no Chrome found"]
            continue
        rendered = render(u, chrome)
        if rendered is None:
            print("  rendered: Chrome failed or timed out; not compared\n")
            tool.append(f"{u}: not compared, Chrome failed or timed out")
            continue
        c = compare(raw, rendered)
        a, b = c["raw"], c["rendered"]
        print(f"  {'':<10}{'raw HTML (no JS)':<34}rendered (Chrome)")
        print(f"  {'words':<10}{a['visible_words']:<34}{b['visible_words']}")
        h1 = lambda r: f"{r['h1_count']} " + short(next((h[3:] for h in r['headings'] if h.startswith('h1:')), ''), 28)  # noqa: E731
        print(f"  {'H1':<10}{h1(a):<34}{h1(b)}")
        print(f"  {'JSON-LD':<10}{short(', '.join(a['jsonld_types']) or '-', 32):<34}{short(', '.join(b['jsonld_types']) or '-', 40)}")
        for _, msg in c["flags"]:
            print(f"  ! {msg}")
            problems.append(f"{u}: {msg}")
        if not c["flags"]:
            print("  same content without JavaScript")
        print()

    print("Summary: " + ("search and user bots may read every checked page; the content is in the HTML"
                         if not problems else f"{len(problems)} finding(s)"))
    for p in problems:
        print(f"  - {p}")
    if skipped:
        print("not compared: robots.txt disallows seo-audit")
        for u in skipped:
            print(f"  - {u}")
    print("Not checked: whether the server or CDN answers AI bots differently. Owner to confirm from logs.")
    for t in tool:
        print(f"tool error: {t}")
    return 2 if tool else 0


def selftest():
    c = Checks()
    text = (FIXTURES / "robots.txt").read_text()
    groups, signals = parse_robots(text)

    def ok(bot, path):
        return allowed(group_for(groups, bot)[1], path)

    c.eq("Content-Signal kept", signals, ["search=yes, ai-train=no"])
    # GPTBot: its two groups merge (case-insensitive): Disallow / (1 char) vs Allow /blog/ (6 chars)
    c.eq("GPTBot: / blocked", ok("GPTBot", "/"), False)
    c.eq("GPTBot: merged group allows /blog/", ok("GPTBot", "/blog/post"), True)
    c.eq("CCBot: everything blocked", (ok("CCBot", "/"), ok("CCBot", "/blog/post")), (False, False))
    # OAI-SearchBot: Disallow /drafts/*.html$ (15 chars) beats Allow / (1); `$` = end of path+query
    c.eq("OAI-SearchBot: /drafts/a.html blocked", ok("OAI-SearchBot", "/drafts/a.html"), False)
    c.eq("OAI-SearchBot: `$` does not match with a query", ok("OAI-SearchBot", "/drafts/a.html?x=1"), True)
    # PerplexityBot: own group with an empty Disallow -> `*` rules do not apply to it at all
    c.eq("PerplexityBot: own empty group replaces *", ok("PerplexityBot", "/private/x"), True)
    c.eq("ClaudeBot falls back to *", group_for(groups, "ClaudeBot")[0], "*")
    c.eq("*: /private/x blocked", ok("ClaudeBot", "/private/x"), False)
    c.eq("*: longer Allow /private/press/ wins", ok("ClaudeBot", "/private/press/a"), True)
    c.eq("*: tie Allow vs Disallow -> allowed", ok("ClaudeBot", "/tie/x"), True)
    c.eq("*: wildcard /*?sort= blocks", (ok("ClaudeBot", "/shop?sort=price"), ok("ClaudeBot", "/shop")), (False, True))
    # RFC 9309, figures 4 and 6: a rule and an address are compared percent-encoded
    shut = lambda rule, path: not allowed([(False, rule)], path)  # noqa: E731
    c.eq("RFC 9309: letters and their percent-encoded form match, both ways, hex in any case; %62%61%7A is baz",
         [shut(*x) for x in (("/foo/bar/ツ", "/foo/bar/%E3%83%84"), ("/foo/bar/%E3%83%84", "/foo/bar/ツ"),
                             ("/%c3%bcber/", "/%C3%BCber/uns"), ("/foo/bar/%62%61%7A", "/foo/bar/baz"),
                             ("/*?q=%C3%BC", "/suche?q=ü"))], [True] * 5)
    c.eq("RFC 9309: %2A and %24 in a rule are the signs themselves; * and a final $ stay wildcards, %2F is no slash",
         [shut(*x) for x in (("/a-%2A.html", "/a-*.html"), ("/a-%2A.html", "/a-b.html"), ("/foo-%24", "/foo-$"),
                             ("/a$b", "/a$b"), ("/*.pdf$", "/ü.pdf"), ("/*.pdf$", "/ü.pdf?x"), ("/a%2Fb", "/a/b"))],
         [True, False, True, True, True, False, False])
    c.eq("the longest rule is counted percent-encoded: Allow /über/ (11) beats Disallow /%C3%BCbe (9)",
         allowed([(True, "/über/"), (False, "/%C3%BCbe")], "/über/x"), True)
    c.eq("a byte order mark before the first line: its group still counts, for the bots and for seo-audit",
         (parse_robots("\ufeffUser-agent: *\nDisallow: /private/\n")[0],
          own_access(200, "\ufeffUser-agent: seo-audit\nDisallow: /\n")("/")), ({"*": [(False, "/private/")]}, False))
    c.eq("no groups at all -> allowed", allowed(group_for({}, "GPTBot")[1], "/"), True)
    c.eq("status policy", [status_policy(s) for s in (200, 404, 403, 429, 503, "ERR URLError")],
         ["parse", "allow all", "allow all", "block all", "block all", "block all"])
    t = {r[0]: r[4] for r in robots_table(200, text, ["/", "/drafts/a.html"])}
    c.eq("table: OAI-SearchBot blocked only on the draft", t["OAI-SearchBot"], ["/drafts/a.html"])
    c.eq("table: 503 blocks every path", robots_table(503, "", ["/"])[0][4], ["/"])

    raw, ren = (FIXTURES / "spa-raw.html").read_text(), (FIXTURES / "spa-rendered.html").read_text()
    r = compare(raw, ren)
    # raw: "Loading shop" = 2 words; rendered: "Blue mug" (2) + "A blue mug for coffee and tea, made in Neustadt." (10) = 12
    c.eq("words raw / rendered (hand count 2 / 12)", (r["raw"]["visible_words"], r["rendered"]["visible_words"]), (2, 12))
    c.eq("SPA flags", [k for k, _ in r["flags"]], ["words", "h1", "jsonld", "canonical"])
    c.eq("JSON-LD only after JS", r["flags"][2][1], "JSON-LD only after JavaScript: Offer, Product")
    c.eq("same page -> no flags", compare(ren, ren)["flags"], [])
    c.eq("challenge page flagged", [k for k, _ in compare(ren, raw)["flags"]],
         ["less_rendered", "canonical"])

    old = os.environ.get("CHROME")
    try:
        os.environ["CHROME"] = "/nonexistent/chrome"
        c.eq("CHROME set to a missing file: no Chrome, no search in PATH", (find_chrome(), find_chrome("/no/such")),
             (None, None))

        class Fake:
            def get(self, url):
                return (200, url, "User-agent: *\nAllow: /\n") if url.endswith("/robots.txt") else (200, url, ren)
        real, out = globals()["Fetcher"], []
        globals()["Fetcher"] = Fake
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            out = [main(["https://ex.test/"]), main(["https://ex.test/", "--no-render"])]
        globals()["Fetcher"] = real
        c.eq("no Chrome -> exit 2 and a tool-error line; --no-render on purpose -> exit 0",
             (out, buf.getvalue().count("tool error: https://ex.test/: not compared, no Chrome found")), ([2, 0], 1))
    finally:
        if old is None:
            os.environ.pop("CHROME", None)
        else:
            os.environ["CHROME"] = old

    # robots.txt for our own User-Agent, by hand: `*` disallows /private/; a group named seo-audit replaces `*`
    import contextlib
    import io
    star = "User-agent: *\nDisallow: /private/\n"
    mine = "User-agent: seo-audit\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
    c.eq("own_access: * disallows /private/; our own group replaces *; 404 = allowed; 503 and no answer = nothing",
         [own_access(200, star)("/"), own_access(200, star)("/private/x"), own_access(200, mine)("/blog/"),
          own_access(404, "")("/private/"), own_access(503, star)("/"), own_access("ERR URLError", "")("/")],
         [True, False, False, True, False, False])
    log = []

    class Site:
        def get(self, url):
            log.append(urlsplit(url).path)
            return (200, url, star) if url.endswith("/robots.txt") else (200, url, ren)
    rendered = []
    saved = {k: globals()[k] for k in ("Fetcher", "find_chrome", "render")}
    globals().update(Fetcher=Site, find_chrome=lambda explicit=None: "fake-chrome",
                     render=lambda url, chrome: (rendered.append(urlsplit(url).path), ren)[1])
    try:
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            code = main(["https://ex.test/", "https://ex.test/private/"])
        out1, log1, ren1 = buf.getvalue(), list(log), list(rendered)
        log.clear()
        rendered.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            main(["https://ex.test/", "https://ex.test/private/", "--owner-permission"])
    finally:
        globals().update(saved)
    c.eq("disallowed page: neither fetched nor rendered, listed under 'not compared', exit 0",
         (code, log1, ren1, "not compared: robots.txt disallows seo-audit\n  - https://ex.test/private/" in out1),
         (0, ["/robots.txt", "/"], ["/"], True))
    c.eq("--owner-permission: the disallowed page is fetched and rendered", (log, rendered),
         (["/robots.txt", "/", "/private/"], ["/", "/private/"]))
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(a))
