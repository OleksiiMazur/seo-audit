#!/usr/bin/env python3
"""PageSpeed Insights API: real-user data (CrUX, p75) and lab data, median of N independent runs.

  psi.py <url> [...] [-s mobile|desktop|both] [-r 3] [--save DIR] [--heavy N] [--tsv]
  psi.py --selftest

Key: $PSI_API_KEY or <key folder>/psi-key (see README, "Keys"). Without a key the API mostly answers 429.

Two kinds of numbers, never mixed in a report:
  users  - Chrome UX Report, 75th percentile of real visits over 28 days. This is what Google uses.
           "(origin)" = no data for this URL, value is for the whole site.
  lab    - one simulated load on a slow phone. Noisy: one run can be far off (a 13 s LCP that the next
           two runs do not repeat). Use -r 3: the row shown is the run with the median score.
Independent runs: the API may return a cached result for the same URL for a while. A run with an
already seen fetchTime is a copy: wait 30 / 60 / 120 s and ask again; still a copy -> it is dropped
and the exit code is 1 ("independent runs k of N").
"""
import argparse
import json
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Checks, read_key  # noqa: E402

API = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
WAITS = (30, 60, 120)
FIELD = {  # CrUX key -> (column, formatter)
    "LARGEST_CONTENTFUL_PAINT_MS": ("LCP", lambda v: f"{v / 1000:.1f} s"),
    "INTERACTION_TO_NEXT_PAINT": ("INP", lambda v: f"{v} ms"),
    "CUMULATIVE_LAYOUT_SHIFT_SCORE": ("CLS", lambda v: f"{v / 100:.2f}"),
    "EXPERIMENTAL_TIME_TO_FIRST_BYTE": ("TTFB", lambda v: f"{v / 1000:.1f} s"),
}
COLS = ["url", "device", "users LCP", "users INP", "users CLS", "users TTFB",
        "lab score", "lab LCP", "lab TBT", "lab CLS"]


def fetch(url, strategy, key, tries=3):
    q = urllib.parse.urlencode({"url": url, "strategy": strategy, "category": "performance", "key": key})
    err = ""
    for n in range(tries):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=180) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            try:
                err = f"{e.code} {json.load(e)['error']['message'][:150]}"
            except Exception:  # noqa: BLE001
                err = str(e.code)
            if e.code not in (429, 500, 502, 503):
                break
        except Exception as e:  # noqa: BLE001
            err = str(e)[:150]
        time.sleep(10 * (n + 1))
    return {"error": err}


def stamp(d):
    return (d.get("lighthouseResult") or {}).get("fetchTime") or d.get("analysisUTCTimestamp")


QUOTA = threading.Event()  # set by the first request that still gets 429 after its retries: the daily quota


def quota_hit(d):
    return "error" in d and str(d["error"]).startswith("429")


def series(url, strategy, key, n, get=fetch, sleep=time.sleep, waits=WAITS, stop=QUOTA):
    """n independent runs, one after another -> (responses, copies that could not be replaced).
    Once any series hits the quota (stop set), no series asks for more."""
    got, seen, copies = [], set(), 0
    for _ in range(n):
        if stop.is_set():
            break
        d = get(url, strategy, key)
        if quota_hit(d):
            stop.set()
            break
        for w in waits:
            if "error" in d or stamp(d) not in seen:
                break
            sleep(w)
            d = get(url, strategy, key)
        if "error" not in d:
            if stamp(d) in seen:
                copies += 1
                continue
            seen.add(stamp(d))
        got.append(d)
    return got, copies


def parse(d):
    if "error" in d:
        e = d["error"]
        return {"error": e if isinstance(e, str) else f"{e.get('code')} {e.get('message', '')[:150]}"}
    lr = d["lighthouseResult"]
    if lr.get("runtimeError"):
        return {"error": f"Lighthouse: {lr['runtimeError'].get('code')}"}
    a = lr["audits"]
    score = lr["categories"]["performance"]["score"]
    le = d.get("loadingExperience") or {}
    if not le.get("metrics") and (d.get("originLoadingExperience") or {}).get("metrics"):
        le = {**d["originLoadingExperience"], "origin_fallback": True}
    out = {}
    for k, (col, fmt) in FIELD.items():
        m = (le.get("metrics") or {}).get(k)
        out[f"users {col}"] = (f"{fmt(m['percentile'])} {m.get('category', '').lower()}"
                               + (" (origin)" if le.get("origin_fallback") else "")) if m else "-"
    out.update({
        "lab score": None if score is None else round(score * 100),
        "lab LCP": f"{a['largest-contentful-paint']['numericValue'] / 1000:.1f} s",
        "lab TBT": f"{round(a['total-blocking-time']['numericValue'])} ms",
        "lab CLS": f"{a['cumulative-layout-shift']['numericValue']:.3f}",
        "lighthouse": lr.get("lighthouseVersion", "?"),
    })
    return out


