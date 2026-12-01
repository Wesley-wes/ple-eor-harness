# -*- coding: utf-8 -*-
"""Builds Thelbridge_Verification_Memo_Item051_BlockC.docx from Thelbridge_Verification_Memo_TEMPLATE_v1.docx
using design_state.json as the single source of truth for every number."""
import json, copy
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

S = json.load(open('/filesystem/work/design_state.json'))
C, P, M, FT = S['calc'], S['params'], S['monitor'], S['footings']
TEMPLATE = '/filesystem/Thelbridge_Verification_Memo_TEMPLATE_v1.docx'
OUT = '/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx'

doc = Document(TEMPLATE)
paras = list(doc.paragraphs)
proto_body = copy.deepcopy(paras[8]._p)      # normal body paragraph
proto_head = copy.deepcopy(paras[7]._p)      # section heading
sig_divider, sig_name, sig_title, sig_org, sig_date = paras[22], paras[23], paras[24], paras[25], paras[26]

# ---------- helpers ----------
FONT = 'Calibri'
def _mk(tag='w:p', base=None):
    el = copy.deepcopy(base) if base is not None else OxmlElement(tag)
    for ch in list(el):
        if ch.tag != qn('w:pPr'):
            el.remove(ch)
    return el

def _run(el, text, bold=False, size=20, italic=False, color=None):
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
    f = OxmlElement('w:rFonts')
    for a in ('w:ascii','w:hAnsi','w:cs','w:eastAsia'): f.set(qn(a), FONT)
    rPr.append(f)
    if bold:
        rPr.append(OxmlElement('w:b')); rPr.append(OxmlElement('w:bCs'))
    if italic:
        rPr.append(OxmlElement('w:i')); rPr.append(OxmlElement('w:iCs'))
    if color:
        c = OxmlElement('w:color'); c.set(qn('w:val'), color); rPr.append(c)
    sz = OxmlElement('w:sz'); sz.set(qn('w:val'), str(size)); rPr.append(sz)
    szcs = OxmlElement('w:szCs'); szcs.set(qn('w:val'), str(size)); rPr.append(szcs)
    r.append(rPr)
    t = OxmlElement('w:t'); t.set(qn('xml:space'), 'preserve'); t.text = text; r.append(t)
    el.append(r)
    return r

def _ppr(el, before=0, after=120, left=0, hanging=0, keep=False, line=None):
    pPr = el.find(qn('w:pPr'))
    if pPr is None:
        pPr = OxmlElement('w:pPr'); el.insert(0, pPr)
    for tag in ('w:spacing','w:ind','w:keepNext'):
        e = pPr.find(qn(tag))
        if e is not None: pPr.remove(e)
    sp = OxmlElement('w:spacing')
    sp.set(qn('w:before'), str(before)); sp.set(qn('w:after'), str(after))
    if line:
        sp.set(qn('w:line'), str(line)); sp.set(qn('w:lineRule'), 'auto')
    pPr.append(sp)
    if left or hanging:
        ind = OxmlElement('w:ind'); ind.set(qn('w:left'), str(left)); ind.set(qn('w:hanging'), str(hanging))
        pPr.append(ind)
    if keep: pPr.append(OxmlElement('w:keepNext'))

cursor = paras[6]._p
def para(runs, before=0, after=120, left=0, hanging=0, keep=False):
    """runs = str or list of (text, bold) / (text, bold, italic)"""
    global cursor
    el = _mk(base=proto_body)
    _ppr(el, before, after, left, hanging, keep)
    if isinstance(runs, str): runs = [(runs, False)]
    for item in runs:
        if len(item) == 2: txt, b = item; it = False
        else: txt, b, it = item
        _run(el, txt, bold=b, size=20, italic=it)
    cursor.addnext(el); cursor = el
    return el

def heading(text):
    global cursor
    el = _mk(base=proto_head)
    _ppr(el, before=300, after=100, keep=True)
    _run(el, text, bold=True, size=21)
    cursor.addnext(el); cursor = el
    return el

def bullet(runs, size=20):
    global cursor
    el = _mk(base=proto_body)
    _ppr(el, before=0, after=80, left=400, hanging=220)
    _run(el, '•\u2003', size=size)
    if isinstance(runs, str): runs = [(runs, False)]
    for item in runs:
        txt, b = (item[0], item[1]) if len(item) > 1 else (item[0], False)
        _run(el, txt, bold=b, size=size)
    cursor.addnext(el); cursor = el

def _borders(t):
    tblPr = t._tbl.tblPr
    b = OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e = OxmlElement('w:'+edge)
        e.set(qn('w:val'),'single'); e.set(qn('w:sz'),'4'); e.set(qn('w:space'),'0'); e.set(qn('w:color'),'7F7F7F')
        b.append(e)
    tblPr.append(b)
    mar = OxmlElement('w:tblCellMar')
    for side,val in (('top',28),('bottom',28),('left',72),('right',72)):
        e = OxmlElement('w:'+side); e.set(qn('w:w'),str(val)); e.set(qn('w:type'),'dxa'); mar.append(e)
    tblPr.append(mar)

def shade(cell, hexcol='E8E8E8'):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), hexcol)
    tcPr.append(sh)

def table(rows, widths, header=True, size=17, align_right_from=None):
    global cursor
    spacer = _mk(base=proto_body); _ppr(spacer, 0, 0); cursor.addnext(spacer); cursor = spacer
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    _borders(t)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr
    w = OxmlElement('w:tblW'); w.set(qn('w:type'), 'dxa'); w.set(qn('w:w'), str(int(sum(widths)*1440))); tblPr.append(w)
    # layout fixed
    lay = OxmlElement('w:tblLayout'); lay.set(qn('w:type'), 'fixed'); tblPr.append(lay)
    for ri, row in enumerate(rows):
        tr = t.rows[ri]
        if header and ri == 0:
            trPr = tr._tr.get_or_add_trPr(); th = OxmlElement('w:tblHeader'); trPr.append(th)
        for ci, val in enumerate(row):
            cell = tr.cells[ci]
            cell.width = Inches(widths[ci])
            p = cell.paragraphs[0]
            pPr = p._p.get_or_add_pPr()
            sp = OxmlElement('w:spacing'); sp.set(qn('w:before'), '30'); sp.set(qn('w:after'), '30'); pPr.append(sp)
            if align_right_from is not None and ci >= align_right_from and ri > 0:
                jc = OxmlElement('w:jc'); jc.set(qn('w:val'), 'center'); pPr.append(jc)
            txt = str(val)
            _run(p._p, txt, bold=(header and ri == 0), size=size)
            if header and ri == 0: shade(cell)
    cursor.addnext(t._tbl); cursor = t._tbl
    after = _mk(base=proto_body); _ppr(after, 0, 60); t._tbl.addnext(after); cursor = after
    return t

def caption(text):
    global cursor
    el = _mk(base=proto_body)
    _ppr(el, before=120, after=60, keep=True)
    _run(el, text, bold=True, size=18)
    cursor.addnext(el); cursor = el

# ---------- header block ----------
def set_field(p, label, value):
    for r in list(p.runs)[1:]:
        r._r.getparent().remove(r._r)
    _run(p._p, '\t' + value, size=20)

