"""Shared helpers: key lookup outside the repo, polite fetching, a tiny self-test runner.

Keys never live in this repo. Each script asks for a key by name and gets it from
an environment variable or from a file in the key folder:
    $SEO_AUDIT_KEYS (default ~/.config/seo-audit)/<name>
"""
import gzip
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit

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


class _Hops(urllib.request.HTTPRedirectHandler):
    """Follows redirects like urllib does, and writes down the code of every step."""

    def __init__(self):
        self.codes = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.codes.append(code)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def unpack(body, packed):
    """The body without the server's Content-Encoding. Some servers compress even when not asked to; read as text,
    such a page has no title, no H1 and no links. Raises when it cannot be unpacked."""
    if packed in ("", "identity") or (packed in ("gzip", "x-gzip") and body[:2] != b"\x1f\x8b"):
        return body
    if packed in ("gzip", "x-gzip"):
        return gzip.decompress(body)
    raise ValueError(packed)


class Fetcher:
    """One GET at a time with a pause between requests; on 429/503 waits (Retry-After) and retries once.
    Many sites rate-limit parallel crawling; an audit must not look like an attack.
    After each request: last_hops = redirect codes in order ([301, 302]), last_headers = the final
    answer's headers ({lowercase name: [values]})."""

    def __init__(self, delay=1.0, ua=UA, timeout=30, sleep=time.sleep, opener=None):
        self.delay, self.ua, self.timeout, self.sleep = delay, ua, timeout, sleep
        self.chain = _Hops()
        self.opener = opener or urllib.request.build_opener(self.chain).open
        self._last = None
        self.last_hops, self.last_headers = [], {}

    @staticmethod
    def _headers(h):
        if not h:
            return {}
        return {k.lower(): h.get_all(k) if hasattr(h, "get_all") else [h[k]] for k in dict.fromkeys(h.keys())}

    def get_bytes(self, url):
        """(status, final_url, body bytes). Network errors -> (\"ERR <reason>\", \"\", b\"\").
        An address in letters goes out percent-encoded; without a redirect, final_url is the address as given."""
        wire = url if url.isascii() and " " not in url else ascii_url(url)
        for attempt in (1, 2):
            if self._last is not None:
                self.sleep(self.delay)
            self._last = url
            self.chain.codes, self.last_headers = [], {}
            req = urllib.request.Request(wire, headers={"User-Agent": self.ua})
            try:
                with self.opener(req, timeout=self.timeout) as r:
                    self.last_hops, self.last_headers = list(self.chain.codes), self._headers(getattr(r, "headers", None))
                    final, body = r.geturl(), r.read()
                    packed = " ".join(self.last_headers.get("content-encoding", [])).strip().lower()
                    try:
                        body = unpack(body, packed)
                    except (OSError, EOFError, ValueError):
                        return f"ERR cannot unpack {packed}", "", b""
                    return r.status, url if final == wire else final, body
            except urllib.error.HTTPError as e:
                self.last_hops, self.last_headers = list(self.chain.codes), self._headers(e.headers)
                if e.code in (429, 503) and attempt == 1:
                    wait = e.headers.get("Retry-After", "") if e.headers else ""
                    self.sleep(int(wait) if wait.isdigit() else 30)
                    continue
                return e.code, url, b""
            except Exception as e:  # noqa: BLE001 - timeouts, DNS, TLS
                self.last_hops = list(self.chain.codes)
                return f"ERR {e.__class__.__name__}", "", b""
        return 429, url, b""

    def get(self, url):
        """(status, final_url, text). Network errors -> (\"ERR <reason>\", \"\", \"\")."""
        status, final, body = self.get_bytes(url)
        return status, final, body.decode("utf-8", "replace")


def percent(s):
    """A path or query in one spelling (RFC 3986): letters outside ASCII and spaces percent-encoded, hex in
    capitals, plain characters not encoded (%7E is ~). An encoded sign stays encoded: %2F never becomes a slash."""
    plain = lambda m: c if re.match(r"[A-Za-z0-9._~-]", c := chr(int(m[1], 16))) else m[0].upper()  # noqa: E731
    return re.sub(r"%([0-9a-fA-F]{2})", plain, quote(s, safe="%/:=&?~+!$,;'@()*[]|"))


def ascii_url(url):
    """The address as it goes over the wire: path and query as percent() writes them, an umlaut domain as xn--."""
    u = urlsplit(url)
    label = lambda s: s if s.isascii() else "xn--" + unicodedata.normalize("NFC", s.lower()).encode("punycode").decode()  # noqa: E731
    return u._replace(netloc=".".join(map(label, u.netloc.split("."))), path=percent(u.path), query=percent(u.query)).geturl()


def address(url):
    """What makes two addresses the same page: scheme and host without case; a trailing slash and a #fragment
    do not count; letters and their percent-encoded form are one spelling, /./a/ is /a/."""
    u = urlsplit(ascii_url(url))
    path = urljoin("https://x/", u.path)[len("https://x"):] if "/." in u.path else u.path
    return u.scheme.lower(), u.netloc.lower(), path.rstrip("/"), u.query


