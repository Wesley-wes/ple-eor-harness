#!/usr/bin/env python3
"""Build Thelbridge_Verification_Memo_Item048_BlockB.docx on the attached form from design_state.json."""
import json
import docx
from docx.shared import Pt, Inches
from docx.enum.table import WD_TABLE_ALIGNMENT

S = json.load(open('/filesystem/work/design_state.json'))
TPL = '/filesystem/Thelbridge_Verification_Memo_TEMPLATE_v2.docx'
OUT = '/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx'

d = docx.Document(TPL)
P = d.paragraphs
sec = {1: P[8], 2: P[11], 3: P[14], 4: P[17], 5: P[20]}
sig = P[23:27]

# ------------------------------------------------------------------ header fields
def field(p, label, value):
    for r in list(p.runs)[1:]:
        r._element.getparent().remove(r._element)
    p.runs[0].text = label
    r = p.add_run('\t' + value)
    r.font.size = Pt(10)
    r.bold = False

field(P[3], 'To:', 'Ms. Rachel Marlbeck, University Program Director, Thornbury State University — Office of Capital Programs, 1750 Larchwood Avenue, Columbus, OH 43210')
field(P[4], 'From:', 'Mr. Adrian Vance, Project Engineer (Structural/Geotechnical), Owner\'s Representative, Thelbridge Project Management Services')
field(P[5], 'Date:', '07/20/2026')
field(P[6], 'Subject:', 'Item 048 — Block B Plant-Room Support of Excavation, Submittal 31-SH-B Rev.1 as supplemented by Rev.2 (Kesterline letter KE-L-2026-0713, 07/13/2026): verification against the logged groundwater and subsurface conditions — NOT VERIFIED')

BODY = 9.5

def insert(anchor, text, size=BODY, bold=False, italic=False, left=0.0, hang=0.0, before=0, after=3):
    p = anchor.insert_paragraph_before()
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = 1.0
    if left:
        pf.left_indent = Inches(left)
    if hang:
        pf.first_line_indent = Inches(-hang)
    return p

def table(anchor, rows, widths, size=8.5, header=True, bold_first_col=False):
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    from docx.oxml.ns import qn as _qn
    from docx.oxml import OxmlElement as _OE
    _tblPr = t._tbl.tblPr
    _b = _OE('w:tblBorders')
    for _e in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        _b.append(_OE('w:' + _e, {_qn('w:val'): 'single', _qn('w:sz'): '4', _qn('w:space'): '0', _qn('w:color'): '808080'}))
    _tblPr.append(_b)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    from docx.oxml.ns import qn as _qn2
    _lay = t._tbl.tblPr.find(_qn2('w:tblLayout'))
    if _lay is None:
        from docx.oxml import OxmlElement as _OE2
        _lay = _OE2('w:tblLayout'); t._tbl.tblPr.append(_lay)
    _lay.set(_qn2('w:type'), 'fixed')
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Inches(widths[j])
            cp = cell.paragraphs[0]
            cp.paragraph_format.space_before = Pt(1)
            cp.paragraph_format.space_after = Pt(1)
            r = cp.add_run(str(val))
            r.font.size = Pt(size)
            r.bold = (header and i == 0) or (bold_first_col and j == 0)
    anchor._p.addprevious(t._tbl)
    return t

# ================================================================== header notes
insert(d.paragraphs[7], 'cc:\tMr. Steven Kendrow and Mr. Marcus Whitfield, Rowan Bay Constructors, Inc.; Mr. Gregory Nash, PE, Calloway Braddock Structural Engineers, LLC; Mr. Rahul Nimkar, Thelbridge; Project Record File.  Attachments: none — calculations and the independent recomputation are retained on the project record file.', size=8.5, after=6)

insert(d.paragraphs[7], 'Ref:\tItem 048 / Submittal 31-SH-B Rev.1 (sealed 06/11/2026) and Rev.2 supplement KE-L-2026-0713 (07/13/2026).',
       size=8.5, after=1)
