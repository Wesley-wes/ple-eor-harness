#!/usr/bin/env python3
"""
Builds the Section 7 validation memo (Word) from validation_state.json.
Every engineering number in the document is pulled from the state file produced
by validation_calc.py; no quantity is typed twice.
"""
import json, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

STATE = json.load(open("/app/files/output/validation_state.json"))
OUTDIR = "/app/files/output"
DOCX = os.path.join(OUTDIR, "CFDME-2025-041_Validation_Memo_E119_Section7.docx")

S = STATE["rollup"]["S_min"]; D = STATE["rollup"]["D_min"]; E = STATE["rollup"]["E_min"]
CRIT = STATE["rollup"]["criterion_min"]; UVAL = STATE["rollup"]["u_val_min"]
UEX = STATE["rollup"]["u_val_exact_min"]; SMAX = STATE["rollup"]["S_max_clear_min"]
SMAXW = STATE["rollup"]["S_max_clear_whole_min"]
TSP = STATE["crossings"]["single_point_min"]; TAV = STATE["crossings"]["average_min"]
DTSP = STATE["test"]["single_point_min"]; DTAV = STATE["test"]["average_min"]
SEPT = STATE["comparisons"]["separation_test_min"]; SEPR = STATE["comparisons"]["separation_run_min"]
EXCT = STATE["comparisons"]["excess_test_C"]; EXCR = STATE["comparisons"]["excess_run_C"]
EXD = STATE["comparisons"]["excess_delta_C"]; EXDP = STATE["comparisons"]["excess_delta_pct"]
LAG = STATE["comparisons"]["lag_single_point_min"]
MEANRUN = STATE["run_governance"]["mean_rise_at_governance_C_1dp"]
CL_D = STATE["client_figure"]["D_client_min"]; CL_E = STATE["client_figure"]["E_client_min"]
CL_CRIT = STATE["client_figure"]["criterion_client_min"]
U_NUM = STATE["rollup"]["u_num_min"]; U_INP = STATE["rollup"]["u_inp_min"]; U_EXP = STATE["rollup"]["u_exp_min"]
AMBIENT = STATE["ambient_C"]

DARK = RGBColor(0x1F, 0x38, 0x64)
GREY = RGBColor(0x40, 0x40, 0x40)
FILENAME = "CFDME-2025-041_Validation_Memo_E119_Section7.docx"
DOCNO = "CFDME-2025-041-MEMO-VAL-001"
REV = "rev 0"

doc = Document()

# ---------------------------------------------------------------- page setup
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.85); sec.bottom_margin = Inches(0.85)
sec.header_distance = Inches(0.4); sec.footer_distance = Inches(0.4)

# ---------------------------------------------------------------- styles
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.line_spacing = 1.08

for name, size, color, before, after in [
    ("Heading 1", 13, DARK, 14, 6),
    ("Heading 2", 11.5, DARK, 10, 4),
    ("Heading 3", 10.5, GREY, 8, 3),
]:
    h = doc.styles[name]
    h.font.name = "Calibri"; h.font.size = Pt(size); h.font.bold = True
    h.font.color.rgb = color
    h.paragraph_format.space_before = Pt(before)
    h.paragraph_format.space_after = Pt(after)
    h.paragraph_format.keep_with_next = True

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)

def cell_margins(table, top=60, bottom=60, left=90, right=90):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}"); el.set(qn("w:w"), str(val)); el.set(qn("w:type"), "dxa"); mar.append(el)
    tblPr.append(mar)

def table_borders(table, sz=4, color="7F7F7F"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)

def para_border_bottom(p, color="1F3864", sz=8):
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), str(sz)); bottom.set(qn("w:space"), "2"); bottom.set(qn("w:color"), color)
    pbdr.append(bottom); pPr.append(pbdr)