set_field(paras[3], 'To:', f'{S["memo"]["to"]} — {S["memo"]["to_org"]}')
set_field(paras[4], 'From:', f'{S["memo"]["from"]} — {S["memo"]["from_org"]}')
set_field(paras[5], 'Date:', S['memo']['date'])
set_field(paras[6], 'Subject:', S['memo']['subject'])
# add Cc line after Subject
cc = _mk(base=proto_body)
_ppr(cc, 0, 160)
_run(cc, 'Cc:', bold=True, size=20); _run(cc, '\t' + S['memo']['cc'], size=20)
paras[6]._p.addnext(cc)

# add Reference line for the register item
ref = _mk(base=proto_body)
_ppr(ref, 0, 200)
_run(ref, 'Reference:\t', bold=True, size=20)
_run(ref, 'Thelbridge Review Comment and Verification Register — Package A, Item 051 '
         '(Geotechnical / Design; raised 07/10/2026; verification required 07/20/2026)', size=20)
cc.addnext(ref)

# remove template heading/instruction paragraphs 7..21 (kept: 0-6, 22-26)
for p in paras[7:22]:
    p._p.getparent().remove(p._p)
cursor = ref

# ================= 1. PURPOSE =================
heading('1.  PURPOSE')
para('This memorandum records the verification of Item 051 of the Thelbridge Review Comment and Verification '
     'Register — Package A. The item was raised by the writer on 07/10/2026 in the Geotechnical discipline, Design '
     'category, and is required in signed form by 07/20/2026, two days before the contractual hold-point of '
     '07/22/2026. In the register\u2019s terms it requires the Block C spread-footing foundations to be verified for '
     'long-term settlement over the compressible CL clay (Cc 0.28, e0 0.92, \u03c3\u2032p 1,900 psf; 18 ft layer) with a '
     'stress increase \u0394\u03c3 of 900 psf at mid-layer, against the settlement tolerance of 1 in total and 0.5 in '
     'differential; it requires the settlement analysis to be confirmed as complete and reconciled against those '
     'tolerances; and it requires the analysis to be correlated with the monitoring reading of 0.61 in cumulative '
     'settlement on 06/26/2026.')
para([('The determination is NOT VERIFIED (design review). ', True),
      ('The long-term consolidation settlement of the clay beneath the Block C footings — the governing settlement '
       'mechanism, and the one the Geotechnical Investigation Report requires the Engineer of Record to compute — has '
       'not been computed in the design calculation on which the foundation design rests: Sheet 4 of CB-GEO-007 Rev.0 '
       'is blank. Performed as the report directs, and with the parameters the calculation itself adopts, that '
       f'settlement is {C["Sc740"]["lo"]:.1f} in to {C["Sc740"]["hi"]:.1f} in depending on footing, against a permitted total of '
       f'{S["criteria"]["total_in"]:.1f} in, and the corresponding long-term differential is {C["diff740"]:.1f} in against a permitted '
       f'{S["criteria"]["diff_in"]:.1f} in over {S["criteria"]["gauge_ft"]:.0f} ft. The monitoring record is consistent with an ongoing and '
       'still-accelerating settlement process, and on its present trend the 1.0-in total tolerance is exhausted between '
       'mid-September and early December 2026. Item 051 cannot be closed on or before 07/20/2026. Section 5 records the '
       'actions required before it can be closed and the party required to produce each.', False)])
para([('Scope and limits. ', True),
      ('This verification addresses the geotechnical serviceability of the Block C spread footings against Specification '
       'Section 31 20 00 Article 3.6, as designed and as constructed to date. It does not re-verify bearing capacity, the '
       'structural design of the footings or the structure they carry, or the settlement of Blocks A and B, and it does not '
       'extend to monitoring readings after 06/26/2026. The determination is the writer\u2019s as Geotechnical Reviewer; '
       'design responsibility, including any redesign, remains with the Engineer of Record.', False)])

# ================= 2. DOCUMENTS REVIEWED =================
heading('2.  DOCUMENTS REVIEWED')
para('The documents listed below were reviewed in the revisions stated, those being the revisions in force at the date '
     'of this memorandum. Sheet, article and sheet-reference citations in Section 4 are to these documents.')
docs = [
 ('Geotechnical Investigation Report, Birchwood Village Package A — §4.2, §5.1–5.2 and Table 5-1, §6.2–6.3, §7, §8.1 and Table 8-1, §9.1, §9.3', 'KGI-2024-0417 Rev.2', '02/14/2025'),
 ('Boring Logs and Groundwater Monitoring, B-01 to B-09 (incl. completion summary)', 'Appendix A to KGI-2024-0417 Rev.2', '2025'),
 ('One-Dimensional Consolidation Testing (ASTM D2435), specimens B-06 U3 and B-08 U2', 'VMT-2025-0109-CON Rev.0', '01/09/2025'),
 ('Geotechnical Laboratory Index Test Data, B-01 to B-09 (incl. Summary — Design Unit Weights)', 'VMT-2024-0917-PkgA-INDEX', '01/09/2025'),
 ('Block C Spread Footing Settlement — calculation, Sheets 1 to 5', 'CB-GEO-007 Rev.0 (Firm No. CB-24-118)', '09/30/2025'),
 ('Design Basis Memorandum — §1, §7.3, §9', 'CB-DBM-001 Rev.2', '11/14/2025'),
 ('Foundation Plan — Blocks A/B/C (Block C spread footings; General Foundation Notes)', 'S-101 Rev.4', '05/29/2026'),
 ('Foundation Sections and Details — Detail 3, Typical Spread Footing, Block C', 'S-201 Rev.4', '05/29/2026'),
 ('Earth Moving — Article 3.6, Settlement Tolerance', 'Section 31 20 00 Rev.3', '03/06/2026'),
 ('Settlement Monitoring Records — Block C (15 rounds; Cover, Monitoring Points, Readings, Notes)', 'SM-BLKC-2026-Rev14', '12/12/2025–06/26/2026'),
 ('Settlement Monitoring Program — Block C (submittal; received 12/03/2025, reviewed 12/15/2025)', '31-BM-B', '12/03/2025'),
 ('Field Observation Report — Excavation and Groundwater, §3.1–3.2 and §5 (groundwater regime)', 'KGI-FO-2026-0528', '05/28/2026'),
 ('Pre-Pour Reinforcement and Cover Inspection Sheet — Item 6, Block C spread footings (retro-entry 12/03/2025)', 'TPM-PP-2026-07', '07/13/2026'),
 ('Progress Meeting Minutes No. 26 — Item 26.4 and Item 26.7.1 (Block C monitoring cadence)', 'Minutes 026', '07/09/2026'),
 ('Monthly Progress Report No. 14 — §5.5, Block C structural progress and settlement notes', 'MPR No. 014', '07/06/2026'),
 ('Verification Register — Package A: Register (Item 051), Reference Values, Reviewer Assignments, Schedule', 'Register workbook', 'last updated 07/15/2026'),
 ('Owner\u2019s written verification directive (reporting requirement for Items 048–057)', 'Marlbeck to Vance', '07/06/2026'),
]
rows = [['Document', 'Number / revision', 'Date']] + [list(d) for d in docs]
table(rows, [4.25, 1.55, 0.85], size=16)
para('The register\u2019s Reference Values sheet was checked against the source documents and agrees where the two '
     'overlap (Cc 0.28, e0 0.92, \u03c3\u2032p 1,900 psf, \u0394\u03c3 900 psf, tolerances 1.0 in total and 0.5 in differential, latest '
     'reading 0.61 in on 06/26/2026). The register records those values as descriptive facts; its Reference Values sheet '
     'is not itself a check of their use. The Item 051 entry itself (REGISTER sheet, row 53) was read in full and Section 1 '
     'follows it: discipline Geotechnical, category Design, raised by R. Nimkar on 07/10/2026, response \u201cAssigned to Rahul Nimkar '
     '\u2014 Geotechnical Reviewer. Verification memo pending. Required by 07/20/2026.\u201d, status Open, verification date \u201c\u2014\u201d.', after=120)

