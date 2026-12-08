#!/usr/bin/env python3
"""Decision tree for LCP and CLS from saved PageSpeed runs: which branch, what to do, whose job.

  speed_tree.py <psi-dir>      the folder psi.py --save wrote (<host>_<slug>_<device>_<n>.json)
  speed_tree.py --selftest

For every URL and device it takes the median run by the same rule as psi.py (median_run), then prints:
  - the LCP element (text or image) and the LCP subparts in ms, the largest one marked;
  - every branch of the tree that matches the largest subpart, in table order, with the fix and whose job;
  - branches the JSON cannot show (an appearance animation, content drawn by JavaScript): check by hand;
  - CLS culprits with their cause and fix;
  - the real-user columns (CrUX) and the verdict: a task only if real users see `average` or `slow`.
    Otherwise the branch is for reference. No real-user data means "not checked", neither good nor bad.

The tree says WHAT to do; the users columns say WHETHER it is worth doing. Platform limits (Wix, Shopify,
a theme you cannot change), business choices and several causes at once are for a person to weigh.
After a fix, measure again: another subpart becomes the largest.

Sources in the JSON (Lighthouse 13.x): lcp-breakdown-insight, lcp-discovery-insight, render-blocking-insight,
font-display-insight, cls-culprits-insight, image-delivery-insight. A missing audit -> "no data", no crash.
"""
import json
import re
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, Checks  # noqa: E402
from psi import median_run, parse  # noqa: E402

PART_NAMES = {"timeToFirstByte": "time to first byte", "resourceLoadDelay": "load delay",
              "resourceLoadDuration": "load duration", "elementRenderDelay": "render delay"}

# The tree, in table order: id -> (largest subpart, condition in words, fix, whose job)
BRANCHES = {
    "ttfb": ("timeToFirstByte", "the server answers slowly",
             "page cache, CDN, hosting; leave the image alone", "owner / hosting"),
    "lazy": ("resourceLoadDelay", "the LCP image has loading=lazy",
             "remove loading=lazy from images on the first screen", "developer"),
    "fetchpriority": ("resourceLoadDelay", "<img> is in the HTML, without fetchpriority=high",
                      "add fetchpriority=\"high\" to the LCP image", "developer"),
    "preload": ("resourceLoadDelay", "the first HTML does not reveal the image: a CSS background, or an image "
                "JavaScript inserts or swaps in (lazy-load script, slider)",
                "<link rel=\"preload\" as=\"image\" fetchpriority=\"high\"> in <head>, or a plain <img src> in the HTML",
                "developer"),
    "preconnect": ("resourceLoadDelay", "the image comes from another host",
                   "<link rel=\"preconnect\"> to that host", "developer"),
    "load": ("resourceLoadDuration", "the file itself takes long",
             "size for the screen (srcset/sizes), WebP/AVIF, compression", "developer"),
    "blocking": ("elementRenderDelay", "CSS/JS block <head>",
                 "remove the blocking, inline the critical CSS", "developer"),
    "font": ("elementRenderDelay", "the LCP is text in a web font",
             "font-display: swap or optional, preload the font", "developer"),
}
# Branches of the render delay the JSON cannot show
BY_HAND = {
    "elementRenderDelay": [
        ("animation", "appearance animation: the LCP element starts at opacity: 0",
         "do not animate the LCP element, or show it at once", "developer + owner (design)"),
        ("js-render", "the content is drawn by JavaScript (React and the like)",
         "server rendering; compare raw and rendered HTML (ai_access.py --as-bot)", "developer"),
    ],
}
CLS_FIX = {
    "Unsized image element": ("width/height on the image, or aspect-ratio", "developer"),
    "Web font": ("font-display plus a similar fallback font (size-adjust)", "developer"),
    "Injected iframe": ("width/height on the iframe, or reserve its space", "developer"),
}
CLS_OTHER = ("reserve space for inserted content (consent banner, ad, widget); check by hand", "developer")
UNNAMED = "cause not named by Lighthouse"
CLS_FIX[UNNAMED] = ("check by hand: inserted content, an animation that moves the layout, text that changes size",
                    "developer")
URL_ATTR = re.compile(r'(?:\bsrc|\bdata-src|srcset|data-srcset)="([^"\s]+)|url\(["\']?([^)"\'\s]+)')


