# -*- coding: utf-8 -*-
"""
Příloha z Markdownu – připojí se za doklad jako další stránky.

Použití:

    pdf = SimpleInvoice(invoice)
    pdf.gen("RD-261001Q.pdf", appendix="RD-261001Q.md",
            appendix_title="Příloha k nabídce RD-261001Q")

`appendix` může být cesta k .md souboru nebo přímo text v Markdownu.
Podporováno: nadpisy, odstavce, **tučně**, *kurzíva*, `kód`, odkazy, odrážky
(i vnořené), číslované seznamy, tabulky (zarovnání sloupců), ```bloky kódu```,
citace, ---. Ruční zalomení stránky: řádek <!-- pagebreak -->
Vyžaduje balíček `markdown`.
"""

import os
import re
import xml.etree.ElementTree as ET

import markdown
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (Frame, Paragraph, Spacer, Table, TableStyle,
                                ListFlowable, ListItem, Preformatted, PageBreak,
                                HRFlowable, KeepTogether,
                                BaseDocTemplate, PageTemplate)

from InvoiceGenerator.conf import FONT_PATH

MARGIN = 20 * mm
PAGEBREAK_MARK = 'PAGEBREAK_7f3a'


# ---------------------------------------------------------------- fonty
def _find_font(name):
    dirs = [os.path.dirname(FONT_PATH), '/usr/share/fonts/truetype/dejavu',
            '/usr/share/fonts/TTF', '/usr/share/fonts/dejavu']
    for d in dirs:
        p = os.path.join(d, name)
        if d and os.path.isfile(p):
            return p
    return None


def _register_fonts():
    reg = pdfmetrics.getRegisteredFontNames()
    if 'DejaVu' not in reg:
        pdfmetrics.registerFont(TTFont('DejaVu', _find_font('DejaVuSans.ttf')))
    if 'DejaVu-Bold' not in reg:
        pdfmetrics.registerFont(TTFont('DejaVu-Bold', _find_font('DejaVuSans-Bold.ttf')))
    fonts = {'normal': 'DejaVu', 'bold': 'DejaVu-Bold', 'italic': 'DejaVu', 'boldItalic': 'DejaVu-Bold',
             'mono': 'Courier'}
    for key, fname, file in [('italic', 'DejaVu-Oblique', 'DejaVuSans-Oblique.ttf'),
                             ('boldItalic', 'DejaVu-BoldOblique', 'DejaVuSans-BoldOblique.ttf'),
                             ('mono', 'DejaVuMono', 'DejaVuSansMono.ttf')]:
        path = _find_font(file)
        if path:
            if fname not in pdfmetrics.getRegisteredFontNames():
                pdfmetrics.registerFont(TTFont(fname, path))
            fonts[key] = fname
    addMapping('DejaVu', 0, 0, fonts['normal'])
    addMapping('DejaVu', 1, 0, fonts['bold'])
    addMapping('DejaVu', 0, 1, fonts['italic'])
    addMapping('DejaVu', 1, 1, fonts['boldItalic'])
    return fonts


# ---------------------------------------------------------------- styly
def _styles(fonts):
    base = ParagraphStyle('body', fontName='DejaVu', fontSize=9.5, leading=13.5,
                          alignment=TA_LEFT, spaceAfter=5)
    s = {'p': base}
    for tag, size, before in [('h1', 16, 4), ('h2', 13, 10), ('h3', 11, 8), ('h4', 10, 6),
                              ('h5', 9.5, 6), ('h6', 9.5, 6)]:
        s[tag] = ParagraphStyle(tag, parent=base, fontName='DejaVu-Bold', fontSize=size,
                                leading=size * 1.3, spaceBefore=before, spaceAfter=4)
    s['li'] = ParagraphStyle('li', parent=base, spaceAfter=2)
    s['td'] = ParagraphStyle('td', parent=base, fontSize=8.5, leading=11, spaceAfter=0)
    s['th'] = ParagraphStyle('th', parent=s['td'], fontName='DejaVu-Bold')
    s['pre'] = ParagraphStyle('pre', fontName=fonts['mono'], fontSize=8, leading=10.5,
                              backColor=colors.HexColor('#f3f3f3'), borderPadding=4,
                              spaceBefore=4, spaceAfter=8)
    s['quote'] = ParagraphStyle('quote', parent=base, leftIndent=8 * mm,
                                textColor=colors.HexColor('#444444'))
    s['mono'] = fonts['mono']
    return s