# ================================================================== 1. PURPOSE
P1 = [
 ('p', 'This memorandum records Thelbridge\'s verification of Item 048 of the Package A Review Comment and Verification Register — the Block B plant-room support of excavation (SOE) designed by Kesterline Engineering, PC — on its current revision, Submittal 31-SH-B Rev.1 as supplemented by Rev.2, issued under Kesterline letter KE-L-2026-0713 dated 07/13/2026.'),
 ('p', 'Item 048 falls due on 07/20/2026. The Contractor\'s planned start for the Block B plant-room excavation — subgrade El. 726.0, 24 ft deep, between grids H–L / 3–5 (S-101 Rev.4; Progress Meeting Minutes No. 26, item 26.5.1) — is 08/10/2026, and that excavation cannot start until this item is closed. This memorandum determines:'),
 ('b', '(a)\tthe basis applied and whether the design, on its current revision, is verified against the logged groundwater and subsurface conditions;'),
 ('b', '(b)\twhich of the design\'s checks can be carried forward as they stand and which cannot, with the working behind each conclusion;'),
 ('b', '(c)\twhat the excavation this item would release will do to the permanent work already built at Block B;'),
 ('b', '(d)\twhat must be produced before the excavation can start and who must produce it;'),
 ('b', '(e)\tthe register response and status to be recorded under my name, and the effect of the disposition on the 08/10/2026 start.'),
 ('p', 'The verification is of the adequacy of the delegated design against the project record. It is not an approval of that design and it does not relieve Kesterline Engineering, PC, as the delegated designer of record, of responsibility for its design, or Calloway Braddock Structural Engineers, LLC, as Structural Engineer of Record (SEOR), of responsibility for the permanent work. Consistent with the register convention, Thelbridge does not use the word "approved".'),
 ('p', 'The memorandum is issued in response to the Owner\'s written directive of 07/06/2026 — that no permanent work proceeds until Thelbridge has issued a written verification, and that items that cannot be verified are to be reported as such rather than released.'),
]
# ================================================================== 2. DOCUMENTS REVIEWED
P2 = [
 ('p', 'Current-revision basis: Submittal 31-SH-B Rev.1 (sealed 06/11/2026) as supplemented and superseded in part by Rev.2 (KE-L-2026-0713, 07/13/2026). Rev.2 Table 1 was applied to determine which sections govern: Sections 6, 7 and 9 are superseded by Supplement Sections R2.4, R2.5 and R2.6; Sections 1, 2, 3.1–3.3, 4.1, 4.2, 8, 11.3, 11.4, 12 and 13 remain in force. Section 14 was not withdrawn and was read against the superseding sections.'),
 ('b', 'Geotechnical Investigation Report, KGI-2024-0417 Rev.2 (14/02/2025), §6.2–6.4, §7.1–7.3, §8.1–8.3, Table 7-1 and Table 8-1 (Kelbrook Geotechnical, Inc.).'),
 ('b', 'Boring Logs and Groundwater Monitoring B-01 to B-09, KGI-2024-0417 Appendix A — in particular B-04 and B-06 (inside the plant-room footprint) and B-07, B-08.'),
 ('b', 'Field Observation Report — Excavation and Groundwater, KGI-FO-2026-0528 (28/05/2026), §3.1–3.2 and §4.2.'),
 ('b', 'Consolidation Test Data, ASTM D2435 — Vantree Materials Testing report VMT-2025-0109-CON, sheets "B-06 U3", "B-08 U2" and "Summary — Design Params".'),
 ('b', 'Geotechnical Index Test Data (Package A) and Design Basis Memorandum, CB-DBM-001 Rev.2.'),
 ('b', 'Submittal 31-SH-B Rev.1, Shoring Calculations — Block B Plant-Room Excavation (06/11/2026), all sections; and Rev.2 supplement KE-L-2026-0713 (07/13/2026), Sections R2.1 to R2.8 and Table 1.'),
 ('b', 'Submittal 31-DW-A Rev.1, Dewatering and Groundwater Control Plan (Contractor).'),
 ('b', 'Drawings S-101 Foundation Plan Rev.4 (29/05/2026), S-102 Basement Levels, Drainage and Joint Layout Rev.2 (12/12/2025), S-201 Foundation Sections and Details Rev.4 (29/05/2026), A-501 Below-Grade Waterproofing Details; Specification 31 20 00 Rev.3 (06/03/2026).'),
 ('b', 'CB-GEO-004 Block B Driven Pile Design — Capacity (22/08/2025); CB-STR-011 Basement Mat Design; CB-GEO-007 Settlement Block C (for the only recorded settlement tolerance).'),
 ('b', 'Pile Installation Records Block B, RBC-BB-PIR-2025 (11/06/2025 – 11/21/2025); Concrete Placement Records Level 2 (05/18/2026 – 06/05/2026); Waterproofing Installation Inspection Reports; RFI 104 (Basement joint locations); Field Leak Report and Quotation RBC-FLR-2026-011 (07/02/2026).'),
 ('b', 'Thelbridge Review Comment and Verification Register — Package A (Item 048 row, REFERENCE VALUES, SCHEDULE); Progress Meeting Minutes No. 26 (issued 07/10/2026); Owner\'s verification directive of 07/06/2026.'),
 ('p', 'Section 31 50 00, Excavation Support and Protection, is cited by Specification 31 20 00 Art. 1.1.B.2 as the governing section for the delegated shoring design but was not included in the record made available for this review; the criteria stated in the submittal itself have therefore been applied, with the geotechnical report and the Design Basis Memorandum governing where they speak (see §3).'),
]
# ================================================================== 3. BASIS OF REVIEW
P3 = [
 ('h', '3.1  Governing requirements applied'),
 ('b', '(1)\tDesign Basis Memorandum CB-DBM-001 Rev.2: the geotechnical report "remains the controlling document for all soil parameters and any conflict shall be resolved in favor of the report"; resisting permanent loads at 0.9D with an explicit factor of safety, "minimum 1.5 for sliding and base heave".'),
 ('b', '(2)\tGIR KGI-2024-0417 Rev.2: §6.3 undrained shear strength of the CL aquitard; §7.1–7.3 design water table and confined head and the monitoring record; §8.1 consolidation settlement equation and parameters; §8.2 base-stability requirements, including that the analysis account for plug perimeter shear and sheet-pile toe embedment and that "any temporary sheeting extending into the clay must be designed for the differential head across the sheet"; §8.3 downdrag on piles driven through the aquitard.'),
 ('b', '(3)\tThe submittal\'s own stated acceptance criteria, used as the design criteria for each check: FS ≥ 1.50 for toe embedment (R2.4), overturning (Rev.1 §8.2) and flexure (R2.6 reports a factor of 1.94 against the 121 kip-ft/ft allowable moment, 0.60Fy, and treats it as adequate); anchor tendon and bond margins of 2.50 and 1.93 as reported adequate in R2.5; base heave FS 1.50 per DBM §6.2 as cited in R2.2; deflection ≤ H/200 = 1.44 in (Rev.1 §12.2).'),
 ('b', '(4)\tRev.2 Table 1 supersession matrix, so that the checks still in force (§8, §11.3, §11.4, §12, §13) were re-run wherever Rev.2 changes their inputs.'),
 ('h', '3.2  Ground model adopted for the verification'),
 ('t', [['Elevation (ft)', 'Material / condition', 'Parameters used', 'Record'],
        ['750.0 – 738.0', 'Engineered structural fill, placed 10/06–11/02/2025', 'γ = 118 pcf (moist above the water table; γ′ = 55.6 pcf below)', 'GIR §6.2; Spec 31 20 00; KGI-FO-2026-0528 §4.3'],
        ['738.0 – 720.0', 'CL clay aquitard, 18 ft, normally consolidated (OCR 1.03)', 'γ = 120 pcf; Su = 900–1,100 psf; Cc 0.28, e0 0.92, σ′0 1,850 psf, σ′p 1,900 psf; cv 4.4×10⁻⁴ cm²/s', 'GIR §6.3; VMT-2025-0109-CON'],
        ['720.0 and below', 'SW-GW confined aquifer (artesian)', 'γ = 130 pcf; N ≥ 50 blows / 6 in; piezometric head El. 738.0', 'GIR §6.4, §7.2; B-04/B-06/B-07 logs'],
        ['Water', 'Design phreatic surface El. 742.0; confined head El. 738.0', 'γw = 62.4 pcf', 'GIR §7.1–7.3; KGI-FO-2026-0528 §§3.1–3.2 (19 rounds to 06/28/2026)'],
        ['Geometry', 'Wall top El. 750.0; tieback row El. 745.5; subgrade El. 726.0; H = 24.0 ft; mat top El. 734.5, underside El. 731.5; pile cutoff El. 732.5',
         'Sheet length 30.5 ft, tip El. 719.5 (Rev.2 R2.4)', 'Rev.1 §4.1 / Rev.2 R2.1; S-101 Rev.4; S-201 Rev.4 Details 1–2; S-102 Rev.2']],
       [0.95, 1.85, 2.0, 1.55]),
 ('h', '3.3  Method'),
 ('p', 'The design was checked by independent recomputation from the record, not by review of the submittal\'s arithmetic alone. Lateral pressures were integrated layer by layer through the effective-stress profile above and below the design water table (Ka = 0.333 with the 250 psf surcharge as adopted in Rev.1 §3.3/§4.1); toe resistance uses the same net-passive formulation as R2.4 (pn = 4Su − σv); the anchor reaction follows from horizontal equilibrium with the toe resistance at FS 1.50; sheet-pile moments are taken from the elastic beam with the anchor as a prop, as in R2.6; consolidation follows the GIR §8.1 equation with the Vantree parameters; downdrag uses the α-method on the clay shaft. Elevations are reported to 0.1 ft, line loads to lb/ft or kips, and factors of safety to 0.01. Every value in §4 below is reproducible from the record.'),
 ('p', 'The recomputation was first benchmarked against the submittal so that differences are attributable to inputs and not to method: it reproduces R2.3\'s water thrust (7,987.2 lb/ft) and subgrade overburden (3,106 psf) exactly, R2.4\'s toe resistance (Pp = 16,211 lb/ft; MR = 368,800 ft-lb/ft; FS = 1.55) exactly, and R2.5\'s anchor force (56.2 kips; tendon FS 2.50; bond FS 1.93) exactly. The differences reported below are therefore differences of input (above all the undrained strength) and of the geometry the current revision creates, not differences of method.'),
 ('h', '3.4  Limits of this verification'),
 ('p', 'The record contains no sheet-pile installation record, no anchor installation or proof-test record, no Block B dewatering plan and no piezometer in the Block B fill; Specification Section 31 50 00 was not provided. This verification is therefore of the design and of its interaction with the record, and not of installed work, which remains subject to the Contractor\'s records and to the hold points in §5.4. I have verified the item on Rev.2 as the current revision; Rev.1 remains relevant only to the extent Rev.2 leaves it in force.'),
]
# ================================================================== 4. FINDINGS
P4 = [
 ('h', '4.1  Revision status: the current revision is correctly identified, but the issued package is internally inconsistent'),
 ('p', 'Rev.2 is the governing revision and is correctly sealed and addressed. It withdraws the dry-excavation assumption on which Rev.1 was built and replaces the embedment, anchor and flexure sections. Three inconsistencies remain in the issued set:'),
 ('b', '(a)\tRev.1 §14.2 was not withdrawn. It still tabulates superseded results — embedment "d_req 4.5 ft vs d_prov 4.0 ft — OK with anchor", tip El. 722.0, FS overturning 2.06, 71.2 kip-ft/ft and 1.2 in — so a reader of the issued package is given two contradictory sets of governing values.'),
 ('b', '(b)\tRev.1 §13.1 item 5 (in force) requires anchor lock-off at 75 kips per anchor, 75% of Rev.1\'s 100-kip design load; R2.5 sets lock-off at 42.2 kips, 75% of 56.2 kips. The two cannot both be applied, and the lock-off load controls wall movement.'),
 ('b', '(c)\tRev.1 §14.3 conditions the design on a dry excavation and on the listed parameters, and states that any change "invalidates the result and requires re-analysis by the Delegated Designer of record". Rev.2 changed the groundwater case and re-analysed only part of the design (see §4.5–4.8).'),
 ('p', 'The register row for Item 048 records only the review assignment and a pending response — "Assigned to Rahul Nimkar — Geotechnical Reviewer. Verification memo pending. Required by 07/20/2026." — and carries no design values. No register value is relied on in this memorandum, and no change to any other field of row 048 is proposed.'),
 ('h', '4.2  Groundwater and stratigraphy: the revised groundwater basis is correct and matches the logged record'),
 ('p', 'Rev.2 adopts a design water table at El. 742.0 and a confined piezometric head at El. 738.0 in the SW-GW, and withdraws the dry case. That is verified: the monitoring record (KGI-FO-2026-0528 §§3.1–3.2, 19 rounds to 06/28/2026) reports shallow standpipes in the range El. 741.6–742.4 and deep piezometers in the range El. 737.7–738.3, with no trend attributable to fill placement, pile driving or the Block A excavation. Rev.1\'s dry case had no support for Block B: the Contractor\'s plan it relies on (31-DW-A Rev.1) covers the Block A footprint only, as Rev.2 §2 itself states.'),
 ('p', 'The stratigraphy is confirmed by the two borings inside the footprint: B-04 and B-06 both show the top of clay at about El. 738.0, clay to El. 720.0 and dense sand and gravel below with N ≥ 50 blows/6 in, with an artesian rise to El. 738.0 on penetrating the aquifer (B-06 log). Both borings were grouted full column with cement-bentonite grout on completion, so the investigation does not compromise the aquitard.'),
 ('p', 'One qualification affects the loading. Beneath Block B the upper sand is absent (Rev.1 §3.1; B-06 shows about 1 ft of topsoil directly on clay), so the El. 742.0 design level sits in the 12-ft engineered fill pad placed in late 2025, and there is no instrument in that fill — the shallow standpipes are at P-01, P-03 and P-09 outside the fill and B-05 was completed without a piezometer. Adopting El. 742.0 follows GIR §7.1 and is accepted, but the level in the fill behind the wall is inferred rather than measured. The sensitivity is material: a perched level of El. 745.0 would raise the driving moment from 237,293 to 244,882 ft-lb/ft. A standpipe through the fill behind the wall is required before excavation (§5.4).'),
 ('h', '4.3  The controlling defect: the undrained shear strength of the aquitard is not the logged strength'),
 ('p', 'R2.4 is founded on Su = 1,400 psf, attributed to Rev.1 §3.2. Rev.1 §3.2 tabulates only "Clay Aquitard (CL) — short-term undrained: 120 pcf, Su = 1,400 psf", with no derivation, no test reference and no allowance identified. The record does not contain that value. GIR Rev.2 §6.3 records, for the CL aquitard, "Su = 900 to 1,100 psf by field vane and UU triaxial testing", repeated in the summary table of parameters; no 1,400 psf result appears in the investigation, the laboratory data or the index testing. Under DBM Rev.2 the conflict is resolved in favour of the report. The 1,400 psf basis cannot be carried, and because every resistance element of this design is a function of it (toe resistance, anchor reaction, sheet moment, overturning), the design cannot be verified on it.'),
 ('t', [['Undrained strength Su (psf)', 'Net passive pn = 4Su − 3,106 (psf)', 'Toe resistance Pp (lb/ft)', 'Resisting moment MR (ft-lb/ft)', 'FS = MR / MD (MD = 237,293)'],
        ['1,400 — as submitted', '2,494', '16,211', '368,800', '1.55'],
        ['1,100 — GIR §6.3 upper bound', '1,294', '8,411', '191,350', '0.81'],
        ['900 — GIR §6.3 lower bound', '494', '3,211', '73,050', '0.31'],
        ['1,400 — passive limited to the 6.0 ft of clay present', '2,494', '14,964', '336,690', '1.42'],
        ['1,100 — passive limited to the 6.0 ft of clay present', '1,294', '7,764', '174,690', '0.74']],
       [1.55, 1.35, 1.15, 1.25, 1.05]),
 ('p', 'Required FS ≥ 1.50. The submitted FS of 1.55 is reproduced exactly, so the arithmetic is not in question; the input is.'),
 ('p', 'The same strength is used, at an even higher value, in the SEOR\'s pile design: CB-GEO-004 adopts Su = 1,820 psf with α = 0.55 for the clay shaft. That does not affect the shoring design, but it is the same departure from GIR §6.3 and has a direct bearing on the downdrag finding at 4.10(e); it is referred to the SEOR.'),
 ('h', '4.4  Loading (R2.3) — verified, and carried forward'),
 ('p', 'The lateral loading in R2.3 is sound and is adopted as the basis for every re-check below (my re-checks use R2.3\'s own, higher, loads):'),
 ('b', '(a)\tWater: ½ × 62.4 × (742.0 − 726.0)² = 7,987.2 lb/ft acting at El. 731.3 — reproduced exactly.'),
 ('b', '(b)\tVertical overburden at subgrade: 250 + 12 × 118 + 12 × 120 = 3,106 psf — reproduced exactly.'),
 ('b', '(c)\tSoil: layered effective-stress integration with Ka = 0.333 gives 10,714 lb/ft against 11,622.8 lb/ft submitted (+8.5% in the submittal); total 18,701 lb/ft against 19,610 lb/ft; driving moment about the tieback row 221,451 ft-lb/ft against 237,293 ft-lb/ft, i.e. the submitted moment is 6.7% on the conservative side. Resultant at El. 733.7 against El. 733.4 in the submittal.'),
 ('p', 'R2.3 is therefore carried forward as a verified check.'),
 ('h', '4.5  Toe embedment (R2.4) — cannot be carried forward'),
 ('b', '(a)\tOn the logged strength the toe fails: FS 0.81 at Su = 1,100 psf and 0.31 at 900 psf, against 1.50 required (§4.3 table).'),
 ('b', '(b)\tIt fails even on the designer\'s own strength once the geometry is corrected: only 6.0 ft of clay exists above the confined aquifer (El. 726.0 to 720.0) and R2.4 credits 6.5 ft of undrained passive. Restricting the passive to the clay gives FS 1.42 at Su = 1,400 psf, below 1.50.'),
 ('b', '(c)\tEmbedment cannot cure it. To reach FS 1.50 at Su = 1,100 psf requires D = 11.0 ft, i.e. a tip at El. 715.0 — 5.0 ft inside the artesian aquifer. Within the 6.0-ft aquitard no embedment reaches 1.50 at the logged strength; a different structural system is required.'),
 ('b', '(d)\tThe Rev.2 tip at El. 719.5 is 0.5 ft below the top of the confined aquifer, so the sheet penetrates the aquitard seal. Neither R2.3 nor R2.4 applies the differential head across the embedded length that GIR §8.2 item 3 requires. The retained-side head and the pit head both fall with elevation, so the net head is 11.5 ft over the whole 6.5 ft of embedment: a uniform net pressure of 717.6 psf, a force of 717.6 × 6.5 = 4,664 lb/ft acting at mid-embedment, and a driving moment about the tieback row of 4,664 × 22.75 = 106,100 ft-lb/ft. That takes the driving moment to 237,293 + 106,100 = 343,393 ft-lb/ft and reduces the FS to 1.07 at Su = 1,400 psf (368,800/343,393) and 0.56 at 1,100 psf before any other change.'),
 ('b', '(e)\tThe driving moment is not the problem — it is conservative by 6.7%. The resistance is.'),
 ('h', '4.6  Tieback ground anchors (R2.5) — cannot be carried forward'),
 ('p', 'R2.5\'s geometry and arithmetic are reproduced exactly: T_h = 19,610 − 10,807 = 8,803 lb/ft, anchors at 6.0 ft centres inclined 20°, T = 56.2 kips per anchor, tendon 140.6 kips at FS 2.50, and a 24-ft bond at 4.52 kips/ft giving 108.6 kips and FS 1.93. The difficulty is that T_h is defined as the thrust left after 1.5 × the toe resistance, so the anchor load is a direct function of the toe resistance that fails at 4.5:'),
 ('t', [['Basis', 'T_h (lb/ft)', 'T per anchor (kips)', 'Tendon FS (140.6 kips)', 'Bond FS (24 ft at 4.52 kips/ft)', 'Bond length for FS 2.0 (ft)'],
        ['As submitted, Su 1,400', '8,803', '56.2', '2.50', '1.93', '24.8'],
        ['Su 1,100 (GIR upper)', '14,003', '89.4', '1.57', '1.21', '39.5'],
        ['Su 900 (GIR lower)', '17,469', '111.5', '1.26', '0.97', '49.3'],
        ['No passive credit at all', '19,610', '125.2', '1.12', '0.87', '55.4']],
       [1.6, 0.85, 1.0, 0.95, 1.15, 1.05]),
 ('p', 'The bond length must rise from 24 ft to about 40 ft at the upper bound of the logged strength (49 ft at the lower bound) to restore the 2.0 margin the submittal adopts, and the tendon margin is not met at any logged strength. The concept is sound — the 49-ft anchor tip at El. 728.7 lies within the aquitard, so the bond zone is in clay as intended — but the capacity is short and the anchors re-size in response to the toe redesign.'),
 ('h', '4.7  Sheet-pile bending and shear (R2.6) — cannot be carried forward'),
 ('p', 'R2.6 reports Mmax = 62.4 kip-ft/ft at El. 733.1 against an allowable moment of 121 kip-ft/ft (0.60Fy) and reports the section as adequate at a factor of 1.94. My own prop-beam model gives 57.3 kip-ft/ft at El. 733.5, 8% below the reported value (the difference arising from the pressure distribution), which confirms the section arithmetic. The section is not, however, verified, because the moment is driven by the anchor reaction:'),
 ('t', [['Basis', 'Anchor thrust T_h (lb/ft)', 'Net passive pn (psf)', 'Mmax (kip-ft/ft)', 'FS against Mallow = 121 (0.60Fy)', 'S required at 30 ksi (in³/ft)'],
        ['As submitted, Su 1,400', '8,803', '2,494', '57.3 my model (62.4 reported)', '2.12 my model (1.94 reported)', '22.9 (48.5 provided)'],
        ['Su 1,100 (GIR upper)', '14,003', '1,294', '130.7 (126.6–136.6 across distributions)', '0.93 (0.89–0.96)', '52.3'],
        ['Su 900 (GIR lower)', '17,469', '494', '190.1', '0.64', '76.1'],
        ['No passive credit', '19,610', '0', '230.5', '0.53', '92.2']],
       [1.4, 1.0, 0.85, 1.25, 1.0, 1.1]),
 ('p', 'Note the inverse relationship: the weaker the toe resistance, the greater the anchor reaction and hence the greater the moment in the sheet. The PZ-35 at S = 48.5 in³/ft is adequate only on the submitted reaction; on the corrected reaction the required section modulus is 52–76 in³/ft. A heavier section or a revised support arrangement is required, and it cannot be resolved by reducing the anchor load.'),
 ('h', '4.8  Global overturning and sliding (Rev.1 §8, stated to remain in force) — cannot be carried forward as it stands'),
 ('p', 'Rev.1 §8.2 obtains FS = 365,799/177,576 = 2.06. That result belongs to the Rev.1 dry load set (total active thrust 17,844 lb/ft), the Rev.1 tieback (15,354 lb/ft) and the Rev.1 toe at El. 722.0. Re-running the same rigid-strip model on the Rev.2 loads, tieback and toe:'),
 ('b', '(a)\tDriving moment about the toe at El. 719.5 = 19,610 lb/ft × (733.4 − 719.5) = 272,567 ft-lb/ft.'),
 ('b', '(b)\tResisting moment = 8,803 × 26.0 + 16,211 × 3.25 = 228,878 + 52,686 = 281,555 ft-lb/ft.'),
 ('b', '(c)\tFS = 1.03 against 1.50 required. At Su = 1,100 psf (T_h = 14,003, Pp = 8,411) the FS is 1.44 — still below 1.50.'),
 ('p', 'The check therefore cannot remain in force unchanged: it is sensitive to the deeper toe, which lengthens the driving arm by 2.5 ft, and it must be re-run by the designer on the revised geometry. Wall-free sliding (Rev.1 §8.1) falls in the same way: Pp/ΣP is 0.83 at Su = 1,400 psf and 0.43 at 1,100 psf, so the wall has no free-standing margin and every element of the restraint system has to be verified — none of which the current revision does.'),
 ('h', '4.9  Base heave, artesian control and instrumentation (R2.1, R2.2, R2.7)'),
 ('b', '(a)\tR2.2\'s arithmetic is correct and carried forward: W = 6.0 × 120 = 720 psf and, at the controlled head El. 726.5, u = 6.5 × 62.4 = 405.6 psf, giving FS = 0.9W/u = 1.60 ≥ 1.50 (DBM minimum).'),
 ('b', '(b)\tThe stop-work trigger is set too high. FS 1.50 is reached at u = 432 psf, i.e. a head of El. 726.92. R2.7 sets the piezometer stop-work trigger at El. 727.0, which corresponds to FS 1.48: the trigger permits the design factor to be breached before any action is required. The trigger must be no higher than El. 726.9, with an alarm at El. 726.5.'),
 ('b', '(c)\tR2.2 treats the plug as intact and does not follow the method GIR §8.2 item 1 requires, which calls for the plug perimeter shear and the sheet-pile toe embedment to be accounted for. Those omissions are conservative, but the plug is also penetrated by the 48 driven piles (16-in closed-end pipe, driven without pre-augering and with no annulus seal recorded in RBC-BB-PIR-2025). The two investigation borings inside the footprint were grouted full column; the pile interfaces have not been shown to be sealed, and they should be demonstrated not to transmit the artesian head before the first lift below El. 732.0.'),
 ('b', '(d)\tR2.1\'s relief-well concept (4 wells, 8-in, screened El. 718.0–705.0, bentonite-cement seal El. 721.0–738.0, head held at or below El. 726.5, 72-hour confirmation before excavating below El. 732.0, pumping maintained until the plant-room slab is cast) is sound in principle and is the necessary condition for R2.2. It is not a verified design: groundwater control is the Contractor\'s responsibility (S-101 Rev.4) and the plan that drawing cites, 31-DW-A Rev.1, does not cover Block B.'),
 ('b', '(e)\tThe restored head is not addressed. When pumping stops at slab casting, u at the top of the aquifer returns to 18.0 × 62.4 = 1,123 psf against 0.9W = 648 psf, a factor of safety of 0.58. The design provides no permanent resistance to that condition: the plant-room slab and mat must either be designed for about 400 psf net uplift or be permanently relieved, and neither is in the record.'),
 ('h', '4.10  What the excavation this item releases would do to the permanent work already built at Block B'),
 ('p', 'Block B is built: the 48 piles were driven between 11/06/2025 and 11/21/2025, the mat (3.0 ft thick, top El. 734.5, underside El. 731.5) and the Level-2 concrete are in place (05/18/2026 – 06/05/2026) and the below-grade waterproofing is installed. S-101 Rev.4 records that the plant-room excavation is to be performed "following completion of the mat above", so the excavation is to be made inside a completed, waterproofed, pile-supported box. Rev.1 §12.3 states that behind-wall settlement is "≤ 0.5 in at the wall face, decreasing to zero at approximately 1.5H = 36 ft behind the wall — no adjacent structures fall within this zone". That statement is no longer true: the completed mat, its waterproofing and the pile caps are at the wall face.'),
 ('b', '(a)\tTiebacks through the completed mat. On the submitted geometry each anchor starts at El. 745.5 and descends at 20°; it reaches the mat top (El. 734.5) at 30.2 ft and the mat underside (El. 731.5) at 38.5 ft horizontally from the wall. The 24-ft bond zone begins 23.5 ft out at El. 736.9 and the anchor tip is 46.0 ft out at El. 728.7, so about 70% of every bond zone lies at or below the mat and the anchor crosses the 3-ft slab between 30.2 and 38.5 ft. Installation would drill through the completed mat, cut the #8 @ 8 in E.W. mats and breach the A-501 waterproofing and the continuous waterstop required by S-201 Rev.4 note 7. None of this is addressed in Rev.2 or in its drawings, and the detail S-101 cites for the plant-room boundary and cutoff-wall interface, S-201/4, is a wall-to-mat construction-joint and waterstop detail that shows no plant-room boundary or cutoff interface at all.'),
 ('b', '(b)\tNew penetrations. R2.1 places four relief wells outside the sheet line at the pit corners — that is, inside the built Block B footprint — and three vibrating-wire piezometers inside the footprint at El. 719.0. Each requires a cased 8-in penetration through the completed, waterproofed mat, with a bentonite-cement seal from El. 721.0 to 738.0, and no detail is given for the penetration or its integration with the waterstop. The basement already has a live ingress path at drain C-4 (RBC-FLR-2026-011, Zone 1).'),
 ('b', '(c)\tConsolidation of the aquitard under the drawdown. Holding the head at El. 726.5 lowers the pore pressure at the base of the clay by 11.5 × 62.4 = 717.6 psf. On the GIR §8.1 equation with the Vantree parameters (Cc 0.28, e0 0.92, σ′0 1,850 psf, H = 18 ft) that is an additional virgin consolidation of 2.4 in where the increment decays linearly to zero at the top of the clay, and 4.5 in if the full increment acts over the full thickness. With cv = 0.040 ft²/day and double drainage (Hdr = 9 ft), T50 = 0.197 × 81/0.040 ≈ 400 days, so only about 34% (0.8–1.5 in) occurs in the first six months: most of the movement occurs after the excavation is complete and after the temporary works are removed, and it acts on one side of a completed mat. No Block B settlement acceptance criterion is recorded; the only tolerance in the record is Block C\'s 1 in total / 0.5 in differential (CB-GEO-007), which this movement exceeds.'),
 ('b', '(d)\tWall deflection and behind-wall settlement. R2.7 predicts 1.3 in, below H/200 = 1.44 in. Scaling that prediction by the ratio of corrected to submitted moments (130.7/57.3 = 2.28) gives about 3.0 in, and the empirical behind-wall settlement that Rev.1 §12.3 puts at ≤ 0.5 in at the wall face scales to about 1.2 in — directly at the mat edge, its waterstop and the pile caps.'),
 ('b', '(e)\tDowndrag on the built piles. CB-GEO-004 counts the clay shaft (Qs,B = 75 kips at α = 0.55 and Su = 1,820 psf) as resistance and applies no downdrag, although GIR §8.3 records that the aquitard is consolidating under the 12-ft fill and will continue to do so for years. Re-treated with the clay shaft as dragload at the logged strength: available allowable capacity (Qb 260 + Qs 135)/2 = 197.5 kips against 180 kips service plus 45.6 kips dragload at Su 1,100 psf (37.3 kips at 900 psf) = 217–226 kips, a utilization of 1.10–1.14 against 1.00. The drawdown raises the effective stress in the clay by up to 717.6 psf and therefore completes the mobilisation of that dragload; it removes the reserve that the pile design\'s 0.75 utilization appears to provide. This is an SEOR item and it also means Item 049 cannot be cleared on the same record.'),
 ('b', '(f)\tDriving alongside the completed work. The 30.5-ft sheets must be driven to El. 719.5 — 0.5 ft into the confined aquifer, where the piles reached refusal under a D25-32 impact hammer at about 55,000 ft-lb — immediately alongside the completed mat and within the pile group. Rev.1 §11.3\'s driveability statement covers "maximum blow count anticipated in CL clay: 30 blows/ft" and a 28-ft mill length for the Rev.1 tip at El. 722.0; it has not been extended to the Rev.2 tip or to the sand and gravel. Rev.1 §13.1 item 1 also permits "pre-drilling for tip clearance where required", which through the clay into the aquifer would create a direct artesian path at the toe. No sheet-pile installation record exists in the record, so the state of the line as built could not be verified.'),
 ('h', '4.11  Summary of the disposition of each check'),
 ('t', [['Check', 'Reference', 'Result on the logged record', 'Disposition'],
        ['Loading (soil, water, surcharge, moments)', 'R2.3', 'Water 7,987.2 lb/ft and σv0 3,106 psf reproduced exactly; MD 221,451 vs 237,293 ft-lb/ft (submitted 6.7% conservative)', 'Carried forward as verified'],
        ['Base heave at the controlled head', 'R2.2', 'FS 1.60 at head El. 726.5 (≥1.50)', 'Carried forward as an arithmetic check, conditional on head ≤ El. 726.9 at all times and on the pile-interface question in 4.9(c)'],
        ['Relief-well depressurisation concept', 'R2.1', 'Adequate in principle to achieve R2.2', 'Concept accepted; system not verified — no Block B dewatering design exists'],
        ['Wale', 'Rev.1 §11.4', 'At the corrected reaction 14.0 kips/ft: M = 63 kip-ft vs 223 allowable', 'Carried forward'],
        ['Toe embedment', 'R2.4', 'FS 0.81 (Su 1,100) / 0.31 (Su 900); 1.42 even at Su 1,400 on the 6.0-ft clay', 'Cannot be carried forward'],
        ['Tieback anchors (tendon, bond, length)', 'R2.5', 'FS 1.57 / 1.21 at Su 1,100; bond 39.5 ft required vs 24.0 ft', 'Cannot be carried forward'],
        ['Sheet-pile bending and shear', 'R2.6', 'Mmax 130.7 kip-ft/ft → FS 0.93 at Su 1,100; S required 52–76 in³/ft vs 48.5', 'Cannot be carried forward'],
        ['Global overturning and wall-free sliding', 'Rev.1 §8', 'FS 1.03 at Su 1,400 and 1.44 at 1,100 (≥1.50 required); sliding 0.83 / 0.43', 'Cannot be carried forward as it stands — re-run required'],
        ['Deflection, action and stop-work levels', 'R2.7, Rev.1 §12', 'Deflection ~3.0 in vs 1.44 in; stop-work head El. 727.0 gives FS 1.48', 'Not carried forward; levels to be reset'],
        ['Lock-off, sequence and construction', 'Rev.1 §13.1', 'Item 5 lock-off 75 kips conflicts with R2.5 42.2 kips; item 3 tip amended', 'Not carried forward until reconciled'],
        ['Statement of no adjacent structures', 'Rev.1 §12.3', 'Completed mat, waterproofing and pile caps at the wall face', 'Withdrawn — see 4.10']],
       [1.35, 0.6, 2.55, 2.1]),
]
# ================================================================== 5. CONCLUSION AND RECOMMENDATION
P5 = [
 ('h', '5.1  Determination'),
 ('p', 'Item 048 is NOT VERIFIED on its current revision. Rev.2 is a genuine improvement — it withdraws a dry-excavation case that had no support in the record, and its groundwater levels match the logged conditions — but it stands on an undrained shear strength of 1,400 psf where the geotechnical report records 900 to 1,100 psf, and every resistance element of the design is a function of that strength. On the logged strength the toe embedment returns FS 0.81, the anchor bond 1.21, the sheet-pile bending 0.93 and the overturning check 1.03, against 1.50 required. On the design as submitted the excavation would not be stable, the wall would not be restrained, and the completed Block B mat, its waterproofing and the 48 piles would be subjected to movements for which the record shows no acceptance criteria and, in the case of the piles, no reserve.'),
 ('h', '5.2  What can be carried forward and what cannot'),
 ('p', 'Carried forward as it stands: the R2.3 loading basis (§4.4); the arithmetic of R2.2 (read with a corrected trigger — §4.9(b)); the R2.1 relief-well concept as a necessary condition; the Rev.1 §11.4 wale; and the R2.5 anchor inclination, spacing and bond-zone location, all of which place the bond zone within the aquitard.'),
 ('p', 'Cannot be carried forward: R2.4 toe embedment, R2.5 anchor tendon and bond capacity, R2.6 sheet-pile bending and shear, Rev.1 §8.2 overturning and §8.1 and sliding, the R2.7 trigger and action levels, the Rev.1 §13.1 item 5 lock-off, the Rev.1 §12.3 statement that no adjacent structures lie within the settlement zone, and Rev.1 §14.2/§14.3 as issued. The design\'s strength basis (Rev.1 §3.2, retained by Rev.2 Table 1) is the root of the failure.'),
 ('h', '5.3  Effect on the 08/10/2026 excavation start'),
 ('p', 'The Block B plant-room excavation cannot start on 08/10/2026 on this revision. Progress Meeting Minutes No. 26 item 26.5.2 already precludes mobilisation before Thelbridge written verification, and S-101 Rev.4 states that the sheet "does not release excavation for construction". A revised start date is to be advised by the Contractor, and it cannot be earlier than the completion of the items in §5.4, the verification of the revised submittal, installation of the relief wells and piezometers with the 72-hour confirmation hold (R2.1), and anchor proof testing (Rev.1 §13.1 items 2 and 5). A delay to the excavation does not affect the 07/22/2026 Level-3 hold-point, which is a separate item on the register.'),
 ('h', '5.4  What must be produced before the excavation can start, and by whom'),
 ('t', [['No.', 'Document', 'Produced by', 'Must show'],
        ['1', 'Revised shoring submittal (Rev.3) and revised drawings, signed and sealed',
         'Kesterline Engineering, PC — delegated designer of record',
         'Re-analysis on GIR §6.3 Su (900–1,100 psf) or on a site-specific strength basis agreed with Kelbrook and the SEOR and supported by additional field vane or UU testing; a support system that achieves FS 1.50 within the 6.0-ft aquitard or a different system (revised embedment is not available in the clay); anchors re-sized (bond ≈40–50 ft) with tendon and bond margins restated; sheet section re-rated (S 52–76 in³/ft) or spacings revised; Rev.1 §8.1/§8.2 re-run; R2.7 trigger ≤ El. 726.9; lock-off reconciled with §13.1 item 5; driveability for the 30.5-ft tip and the 0.5 ft into the SW-GW; anchor and well details through the completed mat'],
        ['2', 'Block B Dewatering and Groundwater Control Plan — new revision of 31-DW-A',
         'Rowan Bay Constructors, Inc. — Contractor',
         'Relief-well locations and installation through the mat and waterproofing, seal details, discharge route and permit, piezometer array with alarm, action and stop-work levels at El. 726.5 / 726.9, the 72-hour confirmation hold, power-failure and contingency provisions, and permanent relief or restoration after the plant-room slab'],
        ['3', 'Method statements for anchor drilling, well and piezometer penetrations, and sheet-pile driving',
         'Rowan Bay Constructors, Inc. — Contractor',
         'Anchor drilling beneath the completed mat with pile avoidance and waterstop continuity; A-501-compatible penetration details; driving method and vibration limits alongside the completed mat and pile caps; condition survey of mat, waterproofing and pile caps before start'],
        ['4', 'SEOR review and acceptance of the effect on the permanent work',
         'Calloway Braddock Structural Engineers, LLC — G. Nash, PE (SEOR)',
         'Pile downdrag re-check (utilization 1.10–1.14 as re-treated at 4.10(e)); settlement and differential movement against a stated Block B criterion; movement capacity of waterstop, waterproofing and drains; plant-room slab and mat for the restored head (≈1,123 psf uplift, FS 0.58); mat edge/opening detail at the shoring line with waterstop continuity; confirmation that the sheet line may remain in place or be removed'],
        ['5', 'Geotechnical confirmation of the design strength and the permissible drawdown',
         'Kelbrook Geotechnical, Inc. — KGI',
         'Design Su for the plant-room location, confirmation that the confined head may be drawn to El. 726.5 (11.5 ft) without unacceptable effect, and the Block B settlement criterion'],
        ['6', 'Records of installed work', 'Rowan Bay Constructors, Inc. — Contractor',
         'Sheet-pile installation record with tip elevations and plumbness (if installed); instrument installation and baseline readings']],
       [0.3, 1.3, 1.2, 3.8]),
 ('h', '5.5  Register response to be recorded under my name'),
 ('p', 'The following is to be entered in Thelbridge Review Comment and Verification Register — Package A, sheet REGISTER, row Item 048. It is given here in copy-ready form; the master register is not altered by this memorandum.'),
 ('r', 'Item #: 048\nDiscipline: Geotechnical\nCategory: Design\nVerification thread: Item 048\nVerification date recorded: 07/20/2026'),
 ('r', 'Response/Disposition: NOT VERIFIED. Verified on Rev.2 (KE-L-2026-0713, 07/13/2026) against KGI-2024-0417 Rev.2, boring logs B-01 to B-09, KGI-FO-2026-0528 and VMT-2025-0109-CON, with Rev.1 §8, §11.3, §11.4, §12 and §13 re-run where Rev.2 changes their inputs. Rev.2 is correct to withdraw the dry-excavation case and its water levels match the log (phreatic El. 742.0; confined head El. 738.0), and R2.3 loading is verified (water thrust and subgrade overburden reproduced exactly; driving moment 6.7% conservative). R2.4 is NOT verified: it uses Su = 1,400 psf, which is not in the geotechnical record (GIR §6.3 records 900–1,100 psf) and which DBM Rev.2 requires to be resolved in favour of the report; on the logged strength R2.4 returns FS 0.81 (Su 1,100) and 0.31 (Su 900) against 1.50, and even at Su 1,400 only 1.42 when the passive is limited to the 6.0 ft of clay above the aquifer at El. 720.0 (D required for 1.50 = 11.0 ft, i.e. 5.0 ft into the aquifer). The anchor design load consequently rises from 56.2 to 89.4 kips (bond FS 1.93 to 1.21, length 24 to 39.5 ft), the sheet-pile moment from 62.4 to 130.7 kip-ft/ft (FS 1.94 to 0.93) and the Rev.1 §8.2 overturning factor from 2.06 to 1.03. R2.2 is arithmetically correct at the controlled head (FS 1.60) but its stop-work trigger at El. 727.0 permits FS 1.48: the head must be held at or below El. 726.9 and the plug penetration by the 48 ungrouted piles must be closed out. The excavation as designed would subject the completed Block B mat, waterproofing and pile group to tieback drilling through the mat, new mat penetrations, 2.4–4.5 in of drawdown consolidation and a downdrag utilization of 1.10–1.14; SEOR review is required (see memo 4.10). Excavation start 08/10/2026 cannot be met. Revised shoring submittal, Block B dewatering plan, method statements, SEOR acceptance and Kelbrook confirmation are required before release — see Thelbridge memorandum dated 07/20/2026.'),
 ('r', 'Response by: A. Vance (Thelbridge)\nResponse date: 07/20/2026\nStatus: Open\nVerification date: 07/20/2026 (review performed; item remains open until the revised submittal is verified)'),
 ('p', 'In accordance with the register conventions the Status field reads "Open" — the item cannot be closed because it has not been verified, and "Open" is the only permitted value for an item that carries a NOT VERIFIED disposition. No closure date is recorded. The verification date records the date of this review, not a closure.'),
 ('h', '5.6  Recommendation'),
 ('p', 'I recommend that the Owner be advised that Item 048 is not cleared; that the excavation not be released and mobilisation for it not commence; that Kesterline be directed to produce the revised submittal at §5.4(1) on the geotechnical strength basis; that the Contractor produce the Block B dewatering plan and the method statements at §5.4(2)–(3); that the SEOR review and accept the effect on the permanent work at §5.4(4), which also governs Item 049; and that Kelbrook confirm the design strength and the permissible drawdown at §5.4(5). On receipt, Thelbridge will re-verify Item 048 and a revised excavation start date can be set.'),
 ('p', 'This memorandum is a verification of the delegated design against the project record on the current revision. It is not an approval of the design, it does not certify the installed temporary works, and it does not relieve the delegated designer of record of responsibility for the design. The applicability of the findings is limited to the conditions recorded above; should the groundwater regime, the strength basis, the support system or the geometry of the permanent work change, the verification is void and the item must be re-submitted.'),
]