def audit(a, name):
    """details of an audit, None when it is missing or not applicable."""
    x = a.get(name)
    if not x or x.get("scoreDisplayMode") == "notApplicable":
        return None
    return x.get("details") or {}


def lcp_parts(a):
    d = audit(a, "lcp-breakdown-insight")
    if d is None:
        return None, None
    parts, node = {}, None
    for item in d.get("items", []):
        if item.get("type") == "table":
            parts = {r["subpart"]: r["duration"] for r in item.get("items", []) if "subpart" in r}
        elif item.get("type") == "node":
            node = item
    return parts, node


def checklist(a):
    d = audit(a, "lcp-discovery-insight")
    for item in (d or {}).get("items", []):
        if item.get("type") == "checklist":
            return {k: v.get("value") for k, v in item.get("items", {}).items()}
    return {}


def bare(host):
    return (host or "").lower().removeprefix("www.")


def image_host(snippet, page):
    """Host of the LCP image as far as the snippet shows it: 'same', a host name, or None (not visible)."""
    urls = [u or v for u, v in URL_ATTR.findall(snippet or "")]
    if not urls:
        return None
    host = urllib.parse.urlparse(urllib.parse.urljoin(page, urls[0])).netloc
    return "same" if bare(host) == bare(urllib.parse.urlparse(page).netloc) else host


def users_verdict(value):
    """value: a psi.parse users column ('1.3 s fast', '3.1 s slow (origin)', '-')."""
    if not value or value == "-":
        return "no task: no real-user data (not checked); branch for reference"
    origin = "(origin)" in value
    if " average" in value or " slow" in value:
        return (f"task, whole site: not proven for this page ({value})" if origin
                else f"task: real users {value}")
    return f"no task: real users {value}; branch for reference"


def tree(raw):
    """One run -> dict with the LCP element, subparts, branches, by-hand branches, CLS culprits."""
    lr = raw["lighthouseResult"]
    a = lr["audits"]
    page = lr.get("finalDisplayedUrl") or lr.get("requestedUrl") or ""
    out = {"lighthouse": lr.get("lighthouseVersion", "?"), "branches": [], "by_hand": [], "notes": []}
    parts, node = lcp_parts(a)
    if not parts:
        out["lcp"] = None
    else:
        image = "resourceLoadDelay" in parts or "resourceLoadDuration" in parts
        largest = max(parts, key=parts.get)
        snippet = (node or {}).get("snippet", "")
        out["lcp"] = {"type": "image" if image else "text", "parts": parts, "largest": largest,
                      "label": (node or {}).get("nodeLabel", ""), "selector": (node or {}).get("selector", ""),
                      "snippet": snippet}
        hit = []
        if largest == "timeToFirstByte":
            hit.append("ttfb")
        elif largest == "resourceLoadDelay":
            ch = checklist(a)
            if not ch:
                out["notes"].append("lcp-discovery-insight: no data")
            if ch.get("eagerlyLoaded") is False:
                hit.append("lazy")
            if ch.get("requestDiscoverable") is False:
                hit.append("preload")
            elif snippet.startswith("<img") and ch.get("priorityHinted") is False:
                hit.append("fetchpriority")
                if 'fetchpriority="high"' in snippet:
                    out["notes"].append("the <img> already has fetchpriority=\"high\": Lighthouse means the request "
                                        "that loaded it (a preload or another <picture> source)")
            host = image_host(snippet, page)
            if host is None:
                out["notes"].append("image host not visible in the snippet: check for another host by hand")
            elif host != "same":
                hit.append("preconnect")
                out["notes"].append(f"image host: {host}")
            if not hit:
                out["notes"].append("nothing in the data explains the delay: check the request chain "
                                    "(network-dependency-tree-insight)")
        elif largest == "resourceLoadDuration":
            hit.append("load")
            img = audit(a, "image-delivery-insight")
            saved = sum(i.get("wastedBytes", 0) for i in (img or {}).get("items", []))
            if saved:
                out["notes"].append(f"image-delivery-insight: about {round(saved / 1000)} KB could be saved")
        elif largest == "elementRenderDelay":
            rb = audit(a, "render-blocking-insight")
            if rb is None:
                out["notes"].append("render-blocking-insight: no data")
            elif rb.get("items"):
                hit.append("blocking")
                out["notes"].append("blocking: " + ", ".join(
                    f"{Path(urllib.parse.urlparse(i.get('url', '')).path).name} {round(i.get('wastedMs', 0))} ms"
                    for i in rb["items"]))
            fd = audit(a, "font-display-insight")
            if not image and fd and fd.get("items"):
                hit.append("font")
        order = list(BRANCHES)
        out["branches"] = sorted(hit, key=order.index)
        out["by_hand"] = [b[0] for b in BY_HAND.get(largest, [])]
    cc = audit(a, "cls-culprits-insight")
    if cc is None:
        out["cls"] = None
    else:
        culprits = {}  # one line per element and causes: the same element can shift many times
        for t in cc.get("items", []):
            for it in t.get("items", []):
                n = it.get("node") or {}
                if n.get("type") != "node":  # the "Total" row
                    continue
                causes = [s.get("cause") for s in (it.get("subItems") or {}).get("items", []) if s.get("cause")]
                key = (n.get("selector", ""), tuple(causes or [UNNAMED]))
                c = culprits.setdefault(key, {"selector": key[0], "label": n.get("nodeLabel", ""),
                                              "score": 0, "count": 0, "causes": list(key[1])})
                c["score"] += it.get("score", 0)
                c["count"] += 1
        out["cls"] = list(culprits.values())
    return out


