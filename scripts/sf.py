#!/usr/bin/env python3
"""What following links finds, from a Screaming Frog SEO Spider crawl: a separate source, not mixed with crawl.py.

  sf.py crawl   <start-url> <out-dir> [--sitemap <url>]   run Screaming Frog without a window, then summary
  sf.py summary <export-dir> [--sitemap <url>]            an export made earlier (also by hand in the app)
  sf.py --selftest

Screaming Frog follows links from the start page, so it finds what a sitemap-based crawl cannot:
internal addresses that answer 4xx/5xx (and which pages link to them), internal redirects and chains,
addresses blocked by robots.txt, indexable pages that the sitemap leaves out.
Only these. Titles, H1, words, readability, duplicates are not taken: crawl.py has its own, and a counted
field can change between Screaming Frog versions while the site stays the same.

Reads `internal_all.csv` (Internal:All) and, if there, `all_outlinks.csv` (Links:All Outlinks) by column name.
A missing column stops with its name and the tool version (exit 2): an update changed the export,
so numbers are not shown empty. `sf.log` (the app's log of the run) gives the version line.

The free version cannot be slowed down and stops at 500 URLs: the output says when the limit is reached,
and warns about 403/429/503 answers (the site may have refused the crawl; check those by hand).
Launcher: $SEO_AUDIT_SF, else `screamingfrogseospider` on PATH.
"""
import argparse
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, Checks, Fetcher  # noqa: E402

INTERNAL, OUTLINKS, LOG = "internal_all.csv", "all_outlinks.csv", "sf.log"
NEED_INTERNAL = ["Address", "Content Type", "Status Code", "Status", "Indexability", "Indexability Status",
                 "Inlinks", "Redirect URL"]
NEED_OUTLINKS = ["Type", "Source", "Destination"]
FREE_LIMIT = 500
REFUSED = {"403", "429", "503"}
SHOW = 30  # addresses listed per type; the rest are in the export
VERSION = re.compile(r"Running: (Screaming Frog SEO Spider \S+)")
TYPES = ["internal 4xx/5xx", "internal redirects (3xx)", "redirect chains or loops (2+ hops)",
         "blocked by robots.txt", "indexable HTML not in the sitemap"]


class ExportChanged(Exception):
    pass


def version(folder):
    log = Path(folder) / LOG
    if log.is_file():
        m = VERSION.search(log.read_text(encoding="utf-8", errors="replace"))
        if m:
            return m[1]
    return "unknown (no Running: line in sf.log)"


def read(path, need, ver):
    with open(path, encoding="utf-8-sig", newline="") as f:
        r = csv.DictReader(f)
        missing = [c for c in need if c not in (r.fieldnames or [])]
        if missing:
            raise ExportChanged(f"{Path(path).name}: no column {', '.join(repr(c) for c in missing)} "
                                f"({ver}). The export format changed; update NEED_* in sf.py.")
        return list(r)


def key(u):
    s = urlsplit(u)
    return (s.scheme.lower(), s.netloc.lower(), s.path, s.query)


def is_html(r):
    return r["Content Type"].split(";")[0].strip().lower() in ("text/html", "application/xhtml+xml")


def hops(start, by_addr):
    """Redirect hops from start while the target is an internal 3xx; (n, path, loop)."""
    path, cur = [start], start
    while True:
        nxt = by_addr[cur]["Redirect URL"].strip()
        if not nxt:
            return len(path) - 1, path, False
        if nxt in path:
            return len(path), path + [nxt], True
        path.append(nxt)
        if nxt not in by_addr or not by_addr[nxt]["Status Code"].startswith("3"):
            return len(path) - 1, path, False
        cur = nxt


def analyse(rows, links=None, sitemap=None):
    """-> dict of counts and per-type details. links: outlink rows or None; sitemap: set of URLs or None."""
    by_addr = {r["Address"]: r for r in rows}
    site = {urlsplit(r["Address"]).netloc.lower() for r in rows}
    sources = {}
    for x in links or []:
        if x["Type"] == "Hyperlink" and urlsplit(x["Source"]).netloc.lower() in site:
            sources.setdefault(x["Destination"], set()).add(x["Source"])
    code = lambda r: r["Status Code"].strip()  # noqa: E731
    blocked = lambda r: "blocked by robots.txt" in (r["Status"] + " " + r["Indexability Status"]).lower()  # noqa: E731
    out = {t: [] for t in TYPES}
    for r in rows:
        a, c = r["Address"], code(r)
        if c[:1] in "45":
            out[TYPES[0]].append((c, a, ""))
        if c[:1] == "3":
            out[TYPES[1]].append((c, a, "-> " + r["Redirect URL"].strip()))
            n, path, loop = hops(a, by_addr)
            if n >= 2 or loop:
                out[TYPES[2]].append((c, a, ("loop: " if loop else f"{n} hops: ") + " -> ".join(path[1:])))
        if blocked(r):
            out[TYPES[3]].append(("", a, ""))
        if sitemap is not None and c == "200" and is_html(r) and r["Indexability"] == "Indexable" \
                and key(a) not in {key(u) for u in sitemap}:
            out[TYPES[4]].append((c, a, ""))
    for t in TYPES[:2]:
        out[t] = [(c, a, (note + "  " if note else "") + linked(a, by_addr, sources, links is not None))
                  for c, a, note in out[t]]
    no_resp = sum(1 for r in rows if code(r) in ("", "0"))
    html = sum(1 for r in rows if is_html(r) and code(r) not in ("", "0"))
    return {"rows": len(rows), "html": html, "other": len(rows) - html - no_resp, "no_response": no_resp,
            "codes": Counter(code(r) or "0" for r in rows),
            "refused": sum(1 for r in rows if code(r) in REFUSED), "found": out}


