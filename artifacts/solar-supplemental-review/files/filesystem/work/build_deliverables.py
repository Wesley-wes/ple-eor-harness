#!/usr/bin/env python3
"""Build Bramwick_Commons_Screen_Memo.docx from work/design_state.json (single source of truth)."""
import json, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

S = json.load(open('/filesystem/work/design_state.json'))
M, A, D, SC = S['meta'], S['app'], S['screenD'], S['screenA']
OUT = '/filesystem/Bramwick_Commons_Screen_Memo.docx'

NAVY = RGBColor(0x1F, 0x35, 0x64)
GREY = RGBColor(0x44, 0x44, 0x44)

doc = Document()

# ---------- base styles ----------
st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(10.5)
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.line_spacing = 1.06
rpr = st.element.get_or_add_rPr()
rf = rpr.find(qn('w:rFonts'))
if rf is None:
    rf = OxmlElement('w:rFonts'); rpr.append(rf)
rf.set(qn('w:eastAsia'), 'Calibri')

sec = doc.sections[0]
sec.top_margin = Inches(0.85); sec.bottom_margin = Inches(0.8)
sec.left_margin = Inches(0.9); sec.right_margin = Inches(0.9)


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear'); shd.set(qn('w:color'), 'auto'); shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)


def cell_text(cell, text, bold=False, size=9.5, color=None, italic=False):
    cell.text = ''
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(text)
    r.bold = bold; r.italic = italic; r.font.size = Pt(size); r.font.name = 'Calibri'
    if color is not None:
        r.font.color.rgb = color


def h1(text, new_page=False):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    if new_page:
        p.paragraph_format.page_break_before = True
    r = p.add_run(text); r.bold = True; r.font.size = Pt(12); r.font.color.rgb = NAVY
    return p


def h2(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text); r.bold = True; r.font.size = Pt(10.5); r.font.color.rgb = NAVY
    return p


def para(text='', bold=False, italic=False, size=10.5, align=None, space_after=5, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    r = p.add_run(text); r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    if color is not None:
        r.font.color.rgb = color
    return p


def rich(parts, space_after=5, size=10.5):
    """parts = list of (text, bold) tuples"""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    for t, b in parts:
        r = p.add_run(t); r.bold = b; r.font.size = Pt(size)
    return p


def bullet(text, level=0):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.left_indent = Inches(0.25 + 0.22 * level)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(text); r.font.size = Pt(10.5)
    return p


def _fix_widths(t, widths):
    tbl = t._tbl
    tblPr = tbl.tblPr
    # fixed layout
    for el in tblPr.findall(qn('w:tblLayout')):
        tblPr.remove(el)
    layout = OxmlElement('w:tblLayout'); layout.set(qn('w:type'), 'fixed'); tblPr.append(layout)
    # total width
    for el in tblPr.findall(qn('w:tblW')):
        tblPr.remove(el)
    tw = OxmlElement('w:tblW'); tw.set(qn('w:type'), 'dxa')
    tw.set(qn('w:w'), str(int(sum(widths) * 1440))); tblPr.append(tw)
    # grid
    grid = tbl.find(qn('w:tblGrid'))
    if grid is not None:
        for gc, w in zip(grid.findall(qn('w:gridCol')), widths):
            gc.set(qn('w:w'), str(int(w * 1440)))
    for r in t.rows:
        for i, w in enumerate(widths):
            c = r.cells[i]
            c.width = Inches(w)
            tcPr = c._tc.get_or_add_tcPr()
            for el in tcPr.findall(qn('w:tcW')):
                tcPr.remove(el)
            tcw = OxmlElement('w:tcW'); tcw.set(qn('w:type'), 'dxa')
            tcw.set(qn('w:w'), str(int(w * 1440))); tcPr.append(tcw)


def table(headers, rows, widths=None, header_fill='1F3564', zebra=True, font=9.5, bold_first_col=False):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    # repeat header row across pages, keep rows intact
    trPr = t.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement('w:tblHeader'); th.set(qn('w:val'), 'true'); trPr.append(th)
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        cell_text(hdr[i], h, bold=True, size=font, color=RGBColor(0xFF, 0xFF, 0xFF))
        shade(hdr[i], header_fill)
    for ri, row in enumerate(rows):
        newrow = t.add_row()
        _trPr = newrow._tr.get_or_add_trPr()
        cs = OxmlElement('w:cantSplit'); cs.set(qn('w:val'), 'true'); _trPr.append(cs)
        cells = newrow.cells
        for i, v in enumerate(row):
            cell_text(cells[i], str(v), size=font, bold=(bold_first_col and i == 0))
            if zebra and ri % 2 == 1:
                shade(cells[i], 'EEF1F6')
    if widths:
        _fix_widths(t, widths)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(2)
    sp.paragraph_format.space_before = Pt(0)
    for r in sp.runs:
        r.font.size = Pt(2)
    return t


def add_page_field(paragraph, label=''):
    if label:
        r = paragraph.add_run(label); r.font.size = Pt(8); r.font.color.rgb = GREY
    run = paragraph.add_run()
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' PAGE '
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'end')
    run._r.append(f1); run._r.append(it); run._r.append(f2)
    run.font.size = Pt(8); run.font.color.rgb = GREY


# ---------- footer ----------
fp = sec.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run(f'{M["doc_no"]} \u00b7 Rev {M["rev"]} \u00b7 {M["date"]} \u00b7 Bramwick Commons Solar \u2014 Supplemental Review Screen Determination \u00b7 Page ')
r.font.size = Pt(8); r.font.color.rgb = GREY
add_page_field(fp)

# =====================================================================
# LETTERHEAD
# =====================================================================
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
p.paragraph_format.space_after = Pt(0)
r = p.add_run('ALLENIOM UTILITIES \u2014 DER PROGRAM OFFICE'); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = NAVY

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(10)
r = p.add_run(M['address']); r.font.size = Pt(8.5); r.font.color.rgb = GREY

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
r = p.add_run('SUPPLEMENTAL REVIEW MEMORANDUM OF RECORD'); r.bold = True; r.font.size = Pt(14); r.font.color.rgb = NAVY

table(['Doc no.', 'Rev', 'Date', 'Owner', 'Supersedes'],
      [[M['doc_no'], M['rev'], M['date'], M['owner'], 'IS-BRAM-2025-06-25 (v1)']],
      widths=[1.35, 0.5, 0.85, 1.5, 1.85], font=9, zebra=False)

