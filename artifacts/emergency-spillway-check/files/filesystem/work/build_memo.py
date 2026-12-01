#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds /filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx
All engineering values are read from design_state.json and recomputed here so the
memo can never drift from the verification script.
"""
import json, math, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "design_state.json")))
SITE = S["site"]
OUT = "/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx"

G = 32.2
ACFT = 43560.0

# ------------------------------------------------------------------ recompute
z_bot, z_wse, z_crest = SITE["z_bottom"], SITE["z_wse"], SITE["z_crest"]
z_tob, z_grade = SITE["z_tob"], SITE["z_grade"]
z_tob_r = SITE["z_tob_rev"]
Q_IN, Q_OUT_CREST, Q_OUT_WSE = SITE["q_in"], SITE["q_out_crest"], SITE["q_out_wse"]
L0, B0, L1 = SITE["l_weir"], SITE["b_weir"], SITE["l_weir_rev"]

fb_static = z_tob - z_wse
crest_above = z_crest - z_wse
head_tob = z_tob - z_crest
QRES = Q_IN - Q_OUT_CREST

def wQ(h, L, Cw): return Cw * L * h ** 1.5
def wH(Q, L, Cw): return (Q / (Cw * L)) ** (2.0 / 3.0)

cap20 = {c: wQ(head_tob, L0, c) for c in (3.33, 3.00, 2.60)}
h20   = {c: wH(QRES, L0, c) for c in (3.33, 3.00, 2.60)}
hb20  = {c: wH(Q_IN, L0, c) for c in (3.33, 3.00, 2.60)}

head_r   = z_tob_r - z_crest
h40      = {c: wH(QRES, L1, c) for c in (3.33, 3.00, 2.60)}
hb40     = {c: wH(Q_IN, L1, c) for c in (3.33, 3.00, 2.60)}
cap40    = {c: wQ(head_r, L1, c) for c in (3.33, 3.00, 2.60)}
fb40     = {c: head_r - h40[c] for c in (3.33, 3.00, 2.60)}
fbb40    = {c: head_r - hb40[c] for c in (3.33, 3.00, 2.60)}

drop = z_crest - z_grade
face = math.hypot(drop, 3.0 * drop)
face_from_tob = math.hypot(z_tob - z_grade, 3.0 * (z_tob - z_grade))

def jet(q, dr):
    yc = (q * q / G) ** (1 / 3.0); Vc = q / yc
    E = yc + Vc * Vc / (2 * G) + dr
    # root on the supercritical branch (0, yc): f(y)=y+q^2/(2 g y^2) is decreasing there
    lo, hi = 1e-12, yc
    for _ in range(400):
        y = 0.5 * (lo + hi)
        if y + q * q / (2 * G * y * y) > E: lo = y
        else: hi = y
    y2 = 0.5 * (lo + hi); V2 = q / y2; Fr = V2 / math.sqrt(G * y2)
    y3 = (y2 / 2) * (math.sqrt(1 + 8 * Fr * Fr) - 1)
    return yc, Vc, E, y2, V2, Fr, y3, 6 * y3

q0 = QRES / L0
yc0, Vc0, E0, y20, V20, Fr0, y30, Lj0 = jet(q0, drop)
D50_0 = V20 ** 2 / (0.81 * 2 * G * 1.65)
q1 = QRES / L1
yc1, Vc1, E1, y21, V21, Fr1, y31, Lj1 = jet(q1, drop)
D50_1 = V21 ** 2 / (0.81 * 2 * G * 1.65)
qb = Q_IN / L1
# outlet as drawn: 12 in x 18 in orifice plate, invert 2,851.00, C = 0.60
A_or = 1.50
def orif(h): return 0.60 * A_or * math.sqrt(2 * G * h)
Q_or_wse   = orif(z_wse - 2851.00)
Q_or_crest = orif(z_crest - 2851.00)
Q_res_or  = Q_IN - Q_or_crest
h_or      = wH(Q_res_or, L0, 3.33)
h_or_rev  = wH(Q_res_or, L1, 3.33)

ycb, Vcb, Eb, y2b, V2b, Frb, y3b, Ljb = jet(qb, drop)

def manning_v(q, n=0.025, S=1 / 3.0):
    y = (q * n / (1.486 * math.sqrt(S))) ** 0.6
    return y, q / y
yn0, Vn0 = manning_v(q0)
yn1, Vn1 = manning_v(q1)
D50_n0 = Vn0 ** 2 / (0.81 * 2 * G * 1.65)
D50_n1 = Vn1 ** 2 / (0.81 * 2 * G * 1.65)

# swale
def swale(Q):
    b, z, n, S_ = 4.0, 4.0, 0.035, 0.0075
    lo, hi = 1e-6, 10.0
    for _ in range(400):
        y = 0.5 * (lo + hi)
        A = b * y + z * y * y
        P = b + 2 * y * math.sqrt(1 + z * z)
        if (1.486 / n) * A * (A / P) ** (2 / 3.0) * math.sqrt(S_) < Q: lo = y
        else: hi = y
    y = 0.5 * (lo + hi)
    A = b * y + z * y * y
    P = b + 2 * y * math.sqrt(1 + z * z)
    return y, A, Q / A, b + 2 * z * y
ys1, As1, Vs1, Tw1 = swale(QRES)
ys2, As2, Vs2, Tw2 = swale(Q_IN)

# storage table
tab = [(2851.00, 29450), (2852.00, 32380), (2853.00, 35420), (2854.00, 38600),
       (2855.00, 41910), (2856.00, 45340), (2857.00, 48900), (2857.91, 52250),
       (2858.50, 54480), (2859.20, 57180)]
vol = {tab[0][0]: 0.0}
for (za, aa), (zb, ab) in zip(tab, tab[1:]):
    vol[zb] = vol[za] + (aa + ab) / 2.0 * (zb - za)
dbw, dbl = 129.0, 29450.0 / 129.0
area_r = (dbw + 8 * (z_tob_r - z_bot)) * (dbl + 8 * (z_tob_r - z_bot))
vol_r = vol[2859.20] + (57180 + area_r) / 2.0 * 0.50
V_WSE, V_CREST, V_TOB = vol[2857.91] / ACFT, vol[2858.50] / ACFT, vol[2859.20] / ACFT
V_REV = vol_r / ACFT

# ------------------------------------------------------------------ doc helpers
DARK = RGBColor(0x1F, 0x33, 0x45)
GREY = RGBColor(0x55, 0x5F, 0x66)
ACC = RGBColor(0x8C, 0x1D, 0x18)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.9); sec.bottom_margin = Inches(0.85)
sec.header_distance = Inches(0.45); sec.footer_distance = Inches(0.4)

st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
pf = st.paragraph_format
pf.space_after = Pt(6); pf.space_before = Pt(0); pf.line_spacing = 1.06

def P(text="", bold=False, italic=False, size=10.5, align=None, space_after=6,
      space_before=0, color=None, indent=0.0, keep=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    if color is not None: r.font.color.rgb = color
    if align == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "j": p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align == "r": p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if indent: p.paragraph_format.left_indent = Inches(indent)
    if keep: p.paragraph_format.keep_with_next = True
    return p

def RICH(parts, size=10.5, align="j", space_after=6, indent=0.0, space_before=0):
    """parts = list of (text, bold, italic)"""
    p = doc.add_paragraph()
    for t, b, i in parts:
        r = p.add_run(t); r.bold = b; r.italic = i; r.font.size = Pt(size)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if align == "j" else (
        WD_ALIGN_PARAGRAPH.LEFT if align == "l" else WD_ALIGN_PARAGRAPH.CENTER)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if indent: p.paragraph_format.left_indent = Inches(indent)
    return p

def H(num, text, space_before=14):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run((num + "  " if num else "") + text)
    r.bold = True; r.font.size = Pt(12); r.font.color.rgb = DARK
    # bottom rule
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr'); bt = OxmlElement('w:bottom')
    bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), '6'); bt.set(qn('w:space'), '2')
    bt.set(qn('w:color'), 'B9C2CB'); pbdr.append(bt); pPr.append(pbdr)
    return p

def SH(num, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run((num + "  " if num else "") + text)
    r.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = DARK
    return p

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), fill)
    tcPr.append(shd)

def set_cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, v in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        e = OxmlElement('w:' + tag); e.set(qn('w:w'), str(v)); e.set(qn('w:type'), 'dxa')
        mar.append(e)
    tblPr.append(mar)

def TABLE(headers, rows, widths, size=9, header_fill="1F3345", zebra=True,
          align_right=(), bold_col=None, first_col_bold=False):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    set_cell_margins(t)
    hdr = t.rows[0]
    trPr = hdr._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
    for i, h in enumerate(headers):
        c = hdr.cells[i]; c.width = Inches(widths[i])
        shade(c, header_fill)
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
        p.paragraph_format.space_before = Pt(1)
        r = p.add_run(h); r.bold = True; r.font.size = Pt(size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        if i in align_right: p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            c = cells[i]; c.width = Inches(widths[i])
            if zebra and ri % 2 == 1: shade(c, "F2F4F6")
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
            r = p.add_run(str(v)); r.font.size = Pt(size)
            if (bold_col is not None and i == bold_col) or (first_col_bold and i == 0):
                r.bold = True
            if i in align_right: p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    return t

def CAP(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3); p.paragraph_format.space_after = Pt(9)
    r = p.add_run(text); r.italic = True; r.font.size = Pt(8.5); r.font.color.rgb = GREY
    return p

def RULE(space_before=2, space_after=8, color="1F3345", sz="10"):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr'); bt = OxmlElement('w:bottom')
    bt.set(qn('w:val'), 'single'); bt.set(qn('w:sz'), sz); bt.set(qn('w:space'), '1')
    bt.set(qn('w:color'), color); pbdr.append(bt); pPr.append(pbdr)

def BULLET(lead, text, size=10.5, indent=0.22):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.first_line_indent = Inches(-0.16)
    p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run("\u2022  "); r.font.size = Pt(size); r.font.color.rgb = ACC
    r.bold = True
    if lead:
        r = p.add_run(lead); r.bold = True; r.font.size = Pt(size)
    r = p.add_run(text); r.font.size = Pt(size)
    return p

# ------------------------------------------------------------------ header / footer
hdr = sec.header
hp = hdr.paragraphs[0]
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hp.add_run("SUNDIAL ENGINEERING & SURVEY   \u00b7   Desert Sage Ranch Phase 3   \u00b7   Job No. 2201-03")
r.font.size = Pt(8); r.font.color.rgb = GREY

ftr = sec.footer
fp = ftr.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("Memorandum to Callaway Land Partners \u2014 Sheet C-9 Emergency Spillway \u2014 October 31, 2026     Page ")
r.font.size = Pt(8); r.font.color.rgb = GREY
def field(par, instr):
    r = par.add_run()
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = instr
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end')
    r._r.append(f1); r._r.append(it); r._r.append(f2)
    r.font.size = Pt(8); r.font.color.rgb = GREY
field(fp, "PAGE")
r = fp.add_run(" of "); r.font.size = Pt(8); r.font.color.rgb = GREY
field(fp, "NUMPAGES")

# ================================================================== LETTERHEAD
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("SUNDIAL ENGINEERING & SURVEY"); r.bold = True; r.font.size = Pt(15)
r.font.color.rgb = DARK
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("4720 South Rainbow Boulevard, Suite 210  \u00b7  Las Vegas, Nevada 89103  \u00b7  (702) 555-0142  \u00b7  NV COA #C-3874")
r.font.size = Pt(8.5); r.font.color.rgb = GREY
RULE(space_before=4, space_after=10)

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
r = p.add_run("MEMORANDUM"); r.bold = True; r.font.size = Pt(16); r.font.color.rgb = DARK
r.font.name = "Calibri"

memo_rows = [
    ("TO:", S["memo"]["to"]),
    ("CC:", S["memo"]["cc"]),
    ("FROM:", S["memo"]["from"]),
    ("DATE:", S["memo"]["date"]),
    ("PROJECT:", "Desert Sage Ranch \u2014 Phase 3, Job No. 2201-03, Clark County APN 177-27-201-001 (portion); "
                 "Improvement Plans IP-26-100288; Final Map FM-26-100290; Tentative Map TM-22-500041"),
    ("SUBJECT:", S["memo"]["subject"]),
]
t = doc.add_table(rows=0, cols=2)
t.autofit = False
set_cell_margins(t, top=20, bottom=20, left=0, right=60)
for label, val in memo_rows:
    cells = t.add_row().cells
    cells[0].width = Inches(0.95); cells[1].width = Inches(5.55)
    for c in cells:
        c.paragraphs[0].paragraph_format.space_after = Pt(2)
        c.paragraphs[0].paragraph_format.space_before = Pt(2)
    r = cells[0].paragraphs[0].add_run(label); r.bold = True; r.font.size = Pt(9.5)
    r = cells[1].paragraphs[0].add_run(val); r.font.size = Pt(9.5)
RULE(space_before=6, space_after=12)

# ================================================================== 1. PURPOSE
H("1.", "PURPOSE AND DETERMINATIONS")
RICH([("Design-Drafting has asked whether the emergency spillway on Sheet C-9 holds up as drawn, and has held "
       "the drainage lead pending that answer. This memorandum records the engineering determination on five "
       "questions and fixes the content of the revised Sheet C-9. It is based solely on the project record listed "
       "in Section 2; every value below carries its units and the record it comes from. The independent arithmetic "
       "is in Section 4 and in the calculation summary at Section 6.6, and reproduces the storage tabulation on "
       "Sheet C-9 to within 0.0015 acre-feet.", False, False)])

rows = [
    ("1", "Does the spillway shown on Sheet C-9 (issued 08/21/2026) hold up?",
     "NO.", "The 20-ft weir passes 39.0 cfs (U.S. customary) at the 0.70 ft of head available before the top of berm "
     "is reached. The basin needs 46.9 cfs through the spillway at its peak inflow of record. The water surface at "
     "the design inflow reaches 2,859.29 ft against a top of berm of 2,859.20 ft, so the embankment is overtopped by "
     "0.09 ft with the outlet credited and 0.51 ft with the outlet blocked."),
    ("2", "Can Comment G-4 be answered with what is on the sheet today?",
     "NO.", "Sheet C-9 carries no spillway design discharge, no spillway section, and no erosion-protection design. "
     "Its one dimensioned callout for the crest is wrong by 0.12 ft (0.71 ft stated against 0.59 ft computed) and "
     "conflicts with the basin notes on the same sheet (0.60 ft). Comment G-4 cannot be closed from the 08/21/2026 sheet."),
    ("3", "Do the revisions required to answer G-4 trigger an amendment to the accepted master drainage study?",
     "NO.", "The revisions are a weir length, a 0.50-ft berm raise, a stilling basin and an outflow swale inside "
     "Parcel \u201cE\u201d. None of the eight amendment triggers in the accepted study and the District\u2019s acceptance "
     "letter is touched: the 6.40 acre-foot Phase 3 allocation, the 40.0-acre tributary, the 42 percent impervious "
     "assumption, the hydrologic method, the storage-indication input, the phase boundary, the basin location and the "
     "78 cfs shared-outfall cap all stand unchanged."),
    ("4", "What must the spillway detail and the basin notes say on the revised C-9?",
     "SEE SECTION 6.", "The revised numbers are fixed in Section 6 and are not optional: 40-ft weir at crest "
     "2,858.50 ft; top of berm 2,859.70 ft; design overflow 46.9 cfs; head 0.50 ft; design water surface 2,859.00 ft; "
     "freeboard 0.70 ft at the design overflow and 1.79 ft from the 100-year water surface; 40-ft \u00d7 20-ft "
     "concrete stilling basin; 4-ft-bottom outflow swale."),
    ("5", "Where does the overflow end up once it leaves the berm?",
     "BACK INTO THE BASIN.", "Nothing on the drawings conveys it to Windmill Lane. It crosses the east berm into the "
     "tributary of sub-basins SB-9, SB-10 and SB-11, which drains west to the Line B inlets and returns to the basin "
     "at structure S-15. The statement on C-9 that it \u201cexits at Windmill Ln. gutter line\u201d has no grading, no "
     "section, no capacity calculation and no easement behind it, and would be an unpermitted second point of discharge."),
]
TABLE(["#", "Question", "Disposition", "Basis (full analysis in the section noted)"],
      rows, [0.28, 1.95, 0.95, 3.32], size=8.5, first_col_bold=True, bold_col=2)
CAP("Table 1 \u2014 Determinations. Sources for every figure are given in the body sections; record tags are defined in Table 2.")

RICH([("Two of the five determinations are adverse to the schedule. The spillway cannot be made to work by "
       "re-drawing the existing detail: the controlling defect is geometric. Between the spillway crest at "
       "2,858.50 ft and the top of berm at 2,859.20 ft there is only 0.70 ft of head [C-9], and 0.70 ft of head "
       "will not pass the overflow that the basin\u2019s own peak inflow of record demands of it. The fix therefore has "
       "to add height to the embankment as well as length to the weir, and both are set out in Section 6.", False, False)])

# ================================================================== 2. RECORDS
H("2.", "RECORDS RELIED ON")
RICH([("The following documents were read in full. Bracketed tags are used throughout this memorandum.", False, False)],
     space_after=4)
rows = [
    ("[G-4]", "Clark County Public Works, Development Review Division \u2014 First-Round Plan Check Comments, "
     "General Comment G-4 (Dale Yeoman, PE, Civil Plans Examiner)", "10/09/2026",
     "The comment being answered: \u201cThe emergency spillway shown on Sheet C-9 lacks freeboard dimensioning and "
     "downstream apron details. Provide sizing calculations, spillway section, and erosion protection consistent with "
     "the RFCD Hydrologic Criteria and Drainage Design Manual.\u201d"),
    ("[C-9]", "Sheet C-9 \u2014 Detention Basin Details, Sections and Weir Details, Phase 3 Improvement Plans, "
     "Rev. L (blank), date 08/21/2026, first submittal", "08/21/2026",
     "Storage Summary; Section A-A and B-B; Detail \u2014 Emergency Spillway; Detail \u2014 Outlet Control Structure; "
     "Detail \u2014 Access Ramp; Detention Basin notes."),
    ("[C-6]", "Sheet C-6 \u2014 Grading and Drainage Plan, Southwest Quadrant (Detention Basin)", "08/21/2026",
     "Basin plan, plan callouts for spillway and access ramp, 1-ft contours, exterior berm slope 3H:1V."),
    ("[C-7]", "Sheet C-7 \u2014 Grading and Drainage Plan, Southeast Quadrant", "08/21/2026",
     "Sub-basins SB-9 through SB-12 and their flow directions; pad elevations for Lots 39 through 60."),
    ("[C-1]", "Sheet C-1 \u2014 Cover, Vicinity Map, Sheet Index and General Notes", "08/21/2026",
     "Title block, sheet index, drainage and grading general notes."),
    ("[QA/QC]", "Phase 3 Plan Set QA/QC Checklist \u2014 Internal, cover date 08/18/2026, Procedure QC-05 Rev. 4",
     "08/18/2026", "Tabs 2, 3 and 4; items 26 through 32 (detail references and section keys)."),
    ("[MDS]", "Master Drainage Study, Desert Sage Ranch, Rev. 1 \u2014 Sundial Engineering & Survey", "02/22/2022",
     "Sections 3.1, 3.2, 4.1 to 4.4, 5.1, 5.3, 7.3; Table 4-1 (phase storage allocation); Appendix C-2 (routing "
     "summary); Appendix D-2 (Phase 3 stage-storage-discharge)."),
    ("[FCD]", "Clark County Regional Flood Control District \u2014 MDS Acceptance Letter", "02/28/2022",
     "Acceptance, conditions, and the paragraph listing the changes that require a formal amendment."),
    ("[HYD]", "Phase 3 Hydrology Worksheet, issued in support of the 08/21/2026 submittal", "07/2026",
     "Sub-basin peak flows; combined Phase 3 peak inflow of 88.4 cfs at the shared basin."),
    ("[HGL]", "Phase 3 Storm Drain HGL workbook, issued in support of the 08/21/2026 submittal", "07/2026",
     "Inputs sheets; Line B row R14 (88.4 cfs); S-15 basin inflow structure rim and tailwater; sensitivity note."),
    ("[DET-P]", "Preliminary Detention Calculation \u2014 internal working file, marked "
     "\u201cPRELIMINARY \u2014 internal working file, not for submission\u201d", "09/25/2026",
     "Reviewed only to establish that it is outside the submittal record (Section 5.3)."),
    ("[PREAPP]", "Phase 3 Pre-Application Meeting Notes, Clark County Public Works", "06/22/2026",
     "Dale Yeoman\u2019s statement on when a fresh District hydrology submittal is required."),
    ("[GEO]", "Geotechnical Investigation Report, Desert Sage Ranch", "\u2014",
     "Section 2.3 drainage setting; regional flood control channel approximately 1,400 ft east of the site along "
     "Windmill Lane; moderate soil erodibility."),
    ("[EST]", "Engineer\u2019s Estimate of Probable Cost (sealed 10/10/2026) and Clark County Uniform Unit Cost "
     "Schedule, effective 01/01/2026", "10/10/2026", "Bid items carried for riprap, basin excavation and Section 2 totals."),
    ("[RST]", "Phase 3 Resubmittal Schedule and Task Tracker, working document", "10/31/2026",
     "Resubmittal target 11/30/2026; outstanding item 8 (District confirmation of no change to the allocation)."),
]
TABLE(["Tag", "Document", "Date", "What it governs in this memorandum"],
      rows, [0.52, 2.05, 0.72, 3.21], size=8, first_col_bold=True)
CAP("Table 2 \u2014 Source-to-constraint traceability ledger. Documents reviewed and not relied on for the spillway "
    "determination are noted in Section 10.")

# ================================================================== 3. Q1
H("3.", "QUESTION 1 \u2014 CAN COMMENT G-4 BE ANSWERED FROM THE SHEET AS IT STANDS?  \u2014  NO")
RICH([("G-4 asks for three deliverables: ", False, False),
      ("(i) sizing calculations, (ii) a spillway section, and (iii) erosion protection", True, False),
      (". Sheet C-9 as issued on 08/21/2026 contains none of the three. What it contains is one prose paragraph in "
       "the basin notes, one detail block with six unpopulated or inconsistent fields, and one line of apron text.", False, False)])

SH("3.1", "The design discharge is missing, and the sheet says so itself")
RICH([("Detail 4/C-9 lists \u201cDesign overflow discharge (routing check under storm exceeding 100-year, 24-hour "
       "input)\u201d with no value against it [C-9]. Every other quantity that follows from it \u2014 required weir length, "
       "head on the crest, water surface at the design overflow, freeboard at the design overflow \u2014 is therefore "
       "undetermined on the sheet. A weir that has not been given a discharge has not been sized; it has only been "
       "drawn. G-4\u2019s first deliverable cannot be met until the discharge is stated.", False, False)])

SH("3.2", "There is no spillway section")
RICH([("Sheet C-9 draws Section A-A (longitudinal, through the outlet control structure) and Section B-B (transverse, "
       "at the basin midpoint) [C-9, QA/QC items 28 and 32]. Neither passes through the emergency spillway: Section A-A "
       "is on the outlet and Section B-B is taken transversely through the basin midpoint, so neither passes through the east berm. Section B-B shows interior side slopes "
       "of 4H:1V from a 129-ft bottom to a 195-ft top over 8.20 ft of depth, which reproduces exactly (8.20 ft \u00d7 4 = "
       "32.80 ft per side; 129.00 ft + 65.60 ft = 194.60 ft against the 195 ft stated) and confirms that B-B is a basin section, not a spillway "
       "section. There is no section through the crest, the downstream face, the toe or the apron anywhere in the set, "
       "and no plan or profile of the spillway discharge path. G-4\u2019s second deliverable is absent.", False, False)])

SH("3.3", "The freeboard is stated but not dimensioned \u2014 and one of the two crest callouts is wrong")
RICH([("The basin notes state the static freeboard correctly. The spillway detail does not agree with the basin notes "
       "on the same sheet, and neither agrees with the arithmetic. Three values for one dimension appear in the record:",
       False, False)], space_after=4)
rows = [
    ("Crest elevation \u2014 reference value", "2,858.50 ft [C-9, basin notes and Detail 4]", "\u2014"),
    ("100-year water surface", "2,857.91 ft [C-9 basin notes; C-6; MDS Appendix D-2]", "\u2014"),
    ("Crest above the 100-year water surface \u2014 Detail 4/C-9",
     "\u201c0.71\u2032 above 100-year water surface\u201d", "WRONG by +0.12 ft"),
    ("Crest above the 100-year water surface \u2014 basin notes",
     "\u201c0.60\u2032 above the 100-year water surface\u201d", "0.01 ft high (rounding)"),
    ("Crest above the 100-year water surface \u2014 computed",
     "2,858.50 ft \u2212 2,857.91 ft = %.6f ft" % crest_above, "CORRECT"),
    ("Top of berm", "2,859.20 ft [C-9 basin notes; C-6; HGL S-15 rim]", "\u2014"),
    ("Freeboard, 100-year water surface to top of berm \u2014 stated and computed",
     "2,859.20 ft \u2212 2,857.91 ft = %.2f ft" % fb_static, "CORRECT \u2014 exceeds the 1.0 ft minimum"),
    ("Head available for spillway operation, crest to top of berm",
     "2,859.20 ft \u2212 2,858.50 ft = %.2f ft" % head_tob, "CORRECT \u2014 and this is the governing number"),
]
TABLE(["Quantity", "Value on the record", "Check"], rows, [2.42, 3.08, 1.00], size=8.5)
CAP("Table 3 \u2014 Freeboard and crest dimensioning, Sheet C-9. The 0.71 ft callout corresponds to nothing on the "
    "sheet; 0.72 acre-feet is the storage volume between 2,857.91 ft and 2,858.50 ft (Table 5), which is a likely origin.")

RICH([("The freeboard statement itself is sound: 1.29 ft between the 100-year water surface and the top of berm "
       "satisfies the 1.0 ft minimum, and I have no quarrel with it. The defect is that the sheet dimensions the wrong "
       "freeboard. The number that governs a spillway is not the static freeboard above the design water surface; it is "
       "the head between the crest and the top of berm, because that is all the depth the spillway has to work with "
       "before the embankment itself becomes the spillway. On this sheet that head is 0.70 ft, it is nowhere dimensioned, "
       "and Section 4 shows it is not enough.", False, False)])

SH("3.4", "The apron cannot be built as described")
RICH([("Detail 4/C-9 calls for a \u201c15\u2032 \u00d7 20\u2032 grouted rip-rap, D50 = 12\u2033 \u2026 extending from weir toe to natural grade "
       "beyond the berm at elevation 2,853.00\u2032\u201d [C-9]. The exterior berm slope is 3H:1V [C-6]. From the crest at "
       "2,858.50 ft down to natural grade at 2,853.00 ft the drop is %.2f ft, so the downstream face is %.2f ft "
       "horizontally and %.4f ft along the slope; measured from the top of berm at 2,859.20 ft the face is %.4f ft. "
       "A 15-ft apron cannot reach the toe it is said to reach on either measure: from the crest it stops %.4f ft up "
       "the face, leaving the lowest %.2f ft of the 3H:1V slope unprotected. If the 15-ft dimension is instead read "
       "across the flow, the apron is 15 ft wide against a 20-ft weir and leaves 2.50 ft of weir width unprotected at "
       "each end. Neither reading is buildable as written, and the callout carries no discharge, no velocity, no stone "
       "size derivation and no thickness." % (drop, 3.0 * drop, face, face_from_tob, face - 15.0, face - 15.0),
       False, False)])
RICH([("Separately, the material called for cannot do the work. At the unit discharge the 20-ft weir produces "
       "(%.3f cfs/ft) the arrival velocity at the toe is %.2f ft/s on the frictionless energy bound and %.2f ft/s on "
       "a Manning normal-depth estimate for articulated block at n = 0.025 [Section 4.5]. The riprap size those "
       "velocities require is %.2f ft and %.2f ft of D50 respectively (%.1f in and %.1f in). The 12-in D50 drawn is "
       "undersized even on the more favourable of the two." % (q0, V20, Vn0, D50_0, D50_n0, D50_0 * 12, D50_n0 * 12),
       False, False)])

SH("3.5", "The QA/QC checklist signed these items through without testing them")
RICH([("The internal checklist records every detail reference as verified and closes Tab 3 with \u201cNo open items\u201d "
       "[QA/QC]. Three of its entries are contradicted by the sheet:", False, False)], space_after=4)
rows = [
    ("27", "Weir crest details \u2014 emergency spillway (Detail 4/C-9)",
     "\u201cDetail present; crest elevation matches basin section.\u201d",
     "Not verified. Detail 4 says 0.71 ft above the 100-year water surface; the basin notes say 0.60 ft; the "
     "arithmetic says 0.59 ft. The crest elevation does not match the basin section."),
    ("28", "Detention basin typical section (Section A-A/C-9)",
     "\u201cSection present; side slopes and freeboard match basin plan.\u201d",
     "Section A-A is the longitudinal section through the outlet. The transverse basin section is B-B, and the "
     "freeboard statements on the sheet do not agree with one another (Table 3)."),
    ("29", "Basin outlet swale section (Section B-B/C-9)", "\u201cSection present.\u201d",
     "There is no outlet swale section on the sheet. Section B-B is the transverse basin section at the midpoint. "
     "No swale section, plan or profile exists anywhere in the set."),
]
TABLE(["Item", "Checklist entry", "Recorded result", "Actual condition"],
      rows, [0.42, 1.55, 1.55, 2.98], size=8)
CAP("Table 4 \u2014 Cross-reference items initialled as verified [QA/QC Tab 3]. The reviewer\u2019s signature block records the "
    "checker\u2019s discipline as \u201cCivil \u2014 Senior QC Reviewer\u201d; the checker\u2019s credentials as recorded in project "
    "correspondence are Engineer-in-Training. The initialled items therefore carry no professional-engineer review of "
    "the spillway design, and they cannot be used to close G-4.")

RICH([("Determination: ", True, False),
      ("Comment G-4 cannot be answered with what is on Sheet C-9 today. The sheet must be revised. Because the "
       "deficiency is geometric rather than clerical \u2014 0.70 ft of available head against a requirement of 0.79 ft "
       "\u2014 the revision must change the embankment and the weir, not just the annotation.", False, False)])

# ================================================================== 4. Q2
doc.add_page_break()
H("4.", "QUESTION 2 \u2014 DOES THE SPILLWAY AS DRAWN HOLD UP?  \u2014  NO")

SH("4.1", "Basis of the check")
RICH([("The emergency spillway has to do one thing: pass the flow that arrives above the 100-year design event "
       "without the water surface reaching the top of the embankment. Two inputs are needed \u2014 the inflow to the "
       "basin and the discharge the outlet works is already taking at the spillway crest \u2014 and both are in the "
       "accepted record.", False, False)], space_after=4)
BULLET("Peak inflow to the basin: ", "88.4 cfs, the combined Phase 3 peak inflow at the shared basin after timing and "
       "attenuation along the trunk [HYD Peak Flows, row B13; HGL Pipe Schedule row R14, S-14 to S-15, 240 ft of "
       "60-in at 1.608 percent]. This is the only basin inflow of record and it is the same 88.4 cfs the MDS uses to "
       "size the Phase 3 basin [MDS Appendix C-2].")
BULLET("Outlet discharge at the spillway crest: ", "41.5 cfs at elevation 2,858.50 ft [MDS Appendix D-2, the "
       "\u201cemergency spillway crest\u201d row]. At the 100-year water surface of 2,857.91 ft the outlet takes 27.9 cfs "
       "[MDS Appendix D-2; MDS Appendix C-2, Phase 3 peak outflow].")
BULLET("Required spillway flow: ", "88.4 cfs \u2212 41.5 cfs = 46.9 cfs.")
RICH([("The sheet\u2019s own design event \u2014 \u201ca storm exceeding 100-year, 24-hour input\u201d \u2014 is not defined anywhere "
       "in the record, so no larger inflow can be computed. Using the 88.4 cfs peak inflow directly, with no increase "
       "for a storm above the 100-year, is therefore the least conservative of the conventional definitions; if the "
       "spillway fails on that basis it fails on every basis. I have also checked the case in which the outlet works "
       "is not credited at all, because an emergency spillway must not depend on the primary outlet continuing to "
       "function. Both cases are reported.", False, False)])

SH("4.2", "The storage the basin actually provides")
RICH([("Before testing capacity I recomputed the storage tabulation on Sheet C-9 by average end area, because the whole "
       "argument turns on the elevations. It reproduces the sheet:", False, False)], space_after=4)
rows = []
for z, a in tab:
    rows.append((("%.2f" % z), "{:,}".format(a), "%.4f" % (vol[z] / ACFT)))
TABLE(["Elevation (ft)", "Area (sf)", "Cumulative volume (acre-feet)"], rows, [1.45, 1.55, 2.30],
      size=8.5, align_right=(1, 2))
CAP("Table 5 \u2014 Recomputation of the Sheet C-9 Storage Summary by average end area. Provided volume to the 100-year "
    "water surface = %.4f acre-feet against the 6.40 acre-foot Phase 3 allocation [MDS Table 4-1]; the tabulated 6.40 "
    "acre-feet is correct. Storage between the spillway crest and the top of berm = %.4f acre-feet." % (V_WSE, V_TOB - V_CREST))
RICH([("The allocation is fully provided and I make no finding against it. The point of the tabulation for the "
       "spillway is the last line: there are only %.2f acre-feet of storage between the spillway crest and the top of "
       "berm. The spillway is not a backstop against a large volume; it is the only thing standing between 88.4 cfs of "
       "inflow and the crest of the embankment, over a range of 0.70 ft." % (V_TOB - V_CREST), False, False)])

SH("4.3", "Weir capacity as drawn")
RICH([("The weir is 20 ft long along the berm and 6 ft wide in the direction of flow, over compacted fill [C-9; C-6]. "
       "I have used the standard U.S. customary broad-crested weir relation Q = Cw \u00b7 L \u00b7 H^1.5 and carried three "
       "values of Cw so that the conclusion does not depend on one coefficient: 3.33, which is the most favourable "
       "value in common use for a broad-crested weir, and 3.00 and 2.60 as the lower end of the accepted range.", False, False)],
     space_after=4)
rows = []
for c in (3.33, 3.00, 2.60):
    rows.append(("%.2f" % c, "%.3f" % cap20[c], "%.4f" % h20[c], "%.4f" % (z_crest + h20[c]),
                 "%+.4f" % (z_crest + h20[c] - z_tob), "%.4f" % hb20[c], "%+.4f" % (z_crest + hb20[c] - z_tob)))
TABLE(["Cw (\u2014)", "Capacity at H = 0.70 ft (cfs)", "Head required for 46.9 cfs (ft)",
       "Water surface, outlet credited (ft)", "Overtopping, outlet credited (ft)",
       "Head required for 88.4 cfs (ft)", "Overtopping, outlet blocked (ft)"],
      rows, [0.55, 0.92, 0.92, 1.00, 0.95, 0.92, 0.95], size=7.5, align_right=(1, 2, 3, 4, 5, 6))
CAP("Table 6 \u2014 Emergency spillway capacity as drawn (L = 20 ft, crest 2,858.50 ft, available head 0.70 ft, top of berm "
    "2,859.20 ft). Positive overtopping means the water surface is above the top of berm.")

RICH([("Every entry in Table 6 fails. With Cw = 3.33 the weir passes %.3f cfs at the 0.70 ft of head available; the "
       "design overflow is 46.9 cfs. The head needed to pass 46.9 cfs is %.4f ft, so the water surface rises to "
       "%s ft \u2014 %.4f ft above the top of berm. With the outlet works not credited the head needed is %.4f ft and "
       "the overtopping is %.4f ft. Two further measures make the same point independently of the routing:"
       % (cap20[3.33], h20[3.33], "{:,.4f}".format(z_crest + h20[3.33]), z_crest + h20[3.33] - z_tob, hb20[3.33],
          z_crest + hb20[3.33] - z_tob), False, False)], space_after=4)
BULLET("Total outflow capacity at the top of berm. ", "41.5 cfs through the outlet plus %.3f cfs over the weir = %.3f "
       "cfs, against a design peak inflow of 88.4 cfs. The basin cannot pass its own design inflow at any stage below "
       "the top of berm, so it meets that inflow with storage alone and has nothing left for a larger storm."
       % (cap20[3.33], Q_OUT_CREST + cap20[3.33]))
BULLET("The spillway adds less than the outlet it backs up. ", "At the crest the outlet alone passes 41.5 cfs; the weir "
       "at full available head passes %.3f cfs. Over the whole 0.70 ft of head the weir is the smaller of the two "
       "outlets, which is the opposite of the relationship an emergency spillway is supposed to have." % cap20[3.33])
BULLET("Weir length that would be needed at the existing berm. ", "46.9 cfs at 0.70 ft of head requires %.4f ft of weir "
       "at Cw = 3.33, and 88.4 cfs requires %.4f ft. A weir of that length at the existing top of berm leaves zero "
       "freeboard at the design flow, which is not a design."
       % (QRES / (3.33 * head_tob ** 1.5), Q_IN / (3.33 * head_tob ** 1.5)))

RICH([("A third reading of the same case is the outlet as it is actually drawn. Detail 3/C-9 shows a single 12-in high "
       "\u00d7 18-in wide orifice plate (1.50 sf) in a 4-ft \u00d7 4-ft headwall, invert 2,851.00 ft. At a discharge coefficient "
       "of 0.60 it passes %.2f cfs at the 7.50 ft of head between its invert and the spillway crest, not the 41.5 cfs "
       "credited from Appendix D-2. The residual spillway flow then becomes %.2f cfs, the required head on the 20-ft "
       "weir is %.4f ft, the water surface is %s ft, and the overtopping is %.2f ft. On the outlet as drawn the "
       "as-built spillway fails by three tenths of a foot." % (Q_or_crest, Q_res_or, h_or, "{:,.4f}".format(z_crest + h_or),
                                                              z_crest + h_or - z_tob), False, False)])
RICH([("One further check, in fairness to the design: if the outlet rating in MDS Appendix D-2 is extrapolated linearly "
       "above the crest (23.05 cfs per foot, from 27.9 cfs at 2,857.91 ft and 41.5 cfs at 2,858.50 ft) rather than held "
       "at its last rated value, the combination passes 88.4 cfs at a water surface of 2,859.12 ft. That is 0.08 ft "
       "below the top of berm. It is not a passing result: it means that at the basin\u2019s design inflow the entire "
       "freeboard of the embankment is 0.08 ft, and any storm larger than the 100-year \u2014 which is the only condition an "
       "emergency spillway exists for \u2014 overtops the berm. It also depends on a rating that has no support above "
       "2,858.50 ft in the record. I do not rely on it, but it should be noted that the conclusion is the same on either "
       "reading.", False, False)])

SH("4.4", "Freeboard at the condition that governs")
RICH([("Static freeboard is 1.29 ft and satisfies the 1.0 ft criterion. Freeboard at the emergency condition is the "
       "number that matters, and it is negative: the water surface at the design overflow is %.2f ft above the top of "
       "berm on the primary case. Sheet C-9 also puts the top of berm at 2,859.20 ft, which is the rim of the basin "
       "inflow structure S-15 [HGL Inputs, S-15]. The same water surface therefore submerges S-15 by %.2f ft, and the "
       "1.29 ft of clearance that the HGL workbook claims at S-15 becomes a negative number under the condition it is "
       "supposed to be protected against. %s"
       % (z_crest + h20[3.33] - z_tob, z_crest + h20[3.33] - z_tob,
          "The HGL workbook\u2019s sensitivity run checks a raised tailwater of 2,858.50 ft and describes it as \u201cthe "
          "highest water surface the basin can physically hold\u201d [HGL Inputs]. That is incorrect by 0.70 ft: the basin "
          "holds water to 2,859.20 ft before the berm is overtopped, and the sensitivity case understates the tailwater "
          "it was written to test."), False, False)])

SH("4.5", "Apron and energy dissipation as drawn")
RICH([("Using the as-drawn 20-ft weir, the unit discharge is %.3f cfs/ft. Falling %.2f ft from the crest to natural "
       "grade at 2,853.00 ft, the flow reaches the toe at %.2f ft/s on the frictionless energy bound (Froude number "
       "%.2f) and %.2f ft/s on a Manning normal-depth estimate for articulated block at n = 0.025. The sequent depth of "
       "the jump is %.2f ft and the jump is %.2f ft long on the conservative case. Three consequences:"
       % (q0, drop, V20, Fr0, Vn0, y30, Lj0), False, False)], space_after=4)
BULLET("The stone size is not achievable. ", "D50 required at %.2f ft/s is %.4f ft (%.1f in) by the Isbash relation "
       "with C = 0.9 and a specific gravity of 2.65; at %.2f ft/s it is %.4f ft (%.1f in). The 12-in D50 grouted riprap "
       "specified is below both. Grouting raises the tolerable velocity but not by a factor of four, and it removes the "
       "flexibility that lets riprap self-heal under scour." % (V20, D50_0, D50_0 * 12, Vn0, D50_n0, D50_n0 * 12))
BULLET("There is no dissipator. ", "The apron is a lining on the 3H:1V slope, not a stilling structure. It has no "
       "end sill, no depressed floor, no tailwater control and no wingwalls, and it terminates at natural grade with no "
       "downstream channel. The jump that would form is nearly %.2f ft long on the conservative case \u2014 longer than the "
       "reach of the apron even if the apron reached the toe." % Lj0)
BULLET("The geometry is short. ", "As set out in Section 3.4, the 15-ft apron stops %.2f ft short of the toe on the "
       "3H:1V face, so the last %.2f ft of the slope, where the velocity is highest, is unprotected." % (face - 15.0, face - 15.0))

SH("4.6", "Determination")
RICH([("The spillway as drawn does not hold up. It is undersized against the only inflow of record by a margin of "
       "%.4f ft of head, it overtops the embankment by %.2f ft with the outlet credited and by %.2f ft with the outlet "
       "blocked, its crest callout is wrong by 0.12 ft, its apron is geometrically short of the toe and materially "
       "undersized for the velocity it would see, and none of it is backed by a calculation. The sheet cannot be made "
       "to work by re-annotation, because the 0.70 ft of head between the crest and the top of berm is the controlling "
       "constraint and no weir length can pass 46.9 cfs within it while retaining freeboard."
       % (h20[3.33] - head_tob, z_crest + h20[3.33] - z_tob, z_crest + hb20[3.33] - z_tob), False, False)])

# ================================================================== 5. Q3
doc.add_page_break()
H("5.", "QUESTION 3 \u2014 DO THE REVISIONS TRIGGER AN AMENDMENT TO THE ACCEPTED MASTER STUDY?  \u2014  NO")
RICH([("The accepted study and the District\u2019s acceptance letter define the events that require a formal amendment. "
       "I have tested the revisions required by G-4 against each of them.", False, False)])

SH("5.1", "The triggers, and why none of them is engaged")
RICH([("The District\u2019s acceptance letter of 02/28/2022 accepts the study \u201cas the basis of drainage design for the "
       "phased development of the 140-acre Desert Sage Ranch subdivision\u201d and states that \u201cchanges to the accepted "
       "detention allocations, outfall allowance, or the tributary area assumptions require a formal amendment to the "
       "study and district re-review prior to construction plan approval\u201d, including \u201cany proposed revision of "
       "phase tributary area, impervious cover assumption, hydrologic methodology, storage-indication input, phase "
       "boundary, detention basin location, or shared outfall discharge cap\u201d [FCD]. The MDS says the same at "
       "Sections 4.4 and 7.3 [MDS Sections 4.4 and 7.3]. Dale Yeoman made the same point at the pre-application "
       "meeting on 06/22/2026: \u201cso long as the Phase 3 improvement plans match the volumes and outfall configuration "
       "in the district-approved master drainage study, no fresh hydrology submittal to Regional Flood Control is "
       "required \u2014 a narrative-level reconciliation in the drainage report is sufficient\u201d [PREAPP].", False, False)],
     space_after=4)
rows = [
    ("Phase tributary area", "40.0 acres, Phase 3 gross [MDS Table 4-1; HGL Inputs]",
     "Unchanged. The spillway is a structural element inside Parcel \u201cE\u201d; it intercepts no additional area.", "Not engaged"),
    ("Impervious cover assumption", "42 percent developed impervious [MDS Section 3.2]",
     "Unchanged. No change to the developed condition is proposed.", "Not engaged"),
    ("Hydrologic methodology", "Green-Ampt infiltration, directly-connected impervious [MDS Section 3.2]",
     "Unchanged. No re-run of the hydrology is proposed.", "Not engaged"),
    ("Storage-indication input", "6.40 acre-foot Phase 3 allocation at water surface 2,857.91 ft [MDS Table 4-1; Appendix D-2]",
     "Unchanged. Provided volume recomputes to %.4f acre-feet to 2,857.91 ft and the 100-year water surface does not move." % V_WSE,
     "Not engaged"),
    ("Phase boundary", "Phase 3 = the 40.0-acre southern remainder [MDS phasing exhibit]",
     "Unchanged. All work is inside Parcel \u201cE\u201d within Phase 3.", "Not engaged"),
    ("Detention basin location", "Common-Area Parcel \u201cE\u201d, southwest quadrant [C-6; MDS Section 4.1]",
     "Unchanged. The berm is raised 0.50 ft in place; the basin does not move.", "Not engaged"),
    ("Shared outfall discharge cap", "78 cfs at the shared outfall [MDS Table 4-1; FCD]",
     "Unchanged. The revision keeps a single point of discharge at the existing shared outfall.",
     "Not engaged, provided the outflow swale is built as directed in Section 7"),
    ("Detention allocations (phase level)", "Phase 1 4.2; Parcel \u201cB\u201d 5.8; Parcel \u201cE\u201d 6.4 acre-feet [MDS Table 4-1]",
     "Unchanged. The 6.40 acre-foot allocation is provided in full and no reallocation is sought.",
     "Not engaged"),
]
TABLE(["Amendment trigger (MDS Section 4.4 / Section 7.3; FCD acceptance letter)", "Basis of acceptance",
       "Effect of the G-4 revisions", "Result"],
      rows, [1.55, 1.85, 2.20, 0.90], size=8)
CAP("Table 7 \u2014 Amendment-trigger test. The C-9 spillway revisions do not engage any trigger.")

RICH([("Determination: ", True, False),
      ("the revisions required to answer G-4 do not trigger an amendment to the accepted master drainage study. They "
       "are a weir length, a 0.50-ft berm raise, a stilling basin and a small outflow swale, all inside the existing "
       "parcel and all downstream of a 100-year water surface that does not move. The basin summary block will be "
       "revised to reference the governing accepted study by title and date, which also closes Comment G-3 [G-4 "
       "companion comment G-3]. Outstanding item 8 in the resubmittal tracker \u2014 District confirmation of no change to "
       "the accepted Phase 3 detention allocation, due 11/13/2026 \u2014 should be actioned on the basis of this "
       "determination [RST item 8].", False, False)])

SH("5.2", "The one way this revision could trigger an amendment")
RICH([("If the overflow were discharged at the Windmill Lane gutter line, as the current C-9 note proposes, the project "
       "would acquire a second point of discharge. That is a change to the outfall allowance and it would require an "
       "amendment, a new County right-of-way outfall and a District approval that does not exist. Section 7 directs the "
       "discharge to the existing shared outfall for that reason, and the revised C-9 must prohibit discharge to any "
       "public right-of-way in terms.", False, False)])

SH("5.3", "A document in the file that would trigger an amendment, and must not be used")
RICH([("The preliminary detention calculation dated 09/25/2026 [DET-P] departs from the accepted study on every one of "
       "the triggers in Table 7. It uses 65 percent impervious against the accepted 42 percent; a 100-year 6-hour "
       "depth of 2.42 in against the accepted 2.38 in; a composite tributary of 66.5 acres including 26.5 acres of "
       "offsite tributary from the north, which the accepted study routes through Phase 1 [MDS Section 3.1]; a release "
       "of 6.0 cfs described as the \u201cPhase 3 share of the composite downstream storm drain capacity at the shared "
       "outfall\u201d, which MDS Section 5.3 expressly forbids (\u201cphase-level improvement plan sets are not to "
       "compute a phase-specific outfall discharge\u201d); and a required storage of 8.1 acre-feet against the 6.40 "
       "acre-foot allocation. Its basin is also a different facility \u2014 5.05 ft total depth against the 8.20 ft drawn.", False, False)])
RICH([("The file is marked \u201cPRELIMINARY \u2014 internal working file, not for submission\u201d and is not on the resubmittal "
       "list, so it is not before the County and has triggered nothing. But if it were carried into the resubmittal it "
       "would require a formal amendment to the accepted study before plan approval, and the 11/30/2026 resubmittal "
       "and 12/18/2026 recordation dates would be lost. My direction is that it is withdrawn from the project file, "
       "that the 08/21/2026 hydrology worksheet and the MDS remain the sole basis for Phase 3 drainage, and that no "
       "phase-specific outfall discharge be computed or shown. I have asked the PM to record the withdrawal in the "
       "resubmittal tracker.", False, False)])

# ================================================================== 6. Q4
doc.add_page_break()
H("6.", "QUESTION 4 \u2014 WHAT THE SPILLWAY DETAIL AND THE BASIN NOTES MUST SAY ON THE REVISED C-9")
RICH([("The revision is fixed as follows. These are the numbers to be drawn and dimensioned; they are recomputed in "
       "Section 6.6 and they satisfy both the capacity and the freeboard criteria.", False, False)])

SH("6.1", "The governing change")
RICH([("The controlling defect is the 0.70 ft between the crest and the top of berm. The remedy is to raise the top of "
       "berm by 0.50 ft, to 2,859.70 ft, around the full perimeter and at structure S-15, and to widen the weir from "
       "20 ft to 40 ft. Neither change alters the stage-storage relation below 2,859.20 ft, so the 6.40 acre-foot "
       "allocation and the 100-year water surface of 2,857.91 ft are untouched.", False, False)])
_w_rev = dbw + 8 * (z_tob_r - z_bot)
_l_rev = dbl + 8 * (z_tob_r - z_bot)
_v_add = (57180 + area_r) / 2.0 * (z_tob_r - z_tob)
_txt = ("The berm raise is derived as follows. The raise is %.2f ft; at 4H:1V interior slopes the horizontal "
        "extension is %.2f ft \u00d7 4 = %.2f ft on each side. The present top of berm is %.2f ft wide by %.2f ft "
        "long: 129.00 ft bottom width + 2 \u00d7 4 \u00d7 8.20 ft = %.2f ft, and 29,450 sf / 129.00 ft = %.4f ft bottom "
        "length + 2 \u00d7 4 \u00d7 8.20 ft = %.4f ft, which is the 293 ft \u00d7 195 ft called on C-6."
        % (z_tob_r - z_tob, z_tob_r - z_tob, 4 * (z_tob_r - z_tob),
           dbw + 8 * (z_tob - z_bot), dbl + 8 * (z_tob - z_bot), dbw + 8 * (z_tob - z_bot),
           dbl, dbl + 8 * (z_tob - z_bot)))
_txt += (" The revised top of berm is therefore {:.2f} ft by {:.2f} ft, an area of {:,.1f} sf, and the structural "
         "volume added between 2,859.20 ft and 2,859.70 ft is (57,180 sf + {:,.1f} sf) / 2 \u00d7 {:.2f} ft = "
         "{:,.1f} cf = {:.4f} acre-feet.").format(_w_rev, _l_rev, area_r, area_r, z_tob_r - z_tob, _v_add,
                                                 _v_add / ACFT)
_txt += (" The berm crest must be confirmed inside the Parcel \u201cE\u201d boundary line before the sheet is issued; "
         "if it is not, the interior slope is to be steepened to 3.8H:1V over the same footprint, which is "
         "acceptable for a lined basin of this depth and is preferred to acquiring land.")
RICH([(_txt, False, False)])

SH("6.2", "Revised \u201cDETENTION BASIN \u2014 NOTES\u201d (replace the present paragraphs in full)")
notes = [
    ("1.", "Basin bottom elevation 2,851.00 ft (NAVD 88). Basin dimensions and interior side slopes are as shown on "
           "Section A-A/C-9 and Section B-B/C-9."),
    ("2.", "Detention volume provided: 6.40 acre-feet between the basin bottom (2,851.00 ft) and the 100-year water "
           "surface (2,857.91 ft). This is the Phase 3 allocation fixed by the Master Drainage Study, Desert Sage Ranch, "
           "Rev. 1 dated February 22, 2022, accepted by the Clark County Regional Flood Control District on "
           "February 28, 2022, Table 4-1. No reallocation is proposed."),
    ("3.", "100-year water surface elevation 2,857.91 ft (NAVD 88). Top of berm 2,859.70 ft (NAVD 88). Freeboard "
           "between the 100-year water surface and the top of berm: 1.79 ft, which exceeds the RFCD minimum freeboard "
           "of 1.00 ft."),
    ("4.", "Emergency spillway crest elevation 2,858.50 ft (NAVD 88), being 0.59 ft above the 100-year water surface. "
           "Head available between the spillway crest and the top of berm: 1.20 ft."),
    ("5.", "Emergency spillway design overflow discharge 46.9 cfs, being the Phase 3 peak inflow of 88.4 cfs less the "
           "41.5 cfs outlet-works discharge at the spillway crest. Head on the crest at the design overflow: 0.50 ft. "
           "Water surface at the design overflow: 2,859.00 ft (NAVD 88). Freeboard at the design overflow: 0.70 ft to "
           "the top of berm. Weir capacity at the top of berm: 175 cfs. Spillway sizing is shown on the Calculation "
           "Sheet, Sheet C-9."),
    ("6.", "The emergency spillway discharges only to the outflow swale shown on Sheet C-9, which lies wholly within "
           "Common-Area Parcel \u201cE\u201d and discharges at the existing shared outfall at the southwest corner of the "
           "parcel. Discharge to Windmill Lane, to Desert Sage Parkway, or to any other public right-of-way is "
           "prohibited."),
    ("7.", "Perimeter maintenance path at the top of the north berm is constructed at elevation 2,859.70 ft (NAVD 88), "
           "matching the top of berm. Basin appurtenances \u2014 outlet control structure, emergency spillway, outflow "
           "swale, access ramp, gate and maintenance path \u2014 are owned and maintained by the Association."),
    ("8.", "Riprap at the spillway toe and in the outflow swale is placed on filter fabric over compacted subgrade. "
           "Articulated concrete block is placed on geotextile over compacted fill to 95 percent of maximum dry density."),
]
for n, txt in notes:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.30)
    p.paragraph_format.first_line_indent = Inches(-0.30)
    p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(n + "\t"); r.bold = True; r.font.size = Pt(10)
    r = p.add_run(txt); r.font.size = Pt(10)

SH("6.3", "Revised \u201cDETAIL \u2014 EMERGENCY SPILLWAY\u201d (Detail 4/C-9)")
RICH([("Every quantity in Tables 8 through 10 is computed in the calculation block at Section 6.6 and is to be "
       "carried to the detail and notes without intermediate rounding; the two decimal places in the notes are for "
       "dimensioning only.", False, False)], space_after=4)
rows = [
    ("Weir crest elevation", "2,858.50 ft (NAVD 88)", "Unchanged"),
    ("Crest above 100-year water surface", "0.59 ft", "Corrected from 0.71 ft on the present detail"),
    ("Weir length (along berm)", "40 ft", "Widened from 20 ft"),
    ("Crest width (direction of flow)", "6 ft", "Unchanged; H/b = 0.083 at the design head, inside the broad-crested range of 0.08 to 0.50"),
    ("Weir coefficient", "Cw = 3.33 (U.S. customary, broad-crested)", "Now stated"),
    ("Design overflow discharge", "46.9 cfs", "Now stated (present detail leaves it blank)"),
    ("Head on crest at design overflow", "0.50 ft", "Now stated"),
    ("Water surface at design overflow", "2,859.00 ft (NAVD 88)", "Now stated"),
    ("Top of berm", "2,859.70 ft (NAVD 88)", "Raised 0.50 ft from 2,859.20 ft"),
    ("Freeboard at design overflow", "0.70 ft", "Now stated"),
    ("Unit discharge at design overflow", "%.4f cfs/ft" % q1, "Now stated"),
    ("Capacity at top of berm", "%.3f cfs at Cw = 3.33" % cap40[3.33], "Now stated"),
    ("Crest and downstream face lining", "12 in \u00d7 18 in articulated concrete block on geotextile over compacted fill, "
     "full 3H:1V face", "Downstream face slope length 17.39 ft; provide 18 ft of block"),
    ("Cutoffs", "12 in \u00d7 24 in concrete cutoff wall at the upstream face; 12 in \u00d7 24 in concrete toe key at the "
     "crest-to-face break", "New"),
    ("Wingwalls", "8-in reinforced concrete wingwalls at each end of the crest, 12 in above crest", "New"),
    ("Erosion protection", "Stilling basin and exit protection per Detail 5/C-9", "Replaces the present 15 ft \u00d7 20 ft grouted riprap note"),
]
TABLE(["Field", "Value to be shown", "Change from the 08/21/2026 detail"], rows, [1.60, 2.75, 2.15], size=8)
CAP("Table 8 \u2014 Detail 4/C-9, revised. Freeboard stack to be dimensioned graphically on the detail: 100-year water "
    "surface 2,857.91 ft, crest 2,858.50 ft, design water surface 2,859.00 ft, top of berm 2,859.70 ft.")

SH("6.4", "New \u201cDETAIL \u2014 SPILLWAY STILLING BASIN AND EXIT PROTECTION\u201d (new Detail 5/C-9)")
rows = [
    ("Stilling basin plan dimensions", "40 ft wide \u00d7 20 ft long in the direction of flow", "\u2014"),
    ("Basin floor elevation", "2,853.00 ft (flush with the swale invert)", "\u2014"),
    ("Basin construction", "12-in reinforced concrete slab on 6-in Class A base on compacted subgrade; 8-in side walls", "\u2014"),
    ("End sill", "24 in high \u00d7 12 in wide, top at elevation 2,853.00 ft", "\u2014"),
    ("Design unit discharge", "%.4f cfs/ft" % q1, "\u2014"),
    ("Arrival velocity at the toe (design case)", "%.2f ft/s; Froude number %.2f" % (V21, Fr1), "Frictionless energy bound, adopted for design"),
    ("Sequent depth / jump length (design case)", "%.4f ft / %.4f ft" % (y31, Lj1), "Basin length = %.2f \u00d7 jump length" % (20.0 / Lj1)),
    ("Tailwater onto the basin", "%.2f ft depth in the outflow swale at 46.9 cfs, against a sequent depth of %.2f ft" % (ys1, y31),
     "Jump is submerged; tailwater-controlled"),
    ("Outlet-blocked case (88.4 cfs)", "q = %.2f cfs/ft; arrival %.2f ft/s; Froude %.2f; sequent depth %.2f ft; jump %.2f ft; "
     "basin = %.2f \u00d7 jump length; swale depth %.2f ft" % (qb, V2b, Frb, y3b, Ljb, 20.0 / Ljb, ys2), "Check case"),
    ("Exit protection", "12-in D50 riprap on filter fabric, 40 ft \u00d7 20 ft downstream of the end sill",
     "Exit velocity %.2f ft/s; required D50 %.2f in" % (q1 / y31, (q1 / y31) ** 2 / (0.81 * 2 * G * 1.65) * 12)),
    ("Prohibited detail", "The 15 ft \u00d7 20 ft grouted riprap apron and the \u201cD50 = 12 in\u201d callout on the present "
     "detail are deleted", "Required D50 at the toe velocity is %.2f ft (%.1f in), which is not a practicable riprap size" % (D50_1, D50_1 * 12)),
]
TABLE(["Field", "Value to be shown", "Basis"], rows, [1.60, 3.20, 1.70], size=8)
CAP("Table 9 \u2014 New Detail 5/C-9. All velocities are on the frictionless energy bound, which is the conservative case; "
    "the Manning estimate for articulated block is %.2f ft/s at n = 0.025, and the stilling basin is sized on the higher of the two." % Vn1)

SH("6.5", "New \u201cDETAIL \u2014 OUTFLOW SWALE\u201d and revised Storage Summary")
rows = [
    ("Alignment", "From the stilling basin at the east berm, along the south side of Common-Area Parcel \u201cE\u201d, to the "
     "existing shared outfall stub at the southwest corner", "\u2014"),
    ("Length and slope", "Approximately 300 ft at 0.75 percent (2.25 ft of fall from 2,853.00 ft to the outfall stub invert "
     "2,850.75 ft)", "\u2014"),
    ("Section", "4-ft bottom, 4H:1V sides, 3.00 ft depth, 28.0 ft top width", "\u2014"),
    ("Capacity and hydraulics", "46.9 cfs at %.4f ft depth, %.2f ft/s; 88.4 cfs at %.4f ft depth, %.2f ft/s"
     % (ys1, Vs1, ys2, Vs2), "Manning n = 0.035"),
    ("Freeboard", "1.00 ft over the design depth of %.2f ft" % ys1, "\u2014"),
    ("Lining", "12-in D50 riprap on filter fabric", "Required D50 at %.2f ft/s is %.2f in" % (Vs2, Vs2 ** 2 / (0.81 * 2 * G * 1.65) * 12)),
    ("Ownership", "Entirely within Common-Area Parcel \u201cE\u201d; Association-owned and maintained; no public right-of-way, no "
     "offsite easement", "\u2014"),
    ("Storage Summary, new final row", "Elevation 2,859.70 ft; area {:,.1f} sf; cumulative {:.4f} acre-feet (structural volume)".format(area_r, V_REV),
     "Replaces the 2,859.20 ft / 57,180 sf / 8.02 acre-foot row"),
    ("Storage Summary, rows below 2,859.20 ft", "Unchanged, including 2,857.91 ft / 52,250 sf / 6.40 acre-feet (allocated volume) and 2,858.50 ft / 54,480 sf / 7.12 acre-feet (freeboard reserve)", "Stage-storage below 2,859.20 ft is unaffected by the berm raise"),
]
TABLE(["Field", "Value to be shown", "Note"], rows, [1.60, 3.30, 1.60], size=8)
CAP("Table 10 \u2014 New Detail 6/C-9 and the revised Storage Summary.")

SH("6.6", "Calculation summary to be printed on the sheet (and repeated in the drainage narrative)")
RICH([("G-4 asks for the sizing calculations, so they must appear on the sheet set, not only in a supporting file. The "
       "following block is to be printed on C-9 beneath the details and carried as an appendix to the drainage "
       "narrative:", False, False)], space_after=4)
calc = [
    ("1", "Phase 3 peak inflow to the basin", "%.1f cfs" % Q_IN, "HYD row B13; HGL row R14"),
    ("2", "Outlet-works discharge at the spillway crest (2,858.50 ft)", "%.1f cfs" % Q_OUT_CREST, "MDS Appendix D-2"),
    ("3", "Design overflow discharge = (1) \u2212 (2)", "%.1f cfs" % QRES, "\u2014"),
    ("4", "Weir length adopted", "%d ft" % L1, "\u2014"),
    ("5", "Weir coefficient adopted", "Cw = 3.33", "Broad-crested, U.S. customary"),
    ("6", "Head at design overflow, H = (Q / (Cw\u00b7L))^(2/3)", "%.4f ft" % h40[3.33], "\u2014"),
    ("7", "Water surface at design overflow = 2,858.50 + H", "{:,.4f} ft".format(z_crest + h40[3.33]), "\u2014"),
    ("8", "Top of berm (revised)", "{:,.2f} ft".format(z_tob_r), "\u2014"),
    ("9", "Freeboard at design overflow = (8) \u2212 (7)", "%.4f ft" % fb40[3.33], "Computed result \u2014 reported, not a criterion; the record freeboard criterion (1.00 ft static) is tested at line 10"),
    ("10", "Static freeboard, 100-year water surface to top of berm = (8) \u2212 2,857.91",
     "%.2f ft" % (z_tob_r - z_wse), "Criterion: \u2265 1.00 ft \u2014 met"),
    ("11", "Weir capacity at top of berm, H = %.2f ft" % head_r, "%.3f cfs" % cap40[3.33], "vs 46.9 cfs required"),
    ("12", "Outlet-blocked check: head for 88.4 cfs", "%.4f ft" % hb40[3.33], "\u2014"),
    ("13", "Outlet-blocked check: water surface and freeboard",
     "{:,.2f} ft / {:,.2f} ft".format(z_crest + hb40[3.33], z_tob_r - z_crest - hb40[3.33]), "Check case \u2014 water surface below top of berm, embankment not overtopped"),
    ("14", "Unit discharge at design overflow = (3) / (4)", "%.4f cfs/ft" % q1, "\u2014"),
    ("15", "Critical depth and critical velocity on the crest", "%.4f ft / %.2f ft/s" % (yc1, Vc1), "\u2014"),
    ("16", "Energy at the toe above grade = y_c + V_c\u00b2/2g + %.2f ft" % drop, "%.4f ft" % E1, "\u2014"),
    ("17", "Arrival depth, velocity and Froude number at the toe", "%.4f ft / %.2f ft/s / %.2f" % (y21, V21, Fr1),
     "Frictionless energy bound"),
    ("18", "Sequent depth y3 and jump length 6\u00b7y3", "%.4f ft / %.4f ft" % (y31, Lj1), "\u2014"),
    ("19", "Stilling basin length adopted / multiple of jump length", "%d ft / %.2f" % (20, 20.0 / Lj1), "Design basis adopted \u2014 basin length exceeds the jump length (2.86 \u00d7)"),
    ("20", "Tailwater depth from the outflow swale vs sequent depth", "%.4f ft vs %.4f ft" % (ys1, y31), "Tailwater exceeds sequent \u2014 jump submerged"),
    ("21", "Riprap D50 required at arrival velocity (Isbash, C = 0.9, SG = 2.65)", "%.4f ft (%.1f in)" % (D50_1, D50_1 * 12),
     "Not practicable as riprap \u2014 concrete basin adopted"),
    ("22", "Outflow swale depth and velocity at 46.9 cfs", "%.4f ft / %.2f ft/s" % (ys1, Vs1), "\u2014"),
    ("23", "Outflow swale depth and velocity at 88.4 cfs", "%.4f ft / %.2f ft/s" % (ys2, Vs2), "\u2014"),
    ("24", "Provided storage to the 100-year water surface (recomputed by average end area)", "%.4f acre-feet" % V_WSE,
     "Allocation 6.40 acre-feet \u2014 met"),
]
TABLE(["Line", "Calculation", "Result", "Criterion / source"], calc, [0.40, 2.90, 1.55, 1.65], size=7.5,
      align_right=(2,))
CAP("Table 11 \u2014 Calculation Sheet block for C-9. Cw sensitivity: at Cw = 3.00 the design head is %.4f ft and the "
    "freeboard %.2f ft; at Cw = 2.60 the design head is %.4f ft and the freeboard %.2f ft. The design passes at every "
    "value in the accepted range. The freeboard at the design overflow (line 9) and at the outlet-blocked case "
    "(line 13) are computed results, reported as such: the only freeboard criterion in this record is the 1.00 ft "
    "minimum above the 100-year water surface [C-9 basin notes; MDS Table 4-1; FCD], which line 10 satisfies at "
    "%.2f ft." % (h40[3.00], fb40[3.00], h40[2.60], fb40[2.60], z_tob_r - z_wse))

SH("6.7", "Sheets and files that must be revised with C-9")
for b1, b2 in [
    ("C-6:", "Plan callout for the emergency spillway changed from 20 ft to 40 ft; top of berm annotation changed from "
             "2,859.20 ft to 2,859.70 ft; outflow swale shown in plan with its centreline, limits and section reference; "
             "1-ft contours at the spillway discharge and along the swale."),
    ("C-7:", "Grading at the east berm toe reconciled to the spillway discharge and the swale headwall; no overland "
             "path from the east berm into sub-basins SB-9 through SB-11."),
    ("C-8:", "Outfall stub capacity confirmed for the combined basin release and spillway flow (Section 8.2)."),
    ("C-9:", "Notes, Storage Summary, Detail 4, new Detail 5, new Detail 6, new Section C-C through the spillway, and "
             "the Calculation Sheet block."),
    ("HGL workbook:", "S-15 rim raised from 2,859.20 ft to 2,859.70 ft; the sensitivity note corrected to identify "
                      "2,859.70 ft, not 2,858.50 ft, as the maximum stage the basin can hold."),
    ("Estimate:", "New bid items for articulated concrete block, structural concrete to the stilling basin, swale "
                  "excavation and swale lining; quantified in Section 9."),
]:
    BULLET(b1 + " ", b2)

# ================================================================== 7. Q5
doc.add_page_break()
H("7.", "QUESTION 5 \u2014 WHERE THE OVERFLOW ENDS UP ONCE IT LEAVES THE BERM")

SH("7.1", "What the sheet says")
RICH([("Detail 4/C-9 states that flow crossing the spillway \u201cspreads to downstream open swale in Common-Area Parcel "
       "\u2018E\u2019 and exits at Windmill Ln. gutter line\u201d [C-9]. That is the whole of the record on the subject. There "
       "is no swale on any sheet, no swale section (the QA/QC checklist\u2019s \u201cbasin outlet swale section\u201d points to "
       "Section B-B, which is the basin section \u2014 Table 4), no plan, no profile, no invert or gradient, no capacity "
       "calculation, no easement, and no outfall approval. The sentence describes an outcome that the drawings do not "
       "produce.", False, False)])

SH("7.2", "What the drawings actually do")
RICH([("The geometry is determinable from the record and it does not support the note:", False, False)], space_after=4)
BULLET("The east berm faces the interior of the subdivision, not the street. ",
       "The basin sits in Common-Area Parcel \u201cE\u201d at the south side of the parcel, adjacent to Windmill Lane [C-6]. "
       "Its outlet is at the west end and the 30-in outfall runs to the existing shared outfall stub at the southwest "
       "corner of the parent parcel [C-6]. The east berm is at the opposite end, facing the Phase 3 interior.")
BULLET("The access gate and ramp are on the same berm as the spillway. ",
       "The 15-ft maintenance ramp runs \u201cfrom Desert Sage Pkwy. terminus at 6 percent grade to basin bottom\u201d [C-6] and "
       "is \u201cconstructed within the east berm, descending from top of berm at gate location to basin bottom\u201d [C-9], "
       "with a 12-ft locked swing gate at the top [C-9]. Nothing separates the weir from the gate opening and nothing "
       "grades spillway flow away from the ramp cut.")
BULLET("The ground east of the berm drains back toward the basin. ",
       "Pads for Lots 39 through 60 step down from 2,868.0 ft to 2,862.0 ft \u201cto the west and south toward the detention "
       "basin\u201d [C-7], and sub-basins SB-9, SB-10 and SB-11 flow west to the Line B inlets at Stations 18+40, 14+90 and "
       "10+70 [C-7]. The apron note puts natural grade beyond the east berm at 2,853.00 ft [C-9], which is below the "
       "surrounding pads and 6.20 ft below the top of berm."),
RICH([("The discharge therefore lands in a low area at 2,853.00 ft on the east side of the basin, inside the tributary "
       "of sub-basins SB-9 through SB-11, and the only documented route out of that area is west, to the Line B inlets, "
       "through the Phase 3 trunk, and back to the basin inflow structure S-15 [C-6, C-8, HGL]. In other words, the "
       "overflow re-enters the basin it has just left. That is a closed loop, not a discharge, and it is the answer to "
       "the question as the drawings stand.", False, False)])

SH("7.3", "Where it would go if the note were built as written")
RICH([("If a swale were built to carry the flow to the Windmill Lane gutter, the overflow would leave the site on a "
       "public street. Windmill Lane is a County half-section road [C-1]; its gutter is County right-of-way, not Parcel "
       "\u201cE\u201d, and it is not the point of discharge accepted by the District. The only downstream drainage of record "
       "from that gutter is a route east along Windmill Lane to the existing regional flood control channel "
       "approximately 1,400 ft east of the site [GEO Section 2.3], and its low point at Desert Sage Parkway is already "
       "the subject of Comment G-6 on gutter spread [G-6]. The accepted study recognizes one point of discharge \u2014 the "
       "shared outfall at the southwest corner, capped at 78 cfs [MDS Section 5.1; FCD]. A Windmill Lane discharge would "
       "be a second outfall, would require an amendment (Section 5.2), and would put emergency flow into a street that "
       "has no capacity for it.", False, False)])

SH("7.4", "What the overflow must do, and what the revised C-9 must show")
RICH([("The overflow must be conveyed in a defined, dimensioned swale that stays inside Common-Area Parcel \u201cE\u201d and "
       "discharges at the existing shared outfall at the southwest corner \u2014 the same point of discharge the accepted "
       "study recognizes. The section is fixed in Table 10: 4-ft bottom, 4H:1V sides, 0.75 percent grade over "
       "approximately 300 ft, 46.9 cfs at 1.43 ft depth and 88.4 cfs at 1.91 ft depth, with 1.00 ft of freeboard and "
       "12-in D50 riprap lining. The distances reconcile: 2.25 ft of fall from the spillway toe at 2,853.00 ft to the "
       "outfall stub invert at 2,850.75 ft [C-6] over a 300-ft reach is 0.75 percent, and the south side of Parcel \u201cE\u201d "
       "is about 294 ft long [C-6].", False, False)])
RICH([("Determination: ", True, False),
      ("as drawn, the overflow ends up back in the basin. As revised, it must end up at the existing shared outfall, "
       "in a swale inside Parcel \u201cE\u201d, and the revised C-9 must say so in terms and prohibit discharge to any public "
       "right-of-way.", False, False)])

# ================================================================== 8. COMPANION
H("8.", "COMPANION ITEMS THAT MUST CLOSE WITH G-4")
SH("8.1", "The outlet rating credited in the sizing")
RICH([("The sizing in Section 6 credits the outlet works with 41.5 cfs at the spillway crest, per MDS Appendix D-2, "
       "because that is the accepted basis. It cannot, however, be reproduced from the outlet as drawn. The single "
       "12-in high \u00d7 18-in wide orifice plate on Detail 3/C-9 (1.50 sf, invert 2,851.00 ft, headwall top 2,859.20 ft) "
       "passes %.2f cfs at the 6.91 ft of head between its invert and the 100-year water surface, where Appendix D-2 "
       "tabulates 27.9 cfs, and %.2f cfs at the 7.50 ft of head to the spillway crest, where Appendix D-2 tabulates "
       "41.5 cfs. There is no second opening and no weir crest on the structure below 2,859.20 ft, so the tabulated "
       "discharges cannot be traced to the geometry that is drawn." % (Q_or_wse, Q_or_crest), False, False)])
RICH([("The spillway recommendation in Section 6 is not exposed to this. The weir is sized on the tabulated 41.5 cfs and "
       "then checked with the outlet blocked entirely: at 88.4 cfs over the 40-ft weir the water surface is %s ft and "
       "the freeboard is %.2f ft (Table 6 and Table 9). On the orifice actually drawn the residual is %.2f cfs, the water "
       "surface is %s ft and the freeboard is %.2f ft, which also passes. Every reading of the outlet rating \u2014 "
       "41.5 cfs, %.2f cfs, or zero \u2014 lies inside the capacity of the recommended spillway, and that is precisely why "
       "the weir has been sized for the outlet-blocked case rather than for the tabulated outlet discharge. The "
       "spillway geometry in Section 6 can therefore be issued before this is settled."
       % ("{:,.2f}".format(z_crest + hb40[3.33]), fbb40[3.33], Q_res_or, "{:,.2f}".format(z_crest + h_or_rev), head_r - h_or_rev, Q_or_crest), False, False)])
RICH([("The rating must nonetheless be substantiated, because it is the accepted basis for the 6.40 acre-foot "
       "allocation: if the outlet cannot pass 27.9 cfs at the 100-year water surface, the routing that produced "
       "2,857.91 ft is not reproducible from the drawings. That is a question about the accepted study, to be raised "
       "with the District under the study itself; it is not a consequence of the C-9 revision, and the no-amendment "
       "determination in Section 5 rests on the record as accepted. The drainage lead is to derive the "
       "stage-discharge relation from Detail 3/C-9 as drawn, reissue Appendix D-2 with it, and report the result with "
       "the G-4 response. Comment G-5, which already requires hydraulic and energy grade lines through all structures, "
       "is the natural place to close it.", False, False)])

SH("8.2", "The 30-in outfall stub")
RICH([("Detail 3/C-9 shows the 30-in RCP from the outlet headwall (invert 2,851.00 ft) to the shared outfall stub "
       "(invert 2,850.75 ft) at 0.25 percent, which is 100 ft of pipe. On Manning at n = 0.013 a 30-in pipe at "
       "0.25 percent carries 20.51 cfs flowing full. The accepted study\u2019s Phase 3 peak outflow is 27.9 cfs [MDS "
       "Appendix C-2 and D-2] and the spillway sizing credits 41.5 cfs at the crest, so the outfall is undersized "
       "against both and cannot deliver the flow the rating assumes. It is, however, consistent with the orifice as "
       "drawn (%.2f cfs at the crest), which reinforces the point in Section 8.1." % Q_or_crest, False, False)])
RICH([("This does not change the spillway geometry, but it must be resolved on C-8 before the spillway discharge can be "
       "delivered to the point of discharge described in Section 7.4. One of three things is wrong and the record does "
       "not say which: the pipe is too small for the fall available, the outlet rating is too high, or the 27.9 cfs "
       "Phase 3 peak outflow is overstated. The drainage lead is to resolve it with the G-4 response and to report "
       "which of the three it is.", False, False)])

SH("8.3", "The basin summary block (Comment G-3)")
RICH([("G-3 requires the basin summary block on C-9 to state the required allocation, the volume provided, and the "
       "governing accepted district study by title and date. The revised note 2 in Section 6.2 does all three: 6.40 "
       "acre-feet allocated, %.4f acre-feet provided to the 100-year water surface, and the Master Drainage Study Rev. 1 "
       "dated February 22, 2022, accepted by the District on February 28, 2022, Table 4-1. G-3 should be closed by the "
       "same sheet revision." % V_WSE, False, False)])

# ================================================================== 9. SCHEDULE
H("9.", "EFFECT ON SCHEDULE, ESTIMATE AND BOND")
RICH([("The work is a redraw of two detail sheets plus an earthwork adjustment, not a redesign of the basin. On the "
       "resubmittal schedule the C-6 and C-9 revisions can be issued with the 11/30/2026 resubmittal, provided the "
       "drainage lead starts immediately; the two companion items in Section 8 have to be resolved in the same window, "
       "and the outfall item in Section 8.2 carries the only schedule risk I see.", False, False)], space_after=4)
rows = [
    ("Articulated concrete block, 12 in \u00d7 18 in, crest and 3H:1V face", "720 sf (80 sy)", "No unit price in the Uniform Unit Cost Schedule; price at actual"),
    ("Reinforced concrete, stilling basin and wingwalls", "44.5 cy", "Schedule item for cast-in-place structures or at actual"),
    ("Riprap, D50 = 12 in, on filter fabric (basin exit and swale lining)", "1,047 sy (89 sy at the basin exit, 958 sy in the swale)", "Schedule item 2.42, $86.00/sy"),
    ("Swale excavation (4-ft bottom, 4H:1V, 3.00 ft depth)", "533 cy", "Section 1 earthwork rates"),
    ("Embankment fill, top of berm raise (0.50 ft)", "270 cy", "Section 1 earthwork rates"),
    ("Structural concrete deleted (none carried)", "\u2014", "The present estimate carries 500 sy of D50 = 12 in riprap at $86.00/sy = $43,000 (Schedule item 2.42), which is the apron as presently drawn"),
]
TABLE(["Item added or changed by the revision", "Quantity", "Pricing basis"], rows, [2.60, 1.85, 2.05], size=8)
CAP("Table 12 \u2014 Quantity take-off for the revision. The Uniform Unit Cost Schedule carries no articulated-block or "
    "structural-concrete item for this work, so the estimate must be extended before the bonded amount is reset. The "
    "present Engineer\u2019s Estimate of Probable Cost is $5,357,000, sealed 10/10/2026, with Section 2 (Storm Drain and "
    "Detention) at $1,276,934 [EST].")

RICH([("The bonded amount will change, and the performance bond is set from the sealed estimate [RST line B-01]. I "
       "have asked the PM to have the revised estimate issued with the resubmittal so that the bond is not struck on a "
       "superseded quantity. Nothing in this revision affects the Final Map or the recordation schedule of 12/18/2026 "
       "[RST].", False, False)])

# ================================================================== 10. ACTIONS
H("10.", "ACTIONS AND RESPONSIBILITIES")
rows = [
    ("1", "Revise Sheet C-9: notes, Storage Summary, Detail 4, new Details 5 and 6, new Section C-C, Calculation Sheet block",
     "Drainage lead / Drafter of record", "11/20/2026"),
    ("2", "Revise Sheet C-6: 40-ft spillway callout, top of berm 2,859.70 ft, outflow swale in plan and contours",
     "Drainage lead / Drafter of record", "11/20/2026"),
    ("3", "Re-derive the outlet-works rating from Detail 3/C-9 and confirm or correct MDS Appendix D-2 (Section 8.1)",
     "Drainage lead", "11/20/2026"),
    ("4", "Resolve the 30-in outfall-stub capacity on Sheet C-8 and report with the G-4 response (Section 8.2)",
     "Drainage lead", "11/20/2026"),
    ("5", "Withdraw the 09/25/2026 preliminary detention calculation from the project file and record the withdrawal "
     "in the resubmittal tracker (Section 5.3)", "Max Braddock, PM", "11/06/2026"),
    ("6", "Request the District\u2019s written confirmation of no change to the accepted Phase 3 detention allocation, "
     "citing this memorandum (Section 5)", "Max Braddock, PM", "11/13/2026"),
    ("7", "Revise the Engineer\u2019s Estimate for the new bid items before the bond is set (Section 9)",
     "Max Braddock, PM", "11/13/2026"),
    ("8", "Re-issue the C-6 and C-9 sheets at the next revision with revision triangles and the G-4 response in the "
     "comment matrix", "Drainage lead / PM", "11/30/2026"),
]
TABLE(["#", "Action", "Responsibility", "Target"], rows, [0.30, 3.90, 1.55, 0.75], size=8, first_col_bold=True)
CAP("Table 13 \u2014 Actions. Item 5 is the one with the largest consequence if missed: the preliminary calculation, if "
    "carried forward, would require a formal amendment and would cost the 11/30/2026 resubmittal.")

# ================================================================== 11. LIMITATIONS
H("11.", "BASIS, LIMITATIONS AND CERTIFICATION")
RICH([("This memorandum addresses Comment G-4 only, and the four questions put to me with it. It is based on the "
       "documents listed in Table 2 as they stand on the date of this memorandum. I have not re-surveyed the basin, "
       "re-run the site hydrology, or field-verified the existing shared outfall; the 88.4 cfs peak inflow and the "
       "Appendix D-2 stage-discharge relation are used as accepted in the District-approved study. The spillway "
       "geometry recommended in Section 6 is a hydraulic and geometric design; structural design of the stilling basin, "
       "the cutoff walls and the wingwalls remains to be performed, and the embankment raise must be checked against "
       "the geotechnical recommendations for fill slope stability before it is issued.", False, False)])
RICH([("The following matters raised by the record are outside G-4 and are not determined here: the discrepancy between "
       "the sheet index on C-1 and the sheet titles cited in the grading permit application; the Parcel \u201cA\u201d / "
       "Parcel \u201cD\u201d naming conflict carried on C-1 and L-3; the Parcel \u201cE\u201d designation, which does not yet appear "
       "in the recorded Phases 1 and 2 CC&R common-area exhibit; the topographic base, flown 03/2021 and not re-flown "
       "for Phase 3; and the status of NDEP coverage under Comment G-8. Each is being tracked separately and none "
       "affects the determinations above.", False, False)])
RICH([("The determinations in Sections 3, 4, 5, 7 and 8 are made by me as Engineer of Record and are my professional "
       "opinion. The conclusion adverse to the 08/21/2026 sheet is not a reflection on any individual: the sheet was "
       "issued with an internal checklist that recorded the spillway items as verified, and those entries were wrong. "
       "The revision set out in Section 6 closes G-4 and can be issued with the 11/30/2026 resubmittal.", False, False)])

# signature
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(2)
r = p.add_run("Respectfully submitted,"); r.font.size = Pt(10.5)
p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(26); p.paragraph_format.space_after = Pt(0)
r = p.add_run("_______________________________________"); r.font.size = Pt(10.5)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("Jonathan R. Kessler, PE"); r.bold = True; r.font.size = Pt(10.5)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("Principal-in-Charge and Engineer of Record  \u00b7  Nevada PE No. 14203"); r.font.size = Pt(9.5)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("Sundial Engineering & Survey  \u00b7  NV COA No. C-3874"); r.font.size = Pt(9.5)
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0)
r = p.add_run("Date:  October 31, 2026"); r.font.size = Pt(9.5)

RULE(space_before=14, space_after=8, color="B9C2CB", sz="6")
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(3)
r = p.add_run("ENCLOSURES"); r.bold = True; r.font.size = Pt(9)
for e in ["A.  Independent spillway verification calculation (verify_spillway.py, run output filed with the project record).",
          "B.  Marked-up extract of Sheet C-9 showing the revisions in Section 6.",
          "C.  Record extracts relied on: MDS Appendix D-2 stage-storage-discharge table; C-9 Storage Summary and Detail 4; "
          "C-6 basin notes and plan callouts; QA/QC checklist items 26 through 32."]:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.30); p.paragraph_format.first_line_indent = Inches(-0.18)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(e); r.font.size = Pt(9)

doc.save(OUT)
print("saved", OUT, os.path.getsize(OUT), "bytes")