# ================= 3. BASIS OF REVIEW =================
heading('3.  BASIS OF REVIEW')
para([('3.1  Governing requirements.', True), (' The requirements below are applied by number in Section 4.', False)], before=60)
reqs = [
 ('R1', 'Settlement tolerance. Specification Section 31 20 00 Rev.3, Article 3.6.A: \u201cTotal settlement 1.0 in maximum; '
        'differential settlement 0.5 in maximum over 30 ft.\u201d'),
 ('R2', 'Trigger and load restriction. Article 3.6.B: the tolerances \u201capply to the completed foundation system as constructed '
        'on the accepted subgrade and structural fill delivered under this Section. Where predicted or monitored settlements '
        'exceed the tolerances of Paragraph A, the Structural Engineer of Record shall be notified in writing and no additional '
        'load shall be applied until a written disposition is issued.\u201d'),
 ('R3', 'Monitoring and reporting. Article 3.6.C: readings \u201cshall be taken and transmitted to the Owner\u2019s Representative '
        'Engineer at the frequency indicated. Cumulative settlement approaching either tolerance of Paragraph A shall be reported '
        'immediately.\u201d'),
 ('R4', 'Design basis and precedence. Design Basis Memorandum CB-DBM-001 Rev.2, §7.3: Block C \u201cis founded on isolated spread '
        'footings bearing on the upper sand (SP-SM) above the compressible CL clay layer. Settlement of the clay layer is a '
        'serviceability consideration and is checked in CB-GEO-007 \u2026 with tolerances established in Spec 31 20 00 Article 3.6 '
        '(total 1.0 in, differential 0.5 in).\u201d Section 1 of the same memorandum states that the design basis \u201cgoverns all '
        'Package A calculations, drawings, and specifications issued by the Engineer of Record and controls the interpretation of '
        'subordinate design documents where a conflict arises.\u201d'),
 ('R5', 'Obligation to compute consolidation settlement. GIR Rev.2 §9.1 (Block C — Spread Footings): the Structural Engineer of '
        'Record \u201cmust explicitly compute consolidation settlement of the clay under the stress increase q at mid-depth of the '
        'clay caused by each governing footing, using the parameters in Table 5-1\u201d; \u201cthe computed settlement must be '
        'reconciled against the total-and-differential settlement tolerances specified in the project structural criteria\u201d; and '
        '\u201cif computed settlement exceeds tolerance, footing sizes may be adjusted to reduce the stress increase, footings may be '
        'combined into a mat, or a deep-foundation alternative may be considered.\u201d'),
 ('R6', 'Method and parameters. GIR Rev.2 §8.1 and Table 5-1: Sc = Cc\u00b7H/(1+e0)\u00b7log10[(\u03c3\u20320+q)/\u03c3\u20320], with virgin compression '
        'governing where q exceeds (\u03c3\u2032p \u2212 \u03c3\u20320) \u2248 50 psf; Cc 0.28, Cr 0.045, e0 0.92, H 18 ft (El. 738.0 to El. 720.0), '
        '\u03c3\u20320 1,850 psf at mid-depth El. 729.0, \u03c3\u2032p 1,900 psf, OCR 1.03, \u03b3 120 pcf; cv 0.042 ft\u00b2/day (VMT-2025-0109-CON). '
        'GIR §6.3 states that these parameters \u201care used for all settlement and downdrag analyses.\u201d'),
 ('R7', 'Foundation geometry as issued. S-201 Rev.4, Detail 3: Block C typical spread footing 7\u2032-6\u2033 \u00d7 7\u2032-6\u2033 in plan, 2\u2032-0\u2033 thick, '
        'top of footing El. 748.0, underside El. 746.0, 4,000 psf net allowable bearing; note \u201cRefer to CB-GEO-007 for settlement '
        'calculation basis.\u201d S-101 Rev.4 refers the bottom-of-footing elevation to S-201/3 and, by General Foundation Note 5, '
        'requires foundation subgrades to be \u201cinspected and accepted by the Geotechnical Consultant prior to placement of '
        'blinding concrete or reinforcement.\u201d'),
]
for k, t in reqs:
    el = para([(k + '   ', True), (t, False)], before=0, after=90, left=520, hanging=520)