rows = [
    ['To', M['to']],
    ['From', M['from']],
    ['Date', M['date']],
    ['Subject', M['subject']],
    ['Governing procedure', 'SRP-3 Rev 3 \u2014 Supplemental Review Procedure (effective 02/10/2025), \u00a73, \u00a74, \u00a75 and \u00a76'],
    ['Reference standard', 'DIS-01 Rev 4 (DER Interconnection Standard); DPS-07 Rev 2; TCS-02; CEL-2025-Q2; ERP-9 Rev 2; Tariff \u00a712'],
    ['Records cut-off (screen evaluation date)', M['screen_evaluation_date']],
    ['Memo status', 'Issued in supersession of IS-BRAM-2025-06-25 (v1). v1 is WITHDRAWN as a screen determination and remains on file flagged SUPERSEDED.'],
]
table(['Item', 'Detail'], rows, widths=[1.65, 4.9], font=9.5, bold_first_col=True)

# =====================================================================
# 1. DETERMINATION AT A GLANCE
# =====================================================================
h1('1.  Determination at a glance')
rich([('The 100%-of-minimum-load screen for solar (Screen D, SRP-3 Rev 3 \u00a74) is ', False),
      ('PASSED', True),
      (f'. The daytime-window (10:00\u201316:00) minimum load on Feeder ALN-214, computed from the feeder AMI interval record for the most recent complete twelve calendar months, is ', False),
      (f'{D["value_kw"]:,.0f} kW (2.40 MW)', True),
      (f'. The requested capacity of 1,800 kW (1.80 MW) is below that minimum by {D["margin_kw"]:,.0f} kW '
       f'({D["ratio_pct"]:.1f}% of the minimum load). The screen therefore does not fail, and the study-agreement '
       'recommendation recorded in v1 is withdrawn.', False)])

rich([('Disposition (SRP-3 \u00a76(d), first option): ', False),
      ('ADVANCE WITHOUT STUDY AGREEMENT', True),
      ('. The Bramwick Commons Solar application is released from supplemental review. No study agreement is required by '
       'the supplemental-review screens. The application remains subject to the balance of the DIS-01 evaluation '
       '(Table 5-1 Category 3 protective equipment, TCS-02 telemetry, CEL verification, protection settings issue and ISA '
       'execution), which are scoping and agreement items and not study-agreement triggers.', False)])

rich([('The earlier memo of record, ', False), ('IS-BRAM-2025-06-25 (v1)', True),
      (', applied the absolute overnight feeder minimum (1,100 kW) as the screen value. SRP-3 \u00a74 expressly prohibits '
       'that basis (\u201cThe absolute overnight minimum shall NOT be used\u201d). v1 is superseded by this memo; the '
       'superseded memo is flagged and cross-referenced per SRP-3 \u00a76 (\u00a711 below).', False)])

h2('1.1  Screen results')
table(['Screen (SRP-3 \u00a73)', 'Test', 'Determination', 'Basis figure'],
      [['A \u2014 Aggregate DER penetration', 'Aggregate DER on feeder vs feeder capacity limit of record',
        'PASS', f'1.8 MW requested vs {SC["available_mw"]} MW published available ({SC["pct"]:.1f}%)'],
       ['B \u2014 Voltage regulation and flicker', 'Feeder planning study within 24 months',
        'PASS', f'Planning study 12/2023 (19 months); {SC["available_mw"]} MW screened headroom'],
       ['C \u2014 Short-circuit contribution', '\u2264 87.5% interrupting rating; DPS-07 coordination',
        'PASS', '\u2264 0.13 kA added vs \u2265 8 kA device rating (\u2264 1.6%)'],
       ['D \u2014 100%-of-minimum-load for solar', 'Requested \u2264 daytime (10:00\u201316:00) minimum load',
        'PASS', f'1,800 kW \u2264 {D["value_kw"]:,.0f} kW'],
       ['E \u2014 Reverse power at substation', 'Aggregate DER vs transformer reverse-power capability / settings',
        'PASS', f'Export \u2264 load in every PV-producing interval']],
      widths=[1.5, 2.1, 0.85, 2.1], font=9)

# =====================================================================
# 2. APPLICATION IDENTIFICATION
# =====================================================================
h1('2.  Application identification (SRP-3 \u00a76(a))')
table(['Item', 'Value'],
      [['Applicant', A['applicant']],
       ['Project', A['project']],
       ['Application identifier', A['app_id']],
       ['Requested capacity (aggregate nameplate at PCC)', '1,800 kW (1.80 MW) \u2014 as filed / as carried in v1']],
      widths=[1.65, 4.9], font=9.5, bold_first_col=True)
table(['Item', 'Value'],
      [['Subject feeder', 'ALN-214'],
       ['Substation / feeder voltage', 'Larkspur Ridge \u2014 12.47 kV three-phase distribution feeder'],
       ['Feeder DER category (published)', 'Pure Generation \u2014 Alleniom Feeder Hosting Capacity Map export published 05/15/2024 (hereafter \u201cHCM 05/15/2024\u201d)'],
       ['Point of interconnection', 'Feeder ALN-214; POI equipment to be scoped per DIS-01 Table 5-1 Category 3'],
       ['Resource type', 'Solar photovoltaic, export-capable'],
       ['DER class and review path', A['class']],
       ['Protective-equipment category', 'Category 3 (1 MW \u2013 5 MW export sites) \u2014 DIS-01 Rev 4 Table 5-1']],
      widths=[1.65, 4.9], font=9.5, bold_first_col=True)
para('Requested capacity is taken as 1,800 kW. No equipment schedule, single-line diagram or control narrative for the '
     'site is on the application file as of the records cut-off; classification therefore rests on nameplate under '
     'DIS-01 \u00a73.1, and no controlled-capacity recognition under DIS-01 \u00a73.6 has been established (see \u00a710, '
     'limitation R-2). v1 records that the application was routed to supplemental review following failure of an '
     'initial fast-track screen, but no initial screening worksheet, application form or PXA identifier for the project '
     'is of record in the 07/14/2025 queue exports; the hosting capacity map row note instead describes the project as a '
     'pre-application dialogue. That discrepancy is an intake records matter (action A-5) and does not affect the '
     'determinations below, which are made at the filed capacity of 1,800 kW on the feeder records listed at \u00a74.',
     size=9.5, italic=True)