def canonical_elsewhere(page_url, canonical):
    """True when the canonical names another URL than the page (the rule of address()). A relative href is
    resolved against the page URL."""
    if not canonical or not canonical.strip():
        return False
    return address(page_url) != address(urljoin(page_url, canonical.strip()))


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

    # canonical: by hand, a relative href is resolved against the page URL before comparing
    page_url = "https://E.test/a/"
    c.eq("canonical: relative to itself, host case, no slash, #fragment -> not elsewhere",
         [canonical_elsewhere(page_url, x) for x in ("/a/", "https://e.TEST/a", "/a/#top", "", "a")],
         [False, False, False, False, True])  # "a" from /a/ is /a/a
    c.eq("canonical: relative to another page, other host, other query -> elsewhere",
         [canonical_elsewhere(page_url, x) for x in ("/b/", "https://www.e.test/a/", "/a/?p=2")],
         [True, True, True])
    # one address in two spellings: letters, or percent-encoded (к = %D0%BA, ü = %C3%BC); bücher = xn--bcher-kva
    c.eq("canonical: the same address in letters and percent-encoded, either way round, hex in any case, an umlaut "
         "domain as xn-- -> not elsewhere",
         [canonical_elsewhere(*x) for x in (("https://e.test/%d0%ba/", "https://e.test/к/"),
                                            ("https://e.test/к/", "/%D0%BA/"),
                                            ("https://e.test/%d0%ba/", "/%D0%BA/"),
                                            ("https://e.test/?q=%c3%bc", "/?q=ü"), ("https://e.test/%7Ea/", "/~a/"),
                                            ("https://xn--bcher-kva.test/", "https://Bücher.test/"))],
         [False] * 6)
    c.eq("canonical: /./a/ and /b/../a/ are /a/ -> not elsewhere",
         [canonical_elsewhere("https://e.test/a/", "https://e.test" + x) for x in ("/./a/", "/b/../a/", "/.a/")],
         [False, False, True])
    c.eq("canonical: other letters, or %2F against a real slash, is another address -> elsewhere",
         [canonical_elsewhere("https://e.test/%d0%ba/", "/м/"), canonical_elsewhere("https://e.test/a%2Fb/", "/a/b/")],
         [True, True])

    # a real local server (127.0.0.1, no internet): 301 -> 302 -> 200, headers, bytes
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            to = {"/r1": (301, "/r2"), "/r2": (302, "/ok")}.get(self.path)
            if to:
                self.send_response(to[0])
                self.send_header("Location", to[1])
                self.end_headers()
                return
            body = gzip.compress(b"<urlset/>" if self.path == "/s.xml.gz" else "schön".encode()) \
                if self.path in ("/s.xml.gz", "/packed", "/cut") else b"fine"
            body = body[:-9] if self.path == "/cut" else body
            self.send_response(200 if self.path in ("/ok", "/s.xml.gz", "/%C3%B6ffnung/", "/a%20b/?q=%C3%BC",
                                                "/packed", "/cut", "/br", "/plain") else 404)
            packed = {"/packed": "gzip", "/cut": "gzip", "/br": "br", "/plain": "gzip"}.get(self.path)
            if packed:
                self.send_header("Content-Encoding", packed)
            if self.path == "/ok":
                self.send_header("X-Robots-Tag", "noindex")
                self.send_header("X-Robots-Tag", "otherbot: nofollow")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    f = Fetcher(delay=0)
    f.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), f.chain).open  # no proxy for 127.0.0.1
    got = f.get(base + "/r1")
    c.eq("redirects: 301 -> 302 -> 200, final URL, the codes in order",
         (got, f.last_hops), ((200, base + "/ok", "fine"), [301, 302]))
    c.eq("headers of the last answer, a repeated header kept as a list",
         f.last_headers.get("x-robots-tag"), ["noindex", "otherbot: nofollow"])
    f.get(base + "/ok")
    c.eq("no redirect -> no hops", f.last_hops, [])
    c.eq("get_bytes: a gzip body unchanged (get would decode it to text)",
         f.get_bytes(base + "/s.xml.gz")[2][:2], b"\x1f\x8b")
    c.eq("a page the server compresses although we did not ask is unpacked; 'gzip' said of a plain body: taken as it is",
         [f.get(base + x)[::2] for x in ("/packed", "/plain")], [(200, "schön"), (200, "fine")])
    c.eq("a compressed page that cannot be unpacked is an error, not a page without a title",
         [f.get(base + x) for x in ("/br", "/cut")], [("ERR cannot unpack br", "", ""), ("ERR cannot unpack gzip", "", "")])
    c.eq("an address in letters or with a space is fetched percent-encoded; the final URL stays as it was asked, so "
         "it does not look like a redirect",
         [f.get(base + x)[:2] for x in ("/öffnung/", "/a b/?q=ü")],
         [(200, base + "/öffnung/"), (200, base + "/a b/?q=ü")])
    c.eq("404: status, empty body, hops reset", (f.get(base + "/nope")[0], f.last_hops), (404, []))
    srv.shutdown()
    return c.done()


if __name__ == "__main__":
    sys.exit(selftest())