para([('3.2  Basis of review applied.', True)], before=140)
steps = [
 ('(a)', 'Completeness. Whether CB-GEO-007 discharges R4 and R5: is the long-term settlement computed at all, and is it '
         'compared with R1 on the gauge R1 specifies?'),
 ('(b)', 'Independent recomputation. The consolidation settlement was recomputed from the raw parameters in GIR Table 5-1 / '
         'VMT-2025-0109-CON using the §8.1 expression of R6, at the recorded \u0394\u03c3 and across the range of \u0394\u03c3 implied by the '
         f'calculation\u2019s own footing schedule. Before it was applied, the recomputation was checked against GIR Table 8-1 at all '
         'five tabulated stress increases and reproduced every one of them (100/300/600/1,000/1,200 psf \u2192 0.7/2.1/3.8/5.9/6.8 in), '
         'which confirms both the expression and the transcription of the parameters.'),
 ('(c)', 'Stress distribution. \u0394\u03c3 at mid-depth of the clay (El. 729.0) was computed by linear-elastic Boussinesq superposition '
         'over the twelve footings of CB-GEO-007 Sheet 2, at their recorded sizes, net bearing pressures and 24 ft \u00d7 26 ft grid, '
         'for a receiver at the centre of each footing. Each footing was taken as a uniformly loaded flexible square acting at the '
         'ground surface, no allowance being made for embedment or for footing stiffness (the calculation of record makes none), its '
         'contribution obtained from Newmark corner influence factors summed over the four quadrants about the receiver. Two '
         'independent implementations were run \u2014 that corner-influence superposition, and direct numerical integration of the '
         'Boussinesq point-load kernel over each loaded area \u2014 and they agree to within 0.01% at every footing at both founding '
         'elevations; the corner-influence implementation reproduces the closed-form value at the centre of a square footing at '
         'z/B = 1 (\u0394\u03c3/q = 0.336). The group contribution is modest at the calculated elevation because the footings are small '
         'relative to the depth and widely spaced: at F-C6 the footing itself contributes '
         f'{C["bouss"]["own740"]:,} psf (a centre influence factor of {C["bouss"]["own740"]/3730:.3f} at z/B = 1.10, so that a hand check reproduces the '
         f'tabulated value) and the other eleven {C["bouss"]["grp740"]} psf ({100*C["bouss"]["grp740"]/C["bouss"]["own740"]:.0f}%), and at '
         f'El. 746.0 {C["bouss"]["own746"]:,} and {C["bouss"]["grp746"]} psf ({100*C["bouss"]["grp746"]/C["bouss"]["own746"]:.0f}%). The influence factors, the '
         'footing set and this cross-check are stated because CB-GEO-007 states none of them, and A2 requires them to be shown in the '
         'revised calculation.'),
 ('(d)', 'Sensitivity. The result was tested against the founding elevation (El. 740.5 as calculated, El. 746.0 as drawn on '
         'S-201 Rev.4) and against the pore-pressure regime that fixes \u03c3\u20320 (hydrostatic from the El. 742.0 water table, as '
         'against the linear distribution between the El. 742.0 upper-sand water table and the El. 738.0 confined head beneath '
         'the aquitard). The determination is stated first on the calculation\u2019s own basis, so that it does not depend on '
         'resolving the document conflicts identified in 4.4.'),
 ('(e)', 'Field correlation. All 15 monitoring rounds (12/12/2025 to 06/26/2026) were examined for magnitude, rate and rate trend, '
         'for the 30-ft gauge differential required by R1, and for extrapolation to the tolerance. The quality of the measurements '
         'was assessed before the readings were relied on.'),
 ('(f)', 'Record check. Parameters, citations and cross-references in the calculation were traced to source documents, and the '
         'documents relied on were checked against each other and against the as-built record.'),
]
for k, t in steps:
    para([(k + '   ', True), (t, False)], before=0, after=90, left=520, hanging=520)
para('Where two governing documents conflict, the writer has not resolved the conflict in favour of either party. Section 4.4 '
     'states the conflict, Section 4.2 shows the determination does not depend on its resolution, and Section 5.4 assigns its '
     'resolution.', before=100)

# ================= 4. FINDINGS =================
heading('4.  FINDINGS')

para([('4.1  The long-term settlement has not been computed, so the check the criteria require has not been made. ', True),
      ('CB-GEO-007 Rev.0 is the calculation that DBM §7.3 designates and to which S-201/3 Rev.4 refers by note. Sheet 4, headed '
       '\u201cLong-Term Settlement Contribution — Stratum 2 CL Clay\u201d, carries the parameter set and then, at the row provided for the '
       'computed value, \u201c\u2014\u201d with the note \u201cNot computed. Serviceability taken from the immediate settlement result on Sheet 3.\u201d '
       'Sheet 3 computes the immediate (Schmertmann) settlement only and concludes \u201cBlock C spread footing serviceability — '
       f'SATISFACTORY\u201d, on a maximum immediate settlement of {C["immediate"]:.2f} in at F-C6 against the 1.0-in total tolerance. No '
       'consolidation settlement and no total settlement appear anywhere in the calculation. R5 is therefore not discharged and the '
       'comparison R4 requires has not been made. This is not a matter of presentation: the quantity that was checked is not the '
       'quantity the criteria govern, and the quantity omitted is about six times the quantity that was checked (4.2).', False)])

para([('4.2  On the calculation\u2019s own parameters the omitted settlement exceeds the permitted total by a factor of about six. ', True),
      ('Applying R6 at the \u0394\u03c3 of 900 psf that the calculation records:', False)])
para('Sc = Cc\u00b7H/(1+e0) \u00b7 log10[(\u03c3\u20320 + q)/\u03c3\u20320] = 0.28 \u00d7 18 / (1 + 0.92) \u00d7 log10[(1,850 + 900)/1,850]',
     before=40, after=40, left=520)
para(f'Sc = {C["coef"]:.3f} ft \u00d7 log10(1.4865) = {C["coef"]:.3f} \u00d7 {C["logterm"]:.5f} = 0.4519 ft = {C["Sc_900"]:.2f} in',
     before=0, after=110, left=520)
para(f'Because q = 900 psf exceeds (\u03c3\u2032p \u2212 \u03c3\u20320) = 50 psf, R6 puts the whole increment on the virgin line; taking the recompression '
     f'branch to \u03c3\u2032p first would give {C["Sc_ocr"]:.2f} in, so the choice of branch does not affect the conclusion. Adding the '
     f'{C["immediate"]:.2f} in immediate settlement that the calculation does report, the total settlement at F-C6 is {C["total_900"]:.2f} in, or '
     f'{C["utilisation"]:.1f} times the 1.0-in total tolerance of R1.', after=110)
caption('Table 1 — Consolidation settlement of the clay at mid-depth, from the parameters the calculation adopts')
rows = [['\u0394\u03c3 at mid-clay (psf)', 'Sc (in)', 'Total with 0.90 in immediate (in)', 'Utilisation of 1.0 in (R1)']]
for ds, sc in C['table81']:
    tot = sc + C['immediate']
    rows.append([f'{ds:,}', f'{sc:.2f}', f'{tot:.2f}', f'{tot/1.0:.1f}'])
table(rows, [1.70, 1.30, 1.85, 1.75], size=17, align_right_from=0)
para(f'The values reproduce GIR Table 8-1 at 600 psf (3.8 in) and 1,000 psf ({5.91:.2f} in), so the value at 900 psf is bracketed '
     'by the geotechnical consultant\u2019s own tabulation rather than being an extrapolation by the writer.', after=110)
para(f'Sensitivity to \u03c3\u20320. The 1,850 psf of Table 5-1 is consistent with the two-aquifer pore-pressure regime confirmed on site by '
     f'KGI-FO-2026-0528 §3.1–3.2 (upper-sand water table El. 742.0, confined head El. 738.0 beneath the aquitard): linear interpolation '
     f'through the aquitard gives \u03c3\u20320 = {C["sig0_two"]:,.0f} psf at El. 729.0 and Sc = {C["Sc_sig0_two"]:.2f} in. A fully hydrostatic assumption '
     f'would give {C["sig0_hydro"]:,.0f} psf and Sc = {C["Sc_sig0_hydro"]:.2f} in. The determination is insensitive to the choice.', after=120)

para([('4.3  The recorded \u0394\u03c3 of 900 psf is not traceable and is about a quarter low against the calculation\u2019s own footing schedule. ', True),
      ('Sheet 2 records (F40–F41) \u201c\u0394\u03c3 \u2248 900 psf \u2026 Boussinesq superposition, four adjacent footings at grid centre, 2:1 method '
       'verification\u201d. There is no computation, no influence factors, no per-footing value, and no statement of the elevation or of the '
       'footing set used. Recomputed as described in 3.2(c), the twelve footings of Sheet 2 (8.5 to 10.5 ft square, q_net 3,450 to '
       f'3,730 psf, on the 24 ft \u00d7 26 ft grid) produce at mid-clay \u0394\u03c3 of {C["t740"]["min"]:,} to {C["t740"]["max"]:,} psf, the maximum being at '
       f'{C["t740"]["gov"]}, which is also the footing the calculation identifies as governing for immediate settlement. The single value of '
       '900 psf does not correspond to any footing in the group.', False)])