def median_run(rows):
    """The run with the median score (numbers of one run, never mixed). Equal scores -> median by LCP."""
    ok = [r for r in rows if "error" not in r and r["lab score"] is not None]
    if not ok:
        return rows[-1]
    ok.sort(key=lambda r: (r["lab score"], float(r["lab LCP"].split()[0])))
    best = dict(ok[(len(ok) - 1) // 2])
    if len(rows) > 1:
        best["lab score"] = f"{best['lab score']} ({'/'.join(str(r['lab score']) for r in ok)})"
    return best


def heavy(d, n):
    """Page weight and the n largest transfers."""
    a = d["lighthouseResult"]["audits"]
    items = a.get("network-requests", {}).get("details", {}).get("items", [])
    total = a.get("total-byte-weight", {}).get("numericValue") or sum(i.get("transferSize", 0) for i in items)
    top = sorted(items, key=lambda i: i.get("transferSize", 0), reverse=True)[:n]
    lines = [f"page {total / 1e6:.2f} MB; largest {len(top)}:"]
    for i in top:
        t = i.get("transferSize", 0)
        lines.append(f"  {round(t / 1000):>6} KB {round(100 * t / total) if total else 0:>3} %  "
                     f"{i.get('resourceType', '?'):<10} {i.get('url', '')[:100]}")
    return lines


def table(rows, tsv=False):
    lines = [COLS] + [[str(r.get(c, r.get("error", "") if c == "users LCP" else "")) for c in COLS] for r in rows]
    if tsv:
        return "\n".join("\t".join(x) for x in lines)
    w = [max(len(x[i]) for x in lines) for i in range(len(COLS))]
    return "\n".join("  ".join(v.ljust(w[i]) for i, v in enumerate(x)).rstrip() for x in lines)


def run(args):
    key = read_key("psi-key", "PSI_API_KEY")
    strategies = ["mobile", "desktop"] if args.strategy == "both" else [args.strategy]
    jobs = [(u, s) for u in args.urls for s in strategies]

    def group(job):
        u, s = job
        got, copies = series(u, s, key, args.runs)
        parsed = []
        for i, d in enumerate(got, 1):
            if args.save and "error" not in d:
                p = urllib.parse.urlparse(u)
                Path(args.save).mkdir(parents=True, exist_ok=True)
                slug = p.path.strip("/").replace("/", "_") or "home"
                Path(args.save, f"{p.netloc}_{slug}_{s}_{i}.json").write_text(json.dumps(d))
            r = parse(d)
            parsed.append(r if "error" in r else {**r, "_raw": d})
        return job, parsed, copies

    with ThreadPoolExecutor(max_workers=4) as ex:  # different URLs in parallel, runs of one URL in sequence
        res = {job: (parsed, copies) for job, parsed, copies in ex.map(group, jobs)}
    rows, warn = [], []
    for u, s in jobs:
        parsed, copies = res[(u, s)]
        rows.append({"url": u, "device": s, **median_run(parsed)})
        if copies:
            warn.append(f"! {u} {s}: independent runs {args.runs - copies} of {args.runs}")
    print(table(rows, args.tsv))
    for w in warn:
        print(w, file=sys.stderr)
    if QUOTA.is_set():
        done = sum(len(res[j][0]) for j in jobs)
        print(f"stopped: PSI limit after {done} of {len(jobs) * args.runs} requests (HTTP 429, daily quota?)")
        return 1
    for r in rows:
        if args.heavy and "_raw" in r:
            print(f"\n{r['url']} {r['device']} (median run): " + "\n".join(heavy(r["_raw"], args.heavy)))
    return 1 if warn or any("error" in r for r in rows) else 0


def selftest():
    c = Checks()

    def fake(score, lcp, crux=None, origin=False, t="T"):
        a = {k: {"numericValue": v} for k, v in {"largest-contentful-paint": lcp, "total-blocking-time": 49.6,
                                                  "cumulative-layout-shift": 0.01234}.items()}
        d = {"lighthouseResult": {"lighthouseVersion": "13.0.0", "fetchTime": t, "audits": a,
                                  "categories": {"performance": {"score": score}}}}
        if crux:
            d["originLoadingExperience" if origin else "loadingExperience"] = {"metrics": crux}
        return d

    crux = {"LARGEST_CONTENTFUL_PAINT_MS": {"percentile": 1338, "category": "FAST"},
            "INTERACTION_TO_NEXT_PAINT": {"percentile": 202, "category": "AVERAGE"},
            "CUMULATIVE_LAYOUT_SHIFT_SCORE": {"percentile": 2, "category": "FAST"},
            "EXPERIMENTAL_TIME_TO_FIRST_BYTE": {"percentile": 765, "category": "FAST"}}
    p = parse(fake(0.9, 1749.0, crux))
    c.eq("users p75: LCP s, INP ms, CLS /100, TTFB s, with category",
         [p[f"users {k}"] for k in ("LCP", "INP", "CLS", "TTFB")],
         ["1.3 s fast", "202 ms average", "0.02 fast", "0.8 s fast"])
    c.eq("lab numbers", (p["lab score"], p["lab LCP"], p["lab TBT"], p["lab CLS"]), (90, "1.7 s", "50 ms", "0.012"))
    c.eq("no URL data -> origin, marked", parse(fake(0.9, 1000, crux, origin=True))["users INP"], "202 ms average (origin)")
    c.eq("no field data at all", parse(fake(0.9, 1000))["users LCP"], "-")
    c.eq("API error", parse({"error": {"code": 429, "message": "Quota"}}), {"error": "429 Quota"})
    m = median_run([parse(fake(s, l)) for s, l in ((0.42, 13000), (0.90, 2000), (0.98, 1500))])
    c.eq("median of 3 ignores the 13 s outlier", (m["lab score"], m["lab LCP"]), ("90 (42/90/98)", "2.0 s"))
    m = median_run([parse(fake(0.56, l)) for l in (16800, 19600, 16700)])
    c.eq("equal scores -> median by LCP, not max", m["lab LCP"], "16.8 s")
    seq = iter([fake(1, 1, t="A"), fake(1, 1, t="A"), fake(1, 1, t="B"), fake(1, 1, t="C")])
    slept = []
    got, copies = series("u", "mobile", "k", 3, get=lambda *a: next(seq), sleep=slept.append)
    c.eq("cached copy -> wait and retry", ([stamp(d) for d in got], copies, slept), (["A", "B", "C"], 0, [30]))
    slept = []
    got, copies = series("u", "mobile", "k", 3, get=lambda *a: fake(1, 1, t="A"), sleep=slept.append)
    c.eq("only copies -> 1 of 3, reported", (len(got), copies, slept), (1, 2, [30, 60, 120] * 2))
    nd = {"lighthouseResult": {"audits": {"total-byte-weight": {"numericValue": 2_950_000}, "network-requests": {
        "details": {"items": [{"url": "https://t.example/gtm.js", "resourceType": "Script", "transferSize": 509_000},
                              {"url": "https://e.test/a.css", "resourceType": "Stylesheet", "transferSize": 20_000}]}}}}}
    c.eq("heaviest files with share of page", heavy(nd, 1),
         ["page 2.95 MB; largest 1:", "     509 KB  17 %  Script     https://t.example/gtm.js"])
    stop = threading.Event()
    calls = iter([fake(1, 1, t="A"), fake(1, 1, t="B"), {"error": "429 Quota exceeded"}] + [fake(1, 1, t="X")] * 3)
    asked = []
    got, _ = series("u", "mobile", "k", 6, get=lambda *a: (asked.append(1), next(calls))[1], sleep=slept.append,
                    stop=stop)
    got2, _ = series("v", "mobile", "k", 3, get=lambda *a: fake(1, 1, t="Z"), stop=stop)
    c.eq("429 on the 3rd of 6: 2 kept, nothing more asked, other series stop too",
         (len(got), len(asked), stop.is_set(), len(got2)), (2, 3, True, 0))
    return c.done()


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("urls", nargs="+")
    ap.add_argument("-s", "--strategy", choices=["mobile", "desktop", "both"], default="mobile")
    ap.add_argument("-r", "--runs", type=int, default=3)
    ap.add_argument("--tsv", action="store_true")
    ap.add_argument("--save")
    ap.add_argument("--heavy", type=int, default=0)
    sys.exit(run(ap.parse_args()))
