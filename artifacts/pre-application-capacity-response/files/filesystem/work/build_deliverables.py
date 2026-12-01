#!/usr/bin/env python3
"""Generate the DER Program Office response to Northline Renewables'
pre-application request on Feeder ALN-108 from design_state.json.

Single source of truth: work/design_state.json (verified by work/verify_aln108.py).
"""
import json
import os

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

BASE = "/filesystem"
STATE = json.load(open(f"{BASE}/work/design_state.json"))
OUT = f"{BASE}/ALN-108_PreApplication_Response.docx"

NAVY = RGBColor(0x1F, 0x3B, 0x57)
GREY = RGBColor(0x59, 0x63, 0x6E)
BLACK = RGBColor(0x1A, 0x1A, 0x1A)
HDR_FILL = "1F3B57"
ALT_FILL = "F2F5F8"
CALL_FILL = "FFF4E3"


# ----------------------------------------------------------------- helpers
def set_cell_bg(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcPr.append(shd)


def set_cell_margins(cell, top=60, bottom=60, left=90, right=90):
    tcPr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for tag, val in (("top", top), ("start", left), ("bottom", bottom), ("end", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tcPr.append(mar)


def para_shading(paragraph, hex_fill, border_color="C8901F"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    pPr.append(shd)
    bdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "18")
    left.set(qn("w:space"), "6")
    left.set(qn("w:color"), border_color)
    bdr.append(left)
    pPr.append(bdr)


def keep_with_next(paragraph, on=True):
    pPr = paragraph._p.get_or_add_pPr()
    el = OxmlElement("w:keepNext")
    el.set(qn("w:val"), "1" if on else "0")
    pPr.append(el)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_field(paragraph, instr):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    txt = OxmlElement("w:t")
    txt.text = "1"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr_el)
    run._r.append(fld_sep)
    run._r.append(txt)
    run._r.append(fld_end)
    run.font.size = Pt(8)
    run.font.color.rgb = GREY


def style_run(run, size=None, bold=None, italic=None, color=None, font="Calibri"):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


def add_para(doc, text="", size=10.2, bold=False, italic=False, color=BLACK,
             align=None, space_before=0, space_after=7, left_indent=None,
             line_spacing=1.07, keep=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.line_spacing = line_spacing
    if left_indent is not None:
        pf.left_indent = Inches(left_indent)
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        style_run(r, size, bold, italic, color)
    if keep:
        keep_with_next(p)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if level == 1:
        pf.space_before = Pt(13)
        pf.space_after = Pt(4)
        size = 12.5
    else:
        pf.space_before = Pt(10)
        pf.space_after = Pt(3)
        size = 10.8
    pf.line_spacing = 1.0
    pf.keep_with_next = True
    r = p.add_run(text)
    style_run(r, size, True, False, NAVY)
    # bottom hairline for level 1
    if level == 1:
        pPr = p._p.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "2")
        bottom.set(qn("w:color"), "B9C4CF")
        bdr.append(bottom)
        pPr.append(bdr)
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Number" if False else "List Bullet")
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(4)
    pf.line_spacing = 1.1
    pf.left_indent = Inches(0.32)
    pf.first_line_indent = Inches(-0.18)
    r = p.add_run(text)
    style_run(r, 10.5, False, False, BLACK)
    return p


def add_callout(doc, text):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(10)
    pf.line_spacing = 1.12
    pf.left_indent = Inches(0.08)
    pf.right_indent = Inches(0.02)
    para_shading(p, CALL_FILL)
    label, rest = text.split(":", 1)
    r1 = p.add_run(label + ":")
    style_run(r1, 10.5, True, False, RGBColor(0x7A, 0x4A, 0x00))
    r2 = p.add_run(rest)
    style_run(r2, 10.5, False, False, BLACK)
    p.paragraph_format.keep_together = True
    return p


def add_table(doc, header, rows, widths, aligns=None, bold_rows=(), header_size=9.2, body_size=9.2):
    table = doc.add_table(rows=1, cols=len(header))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tblPr = table._tbl.tblPr
    # thin borders
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "C3CCD5")
        borders.append(el)
    tblPr.append(borders)

    hdr = table.rows[0]
    repeat_header(hdr)
    no_split(hdr)
    for i, txt in enumerate(header):
        cell = hdr.cells[i]
        cell.width = Inches(widths[i])
        set_cell_bg(cell, HDR_FILL)
        set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(txt)
        style_run(r, header_size, True, False, RGBColor(0xFF, 0xFF, 0xFF))

    for ri, data in enumerate(rows):
        row = table.add_row()
        no_split(row)
        for ci, txt in enumerate(data):
            cell = row.cells[ci]
            cell.width = Inches(widths[ci])
            set_cell_margins(cell)
            if ri % 2 == 1:
                set_cell_bg(cell, ALT_FILL)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.02
            if aligns and aligns[ci] == "right":
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            r = p.add_run(str(txt))
            style_run(r, body_size, ci == 0 and False or (ri in bold_rows and True), False, BLACK)
            if ri in bold_rows:
                r.bold = True
    # spacer
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    sp.paragraph_format.line_spacing = 1.0
    for run in sp.runs:
        style_run(run, 4)
    return table


# ----------------------------------------------------------------- document
doc = Document()

# base style
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.2)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.07

