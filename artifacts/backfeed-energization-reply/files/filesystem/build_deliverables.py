#!/usr/bin/env python3
"""Build all deliverables for the Halbray Field Solar Site 3 pre-PTO backfeed reply.

Single source of truth: design_state.json
Outputs: /filesystem/Halbray_Backfeed_Reply.docx
"""
import json, os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "design_state.json")))

DARK = RGBColor(0x1F, 0x33, 0x48)
GREY = RGBColor(0x55, 0x55, 0x55)
OUT = os.path.join(HERE, "Halbray_Backfeed_Reply.docx")


# ---------------------------------------------------------------- helpers
def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def cell_margins(table, top=40, bottom=40, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement("w:tblCellMar")
    for tag, val in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        el = OxmlElement(f"w:{tag}")
        el.set(qn("w:w"), str(val))
        el.set(qn("w:type"), "dxa")
        mar.append(el)
    tblPr.append(mar)



def set_col_widths(table, widths_in):
    """Force fixed layout with explicit grid + cell widths (twips)."""
    tw = [int(round(w * 1440)) for w in widths_in]
    tbl = table._tbl
    tblPr = tbl.tblPr
    # fixed layout
    for el in tblPr.findall(qn("w:tblLayout")):
        tblPr.remove(el)
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    for el in tblPr.findall(qn("w:tblW")):
        tblPr.remove(el)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(sum(tw)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)
    grid = tbl.tblGrid
    for gc in list(grid):
        grid.remove(gc)
    for w in tw:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w))
        grid.append(gc)
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        if not trPr.findall(qn("w:cantSplit")):
            cs = OxmlElement("w:cantSplit")
            cs.set(qn("w:val"), "true")
            trPr.append(cs)
        for i, w in enumerate(tw):
            tcPr = row.cells[i]._tc.get_or_add_tcPr()
            for el in tcPr.findall(qn("w:tcW")):
                tcPr.remove(el)
            tcW = OxmlElement("w:tcW")
            tcW.set(qn("w:w"), str(w))
            tcW.set(qn("w:type"), "dxa")
            tcPr.append(tcW)

def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def hrule(paragraph, size=8, color="1F3348"):
    pPr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    pbdr.append(bottom)
    pPr.append(pbdr)


def para(doc, text="", size=10.5, bold=False, italic=False, lead=None,
         space_before=0, space_after=5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
         color=None, keep_next=False, indent_left=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.alignment = align
    pf.keep_with_next = keep_next
    if indent_left is not None:
        pf.left_indent = Inches(indent_left)
    if lead:
        r = p.add_run(lead)
        r.bold = True
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    if text:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.size = Pt(size)
        if color:
            r.font.color.rgb = color
    return p


def heading(doc, text, space_before=12):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(11)
    r.font.color.rgb = DARK
    return p


def add_field(paragraph, instr):
    r = paragraph.add_run()
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instr)
    t = OxmlElement("w:t")
    t.text = "1"
    rr = OxmlElement("w:r")
    rr.append(t)
    fld.append(rr)
    r._r.addnext(fld)


# ---------------------------------------------------------------- document
doc = Document()

st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(10.5)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
st.paragraph_format.space_after = Pt(5)
st.paragraph_format.line_spacing = 1.03

sec = doc.sections[0]
sec.top_margin = Inches(0.75)
sec.bottom_margin = Inches(0.8)
sec.left_margin = Inches(0.95)
sec.right_margin = Inches(0.95)
sec.header_distance = Inches(0.4)
sec.footer_distance = Inches(0.4)

# header (letterhead) on every page subsequent to first
hdr = sec.header
hp = hdr.paragraphs[0]
hp.text = ""
r = hp.add_run("ALLENIOM UTILITIES  ·  DER Program Office")
r.bold = True
r.font.size = Pt(8.5)
r.font.color.rgb = DARK
hp.paragraph_format.space_after = Pt(0)
hrule(hp, size=4, color="999999")