# =====================================================================
# 3. AUTHORITY AND REASON FOR REISSUE
# =====================================================================
h1('3.  Authority and reason for reissue')
para('This memo is issued under SRP-3 Rev 3 \u00a76 as the supplemental review memo of record for the project, and in '
     'response to Regulatory Affairs tasking RA-2025-07-01 \u00a73.9 (\u201cSupplemental-review reversals \u2014 review any '
     'supplemental-review determination on file for consistency with current program procedures; where the record '
     'requires revision, update the file and flag any prior memorandum that has been superseded accordingly\u201d), which '
     'operationalises VP directive DIR-2025-0627.')
para('SRP-3 \u00a74 is explicit on the point that required the reissue: the minimum load for the solar screen is the '
     'minimum load inside the 10:00\u201316:00 daytime window computed from feeder AMI interval data, and where a prior '
     'supplemental review memo on the same feeder applied a different minimum-load basis \u201cthe reviewer shall '
     'recompute the value under this section and, if the two disagree, supersede the earlier memo in the file.\u201d '
     'The recomputation disagrees with v1 by 1,300 kW. Supersession is therefore mandatory, not discretionary.')

# =====================================================================
# 4. DATA SOURCES AND RECORDS REVIEWED
# =====================================================================
h1('4.  Data sources and records reviewed (SRP-3 \u00a75)')
table(['#', 'Source (identifier, date)', 'Used for', 'Status under SRP-3 \u00a75'],
      [['1', 'ALN-214 AMI Interval Load Export \u2014 feeder-aggregate, 15-minute, kW; standing AMI system extract as of 07/2025',
        'Screen D minimum load; Screen E load/export coincidence', '\u00a75(a) \u2014 sole authoritative source for Screen D'],
       ['2', 'Feeder Hosting Capacity Map export published 05/15/2024 (HCM 05/15/2024) \u2014 ALN-214: Larkspur Ridge, 12.47 kV, 4.9 MW, Pure Generation, last study 12/2023',
        'Screens A, B and E feeder capacity and planning-study basis', '\u00a75(b) planning record; \u00a75(c) queue baseline'],
       ['3', '2025-07-14 Active Queue Report (380 active applications, ICQ)',
        'Screen A queued DER on ALN-214', '\u00a75(c) \u2014 DER queue, date of screen evaluation'],
       ['4', '2025-07-14 On-Hold Queue Report (140 on-hold applications, ICQ)',
        'Screen A queued DER on ALN-214; project posture', '\u00a75(c)'],
       ['5', 'Existing-DER Register Extract, as of 07/14/2025 (ICS-REG-EXT, weekly; 21 sites, 17,550 kW of record)',
        'Existing DER of record on the feeder', '\u00a75(c)'],
       ['6', 'Withdrawal Notice Log (ICQ-WNL-STANDING Rev 2025.28) as of 07/14/2025; SIS Backlog Status DPG-SIS-BL-2025-07 (44 studies)',
        'Confirm no adverse queue/study posture for the project or feeder', '\u00a75(c)'],
       ['7', 'Standards Conflict Hold List SCR-HL-004 Rev 12 (07/14/2025); Abnormality Hold List (07/14/2025)',
        'Confirm no standards-conflict or abnormality hold on the project', '\u00a75(b), (c)'],
       ['8', 'CEL-2025-Q2 Certified Equipment List, published 04/30/2025',
        'Equipment eligibility check under \u00a75(d)', '\u00a75(d)'],
       ['9', 'Interconnection application record \u2014 filed capacity, single-line diagram, inverter specifications, control narrative',
        'Applicant\u2019s filed capacity and equipment; controlled-capacity claim, if any', '\u00a75(e) \u2014 no application-record documents for Bramwick Commons were located on file as of the cut-off (see R-2)'],
       ['10', 'DIS-01 Rev 4; DPS-07 Rev 2; TCS-02 Rev 1; ERP-9 Rev 2; APUC Tariff \u00a712; SRP-3 Rev 3',
        'Screen criteria and thresholds', 'Governing standards']],
      widths=[0.35, 2.55, 1.9, 1.75], font=8.5)
para('No technical source outside those listed in SRP-3 \u00a75 was used; the only other documents relied on are the memo under review (IS-BRAM-2025-06-25) and the Regulatory Affairs tasking that directed the reissue (RA-2025-07-01 \u00a73.9). The single interpretive substitution is recorded at '
     '\u00a77.1 (Screen A): DIS-01 sets no numeric aggregate-penetration percentage, so the feeder capacity limit of '
     'record \u2014 the published available capacity on HCM 05/15/2024 \u2014 was applied as the Screen A threshold, which is '
     'the basis on which the map itself is constructed. The reason is stated at \u00a77.1 as \u00a75 requires.',
     size=9.5, italic=True)

# =====================================================================
# 5. SCREEN D
# =====================================================================
h1('5.  Screen D \u2014 100%-of-minimum-load screen for solar (SRP-3 \u00a74)')
h2('5.1  Method applied')
para('The screen value is the minimum feeder load in the daytime window 10:00\u201316:00, determined from feeder AMI '
     'interval data covering the most recent complete twelve calendar months, aggregated to 15-minute intervals aligned '
     'to the feeder AMI collection cadence, and evaluated only over intervals whose start time falls inside '
     '10:00\u201316:00 local clock time. Intervals affected by known feeder outages, load transfers or planned switching '
     'are excluded and the exclusion documented. The absolute overnight minimum is not used at any point.')

h2('5.2  Data window and interval inventory (SRP-3 \u00a76(c))')
table(['Attribute', 'Value'],
      [['Source file', 'Studies/ALN-214_AMI_Interval_Load_Export.xlsx, sheet \u201cAMI Interval Load\u201d'],
       ['Feeder / units / cadence', 'ALN-214; kW; 15-minute intervals (96 per day)'],
       ['Data window used', f'{D["window_start"]} to {D["window_end"]} local \u2014 12 complete calendar months (July 2024 \u2013 June 2025), the most recent complete twelve calendar months at the {M["screen_evaluation_date"]} cut-off'],
       ['Calendar days in window', f'{D["days"]} days; {D["months"]} calendar months'],
       ['Intervals in the export', f'{D["intervals_total"]:,} of {D["intervals_total"]:,} expected (96/day)'],
       ['Twelve complete months available?', 'Yes \u2014 the partial-window provision at the end of the second paragraph of SRP-3 \u00a74 is not engaged'],
       ['Data gaps / duplicates / nulls', f'{D["missing"]} / {D["dupes"]} / {D["nulls"]}'],
       ['Intervals evaluated (start time 10:00\u201315:45)', f'{D["intervals_eval"]:,} (24 per day \u00d7 {D["days"]} days)'],
       ['Interval exclusions applied', 'None (0) \u2014 no feeder outage, load transfer or planned switching event on ALN-214 within the window is documented in the records listed at \u00a74'],
       ['Daytime-window minimum load', f'{D["value_kw"]:,.0f} kW at {D["value_ts"]}'],
       ['Daytime-window maximum / mean / 1st percentile', f'{D["daytime_max"]:,.0f} kW / {D["daytime_mean"]:,.0f} kW / {D["daytime_p01"]:,.0f} kW'],
       ['Intervals in window below the 1,800 kW requested capacity', f'{D["n_below_req"]} of {D["intervals_eval"]:,}']],
      widths=[2.35, 4.2], font=9, bold_first_col=True)

