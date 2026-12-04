#!/usr/bin/env python3
"""Who kept the main thread busy during a slow interaction? Attribute a Chrome trace window to script hosts.

  trace_window.py <trace.json[.gz]> <start_us> <end_us>
  trace_window.py --selftest

Record a Performance trace in Chrome DevTools (click the slow button while recording), save it,
and pass the time window of the slow interaction in microseconds (trace timestamps).
Counts top-level main-thread work (EventDispatch, FunctionCall, EvaluateScript, TimerFire,
animation frames, microtasks) that starts inside the window, summed per script host;
nested events are not counted twice. Then splits event handlers by the host of the listener.
Typical finding: most of a click's delay is third-party tags (pixels), not the site's own code.
"""
import gzip
import json
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, Checks  # noqa: E402

KINDS = {"EventDispatch", "FunctionCall", "EvaluateScript", "TimerFire",
         "FireAnimationFrame", "RunMicrotasks", "v8.callFunction"}


def load(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        data = json.load(f)
    return data["traceEvents"] if isinstance(data, dict) else data


def main_threads(events):
    return {(e["pid"], e["tid"]) for e in events if e.get("ph") == "M" and e.get("name") == "thread_name"
            and e.get("args", {}).get("name") == "CrRendererMain"}


def host(e):
    d = e.get("args", {}).get("data", {})
    url = d.get("url") or d.get("scriptName") or ""
    return urlparse(url).netloc or ("(event dispatch)" if e["name"] == "EventDispatch" else "(unattributed)")


def attribute(events, start, end):
    """({host: ms} of top-level work, [(event type, ms)] of dispatches, {host: ms} of listeners inside dispatches)."""
    mains = main_threads(events)
    xs = sorted((e for e in events if e.get("ph") == "X" and e.get("name") in KINDS
                 and (e["pid"], e["tid"]) in mains and start <= e["ts"] <= end),
                key=lambda e: (e["pid"], e["tid"], e["ts"], -e.get("dur", 0)))
    top, dispatch, listeners, covered = defaultdict(float), [], defaultdict(float), {}
    for e in xs:
        k = (e["pid"], e["tid"])
        if e["ts"] < covered.get(k, -1):
            continue
        covered[k] = e["ts"] + e.get("dur", 0)
        top[host(e)] += e.get("dur", 0) / 1000
        if e["name"] == "EventDispatch":
            dispatch.append((e.get("args", {}).get("data", {}).get("type"), e.get("dur", 0) / 1000))
            for f in xs:
                if f["name"] == "FunctionCall" and (f["pid"], f["tid"]) == k and e["ts"] <= f["ts"] < covered[k]:
                    listeners[host(f)] += f.get("dur", 0) / 1000
    by = lambda d: dict(sorted(d.items(), key=lambda kv: -kv[1]))  # noqa: E731
    return by(top), dispatch, by(listeners)


def selftest():
    c = Checks()
    top, disp, lis = attribute(load(FIXTURES / "trace.json"), 0, 500_000)
    # by hand: click dispatch 300 ms (contains ads 200 + app 50), timer 40 ms; other thread and t=900 ms ignored
    c.eq("top-level work per host, ms", top, {"(event dispatch)": 300.0, "cdn.example": 40.0})
    c.eq("dispatches", disp, [("click", 300.0)])
    c.eq("listeners inside the click, per host", lis, {"pixel.ads.example": 200.0, "app.example": 50.0})
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    top, disp, lis = attribute(load(a[0]), int(a[1]), int(a[2]))
    print("top-level main-thread work in window (ms) by host:")
    for h, ms in top.items():
        print(f"  {ms:8.1f}  {h}")
    print("event dispatches:", disp)
    print("listeners inside dispatches (ms) by host:")
    for h, ms in lis.items():
        print(f"  {ms:8.1f}  {h}")
