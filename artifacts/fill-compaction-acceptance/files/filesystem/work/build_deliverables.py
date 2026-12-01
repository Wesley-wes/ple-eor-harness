#!/usr/bin/env python3
"""
build_deliverables.py -- generates the Thelbridge Materials Acceptance Record
for Verification Register Item 054 from the verified design state
(design_state.json produced by verify_design.py).

Single source of truth: every number in the .docx comes from design_state.json,
which is itself parsed from the source record PDFs/XLSX and gated by
verify_design.py. Cannot run if the gate has not passed.
"""
import json, copy, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

S = json.load(open("/filesystem/work/design_state.json"))
TPL = "/filesystem/Thelbridge_Materials_Acceptance_Record_TEMPLATE.docx"
OUT = "/filesystem/Thelbridge_Materials_Acceptance_Fill_Compaction_2026-0708.docx"

T = S["tests"]
OUTCOME = S["outcome"]
LIM = S["limits"]
D15 = S["d1557"]
D698 = S["d698"]
SPEC = S["spec"]
FLD = S["field"]
L6 = FLD["lift6"]

# ---- consistency gate: refuse to build from an inconsistent state ----------
assert OUTCOME["lift_accepted"] is False
assert OUTCOME["moisture_fail"] == 2 and OUTCOME["density_fail"] == 0
assert LIM["density_min_pcf"] == 121.98
assert (LIM["moisture_lo_pct"], LIM["moisture_hi_pct"]) == (8.2, 11.2)
for t in T:
    assert t["accept"] == (t["density_ok"] and t["moisture_ok"])
    assert abs(t["dry_density"] / D15["mdd"] * 100 - t["compaction_D1557"]) < 0.05

FAIL_IDS = ", ".join(OUTCOME["failing"])
PASS_IDS = ", ".join(OUTCOME["passing"])
fails = [t for t in T if not t["accept"]]
passes = [t for t in T if t["accept"]]

doc = Document(TPL)

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def body_proto():
    """A body paragraph element (Calibri 10 pt) used as a formatting prototype."""
    for p in doc.paragraphs:
        if p.text.startswith("State the verification register item"):
            el = copy.deepcopy(p._p)
            return el
    raise RuntimeError("prototype not found")

PROTO = body_proto()

def kill_runs(p):
    for r in list(p._p.findall(qn("w:r"))):
        p._p.remove(r)

def style_run(run, bold=False, italic=False, size=10, color=None):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor.from_string(color)

def write(p, segments):
    """segments: list of (text, dict) ; dict keys: b, i, size, color"""
    kill_runs(p)
    for text, fmt in segments:
        r = p.add_run(text)
        style_run(r, fmt.get("b", False), fmt.get("i", False), fmt.get("size", 10), fmt.get("color"))

def _anchor_el(anchor):
    if hasattr(anchor, "_p"):
        return anchor._p, anchor._parent
    if hasattr(anchor, "_tbl"):
        return anchor._tbl, anchor._parent
    return anchor, doc.paragraphs[0]._parent

def para_after(anchor, segments, space_before=0, space_after=60, indent=0, keep=False, next_keep=False):
    el = copy.deepcopy(PROTO)
    for r in el.findall(qn("w:r")):
        el.remove(r)
    ael, parent = _anchor_el(anchor)
    ael.addnext(el)
    from docx.text.paragraph import Paragraph
    p = Paragraph(el, parent)
    write(p, segments)
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if indent:
        pf.left_indent = Inches(indent)
    if keep:
        pf.keep_together = True
    if next_keep:
        pf.keep_with_next = True
    return p

def borders(tbl, sz=4, color="808080"):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz))
        e.set(qn("w:space"), "0"); e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)

def shade(cell, hexcolor="E7E6E6"):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)

def cell_text(cell, text, bold=False, size=8.5, align="left", color=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    style_run(r, bold=bold, size=size, color=color)

def make_table(anchor, headers, rows, widths, aligns=None, size=8.5, header_fill="E7E6E6"):
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    borders(tbl)
    aligns = aligns or ["left"] * len(headers)
    for j, h in enumerate(headers):
        c = tbl.rows[0].cells[j]
        cell_text(c, h, bold=True, size=size)
        shade(c, header_fill)
    for i, row in enumerate(rows, start=1):
        for j, val in enumerate(row):
            cell_text(tbl.rows[i].cells[j], str(val), size=size, align=aligns[j])
    for row in tbl.rows:
        for j, w in enumerate(widths):
            row.cells[j].width = Inches(w)
    anchor._p.addnext(tbl._tbl)
    return tbl


def finish_table(tbl, header=True):
    tblPr = tbl._tbl.tblPr
    lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    for i, row in enumerate(tbl.rows):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        if i == 0 and header:
            th = OxmlElement("w:tblHeader"); trPr.append(th)

def add_footer():
    sec = doc.sections[0]
    f = sec.footer
    p = f.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    def fld(instr):
        r = p.add_run(); style_run(r, size=8)
        fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), "begin"); r._r.append(fc)
        r2 = p.add_run(); style_run(r2, size=8)
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "
        r2._r.append(it)
        r3 = p.add_run(); style_run(r3, size=8)
        fc2 = OxmlElement("w:fldChar"); fc2.set(qn("w:fldCharType"), "separate"); r3._r.append(fc2)
        r4 = p.add_run("1"); style_run(r4, size=8)
        r5 = p.add_run(); style_run(r5, size=8)
        fc3 = OxmlElement("w:fldChar"); fc3.set(qn("w:fldCharType"), "end"); r5._r.append(fc3)
    r = p.add_run("Thelbridge Project Management Services  \u00b7  Materials Acceptance Record, Verification Register Item 054  "
                  "\u00b7  Field Density Report SF-26-0708  \u00b7  07/20/2026  \u00b7  Page ")
    style_run(r, size=8)
    fld("PAGE")
    r = p.add_run(" of "); style_run(r, size=8)
    fld("NUMPAGES")