caption('Table 2 — Stress increase at mid-clay and consolidation settlement, footing by footing (R6 parameters)')
rows = [['Footing', 'B (ft)', 'q_net (psf)', '\u0394\u03c3 at El. 740.5 (psf)', 'Sc (in)', '\u0394\u03c3 at El. 746.0 (psf)', 'Sc (in)']]
for k, v in FT.items():
    rows.append([k, f'{v["B"]:.1f}', f'{v["q"]:,}', f'{v["ds740"]:,}', f'{v["Sc740"]:.2f}', f'{v["ds746"]:,}', f'{v["Sc746"]:.2f}'])
rows.append(['Range', '8.5–10.5', '3,450–3,730',
             f'{C["t740"]["min"]:,}–{C["t740"]["max"]:,}', f'{C["Sc740"]["lo"]:.2f}–{C["Sc740"]["hi"]:.2f}',
             f'{C["t746"]["min"]:,}–{C["t746"]["max"]:,}', f'{C["Sc746"]["lo"]:.2f}–{C["Sc746"]["hi"]:.2f}'])
table(rows, [0.75, 0.62, 0.88, 1.30, 0.72, 1.30, 0.72], size=16, align_right_from=1)
para('Footing marks, sizes and net bearing pressures are as recorded in CB-GEO-007 Sheet 2; the two elevation cases are the underside '
     'assumed in the calculation (El. 740.5) and the underside shown on S-201 Rev.4 (El. 746.0). \u201cRange\u201d is the range across the twelve '
     'footings. \u0394\u03c3 is taken at the centre of the footing named: at F-C6 the footing itself contributes '
     f'{C["bouss"]["own740"]:,} psf and the other eleven {C["bouss"]["grp740"]} psf at El. 740.5, and {C["bouss"]["own746"]:,} and {C["bouss"]["grp746"]} psf '
     'at El. 746.0, the group share rising as the founding elevation rises. The two independent methods described in 3.2(c) agree on '
     'every entry to within 0.01%.', after=110)
para(f'The single value used therefore understates the stress at the governing footing by about a quarter, and the consolidation settlement '
     f'with it ({C["Sc740"]["hi"]:.2f} in against {C["Sc_900"]:.2f} in). More significant than the magnitude is the variation: \u0394\u03c3 ranges from '
     f'{C["t740"]["min"]:,} to {C["t740"]["max"]:,} psf across the group, which produces a long-term differential settlement of {C["diff740"]:.2f} in '
     f'between interior and corner footings — four times the 0.5-in differential tolerance of R1 — and a single mid-block value cannot '
     'reveal it. The differential is the quantity most likely to govern serviceability of the block, and it has not been computed at all.', after=120)

para([('4.4  The founding elevation and footing schedule in the calculation do not agree with the issued drawings or the design basis. ', True),
      ('CB-GEO-007 Sheet 2 gives underside of footing El. 740.5, footings 8.5 to 10.5 ft square and 30 to 36 in thick (the thicknesses are '
       'recorded also in the monitoring log, Monitoring Points sheet), and cites S-101 Rev.2 dated 09/12/2025 for the foundation layout. '
       'The documents in force are S-201 Rev.4 (05/29/2026), Detail 3, showing 7\u2032-6\u2033 \u00d7 7\u2032-6\u2033 \u00d7 2\u2032-0\u2033 with top of footing El. 748.0 and '
       'underside El. 746.0; S-101 Rev.4 (05/29/2026), which refers the bottom-of-footing elevation to S-201/3; and DBM Rev.2 §9, which ties '
       'the 4,000 psf net allowable bearing pressure to \u201cEl. 748 \u00b1 2 ft\u201d. The calculation therefore places the footings 5.5 ft lower than '
       'the current drawing and below the band the design basis allows, in an upper sand that is only about 12 ft thick at Block C '
       '(GIR §6.2). By DBM §1 the design basis controls where documents conflict.', False)])
para([('(a)  The conflict is not confined to the calculation. ', True),
      ('The 30 and 36 in thicknesses recorded in the monitoring log match the calculation\u2019s schedule, not the 2\u2032-0\u2033 of S-201/3: either the '
       'issued detail does not describe what was built, or the calculation does not describe what was designed, and nothing in the record '
       'resolves it. There is no as-built record of bottom-of-footing elevations for footings FTG-C1 to FTG-C12. TPM-PP-2026-07, Item 6, '
       'records that the footings bear on lean-mix blinding over the upper sand — the intended bearing stratum — but no elevation; and no '
       'Kelbrook footing-subgrade acceptance for Block C, which S-101 Rev.4 General Note 5 requires before blinding, is in the file.', False)],
     left=340, after=90)
para([('(b)  The conflict does not change the determination. ', True),
      ('At the S-201 Rev.4 elevation, 17 ft above mid-clay instead of 11.5 ft, the same schedule gives \u0394\u03c3 of '
       f'{C["t746"]["min"]:,} to {C["t746"]["max"]:,} psf, Sc of {C["Sc746"]["lo"]:.2f} to {C["Sc746"]["hi"]:.2f} in and a long-term differential of '
       f'{C["diff746"]:.2f} in (Table 2, right-hand columns): still three to five times the total tolerance and three and a half times the '
       'differential tolerance. The settlement is governed by an 18-ft normally-consolidated clay with Cc 0.28, and no spread footing on '
       'this stratum satisfies a 1.0-in total tolerance (4.5).', False)], left=340, after=120)

para([('4.5  The tolerance is not achievable with spread footings on this stratum, so what is required is a design decision and not a refinement of the calculation. ', True),
      ('Solving the R6 expression for the stress increase that holds Sc within the 1.0-in total tolerance gives \u0394\u03c3 \u2264 '
       f'{C["ds_allow"]:,} psf at mid-clay. The clay lies only 8 to 11.5 ft below any practical footing base at Block C, and a 7\u2032-6\u2033 footing '
       'carrying 4,000 psf net delivers of the order of 400 to 700 psf to mid-depth (Table 2). Reducing footing size does not help, because '
       'it raises q_net and concentrates the load. The measures that GIR §9.1 contemplates where computed settlement exceeds tolerance are '
       'therefore the measures in point — footing sizes adjusted to reduce the stress increase (insufficient by a wide margin here), '
       'footings combined into a mat (which reduces differential but not total settlement), or a deep-foundation alternative bearing below '
       'the clay, which is the solution the GIR adopted for Block B for this same clay (GIR §9.3). The choice belongs to the Engineer of '
       'Record with the Owner. The writer\u2019s finding is that the present basis cannot be verified, and that the tolerances are contractual '
       'requirements of Section 31 20 00 Article 3.6 and are not available to be reset by a calculation.', False)])

