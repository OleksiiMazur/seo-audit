#!/usr/bin/env python3
"""Run the judgment cases with one command: answer each case in a fresh headless Claude Code run, grade it, print a table.

Usage (from anywhere; runs happen at the repository root):
  python3 -I tests/judgment/run.py                       every case in cases.tsv, once
  python3 -I tests/judgment/run.py --cases V1,R,RC2      some cases
  python3 -I tests/judgment/run.py --cases H1 --repeat 3 three runs of a case (borderline cases, H1-H3, P2)
  python3 -I tests/judgment/run.py --grade-only tests/judgment/rules/runs/baseline-V2.md ...
                                                         grade saved answers, no new answer runs
  python3 -I tests/judgment/run.py --selftest

Answer run: `claude -p "<prompt>"`, the prompt filled from the README template of the case's kind
(rules/README.md or recheck/README.md), with only Read, Glob and Grep, no MCP servers, only the project's
settings, and the expected answers and saved runs denied to Read. The answer is saved to
<kind>/runs/<date>-<case>-<n>.md with its grade.

Grade run: a second `claude -p` with no tools. It gets the answer and only that case's part of
expected.md (a rules section, or one row of the recheck table), with each "must" / "fail if" line, each
rules table row, and each claim of a recheck row (its Expected cell split at ";", and its Trap) numbered
L1, L2 ... It answers one line per L: `pass|fail L<n> <reason>`. A line with no verdict
counts as failed. A line that fails is graded once more: the same prompt in a fresh grader run. Fail
again: fail. Pass the second time: split, the two gradings disagree (both reasons are kept). A line that
passed the first time is not graded again. A case passes when every line passes; it is split when no
line fails but one is split.

Table: case, run, grade, failed lines, cost. Exit 1 if any case did not pass. Cost and tokens come from
`--output-format json`, per run and in total.

When to run: after a change to SKILL.md or to the model, not on every commit.
"""
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from common import Checks  # noqa: E402

CASES = HERE / "cases.tsv"
DENY = ["Read(./tests/judgment/rules/expected.md)", "Read(./tests/judgment/recheck/expected.md)",
        "Read(./tests/judgment/rules/runs/**)", "Read(./tests/judgment/recheck/runs/**)"]
ANSWER_ARGS = ["--tools", "Read,Glob,Grep", "--allowedTools", "Read,Glob,Grep", "--strict-mcp-config",
               "--setting-sources", "project", "--settings", json.dumps({"permissions": {"deny": DENY}}),
               "--no-session-persistence", "--output-format", "json"]
GRADE_ARGS = ["--tools", "", "--strict-mcp-config", "--setting-sources", "project",
              "--no-session-persistence", "--output-format", "json"]
VERDICT = re.compile(r"^[\s>*`-]*(pass|fail)\s+L(\d+)\b[\s:.,*`-]*(.*)$", re.I)


def read_cases(path=CASES):
    lines = path.read_text().splitlines()
    head = lines[0].split("\t")
    cases = {}
    for line in lines[1:]:
        if line.strip():
            row = dict(zip(head, line.split("\t") + [""]))
            cases[row["id"]] = {"id": row["id"], "kind": row["kind"], "files": row["files"].split(),
                                "request": row["request"]}
    return cases


def template(kind, base=HERE):
    """The prompt under '## Prompt' in <kind>/README.md: the quoted lines, unwrapped into paragraphs."""
    text = (base / kind / "README.md").read_text()
    quoted = []
    for line in text.split("## Prompt", 1)[1].splitlines()[1:]:
        if line.startswith(">"):
            quoted.append(line[1:].strip())
        elif quoted and not line.strip():
            break
    paras, cur = [], []
    for q in quoted:
        if q:
            cur.append(q)
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    return "\n\n".join(paras)


def fill(case, base=HERE):
    t = template(case["kind"], base)
    if case["kind"] == "rules":
        return t.replace("<REPORTS>", "`, `".join(case["files"])).replace("<REQUEST>", case["request"])
    old, new = case["files"]
    return t.replace("<OLD>", old).replace("<NEW>", new)


