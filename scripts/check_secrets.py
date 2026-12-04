#!/usr/bin/env python3
"""Stop secrets and private data from entering git. Runs as the pre-commit hook (hooks/pre-commit).

  check_secrets.py --staged     staged files (what the next commit would contain)
  check_secrets.py --all        every tracked file in the working tree
  check_secrets.py --history    every line ever added in git history (run before the first push)
  check_secrets.py --selftest

Blocks a file or line when it has:
  1. a known key format (OpenAI, Google API, GitHub, Slack, AWS, private key blocks, service-account JSON);
  2. a generic `api_key = "long literal"` assignment;
  3. a key-like file name (*.pem, *-sa.json, .env, psi-key ...);
  4. the exact value of any key in the key folder ($SEO_AUDIT_KEYS, default ~/.config/seo-audit),
     including the private_key inside a service-account JSON;
  5. a line from <key folder>/denylist: private words (client names, personal e-mails), case-insensitive.
The denylist and the keys stay outside the repo, so the guard itself reveals nothing.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Checks, key_dir  # noqa: E402

PATTERNS = {
    "OpenAI key": r"\bsk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}\b",
    "private key block": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "service-account key id": r"\"private_key_id\"\s*:\s*\"[0-9a-f]{16,}\"",
    "GitHub token": r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    "Slack token": r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    "AWS key id": r"\bAKIA[0-9A-Z]{16}\b",
    "bearer literal": r"Bearer [A-Za-z0-9._~+/-]{30,}",
    "assigned secret": r"(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d)\b\s*[:=]\s*[\"'][^\"'\s]{16,}[\"']",
}
RX = {k: re.compile(v) for k, v in PATTERNS.items()}
BAD_NAMES = re.compile(r"(?i)(\.pem|\.p12|\.key|-sa\.json|credentials.*\.json|^\.env(\..+)?|(^|[-_.])(key|token|secret)s?)$")
ALLOWED_NAMES = {".env.example"}


def secret_values(folder):
    """Exact key values from the key folder (min 12 chars, so short words are not blocked)."""
    vals = []
    if not folder.is_dir():
        return vals
    for p in folder.iterdir():
        if not p.is_file() or p.name == "denylist":
            continue
        text = p.read_text(errors="replace").strip()
        try:
            d = json.loads(text)
            vals += [d[k] for k in ("private_key", "private_key_id", "client_secret") if isinstance(d, dict) and d.get(k)]
            if isinstance(d, dict) and d.get("private_key"):
                # PEM body lines, in case the key is pasted without the header
                vals += [ln for ln in d["private_key"].splitlines() if len(ln) >= 40]
        except ValueError:
            vals.append(text)
            for ln in text.splitlines():  # multi-line files: each line, and the value of key=value / key: value
                vals.append(ln.strip())
                vals.append(re.split(r"[=:]", ln, maxsplit=1)[-1].strip().strip("\"'"))
    return sorted({v for v in vals if len(v) >= 12})


def denylist(folder):
    p = folder / "denylist"
    if not p.exists():
        return []
    return [ln.strip().lower() for ln in p.read_text().splitlines() if ln.strip() and not ln.startswith("#")]


def scan(name, text, values, deny):
    """List of (where, why). Never prints the secret itself."""
    hits = []
    base = Path(name).name
    if base not in ALLOWED_NAMES and BAD_NAMES.search(base):
        hits.append((name, "key-like file name"))
    for n, line in enumerate(text.splitlines(), 1):
        for why, rx in RX.items():
            if rx.search(line):
                hits.append((f"{name}:{n}", why))
        for v in values:
            if v in line:
                hits.append((f"{name}:{n}", "exact value of a key from the key folder"))
        low = line.lower()
        for w in deny:
            if w in low:
                hits.append((f"{name}:{n}", f"denylist word #{deny.index(w) + 1}"))
    return hits


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def targets(mode):
    """(name, text) pairs to scan."""
    if mode == "--staged":
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z").decode().split("\0")
        return [(n, git("show", f":{n}").decode("utf-8", "replace")) for n in names if n]
    if mode == "--all":
        names = git("ls-files", "-z").decode().split("\0")
        return [(n, Path(n).read_text(errors="replace")) for n in names if n and Path(n).is_file()]
    if mode == "--history":
        out, cur = [], None
        for ln in git("log", "-p", "--all", "--no-color", "--format=commit %H").decode("utf-8", "replace").splitlines():
            if ln.startswith("+++ b/"):
                cur = [ln[6:], []]
                out.append(cur)
            elif cur and ln.startswith("+") and not ln.startswith("+++"):
                cur[1].append(ln[1:])
        return [(f"history:{n}", "\n".join(lines)) for n, lines in out]
    sys.exit(__doc__)


def main(mode):
    folder = key_dir()
    values, deny = secret_values(folder), denylist(folder)
    hits = [h for name, text in targets(mode) for h in scan(name, text, values, deny)]
    if not deny:
        print(f"note: no denylist at {folder / 'denylist'} (private words are not checked)")
    if hits:
        for where, why in hits:
            print(f"BLOCKED {where}: {why}")
        print("Nothing committed. Remove the value (keys belong in the key folder, see README).")
        return 1
    print(f"check_secrets {mode}: clean ({len(values)} key values, {len(deny)} denylist words checked)")
    return 0


def selftest():
    import tempfile
    c = Checks()
    fake = {  # built at runtime so this file never contains a real-looking key
        "OpenAI key": "sk-" + "proj-" + "A1b2C3d4" * 4,
        "Google API key": "AI" + "za" + "S" * 35,
        "private key block": "-----BEGIN " + "PRIVATE KEY-----",
        "GitHub token": "gh" + "p_" + "x" * 36,
        "assigned secret": "api_key = " + "'" + "q" * 20 + "'",
    }
    for why, s in fake.items():
        c.eq(f"detects {why}", [w for _, w in scan("a.py", "x = 1\n" + s, [], [])], [why])
    c.eq("clean code passes", scan("a.py", "key = read_key('psi-key', 'PSI_API_KEY')\ntoken = r['access_token']", [], []), [])
    c.eq("file names", [bool(BAD_NAMES.search(n)) for n in ("psi-key", "gsc-sa.json", ".env", "x.pem", "keys.py", ".env.example")],
         [True, True, True, True, False, True])
    c.eq(".env.example allowed", scan(".env.example", "", [], []), [])
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "psi-key").write_text("Zz9" * 8 + "\n")
        (d / "gsc-sa.json").write_text(json.dumps({"type": "service_account", "private_key": "-----X-----\n" + "M" * 64 + "\n-----Y-----"}))
        (d / "denylist").write_text("# private\nAcme GmbH\n")
        (d / "shop").write_text("user=someone\npassword = 'Pw0rd-long-enough-1'\n")
        vals, deny = secret_values(d), denylist(d)
    c.eq("key-folder value found", [w for _, w in scan("r.md", "see " + "Zz9" * 8, vals, deny)],
         ["exact value of a key from the key folder"])
    c.eq("value from a key=value line found", len(scan("n.md", "login with Pw0rd-long-enough-1", vals, deny)), 1)
    c.eq("service-account PEM line found", len(scan("r.md", "M" * 64, vals, deny)) >= 1, True)
    c.eq("denylist, case-insensitive", [w for _, w in scan("r.md", "Report for ACME gmbh", vals, deny)], ["denylist word #1"])
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(a[0] if a else "--staged"))
