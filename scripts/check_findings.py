#!/usr/bin/env python3
"""Lint the findings of a report: form and numbers, not content. Run before a report goes to a person.

  check_findings.py <report.md>
  check_findings.py --selftest

Each "### " block under "## Findings" must have:
  1. every field of the finding format (SKILL.md);
  2. each number of its Seen line in the source the Seen line names: a file (path from the report folder
     or the repo root) or "step NN" (NN-*.txt next to a task report). Compared as tokens: 1,114 = 1114.
     A computed number carries its formula from source numbers: "5 % (25 of 545)"; the formula is checked;
  3. a Done when line with a command (in backticks) or a URL, and no position, impressions, clicks, CTR,
     citations, PageSpeed score, users or CrUX in it: those belong in Watch;
Anywhere in the report:
  4. a "Verdict:" line only from the closed list;
  5. no /home/ paths and no key values from the key folder.
One line per problem, exit 1. Limit: small numbers (0-10) are in almost any file, so a made-up small
number passes; the lint catches made-up specific numbers (2.7 s, 640).
"""
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from common import Checks, key_dir  # noqa: E402
from check_secrets import secret_values  # noqa: E402

FIELDS = ["Seen", "Why it matters", "Reproduce", "Owner to confirm", "Change", "Where", "Done when", "Who",
          "Effort", "Priority"]
VERDICTS = {"finding", "owner question", "observation", "dropped", "not checked"}
NOT_IN_DONE = re.compile(r"\b(positions?|impressions?|clicks?|ctr|cited|citations?|cites|pagespeed|score|users|crux)\b",
                         re.I)
NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
FORMULA = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(%?)\s*\((\d[\d,]*(?:\.\d+)?)\s*(?:of|/)\s*(\d[\d,]*(?:\.\d+)?)\)")


def norm(tok):
    """1,114 -> 1114; 2.70 -> 2.7; a trailing dot or comma dropped."""
    tok = tok.rstrip(".,")
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", tok):
        tok = tok.replace(",", "")
    if "." in tok:
        tok = tok.rstrip("0").rstrip(".")
    return tok


def numbers(text):
    return {norm(x) for x in NUM.findall(text)}


def section(text, title):
    m = re.search(rf"^## {re.escape(title)}\s*$", text, re.M)
    if not m:
        return ""
    nxt = re.search(r"^## ", text[m.end():], re.M)
    return text[m.end():m.end() + nxt.start()] if nxt else text[m.end():]


def blocks(part):
    """[(title, {field: value})] of the ### blocks."""
    out = []
    for chunk in re.split(r"^### ", part, flags=re.M)[1:]:
        lines = chunk.splitlines()
        fields = {}
        for ln in lines[1:]:
            m = re.match(r"([A-Z][A-Za-z ]+?):\s*(.*)", ln)
            if m:
                fields[m[1]] = m[2]
        out.append((lines[0].strip(), fields))
    return out


def source_file(src, folder):
    m = re.fullmatch(r"step (\d+)", src.strip())
    if m:
        hits = sorted(folder.glob(f"{int(m[1]):02d}-*.txt"))
        return hits[0] if hits else None
    for base in (folder, ROOT):
        p = base / src.strip().strip("`")
        if p.is_file():
            return p
    return None


def check_seen(seen, folder):
    """Problems of one Seen line."""
    m = re.search(r"\(([^()]*)\)\s*$", seen)
    if not m:
        return ["Seen has no (source, date) at the end"]
    src = source_file(m[1].split(",")[0], folder)
    if not src:
        return [f"Seen: source not found: {m[1].split(',')[0].strip()}"]
    have = numbers(src.read_text(encoding="utf-8", errors="replace"))
    claim, bad = seen[:m.start()], []
    for f in FORMULA.finditer(claim):
        val, pct, a, b = f[1], f[2], float(norm(f[3])), float(norm(f[4]))
        want = a / b * 100 if pct else a / b
        if b == 0 or abs(float(norm(val)) - want) > (0.5 if pct else 0.05 * max(want, 1)):
            bad.append(f"Seen: formula does not give {val}{pct}: ({f[3]} of {f[4]})")
        bad += [f"Seen: {x} is not in {src.name}" for x in (f[3], f[4]) if norm(x) not in have]
    rest = FORMULA.sub(" ", claim)
    bad += [f"Seen: {x} is not in {src.name}" for x in NUM.findall(rest) if norm(x) not in have]
    return bad