# ---------------------------------------------------------------- HTML -> flowables
_INLINE = {'strong': 'b', 'b': 'b', 'em': 'i', 'i': 'i', 'u': 'u', 'sup': 'super', 'sub': 'sub',
           'del': 'strike', 's': 'strike'}


def _esc(t):
    return (t or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _inline(el, st, skip_lists=True):
    """Převede inline obsah elementu na markup pro reportlab Paragraph."""
    out = _esc(el.text)
    for ch in el:
        if skip_lists and ch.tag in ('ul', 'ol'):
            out += _esc(ch.tail)
            continue
        inner = _inline(ch, st)
        if ch.tag in _INLINE:
            t = _INLINE[ch.tag]
            out += f'<{t}>{inner}</{t}>'
        elif ch.tag == 'code':
            out += f'<font name="{st["mono"]}" backColor="#eeeeee">{inner}</font>'
        elif ch.tag == 'a':
            href = _esc(ch.get('href', ''))
            out += f'<link href="{href}" color="blue"><u>{inner}</u></link>'
        elif ch.tag == 'br':
            out += '<br/>'
        elif ch.tag == 'p':
            out += inner + '<br/>'
        else:
            out += inner
        out += _esc(ch.tail)
    return out.strip()


def _list(el, st, level=0):
    items = []
    for li in el.findall('li'):
        sub = [Paragraph(_inline(li, st), st['li'])]
        for ch in li:
            if ch.tag in ('ul', 'ol'):
                sub.append(_list(ch, st, level + 1))
        items.append(ListItem(sub))
    if el.tag == 'ol':
        return ListFlowable(items, bulletType='1', bulletFontName='DejaVu', bulletFontSize=9,
                            leftIndent=6 * mm, start=el.get('start', '1'))
    bullet = ['•', '–', '·'][min(level, 2)]
    return ListFlowable(items, bulletType='bullet', start=bullet, bulletFontName='DejaVu',
                        bulletFontSize=9, leftIndent=6 * mm)


def _table(el, st, width):
    rows, raw, aligns, header = [], [], [], False
    for tr in el.iter('tr'):
        cells, texts, al = [], [], []
        for c in tr:
            if c.tag == 'th':
                header = True
            a = 'RIGHT' if 'right' in (c.get('style') or c.get('align') or '') else \
                'CENTER' if 'center' in (c.get('style') or c.get('align') or '') else 'LEFT'
            base = st['th' if c.tag == 'th' else 'td']
            stl = ParagraphStyle(base.name + a, parent=base,
                                 alignment={'LEFT': 0, 'CENTER': 1, 'RIGHT': 2}[a])
            cells.append(Paragraph(_inline(c, st), stl))
            texts.append(''.join(c.itertext()))
        rows.append(cells)
        raw.append(texts)
    if not rows:
        return Spacer(0, 0)
    ncols = max(len(r) for r in rows)
    rows = [r + [''] * (ncols - len(r)) for r in rows]
    raw = [r + [''] * (ncols - len(r)) for r in raw]
    # šířky sloupců podle délky obsahu
    weights = [min(max(len(r[i]) for r in raw), 60) + 3 for i in range(ncols)]
    total = sum(weights)
    col_w = [width * w / total for w in weights]
    t = Table(rows, colWidths=col_w, repeatRows=1 if header else 0)
    style = [('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#999999')),
             ('VALIGN', (0, 0), (-1, -1), 'TOP'),
             ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4)]
    if header:
        style.append(('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e8e8e8')))
    t.setStyle(TableStyle(style))
    return t