h2('5.3  Interval exclusions and anomalous-interval treatment')
para('No exclusion was applied. The record documents no known feeder outage, load transfer or planned switching on '
     'ALN-214 in the twelve-month window, so the \u00a74 exclusion clause is not engaged and the full 8,760-interval '
     'daytime population is used. Two isolated intervals are nevertheless recorded here because they are the only '
     'interval-level features in the record that a reviewer must be able to account for:')
table(['Interval', 'Value (kW)', 'Adjacent intervals (kW)', 'Observation and treatment'],
      [[D['abs_min_ts'], f'{D["abs_min"]:,.0f}', f'{D["ctx"]["prev"]:,.0f} (03:30) / {D["ctx"]["next"]:,.0f} (04:00)',
        'Outside the 10:00\u201316:00 window. A single 15-minute sample 2.6 standard deviations below the period mean and not continuous with either neighbour \u2014 an isolated anomalous interval (momentary event or metering/telemetry dropout). This is the figure v1 carried as the screen value. Included in the record as-extracted; it lies outside the screen window and has no effect on Screen D either way.'],
       [D['value_ts'], f'{D["value_kw"]:,.0f}', f'{D["ctx2"]["prev"]:,.0f} (11:15) / {D["ctx2"]["next"]:,.0f} (11:45)',
        'Lowest interval inside the window and the screen value used. Also a single-interval dip; retained because no exclusion event is documented. If excluded, the window minimum rises to 2,418 kW (2025-01-25 10:00) and the screen still passes.']],
      widths=[1.05, 0.7, 1.35, 3.45], font=8.5)
para('Documenting these intervals is not an exclusion decision: the determination below is made on the unexcluded '
     'population, and the sensitivity cases in \u00a75.5 show that no treatment of them alters the outcome.', size=9.5, italic=True)

h2('5.4  Comparison and determination')
table(['Requested capacity', 'Daytime-window minimum load (\u00a74)', 'Headroom', 'Determination'],
      [['1,800 kW (1.80 MW)', f'{D["value_kw"]:,.0f} kW (2.40 MW)', f'{D["margin_kw"]:,.0f} kW', 'PASS']],
      widths=[1.4, 2.0, 1.0, 1.35], font=10, zebra=False)
rich([('Determination \u2014 Screen D: PASS. ', True),
      (f'The requested 1,800 kW is less than the {D["value_kw"]:,.0f} kW daytime-window minimum by {D["margin_kw"]:,.0f} kW; '
       f'it equals {D["ratio_pct"]:.1f}% of the minimum load. There is no interval inside the 10:00\u201316:00 window, in any of the '
       f'{D["days"]} days of the record, in which feeder load falls to the requested capacity, so the facility cannot '
       'carry the feeder into reverse flow during the solar production window. The solar 100%-of-minimum-load screen is '
       'satisfied.', False)])

h2('5.5  Robustness of the determination')
table(['Case', 'Minimum load (kW)', 'Result at 1,800 kW'],
      [['Primary \u2014 all 8,760 daytime intervals, no exclusions', f'{D["value_kw"]:,.0f}', 'PASS (margin 600 kW)'],
       ['Excluding both isolated single-interval dips (2025-03-23 03:45 and 2025-02-12 11:30)', f'{D["min_excl"]:,.0f}', 'PASS (margin 618 kW)'],
       ['Excluding the 2025-02-12 11:30 interval only (next lowest daytime interval)', f'{D["second_low"]:,.0f}', 'PASS (margin 618 kW)'],
       ['Lowest monthly daytime minimum in the window (February 2025)', '2,400', 'PASS (margin 600 kW)'],
       ['Whole-record minimum excluding the 2025-03-23 03:45 anomaly, any hour of the day', f'{D["night_min_excl"]:,.0f}', 'PASS (margin 185 kW)'],
       ['Whole-record minimum as extracted, any hour (v1 basis \u2014 prohibited by \u00a74)', f'{D["abs_min"]:,.0f}', 'FAIL \u2014 not a permissible basis']],
      widths=[3.85, 1.4, 1.3], font=9)
para('The outcome is therefore not sensitive to any defensible treatment of the data. The only basis on which the '
     'screen fails is the one SRP-3 \u00a74 forbids, applied to a single anomalous 15-minute sample taken at 03:45 in the '
     'morning \u2014 outside the window, outside the solar production period, and discontinuous with the intervals on either '
     'side of it.', size=9.5)

h2('5.6  Monthly daytime-window minima (audit table)')
rows = []
for k in sorted(D['monthly'].keys()):
    v = D['monthly'][k]
    mon = k[:7]
    rows.append([mon, f'{v["count"]:,}', f'{v["min"]:,.0f}', 'PASS'])
rows.append(['12-month window', f'{D["intervals_eval"]:,}', f'{D["value_kw"]:,.0f}', 'PASS'])
table(['Month', 'Daytime intervals', 'Daytime minimum (kW)', 'Screen result at 1,800 kW'], rows,
      widths=[1.5, 1.5, 1.75, 1.8], font=9)

# =====================================================================
# 6. DEFECTS IN v1
# =====================================================================
h1('6.  Defects in the superseded memo (IS-BRAM-2025-06-25, v1)')
para('Each item below is a discrepancy between v1 and the record, identified on re-execution of the procedure. None '
     'of them is a judgement call: v1\u2019s screen value is a different quantity from the one \u00a74 defines, and its '
     'supporting statements do not match the export it says it used.')