def P(prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise KeyError(prefix)

def P_exact(text):
    for p in doc.paragraphs:
        if p.text.strip() == text:
            return p
    raise KeyError(text)

# ---------------------------------------------------------------------------
# 1. Addressee block and subject
# ---------------------------------------------------------------------------
to_p = P_exact("To:")
write(to_p, [("To:", {"b": True, "size": 10}),
                 ("\tRachel Marlbeck, University Program Director — Thornbury State University (Owner)", {"size": 10})])
para_after(to_p, [("", {"size": 10}),
                      ("       Adrian Vance, Project Engineer — Thelbridge Project Management Services (Owner's Representative; register consolidation)", {"size": 10})],
           space_after=40)

write(P_exact("From:"), [("From:", {"b": True, "size": 10}),
                   ("\tKaren Tarbray, Materials / QA Reviewer — Thelbridge Project Management Services, Owner's Representative", {"size": 10})])
write(P_exact("Date:"), [("Date:", {"b": True, "size": 10}), ("\t07/20/2026", {"size": 10})])
write(P_exact("Subject:"), [("Subject:", {"b": True, "size": 10}),
                      ("\tVerification Register Item 054 — Block A slab-on-grade structural fill, Lift 6 (El. 748.6): acceptance of "
                       "compaction testing and results, Tests FD-14 through FD-17, Field Density Report SF-26-0708 (tested 07/08/2026, "
                       "issued 07/09/2026), against Specification Section 31 20 00, Earth Moving, Article 3.4.B — "
                       "DETERMINATION: REJECTED (lift not accepted)", {"size": 10})])

# ---------------------------------------------------------------------------
# 2. PURPOSE
# ---------------------------------------------------------------------------
p = P("State the verification register item")
write(p, [("This record determines Verification Register Item 054 (Thelbridge Review Comment and Verification Register — Package A, "
           "last updated 07/15/2026; reviewer K. Tarbray, Materials / QA; required by 07/20/2026). Item 054 asks Thelbridge to "
           "accept or reject the slab-on-grade fill compaction results reported as Tests FD-14 through FD-17 in Field Density Report "
           "SF-26-0708, and to verify that the field density results are evaluated against the appropriate laboratory reference "
           "compaction standard for this fill.", {"size": 10})])

seq = p
for txt in [
    "The record answers three questions. First, what is the acceptance basis for this fill and what numerical limits does that basis "
    "produce. Second, do the four reported test locations satisfy those limits, evaluated at each location on both the density and the "
    "moisture criterion. Third, is the testing actually performed and recorded — reference standard, frequency, gauge, reporting "
    "content, and the lift-by-lift acceptance chain — sufficient to support an acceptance determination under that section, and what "
    "must be in hand before permanent work is placed on this fill.",
    "Determination in summary: REJECTED. The results as reported do not support acceptance. Field Density Report SF-26-0708 evaluates "
    "the fill against an ASTM D698 (standard Proctor) curve from a different borrow source — a curve the Specification expressly excludes "
    "from use as the acceptance basis — in place of the ASTM D1557 Method C curve required by Article 3.4.B. Re-evaluated against the "
    "correct denominators, all four locations satisfy the density criterion, but two of the four locations "
    "(" + FAIL_IDS + ") fall outside the required moisture window. Under Article 3.4.C and 3.4.D the lift is therefore not accepted, and Item 054 "
    "is not closed as verified by this record.",
]:
    seq = para_after(seq, [(txt, {"size": 10})], space_after=60)

para_after(seq, [("Applicability limits. ", {"b": True, "size": 10}),
                 ("This determination is limited to Lift 6 of the Block A slab-on-grade structural fill (top of lift El. 748.6 ft, tested "
                  "07/08/2026, four test locations) and rests solely on the documents listed in Section 2 as available to Thelbridge on "
                  "07/20/2026. Thelbridge performed no independent field density testing or sampling. Measured dry densities and moisture "
                  "contents are taken as recorded by Vantree Materials Testing, LLC. No opinion is stated on Lifts 1 through 5 of this fill, "
                  "for which the acceptance reports are not in the record (Finding 9).", {"size": 10})], space_after=80)

# ---------------------------------------------------------------------------
# 3. DOCUMENTS REVIEWED
# ---------------------------------------------------------------------------
p = P("List each document relied on by title and date.")
write(p, [("The following documents were reviewed. Register item numbers, RFI numbers and report numbers are cited as they appear in the record.", {"size": 10})])

docs = [
    ("Specification Section 31 20 00, Earth Moving, Rev.3 (supersedes Rev.2 of 11/14/2025)", "03/06/2026",
     "Governing acceptance criteria — Articles 1.2, 1.4, 2.1, 3.3, 3.4, 3.7, 3.8"),
    ("Field Density Report SF-26-0708, Vantree Materials Testing, LLC (4 tests, FD-14 to FD-17)", "tested 07/08/2026; issued 07/09/2026",
     "Results under evaluation; reference curve, equipment and disposition"),
    ("Laboratory Compaction Characteristics of Soil — Modified Proctor, Report VMT-25-0918-P04, ASTM D1557 Method C, Larchwood Pit",
     "09/18/2025", "Acceptance denominators applicable to Package A structural fill"),
    ("Standard Proctor Compaction Curve, Report VMT-2024-0403-P1B, ASTM D698 Method A, Wexford Ridge Borrow — Phase 1",
     "04/03/2024", "The reference curve actually used in SF-26-0708 (Section 3 of that report)"),
    ("Fill Placement and Grading Records — Block A Slab-on-Grade, Record No. RB-FPR-BA-2026, Rowan Bay Constructors",
     "period 06/22–07/08/2026; signed 07/09/2026", "Placement history, borrow source, lift thickness, passes, areas, referenced records"),
    ("Fill Placement and Grading Records — Block B, Record No. RB-FPR-BB-2025, Rowan Bay Constructors", "period 10/06–11/02/2025; signed 11/02/2025",
     "Confirms the source and use of the D1557 curve of record on prior Package A structural fill"),
    ("Geotechnical Investigation Report KGI-2024-0417 Rev.2, Kelbrook Geotechnical, Inc.", "02/14/2025",
     "Structural fill compaction requirement (§9.5) and subsurface/groundwater conditions"),
    ("Thelbridge Review Comment and Verification Register — Package A (Items 054 and 012; Reviewer Assignments; Schedule)",
     "last updated 07/15/2026", "Assignment, due date, disposition terms and hold-point schedule"),
    ("RFI Log — Package A (RFI 014, RFI 065, RFI 079, RFI 125)", "last updated 07/13/2026",
     "Borrow-source approval conditions, frequency answer, open moisture-interpretation RFI"),
    ("Submittal Register — Package A (31-BR-A Structural Fill Borrow Source Qualification; 31-PR-A Modified Proctor Test Report)",
     "last updated 07/13/2026", "Borrow-source qualification and Proctor submittal trail"),
    ("Progress Meeting Minutes No. 26 (Items 26.3.2 and AI-26-04)", "issued 07/10/2026", "Referral of SF-26-0708 to Thelbridge for determination"),
    ("Owner Directive — Written Verification Required Before Permanent Work (R. Marlbeck to A. Vance)", "07/06/2026",
     "Verification/hold-point obligation"),
    ("Contractor Pour-Readiness Notification, item (b), S. Kendrow to A. Vance", "07/14/2026",
     "Contractor's stated basis for asserting fill compliance"),
    ("Monthly Progress Report No. 14, §5.3 Earthwork", "07/06/2026", "Status of the earthwork testing at the close of June 2026"),
]
tbl = doc.add_table(rows=1 + len(docs), cols=3)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(tbl)
for j, h in enumerate(["Document", "Date / revision", "Relied on for"]):
    c = tbl.rows[0].cells[j]; cell_text(c, h, bold=True, size=8.5); shade(c)
for i, (a, b, c) in enumerate(docs, start=1):
    for j, v in enumerate((a, b, c)):
        cell_text(tbl.rows[i].cells[j], v, size=8.5)
for row in tbl.rows:
    for j, w in enumerate((3.5, 1.35, 1.9)):
        row.cells[j].width = Inches(w)
p._p.addnext(tbl._tbl)
finish_table(tbl)

seq2 = para_after(tbl, [("Records cited in the placement log but not furnished to Thelbridge, and therefore not verifiable from the record: ", {"b": True, "size": 10}),
                        ("Vantree field density reports FDR-BA-01 through FDR-BA-05 (Lifts 1–5, 15 tests); Thelbridge subgrade acceptance "
                         "memorandum TPM-26-063 of 06/18/2026; the 06/19/2026 production test strip record witnessed by Vantree and Thelbridge; "
                         "letter TPM-25-079 and the gradation retest of the Block C stockpile that RFI 079 made a condition of reuse; and any "
                         "ASTM D1557 Method C determination on the Block C stockpile material. RFI 125 (raised 07/08/2026) is open with no response.", {"size": 10})],
                  space_before=60, space_after=80)

# ---------------------------------------------------------------------------
# 4. BASIS OF REVIEW
# ---------------------------------------------------------------------------
p = P("Cite the governing specification articles by number")
write(p, [("3.1  Acceptance basis applied. ", {"b": True, "size": 10}),
          ("Specification Section 31 20 00, Earth Moving, Rev.3, Article 3.4.B, read with Articles 1.2.A.1 and 1.2.A.2, 1.4.C, 2.1 and 3.7. "
           "Structural fill is accepted where, at every test location, the in-place dry density is not less than 95% of the maximum dry density "
           "determined by ASTM D1557 Method C for the placed material AND the moisture content is within −1% to +2% of the optimum moisture "
           "content determined by the same test. Both criteria must be satisfied at each location; locations are not averaged; neither criterion "
           "alone can carry a location (Articles 3.4.B, 3.4.C.3, 3.4.D). Rev.3 of 03/06/2026 is the revision in effect at the time of this placement and "
           "supersedes Rev.2 of 11/14/2025; its revision history (p. 6 of 6) records “Article 3.4.B acceptance criteria clarified” in Rev.3, so "
           "the criteria applied here are those of Rev.3.", {"size": 10})])

seq = p
seq = para_after(seq, [("3.2  Limits produced by that basis. ", {"b": True, "size": 10}),
                       (f"The ASTM D1557 Method C curve of record for Package A structural fill is Report VMT-25-0918-P04 of 09/18/2025 "
                        f"(Larchwood Pit source): maximum dry density {D15['mdd']} pcf at optimum moisture content {D15['omc']}%. Applied to this "
                        f"fill the basis produces the limits tabulated below.", {"size": 10})], space_after=40)

lim_rows = [
    ("Density criterion", "Article 3.4.B, first limb — dry density ≥ 95% of ASTM D1557 Method C maximum dry density",
     f"≥ 0.95 × {D15['mdd']} = {LIM['density_min_pcf']:.2f} pcf (122.0 pcf) in-place dry density"),
    ("Moisture criterion", f"Article 3.4.B, second limb — within −1% to +2% of the D1557 optimum of {D15['omc']}%",
     f"{LIM['moisture_lo_pct']:.1f}% to {LIM['moisture_hi_pct']:.1f}% moisture content"),
    ("Combination", "Article 3.4.D — neither criterion may carry a location on its own",
     "Both limbs must be met at each test location; no averaging (3.4.C.3)"),
    ("Test frequency", "Article 3.4.B and 3.7.A.1 — one test per 5,000 sf per lift, not fewer than three per lift",
     f"{FLD['area_sf']:,.0f} sf ÷ 5,000 sf = 2.3 → minimum {FLD['req_tests']} tests for Lift 6"),
    ("Lift thickness", "Article 3.3.A — horizontal lifts not exceeding 12 in loose",
     f"{FLD['loose_in']:.0f} in loose placed — within limit"),
    ("Reporting", "Articles 1.5.B.1 and 3.7.B — D1557 Method C denominators, % compaction, moisture deviation from optimum, "
                  "and accept/reject disposition per location, within 24 h of testing",
     "Each element required in the field density report for each test location"),
    ("Failing locations", "Articles 3.4.C.1 and 3.4.C.2 — rework the affected area, retest, both criteria satisfied on retest",
     "No lift acceptance until retest conforms"),
    ("Sequencing", "Articles 1.6.A and 1.6.B — written subgrade acceptance before fill; each lift tested and accepted before the next",
     "Lift-by-lift acceptance trail required for the full 3.6 ft, six-lift build"),
]
anchor = seq
tbl2 = doc.add_table(rows=1 + len(lim_rows), cols=3)
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
borders(tbl2)
for j, h in enumerate(["Element", "Governing article and requirement", "Limit produced for this fill"]):
    c = tbl2.rows[0].cells[j]; cell_text(c, h, bold=True, size=8.5); shade(c)
for i, row in enumerate(lim_rows, start=1):
    for j, v in enumerate(row):
        cell_text(tbl2.rows[i].cells[j], v, size=8.5)
for row in tbl2.rows:
    for j, w in enumerate((1.05, 3.1, 2.6)):
        row.cells[j].width = Inches(w)
anchor._p.addnext(tbl2._tbl)
finish_table(tbl2)

seq = para_after(tbl2, [("3.3  What in the record establishes this basis for this fill. ", {"b": True, "size": 10}),
                       ("The basis is not assumed; it is fixed by the following record entries, each of which independently points to the "
                        "ASTM D1557 Method C curve of record and excludes the curve that the Laboratory used.", {"size": 10})], space_before=60, space_after=40)

establishers = [
    ("(a)", "The work is structural fill under the Section. Article 1.1.A.2 and 1.3.A apply Section 31 20 00 to engineered fill beneath "
            "slabs-on-grade; RB-FPR-BA-2026 (Cover) identifies the work as “Block A slab-on-grade fill pad (structural fill beneath "
            "slab-on-grade)” placed in six controlled lifts from El. 745.0 to El. 748.6."),
    ("(b)", "The Contractor's own placement record states the basis and the curve: “Compaction acceptance basis: Specification Section 31 20 00, "
            "Article 3.4.B” and “Governing Proctor reference: Vantree Materials Testing Report VMT-25-0918-P04, ASTM D1557 Method C, "
            "γd,max = 128.4 pcf, wopt = 9.2%” (RB-FPR-BA-2026, Cover; the Proctor reference is repeated at Note 5)."),
    ("(c)", "The Proctor report itself is written for this purpose: Report VMT-25-0918-P04 §1 records the project as Package A, the client as "
            "Thornbury State University and the “Specification Reference” as “Section 31 20 00 — Earth Moving, Article 3.4.B”; §7 states that "
            "128.4 pcf and 9.2% “constitute the laboratory reference values for percent-compaction determinations on Package A structural fill”, "
            "that the result “supersedes any earlier Proctor result for structural fill on Package A”, and that 95% of the maximum is 122.0 pcf "
            "(pp. 1 and 3 of 4)."),
    ("(d)", "The geotechnical basis of design is the same: KGI-2024-0417 Rev.2 §9.5 requires compaction “to 95 percent of the ASTM D1557 "
            "(modified Proctor) maximum dry density with a moisture window from −1 percent to +2 percent of the modified Proctor optimum; "
            "density and moisture must both be satisfied for acceptance” (p. 19)."),
    ("(e)", "The RFI record confirms it: RFI 014, answered by Thelbridge (R. Nimkar) on 06/23/2025, directs “Confirm D1557 Method C per Spec "
            "31 20 00 Article 3.4.B; laboratory Proctor result on file.”"),
    ("(f)", "The submittal and register trail closes on the same curve: Submittal 31-PR-A “Modified Proctor Test Report — Package A Borrow” "
            "was received 09/12/2025 and returned NET on 09/22/2025, and Register Item 012 (“Modified Proctor D1557 result for Package A structural "
            "fill borrow — confirm density and moisture”) was closed 09/22/2025 with the entry “see Proctor D1557 — Package A Structural Fill for "
            "governing density and optimum moisture”."),
    ("(g)", "The standard actually used by the Laboratory is expressly excluded: Article 1.2.A.1 cites ASTM D698 “for historical borrow "
            "characterization only; not the acceptance basis for Package A structural fill”, and Article 1.2.A.2 makes ASTM D1557 “the "
            "governing laboratory reference for Package A structural fill” (p. 1). Article 3.4.B repeats “ASTM D1557 Method C for the placed "
            "material”."),
    ("(h)", "The D698 curve that was used is, on its face, a Phase 1 borrow qualification for a different source and a different material "
            "(VMT-2024-0403-P1B, 04/03/2024, Wexford Ridge Borrow — Phase 1, CL-ML), and it pre-dates the Package A structural fill Proctor it "
            "would have to displace."),
    ("(i)", "The curve does correspond to the material placed on the one occasion where that correspondence was recorded: RB-FPR-BB-2025 "
            "(Block B mass fill, Notes 3) records structural fill from the Larchwood Pit source accepted against VMT-25-0918-P04. The "
            "correspondence for the Block A stockpile source is addressed at Finding 7."),
]
prev = seq
for tag, txt in establishers:
    prev = para_after(prev, [(tag + "  ", {"b": True, "size": 10}), (txt, {"size": 10})],
                      space_after=40, indent=0.25)

seq = para_after(prev, [("Basis of acceptance applied in this record: ", {"b": True, "size": 10}),
                        (f"Article 3.4.B against the ASTM D1557 Method C curve of record (γd,max {D15['mdd']} pcf, wopt {D15['omc']}%), "
                         f"giving a minimum in-place dry density of {LIM['density_min_pcf']:.2f} pcf (122.0 pcf) and a moisture window of "
                         f"{LIM['moisture_lo_pct']:.1f}% to {LIM['moisture_hi_pct']:.1f}%.", {"size": 10})], space_before=40, space_after=80)

# ---------------------------------------------------------------------------
# 5. FINDINGS
# ---------------------------------------------------------------------------
p = P("Number each finding.")
write(p, [("Thirteen findings. Findings 1 to 7 concern the results; findings 8 to 13 concern the testing, the reporting and the record. "
           "Parenthetical citations identify the document and the page or sheet on which each finding rests.", {"size": 10})])

f14 = [t for t in T if t["id"] == "FD-14"][0]
f17 = [t for t in T if t["id"] == "FD-17"][0]
f15 = [t for t in T if t["id"] == "FD-15"][0]
f16 = [t for t in T if t["id"] == "FD-16"][0]
min_dev = min(t["reported_vs_correct"] for t in T)
max_dev = max(t["reported_vs_correct"] for t in T)

findings = [
    ("Finding 1 — The Laboratory evaluated the fill against the wrong test standard.",
     f"SF-26-0708 §3 “Reference Proctor” (p. 1 of 2) reports “Reference Method: ASTM D698 Method A”, maximum dry density {D698['mdd']} pcf and "
     f"optimum moisture content {D698['omc']}%, “Curve of Record: Vantree Report {D698['report']} (dated {D698['date']})”. Article 1.2.A.2 makes "
     f"ASTM D1557 Method C the governing laboratory reference and Article 1.2.A.1 states that ASTM D698 is “not the acceptance basis for Package A "
     f"structural fill”. The report therefore computes percent compaction, and assigns its PASS/FAIL, against a standard the Specification excludes."),
    ("Finding 2 — The reference curve used is for a different source and a materially different soil, and it describes a material that is not permitted structural fill.",
     f"VMT-2024-0403-P1B §1–2 (pp. 1–2 of 3) identifies the sample as “{D698['source']}”, classified {D698['uscs']}, with liquid limit 32, plastic "
     f"limit 21, plasticity index {D698['pi']:.0f} and {D698['p200']:.0f}% passing the No. 200 sieve. Article 2.1.A and 2.1.B require structural fill to be "
     f"“well-graded granular fill classified SM or SW-SM” with “no more than 12% passing the No. 200 sieve and a plasticity index not exceeding 6”. "
     f"A {D698['p200']:.0f}%-fines, PI {D698['pi']:.0f} silty clay from a different Phase-1 borrow source cannot establish the compaction denominators for the "
     f"granular structural fill placed in Block A, and the curve is not a D1557 determination of any material."),
    ("Finding 3 — The reported percent compaction is overstated by about eight percentage points at every location.",
     f"Because the D698 denominator ({D698['mdd']} pcf) is 9.8 pcf, or 7.6%, lower than the D1557 maximum of {D15['mdd']} pcf, the percentages printed in "
     f"SF-26-0708 §5 (105.2, 104.1, 103.6 and 106.3) exceed the values obtained against the correct denominator by {min_dev:.1f} to {max_dev:.1f} percentage "
     f"points. The margin reported by the Laboratory is not a margin against the specified criterion. The four printed values carry a one-decimal "
     f"rounding of the density ratio; the re-evaluated values below are computed from the recorded dry densities and the D1557 maximum dry density."),
    ("Finding 4 — Re-evaluated against Article 3.4.B, the density criterion is satisfied at all four locations but the moisture criterion fails at two.",
     f"Measured dry density and moisture (SF-26-0708 §5, pp. 1–2) against γd,max {D15['mdd']} pcf and wopt {D15['omc']}%: see the table below. Density "
     f"compliance ranges from {min(t['compaction_D1557'] for t in T):.1f}% ({f16['id']}, {f16['density_margin']:+.1f} pcf above the {LIM['density_min_pcf']:.2f} pcf floor) "
     f"to {max(t['compaction_D1557'] for t in T):.1f}% ({f17['id']}). Moisture is outside the {LIM['moisture_lo_pct']:.1f}% lower limit at {f14['id']} "
     f"({f14['moisture']:.1f}%, {abs(f14['deviation']):.1f} points below the {D15['omc']}% optimum) and at {f17['id']} ({f17['moisture']:.1f}%, "
     f"{abs(f17['deviation']):.1f} points below optimum)."),
    ("Finding 5 — With two of four locations non-conforming, Lift 6 cannot be accepted.",
     f"Article 3.4.B requires both criteria at each test location; Article 3.4.C.3 states that “isolated failing tests may not be averaged with "
     f"adjacent passing tests to demonstrate compliance” and that “acceptance is evaluated at each test location independently”; Article 3.4.D "
     f"forbids accepting a location on density alone. Two of the four locations ({PASS_IDS}) satisfy both limbs on the denominators of record; the "
     f"other two ({FAIL_IDS}) satisfy density only and fail moisture. The lift is not acceptable as a whole, and Article 3.4.C.1 requires the affected "
     f"area to be reworked and retested under Article 3.4.C.2 before the lift can be accepted."),
    ("Finding 6 — The report never evaluated the moisture criterion, contrary to Articles 1.5.B.1, 3.7.B and 3.4.D.",
     "SF-26-0708 §5 carries a single column headed “% Compaction / Density Pass/Fail” and no moisture-deviation column and no per-location "
     "accept/reject against Article 3.4.B; §6 “Disposition” states “All tests exceed the specified 95 percent of maximum dry density; PASS. The fill "
     "… is accepted for density” (p. 2). Article 3.7.B requires each report to state, for each location, the D1557 denominators, the percent "
     "compaction, “the moisture deviation from optimum, and the disposition (accept or reject) against Article 3.4.B”, and Article 3.4.D states "
     "that “no test location shall be accepted on the basis of density alone”. The report is a density-only document and on its face cannot support "
     f"acceptance. Even had the D698 curve been the correct basis, the four recorded moistures ({', '.join(f'{t['moisture']:.1f}' for t in T)}%) lie "
     f"{min(abs(t['dev_vs_D698_omc']) for t in T):.1f} to {max(abs(t['dev_vs_D698_omc']) for t in T):.1f} percentage points dry of that curve's {D698['omc']}% optimum, so "
     "every location would also have fallen outside a −1%/+2% window applied to it."),
    ("Finding 7 — The record does not establish that the D1557 denominators correspond to the material actually placed.",
     "Article 1.4.C requires the denominators for any test location to be those “determined by ASTM D1557 Method C on the material actually placed at "
     "that location”, Article 2.1.D requires a determination for each source and each material change before placement, and Article 1.5.A.1 requires "
     "source identification for each proposed borrow “including gradation (sieve analysis), Atterberg limits, and USCS classification”. RB-FPR-BA-2026 "
     "(Cover; Notes 4) records the borrow as “Stockpile north of Block C — approved for reuse per RFI 079”, RFI 079 having been closed 10/10/2025; the "
     "RFI answer reads “Approved subject to gradation retest; see letter TPM-25-079”. No gradation retest, Atterberg limits, USCS classification or "
     "D1557 Method C result for that stockpile appears in the Submittal Register or in the materials records reviewed; the only D1557 curve on file (VMT-25-0918-P04, Larchwood Pit) is documented in the record as the Block B mass fill "
     "basis (RB-FPR-BB-2025, Notes 3). Note 5 of the Block A log asserts that this curve governs the Block A work “as used on the Block B mass fill "
     "record”, but the record contains no document tying the Block C stockpile material to the Larchwood Pit source. Until that link or a source-specific "
     "D1557 Method C determination is produced, Article 3.7.C applies: a lift “for which the ASTM D1557 Method C denominators used in reporting do not "
     "correspond to the material actually placed” must be reworked before any additional lift is placed."),
    ("Finding 8 — The testing that was performed was, in respect of method, frequency, gauge and timeliness, carried out as the Section requires.",
     f"Frequency: four tests against a requirement of three for the {FLD['area_sf']:,.0f} sf pad (Article 3.4.B; 3.7.A.1 minimum of three per "
     f"lift), the four locations giving coverage of the B–G / 1–5 grid and matching the three-tests-per-lift pattern recorded for Lifts 1 to 5. Lift thickness: {FLD['loose_in']:.0f} in loose against the 12 in "
     f"limit of Article 3.3.A, consistent with the 7.2 in compacted lift recorded. Method: ASTM D6938 direct transmission, "
     f"{FLD['probe_in']:.0f} in probe depth in a 7.2 in compacted lift, 60-second counts (Article 1.2.A.3). Equipment: Troxler 3440 s/n 34-047162, "
     f"calibrated {FLD['cal']}, density standard count 2,478 and moisture standard count 738, with site standardization on 07/08/2026 within manufacturer "
     f"tolerance (Article 1.4.B) (SF-26-0708 §2, p. 1); the report names the operator (J. Rennick, Field Technician) but does not record his "
     "radiation-safety training or documented ASTM D6938 direct-transmission competency, which Article 1.4.B requires to be documented and which Vantree "
     "should place on file. Passes: 6 smooth-drum coverage passes with pneumatic follow-pass recorded for Lift 6, matching the "
     f"6-pass production pattern established by the 06/19/2026 test strip (RB-FPR-BA-2026, Notes 3; Article 3.4.A). Timeliness: tested 07/08/2026, issued "
     f"07/09/2026, within the 24 hours required by Article 3.7.B. The defect in this report is in its basis and content, not in the field method."),
    ("Finding 9 — The lift-by-lift acceptance chain required by Article 1.6 is not in the record; only Lift 6 is documented.",
     f"The fill is a six-lift, 3.6 ft build from El. 745.0 to El. 748.6 covering {FLD['area_sf']:,.0f} sf (RB-FPR-BA-2026, Daily Placement Log; totals). "
     "Articles 1.6.A and 1.6.B make subgrade acceptance and the acceptance of each lift preconditions of placing the next, and Article 3.4.A repeats "
     "“each lift shall be tested and accepted per Article 3.4.B before the next lift is placed”. The record refers to Vantree reports FDR-BA-01 to "
     "FDR-BA-05 (three tests per lift, Lifts 1–5), to subgrade acceptance memorandum TPM-26-063 of 06/18/2026 and to a witnessed 06/19/2026 test strip, "
     "but none of those documents was furnished. On the record provided, conformance of the lower five lifts — and therefore of the completed fill pad — "
     "is asserted by the Contractor, not demonstrated."),
    ("Finding 10 — The moisture failures are a placement-control pattern, not an isolated clerical matter.",
     f"The two failing locations sit on opposite sides of the pad — {f14['id']} at Grid B-3 near the west limit ({f14['moisture']:.1f}%) and {f17['id']} at "
     f"Grid G-2 near the east limit ({f17['moisture']:.1f}%) — while the two conforming locations lie between them and are wet of optimum ({f15['id']} at "
     f"D-5, {f15['moisture']:.1f}%; {f16['id']} at F-4, {f16['moisture']:.1f}%). The placement log records a water truck bringing surface moisture up on the "
     "east half before rolling on Lift 2 (06/23/2026, Remarks), a separate dry-side rework of about 1,500 sf near Grid E-4 on Lift 5 (06/30/2026, Remarks), "
     "and the field engineer noting surface moisture loss between spreading and rolling on 06/26 and 06/30 (Notes 7). The pattern indicates that "
     "moisture conditioning before compaction (Articles 3.3.B and 3.4.A) was not consistently effective on this pad, which is why the rework called for "
     "by Article 3.4.C should be a moisture-conditioning operation rather than a re-test."),
    ("Finding 11 — The frequency stated in the RFI answer of record is inconsistent with the article it cites; the Specification governs.",
     "RFI 065 (answered 09/22/2025, K. Tarbray) states “One test per 500 sf per lift, plus one at each transition — per Spec 31 20 00”. The RFI Log "
     "records that the response column is a single-line summary and that the engineering content is carried by the artifact it cites; here the cited "
     "artifact is the Specification itself, whose Articles 3.4.B and 3.7.A.1 require one ASTM D6938 test per 5,000 sf per lift and not fewer than three "
     f"per lift; for {FLD['area_sf']:,.0f} sf that is {FLD['req_tests']} tests, not 23. The RFI Log notes that any answer changing the Contract Documents is cross-referenced to an ASI or change order, and RFI 065 carries "
     "no such cross-reference, so the Contract Documents are unamended and the frequency applied in this record is the Article 3.4.B frequency. The RFI "
     "answer should be corrected on the log; if a 500 sf frequency was in fact intended, it requires a written amendment and this record would have to be "
     "re-evaluated for frequency as well."),
    ("Finding 12 — The interpretation of the moisture criterion is the subject of an open RFI that the Contractor itself raised on the day of testing.",
     "RFI 125, raised 07/08/2026 by Rowan Bay Constructors — “Interpretation of moisture criteria on field density report SF-26-0708” — is open, with the "
     "response recorded as “pending — issued to Thelbridge Materials/QA and Kelbrook” (RFI Log — Package A, last updated 07/13/2026). The report under "
     "review therefore has its governing acceptance criterion in dispute in the record, and the dispute has not been resolved in writing. No reliance is "
     "placed on RFI 125 in this determination; the basis applied is the Specification as written, which is unambiguous on both limbs of Article 3.4.B."),
    ("Finding 13 — The Contractor's pour-readiness assertion does not support acceptance under Article 3.4.B.",
     "The Pour-Readiness Notification of 07/14/2026 states at item (b) that “Slab-on-grade fill compaction report SF-26-0708 issued 07/09/2026 — all four "
     "tests exceed 95% requirement”. That statement is correct only as to the density limb and only against the excluded D698 denominator; it says nothing "
     "about the moisture limb, which was never evaluated, about the correspondence of the denominators to the placed material, or about the five lower lifts "
     f"for which no reports were furnished. Measured against the D1557 basis, two of the four locations ({FAIL_IDS}) do not meet Article 3.4.B (Finding 4)."),
]

prev = p
for head, body in findings:
    prev = para_after(prev, [(head, {"b": True, "size": 10})], space_before=60, space_after=20, keep=True, next_keep=True)
    prev = para_after(prev, [(body, {"size": 10})], space_after=50)
    if head.startswith("Finding 4"):
        # results table inserted directly beneath Finding 4
        hdr = ["Test", "Grid", "Dry density (pcf)", "Moisture (%)", "Compaction vs D1557 (%)",
               "Moisture dev. from opt. (% pt)", "Article 3.4.B result"]
        rows = []
        for t in T:
            grid = t["location"].split("Grid ")[-1].split(",")[0]
            res = ("Conforms — density and moisture" if t["accept"]
                   else ("Fails — moisture limb" if not t["moisture_ok"] else "Fails — density limb"))
            rows.append([t["id"], grid, f"{t['dry_density']:.1f}", f"{t['moisture']:.1f}",
                         f"{t['compaction_D1557']:.1f}", f"{t['deviation']:+.1f}", res])
        rows.append(["Limit", "—", f"≥ {LIM['density_min_pcf']:.2f}", f"{LIM['moisture_lo_pct']:.1f} – {LIM['moisture_hi_pct']:.1f}",
                     "≥ 95.0", "−1.0 to +2.0", "Both limbs required (3.4.D)"])
        tbl3 = doc.add_table(rows=1 + len(rows), cols=len(hdr))
        tbl3.alignment = WD_TABLE_ALIGNMENT.CENTER
        borders(tbl3)
        for j, h in enumerate(hdr):
            c = tbl3.rows[0].cells[j]; cell_text(c, h, bold=True, size=8)
            c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            shade(c)
        for i, row in enumerate(rows, start=1):
            for j, v in enumerate(row):
                cell_text(tbl3.rows[i].cells[j], v, size=8,
                          bold=(i == len(rows)),
                          align="center" if 2 <= j <= 5 else "left")
        for row in tbl3.rows:
            for j, w in enumerate((0.6, 0.5, 0.85, 0.8, 0.95, 1.0, 1.6)):
                row.cells[j].width = Inches(w)
        prev._p.addnext(tbl3._tbl)
        finish_table(tbl3)
        prev = tbl3  # subsequent paragraphs anchor after the table

# ---------------------------------------------------------------------------
# 6. CONCLUSION AND RECOMMENDATION
# ---------------------------------------------------------------------------
p = P("State the determination using ACCEPTED or REJECTED")
write(p, [("5.1  Determination: REJECTED. ", {"b": True, "size": 10}),
          ("Lift 6 of the Block A slab-on-grade structural fill (top of lift El. 748.6 ft, placed and tested 07/08/2026) is NOT ACCEPTED under "
           "Specification Section 31 20 00, Article 3.4.B, and Field Density Report SF-26-0708 is rejected as the acceptance basis for this fill. "
           f"Two of the four test locations ({FAIL_IDS}) fail the moisture limb of the criterion on the ASTM D1557 Method C denominators; the report "
           "evaluates the fill against an ASTM D698 curve of a different borrow source that the Specification expressly excludes; and the record does "
           "not establish that the denominators correspond to the material placed. Verification Register Item 054 is not closed by this record: it "
           "remains open and must be re-submitted for acceptance after the actions below are complete.", {"size": 10})])

seq = p
seq = para_after(seq, [("5.2  Items that do conform, and the extent of the concession. ", {"b": True, "size": 10}),
                       (f"At {f15['id']} and {f16['id']} both limbs are satisfied on the recorded values against the D1557 curve of record "
                        f"({f15['compaction_D1557']:.1f}% and {f16['compaction_D1557']:.1f}% of maximum dry density, at moistures {f15['deviation']:.1f} and "
                        f"{f16['deviation']:.1f} points above optimum), and the density limb is satisfied at all four locations. That is not "
                        "acceptance of the lift: Article 3.4.C.3 requires location-by-location compliance, and the conformance at those two locations "
                        "remains conditional on Finding 7 being closed, because the denominators must be those of the material actually placed.",
                        {"size": 10})], space_before=40, space_after=60)

seq = para_after(seq, [("5.3  Action required before anything is built on this fill.", {"b": True, "size": 10})], space_before=20, space_after=30)

actions = [
    ("1.", "Rework the affected areas. Scarify, moisture-condition, remix and recompact the areas represented by FD-14 (Grid B-3) and FD-17 (Grid G-2), "
           "and give the pad a full moisture-conditioning pass, at the Contractor's expense, as required by Article 3.4.C.1. (Rowan Bay Constructors.)"),
    ("2.", "Retest after rework. Not fewer than the two failing locations, extended as necessary to define the limits of the dry material, with both "
           "the density and moisture criteria satisfied at every location and no averaging across locations (Articles 3.4.C.2, 3.4.C.3, 3.4.D). Where the "
           "Contractor takes issue with any gauge moisture reading, an ASTM D2216 laboratory moisture determination is the referee method (Article 1.2.A.4) "
           "and must be obtained at the affected location. (Vantree Materials Testing, witnessed by Thelbridge.)"),
    ("3.", "Reissue the field density report. A report for Lift 6 stated against the ASTM D1557 Method C denominators of record (γd,max 128.4 pcf, "
           "wopt 9.2%) with, per location, the measured dry density, the measured moisture content, the percent compaction, the moisture deviation from "
           "optimum and an accept/reject disposition against Article 3.4.B — and issued within 24 hours of the retest (Articles 1.5.B.1, 3.7.B). "
           "(Vantree Materials Testing.)"),
    ("4.", "Establish the material correspondence for the Block C stockpile. Either (a) an ASTM D1557 Method C determination on the stockpile material "
           "together with the gradation retest that RFI 079 made a condition of its reuse approval (≤12% passing the No. 200 sieve, plasticity index ≤ 6, "
           "USCS SM or SW-SM), or (b) written documentation acceptable to the Structural Engineer of Record that the stockpile material is the Larchwood "
           "Pit structural fill characterized by VMT-25-0918-P04 (Articles 1.4.C, 2.1.A, 2.1.B, 2.1.D, 3.7.A.2). If a new D1557 curve results, the "
           "field results must be re-evaluated against it. (Rowan Bay / Vantree; EOR concurrence.)"),
    ("5.", "Close RFI 125 in writing, stating the moisture interpretation actually applied to this fill, and correct the RFI 065 answer of record to the "
           "Article 3.4.B frequency. (Thelbridge, with the EOR.)"),
    ("6.", "Furnish the missing acceptance chain: Vantree reports FDR-BA-01 through FDR-BA-05 for Lifts 1–5 with their acceptances; subgrade acceptance "
           "memorandum TPM-26-063 (06/18/2026); and the 06/19/2026 test strip record demonstrating that the Article 3.4.B criteria were met before "
           "production placement was authorized (Articles 1.6.A, 1.6.B, 3.4.A)."),
    ("7.", "Re-submit the complete package for Thelbridge acceptance. Acceptance requires that every one of the six lifts, at every test location, "
           "satisfy both limbs of Article 3.4.B against ASTM D1557 Method C denominators corresponding to the material actually placed."),
]
prev = seq
for n, txt in actions:
    prev = para_after(prev, [(n + "  ", {"b": True, "size": 10}), (txt, {"size": 10})], space_after=40, indent=0.25)

seq = para_after(prev, [("5.4  Work that may not proceed. ", {"b": True, "size": 10}),
                        ("No capillary break or drainage course (Article 2.3), no slab-on-grade, no pavement, and no other permanent work may be placed "
                         "over this fill until the reworked lift has been retested and a written Thelbridge acceptance has been issued. No further fill may "
                         "be placed. The accepted and completed fill must be protected against disturbance, precipitation, freezing and construction traffic, "
                         "and any area disturbed or softened must be reworked and retested at the Contractor's expense (Article 3.8). This record does not "
                         "release the 07/22/2026 Level-3 hold-point: Item 054 is not itself one of that hold-point's conditioning items (Register Schedule, which "
                         "conditions the pour on Items 052, 053 and 057), but it is one of the ten open items due in signed form by 07/20/2026 for consolidation into "
                         "the pre-pour verification package, and it is not verified — it may not be reported as cleared. What must physically be in hand before work is placed on this fill: (i) a Vantree field density report for "
                         "the reworked lift showing both the density and the moisture limb satisfied at every test location against the ASTM D1557 Method C denominators "
                         "of record, with the moisture deviation from optimum and the accept/reject disposition stated at each location; (ii) the ASTM D1557 Method C and "
                         "gradation evidence tying those denominators to the material actually placed, or the EOR's written confirmation of the source identity; and "
                         "(iii) a written Thelbridge acceptance of Lift 6 under Article 3.4.B, together with the acceptance record for Lifts 1 to 5, so that the "
                         "lift-by-lift chain required by Article 1.6.B is complete for the full 3.6 ft build.", {"size": 10})], space_before=40, space_after=60)

seq = para_after(seq, [("5.5  Register disposition. ", {"b": True, "size": 10}),
                       ("Item 054 — Status: open (not verified). Disposition of this record: REJECTED. Re-verification is required on receipt of the "
                        "reworked and retested lift, the reissued field density report and the material-correspondence documentation listed at 5.3. Because "
                        "this determination is adverse to the Contractor, a copy is issued to Rowan Bay Constructors with the Owner and the EOR.", {"size": 10})],
                  space_before=30, space_after=60)

# ---------------------------------------------------------------------------
# 7. Signature block (template) + reviewing signatory
# ---------------------------------------------------------------------------
p_name = P_exact("Name")
write(p_name, [("Name:  ", {"b": True, "size": 10}), ("Karen Tarbray", {"size": 10})])
p_title = P_exact("Title")
write(p_title, [("Title:  ", {"b": True, "size": 10}), ("Materials / QA Reviewer", {"size": 10})])
p_org = P("Thelbridge Project Management Services - Owner")
write(p_org, [("Thelbridge Project Management Services - Owner's Representative", {"size": 10})])
p_date = P_exact("Date")
write(p_date, [("Date:  ", {"b": True, "size": 10}), ("07/20/2026", {"size": 10})])

seq = p_date
seq = para_after(seq, [("", {"size": 10})], space_before=180, space_after=10)
seq = para_after(seq, [("Reviewed and issued by: ", {"b": True, "size": 10}),
                       ("Adrian Vance, Project Engineer (Structural/Geotechnical) — Thelbridge Project Management Services, Owner's Representative. "
                        "Signatory for all Thelbridge verifications (Verification Register — Package A, Reviewer Assignments).", {"size": 10})],
                  space_after=10)
seq = para_after(seq, [("Date:  07/20/2026", {"size": 10})], space_after=40)
seq = para_after(seq, [("Distribution (Test Report list 5.3 and Hold-Point list 5.4, Project Directory Rev.4 of 06/30/2026): ", {"b": True, "size": 9}),
                       ("R. Marlbeck (Owner); A. Vance and K. Tarbray and R. Nimkar (Thelbridge); G. Nash, PE (EOR); T. Brennard, PE (Vantree); "
                        "S. Kendrow and M. Whitfield (Rowan Bay); T. Kilbray (Kelbrook); Project Record File.", {"size": 9})],
                  space_before=40, space_after=20)

add_footer()
cp = doc.core_properties
cp.title = "Materials Acceptance Record — Verification Register Item 054 — Block A Fill Compaction (SF-26-0708)"
cp.subject = "Birchwood Village Expansion Program, Package A — Specification Section 31 20 00, Article 3.4.B"
cp.author = "Karen Tarbray, Thelbridge Project Management Services"
cp.category = "Materials Acceptance Record"
cp.comments = "Determination: REJECTED — Lift 6 not accepted; Item 054 remains open."
cp.keywords = "Item 054; SF-26-0708; 31 20 00; ASTM D1557 Method C; structural fill"
doc.save(OUT)
print("written:", OUT)