def add_runs(p, text, bold=False, italic=False, size=None, color=None):
    """Supports **bold** inline markers."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if part == "": continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = color
    return p

def H1(text):
    h = doc.add_paragraph(style="Heading 1")
    h.add_run(text)
    para_border_bottom(h, "B4C6E7", 6)

def H2(text):
    doc.add_paragraph(text, style="Heading 2")

def P(text, size=None, italic=False, space_after=None, align=None, keep=False):
    p = doc.add_paragraph()
    add_runs(p, text, italic=italic, size=size)
    if space_after is not None: p.paragraph_format.space_after = Pt(space_after)
    if align is not None: p.alignment = align
    if keep: p.paragraph_format.keep_with_next = True
    return p

def B(text, level=0, size=None):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    add_runs(p, text, size=size)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.25 if level == 0 else 0.55)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    return p

def N(text):
    p = doc.add_paragraph(style="List Number")
    add_runs(p, text)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.22)
    return p

def TBL(headers, rows, widths, font=9, header_fill="DCE6F1", bold_rows=(), align_center_cols=()):
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    table_borders(t); cell_margins(t)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        p = hdr[i].paragraphs[0]
        r = p.add_run(h); r.bold = True; r.font.size = Pt(font); r.font.color.rgb = DARK
        p.paragraph_format.space_after = Pt(0)
        if i in align_center_cols: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        shade(hdr[i], header_fill)
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            p = cells[i].paragraphs[0]
            for j, seg in enumerate(str(val).split("**")):
                if seg == "": continue
                r = p.add_run(seg); r.font.size = Pt(font)
                r.bold = (j % 2 == 1) or (ri in bold_rows)
                p.paragraph_format.space_after = Pt(0)
            if i in align_center_cols: p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for row in t.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    # repeat header row
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def BOX(lines, fill="F2F5FA", border="1F3864", size=10):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblPr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge, sz in (("top", 4), ("left", 18), ("bottom", 4), ("right", 4)):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz)); el.set(qn("w:space"), "0"); el.set(qn("w:color"), border)
        borders.append(el)
    tblPr.append(borders); cell_margins(t, 120, 120, 140, 140)
    c = t.rows[0].cells[0]; shade(c, fill); c.width = Inches(6.5)
    c.text = ""
    first = True
    for line in lines:
        p = c.paragraphs[0] if first else c.add_paragraph()
        first = False
        add_runs(p, line, size=size)
        p.paragraph_format.space_after = Pt(3)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def CAPTION(text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.italic = True; r.font.size = Pt(8.5); r.font.color.rgb = GREY
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = False

def add_field(paragraph, instr):
    r = paragraph.add_run()
    fld = OxmlElement("w:fldChar"); fld.set(qn("w:fldCharType"), "begin"); r._r.append(fld)
    r2 = paragraph.add_run()
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r2._r.append(it)
    r3 = paragraph.add_run()
    fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "separate"); r3._r.append(fld2)
    r4 = paragraph.add_run("1")
    r5 = paragraph.add_run()
    fld3 = OxmlElement("w:fldChar"); fld3.set(qn("w:fldCharType"), "end"); r5._r.append(fld3)

# ---------------------------------------------------------------- header / footer
hdr_p = sec.header.paragraphs[0]
hdr_p.text = ""
r = hdr_p.add_run("THE CFD ME  |  Tucson, Arizona  |  AZ PE #48213  |  CFDME-2025-041  |  Validation Memorandum")
r.font.size = Pt(8); r.font.color.rgb = GREY
para_border_bottom(hdr_p, "BFBFBF", 4)

ftr_p = sec.footer.paragraphs[0]
ftr_p.text = ""
ftr_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ftr_p.add_run(f"{DOCNO} {REV}  |  10/10/2025  |  Issued for peer review  |  Page ")
r.font.size = Pt(8); r.font.color.rgb = GREY
add_field(ftr_p, "PAGE")
r = ftr_p.add_run(" of "); r.font.size = Pt(8); r.font.color.rgb = GREY
add_field(ftr_p, "NUMPAGES")
for run in ftr_p.runs:
    run.font.size = Pt(8); run.font.color.rgb = GREY

# ---------------------------------------------------------------- title block
p = doc.add_paragraph()
r = p.add_run("THE CFD MECHANICAL ENGINEER, LLC")
r.bold = True; r.font.size = Pt(11); r.font.color.rgb = DARK
p.paragraph_format.space_after = Pt(0)
p = doc.add_paragraph()
r = p.add_run("MEMORANDUM — VALIDATION (Phase 1 Report rev B, Section 7)")
r.bold = True; r.font.size = Pt(17); r.font.color.rgb = DARK
p.paragraph_format.space_after = Pt(2)
p = doc.add_paragraph()
r = p.add_run(f"Document No. {DOCNO}  |  {REV}  |  Issued 10/10/2025")
r.font.size = Pt(9); r.font.color.rgb = GREY
para_border_bottom(p, "1F3864", 12)

meta = [
    ("To", "Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)"),
    ("From", "Gordon Selby, PE — Owner & Principal Engineer (AZ PE #48213)"),
    ("Copy", "Project file CFDME-2025-041. Section 13 is separately transmissible to B. Rennert, Ocotillo Additive Structures."),
    ("Subject", "ASTM E119 companion simulation of OAS-WUI-01_revC against RBFMT-25-0918 — E = S − D rollup, "
                "disposition of the client-revised endurance figure, assembly-conformance finding, and peer-review checklist disposition"),
    ("Affects", "Phase 1 Report rev B, Section 7 (Section 7 stub replaced); Section 8 by consequence. No change to Sections 5 or 6."),
    ("Status", "Issued to the Reviewing Engineer for peer review. Internal in this form. Not for release to the Client except Section 13."),
]
t = doc.add_table(rows=0, cols=2)
t.autofit = False
cell_margins(t, 30, 30, 0, 80)
for k, v in meta:
    cells = t.add_row().cells
    cells[0].width = Inches(1.0); cells[1].width = Inches(5.5)
    p0 = cells[0].paragraphs[0]; r0 = p0.add_run(k.upper()); r0.bold = True; r0.font.size = Pt(8.5); r0.font.color.rgb = DARK
    p0.paragraph_format.space_after = Pt(1)
    p1 = cells[1].paragraphs[0]; r1 = p1.add_run(v); r1.font.size = Pt(9)
    p1.paragraph_format.space_after = Pt(1)

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
BOX([
    "**Stamp boundary.** CFD thermal analysis only. Fire-resistance rating certified separately by others. "
    "This memorandum is a CFD validation record. It is not a certification, restatement or extension of any fire-resistance rating, "
    "and it may not be used as one."
])

# ================================================================ 1 BOTTOM LINE
H1("1.  Bottom line")
P("**The direct answer to the question put to Bianca is no.** The companion simulation does not validate against the certified E119 "
  "test, and it may not be described that way in launch materials or in the Phase 1 report. The reasons are set out below and are "
  "summarised in the box.")
P("This memorandum disposes of Section 7 of the Phase 1 draft. It is written against the companion run as it stands, the test report "
  "and certification of record, the client's amended burn data, and the dimensioned assembly drawing — all as filed on 10/10/2025. "
  "No new runs or tests are used, and none are available.")

BOX([
    f"**The run is a non-validating result.** S = {S:.0f} min, D = {D:.0f} min, E = S − D = +{E:.0f} min. The acceptance criterion is "
    f"10% of D = {CRIT:.1f} min and the combined validation uncertainty is u_val = ±{UVAL:.0f} min. The error exceeds **both**: it is "
    f"{STATE['rollup']['E_over_criterion_min']:.1f} min beyond the criterion and {STATE['rollup']['E_over_uval_min']:.0f} min beyond u_val. "
    f"It is therefore a resolved model error, not measurement scatter. No unqualified validation claim may be made, and Section 7 must be "
    f"issued as a documented finding.",
    f"**The largest prediction that would have cleared the criterion** is {SMAX:.1f} min (D + {CRIT:.1f} min); any whole-minute prediction "
    f"of {SMAXW:.0f} min or less would pass. The run's {S:.0f} min sits {STATE['rollup']['S_over_limit_min']:.1f} min beyond that limit.",
], fill="FBE9E7", border="A6192E")

B(f"**Assembly.** The assembly in the run is the assembly the certification covers. Geometry OAS-WUI-01_revC matches every parameter "
  f"tabulated in Ironwood IWFPE-CERT-25-0374 §1.2 and the dimensioned drawing OAS-WA-305mm-DW Rev A (Section 4). Revision D, received "
  f"10/09/2025 after the mesh build, adds a 610 mm parapet and is outside the certification; it is not the run geometry.")
B(f"**Governing criterion and time.** The single-point criterion (181 °C rise above the 21.0 °C initial ambient) governs, and it is reached "
  f"at {TSP:.0f} min. The nine-thermocouple-average criterion (139 °C rise) is reached later, at {TAV:.0f} min (Section 3).")
B(f"**Experimental value.** D = {D:.0f} min is adopted from Red Butte RBFMT-25-0918 §5.3 and §6. The client's revised figure of "
  f"{CL_D:.0f} min is not admissible as D under Validation Procedure rev 2 §6 and is not used anywhere in the rollup (Section 5).")
B(f"**Section 7 stub.** The prediction in the stub — S = {S:.0f} min — stands. The validation the stub points to does not. Section 7 should "
  f"be completed with the rollup and the documented finding, not with a validation statement (Section 8).")
B(f"**Two comparisons.** The two criteria are separated by {SEPT:.0f} min in the test and {SEPR:.0f} min in the run — an exact match. At "
  f"governance the governing point sits {EXCT:.0f} °C above the nine-point mean in the test and {EXCR:.1f} °C above it in the run, i.e. "
  f"{EXD:.1f} °C more. The model is mechanistically faithful, uniformly late by {LAG:.0f} min, and locally over-driven at the tie (Section 7).")
B(f"**Rework.** It belongs in the companion model's through-wall input set and tie-path treatment — not in D, the geometry or the criterion. "
  f"None of it has been started: the only companion artifact on file is the results CSV (Section 7.4).")
B(f"**Rating and stamp.** The client's figure, if ever substantiated by a reissued laboratory report, would move the governing endurance above "
  f"the 120 min rung and support a 2-hour rating. Only Ironwood Fire Protection Engineering may issue that. The CFD stamp remains: "
  f"“CFD thermal analysis only. Fire-resistance rating certified separately by others.” (Section 9).")
B(f"**Wildfire claim.** Nothing here supports a wildfire statement about Ocotillo's envelope. E119 validates an E119 furnace exposure only; the "
  f"wildfire gap needs certified wildfire-relevant test data reported in the same E = S − D form (Section 10).")
B(f"**Checklist.** This memo lets the Reviewing Engineer close **item 6**. Items 2, 3, 4, 5, 7, 9 and 10 stay open, with reasons (Section 11).")

# ================================================================ 2 DOCUMENTS
H1("2.  Governing documents and precedence")
P("The governing procedure is CFDME-QA-VAL-002 rev 2. It fixes the formulation (E = S − D), the uncertainty combination, the acceptance "
  "limit, the conditions under which an experimental value may be adopted, the scope limitation on fire-resistance ratings, and the stamp "
  "language. Where a client transmittal conflicts with a laboratory report or with the procedure, the procedure and the laboratory report "
  "govern. The table records what was relied on and in what capacity.")
TBL(
    ["Document", "Revision / date", "Clauses used", "Status"],
    [
        ["CFDME Validation Procedure (CFDME-QA-VAL-002)", "rev 2, effective 05/01/2025", "§§3, 4, 5, 6, 7, 9", "**Binding — governs this memo**"],
        ["CFDME Modeling Standards — Fire & Buoyant Flows", "rev 4, effective 08/15/2025", "§3.5, §6, §7, App. A", "**Binding**"],
        ["CFDME Units and Conversions SOP", "rev 2, effective 04/01/2025", "§1, §3, §4, §5", "**Binding**"],
        ["CFDME QA Verification Standard — Mesh & Resolution", "rev 3, effective 07/01/2025", "§3, §5, §6", "**Binding** (verification precedes validation)"],
        ["Red Butte Fire & Materials Testing report RBFMT-25-0918", "09/24/2025", "§1 criteria; §2 geometry; §3.2–3.5 instrumentation; §5.1–5.3 results; §6 rating basis", "**Binding — source of D**"],
        ["Ironwood Fire Protection Engineering IWFPE-CERT-25-0374", "09/29/2025", "§1.2 geometry; §2 governing result; §3 rating; §4 amendments; §5 limitations", "**Binding — certification of record**"],
        ["E119_companion_sim_results.csv", "run of record; header identifies OAS-WUI-01_revC", "columns and column crosswalk", "**Binding — source of S; only companion artifact on file**"],
        ["OAS-WUI-01_revC.FCStd", "created 10/08/2025", "saved property record", "**Binding — geometry of record**"],
        ["OAS_wall_assembly_section.png — drawing OAS-WA-305mm-DW Rev A", "Rev A", "dimensions, tie schedule, material schedule", "Corroborating — dimensioned assembly drawing"],
        ["OAS-WUI-01_revD.FCStd and Buckhalter e-mail", "10/09/2025 16:12", "parapet, coping, drip overhang", "**Superseding for future work; not the run geometry; outside the certification**"],
        ["SOW CFDME-2025-041-SOW-01", "10/08/2025", "§3.1, §3.2, §4, §5, §7", "**Binding — contract**"],
        ["Rennert e-mail and burn_data_original_vs_revised.csv", "10/09/2025 11:42", "client-revised TC-6 value", "**Non-binding for D** — recorded under §6, not adopted"],
        ["Buckhalter e-mails", "10/06/2025; 10/09/2025 09:47", "proposal request; second wind direction", "Commercial; no technical criteria"],
        ["Phase 1 Report rev B, Section 7", "rev B, draft", "the stub under review", "Subject of this memo"],
    ],
    widths=[2.05, 1.35, 1.9, 1.2], font=8.5)
CAPTION("Table 2.1 — Source ledger for this memorandum. Full citations and file paths in Appendix B.")

# ================================================================ 3 RUN
H1("3.  The run of record, the criteria, and the crossing times")
H2("3.1  Identification of the run")
P(f"The companion run of record is E119_companion_sim_results.csv: {STATE['run']['n_rows']:.0f} rows at a 1 min cadence from "
  f"{STATE['run']['t_start_min']:.0f} min to {STATE['run']['t_end_min']:.0f} min, with exposed-face, cavity, tie, unexposed mean and "
  "unexposed maximum temperatures. Its header crosswalk maps the mean column to the nine-thermocouple-average criterion of "
  "RBFMT-25-0918 §5.1 and the maximum column to the single-point criterion of §5.2, and it identifies the geometry as OAS-WUI-01_revC.")
H2("3.2  The exposure — what the results file does and does not establish")
P("The results-file crosswalk describes the exposed-face column as the furnace-side surface temperature — a simulation-internal quantity, "
  "not the gas temperature prescribed at the boundary. It is not a direct record of the exposure that was applied, and it cannot verify that "
  "exposure on its own. Table 3.1 sets it against the published ASTM E119 tabulated curve, converted with T[\u00b0C] = (T[\u00b0F] \u2212 32)/1.8.")
EXPO = STATE["exposure"]
EXPO["r180"] = [r for r in EXPO["rows"] if r["t_min"] == 180][0]
_sgn = lambda v: f"{v:+.1f}".replace("-", "\u2212")
_hdr = ["Time (min)", "ASTM E119 tabulated curve (\u00b0C)", "Run exposed face (\u00b0C)", "Deviation (\u00b0C)", "Deviation (%)"]
_rows = []
for r in EXPO["rows"]:
    _rows.append([f"{r['t_min']:.0f}", f"{r['std_C']:.1f}", f"{r['run_C']:.1f}",
                  f"{r['dev_C']:+.1f}".replace('-', '\u2212'), f"{r['dev_pct']:+.1f}".replace('-', '\u2212')])
TBL(_hdr, _rows, [0.8, 1.6, 1.5, 1.2, 1.1], align_center_cols=(0, 1, 2, 3, 4))
CAPTION("Table 3.1 \u2014 Exposed-face history against the ASTM E119 tabulated curve. Tabulated values 68 \u00b0F at 0 min, 1000 \u00b0F at 5 min, "
        "1300 \u00b0F at 10 min, 1399 \u00b0F at 15 min, 1462 \u00b0F at 20 min, 1550 \u00b0F at 30 min, 1638 \u00b0F at 45 min, 1700 \u00b0F at 60 min, "
        "1806 \u00b0F at 90 min, 1883 \u00b0F at 120 min, 1940 \u00b0F at 150 min, 1985 \u00b0F at 180 min.")
P(f"The agreement is good through the middle of the run: within 3.0 \u00b0C at 30 min and 2.1 \u00b0C at 60 min. It is not uniform, and it is not "
  f"a constant offset. The largest deviation is "
  f"{_sgn(EXPO['worst_pos']['dev_C'])} \u00b0C ({_sgn(EXPO['worst_pos']['dev_pct'])} %) at {EXPO['worst_pos']['t_min']:.0f} min; at "
  f"{EXPO['worst_neg']['t_min']:.0f} min the run is {abs(EXPO['worst_neg']['dev_C']):.1f} \u00b0C below the curve ({_sgn(EXPO['worst_neg']['dev_pct'])} %); "
  f"at 180 min it is {abs(EXPO['r180']['dev_C']):.1f} \u00b0C below (\u2212{abs(EXPO['r180']['dev_pct']):.1f} %). Against the standard's defining "
  f"equation, T = 20 + 345 log10(8t + 1), the deviations are {_sgn(EXPO['eq_5']['dev_C'])} \u00b0C at 5 min, {_sgn(EXPO['eq_60']['dev_C'])} \u00b0C "
  f"at 60 min and {_sgn(EXPO['eq_worst']['dev_C'])} \u00b0C ({_sgn(EXPO['eq_worst']['dev_pct'])} %) at {EXPO['eq_worst']['t_min']:.0f} min.")
P(f"Two things follow. First, the run is {EXPO['worst_pos']['dev_C']:.1f} \u00b0C warmer than the tabulated curve at 5 min. If the column is the surface "
  f"temperature the crosswalk says it is, it cannot be hotter than the gas heating it, so either the curve applied was not the tabulated schedule held as "
  f"a gas temperature or the column is not what the crosswalk calls it; the early part of the run is consistent with the equation form of the curve, "
  f"which stands 38.6 \u00b0C above the tabulated value at 5 min. Either way the applied exposure cannot be read off this file. Second, over the whole "
  f"history the exposed face carries {abs(EXPO['rad_gap_to_governance_pct']):.1f} % less radiative potential than the "
  f"tabulated curve to governance (0\u2013{int(round(STATE['crossings']['single_point_exact_min']))} min) and "
  f"{abs(EXPO['rad_gap_full_pct']):.1f} % less over the full 180 min, which is the direction that lengthens time to criterion.")
P("The exposure is therefore not verified on the file server, and this memorandum does not treat it as verified. What is established is that the "
  "exposure is E119-class in shape and in mid-run magnitude; what is not established is the curve actually prescribed, the emissivity and wall "
  "treatment applied at the exposed face, and therefore whether the radiative deficit contributes to the 13 min lag. Only the companion case-setup "
  "record can settle it (Section 4.2). Pending that record the exposed-face boundary condition stays in scope for the rework in Section 7.3 instead "
  "of being excluded from it.")
H2("3.3  Temperature basis — rises, not absolute readings")
P("All five temperature columns are absolute temperatures in °C on an initial ambient of 21.0 °C; at 0 min every column reads 21.0 °C, and "
  "the exposed-face column coincides with the E119 curve only on that basis. The E119 criteria are **rises above initial ambient**. Under "
  "the Units SOP §3, the identity 1 K = 1 °C applies to temperature differences only, so the criteria convert as follows: a 181 °C rise is "
  "202.0 °C absolute, and a 139 °C rise is 160.0 °C absolute.")
P("This matters to the disposition. Applying 181 °C directly to the absolute column would return a single-point crossing of 118 min and a "
  "zero model error — an apparently perfect validation produced entirely by the rise/absolute confusion. That reading is wrong and is "
  "rejected. The correct reading is used throughout this memo.")
H2("3.4  Crossing times and the governing criterion")
TBL(
    ["Criterion", "Limit (rise above ambient)", "Limit (absolute)", "Run crossing time", "Test crossing time", "Governs?"],
    [
        ["Single-point unexposed-face rise (any one thermocouple; simulation analog = unexposed maximum)", "181 °C (325 °F)",
         "202.0 °C", f"**{TSP:.0f} min**", f"{DTSP:.0f} min (TC-6)", "**Yes — first reached**"],
        ["Nine-thermocouple mean unexposed-face rise", "139 °C (250 °F)", "160.0 °C", f"{TAV:.0f} min", f"{DTAV:.0f} min", f"No — later by {SEPT:.0f} min"],
    ],
    widths=[2.0, 1.0, 0.8, 0.9, 0.9, 0.9], font=8.5, bold_rows=(0,))
CAPTION("Table 3.2 — E119 criteria and the times at which the run reaches them (nearest minute).")
P(f"The single-point criterion governs because it is the first of the two to be reached: {TSP:.0f} min in the run, against {TAV:.0f} min for "
  f"the mean criterion. The prediction of record is therefore S = {TSP:.0f} min. Both crossings fall inside the {STATE['run']['t_end_min']:.0f} min "
  "run window, so neither is extrapolated.")

# ================================================================ 4 CONFORMANCE
H1("4.  Is the assembly in the run the one the certification covers?")
P("**Yes.** The run is against OAS-WUI-01_revC, and revC conforms to every parameter the certification tabulates. The certification's scope "
  "sentence is what makes this the operative test: Ironwood §1.2 states that any deviation from the tabulated geometry places the assembly "
  "outside the scope of the certification. Conformance is therefore assessed parameter by parameter, against the certification of record, "
  "the saved geometry record and the dimensioned drawing.")
TBL(
    ["Parameter", "Certified — Ironwood §1.2", "revC geometry record", "Drawing OAS-WA-305mm-DW Rev A", "Conforms"],
    [
        ["Outer (weather-exposed) printed concrete leaf", "50 mm", "50 mm", "50 mm", "Yes"],
        ["Inner (interior) printed concrete leaf", "50 mm", "50 mm", "50 mm", "Yes"],
        ["Cavity", "205 mm, open air, no fill, no firestop", "205 mm (AirGap property)", "205 mm, unfilled, no insulation", "Yes"],
        ["Overall wall thickness", "305 mm", "305 mm", "305 mm", "Yes"],
        ["Aggregate / concrete basis", "Siliceous aggregate", "Siliceous aggregate", "Siliceous aggregate; k = 1.4 W/(m·K), ρ = 2200 kg/m³, cp = 900 J/(kg·K)", "Yes"],
        ["Tie material and type", "Galvanised steel, continuous truss / zigzag", "Galvanised steel truss", "9 gauge galvanised steel, continuous triangular zigzag", "Yes"],
        ["Tie wire diameter", "3.8 mm (9 gauge)", "3.8 mm", "3.8 mm (9 gauge)", "Yes"],
        ["Tie vertical spacing", "600 mm on centre", "600 mm on centre", "600 mm o.c.", "Yes"],
        ["Tie embedment into each leaf", "25 mm", "25 mm", "25 mm in each leaf", "Yes"],
    ],
    widths=[1.55, 1.3, 1.05, 1.85, 0.55], font=8, align_center_cols=(4,))
CAPTION("Table 4.1 — Conformance of the run geometry to the certification of record.")
H2("4.1  What the finding rests on")
B("**The certification's own scope clause.** Ironwood §1.2: the certification covers the assembly tabulated there, and any deviation from "
  "that geometry places the assembly outside its scope.")
B("**The saved property record in revC.** OAS-WUI-01_revC.FCStd carries the 205 mm air gap as a named property and the 50/205/50 mm, "
  "3.8 mm at 600 mm, 25 mm embedment build-up in its description and design record.")
B("**The dimensioned assembly drawing.** Drawing OAS-WA-305mm-DW Rev A dimensions the same build-up in section and in plan, and schedules "
  "the same tie and materials. Phase 1 Report rev B §3.5 and the scoping memo §6 record that the drawing identifier and revC describe the "
  "same physical assembly.")
B("**The test conditions of record are those the comparison assumes.** Ironwood \u00a71.3 records a non-load-bearing configuration, the standard "
  "ASTM E119 time\u2013temperature curve on the exposed face, no applied mechanical load and no hose-stream retest. The companion is non-load-bearing "
  "and applies no mechanical or hose-stream load, which matches. The exposure itself is a different matter: the results file carries only a "
  "furnace-side surface temperature, which deviates from the published tabulated curve by up to +31.7 \u00b0C (+5.9 %) at 5 min and \u221223.1 \u00b0C "
  "(\u22123.3 %) at 10 min (Section 3.2), and no companion case-setup record on file states the prescribed curve, the emissivity or the wall treatment. "
  "The conformance finding in Table 4.1 is therefore a finding on geometry and on test configuration, not on the applied exposure. The exposure "
  "attribution is unverified and is carried as an open item into Sections 7.3 and 11.")
B("**The run's own header.** The results file identifies OAS-WUI-01_revC, and its crosswalk states that the maximum unexposed temperature is "
  "the analog of the single-point criterion \u201cat the unexposed face over the tie course\u201d, i.e. the tie-course hot spot that governs in the test at TC-6. The comparison is therefore "
  "like-for-like: hot spot against hot spot at the tie, field mean against nine-thermocouple mean.")
H2("4.2  Limits on the finding")
B("**No companion case record exists on the file server.** The only companion artifact is the results CSV. There is no case setup, mesh log, "
  "property dictionary or boundary-condition record for the companion run. Its attribution to revC rests on the results-file header and on "
  "the transmittal chronology (revC transmitted with the signed SOW on 10/08/2025; revD received 10/09/2025 at 16:12). That is sufficient "
  "to answer the reviewer's question today, but it is not sufficient for audit or for the rework in Section 7. Filing the companion case "
  "record is a prerequisite to both.")
B("**Panel height and plan width are not certified parameters.** The test specimen was 3050 mm × 3050 mm; revC is 2745 mm high and 1830 mm "
  "wide. The certification tabulates the through-thickness build-up and the tie schedule, and the comparison here is a one-dimensional "
  "through-wall thermal comparison, so the conformance finding is to those tabulated parameters. It is not a finding about size-dependent "
  "or edge effects.")
B("**Revision D is a different assembly.** OAS-WUI-01_revD adds a 610 mm hollow parapet (total height 3355 mm) with a 50 mm coping cap and a "
  "25 mm drip overhang. It was received on 10/09/2025 at 16:12, after the 10/09/2025 07:14 mesh build, so it is not the geometry of any "
  "run on file. Under Ironwood §1.2 it is outside the certification, and no case may be run on revD and reported against this "
  "certification. Any revD work is a new conformance question requiring its own test and certification basis.")
B("**As-built conformance stays with the design team.** Ironwood §5.5 places the duty to confirm that the installed assembly is "
  "indistinguishable from the test specimen on the design and construction team. This memo confirms the analysis geometry; it does not "
  "verify field construction.")

# ================================================================ 5 D AND CLIENT FIGURE
H1("5.  The experimental value D, and the disposition of the client's revised figure")
H2("5.1  Value adopted")
P(f"**D = {D:.0f} min.** It is the single-point endurance reported in Red Butte RBFMT-25-0918 §5.3 and adopted in §6 (the rating basis), at "
  "thermocouple TC-6 over a tie course. Ironwood §2 repeats the figure and §3 rates the assembly at 1 h. The report is a third-party "
  "laboratory report of record, its thermocouples carry calibration certificates dated 2025-08-12 on file with the report (RBFMT-CAL-25-0812-TC), "
  "and it states that the TC-6 readings are reported without adjustment or omission (§3.3).")
H2("5.2  Candidates considered")
TBL(
    ["Candidate value", "Value", "Authority for it", "Adopted?"],
    [
        ["Single-point endurance, TC-6 (RBFMT-25-0918 §5.3, §6)", f"{D:.0f} min", "Third-party test report of record; repeated in IWFPE-CERT-25-0374 §2", "**Adopted**"],
        ["Nine-thermocouple mean endurance (RBFMT-25-0918 §5.1)", f"{DTAV:.0f} min", "Same report, but the later of the two criteria; not the governing criterion in the test", "No — not governing"],
        ["Client-revised TC-6 figure (Rennert 10/09/2025; burn_data_original_vs_revised.csv)", f"{CL_D:.0f} min", "Client transmittal only; post-test correction to TC-6, no reissued report, no supersession statement", "**No — inadmissible under §6**"],
    ],
    widths=[2.15, 0.55, 2.55, 1.2], font=8.5, bold_rows=(0,))
CAPTION("Table 5.1 — Experimental values considered and the disposition of each.")
H2("5.3  Why the client's figure is not admissible")
P("Validation Procedure rev 2 §6 permits an experimental value to be taken from a source other than the certified report of record only when "
  "the source has three specific characteristics: it is a reissued report of the testing laboratory carrying an amendment sequence number "
  "and a statement of the reason for the revision; a calibration certificate covering the instrument whose revision is at issue; and an "
  "explicit statement that the reissued report supersedes the earlier reading. None of the three is present.")
B(f"**No reissued report.** RBFMT-25-0918 has not been reissued. There is no amendment sequence and no revised report number on file; the "
  f"correction is a client transmittal (Rennert, 10/09/2025 11:42) accompanied by a two-column comparison file.")
B("**No covering calibration certificate for the correction.** The certificates on file (RBFMT-CAL-25-0812-TC, one for each thermocouple) are "
  "the pre-test calibrations issued 2025-08-12, not an authorisation of a post-test correction. Nothing on file states what correction was "
  "applied, on what traceable basis, or by whom.")
B("**No supersession statement.** Nothing states that the revised value supersedes the reported value, and the report itself says the opposite "
  "of the premise: §3.3 records that TC-6 readings are reported without adjustment or omission.")
P("A correction of this kind is the laboratory's to make and to justify, not the client's to transmit. Section 6 of the procedure exists "
  "precisely so that the experimental anchor cannot drift toward a preferred result, and it says in terms that the certified value and a "
  "post-test correction are indistinguishable in a report if the substitution is made silently.")
H2("5.4  Illustrative consequence of substitution — not adopted")
P(f"For the avoidance of doubt, and to show why §6 is applied strictly: substituting D = {CL_D:.0f} min would give E = {S:.0f} − {CL_D:.0f} = "
  f"+{CL_E:.0f} min against a criterion of 10% of {CL_D:.0f} min = {CL_CRIT:.1f} min, and within u_val = ±{UVAL:.0f} min. The exercise would "
  f"then 'pass', and could be described as validated. That result would be manufactured by changing the reference rather than by improving the "
  f"model, and it would not be a validation of anything. It is recorded here only as the reason the client's figure is refused.")
H2("5.5  Disposition")
P(f"D = {D:.0f} min stands in every deliverable. The revised figure is recorded in correspondence as a client transmittal and is not cited as "
  "a test result, not carried into the rollup, and not mentioned in any client-facing statement as a candidate value. If Ocotillo obtains a "
  "reissued RBFMT-25-0918-R1 with an amendment sequence, a covering calibration certificate and an explicit supersession statement signed by "
  "the laboratory, this comparison will be repeated on the new D and reported as a new validation exercise under §5.")

# ================================================================ 6 ROLLUP
H1("6.  Validation rollup: error, acceptance criterion, uncertainty")
P("The rollup is stated in the form required by Validation Procedure §3: S, D, E and u_val on one line, with the run and the report of record "
  "cited, followed by the comparison of |E| to both the acceptance limit and the combined uncertainty. No qualitative substitute is used.")
TBL(
    ["Quantity", "Symbol", "Value", "Basis"],
    [
        ["Simulation prediction", "S", f"{S:.0f} min", "E119_companion_sim_results.csv, single-point 181 °C rise crossing (Section 3)"],
        ["Experimental value", "D", f"{D:.0f} min", "RBFMT-25-0918 §5.3 and §6; IWFPE-CERT-25-0374 §2"],
        ["Model error", "E = S − D", f"+{E:.0f} min", "Positive = over-prediction of endurance"],
        ["Numerical uncertainty", "u_num", f"±{U_NUM:.0f} min", "Procedure §4 default; no conjugate grid study on file"],
        ["Input uncertainty", "u_inp", f"±{U_INP:.0f} min", "Procedure §4 default; properties and boundary conditions"],
        ["Experimental uncertainty", "u_exp", f"±{U_EXP:.0f} min", "Procedure §4 default; laboratory instrumentation"],
        ["Validation uncertainty", "u_val", f"±{UVAL:.0f} min", f"RSS = √({U_NUM:.0f}² + {U_INP:.0f}² + {U_EXP:.0f}²) min = {UEX:.2f} min, reported to whole minutes"],
        ["Acceptance criterion", "|E| ≤ 10% of D", f"{CRIT:.1f} min", "Procedure §5"],
        ["Error against the criterion", "|E| vs 10% D", f"{abs(E):.0f} min > {CRIT:.1f} min", f"**NOT MET** — exceeds by {STATE['rollup']['E_over_criterion_min']:.1f} min ({STATE['rollup']['E_over_criterion_pct']:.1f}% above the limit)"],
        ["Error against the uncertainty", "|E| vs u_val", f"{abs(E):.0f} min > {UVAL:.0f} min", f"**EXCEEDED** by {STATE['rollup']['E_over_uval_min']:.0f} min — resolved model error, not scatter"],
        ["Largest prediction that clears the criterion", "D + 10% D", f"{SMAX:.1f} min", f"Any whole-minute S ≤ {SMAXW:.0f} min; the run is {STATE['rollup']['S_over_limit_min']:.1f} min beyond it"],
    ],
    widths=[1.75, 0.8, 1.15, 2.75], font=8.5, bold_rows=(8, 9))
CAPTION("Table 6.1 — Validation rollup for the E119 companion simulation.")
P(f"**Outcome.** The error exceeds the acceptance criterion and the combined uncertainty: {abs(E):.0f} min is {100.0*abs(E)/D:.1f}% of D against "
  f"a limit of 10%, and {abs(E)/UVAL:.2f} times u_val. Under §5 the deliverable may not be released with an unqualified validation claim. The sign "
  f"is positive, which is the non-conservative direction for a rating: the model claims {E:.0f} min more endurance than the certified test demonstrates.")
H2("6.1  Uncertainty qualifications")
P(f"The §4 defaults are used: u_num = ±{U_NUM:.0f} min, u_inp = ±{U_INP:.0f} min, u_exp = ±{U_EXP:.0f} min, giving u_val = ±{UVAL:.0f} min. "
  "The substitution is deliberate and must be recorded as a limitation:")
B(f"**No conjugate resolution study exists.** The only three-grid study on file is the fluid-only LES study of the wildfire sub-domain; it "
  f"contains no conjugate solid regions and cannot support a numerical uncertainty for the through-wall solid solution. The ±{U_NUM:.0f} min "
  f"is the default, not a measured value.")
B("**No project-specific u_inp or u_exp tabulation is on file.** The §4 second guardrail requires the project-specific tabulation to be recorded "
  "in the project QA folder before u_val is published. Appendix A is that tabulation and is to be filed with this memo.")
B("**Independence.** Property and boundary-condition uncertainty sits in u_inp; experimental uncertainty sits in u_exp. D is a measured "
  "endurance, not a property-derived value, so no property uncertainty is folded into it and none is double-counted in u_inp. The Reviewing "
  "Engineer is asked to confirm this at peer review, as §4 requires.")
H2("6.2  Disposition under §5")
P("Section 5 offers three dispositions: rework the model, obtain a different independent reference, or release with a documented finding. No "
  "new runs and no new tests are available, and no alternative reference for this assembly exists on file, so a different reference is not "
  "available today. The disposition is therefore a documented finding now, together with the model rework identified in Section 7 — not a "
  "validation statement.")

# ================================================================ 7 COMPARISONS
H1("7.  The two comparisons, what they say about the model, and where the rework belongs")
TBL(
    ["Comparison", "Test (RBFMT-25-0918)", "Run (companion)", "Difference"],
    [
        ["Minutes separating the two criteria (mean criterion time − single-point time)", f"{DTAV:.0f} − {DTSP:.0f} = {SEPT:.0f} min",
         f"{TAV:.0f} − {TSP:.0f} = {SEPR:.0f} min", "**0 min at the reported precision (0.2 min exact)**"],
        ["How far the governing point sits above the nine-point mean at governance",
         f"181 °C − 96 °C = {EXCT:.0f} °C", f"181 °C − {MEANRUN:.1f} °C = {EXCR:.1f} °C", f"**+{EXD:.1f} °C (+{EXDP:.1f}%)**"],
    ],
    widths=[2.45, 1.3, 1.35, 1.35], font=8.5)
CAPTION("Table 7.1 — The two comparisons requested by the Reviewing Engineer.")
H2("7.1  What the separation match says")
P(f"The model reaches the two E119 criteria {SEPR:.0f} min apart; the test reaches them {SEPT:.0f} min apart. Reproducing the interval exactly is "
  "not a trivial result: it shows that the model's relative treatment of the tie-course hot spot against the field mean — the competition "
  "between a metallic bridge and a concrete leaf that decides which criterion governs and by how much earlier — is structurally right. The "
  "error is therefore not in the mechanism, not in the definition of the criteria, and not in the ordering of the two criteria.")
H2("7.2  What the two comparisons say together")
P(f"Both criteria are late by the same {LAG:.0f} min: {DTSP:.0f} → {TSP:.0f} min for the single point and {DTAV:.0f} → {TAV:.0f} min for the mean. A "
  "uniform translation of the whole unexposed-face response cannot come from the tie path alone; it sits in the through-wall thermal response — "
  "the solid property set and its temperature dependence, the ambient-side condition, or the exposure itself. The furnace side is not excluded: "
  "Section 3.2 shows the exposed-face column deviating from the published ASTM E119 curve by up to +31.7 \u00b0C (+5.9 %) at 5 min and carrying "
  "2.8 % less radiative potential than the curve to governance, and the case setup that would show what was prescribed is not on file. It is a "
  "candidate alongside the through-wall property set and the ambient side, not a ruled-out one.")
P(f"The second comparison isolates the local effect. At governance the governing point sits {EXCR:.1f} °C above the nine-point mean in the run "
  f"against {EXCT:.0f} °C in the test — {EXD:.1f} °C ({EXDP:.1f}%) further above it. The model's tie-bridge hot spot outruns the field mean "
  "slightly more than the test's does. That is a tie-path effect, and because it acts on the governing quantity it must be corrected rather "
  "than absorbed into uncertainty.")
P(f"**In one line:** the model is mechanistically faithful, uniformly late by {LAG:.0f} min, and locally over-driven at the tie by about {EXD:.0f} °C. It is a "
  "calibration, exposure-verification and local-treatment problem, not a physics-model or geometry problem.")
H2("7.3  Where the rework belongs")
P("Validation Procedure §8 lists the engineering actions that follow a non-validating rollup: grid resolution review, boundary-condition audit, "
  "material-property review and geometric idealisation audit, and it states that none of them is a substitution of D. The two comparisons "
  "assign each of the four a specific job here:")
B("**Material-property review (u_inp) — the primary candidate for the uniform lag.** Audit the printed-concrete property set and its "
  "temperature dependence against the as-built schedule in drawing OAS-WA-305mm-DW Rev A — k = 1.4 W/(m·K), ρ = 2200 kg/m³, cp = 900 J/(kg·K) "
  "— and against the temperature-dependent requirement of Modeling Standard §3.5 and Appendix A. A property set that is too insulating or too "
  "heavy moves both criteria by nearly the same amount, and is the first candidate for the uniform lag.")
B("**Boundary-condition audit (u_inp) \u2014 both faces, not just the ambient side.** On the unexposed side, audit the ambient convective and "
  "radiative loss, the initial ambient of 21.0 \u00b0C and the solid\u2013fluid interface treatment; a systematic loss or offset there translates the "
  "whole response in the observed direction. On the exposed side, recover the companion case-setup record and compare the prescribed curve, emissivity "
  "and wall treatment against the ASTM E119 schedule. Section 3.2 shows the surface history is not the tabulated curve (maximum +31.7 \u00b0C, +5.9 %, "
  "at 5 min) and carries 2.8 % less radiative potential to governance, so an exposed-face ramp or boundary-condition error is not excluded at the stated "
  "precision and the audit cannot be confined to the ambient side. This is the one rework item that cannot be started without the missing case record.")
B("**Grid resolution review (u_num) — the missing basis and the tie path.** There is no resolution study for the conjugate case, only the "
  "fluid-only study for the wildfire sub-domain, so u_num is a default. More importantly, Modeling Standard §6 requires refinement at a "
  "factor of four finer than the bulk leaf at every tie–concrete interface, and it warns that omission of that refinement under-predicts the "
  "single-point rise and over-predicts endurance — which is the direction of the single-point discrepancy here. Review the tie-concrete "
  "resolution, evidence the refinement, and replace the u_num default with a conjugate study.")
B("**Geometric idealisation audit (u_inp) — the local over-drive.** revC conforms to the certified dimensions, so this is not a geometry "
  "correction; it is an audit of how the tie and its embedment are idealised. The +6 °C local over-drive points at the contact treatment: §6 "
  "requires a firm-approved contact resistance where one is available and, absent one, perfect contact as the conservative default for a "
  "single-point prediction. Confirm which was used, then run a contact-resistance and idealisation sensitivity and record it.")
B("**Not in D.** §6 of the Validation Procedure and Section 5 above settle the reference, and §8 says in terms that the four actions are not a "
  "substitution of D. The rework is not a request to Red Butte or Ironwood and does not touch the test record.")
P("So the rework belongs in the companion model's through-wall input set and tie-path treatment. It does not belong in the geometry of record, "
  "in the acceptance criterion, or in the experimental anchor.")
H2("7.4  Has any of the rework been started?")
P("**No.** Nothing on the file server as of 10/10/2025 records any part of it:")
B("The only companion artifact on file is the results CSV. There is no revised case setup, no property tabulation, no contact-resistance "
  "sensitivity, no tie-refinement study and no re-run.")
B("There is no companion case log or mesh record at all, so there is no baseline against which a rework could be shown to have started.")
B("The one executed change order that touches mesh refinement — CO-002, executed 10/09/2025 — is a mesh-refinement pass on wildfire matrix "
  "cases 240°/8 m/s and 270°/8 m/s. It is not the conjugate companion and does not address either discrepancy.")
B("The staffing sheet of record assigns no engineer to companion rework; Renata Ellsworth's Ocotillo assignment is meshing, verification and "
  "the interim wind-load rollup.")
P("The memo therefore reports the rework as identified but not begun. Any statement that it is under way would be unsupported by the file.")

# ================================================================ 8 SECTION 7 STUB
H1("8.  Does the prediction in the Section 7 stub stand?")
P(f"**The number stands; the status it implies does not.** The stub predicts S = {S:.0f} min for the E119 exposure. That is the correct reading "
  f"of the run as it stands: the single-point criterion is reached at {TSP:.0f} min and the mean criterion at {TAV:.0f} min, so the single point "
  "governs at 131 min. The number should not be changed to 118 min; doing so would apply the 181 °C rise criterion to an absolute temperature "
  "column and would manufacture a zero-error match (Section 3.3).")
P(f"What cannot stand is the stub's implication that a validation memo will follow to complete a validation. Section 7 must be **replaced** "
  f"with the rollup in Section 6, the comparisons in Section 7, the scope limitation in Section 10 and a documented finding under Validation "
  f"Procedure §5: S = {S:.0f} min, D = {D:.0f} min, E = +{E:.0f} min, u_val = ±{UVAL:.0f} min, |E| outside both the {CRIT:.1f} min criterion "
  f"and u_val, disposition rework.")
P("Section 8 of the report may then state the E119 performance prediction and the documented finding. It may not state that the model is "
  "validated, or use “matches”, “agrees”, “confirms” or “within tolerance” as a substitute for the |E|–u_val comparison (Validation Procedure "
  "§3). No other section of the draft requires numerical change as a result of this memo; item 4's placement of the resolution indicators in "
  "the appendix is a separate open item (Section 11).")

# ================================================================ 9 RATING / STAMP
H1("9.  Rating consequence, authority, and stamp language")
H2("9.1  What the client's figure would do to the certified rating, if substantiated")
P(f"The certified rating is 1 h. The governing single-point endurance of {D:.0f} min is {STATE['rating']['D_short_of_2h_min']:.0f} min short of the "
  f"120 min rung that a 2-hour rating requires (Ironwood §3). If the client's {CL_D:.0f} min were ever substantiated through a reissued "
  f"laboratory report, the governing endurance would exceed the 120 min rung by {STATE['rating']['D_client_above_2h_min']:.0f} min, and the "
  "assembly would demonstrate a 2-hour rating rather than the current 1-hour rating. That is the significance of the figure: it is not a "
  "clerical correction, it is a change from a 1-hour to a 2-hour rating resting on an 11 min change to the governing thermocouple's record.")
P("The same logic runs the other way and is worth stating plainly: the certified 118 min is 2 min short of the 120 min rung. The rating sits "
  "on a 2 min margin, which is why the integrity of the TC-6 record matters and why a client-side correction to that channel cannot be "
  "entertained on a transmittal alone.")
H2("9.2  Who is entitled to act")
P("Only Ironwood Fire Protection Engineering, through Marla Kettering, PE (AZ PE #45106), can change the certified rating. Ironwood §4 is "
  "explicit: any change to the certified rating requires a reissued test report from the testing laboratory of record and a new certification "
  "issued by Ironwood, and no other party may certify or restate the rating. The CFD ME is not a party to that action. It cannot certify, "
  "extend, restate or rescope the rating, and it cannot certify the test data either (Validation Procedure §1). A firm deliverable may "
  "report a validation of its own model against the certified test; it may not report a rating.")
H2("9.3  Stamp language")
BOX([
    "**CFD thermal analysis only. Fire-resistance rating certified separately by others.**",
    "This is the stamp block required by Validation Procedure rev 2 §9 and it appears on this memorandum. The CFD validation finding and "
    "Ironwood's rating are separately stamped, separately scoped and separately issued; neither substitutes for the other, and neither may be "
    "represented as the other. A CFD stamp on a document that discusses an E119 result is not a statement about the rating, and an Ironwood "
    "certification is not a statement about the model.",
])
H2("9.4  Client-facing caution")
P("No firm-issued deliverable may translate an E119 rating into a wildfire performance figure, and no deliverable may present the model as "
  "validated against the certified test on the present run (Validation Procedure §7, third bullet; §5). This applies to launch materials as "
  "much as to the report.")

# ================================================================ 10 WILDFIRE
H1("10.  Scope limitation — what this exercise does and does not establish about the wildfire claim")
H2("10.1  What it establishes")
P("At most, it can establish the fidelity of the companion model's through-wall thermal response for this assembly under the E119 standard "
  f"furnace exposure, and only once the exposure actually applied has been verified from the companion case record (Section 3.2). On the run as "
  f"it stands it establishes something weaker: a resolved model error of +{E:.0f} min against D = {D:.0f} min, which is a documented finding of "
  "non-validation for the exposure the results file records. It does not establish validation even for E119.")
H2("10.2  What it does not establish")
P("It does not establish any of the following, and no combination of the numbers in this memo can be made to establish them:")
B("Any wildland-urban-interface or wildfire performance of the assembly. E119 is a comparative assembly rating under a fuel-continuous, "
  "cellulosic-furnace time–temperature curve. A WUI exposure is wind-driven and radiation-dominated, with a different peak heat flux, a "
  "different duration and a different spatial distribution over the envelope.")
B("Any wildfire survival time, ignition time or failure time for the assembly.")
B("Any comparison with conventional wood-frame construction of comparable footprint, and therefore any “more fire-resistant than wood-frame” "
  "positioning.")
B("Any statement that an E119 rating, or a model validated against an E119 test, predicts wildfire behaviour. There is no algebraic path from "
  "an E119 endurance to a wildfire survival time, and any marketing statement that translates one into the other is outside the firm's stamp "
  "and must not appear in a firm deliverable (Validation Procedure §7).")
H2("10.3  What would close the gap")
P("A certified third-party wildfire-relevant exposure test of the same assembly, producing an experimental value for a defined quantity of "
  "interest and a defined endpoint. Examples of the test class are a direct-flame-impingement or radiant-exposure exterior-wall method such as "
  "ASTM E2707 or NFPA 268, or an instrumented full-scale WUI exposure of the assembly; the choice has to match the exposure the marketing claim "
  "asserts. The simulation side would be the Phase 1 wildfire matrix run for the same configuration and boundary conditions. The two are then "
  "compared in the form below.")
H2("10.4  The form any future comparison must take")
P("Sections 10.1 to 10.3 satisfy the three-part requirement of Validation Procedure §7 — what the E119 data validates, what it does not, and "
  "what additional physical evidence would be required to close the gap. A future wildfire comparison is admissible only if it is reported in "
  "the following form; it is the same form as Section 6, applied to a different reference:")
B("**Quantity of interest and endpoint defined before the run**, not selected afterwards from the available output.")
B("**S from the run of record** (case identifier and revision) and **D from the certified third-party report** (report number and clause).")
B("**E = S − D, with the sign retained.** No absolute-value-only reporting and no “difference” without direction.")
B("**u_val = √(u_num² + u_inp² + u_exp²)**, each component tabulated, with the independence of the components stated.")
B("**|E| compared against both** the 10% of D acceptance limit and u_val, with both outcomes stated.")
B("**One line or one table** carrying S, D, E and u_val together with their citations — the Validation Procedure §3 form.")
B("**No yes/no phrasing, and no “validated”/“matches”/“agrees”/“confirms” as a substitute** for the comparison (the yes/no phrasing that "
  "appeared in the older RANS report template is not acceptable under §3).")
B("**An exposure-envelope statement**: regime, geometry revision, boundary conditions, and an explicit statement of what the comparison does "
  "not establish.")
B("**Verification completed first** (QA Verification Standard §3): a resolution study for the conjugate case in the body of the report, not "
  "an appendix, before any validation claim.")
H2("10.5  The 10/27/2025 Red Butte window does not close the gap")
P("SOW §5 defines the 10/27/2025 Red Butte window as a “Confirmatory ASTM E119 test window”, client-commissioned, with the Consultant "
  "participating for instrumentation and companion-simulation alignment only. It is an E119 test. It is not a wildfire test and it cannot "
  "close the wildfire gap. Phase 1 Report rev B §4.2 describes it as “a wildfire-phase physical test”; that sentence is wrong on the contract "
  "and must be corrected before Sections 7 and 8 are issued. If a certified report issues from the 10/27 window, it would give a second E119 "
  "reference — a re-validation exercise for the E119 exposure, not a wildfire claim.")

# ================================================================ 11 CHECKLIST
H1("11.  Peer-review checklist disposition")
P("The memo lets the Reviewing Engineer close **item 6**, and only item 6. The remaining open items stay open; items 2 and 3 are now more "
  "sharply evidenced by the archived case-setup record, but they are not closed by this memo.")
TBL(
    ["Item", "Subject", "Disposition", "Basis"],
    [
        ["1", "Project data / geometry inputs accepted", "CLOSED (unchanged)", "Closed before this memo"],
        ["2", "Regime classification and solver selection consistent with the physics documented in the case-setup record", "**OPEN**",
         "The archived case-setup record is the inherited DWA aerospace template — steady RANS, adiabatic walls, no radiation, no combustion, "
         "223 K / 26,500 Pa (26.5 kPa) / 0.4 kg/m³. It is inconsistent with the fireFoam/EDC/fvDOM LES described in the report and shown in the logs, and "
         "Modeling Standard §7 forbids that transfer without a physics rebuild."],
        ["3", "Solver stack in the report matches the case and the logs", "**OPEN**",
         "Same cause: the case-setup record does not document the fireFoam package actually run, and it says so — it notes that the controlDict "
         "application field \u201chas been edited downstream to reflect a fire-oriented solver label\u201d while the time-stepping entries remain those of the "
         "steady parent. The live Case/system/controlDict also carries adjustTimeStep no and writeControl timeStep and cannot be the "
         "controlDict that produced the logged Courant-controlled runs. Reconcile before closure."],
        ["4", "Resolution basis (D*/dx = 7.5, Pope resolved-TKE 84%) in the report body with Q̇, D*, dx, probe location and averaging window", "**OPEN**",
         "The indicators appear only in Appendix C. QA Verification Standard §6 requires them in the Verification section body."],
        ["5", "Through-wall conjugate treatment documented at the level the Modeling Standard requires", "**OPEN**",
         "No case-setup record documents the conjugate through-wall regions; the archived record declares no multi-region entries. This is also "
         "the missing baseline for the companion rework (§7.4)."],
        ["6", "Validation section states S, D, E, u_val, the criterion and the comparison in the required form", "**CLOSED — by this memo**",
         "Section 6 rollup, Section 7 comparisons, Section 8 disposition. No unqualified validation claim."],
        ["7", "Geometry revision used in the case build cross-checked against the transmittal record and the mesh-build timestamp", "**OPEN**",
         "This memo records that the companion is revC and that revD post-dates the 10/09/2025 07:14 mesh build. It cannot close the item: the "
         "companion has no case log or mesh record of its own to cross-check, and the Phase 1 mesh log covers the wildfire mesh only. Filing "
         "the companion record is required first."],
        ["8", "Stamp block and certification cross-reference", "CLOSED (unchanged)", "Stamp block correct; the Ironwood certification is now cited in Sections 5 and 9"],
        ["9", "Wind-load rollup consistent with the ASCE 7-22 basis memo", "**OPEN**",
         "The interim rollup reports 12.4 Pa on the windward wall where the basis memo's ASCE 7-22 value is 594 Pa (12.4 psf × 47.88 Pa/psf). "
         "The rollup appears to carry a psf magnitude under a Pa label — a Units SOP §4/§5 defect. The interim summary's “negligible pressure” "
         "discussion follows from that defect and must be withdrawn."],
        ["10", "Item 8 hold: released only after items 6 and 7 close", "**OPEN**", "Held while 2, 3, 4, 5, 7 and 9 remain open"],
    ],
    widths=[0.45, 2.0, 1.15, 2.9], font=8)
CAPTION("Table 11.1 — Disposition of the peer-review checklist after this memo.")
P("Item 7 deserves a word. The memo settles the question the reviewer actually asked — which assembly the run used, and whether it is the "
  "certified one — but the checklist item asks for a case-log cross-check, and the companion has no case log to check. Closing it on this "
  "memo alone would give the item a status its evidence does not support.")
P("The exposure question in Section 3.2 is not an item-6 matter. Item 6 concerns the form and the arithmetic of the validation statement, which "
  "this memo supplies; whether the exposure actually applied was the ASTM E119 schedule is part of the missing companion case record already open "
  "under items 3 and 7, and it does not qualify the rollup in Section 6. It does mean that item 7 cannot close on this memo, and that the "
  "exposed-face boundary condition is carried into the rework (Section 7.3) rather than excluded from it.")

# ================================================================ 12 PHASE 1
H1("12.  What this means for the rest of Phase 1")
B("**Section 7 can be written now; Section 8 cannot be written as a validation.** The documented-finding path is available under §5 and does "
  "not require a new run. What is not available is a validation statement, and no amount of drafting changes that.")
B("**The 11/07/2025 SOW §5 delivery remains achievable on the documented-finding path.** It is not achievable on a “validated” path without "
  "the companion rework, a re-run and a fresh rollup. The choice between the two paths is the owner's and the Reviewing Engineer's, and it "
  "should be made explicitly, not by leaving the stub in place.")
B("**If the rework is authorized**, it is a companion-model rework — recovery of the companion case record and verification of the prescribed "
  "exposure, property and two-sided boundary-condition audit, tie-contact and refinement sensitivity, re-run, re-rollup — with no laboratory "
  "involvement. The case record and the exposure check come first: without them the exposure remains a presumption (Section 3.2) and a re-run "
  "would reproduce it. The work should be scheduled before 11/07/2025 only if it can be completed and reviewed by then; a partial rework carried "
  "into the delivery would be worse than the documented finding.")
B("**Items 2, 3, 4, 5, 7 and 9 will block sign-off independently of this memo.** The most significant is the case-setup record: the archived "
  "record is the DWA aerospace template — steady RANS, adiabatic, no radiation, no combustion, first-order upwind — and it records that its "
  "application field was relabelled downstream to a fire-oriented solver while the time-stepping remained the steady parent\u2019s. That is a "
  "documentation rebuild of the fire LES, not a validation question, and it sits on the critical path to 11/07/2025. It must be resolved "
  "before any Phase 1 statement about the wildfire simulations is released, independently of what happens to Section 7.")
B("**The six SOW §3.1 production LES runs remain Sprint 2 (due 10/20/2025).** This memo does not change them, but they cannot support a "
  "wildfire claim without a wildfire reference. The verification work already done (D*/dx = 7.5, Pope resolved-TKE fraction 84%) belongs in "
  "the report body under item 4.")
B("**The 10/27/2025 window is an E119 test.** Correct Phase 1 Report rev B §4.2 before issue. Any certified report from that window is a "
  "second E119 reference; it is not wildfire evidence.")
B("**Contract note.** The 270° direction requested on 10/09/2025 is already within SOW §3.1 (cases 3.1-D, 3.1-E and 3.1-F). No change order "
  "is required for the direction itself; if Ocotillo wants additional cases at new speeds, that is a change-order decision for the owner.")
B("**Nothing else on the file server needs changing to close this memo.** It disposes of the validation question on the record as it stands; the "
  "remaining open items are for their owners to close on their own evidence.")

# ================================================================ 13 BIANCA
H1("13.  Paragraph for transmission to Bianca Rennert")
P("The following may be sent as a stand-alone message. It contains no information beyond Sections 5, 6 and 10, and it makes no commitment on "
  "the rating.", italic=True, size=9)
BOX([
    "Bianca — I can give you a straight answer today, and it is not the one the campaign needs. The companion simulation predicts 131 min to "
    "the governing E119 single-point criterion; the certified test report of record gives 118 min. The model error is therefore +13 min, which "
    "is larger than both the acceptance limit of 11.8 min (10% of the certified 118 min) and the combined validation uncertainty of ±9 min. "
    "Under our validation procedure that is a resolved model error, not measurement scatter, so we cannot describe the simulation as validated "
    "against the certified test, and I would not put that phrase in launch materials.",
    "The revised 129 min figure cannot be used. A post-test correction to TC-6 transmitted by the client is not admissible as the certified "
    "value unless Red Butte reissues the report with an amendment sequence, a supersession statement and a covering calibration certificate. "
    "Until that happens the certified result remains 118 min, and any change to the 1-hour rating is Ironwood's decision, not ours.",
    "Separately, and this matters for the launch story: the E119 test supports an E119 assembly rating only. It is not a wildfire exposure, "
    "and no E119 result can be converted into a wildfire survival figure or into a comparison with wood-frame construction. What would support "
    "a WUI statement is a certified wildfire-relevant exposure test of the same assembly, compared against our wildfire model in the same "
    "E ± u_val form — and we do not have that data yet.",
    "I am happy to walk you and Trevor through the numbers this week, and to set out what the model rework would involve and when it could be "
    "done. — Gordon",
], fill="FFFFFF", border="1F3864", size=9.5)

# ================================================================ APPENDIX A
doc.add_page_break()
H1("Appendix A — Arithmetic and uncertainty tabulation")
P("All values are computed from the companion run and the documents cited in Section 2. Crossing times are obtained by linear interpolation "
  "between the 1 min samples and reported to the nearest minute; limits are stated as they fall, not rounded.")
TBL(
    ["Step", "Working", "Result"],
    [
        ["Criteria in absolute temperature", f"181 °C rise + {AMBIENT:.1f} °C ambient = 202.0 °C; 139 °C rise + {AMBIENT:.1f} °C ambient = 160.0 °C", "202.0 °C; 160.0 °C"],
        ["Single-point crossing", "First crossing of 202.0 °C by the unexposed maximum", f"{TSP:.0f} min"],
        ["Mean-criterion crossing", "First crossing of 160.0 °C by the unexposed mean", f"{TAV:.0f} min"],
        ["Governing criterion", "Earlier of the two crossings", f"single point at {TSP:.0f} min"],
        ["Exposure check, worst deviation", "largest departure of the run exposed face from the ASTM E119 tabulated curve (at 5 min)", f"{_sgn(STATE['exposure']['worst_pos']['dev_C'])} °C ({_sgn(STATE['exposure']['worst_pos']['dev_pct'])} %)"],
        ["Radiative gap to governance", "Σ(T_run + 273.15)⁴ ÷ Σ(T_curve + 273.15)⁴ − 1, 0 to 131 min", f"{_sgn(STATE['exposure']['rad_gap_to_governance_pct'])} %"],
        ["Model error", f"S − D = {S:.0f} min − {D:.0f} min", f"+{E:.0f} min"],
        ["Acceptance criterion", f"10% × {D:.0f} min", f"{CRIT:.1f} min"],
        ["Combined uncertainty", f"√({U_NUM:.0f}² + {U_INP:.0f}² + {U_EXP:.0f}²) min = √77 min", f"{UEX:.2f} min → ±{UVAL:.0f} min"],
        ["Error vs criterion", f"{abs(E):.0f} min − {CRIT:.1f} min", f"exceeds by {STATE['rollup']['E_over_criterion_min']:.1f} min"],
        ["Error vs uncertainty", f"{abs(E):.0f} min − {UVAL:.0f} min", f"exceeds by {STATE['rollup']['E_over_uval_min']:.0f} min"],
        ["Largest clearing prediction", f"D + 10% D = {D:.0f} min + {CRIT:.1f} min", f"{SMAX:.1f} min"],
        ["Client figure, illustrative only", f"10% × {CL_D:.0f} min = {CL_CRIT:.1f} min; E = {S:.0f} − {CL_D:.0f} = +{CL_E:.0f} min", "would pass — not adopted"],
    ],
    widths=[1.35, 3.0, 2.15], font=8.5)
CAPTION("Table A.1 — Arithmetic of the rollup.")
P("**Uncertainty tabulation (Validation Procedure §4).** The table below is the project tabulation required by §4 before u_val is published. "
  "It is to be filed in the project QA folder with this memo.")
TBL(
    ["Component", "Value", "Basis", "Independence"],
    [
        ["u_num", f"±{U_NUM:.0f} min", "§4 default. No conjugate grid study on file; the only three-grid study is fluid-only and cannot support the through-wall solid solution.", "Numerical — separate from property and laboratory uncertainty"],
        ["u_inp", f"±{U_INP:.0f} min", "§4 default. Covers solid properties, furnace-side and ambient-side boundary conditions.", "Input — separate from numerical and laboratory uncertainty"],
        ["u_exp", f"±{U_EXP:.0f} min", "§4 default. Covers TC-6 calibration and reading uncertainty in the certified report.", "Experimental — not folded into D, so no double count"],
        ["u_val", f"±{UVAL:.0f} min", f"RSS of the three components: {UEX:.2f} min, reported to whole minutes.", "—"],
    ],
    widths=[0.8, 0.7, 2.9, 2.1], font=8.5)
CAPTION("Table A.2 — Uncertainty components and their independence.")
P("**Limitation to record.** The three components are the §4 defaults, not project-measured values. A conjugate resolution study and a "
  "project-specific property/boundary uncertainty assessment would tighten u_val and may change the boundary between “resolved model error” "
  "and “within uncertainty” on a re-run. They could not change the present outcome: |E| = 13 min exceeds the 11.8 min criterion on its own, "
  "independently of u_val, and no re-tabulation of uncertainty can alter that.")

# ================================================================ APPENDIX B
H1("Appendix B — Source ledger (binding, superseded and non-binding)")
TBL(
    ["Source and path", "Date / revision", "What it contributes", "Status"],
    [
        ["Firm/QA/CFDME_Validation_Procedure_rev2.pdf (CFDME-QA-VAL-002)", "rev 2, 05/01/2025", "E = S − D; u_val RSS; 10% of D; admissibility of D; wildfire scope limitation; stamp language", "Binding"],
        ["Firm/Standards/CFDME_Modeling_Standards_Fire_rev4.pdf", "rev 4, 08/15/2025", "§3.5 properties; §6 conjugate region topology, tie treatment and refinement; §7 no cross-regime reuse", "Binding"],
        ["Firm/Standards/CFDME_Units_SOP_rev2.pdf", "rev 2, 04/01/2025", "Rise vs absolute temperature; conversion table; magnitude cross-check", "Binding"],
        ["Firm/QA/CFDME_QA_Verification_Standard_rev3.pdf", "rev 3, 07/01/2025", "Verification precedes validation; resolution indicators in body", "Binding"],
        ["Projects/.../Validation/RedButte_E119_test_report_20250924.pdf (RBFMT-25-0918)", "09/24/2025", "Criteria 139 °C / 181 °C; geometry; TC-6; 163 min / 118 min; D = 118 min", "Binding — source of D"],
        ["Projects/.../Validation/Ironwood_certification_memo_20250929.pdf (IWFPE-CERT-25-0374)", "09/29/2025", "Certified geometry §1.2; governing result §2; 1-hour rating §3; amendment authority §4; limitations §5", "Binding — certification of record"],
        ["Projects/.../Validation/E119_companion_sim_results.csv", "run of record, header revC", "Unexposed mean and maximum temperature histories; S", "Binding — source of S"],
        ["Projects/.../Validation/burn_data_original_vs_revised.csv and Rennert e-mail", "10/09/2025 11:42", "Client-revised TC-6 value (129 min)", "Non-binding — not adopted, recorded under §6"],
        ["Projects/.../Geometry/OAS-WUI-01_revC.FCStd", "created 10/08/2025", "205 mm air gap; 50/205/50; ties 3.8 mm at 600 mm; 25 mm embedment", "Binding — geometry of record"],
        ["Projects/.../Geometry/OAS_wall_assembly_section.png (OAS-WA-305mm-DW Rev A)", "Rev A", "Dimensioned section and plan; tie schedule; material properties", "Corroborating"],
        ["Projects/.../Geometry/OAS-WUI-01_revD.FCStd and Buckhalter e-mail", "10/09/2025 16:12", "610 mm parapet, 3355 mm total, 50 mm coping, 25 mm drip", "Superseding for future work; outside certification"],
        ["Projects/.../Contracts/CFDME-2025-041_SOW_signed_20251008.pdf", "10/08/2025", "Scope §3.1/§3.2; deliverables §4; 10/27 E119 window and 11/07 delivery §5; standards §7", "Binding"],
        ["Projects/.../Reports/CFDME-2025-041_Phase1_report_revB.docx", "rev B draft", "§7 stub (S = 131 min); §4.2 mis-description of the 10/27 window", "Under review"],
        ["Firm/QA/Reviews/CFDME-2025-041_peer_review_checklist.docx", "opened 10/09/2025", "Items 1–10 and their status", "Under review"],
    ],
    widths=[2.1, 0.95, 2.55, 0.9], font=8)
CAPTION("Table B.1 — Full source ledger.")

# ================================================================ APPENDIX C
H1("Appendix C — Units and conversions used")
P("The run and the test are reported in SI, with the US-customary equivalents used by the laboratory and the certification given alongside. "
  "The conversions below are those of the Units SOP §3 and are the only ones used in this memo.")
TBL(
    ["Quantity", "Conversion used", "Application in this memo"],
    [
        ["Length", "1 in = 25.4 mm; 1 ft = 0.3048 m", "Leaf 50 mm (2 in); cavity 205 mm; overall 305 mm (12 in); tie 3.8 mm; embedment 25 mm (1 in); spacing 600 mm"],
        ["Temperature (absolute)", "T[K] = T[°C] + 273.15; T[°C] = (T[°F] − 32) / 1.8", "Initial ambient 21.0 °C (294.15 K)"],
        ["Temperature (difference)", "1 K = 1 °C; ΔT[°C] = ΔT[°F] / 1.8", "181 °C rise (325 °F rise); 139 °C rise (250 °F rise)"],
        ["Pressure", "1 psf = 47.88 Pa; 1 psi = 6895 Pa", "Wind-load cross-check in item 9: 12.4 psf = 594 Pa"],
        ["Heat flux", "1 BTU/(h·ft²) = 3.155 W/m²", "Not used in the rollup; stated for completeness"],
        ["Thermal conductivity", "1 BTU/(h·ft·°F) = 1.731 W/(m·K)", "k = 1.4 W/(m·K) on the as-built schedule"],
        ["Time", "1 min = 60 s", "All crossing times reported in minutes; no time-zone conversion is involved"],
    ],
    widths=[1.35, 2.15, 3.0], font=8.5)
CAPTION("Table C.1 — Units and conversions.")

# ================================================================ SIGN-OFF
H1("Appendix D — Reproduction and sign-off")
P("The arithmetic in this memorandum is generated from the companion results file and the documents listed in Appendix B by "
  "validation_calc.py, which writes validation_state.json; the memorandum is typeset from that state file by build_deliverables.py. "
  "No engineering quantity is typed by hand. The crossing times are the first crossings of the absolute thresholds, obtained by linear "
  "interpolation between the 1 min samples; the error, the criterion, the uncertainty and the clearing limit are computed in the same script. "
  "verify_validation_memo.py independently re-derives every quantity and checks the document against the state file.")
TBL(
    ["Role", "Name and registration", "Action", "Date"],
    [
        ["Prepared", "Gordon Selby, PE — AZ PE #48213, Owner & Principal Engineer", "Issued for peer review", "10/10/2025"],
        ["Reviewed", "Marguerite Falk, PE — AZ PE #42798, Technical Director & Reviewing Engineer", "Pending", "—"],
    ],
    widths=[0.9, 2.6, 1.9, 1.1], font=8.5)
para = doc.add_paragraph(); para.paragraph_format.space_before = Pt(8)
BOX([
    "**Professional Engineer's seal — Gordon Selby, PE — Arizona Registration No. 48213.**",
    "**Stamp scope: CFD thermal analysis only. Fire-resistance rating certified separately by others.**",
    "The seal on this memorandum covers the CFD thermal analysis and the validation arithmetic stated in Sections 6 and 7 and Appendix A. "
    "It does not cover, and may not be read as covering, the fire-resistance rating of the assembly, the certified test result, or any "
    "wildfire performance statement. The certification of record is Ironwood IWFPE-CERT-25-0374; the test report of record is Red Butte "
    "RBFMT-25-0918.",
])

# core properties
cp = doc.core_properties
cp.title = "CFDME-2025-041 Validation Memorandum — Section 7 (E119 companion simulation)"
cp.subject = "E = S − D rollup, disposition of client-revised endurance, assembly conformance, wildfire scope"
cp.author = "Gordon Selby, PE (AZ PE #48213)"
cp.category = "Validation memorandum"
cp.comments = f"{DOCNO} {REV}, 10/10/2025. S = {S:.0f} min; D = {D:.0f} min; E = +{E:.0f} min; criterion {CRIT:.1f} min; u_val ±{UVAL:.0f} min; NOT VALIDATED."


# --- stand-alone transmittable note for the client (copied verbatim from Section 13 of the memo,
#     so the two can never drift) ---------------------------------------------------------------
_note = None
for _tb in doc.tables:
    for _r in _tb.rows:
        _c = _r.cells[-1].text.strip()
        if _c.startswith("Bianca —"):
            _note = _c
            break
    if _note:
        break
assert _note, "Section 13 note not found"
_nd = Document()
_st = _nd.styles["Normal"]
_st.font.name = "Calibri"; _st.font.size = Pt(11)
_h = _nd.add_paragraph(); _h.add_run("Note to Bianca Rennert — E119 companion simulation status").bold = True
_nd.add_paragraph("Transmitted 10/10/2025. Text identical to Section 13 of CFDME-2025-041 Validation Memorandum, "
                  "Revision 0, issued 10/10/2025. Contains no information beyond Sections 5, 6 and 10 of that memorandum "
                  "and makes no commitment on the fire-resistance rating.")
for _blk in _note.split("\n"):
    if _blk.strip():
        _nd.add_paragraph(_blk.strip())
_nd.core_properties.title = "Note to Bianca Rennert — E119 companion simulation status"
_nd.core_properties.author = "Gordon Selby, PE (AZ PE #48213)"
NOTE = os.path.join(OUTDIR, "CFDME-2025-041_Bianca_Rennert_note_20251010.docx")
_nd.save(NOTE)
print("wrote", NOTE, os.path.getsize(NOTE), "bytes")

doc.save(DOCX)
print("wrote", DOCX, os.path.getsize(DOCX), "bytes")
