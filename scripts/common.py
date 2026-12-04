"""Shared helpers: key lookup outside the repo, polite fetching, a tiny self-test runner.

Keys never live in this repo. Each script asks for a key by name and gets it from
an environment variable or from a file in the key folder:
    $SEO_AUDIT_KEYS (default ~/.config/seo-audit)/<name>
"""
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

UA = "Mozilla/5.0 (compatible; seo-audit/0.1; +https://github.com/OleksiiMazur/seo-audit)"


def key_dir():
    return Path(os.environ.get("SEO_AUDIT_KEYS", "~/.config/seo-audit")).expanduser()


def key_file(name):
    return key_dir() / name


def read_key(name, env=None):
    """Key value from $env if set, else from the key folder. Exits with a hint if missing."""
    if env and os.environ.get(env):
        return os.environ[env].strip()
    p = key_file(name)
    if not p.exists():
        sys.exit(f"no key: set ${env} or put it in {p} (chmod 600). See README, 'Keys'.")
    return p.read_text().strip()


class Fetcher:
    """One GET at a time with a pause between requests; on 429/503 waits (Retry-After) and retries once.
    Many sites rate-limit parallel crawling; an audit must not look like an attack."""

    def __init__(self, delay=1.0, ua=UA, timeout=30, sleep=time.sleep, opener=None):
        self.delay, self.ua, self.timeout, self.sleep = delay, ua, timeout, sleep
        self.opener = opener or urllib.request.urlopen
        self._last = None

    def get(self, url):
        """(status, final_url, text). Network errors -> (\"ERR <reason>\", \"\", \"\")."""
        for attempt in (1, 2):
            if self._last is not None:
                self.sleep(self.delay)
            self._last = url
            req = urllib.request.Request(url, headers={"User-Agent": self.ua})
            try:
                with self.opener(req, timeout=self.timeout) as r:
                    return r.status, r.geturl(), r.read().decode("utf-8", "replace")
            except urllib.error.HTTPError as e:
                if e.code in (429, 503) and attempt == 1:
                    wait = e.headers.get("Retry-After", "") if e.headers else ""
                    self.sleep(int(wait) if wait.isdigit() else 30)
                    continue
                return e.code, url, ""
            except Exception as e:  # noqa: BLE001 - timeouts, DNS, TLS
                return f"ERR {e.__class__.__name__}", "", ""
        return 429, url, ""


def load(src, fetcher=None):
    """HTML from a URL or a local file."""
    if src.startswith(("http://", "https://")):
        status, _, text = (fetcher or Fetcher(delay=0)).get(src)
        if status != 200:
            sys.exit(f"{src}: HTTP {status}")
        return text
    return Path(src).read_text(encoding="utf-8", errors="replace")


FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


class Checks:
    """Collect (name, got, want) and print PASS/FAIL. Exit code 1 if anything failed."""

    def __init__(self):
        self.rows = []

    def eq(self, name, got, want):
        self.rows.append((name, got == want, got, want))

    def done(self):
        bad = 0
        for name, ok, got, want in self.rows:
            bad += not ok
            print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"\n     got:  {got!r}\n     want: {want!r}"))
        print(f"selftest {len(self.rows) - bad}/{len(self.rows)}")
        return 1 if bad else 0


def selftest():
    c = Checks()
    slept = []

    class Resp:
        def __init__(self, status, body=b"ok"):
            self.status, self.body = status, body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def geturl(self):
            return "https://x.test/final"

        def read(self):
            return self.body

    calls = iter([urllib.error.HTTPError("u", 429, "slow down", {"Retry-After": "7"}, None), Resp(200)])

    def opener(req, timeout):
        r = next(calls)
        if isinstance(r, Exception):
            raise r
        return r

    f = Fetcher(delay=1.5, sleep=slept.append, opener=opener)
    c.eq("429 -> wait Retry-After, retry, 200", f.get("https://x.test/"), (200, "https://x.test/final", "ok"))
    c.eq("pauses: Retry-After 7, then delay 1.5", slept, [7, 1.5])
    os.environ["SEO_AUDIT_TEST_KEY"] = " abc \n"
    c.eq("key from env, trimmed", read_key("nope", "SEO_AUDIT_TEST_KEY"), "abc")
    return c.done()


if __name__ == "__main__":
    sys.exit(selftest())