para([('4.6  The monitoring record independently shows that the tolerance will be exceeded, and it is not consistent with the \u201cSATISFACTORY\u201d conclusion. ', True),
      (f'Fifteen rounds were taken between {M["start"]} and {M["end"]}, on a nominally 14-day interval, at 12 pins set in the column pedestals. '
       f'The largest measured settlement is {M["mp7"]:.2f} in at {M["worst_point"]}. F-C7 is an interior footing carrying '
       f'{M["loads"]["F-C7"]:,} kips service D+L on CB-GEO-007 Sheet 2, against {M["loads"]["F-C6"]:,} kips at F-C6, the heavier footing and the one '
       'the calculation identifies as governing for stress increase and immediate settlement (q_net 3,730 psf); F-C6 is measured at '
       f'MP-6, {M["mp6"]:.2f} in. The monitoring log describes MP-7 as carrying the \u201cheaviest tributary load\u201d, which the calculation\u2019s own '
       f'load take-off does not bear out. The two pins are {M["mp7"]-M["mp6"]:.2f} in apart, inside the {M["prec_in"]:.2f}-in reading precision, so the record '
       'cannot discriminate between the two footings; the writer takes 0.61 in as the largest measured value and does not attribute it '
       'to load. The round-by-round record for MP-7 is set out below.', False)])
caption('Table 3 — Block C settlement at the largest measured point (MP-7 / FTG-C7), inches')
rd = [('1','12/12/2025',0.00,'—','—'),('2','12/26/2025',0.03,0.03,0.0021),('3','01/09/2026',0.06,0.03,0.0021),
      ('4','01/23/2026',0.09,0.03,0.0021),('5','02/06/2026',0.13,0.04,0.0029),('6','02/20/2026',0.16,0.03,0.0021),
      ('7','03/06/2026',0.20,0.04,0.0029),('8','03/20/2026',0.24,0.04,0.0029),('9','04/03/2026',0.28,0.04,0.0029),
      ('10','04/17/2026',0.32,0.04,0.0029),('11','05/01/2026',0.37,0.05,0.0036),('12','05/15/2026',0.42,0.05,0.0036),
      ('13','05/29/2026',0.48,0.06,0.0043),('14','06/12/2026',0.54,0.06,0.0043),('15','06/26/2026',0.61,0.07,0.0050)]
rows = [['Round', 'Reading date', 'Cumulative (in)', 'Increment (in / 14 d)', 'Rate (in/day)']]
for r, d, cu, inc, rt in rd:
    rows.append([r, d, f'{cu:.2f}', f'{inc:.2f}' if inc != '—' else '—', f'{rt:.4f}' if rt != '—' else '—'])
table(rows, [0.65, 1.45, 1.35, 1.65, 1.35], size=17, align_right_from=0)
para('Source: SM-BLKC-2026-Rev14, Readings sheet. Cumulative settlement ranges at 06/26/2026 from '
     f'{M["min_val"]:.2f} in at {M["min_point"]} to {M["max_val"]:.2f} in at {M["worst_point"]}.', after=110)
bullet([('Magnitude. ', True), (f'{M["mp7"]:.2f} in is {M["mp7"]/1.0*100:.0f}% of the 1.0-in total tolerance, consumed before the Block C structure '
        'is complete and while the greater part of primary consolidation is still to occur.', False)])
bullet([('Rate. ', True), (f'The increments rise monotonically from 0.03 in to 0.07 in per round and the rate from 0.0021 to 0.0050 in/day. '
        f'Over the first 98 days the mean rate is {M["rate_early"]:.4f} in/day; over the last 98 days it is {M["rate_late"]:.4f} in/day, '
        f'{M["rate_factor"]:.1f} times higher, and the last three rounds give {M["rate_last3"]:.4f} in/day. A consolidating layer decelerates; this '
        'one is accelerating, which is consistent with load continuing to be applied to the block (Level-2 partitions, Level-3 framing and roof '
        'steel 03–05/2026; podium slab-on-grade 06/2026, per the Notes sheet).', False)])
bullet([('Extrapolation. ', True), (f'The {1.0-M["mp7"]:.2f} in remaining to the 1.0-in tolerance is consumed in about {M["days_last3"]} days at the last '
        f'three-rounds rate (on or about {M["date_last3"]}), about {M["days_last14"]} days at the last increment ({M["date_last14"]}), and about '
        f'{M["days_early"]} days even at the first-98-day rate ({M["date_early"]}). That range assumes no further load; the Level-3 slab and subsequent '
        'work over Block C will add load.', False)])
bullet([('Consistency with the analysis. ', True), (f'{M["mp7"]:.2f} in is {M["U_obs"]*100:.0f}% of the {C["Sc_900"]:.2f} in computed in 4.2. With cv 0.042 ft\u00b2/day and a '
        f'9-ft drainage path, 50% of primary consolidation is reached at about {C["t50_days"]:,} days and 90% at about {C["t90_days"]:,} days '
        f'({C["t90_yr"]:.1f} years). About {M["remaining"]:.1f} in of settlement therefore remains to be developed. The observed value is not evidence that '
        'the prediction was pessimistic; it is where that prediction says the block should be this early in a multi-year process.', False)])
bullet([('Differential. ', True), (f'On the 30-ft gauge required by R1, the largest differential at 06/26/2026 is {M["diff30"]:.2f} in, at two pairs '
        f'of adjacent pins one bay apart: {M["diff30_pairs"][0]} and {M["diff30_pairs"][1]}, each therefore well inside the 30-ft gauge. The '
        f'{M["diff30"]:.2f} in is {M["diff30_pct"]:.0f}% of the 0.5-in differential tolerance, and both pairs are growing at about {M["diff30_rate"]:.4f} in/day '
        f'over the last three rounds, which would exhaust the differential tolerance in about {M["diff30_days"]} days ({M["diff30_date"]}). Angular '
        f'distortion across the bay is about {M["distortion24"]} on the 24-ft dimension ({M["distortion26"]} if the bay is taken as the 26-ft dimension of '
        f'the 24 ft \u00d7 26 ft grid), against the {C["report_distortion"]} reported in CB-GEO-007.', False)])
bullet([('Quality of the evidence. ', True), ('The primary benchmark (BM-SITE-A1) sits 220 ft north-west of Block C column line 12 and outside the '
        'construction envelope, with BM-SITE-A2 carried as an independent check; recovery of BM-SITE-A1 from BM-SITE-A2 varies by not more than '
        '0.003 ft across the period; all 15 rounds closed within 0.004 ft\u221aK; pins were checked against witness marks and none was disturbed. '
        'Reading precision is \u00b10.005 ft (0.06 in). The trend is monotonic across 15 rounds and substantially exceeds the reading uncertainty, '
        'so the readings are adequate for the conclusions drawn from them.', False)])
bullet([('Reporting. ', True), ('The log is transmitted to the Contractor\u2019s Superintendent and Project Executive with copy to the Owner\u2019s '
        'Representative file, so the transmission requirement of R3 is met in form. What R2 and R3 also require — written notification to the '
        'Structural Engineer of Record as the tolerance is approached — is not in the record. The log\u2019s own statements that the rate \u201chas not '
        'yet stabilized\u201d and that \u201crate not decreasing\u201d are descriptions, not determinations, and Progress Meeting No. 26 (Item 26.7.1) leaves '
        'the monitoring cadence unchanged.', False)], size=20)