def lint(report, values=None):
    text = report.read_text(encoding="utf-8")
    folder, probs = report.parent, []
    found = blocks(section(text, "Findings"))
    for title, f in found:
        probs += [f"{title}: no {k} line" for k in FIELDS if not f.get(k)]
        if f.get("Seen"):
            probs += [f"{title}: {p}" for p in check_seen(f["Seen"], folder)]
        done = f.get("Done when", "")
        if done and not re.search(r"`[^`]+`|https?://", done):
            probs.append(f"{title}: Done when has no command (in backticks) or URL")
        if done and NOT_IN_DONE.search(done):
            probs.append(f"{title}: Done when names '{NOT_IN_DONE.search(done)[0]}': that goes in Watch")
    for n, ln in enumerate(text.splitlines(), 1):
        m = re.match(r"\s*Verdict:\s*`?([a-z ]+?)`?\s*$", ln)
        if ln.strip().startswith("Verdict:") and (not m or m[1] not in VERDICTS):
            probs.append(f"line {n}: verdict not in the list ({', '.join(sorted(VERDICTS))})")
        if "/home/" in ln:
            probs.append(f"line {n}: a /home/ path")
        if any(v in ln for v in (key_values() if values is None else values)):
            probs.append(f"line {n}: the value of a key from the key folder")
    return found, probs


def key_values():
    return secret_values(key_dir())


GOOD = """### Pages kept out of Google by noindex
Seen: noindex on 3 of 1,114 pages, LCP 2.7 s on /a/, 25 % (3 of 12) of the service pages (step 1, 2026-12-04)
Why it matters: Google does not show a noindex page.
Reproduce: `python3 -I scripts/run.py tech --sitemap https://ex.test/sitemap.xml`
Owner to confirm: whether the 3 pages should be found
Change: remove noindex from the service template
Where: service template; affected: 3 pages (/a/, /b/, /c/)
Done when: `python3 -I scripts/crawl.py --urls u.txt x.csv` shows noindex 0
Who: developer
Effort: S, one template setting
Priority: now
"""


def selftest():
    c = Checks()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "01-crawl.txt").write_text("pages 1114\nnoindex 3\nservice pages 12\nLCP 2.70 s on /a/\n", encoding="utf-8")
        (d / "notes.txt").write_text("width 640\n", encoding="utf-8")

        def run(body, extra=""):
            r = d / "report.md"
            r.write_text(f"# T\n\n## Findings\n\n{body}\n## Questions for the owner\n\n{extra}", encoding="utf-8")
            return lint(r, values=["sk-test-123456789012"])[1]
        c.eq("a correct finding: 1,114 = 1114, 2.7 = 2.70, formula checked", run(GOOD), [])
        c.eq("a number not in the source", run(GOOD.replace("LCP 2.7 s", "LCP 3.4 s")),
             ["Pages kept out of Google by noindex: Seen: 3.4 is not in 01-crawl.txt"])
        c.eq("a computed number without its formula",
             run(GOOD.replace("25 % (3 of 12)", "25 %")),
             ["Pages kept out of Google by noindex: Seen: 25 is not in 01-crawl.txt"])
        c.eq("a formula that does not give the number", run(GOOD.replace("25 % (3 of 12)", "40 % (3 of 12)")),
             ["Pages kept out of Google by noindex: Seen: formula does not give 40%: (3 of 12)"])
        c.eq("a right formula from numbers that are not in the source", run(GOOD.replace("(3 of 12)", "(4 of 16)")),
             ["Pages kept out of Google by noindex: Seen: 4 is not in 01-crawl.txt",
              "Pages kept out of Google by noindex: Seen: 16 is not in 01-crawl.txt"])
        c.eq("Done when: position 3", run(GOOD.replace("shows noindex 0", "shows position 3")),
             ["Pages kept out of Google by noindex: Done when names 'position': that goes in Watch"])
        c.eq("Done when without a command or URL", run(GOOD.replace(
            "`python3 -I scripts/crawl.py --urls u.txt x.csv` shows noindex 0", "the developer says so")),
            ["Pages kept out of Google by noindex: Done when has no command (in backticks) or URL"])
        c.eq("a finding without Reproduce", run("\n".join(x for x in GOOD.splitlines() if not x.startswith("Reproduce"))),
             ["Pages kept out of Google by noindex: no Reproduce line"])
        c.eq("source as a file next to the report; a missing source",
             (run(re.sub(r"Seen: .*", "Seen: image width 640 on /a/ (notes.txt, 2026-12-04)", GOOD)),
              run(GOOD.replace("(step 1, 2026-12-04)", "(step 7, 2026-12-04)"))),
             ([], ["Pages kept out of Google by noindex: Seen: source not found: step 7"]))
        c.eq("verdict outside the list; a /home/ path; a key value",
             run(GOOD, "Verdict: owner question\nVerdict: maybe\nsee /home/x/out\nkey sk-test-123456789012\n"),
             ["line 20: verdict not in the list (dropped, finding, not checked, observation, owner question)",
              "line 21: a /home/ path", "line 22: the value of a key from the key folder"])
        c.eq("no findings ('None'): nothing to lint", run("None\n"), [])
    return c.done()


def main(argv):
    if argv == ["--selftest"]:
        return selftest()
    if len(argv) != 1:
        print(__doc__)
        return 2
    found, probs = lint(Path(argv[0]))
    for p in probs:
        print(p)
    print(f"{len(found)} findings, {len(probs)} problems")
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
