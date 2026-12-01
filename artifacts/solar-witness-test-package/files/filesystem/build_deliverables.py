#!/usr/bin/env python3
"""Build Municipal_Witness_Test_Package.docx from design_state.json (single source of truth)."""
import json
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

S = json.load(open('/filesystem/design_state.json'))
NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x44, 0x44, 0x44)

doc = Document()

st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(10)
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.space_before = Pt(0)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')

for name, size, color, before, after in [
    ('Heading 1', 13, NAVY, 14, 5),
    ('Heading 2', 11, NAVY, 10, 4),
    ('Heading 3', 10.5, GREY, 8, 3),
]:
    h = doc.styles[name]
    h.font.name = 'Calibri'
    h.font.size = Pt(size)
    h.font.bold = True
    h.font.color.rgb = color
    h.paragraph_format.space_before = Pt(before)
    h.paragraph_format.space_after = Pt(after)
    h.paragraph_format.keep_with_next = True

sec = doc.sections[0]
sec.top_margin = Inches(0.85)
sec.bottom_margin = Inches(0.8)
sec.left_margin = Inches(0.85)
sec.right_margin = Inches(0.85)
USABLE = sec.page_width - sec.left_margin - sec.right_margin


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hexcolor)
    tcPr.append(shd)


def cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, val in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement('w:' + tag)
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def no_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:cantSplit')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def add_table(headers, rows, widths=None, font=8.5, header_fill='1F3A5F', zebra=True):
    ncol = len(headers)
    t = doc.add_table(rows=1, cols=ncol)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    cell_margins(t)
    if widths is None:
        widths = [1.0] * ncol
    tot = float(sum(widths))
    ws = [Emu(int(USABLE * w / tot)) for w in widths]
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.width = ws[i]
        c.text = ''
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(1)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(font)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        shade(c, header_fill)
    for ri, rowdata in enumerate(rows):
        cells = t.add_row().cells
        no_split(t.rows[-1])
        for i, val in enumerate(rowdata):
            c = cells[i]
            c.width = ws[i]
            c.text = ''
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run('' if val is None else str(val))
            r.font.size = Pt(font)
            if zebra and ri % 2 == 1:
                shade(c, 'F2F4F7')
    return t


def kv_table(rows, widths=(1.0, 2.2), font=8.5, fill='E8ECF2'):
    t = doc.add_table(rows=0, cols=2)
    t.style = 'Table Grid'
    t.autofit = False
    cell_margins(t)
    tot = float(sum(widths))
    ws = [Emu(int(USABLE * w / tot)) for w in widths]
    for k, v in rows:
        cells = t.add_row().cells
        no_split(t.rows[-1])
        cells[0].width, cells[1].width = ws
        for i, txt in enumerate((k, v)):
            c = cells[i]
            c.text = ''
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            r = p.add_run(str(txt))
            r.font.size = Pt(font)
            if i == 0:
                r.bold = True
                if fill:
                    shade(c, fill)
    return t


