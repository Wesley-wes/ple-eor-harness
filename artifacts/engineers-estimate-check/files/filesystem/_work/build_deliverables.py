#!/usr/bin/env python3
"""build_deliverables.py -- generates the Callaway memorandum from _work/design_state.json."""
import json, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = "/filesystem"
S = json.load(open(f"{ROOT}/_work/design_state.json"))
OUT = f"{ROOT}/Correspondence/Client/Memo_to_Callaway_2026-10-31.docx"

def d(x):  return f"${x:,.0f}" if abs(x - round(x)) < 0.005 else f"${x:,.2f}"
def n(x):  return f"{x:,.0f}" if abs(x - round(x)) < 0.005 else f"{x:,.2f}"

NAVY = RGBColor(0x1F, 0x33, 0x53)
GREY = RGBColor(0x44, 0x44, 0x44)

doc = Document()
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10)
st.paragraph_format.space_after = Pt(4)
st.paragraph_format.line_spacing = 1.05

sec = doc.sections[0]
sec.top_margin = Inches(0.65); sec.bottom_margin = Inches(0.65)
sec.left_margin = Inches(0.5); sec.right_margin = Inches(0.5)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hexcolor); tcPr.append(sh)

def cell_margins(table, top=30, bottom=30, left=60, right=60):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}"); el.set(qn("w:w"), str(val)); el.set(qn("w:type"), "dxa"); mar.append(el)
    tblPr.append(mar)

def borders(table, color="A8A8A8"):
    tblPr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
        b.append(el)
    tblPr.append(b)

def para(text="", size=10, bold=False, italic=False, align=None, space_before=0, space_after=4,
         color=None, style=None, keep=False):
    p = doc.add_paragraph(style=style)
    if text:
        r = p.add_run(text); r.bold = bold; r.italic = italic
        r.font.size = Pt(size)
        if color is not None:
            r.font.color.rgb = color
    if align is not None: p.alignment = align
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if keep: p.paragraph_format.keep_with_next = True
    return p

def rich(parts, size=10, space_before=0, space_after=4, align=None, keep=False):
    p = doc.add_paragraph()
    for txt, bold in parts:
        r = p.add_run(txt); r.bold = bold; r.font.size = Pt(size)
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None: p.alignment = align
    if keep: p.paragraph_format.keep_with_next = True
    return p

def heading(text, size=11.5, space_before=12, space_after=5):
    p = doc.add_paragraph()
    r = p.add_run(text); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = NAVY
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.keep_with_next = True
    return p

def bullet(text, size=9.5, bold_lead=None, indent=0.22):
    p = doc.add_paragraph(style="List Bullet")
    if bold_lead:
        r = p.add_run(bold_lead); r.bold = True; r.font.size = Pt(size)
    r = p.add_run(text); r.font.size = Pt(size)
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(2)
    return p

def fix_layout(table, widths):
    table.autofit = False
    tblPr = table._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    w = OxmlElement("w:tblW"); w.set(qn("w:w"), str(int(sum(widths) * 1440))); w.set(qn("w:type"), "dxa"); tblPr.append(w)
    grid = table._tbl.tblGrid
    for i, gc in enumerate(grid.findall(qn("w:gridCol"))):
        gc.set(qn("w:w"), str(int(widths[i] * 1440)))
    for i, col in enumerate(table.columns):
        col.width = Inches(widths[i])

def mktable(headers, rows, widths, font=8.0, header_font=8.0, header_fill="1F3353",
            align_right_from=None, bold_rows=(), fill_rows=None, header_color=RGBColor(0xFF,0xFF,0xFF)):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t); cell_margins(t)
    fix_layout(t, widths)
    hdr = t.rows[0]
    for i, h in enumerate(headers):
        c = hdr.cells[i]; c.width = Inches(widths[i])
        c.text = ""
        p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if (align_right_from is not None and i >= align_right_from) else WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h); r.bold = True; r.font.size = Pt(header_font); r.font.color.rgb = header_color
        p.paragraph_format.keep_with_next = True
        shade(c, header_fill)
    # repeat header row
    trPr = hdr._tr.get_or_add_trPr(); el = OxmlElement("w:tblHeader"); el.set(qn("w:val"), "true"); trPr.append(el)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            c = cells[i]; c.width = Inches(widths[i]); c.text = ""
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if (align_right_from is not None and i >= align_right_from) else WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(str(v)); r.font.size = Pt(font); r.bold = ri in bold_rows
            if ri in bold_rows: r.font.color.rgb = NAVY
            if fill_rows and ri in fill_rows: shade(c, fill_rows[ri])
    return t

