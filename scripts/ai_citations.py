#!/usr/bin/env python3
"""AI-search sample: when an OpenAI model searches the web, does it cite your domain?

  ai_citations.py <queries.txt> <out_dir> --target example.com [--name Brand] [--model M]
                  [--max-usd 2.0] [--country US] [--runs 1] [--force-search]
  ai_citations.py --selftest

N independent requests per query (--runs; Responses API + web_search tool, no instructions, store=False).
Per query it counts, out of the answered runs (a run counts once, however many pages):
  cited     - your URL is in the answer's citations (url_citation annotations);
  consulted - your page is among the search sources the model got (web_search_call sources), cited or not;
  named     - your brand is mentioned in the answer text.
results.csv also lists per run the pages consulted but not cited (consulted_only). They are the best GEO
material: the model found them and still preferred another source.
--force-search makes the model search even when it would answer from memory (tool_choice=required);
a model that answers from memory cites nobody, which is a finding in itself.
Output (what run.py recheck compares) holds only the shares per query, e.g. "cited 2 of 3": one run more or
less, other cited domains or another price are noise, not a change. The rest goes to files:
  <out_dir>/raw/NN-R.json     full response of query NN, run R
  <out_dir>/results.csv       one row per run (column run), with cost and cited domains
  <out_dir>/cited-domains.txt cited domains per query with "k of N"; not compared by recheck
Stops before --max-usd (checked before every run).

A sample, not a metric: a few runs per query, and the API model is not the ChatGPT app.
Key: $OPENAI_API_KEY or <key folder>/openai-key (README, "Keys").
"""
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Checks, key_dir, read_key  # noqa: E402

API_URL = "https://api.openai.com/v1/responses"
# $ per 1M tokens: input, cached input, output. Source: developers.openai.com/api/docs/pricing
# Checked 01.12.2026; update before use, prices change.
PRICES = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-6.1-terra": (1.00, 0.05, 5.00),
    "gpt-6.2-sol": (2.00, 0.10, 10.00),
}
SEARCH_USD = 10.00 / 1000
EST_PER_QUERY = 0.10  # pessimistic estimate, used to stop before exceeding --max-usd
TARGET = None  # set from --target


def domain(url):
    host = urllib.parse.urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def is_target(url, target=None):
    t = target or TARGET
    d = domain(url)
    return d == t or d.endswith("." + t)


def strip_utm(url):
    p = urllib.parse.urlparse(url)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query) if not k.startswith("utm_")]
    return urllib.parse.urlunparse(p._replace(query=urllib.parse.urlencode(q)))


def parse(resp, name=None):
    """Response JSON -> dict with answer text, cited urls, consulted sources, flags."""
    text, cited = [], []
    sources = []
    for o in resp.get("output", []):
        if o.get("type") == "web_search_call":
            for s in (o.get("action") or {}).get("sources") or []:
                if s.get("url"):
                    sources.append(strip_utm(s["url"]))
        if o.get("type") == "message":
            for c in o.get("content", []):
                if c.get("type") == "output_text":
                    text.append(c.get("text", ""))
                    for a in c.get("annotations", []) or []:
                        if a.get("type") == "url_citation" and a.get("url"):
                            cited.append(strip_utm(a["url"]))
    answer = "\n".join(text)
    cited_u = list(dict.fromkeys(cited))
    sources_u = list(dict.fromkeys(sources))
    return {
        "answer": answer,
        "cited": cited_u,
        "sources": sources_u,
        "target_cited": [u for u in cited_u if is_target(u)],
        "target_consulted": [u for u in sources_u if is_target(u)],
        "target_named": bool(name and re.search(r"\b" + re.escape(name) + r"\b", answer, re.I)),
        "cited_domains": list(dict.fromkeys(domain(u) for u in cited_u)),
    }


def cost(resp, model):
    pin, pcached, pout = PRICES[model]
    u = resp.get("usage") or {}
    inp = u.get("input_tokens", 0)
    cached = (u.get("input_tokens_details") or {}).get("cached_tokens", 0) or 0
    out = u.get("output_tokens", 0)
    searches = sum(1 for o in resp.get("output", []) if o.get("type") == "web_search_call"
                   and (o.get("action") or {}).get("type") == "search")
    tu = ((resp.get("tool_usage") or {}).get("web_search") or {}).get("num_requests")
    if isinstance(tu, int):
        searches = tu
    return ((inp - cached) * pin + cached * pcached + out * pout) / 1e6 + searches * SEARCH_USD


def ask(query, model, country, key, force=False):
    body = {
        "model": model,
        "input": query,
        "tools": [{"type": "web_search", "user_location": {"type": "approximate", "country": country}}],
        "include": ["web_search_call.action.sources"],
        "max_output_tokens": 12000,
        "store": False,
    }
    if force:
        body["tool_choice"] = "required"  # make the model search even if it would answer from memory
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