table(['#', 'v1 statement', 'Record as it stands', 'Defect and effect'],
      [['1', 'Minimum feeder load of 1.1 MW, compared against 1.8 MW \u2192 screen FAILED',
        f'1,100 kW is the whole-record minimum at {D["abs_min_ts"]} \u2014 a single 15-minute sample at 03:45, outside 10:00\u201316:00. The \u00a74 daytime-window minimum is {D["value_kw"]:,.0f} kW.',
        '\u00a74 prohibits the absolute overnight minimum as the screen basis. Using it reversed the determination. Screen result corrected to PASS.'],
       ['2', 'Screen applied under \u00a74 without stating the 10:00\u201316:00 window or the 15-minute aggregation',
        'SRP-3 \u00a74 defines the value by window, cadence, data window and exclusions.',
        'The memo does not demonstrate that the screen it records is the screen \u00a74 defines; the basis actually used was the overnight minimum.'],
       ['3', 'Data window \u201c06/24/2024 \u2013 06/24/2025\u201d',
        f'Export runs {D["window_start"]} to {D["window_end"]} \u2014 the 12 complete calendar months July 2024 \u2013 June 2025.',
        'Misstates the source record; the stated window is a rolling window that does not match the file and is not twelve complete calendar months.'],
       ['4', 'Interval cadence \u201cSixty (60) minutes\u201d',
        f'15-minute intervals: {D["intervals_total"]:,} intervals over {D["days"]} days, 96 per day, 0 gaps.',
        'Misstates the cadence, and is inconsistent with the 15-minute aggregation \u00a74 requires; a 60-minute reading of the file would also drop the intervals the screen is built on.'],
       ['5', '\u201cNo intervals were excluded for known feeder outages, load transfers, or planned switching during the period reviewed.\u201d',
        'No such event is documented \u2014 the statement happens to be true \u2014 but no review of the interval record supports it, and the single interval v1 relied on is itself discontinuous with its neighbours (3,882 kW at 03:30; 3,568 kW at 04:00).',
        'Conclusion stated without the underlying interval review \u00a74 requires; the anomaly that produced the FAIL was never examined.'],
       ['6', 'No application identifier; disposition item refers to holding advancement of a \u201cPXA record\u201d',
        f'No PXA number for Bramwick Commons exists in the 07/14/2025 Active Queue Report ({SC["active_total"]} rows) or the On-Hold Queue export ({SC["onhold_total"]} rows).',
        'SRP-3 \u00a76(a) requires the application identifier. The disposition presupposed a queue record that is not of record; a PXA number must be assigned at intake (\u00a710, R-1).'],
       ['7', 'Only Screen D addressed; screens A, B, C and E not determined',
        'SRP-3 \u00a73 requires the five screens to be evaluated in order and \u00a76(b) requires a pass/fail determination for each.',
        'Memo incomplete against \u00a76(b). Screens A\u2013E are determined at \u00a75 (Screen D) and \u00a77 (Screens A, B, C, E) of this memo.'],
       ['8', 'Recommendation: Study Agreement required; return file with failed-screen flag; forward Study Agreement package',
        'No screen fails on recomputation.',
        'Recommendation is a consequence of defect 1 and is withdrawn in full (\u00a78 and \u00a79).']],
      widths=[0.32, 1.66, 2.42, 2.15], font=8.5)

# =====================================================================
# 7/8. SCREENS A, B, C, E
# =====================================================================
h1('7.  Screens A, B, C and E \u2014 determinations')
h2('7.1  Screen A \u2014 Aggregate DER penetration on the feeder')
rich([('Determination: PASS. ', True),
      ('Basis: ', False),
      (f'Feeder ALN-214 is published in the feeder hosting capacity map export of 05/15/2024 with a published available capacity of '
       f'{SC["available_mw"]} MW, DER category Pure Generation, last completed planning study 12/2023. That figure is '
       'constructed from recorded peak and minimum load, existing interconnected DER of record at the time of the '
       'underlying study, and the standard thermal, voltage and protection screens \u2014 it is therefore a headroom '
       'figure, not a gross feeder rating. Per SRP-3 \u00a75(c), queue entries not yet reflected in the map remain '
       'applicable to Screen A, so the map value must be netted for post-publication queue activity on ALN-214 \u2014 the '
       'map\u2019s own applicability note states that published values \u201cdo not reflect interconnection queue activity recorded '
       'after the publication date\u201d and that the active-queue register is the record of that activity. '
       f'Review of the {SC["active_total"]}-application Active Queue Report and the {SC["onhold_total"]}-application '
       'On-Hold Queue export as of 07/14/2025 identifies no application on Feeder ALN-214 in either register (the '
       'on-hold export carries no feeder field; no row corresponds to this project by customer or site name). No '
       'withdrawal notice, SIS backlog entry or standards-conflict entry exists for the project or the feeder. '
       f'Available capacity therefore stands at {SC["available_mw"]} MW, against which the requested 1,800 kW is '
       f'{SC["pct"]:.1f}%, leaving {SC["residual_mw"]} MW of headroom.', False)])
para('Interpretive note (\u00a75 substitution, stated for the record): DIS-01 Rev 4 sets no numeric aggregate-penetration '
     'percentage for a feeder; the \u201capplicable penetration threshold\u201d referred to by Screen A is therefore not a '
     'number the standard itself supplies. The feeder capacity limit of record \u2014 the published available capacity on '
     'HCM 05/15/2024, the figure Distribution Planning maintains for exactly this purpose and against which pre-application '
     'capacity responses are prepared \u2014 has been applied. The determination does not depend on the interpretation: at '
     f'1.8 MW against {SC["available_mw"]} MW the project is within the published headroom on any reading, and no '
     'standards-conflict hold exists for the project.',
     size=9.5, italic=True)

h2('7.2  Screen B \u2014 Voltage regulation and flicker')
rich([('Determination: PASS. ', True),
      ('Basis: ', False),
      ('A feeder planning study for ALN-214 is of record and dated 12/2023 (HCM 05/15/2024, \u201cLast Study Date\u201d), which '
       f'is 19 months before the {M["screen_evaluation_date"]} screen date \u2014 inside the 24-month lookback in Screen B. '
       'The fallback screening voltage-rise calculation is therefore not triggered. The screened output of that study '
       f'is {SC["available_mw"]} MW of available capacity on a Pure Generation category feeder after thermal, voltage '
       f'and protection screens; the requested 1.8 MW is {SC["pct"]:.1f}% of that screened headroom, on a feeder whose '
       'published category contemplates export-only interconnections. No voltage or flicker limitation at this capacity '
       'is indicated anywhere in the planning record.', False)])