sec = doc.sections[0]
sec.page_width = Inches(8.5)
sec.page_height = Inches(11)
sec.left_margin = Inches(1.0)
sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.9)
sec.bottom_margin = Inches(0.85)
sec.header_distance = Inches(0.45)
sec.footer_distance = Inches(0.4)
sec.different_first_page_header_footer = True

meta = STATE["meta"]

# running header (pages 2+)
hdr_p = sec.header.paragraphs[0]
hdr_p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = hdr_p.add_run("Alleniom Utilities — DER Program Office  |  Response to Northline Renewables, Feeder ALN-108  |  07/14/2025")
style_run(hr, 8, False, False, GREY)

# footer (all pages)
ftr = sec.footer.paragraphs[0]
ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = ftr.add_run(meta["footer_left"] + "  ·  Page ")
style_run(fr, 8, False, False, GREY)
add_field(ftr, "PAGE")
fr2 = ftr.add_run(" of ")
style_run(fr2, 8, False, False, GREY)
add_field(ftr, "NUMPAGES")

# ---------------- letterhead
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(0)
r = p.add_run(meta["org_name"])
style_run(r, 19, True, False, NAVY)
r.font.spacing = Pt(1.2) if hasattr(r.font, "spacing") else None

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(1)
p.paragraph_format.space_after = Pt(1)
r = p.add_run(meta["org_unit"])
style_run(r, 10.5, False, False, NAVY)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(2)
r = p.add_run(meta["org_address"])
style_run(r, 8.2, False, False, GREY)
pPr = p._p.get_or_add_pPr()
bdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "12")
bottom.set(qn("w:space"), "5")
bottom.set(qn("w:color"), "1F3B57")
bdr.append(bottom)
pPr.append(bdr)

# document type strip
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(12)
p.paragraph_format.space_after = Pt(8)
r = p.add_run("WRITTEN RESPONSE TO PRE-APPLICATION REQUEST")
style_run(r, 10, True, False, GREY)

# date / refs table (borderless)
ref_tbl = doc.add_table(rows=3, cols=2)
ref_tbl.autofit = False
ref_tbl.alignment = WD_TABLE_ALIGNMENT.LEFT
ref_rows = [
    ("Date", meta["date"]),
    ("Our reference", meta["our_ref"]),
    ("Your reference", meta["their_ref"]),
]
for i, (k, v) in enumerate(ref_rows):
    c0, c1 = ref_tbl.rows[i].cells
    c0.width = Inches(1.15)
    c1.width = Inches(5.35)
    for c in (c0, c1):
        set_cell_margins(c, top=10, bottom=10, left=0, right=40)
    p0 = c0.paragraphs[0]
    p0.paragraph_format.space_after = Pt(1)
    p0.paragraph_format.line_spacing = 1.0
    r0 = p0.add_run(k)
    style_run(r0, 9.2, True, False, NAVY)
    p1 = c1.paragraphs[0]
    p1.paragraph_format.space_after = Pt(1)
    p1.paragraph_format.line_spacing = 1.0
    r1 = p1.add_run(v)
    style_run(r1, 9.2, False, False, BLACK)

add_para(doc, "", space_after=2)

# addressee block
for i, line in enumerate(meta["addressee"]):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0 if i < len(meta["addressee"]) - 1 else 3)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(line)
    style_run(r, 10.2, i == 0, False, BLACK)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(0)
p.paragraph_format.space_after = Pt(10)
r = p.add_run(meta["delivery"])
style_run(r, 8.8, False, True, GREY)

# subject block
sub_tbl = doc.add_table(rows=1, cols=1)
sub_tbl.autofit = False
cell = sub_tbl.rows[0].cells[0]
cell.width = Inches(6.5)
set_cell_bg(cell, "EDF1F5")
set_cell_margins(cell, top=110, bottom=110, left=140, right=140)
p = cell.paragraphs[0]
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing = 1.1
r = p.add_run("Subject:  ")
style_run(r, 10, True, False, NAVY)
r = p.add_run(meta["subject"])
style_run(r, 10, True, False, BLACK)