QUOTA_CODES = {"insufficient_quota"}  # OpenAI error code when the account has no credits (HTTP 429)


def quota_error(e):
    """True when an API error says the credits ran out; read from the error code, not the message text."""
    if not isinstance(e, urllib.error.HTTPError):
        return False
    try:
        body = json.loads(e.read() or b"{}")
    except (ValueError, OSError):
        return False
    return (body.get("error") or {}).get("code") in QUOTA_CODES


def fits(spent, max_usd):
    """One more query fits the cap: worst case EST_PER_QUERY each. Shared with the preflight plan, so the plan
    stops where this loop stops (in cents: 0.1 + 0.1 + 0.1 > 0.3 in floats)."""
    return round(spent * 100, 6) + round(EST_PER_QUERY * 100) <= round(max_usd * 100)


def ledger_add(step, queries, usd, now=None):
    """One line per run in <key folder>/ledger/openai-ledger.csv: time, step, number of queries, USD.
    No query text and no site: those are client data and stay in out/."""
    import datetime
    d = key_dir() / "ledger"
    d.mkdir(parents=True, exist_ok=True)
    t = now or datetime.datetime.now().isoformat(timespec="minutes")
    with open(d / "openai-ledger.csv", "a", encoding="utf-8") as f:
        f.write(f"{t},{step},{queries},{usd:.4f}\n")


def read_queries(qfile):
    return [q.strip() for q in open(qfile, encoding="utf-8") if q.strip() and not q.startswith("#")]


def share(rows, key):
    """'k of N' over the answered runs of one query."""
    ok = [r for r in rows if not r.get("error")]
    return f"{sum(1 for r in ok if r[key])} of {len(ok)}"


def query_line(i, q, rows, planned):
    """The output line of one query: shares only, so a recheck sees a change only when a share moves."""
    ok = [r for r in rows if not r.get("error")]
    parts = [f"searched {share(rows, 'searched')}", f"cited {share(rows, 'cited')}",
             f"consulted {share(rows, 'consulted')}", f"named {share(rows, 'named')}"]
    if len(ok) < len(rows):
        parts.append(f"failed {len(rows) - len(ok)}")
    if len(rows) < planned:
        parts.append(f"stopped after {len(rows)} of {planned} runs")
    return f"[{i}] {q!r}: " + ", ".join(parts)


def domain_counts(rows):
    """Cited domains of one query with in how many answered runs each was cited, most first."""
    ok = [r for r in rows if not r.get("error")]
    n = {}
    for r in ok:
        for dm in r["cited_domains"].split():
            n[dm] = n.get(dm, 0) + 1
    return [f"{dm}  {k} of {len(ok)}" for dm, k in sorted(n.items(), key=lambda x: (-x[1], x[0]))]


def run(qfile, out_dir, model, max_usd, country, force=False, name=None, asker=ask, key=None, runs=1):
    """Exit code: 0 = ran (some runs may have failed, the output says how many);
    1 = every run failed, or the credits ran out mid-run (paid results are kept)."""
    if model not in PRICES:
        raise SystemExit(f"STOP: no price for {model}")
    queries = read_queries(qfile)
    key = key or read_key("openai-key", "OPENAI_API_KEY")
    os.makedirs(os.path.join(out_dir, "raw"), exist_ok=True)
    total, rows, stopped, capped, domains = 0.0, [], None, False, []
    for i, q in enumerate(queries, 1):
        qrows = []
        for r in range(1, runs + 1):
            if not fits(total, max_usd):
                print(f"STOP before query {i}, run {r}: the ${max_usd:g} cap "
                      f"(worst case ${EST_PER_QUERY:.2f} a run)")
                capped = True
                break
            try:
                resp = asker(q, model, country, key, force)
            except Exception as e:  # noqa: BLE001
                if quota_error(e):
                    stopped = (f"stopped: OpenAI credits ran out at query {i}, run {r}; "
                               f"{sum(1 for x in rows + qrows if not x.get('error'))} runs answered")
                    break
                qrows.append({"n": i, "run": r, "query": q, "error": str(e)})
                continue
            json.dump(resp, open(os.path.join(out_dir, "raw", f"{i:02d}-{r}.json"), "w"), indent=1)
            p = parse(resp, name)
            usd = cost(resp, model)
            total += usd
            qrows.append({"n": i, "run": r, "query": q,
                          "searched": any(o.get("type") == "web_search_call" for o in resp.get("output", [])),
                          "cited": len(p["target_cited"]) > 0, "cited_urls": " ".join(p["target_cited"]),
                          "consulted": len(p["target_consulted"]) > 0,
                          "consulted_only": " ".join(u for u in p["target_consulted"] if u not in p["target_cited"]),
                          "named": p["target_named"], "n_cited": len(p["cited"]),
                          "cited_domains": " ".join(p["cited_domains"]), "usd": round(usd, 4), "error": ""})
        if qrows:
            print(query_line(i, q, qrows, runs))
            for x in qrows:
                if x.get("error"):
                    print(f"  run {x['run']}: ERR {x['error']}")
            domains += [f"[{i}] {q}"] + [f"  {x}" for x in domain_counts(qrows)] + [""]
        rows += qrows
        if stopped or capped:
            break
    keys = ["n", "run", "query", "searched", "cited", "cited_urls", "consulted", "consulted_only", "named",
            "n_cited", "cited_domains", "usd", "error"]
    with open(os.path.join(out_dir, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in keys})
    Path(out_dir, "cited-domains.txt").write_text("\n".join(domains), encoding="utf-8")
    answered = sum(1 for r in rows if not r.get("error"))
    print(f"{answered} of {len(queries) * runs} runs answered ({len(queries)} queries x {runs})")
    if total > 0:
        ledger_add("forced" if force else "cited", answered, total)
    failed = len(rows) - answered
    if stopped:
        print(stopped)
    elif failed:
        print(f"{failed} of {len(rows)} runs failed")
    return 1 if stopped or (rows and failed == len(rows)) else 0


