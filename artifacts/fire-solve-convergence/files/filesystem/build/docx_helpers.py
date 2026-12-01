"""Shared python-docx helpers for The CFD ME technical notes."""
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x37, 0x64)
GREY = RGBColor(0x59, 0x59, 0x59)
DARK = RGBColor(0x20, 0x20, 0x20)
HDR_FILL = "DCE4F2"
ALT_FILL = "F2F5FA"
CODE_FILL = "F4F4F4"


def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)


def para_border(paragraph, edge='bottom', sz=8, color='1F3764', space=2):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = pPr.find(qn('w:pBdr'))
    if pbdr is None:
        pbdr = OxmlElement('w:pBdr')
        pPr.append(pbdr)
    el = OxmlElement('w:' + edge)
    el.set(qn('w:val'), 'single')
    el.set(qn('w:sz'), str(sz))
    el.set(qn('w:space'), str(space))
    el.set(qn('w:color'), color)
    pbdr.append(el)


def para_shading(paragraph, hexcolor=CODE_FILL):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    pPr.append(shd)


def set_cell_margins(table, top=40, start=70, bottom=40, end=70):
    tbl = table._tbl
    tblPr = tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, val in (('top', top), ('start', start), ('bottom', bottom), ('end', end)):
        el = OxmlElement('w:' + tag)
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def keep_row_together(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:cantSplit')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def style_doc(doc, body_pt=10, font='Calibri'):
    st = doc.styles['Normal']
    st.font.name = font
    st.font.size = Pt(body_pt)
    st.font.color.rgb = DARK
    pf = st.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.06


def P(doc, text='', size=10, bold=False, italic=False, color=None, align=None,
      space_before=0, space_after=4, font=None, indent=None, keep=False, style=None):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
        if color is not None:
            r.font.color.rgb = color
        if font:
            r.font.name = font
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    if indent is not None:
        pf.left_indent = Cm(indent)
    if keep:
        pf.keep_with_next = True
    return p


def rich(doc, chunks, size=10, align=None, space_before=0, space_after=4, indent=None, keep=False):
    """chunks: list of (text, bold, italic) tuples."""
    p = doc.add_paragraph()
    for ch in chunks:
        text, bold, italic = (ch + (False, False))[:3] if len(ch) < 3 else ch
        r = p.add_run(text)
        r.font.size = Pt(size)
        r.bold = bold
        r.italic = italic
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    if indent is not None:
        pf.left_indent = Cm(indent)
    if keep:
        pf.keep_with_next = True
    return p


def bullet(doc, text, size=10, level=0, bold_lead=None):
    p = doc.add_paragraph(style='List Bullet' if level == 0 else 'List Bullet 2')
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        r.font.size = Pt(size)
    r = p.add_run(text)
    r.font.size = Pt(size)
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(2)
    pf.left_indent = Cm(0.55 + 0.5 * level)
    pf.first_line_indent = Cm(-0.35)
    return p


def H1(doc, number, text):
    p = doc.add_paragraph()
    r = p.add_run(f'{number}   {text}')
    r.bold = True
    r.font.size = Pt(11.5)
    r.font.color.rgb = NAVY
    pf = p.paragraph_format
    pf.space_before = Pt(12)
    pf.space_after = Pt(5)
    pf.keep_with_next = True
    para_border(p, 'bottom', sz=6, color='8EA9DB', space=1)
    return p


def H2(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(10)
    r.font.color.rgb = NAVY
    pf = p.paragraph_format
    pf.space_before = Pt(7)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    return p


def table(doc, header, rows, widths_cm, font=8.5, header_font=8.5, zebra=True,
          align_center_cols=(), bold_first_col=False, header_fill=HDR_FILL):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_cell_margins(t)
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(header):
        c = hdr.cells[i]
        c.width = Cm(widths_cm[i])
        c.text = ''
        p = c.paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(header_font)
        r.font.color.rgb = NAVY
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0)
        set_cell_bg(c, header_fill)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        keep_row_together(t.rows[-1])
        for i, val in enumerate(row):
            c = cells[i]
            c.width = Cm(widths_cm[i])
            c.text = ''
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            if i in align_center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            txt = str(val)
            bold = (bold_first_col and i == 0)
            # support **bold** inline segments
            parts = txt.split('**')
            for k, seg in enumerate(parts):
                if seg == '':
                    continue
                r = p.add_run(seg)
                r.font.size = Pt(font)
                r.bold = bold or (k % 2 == 1)
            if zebra and ri % 2 == 1:
                set_cell_bg(c, ALT_FILL)
    # enforce widths on every cell
    for row in t.rows:
        for i, c in enumerate(row.cells):
            c.width = Cm(widths_cm[i])
    return t


def code_block(doc, lines, size=8.8, fill=CODE_FILL):
    n = len(lines)
    for idx, ln in enumerate(lines):
        p = doc.add_paragraph()
        r = p.add_run(ln if ln else ' ')
        r.font.name = 'Consolas'
        r.font.size = Pt(size)
        rpr = r._element.get_or_add_rPr()
        rf = OxmlElement('w:rFonts')
        rf.set(qn('w:ascii'), 'Consolas')
        rf.set(qn('w:hAnsi'), 'Consolas')
        rpr.append(rf)
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.3)
        if idx < n - 1:
            pf.keep_with_next = True
        para_shading(p, fill)
    P(doc, '', size=4, space_after=2)


def add_field(paragraph, instr):
    r = paragraph.add_run()
    fld = OxmlElement('w:fldChar')
    fld.set(qn('w:fldCharType'), 'begin')
    r._r.append(fld)
    r2 = paragraph.add_run()
    it = OxmlElement('w:instrText')
    it.set(qn('xml:space'), 'preserve')
    it.text = instr
    r2._r.append(it)
    r3 = paragraph.add_run()
    fld2 = OxmlElement('w:fldChar')
    fld2.set(qn('w:fldCharType'), 'end')
    r3._r.append(fld2)
    for rr in (r, r2, r3):
        rr.font.size = Pt(7.5)
        rr.font.color.rgb = GREY


def signature_block(doc, rows, widths=(4.6, 6.4, 5.2)):
    """rows: list of (label, content, note)"""
    t = doc.add_table(rows=0, cols=2)
    t.style = 'Table Grid'
    t.autofit = False
    set_cell_margins(t, top=30, start=70, bottom=30, end=70)
    for label, content in rows:
        cells = t.add_row().cells
        cells[0].width = Cm(widths[0])
        cells[1].width = Cm(widths[1] + widths[2])
        p0 = cells[0].paragraphs[0]
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.size = Pt(8.5)
        set_cell_bg(cells[0], ALT_FILL)
        p1 = cells[1].paragraphs[0]
        r1 = p1.add_run(content)
        r1.font.size = Pt(9)
        for p in (p0, p1):
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
    return t
