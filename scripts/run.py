#!/usr/bin/env python3
"""One command per audit task. The task fixes the steps, so the same inputs give a report with the same sections.

  run.py speed <url> [...] [--owner-permission]
  run.py tech  (--site <url> | --sitemap <url> | --urls <file>) [--limit N] [--template <base> <other> ...] [--sf] [--owner-permission]
  run.py ai    <url> [...] [--queries <file> [--target <domain>] [--name <Brand>] --country <CC> [--runs 3] [--max-usd 2]]
               [--owner-permission]
  run.py gsc   --site <sc-domain:example.com | https://example.com/> [--owner-permission]
  run.py recheck <out/.../report.md>
  run.py verify  <out/.../report.md>
  run.py --selftest

What each task runs, always in this order:
  speed    psi.py (real users, CrUX p75; lab median of 3; heaviest files), then page.py per URL
  tech     crawl.py (one row per page, issue candidates), then template_compare.py (only with --template),
           then sf.py (only with --sf): Screaming Frog follows links from the home page, a separate source
  ai       ai_access.py (robots.txt per bot; the page without JavaScript vs rendered),
           then ai_citations.py (only with --queries; --runs requests per query, output "cited k of N"),
           then the same with --force-search for the queries the model did not search in any run.
           --max-usd caps each of the two AI-search steps.
  gsc      gsc.py perf by page, perf by query, opportunities, words
  recheck  the task of an earlier report with the same inputs, plus "What changed" per step

Every run starts with selftest_all.py; a step whose script fails its self-test is dropped.
robots.txt for our own User-Agent (`seo-audit`, else `*`) is obeyed: page.py, crawl.py, ai_access.py
and gsc.py words list a disallowed address and do not fetch it. --owner-permission (an audit the owner asked
for) passes the flag to those four and says so in the report header; a recheck repeats it.
A step that does not run (input not given, self-test failed) keeps its place and says why,
so two reports of one task always have the same sections in the same order.
Output: out/<host>/<date>-<task>[-N]/report.md, plus NN-<step>.txt with the full output of each step.
The report ends with three empty sections (Findings, Questions for the owner, Candidates checked
and dropped): the only part a person or an agent writes. manifest.sha256 in the run folder holds the
sha256 of every generated file and of the report above "## Findings"; `verify` says what was edited since.
"""
import argparse
import contextlib
import csv
import datetime
import difflib
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from common import FIXTURES, Checks  # noqa: E402
import preflight  # noqa: E402

TITLES = {"speed": "Speed", "tech": "Technical state", "ai": "AI visibility", "gsc": "Search Console"}
NOT_CHECKED = {
    "speed": ["Lab numbers explain; they are not findings. Speed findings come from the real-user columns.",
              "Which scripts slow down a click: needs a DevTools trace of a slow interaction (`trace_window.py`)."],
    "tech": ["Pages that are not in the sitemap or the URL list; with --site and no sitemap, pages the home page "
             "does not link to (with --sf: those Screaming Frog reaches by links are in its step).",
             "Links by destination (`links.py`): needs a Screaming Frog export.",
             "hreflang in HTTP headers or in the sitemap: only tags in the HTML are read (an empty `hreflang` in "
             "crawl.csv means none found in the HTML).",
             "Links to a page from addresses outside the list (an archive such as /blog/page/2/) or added by "
             "JavaScript: `no link from another listed page` does not see them.",
             "robots.txt for bots other than Googlebot: the ai task.",
             "Soft 404 worded otherwise: only a title or H1 with 404, not found, nicht gefunden, не знайдено "
             "counts, plus one made-up address per site."],
    "ai": ["Whether the server or CDN blocks AI bots by User-Agent: checking it means pretending to be the bot. "
           "Owner to confirm from server or CDN logs.",
           "Google AI Overviews / AI Mode: not checked by this task; separate manual check in ai-overviews.md.",
           "AI search other than OpenAI (Perplexity, Gemini API). A few runs per query are a sample, not a share "
           "of all answers; the API model is not the ChatGPT app."],
    "gsc": ["Index status per URL (`gsc.py inspect`).",
            "Query words against the page's text: only title and first H1, and no synonyms.",
            "Anything outside Search Console: analytics, conversions."],
}
MAX_LINES = 200


def web_address(x):
    if not x.startswith(("http://", "https://")):
        raise argparse.ArgumentTypeError(f"{x}: give a full address, with https:// or http://")
    return x


def parse(argv):
    ap = argparse.ArgumentParser(prog="run.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="task", required=True)
    p = sub.add_parser("speed")
    p.add_argument("urls", nargs="+")
    p = sub.add_parser("tech")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--site", type=web_address, help="only the site's address: crawl.py looks for the sitemap, "
                   "else takes the pages the home page links to")
    g.add_argument("--sitemap")
    g.add_argument("--urls")
    p.add_argument("--limit", type=int)
    p.add_argument("--template", nargs="+")
    p.add_argument("--sf", action="store_true", help="also crawl with Screaming Frog (installed; free version: "
                   "up to 500 URLs, its own speed)")
    p = sub.add_parser("ai")
    p.add_argument("urls", nargs="+")
    p.add_argument("--queries")
    p.add_argument("--target")
    p.add_argument("--name")
    p.add_argument("--country", help="market the queries are about (DE, US...); required with --queries")
    p.add_argument("--runs", type=int, default=3, help="independent requests per query (default 3)")
    p.add_argument("--max-usd", default="2")
    p = sub.add_parser("gsc")
    p.add_argument("--site", required=True)
    for name in ("speed", "tech", "ai", "gsc"):
        sub.choices[name].add_argument("--preflight", action="store_true",
                                       help="only the preflight: are keys, access, Chrome and the site ready")
    for name in ("speed", "tech", "ai", "gsc"):
        sub.choices[name].add_argument("--owner-permission", action="store_true",
                                       help="the owner asked for this audit: fetch addresses robots.txt "
                                            "disallows for seo-audit")
    p = sub.add_parser("recheck")
    p.add_argument("report")
    p = sub.add_parser("verify", help="were generated files or the report above '## Findings' edited?")
    p.add_argument("report")
    return ap.parse_args(argv)


def tech_start(a):
    """The address a tech task starts from: the site, its sitemap, or the first line of the URL list."""
    return a.site or a.sitemap or next(x.strip() for x in open(a.urls, encoding="utf-8")
                                       if x.strip() and not x.startswith("#"))


def host(a):
    if a.task == "gsc":
        h = a.site[10:] if a.site.startswith("sc-domain:") else urllib.parse.urlparse(a.site).hostname
    elif a.task == "tech":
        h = urllib.parse.urlparse(tech_start(a)).hostname
    else:
        h = urllib.parse.urlparse(a.urls[0]).hostname
    h = (h or "site").lower()
    return h[4:] if h.startswith("www.") else h


def home(a):
    """The home page of a tech task's site, where Screaming Frog starts."""
    u = urllib.parse.urlparse(tech_start(a))
    return f"{u.scheme}://{u.netloc}/"


def step(key, title, script, cmds=(), skip=None, later=None, summary=None):
    return {"key": key, "title": title, "script": script, "cmds": list(cmds), "skip": skip,
            "later": later, "summary": summary}