def footer_pagenum(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Sundial Engineering & Survey  |  Job No. 2201-03  |  Memo to Callaway Land Partners, 10/31/2026  |  Page ")
    r.font.size = Pt(7.5); r.font.color.rgb = GREY
    fld = OxmlElement("w:fldSimple"); fld.set(qn("w:instr"), "PAGE")
    rr = OxmlElement("w:r"); rpr = OxmlElement("w:rPr"); sz = OxmlElement("w:sz"); sz.set(qn("w:val"), "15"); rpr.append(sz); rr.append(rpr)
    t = OxmlElement("w:t"); t.text = "1"; rr.append(t); fld.append(rr); p._p.append(fld)
    r2 = p.add_run(" of "); r2.font.size = Pt(7.5); r2.font.color.rgb = GREY
    fld2 = OxmlElement("w:fldSimple"); fld2.set(qn("w:instr"), "NUMPAGES")
    rr2 = OxmlElement("w:r"); rpr2 = OxmlElement("w:rPr"); sz2 = OxmlElement("w:sz"); sz2.set(qn("w:val"), "15"); rpr2.append(sz2); rr2.append(rpr2)
    t2 = OxmlElement("w:t"); t2.text = "1"; rr2.append(t2); fld2.append(rr2); p._p.append(fld2)

footer_pagenum(sec)

P = S["project"]; T = S["totals"]; MC = S["manhole_calc"]; R = S["ramp"]; L = {x["item"]: x for x in S["lines"]}
struct = S["structures"]; mh = S["manholes"]; curb = S["curb_inlets"]
mh_sorted = sorted(mh, key=lambda s: struct[s]["station"])

# ------------------------------------------------------------------ letterhead
p = para("SUNDIAL ENGINEERING & SURVEY", size=15, bold=True, color=NAVY, space_after=0)
p = para("4720 South Rainbow Boulevard, Suite 210  ·  Las Vegas, Nevada 89103  ·  (702) 555-0142  ·  NV COA #C-3874",
         size=8, color=GREY, space_after=2)
pPr = p._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "12"); bt.set(qn("w:space"), "4"); bt.set(qn("w:color"), "1F3353")
bd.append(bt); pPr.append(bd)

para("MEMORANDUM", size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_before=10, space_after=8, color=NAVY)

meta = [
    ("TO:",  "Garrett Nokes, Vice President — Land Development\nCallaway Land Partners, 8880 W. Sunset Road, Suite 400, Las Vegas, NV 89148"),
    ("FROM:", "Jonathan R. Kessler, P.E. — Principal-in-Charge / Engineer of Record\nSundial Engineering & Survey  ·  Nevada P.E. License No. 14203"),
    ("CC:",  "Max Braddock, P.E. — Project Manager, Sundial Engineering & Survey\nProject file 2201-03 (bond basis correspondence)"),
    ("DATE:", "October 31, 2026"),
    ("JOB NO.:", "2201-03  ·  Improvement Plans IP-26-100288  ·  Final Map FM-26-100290  ·  APN 177-27-201-001 (portion)"),
    ("SUBJECT:", "Desert Sage Ranch Phase 3 — Section 2 (Storm Drain and Detention) reconciliation of the Engineer's Estimate "
                 "against the drainage plans; corrected Section 2 subtotal and revised Phase 3 performance bond basis"),
]
t = doc.add_table(rows=0, cols=2); t.autofit = False
for k, v in meta:
    cells = t.add_row().cells
    cells[0].width = Inches(0.95); cells[1].width = Inches(6.55)
    for i, (txt, bold) in enumerate([(k, True), (v, False)]):
        cells[i].text = ""
        pp = cells[i].paragraphs[0]; pp.paragraph_format.space_after = Pt(1)
        for j, line in enumerate(txt.split("\n")):
            if j:
                pp = cells[i].add_paragraph(); pp.paragraph_format.space_after = Pt(1)
            r = pp.add_run(line); r.bold = bold; r.font.size = Pt(9)
            if i == 0: r.font.color.rgb = NAVY
p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
pPr = p._p.get_or_add_pPr(); bd = OxmlElement("w:pBdr"); bt = OxmlElement("w:bottom")
bt.set(qn("w:val"), "single"); bt.set(qn("w:sz"), "8"); bt.set(qn("w:space"), "1"); bt.set(qn("w:color"), "1F3353")
bd.append(bt); pPr.append(bd)

# ------------------------------------------------------------ 1. bottom line
heading("1.  Bottom Line — Corrected Figures")
para("Section 2 of the Engineer's Estimate of Probable Cost dated 10/10/2026 (Revision 0) has been checked, line by line, "
     "against the drainage sheets C-6, C-8 and C-9 of the Phase 3 improvement plans as issued for first submittal on "
     "08/21/2026, and against the pipe reach schedule in DSR_Ph3_StormDrain_HGL. The results are:", size=9.5)