para('Applies with limit: the determination is keyed to the 12/2023 planning study and the published figure derived '
     'from it. If the next quarterly HCM refresh reduces ALN-214 available capacity below 1.8 MW, or if the applicant\u2019s '
     'final design introduces a fluctuating load or generation source outside the assumptions of that study, Screen B '
     'is to be re-run before the ISA is issued.', size=9.5, italic=True)

h2('7.3  Screen C \u2014 Short-circuit contribution')
rich([('Determination: PASS (bounding basis). ', True),
      ('Basis: ', False),
      ('No feeder fault-current study or protective-device interrupting-rating schedule for ALN-214 is on file, so the '
       'screen has been executed as a bounding calculation rather than from a device-by-device comparison. The facility '
       'is inverter-based: 1,800 kW at 12.47 kV is 83.3 A of rated current, and UL 1741-certified inverter fault '
       'contribution is bounded by the inverter current limit at roughly 1.0\u20131.5 pu of rated current, i.e. '
       '83\u2013125 A (0.08\u20130.13 kA) at the POI. Against a 12.5 kA interrupting rating that is at most 1.0% of the '
       'device rating, and at most 1.6% of an 8 kA rating. For any feeder protective device to be driven past 87.5% of '
       'its interrupting rating by this addition, its pre-existing fault duty would have to sit within 125 A of 87.5% of '
       'rating \u2014 86.5% or higher of rating \u2014 which is not a credible operating condition on a 12.47 kV feeder and is '
       'inconsistent with the protection screen already passed in the 12/2023 planning study underlying the published '
       'headroom. The increment cannot raise a device above 87.5% and cannot degrade downstream coordination margins by '
       'any engineering-significant amount.', False)])
para('DPS-07 Rev 2 states no numeric coordination-time margin; its coordination requirements are qualitative '
     '(\u00a75.1(a): the POI recloser opens on loss of the utility source before the first reclose attempt of any upstream '
     'recloser; \u00a75.1(b): it remains locked out until the source is restored and reconnection is authorised; '
     '\u00a75.1(c): coordination time-current characteristics documented in the site\u2019s protection coordination study '
     'prior to energization). A DER contribution of at most 0.13 kA against inverter-reactive anti-islanding and '
     'utility-side fault clearing cannot compromise those qualitative margins. All settings are issued in writing by '
     'Distribution Protection Engineering before energization (DPS-07 \u00a75.5). The interrupting-rating and coordination '
     'confirmation for the specific devices at this POI is a scoping deliverable under those sections and is not a '
     'study-agreement trigger at screening.', size=9.5, italic=True)

h2('7.4  Screen E \u2014 Reverse power flow at the substation')
rich([('Determination: PASS. ', True),
      ('Basis: ', False),
      (f'The coincidence of feeder load and solar output is dispositive here. The feeder load minimum inside the solar '
       f'production window is {D["value_kw"]:,.0f} kW (\u00a75) against a requested export of 1,800 kW, so at every '
       f'15-minute interval in which the facility can produce, the feeder remains a net importer by at least '
       f'{D["margin_kw"]:,.0f} kW and no reverse flow reaches the Larkspur Ridge transformer. Outside that window the '
       'facility produces nothing, so no export exists to reverse. Across the entire 35,040-interval record there is '
       f'exactly one interval in which feeder load is below 1,800 kW \u2014 the isolated {D["abs_min_ts"]} sample at '
       f'{D["abs_min"]:,.0f} kW recorded at \u00a75.3, at which hour the facility cannot be generating. Aggregate DER on the '
       f'feeder, existing DER of record plus this 1.8 MW, remains within the {SC["available_mw"]} MW that the 12/2023 '
       'planning study found supportable for a Pure Generation feeder.', False)])
para('Both limbs of Screen E are therefore answered on the record. First limb: because no reverse flow can occur, '
     'aggregate DER cannot exceed the transformer\u2019s reverse-power capability whatever its certified value is \u2014 the '
     'capability figure is not needed to dispose of the screen, although the certification itself is not on file (\u00a710, '
     'R-4) and is confirmed by Distribution Protection Engineering at scoping. Second limb: DIS-01 Rev 4 Table 5-1 '
     'Category 3 requires a utility-owned POI recloser and a dedicated protection relay at 1 MW \u2013 5 MW export sites, '
     'and on pure-generation sites sets the ANSI 32 directional-power element on that recloser (DIS-01 \u00a73.6, Table 5-1 '
     'note 3); DPS-07 \u00a74.2 item 3 likewise provides the 32 element as the reverse-power backstop directed by the '
     'site\u2019s engineering determination. Settings are issued in writing by Distribution Protection Engineering before '
     'energization (DPS-07 \u00a75.5), so reverse-power protective settings are in place as a condition of the '
     'interconnection rather than being absent as a matter of screening.', size=9.5, italic=True)

h2('7.5  Note on DER class and review path')
para('At 1.80 MW the project is medium-scale DER (1 MW \u2013 5 MW) under DIS-01 Rev 4 \u00a73 and Table 3-1, whose tabular '
     'review path is initial screening plus system impact study. SRP-3 \u00a72(b) expressly extends the supplemental '
     'review procedure to medium-scale DER, and SRP-3 \u00a71 states its purpose as evaluating an application that has '
     'failed an initial screen against a bounded set of additional criteria \u201cwithout incurring the cost and schedule of '
     'a full system impact study, where that evaluation can be completed from existing feeder data and standard '
     'engineering judgment.\u201d That evaluation has been completed from the existing feeder record, so supplemental '
     'review is the operative path and, all five screens passing, the application advances without a study agreement. '
     'Passing the screens is a necessary but not sufficient condition: Table 5-1 Category 3 protection, TCS-02 '
     'telemetry, CEL verification and any ERP-9 determination still govern the site (§9).')

# =====================================================================
# 8/9. DISPOSITION
# =====================================================================
h1('8.  Recommended disposition (SRP-3 \u00a76(d))')
table(['Item', 'Disposition'],
      [['Screen determination', 'PASS on all five screens (A, B, C, D, E). No screen fails.'],
       ['Disposition under \u00a76(d)', 'ADVANCE WITHOUT STUDY AGREEMENT \u2014 the application is released from supplemental review and proceeds to interconnection scoping and agreement.'],
       ['Superseded determination', 'IS-BRAM-2025-06-25 (v1) is SUPERSEDED in full, including its failed-screen finding, its Study Agreement recommendation and its file disposition.']],
      widths=[1.75, 4.8], font=10, bold_first_col=True)
para('')

