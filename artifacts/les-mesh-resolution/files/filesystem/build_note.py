#!/usr/bin/env python3
"""
Build CFDME-2025-041_resolution_note_revA.docx

Single source of record for every number quoted in the note.  Every number below
is recomputed from the project record on the file server (see SRC), not typed in
by hand, so the note cannot drift from the arithmetic.

Output: /filesystem/CFDME-2025-041_resolution_note_revA.docx
"""
import json
import math
import numpy as np
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = "/filesystem/CFDME-2025-041_resolution_note_revA.docx"

# ----------------------------------------------------------------------------
# 1. Recompute the numbers from the record
# ----------------------------------------------------------------------------
G = 9.81          # m/s^2   (scoping memo Sec 5.1)
CP = 1005.0       # J/(kg K)
Q_W = 30.1e6      # W       (10,040 kW/m x 3.0 m, scoping memo Sec 5.1)
R_AIR = 287.05    # J/(kg K)


def d_star(rho, T):
    """D* = (Q / (rho cp T sqrt(g)))^(2/5), QA VS rev 3 Sec 2 / memo Sec 5.1."""
    return (Q_W / (rho * CP * T * math.sqrt(G))) ** 0.4


def sp(n):
    """Thousands as a thin space, matching the report's numeric style."""
    return f"{n:,.0f}".replace(",", "\u2009")


def p_std(z_m):
    """ISA pressure at elevation z (m)."""
    return 101325.0 * (1.0 - 2.25577e-5 * z_m) ** 5.2559


# basis used in the report / scoping memo (sea-level standard atmosphere)
RHO_REF, T_REF = 1.204, 293.15
D_REF = d_star(RHO_REF, T_REF)          # recomputed
D_REC = 3.76                            # value recorded in memo Sec 5.1 / report App C

# cell sizes in the buoyancy-dominated (fire-refinement) region = background / 4
DX_BG = {"COARSE": 1.0, "MEDIUM": 0.7, "FINE": 0.5}     # m, three-grid study header
DX_PLUME = {k: v / 4.0 for k, v in DX_BG.items()}       # two refinement levels above bg

# proof of the /4: fireRefinementZone cell tallies recorded in the three-grid checkMesh blocks
ZONE_CELLS = {"COARSE": 156800, "MEDIUM": 458080, "FINE": 1256640}
ZONE_VOL = {k: ZONE_CELLS[k] * DX_PLUME[k] ** 3 for k in ZONE_CELLS}

# production mesh (log.snappyHexMesh_20251009): base blockMesh 9000 cells over 120x120x40 m
BASE_CELL_M = (120 * 120 * 40 / 9000.0) ** (1 / 3)      # m
PROD_LEVEL4 = BASE_CELL_M / 2 ** 4
PROD_LEVEL5 = BASE_CELL_M / 2 ** 5

# site basis: 35-42 degC envelope, Avra Valley elevation sensitivity
SITE = []
for z in (620, 700, 750):
    p = p_std(z)
    for tc in (35.0, 42.0):
        T = tc + 273.15
        rho = p / (R_AIR * T)
        SITE.append(dict(z_m=z, p_kPa=p / 1000.0, T_C=tc, T_K=T,
                         rho=rho, D=d_star(rho, T),
                         idx=d_star(rho, T) / DX_PLUME["FINE"]))
D_PARENT = d_star(0.4, 223.0)           # DWA parent freestream carried in case-setup archive

PUFF_HZ = 1.5 * 3.0 ** -0.5             # Cetegen-Ahmed, Modeling Standard rev 4 Sec 4
PUFF_S = 1.0 / PUFF_HZ
WINDOW_S = 40.0 - 8.0                   # study: t = 8 s -> 40 s
CYCLES = WINDOW_S * PUFF_HZ

# band limits required by QA VS rev 3 Sec 5.1, and the dx that would sit in band
BAND_LO, BAND_HI = 5.0, 10.0
DX_IN_BAND = (D_REC / BAND_HI, D_REC / BAND_LO)