kpi = [
    ("Section 2 subtotal — corrected", d(T["sec2_new"]), f"was {d(T['sec2_old'])}  (net {('+' if T['sec2_delta']>=0 else '−')}{d(abs(T['sec2_delta']))})"),
    ("Construction subtotal, Sections 1–8", d(T["cons_new"]), f"was {d(T['cons_old'])}"),
    ("Section 9 agreed lump-sum allowances", d(T["allowances"]), "unchanged (Addendum No. 1, items 11.05/11.06)"),
    ("REVISED PHASE 3 BOND BASIS", d(T["total_new"]), f"was {d(T['total_old'])}  (rounded up to next $1,000, Sched. Sec. 12.02)"),
]
mktable(["Measure", "Amount", "Comparison"], kpi, [2.55, 1.25, 3.70], font=9,
        align_right_from=1, bold_rows=(3,), fill_rows={3: "E8EDF4"})

para("The revised bonded amount for the Phase 3 performance bond is $5,391,000. The Revision 0 figure of $5,357,000 shown on "
     "the estimate cover, and recorded as line B-01 of the resubmittal tracker, must not be used or transmitted to the surety. "
     "No estimate should be released until Revision 1 is issued with the corrections in Section 4 of this memorandum.",
     size=9.5, space_before=4)

# ---------------------------------------------------------------- 2. scope
heading("2.  Scope, Sources and Governing Criteria")
bullet("Section 2 only, as instructed. Sections 1 and 3 through 9 were not re-examined and are unchanged; the only movement "
       "outside Section 2 is its pass-through effect on the construction subtotal and the rounded bonded amount.", bold_lead="Scope checked: ")
bullet("Sheets C-6 (Grading and Drainage Plan, Southwest Quadrant — detention basin), C-8 (Storm Drain Plan and Profile, "
       "North Boundary Alignment, including the S-1 through S-14 structure schedule) and C-9 (Detention Basin Details, "
       "Cross-Sections and Weir Details); issued for first submittal 08/21/2026, no revisions issued to date.", bold_lead="Plans: ")
bullet("Reports-Studies/DSR_Ph3_StormDrain_HGL, Pipe Schedule tab, Reaches R1 through R14, prepared 07/2026 in support of the "
       "08/21/2026 submittal. Reach lengths are the scheduled quantities used for the pipe lines.", bold_lead="Pipe reaches: ")
bullet("Clark County Public Works Uniform Unit Cost Schedule for Bonding of Subdivision Improvements, effective 01/01/2026 "
       "(supersedes 01/01/2025), together with Addendum No. 1 effective 03/01/2026. Every unit price in the corrected Section 2 "
       "is a published schedule price; nothing is negotiated, escalated or estimated. Final bonded amount rounded up to the next "
       "$1,000 per Schedule Section 12.02.", bold_lead="Prices: ")
bullet("Engineer's Estimate of Probable Cost, Revision 0 dated 10/10/2026, sealed by J. R. Kessler, P.E. (NV #14203). "
       "Line item extensions carried to the dollar.", bold_lead="Estimate checked: ")
bullet("Clark County Code Title 30 and the Clark County Standard Drawings cited on the plans (SD-201/202 trench, SD-301 manholes, "
       "SD-305 curb inlets, SD-402 riprap); CCRFCD Hydrologic Criteria and Drainage Design Manual as applied in the accepted "
       "master drainage study (accepted 02/28/2022) for the 100-year, 6-hour storm and the 6.4 acre-foot Phase 3 detention allocation.",
       bold_lead="Criteria: ")