# footer with page x of y
ftr = sec.footer
fp = ftr.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = fp.add_run(f"Alleniom Utilities · DER Program Office · Our ref {S['meta']['our_ref']} · Page ")
fr.font.size = Pt(7.5)
fr.font.color.rgb = GREY
add_field(fp, "PAGE")
fr2 = fp.add_run(" of ")
fr2.font.size = Pt(7.5)
fr2.font.color.rgb = GREY
add_field(fp, "NUMPAGES")
for run in fp.runs:
    run.font.size = Pt(7.5)
    run.font.color.rgb = GREY

# ---- letterhead on page 1
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run("ALLENIOM UTILITIES")
r.bold = True
r.font.size = Pt(17)
r.font.color.rgb = DARK
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run("DER Program Office")
r.font.size = Pt(11)
r.bold = True
r.font.color.rgb = GREY
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(2)
r = p.add_run("4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  der.program@alleniom.com  ·  alleniom.com")
r.font.size = Pt(8.5)
r.font.color.rgb = GREY
hrule(p, size=10)

# ---- reference / date block
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(12)
p.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.RIGHT)
r = p.add_run(f"Our ref: {S['meta']['our_ref']}")
r.font.size = Pt(9.5)
r = p.add_run("\t14 July 2025")
r.font.size = Pt(9.5)
r.bold = True

a = S["addressee"]
for i, line in enumerate([a["name"], a["title"], a["org"], a["street"], a["city"]]):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.left_indent = Inches(0)
    r = p.add_run(line)
    r.font.size = Pt(10.5)
    if i == 0:
        r.bold = True

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(2)
r = p.add_run("Sent by electronic mail")
r.font.size = Pt(9)
r.italic = True
r.font.color.rgb = GREY

# ---- subject
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(10)
p.paragraph_format.space_after = Pt(10)
p.alignment = WD_ALIGN_PARAGRAPH.LEFT
r = p.add_run("Re:  Your request of 07/09/2025 for a pre-PTO backfeed — Halbray Field Solar Site 3, "
              "PXA-2024-0002, feeder ALN-159, requested for 07/29/2025")
r.bold = True
r.font.size = Pt(11)
r.font.color.rgb = DARK

para(doc, "Dear Ms Strathe,", space_after=8, align=WD_ALIGN_PARAGRAPH.LEFT)

# ---- para 1
para(doc,
     "Thank you for your letter of 07/09/2025. You asked us to confirm 07/29/2025 or to tell you what "
     "stands in the way. I have gone through the records that the DER Program Office and Commissioning "
     "hold for Halbray Field Solar Site 3 as they stand today, 07/14/2025, together with your executed "
     "agreement, the Township's permit and the site's equipment and commissioning records. The answer is "
     "set out below, and the basis for it follows.")

# ---- the answer
para(doc, "as the records stand at 07/14/2025, the answer to your question is no. We cannot confirm "
          "07/29/2025, and we will not energize the site on that date unless the Township's final approval "
          "is in hand. One item on the record stands in the way, and it is not ours to clear: Kelloway "
          "Township has not yet given final approval of the permitted work under permit EP-25-0418.",
     lead="The short answer: ", space_before=4, space_after=8)

para(doc,
     "The permit says, without qualification, \u201cNo permitted work shall be energized before final "
     "approval.\u201d You report the final electrical inspection booked for 07/24/2025; the permit itself "
     "records only that the inspection is \u201cBooked by the permit holder with the Building Department,\u201d "
     "with no booking date, and nothing in the records I hold confirms the 24th with the Township. Booked "
     "is not approved in any event, and as of today there is no inspection result on the file and no final "
     "approval. Until the Township "
     "issues that approval, none of the permitted work may be energized — and that is precisely the "
     "equipment a backfeed from ALN-159 would energize: the 2,500 kVA pad-mounted step-up transformer "
     "T-1, its 13.2 kV primary switch PSW-1, switchboard CSB-1 and the 800 V ac collection system feeding "
     "the four inverter skids.")

para(doc,
     "The date is still achievable on one condition. If the final inspection goes ahead on the 24th you "
     "have booked, and is approved without corrections, and the Township's written approval reaches us by "
     "close of business "
     "on 07/25/2025, we will confirm 07/29/2025 in writing the same day and ask Distribution Operations to "
     "put the backfeed on its switching order for that date. If the inspection raises corrections, or the "
     "approval is not in our hands by 07/25/2025, 07/29/2025 will not hold, and I would rather tell you "
     "that now than on the morning of the 29th.")