def runs(folder):
    """{group stem: [(n, raw json)]} from <host>_<slug>_<device>_<n>.json, runs in number order."""
    groups = {}
    for f in sorted(Path(folder).glob("*.json")):
        m = re.match(r"^(.*)_(\d+)\.json$", f.name)
        if m:
            groups.setdefault(m.group(1), []).append((int(m.group(2)), json.loads(f.read_text())))
    return {k: sorted(v, key=lambda x: x[0]) for k, v in sorted(groups.items())}


def pick(group):
    """The median run by psi.py's rule -> (n, raw, parsed row)."""
    rows = []
    for n, raw in group:
        try:
            r = parse(raw)
        except (KeyError, TypeError) as e:
            r = {"error": f"unreadable: {e}"}
        rows.append({**r, "_n": n})
    best = median_run(rows)
    raw = dict(group)[best["_n"]]
    return best["_n"], raw, best


def ms(v):
    return f"{round(v)} ms"


def render(stem, group):
    n, raw, row = pick(group)
    lr = raw.get("lighthouseResult", {})
    url = lr.get("requestedUrl") or stem
    device = (lr.get("configSettings") or {}).get("formFactor", "")
    head = f"{url} {device}: median run {n} of {len(group)}"
    if "error" in row:
        return [head, f"  error: {row['error']}"]
    t = tree(raw)
    lines = [head + f" (score {row['lab score']}, lab LCP {row['lab LCP']}, lab CLS {row['lab CLS']}, "
             f"Lighthouse {t['lighthouse']})"]
    lcp = t["lcp"]
    if lcp is None:
        lines.append(f"  LCP: no data (lcp-breakdown-insight missing, Lighthouse {t['lighthouse']})")
    else:
        lines.append(f"  LCP element: {lcp['type']}, {lcp['selector']}")
        lines.append(f"    {lcp['snippet'][:160]}")
        if lcp["label"] and lcp["label"] != lcp["selector"]:
            lines.append(f"    \"{lcp['label'][:80]}\"")
        lines.append("  LCP subparts: " + ", ".join(
            f"{PART_NAMES.get(k, k)} {ms(v)}{' <- largest' if k == lcp['largest'] else ''}"
            for k, v in lcp["parts"].items()))
        lines.append("  Branches (from the data):" if t["branches"] else "  Branches (from the data): none")
        for i, b in enumerate(t["branches"], 1):
            _, cond, fix, who = BRANCHES[b]
            lines.append(f"    {i}. {cond} -> {fix} [{who}]")
        for note in t["notes"]:
            lines.append(f"    note: {note}")
        if t["by_hand"]:
            lines.append("  Not visible in the JSON, check by hand:")
            for bid in t["by_hand"]:
                _, cond, fix, who = next(x for x in BY_HAND[lcp["largest"]] if x[0] == bid)
                lines.append(f"    - {cond} -> {fix} [{who}]")
        lines.append(f"  Users LCP: {row['users LCP']} -> {users_verdict(row['users LCP'])}")
    if t["cls"] is None:
        lines.append(f"  CLS: no data (cls-culprits-insight missing, Lighthouse {t['lighthouse']})")
    else:
        lines.append("  CLS culprits:" if t["cls"] else "  CLS culprits: none")
        for c in t["cls"]:
            for cause in c["causes"]:
                fix, who = CLS_FIX.get(cause, CLS_OTHER)
                times = f", {c['count']} shifts" if c["count"] > 1 else ""
                lines.append(f"    {c['selector']} (shift {c['score']:.3f}{times}): {cause} -> {fix} [{who}]")
        lines.append(f"  Users CLS: {row['users CLS']} -> {users_verdict(row['users CLS'])}")
    return lines