# --------------------------------------------------- 3. treatment rules
heading("3.  Reconciliation Rules Applied")
rows = [
    ("1", "Price off the published schedule; where the schedule carries an “Actual”, the amount already carried stands.",
     "Item 2.45 (detention basin outlet structure) is scheduled as “Actual, ≥ $18,000”. The carried $28,000 is retained; it is not "
     "reduced to the $18,000 floor and not re-priced."),
    ("2", "Flag an item only where the schedule has nothing matching what the plans show, and leave the amount already carried in the subtotal.",
     "Two items flagged — 2.30 (curb inlets: Type G shown, no Type G item published) and 2.42 (grouted riprap D50 = 12 in. shown, no matching item). "
     "Both amounts are retained unchanged in the corrected subtotal."),
    ("3", "Where the plans give no dimension or stationing for a line item already in the estimate, the quantity already carried stands.",
     "Applied to 2.34 drop inlets/area drains, 2.39 CIP junction structure, 2.40 headwalls, 2.44 basin excavation, 2.46 basin fencing and the "
     "2.99 allowance. Quantities and amounts retained."),
    ("4", "Round pipe lengths to the next whole foot.",
     "Reach lengths totalled by diameter from the HGL pipe schedule and rounded up: 869.58 → 870 LF; 686.51 → 687 LF; 1,333.56 → 1,334 LF — "
     "all three agree with the quantities carried, so no Line A pipe line changes. The basin outlet length derived from the C-9 invert "
     "difference and 0.25% slope is 100.00 LF, carried as 100 LF."),
    ("5", "Anything shown on the plans but missing from the estimate belongs in the reconciliation.",
     "Two lines are added: item 2.03, the 30-in RCP basin outlet between the C-9 outlet headwall and the existing 30-in stub (100 LF, "
     "dimensions shown on C-9); and item 2.47, the 15-ft maintenance access ramp at 6% grade (C-9 Detail — Access Ramp, and C-6). Other "
     "plan elements that are shown but cannot be quantified or priced from the schedule are listed in Section 6 and are not added."),
]
mktable(["#", "Rule", "How it was applied in Section 2"], rows, [0.30, 2.35, 4.85], font=8.2)

# ------------------------------------------------- 4. line by line table
doc.add_page_break()
heading("4.  Section 2 — Line-by-Line Reconciliation", space_before=0)
para("Complete Section 2 build-up. “Sheet / source” identifies where the corrected quantity or price comes from. Shaded amber rows are the "
     "changed or added lines; grey rows are the flagged items carried at the Revision 0 amount (Section 5); all other lines are verified and "
     "carried without change, and are shown so the subtotal is fully traceable.", size=9)

sheetref = {
    "2.03": "C-9 outlet detail (2,851.00→2,850.75 @ 0.25%)",
    "2.04": "C-8 (S-1 to S-5) / HGL R1–R4",
    "2.06": "C-8 (S-5 to S-8) / HGL R5–R7",
    "2.08": "C-8 (S-8 to S-14) + C-6 Line B / HGL R8–R14",
    "2.30": "C-8 structure schedule + C-8 note",
    "2.34": "no plan dimension",
    "2.35": "C-8 design notes (all manholes 60-in)",
    "2.36": "C-8 structure schedule + C-8 notes",
    "2.38": "C-8 rim / invert elevations",
    "2.39": "no plan dimension",
    "2.40": "C-9 outlet detail (in 2.45)",
    "2.42": "C-6, C-9 weir detail",
    "2.44": "C-9 storage table (not a cut quantity)",
    "2.45": "C-9 outlet control structure",
    "2.46": "not shown on C-6/C-9",
    "2.47": "C-9 ramp detail, C-6",
    "2.99": "allowance item",
}
short = {
    "2.03": "30-inch RCP, Class III, in trench (basin outlet, headwall to existing stub)",
    "2.04": "36-inch RCP, Class III, in trench",
    "2.06": "48-inch RCP, Class III, in trench",
    "2.08": "60-inch RCP, Class III, in trench (incl. Line B reach)",
    "2.30": "Catch basin, standard curb inlet (Type G, 8-ft opening) — FLAG 1",
    "2.34": "Drop inlet, area drain",
    "2.35": "Storm drain manhole, 48-inch dia., depth ≤ 8 ft — removed (no 48-in manholes)",
    "2.36": "Storm drain manhole, 60-inch dia. (5-ft inside dia. per C-8), depth ≤ 10 ft",
    "2.38": "Manhole additional depth beyond the 10-ft depth in 2.36, per foot",
    "2.39": "Junction structure, cast-in-place, sized per plan",
    "2.40": "Headwall, cast-in-place, up to 48-inch pipe",
    "2.42": "Riprap, grouted, D50 = 12 inches (per C-9) — FLAG 2",
    "2.44": "Detention basin excavation, unclassified",
    "2.45": "Detention basin outlet structure, per plan",
    "2.46": "Detention basin fencing, 6-ft chain link, 3-strand barbed",
    "2.47": "Access ramp, 4-inch AC over 6-inch aggregate base (15 ft wide @ 6%)",
    "2.99": "Field connections to Phase 2 storm outfall, allowance",
}
order = ["2.03","2.04","2.06","2.08","2.30","2.34","2.35","2.36","2.38","2.39","2.40","2.42","2.44","2.45","2.46","2.47","2.99"]
qty_before = {"2.03":None,"2.04":870,"2.06":687,"2.08":1334,"2.30":12,"2.34":2,"2.35":14,"2.36":None,"2.38":None,"2.39":60,"2.40":2,
              "2.42":500,"2.44":10000,"2.45":1,"2.46":1400,"2.47":None,"2.99":1}