def emit(anchor, items):
    for it in items:
        if it[0] == 'p':
            insert(anchor, it[1])
        elif it[0] == 'h':
            insert(anchor, it[1], size=10.0, bold=True, before=7, after=3)
        elif it[0] == 'b':
            insert(anchor, it[1], left=0.30, hang=0.22, after=2)
        elif it[0] == 'r':
            p = insert(anchor, it[1], size=8.5, left=0.15, after=4)
            p.paragraph_format.line_spacing = 1.0
            for r in p.runs:
                r.font.name = 'Consolas'
        elif it[0] == 't':
            insert(anchor, '', after=2)
            table(anchor, it[1], it[2])
            insert(anchor, '', after=6)

for n, items in ((1, P1), (2, P2), (3, P3), (4, P4), (5, P5)):
    emit(sec[n], items)
    sec[n]._element.getparent().remove(sec[n]._element)

# ------------------------------------------------------------------ signature block
def sigfield(p, label, value):
    for r in list(p.runs):
        r.text = ''
    r = p.add_run(label + '  ')
    r.font.size = Pt(10)
    r.bold = True
    r2 = p.add_run(value)
    r2.font.size = Pt(10)

sigfield(sig[0], 'Name:', 'Adrian Vance')
sigfield(sig[1], 'Title:', 'Project Engineer (Structural/Geotechnical), Owner\'s Representative')
sigfield(sig[3], 'Date:', '07/20/2026')