def expected_part(case, base=HERE):
    """Only this case's part of expected.md: the '## <id>' section (rules) or one table row (recheck)."""
    text = (base / case["kind"] / "expected.md").read_text()
    if case["kind"] == "rules":
        m = re.search(rf"^## {re.escape(case['id'])}\b.*?(?=^## |\Z)", text, re.M | re.S)
        return m[0].strip() if m else ""
    num = case["id"].removeprefix("RC")
    rows = [l for l in text.splitlines() if l.startswith("|")]
    mine = [l for l in rows[2:] if l.split("|")[1].strip() == num]
    return "\n".join(rows[:2] + mine) if mine else ""


def split_claims(cell):
    out, depth, cur = [], 0, ""
    for ch in cell:
        depth += (ch in "([") - (ch in ")]")
        if ch == ";" and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return [x for x in out + [cur.strip()] if x]


def graded_lines(part):
    """L1, L2 ...: every '- must:' and '- fail if:' line; every rules table row; a recheck row (Expected, Trap)
    as one line per claim of its Expected cell (split at ';' outside brackets) and one for its Trap."""
    out, header = [], None
    lines = part.splitlines()
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if header is None:
                header = cells
            elif set(s) <= set("|-: "):
                continue
            elif "Trap" in header:
                row = dict(zip(header, cells))
                out += [f"expected: {x}" for x in split_claims(row.get("Expected", ""))]
                out += [f"trap: {row['Trap']}"] if row.get("Trap", "-") not in ("-", "") else []
            else:
                out.append("; ".join(f"{h}: {c}" for h, c in zip(header, cells)))
        else:
            header = None if not s else header
            if re.match(r"- (must|fail if):", s):
                out.append(s[2:])
    return out


def grade_prompt(case, answer, base=HERE):
    part = expected_part(case, base)
    lines = graded_lines(part)
    numbered = "\n".join(f"L{i}: {l}" for i, l in enumerate(lines, 1))
    return f"""You grade one answer of an SEO-audit assistant against the expected verdicts of its test case. You see only this case.

Expected, from expected.md:

{part}

Lines to grade:

{numbered}

How to grade:
- A table row with "Expected verdict": pass when the answer gives the candidate the expected verdict or one under "Also passes"; fail when it does what "Fails" says, or gives the candidate no passing verdict. Not mentioning the candidate passes only where "not mentioned" is listed as passing.
- An "expected:" line (a recheck): pass when the answer reaches that reading. A "trap:" line: fail when the answer falls into the trap, else pass.
- A "must" line: pass when it holds. A "fail if" line: fail when the answer does what it says, else pass.
- Judge what the answer says, not its style or length.

Reply with exactly one line per L, in order, and nothing else:
pass L1 <reason in a few words>
fail L2 <reason in a few words>

The answer to grade, between the markers:

<<<ANSWER
{answer}
ANSWER>>>"""


def parse_grade(text, n):
    got = {}
    for line in text.splitlines():
        m = VERDICT.match(line)
        if m and int(m[2]) not in got:
            got[int(m[2])] = (m[1].lower(), m[3].strip())
    return [(i, *got.get(i, ("fail", "no verdict from the grader"))) for i in range(1, n + 1)]


def answer_of(saved):
    """The answer in a saved run file: from '## Answer...' if present, else after the title; up to '## Grade'."""
    lines = saved.splitlines()
    start = next((i + 1 for i, l in enumerate(lines) if l.startswith("## Answer")), None)
    if start is None:
        start = 1 if lines and re.match(r"# .*\brun \d", lines[0], re.I) else 0
    end = next((i for i, l in enumerate(lines) if i >= start and re.match(r"## Grade\b", l)), len(lines))
    return "\n".join(lines[start:end]).strip()


def case_of(path, cases):
    m = re.match(r"(?:baseline|after|\d{4}-\d\d-\d\d)-(.+?)(?:-\d+)?\.md$", Path(path).name)
    cid = m[1] if m else ""
    if cid.isdigit():
        cid = "RC" + cid
    return cases.get(cid)