amt_before = {"2.03":0,"2.04":149640,"2.06":177246,"2.08":496248,"2.30":58200,"2.34":7800,"2.35":89600,"2.36":0,"2.38":0,"2.39":69000,
              "2.40":10800,"2.42":43000,"2.44":97500,"2.45":28000,"2.46":47600,"2.47":0,"2.99":2300}
changed = {"2.03","2.35","2.36","2.38","2.47"}
rows, bold_rows, fills = [], [], {}
for i, k in enumerate(order):
    ln = L[k]
    qb = qty_before[k]; qa = ln["qty"]; ab = amt_before[k]; aa = ln["amt"]; ch = aa - ab
    rows.append([
        k, short[k], sheetref[k],
        "—" if qb is None else n(qb), n(qa), ln["unit"],
        d(ln["up"]).replace("$", ""), n(ab), n(aa),
        ("—" if abs(ch) < 0.005 else ("+" if ch > 0 else "−") + n(abs(ch))),
    ])
    if k in changed:
        bold_rows.append(i); fills[i] = "FFF3D6"
    if k in ("2.30", "2.42"):
        fills[i] = "EDEDED"
rows.append(["", "SECTION 2 SUBTOTAL — STORM DRAIN AND DETENTION", "", "", "", "", "",
             n(T["sec2_old"]), n(T["sec2_new"]),
             ("+" if T["sec2_delta"] > 0 else "−") + n(abs(T["sec2_delta"]))])
bold_rows.append(len(rows) - 1); fills[len(rows) - 1] = "E8EDF4"
hdr = ["Item", "Description (corrected)", "Sheet / source", "Qty before", "Qty after", "Unit", "Unit price $",
       "Amount before $", "Amount after $", "Change $"]
mktable(hdr, rows, [0.40, 1.85, 1.28, 0.50, 0.48, 0.36, 0.55, 0.68, 0.72, 0.58],
        font=7.4, header_font=7.4, align_right_from=3, bold_rows=tuple(bold_rows), fill_rows=fills)

para("Amounts in whole dollars; unit prices are the published schedule prices. Flagged items 2.30 and 2.42 are carried at the "
     "Revision 0 amount and are not repriced (Section 5).", size=8, italic=True, space_before=3)

heading("4.1  Changed lines — basis of each change", size=10.5)
bullet("C-9 (Detail — Outlet Control Structure) defines a 30-inch RCP carrier from the outlet headwall to the existing shared outfall "
       "stub: invert at the headwall face 2,851.00, invert at the existing stub 2,850.75, laid at 0.25% — i.e. 0.25 ft of fall ÷ 0.0025 "
       "= 100.00 LF, carried as 100 LF at the published item 2.03 price of $138.00/LF = $13,800.00. Both elevations and the slope are "
       "dimensioned on C-9, so the length is derivable from the plans and the schedule publishes the matching 30-inch item; the line is "
       "therefore added to the reconciliation rather than flagged. It is not covered by the 2.99 field-connection allowance, which is the "
       "$2,300 adjustment allowance against the existing Phase 2 structure. It is also a separate pipe from the Line B 60-inch outfall "
       "(Reach 14) and from the 36/48/60-inch Line A reaches carried in 2.04/2.06/2.08, so there is no double count.",
       bold_lead="Item 2.03 — 30-inch RCP basin outlet (added): ")
bullet("Line A carries 14 scheduled structures, and the two sets overlap: 9 curb-inlet structures (S-2, S-3, S-4, S-5, S-6, S-8, S-9, S-12, "
       "S-13) and 10 manhole structures (S-1, S-2, S-4, S-6, S-7, S-8, S-10, S-11, S-12, S-14), of which 5 are the same physical structure "
       "(combined curb inlet/junction manhole: S-2, S-4, S-6, S-8, S-12). The count therefore closes as 9 + 10 − 5 = 14, and the manhole "
       "quantity is 10, not 9 + 10. Revision 0 carried 12 catch basins and 14 manholes. All manholes are 5-foot inside diameter per the C-8 "
       "design notes (SD-301), so the 48-inch item 2.35 applied in Revision 0 (14 EA × $6,400 = $89,600) is removed and the 60-inch item "
       "2.36 is applied to the ten scheduled structures (10 EA × $8,750 = $87,500). Depth is taken as rim elevation less invert-out from the "
       "C-8 schedule (7.00 ft to 15.74 ft, table in Section 4.2); the seven structures deeper than the 10-ft depth in item 2.36 carry "
       "additional depth under item 2.38.",
       bold_lead="Items 2.35 / 2.36 / 2.38 — storm drain manholes: ")
