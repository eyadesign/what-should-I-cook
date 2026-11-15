#!/usr/bin/env python3
"""Assemble a study-summary HTML page from hand-written body parts.

Why this exists: the page shell (CSS, title block, table of contents, theme
colours) is identical for every subject, so it is generated here and the
author only writes the zones (chapters). The script also checks that the
markup is balanced, which catches the most common authoring mistake.

Usage:
  python build_summary.py --title "Drama 5" --subtitle "course reader - Dr X" \
      --heading "Melodrama, vaudeville and Brecht" --lang ar \
      --parts part1.html part2.html --out summary.html [--check]

Each part holds one or more zones written as:
  <div class="zone" id="s1">
    <h2 class="chapter-title">Chapter title <span class="pg">p2-5</span></h2>
    ...
  </div><!-- /zone s1 -->
Zones that are not already wrapped in a <div class="theme-xxx"> get an
alternating colour theme automatically. The TOC is built from the zones.
--check renders the page with Playwright and reports horizontal overflow at
phone width (needs `playwright` + chromium).
"""
import argparse, html, re, sys
from html.parser import HTMLParser
from pathlib import Path

THEMES = ["purple", "teal", "blue", "rose"]
VOID = {"br", "meta", "link", "img", "input", "hr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors = [], []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append((tag, self.getpos()))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if not self.stack or self.stack[-1][0] != tag:
            self.errors.append(f"unexpected </{tag}> at line {self.getpos()[0]} "
                               f"(open: {self.stack[-1] if self.stack else None})")
        else:
            self.stack.pop()


def auto_theme(body):
    """Wrap each zone in an alternating theme div when the author did not."""
    if re.search(r'class="theme-', body):
        return body
    pieces = re.split(r'(<!-- /zone [^>]*?-->)', body)
    out, i = [], 0
    for k in range(0, len(pieces) - 1, 2):
        out.append(f'<div class="theme-{THEMES[i % len(THEMES)]}">{pieces[k]}{pieces[k+1]}</div>')
        i += 1
    out.append(pieces[-1])
    return "\n".join(out)


def toc(body):
    items = []
    for m in re.finditer(r'<div class="zone" id="([^"]+)">\s*<h2 class="chapter-title">(.*?)</h2>', body, re.S):
        label = re.sub(r'<span class="pg">.*?</span>', '', m.group(2)).strip()
        items.append(f'<a href="#{m.group(1)}">{label}</a>')
    return "\n".join(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", required=True, help="<title> and h1 main line")
    ap.add_argument("--heading", default="", help="second line of the h1")
    ap.add_argument("--subtitle", default="", help="small line under the h1")
    ap.add_argument("--lang", default="ar", help="ar (RTL, default) or en/fr/... (LTR)")
    ap.add_argument("--toc-label", default=None)
    ap.add_argument("--parts", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    rtl = a.lang in ("ar", "fa", "he", "ur")
    body = "\n".join(Path(p).read_text(encoding="utf-8") for p in a.parts)
    body = auto_theme(body)
    ids = re.findall(r'<div class="zone" id="([^"]+)"', body)
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        sys.exit(f"duplicate zone ids: {dup}")
    css = (Path(__file__).resolve().parent.parent / "assets" / "style.css").read_text(encoding="utf-8")
    toc_label = a.toc_label or ("محتويات الملخص:" if rtl else "Contents:")
    h1_extra = f"<br>{html.escape(a.heading)}" if a.heading else ""
    sub = f"<small>{html.escape(a.subtitle)}</small>" if a.subtitle else ""
    page = f"""<!DOCTYPE html>
<html lang="{a.lang}" dir="{'rtl' if rtl else 'ltr'}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(a.title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>
{css}
</style>
</head>
<body>
<div class="container">
<h1 class="title">{html.escape(a.title)}{h1_extra}{sub}</h1>
<div class="toc">🗂️ <b>{toc_label}</b>
{toc(body)}
</div>
{body}
</div>
</body>
</html>
"""
    b = Balance()
    b.feed(page)
    problems = b.errors + [f"unclosed <{t}> from line {p[0]}" for t, p in b.stack]
    Path(a.out).write_text(page, encoding="utf-8")
    print(f"wrote {a.out} ({len(page)//1024} KB, {len(ids)} zones)")
    if problems:
        print("MARKUP PROBLEMS:\n  " + "\n  ".join(problems))
        sys.exit(1)
    print("markup balanced")
    if a.check:
        check_overflow(Path(a.out).resolve())


def check_overflow(path):
    """Report horizontal overflow at desktop and phone width.
    Uses python-playwright if present, else node-playwright (preinstalled in
    Claude Code cloud sessions), else tells the user to check by hand."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        import subprocess
        js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
              "for(const [n,w] of [['desktop',1100],['phone',390]]){const p=await b.newPage({viewport:{width:w,height:900}});"
              f"await p.goto('file://{path}');await p.waitForTimeout(500);"
              "console.log(n+': horizontal overflow = '+await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)+'px');}"
              "await b.close();})()")
        r = subprocess.run(["node", "-e", js], capture_output=True, text=True)
        print(r.stdout.strip() or "overflow check unavailable (no playwright): " + r.stderr.strip()[:200])
        return
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name, w in (("desktop", 1100), ("phone", 390)):
            pg = br.new_page(viewport={"width": w, "height": 900})
            pg.goto("file://" + str(path))
            pg.wait_for_timeout(500)
            print(f"{name}: horizontal overflow = {pg.evaluate('document.documentElement.scrollWidth - innerWidth')}px")
        br.close()

if __name__ == "__main__":
    main()
