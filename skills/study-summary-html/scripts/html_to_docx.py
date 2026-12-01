#!/usr/bin/env python3
"""Convert a study-summary HTML page (made with build_summary.py) to an
editable Word document.

Why not just pandoc: pandoc drops the coloured boxes/headings and mishandles
RTL. This walks the page's known components and rebuilds them with real Word
structures (shaded headings, one-cell shaded tables for boxes, real tables),
so the student can edit text freely.

Usage: python html_to_docx.py summary.html summary.docx [--font Arial]
Requires: python-docx, beautifulsoup4.
"""
import argparse, re
from bs4 import BeautifulSoup, NavigableString, Tag
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Cm

THEMES = {  # main1, light background
    "purple": ("5B21B6", "F5F3FF"), "teal": ("0F766E", "F0FDFA"),
    "blue": ("1D4ED8", "EFF6FF"), "rose": ("BE123C", "FFF1F2"),
}
ACCENT = "F59E0B"
BOX = {  # class -> (fill, border colour)
    "def-box": ("FFFFFF", None), "plain-box": ("FFFFFF", "MAIN"), "note-box": ("FFFBEB", ACCENT),
    "link-box": ("EEF2FF", "6366F1"), "answer-box": ("ECFDF5", "10B981"),
}


class Ctx:
    def __init__(self, doc, font, rtl):
        self.doc, self.font, self.rtl = doc, font, rtl
        self.main, self.bg = THEMES["purple"]


def shade(el_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), fill)
    el_pr.append(shd)


def set_cell_border(cell, side, color, sz=24):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    e = OxmlElement(f"w:{side}")
    e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), color)
    b.append(e)


def cell_fill(cell, fill):
    shade(cell._tc.get_or_add_tcPr(), fill)


def para_setup(p, ctx, align=None, space_after=4):
    pPr = p._p.get_or_add_pPr()
    if ctx.rtl:
        pPr.append(OxmlElement("w:bidi"))
        p.alignment = align if align is not None else WD_ALIGN_PARAGRAPH.LEFT  # LEFT = start side in a bidi paragraph
    elif align is not None:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)


def add_run(p, text, ctx, bold=False, italic=False, color=None, size=None, ltr=False):
    r = p.add_run(text)
    rPr = r._r.get_or_add_rPr()
    rf = OxmlElement("w:rFonts")
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), ctx.font)
    rPr.append(rf)
    if ctx.rtl and not ltr:
        rPr.append(OxmlElement("w:rtl"))
    if bold:
        r.bold = True
        rPr.append(OxmlElement("w:bCs"))
    if italic:
        r.italic = True
    sz = Pt(size or 11)
    r.font.size = sz
    szcs = OxmlElement("w:szCs"); szcs.set(qn("w:val"), str(int(sz.pt * 2))); rPr.append(szcs)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    return r


def inline(node, p, ctx, bold=False, italic=False, color=None, size=None, ltr=False):
    for ch in node.children:
        if isinstance(ch, NavigableString):
            t = re.sub(r"\s+", " ", str(ch))
            if t.strip() or (t and p.runs):
                add_run(p, t, ctx, bold, italic, color, size, ltr)
        elif isinstance(ch, Tag):
            cls = ch.get("class") or []
            if ch.name == "br":
                p.add_run().add_break()
            elif "pg" in cls:
                add_run(p, "  (" + ch.get_text(strip=True) + ")", ctx, bold, italic, color, 9, ltr)
            else:
                inline(ch, p, ctx, bold or ch.name in ("b", "strong", "h4"), italic or ch.name in ("i", "em"),
                       color, size, ltr or "en" in cls)


def new_par(container, ctx, align=None, space_after=4):
    p = container.add_paragraph()
    para_setup(p, ctx, align, space_after)
    return p


def text_par(container, node, ctx, **kw):
    p = new_par(container, ctx, kw.pop("align", None), kw.pop("space_after", 4))
    inline(node, p, ctx, **kw)
    return p


def table_setup(t, ctx):
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    if ctx.rtl:
        tblPr.append(OxmlElement("w:bidiVisual"))
    return t


def first_para(cell):
    return cell.paragraphs[0]


def box(container, el, ctx, kind):
    fill, bcol = BOX[kind]
    t = table_setup(container.add_table(rows=1, cols=1), ctx) if hasattr(container, "add_table") else None
    c = t.cell(0, 0)
    cell_fill(c, fill)
    side = "right" if ctx.rtl else "left"
    if kind == "def-box":
        for s in ("top", "bottom", "left", "right"):
            set_cell_border(c, s, ctx.main, 8)
    elif bcol:
        set_cell_border(c, side, ctx.main if bcol == "MAIN" else bcol, 36)
    fill_cell_with_children(c, el, ctx)
    spacer(container, ctx)


def spacer(container, ctx, pts=4):
    p = container.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.space_before = Pt(0)
    for r in p.runs:
        pass
    p.paragraph_format.line_spacing = Pt(pts)