para([('4.7  The immediate settlement figure is a short-term value, and on its own it all but consumes the total tolerance. ', True),
      (f'Sheet 3 adopts C2 = 1.00, which is Schmertmann\u2019s time factor at t = 0.1 yr, the end-of-construction value. A total settlement compared '
       f'with a total-settlement tolerance should carry C2 for the period over which settlement is assessed: at 10 years C2 = {C["C2_10"]:.2f} and the '
       f'Schmertmann term becomes {C["imm_C2_10"]:.2f} in, above the 1.0-in tolerance with no consolidation counted. The {C["immediate"]:.2f} in reported '
       'is therefore not a total settlement, and the calculation\u2019s own \u201c0.9\u201d utilisation is a utilisation of the whole tolerance by a partial '
       'quantity. Separately, Sheet 3 reports \u201cmaximum differential settlement (any adjacent pair)\u201d as 0.2 in, but that figure is the '
       f'F-C6 to F-C12 pair at {C["report_diff_ft"]:.1f} ft on the diagonal — neither adjacent nor within the 30-ft gauge of R1 — while the actual '
       f'adjacent-pair differentials are {C["report_adj_diff_in"]:.2f} in. The criterion is not applied on the gauge the Specification states.', False)])

para([('4.8  Parameter, citation and record deficiencies, to be corrected in the revised calculation. ', True),
      ('These do not by themselves govern the determination, but a sealed calculation carrying them cannot support a verification.', False)])
bullet([('Specimen elevations. ', True), ('Sheet 5 records the D2435 specimens as B-06 U3 at El. 727.5 and B-08 U2 at El. 731.0. The laboratory '
        'report and the boring logs give El. 729.5 and El. 728.7 (VMT-2025-0109-CON specimen data; GIR Appendix A). Both specimens are correctly at '
        'mid-depth of the aquitard; the transcription is wrong.', False)])
bullet([('Citations. ', True), ('Stratum 1 modulus is attributed to \u201cGIR §5.2\u201d, which is the consolidation-testing section and states no modulus. '
        'The allowable bearing pressure is attributed to \u201cGIR §5.4\u201d, which does not exist, and the GIR states no 4,000 psf allowable bearing '
        'pressure (the value is in DBM §9). Stratum thickness is attributed to \u201cGIR §4.3\u201d, which is groundwater instrumentation (thickness is '
        '§6.3). The clay modulus is attributed to a \u201cVantree CU-triaxial\u201d result that is not in the record: the only triaxial results are UU '
        '(Su 900–1,100 psf, GIR §6.3) and Vantree\u2019s scope was index and D2435 testing. The serviceability criteria are attributed to \u201cAISC Design '
        'Guide 3; Bjerrum limits; Owner\u2019s Basis of Design memo (Rev.1, 06/12/2025)\u201d, none of which is part of the project\u2019s stated criteria and the '
        'last of which is not in the package record. The governing citations are R1 and R4.', False)])
bullet([('Description of the foundation. ', True), ('The cover describes the scheme as \u201cspread-footing foundations on Stratum 2 clay bearing\u201d, which '
        'contradicts Sheet 2 (\u201con Stratum 1 sand, ~2.5 ft above top of clay\u201d), R4 and the GIR. The monitoring log repeats the error (\u201cBearing '
        'stratum: overlying compressible CL clay\u201d). For documents that will be read by those assessing the founding condition, this must be corrected.', False)])
bullet([('Block C-specific data. ', True), ('B-09, the Block C boring, was sampled by SPT only; both D2435 specimens are from Block B (B-06, B-08). '
        'Applying the Block B parameters at Block C is consistent with GIR §6.3 (\u201cused for all settlement and downdrag analyses\u201d) and with the '
        'laboratory\u2019s stated stratum-representative basis, so the writer does not treat it as a non-conformance. There is, however, no confirmation of '
        'the parameters at Block C, and one confirming sample with a D2435 test at Block C would remove the doubt.', False)])
bullet([('Identification. ', True), ('Monthly Progress Report No. 14 (Fig. 9-5) refers to \u201csettlement monitoring station SM-3\u201d while the log uses MP-3, '
        'and the MP-n / FTG-Cn marks are not keyed to the Block C column grid of S-101 Rev.4 (B–L / 6–8). The correlation in 4.6 rests on the '
        'monitoring log\u2019s own point schedule (MP-n = column C-n = footing FTG-Cn), which the writer has accepted; the point location plan should be '
        'put on the record.', False)])

# ================= 5. CONCLUSION =================
heading('5.  CONCLUSION AND RECOMMENDATION')
para([('5.1  Determination. ', True), ('Item 051 is NOT VERIFIED (design review). The Block C spread-footing design cannot be verified as compliant '
      'with Specification Section 31 20 00 Article 3.6.A for four reasons, each sufficient on its own:', False)], before=60)
for t in [
 'the long-term consolidation settlement that GIR §9.1 requires the Engineer of Record to compute has not been computed (4.1);',
 f'computed with the parameters the calculation itself adopts, that settlement is {C["Sc740"]["lo"]:.1f} to {C["Sc740"]["hi"]:.1f} in against a permitted '
 f'{S["criteria"]["total_in"]:.1f} in, and {C["Sc746"]["lo"]:.1f} to {C["Sc746"]["hi"]:.1f} in even at the founding elevation shown on S-201 Rev.4 (4.2, 4.4);',
 f'the long-term differential between interior and corner footings is {C["diff740"]:.1f} in against a permitted {S["criteria"]["diff_in"]:.1f} in over 30 ft, and has not been computed (4.3);',
 f'the monitoring record already shows {M["mp7"]:.2f} in at the largest measured point (MP-7) with an increasing rate, and on that trend the total tolerance is exhausted between '
 f'{M["date_last14"]} and {M["date_early"]} (4.6).']:
    bullet(t, size=20)
para([('5.2  Recommended register disposition. ', True), ('Item 051 should remain Open, with the verification disposition recorded as NOT VERIFIED. No '
      'verification date can be entered. The item cannot be closed by 07/20/2026, and the writer does not recommend \u201cClosed-w-Comment\u201d, because what is '
      'outstanding is a design computation and possibly a design change, not a documentation note. The item should be carried into the pre-pour verification '
      'package as an open geotechnical item.', False)], before=100)
para([('5.3  Notice and load restriction. ', True), ('Because the predicted settlement exceeds the tolerance, R2 operates now: the Structural Engineer of '
      'Record is to be notified in writing and no additional load is to be applied until a written disposition is issued. The writer recommends that the '
      'Project Engineer issue that notice to G. Nash, PE (Calloway Braddock) immediately on the strength of this memorandum, and that no further dead load be '
      'applied to the Block C footing group — including the Block C portion of the Level-3 and subsequent level placements, partitions, finishes and cladding — '
      'until the Engineer of Record\u2019s written disposition is received and accepted by Thelbridge. The 07/22/2026 hold-point is recorded in the register as '
      '\u201cLevel-3 concrete placement, Block A/B\u201d and is conditioned on Items 052, 053 and 057 (with 050 and 055 supporting); Item 051 is not a condition of '
      'that release, and the writer makes no recommendation against the 07/22/2026 placement on the strength of this item. What 5.3 addresses is the Block C '
      'structure, which is a separate sequence.', False)], before=100)