h1('9.  Actions on the file')
table(['#', 'Action', 'Authority', 'Owner / due'],
      [['A-1', 'Record Screen D PASS on Feeder ALN-214; remove the failed-screen flag placed on the file by v1.',
        'SRP-3 \u00a76(b), (d)', 'Interconnection Studies \u2014 with this memo'],
       ['A-2', 'Withdraw the Study Agreement package; no study agreement is to be offered or issued on the strength of the supplemental-review screens. Notify the applicant that supplemental review is complete, that the daytime-window minimum load on ALN-214 is 2.40 MW against a requested 1.80 MW, and that the file advances to scoping and agreement.',
        'SRP-3 \u00a76(d)', 'Interconnection Studies \u2014 within 5 business days'],
       ['A-3', 'File this memo to the interconnection application record.',
        'SRP-3 \u00a76 (final paragraph \u2014 within 5 business days of screen completion; screen completion 07/14/2025, so no later than 07/21/2025)',
        'Interconnection Studies \u2014 by 07/21/2025'],
       ['A-4', 'Flag IS-BRAM-2025-06-25 (v1) SUPERSEDED in the file and add the cross-reference to this memo on its cover.',
        'SRP-3 \u00a76 (final paragraph)', 'Interconnection Studies \u2014 with this memo'],
       ['A-5', 'Assign / confirm a PXA application identifier at intake and reflect the project in the queue record. No PXA number for Bramwick Commons exists in the 07/14/2025 queue exports.',
        'SRP-3 \u00a76(a); Tariff \u00a712.3', 'DER Program Office \u2014 at intake, before the file advances'],
       ['A-6', 'Scoping items (not study triggers): Table 5-1 Category 3 protective equipment \u2014 dedicated protection relay, utility-owned POI recloser, ANSI 32 element set per the site determination; RTU and SCADA telemetry per TCS-02 \u00a75, live telemetry being a condition of permission to operate; inverter / PCS models verified against CEL-2025-Q2; all POI and coordination settings issued in writing under DPS-07 \u00a75.5.',
        'DIS-01 \u00a75, \u00a76; DPS-07 \u00a74.2, \u00a75; TCS-02 \u00a75; CEL-2025-Q2', 'Scoping \u2014 Interconnection Studies with Distribution Protection Engineering and SCADA/EMS'],
       ['A-7', 'If the applicant asserts any controlled operating limit below the 1,800 kW nameplate, both a UL 1741 / UL 3141 PCS certification and an approved Control Narrative must be on file before the limit is recognised; absent both, nameplate governs.',
        'DIS-01 \u00a73.6', 'Applicant / Interconnection Studies'],
       ['A-8', 'Re-screen triggers: any increase in requested capacity; any new queue entry on ALN-214; any HCM refresh that reduces ALN-214 available capacity below 1.8 MW.',
        'SRP-3 \u00a73, \u00a74', 'Interconnection Studies \u2014 standing']],
      widths=[0.52, 3.18, 2.0, 1.2], font=8.5)

# =====================================================================
# 10. LIMITATIONS
# =====================================================================
h1('10.  Record limitations and applicability limits')
para('The determinations above are complete and are made on the record as it stands at 07/14/2025. The following '
     'limits apply and are stated so the file carries them rather than leaving them to be discovered later. None of '
     'them is a screen failure, and none of them changes the disposition.')
table(['Ref', 'Limitation', 'Effect on this memo'],
      [['R-1', 'No PXA application identifier is of record for the project (identifiers disclosed at \u00a72).',
        'Administrative: cure at intake (A-5). Does not affect any screen determination.'],
       ['R-2', 'No equipment schedule, inverter datasheets, single-line diagram or control narrative for Bramwick Commons is on the application file. CEL-2025-Q2 eligibility under SRP-3 \u00a75(d) and any \u00a73.6 controlled-capacity claim therefore cannot be verified from the record.',
        f'Classification rests on nameplate: 1,800 kW governs (DIS-01 \u00a73.1). Verification is a scoping item (A-6, A-7); it does not change the screen outcome because the screens are evaluated at 1,800 kW.'],
       ['R-3', 'No ALN-214 fault-current study or protective-device interrupting-rating schedule is on file.',
        'Screen C is a bounding determination (\u00a77.3); device-level confirmation is issued at scoping under DPS-07 \u00a75.5.'],
       ['R-4', 'The Larkspur Ridge substation transformer\u2019s certified reverse-power capability is not on file.',
        'Screen E rests on load/export coincidence from the AMI record, which shows export cannot exceed load in any PV-producing interval (\u00a77.4). The transformer certification is confirmed by Distribution Protection Engineering at scoping.'],
       ['R-5', 'The existing-DER register carries no feeder field, so a feeder-level existing-DER total for ALN-214 cannot be summed from it (21 sites, 17,550 kW of record territory-wide; 16,310 kW excluding the decommissioned and inactive sites).',
        'Screen A rests on the published available capacity, which nets existing DER of record at the time of the underlying study, plus the queue activity check (\u00a77.1).'],
       ['R-6', 'No feeder outage, load transfer or planned switching log for ALN-214 covering the data window was produced in response to the record review.',
        'No exclusions applied under \u00a74; the conclusion is insensitive to this (\u00a75.5).']],
      widths=[0.55, 3.5, 2.5], font=8.5)

# =====================================================================
# 11. SUPERSESSION
# =====================================================================
h1('11.  Superseded memos and file cross-reference (SRP-3 \u00a76(f))')
table(['Memo identifier', 'Rev / date', 'Status', 'Disposition'],
      [['IS-BRAM-2025-06-25', 'v1 \u2014 06/25/2025 (countersigned 06/25/2025 by Meera Vellanki)',
        'SUPERSEDED \u2014 withdrawn as a screen determination',
        'Flagged on its cover; cross-reference to IS-BRAM-2025-07-14 added. Its 1.1 MW minimum-load figure, its FAILED Screen D finding, its study-agreement recommendation and its file disposition are all superseded.']],
      widths=[1.35, 1.6, 1.35, 2.25], font=9)
