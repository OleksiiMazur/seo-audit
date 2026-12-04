#!/usr/bin/env python3
"""Pages built from one template: how much of the main text is the same?

  template_compare.py <base url-or-file> <other> [...]
  template_compare.py --selftest

Main text = visible text without head, nav, header, footer, scripts, forms.
Overlap = Jaccard similarity of 5-word shingles between each page and the first one:
1.00 = the same text, 0.00 = nothing in common. Many near-1.00 pages = thin, templated content.
"""
import re
import sys
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import Checks, load  # noqa: E402

DROP = ["head", "nav", "header", "footer", "script", "style", "noscript", "svg", "form", "template"]


def main_text(html):
    for tag in DROP:
        html = re.sub(rf"<{tag}\b.*?</{tag}>", " ", html, flags=re.S | re.I)
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", html))).strip().lower()


def shingles(text, n=5):
    w = text.split()
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def jaccard(a, b):
    return len(a & b) / len(a | b) if (a or b) else 0.0


def compare(htmls):
    """[(words, overlap with first)]"""
    sh = [shingles(main_text(h)) for h in htmls]
    return [(len(main_text(h).split()), round(jaccard(sh[0], s), 2)) for h, s in zip(htmls, sh)]


def selftest():
    c = Checks()
    body = "alpha beta gamma delta epsilon zeta eta theta iota kappa"
    page = lambda title, text, nav="menu menu menu menu menu menu": (  # noqa: E731
        f"<html><head><title>{title}</title></head><body><nav>{nav}</nav><h1>{title}</h1><p>{text}</p></body></html>")
    res = compare([page("A", body), page("B", body, nav="other nav words here now ok"),
                   page("C", body + " lambda mu nu xi omicron"), page("D", "one two three four five six seven eight nine ten")])
    c.eq("base vs itself", res[0], (11, 1.0))
    # by hand: A = "a alpha .. kappa", 11 words -> 7 shingles; B differs only in h1 -> 6 shared: 6 / (7+7-6)
    c.eq("nav is ignored: same text, different h1 only", res[1][1], 0.75)
    # C: 16 words -> 12 shingles, 6 shared with A: 6 / (7+12-6) = 0.4615
    c.eq("longer text, shared part", res[2][1], 0.46)
    c.eq("different text", res[3][1], 0.0)
    return c.done()


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        sys.exit(selftest())
    for src, (words, ov) in zip(a, compare([load(s) for s in a])):
        print(f"{ov:4.2f}  {words:6d} words  {src}")