# ---- 1. the item
heading(doc, "1.  The item that stands in the way")

para(doc, "final approval of the electrical work under Kelloway Township permit EP-25-0418, issued "
          "05/12/2025 to Tamsworth Electrical Constructors Inc. (Alleron Electrical Contractor Lic. "
          "#EC-11847) for the property owner, Halbray Community Solar LP. The permit's scope of work is "
          "the 2.3 MW ac ground-mounted photovoltaic system: the four inverter skids, the ac collection "
          "system, the 2,500 kVA pad-mounted step-up transformer and its 13.2 kV interconnection. A "
          "backfeed energizes that work, so the condition attaches to it.",
     lead="What it is — ", space_after=6)

para(doc, "the permit itself, and the code the permit adopts (NFPA 70, National Electrical Code, 2023 "
          "edition, as adopted by Township Ordinance 2024-03). The permit's final-inspection entry records "
          "only that the inspection is \u201cBooked by the permit holder with the Building Department.\u201d "
          "It is the electrical inspector's condition, not a utility preference. Alleniom has no authority "
          "to energize work the inspector has not approved, and cannot waive, defer or substitute for that "
          "approval; nor will we ask Distribution Operations to close a circuit onto an installation that "
          "is unapproved. There is a practical reason for that beyond the permit: a backfeed puts a live "
          "13.2 kV feeder onto your transformer and collection system for the first time, and the "
          "inspector's approval is the only independent evidence on the record that the installation is "
          "complete and code-compliant.",
     lead="What it rests on — ", space_after=6)

para(doc, "the 07/24/2025 inspection date is yours: it rests on your letter of 07/09/2025. The permit "
          "carries a status phrase only \u2014 \u201cBooked by the permit holder with the Building Department\u201d "
          "\u2014 with no booking date and no expiration or void date. Our commissioning checklist for the site "
          "(CX-HB-03, Rev 0, 07/14/2025) does carry \u201cBooked for 07/24/2025\u201d on its AHJ final-inspection "
          "line, but that entry is transcribed from your request and has not been verified against the "
          "Township. I am marking it in our record as applicant-reported and will confirm it with the Kelloway "
          "Township Building Department (G. Telford, Electrical Inspector). So: your date, repeated in our "
          "checklist without independent verification, unconfirmed with the Township. Please treat it that way "
          "until the Building Department confirms it, and I will do the same. What the record does establish is "
          "the absence of an inspection result and of any certificate of final approval. You also report "
          "construction complete on 07/03/2025, and the records I hold carry no independent construction-"
          "complete certificate: the Township's final inspection is the instrument that establishes the "
          "installation is complete and code-compliant.",
     lead="Where the record stands — ", space_after=6)

para(doc, "three things, in this order.",
     lead="What has to be done — ", space_after=2)
for txt in [
    "(a)  The inspection must be held and must pass. That is Tamsworth's to attend as permit holder, with "
    "Halbray present as owner. Any correction the inspector lists must be closed and the corrected "
    "configuration documented against the drawing set we hold (E-201, E-301, E-202 and E-203, all Rev B, "
    "06/20/2025).",
    "(b)  The Township must issue final approval in writing — a certificate of final approval, or the "
    "signed final inspection record showing the result approved. An inspector's verbal assurance, a "
    "booking confirmation or a contractor's statement that the work is complete will not serve.",
    "(c)  That written approval must reach us as soon as it is issued, and in any event by close of "
    "business on 07/25/2025 for 07/29/2025 to hold \u2014 by whichever route gets it to us first: direct "
    "from the Building Department, or from Tamsworth as permit holder. Send it to "
    "der.program@alleniom.com, attention S. Rennick, Commissioning. Because the approval issues to the "
    "permit holder, Tamsworth should send it and Halbray should be copied; if Halbray's copy arrives first "
    "we will start the clock on it and reconcile it against the permit holder's instrument.",
]:
    para(doc, txt, size=10.5, indent_left=0.0, space_after=4)

# ---- 2. in place
heading(doc, "2.  Everything else the record requires for a backfeed is in place")

