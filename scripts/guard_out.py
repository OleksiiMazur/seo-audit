#!/usr/bin/env python3
"""Claude Code hook (PreToolUse on Edit, Write, NotebookEdit; .claude/settings.json): raw data stays as run.py wrote it.

Inside a run folder (out/<host>/<date>-<task>.../) only two places may be written:
  report.md   (the part above "## Findings" is checked by `run.py verify`)
  extra/...   (the agent's own deeper checks)
Everything else there (step outputs, CSV, JSON, manifest.sha256) is blocked, with exit 2 and the reason.
Outside run folders, out/<host>/ stays writable: the final report, context.md, input files (queries, URL lists).

Limit: Bash commands (sed -i, >) are not parsed; `run.py verify` catches those edits afterwards.

  guard_out.py              (reads the hook JSON on stdin)
  guard_out.py --selftest
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN_DIR = re.compile(r"\d{4}-\d{2}-\d{2}-[a-z]")
MSG = ("blocked: {rel} is raw output of a run. Do not edit it. Instead: run the task again (a new folder), "
       "or write the manual check with its command under extra/ or in the report below '## Findings', "
       "or note a tool defect.")


def blocked(path, root=ROOT):
    """None when the path may be written, else the reason."""
    p = Path(path).resolve()
    out = (root / "out").resolve()
    if out not in p.parents:
        return None
    parts = p.relative_to(out).parts
    if len(parts) < 3 or not RUN_DIR.match(parts[1]):
        return None
    rest = parts[2:]
    if rest == ("report.md",) or (rest[0] == "extra" and len(rest) > 1):
        return None
    return MSG.format(rel=p.relative_to(root).as_posix())


def selftest():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from common import Checks
    c = Checks()
    r = Path("/repo")
    run = "/repo/out/h/2026-12-04-tech/"
    cases = {
        run + "01-crawl.txt": True, run + "crawl.csv": True, run + "manifest.sha256": True,
        "/repo/out/h/2026-12-04-speed-2/psi/a_mobile_1.json": True,
        "/repo/out/h/x/../2026-12-04-tech/01-crawl.txt": True,
        run + "extra": True,
        run + "report.md": False, run + "extra/inspect.txt": False, "/repo/out/h/2026-12-04-report.md": False,
        "/repo/out/h/context.md": False, "/repo/out/h/queries.txt": False, "/repo/out/h/inputs/urls.txt": False,
        "/repo/scripts/run.py": False,
    }
    c.eq("block raw run output; allow report.md, extra/, final report, context.md, inputs, code",
         {k: bool(blocked(k, r)) for k in cases}, cases)
    c.eq("the reason names the file", blocked(run + "crawl.csv", r).split(" is ")[0], "blocked: out/h/2026-12-04-tech/crawl.csv")
    return c.done()


def main():
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    try:
        data = json.load(sys.stdin)
    except ValueError:
        sys.exit(0)
    ti = data.get("tool_input") or {}
    path = ti.get("file_path") or ti.get("notebook_path")
    if not path:
        sys.exit(0)
    if not Path(path).is_absolute():
        path = Path(data.get("cwd") or ".") / path
    why = blocked(path)
    if why:
        print(why, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
