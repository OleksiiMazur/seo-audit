#!/usr/bin/env python3
"""Links by destination pattern, from a Screaming Frog export, and a live re-check of a sample.

  links.py count   <all_outlinks.csv> --pattern NAME=REGEX [--pattern ...]
  links.py recheck <all_outlinks.csv> --pattern REGEX out.csv [--sample 40] [--seed 42] [--delay 1.0]
  links.py --selftest

count:   per pattern - links, distinct destinations, source pages, followable links.
         Example: links to an old subdomain, to login pages, to a retired section.
recheck: has anything changed since the export? Takes a random sample of source pages,
         counts matching <a href> in today's HTML, compares with the export.
         Only Hyperlink rows count; duplicates count (the export counts them too).
"""
import csv
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, Checks, Fetcher  # noqa: E402

HREF = re.compile(r"<a\b[^>]*?\bhref\s*=\s*[\"']([^\"']+)[\"']", re.I | re.S)


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("Type") == "Hyperlink"]


def count(link_rows, patterns):
    out = {}
    for name, rx in patterns.items():
        hit = [r for r in link_rows if rx.match(r["Destination"])]
        out[name] = {"links": len(hit), "distinct_dest": len({r["Destination"] for r in hit}),
                     "source_pages": len({r["Source"] for r in hit}),
                     "followable": sum(r.get("Follow") == "true" for r in hit)}
    return out


def baseline(link_rows, rx):
    per_src = {}
    for r in link_rows:
        per_src.setdefault(r["Source"], 0)
        per_src[r["Source"]] += bool(rx.match(r["Destination"]))
    return per_src


def count_live(html, rx):
    return sum(1 for h in HREF.findall(html) if rx.match(h.strip()))


def recheck(per_src, rx, fetcher, n, seed):
    sample = random.Random(seed).sample(sorted(per_src), min(n, len(per_src)))
    out = []
    for u in sample:
        status, final, html = fetcher.get(u)
        comparable = status == 200 and (not final or final == u)
        out.append({"url": u, "status": status, "final_url": final if final != u else "",
                    "export": per_src[u], "today": count_live(html, rx) if comparable else ""})
    return out


def selftest():
    c = Checks()
    csv_rows = [
        {"Type": "Hyperlink", "Source": "https://e.test/a/", "Destination": "https://old.e.test/x/", "Follow": "true"},
        {"Type": "Hyperlink", "Source": "https://e.test/a/", "Destination": "https://old.e.test/x/", "Follow": "true"},
        {"Type": "Hyperlink", "Source": "https://e.test/b/", "Destination": "https://old.e.test/y/", "Follow": "false"},
        {"Type": "Hyperlink", "Source": "https://e.test/b/", "Destination": "https://e.test/login/", "Follow": "true"},
        {"Type": "Hyperlink", "Source": "https://e.test/c/", "Destination": "https://e.test/c2/", "Follow": "true"},
    ]
    pats = {"old": re.compile(r"^https?://old\.e\.test(/|$)"), "login": re.compile(r"^https://e\.test/login/")}
    c.eq("count per pattern", count(csv_rows, pats), {
        "old": {"links": 3, "distinct_dest": 2, "source_pages": 2, "followable": 2},
        "login": {"links": 1, "distinct_dest": 1, "source_pages": 1, "followable": 1}})
    c.eq("export file: BOM handled, Image rows dropped",
         [(r["Source"], r["Destination"]) for r in rows(FIXTURES / "outlinks.csv")],
         [("https://e.test/a/", "https://old.e.test/x/"), ("https://e.test/b/", "https://e.test/c/")])
    base = baseline(csv_rows, pats["old"])
    c.eq("baseline keeps pages with zero", base, {"https://e.test/a/": 2, "https://e.test/b/": 1, "https://e.test/c/": 0})
    html = ('<a href="https://old.e.test/x/">1</a> <A class="k" HREF=\'https://old.e.test/z\'>2</A> '
            '<a href=" https://old.e.test/ ">3</a> <a href="https://e.test/old.e.test/">no</a> <link href="https://old.e.test/">')
    c.eq("live count: case, quotes, spaces; <link> and look-alikes ignored", count_live(html, pats["old"]), 3)
    pages = {"https://e.test/a/": (200, "https://e.test/a/", '<a href="https://old.e.test/x/">'),
             "https://e.test/b/": (200, "https://e.test/b2/", ""), "https://e.test/c/": (404, "", "")}

    class F:
        def get(self, u):
            return pages[u]

    res = {r["url"]: (r["export"], r["today"]) for r in recheck(base, pats["old"], F(), 10, 1)}
    c.eq("recheck: redirected / 404 not compared", res,
         {"https://e.test/a/": (2, 1), "https://e.test/b/": (1, ""), "https://e.test/c/": (0, "")})
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d  # noqa: E731
    link_rows = rows(a[1])
    if a[0] == "count":
        pats = {p.split("=", 1)[0]: re.compile(p.split("=", 1)[1]) for i, p in enumerate(a) if a[i - 1] == "--pattern"}
        for name, v in count(link_rows, pats).items():
            print(name, v)
    elif a[0] == "recheck":
        rx = re.compile(opt("--pattern", ""))
        out_path = a[a.index("--pattern") + 2]
        res = recheck(baseline(link_rows, rx), rx, Fetcher(delay=float(opt("--delay", "1.0"))),
                      int(opt("--sample", "40")), int(opt("--seed", "42")))
        with open(out_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(res[0]))
            w.writeheader()
            w.writerows(res)
        ok = [r for r in res if r["today"] != ""]
        print(f"sample {len(res)}, compared {len(ok)}: links export={sum(r['export'] for r in ok)} "
              f"today={sum(r['today'] for r in ok)}; pages with links export={sum(1 for r in ok if r['export'])} "
              f"today={sum(1 for r in ok if r['today'])} -> {out_path}")