def steps(a, d):
    """The fixed steps of a task. d = the run's output folder."""
    own = ["--owner-permission"] if getattr(a, "owner_permission", False) else []
    if a.task == "speed":
        return [step("users", "Real users (CrUX p75), lab median of 3 runs, heaviest files", "psi.py",
                     [[*a.urls, "-r", "3", "--heavy", "10", "--save", d / "psi"]]),
                step("html", "What the HTML loads", "page.py", [[u, *own] for u in a.urls], summary=page_summary)]
    if a.task == "tech":
        src = ["--site", a.site] if a.site else ["--sitemap", a.sitemap] if a.sitemap else ["--urls", a.urls]
        lim = ["--limit", str(a.limit)] if a.limit else []
        return [step("crawl", "Crawl: one row per page, issue candidates", "crawl.py",
                     [[*src, d / "crawl.csv", *lim, *own]]),
                step("templates", "Text shared by pages of one template", "template_compare.py",
                     [a.template] if a.template else [], None if a.template else "not run: no --template given"),
                step("sf", "Screaming Frog: what following links finds (a separate source)", "sf.py",
                     [["crawl", home(a), d / "sf", *(["--sitemap", a.sitemap] if a.sitemap else [])]] if a.sf else [],
                     None if a.sf else "not run: no --sf given (optional; needs Screaming Frog installed)",
                     later=(lambda: sf_found(a, d)) if a.sf and a.site else None)]
    if a.task == "ai":
        base = ["--target", a.target or host(a), "--country", a.country, "--runs", str(a.runs), "--max-usd", a.max_usd]
        base += ["--name", a.name] if a.name else []
        no_q = None if a.queries else "not run: no --queries given"
        return [step("access", "AI-bot access: robots.txt per bot, the page without JavaScript vs rendered",
                     "ai_access.py", [[*a.urls, *own]]),
                step("cited", "AI search (OpenAI): cited, consulted, named", "ai_citations.py",
                     [[a.queries, d / "ai", *base]] if a.queries else [], no_q, summary=citations_summary),
                step("forced", "AI search again, forced to search, for the queries answered from memory",
                     "ai_citations.py", skip=no_q, later=lambda: forced(d, base), summary=citations_summary)]
    if a.task == "gsc":
        s = ["--site", a.site]
        return [step("pages", "Clicks and impressions by page, 28 days", "gsc.py", [[*s, "perf", "--by", "page"]]),
                step("queries", "Clicks and impressions by query, 28 days", "gsc.py",
                     [[*s, "perf", "--by", "query"]]),
                step("opportunities", "Queries at position 4-20; several pages on one query (90 days)", "gsc.py",
                     [[*s, "opportunities"]]),
                step("words", "Query words missing from the page's title and H1 (position 4-20, 90 days)", "gsc.py",
                     [[*s, "words", *own]])]
    raise ValueError(a.task)


def sf_found(a, d):
    """Screaming Frog after `crawl.py --site`: with the sitemap that step found. None, or more than one (sf.py
    takes one): without it, and sf.py says that this type is not checked."""
    raw = d / "01-crawl.txt"
    m = re.search(r"^page list: sitemap (\S+) \(", raw.read_text(encoding="utf-8") if raw.exists() else "", re.M)
    return [["crawl", home(a), d / "sf", *(["--sitemap", m[1]] if m else [])]], None


def by_query(rows):
    """results.csv rows (one per run; old reports: one per query) -> {n: [rows]} in query order."""
    out = {}
    for r in rows:
        out.setdefault(r["n"], []).append(r)
    return out


def forced(d, base):
    """Second AI-search pass: only the queries where the model searched in none of the answered runs.
    Searched at least once: the citation data is there already, a forced repeat would only double the cost."""
    res = d / "ai" / "results.csv"
    if not res.exists():
        return [], "not run: the previous step wrote no results"
    with open(res, encoding="utf-8") as f:
        groups = by_query(list(csv.DictReader(f)))
    qs = []
    for rs in groups.values():
        ok = [r for r in rs if not r.get("error")]
        if ok and all(r["searched"] == "False" for r in ok):
            qs.append(rs[0]["query"])
    if not qs:
        return [], "not needed: the model searched for every query"
    qf = d / "no-search-queries.txt"
    qf.write_text("\n".join(qs) + "\n", encoding="utf-8")
    return [[qf, d / "ai-forced", "--force-search", *base]], None


def md_table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
                     + ["| " + " | ".join(str(v) for v in r) + " |" for r in rows])


def page_summary(runs):
    """page.py JSON per page -> one table row each, plus the blocking files by name."""
    head = ["page", "blocking JS", "blocking CSS", "preconnect", "preload", "img", "lazy", "first img lazy",
            "img no size"]
    rows, files, skipped = [], [], []
    for cmd, out in runs:
        src = str(cmd[0])
        page = (urllib.parse.urlparse(src).path or "/") if "://" in src else Path(src).name
        try:
            r = json.loads(out)
        except ValueError:
            nf = next((x for x in out.splitlines() if x.startswith("not fetched: ")), None)
            rows.append([page, "not fetched" if nf else "no data"] + [""] * (len(head) - 2))
            skipped += [nf] if nf else []
            continue
        n = lambda v: len(v) if isinstance(v, list) else v  # noqa: E731
        rows.append([page, n(r["blocking_head_scripts"]), n(r["render_blocking_css"]), n(r["preconnects"]),
                     n(r["preloads"]), r["img_total"], r["img_lazy"], "yes" if r["first_img_lazy"] else "no",
                     r["img_without_dimensions"]])
        files += [f"{page}  JS   {x}" for x in r["blocking_head_scripts"]]
        files += [f"{page}  CSS  {x}" for x in r["render_blocking_css"]]
    return "\n".join([md_table(head, rows)] + (["", "Blocking files:", ""] + [f"- `{x}`" for x in files]
                                                if files else [])
                     + (["", "Not fetched:", ""] + [f"- {x}" for x in skipped] if skipped else []))