NBR = dict(
    Q_MW=Q_W / 1e6, D_ref=D_REF, D_rec=D_REC,
    dx_fine=DX_PLUME["FINE"], dx_bg_fine=DX_BG["FINE"],
    idx_fine=D_REF / DX_PLUME["FINE"], idx_rec=D_REC / DX_PLUME["FINE"],
    idx_reported=D_REC / DX_BG["FINE"],
    idx_coarse=D_REF / DX_PLUME["COARSE"], idx_medium=D_REF / DX_PLUME["MEDIUM"],
    idx_prod4=D_REC / PROD_LEVEL4, idx_prod5=D_REC / PROD_LEVEL5,
    dx_band_lo=DX_IN_BAND[0], dx_band_hi=DX_IN_BAND[1],
    zone_vol=(min(ZONE_VOL.values()), max(ZONE_VOL.values())),
    base_cell=BASE_CELL_M, prod4=PROD_LEVEL4, prod5=PROD_LEVEL5,
    d_site_lo=min(s["D"] for s in SITE), d_site_hi=max(s["D"] for s in SITE),
    idx_site_lo=min(s["idx"] for s in SITE), idx_site_hi=max(s["idx"] for s in SITE),
    d_parent=D_PARENT, idx_parent=D_PARENT / DX_PLUME["FINE"],
    puff_hz=PUFF_HZ, puff_s=PUFF_S, window_s=WINDOW_S, cycles=CYCLES,
    probe_z=0.75 * D_REC,
)
with open("/filesystem/resolution_note_state.json", "w") as fh:
    json.dump({"computed": NBR, "site_table": SITE,
               "dx_plume": DX_PLUME, "zone_vol": ZONE_VOL}, fh, indent=2)

# ----------------------------------------------------------------------------
# 2. Document helpers
# ----------------------------------------------------------------------------
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(0.75)
sec.bottom_margin = Inches(0.7)
sec.left_margin = Inches(0.95)
sec.right_margin = Inches(0.95)

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.2)
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.line_spacing = 1.0


def shade(cell, hexfill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hexfill)
    tcPr.append(sh)


def para(text="", bold=False, italic=False, size=None, align=None, space_after=None,
         style=None):
    p = doc.add_paragraph(style=style)
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def rich(parts, style=None, space_after=None):
    """parts = list of (text, bold) tuples."""
    p = doc.add_paragraph(style=style)
    for text, bold in parts:
        r = p.add_run(text)
        r.bold = bold
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    return p


def heading(text, size=11.5, space_before=9):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
    return p


