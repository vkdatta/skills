#!/usr/bin/env python3
"""Build the single-file demo.  Usage: build_demo.py [--out FILE]

Reads templates/demo.src.html and inlines every local <link rel="stylesheet" href="..."> and
<script src="..."> (fonts.css, theme.css, pill-questions.css, pill-questions.js), so the result
opens correctly on its own: from a file picker, a phone, a zip viewer or an email attachment.
Default output: templates/demo.html. Run it again after editing any template. Exit code 1 on error.
"""
import argparse, re, sys
from pathlib import Path

T = Path(__file__).resolve().parent.parent / "templates"
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--out", type=Path, default=T / "demo.html")
a = p.parse_args()

src = T / "demo.src.html"
if not src.is_file():
    sys.exit(f"missing {src}")
html = src.read_text(encoding="utf-8")


def local(path):
    return not re.match(r"^[a-z][a-z0-9+.-]*:|^//", path, re.I)


def read(path):
    f = T / path
    if not f.is_file():
        sys.exit(f"missing {f}")
    return f.read_text(encoding="utf-8").rstrip("\n")


def css(m):
    href = re.search(r'href="([^"]+)"', m.group(0))
    if not href or not local(href.group(1)):
        return m.group(0)
    return "<style>\n" + read(href.group(1)) + "\n</style>"


def js(m):
    code = read(m.group(1))
    if "</script" in code.lower():
        sys.exit(f"{m.group(1)} contains a closing script tag; cannot inline")
    return "<script>\n" + code + "\n</script>"


html = re.sub(r'<link\b[^>]*rel="stylesheet"[^>]*>', css, html)
html = re.sub(r'<script\s+src="([^"]+)"\s*></script>', lambda m: js(m) if local(m.group(1)) else m.group(0), html)
a.out.write_text(html, encoding="utf-8")
print("written", a.out, f"({len(html) // 1024} KB, self-contained)")
