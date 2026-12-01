#!/usr/bin/env python3
"""Single-source deliverable generator for Desert Sage Ranch Phase 3 - L-4 review.
Reads build/design_state.json and writes every deliverable into output/."""
import json, os, subprocess, shutil
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BASE = "/app/files/build"
OUT = "/app/files/output"
S = json.load(open(os.path.join(BASE, "design_state.json")))
META = S["meta"]

# ------------------------------------------------------------------ palette
GREEN = "1F4E3D"
LGREEN = "E8F0EB"
GREY = "F2F2F2"
AMBER = "FFF2CC"
RED = "F8D7DA"
BLUE = "DDEBF7"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
H_FONT = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
T_FONT = Font(name="Calibri", size=9)
B_FONT = Font(name="Calibri", size=9, bold=True)
TITLE_FONT = Font(name="Calibri", size=16, bold=True, color=GREEN)
SUB_FONT = Font(name="Calibri", size=10, color="404040")
SEC_FONT = Font(name="Calibri", size=11, bold=True, color=GREEN)


def ws_title(ws, text, sub=None):
    ws["B2"] = text
    ws["B2"].font = TITLE_FONT
    row = 3
    if sub:
        ws["B3"] = sub
        ws["B3"].font = SUB_FONT
        row = 4
    for c in range(2, 12):
        ws.cell(row=row, column=c).border = Border(bottom=Side(style="medium", color=GREEN))
    return row + 2


def table_header(ws, row, cols, start_col=2):
    for i, c in enumerate(cols):
        cell = ws.cell(row=row, column=start_col + i, value=c)
        cell.font = H_FONT
        cell.fill = PatternFill("solid", fgColor=GREEN)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 30


def table_rows(ws, row, rows, start_col=2, fmts=None, bold_last=False):
    for r_i, r in enumerate(rows):
        for c_i, v in enumerate(r):
            cell = ws.cell(row=row + r_i, column=start_col + c_i, value=v)
            cell.font = T_FONT
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=isinstance(v, str))
            if fmts and c_i in fmts and not isinstance(v, str):
                cell.number_format = fmts[c_i]
        if bold_last and r_i == len(rows) - 1:
            for c_i in range(len(r)):
                cell = ws.cell(row=row + r_i, column=start_col + c_i)
                cell.font = B_FONT
                cell.fill = PatternFill("solid", fgColor=LGREEN)
    return row + len(rows)


def width(ws, mapping):
    for col, w in mapping.items():
        ws.column_dimensions[col].width = w


# ================================================================== WORKBOOK
wb = Workbook()

# ---- 1. Cover
ws = wb.active
ws.title = "Cover"
width(ws, {"A": 2, "B": 34, "C": 96})
ws["B2"] = "DESERT SAGE RANCH - PHASE 3"
ws["B2"].font = TITLE_FONT
ws["B3"] = META["workbook_title"]
ws["B3"].font = Font(name="Calibri", size=12, bold=True, color="404040")
rows = [
    ("Project", "Desert Sage Ranch - Phase 3 (40.0 acres, 60 lots, two common-area parcels)"),
    ("Job No.", META["job"]),
    ("Client", META["client"]),
    ("Improvement Plans", META["ip"]),
    ("Final Map", META["fm"]),
    ("Tentative Map", META["tm"]),
    ("Prepared by", META["prepared_by"]),
    ("Date", META["memo_date"]),
    ("Landscape set reviewed", META["issued"]),
    ("Schedule reference", META["tracker"]),
    ("Question answered", "Can the L-4 street tree revision be worked into the landscape sheets and the package returned for the 11/30/2026 resubmittal - and can the 12/18/2026 recordation be committed to on that basis?"),
    ("Answer", "No. The L-4 correction is a substantive 150-tree revision, not a redline; comments L-2 and L-3 cannot be closed on the counsel opinion; and an 11/30 resubmittal cannot reach a 12/18 recordation on the County's stated 20-business-day second-round review. See tab 'Executive Summary'."),
]
r = 5
for k, v in rows:
    ws.cell(row=r, column=2, value=k).font = B_FONT
    ws.cell(row=r, column=2).fill = PatternFill("solid", fgColor=GREY)
    ws.cell(row=r, column=2).border = BORDER
    c = ws.cell(row=r, column=3, value=v)
    c.font = T_FONT
    c.alignment = Alignment(wrap_text=True, vertical="top")
    c.border = BORDER
    ws.row_dimensions[r].height = 30 if len(str(v)) > 100 else 16
    r += 1
r += 1
ws.cell(row=r, column=2, value="Contents").font = SEC_FONT
r += 1
for t, d in [("Executive Summary", "Ten verified findings, each with its source"),
             ("L-4 Verification", "Frontage, requirement, counts, species and the rounding question"),
             ("L-4 Revised Tree Plan", "208 tree positions at 20 ft O.C. by segment, for the L-2 markup"),
             ("L-4 Design Impact", "Irrigation demand, engineer's estimate and bond, and every document that changes"),
             ("Turf L-2 & L-3", "Classification test, counsel memorandum against the governing bulletin"),
             ("Schedule & Clock", "Business-day math, TAB cutoffs, the 12/23/2026 statutory deadline"),
             ("Gate Register", "Every prerequisite, its owner, date and what it blocks"),
             ("Comment Responses", "Draft response text for L-1 through L-6"),
             ("Source Ledger", "Source-to-constraint traceability")]:
    ws.cell(row=r, column=2, value=t).font = T_FONT
    ws.cell(row=r, column=3, value=d).font = T_FONT
    r += 1
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 2. Executive summary
ws = wb.create_sheet("Executive Summary")
width(ws, {"A": 2, "B": 8, "C": 62, "D": 24, "E": 60})
r = ws_title(ws, "Executive Summary",
             "Ten findings. Each is tied to a source document in the right-hand column; the analysis behind each is on the tab named in the finding.")