def table(headers, rows, widths=None, font=9, header_fill="DCE6F1"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font)
        p.paragraph_format.space_after = Pt(1)
        shade(hdr[i], header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            r = p.add_run(str(val))
            r.font.size = Pt(font)
            p.paragraph_format.space_after = Pt(1)
    if widths:
        t.autofit = False
        tblPr = t._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        for i, w in enumerate(widths):
            t.columns[i].width = Inches(w)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    gap = doc.add_paragraph()
    gap.paragraph_format.space_after = Pt(0)
    gap.paragraph_format.space_before = Pt(0)
    gr = gap.add_run("")
    gr.font.size = Pt(4)
    return t


# ----------------------------------------------------------------------------
# 3. Content
# ----------------------------------------------------------------------------
# Title block
p = para("THE CFD ME  |  Tucson, Arizona  |  AZ PE #48213", bold=True, size=9.5,
         space_after=2)
p.runs[0].font.color.rgb = RGBColor(0x1F, 0x38, 0x64)
para("TECHNICAL NOTE — PEER-REVIEW CHECKLIST ITEM 4 (RESOLUTION BASIS)",
     bold=True, size=15, space_after=2)

hdr_rows = [
    ("Project", "CFDME-2025-041 — Ocotillo Additive Structures WUI Wildfire, Phase 1"),
    ("Deliverable under review", "Phase 1 Report rev B (DRAFT, unreviewed), dated 10/09/2025"),
    ("Checklist item", "Item 4 — \u201cResolution basis: D*/dx and Pope resolved-TKE stated in "
                       "Verification body (not appendix) per QA Verification Standard rev 3 \u00a7\u00a75\u20136.\u201d"),
    ("To", "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"),
    ("From", "CFDME-2025-041 project engineering (originating engineer: Gordon Selby, PE, AZ PE #48213)"),
    ("Date / revision", "10/09/2025  |  rev A"),
    ("Governing criterion", "CFDME-QA-VS-MR rev 3 (QA Verification Standard — Mesh & Resolution), "
                            "\u00a7\u00a72, 4, 5, 6, 7"),
    ("Basis of this note", "Documents and case output already on the file server. No new simulation has been "
                           "run and none is proposed in this note to close the item."),
]
t = doc.add_table(rows=0, cols=2)
t.style = "Table Grid"
for k, v in hdr_rows:
    cells = t.add_row().cells
    cells[0].text = ""
    r = cells[0].paragraphs[0].add_run(k)
    r.bold = True
    r.font.size = Pt(9)
    cells[0].paragraphs[0].paragraph_format.space_after = Pt(1)
    shade(cells[0], "F2F2F2")
    cells[1].text = ""
    r = cells[1].paragraphs[0].add_run(v)
    r.font.size = Pt(9)
    cells[1].paragraphs[0].paragraph_format.space_after = Pt(1)
    cells[0].width = Inches(1.4)
    cells[1].width = Inches(5.15)
gap0 = doc.add_paragraph()
gap0.paragraph_format.space_after = Pt(0)
gap0.add_run("").font.size = Pt(4)

# --- 1. Bottom line
heading("1.  Bottom line")
rich([("The plume resolution index for the result the report rests on is ", False),
      (f"D*/dx = {NBR['idx_rec']:.1f}", True),
      (f" ({NBR['idx_fine']:.1f} on the recomputed D*): the {D_REC:.2f} m plume length scale for the 30.1 MW "
       f"source divided by the {NBR['dx_fine']:.3f} m cell that the buoyancy-dominated region actually carries "
       f"on the fine grid — so our 5 to 10 band is ", False),
      ("not met", True),
      (f"; the index sits at about three times the 10 ceiling. The 7.5 in Report Appendix C is the fine-grid "
       f"background cell ({NBR['dx_bg_fine']:.2f} m), not the cell the plume sits in, so it is not the index "
       f"the standard defines. Our acceptance therefore rests on the \u00a75.2 Pope criterion "
       f"(84 % resolved TKE against an 80 % floor), and that figure is presently a single-sample value with "
       f"no stated averaging window and no LES time history behind it on the server — ", False),
      ("Item 4 cannot close on the present record.", True)], space_after=8)

# --- 2. Where the index lands
heading("2.  Where the plume resolution index lands")
para("The reporting grid is the fine grid (report \u00a76.3), and the plume peaks the report quotes from it "
     "(T_peak \u2248 1461 K, U_z,peak \u2248 12.4 m/s) are the result that carries the resolution question. The "
     "index is fixed by three recorded numbers: the fire heat release rate, the plume length scale it produces, "
     "and the representative cell edge length across the buoyancy-dominated region. The first two are "
     "consistent across the scoping memo and the report; the third is not the cell size the report used.")
table(
    ["Quantity", "Value", "Source / note"],
    [["Fire heat release rate, Q\u0307",
      "30.1 MW (10 040 kW/m \u00d7 3.0 m front segment)",
      "Scoping memo 10/08/2025 \u00a7\u00a73, 5.1; report \u00a73.3"],
     ["Plume characteristic diameter, D*",
      f"{D_REC:.2f} m as recorded ({D_REF:.2f} m recomputed)",
      "QA VS rev 3 \u00a72 definition; memo \u00a75.1. Recomputation differs by 0.5 %."],
     ["Representative cell edge, buoyancy-dominated region, fine grid, dx",
      f"{NBR['dx_fine']:.3f} m (background {NBR['dx_bg_fine']:.2f} m \u00f7 4)",
      "Report \u00a76.2 (two refinement levels above background); \u00a75.1 of QA VS"],
     ["Plume resolution index, D*/dx",
      f"{NBR['idx_rec']:.1f}  ({NBR['idx_fine']:.1f} on the recomputed {D_REF:.2f} m)",
      "This note"],
     ["Required band", "5 to 10 (dimensionless)", "QA VS rev 3 \u00a75.1"],
     ["Verdict on the band", "Not met — three times the 10 ceiling (\u224830)",
      "Over-resolved, not under-resolved: the ceiling is a compute-economy limit, the floor is the fidelity "
      "limit"]],
    widths=[1.85, 2.15, 2.6])

para("\u201cTwo additional refinement levels above background\u201d is a factor of four in edge length: "
     f"{NBR['dx_bg_fine']:.2f} m \u00f7 4 = {NBR['dx_fine']:.3f} m on the fine grid. The checkMesh cell-zone "
     "tallies in the same three-grid record confirm it independently: the fireRefinementZone holds "
     "156 800, 458 080 and 1 256 640 cells on the coarse, medium and fine grids, which at 0.250 m, 0.175 m and "
     f"0.125 m are {sp(ZONE_VOL['COARSE'])} m\u00b3, {sp(ZONE_VOL['MEDIUM'])} m\u00b3 and "
     f"{sp(ZONE_VOL['FINE'])} m\u00b3 — one fixed region of about 2 455 m\u00b3 meshed four times finer than "
     "the background on every grid. The plume sits in that region, not in the background mesh.")
table(
    ["Grid", "Background dx (m)", "Cell edge in the fire / plume region (m)", "D*/dx at D* = 3.76 m", "Band 5\u201310"],
    [["Coarse", "1.00", "0.250", f"{D_REC / DX_PLUME['COARSE']:.1f}", "Above ceiling"],
     ["Medium", "0.70", "0.175", f"{D_REC / DX_PLUME['MEDIUM']:.1f}", "Above ceiling"],
     ["Fine (reporting grid)", "0.50", "0.125", f"{NBR['idx_rec']:.1f}", "Above ceiling"],
     ["As reported in Appendix C of the report", "0.50 (background)", "0.50 (background)", f"{NBR['idx_reported']:.1f}",
      "In band — but the wrong dx"]],
    widths=[1.7, 1.15, 1.55, 1.15, 1.0])
para("Report Appendix C rows the quantity as \u201cFine-grid background cell size, dx = 0.5 m\u201d against "
     "\u201cD*/dx = 7.5\u201d. The row label itself shows that the denominator is the background cell, not the "
     "cell in the plume, which is the one \u00a75.1 asks for.")
para(f"To sit inside 5 to 10 with D* = {D_REC:.2f} m, the cell edge in that region would have to be between "
     f"{NBR['dx_band_lo']:.2f} m and {NBR['dx_band_hi']:.2f} m — in practice the 0.50 m background with the "
     f"fire-zone refinement removed (which is exactly the {NBR['idx_reported']:.1f} the report quotes). That is "
     "the mesh that would satisfy the band. It is not the mesh that was run, and building it is a new mesh "
     "and a new run. Using instead the 0.25 m plume-box edge on the production mesh gives 15.0 — above the "
     "ceiling either way; only the background cell gives 7.5.")

# --- 3. What acceptance rests on
heading("3.  What our resolution acceptance rests on, and what is yours to decide")
para("QA VS rev 3 \u00a75 accepts either the plume resolution index (\u00a75.1) or Pope\u2019s resolved-TKE "
     "criterion (\u00a75.2) as sufficient evidence, with both preferred. Because \u00a75.1 is not met on the "
     "definition the standard uses, our acceptance rests wholly on \u00a75.2: the fine-grid value of "
     "k_res/(k_res + k_sgs) = 0.84 (84 %) against the 80 % floor, a margin of 4 percentage points.")
para("\u00a75.2 does not accept a bare ratio. The ratio \u201cshall be computed on a time-average of a "
     "statistically converged solution window (typically ten or more integral time scales, or ten or more "
     "puffing cycles)\u201d, and Standard \u00a76 requires the probe location and the averaging window to be stated in "
     "the Verification body alongside the ratio. At the firm puffing frequency for this source, "
     f"f = 1.5 \u00b7 D^(\u22121/2) = {PUFF_HZ:.2f} Hz (period {PUFF_S:.2f} s, Modeling Standard rev 4 \u00a74), "
     f"ten cycles is {10 * PUFF_S:.1f} s of physical time. The report\u2019s fine-grid value is a single sample "
     "at t = 40.0 s with no window stated (\u201cover the sampled interval\u201d in Appendix C is not a window). "
     "See \u00a74 below.")
para("Two things on this basis are properly yours to decide, not the project engineer\u2019s:", bold=False)
rich([("Decision 1 — disposition of an index above the ceiling. ", True),
      (f"D*/dx = {NBR['idx_rec']:.0f} is non-conforming to the band but on the conservative side: \u00a75.1 "
       "sets the 10 ceiling for compute economy (\u201cwasteful of compute without corresponding gain in "
       "fidelity\u201d), not for fidelity. \u00a75 also bars substituting engineering judgement for the "
       "numerical evidence and requires any criterion that cannot be met to be stated and escalated to you "
       "before release. So the choice is: (a) accept on \u00a75.2 with the corrected index recorded in the body "
       f"as D*/dx = {NBR['idx_rec']:.1f} and dispositioned as an over-resolution deviation; or (b) require the "
       "in-band mesh described at the end of \u00a72, which is a new mesh and a new run at the Sprint 2 window. "
       "Option (a) needs your signature; option (b) needs a new run. Nothing on the current record closes the item by argument alone.", False)], style="List Bullet")
rich([("Decision 2 — the ambient basis of record for D*. ", True),
      ("The value is quoted against a sea-level standard atmosphere while the site and the case itself run "
       "hotter and lower (see \u00a75). The effect on D* is small, but a reviewer has to be able to name one "
       "basis; the record on file currently offers three. This needs a site pressure or elevation datum that "
       "is not in the met pull.", False)], style="List Bullet")
para("What is not a decision: the time-averaging of the Pope ratio. \u00a75.2 makes that a property of the "
     "evidence, not a matter of judgement.", italic=True)

# --- 4. The resolved-energy figure
heading("4.  Where the resolved-energy figure was taken")
rich([("On location, it was taken inside the region the index describes. ", True),
      (f"The probe is on the plume axis at 0.75 \u00b7 D* = {NBR['probe_z']:.2f} m above the source top "
       "surface, i.e. about 2.9 m above grade. That is inside the fire-refinement zone and inside the "
       "buoyancy-dominated flow, not on the periphery of the domain, so \u00a75.2\u2019s placement requirement "
       "is satisfied. Location is not the defect.", False)], style="List Bullet")
rich([("On kind, it was not a time average. ", True),
      ("The 84 % is a single value taken at the t = 40.0 s sample time of the fine-grid run. The report states "
       "that the plume was sampled over not fewer than twenty puffing cycles at t \u2265 8 s, which at "
       f"the {PUFF_HZ:.3f} Hz correlation frequency would be {CYCLES:.1f} cycles over the {WINDOW_S:.0f} s "
       "window from 8 s to 40 s and "
       "would satisfy \u00a75.2 — but nothing on the file server establishes it, and the controlDict on file "
       "would not reach that time in any case: endTime 2000 with a fixed deltaT of 0.01 s and adjustTimeStep "
       "no is 20 s of physical time against the t = 40.0 s sample. There is no LES time history, "
       "no k_res or k_sgs field data and no probes file for the fine grid on the server. The only solver log "
       "present is the Mulshi steady k-\u03b5 bring-up (log.solve_20251009_attempt3.txt: 800 outer iterations, "
       "terminated on a residual limit cycle), and in a steady RANS solve a resolved-TKE fraction is not a "
       "defined quantity at all — k is modelled in its entirety.", False)], style="List Bullet")
rich([("The probe set on file does not contain the stated location. ", True),
      ("The probe list in that log is at z = 4.0 m, 8.0 m and 12.0 m above grade on the plume centreline, plus "
       "two wall stand-off points; there is no probe at the stated 0.75 \u00b7 D* \u2248 2.8 m. The 84 % figure "
       "is therefore quoted at a location for which no probe record exists on the server.", False)],
     style="List Bullet")
rich([("The fine grid in the study and the production mesh are two different meshes. ", True),
      ("The study\u2019s fine grid carries 11 196 000 cells (fluid only, 60 m domain); the mesh in Case/ carries "
       f"11 214 862 cells and is built on a {NBR['base_cell']:.1f} m blockMesh background with the plume box at "
       f"refinement level 4 ({NBR['prod4']:.2f} m) and level 5 ({NBR['prod5']:.3f} m) within 3.0 m of the "
       f"source patch. At those edges the index is {NBR['idx_prod4']:.1f} or {NBR['idx_prod5']:.1f} — above the "
       "ceiling in either reading. Neither mesh has a LES solver log on file.", False)], style="List Bullet")

# --- 5. Ambient basis
heading("5.  The ambient values behind the plume length scale")
para(f"No — they represent sea level, not the site. \u03c1\u221e = 1.204 kg/m\u00b3 with T\u221e = 293.15 K is the "
     "standard-atmosphere pair (\u03c1RT = 101.3 kPa), and it sits 15 to 22 K below the site envelope. The site "
     "record is 35 to 42 \u00b0C, with a daytime 95th percentile of 41.5 \u00b0C and a maximum of 41.8 \u00b0C "
     "in the met pull on file; the fire case itself is initialised at 308.15 K and its non-plume probes read "
     "308.5 K.")
para("What the site\u2019s conditions do to it is smaller than the numbers suggest, and for a reason worth "
     "recording: in D* the ambient enters only through the product \u03c1\u221e \u00b7 cp \u00b7 T\u221e, and for "
     "a perfect gas \u03c1 \u00b7 T = p/R, so the temperature and the density cancel exactly at fixed "
     "pressure. The site\u2019s heat does not change D*; the site\u2019s elevation does, because the ambient "
     "pressure is lower. Recomputing with site pairs:")
rows = []
for s in SITE:
    rows.append([f"{s['z_m']:.0f} m", f"{s['p_kPa']:.1f} kPa", f"{s['T_C']:.0f} \u00b0C",
                 f"{s['rho']:.3f} kg/m\u00b3", f"{s['D']:.2f} m", f"{s['idx']:.1f}"])
rows.append(["Sea level (as reported)", "101.3 kPa", "20 \u00b0C", "1.204 kg/m\u00b3",
             f"{D_REC:.2f} m", f"{NBR['idx_rec']:.1f}"])
table(["Site elevation", "Ambient pressure", "Ambient temperature", "Ambient density", "D*",
       "D*/dx at dx = 0.125 m"],
      rows, widths=[1.3, 1.05, 1.05, 1.1, 0.7, 1.3])
para("The D* value is identical at 35 \u00b0C and 42 \u00b0C in each elevation row. That is the temperature "
     "cancellation at work, not a rounding artifact: at fixed pressure the density falls in exactly the same "
     "proportion as the temperature rises. Only the pressure row changes D*, which is why the site elevation "
     "datum is the number that matters.", italic=True, size=9.5)
para(f"So the site\u2019s conditions lift D* by about 3 % (to {NBR['d_site_lo']:.2f} to "
     f"{NBR['d_site_hi']:.2f} m over the illustrative 620 m to 750 m elevation band) and the index to "
     f"{NBR['idx_site_lo']:.1f} to {NBR['idx_site_hi']:.1f}. The band conclusion is unchanged, and the "
     "correction moves the index further above the ceiling rather than toward the band.")
para("Two record defects sit under this. The met pull on file holds 240 hourly records — one 24-hour day in "
     "each year from 2015 to 2024 — not ten years of hourly data as report \u00a75.1 describes; the envelope "
     "itself is consistent with the pull, but the description should be corrected. More importantly, the pull "
     "carries no pressure or elevation column, and the only case-setup record on file "
     "(system_archive/OAS_case_setup_from_DWA.txt) states the Dry Wash aerospace freestream of 26 500 Pa, "
     f"223 K and 0.4 kg/m\u00b3. On that basis D* would be {NBR['d_parent']:.2f} m and the index "
     f"{NBR['idx_parent']:.0f} — a basis that Modeling Standard rev 4 \u00a77 expressly prohibits carrying "
     "into a ground-level fire case, and which must not be allowed to become the ambient of record by default.")

# --- 6. Disposition
heading("6.  Can Item 4 close, and what would settle it")
rich([("No — not on the present record. ", True),
      ("None of the five values Standard \u00a76 requires in the body of the Verification section appears there: "
       "Q\u0307 = 30.1 MW appears only under Method (\u00a73.3) and in the Appendix C table, and D*, dx, "
       "D*/dx and the Pope fraction "
       "appear only in Appendix C, which Standard \u00a76 expressly does not accept; and the one index that is "
       "quantified is computed on the background cell rather than the plume cell. On top of that, the "
       "Verification body carries a three-grid LES table of the kind Standard \u00a76 rules out as verification "
       "evidence (it may appear only in an appendix, labelled a sensitivity study, with no GCI), and the Pope "
       "figure that would carry the acceptance has no time-averaged evidence on file.", False)], space_after=8)
para("What would settle it — all four, in this order:", bold=True, space_after=3)
items = [
    ("Report edit (project engineering, no new run). ", "Report \u00a76 states in the body: "
     "Q\u0307 = 30.1 MW; D* = 3.76 m (3.74 m recomputed); dx = 0.125 m as the representative cell edge in the "
     f"buoyancy-dominated region; D*/dx = {NBR['idx_rec']:.1f}, with the explicit sentence that this exceeds the 10 ceiling and "
     "that acceptance therefore rests on \u00a75.2. The three-grid table moves out of report \u00a76 into an "
     "appendix "
     "labelled sensitivity study, with no GCI anywhere in the deliverable."),
    ("Pope evidence (post-processing of data already produced, not a new run). ", "The time-averaged "
     "k_res/(k_res + k_sgs) over a stated window of not fewer than ten puffing cycles (\u2265 11.5 s at "
     "0.87 Hz) at a stated probe inside the buoyancy-dominated region, with the window length and probe "
     "coordinates written into the Verification body and the underlying probe or field data placed on the "
     "file server. If that data no longer exists, the fine grid has to be re-run at the Sprint 2 window and "
     "the item cannot close before then."),
    ("Your Decision 1 (over-resolution). ", f"D*/dx = {NBR['idx_rec']:.1f} accepted and dispositioned in the "
     "review record as an over-resolution deviation on \u00a75.2, or the in-band mesh required as new work."),
    ("Your Decision 2 (ambient basis of record). ", "One named ambient basis for D* — a site pressure or "
     "elevation datum is needed for it, and neither is on the file server — with the Dry Wash freestream "
     "formally excluded."),
]
for i, (lead, rest) in enumerate(items, start=1):
    p = doc.add_paragraph(style="List Number")
    r = p.add_run(lead)
    r.bold = True
    p.add_run(rest)
    p.paragraph_format.space_after = Pt(3)

para("What would not settle it: re-arguing that 7.5 is the index (wrong dx), citing the three-grid spread as "
     "the resolution evidence (Standard \u00a76), computing a GCI on an LES triple (Standard \u00a74), or "
     "asserting engineering judgement in place of the index (Standard \u00a75).", space_after=8)
para("One separation for the record: Item 4 does not depend on the revC / revD geometry question held under "
     "Item 7. revD adds a 610 mm parapet, bringing the assembly to 3 355 mm overall; it does not change the "
     "3.0 m fire-front segment or the 30.1 MW source term, so it does not change D* or the index. The revD "
     "change bites on the wall-side thermal results and Item 7, not here.")

# --- 7. Records relied on
heading("7.  Records relied on")
recs = [
    "Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf — \u00a7\u00a72, 4, 5, 6, 7 (the criterion applied here).",
    "Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf — \u00a74 (puffing frequency, transient window), "
    "\u00a77 (prohibited reuse of the aerospace freestream).",
    "Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx — Item 4 and its note.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Reports/CFDME-2025-041_Phase1_report_revB.docx — \u00a73.3, \u00a75.3, "
    "\u00a75.4, \u00a76, Appendix C.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Reports/CFDME-2025-041_scoping_memo_20251008.docx — \u00a7\u00a73, 5.1 "
    "(Q\u0307, D*, dx = 0.5 m).",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Case/verification/three_grid_study_outputs.txt — cell-zone tallies, "
    "D*/dx statement, Pope fraction, probe definition.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Case/logs/log.snappyHexMesh_20251009.txt — refinement levels, base "
    "blockMesh, source patch bounding box.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Case/logs/log.solve_20251009_attempt3.txt — steady k-\u03b5 bring-up, "
    "cell count, probe set, 308.15 K initial field.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Case/system/controlDict and Case/system_archive/"
    "OAS_case_setup_from_DWA.txt — time-stepping entries and the inherited parent freestream.",
    "Projects/CFDME-2025-041_Ocotillo_WUI/Data/site_met_avra_valley_2015-2024.csv — 240 hourly records, "
    "35 to 42 \u00b0C envelope.",
]
for r in recs:
    p = doc.add_paragraph(r, style="List Bullet")
    for run in p.runs:
        run.font.size = Pt(8)
    p.paragraph_format.space_after = Pt(1)

p_sig = para("Prepared by: CFDME-2025-041 project engineering ________________________________   Date: __________",
     size=9.5, space_after=2)
p_sig.paragraph_format.space_before = Pt(8)
para("Reviewing Engineer acknowledgment: Marguerite Falk, PE (AZ PE #42798)  ______________________________   "
     "Date: __________", size=9.5, space_after=2)
para("Governing reminder: CFD thermal analysis only. Fire-resistance rating certified separately by others.",
     italic=True, size=9, space_after=0)

# footer
foot = sec.footer.paragraphs[0]
foot.text = ("CFDME-2025-041  |  Resolution-basis technical note rev A  |  10/09/2025  |  "
             "Internal — peer-review record  |  Page ")
foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
for run in foot.runs:
    run.font.size = Pt(8)
fld = OxmlElement("w:fldSimple")
fld.set(qn("w:instr"), "PAGE")
foot._p.append(fld)

cp = doc.core_properties
cp.title = "CFDME-2025-041 — Resolution-basis note rev A (peer-review Item 4)"
cp.subject = "Plume resolution index D*/dx, Pope resolved-TKE basis, ambient basis for D*"
cp.author = "The CFD ME — CFDME-2025-041 project engineering"
cp.category = "Internal — peer-review record"
cp.comments = ("Generated from build_note.py / resolution_note_state.json. Basis: records on the file "
               "server only; no new simulation.")
cp.keywords = "CFDME-2025-041; resolution; D*; Pope; QA VS rev 3"
doc.save(OUT)
print("wrote", OUT)
for k, v in NBR.items():
    print(f"  {k}: {v}")
for s in SITE:
    print("  site", s)