para(doc,
     "So that you can see what the answer rests on, and check it against your own file, the table below "
     "sets out each item the agreement, our standards and our commissioning record require before a "
     "backfeed, with the record it rests on and its state today. One row is included for information only: "
     "the inverter CEL check is a permission-to-operate condition, not a backfeed condition, and I do not "
     "rely on it for the 29th.", space_after=6, keep_next=True)

rows = [(r["item"], r["basis"], r["status"]) for r in S["readiness"]]

tbl = doc.add_table(rows=1, cols=3)
tbl.style = "Table Grid"
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl.autofit = False
widths = [Inches(1.55), Inches(1.45), Inches(3.5)]
hdr_cells = tbl.rows[0].cells
for i, h in enumerate(["Requirement", "Record it rests on", "State at 07/14/2025"]):
    hdr_cells[i].text = ""
    p = hdr_cells[i].paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(h)
    r.bold = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    shade(hdr_cells[i], "1F3348")
repeat_header(tbl.rows[0])
for item, basis, status in rows:
    cells = tbl.add_row().cells
    open_item = item.startswith("AHJ")
    for i, val in enumerate([item, basis, status]):
        cells[i].text = ""
        p = cells[i].paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(val)
        r.font.size = Pt(8.5)
        if i == 0:
            r.bold = True
        if open_item and i == 2:
            r.bold = True
        if open_item:
            shade(cells[i], "FDE9E7")
set_col_widths(tbl, [1.6, 1.5, 3.5])
cell_margins(tbl)

para(doc, "Table 1 — Backfeed readiness for Halbray Field Solar Site 3, from the records held at 07/14/2025.",
     size=8, italic=True, color=GREY, space_before=3, space_after=8, align=WD_ALIGN_PARAGRAPH.LEFT)

# ---- 3. what the backfeed is
heading(doc, "3.  What the backfeed is, and what it is not")

para(doc,
     "The backfeed energizes your facilities from feeder ALN-159 as construction and commissioning power. "
     "The generating facility stays disabled and does not operate in parallel. You have told us the four "
     "inverter skids will stay disabled throughout; please confirm that in writing before the switching, "
     "stating the means by which it is held (start inhibition or lockout-tagout, and who holds control). "
     "Distribution Operations will set that confirmation on the switching order.")

para(doc,
     "The agreement's backfeed term is permissive \u2014 the Company may energize your facilities on your "
     "written request \u2014 and we exercise it as a matter of routine when the pre-conditions are met. I "
     "set that out only so that the record is clear that the 29th turns on the Township's approval, not on "
     "our willingness.")

para(doc,
     "A backfeed is not permission to operate, and it does not change your place in the queue or the date "
     "on which you may operate in parallel. Permission to operate remains a separate step and, "
     "when you request it, will require at least: (a) a signed witness-test disposition, or a signed "
     "Standards Engineering waiver disposition supported by an ENG-PRC-014 \u00a74.1 eligibility "
     "determination against the CEL edition in force on the waiver date — CEL-2025-Q3 is planned for "
     "07/31/2025, so eligibility will be re-confirmed against the edition then in force; (b) the SOC Shift "
     "Supervisor's confirmation of live telemetry at the moment permission is issued, under TCS-02 \u00a75; "
     "and (c) any condition of the system impact study for the site.")

para(doc,
     "Two entries in the commissioning record should be completed now so that the permission-to-operate "
     "disposition is not delayed later: the CEL row references for both inverter models should be entered "
     "on CX-HB-03 as ENG-PRC-014 \u00a74.1 requires (rows 32 and 31 of the Inverters tab, CEL-2025-Q2), and "
     "the manufacturers' certificate of conformance for the Nordreem inverters should be filed, which "
     "\u00a74.3 lists as part of the commissioning record.")

# ---- 4. actions
heading(doc, "4.  What has to happen, by whom, and by when")

para(doc,
     "The table below is the whole of it. Nothing in it is discretionary on our side except the timing of "
     "the switching window, which belongs to Distribution Operations.", space_after=6)

arows = [(f"{a['n']}.  {a['action']}", a["who"], a["by"]) for a in S["actions"]]