def main(folder):
    groups = runs(folder)
    if not groups:
        print(f"no saved runs (*_<n>.json) in {folder}")
        return 1
    print("\n\n".join("\n".join(render(stem, g)) for stem, g in groups.items()))
    return 0


def selftest():
    c = Checks()
    base = FIXTURES / "speed_tree"

    def one(case):
        (n, raw), = runs(base / case).popitem()[1]
        return tree(raw)

    t = one("lazy_no_fetchpriority")
    c.eq("1. lazy image without fetchpriority -> two branches in table order", t["branches"], ["lazy", "fetchpriority"])
    t = one("css_background")
    c.eq("2. CSS background (not in the HTML) -> preload, not fetchpriority", t["branches"], ["preload"])
    t = one("ttfb_largest")
    c.eq("3. TTFB largest -> hosting only, the lazy image is not touched",
         (t["lcp"]["largest"], t["branches"], BRANCHES["ttfb"][2]),
         ("timeToFirstByte", ["ttfb"], "page cache, CDN, hosting; leave the image alone"))
    t = one("text_render_delay")
    c.eq("4. text + long render delay -> render branches and the by-hand ones",
         (t["lcp"]["type"], t["lcp"]["largest"], t["branches"], t["by_hand"]),
         ("text", "elementRenderDelay", ["blocking", "font"], ["animation", "js-render"]))
    t = one("cls_unsized_image")
    stem, group = runs(base / "cls_unsized_image").popitem()
    c.eq("5. CLS culprit: an image without size; users average -> task",
         ([(x["selector"], x["causes"]) for x in t["cls"]], users_verdict(pick(group)[2]["users CLS"])),
         ([("main > img.photo", ["Unsized image element"])], "task: real users 0.15 average"))
    t = one("old_lighthouse")
    lines = render(*runs(base / "old_lighthouse").popitem())
    c.eq("6. no insight audits (Lighthouse 12) -> no data, no crash",
         (t["lcp"], t["cls"], [x for x in lines if "no data" in x]),
         (None, None, ["  LCP: no data (lcp-breakdown-insight missing, Lighthouse 12.0.0)",
                       "  CLS: no data (cls-culprits-insight missing, Lighthouse 12.0.0)"]))
    stem, group = runs(base / "median_of_three").popitem()
    n, raw, row = pick(group)
    psi_choice = median_run([{**parse(r), "_n": k} for k, r in group])["_n"]
    c.eq("7. median run of three = psi.py's choice (score 90, not the first or the best)",
         (n, psi_choice, tree(raw)["branches"]), (3, 3, ["ttfb"]))
    stem, group = runs(base / "origin_slow").popitem()
    n, raw, row = pick(group)
    c.eq("8. only whole-site user data, slow -> task, marked whole site",
         (users_verdict(row["users LCP"]), users_verdict(row["users CLS"])),
         ("task, whole site: not proven for this page (3.1 s slow (origin))",
          "no task: real users 0.02 fast (origin); branch for reference"))
    c.eq("9. image from another host -> preconnect, host named",
         (one("other_host")["branches"], one("other_host")["notes"]),
         (["fetchpriority", "preconnect"], ["image host: cdn.other.test"]))
    c.eq("10. <img> inserted by JavaScript (lazy, not in the HTML) -> lazy and preload, not fetchpriority",
         one("img_by_js")["branches"], ["lazy", "preload"])
    lines = render(*runs(base / "cls_unnamed_repeated").popitem())
    c.eq("11. one element shifting 3 times, cause not named -> one line, summed, check by hand",
         [x for x in lines if "figure.measure" in x],
         ["    figure.measure > p.after (shift 0.006, 3 shifts): cause not named by Lighthouse -> check by hand: "
          "inserted content, an animation that moves the layout, text that changes size [developer]"])
    return c.done()


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