add_para(doc, "", space_after=4)
add_para(doc, meta["salutation"], space_before=4, space_after=8)

# ---------------- body
for block in STATE["body"]:
    t = block["type"]
    if t == "p":
        add_para(doc, block["text"], align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    elif t == "h1":
        add_heading(doc, block["text"], 1)
    elif t == "h2":
        add_heading(doc, block["text"], 2)
    elif t == "bullets":
        for item in block["items"]:
            add_bullet(doc, item)
        # small spacer after list
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.0
    elif t == "callout":
        add_callout(doc, block["text"])
    elif t == "table":
        if block["id"] == "figures":
            rows = STATE["capacity"]["derivation"]
            bold = {i for i, r in enumerate(rows) if r[1] in ("0.800 MW", "2.200 MW")}
            add_table(doc, block["header"], rows, block["widths"],
                      aligns=block["align"], bold_rows=bold, body_size=8.6)
        elif block["id"] == "determinations":
            add_table(doc, block["header"], block["rows"], block["widths"], body_size=8.3)
        elif block["id"] == "standards":
            add_table(doc, block["header"], block["rows"], block["widths"], body_size=8.3)

# ---------------- signature (kept together on one page)
sig = meta["signature"]
sig_paras = []
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(4)
r = p.add_run("Yours sincerely,")
style_run(r, 10.5, False, False, BLACK)
sig_paras.append(p)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(24)
p.paragraph_format.space_after = Pt(0)
r = p.add_run("_______________________________")
style_run(r, 10.5, False, False, GREY)
sig_paras.append(p)

for text, bold, size, color, space in [
    (sig["name"], True, 10.8, BLACK, 2),
    (sig["title"], False, 10.2, BLACK, 0),
    (sig["for_line"], False, 10.2, BLACK, 0),
    (sig["contact"], False, 9.2, GREY, 0),
]:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    style_run(r, size, bold, False, color)
    sig_paras.append(p)

for p in sig_paras[:-1]:
    p.paragraph_format.keep_with_next = True

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(12)
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing = 1.08
r = p.add_run("cc:  ")
style_run(r, 9, True, False, NAVY)
r = p.add_run(sig["cc"])
style_run(r, 9, False, False, GREY)

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing = 1.08
r = p.add_run("Enclosures:  ")
style_run(r, 9, True, False, NAVY)
r = p.add_run("Annex B — Records relied on; Annex C — Program Office case record (internal file copy). A copy of this letter is retained in the Program Office correspondence folder of the document store.")
style_run(r, 9, False, False, GREY)

# ---------------- Annex B
doc.add_page_break()
ab = STATE["annex_b"]
add_heading(doc, ab["title"], 1)
add_para(doc, ab["intro"], 9.6, italic=True, color=GREY, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
add_table(doc, ab["header"], ab["rows"], ab["widths"],
          aligns=["center", "left", "left", "left"], body_size=8.0, header_size=8.5)

# ---------------- Annex C
ac = STATE["annex_c"]
add_heading(doc, ac["title"], 1)
add_para(doc, ac["intro"], 9.6, italic=True, color=GREY, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
rows = [[k, v] for k, v in ac["fields"]]
tbl = add_table(doc, ["Item", "Record"], rows, [1.75, 4.75], body_size=8.3, header_size=8.5)
# bold the item column of annex C
for row in tbl.rows[1:]:
    for r in row.cells[0].paragraphs[0].runs:
        r.bold = True

# document properties
cp = doc.core_properties
cp.title = "Response to Pre-Application Request — Feeder ALN-108 (Northline Renewables LLC)"
cp.subject = "Written capacity confirmation, conditions and pre-application dialogue — Feeder ALN-108, Elderpine substation"
cp.author = "Alleniom Utilities — DER Program Office"
cp.category = "Correspondence"
cp.comments = ("Determination: 3.0 MW not confirmed; 0.8 MW available as of 07/14/2025 "
               "(3.0 MW published HCM-2024-Q2 less 1.2 MW PXA-2024-0231 and 1.0 MW PXA-2025-0044); "
               "shortfall 2.2 MW. Case work package 44 closed 07/14/2025; follow-ups WP 47 and WP 48.")
cp.keywords = "ALN-108; Elderpine; hosting capacity; pre-application; Northline Renewables; DER Program Office"

doc.save(OUT)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