def _blocks(parent, st, width):
    fl = []
    for el in parent:
        tag = el.tag
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            fl.append(Paragraph(_inline(el, st), st[tag]))
        elif tag == 'p':
            txt = _inline(el, st)
            if txt == PAGEBREAK_MARK:
                fl.append(PageBreak())
            elif txt:
                fl.append(Paragraph(txt, st['p']))
        elif tag in ('ul', 'ol'):
            fl.append(_list(el, st))
            fl.append(Spacer(0, 4))
        elif tag == 'table':
            fl.append(_table(el, st, width))
            fl.append(Spacer(0, 6))
        elif tag == 'pre':
            fl.append(Preformatted(''.join(el.itertext()).rstrip('\n'), st['pre']))
        elif tag == 'blockquote':
            inner = _blocks(el, st, width - 8 * mm)
            for f in inner:
                if isinstance(f, Paragraph):
                    f.style = st['quote']
            fl.extend(inner)
        elif tag == 'hr':
            fl.append(HRFlowable(width='100%', thickness=0.5, color=colors.HexColor('#999999'),
                                 spaceBefore=4, spaceAfter=6))
        elif tag == 'div':
            fl.extend(_blocks(el, st, width))
    # nadpis nenechat osamocený na konci stránky
    out = []
    for f in fl:
        prev = out[-1] if out else None
        if isinstance(prev, Paragraph) and prev.style.name in st and prev.style.name.startswith('h') \
                and not isinstance(f, PageBreak):
            out[-1] = KeepTogether([prev, f])
        else:
            out.append(f)
    return out


def md_to_flowables(md_text, width):
    fonts = _register_fonts()
    st = _styles(fonts)
    md_text = re.sub(r'^\s*<!--\s*pagebreak\s*-->\s*$', PAGEBREAK_MARK, md_text,
                     flags=re.M | re.I)
    html = markdown.markdown(md_text, extensions=['tables', 'fenced_code', 'sane_lists'],
                             output_format='xhtml')
    html = html.replace('&nbsp;', '&#160;')
    root = ET.fromstring(f'<div>{html}</div>')
    return _blocks(root, st, width)


# ---------------------------------------------------------------- kreslení na canvas
def load_markdown(appendix):
    """Cesta k existujícímu souboru -> jeho obsah, jinak se bere jako Markdown text."""
    if isinstance(appendix, str) and '\n' not in appendix and os.path.isfile(appendix):
        with open(appendix, encoding='utf-8') as f:
            return f.read()
    return appendix


def draw_md_pages(canvas, md_text, title=None, footer=None):
    """Vykreslí Markdown na aktuální (prázdnou) stránku canvasu a další dle potřeby
    a na konci zavolá canvas.save()."""
    page_w, page_h = canvas._pagesize
    width = page_w - 2 * MARGIN
    story = md_to_flowables(md_text, width)

    def on_page(canv, doc):
        canv.saveState()
        canv.setFont('DejaVu', 8)
        canv.setFillColor(colors.HexColor('#666666'))
        if title:
            canv.drawString(MARGIN, page_h - 12 * mm, title)
            canv.setStrokeColor(colors.HexColor('#999999'))
            canv.setLineWidth(0.4)
            canv.line(MARGIN, page_h - 13.5 * mm, page_w - MARGIN, page_h - 13.5 * mm)
        if footer:
            canv.drawString(MARGIN, 10 * mm, footer)
        canv.restoreState()

    frame = Frame(MARGIN, 25 * mm, width, page_h - 25 * mm - 18 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc = BaseDocTemplate('appendix.pdf', pagesize=(page_w, page_h),
                          pageTemplates=[PageTemplate('p', [frame], onPage=on_page)])
    # build() kreslí do existujícího canvasu a na konci zavolá canvas.save()
    doc.build(story, canvasmaker=lambda *a, **k: canvas)