def citations_summary(runs):
    """ai_citations.py results.csv -> one row per query: shares k of N over the answered runs, the pages
    consulted but not cited, the cited domains with counts; cost from the rows (the step output has none)."""
    cmd, out = runs[0]
    res = Path(str(cmd[1])) / "results.csv"
    if not res.exists():
        return fence(out)
    with open(res, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cell = lambda v: (v or "-").replace("|", "\\|")  # noqa: E731
    table = []
    for n, rs in by_query(rows).items():
        ok = [r for r in rs if not r.get("error")]
        k = lambda col: f"{sum(1 for r in ok if r.get(col) == 'True')} of {len(ok)}"  # noqa: E731
        pages = list(dict.fromkeys(u for r in ok for u in r.get("consulted_only", "").split()))
        doms = {}
        for r in ok:
            for dm in r.get("cited_domains", "").split():
                doms[dm] = doms.get(dm, 0) + 1
        top = sorted(doms.items(), key=lambda x: (-x[1], x[0]))
        errs = [r["error"] for r in rs if r.get("error")]
        searched = k("searched") + (f"; error: {cell(errs[0])[:60]}" if errs else "") if ok else \
            "error: " + cell(errs[0])[:60]
        consulted = k("consulted") if ok and "consulted" in ok[0] else "-"
        table.append([n, cell(rs[0]["query"]), searched, k("cited") if ok else "-", consulted,
                      cell(" ".join(pages)), k("named") if ok else "-",
                      cell(", ".join(f"{dm} {c}" for dm, c in top[:5]) + (f", +{len(top) - 5}" if len(top) > 5 else ""))])
    usd = sum(float(r.get("usd") or 0) for r in rows)
    head = ["#", "query", "searched", "cited", "consulted", "consulted, not cited", "named", "cited domains (runs)"]
    tail = [x for x in out.splitlines() if x.startswith(("STOP ", "stopped:")) or " runs answered " in x]
    return "\n".join([md_table(head, table), ""] + tail + [f"total ${usd:.3f}"])


def show(x):
    """A path inside the repo relative to it; quoted if the shell needs it."""
    s = str(x)
    if s.startswith("/"):
        try:
            s = str(Path(s).relative_to(ROOT))
        except ValueError:
            pass
    return shlex.quote(s)


def fence(text, lang="text"):
    ls = text.rstrip("\n").splitlines() or ["(no output)"]
    more = [f"... {len(ls) - MAX_LINES} more lines in the full output"] if len(ls) > MAX_LINES else []
    return "\n".join([f"````{lang}", *ls[:MAX_LINES], *more, "````"])


def selftests(runner):
    """Names of the scripts whose self-test fails. '*' = the self-test run itself broke."""
    r = runner([sys.executable, "-I", str(HERE / "selftest_all.py")], cwd=ROOT, capture_output=True, text=True)
    failed = set(re.findall(r"^FAIL (\S+\.py)\b", r.stdout, re.M))
    return failed or ({"*"} if r.returncode else set())


def new_dir(base, today, name):
    d, n = base / f"{today}-{name}", 2
    while d.exists():
        d, n = base / f"{today}-{name}-{n}", n + 1
    d.mkdir(parents=True)
    return d


def squeeze(x):
    """A line with spacing ignored; a table rule (only dashes) ignores its width too."""
    s = " ".join(x.split())
    return re.sub(r"-+", "-", s) if s and set(s) <= {"-", " "} else s


def line_diff(old, new):
    """Changed lines, old to new, and how many old lines differ from a new one only in spacing.
    A removed line whose squeezed form is among the squeezed added lines (and vice versa) is left out;
    matched as sets, not by position, so 3 removed vs 5 added still pair up."""
    d = list(difflib.unified_diff(old, new, lineterm="", n=0))[2:]  # the first two are the ---/+++ headers
    d = [x for x in d if not x.startswith("@@")]
    side = {s: {squeeze(x[1:]) for x in d if x[0] == s} for s in "-+"}
    other = {"-": "+", "+": "-"}
    keep = [x for x in d if squeeze(x[1:]) not in side[other[x[0]]]]
    return keep, sum(1 for x in d if x[0] == "-" and squeeze(x[1:]) in side["+"])


COUNT = re.compile(r"  (\S.*?)\s+\d+$")  # a row of crawl.py's "issue candidates" table


def check_types(lines):
    """The issue types a crawl output lists in its count table, in order (empty for other steps)."""
    out, on = [], False
    for x in lines:
        if x.startswith("issue candidates"):
            on = True
        elif on:
            m = COUNT.match(x)
            if not m:
                break
            out.append(m[1])
    return out


def drop_types(lines, types):
    """The output without the count rows and the detail blocks of these types."""
    out, table, block = [], False, False
    for x in lines:
        row = COUNT.match(x)
        if x.startswith("issue candidates"):
            table = True
        elif table and not row:
            table = False
        head = re.match(r"(\S.*): \d+$", x)
        if table and row and row[1] in types:
            continue
        if head and head[1] in types:
            block = True
            if out and not out[-1].strip():
                out.pop()  # the blank line before the block
            continue
        if block and x.startswith("  "):
            continue
        block = False
        out.append(x)
    return out


TOOL = re.compile(r"^tool version: (.+)$", re.M)  # an outside tool's version line (sf.py)


def tool_change(old, new):
    """'X -> Y' when a step's outside tool changed version between the runs, else None."""
    a, b = TOOL.search("\n".join(old)), TOOL.search("\n".join(new))
    return f"{a[1]} -> {b[1]}" if a and b and a[1] != b[1] else None


def changes(old_dir, d, results):
    """Per step: changed lines between the earlier and this run's full output (commands left out), and the
    check types the tool gained since: their rows are a tool change, not a site change, so they are left out.
    A step the earlier run did not have is named as new, not diffed; an outside tool's new version is named."""
    out = []
    for r in results:
        old_f = old_dir / r["raw"]
        if not old_f.exists():
            out.append((r["n"], r["title"], [], 0, [], True, None))
            continue
        old = old_f.read_text(encoding="utf-8").splitlines()
        new = (d / r["raw"]).read_text(encoding="utf-8").splitlines()
        keep = lambda ls: [x for x in ls if not x.startswith("$ ")]  # noqa: E731
        was = check_types(old)
        added = [x for x in check_types(new) if x not in was] if was else []
        out.append((r["n"], r["title"], *line_diff(keep(old), drop_types(keep(new), set(added))), added, False,
                    tool_change(old, new)))
    return out


def portable(argv, log):
    """The argv the report keeps: a file inside the repo relative to it, so the hidden line has no home path."""
    out = []
    for x in argv:
        if x.startswith("/") and Path(x).is_file():
            try:
                x = str(Path(x).resolve().relative_to(ROOT))
            except ValueError:
                log(f"warning: {x} is outside the repo; the report keeps its absolute path")
        out.append(x)
    return out


def fingerprints(argv):
    """Input files of a run (--urls, --queries) -> short sha256, so a recheck can tell they changed."""
    out = {}
    for flag, x in zip(argv, argv[1:]):
        f = Path(at_root([x])[0])
        if flag in ("--urls", "--queries") and f.is_file():
            out[flag[2:]] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    return out


def at_root(argv):
    """Relative file paths resolved from the repo root, whatever the current folder."""
    return [str(ROOT / x) if "://" not in x and not x.startswith(("-", "/")) and (ROOT / x).is_file() else x
            for x in argv]


AGENT_PART = "\n## Findings\n"
MANIFEST = "manifest.sha256"
REPORT_PART = "report.md (above ## Findings)"


def manifest(d):
    """{name: sha256} of every generated file of a run folder; the report counts only above '## Findings'."""
    out = {}
    for f in sorted(d.rglob("*")):
        rel = f.relative_to(d).as_posix()
        if f.is_file() and rel not in ("report.md", MANIFEST) and not rel.startswith("extra/"):
            out[rel] = hashlib.sha256(f.read_bytes()).hexdigest()
    rep = d / "report.md"
    text = rep.read_text(encoding="utf-8") if rep.exists() else ""
    out[REPORT_PART] = hashlib.sha256(text[:text.index(AGENT_PART)].encode()).hexdigest() \
        if AGENT_PART in text else "no '## Findings' heading"
    return out


def write_manifest(d):
    (d / MANIFEST).write_text("".join(f"{h}  {n}\n" for n, h in manifest(d).items()), encoding="utf-8")


def verify(d):
    """None: no manifest. Otherwise the list of what differs: edited, missing or added."""
    m = d / MANIFEST
    if not m.exists():
        return None
    old = dict(reversed(x.split("  ", 1)) for x in m.read_text(encoding="utf-8").splitlines() if x)
    now = manifest(d)
    return ([f"{n}" for n in old if n in now and now[n] != old[n]] + [f"{n} (missing)" for n in old if n not in now]
            + [f"{n} (added)" for n in now if n not in old])


def render(a, argv, d, today, failed, results, since=None, inputs=None, moved=(), pre_row="not run", limits="",
           earlier=None):
    run_line = {"argv": argv, **({"inputs": inputs} if inputs else {})}
    L = [f"# {TITLES[a.task]}: {host(a)}, {today}", "", f"<!-- run.py {json.dumps(run_line)} -->", "",
         "| | |", "|---|---|",
         f"| Reproduce | `python3 -I scripts/run.py {' '.join(show(x) for x in argv)}` |",
         f"| Self-tests | {'failed: ' + ', '.join(sorted(failed)) + ' (their steps are dropped)' if failed else 'all passed'} |",
         f"| Preflight | {pre_row} |",
         *([f"| Limits | {limits} |"] if limits else []),
         *(["| Owner permission | robots.txt for seo-audit not applied (--owner-permission) |"]
           if getattr(a, "owner_permission", False) else []),
         f"| Full output | `{show(d)}/` |"]
    if since:
        L.append(f"| Re-check of | `{show(since[0])}` |")
    if earlier:
        L.append(f"| Earlier report | {earlier} |")
    if moved:
        L.append(f"| Inputs | {', '.join(k + ' file' for k in moved)} changed since {since[1]} |")
    L.append("")
    for r in results:
        L += [f"## {r['n']}. {r['title']}", ""]
        if r["skip"]:
            L += [r["skip"][0].upper() + r["skip"][1:] + ".", ""]
            continue
        L += [f"- `{c}`" for c in r["shown"]]
        L += [f"- exit {', '.join(map(str, r['codes']))}; full output: `{r['raw']}`", ""]
        L += [r["summary"](r["runs"]) if r["summary"] else fence("\n".join(o for _, o in r["runs"])), ""]
    L += ["## Not checked", ""] + [f"- {x}" for x in NOT_CHECKED[a.task]] + [""]
    if since:
        L += [f"## What changed since {since[1]}", ""]
        for n, title, diff, spacing, added, fresh, tool in since[2]:
            L += [f"### {n}. {title}", ""]
            if fresh:
                L += ["New step since the earlier report (not a site change).", ""]
                continue
            L += [f"tool version changed: {tool}; a difference may come from the tool, not the site", ""] if tool else []
            L += [f"new check types (not a site change): {', '.join(added)}", ""] if added else []
            L += [fence("\n".join(diff[:60]), "diff") if diff else "No change.", ""]
            L += [f"{spacing} lines differ only in spacing", ""] if spacing else []
    L += ["## Findings", "", "<!-- One block per finding, in the format from SKILL.md. Nothing holds: write None. -->",
          "", "## Questions for the owner", "", "<!-- What only the owner can decide or knows. None: write None. -->",
          "", "## Candidates checked and dropped", "", "<!-- What looked like a finding, and why it is not. -->", ""]
    return "\n".join(L)


def execute(argv, base=ROOT / "out", today=None, runner=subprocess.run, log=lambda m: print(m, file=sys.stderr),
            pre=None):
    """pre(a) -> preflight results; default: the real checks (network)."""
    pre = pre or preflight.checks
    a, old, before = parse(at_root(argv)), None, {}
    if a.task == "verify":
        diff = verify(Path(a.report).parent)
        if diff is None:
            log(f"no {MANIFEST} next to the report (made before the integrity check)")
            return 1, None
        log("generated parts unchanged" if not diff else "edited since the run: " + ", ".join(diff))
        return (1 if diff else 0), None
    if a.task == "recheck":
        old = Path(a.report)
        m = re.search(r"<!-- run.py (\{.*\}) -->", old.read_text(encoding="utf-8"))
        if not m:
            sys.exit("not a task report: no run.py line (the final report cannot be re-checked; use a task report)")
        argv, before = json.loads(m[1])["argv"], json.loads(m[1]).get("inputs", {})
    argv = portable(argv, log)
    a = parse(at_root(argv))
    if a.task == "ai" and a.queries and not a.country:
        if not old:
            sys.exit("--queries needs --country: the market the queries are about (DE, US...). "
                     "There is no default, so a sample is never counted for the wrong market.")
        log("warning: the earlier report ran without --country; US, as then")
        argv = argv + ["--country", "US"]
        a = parse(at_root(argv))
    if getattr(a, "preflight", False):
        res, limits = pre(a)
        for t, lv, m in res:
            log(f"{lv:<8} {t}: {m}")
        log(f"preflight: {preflight.row(res)}" + (f"\nlimits: {limits}" if limits else ""))
        return (1 if any(lv == "problem" for _, lv, _ in res) else 0), None
    today = today or datetime.date.today().isoformat()
    d = new_dir(base / host(a), today, a.task + ("-recheck" if old else ""))
    failed = selftests(runner)
    log(f"self-tests: {'failed ' + ', '.join(sorted(failed)) if failed else 'all passed'}")
    if failed & {"preflight.py", "*"}:
        res, pre_row, limits = [], "not run: preflight.py failed its self-test", ""
    else:
        res, limits = pre(a)
        pre_row = preflight.row(res)
    log(f"preflight: {pre_row}")
    blk = preflight.blocked(res)
    results, bad = [], any(lv == "problem" for _, lv, _ in res)
    for i, st in enumerate(steps(a, d), 1):
        cmds, skip = st["cmds"], st["skip"]
        if not skip and st["later"]:
            cmds, skip = st["later"]()
        if not skip and failed & {st["script"], "*"}:
            skip, bad = f"dropped: {st['script']} failed its self-test", True
        if not skip and st["script"] in blk:
            skip = blk[st["script"]]
        runs, codes, shown, raw = [], [], [], []
        for c in [] if skip else cmds:
            shown.append(f"python3 -I scripts/{st['script']} " + " ".join(show(x) for x in c))
            log(f"[{i}] {shown[-1]}")
            r = runner([sys.executable, "-I", str(HERE / st["script"]), *map(str, c)],
                       cwd=ROOT, capture_output=True, text=True)
            out = (r.stdout + (f"\nstderr:\n{r.stderr}" if r.stderr.strip() else "")).replace(str(d), "<out>")
            runs.append((c, out))
            codes.append(r.returncode)
            raw += [f"$ {shown[-1]}", out.rstrip("\n"), f"exit {r.returncode}", ""]
        name = f"{i:02d}-{st['key']}.txt"
        (d / name).write_text("\n".join(raw) if raw else skip + "\n", encoding="utf-8")
        bad = bad or any(codes)
        results.append({**st, "n": i, "skip": skip, "runs": runs, "codes": codes, "shown": shown, "raw": name})
    since, inputs = None, fingerprints(argv)
    moved = [k for k in inputs if k in before and before[k] != inputs[k]]
    earlier = None
    if old:
        diff = verify(old.parent)
        earlier = f"not verified: no {MANIFEST}" if diff is None else \
            ("generated parts edited: " + ", ".join(diff)) if diff else None
        m = re.match(r"\d{4}-\d{2}-\d{2}", old.parent.name)
        since = (old, m[0] if m else old.parent.name, changes(old.parent, d, results))
    (d / "report.md").write_text(render(a, argv, d, today, failed, results, since, inputs, moved, pre_row, limits,
                                        earlier), encoding="utf-8")
    write_manifest(d)
    log(f"report: {show(d / 'report.md')}")
    return (1 if bad else 0), d


def selftest():
    c = Checks()
    ex = lambda *x, **k: execute(*x, **{"pre": lambda a: ([], ""), **k})  # noqa: E731 - no network in self-tests
    A = lambda *x: parse(list(x))  # noqa: E731
    flat = lambda st: [[str(x) for x in cmd] for cmd in st["cmds"]]  # noqa: E731
    o = Path("/o")

    sp = steps(A("speed", "https://www.ex.test/", "https://www.ex.test/b/"), o)
    c.eq("speed: psi once for all URLs, then page.py per URL", [(s["script"], flat(s)) for s in sp],
         [("psi.py", [["https://www.ex.test/", "https://www.ex.test/b/", "-r", "3", "--heavy", "10", "--save",
                       "/o/psi"]]),
          ("page.py", [["https://www.ex.test/"], ["https://www.ex.test/b/"]])])
    c.eq("host: www dropped; sc-domain and URL property",
         [host(A("speed", "https://www.Ex.test/x")), host(A("gsc", "--site", "sc-domain:ex.test")),
          host(A("gsc", "--site", "https://ex.test/"))], ["ex.test"] * 3)
    t = steps(A("tech", "--sitemap", "https://ex.test/sitemap.xml", "--limit", "50"), o)
    c.eq("tech without --template and --sf: crawl runs, the other two steps keep their place",
         [(s["key"], flat(s), s["skip"]) for s in t],
         [("crawl", [["--sitemap", "https://ex.test/sitemap.xml", "/o/crawl.csv", "--limit", "50"]], None),
          ("templates", [], "not run: no --template given"),
          ("sf", [], "not run: no --sf given (optional; needs Screaming Frog installed)")])
    t = steps(A("tech", "--sitemap", "https://www.ex.test/wp/sitemap.xml", "--sf"), o)
    c.eq("tech --sf: Screaming Frog from the home page, the same sitemap, output in the run folder",
         (flat(t[2]), t[2]["skip"]),
         ([["crawl", "https://www.ex.test/", "/o/sf", "--sitemap", "https://www.ex.test/wp/sitemap.xml"]], None))
    only = A("tech", "--site", "https://www.ex.test/x/", "--sf")
    t = steps(only, Path("/nowhere"))
    c.eq("tech --site: the address alone is enough; host and home page come from it",
         (flat(t[0]), host(only), home(only)),
         ([["--site", "https://www.ex.test/x/", "/nowhere/crawl.csv"]], "ex.test", "https://www.ex.test/"))
    with tempfile.TemporaryDirectory() as tmp:
        got, t = [], steps(only, Path(tmp))
        for line in ("page list: sitemap https://www.ex.test/s.xml (named in robots.txt)", "page list: links on x, one",
                     "page list: sitemap https://www.ex.test/s.xml + https://www.ex.test/t.xml (named in robots.txt)"):
            (Path(tmp) / "01-crawl.txt").write_text(f"$ x\n{line}\n5 pages\n", encoding="utf-8")
            cmds, skip = t[2]["later"]()
            got.append(([str(x) for x in cmds[0]][3:], skip))
        c.eq("tech --site --sf: Screaming Frog gets the sitemap crawl.py found; none found, or several: no --sitemap",
             got, [(["--sitemap", "https://www.ex.test/s.xml"], None), ([], None), ([], None)])
    try:
        with contextlib.redirect_stderr(io.StringIO()) as err:
            A("tech", "--site", "ex.test")
    except SystemExit:
        pass
    c.eq("tech --site without http(s)://: a message, no run", "a full address, with https:// or http://" in err.getvalue(), True)
    g = steps(A("gsc", "--site", "sc-domain:ex.test"), o)
    c.eq("gsc: by page, by query, opportunities, query words against title and H1", [flat(s)[0][2:] for s in g],
         [["perf", "--by", "page"], ["perf", "--by", "query"], ["opportunities"], ["words"]])
    own = "--owner-permission"
    c.eq("gsc --owner-permission: only the step that opens pages gets the flag",
         [flat(s)[0][2:] for s in steps(A("gsc", "--site", "sc-domain:ex.test", own), o)],
         [["perf", "--by", "page"], ["perf", "--by", "query"], ["opportunities"], ["words", own]])
    with_own = [steps(A("speed", "https://ex.test/", own), o),
                steps(A("tech", "--sitemap", "https://ex.test/s.xml", "--sf", own), o),
                steps(A("ai", "https://ex.test/", "--queries", "q.txt", "--country", "DE", own), o)]
    passed = lambda tasks: sorted(s["script"] for st in tasks for s in st  # noqa: E731
                                  if any(own in map(str, cmd) for cmd in s["cmds"]))
    c.eq("--owner-permission: passed to page.py, crawl.py and ai_access.py only; without it: to none",
         (passed(with_own), passed([sp, steps(A("tech", "--sitemap", "https://ex.test/s.xml", "--sf"), o)])),
         (["ai_access.py", "crawl.py", "page.py"], []))
    na = steps(A("ai", "https://ex.test/"), o)
    c.eq("ai without --queries: both AI-search steps keep their place", [s["skip"] for s in na],
         [None, "not run: no --queries given", "not run: no --queries given"])

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        ai = steps(A("ai", "https://www.ex.test/", "--queries", "q.txt", "--name", "Ex", "--country", "US"), t)
        c.eq("ai: target from the URL, cap passed on", flat(ai[1])[0],
             ["q.txt", f"{t}/ai", "--target", "ex.test", "--country", "US", "--runs", "3", "--max-usd", "2",
              "--name", "Ex"])
        c.eq("forced pass before any results", ai[2]["later"](), ([], "not run: the previous step wrote no results"))
        (t / "ai").mkdir()
        rows = "n,query,searched\n1,alpha,True\n2,beta,False\n3,gamma,\n4,delta,False\n"
        (t / "ai" / "results.csv").write_text(rows, encoding="utf-8")
        cmds, skip = ai[2]["later"]()
        c.eq("forced pass: only queries answered from memory (not errors)",
             ((t / "no-search-queries.txt").read_text(), [str(x) for x in cmds[0]][:3], skip),
             ("beta\ndelta\n", [f"{t}/no-search-queries.txt", f"{t}/ai-forced", "--force-search"], None))
        (t / "ai" / "results.csv").write_text("n,query,searched\n1,alpha,True\n", encoding="utf-8")
        c.eq("forced pass not needed", ai[2]["later"](), ([], "not needed: the model searched for every query"))
        (t / "ai" / "results.csv").write_text(
            "n,query,searched,cited,cited_urls,consulted_only,named,n_cited,cited_domains,usd,error\n"
            "1,a | b,True,False,,https://ex.test/x,False,2,o.test p.test,0.04,\n"
            "2,c,,,,,,,,,HTTP 500\n", encoding="utf-8")
        c.eq("citations table, an earlier report (one row per query, no consulted column): still readable",
             citations_summary([(["q.txt", t / "ai"], "[1] ...\n")]).splitlines()[2:],
             ["| 1 | a \\| b | 1 of 1 | 0 of 1 | - | https://ex.test/x | 0 of 1 | o.test 1, p.test 1 |",
              "| 2 | c | error: HTTP 500 | - | - | - | - | - |", "", "total $0.040"])
        h = "n,run,query,searched,cited,cited_urls,consulted,consulted_only,named,n_cited,cited_domains,usd,error\n"
        (t / "ai" / "results.csv").write_text(
            h + "1,1,once,True,True,https://ex.test/a,True,,False,2,ex.test o.test,0.03,\n"
                "1,2,once,False,False,,False,,False,0,,0.01,\n"
                "1,3,once,True,False,,True,https://ex.test/b,True,1,o.test,0.03,\n"
                "2,1,never,False,False,,False,,False,0,,0.01,\n"
                "2,2,never,,,,,,,,,,HTTP 500\n"
                "2,3,never,False,False,,False,,False,0,,0.01,\n"
                "3,1,broken,,,,,,,,,,timeout\n", encoding="utf-8")
        cmds, skip = ai[2]["later"]()
        c.eq("3 runs: forced only where no answered run searched (1 of 3 searched -> no; only errors -> no)",
             ((t / "no-search-queries.txt").read_text(), skip), ("never\n", None))
        # by hand: query 1 answered 3, searched 2, cited 1, consulted 2, named 1; o.test in 2 runs, ex.test in 1;
        # query 2 answered 2 of 3 (one error); query 3 only an error; total 0.03+0.01+0.03+0.01+0.01 = 0.09
        c.eq("citations table with 3 runs: shares over the answered runs, domains with counts, cost from the rows",
             citations_summary([(["q.txt", t / "ai"], "[1] 'once': ...\n5 of 9 runs answered (3 queries x 3)\n")]
                               ).splitlines()[2:],
             ["| 1 | once | 2 of 3 | 1 of 3 | 2 of 3 | https://ex.test/b | 1 of 3 | o.test 2, ex.test 1 |",
              "| 2 | never | 0 of 2; error: HTTP 500 | 0 of 2 | 0 of 2 | - | 0 of 2 | - |",
              "| 3 | broken | error: timeout | - | - | - | - | - |", "",
              "5 of 9 runs answered (3 queries x 3)", "total $0.090"])

    class R:
        def __init__(self, code, out, err=""):
            self.returncode, self.stdout, self.stderr = code, out, err

    def fake(n, fail=""):
        def runner(cmd, **kw):
            name = Path(cmd[2]).name
            if name == "selftest_all.py":
                lines = [f"{'FAIL' if s == fail else 'ok  '} {s:<20} selftest" for s in ("page.py", "psi.py", "gsc.py")]
                return R(1 if fail else 0, "\n".join(lines + ["FAIL title", "     got: 1"]) + "\n")
            if name == "page.py":
                return R(0, page_json)
            return R(0, "striking distance: 0\n" if "opportunities" in cmd else f"clicks {n}\n")
        return runner

    import page  # noqa: E402
    r = page.analyse((FIXTURES / "page.html").read_text(encoding="utf-8"))
    r.pop("_links")
    page_json = json.dumps(r)
    quiet = lambda m: None  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        code, d = ex(["speed", "https://ex.test/"], t, "2026-12-04", fake(1, fail="psi.py"), quiet)
        rep = (d / "report.md").read_text()
        c.eq("failed self-test: its step dropped, the rest runs, exit 1",
             (code, d.name, [x for x in rep.splitlines() if x.startswith("#")]),
             (1, "2026-12-04-speed", ["# Speed: ex.test, 2026-12-04",
                                      "## 1. Real users (CrUX p75), lab median of 3 runs, heaviest files",
                                      "## 2. What the HTML loads", "## Not checked", "## Findings",
                                      "## Questions for the owner", "## Candidates checked and dropped"]))
        c.eq("dropped step says why; checks output 'FAIL title' is not a script",
             ("Dropped: psi.py failed its self-test." in rep, "| Self-tests | failed: psi.py (their" in rep),
             (True, True))
        # fixture page.html by hand: /block.js; /a.css + fonts css (print.css excluded); 1 preconnect; 0 preload;
        # 3 img: hero (lazy, no size), a (sized), b (lazy, no size)
        c.eq("page table row, counted by hand", "| / | 1 | 2 | 1 | 0 | 3 | 2 | yes | 2 |" in rep, True)
        distinct = {"blocking_head_scripts": ["/j"], "render_blocking_css": ["/c1", "/c2"], "preconnects": 3,
                    "preloads": ["/p"] * 4, "img_total": 5, "img_lazy": 6, "first_img_lazy": False,
                    "img_without_dimensions": 7}
        c.eq("page table: a page robots.txt disallows shows page.py's line, not 'no data' and not a traceback",
             page_summary([(["https://x.test/private/", "--owner-permission"],
                            "not fetched: robots.txt disallows seo-audit https://x.test/private/\n")]).splitlines()[2:],
             ["| /private/ | not fetched |  |  |  |  |  |  |  |", "", "Not fetched:", "",
              "- not fetched: robots.txt disallows seo-audit https://x.test/private/"])
        c.eq("page table: every column from its own field",
             page_summary([(["https://x.test/p/"], json.dumps(distinct))]).splitlines()[2],
             "| /p/ | 1 | 2 | 3 | 4 | 5 | 6 | no | 7 |")

        _, d1 = ex(["gsc", "--site", "sc-domain:ex.test"], t, "2026-12-04", fake(4), quiet)
        _, d2 = ex(["gsc", "--site", "sc-domain:ex.test"], t, "2026-12-05", fake(17), quiet)
        mask = lambda p: re.sub(r"\d+", "#", (p / "report.md").read_text())  # noqa: E731
        c.eq("same task, same inputs, other numbers: the same report with numbers masked", mask(d1), mask(d2))
        _, d3 = ex(["recheck", str(d1 / "report.md")], t, "2026-12-06", fake(7), quiet)
        rep = (d3 / "report.md").read_text()
        part = rep[rep.index("## What changed"):rep.index("## Findings")]
        c.eq("recheck: same inputs, changed lines per step, unchanged step says so",
             (d3.name, part.count("-clicks 4\n+clicks 7"), part.count("No change."),
              "## What changed since 2026-12-04" in part, "| Re-check of |" in rep),
             ("2026-12-06-gsc-recheck", 3, 1, True, True))
        _, d4 = ex(["gsc", "--site", "sc-domain:ex.test"], t, "2026-12-04", fake(4), quiet)
        c.eq("second run on one day gets its own folder", d4.name, "2026-12-04-gsc-2")

        c.eq("manifest: an untouched run folder verifies clean", verify(d4), [])
        r4 = d4 / "report.md"
        r4.write_text(r4.read_text() + "### A finding\nSeen: x\n", encoding="utf-8")
        (d4 / "extra").mkdir()
        (d4 / "extra" / "inspect.txt").write_text("deeper\n", encoding="utf-8")
        c.eq("manifest: text under '## Findings' and a file in extra/ are not edits", verify(d4), [])
        f1 = d4 / "01-pages.txt"
        f1.write_text(f1.read_text().replace("4", "40"), encoding="utf-8")
        r4.write_text(r4.read_text().replace("| Self-tests |", "| Self-tests | (edited)"), encoding="utf-8")
        (d4 / "note.txt").write_text("x\n", encoding="utf-8")
        logs = []
        code_v, _ = ex(["verify", str(r4)], t, "2026-12-04", fake(4), logs.append)
        c.eq("verify: a number changed in a step file, the table above Findings edited, a file added; exit 1",
             (code_v, logs[-1]),
             (1, "edited since the run: 01-pages.txt, report.md (above ## Findings), note.txt (added)"))
        _, d4r = ex(["recheck", str(r4)], t, "2026-12-05", fake(4), quiet)
        c.eq("recheck of an edited report: a header row lists what was edited",
             "| Earlier report | generated parts edited: 01-pages.txt, report.md (above ## Findings), note.txt (added) |"
             in (d4r / "report.md").read_text(), True)
        (d1 / MANIFEST).unlink()
        _, d1r = ex(["recheck", str(d1 / "report.md")], t, "2026-12-05", fake(4), quiet)
        c.eq("recheck of a report without a manifest: says it is not verified; a clean one: no row",
             ("| Earlier report | not verified: no manifest.sha256 |" in (d1r / "report.md").read_text(),
              "| Earlier report |" in (d3 / "report.md").read_text()), (True, False))

        bad_key = lambda a: ([("site", "ok", "x"), ("PSI", "problem", "no PageSpeed Insights key")],  # noqa: E731
                             "PSI plan 3 (limit ≈25,000/day, used: unknown)")
        code, d9 = ex(["speed", "https://ex.test/"], t, "2026-12-09", fake(1), quiet, pre=bad_key)
        rep = (d9 / "report.md").read_text()
        c.eq("preflight problem: its step stays with the reason, the rest runs, exit 1",
             (code, "| Preflight | 1 problem: PSI: no PageSpeed Insights key |" in rep,
              "Not run: preflight: PSI: no PageSpeed Insights key." in rep, "| / | 1 | 2 |" in rep,
              "| Limits | PSI plan 3 (limit ≈25,000/day, used: unknown) |" in rep),
             (1, True, True, True, True))
        before = sorted(x.name for x in (t / "ex.test").iterdir())
        code, none = ex(["speed", "https://ex.test/", "--preflight"], t, "2026-12-09", fake(1), quiet, pre=bad_key)
        c.eq("--preflight: only the checks, no output folder, exit 1 on a problem",
             (code, none, sorted(x.name for x in (t / "ex.test").iterdir()) == before), (1, None, True))

        def text(out):
            def runner(cmd, **kw):
                return fake(0)(cmd) if Path(cmd[2]).name == "selftest_all.py" else R(0, out)
            return runner
        narrow, wide = "page  pos\n----  ---\n/uk/  4.5\n", "page   pos\n----  ----\n/uk/   4.5\n"
        _, d5 = ex(["gsc", "--site", "sc-domain:ex.test"], t, "2026-12-07", text(narrow), quiet)
        _, d6 = ex(["recheck", str(d5 / "report.md")], t, "2026-12-08", text(wide), quiet)
        rep = (d6 / "report.md").read_text()
        part = rep[rep.index("## What changed"):rep.index("## Findings")]
        c.eq("recheck: a wider column with the same numbers is no change, plus a spacing line",
             (part.count("No change."), part.count("3 lines differ only in spacing")), (4, 4))
    c.eq("diff: a widened table rule is spacing only, not a lost line",
         line_diff(["page  pos", "----  ---"], ["page  pos", "----  ----"]), ([], 1))
    c.eq("diff: a real change next to a width change stays as one pair",
         line_diff(["x  y", "clicks 4"], ["x   y", "clicks 7"]), (["-clicks 4", "+clicks 7"], 1))
    c.eq("diff: a removed line starting with two dashes is kept", line_diff(["-- note", "a"], ["a"]), (["--- note"], 0))
    c.eq("diff: matched as sets, 3 removed vs 5 added, 2 differ only in spacing",
         line_diff(["a  1", "b  2", "gone"], ["n1", "a 1", "n2", "b   2", "n3"]),
         (["-gone", "+n1", "+n2", "+n3"], 2))

    (ROOT / "out").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "out") as inside, tempfile.TemporaryDirectory() as tmp:
        t, q = Path(tmp), Path(inside) / "q.txt"
        q.write_text("alpha\n", encoding="utf-8")
        seen = []

        def files(cmd, **kw):
            if Path(cmd[2]).name == "ai_citations.py":
                seen.append((Path(kw["cwd"]) / cmd[3]).is_file())
            return fake(0)(cmd, **kw)
        _, d7 = ex(["ai", "https://ex.test/", "--queries", str(q), "--country", "DE"], t, "2026-12-07", files, quiet)
        line = re.search(r"<!-- run.py .* -->", (d7 / "report.md").read_text())[0]
        here = Path.cwd()
        try:
            os.chdir(t)
            ex(["recheck", str(d7 / "report.md")], t, "2026-12-08", files, quiet)
        finally:
            os.chdir(here)
        same = (t / d7.parent.name / "2026-12-08-ai-recheck" / "report.md").read_text()
        q.write_text("alpha\nbeta\n", encoding="utf-8")
        _, d8 = ex(["recheck", str(d7 / "report.md")], t, "2026-12-09", files, quiet)
        c.eq("queries file edited between runs: the recheck header says so; unchanged file: no such row",
             ("| Inputs |" in same, "| Inputs | queries file changed since 2026-12-07 |" in (d8 / "report.md").read_text(),
              '"inputs": {"queries": "' in line), (False, True, True))
        c.eq("queries file inside the repo: relative in the hidden line, found by a recheck from another folder",
             (str(ROOT) in line, f'"{q.relative_to(ROOT)}"' in line, seen), (False, True, [True, True, True]))
        try:
            ex(["ai", "https://ex.test/", "--queries", str(q)], t, "2026-12-07", files, quiet)
            msg = None
        except SystemExit as e:
            msg = str(e.code)
        c.eq("--queries without --country: stops before any request", msg.startswith("--queries needs --country"), True)
        oldrun = t / "ex.test" / "2026-11-30-ai"
        oldrun.mkdir()
        (oldrun / "report.md").write_text(
            f'<!-- run.py {json.dumps({"argv": ["ai", "https://ex.test/", "--queries", str(q)]})} -->\n',
            encoding="utf-8")
        logs = []
        _, dold = ex(["recheck", str(oldrun / "report.md")], t, "2026-12-08", files, logs.append)
        c.eq("recheck of a report made without --country: a warning, US as then, written into the new line",
             (any("without --country" in x for x in logs),
              '"--country", "US"' in (dold / "report.md").read_text()), (True, True))
        bare = t / "final.md"
        bare.write_text("# Audit\n", encoding="utf-8")
        try:
            ex(["recheck", str(bare)], t, "2026-12-08", files, quiet)
            msg = None
        except SystemExit as e:
            msg = str(e.code)
        c.eq("recheck of a report without the run.py line: a message, no traceback",
             msg, "not a task report: no run.py line (the final report cannot be re-checked; use a task report)")

        # crawl.py gained two issue types: in a recheck they are a tool change, not a site change
        types10 = ["not 200", "redirected", "noindex", "canonical points elsewhere", "no canonical", "duplicate title",
                   "no meta description", "h1 count is not 1", "article without dateModified", "broken JSON-LD"]
        table = lambda counts: "\n".join(f"  {k:<30} {v}" for k, v in counts.items())  # noqa: E731
        head = "12 pages -> <out>/crawl.csv\n\nissue candidates (pages):\n"
        argv = ["tech", "--sitemap", "https://ex.test/s.xml"]
        oldtech = t / "ex.test" / "2026-12-04-tech"
        oldtech.mkdir()
        (oldtech / "report.md").write_text(f'<!-- run.py {json.dumps({"argv": argv})} -->\n', encoding="utf-8")
        (oldtech / "01-crawl.txt").write_text(
            f"$ python3 -I scripts/crawl.py x\n{head}{table({k: 0 for k in types10})}\nexit 0\n", encoding="utf-8")
        (oldtech / "02-templates.txt").write_text("not run: no --template given\n", encoding="utf-8")
        counts = {**{k: 0 for k in types10}, "noindex": 1, "soft 404": 0, "blocked by robots.txt": 2}
        newout = (f"{head}{table(counts)}\n\nnoindex: 1\n  https://ex.test/a/\n\n"
                  "blocked by robots.txt: 2\n  https://ex.test/b/\n  https://ex.test/c/\n")

        def tech(cmd, **kw):
            return R(0, newout) if Path(cmd[2]).name == "crawl.py" else fake(1)(cmd)

        _, dt = ex(["recheck", str(oldtech / "report.md")], t, "2026-12-08", tech, quiet)
        rep = (dt / "report.md").read_text()
        changed = rep.split("### 1.")[1].split("### 2.")[0]
        c.eq("recheck after new check types: named once as not a site change; only the real change in the diff",
             ("new check types (not a site change): soft 404, blocked by robots.txt" in changed,
              [x for x in changed.splitlines() if x[:1] in "+-" and x.strip()]),
             (True, ["-  noindex                        0", "+  noindex                        1",
                     "+", "+noindex: 1", "+  https://ex.test/a/"]))
        c.eq("recheck of a report made before the sf step: named as new, not diffed",
             rep.split("### 3.")[1].split("##")[0].strip().splitlines()[1:],
             ["", "New step since the earlier report (not a site change)."])

        sfargv = ["tech", "--sitemap", "https://ex.test/s.xml", "--sf"]
        oldsf = t / "ex.test" / "2026-12-05-tech"
        oldsf.mkdir()
        (oldsf / "report.md").write_text(f'<!-- run.py {json.dumps({"argv": sfargv})} -->\n', encoding="utf-8")
        for name, body in (("01-crawl.txt", "12 pages\n"), ("02-templates.txt", "not run: no --template given\n")):
            (oldsf / name).write_text(body, encoding="utf-8")
        sfout = "tool version: Screaming Frog SEO Spider {}\nfound by following links:\n  internal 4xx/5xx  {}\n"
        (oldsf / "03-sf.txt").write_text("$ x\n" + sfout.format("25.1", 0) + "exit 0\n", encoding="utf-8")

        def sfrun(v):
            def runner(cmd, **kw):
                name = Path(cmd[2]).name
                return R(0, sfout.format(v, 1)) if name == "sf.py" else \
                    R(0, "12 pages\n") if name == "crawl.py" else fake(1)(cmd)
            return runner
        part = lambda d: (d / "report.md").read_text().split("### 3.")[1].split("## Findings")[0]  # noqa: E731
        _, dv = ex(["recheck", str(oldsf / "report.md")], t, "2026-12-08", sfrun("26.0"), quiet)
        _, ds = ex(["recheck", str(oldsf / "report.md")], t, "2026-12-09", sfrun("25.1"), quiet)
        c.eq("recheck: Screaming Frog's new version named above the diff; the same version: no such line",
             ("tool version changed: Screaming Frog SEO Spider 25.1 -> Screaming Frog SEO Spider 26.0; "
              "a difference may come from the tool, not the site" in part(dv), "tool version changed" in part(ds),
              "+  internal 4xx/5xx  1" in part(ds)), (True, False, True))

        # crawl.py gained "not fetched (robots.txt disallows seo-audit)": in a recheck, a tool change
        types12 = types10 + ["soft 404", "blocked by robots.txt"]
        nf = "not fetched (robots.txt disallows seo-audit)"
        old12 = t / "ex.test" / "2026-12-09-tech"
        old12.mkdir()
        (old12 / "report.md").write_text(f'<!-- run.py {json.dumps({"argv": argv})} -->\n', encoding="utf-8")
        (old12 / "01-crawl.txt").write_text(
            f"$ python3 -I scripts/crawl.py x\n{head}{table({k: 0 for k in types12})}\nexit 0\n", encoding="utf-8")
        out13 = f"{head}{table({**{k: 0 for k in types12}, nf: 1})}\n\n{nf}: 1\n  https://ex.test/private/\n"

        def tech13(cmd, **kw):
            return R(0, out13) if Path(cmd[2]).name == "crawl.py" else fake(1)(cmd)
        _, d13 = ex(["recheck", str(old12 / "report.md")], t, "2026-12-10", tech13, quiet)
        changed = (d13 / "report.md").read_text().split("### 1.")[1].split("### 2.")[0]
        c.eq("recheck after the robots.txt rule: the new type named as a tool change, its rows left out of the diff",
             (f"new check types (not a site change): {nf}" in changed, "No change." in changed), (True, True))

        # crawl.py gained four hreflang types: the same rule
        import crawl
        types13, all_types = types12 + [nf], list(crawl.summary([], every=True))
        lang = [k for k in all_types if k.startswith("hreflang: ")]
        old13 = t / "ex.test" / "2026-12-12-tech"
        old13.mkdir()
        (old13 / "report.md").write_text(f'<!-- run.py {json.dumps({"argv": argv})} -->\n', encoding="utf-8")
        (old13 / "01-crawl.txt").write_text(
            f"$ python3 -I scripts/crawl.py x\n{head}{table({k: 0 for k in types13})}\nexit 0\n", encoding="utf-8")
        out17 = (f"{head}{table({**{k: 0 for k in types13 + lang}, lang[0]: 1})}\n\n{lang[0]}: 1\n"
                 "  https://ex.test/uk/ -> https://ex.test/en/ (en)\n") if lang else ""

        def tech17(cmd, **kw):
            return R(0, out17) if Path(cmd[2]).name == "crawl.py" else fake(1)(cmd)
        _, d17 = ex(["recheck", str(old13 / "report.md")], t, "2026-12-13", tech17, quiet)
        changed = (d17 / "report.md").read_text().split("### 1.")[1].split("### 2.")[0]
        c.eq("recheck of a report made before the hreflang types: all four named as a tool change, no site change",
             (len(lang), f"new check types (not a site change): {', '.join(lang)}" in changed, "No change." in changed),
             (4, True, True))

        # crawl.py gained the link check: its count, its pages and the line about addresses outside the list
        nl = "no link from another listed page"
        types17 = types13 + lang
        old17 = t / "ex.test" / "2026-12-20-tech"
        old17.mkdir()
        (old17 / "report.md").write_text(f'<!-- run.py {json.dumps({"argv": argv})} -->\n', encoding="utf-8")
        (old17 / "01-crawl.txt").write_text(
            f"$ python3 -I scripts/crawl.py x\n{head}{table({k: 0 for k in types17})}\nexit 0\n", encoding="utf-8")
        out18 = (f"{head}{table({**{k: 0 for k in types17}, nl: 1})}\n\n{nl}: 1\n  https://ex.test/alone/\n"
                 "  linked addresses outside the list, whose own links are not seen: 0\n")

        def tech18(cmd, **kw):
            return R(0, out18) if Path(cmd[2]).name == "crawl.py" else fake(1)(cmd)
        _, d18 = ex(["recheck", str(old17 / "report.md")], t, "2026-12-21", tech18, quiet)
        changed = (d18 / "report.md").read_text().split("### 1.")[1].split("### 2.")[0]
        c.eq("recheck of a report made before the link check: the new type named as a tool change, no site change",
             (all_types[-1], f"new check types (not a site change): {nl}" in changed, "No change." in changed),
             (nl, True, True))

        cmds = []

        def seen_cmds(cmd, **kw):
            cmds.append([str(x) for x in cmd[3:]])
            return fake(1)(cmd)
        _, dw = ex(["tech", "--sitemap", "https://ex.test/s.xml", "--owner-permission"], t, "2026-12-10", seen_cmds,
                   quiet)
        cmds.clear()
        _, dwr = ex(["recheck", str(dw / "report.md")], t, "2026-12-11", seen_cmds, quiet)
        row = "| Owner permission | robots.txt for seo-audit not applied (--owner-permission) |"
        c.eq("--owner-permission: one header row; a recheck repeats the flag from the saved argv",
             (row in (dw / "report.md").read_text(), row in (dwr / "report.md").read_text(),
              [x for x in cmds if x and x[0] == "--sitemap"]),
             (True, True, [["--sitemap", "https://ex.test/s.xml", f"{dwr}/crawl.csv", "--owner-permission"]]))
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    a = [str(Path(x).resolve()) if "://" not in x and not x.startswith("-") and Path(x).is_file() else x for x in a]
    sys.exit(execute(a)[0])