def fill_cell_with_children(cell, el, ctx):
    """Render the children of a box/card into a table cell (first paragraph reused)."""
    p = first_para(cell)
    para_setup(p, ctx)
    started = False
    for ch in el.children:
        if isinstance(ch, NavigableString):
            if ch.strip():
                inline(BeautifulSoup(f"<x>{ch}</x>", "html.parser").x, p, ctx)
                started = True
        elif ch.name in ("ul", "ol"):
            list_block(cell, ch, ctx)
        elif ch.name in ("p", "div") and not (ch.get("class") or []) == ["en"]:
            q = p if not started else new_par(cell, ctx)
            inline(ch, q, ctx); started = True
        elif ch.name == "h4":
            q = p if not started else new_par(cell, ctx)
            inline(ch, q, ctx, bold=True, color=ctx.main, size=12); started = True
            p = new_par(cell, ctx); started = False
        else:
            inline(BeautifulSoup(str(ch), "html.parser"), p, ctx); started = True
    if not cell.paragraphs[-1].text and len(cell.paragraphs) > 1:
        cell._tc.remove(cell.paragraphs[-1]._p)


def list_block(container, ol, ctx):
    ordered = ol.name == "ol"
    for i, li in enumerate(ol.find_all("li", recursive=False), 1):
        p = new_par(container, ctx, space_after=3)
        p.paragraph_format.left_indent = Cm(0.2)
        mark = f"{i}. " if ordered else "• "
        add_run(p, mark, ctx, bold=True, color=ctx.main)
        inline(li, p, ctx)