bullet("C-9 (Detail — Access Ramp) and C-6 require a 15-ft-wide maintenance access ramp at 6% from the top of berm (elev. 2,859.20) "
       "to the basin bottom (elev. 2,851.00). Fall 8.20 ft ÷ 0.06 = 136.67 ft; 15.00 ft × 136.67 ft = 2,050 sq ft = 227.78 SY, rounded "
       "to 228 SY at the published access-ramp price of $32/SY = $7,296. The line is new; it does not appear in Revision 0. The published "
       "item 2.47 description is “4-inch AC over 6-inch aggregate base” whereas C-9 specifies 6-inch aggregate base over compacted subgrade "
       "with no AC surfacing; the schedule price is carried as published and is therefore an upper bound on the ramp cost, which is the "
       "conservative position for bonding.",
       bold_lead="Item 2.47 — maintenance access ramp (added): ")

heading("4.2  Manhole depth and pricing build-up (C-8 schedule)", size=10.5)
rows = []
for s in mh_sorted:
    v = struct[s]
    rows.append([s, v["type"], f"{int(v['station'])//100}+{v['station']%100:05.2f}", f"{v['rim']:,.2f}",
                 f"{v['inv_out']:,.2f}", f"{v['depth']:.2f}",
                 "2.36" if v["depth"] <= 10.0 else "2.36 + 2.38", f"{max(0.0, v['depth']-10.0):.2f}"])
rows.append(["", "10 manholes", "", "", "", f"{sum(struct[s]['depth'] for s in mh_sorted):.2f}", "", f"{MC['vf']:.2f}"])
mktable(["Struct.", "Type (C-8)", "Station", "Rim elev. ft", "Invert out ft", "Depth ft", "Pay item", "Depth > 10 ft, VF"],
        rows, [0.6, 1.95, 0.75, 0.75, 0.8, 0.65, 0.95, 0.95], font=7.6, header_font=7.4,
        align_right_from=2, bold_rows=(len(rows)-1,), fill_rows={len(rows)-1: "E8EDF4"})
rich([("Pricing: ", True),
      (f"item 2.36, 60-inch dia. manhole ≤ 10 ft — 10 EA × $8,750.00 = $87,500.00; item 2.38, additional depth — "
       f"{MC['vf']:.2f} VF × $685.00 = $15,083.70, carried to the dollar $15,084.00. Corrected manhole amount $102,584.00 "
       f"against $89,600.00 carried in Revision 0 (+$12,984.00).", False)], size=8.6, space_before=4)

heading("4.3  Pipe quantities verified (whole-foot round-up)", size=10.5)
rb = S["reaches_by_dia"]
rows = []
for dia in (36, 48, 60):
    reach_ids = [r["reach"] for r in S["reaches"] if r["dia"] == dia]
    rows.append([f'{dia}-in RCP', ", ".join(reach_ids), f"{rb[str(dia)] if str(dia) in rb else rb[dia]:,.2f}",
                 n(S["pipe_lf"][str(dia)] if str(dia) in S["pipe_lf"] else S["pipe_lf"][dia]),
                 n(qty_before["2.04" if dia == 36 else "2.06" if dia == 48 else "2.08"]),
                 "Agrees — carried"])
rows.append(["30-in RCP", "C-9 outlet detail (not an HGL reach)", f"{S['outlet']['length_lf_raw']:,.2f}",
             n(S["outlet"]["length_lf"]), "—", "Added — item 2.03"])
mktable(["Pipe", "HGL reaches", "Scheduled length, LF", "Rounded up, LF", "Revision 0, LF", "Result"],
        rows, [0.85, 2.05, 1.35, 1.05, 1.10, 1.10], font=8.2, align_right_from=2)
para("The 30-in RCP basin outlet is not one of the HGL reaches: its length is fixed by the C-9 inverts (2,851.00 to 2,850.75) and the "
     "0.25% slope, 100.00 LF carried as 100 LF. Reach 14 (S-14 to basin inflow S-15, Line B) is the 240 LF 60-inch RCP outfall scheduled in the HGL workbook and shown on C-6; "
     "1,093.56 + 240.00 = 1,333.56 LF, rounding up to 1,334 LF. Pipe unit prices are the published 2.04/2.06/2.08 prices and are unchanged.",
     size=8.4, space_before=3)

# ------------------------------------------------------------- 5. flags
heading("5.  Flagged Items — Carried at the Revision 0 Amount")
para("Two Section 2 items are flagged because the published schedule contains nothing matching what the plans show. Per your instruction, "
     "the amount already carried is left in the subtotal for both; neither is repriced and neither is deleted. Flagging is a pricing-basis "
     "issue, not a scope issue: both items remain in the bonded work.", size=9)