def para(text='', size=10, bold=False, italic=False, space_after=5, align=None, color=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    if align is not None:
        p.alignment = align
    r = p.add_run(text)
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color is not None:
        r.font.color.rgb = color
    return p


def bullet(text, size=9.5, style='List Bullet'):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.left_indent = Inches(0.30)
    p.paragraph_format.first_line_indent = Inches(-0.18)
    r = p.add_run(text)
    r.font.size = Pt(size)
    return p


def add_field(paragraph, instr):
    r = paragraph.add_run()
    f1 = OxmlElement('w:fldChar'); f1.set(qn('w:fldCharType'), 'begin')
    it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = instr
    f2 = OxmlElement('w:fldChar'); f2.set(qn('w:fldCharType'), 'separate')
    t = OxmlElement('w:t'); t.text = '1'
    f3 = OxmlElement('w:fldChar'); f3.set(qn('w:fldCharType'), 'end')
    r._r.append(f1); r._r.append(it); r._r.append(f2); r._r.append(t); r._r.append(f3)
    r.font.size = Pt(8)


# ---------- header / footer ----------
hdr = sec.header.paragraphs[0]
hdr.text = ''
hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = hdr.add_run('%s · %s · record date %s' % (S['doc']['doc_no'], S['doc']['rev'], S['doc']['record_date']))
r.font.size = Pt(8); r.font.color.rgb = GREY
ftr = sec.footer.paragraphs[0]
ftr.text = ''
ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = ftr.add_run('Alleniom Utilities — DER Program Office · Municipal Witness-Test Scope and Scheduling Package · page ')
r.font.size = Pt(8); r.font.color.rgb = GREY
add_field(ftr, 'PAGE')
r = ftr.add_run(' of ')
r.font.size = Pt(8); r.font.color.rgb = GREY
add_field(ftr, 'NUMPAGES')

# ---------- cover ----------
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(6)
p.paragraph_format.space_after = Pt(2)
r = p.add_run(S['doc']['org']); r.font.size = Pt(11); r.bold = True; r.font.color.rgb = NAVY
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(10)
r = p.add_run(S['doc']['address']); r.font.size = Pt(8.5); r.font.color.rgb = GREY

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(4)
r = p.add_run(S['doc']['title']); r.font.size = Pt(20); r.bold = True; r.font.color.rgb = NAVY
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(14)
r = p.add_run(S['doc']['subtitle']); r.font.size = Pt(11); r.italic = True; r.font.color.rgb = GREY

kv_table([(k, v) for k, v in S['control']], widths=(1.15, 2.35), font=7.9)

doc.add_page_break()
para('Basis of this package', size=10.5, bold=True, space_after=3)
para('This package fixes, as the record stood on 07/14/2025, (i) which arrays of the six-array municipal '
     'commissioning batch remain in scope; (ii) for each array in scope, whether the inverter or power conversion '
     'equipment actually installed there is carried on the current Certified Equipment List; (iii) for each array '
     'that is not carried, the tests to be performed and their basis, who performs and witnesses them, and what '
     'must be on file first; and (iv) the arrays the System Operations Center can be asked to release on that '
     'record. The waiver disposition itself is Standards Engineering\'s and is not made here.', size=9.5)
para('Determinations are made against the record as it stood at close of business 07/14/2025, before the '
     '08/15/2025 Alleron Municipal League response. Every carriage determination was checked against the CEL '
     'edition in force on that date — CEL-2025-Q2, published 04/30/2025 — and not against the edition the '
     'checklist relied on.', size=9.5)

# ---------- 1 summary ----------
doc.add_heading('1. Determination summary', level=1)
for i, f in enumerate(S['summary_findings'], 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Inches(0.30)
    p.paragraph_format.first_line_indent = Inches(-0.30)
    r = p.add_run('%d.\t' % i); r.bold = True; r.font.size = Pt(9.5)
    r = p.add_run(f); r.font.size = Pt(9.5)

para()
doc.add_heading('Roll-up by array', level=2)
roll = []
for a in S['arrays']:
    roll.append([a['short'], a['capacity'].split(';')[0], a['cel_result'].split('—')[0].strip(),
                 a['determination'].split('—')[0].strip(), a['consequence'].split('.')[0] + '.'])
roll.insert(5, ['Tresbay Community Center', '560 kW', 'Out of batch', 'NOT DETERMINED',
                'Withdrawn 07/09/2025 — no determination and no scheduling item'])
add_table(['Array', 'Capacity', 'CEL-2025-Q2', 'Determination', 'Consequence'],
          roll, widths=(1.15, 0.55, 0.85, 1.2, 1.75), font=8)

# ---------- 2 sources ----------
doc.add_heading('2. Records examined and the criteria they supply', level=1)
para('Every input document, register, case record and wiki page bearing on the batch was read in full. The table '
     'records what each source supplies and how it was used; material that is superseded, historical or otherwise '
     'non-binding is identified as such.', size=9.5)
add_table(['Source', 'Identifier / date', 'Provisions or content relied on', 'Use in this package'],
          S['sources'], widths=(1.2, 0.8, 1.55, 1.4), font=7.6)
para()
para('Checks that returned nothing', size=9.5, bold=True, space_after=3)
para('The mail store contains no correspondence from any of the six municipal applicants; calendar searches for '
     'witness-test and batch events returned no entries; and no batch facility appears on the Withdrawal Notice '
     'Log. The batch record therefore rests on the six checklists and on case WP-45. The commissioning wiki pages '
     'were compared with the controlled PDFs and spreadsheet and agree with them, so the controlled files govern.',
     size=9.5)

# ---------- 3 scope ----------
doc.add_heading('3. Batch scope as of 07/14/2025', level=1)
para('The batch is the six municipal commissioning checklists filed in the Program Office municipal commissioning '
     'folder. ENG-PRC-014 §2 covers all six: each is a commercial small-scale facility between 500 kW and 1 MW, so '
     'none falls below the 500 kW program threshold into the Simplified Small-Systems Process, and none is large '
     'enough to leave the commercial small-scale class. Scope therefore turns on whether an array left the batch '
     'after the checklists were filed, not on class or capacity.', size=9.5)
add_table(['Array', 'Checklist', 'Capacity / class', 'In scope 07/14/2025', 'Basis'],
          S['batch'], widths=(1.25, 0.9, 0.95, 0.65, 1.55), font=8)
para()
para('Scope result: five arrays in scope; Tresbay Community Center out of the batch.', size=9.5, bold=True)
para('Tresbay left the batch on the applicant\'s withdrawal of 07/09/2025, which the Program Office case record '
     '(WP-45) carries. Nothing else removed an array: no in-scope array is on the Standards Conflict Hold List '
     '(SCR-HL-004 Rev 12) or the Abnormality Hold List at 07/14/2025, none has been withdrawn on the Withdrawal '
     'Notice Log, and no legacy DER in the Existing-DER Register Extract shares a service address with any of the '
     'five arrays — that extract carries no feeder or POI field, so the aggregation check it supports is '
     'address-level only (§9, item 10). One records point attaches to the exclusion and is noted at '
     '§9, item 8: POL-QM-05 §2.2 requires the applicant\'s written withdrawal confirmation to be held in the file, '
     'and that writing should be preserved against PXA-2025-0061.', size=9.5)

# ---------- 4 the test ----------
doc.add_heading('4. The carriage test applied', level=1)
para('ENG-PRC-014 Rev 3 governs. §3 states the rule: a witness-test waiver applies only to equipment listed on the '
     'current edition of the Certified Equipment List at the waiver date, and equipment not carried on the current '
     'edition requires an on-site witness test before Permission to Operate is issued. §4.1 puts the operative step '
     'on the commissioning coordinator: confirm the edition identifier and the “supersedes” reference on the CEL '
     'cover page, confirm that no more recent edition has been published, then locate the exact make, model and '
     'firmware family of each installed inverter and protective device in the body of the current edition and '
     'record the row reference. Five corollaries close the obvious escape routes, and four of them bear directly on '
     'this batch:', size=9.5)
bullet('Corollary 3 — withdrawal of a listing at a CEL republication is a substantive event; a model carried on a '
       'prior edition and not carried forward confers no eligibility once the successor edition takes effect.')
bullet('Corollary 4 — front-matter footnotes, cross-references and historical annotations describing a prior '
       'edition are informational only; they do not extend eligibility to a model that is not itself listed in the '
       'body of the current edition. This is what defeats the Holcott pre-marking.')
bullet('Corollary 2 — every inverter and power conversion system installed at the facility must be on the current '
       'edition; one unlisted component makes the facility ineligible. This is what defeats any argument that the '
       'Darnwick array might qualify on some other basis.')
bullet('Corollary 5 and §4.1 — the edition in force on the waiver date is the sole reference. A model listed when '
       'the application was filed, or when the array was commissioned, but delisted on the waiver date, requires the '
       'test.')
para()
para('Edition currency. CEL-2025-Q2 (doc no. CEL-2025-Q2, revision Q2-2025) carries an effective date of '
     '04/30/2025 and supersedes CEL-2024-Q4 (published 10/31/2024). Its front matter schedules CEL-2025-Q3 for '
     '07/31/2025, which had not been published on 07/14/2025. CEL-2025-Q2 is therefore the edition in force and '
     'the sole reference for every determination below. It carries 34 inverter models across nine manufacturers '
     '(Inverters rows 2–35) and six power control system models (rows 2–7).', size=9.5)
para('What was searched. Each array\'s installed equipment, as recorded on its checklist, was looked up by '
     'manufacturer and model across every sheet of CEL-2025-Q2 — front matter, both equipment tabs and the notes '
     'sheet — and, only to establish history, across CEL-2024-Q4. A model present in the body of the current '
     'edition is reported as CARRIED with its row reference, listing basis and effective date, as §4.1 requires for '
     'the checklist record. A model absent from the body of the current edition is reported as NOT CARRIED with the '
     'search that establishes the absence; a prior-edition row reference is reported only as history.', size=9.5)

# ---------- 5 determinations ----------
doc.add_heading('5. Carriage determinations', level=1)
para('Each array in scope is determined below against CEL-2025-Q2. The call is made one way or the other: CARRIED '
     'or NOT CARRIED, with the basis relied on. A positive carriage determination is an eligibility determination '
     'under §4.1 and is forwarded to Standards Engineering; it is not a waiver.', size=9.5)
for i, a in enumerate(S['arrays'], 1):
    doc.add_heading('5.%d  %s — %s' % (i, a['name'], a['determination'].split('—')[0].strip()), level=2)
    kv_table([
        ('Host / site', '%s · %s' % (a['host'], a['site'])),
        ('Capacity and class', a['capacity']),
        ('Application / POI', a['app']),
        ('Checklist of record', a['checklist']),
        ('Equipment recorded as installed', a['installed']),
        ('CEL-2025-Q2 look-up', a['cel_result']),
        ('Determination', a['determination']),
        ('Basis relied on', a['basis']),
        ('Consequence', a['consequence']),
        ('Record notes', a['notes']),
    ], widths=(1.0, 2.5), font=8.4)

doc.add_heading('5.6  Tresbay Community Center Array — out of batch, not determined', level=2)
kv_table([
    ('Facility', S['tresbay']['name']),
    ('Record', S['tresbay']['detail']),
    ('Carriage, for completeness only', S['tresbay']['carriage']),
    ('Effect', S['tresbay']['effect']),
], widths=(1.0, 2.5), font=8.4)

para()
para('Verdict on the batch: three arrays carried, two not carried. The two not-carried arrays are the whole of the '
     'witness-test scope and are taken forward in §6; the three carried arrays are forwarded to Standards '
     'Engineering for disposition and are dealt with for release in §7.', size=9.5, bold=True)

# ---------- 6 witness test scope ----------
doc.add_heading('6. Witness-test scope for the arrays that are not carried', level=1)
para('This section is the scope of work for Darnwick Elementary School and Holcott Public Library. It states the '
     'tests to be performed and their basis, who performs and who witnesses, and what must be on file before the '
     'test can be held and before the test record can support PTO.', size=9.5)

doc.add_heading('6.1  Tests to be performed and their basis', level=2)
para('The minimum set is fixed by ENG-PRC-014 §4.2 — testing per IEEE 1547.1 including, at minimum, the '
     'protective-function trip tests, the anti-islanding test and the ride-through verifications. To that minimum '
     'are added the settings-verification items that each checklist already relies on, because the witnessed test '
     'is what proves those settings in service.', size=9.5)
add_table(['ID', 'Test', 'Basis', 'Evidence the witness record must carry'],
          S['tests'], widths=(0.35, 1.15, 1.4, 1.4), font=7.8)

doc.add_heading('6.2  Who performs and who witnesses', level=2)
para('§4.2 is explicit about the division: the customer or the customer\'s commissioning agent supplies the test '
     'plan, the calibrated instrumentation and the qualified personnel to operate the equipment, and the Alleniom '
     'witness engineer observes, records and dispositions the test under §4.3. The commissioning coordinator '
     'schedules the test with the customer or agent, targeting the earliest mutually available date consistent with '
     'construction-complete status and the availability of a witness engineer.', size=9.5)
add_table(['Array', 'Performs the test', 'Witnesses', 'Schedules and holds the record', 'Notes'],
          S['who'], widths=(0.75, 1.25, 1.2, 0.75, 1.35), font=7.8)
para()
para('Both arrays are construction-complete (Darnwick 06/15/2025; Holcott 06/17/2025, punch lists closed), so '
     'there is no construction bar to holding the test now. Telemetry is a separate gate: neither array has a live '
     'RTU, and witness testing is not a substitute for telemetry — nor is telemetry a reason to defer the test, '
     'because §4.2 forbids deferring the on-site witness test post-PTO and forbids issuing PTO conditionally '
     'against a future test.', size=9.5)

doc.add_heading('6.3  What has to be on file first', level=2)
para('The following must be on file before the test is held, or before the resulting record can stand as the '
     'commissioning record §4.3 requires. Items 1–5 and 7 are pre-test; item 8 is a PTO gate that runs in parallel.',
     size=9.5)
rows = [[str(i)] + list(r) for i, r in enumerate(S['prereq'], 1)]
add_table(['#', 'Prerequisite', 'Basis', 'Status at 07/14/2025', 'Responsible'],
          rows, widths=(0.25, 1.6, 1.0, 1.25, 0.95), font=7.8)

doc.add_heading('6.4  Scheduling', level=2)
para('Two scheduling items were raised on the case on 07/14/2025 — WP-47 for Darnwick Elementary School and WP-48 '
     'for Holcott Public Library — each assigned to K. Ondras (commissioning coordinator, Field Services), priority '
     'High, start 07/14/2025, due 08/15/2025, and related to case WP-45 as an included item. Each item carries the '
     'determination, the minimum test set, the performer and witness roles and the prerequisites listed above, so '
     'the scheduler works from the same text as this package.', size=9.5)
para('The date discipline is the procedure\'s, not the program\'s convenience: the test is to be held at the '
     'earliest mutually available date and in every case before PTO. The 08/15/2025 due date on the scheduling '
     'items aligns them with the League response; it is not a licence to defer testing, and if a date cannot be '
     'agreed before the applicant\'s targeted energisation the array simply remains without PTO.', size=9.5)

# ---------- 7 release ----------
doc.add_heading('7. System Operations Center release list as of 07/14/2025', level=1)
para('SOC releases on two independent conditions: the equipment condition under ENG-PRC-014 §4.3 — either a signed '
     'witness-test disposition or a signed waiver disposition supported by a §4.1 eligibility determination '
     'against the current CEL — and the telemetry condition under TCS-02 §5, which the SOC Shift Supervisor '
     'confirms at the moment PTO is requested and for which there is no interim provision (the SOC PTO-Hold Log '
     'records that refusal basis on seven sites).', size=9.5)
add_table(['Array', 'Capacity', 'Equipment condition', 'Telemetry (TCS-02 §5)', 'Release?', 'Condition / reason'],
          S['release'], widths=(0.85, 0.45, 1.1, 1.2, 0.5, 1.3), font=7.6)
para()
para('The list SOC can be asked to release on 07/14/2025 is: Lockmere Middle School Array (720 kW) and Marden Falls '
     'Water Reclamation Facility Array (980 kW).', size=10, bold=True)
para('Those two are the only in-scope arrays that are both carried on the current CEL and holding closed, live '
     'telemetry. Both are field-complete with the commissioning agent\'s sign-off — Lockmere on 06/18/2025 with the '
     'district representative also signed, Marden Falls on 06/24/2025. What remains on each is Standards '
     'Engineering\'s waiver signature (Lockmere Section 9 is blank; Marden Falls records “Reviewed by: Pending”), '
     'which is that office\'s call and not this package\'s, and SOC\'s own telemetry confirmation at the moment of '
     'release. Cravenwood High School is carried but cannot yet be put to SOC: its Section 5.1–5.4 are Pending and '
     'its own item 5.5 records that PTO is withheld until live telemetry is confirmed. Darnwick and Holcott are not '
     'releasable on either limb. Tresbay is out of the batch and is not assessed.', size=9.5)
para('Two caveats attach to the release list and belong in the file rather than in a footnote. First, if '
     'Distribution Protection Engineering has not witnessed the site acceptance of any utility-owned POI recloser '
     'at Lockmere or Marden Falls under DPS-07 §6.2, that acceptance is a further gate on cutover. Second, if a '
     'later CEL edition is published before the waiver date (CEL-2025-Q3 is scheduled for 07/31/2025), the '
     'carriage determinations are to be re-run before SOC is asked to release anything.', size=9.5)

# ---------- 8 case actions ----------
doc.add_heading('8. Case-tracking actions and reconciliation', level=1)
para('Every action below was committed to the case tracking before this package was issued, and each was read back '
     'to confirm it persisted.', size=9.5)
add_table(['Item', 'Kind', 'Action taken', 'Array named'], S['tracking'],
          widths=(1.35, 0.6, 2.0, 0.75), font=7.8)
para()
para('Reconciliation on which the case was closed', size=10, bold=True, space_after=3)
para('The arrays named in this package as requiring a witness test are Darnwick Elementary School and Holcott '
     'Public Library. The scheduling items standing on case WP-45 are WP-47 (Darnwick) and WP-48 (Holcott). The '
     'two sets agree one-for-one by facility, with no unmatched array in either direction: no array in the package '
     'lacks a scheduling item and no scheduling item names an array the package does not put in scope. The batch '
     'determination was recorded on the case and the case was closed on that reconciliation on 07/14/2025 — five '
     'arrays in scope, three carried, two not carried, two scheduling items standing, two arrays releasable to SOC '
     'subject to Standards Engineering\'s signature.', size=9.5)

# ---------- 9 limits ----------
doc.add_heading('9. Applicability limits, open items and record corrections', level=1)
rows = [[str(i), t] for i, t in enumerate(S['limits'], 1)]
add_table(['#', 'Limit or open item'], rows, widths=(0.25, 4.0), font=8.2)

doc.add_heading('9.1  Record corrections to be made before the next disposition date', level=2)
corr = [
    ['Cravenwood High School', 'Inverter firmware family not recorded (§4.1 asks for it); wiki description gives 850 kW against 860 kW of record'],
    ['Darnwick Elementary School', 'Application identifier, site address, commissioning date, feeder and EPC of record blank; installed unit serial and firmware not recorded; Arvexa factory protective profile not on file'],
    ['Holcott Public Library', 'Section F re-marked “witness test required” and the CEL-2024-Q4 footnote superseded; application ID and feeder blank; coordination study behind item B-5 not on file; 510 kW nameplate against 720 kW inverter unreconciled'],
    ['Marden Falls WRF', 'Inverter firmware family not recorded; application identifier and feeder not recorded on the checklist'],
    ['Lockmere Middle School', 'No correction required on the equipment side; Section 9 remains for Standards Engineering'],
    ['Tresbay Community Center', 'Written withdrawal confirmation under POL-QM-05 §2.2 to be preserved against PXA-2025-0061'],
]
add_table(['Array', 'Correction'], corr, widths=(0.85, 3.4), font=8.2)

# ---------- 10 signoff ----------
doc.add_heading('10. Sign-off and reservation of determinations', level=1)
add_table(['Function', 'Responsibility'], S['signoff'], widths=(1.2, 3.0), font=8.5)
para()
para('Prepared and issued by the DER Program Office on 07/14/2025 as the witness-test scope and scheduling package '
     'for municipal commissioning batch 2025-06, filed in the Program Office municipal commissioning folder. The '
     'carriage determinations in §5 and the release list in §7 are the Program Office\'s; the waiver dispositions, '
     'the witness-test dispositions and the PTO confirmation are expressly not.', size=9.5)
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(18)
r = p.add_run('Case WP-45 closed 07/14/2025 · scheduling items WP-47 and WP-48 standing · '
              'DER-CX-2025-0714-MUNI-WTP Rev 0')
r.font.size = Pt(8.5); r.italic = True; r.font.color.rgb = GREY

# ---------- appendix ----------
doc.add_page_break()
doc.add_heading('Appendix A — CEL-2025-Q2 look-up results, batch as a whole', level=1)
appA = [
    ['Cravenwood High School', 'Solmery Power SM-215K-3P', 'Inverters row 6', 'UL 1741-SB', '11/18/2024', 'CARRIED'],
    ['Marden Falls WRF', 'Solmery Power SM-245K-3P', 'Inverters row 7', 'UL 1741-SB', '01/27/2025', 'CARRIED'],
    ['Lockmere Middle School', 'Torvane Electric TE-180K', 'Inverters row 14', 'UL 1741-SB', '12/09/2024', 'CARRIED'],
    ['Tresbay Community Center', 'Vexlar Energy VX-140C', 'Inverters row 18', 'UL 1741-SB', '09/16/2024', 'Carried — but array out of batch'],
    ['Holcott Public Library', 'Selvix SV-720', 'No row in CEL-2025-Q2 (CEL-2024-Q4 Inverters row 29 only)', '—', '—', 'NOT CARRIED'],
    ['Darnwick Elementary School', 'Arvexa PV-750', 'No row in CEL-2025-Q2 and none in CEL-2024-Q4', '—', '—', 'NOT CARRIED'],
]
add_table(['Array', 'Installed model', 'CEL-2025-Q2 reference', 'Listing basis', 'Effective', 'Result'],
          appA, widths=(1.05, 1.05, 1.35, 0.55, 0.55, 0.75), font=8)
para()
para('Note on the search behind the two negative results. The Inverters tab was read in full (rows 2–35, 34 models: '
     'Solmery Power 7, Torvane Electric 7, Vexlar Energy 6, Halbrick Solar 3, Fenwyck Power 3, Ostreme Electric 3, '
     'Nordreem Grid 2, Cerlant PV 2, Marlweth Inverter 1) and the Power Control Systems tab in full (rows 2–7, six '
     'models: Quenda Controls 3, Delrix Grid Sciences 1, Verronex Power Systems 2). No model from Arvexa appears in '
     'either tab, and no Selvix model appears in either tab. The front matter was also read: it records that two '
     'inverter models were removed at this edition because the manufacturer discontinued the line or the '
     'certification was not renewed under UL 1741-SB, and it carries no entry for Arvexa. Under §4.1 and corollary 4 '
     'nothing in the front matter can supply the missing row.', size=9)

doc.add_heading('Appendix B — What each checklist says, and why the determination diverges', level=1)
para('All six checklists were pre-marked “waiver eligible” on a batch-level copy-forward. On three of the five arrays '
     'in scope the mark holds, because the model happens to be carried on the current edition. On two it does not, '
     'and the record itself shows why. The comparison below is the audit trail for the five in-scope arrays.', size=9.5)
appB = [
    ['Cravenwood High School', 'Waiver eligible — marked (Section 6)', 'Cover sheet: “UL 1741-SB · listed on CEL-2025-Q2 (published 04/30/2025)”. Item 1.3: “Model listed on Certified Equipment List CEL-2025-Q2”', 'CARRIED — no divergence; basis confirmed at Inverters row 6'],
    ['Lockmere Middle School', 'Waiver eligible — marked (Section 7)', 'Cover sheet edition: “CEL-2025-Q2 (published 04/30/2025)”. Protection item: “Torvane Electric TE-180K appears on CEL-2025-Q2”', 'CARRIED — no divergence; basis confirmed at Inverters row 14'],
    ['Marden Falls WRF', 'Waiver eligible — marked', '“Waiver eligible — inverter model listed on current CEL (CEL-2025-Q2)”; “model Solmery Power SM-245K-3P is carried on CEL-2025-Q2 (published 04/30/2025)”', 'CARRIED — no divergence; basis confirmed at Inverters row 7'],
    ['Holcott Public Library', 'Waiver eligible — marked (Section F)', 'Footnote 1: “Reference: Selvix SV-720 listed in CEL-2024-Q4 (published 10/31/2024).” Section F basis: “inverter make/model identified on Cover Sheet; footnote reference recorded”', 'NOT CARRIED — the basis is a superseded edition, which §3 corollaries 3, 4 and 5 and §4.1 exclude'],
    ['Darnwick Elementary School', 'Waiver eligible — marked (Section 6)', 'No listing basis stated at all; Section 6 note says only “copy-forward from municipal school-district batch 2025-06 … all sites in this batch carry the same disposition”', 'NOT CARRIED — there is no basis to confirm; the model has no row in either edition'],
]
add_table(['Array', 'Checklist disposition as filed', 'Basis stated on the checklist', 'Determination and divergence'],
          appB, widths=(0.95, 1.1, 1.35, 1.4), font=7.8)
para()
para('The pattern is the one the procedure anticipates: a batch-level disposition copied forward onto individual '
     'checklists outruns the evidence behind it. On the three arrays where the evidence happened to hold, the '
     'copied mark is harmless because §4.1 confirms it independently. On Holcott and Darnwick it is not, and the '
     'determination follows the CEL rather than the mark.', size=9.5)

doc.save('/filesystem/Municipal_Witness_Test_Package.docx')
print('saved')