table_header(ws, r, ["ID", "Finding", "Quantified result", "Evidence"])
r += 1
for f in S["findings"]:
    ws.cell(row=r, column=2, value=f["id"]).font = B_FONT
    ws.cell(row=r, column=3, value=f["finding"]).font = T_FONT
    ws.cell(row=r, column=4, value=f["value"]).font = B_FONT
    ws.cell(row=r, column=5, value=f["evidence"]).font = T_FONT
    for c in range(2, 6):
        ws.cell(row=r, column=c).border = BORDER
        ws.cell(row=r, column=c).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 46
    r += 1
r += 1
ws.cell(row=r, column=2, value="Bottom line").font = SEC_FONT
r += 1
for t in ["1. The 11/30/2026 resubmittal cannot support a 12/18/2026 recordation: 20 business days from 11/30 is 12/29/2026.",
          "2. The L-4 revision is a 150-tree design change (58 to 208) that touches seven sealed documents and requires the shade exhibit, sight triangles and utility clearance.",
          "3. Comments L-2 and L-3 cannot be recorded closed on the counsel opinion: 18,400 sf of Parcel A is nonfunctional turf, due for conversion by 12/31/2026.",
          "4. A Condition 14 design review, if required, cannot be heard before 12/16/2026 and cannot conclude before the 12/23/2026 statutory presentation deadline.",
          "5. Four client decisions are needed by 11/06/2026: the Parcel A program (Gate Register G-04), the added landscape scope under budget line B-04 (G-10), the map certificate signatory (G-11), and the filing strategy in memo sec. 8 - split map and landscape tracks, or a single combined 11/30 filing. Gate G-03 is a technical sealed-worksheet item owned by Ocotillo, due 11/04/2026, and is not a client decision."]:
    c = ws.cell(row=r, column=3, value=t)
    c.font = T_FONT
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
    ws.row_dimensions[r].height = 30
    r += 1
ws.freeze_panes = "A7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 3. L-4 verification
ws = wb.create_sheet("L-4 Verification")
width(ws, {"A": 2, "B": 46, "C": 14, "D": 14, "E": 11, "F": 11, "G": 13, "H": 16})
r = ws_title(ws, "L-4 Street Tree Requirement - Verification Against the Current Sheets",
             "Basis: Sheet L-2 Streetscape Frontage Summary and Turf & Planting Tabulation (Frontage & Trees), both issued 08/21/2026; C.C. Code sec. 30.64.030(k); CP-PW-GM-2025-04 (March 2025).")
table_header(ws, r, ["Frontage segment", "Frontage (lf)", "Required @ 20 lf", "Shown", "Shortfall", "As-drawn avg. spacing (lf)", "Basis / sheet reference"])
r += 1
for s in S["l4"]["segments"]:
    vals = [s["name"], s["frontage_lf"], s["required"], s["shown"], s["deficit"], s["as_drawn_spacing_ft"], s["basis"]]
    for i, v in enumerate(vals):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if i in (1, 2, 3, 4):
            cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="center", vertical="center")
        if i == 5:
            cell.number_format = "0.0"
            cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[r].height = 32
    r += 1
tot = ["TOTAL - Phase 3 street frontage", S["l4"]["frontage"], S["l4"]["required"], S["l4"]["shown"], S["l4"]["deficit"], S["l4"]["avg_spacing"], "L-2 summary row: 4,160 lf / 58 trees"]
for i, v in enumerate(tot):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=LGREEN)
    cell.border = BORDER
    cell.alignment = Alignment(horizontal="center" if i in (1, 2, 3, 4, 5) else "left", vertical="center", wrap_text=True)
    if i in (1, 2, 3, 4):
        cell.number_format = "#,##0"
    if i == 5:
        cell.number_format = "0.0"
r += 2

ws.cell(row=r, column=2, value="Check").font = SEC_FONT
r += 1
checks = [
    ("4,160 lf / 20 lf per tree", S["l4"]["frontage"] / 20.0, "exactly 208 - no rounding required on the total"),
    ("Sum of segment requirements", S["l4"]["required"], "128 + 59 + 21 = 208"),
    ("Trees shown on the sheets", S["l4"]["shown"], "18 CHL + 22 PAR + 18 PBR = 58 street trees"),
    ("Net increase required", S["l4"]["deficit"], f"{S['l4']['pct_increase']}% increase; the revised count is {S['l4']['multiple']}x the drawn count"),
    ("Average spacing as drawn", S["l4"]["avg_spacing"], "against the 20 lf required by L-1 General Note 7 and the L-2 note"),
]
for k, v, note in checks:
    ws.cell(row=r, column=2, value=k).font = T_FONT
    c = ws.cell(row=r, column=3, value=v)
    c.font = B_FONT
    c.alignment = Alignment(horizontal="center")
    c.number_format = "#,##0" if isinstance(v, int) else "0.00"
    ws.cell(row=r, column=4, value=note).font = T_FONT
    for cc in range(2, 7):
        ws.cell(row=r, column=cc).border = BORDER
    r += 1
r += 1