rows = [
    ["Flag 1", "2.30 — Catch basin, Type A, standard curb inlet, depth ≤ 6 ft\n12 EA × $4,850 = $58,200",
     "C-8 structure schedule and C-8 note: “Curb inlets are Type G with 8-foot opening per Clark County Standard Drawing SD-305.” "
     "The schedule publishes only Type A (2.30/2.31), Type B grated (2.32) and combination inlet (2.33); there is no Type G item, and the "
     "Type A item is banded at a depth ≤ 6 ft while every scheduled inlet is 7.77 ft to 15.31 ft deep.\n"
     "The inlet count is also not established by the plans as issued: inlets SD-INL-4, SD-INL-6 (Sta. 4+40) and SD-INL-13 are called out on "
     "Sheets C-5 and C-7 and referred to C-8, and further inlet stations appear on C-4 through C-7 (e.g., Sta. 5+20, 6+40, 10+70, 14+90, "
     "18+40, 22+10) that do not appear in the S-1 through S-14 schedule, which covers Line A only.",
     "$58,200 retained\n(no change)"],
    ["Flag 2", "2.42 — Riprap, D50 = 12 inches, on filter fabric\n500 SY × $86 = $43,000",
     "C-9 weir detail and C-6: the plans call for grouted rip-rap, D50 = 12 inches, in a 15-ft × 20-ft apron at the emergency spillway "
     "discharge, with additional riprap protection at the outfall pipe invert per SD-402 that is not dimensioned.\n"
     "The schedule publishes ungrouted riprap, D50 = 12 in. on filter fabric (2.42, $86/SY) and grouted riprap, D50 = 18 in. (2.43, $128/SY). "
     "Neither matches grouted material at D50 = 12 in., and the only dimensioned area (300 sq ft = 34 SY) is a fraction of the item, so the "
     "quantity cannot be closed either.",
     "$43,000 retained\n(no change)"],
]
mktable(["", "Item and amount carried", "Why it is flagged", "Treatment"], rows, [0.55, 1.85, 3.85, 1.25], font=7.8)

rich([("Action requested. ", True),
      ("Both items stand in the bond at the carried amounts, which is the conservative position: the carried $58,200 equates to $6,467 per "
       "scheduled Line A inlet against a $4,850 Type A base price, so the flagged amount is not deficient even though no Type G price exists. "
       "We ask the County to confirm, at first-round comment response, (a) the pay item and inlet quantity to be carried for Type G curb inlets, "
       "and (b) whether the spillway apron is to be paid as item 2.43 (grouted, D50 = 18 in.) or as grouted riprap at D50 = 12 in. under a "
       "supplemental price. Any change will be carried in a future revision; nothing in this revision depends on the answer.", False)],
     size=8.8, space_before=4)

# ------------------------------------- 6. plan items not quantified
heading("6.  Plan Elements Not Quantified or Not Priceable from the Schedule")
para("The following elements appear on the drainage sheets but are outside what the published schedule prices, or carry no dimension from "
     "which a quantity can be taken. They are recorded so the reconciliation is complete; they are not added to the Section 2 subtotal.", size=9)
rows = [
    ["Emergency spillway, 20-ft broad-crested weir surfaced with 12-in. × 18-in. articulated concrete block over geotextile, 20 ft × 6 ft",
     "C-9", "No articulated-concrete-block or weir item is published in any schedule section. Not priced; not added."],
    ["Basin inflow structure S-15 at the Line B terminus (rim 2,859.20, invert 2,852.50)",
     "C-6, C-8", "No dimension, detail or schedule item. Not priced; not added. Related protective work is the flagged item 2.42."],
    ["Vehicle gate, 12 ft wide, chain link with privacy slats, at the top of the access ramp",
     "C-9", "Schedule item 10.06 is a tubular-steel vehicular gate, not the chain-link gate detailed; no matching item. Not added."],
    ["Basin bottom 6-in. compacted native soil, 12-in. topsoil and hydroseed on interior slopes, 12-ft maintenance path at the top of the north berm",
     "C-9, C-6", "No published items in Section 2 and no length for the maintenance path; treat with the earthwork and landscape sections at Revision 1. Not added."],
]
mktable(["Element shown on the plans", "Sheet", "Status and treatment"], rows, [2.75, 0.65, 4.10], font=7.8)