def linked(a, by_addr, sources, have_links):
    n = by_addr[a]["Inlinks"].strip() or "0"
    if not have_links:
        return f"inlinks {n}"
    src = sorted(sources.get(a, ()))
    more = f" +{len(src) - 3} more" if len(src) > 3 else ""
    return f"linked from {len(src)} page{'' if len(src) == 1 else 's'}" + (": " + ", ".join(src[:3]) + more if src else "")


def report(res, ver, sitemap_note):
    codes = ", ".join(f"{k}: {v}" for k, v in sorted(res["codes"].items(), key=lambda kv: int(kv[0] or 0)))
    lim = (f"reached: {res['rows']} rows. The site has more addresses; those past the limit are not checked"
           if res["rows"] >= FREE_LIMIT else f"not reached ({res['rows']} of {FREE_LIMIT} rows)")
    L = [f"tool version: {ver}",
         f"export: {res['rows']} rows: {res['html']} HTML, {res['other']} other files, "
         f"{res['no_response']} without a response",
         f"status codes: {codes}",
         f"free-version limit of {FREE_LIMIT} URLs: {lim}",
         f"answers 403/429/503: {res['refused']}",
         f"sitemap: {sitemap_note}"]
    if res["refused"]:
        L.append("warning: the site may have refused the crawl (the free version's speed cannot be set). "
                 "Open these addresses by hand before calling them broken.")
    L += ["", "found by following links:"]
    for t in TYPES:
        n = "not checked: no --sitemap" if t == TYPES[4] and sitemap_note.startswith("not given") \
            else len(res["found"][t])
        L.append(f"  {t:<36} {n}")
    for t in TYPES:
        items = res["found"][t]
        if not items:
            continue
        L += ["", f"{t}: {len(items)}"]
        L += ["  " + "  ".join(x for x in (c, a, note) if x) for c, a, note in items[:SHOW]]
        L += [f"  ... {len(items) - SHOW} more in {INTERNAL}"] if len(items) > SHOW else []
    return "\n".join(L)


def summary(folder, sitemap_urls=None, sitemap_note="not given"):
    folder, ver = Path(folder), version(folder)
    rows = read(folder / INTERNAL, NEED_INTERNAL, ver)
    links = read(folder / OUTLINKS, NEED_OUTLINKS, ver) if (folder / OUTLINKS).is_file() else None
    return report(analyse(rows, links, sitemap_urls), ver, sitemap_note)


def launcher():
    return os.environ.get("SEO_AUDIT_SF") or shutil.which("screamingfrogseospider")


def crawl_cmd(exe, start, out):
    return [exe, "--headless", "--crawl", start, "--output-folder", str(out), "--overwrite",
            "--export-format", "csv", "--export-tabs", "Internal:All", "--bulk-export", "Links:All Outlinks"]


def load_sitemap(url):
    from crawl import sitemap_urls
    urls = sitemap_urls(url, Fetcher(delay=1.0))
    return set(urls), f"{len(urls)} pages ({url})"