ws.cell(row=r, column=2, value="Species - as shown on L-1 (issued 08/21/2026)").font = SEC_FONT
r += 1
table_header(ws, r, ["Code", "Species", "Use", "Count", "", "", ""])
r += 1
for sp in S["l4"]["species_shown"]:
    for i, v in enumerate([sp["code"], sp["name"], sp["tier"], sp["count"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        if i == 3:
            cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="center")
    r += 1
for i, v in enumerate(["", "Total on the sheet (58 street + 6 entry + 10 park = 74)", "", 74]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=LGREEN)
    cell.border = BORDER
    if i == 3:
        cell.number_format = "#,##0"
        cell.alignment = Alignment(horizontal="center")
r += 2

ws.cell(row=r, column=2, value="Proposed revised allocation (draft for the L-1 schedule - subject to the LA of record)").font = SEC_FONT
r += 1
table_header(ws, r, ["Segment", "Species", "Count", "Alignment note", "", "", ""])
r += 1
for sp in S["l4"]["species_proposed"]:
    for i, v in enumerate([sp["seg"], sp["code"], sp["count"], sp["note"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        if i == 2:
            cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="center")
    r += 1
pt = S["l4"]["proposed_totals"]
for i, v in enumerate(["TOTAL", f"CHL {pt.get('CHL',0)} / PAR {pt.get('PAR',0)} / PBR {pt.get('PBR',0)}", S["l4"]["revised_total"], "Equals the 208 requirement"]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=LGREEN)
    cell.border = BORDER
    if i == 2:
        cell.number_format = "#,##0"
        cell.alignment = Alignment(horizontal="center")
r += 2

ws.cell(row=r, column=2, value="Notes").font = SEC_FONT
r += 1
notes = [
    "1. The frontage figure of 4,160 lf is the County's own basis in comment L-4 and agrees with L-2 and with the Turf & Planting Tabulation. It excludes the portion of the south and west boundaries that abut Common-Area Parcel 'E' (detention), where no landscape strip exists (about 80 lf on Windmill and 245 lf on Rainbow against the 665 lf west boundary between control points CP-101 and CP-110).",
    "2. Rounding convention: GM-2025-04 sec. 2 rounds each frontage up separately. If staff measures each side of the 590-lf interior collector separately, the requirement is 30 + 30 + 128 + 21 = 209, not 208. We design to the County's stated 208 and will confirm the convention in the response.",
    "3. The standard is the medium-canopy tier of sec. 30.64.030(k): one tree per 20 lf. Large-canopy is one per 30 lf; small-canopy is one per 10 lf. CP-PW-GM-2025-04 identifies this streetscape palette as medium canopy, which is why 20 lf (not 10 or 30) is the correct divisor.",
    "4. The sheets contradict themselves: L-1 General Note 7 and the L-2 note both state 20 ft O.C.; the plotted counts average 71.7 lf. This is also the root of comment L-6.",
]
for n in notes:
    c = ws.cell(row=r, column=2, value=n)
    c.font = T_FONT
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=8)
    ws.row_dimensions[r].height = 44
    r += 1
ws.freeze_panes = "A7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 4. Revised tree plan
ws = wb.create_sheet("L-4 Revised Tree Plan")
width(ws, {"A": 2, "B": 8, "C": 30, "D": 12, "E": 12, "F": 10, "G": 16, "H": 34})
r = ws_title(ws, "L-4 Revised Street Tree Plan - 208 positions at 20 ft on center",
             "Draft for the L-2 markup. Position 1 in each segment is set 10 ft from the start of the strip, then every 20 ft, per the L-2 note and Section typicals.")
table_header(ws, r, ["Tree no.", "Segment", "Offset in strip (lf)", "Species", "Size", "Root barrier (Detail 6)", "Note"])
r += 1
plan_rows = []
n = 0
seg_species = {"S1": ["CHL", "PBR"], "S2": ["PAR", "PBR"], "S3": ["CHL", "PAR"]}
seg_label = {"S1": "Windmill Ln. frontage", "S2": "Interior collector", "S3": "Rainbow Blvd. entry"}
for s in S["l4"]["segments"]:
    seq = seg_species[s["id"]]
    for i in range(s["required"]):
        n += 1
        offset = 10 + 20 * i
        plan_rows.append((n, seg_label[s["id"]], offset, seq[i % 2], '24" box', "Yes",
                          "Within sight zone - verify height at maturity" if s["id"] == "S3" else ""))
for row in plan_rows:
    for i, v in enumerate(row):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        if i in (0, 2):
            cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="center")
        if i == 4:
            cell.alignment = Alignment(horizontal="center")
    r += 1
ws.freeze_panes = "A7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "portrait"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 5. Design impact
ws = wb.create_sheet("L-4 Design Impact")
width(ws, {"A": 2, "B": 52, "C": 18, "D": 18, "E": 18, "F": 46})
r = ws_title(ws, "L-4 Design Impact - Irrigation, Estimate and Bond, and the Documents That Change",
             "The correction is not a markup: it changes four sealed landscape sheets, a sealed irrigation worksheet, the water budget, the sealed engineer's estimate and the bond basis.")
ws.cell(row=r, column=2, value="A. Annual irrigation demand (Irrigation Demand Worksheet and Water Budget)").font = SEC_FONT
r += 1
table_header(ws, r, ["Hydrozone", "08/21/2026 baseline (ac-ft/yr)", "Scenario A: L-4 only (ac-ft/yr)", "Scenario B: L-4 + turf conversion (ac-ft/yr)", "Basis"])
r += 1
irr = S["irrigation"]
irows = [
    ("HZ-1 cool-season spray turf, 18,400 sf", irr["hz1_base"], irr["hz1_base"], 0.0, "5.50 ft/yr; 18,400 sf; zero in Scenario B"),
    ("HZ-2 drip planting, sf", irr["hz2_base"], irr["hz2_base"], irr["hz2_conv"], f"1.00 ft/yr; {irr['drip_sf']:,} sf baseline, {irr['hz2_conv_sf']:,} sf in Scenario B"),
    ("HZ-3 trees (2,000 gal/yr each)", irr["hz3_base"], irr["hz3_rev"], irr["hz3_rev"], f"{irr['trees_base']} trees baseline, {irr['trees_rev']} in both scenarios"),
]
for row in irows:
    for i, v in enumerate(row):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if 1 <= i <= 3 and isinstance(v, (int, float)):
            cell.number_format = "0.00"
            cell.alignment = Alignment(horizontal="center")
    r += 1
for i, v in enumerate(["TOTAL annual demand", irr["total_base"], irr["total_a"], irr["total_b"], "Scenario B is an upper bound (all converted area drip-irrigated)"]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=LGREEN)
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    if 1 <= i <= 3:
        cell.number_format = "0.00"
        cell.alignment = Alignment(horizontal="center")
r += 1
for i, v in enumerate(["Change against the 08/21 baseline", "-", irr["delta_a"], irr["delta_b"],
                       f"Scenario A: +{irr['pct_a']}% / Scenario B: {irr['pct_b']}%"]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.border = BORDER
    if 2 <= i <= 3:
        cell.number_format = "+0.00;-0.00"
        cell.alignment = Alignment(horizontal="center")
r += 2
ws.cell(row=r, column=2, value="The L-4 correction alone adds 300,000 gal/yr (0.92 ac-ft/yr, +28.0%). Converting the 18,400 sf of nonfunctional turf at the same time more than offsets it: the net demand falls to 2.30 ac-ft/yr, 0.98 ac-ft/yr below today's 3.28. That is why the L-4 and L-2/L-3 responses should be filed as one package, not separately.").font = T_FONT
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=6)
ws.cell(row=r, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.row_dimensions[r].height = 34
r += 2

ws.cell(row=r, column=2, value="B. Engineer's estimate and performance bond").font = SEC_FONT
r += 1
est = S["estimate"]
table_header(ws, r, ["Line item", "Now", "Revised (L-4)", "Change", "Basis"])
r += 1
erows = [
    ("7.09 Tree, 24-inch box (EA)", est["qty_tree_now"], est["qty_tree_rev"], est["tree_delta"], f"{est['qty_tree_now']} to {est['qty_tree_rev']} EA at ${est['tree_unit']:.2f}"),
    ("7.42 Point-source emitter assembly - allowance (EA)", est["qty_emit_now"], est["qty_emit_rev"], est["emit_delta"], f"$12.50 each; allowance re-taken off for 208 street trees"),
    ("7.40 Drip lateral line (lf)", est["qty_lat_now"], est["qty_lat_rev"], est["lat_delta"], f"20 lf per added tree at ${est['lateral_unit']:.2f}/lf"),
    ("Section 6 subtotal - Landscape and irrigation", est["sec6_now"], est["sec6_a"], est["l4_delta"], "Common-area landscape, entry features, streetscape"),
]
for row in erows:
    for i, v in enumerate(row):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if 1 <= i <= 3:
            cell.number_format = '$#,##0' if i < 3 else '+$#,##0;-$#,##0'
            cell.alignment = Alignment(horizontal="right")
    r += 1
for row in [("Construction subtotal", est["subtotal_now"], est["subtotal_a"], est["l4_delta"], "Before mobilization and contingency"),
            ("Mobilization and traffic control + construction contingency (lump sum)", est["ls_now"], est["ls_now"], 0, "Fixed lump sums, unchanged")]:
    for i, v in enumerate(row):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if 1 <= i <= 3:
            cell.number_format = '$#,##0' if i < 3 else '+$#,##0;-$#,##0'
            cell.alignment = Alignment(horizontal="right")
    r += 1
for i, v in enumerate(["TOTAL - rounded up to the next $1,000 (Sched. 12.02)", est["bond_now"], est["bond_a"], est["bond_delta"], "Basis for the Phase 3 performance bond (Condition 8; advisory A-6)"]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=AMBER)
    cell.border = BORDER
    cell.alignment = Alignment(wrap_text=True, vertical="top")
    if 1 <= i <= 3:
        cell.number_format = '$#,##0' if i < 3 else '+$#,##0;-$#,##0'
        cell.alignment = Alignment(horizontal="right")
r += 2
ws.cell(row=r, column=2, value="C. Illustrative - Parcel A turf conversion (pending the client program decision)").font = SEC_FONT
r += 1
crow = [("Delete 7.16 cool-season turf sod, 18,400 sf", -est["turf_sod_sf"] * est["turf_unit"], "Nonfunctional turf is excluded from the bond estimate by the County unit cost schedule note (a)"),
        ("Delete 7.43 pop-up spray heads in the turf area, 40 EA", -est["spray_head_qty"] * est["spray_head_unit"], "Station no longer required"),
        ("Add 7.02 decomposed granite over the converted area, 18,400 sf", est["turf_sod_sf"] * est["dg_unit"], "Illustrative only - assumes full DG"),
        ("Add 7.41 drip tubing over the converted area, 18,400 sf", est["turf_sod_sf"] * est["drip_tubing_unit"], "Illustrative only - excludes plant material and any amenity")]
for k, v, note in crow:
    ws.cell(row=r, column=2, value=k).font = T_FONT
    c = ws.cell(row=r, column=3, value=v)
    c.font = T_FONT
    c.number_format = '+$#,##0;-$#,##0'
    ws.cell(row=r, column=5, value=note).font = T_FONT
    ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=6)
    for cc in range(2, 7):
        ws.cell(row=r, column=cc).border = BORDER
    r += 1
for i, v in enumerate(["Net illustrative conversion adjustment", est["conv_net"], "Scenario B estimate total", est["bond_b"], f"Change against today: +${est['bond_delta_b']:,}"]):
    cell = ws.cell(row=r, column=2 + i, value=v)
    cell.font = B_FONT
    cell.fill = PatternFill("solid", fgColor=LGREEN)
    cell.border = BORDER
    if i in (1, 3):
        cell.number_format = '+$#,##0;-$#,##0'
r += 2

ws.cell(row=r, column=2, value="D. Documents that change or must be created").font = SEC_FONT
r += 1
table_header(ws, r, ["Document", "Change required", "Who", "Sealed?"])
r += 1
for d in S["docs"]:
    for i, v in enumerate([d["doc"], d["change"], d["who"], d["sealed"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 42
    r += 1
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 6. Turf
ws = wb.create_sheet("Turf L-2 & L-3")
width(ws, {"A": 2, "B": 44, "C": 58, "D": 22, "E": 30})
r = ws_title(ws, "Parcel A Turf Classification - Why L-2 and L-3 Stay Open",
             "Governing documents: SNWA Compliance Bulletin WRC-2024-07 (Q4 2024); C.C. Code sec. 30.64.030(j); CP-PW-GM-2025-04 sec. 5; TM-22-500041 Conditions 25-28.")
table_header(ws, r, ["Test", "Record evidence", "Result", "Source"])
r += 1
for t in S["turf_tests"]:
    for i, v in enumerate([t["test"], t["evidence"], t["result"], t["source"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = B_FONT if i == 2 else T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if i == 2:
            cell.fill = PatternFill("solid", fgColor=RED)
    ws.row_dimensions[r].height = 52
    r += 1
r += 1
ws.cell(row=r, column=2, value="Outcome: 18,400 sf of the 18,400 sf park turf (100%) is nonfunctional. Conversion is due 12/31/2026. L-2 cannot be closed; the L-1 compliance note must be replaced.").font = B_FONT
ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
ws.cell(row=r, column=2).fill = PatternFill("solid", fgColor=AMBER)
ws.cell(row=r, column=2).alignment = Alignment(wrap_text=True, vertical="top")
ws.row_dimensions[r].height = 30
r += 2

ws.cell(row=r, column=2, value="Counsel memorandum of 10/20/2026 against the governing text").font = SEC_FONT
r += 1
table_header(ws, r, ["Assertion in the Vogel & Marsh memorandum", "Governing text / record", "Where the gap is"])
r += 1
for c in S["counsel"]:
    for i, v in enumerate([c["assertion"], c["governing"], c["gap"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 62
    r += 1
r += 1
ws.cell(row=r, column=2, value="Disposition").font = SEC_FONT
r += 1
for t in ["L-2 remains OPEN. The response will provide the classification table the County asked for (area, category and configuration by hydrozone) rather than an exemption claim.",
          "L-3 remains OPEN. The L-1 compliance note will be replaced with a statement keyed to the SNWA functional categories and the conversion plan.",
          "The 07/28/2026 value-engineering cut removed the play amenities, so the play area is not functional turf. If Callaway wants playground turf, the amenities must be installed and complete on or before 12/31/2026 - not promised - which is not achievable for an unbuilt park."]:
    c = ws.cell(row=r, column=2, value=t)
    c.font = T_FONT
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    ws.row_dimensions[r].height = 30
    r += 1
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 7. Schedule
ws = wb.create_sheet("Schedule & Clock")
width(ws, {"A": 2, "B": 14, "C": 58, "D": 20, "E": 56})
r = ws_title(ws, "Schedule and Statutory Clock",
             "The 11/30 resubmittal cannot reach a 12/18 recordation. Business-day counts exclude weekends and Clark County holidays (11/11, 11/26, 11/27, 12/25).")
table_header(ws, r, ["Date", "Milestone", "Status", "Note / consequence"])
r += 1
for m in S["milestones"]:
    for i, v in enumerate([m[0], m[1], m[2], m[3]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = B_FONT if i == 0 else T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if m[2] in ("Hard deadline", "Not achievable from 11/30", "Passed - missed"):
            cell.fill = PatternFill("solid", fgColor=RED if m[2] == "Hard deadline" else AMBER)
    ws.row_dimensions[r].height = 32
    r += 1
r += 1

ws.cell(row=r, column=2, value="Business-day arithmetic").font = SEC_FONT
r += 1
sc = S["schedule"]
table_header(ws, r, ["Item", "Value", "Note", ""])
r += 1
for a, b, c in [("Resubmittal date", "11/30/2026", "Tracker milestone"),
                ("Second-round review (County-stated, 20 business days)", "12/29/2026", "CC-PW letter preamble: 'within twenty (20) business days of receipt of a complete resubmittal'"),
                ("Recordation target", "12/18/2026", "Tracker milestone"),
                ("Business days available between 11/30 and 12/18", "14", "Six business days short of the stated review period (30%)"),
                ("Latest resubmittal that can still reach 12/18 (4-day certificate set)", "11/12/2026", "20 business days = 12/14/2026"),
                ("Statutory presentation deadline", "12/23/2026", "Two years after 12/23/2024 (NFM-24-0118)"),
                ("Recordation target margin before the statutory deadline", "5 calendar days", "No float for a second round"),
                ("Earliest date an extension application may be filed", "12/24/2026", "NRS 278.360: application must be filed after the period expires"),
                ("Next TAB meeting at which a design-review item could be heard", "12/16/2026", "Application cutoff 11/25/2026; planned 11/18 meeting cutoff (10/28) has passed")]:
    for i, v in enumerate([a, b, c]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = B_FONT if i == 1 else T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=5)
    ws.row_dimensions[r].height = 28
    r += 1
r += 1
for t in ["The County's 20-business-day period runs from receipt of a complete resubmittal. With the CCWRD capacity confirmation expired and F-1 open, a 11/30 filing is not complete, so the clock would not start on 11/30 at all.",
          "The Phase 3 map has not been presented for recordation (FM-26-100290 checkprint: certificates unsigned, 'not for recordation'). The 2-year successive-map clock is live and runs to 12/23/2026.",
          "An extension cannot be obtained in advance: the 10/28/2024 application for the first map was rejected as jurisdictionally premature precisely because the period had not expired."]:
    c = ws.cell(row=r, column=2, value=t)
    c.font = T_FONT
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    ws.row_dimensions[r].height = 32
    r += 1
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 8. Gate register
ws = wb.create_sheet("Gate Register")
width(ws, {"A": 2, "B": 7, "C": 44, "D": 26, "E": 46, "F": 34, "G": 18, "H": 20, "I": 34, "J": 30})
r = ws_title(ws, "Resubmittal Gate Register - What Must Close, and What It Blocks",
             "Every item that a 11/30 filing and a 12/23 presentation depend on, with owner, date, basis and blocking effect.")
table_header(ws, r, ["ID", "Item", "Owner", "Governing basis", "Current status", "Due", "Type", "Blocks 11/30?", "Blocks 12/23?"])
r += 1
for g in S["gates"]:
    vals = [g["id"], g["item"], g["owner"], g["basis"], g["status"], g["due"], g["type"], g["blocks_1130"], g["blocks_1223"]]
    for i, v in enumerate(vals):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = B_FONT if i == 0 else T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if i == 8 and str(v).startswith("Yes"):
            cell.fill = PatternFill("solid", fgColor=RED)
        if i == 7 and str(v).startswith("Yes"):
            cell.fill = PatternFill("solid", fgColor=AMBER)
    ws.row_dimensions[r].height = 58
    r += 1
ws.freeze_panes = "C7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 9. Comments
ws = wb.create_sheet("Comment Responses")
width(ws, {"A": 2, "B": 7, "C": 40, "D": 50, "E": 22, "F": 50, "G": 46})
r = ws_title(ws, "Draft Response Position - Landscape Comments L-1 through L-6",
             "Status column is the position for the annotated response matrix. No item is recorded CLOSED without evidence.")
table_header(ws, r, ["Item", "Comment subject", "What the County asked for", "Status", "Why", "Action / draft response substance"])
r += 1
for c in S["comments"]:
    for i, v in enumerate([c["id"], c["topic"], c["requirement"], c["status"], c["why"], c["action"]]):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = B_FONT if i in (0, 3) else T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        if i == 3:
            cell.fill = PatternFill("solid", fgColor=RED if "CANNOT" in c["status"] else AMBER)
    ws.row_dimensions[r].height = 62
    r += 1
ws.freeze_panes = "C7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---- 10. Source ledger
ws = wb.create_sheet("Source Ledger")
width(ws, {"A": 2, "B": 58, "C": 14, "D": 24, "E": 66, "F": 16})
r = ws_title(ws, "Source-to-Constraint Traceability Ledger",
             "Every binding requirement relied on, with the document, date and clause. Non-binding correspondence is listed last.")
table_header(ws, r, ["Document", "Date", "Clause / location", "What it binds", "Weight"])
r += 1
SOURCES = [
    ("Correspondence/Agency/CC-PW_1stReview_Comments_10092026.pdf", "10/09/2026", "Remarks preamble; comments L-1..L-6, F-1, G-, U-2, A-3, A-4, A-6, M-1..M-7",
     "First-round plan check comments; 1st resubmittal 11/30/2026; 20 business days for second round; landscape comments", "Binding"),
    ("Correspondence/Agency/TM-22-500041_Conditions_of_Approval_03142022.pdf", "03/14/2022", "Statutory Presentation Requirements (p.2); Conditions 6, 8, 13, 14, 15, 16, 17, 21-24, 25-28",
     "31 conditions; design review; sight triangles; bond; sewer currency; landscape and irrigation requirements", "Binding"),
    ("Correspondence/Agency/DSR_ExtensionOfTime_request_and_response.pdf", "10/28/2024", "Statute quotation; jurisdictional rejection",
     "Extensions only on application filed after the period expires", "Binding / precedent"),
    ("Reference/FunctionalTurf_Compliance_Bulletin.pdf", "Q4 2024", "WRC-2024-07 secs. 2, 3.1, 3.2, 3.3, 3.4, 4, 5",
     "Lot-based carve-out; playground and athletic tests; 12/31/2026 deadline; no promise-of-future-amenity", "Binding"),
    ("Reference/CC_Shade_Canopy_Guidance.pdf", "March 2025", "CP-PW-GM-2025-04 secs. 1-5",
     "1 tree per 20 lf (medium canopy); measurement and rounding; 30% shade at 15 years; Alternative Standards", "Binding guidance"),
    ("Reference/FunctionalTurf_Compliance_Bulletin.pdf", "Q4 2024", "sec. 2 (lot line test)",
     "Common-area parcels outside the single-family carve-out", "Binding"),
    ("Design-Drafting/Landscape/DSR_Ph3_Landscape_L1-L4.pdf", "08/21/2026", "L-1 General Notes 2, 7, 8, 12; L-1 plant schedule; L-2 Frontage Summary and notes; L-3; L-4",
     "Current design: 58 street trees, 74 trees total, 18,400 sf park turf, compliance note", "Design record"),
    ("Design-Drafting/Landscape/DSR_Ph3_Turf_Planting_Tabulation.xlsx", "08/21/2026", "Common Area Areas; Frontage & Trees notes 1-4",
     "4,160 lf / 58 trees; 0 sf turf in a designated play area with amenities; 18,400 sf turf", "Design record"),
    ("Reports-Studies/DSR_Irrigation_Demand_Worksheet.xlsx", "08/21/2026", "Inputs & Rates; Trees; SUMMARY",
     "3.28 ac-ft/yr: HZ-1 2.32, HZ-2 0.51, HZ-3 0.45; 2,000 gal per tree per year", "Design record"),
    ("Reports-Studies/DSR_Ph3_Water_Budget.xlsx", "08/21/2026", "Summary", "Water budget reconciles to 3.28 ac-ft/yr and 74 trees", "Design record"),
    ("Cost Estimates/DSR_Ph3_Engineers_Estimate.xlsx", "10/10/2026", "Section 6 items 7.01-7.43; summary and rounding",
     "Bond basis $5,357,000; 64 x 24-inch trees; 18,400 sf turf priced as functional", "Binding (bond)"),
    ("Cost Estimates/CC_Unit_Cost_Schedule.pdf", "current", "Section 7 notes (a) and (b)",
     "Nonfunctional turf excluded from bond estimates; street trees priced at 24-inch box minimum", "Binding"),
    ("Design-Drafting/Survey/DSR_Ph3_FinalMap_FM-26-100290_checkprint.pdf", "08/21/2026", "Sheets 1-4; certificates; easement table; common-area parcels",
     "Map not presented for recordation; 10-ft front-lot PUE; Parcel D 1.85 ac park", "Design record"),
    ("Design-Drafting/Survey/DSR_Ph1-2_FinalMap_recorded_12232024.pdf", "12/23/2024", "Recording block",
     "NFM-24-0118, Book 175 of Plats, Page 60, Instrument No. 20241223-0004421", "Binding (clock)"),
    ("Correspondence/Agency/SewerCapacity_Confirmation_09302025.pdf", "09/30/2025", "CCWRD-SCC-2025-1187",
     "Expired 09/30/2026; re-review required before plan approval", "Binding (expired)"),
    ("Correspondence/Agency/WillServe_Water_07222026.pdf", "07/22/2026", "LVVWD-WS-2026-3341",
     "Valid to 07/22/2028 or until final map recordation", "Binding (current)"),
    ("Correspondence/Agency/DSR_Ph3_Transmittal_Clearance_Log.xlsx", "08/21/2026", "Agency rows; currency legend",
     "Clearance status as of first submittal; individual currency must be verified from the underlying letters", "Record"),
    ("Design-Drafting/Phase 3/DSR_Ph3_DryUtility_Composite.pdf", "08/21/2026", "JT-A, JT-B, JT-C, GRS-1",
     "JT-B 10-ft PUE along the collector; no trees in easements without written permission (L-1 GN 12)", "Design record"),
    ("Design-Drafting/Phase 3/DSR_Ph3_Street_FireAccess_Plan.pdf", "08/21/2026", "Access diagram",
     "Single permanent connection to Windmill Ln.; F-1 open", "Design record"),
    ("Meeting Notes/DSR_Ph3_PreApp_Meeting_Notes.docx", "06/22/2026", "sec. 3.3 and action item 3",
     "Condition 14 threshold left open; red-line palette comparison required", "Record (commitment)"),
    ("Meeting Notes/DSR_Ph3_Weekly_Meeting_Notes.docx", "07/28-10/30/2026", "Meetings #01-#14",
     "VE cut of play amenities; revised approach; schedule commitments", "Record (non-binding)"),
    ("Correspondence/Client/Callaway_counsel_turf_exemption.eml", "10/20/2026", "Whole memorandum; email of record dated Tue, 20 Oct 2026, Message-ID 20261020-vm-dsr-ph3-l2",
     "Advises a project-level exemption and asks that L-2 be recorded closed", "Opinion - not controlling"),
    ("Correspondence/Client/DSR_HOA_park_landscape_letter.pdf", "10/17/2026", "Whole letter",
     "Homeowners attending 11/18 TAB public comment; amenity parity request", "Non-binding"),
    ("Meeting Notes/EnterpriseTAB_Calendar_Agenda.pdf", "2026", "Meeting schedule and cutoffs",
     "11/18 cutoff 10/28; 12/16 cutoff 11/25; agenda posting 12/06", "Binding (procedural)"),
    ("Correspondence/DSR_Ph3_Resubmittal_Tracker.xlsx", "10/31/2026", "Milestones; Outstanding Items #1-#11; Budget B-01..B-10",
     "11/30 resubmittal, 12/18 recordation, internal 11/22 target, fee lines", "Internal plan"),
    ("Reference/Title/DSR_Ph3_Preliminary_Title_Report.pdf", "07/01/2026", "SBT-2026-04188",
     "Current through 01/01/2027", "Binding (currency)"),
]
for row in SOURCES:
    for i, v in enumerate(row):
        cell = ws.cell(row=r, column=2 + i, value=v)
        cell.font = T_FONT
        cell.border = BORDER
        cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r].height = 34
    r += 1
ws.freeze_panes = "B7"
ws.sheet_view.showGridLines = False
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.sheet_properties.pageSetUpPr.fitToPage = True

# page setup for every sheet
for sh in wb.worksheets:
    sh.page_margins = PageMargins(left=0.3, right=0.3, top=0.4, bottom=0.4)
    sh.oddFooter.center.text = "Desert Sage Ranch Phase 3 (Job 2201-03) - &A - Page &P of &N"
    sh.oddFooter.center.size = 7

xlsx_path = os.path.join(OUT, META["workbook_file"])
wb.save(xlsx_path)
print("wrote", xlsx_path)

# ================================================================== MEMO DOCX
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.8)
sec.bottom_margin = Inches(0.8)
sec.left_margin = Inches(0.9)
sec.right_margin = Inches(0.9)
style = doc.styles["Normal"]
style.font.name = "Calibri"
style.font.size = Pt(10)
style.paragraph_format.space_after = Pt(6)
style.paragraph_format.line_spacing = 1.05


def add_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("Sundial Engineering & Survey  |  Desert Sage Ranch Phase 3 (Job 2201-03)  |  Page ")
    run.font.size = Pt(7.5)
    run.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    r = OxmlElement("w:r")
    rpr = OxmlElement("w:rPr")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), "15")
    rpr.append(sz)
    r.append(rpr)
    t = OxmlElement("w:t")
    t.text = "1"
    r.append(t)
    fld.append(r)
    p._p.append(fld)
    run2 = p.add_run(" of ")
    run2.font.size = Pt(7.5)
    fld2 = OxmlElement("w:fldSimple")
    fld2.set(qn("w:instr"), "NUMPAGES")
    r2 = OxmlElement("w:r")
    t2 = OxmlElement("w:t")
    t2.text = "1"
    r2.append(t2)
    fld2.append(r2)
    p._p.append(fld2)


add_footer(sec)

p = doc.add_paragraph()
r = p.add_run("SUNDIAL ENGINEERING & SURVEY")
r.font.size = Pt(15)
r.font.bold = True
r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)
p.paragraph_format.space_after = Pt(0)
p2 = doc.add_paragraph()
r2 = p2.add_run("4720 South Rainbow Boulevard, Suite 210  |  Las Vegas, Nevada 89103  |  (702) 555-0142  |  NV COA #C-3874")
r2.font.size = Pt(8)
r2.font.color.rgb = RGBColor(0x50, 0x50, 0x50)
p2.paragraph_format.space_after = Pt(10)

p = doc.add_paragraph()
r = p.add_run("MEMORANDUM")
r.font.size = Pt(14)
r.font.bold = True
r.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
p.paragraph_format.space_after = Pt(8)

hdr = [
    ("TO:", "Mr. Garrett Nokes, Vice President - Land Development, Callaway Land Partners"),
    ("FROM:", "Max Braddock, Project Manager, Sundial Engineering & Survey (NV COA #C-3874)"),
    ("CC:", "Ms. Bea Cortland, PLA - Ocotillo Landscape Studio; Ms. Priya Sarwal - Sundial; "
            "Ms. Adrienne Vogel, Esq. - Vogel & Marsh LLP; Project file P:\\2201-03 Desert Sage Ranch Ph 3"),
    ("DATE:", "October 31, 2026"),
    ("RE:", "Desert Sage Ranch Phase 3 - L-4 Street Tree Revision: We Cannot Commit to the 11/30/2026 "
            "Resubmittal on This Revision (IP-26-100288 / FM-26-100290 / TM-22-500041)"),
    ("JOB NO.:", "2201-03"),
]
t = doc.add_table(rows=0, cols=2)
t.alignment = WD_TABLE_ALIGNMENT.LEFT
for k, v in hdr:
    row = t.add_row().cells
    row[0].width = Inches(0.85)
    row[1].width = Inches(5.85)
    pa = row[0].paragraphs[0]
    ra = pa.add_run(k)
    ra.font.bold = True
    ra.font.size = Pt(9.5)
    pa.paragraph_format.space_after = Pt(2)
    pb = row[1].paragraphs[0]
    rb = pb.add_run(v)
    rb.font.size = Pt(9.5)
    pb.paragraph_format.space_after = Pt(2)
for row in t.rows:
    for cell in row.cells:
        cell._tc.get_or_add_tcPr()
doc.add_paragraph().paragraph_format.space_after = Pt(2)

hr = doc.add_paragraph()
pPr = hr._p.get_or_add_pPr()
pbdr = OxmlElement("w:pBdr")
bottom = OxmlElement("w:bottom")
bottom.set(qn("w:val"), "single")
bottom.set(qn("w:sz"), "12")
bottom.set(qn("w:color"), "1F4E3D")
pbdr.append(bottom)
pPr.append(pbdr)
hr.paragraph_format.space_after = Pt(8)


def add_table(doc, cols, rows, widths=None, font_size=8.5):
    table = doc.add_table(rows=1, cols=len(cols))
    table.style = "Table Grid"
    table.autofit = True
    hdr_cells = table.rows[0].cells
    for i, c in enumerate(cols):
        hdr_cells[i].text = ""
        para = hdr_cells[i].paragraphs[0]
        run = para.add_run(c)
        run.font.bold = True
        run.font.size = Pt(font_size)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        para.paragraph_format.space_after = Pt(1)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "1F4E3D")
        hdr_cells[i]._tc.get_or_add_tcPr().append(shd)
    for r_ in rows:
        cells = table.add_row().cells
        for i, v in enumerate(r_):
            cells[i].text = ""
            para = cells[i].paragraphs[0]
            run = para.add_run(str(v))
            run.font.size = Pt(font_size)
            para.paragraph_format.space_after = Pt(1)
    if widths:
        for row in table.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    return table


for section in S["memo"]["sections"]:
    hp = doc.add_paragraph()
    hr_ = hp.add_run(section["h"])
    hr_.font.size = Pt(11.5)
    hr_.font.bold = True
    hr_.font.color.rgb = RGBColor(0x1F, 0x4E, 0x3D)
    hp.paragraph_format.space_before = Pt(10)
    hp.paragraph_format.space_after = Pt(4)
    hp.paragraph_format.keep_with_next = True
    for para in section.get("p", []):
        pp = doc.add_paragraph(para)
        pp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pp.paragraph_format.space_after = Pt(5)
    for b in section.get("b", []):
        bp = doc.add_paragraph(b, style="List Bullet")
        bp.paragraph_format.space_after = Pt(3)
        bp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if "table" in section:
        tb = section["table"]
        cap = doc.add_paragraph()
        cr = cap.add_run(tb["title"])
        cr.font.size = Pt(8.5)
        cr.font.bold = True
        cap.paragraph_format.space_before = Pt(4)
        cap.paragraph_format.space_after = Pt(2)
        cap.paragraph_format.keep_with_next = True
        ncol = len(tb["cols"])
        if ncol == 6:
            widths = [1.75, 0.75, 0.8, 0.55, 0.65, 0.9]
        elif ncol == 2:
            widths = [3.6, 3.0]
        else:
            widths = [0.35, 3.5, 1.35, 1.3]
        add_table(doc, tb["cols"], tb["rows"], widths)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    if section.get("note"):
        np_ = doc.add_paragraph()
        nr = np_.add_run(section["note"])
        nr.font.size = Pt(8)
        nr.font.italic = True
        nr.font.color.rgb = RGBColor(0x50, 0x50, 0x50)
        np_.paragraph_format.space_after = Pt(6)
    if section.get("after"):
        for para in section["after"]:
            pp = doc.add_paragraph(para)
            pp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if section.get("p2"):
        for para in section["p2"]:
            pp = doc.add_paragraph(para)
            pp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            pp.paragraph_format.space_before = Pt(4)

# closing / signature
doc.add_paragraph()
cp = doc.add_paragraph("Respectfully submitted,")
cp.paragraph_format.space_after = Pt(26)
sp = doc.add_paragraph()
sr = sp.add_run("Max Braddock")
sr.font.bold = True
sr.font.size = Pt(10)
sp.paragraph_format.space_after = Pt(0)
sp2 = doc.add_paragraph("Project Manager - Sundial Engineering & Survey")
sp2.paragraph_format.space_after = Pt(0)
sp3 = doc.add_paragraph("NV COA #C-3874  |  (702) 555-0144  |  mbraddock@sundialensv.com")
sp3.paragraph_format.space_after = Pt(2)
sp4 = doc.add_paragraph()
s4 = sp4.add_run("Sealed technical content in this package is by the licensees of record: J. R. Kessler, P.E. (NV PE #14203) for the engineer's estimate and B. Cortland, PLA (NV LA #742) for the landscape sheets. This memorandum is a project-management communication issued under the firm's certificate of authorization.")
s4.font.size = Pt(8)
s4.font.italic = True
sp4.paragraph_format.space_after = Pt(10)

ap = doc.add_paragraph()
ar = ap.add_run("Attachment (1): DSR_Ph3_L4_StreetTree_and_Resubmittal_Review_2026-10-31.xlsx - "
                "L-4 verification, revised 208-tree plan, irrigation and estimate impact, turf classification, "
                "schedule and gate register.")
ar.font.size = Pt(8)
ar.font.italic = True

docx_path = os.path.join(OUT, META["memo_file"])
doc.save(docx_path)
print("wrote", docx_path)

# ================================================================== PDF
subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, docx_path],
               check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
print("pdf written")

# ================================================================== RECALC XLSX
tmpdir = os.path.join(BASE, "recalc")
os.makedirs(tmpdir, exist_ok=True)
subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmpdir, xlsx_path],
               check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
rc = os.path.join(tmpdir, META["workbook_file"])
shutil.move(rc, xlsx_path)
print("recalculated", xlsx_path)