# ---------------------------------------------- 7. effect on bond
heading("7.  Effect on the Bond Basis")
rows = [
    ["Section 2 — Storm Drain and Detention, Revision 0 (10/10/2026)", d(T["sec2_old"])],
    ["Net change from this reconciliation (+$13,800.00 30-inch basin outlet, +$12,984.00 manholes, +$7,296.00 access ramp)", ("+" if T["sec2_delta"] >= 0 else "−") + d(abs(T["sec2_delta"]))],
    ["Section 2 — corrected", d(T["sec2_new"])],
    ["Sections 1 and 3 through 8 — unchanged", d(T["cons_old"] - T["sec2_old"])],
    ["Construction subtotal, Sections 1–8 — corrected", d(T["cons_new"])],
    ["Section 9 — mobilization/bonds/insurance $350,000 plus contingency $150,000 (agreed lump sums, Addendum No. 1)", d(T["allowances"])],
    ["Total of Sections 1–9", d(T["cons_new"] + T["allowances"])],
    ["PHASE 3 PERFORMANCE BOND — rounded up to the next $1,000 (Schedule Section 12.02)", d(T["total_new"])],
]
mktable(["Component", "Amount"], rows, [5.60, 1.90], font=8.6, align_right_from=1,
        bold_rows=(2, 4, 7), fill_rows={2: "F2F5F9", 4: "F2F5F9", 7: "E8EDF4"})
para(f"Revision 0: Sections 1–9 totalled $5,356,565.75 before rounding, issued as $5,357,000. The corrected total is "
     f"{d(T['cons_new'] + T['allowances'])} before rounding, issued as {d(T['total_new'])} — an increase of "
     f"{d(T['total_new'] - T['total_old'])}, driven by the 30-inch basin outlet pipe and the maintenance access ramp omitted from Revision 0 "
     f"and by the 60-inch manhole correction.",
     size=8.8, space_before=3)

# ---------------------------------------------- 8. recommendations
heading("8.  Recommendations and Next Steps")
bullet("Issue the estimate as Revision 1, dated 10/31/2026, with Section 2 replaced by the build-up in Section 4 and the two flagged items "
       "annotated as carried; re-seal and re-date the bonded total at $5,391,000, and update line B-01 of the resubmittal tracker from "
       "$5,357,000 to $5,391,000. Carry the manholes as item 2.36 (60-inch), not 2.35 (48-inch), and add items 2.03 and 2.47.",
       bold_lead="1.  ")
bullet("Release Revision 1 to the surety broker only after the County has been given the flag descriptions in Section 5 and the exclusions "
       "in Section 6, so the bond basis and the plan set are read the same way.", bold_lead="2.  ")
bullet("Reconcile the inlet schedule at resubmittal: add the missing structures (SD-INL-4, SD-INL-6, SD-INL-13 and the inlet stations "
       "shown on C-4 through C-7) to the C-8 structure schedule, or correct the grading-sheet callouts. The catch-basin amount is held fixed.",
       bold_lead="3.  ")
bullet("Request a supplemental price for grouted riprap at D50 = 12 in., or re-detail the spillway apron to the published D50 = 18 in. grouted "
       "item, so that item 2.42 can be closed at Revision 2.", bold_lead="4.  ")

# ---------------------------------------------- 9. certification
heading("9.  Certification")
para("I have checked Section 2 of the Engineer's Estimate of Probable Cost for Desert Sage Ranch Phase 3 against Sheets C-6, C-8 and C-9 "
     "(IP-26-100288, issued 08/21/2026) and the Line A pipe reach schedule in DSR_Ph3_StormDrain_HGL. The quantities and prices in Section 4 "
     "reflect the work shown on those plans at the Uniform Unit Cost Schedule effective 01/01/2026, as amended, with the exceptions stated in "
     f"Sections 5 and 6. Subject to those exceptions, the corrected Section 2 subtotal is {d(T['sec2_new'])} and the rounded Phase 3 performance bond "
     f"basis is {d(T['total_new'])}.", size=9.0, keep=True)

p = para("______________________________________", size=9.5, space_before=18, space_after=2, keep=True)
para("Jonathan R. Kessler, P.E.  ·  Principal-in-Charge / Engineer of Record  ·  Nevada P.E. License No. 14203",
     size=9, bold=True, space_after=1, keep=True)
para("Sundial Engineering & Survey  ·  Date:  October 31, 2026", size=8.8, space_after=2, keep=True)
para("Issued unsigned for signature by the principal, in accordance with the instruction of 10/31/2026.",
     size=7.6, italic=True)
para("", space_before=10, space_after=0)
para("Distribution:  G. Nokes, Callaway Land Partners (addressee)  ·  M. Braddock, Sundial Engineering & Survey  ·  Project file 2201-03",
     size=7.8, color=GREY, space_after=1)
para("Enclosure:  none — the Section 2 reconciliation, manhole depth build-up, pipe verification and bond computation are set out in "
     "Sections 4, 4.2, 4.3 and 7 of this memorandum.", size=7.8, color=GREY)

doc.save(OUT)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