para([('5.4  Actions required before Item 051 can be closed. ', True),
      ('Each action below is required; the item cannot be closed until A1, A2 and A3 are complete and accepted, with A4 and A5 supporting them.', False)], before=100)
caption('Table 4 — Actions required, with the party required to produce each')
rows = [['No.', 'Action required', 'Produced by', 'Required by'],
 ['A1', 'Written disposition under Specification 31 20 00 Article 3.6.B: either a mitigation design that brings the computed total and '
        'differential settlement within Article 3.6.A, or a documented justification of a different basis agreed with the Owner; and the '
        'interim load restriction to be applied to the Block C footing group while that is prepared.',
        'G. Nash, PE — Calloway Braddock Structural Engineers, LLC (Engineer of Record)', '07/31/2026'],
 ['A2', 'CB-GEO-007 Rev.1: consolidation settlement computed explicitly for each of the twelve footings per GIR Rev.2 §8.1, with the '
        'per-footing \u0394\u03c3 calculation (footing set, elevation, influence factors and the group superposition shown, not a single '
        '\u201c\u2248 900 psf\u201d figure) presented; the MP-7 / MP-6 readings reconciled with the load take-off; secondary compression addressed; total '
        '(immediate + primary + secondary) and differential compared with Article 3.6.A on the 30-ft gauge; C2 consistent with the period of '
        'assessment; founding elevation and footing schedule reconciled with S-201 Rev.4 / DBM Rev.2 and with A3; Sheet 5 specimen elevations '
        'and all citations in 4.8 corrected; cover description of the bearing stratum corrected.',
        'G. Nash, PE (Engineer of Record)', '08/07/2026'],
 ['A3', 'As-built record of the Block C footings: measured top-of-footing and bottom-of-footing elevations, plan dimensions and thickness for '
        'FTG-C1 to FTG-C12, keyed to the S-101 Rev.4 column grid with the corresponding concrete placement records; and the footing-subgrade '
        'acceptance required by S-101 Rev.4 General Foundation Note 5.',
        'S. Kendrow / M. Whitfield — Rowan Bay Constructors, Inc., with A. Roscombe, PE — Kelbrook Geotechnical, Inc.', '07/31/2026'],
 ['A4', 'Written confirmation that the Block B compressibility parameters apply at Block C, or one confirming borehole with Shelby sampling and '
        'an ASTM D2435 test at Block C; with confirmation of the \u03c3\u20320 basis and the aquitard pore-pressure regime relied on.',
        'A. Roscombe, PE — Kelbrook Geotechnical, Inc., with T. Brennard, PE — Vantree Materials Testing, LLC', '08/14/2026'],
 ['A5', 'Revised monitoring programme: weekly readings in place of the nominally 14-day cadence until two consecutive rounds show a decelerating '
        'rate; two or three deep settlement points (extensometers or telltales) carried through the clay to about El. 720 so that consolidation of '
        'the aquitard is measured directly; continuation through the next loading stage; and written report to the Owner\u2019s Representative Engineer '
        'and the Engineer of Record at each round while total movement exceeds 0.5 in, per Article 3.6.C.',
        'M. Whitfield, Rowan Bay Constructors, Inc., with D. Halloran, PLS (survey)', '07/24/2026'],
 ['A6', 'Issue the Article 3.6.B notice to the Engineer of Record; record Item 051 as Open / NOT VERIFIED with these actions; carry the item into '
        'the pre-pour verification package. (The writer will re-verify within five working days of receipt of A1, A2 and A3.)',
        'A. Vance — Thelbridge Project Management Services (Owner\u2019s Representative)', '07/20/2026'],
]
table(rows, [0.42, 3.30, 1.85, 0.78], size=15, align_right_from=None)
para([('5.5  Basis and limits of this determination. ', True),
      ('This determination rests on the documents listed in Section 2 in the revisions stated, on the recomputation described in 3.2, and on the '
      'monitoring record to 06/26/2026. It is a verification of the geotechnical serviceability of the Block C spread footings against Specification '
      'Section 31 20 00 Article 3.6 and does not extend to bearing capacity, to the structural adequacy of the footings or of the structure they carry, '
      'or to Blocks A and B. The recomputation in 4.2 and 4.3 is the writer\u2019s independent check made to test the calculation; it is not a design '
      'calculation and does not replace the CB-GEO-007 Rev.1 required by A2. Where the calculation and the issued drawings conflict (4.4), the writer '
      'has not resolved the conflict between the Engineer of Record and the Contractor; the determination is made on the calculation\u2019s own basis and is '
      'shown not to depend on its resolution. Readings after 06/26/2026 have not been reviewed; further readings may change the extrapolation in 4.6 but '
      'cannot change the finding that the computed settlement exceeds the tolerance.', False)], before=120)

# ---------- signature ----------
def set_sig(p, text):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    _run(p._p, text, size=20)
set_sig(sig_divider, '')
set_sig(sig_name, 'Rahul Nimkar')
set_sig(sig_title, 'Geotechnical Reviewer')
set_sig(sig_org, 'Thelbridge Project Management Services - Owner\u2019s Representative')
set_sig(sig_date, 'July 17, 2026')

# ---------- footer ----------
def add_footer():
    sec = doc.sections[0]
    f = sec.footer
    f.is_linked_to_previous = False
    p = f.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    bd = OxmlElement('w:pBdr'); top = OxmlElement('w:top')
    top.set(qn('w:val'),'single'); top.set(qn('w:sz'),'4'); top.set(qn('w:space'),'4'); top.set(qn('w:color'),'A6A6A6')
    bd.append(top); pPr.append(bd)
    tabs = OxmlElement('w:tabs'); tab = OxmlElement('w:tab'); tab.set(qn('w:val'),'right'); tab.set(qn('w:pos'),str(int(6.75*1440)))
    tabs.append(tab); pPr.append(tabs)
    _run(p._p, 'Thelbridge Project Management Services  |  Verification Memorandum — Item 051 — Block C spread footings  |  07/17/2026', size=15, color='595959')
    _run(p._p, '\tPage ', size=15, color='595959')
    for instr in ('PAGE','NUMPAGES'):
        fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), ' %s ' % instr)
        r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
        ft = OxmlElement('w:rFonts')
        for a in ('w:ascii','w:hAnsi','w:cs'): ft.set(qn(a), FONT)
        rPr.append(ft)
        sz = OxmlElement('w:sz'); sz.set(qn('w:val'),'15'); rPr.append(sz)
        co = OxmlElement('w:color'); co.set(qn('w:val'),'595959'); rPr.append(co)
        r.append(rPr); t = OxmlElement('w:t'); t.text='1'; r.append(t); fld.append(r)
        p._p.append(fld)
        if instr == 'PAGE':
            _run(p._p, ' of ', size=15, color='595959')
add_footer()

doc.save(OUT)
print('saved', OUT)
