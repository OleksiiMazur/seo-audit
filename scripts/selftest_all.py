#!/usr/bin/env python3
"""Run every script's self-test. Run this before any audit: a script that fails here is not used on a real site."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = ["common.py", "check_secrets.py", "page.py", "crawl.py", "template_compare.py", "links.py", "sf.py",
           "trace_window.py", "psi.py", "speed_tree.py", "gsc.py", "ai_access.py", "ai_citations.py", "preflight.py", "guard_out.py", "check_findings.py", "run.py",
           "../tests/judgment/run.py"]

bad = []
for s in SCRIPTS:
    args = [sys.executable, "-I", str(HERE / s)] + ([] if s == "common.py" else ["--selftest"])
    r = subprocess.run(args, capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["(no output)"])[-1]
    print(f"{'ok  ' if r.returncode == 0 else 'FAIL'} {s:<20} {last}")
    if r.returncode:
        bad.append(s)
        print(r.stdout + r.stderr)
print("all self-tests passed" if not bad else f"FAILED: {', '.join(bad)}")
sys.exit(1 if bad else 0)