def grid(container, items, ctx, ncols=2, border_color=None):
    """items: list of Tags. Renders as a table with ncols columns (cards / vs)."""
    rows = (len(items) + ncols - 1) // ncols
    t = table_setup(container.add_table(rows=rows, cols=ncols), ctx)
    for i, it in enumerate(items):
        c = t.cell(i // ncols, i % ncols)
        cell_fill(c, "FFFFFF")
        cls = it.get("class") or []
        col = ACCENT if ("b" in cls or "person" in cls) else ctx.main
        set_cell_border(c, "top", col, 24)
        for s in ("bottom", "left", "right"):
            set_cell_border(c, s, "DDDDDD", 4)
        fill_cell_with_children(c, it, ctx)
    spacer(container, ctx)


def data_table(container, tb, ctx):
    rows = tb.find_all("tr")
    ncols = max(len(r.find_all(["td", "th"])) for r in rows)
    t = table_setup(container.add_table(rows=len(rows), cols=ncols), ctx)
    t.style = "Table Grid"
    for ri, r in enumerate(rows):
        cells = r.find_all(["td", "th"])
        for ci in range(ncols):
            c = t.cell(ri, ci)
            if ci >= len(cells):
                continue
            src = cells[ci]
            hdr = src.name == "th"
            if hdr:
                cell_fill(c, ctx.main)
            elif ri % 2 == 0:
                cell_fill(c, ctx.bg)
            p = first_para(c)
            para_setup(p, ctx, WD_ALIGN_PARAGRAPH.CENTER, 2)
            inline(src, p, ctx, bold=hdr, color="FFFFFF" if hdr else None, size=10)
    spacer(container, ctx)


def heading(doc, el, ctx, level):
    t = table_setup(doc.add_table(rows=1, cols=1), ctx)
    c = t.cell(0, 0)
    first_para(c).paragraph_format.keep_with_next = True  # never strand a heading at a page bottom
    cls = el.get("class") or []
    if "chapter-title" in cls:
        cell_fill(c, ctx.main)
        p = first_para(c); para_setup(p, ctx, WD_ALIGN_PARAGRAPH.CENTER, 6)
        inline(el, p, ctx, bold=True, color="FFFFFF", size=17)
    elif level == 2:
        cell_fill(c, ctx.main)
        set_cell_border(c, "right" if ctx.rtl else "left", ACCENT, 48)
        p = first_para(c); para_setup(p, ctx, None, 2)
        inline(el, p, ctx, bold=True, color="FFFFFF", size=13)
    else:
        set_cell_border(c, "right" if ctx.rtl else "left", ctx.main, 30)
        p = first_para(c); para_setup(p, ctx, None, 2)
        inline(el, p, ctx, bold=True, color=ctx.main, size=12)
    spacer(doc, ctx)
    doc.paragraphs[-1].paragraph_format.keep_with_next = True


def render(el, doc, ctx):
    cls = el.get("class") or []
    name = el.name
    if name in ("h2", "h3"):
        heading(doc, el, ctx, 2 if name == "h2" else 3)
    elif name == "h4":
        text_par(doc, el, ctx, bold=True, color=ctx.main, size=12)
    elif any(k in cls for k in BOX):
        box(doc, el, ctx, next(k for k in BOX if k in cls))
    elif name in ("ul", "ol"):
        list_block(doc, el, ctx); spacer(doc, ctx)
    elif name == "table":
        data_table(doc, el, ctx)
    elif "quick-ref" in cls:
        for tb in el.find_all("table"):
            data_table(doc, tb, ctx)
    elif "cards" in cls or "defgrid" in cls:
        grid(doc, [c for c in el.children if isinstance(c, Tag)], ctx)
    elif "vs" in cls:
        grid(doc, [c for c in el.children if isinstance(c, Tag)], ctx)
    elif "pillbar" in cls:
        for pill in el.find_all("span", class_="pill"):
            p = new_par(doc, ctx, space_after=2)
            add_run(p, "▪ ", ctx, bold=True, color=ctx.main); inline(pill, p, ctx)
        spacer(doc, ctx)
    elif "flow" in cls:
        steps = [s for s in el.find_all("span", class_="step")]
        arrows = [a.get_text(strip=True) for a in el.find_all("span", class_="arrow")]
        p = new_par(doc, ctx, WD_ALIGN_PARAGRAPH.CENTER, 6)
        for i, s in enumerate(steps):
            inline(s, p, ctx, bold=True, color=ctx.main)
            if i < len(steps) - 1:
                add_run(p, "  " + (arrows[i] if i < len(arrows) else "←") + "  ", ctx, bold=True)
    elif "timeline" in cls:
        items = el.find_all("div", class_="tl-item")
        t = table_setup(doc.add_table(rows=len(items), cols=2), ctx)
        t.style = "Table Grid"
        for i, it in enumerate(items):
            yr = it.find("span", class_="yr")
            c0, c1 = t.cell(i, 0), t.cell(i, 1)
            c0.width = Cm(3); c1.width = Cm(13)
            cell_fill(c0, ctx.bg)
            p0 = first_para(c0); para_setup(p0, ctx, WD_ALIGN_PARAGRAPH.CENTER, 2)
            add_run(p0, yr.get_text(strip=True) if yr else "•", ctx, bold=True, color=ctx.main, size=10)
            if yr:
                yr.extract()
            p1 = first_para(c1); para_setup(p1, ctx, None, 2)
            inline(it, p1, ctx, size=10)
        spacer(doc, ctx)
    elif "mcq-grid" in cls:
        for q in el.find_all("div", class_="mcq"):
            qq = q.find("div", class_="q")
            text_par(doc, qq, ctx, bold=True, color=ctx.main, space_after=2)
            for o in q.find_all("div", class_="opt"):
                ok = "correct" in (o.get("class") or [])
                p = new_par(doc, ctx, space_after=1)
                p.paragraph_format.left_indent = Cm(0.6)
                inline(o, p, ctx, bold=ok, color="059669" if ok else None)
                if ok:
                    add_run(p, "  ✔", ctx, bold=True, color="059669")
            spacer(doc, ctx, 6)
    elif name == "div" or name == "span":
        for ch in el.children:
            if isinstance(ch, Tag):
                render(ch, doc, ctx)
            elif ch.strip():
                text_par(doc, BeautifulSoup(f"<x>{ch}</x>", "html.parser").x, ctx)
    elif name == "p":
        text_par(doc, el, ctx)


def convert(src, dst, font="Arial"):
    soup = BeautifulSoup(open(src, encoding="utf-8").read(), "html.parser")
    rtl = (soup.html.get("dir") == "rtl")
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for m in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, m, Cm(1.8))
    if rtl:
        sec._sectPr.append(OxmlElement("w:bidi"))
    st = doc.styles["Normal"]
    st.font.name = font; st.font.size = Pt(11)
    ctx = Ctx(doc, font, rtl)

    h1 = soup.find("h1", class_="title")
    if h1:
        t = table_setup(doc.add_table(rows=1, cols=1), ctx)
        c = t.cell(0, 0); cell_fill(c, "5B21B6")
        lines = [s.strip() for s in h1.get_text("\n").split("\n") if s.strip()]
        p = first_para(c); para_setup(p, ctx, WD_ALIGN_PARAGRAPH.CENTER, 4)
        add_run(p, lines[0], ctx, bold=True, color="FFFFFF", size=20)
        for extra in lines[1:]:
            q = new_par(c, ctx, WD_ALIGN_PARAGRAPH.CENTER, 3)
            add_run(q, extra, ctx, bold=len(extra) < 80, color="FFFFFF", size=12 if len(extra) < 80 else 10)
        spacer(doc, ctx, 8)
    toc = soup.find("div", class_="toc")
    if toc:
        p = new_par(doc, ctx, space_after=2)
        add_run(p, toc.find("b").get_text(strip=True) if toc.find("b") else "", ctx, bold=True, size=12)
        for a in toc.find_all("a"):
            q = new_par(doc, ctx, space_after=1)
            add_run(q, "• " + a.get_text(strip=True), ctx, size=10)
        spacer(doc, ctx, 8)

    for zone in soup.find_all("div", class_="zone"):
        theme = next((c[6:] for par in zone.parents for c in (par.get("class") or []) if c.startswith("theme-")), "purple")
        ctx.main, ctx.bg = THEMES.get(theme, THEMES["purple"])
        for ch in zone.children:
            if isinstance(ch, Tag):
                render(ch, doc, ctx)
            elif ch.strip():
                text_par(doc, BeautifulSoup(f"<x>{ch}</x>", "html.parser").x, ctx)
        doc.add_page_break() if False else None
    doc.save(dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--font", default="Arial")
    a = ap.parse_args()
    convert(a.src, a.dst, a.font)
    print("wrote", a.dst)