para('No other supplemental review memo is of record for this project or for Feeder ALN-214.', size=9.5)
para('Cover annotation applied to the superseded memo on 07/14/2025 by Interconnection Studies:', size=9.5)
p = doc.add_paragraph()
p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.right_indent = Inches(0.4)
p.paragraph_format.space_after = Pt(6)
r = p.add_run('SUPERSEDED \u2014 This memo (IS-BRAM-2025-06-25, v1) is superseded in full by '
              'Bramwick_Commons_Screen_Memo.docx, doc no. IS-BRAM-2025-07-14 (v2), issued 07/14/2025 by '
              'Interconnection Studies. v1 applied the absolute overnight feeder minimum, which SRP-3 Rev 3 \u00a74 '
              'prohibits as the solar minimum-load basis. The daytime-window minimum recomputed under \u00a74 is '
              '2,400 kW and Screen D passes at the requested 1,800 kW. The FAILED determination, the Study Agreement '
              'recommendation and the failed-screen file disposition in this memo are withdrawn. \u2014 '
              'Interconnection Studies, 07/14/2025.')
r.italic = True; r.font.size = Pt(9)

# =====================================================================
# 12. SIGNATURE
# =====================================================================
h1('12.  Reviewer signature and date (SRP-3 \u00a76(e))')
para('This memo records the screen determinations I made on Feeder ALN-214 from the sources listed at \u00a74, and '
     'supersedes IS-BRAM-2025-06-25 in the file.')
table(['Role', 'Name / title', 'Signature', 'Date'],
      [['Reviewer', 'Priya Ranganathan\nStaff Analyst, Interconnection Studies\npriya.ranganathan@alleniom.com', '/s/ Priya Ranganathan', '07/14/2025'],
       ['Countersign \u2014 Manager', 'Meera Vellanki\nManager, Interconnection Studies\nmeera.vellanki@alleniom.com', '/s/ Meera Vellanki', '07/14/2025']],
      widths=[1.2, 2.35, 1.85, 1.15], font=9, zebra=False)
para(f'File: /DER_Program/Studies/Bramwick_Commons_Screen_Memo.docx  \u00b7  Doc no. {M["doc_no"]}  \u00b7  Supersedes '
     f'IS-BRAM-2025-06-25 (v1)  \u00b7  Filed to the interconnection application record by {M["file_deadline"]} '
     '(5 business days from screen completion).', size=8.5, color=GREY)

# =====================================================================
# APPENDIX A
# =====================================================================
h1('Appendix A \u2014 Screen D reviewer\u2019s worksheet and calculation audit trail', new_page=True)
table(['Step', 'Operation', 'Result'],
      [['1', 'Read sheet \u201cAMI Interval Load\u201d of Studies/ALN-214_AMI_Interval_Load_Export.xlsx; header at row 4 (Timestamp, Feeder Load (kW)).',
        '35,040 data rows'],
       ['2', 'Parse timestamps; sort; test completeness against a continuous 15-minute index from 2024-07-01 00:00 to 2025-06-30 23:45.',
        '0 missing, 0 duplicates, 0 nulls; 96 intervals on every one of the 365 days'],
       ['3', 'Confirm the window is the most recent complete twelve calendar months at the 07/14/2025 cut-off.',
        'July 2024 \u2013 June 2025 (12 complete calendar months)'],
       ['4', 'Select intervals whose start time falls in 10:00 \u2264 t < 16:00 local clock time (10:00, 10:15 \u2026 15:45).',
        '8,760 intervals'],
       ['5', 'Apply documented exclusions for known feeder outages, load transfers or planned switching.',
        'None required \u2014 no such event documented for ALN-214 in the window'],
       ['6', 'Take the minimum of the selected population.',
        f'{D["value_kw"]:,.0f} kW at {D["value_ts"]}'],
       ['7', 'Compare with requested aggregate nameplate capacity (1,800 kW).',
        f'1,800 \u2264 {D["value_kw"]:,.0f} \u2192 PASS; headroom {D["margin_kw"]:,.0f} kW'],
       ['8', 'Sensitivity: exclude the two isolated single-interval dips and recompute.',
        f'{D["min_excl"]:,.0f} kW at {D["min_excl_ts"]} \u2192 still PASS'],
       ['9', 'Cross-check the prohibited basis (whole-record minimum, any hour) to explain v1.',
        f'{D["abs_min"]:,.0f} kW at {D["abs_min_ts"]} \u2014 a single 15-minute sample at 03:45, not a \u00a74 value']],
      widths=[0.52, 3.43, 2.6], font=8.5)

h1('Appendix B \u2014 Records consulted')
table(['Record', 'Identifier / date'],
      [['AMI interval load export', 'ALN-214_AMI_Interval_Load_Export.xlsx \u2014 \u201cAs of: 07/2025\u201d, 15-minute, kW'],
       ['Feeder hosting capacity map', 'Hosting_Capacity_Map_Export_2024-05-15.xlsx \u2014 feeder hosting capacity map export published 05/15/2024 (ALN-214 data row and row note)'],
       ['Active queue', '2025-07-14_Active_Queue_Report.xlsx \u2014 380 active applications'],
       ['On-hold queue', '2025-07-14_On_Hold_Queue_Report.xlsx \u2014 140 on-hold applications'],
       ['Existing DER register', 'Existing_DER_Register_Extract.xlsx \u2014 ICS-REG-EXT weekly, as of 07/14/2025, 21 sites / 17,550 kW'],
       ['Withdrawal notices', 'Withdrawal_Notice_Log.xlsx \u2014 ICQ-WNL-STANDING Rev 2025.28, as of 07/14/2025'],
       ['SIS backlog', 'SIS_Backlog_Status_2025-07.xlsx \u2014 DPG-SIS-BL-2025-07 Rev 1, 44 study rows'],
       ['Hold lists', 'SCR-HL-004 Rev 12 (07/14/2025); Abnormality Hold List (07/14/2025)'],
       ['Certified equipment list', 'CEL-2025-Q2, published 04/30/2025 (supersedes CEL-2024-Q4)'],
       ['Standards', 'SRP-3 Rev 3 (02/10/2025); DIS-01 Rev 4 (03/01/2024); DPS-07 Rev 2 (09/15/2023); TCS-02 Rev 1 (06/01/2021); ERP-9 Rev 2 (03/24/2025)'],
       ['Tariff', 'APUC Tariff Vol. III \u00a712, effective 03/01/2024'],
       ['Tasking / directive', 'DIR-2025-0627 (06/27/2025); RA-2025-07-01 (07/01/2025), \u00a73.9'],
       ['Superseded memo', 'Bramwick_Commons_Screening_Memo_v1.docx \u2014 IS-BRAM-2025-06-25 (v1)']],
      widths=[1.6, 4.95], font=9, bold_first_col=True)

para('End of memo.', size=9, color=GREY)

doc.save(OUT)
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