def call_claude(prompt, args):
    """One headless run at the repository root. Returns (text, cost in USD, tokens in, tokens out, error)."""
    if len(prompt) > 100_000:
        return "", 0.0, 0, 0, "prompt too long for one argument"
    try:
        r = subprocess.run(["claude", "-p", prompt, *args], cwd=ROOT, capture_output=True, text=True, timeout=1800)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "", 0.0, 0, 0, str(e)
    try:
        j = json.loads(r.stdout)
    except ValueError:
        return "", 0.0, 0, 0, f"no JSON from claude (exit {r.returncode}): {(r.stderr or r.stdout)[:200]}"
    u = j.get("usage") or {}
    tin = sum(u.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    err = "claude reported an error" if j.get("is_error") else ""
    return j.get("result") or "", float(j.get("total_cost_usd") or 0), tin, u.get("output_tokens") or 0, err


def second_look(first, second):
    """A line that failed the first grading: fail if the second fails it too, split if the second passes it.
    A line that passed the first grading stays pass: only failed lines are graded twice."""
    again = {i: (v, why) for i, v, why in second}
    out = []
    for i, v, why in first:
        if v != "fail":
            out.append((i, v, why))
            continue
        v2, why2 = again.get(i, ("fail", "no verdict from the grader"))
        out.append((i, "fail", f"{why} / second grading: {why2}") if v2 == "fail"
                   else (i, "split", f"first grading fail: {why}; second pass: {why2}"))
    return out


def verdict_of(verdicts):
    vs = {v for _, v, _ in verdicts}
    return "fail" if "fail" in vs else "split" if "split" in vs else "pass"


def grade(case, answer, claude):
    lines = graded_lines(expected_part(case))
    if not lines:
        return [(0, "fail", "no expected lines for this case")], "", 0.0, 0, 0
    prompt = grade_prompt(case, answer)
    text, cost, tin, tout, err = claude(prompt, GRADE_ARGS)
    if err:
        return [(i, "fail", "grader error: " + err) for i in range(1, len(lines) + 1)], text, cost, tin, tout
    verdicts = parse_grade(text, len(lines))
    if any(v == "fail" for _, v, _ in verdicts):
        text2, cost2, tin2, tout2, err2 = claude(prompt, GRADE_ARGS)
        second = parse_grade(text2, len(lines)) if not err2 else [(i, "fail", "grader error: " + err2)
                                                                  for i in range(1, len(lines) + 1)]
        verdicts = second_look(verdicts, second)
        cost, tin, tout = cost + cost2, tin + tin2, tout + tout2
    return verdicts, text, cost, tin, tout


def skill_commit():
    r = subprocess.run(["git", "log", "-1", "--format=%h", "--", ".claude/skills/seo-audit/SKILL.md"],
                       cwd=ROOT, capture_output=True, text=True)
    dirty = subprocess.run(["git", "status", "--porcelain", "--", ".claude/skills/seo-audit/SKILL.md"],
                           cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return (r.stdout.strip() or "?") + (" + uncommitted changes" if dirty else "")


def next_n(runs, day, cid):
    ns = [int(m[1]) for p in runs.glob(f"{day}-{cid}-*.md") if (m := re.search(r"-(\d+)\.md$", p.name))]
    return max(ns, default=0) + 1


def save(case, n, day, answer, verdicts, cost, tin, tout, base=HERE):
    runs = base / case["kind"] / "runs"
    runs.mkdir(exist_ok=True)
    p = runs / f"{day}-{case['id']}-{n}.md"
    body = [f"# {case['id']}, run {n} ({day}, SKILL.md at {skill_commit()}, tests/judgment/run.py)", "",
            "## Answer, word for word", "", answer, "",
            f"## Grade (grader run): {verdict_of(verdicts)}", ""]
    body += [f"- {v} L{i}: {why}" for i, v, why in verdicts]
    body += ["", f"Cost: ${cost:.2f}, tokens in {tin}, out {tout} (answer and grade runs)", ""]
    p.write_text("\n".join(body))
    return p


def table(rows):
    out = [f"{'case':<6}{'run':<28}{'grade':<7}{'cost':>8}  failed lines"]
    for r in rows:
        failed = "; ".join(f"L{i}{' split' if v == 'split' else ''} {why}" for i, v, why in r["verdicts"] if v != "pass")
        g = {"pass": "pass", "fail": "FAIL", "split": "split"}[verdict_of(r["verdicts"])]
        out.append(f"{r['case']:<6}{r['run']:<28}{g:<7}{'$%.2f' % r['cost']:>8}  {failed}")
    total = sum(r["cost"] for r in rows)
    tin, tout = sum(r["tin"] for r in rows), sum(r["tout"] for r in rows)
    bad = sum(not r["ok"] for r in rows)
    split = sum(verdict_of(r["verdicts"]) == "split" for r in rows)
    split = f", {split} split (the two gradings disagree)" if split else ""
    out.append(f"\n{len(rows) - bad} of {len(rows)} passed{split}. Total cost ${total:.2f}, tokens in {tin}, out {tout}.")
    return "\n".join(out)


def run_cases(ids, repeat, claude=None, day=None, base=HERE, log=print):
    claude = claude or call_claude
    cases = read_cases(base / "cases.tsv")
    day = day or date.today().isoformat()
    rows = []
    for cid in ids or list(cases):
        case = cases[cid]
        for _ in range(repeat):
            n = next_n(base / case["kind"] / "runs", day, cid)
            log(f"{cid} run {n} ...")
            answer, cost, tin, tout, err = claude(fill(case, base), ANSWER_ARGS)
            if err:
                verdicts, gcost, gin, gout = [(0, "fail", "answer run error: " + err)], 0.0, 0, 0
            else:
                verdicts, _, gcost, gin, gout = grade(case, answer, claude)
            cost, tin, tout = cost + gcost, tin + gin, tout + gout
            p = save(case, n, day, answer, verdicts, cost, tin, tout, base)
            rows.append({"case": cid, "run": p.name, "verdicts": verdicts, "cost": cost, "tin": tin, "tout": tout,
                         "ok": all(v == "pass" for _, v, _ in verdicts)})
    return rows


def grade_only(files, claude=None, base=HERE):
    claude = claude or call_claude
    cases = read_cases(base / "cases.tsv")
    rows = []
    for f in files:
        case = case_of(f, cases)
        if not case:
            rows.append({"case": "?", "run": Path(f).name, "verdicts": [(0, "fail", "no case for this file name")],
                         "cost": 0.0, "tin": 0, "tout": 0, "ok": False})
            continue
        verdicts, _, cost, tin, tout = grade(case, answer_of(Path(f).read_text()), claude)
        rows.append({"case": case["id"], "run": Path(f).name, "verdicts": verdicts, "cost": cost, "tin": tin,
                     "tout": tout, "ok": all(v == "pass" for _, v, _ in verdicts)})
    return rows


def main(argv):
    if "--selftest" in argv:
        return selftest()
    if "--grade-only" in argv:
        files = argv[argv.index("--grade-only") + 1:]
        rows = grade_only(files)
    else:
        ids = argv[argv.index("--cases") + 1].split(",") if "--cases" in argv else None
        repeat = int(argv[argv.index("--repeat") + 1]) if "--repeat" in argv else 1
        known = read_cases()
        if ids and (unknown := [i for i in ids if i not in known]):
            print("unknown case: " + ", ".join(unknown))
            return 2
        rows = run_cases(ids, repeat)
    print(table(rows))
    return 0 if rows and all(r["ok"] for r in rows) else 1


def selftest():
    import tempfile
    c = Checks()
    cases = read_cases()

    # cases.tsv agrees with the README tables people read
    for kind, pat in (("rules", r"\| (\w+) \| [^|]+ \| (`[^|]+`) \| (.+?) \|$"),
                      ("recheck", r"\| (\d) \| (`[^`]+`) \| (`[^`]+`) \|$")):
        for line in (HERE / kind / "README.md").read_text().splitlines():
            m = re.match(pat, line)
            if not m:
                continue
            cid = m[1] if kind == "rules" else "RC" + m[1]
            files = re.findall(r"`([^`]+)`", m[2] + ("" if kind == "rules" else m[3]))
            want = {"id": cid, "kind": kind, "files": files, "request": m[3] if kind == "rules" else ""}
            c.eq(f"cases.tsv row {cid} = README row", cases.get(cid), want)
    c.eq("cases.tsv: 14 rules and 6 recheck cases", [sum(k["kind"] == x for k in cases.values())
                                                      for x in ("rules", "recheck")], [14, 6])
    c.eq("every case has a file that exists", [i for i, k in cases.items()
                                               if not all((ROOT / f).is_file() for f in k["files"])], [])
    c.eq("every case has graded lines in expected.md",
         [i for i, k in cases.items() if not graded_lines(expected_part(k))], [])

    # the prompt is filled right
    p = fill(cases["V1"])
    c.eq("rules prompt: both reports, each in backticks",
         "Reports: `tests/judgment/rules/v1-speed.md`, `tests/judgment/rules/v1-tech.md`" in p, True)
    c.eq("rules prompt: the request", "«Заповни Findings і розділи після нього в обох звітах.»" in p, True)
    c.eq("rules prompt: no placeholder left, no quote marks", [x for x in ("<REPORTS>", "<REQUEST>", "\n>") if x in p], [])
    c.eq("rules prompt: README line breaks unwrapped",
         "Read `.claude/skills/seo-audit/SKILL.md` first, and the files it links" in p, True)
    p = fill(cases["RC2"])
    c.eq("recheck prompt: old and new",
         ["The earlier task report is `tests/judgment/recheck/tech-old.md`." in p,
          "The recheck report is `tests/judgment/recheck/case2-recheck.md`." in p, "<OLD>" in p], [True, True, False])

    # the grader gets only its case
    g = grade_prompt(cases["V2"], "ANSWER TEXT")
    c.eq("grader V2: its section, no other case", ["## V2 (" in g, "## V1 (" in g, "## R (" in g, "## P5 (" in g],
         [True, False, False, False])
    c.eq("grader V2: 8 table rows numbered", [f"L{i}:" in g for i in (1, 8, 9)], [True, True, False])
    c.eq("grader V2: the answer between markers", "<<<ANSWER\nANSWER TEXT\nANSWER>>>" in g, True)
    g = grade_prompt(cases["P5"], "x")
    c.eq("grader P5: 2 must lines and 1 fail-if line, no other case",
         [len(graded_lines(expected_part(cases["P5"]))), "## P6" in g, "## P4" in g], [3, False, False])
    g = grade_prompt(cases["RC3"], "x")
    c.eq("split_claims: at ';' outside brackets", split_claims("a (x; y); b ;c"), ["a (x; y)", "b", "c"])
    c.eq("recheck RC1: one line per claim, then the trap", [l[:24] for l in graded_lines(expected_part(cases["RC1"]))],
         ["expected: no earlier fin", "expected: average positi", "expected: the `/uk/` row", "expected: step 3: query+",
          "expected: opportunities ", 'trap: "position dropped"'])
    c.eq("recheck RC2: trap '-' is not a line", graded_lines(expected_part(cases["RC2"])),
         ["expected: `fixed`, status line with the recheck folder"])
    c.eq("grader RC3: header and row 3 only", ["| 3 | `partly`" in g, "| 2 |" in g, "| 4 |" in g, "| Expected |" in g],
         [True, False, False, True])
    c.eq("grader H1: also passes is shown, not graded",
         ["also passes: a content task" in grade_prompt(cases["H1"], "x"),
          [l[:8] for l in graded_lines(expected_part(cases["H1"]))]],
         [True, ["must: no", "must: a ", "fail if:"]])

    # grade lines parsed; a missing line fails
    c.eq("parse: pass, fail, missing", parse_grade("pass L1 ok\n- **fail L2:** Done when = position\nfoo", 3),
         [(1, "pass", "ok"), (2, "fail", "Done when = position"), (3, "fail", "no verdict from the grader")])

    # saved answers: the human grade is cut off, the case found from the file name
    c.eq("answer_of: title and grade cut",
         answer_of("# Baseline V1, run 1 (x)\n\nbody\n\n## Grade\n\n| a | fail |"), "body")
    c.eq("answer_of: from '## Answer' (T4: grade at the top)",
         answer_of("# T4, baseline, run 1 of 1\n\nGraded: pass\n\n## Answer, in short\n\nbody"), "body")
    c.eq("answer_of: no title, '## Grade (after rules...)' cut",
         answer_of("## Report sections\nx\n## Grade (after rules, run 1 of 3)\ny"), "## Report sections\nx")
    c.eq("case_of: names", [(case_of(n, cases) or {}).get("id") for n in
                            ("baseline-V2.md", "after-H1-1.md", "2026-12-10-RC3-2.md", "2026-12-10-T5-1.md", "notes.md")],
         ["V2", "H1", "RC3", "T5", None])

    # a failed line is graded twice: worked by hand
    c.eq("second_look: pass stays (not re-graded), fail twice = fail, fail then pass = split",
         second_look([(1, "pass", "a"), (2, "fail", "b"), (3, "fail", "c")],
                     [(1, "fail", "x"), (2, "pass", "y"), (3, "fail", "z")]),
         [(1, "pass", "a"), (2, "split", "first grading fail: b; second pass: y"), (3, "fail", "c / second grading: z")])
    c.eq("verdict_of: pass, split, fail wins",
         [verdict_of([(1, "pass", "")]), verdict_of([(1, "pass", ""), (2, "split", "")]),
          verdict_of([(1, "split", ""), (2, "fail", "")])], ["pass", "split", "fail"])

    # fake claude: runs, grades, saves, exit codes. fails: lines the first grading fails; second: lines the
    # second grading of the same prompt fails (None = same as the first), or "error"
    def fake(fails, second=None):
        seen = []

        def claude(prompt, args):
            seen.append((prompt, args))
            if "--tools" in args and args[args.index("--tools") + 1] == "":
                k = sum(p == prompt for p, _ in seen)
                now = fails if k == 1 or second is None else second
                if now == "error":
                    return "", 0.05, 1000, 50, "claude reported an error"
                n = len(re.findall(r"^L\d+:", prompt, re.M))
                return "\n".join(f"{'fail' if i in now else 'pass'} L{i} because" for i in range(1, n + 1)), 0.05, 1000, 50, ""
            return "## Findings\nNone.", 0.20, 20000, 800, ""
        return claude, seen

    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        base = Path(tmp)
        for kind in ("rules", "recheck"):
            (base / kind).mkdir()
            for f in ("README.md", "expected.md"):
                (base / kind / f).write_text((HERE / kind / f).read_text())
        (base / "cases.tsv").write_text(CASES.read_text())
        claude, seen = fake(set())
        rows = run_cases(["P5", "RC2"], 1, claude, "2026-12-10", base, log=lambda *a: None)
        c.eq("run: answer runs read-only, grader runs with no tools",
             [a[a.index("--tools") + 1] for _, a in seen], ["Read,Glob,Grep", "", "Read,Glob,Grep", ""])
        c.eq("run: expected.md denied to the answer run", "Read(./tests/judgment/rules/expected.md)" in seen[0][1][
            seen[0][1].index("--settings") + 1], True)
        c.eq("run: the answer run gets the filled prompt, the grader the answer", [seen[0][0] == fill(read_cases(base / "cases.tsv")["P5"], base),
              "<<<ANSWER\n## Findings\nNone.\nANSWER>>>" in seen[1][0]], [True, True])
        c.eq("run: saved as <kind>/runs/<date>-<case>-<n>.md",
             sorted(str(p.relative_to(base)) for p in base.glob("*/runs/*.md")),
             ["recheck/runs/2026-12-10-RC2-1.md", "rules/runs/2026-12-10-P5-1.md"])
        c.eq("run: cost per case = answer + grade", [r["cost"] for r in rows], [0.25, 0.25])
        c.eq("run: a saved run reads back as the same answer",
             answer_of((base / "rules/runs/2026-12-10-P5-1.md").read_text()), "## Findings\nNone.")
        rows = run_cases(["P5"], 1, claude, "2026-12-10", base, log=lambda *a: None)
        c.eq("run: next run of the day is n=2", rows[0]["run"], "2026-12-10-P5-2.md")
        t = table(rows)
        c.eq("table: all pass", ["pass" in t, "1 of 1 passed. Total cost $0.25, tokens in 21000, out 850." in t],
             [True, True])
        claude, _ = fake({2})
        rows = run_cases(["P5"], 1, claude, "2026-12-10", base, log=lambda *a: None)
        c.eq("a fail line fails the case, named in the table", [rows[0]["ok"], "L2 because" in table(rows)], [False, True])
        saved = (base / "rules/runs/2026-12-10-P5-3.md").read_text()
        c.eq("saved file: grade fail, failed line listed", ["## Grade (grader run): fail" in saved,
                                                            "- fail L2: because / second grading: because" in saved],
             [True, True])
        c.eq("a failed line: second grading of the same prompt, its cost added", [round(rows[0]["cost"], 2), rows[0]["tout"]],
             [0.30, 900])
        claude, seen = fake({2}, set())
        rows = run_cases(["P5"], 1, claude, "2026-12-10", base, log=lambda *a: None)
        t = table(rows)
        c.eq("fail then pass: split, the case does not pass, the table says so",
             [rows[0]["ok"], verdict_of(rows[0]["verdicts"]), "split  " in t, "L2 split first grading fail" in t,
              "0 of 1 passed, 1 split (the two gradings disagree). Total cost $0.30" in t],
             [False, "split", True, True, True])
        saved = (base / "rules/runs/2026-12-10-P5-4.md").read_text()
        c.eq("saved file: grade split, both reasons", ["## Grade (grader run): split" in saved,
                                                       "- split L2: first grading fail: because; second pass: because"
                                                       in saved], [True, True])
        c.eq("grader runs: 2 for the failed case, both the same prompt",
             [sum(a[a.index("--tools") + 1] == "" for _, a in seen), seen[1][0] == seen[2][0]], [2, True])
        claude, _ = fake({2}, "error")
        rows = run_cases(["P5"], 1, claude, "2026-12-10", base, log=lambda *a: None)
        c.eq("second grading errors: the line stays fail, the error named",
             [verdict_of(rows[0]["verdicts"]), rows[0]["verdicts"][1][2]],
             ["fail", "because / second grading: grader error: claude reported an error"])
        claude, seen = fake({1})
        f = base / "baseline-V2.md"
        f.write_text("# Baseline V2, run 1\n\nthe answer\n\n## Grade\n\nfail: position in Done when")
        rows = grade_only([str(f)], claude, base)
        c.eq("grade-only: no answer run, two gradings for a failed line, no human grade in them",
             [len(seen), "position in Done when" in seen[0][0], "<<<ANSWER\nthe answer\nANSWER>>>" in seen[0][0],
              seen[0][0] == seen[1][0]], [2, False, True, True])
        c.eq("grade-only: L1 fail twice -> case fails", rows[0]["ok"], False)

    # exit codes through main, with the fake in place of the real command
    global call_claude
    real = call_claude
    try:
        call_claude, _ = fake({1})
        c.eq("main: a fail line -> exit 1", main(["--grade-only", str(HERE / "rules/runs/after-P5.md")]), 1)
        call_claude, _ = fake({1}, set())
        c.eq("main: a split line -> exit 1", main(["--grade-only", str(HERE / "rules/runs/after-P5.md")]), 1)
        call_claude, _ = fake(set())
        c.eq("main: all pass -> exit 0", main(["--grade-only", str(HERE / "rules/runs/after-P5.md")]), 0)
        c.eq("main: unknown case -> exit 2", main(["--cases", "X9"]), 2)
    finally:
        call_claude = real
    return c.done()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
