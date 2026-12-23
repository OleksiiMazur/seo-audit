#!/usr/bin/env python3
"""One page, read from its HTML: what delays rendering, SEO tags, headings, words, structured data.

  page.py <url-or-file.html> [--links] [--owner-permission]
  page.py --selftest

Output is JSON. Everything here is what the HTML says; it does not measure speed
(use psi.py for that). Script modes: BLOCKING = classic <script src> in <head>,
the browser stops parsing until it is downloaded and run.

For a URL, robots.txt comes first: when it disallows the path for our own User-Agent (`seo-audit`,
else `*`), the page is not fetched and the output is one line,
`not fetched: robots.txt disallows seo-audit <url>`, exit 0. --owner-permission: fetch anyway.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import FIXTURES, Checks, Fetcher, load  # noqa: E402

SKIP_TEXT = {"script", "style", "noscript", "template", "svg", "title"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
# Scripts written without spaces between words: Han, Hiragana, Katakana, Thai, Lao, Myanmar, Khmer.
# Counting words by spaces there gives a wrong number (a Chinese sentence = 1 word).
NOSPACE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff]")


def short_type(t):
    return re.sub(r"^https?://schema\.org/", "", t.strip())


def walk_types(node, out):
    """Every @type in a JSON-LD tree, including @graph and nested objects (author, breadcrumb items)."""
    if isinstance(node, dict):
        t = node.get("@type")
        out.extend(short_type(x) for x in ([t] if isinstance(t, str) else t or []) if isinstance(x, str))
        for v in node.values():
            walk_types(v, out)
    elif isinstance(node, list):
        for v in node:
            walk_types(v, out)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_head = True
        self.skip = 0
        self.scripts, self.inline_scripts, self.inline_head_scripts = [], 0, 0
        self.css, self.preloads, self.preconnects, self.imgs = [], [], [], []
        self.meta, self.canonical, self.hreflang, self.hreflang_to = {}, [], [], []
        self.title, self._title = "", False
        self.headings, self._h = [], None
        self.links, self._a = [], None
        self.words, self.letters, self.nospace = 0, 0, 0
        self.ld_blocks, self._ld = [], None
        self.microdata = []

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "body":
            self.in_head = False
        if tag in SKIP_TEXT:
            self.skip += 1
        if a.get("itemtype"):
            self.microdata += [short_type(x) for x in a["itemtype"].split()]
        if tag == "script":
            t = a.get("type", "").lower()
            if t == "application/ld+json":
                self._ld = []
            elif "src" in a:
                mode = ("module" if t == "module" else "async" if "async" in a else "defer" if "defer" in a
                        else "BLOCKING" if self.in_head else "sync-in-body")
                self.scripts.append({"src": a["src"], "mode": mode})
            elif t in ("", "text/javascript", "module", "application/javascript"):
                self.inline_scripts += 1
                self.inline_head_scripts += self.in_head
        elif tag == "link":
            rel, href = a.get("rel", "").lower().split(), a.get("href", "")
            if "stylesheet" in rel:
                self.css.append({"href": href, "media": a.get("media", ""), "in_head": self.in_head})
            if {"preload", "modulepreload"} & set(rel):
                self.preloads.append(f'{a.get("as", "")} {href}'.strip())
            if {"preconnect", "dns-prefetch"} & set(rel):
                self.preconnects.append(href)
            if "canonical" in rel:
                self.canonical.append(href)
            if "alternate" in rel and a.get("hreflang"):
                self.hreflang.append(a["hreflang"])
                if href.strip():
                    self.hreflang_to.append((a["hreflang"].strip(), href.strip()))
        elif tag == "img":
            self.imgs.append({"sized": bool(a.get("width") and a.get("height")), "lazy": a.get("loading") == "lazy",
                              "srcset": bool(a.get("srcset")), "alt": "alt" in a,
                              "fetchpriority": a.get("fetchpriority", "")})
        elif tag == "title" and not self.title:
            self._title = True
        elif tag == "meta":
            k = a.get("name") or a.get("property")
            if k:
                self.meta.setdefault(k.lower(), []).append(a.get("content", ""))
        elif tag in HEADINGS:
            self._h = [tag, ""]
        elif tag == "a":
            self._a = [a.get("href", ""), "", a.get("rel", "")]

    def handle_endtag(self, tag):
        if tag in SKIP_TEXT and self.skip:
            self.skip -= 1
        if tag == "script" and self._ld is not None:
            self.ld_blocks.append("".join(self._ld))
            self._ld = None
        if tag == "title":
            self._title = False
        if tag == "head":
            self.in_head = False
        if tag in HEADINGS and self._h:
            self.headings.append(f'{self._h[0]}: {" ".join(self._h[1].split())}')
            self._h = None
        if tag == "a" and self._a:
            self.links.append({"href": self._a[0], "text": " ".join(self._a[1].split())[:80], "rel": self._a[2]})
            self._a = None

    def handle_data(self, data):
        if self._ld is not None:
            self._ld.append(data)
        if self._title:
            self.title += data
        if self.skip:
            return
        self.words += len(data.split())
        self.letters += sum(ch.isalpha() for ch in data)
        self.nospace += len(NOSPACE.findall(data))
        if self._h is not None:
            self._h[1] += data
        if self._a is not None:
            self._a[1] += data


def analyse(html):
    p = Page()
    p.feed(html)
    types, ld_errors = [], 0
    for b in p.ld_blocks:
        try:
            walk_types(json.loads(b), types)
        except ValueError:
            ld_errors += 1
    imgs = p.imgs
    first = lambda k: (p.meta.get(k) or [None])[0]  # noqa: E731
    return {
        "title": " ".join(p.title.split()),
        "meta_description": first("description"),
        "meta_robots": first("robots"),
        "meta_googlebot": first("googlebot"),
        "canonical": p.canonical,
        "hreflang": p.hreflang,
        "og_image": first("og:image"),
        "h1_count": sum(1 for h in p.headings if h.startswith("h1:")),
        "headings": p.headings,
        "visible_words": p.words,
        "jsonld_types": sorted(set(types)),
        "jsonld_parse_errors": ld_errors,
        "microdata_types": sorted(set(p.microdata)),
        "scripts_by_mode": {m: sum(1 for s in p.scripts if s["mode"] == m) for m in sorted({s["mode"] for s in p.scripts})},
        "blocking_head_scripts": [s["src"] for s in p.scripts if s["mode"] == "BLOCKING"],
        "inline_scripts": p.inline_scripts,
        "render_blocking_css": [c["href"] for c in p.css if c["in_head"] and c["media"] in ("", "all", "screen")],
        "preloads": p.preloads,
        "preconnects": p.preconnects,
        "img_total": len(imgs),
        "img_without_dimensions": sum(not i["sized"] for i in imgs),
        "img_lazy": sum(i["lazy"] for i in imgs),
        "first_img_lazy": bool(imgs and imgs[0]["lazy"]),
        "img_missing_alt": sum(not i["alt"] for i in imgs),
        "_links": p.links,
        "_hreflang": p.hreflang_to,
        "_nospace_share": round(p.nospace / p.letters, 2) if p.letters else 0.0,
    }


def main(a, fetcher=None):
    src = a[0]
    if src.startswith(("http://", "https://")):
        from ai_access import own_access, path_of
        fetcher = fetcher or Fetcher(delay=1.0)  # robots.txt, then the page: 1 s apart
        if "--owner-permission" not in a:
            u = urlsplit(src)
            st, _, text = fetcher.get(f"{u.scheme}://{u.netloc}/robots.txt")
            if not own_access(st, text)(path_of(src)):
                print(f"not fetched: robots.txt disallows seo-audit {src}")
                return 0
    res = analyse(load(src, fetcher))
    links = res.pop("_links")
    res.pop("_nospace_share")
    res.pop("_hreflang")
    if "--links" in a:
        res["links"] = [f'{x["href"]} | {x["text"]}' + (f' | rel={x["rel"]}' if x["rel"] else "") for x in links]
    else:
        res["links_total"] = len(links)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


def selftest():
    c = Checks()
    r = analyse((FIXTURES / "page.html").read_text())
    c.eq("title", r["title"], "Sample page")
    c.eq("description", r["meta_description"], "A short description.")
    c.eq("canonical", r["canonical"], ["https://example.com/sample/"])
    c.eq("hreflang", r["hreflang"], ["en", "de"])
    c.eq("hreflang addresses, one without href left out",
         [r["_hreflang"], analyse('<link rel="alternate" hreflang="fr"><link rel="alternate" hreflang="it" href="/it/">')["_hreflang"]],
         [[("en", "https://example.com/sample/"), ("de", "https://example.com/de/sample/")], [("it", "/it/")]])
    c.eq("one h1, nested tag text joined", (r["h1_count"], r["headings"][0]), (1, "h1: Hello World"))
    c.eq("h2 order", r["headings"][1:], ["h2: First part", "h2: Second part"])
    # by hand: Hello World 2 + alpha..delta 4 + First part 2 + About us 2 + Second part 2 + Partner 1 + x 1
    c.eq("visible words skip title/script/style/noscript/svg", r["visible_words"], 14)
    c.eq("JSON-LD nested types, broken block counted",
         (r["jsonld_types"], r["jsonld_parse_errors"]), (["Article", "BreadcrumbList", "ListItem", "Organization", "Person"], 1))
    c.eq("microdata", r["microdata_types"], ["Product"])
    c.eq("script modes", r["scripts_by_mode"], {"BLOCKING": 1, "async": 1, "defer": 1, "module": 1, "sync-in-body": 1})
    c.eq("blocking head script", r["blocking_head_scripts"], ["/block.js"])
    c.eq("render-blocking css (print excluded)", r["render_blocking_css"], ["/a.css", "https://fonts.googleapis.com/css2?family=Inter"])
    c.eq("images: total, unsized, lazy, first lazy, no alt",
         (r["img_total"], r["img_without_dimensions"], r["img_lazy"], r["first_img_lazy"], r["img_missing_alt"]), (3, 2, 2, True, 1))
    g = analyse('<head><meta name="GoogleBot" content="noindex"></head><body><p>Hallo Welt</p></body>')
    c.eq("meta googlebot read apart from meta robots", (g["meta_robots"], g["meta_googlebot"]), (None, "noindex"))
    # by hand: 我们的网站很快 = 7 letters, all Han -> share 1.0; "Hallo Welt" = 9 Latin letters -> 0.0
    c.eq("share of letters from scripts written without spaces",
         [analyse(f"<p>{t}</p>")["_nospace_share"] for t in ("我们的网站很快", "Hallo Welt", "", "ab 我们")],
         [1.0, 0.0, 0.0, 0.5])
    c.eq("links with rel", [(x["href"], x["text"], x["rel"]) for x in r["_links"]],
         [("/about/", "About us", ""), ("https://other.example/", "Partner", "nofollow")])

    import contextlib
    import io
    log = []

    class Site:
        def get(self, url):
            log.append(urlsplit(url).path)
            return (200, url, "User-agent: *\nDisallow: /private/\n") if url.endswith("/robots.txt") else \
                (200, url, "<title>T</title><h1>x</h1>")
    outs = []
    for argv in (["https://p.test/private/a"], ["https://p.test/ok"],
                 ["https://p.test/private/a", "--owner-permission"]):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            outs.append((main(argv, Site()), buf.getvalue().splitlines()[0], list(log)))
        log.clear()
    c.eq("robots.txt first: a disallowed path -> one line, exit 0, the page not requested; an allowed one -> JSON; "
         "--owner-permission -> no robots.txt request, the page fetched",
         outs, [(0, "not fetched: robots.txt disallows seo-audit https://p.test/private/a", ["/robots.txt"]),
                (0, "{", ["/robots.txt", "/ok"]), (0, "{", ["/private/a"])])
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(a))
