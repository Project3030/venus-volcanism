"""Minimal Markdown -> PDF for the write-ups (headings, paragraphs, lists, tables, code, images, inline marks)."""
import os
import re
import sys

import matplotlib
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle)
from reportlab.lib.utils import ImageReader

FD = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(FD, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", os.path.join(FD, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", os.path.join(FD, "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DV-BI", os.path.join(FD, "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DVM", os.path.join(FD, "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

INK, MUTED, RULE, ACCENT = colors.HexColor("#1f2328"), colors.HexColor("#57606a"), colors.HexColor("#d0d7de"), colors.HexColor("#0b5d8c")
BASE = ParagraphStyle("base", fontName="DV", fontSize=10, leading=14.2, textColor=INK, alignment=TA_LEFT, spaceAfter=6)
ST = {
    "h1": ParagraphStyle("h1", parent=BASE, fontName="DV-B", fontSize=18, leading=23, spaceAfter=6, textColor=INK),
    "h2": ParagraphStyle("h2", parent=BASE, fontName="DV-B", fontSize=13.5, leading=18, spaceBefore=12, spaceAfter=5,
                         textColor=ACCENT),
    "h3": ParagraphStyle("h3", parent=BASE, fontName="DV-B", fontSize=11.2, leading=15, spaceBefore=8, spaceAfter=4),
    "p": BASE,
    "li": ParagraphStyle("li", parent=BASE, spaceAfter=3),
    "cell": ParagraphStyle("cell", parent=BASE, fontSize=8.6, leading=11.2, spaceAfter=0),
    "cellh": ParagraphStyle("cellh", parent=BASE, fontName="DV-B", fontSize=8.6, leading=11.2, spaceAfter=0),
    "code": ParagraphStyle("code", parent=BASE, fontName="DVM", fontSize=8, leading=11, spaceAfter=0, textColor=INK),
}


def inline(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"`([^`]+)`", r'<font name="DVM" size="8.6" color="#24292f">\1</font>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"(https?://[^\s<)]+)", r'<link href="\1" color="#0b5d8c">\1</link>', t)
    return t


class FitImage(Image):
    """An image that shrinks (down to 60%) to fit the space left on the page, keeping room for its caption."""
    def __init__(self, path, width, height, reserve):
        super().__init__(path, width=width, height=height)
        self.w0, self.h0, self.reserve = width, height, reserve

    def wrap(self, aw, ah):
        room = ah - self.reserve
        f = 1.0 if room >= self.h0 else (room / self.h0 if room >= 0.6 * self.h0 else 1.0)
        self.drawWidth, self.drawHeight = self.w0 * f, self.h0 * f
        return self.drawWidth, self.drawHeight


def table(rows, width):
    header, body = rows[0], rows[2:]
    ncol = len(header)
    lens = [max(len(r[i]) if i < len(r) else 0 for r in [header] + body) for i in range(ncol)]
    w = [min(max(l, 6), 70) for l in lens]
    w = [width * x / sum(w) for x in w]
    data = [[Paragraph(inline(c), ST["cellh"]) for c in header]]
    data += [[Paragraph(inline(r[i] if i < len(r) else ""), ST["cell"]) for i in range(ncol)] for r in body]
    tb = Table(data, colWidths=w, repeatRows=1, hAlign="LEFT")
    tb.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f0f3f6")),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, RULE), ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5), ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return tb


def convert(md_path, pdf_path, footer):
    lines = open(md_path, encoding="utf-8").read().splitlines()
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, leftMargin=0.9 * inch, rightMargin=0.9 * inch,
                            topMargin=0.8 * inch, bottomMargin=0.8 * inch, title=footer, author="Venus volcanism citizen-science project")
    width = doc.width
    story, i = [], 0
    split_row = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    is_block = lambda l: bool(re.match(r"\s*(#|- |\d+\. |\||```|!\[|> )", l))
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1
            continue
        m = re.match(r"(#{1,3}) (.*)", l)
        if m:
            lvl = len(m.group(1))
            story.append(Paragraph(inline(m.group(2)), ST[f"h{lvl}"]))
            if lvl == 1:
                story.append(Table([[""]], colWidths=[width], rowHeights=[2],
                                   style=[("LINEBELOW", (0, 0), (-1, -1), 1.2, ACCENT)]))
                story.append(Spacer(1, 6))
            i += 1
            continue
        m = re.match(r"!\[(.*)\]\((.+)\)\s*$", l.strip())
        if m:                                            # image: scaled to page width, caption below
            path = os.path.join(os.path.dirname(md_path), m.group(2))
            iw, ih = ImageReader(path).getSize()
            w = width
            h = w * ih / iw
            if h > 7.2 * inch:
                h, w = 7.2 * inch, 7.2 * inch * iw / ih
            cap = ParagraphStyle("cap", parent=BASE, textColor=MUTED, fontSize=8.8, leading=12)
            caption = Paragraph(inline(m.group(1)), cap)
            reserve = caption.wrap(width, 1e6)[1] + 6
            story += [FitImage(path, w, h, reserve), Spacer(1, 3), caption]
            story.append(Spacer(1, 6))
            i += 1
            continue
        if l.startswith("> "):                          # callout: consecutive "> " lines in a shaded box
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i][1:].strip())
                i += 1
            box = Table([[Paragraph(inline(" ".join(quote)), ParagraphStyle("q", parent=BASE, spaceAfter=0))]],
                        colWidths=[width], style=[
                            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#eef5fb")),
                            ("LINEBEFORE", (0, 0), (0, -1), 2.5, ACCENT), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 6)])
            story += [box, Spacer(1, 8)]
            continue
        if l.startswith("```"):
            j = i + 1
            code = []
            while j < len(lines) and not lines[j].startswith("```"):
                code.append(lines[j])
                j += 1
            txt = "<br/>".join(c.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "&nbsp;", 4)
                               for c in code)
            box = Table([[Paragraph(txt, ST["code"])]], colWidths=[width], style=[
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f6f8fa")), ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5)])
            story += [box, Spacer(1, 7)]
            i = j + 1
            continue
        if l.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            story += [table(rows, width), Spacer(1, 8)]
            continue
        m = re.match(r"(\s*)(- |(\d+)\. )(.*)", l)
        if m:
            items = []
            while i < len(lines):
                m = re.match(r"(\s*)(- |(\d+)\. )(.*)", lines[i])
                if m:
                    items.append([len(m.group(1)) // 2, m.group(3), m.group(4)])
                    i += 1
                elif lines[i].strip() and lines[i].startswith(" ") and items:
                    items[-1][2] += " " + lines[i].strip()
                    i += 1
                else:
                    break
            for lvl, num, txt in items:
                st = ParagraphStyle("li%d" % lvl, parent=ST["li"], leftIndent=16 + 16 * lvl, bulletIndent=4 + 16 * lvl)
                story.append(Paragraph(inline(txt), st, bulletText=(num + ".") if num else ("•" if lvl == 0 else "–")))
            story.append(Spacer(1, 4))
            continue
        para = [l.strip()]
        i += 1
        while i < len(lines) and lines[i].strip() and not is_block(lines[i]):
            para.append(lines[i].strip())
            i += 1
        txt = " ".join(para)
        style = ST["p"]
        if txt.startswith("*") and txt.endswith("*") and not txt.startswith("**"):
            style = ParagraphStyle("meta", parent=BASE, textColor=MUTED, fontSize=9.4)
        story.append(Paragraph(inline(txt), style))

    def deco(canvas, d):
        canvas.saveState()
        canvas.setFont("DV", 8)
        canvas.setFillColor(MUTED)
        canvas.drawString(d.leftMargin, 0.5 * inch, footer)
        canvas.drawRightString(d.leftMargin + d.width, 0.5 * inch, f"page {d.page}")
        canvas.restoreState()
    doc.build(story, onFirstPage=deco, onLaterPages=deco)


if __name__ == "__main__":
    src, dst, footer = sys.argv[1:4]
    convert(src, dst, footer)
    print("wrote", dst)