tbl2 = doc.add_table(rows=1, cols=3)
tbl2.style = "Table Grid"
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl2.autofit = False
w2 = [Inches(3.15), Inches(2.15), Inches(1.2)]
hc = tbl2.rows[0].cells
for i, h in enumerate(["Action", "Who", "By"]):
    hc[i].text = ""
    p = hc[i].paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(h)
    r.bold = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    shade(hc[i], "1F3348")
repeat_header(tbl2.rows[0])
for act, who, by in arows:
    cells = tbl2.add_row().cells
    for i, val in enumerate([act, who, by]):
        cells[i].text = ""
        p = cells[i].paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(val)
        r.font.size = Pt(8.5)
        if i == 2:
            r.bold = True
set_col_widths(tbl2, [3.25, 2.2, 1.15])
cell_margins(tbl2)
para(doc, "Table 2 — Actions before the backfeed, with the responsible party and deadline.",
     size=8, italic=True, color=GREY, space_before=3, space_after=8, align=WD_ALIGN_PARAGRAPH.LEFT)

# ---- 5. limits
heading(doc, "5.  The limits of this reply")

para(doc, "Four points of scope, so that nothing here is read for more than it is worth:",
     space_after=4)
for txt in [
    "The POI recloser settings and the protection coordination study were not re-reviewed by me. "
    "Distribution Protection Engineering issued them on 06/16/2025 and keeps them in its own records; what "
    "our commissioning record shows is that they were issued, and that the recloser's site acceptance items "
    "1 to 7 were completed and accepted in writing by that group on 07/07/2025.",
    "The system impact study and its conditions are held by Interconnection Studies and are outside the "
    "records I reviewed. If that study carries a condition that must be met before the site is energized, "
    "it applies to a backfeed as well as to permission to operate, and Interconnection Studies will confirm "
    "it directly.",
    "Queue position is administered under the weekly queue reports; this reply reports only what the "
    "07/14/2025 queue, notice and payment exports show.",
    "The final inspection and the final approval are the Township's to issue and the permit holder's to "
    "obtain. We cannot issue them, shorten them, or energize ahead of them.",
]:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(4)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(txt)
    r.font.size = Pt(10.5)

# ---- 6. close
heading(doc, "6.  Our commitment")

para(doc,
     "You asked for a plain answer, so I will put it in one sentence: the only thing standing between "
     "Halbray Field Solar Site 3 and a backfeed on 07/29/2025 is the Township's final approval, and it is "
     "in your permit holder's hands, not ours. Get the inspection held and passed on the date you have "
     "booked, and the written approval to us by close of business on 07/25/2025, and we will be on the "
     "switch on 07/29/2025. If it "
     "slips, tell me and we will move the date with you and take the first switching window available "
     "rather than lose the work.")

para(doc,
     "I would be glad to walk through the inspection with Tamsworth before the 24th if that would help them "
     "prepare; the drawing set we hold is at Rev B dated 06/20/2025 and the arc-flash labels were applied on "
     "07/02/2025, so the file is in good order apart from the inspection itself. Please call me on "
     "(612) 555-0100 or write to der.program@alleniom.com.")

para(doc, "Yours sincerely,", space_before=10, space_after=26, align=WD_ALIGN_PARAGRAPH.LEFT)

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
r = p.add_run("S. Rennick")
r.bold = True
r.font.size = Pt(10.5)
for line in ["Commissioning, DER Program Office", "Alleniom Utilities",
             "(612) 555-0100  ·  der.program@alleniom.com"]:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(line)
    r.font.size = Pt(9.5)
    if line == "Alleniom Utilities":
        r.font.color.rgb = GREY

p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(14)
p.paragraph_format.space_after = Pt(2)
r = p.add_run("cc:  Distribution Operations — backfeed switching order, feeder ALN-159")
r.font.size = Pt(8.5)
r.font.color.rgb = GREY
for line in ["Distribution Protection Engineering — POI recloser settings and protection coordination",
             "Interconnection Studies — system impact study and queue record",
             "Regulatory Affairs — file"]:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.left_indent = Inches(0.4)
    r = p.add_run(line)
    r.font.size = Pt(8.5)
    r.font.color.rgb = GREY

doc.save(OUT)
print("wrote", OUT, os.path.getsize(OUT), "bytes")