def selftest():
    global TARGET
    TARGET = "example.com"
    c = Checks()
    sample = {"output": [
        {"type": "web_search_call", "action": {"type": "search", "sources": [
            {"type": "url", "url": "https://example.com/guide/word-count/"},
            {"type": "url", "url": "https://www.other.org/articles/x?utm_source=openai"}]}},
        {"type": "web_search_call", "action": {"type": "open_page", "url": "https://blog.example.com/x/"}},
        {"type": "message", "content": [{"type": "output_text",
         "text": "Most novels run 70k-100k words (Example, Other).",
         "annotations": [
             {"type": "url_citation", "url": "https://www.other.org/articles/x?utm_source=openai"},
             {"type": "url_citation", "url": "https://www.other.org/articles/x?utm_source=openai"},
             {"type": "url_citation", "url": "https://blog.example.com/word-count/?utm_source=openai"}]}]}],
        "usage": {"input_tokens": 10000, "input_tokens_details": {"cached_tokens": 2000}, "output_tokens": 1000}}
    p = parse(sample, "Example")
    c.eq("cited: deduplicated, utm stripped", p["cited"], ["https://www.other.org/articles/x", "https://blog.example.com/word-count/"])
    c.eq("target cited via subdomain", p["target_cited"], ["https://blog.example.com/word-count/"])
    c.eq("target consulted (search sources)", p["target_consulted"], ["https://example.com/guide/word-count/"])
    c.eq("brand named in text", p["target_named"], True)
    c.eq("no brand given -> not named", parse(sample)["target_named"], False)
    c.eq("cited domains, www dropped", p["cited_domains"], ["other.org", "blog.example.com"])
    c.eq("look-alike domain is not the target", is_target("https://notexample.com/a"), False)
    # by hand: (8000 * 1.00 + 2000 * 0.05 + 1000 * 5.00) / 1e6 + 1 search * 0.01 = 0.0231
    c.eq("cost gpt-6.1-terra", round(cost(sample, "gpt-6.1-terra"), 6), 0.0231)

    import contextlib
    import io
    import tempfile

    def http(code, err_code):
        return urllib.error.HTTPError(API_URL, code, "x", {}, io.BytesIO(json.dumps({"error": {"code": err_code}}).encode()))

    def asker(fail_at, error):
        def a(q, *args):
            if int(q[1:]) in fail_at:
                raise error()
            return sample
        return a
    here = Path(__file__).resolve().parent.parent / "out"
    here.mkdir(exist_ok=True)
    old_keys = os.environ.get("SEO_AUDIT_KEYS")
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        os.environ["SEO_AUDIT_KEYS"] = str(Path(tmp) / "keys")
        qf = Path(tmp) / "q.txt"
        qf.write_text("q1\nq2\nq3\nq4\nq5\n", encoding="utf-8")

        def go(fail_at, error=lambda: OSError("timeout")):
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                code = run(str(qf), tmp, "gpt-6.1-terra", 10, "US", asker=asker(fail_at, error), key="test")
            return code, buf.getvalue(), sorted(x.name for x in (Path(tmp) / "raw").iterdir())
        code, out, _ = go({1, 2, 3, 4, 5})
        c.eq("every run failed -> exit 1", (code, "5 of 5 runs failed" in out), (1, True))
        code, out, _ = go({3})
        c.eq("1 of 5 failed -> exit 0 and a summary line", (code, "1 of 5 runs failed" in out), (0, True))
        for f in (Path(tmp) / "raw").iterdir():
            f.unlink()
        code, out, raw = go({2, 3, 4, 5}, lambda: http(429, "insufficient_quota"))
        c.eq("credits ran out at query 2: 1 result kept, nothing more asked, exit 1",
             (code, "stopped: OpenAI credits ran out at query 2, run 1; 1 runs answered" in out, raw, "[3]" in out),
             (1, True, ["01-1.json"], False))
        c.eq("a 429 rate limit is not 'credits ran out'", quota_error(http(429, "rate_limit_exceeded")), False)
        led = Path(tmp) / "keys" / "ledger" / "openai-ledger.csv"
        c.eq("ledger: time, step, queries, USD; no query text, no site",
             [ln.split(",")[1:] for ln in led.read_text().splitlines()][:1], [["cited", "4", "0.0924"]])  # run 2: 4 answered x 0.0231
        c.eq("ledger lives in the ledger/ subfolder, not in the key folder root", led.parent.name, "ledger")
        other = {**sample, "output": [sample["output"][0], {"type": "message", "content": [{
            "type": "output_text", "text": "Novels vary.", "annotations": [
                {"type": "url_citation", "url": "https://third.net/a"}]}]}]}

        def seq(*resps):
            it = iter(resps)
            return lambda *a: next(it)

        def go3(asker, qtext="q1\n", cap=10, runs=3):
            qf.write_text(qtext, encoding="utf-8")
            for f in (Path(tmp) / "raw").iterdir():
                f.unlink()
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                code = run(str(qf), tmp, "gpt-6.1-terra", cap, "US", asker=asker, key="test", runs=runs, name="Example")
            return code, buf.getvalue(), (Path(tmp) / "cited-domains.txt").read_text(encoding="utf-8")
        # by hand: runs 1 and 3 cite blog.example.com, run 2 cites only third.net; every run searched;
        # consulted (the target among the search sources): all 3, example.com/guide; named: runs 1 and 3
        code, out, doms = go3(seq(sample, other, sample))
        c.eq("3 runs of one query -> shares k of 3 in the output",
             out.splitlines()[0], "[1] 'q1': searched 3 of 3, cited 2 of 3, consulted 3 of 3, named 2 of 3")
        c.eq("cited domains with counts in their own file, not in the output",
             (doms.splitlines(), "other.org" in out, "$" in out),
             (["[1] q1", "  blog.example.com  2 of 3", "  other.org  2 of 3", "  third.net  1 of 3"], False, False))
        # by hand: $0.0231 a run, worst case $0.10 checked before each run, cap $0.14 in cents:
        # before run 1: 0 + 10 <= 14; run 2: 2.31 + 10 <= 14; run 3: 4.62 + 10 > 14 -> stop, query 2 never asked
        code, out, _ = go3(lambda *a: sample, "q1\nq2\n", cap=0.14)
        c.eq("cap reached in the middle of the repeats: shares of the runs done, stop named, next query not asked",
             (out.splitlines()[:2], "[2]" in out, sorted(x.name for x in (Path(tmp) / "raw").iterdir())),
             (["STOP before query 1, run 3: the $0.14 cap (worst case $0.10 a run)",
               "[1] 'q1': searched 2 of 2, cited 2 of 2, consulted 2 of 2, named 2 of 2, "
               "stopped after 2 of 3 runs"], False, ["01-1.json", "01-2.json"]))
        _, out1, doms1 = go3(seq(sample, other, other))
        third = {**other, "output": [sample["output"][0], {"type": "message", "content": [{
            "type": "output_text", "text": "Novels vary.", "annotations": [
                {"type": "url_citation", "url": "https://fourth.io/b"}]}]}]}
        _, out2, doms2 = go3(seq(third, sample, third))
        c.eq("recheck: cited 1 of 3 both times, other domains -> the compared output is the same",
             (out1 == out2, doms1 == doms2, "cited 1 of 3" in out1), (True, False, True))
    c.eq("cap 0.3 at 0.10 each: 3 queries fit (cents, not floats)",
         [fits(x / 10, 0.3) for x in range(4)], [True, True, True, False])
    if old_keys is None:
        os.environ.pop("SEO_AUDIT_KEYS", None)
    else:
        os.environ["SEO_AUDIT_KEYS"] = old_keys
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d  # noqa: E731
    TARGET = opt("--target", None)
    if not TARGET:
        sys.exit("--target example.com is required")
    sys.exit(run(a[0], a[1], opt("--model", "gpt-6.1-terra"), float(opt("--max-usd", "2.0")), opt("--country", "US"),
                 "--force-search" in a, opt("--name", None), runs=int(opt("--runs", "1"))))