def selftest():
    c = Checks()
    fx = FIXTURES / "sf"
    c.eq("version from the app's log", version(fx), "Screaming Frog SEO Spider 25.1")
    with tempfile.TemporaryDirectory() as tmp:
        c.eq("no log: version unknown, said so", version(tmp), "unknown (no Running: line in sf.log)")
    ver = version(fx)
    rows, links = read(fx / INTERNAL, NEED_INTERNAL, ver), read(fx / OUTLINKS, NEED_OUTLINKS, ver)
    res = analyse(rows, links, {"https://e.test/", "https://e.test/a/"})
    # by hand, from the fixture: 13 rows; HTML with a response 11; logo.png 1 other; /private/ no response
    c.eq("rows: HTML, other files, without a response", (res["rows"], res["html"], res["other"], res["no_response"]),
         (13, 11, 1, 1))
    c.eq("status codes", dict(res["codes"]), {"200": 5, "301": 4, "302": 1, "404": 1, "503": 1, "0": 1})
    f = res["found"]
    c.eq("4xx/5xx with the pages that link to them (Hyperlink only, a duplicate link counted once)",
         f[TYPES[0]], [("404", "https://e.test/old/", "linked from 2 pages: https://e.test/, https://e.test/a/"),
                       ("503", "https://e.test/busy/", "linked from 0 pages")])
    c.eq("redirects: all 3xx with the target", [(x[0], x[1]) for x in f[TYPES[1]]],
         [("301", "https://e.test/r1"), ("301", "https://e.test/r2"), ("302", "https://e.test/r3"),
          ("301", "https://e.test/l1"), ("301", "https://e.test/l2")])
    c.eq("chain r1 -> r2 -> /a/ is 2 hops; one hop is not a chain; a loop ends and is named",
         [(x[1], x[2]) for x in f[TYPES[2]]],
         [("https://e.test/r1", "2 hops: https://e.test/r2 -> https://e.test/a/"),
          ("https://e.test/l1", "loop: https://e.test/l2 -> https://e.test/l1"),
          ("https://e.test/l2", "loop: https://e.test/l1 -> https://e.test/l2")])
    c.eq("blocked by robots.txt", [x[1] for x in f[TYPES[3]]], ["https://e.test/private/"])
    c.eq("not in the sitemap: only indexable HTML 200 (noindex page and image left out)",
         [x[1] for x in f[TYPES[4]]], ["https://e.test/hidden/"])
    c.eq("no outlinks export: the Inlinks column instead of source pages",
         analyse(rows)["found"][TYPES[0]][0], ("404", "https://e.test/old/", "inlinks 2"))
    out = report(res, ver, "2 pages (https://e.test/sitemap.xml)").splitlines()
    c.eq("report head: version, rows, limit not reached, the 503 warning",
         (out[0], out[3], out[4], out[6].startswith("warning: the site may have refused")),
         ("tool version: Screaming Frog SEO Spider 25.1", "free-version limit of 500 URLs: not reached (13 of 500 rows)",
          "answers 403/429/503: 1", True))
    c.eq("count table, zeros included; no sitemap: that row says not checked",
         [x for x in report(analyse(rows[:2]), ver, "not given").splitlines() if x.startswith("  ")],
         [f"  {t:<36} {n}" for t, n in zip(TYPES, [0, 0, 0, 0, "not checked: no --sitemap"])])
    big = [dict(rows[1], Address=f"https://e.test/p{i}/") for i in range(500)]
    c.eq("500 rows: the limit is reached and said", report(analyse(big), ver, "not given").splitlines()[3],
         "free-version limit of 500 URLs: reached: 500 rows. The site has more addresses; "
         "those past the limit are not checked")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / INTERNAL
        p.write_text("﻿\"Address\",\"Content Type\",\"Status Code\",\"Status\",\"Indexability\","
                     "\"Indexability Status\",\"Inlinks\",\"Redirect Target\"\n", encoding="utf-8")
        try:
            read(p, NEED_INTERNAL, ver)
            msg = None
        except ExportChanged as e:
            msg = str(e)
        c.eq("a renamed column stops with its name and the version",
             msg, "internal_all.csv: no column 'Redirect URL' (Screaming Frog SEO Spider 25.1). "
                  "The export format changed; update NEED_* in sf.py.")
    c.eq("crawl command: headless, from the start page, Internal:All and All Outlinks as CSV",
         crawl_cmd("/x/sf.sh", "https://e.test/", "/o/sf"),
         ["/x/sf.sh", "--headless", "--crawl", "https://e.test/", "--output-folder", "/o/sf", "--overwrite",
          "--export-format", "csv", "--export-tabs", "Internal:All", "--bulk-export", "Links:All Outlinks"])
    return c.done()


def main(argv):
    ap = argparse.ArgumentParser(prog="sf.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("crawl")
    p.add_argument("start")
    p.add_argument("out")
    p.add_argument("--sitemap")
    p = sub.add_parser("summary")
    p.add_argument("folder")
    p.add_argument("--sitemap")
    a = ap.parse_args(argv)
    folder = Path(a.out if a.cmd == "crawl" else a.folder)
    if a.cmd == "crawl":
        exe = launcher()
        if not exe:
            print("Screaming Frog not found: install it or set SEO_AUDIT_SF to its launcher", file=sys.stderr)
            return 2
        folder.mkdir(parents=True, exist_ok=True)
        print(f"$ {' '.join(crawl_cmd(Path(exe).name, a.start, '<out>/sf'))}", flush=True)
        with open(folder / LOG, "w", encoding="utf-8") as log:
            r = subprocess.run(crawl_cmd(exe, a.start, folder), stdout=log, stderr=subprocess.STDOUT,
                               timeout=45 * 60)
        if r.returncode or not (folder / INTERNAL).is_file():
            tail = (folder / LOG).read_text(encoding="utf-8", errors="replace").splitlines()[-5:]
            print(f"Screaming Frog exit {r.returncode}, {INTERNAL} "
                  f"{'written' if (folder / INTERNAL).is_file() else 'missing'}; last lines of {LOG}:",
                  *tail, sep="\n", file=sys.stderr)
            return 1
    elif not (folder / INTERNAL).is_file():
        print(f"{folder / INTERNAL}: not found (export Internal:All as CSV)", file=sys.stderr)
        return 2
    urls, note = load_sitemap(a.sitemap) if a.sitemap else (None, "not given")
    try:
        print(summary(folder, urls, note))
    except ExportChanged as e:
        print(e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