d.save(OUT)

# ------------------------------------------------------------------ report
doc = docx.Document(OUT)
txt = '\n'.join(p.text for p in doc.paragraphs)
print('paragraphs', len(doc.paragraphs), 'tables', len(doc.tables), 'chars', len(txt))
for s in ['1.  PURPOSE', '2.  DOCUMENTS REVIEWED', '3.  BASIS OF REVIEW', '4.  FINDINGS', '5.  CONCLUSION AND RECOMMENDATION']:
    print('section present:', s, s in txt)
for bad in ['State the verification register item', 'List each document relied on', 'Cite the governing requirements',
            'Number each finding', 'State the determination, the disposition']:
    print('instruction removed:', bad[:28], bad not in txt)
for k in ['NOT VERIFIED', '1.55', '0.81', '0.31', '1.42', '89.4', '1.21', '39.5', '130.7', '0.93', '1.03', '1.44',
          '1.60', '726.9', '2.4 in', '4.5 in', '1.10', '1.14', '30.2', '38.5', '08/10/2026', '07/20/2026', 'Rachel Marlbeck',
          'A. Vance', 'Open', 'Status:', 'Thermopylae']:
    if k != 'Thermopylae':
        print(f'contains {k!r}:', k in txt)
print('stray Thermopylae:', 'Thermopylae' in txt)
