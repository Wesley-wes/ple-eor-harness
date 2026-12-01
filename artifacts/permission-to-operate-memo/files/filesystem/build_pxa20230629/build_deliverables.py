#!/usr/bin/env python3
"""
build_deliverables.py -- renders every deliverable for the Corwyn PTO
determination from the single source of truth, design_state.json.

Outputs
-------
/filesystem/Corwyn_PTO_Memo.docx      the memorandum (primary deliverable)
/filesystem/build_pxa20230629/Corwyn_PTO_Memo_plain.txt   text mirror for QA

No content is hard-coded here; every string comes from design_state.json.
"""
import json
import shutil
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Inches, RGBColor

HERE = Path(__file__).resolve().parent
STATE = json.loads((HERE / 'design_state.json').read_text(encoding='utf-8'))
OUT = Path('/filesystem/Corwyn_PTO_Memo.docx')

NAVY = RGBColor(0x1F, 0x36, 0x5D)
GREY = RGBColor(0x59, 0x59, 0x59)
BODY_PT = 9.6


# ----------------------------------------------------------------- helpers
def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_fill)
    tcPr.append(shd)


def fix_widths(table, widths):
    """Force fixed layout and explicit grid/cell widths so LibreOffice/Word agree."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)
    tblW = OxmlElement('w:tblW')
    tblW.set(qn('w:w'), str(int(sum(widths) * 1440)))
    tblW.set(qn('w:type'), 'dxa')
    tblPr.append(tblW)
    grid = tbl.find(qn('w:tblGrid'))
    if grid is not None:
        for gc, w in zip(grid.findall(qn('w:gridCol')), widths):
            gc.set(qn('w:w'), str(int(w * 1440)))
    for row in table.rows:
        for cell, w in zip(row.cells, widths):
            cell.width = Inches(w)


def cell_margins(table, top=40, bottom=40, left=80, right=80):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, val in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement(f'w:{tag}')
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)


def bottom_border(paragraph, size=8, color='1F365D'):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), str(size))
    bottom.set(qn('w:space'), '2')
    bottom.set(qn('w:color'), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def keep_with_next(paragraph):
    paragraph.paragraph_format.keep_with_next = True


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:cantSplit')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def add_field(paragraph, instr):
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr_el = OxmlElement('w:instrText')
    instr_el.set(qn('xml:space'), 'preserve')
    instr_el.text = instr
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    txt = OxmlElement('w:t')
    txt.text = '1'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)


def body(doc, text, size=BODY_PT, bold_lead=None, space_after=2.5, align='justify', italic=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 0.98
    p.paragraph_format.widow_control = True
    if align == 'justify':
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
        r.font.size = Pt(size)
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.italic = italic
    return p


# ----------------------------------------------------------------- document
doc = Document()

# base styles
normal = doc.styles['Normal']
normal.font.name = 'Calibri'
normal.font.size = Pt(BODY_PT)
normal.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')

sec = doc.sections[0]
sec.page_width = Inches(8.5)
sec.page_height = Inches(11)
sec.left_margin = Inches(0.9)
sec.right_margin = Inches(0.9)
sec.top_margin = Inches(0.75)
sec.bottom_margin = Inches(0.8)
sec.header_distance = Inches(0.4)
sec.footer_distance = Inches(0.4)
USABLE = 6.7  # inches

# ---- letterhead
lh = STATE['letterhead']
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run(lh[0])
r.bold = True
r.font.size = Pt(15)
r.font.color.rgb = NAVY
r.font.name = 'Calibri'

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(1)
r = p.add_run(lh[1])
r.bold = True
r.font.size = Pt(10.5)
r.font.color.rgb = NAVY

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(8)
r = p.add_run(lh[2])
r.font.size = Pt(8)
r.font.color.rgb = GREY
bottom_border(p)

# ---- title
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(6)
r = p.add_run(STATE['title'])
r.bold = True
r.font.size = Pt(11.5)
r.font.color.rgb = NAVY

# ---- memo block
tbl = doc.add_table(rows=0, cols=2)
tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
tbl.autofit = False
for label, value in STATE['memo_block']:
    row = tbl.add_row()
    cant_split(row)
    c0, c1 = row.cells
    c0.width = Inches(0.95)
    c1.width = Inches(USABLE - 0.95)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_after = Pt(1.5)
    r0 = p0.add_run(label)
    r0.bold = True
    r0.font.size = Pt(9.5)
    r0.font.color.rgb = NAVY
    p1 = c1.paragraphs[0]
    p1.paragraph_format.space_after = Pt(1.5)
    r1 = p1.add_run(value)
    r1.font.size = Pt(9.5)
fix_widths(tbl, [0.95, USABLE - 0.95])
cell_margins(tbl, top=10, bottom=10, left=0, right=60)

# ---- determination box
box = doc.add_table(rows=1, cols=1)
box.alignment = WD_TABLE_ALIGNMENT.CENTER
box.autofit = False
cell = box.rows[0].cells[0]
cell.width = Inches(USABLE)
shade(cell, 'E8EDF5')
fix_widths(box, [USABLE])
cell_margins(box, top=90, bottom=90, left=140, right=140)
pb = cell.paragraphs[0]
pb.alignment = WD_ALIGN_PARAGRAPH.LEFT
pb.paragraph_format.space_after = Pt(0)
rb = pb.add_run('DETERMINATION:  ')
rb.bold = True
rb.font.size = Pt(11)
rb.font.color.rgb = NAVY
rb2 = pb.add_run(STATE['meta']['determination_short'])
rb2.bold = True
rb2.font.size = Pt(11)
rb2.font.color.rgb = RGBColor(0x0B, 0x5A, 0x2B)

spacer = doc.add_paragraph()
spacer.paragraph_format.space_after = Pt(2)
spacer.paragraph_format.space_before = Pt(0)
for run in spacer.runs:
    run.font.size = Pt(2)

# ---- sections
for s in STATE['sections']:
    if s.get('title'):
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(6)
        h.paragraph_format.space_after = Pt(3)
        keep_with_next(h)
        rh = h.add_run(f"{s['num']}.  {s['title']}" if s['num'] else s['title'])
        rh.bold = True
        rh.font.size = Pt(10.5)
        rh.font.color.rgb = NAVY
        bottom_border(h, size=4, color='B4C0D3')

    for para in s.get('paras', []):
        # bold the leading clause number ("3.9  ")
        lead = None
        rest = para
        if '  ' in para[:8] and para.split('  ', 1)[0].replace('.', '').isdigit():
            lead = para.split('  ', 1)[0] + '  '
            rest = para.split('  ', 1)[1]
        body(doc, rest, bold_lead=lead)

    for b in s.get('bullets', []):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(1.0)
        p.paragraph_format.left_indent = Inches(0.28)
        p.paragraph_format.line_spacing = 0.982
        r = p.add_run(b)
        r.font.size = Pt(8.8)

    if 'table' in s:
        t = s['table']
        cap = doc.add_paragraph()
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(2)
        keep_with_next(cap)
        rc = cap.add_run(t['caption'])
        rc.bold = True
        rc.font.size = Pt(8.8)
        rc.font.color.rgb = NAVY

        tt = doc.add_table(rows=1, cols=len(t['headers']))
        tt.style = 'Table Grid'
        tt.alignment = WD_TABLE_ALIGNMENT.CENTER
        tt.autofit = False
        hdr = tt.rows[0]
        repeat_header(hdr)
        cant_split(hdr)
        for i, htxt in enumerate(t['headers']):
            c = hdr.cells[i]
            c.width = Inches(t['widths'][i])
            shade(c, '1F365D')
            pp = c.paragraphs[0]
            pp.paragraph_format.space_after = Pt(0)
            rr = pp.add_run(htxt)
            rr.bold = True
            rr.font.size = Pt(8.4)
            rr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for row_data in t['rows']:
            row = tt.add_row()
            for i, val in enumerate(row_data):
                c = row.cells[i]
                c.width = Inches(t['widths'][i])
                lines = str(val).split('\n')
                for j, line in enumerate(lines):
                    pp = c.paragraphs[0] if j == 0 else c.add_paragraph()
                    pp.paragraph_format.space_after = Pt(1)
                    pp.paragraph_format.line_spacing = 0.98
                    rr = pp.add_run(line)
                    rr.font.size = Pt(8.2)
                    if i == 0:
                        rr.bold = True
                    if i == len(row_data) - 1 and line.strip() in ('Met',):
                        rr.bold = True
        fix_widths(tt, t['widths'])
        cell_margins(tt, top=30, bottom=30, left=60, right=60)
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.space_before = Pt(0)
        for run in sp.runs:
            run.font.size = Pt(3)

# ---- signature
sig = STATE['signature']
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
p.paragraph_format.space_after = Pt(4)
keep_with_next(p)
r = p.add_run(sig['intro'])
r.bold = True
r.font.size = Pt(9.8)
for i, line in enumerate(sig['lines']):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1 if i else 4)
    p.paragraph_format.space_before = Pt(0)
    if i < len(sig['lines']) - 1:
        keep_with_next(p)
    r = p.add_run(line)
    r.font.size = Pt(9.8)
    if i == 1:
        r.bold = True

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(4)
r = p.add_run(STATE['distribution'])
r.font.size = Pt(8)
r.italic = True
r.font.color.rgb = GREY

# ---- footer
footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
rf = fp.add_run(STATE['footer'])
rf.font.size = Pt(7.5)
rf.font.color.rgb = GREY
add_field(fp, ' PAGE ')
rf2 = fp.add_run(' of ')
rf2.font.size = Pt(7.5)
rf2.font.color.rgb = GREY
add_field(fp, ' NUMPAGES ')

doc.save(OUT)

# ---- plain-text mirror for QA
lines = []
lines += STATE['letterhead']
lines.append('')
lines.append(STATE['title'])
lines.append('')
for label, value in STATE['memo_block']:
    lines.append(f'{label} {value}')
lines.append('')
lines.append(f"DETERMINATION: {STATE['meta']['determination_short']}")
lines.append('')
for s in STATE['sections']:
    if s.get('title'):
        lines.append('')
        lines.append(f"{s['num']}. {s['title']}")
    for para in s.get('paras', []):
        lines.append(para)
    for b in s.get('bullets', []):
        lines.append('  - ' + b)
    if 'table' in s:
        t = s['table']
        lines.append('')
        lines.append('[' + t['caption'] + ']')
        lines.append(' || '.join(t['headers']))
        for row in t['rows']:
            lines.append(' || '.join(str(x).replace('\n', ' / ') for x in row))
lines.append('')
lines += sig['lines']
lines.append('')
lines.append(STATE['distribution'])
(HERE / 'Corwyn_PTO_Memo_plain.txt').write_text('\n'.join(lines), encoding='utf-8')

print('wrote', OUT, OUT.stat().st_size, 'bytes')
print('wrote', HERE / 'Corwyn_PTO_Memo_plain.txt')
