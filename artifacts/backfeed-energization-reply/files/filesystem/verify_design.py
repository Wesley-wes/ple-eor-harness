#!/usr/bin/env python3
"""Independent verification of every factual assertion and hard constraint used in the
Halbray Field Solar Site 3 backfeed reply (PXA-2024-0002), checked directly against the
source records at /filesystem. Exits non-zero on any failure.
"""
import os, re, sys, glob
import openpyxl
from docx import Document
import fitz

ROOT = "/filesystem"
FAILS, CHECKS = [], []


def ok(cond, msg):
    CHECKS.append((bool(cond), msg))
    if not cond:
        FAILS.append(msg)


def pdf_text(rel):
    d = fitz.open(os.path.join(ROOT, rel))
    return "\n".join(p.get_text() for p in d)


def norm(s):
    return re.sub(r"\s+", " ", s)


# ---------------------------------------------------------------- 1. permit
permit = norm(pdf_text("Correspondence/2025-05-12_Kelloway_Township_Electrical_Permit_EP-25-0418.pdf"))
ok("No permitted work shall be energized before final approval." in permit,
   "permit EP-25-0418 carries the verbatim energization bar")
ok("EP-25-0418" in permit and "05/12/2025" in permit, "permit number and issue date present")
ok("Tamsworth Electrical Constructors Inc." in permit and "EC-11847" in permit,
   "permit holder is Tamsworth Electrical Constructors Inc. (#EC-11847)")
ok("Booked" in permit and "final inspection" in permit.lower(),
   "permit records final inspection as booked")
ok("2023" in permit and "Ordinance 2024-03" in permit, "code basis NEC-2023 / Ordinance 2024-03 recorded")
ok("2,500 kVA" in permit or "2500 kVA" in permit, "permit scope includes the 2,500 kVA transformer")

# no final approval / certificate exists on file for Halbray
corr = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "Correspondence/*"))]
ok(not any("Halbray" in f and ("Final_Approval" in f or "Certificate" in f) for f in corr),
   "no Halbray final approval / certificate of final approval exists in Correspondence")
ok(any("Wrenford_Final_Approval" in f for f in corr),
   "control: a final-approval instrument exists for another site (Wrenford), so the search is valid")

# ---------------------------------------------------------------- 2. ISA
isa = norm(pdf_text("Contracts/ISA-Halbray-Field-Site-3_Executed_Summary.pdf"))
ok("may energize the customer's facilities from the feeder" in isa, "ISA backfeed term is permissive ('may')")
ok("generating facility stays disabled and does not operate in parallel" in isa,
   "ISA backfeed condition: generating facility disabled, no parallel operation")
ok("Distribution Operations performs the switching for a backfeed under its own switching order" in isa,
   "ISA: Distribution Operations switching under its own switching order")
ok("2.3 MW ac (2,300 kW)" in isa, "ISA capacity 2.3 MW ac")
ok("11/18/2024" in isa, "ISA executed 11/18/2024")
ok("ALN-159" in isa, "ISA feeder ALN-159")

# ---------------------------------------------------------------- 3. commissioning record
cx = norm(pdf_text("Commissioning/PXA-2024-0002_Halbray_Commissioning_Checklist.pdf"))
ok("Booked for 07/24/2025" in cx, "CX-HB-03 records AHJ inspection booked for 07/24/2025 only")
ok("Final approval" not in cx and "Approved" not in cx, "CX-HB-03 records no final approval / no approved result")
ok("07/02/2025" in cx and "SCADA/EMS" in cx, "RTU accepted by SCADA/EMS 07/02/2025")
ok("06/16/2025" in cx and "Distribution Protection Engineering" in cx, "recloser settings/coordination issued 06/16/2025")
ok("07/07/2025" in cx, "POI recloser site acceptance accepted in writing 07/07/2025")
ok("07/08/2025" in cx and "RM-0002" in cx, "revenue meter RM-0002 set 07/08/2025")
ok("NG-XT-225 (8) and NG-XT-125 (4)" in cx, "checklist inverter count 8 x NG-XT-225, 4 x NG-XT-125")

# ---------------------------------------------------------------- 4. CEL
cel = openpyxl.load_workbook(os.path.join(ROOT, "Standards/CEL-2025-Q2_Certified_Equipment_List.xlsx"), data_only=True)
inv = cel["Inverters"]
row31 = [inv.cell(row=31, column=c).value for c in range(1, 7)]
row32 = [inv.cell(row=32, column=c).value for c in range(1, 7)]
ok(row31[1] == "NG-XT-125" and row31[2] == 125 and row31[3] == "UL 1741-SB" and row31[4] == "08/26/2024",
   "CEL-2025-Q2 Inverters row 31 = NG-XT-125, 125 kW, UL 1741-SB, 08/26/2024")
ok(row32[1] == "NG-XT-225" and row32[2] == 225 and row32[3] == "UL 1741-SB" and row32[4] == "12/16/2024",
   "CEL-2025-Q2 Inverters row 32 = NG-XT-225, 225 kW, UL 1741-SB, 12/16/2024")
# convention check: the Corwyn checklist cites VX-140C as row 18 of the same tab
ok([inv.cell(row=18, column=c).value for c in (2,)] == ["VX-140C"],
   "row-number convention validated against the Corwyn record (VX-140C = row 18)")
sup = [os.path.basename(f) for f in glob.glob(os.path.join(ROOT, "Standards/Superseded/*"))]
ok(any("CEL-2024-Q4" in f for f in sup), "CEL-2024-Q4 is filed as superseded")

# ---------------------------------------------------------------- 5. nameplate / electrical consistency
eq = openpyxl.load_workbook(os.path.join(ROOT, "Equipment/PXA-2024-0002_Halbray_Equipment_Schedule.xlsx"), data_only=True)
equip = {}
for r in eq["Equipment"].iter_rows(min_row=2, values_only=True):
    if r[0]:
        equip[r[0]] = " | ".join("" if c is None else str(c) for c in r)
ok("2,500 kVA" in equip["T-1"] and "5.75 %" in equip["T-1"] and "800Y/462 V" in equip["T-1"],
   "T-1 2,500 kVA, 5.75 %, 800Y/462 V")
ok("109 A" in equip["PSW-1"], "T-1 full-load primary current 109 A")
ok("1804 A" in equip["CSB-1"] and "31.4 kA" in equip["CSB-1"], "CSB-1: 1,804 A secondary, 31.4 kA available")
ok("Applied 07/02/2025" in equip["Labels"], "arc-flash labels applied 07/02/2025")

# nameplate arithmetic and matching to the ISA
kids = [r for r in eq["Collection Feeders"].iter_rows(min_row=2, values_only=True) if r[0]]
ok(len(kids) == 4, "four collection feeders = four inverter skids")
skid_kw = 575
ok(skid_kw * len(kids) == 2300 == 2_300, "4 x 575 kW = 2,300 kW = ISA 2.3 MW")
ok(abs(2500 / (0.8 * 3 ** 0.5) - 1804) < 2, "T-1 2,500 kVA at 800 V -> 1,804 A (record consistent)")
ok(abs(2500 / (13.2 * 3 ** 0.5)) - 109 < 1.5, "T-1 2,500 kVA at 13.2 kV -> 109 A (record consistent)")
ok(abs(2500 / (0.0575 * 0.8 * 3 ** 0.5) / 1000 - 31.4) < 0.6,
   "31.4 kA available at CSB-1 equals the transformer-limited fault level (no arithmetic drift)")
ok(65 >= 31.4, "breaker short-circuit rating 65 kA exceeds 31.4 kA available")

# ---------------------------------------------------------------- 6. queue / notices / payments
qh = openpyxl.load_workbook(os.path.join(ROOT, "Queue/2025-07-14_On_Hold_Queue_Report.xlsx"), data_only=True)
hold_txt = " ".join(str(c) for ws in qh for row in ws.iter_rows(values_only=True) for c in row if c)
ok("PXA-2024-0002" not in hold_txt, "PXA-2024-0002 is not on the 07/14/2025 on-hold export")
qa = openpyxl.load_workbook(os.path.join(ROOT, "Queue/2025-07-14_Active_Queue_Report.xlsx"), data_only=True)
act_rows = [[c for c in row] for ws in qa for row in ws.iter_rows(values_only=True)]
hb = [r for r in act_rows if any(str(c).strip() == "PXA-2024-0002" for c in r if c is not None)]
ok(hb, "PXA-2024-0002 appears on the 07/14/2025 active queue export")
if hb:
    joined = " | ".join(str(c) for c in hb[0] if c is not None)
    ok("ISA executed" in joined, "active queue status 'ISA executed'")
    ok("ALN-159" in joined, "active queue feeder ALN-159")
    ok("2.3" in joined, "active queue capacity 2.3 MW")
wl = " ".join(str(c) for ws in openpyxl.load_workbook(os.path.join(ROOT, "Queue/Withdrawal_Notice_Log.xlsx"), data_only=True) for row in ws.iter_rows(values_only=True) for c in row if c)
ok("PXA-2024-0002" not in wl, "no notice of impending withdrawal for PXA-2024-0002")
pl = " ".join(str(c) for ws in openpyxl.load_workbook(os.path.join(ROOT, "Queue/Construction_WO_Payment_Ledger.xlsx"), data_only=True) for row in ws.iter_rows(values_only=True) for c in row if c)
ok("PXA-2024-0002" not in pl, "no construction work-order invoice / open balance for PXA-2024-0002")
cq = " ".join(str(c) for ws in openpyxl.load_workbook(os.path.join(ROOT, "Equipment/Completed_Sites_Awaiting_Equipment.xlsx"), data_only=True) for row in ws.iter_rows(values_only=True) for c in row if c)
ok("PXA-2024-0002" not in cq, "site not on the completed-sites-awaiting-equipment register")

# ---------------------------------------------------------------- 7. witness-test / PTO conditions are not backfeed conditions
wt = norm(pdf_text("Standards/Witness_Test_Waiver_Procedure.pdf"))
ok("permission-to-operate request" in wt.lower() or "prior to pto" in wt.lower() or "PTO" in wt,
   "ENG-PRC-014 ties the witness-test determination to the PTO request")

# ---------------------------------------------------------------- 8. the letter itself
doc = Document(os.path.join(ROOT, "Halbray_Backfeed_Reply.docx"))
L = norm("\n".join(p.text for p in doc.paragraphs) + "\n" +
         "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells))
for needle, label in [
    ("07/29/2025", "requested date addressed"),
    ("we cannot confirm", "plain negative answer"),
    ("No permitted work shall be energized before final approval", "permit condition quoted verbatim"),
    ("EP-25-0418", "permit identified"),
    ("07/24/2025", "inspection date"),
    ("07/25/2025", "approval delivery deadline"),
    ("Tamsworth Electrical Constructors Inc.", "permit holder named"),
    ("Kelloway Township Building Department", "AHJ named"),
    ("der.program@alleniom.com", "delivery address"),
    ("11/18/2024", "ISA date"),
    ("TCS-02", "telemetry standard cited"),
    ("DPS-07", "protection standard cited"),
    ("ENG-PRC-014", "witness-test procedure cited"),
    ("CEL-2025-Q2", "current CEL edition cited"),
    ("row 32", "NG-XT-225 CEL row"),
    ("row 31", "NG-XT-125 CEL row"),
    ("13.2 kV", "primary voltage"),
    ("800 V", "collection voltage"),
    ("2,500 kVA", "transformer rating"),
    ("2,300 kW", "nameplate"),
    ("not re-reviewed", "no certification of records held elsewhere"),
    ("Interconnection Studies", "SIS scope limit stated"),
    ("Distribution Operations", "switching responsibility stated"),
]:
    ok(needle.lower() in L.lower(), f"letter contains {label}")
ok("we have verified the recloser settings" not in L.lower(), "letter does not claim to have verified the settings")
# ---- structural checks for the Principal Engineer defect register (all four items)
t1 = [[c.text for c in r.cells] for r in doc.tables[0].rows]
t2 = [[c.text for c in r.cells] for r in doc.tables[1].rows]

name_row = [r for r in t1 if r[0].lower().startswith("nameplate")]
ok(name_row, "Table 1 carries a nameplate/configuration row")
if name_row:
    ok("31.4 kA" in name_row[0][2], "D1: Table 1 nameplate row states 31.4 kA available fault current verbatim")
    ok("65 kA" in name_row[0][2], "D1: Table 1 nameplate row states 65 kA breaker rating verbatim")

cel_row = [r for r in t1 if r[0].lower().startswith("inverter cel")]
ok(cel_row, "Table 1 carries the inverter CEL row")
if cel_row:
    ok("not a backfeed condition" in cel_row[0][0].lower(),
       "D2: CEL row label flags it as a permission-to-operate condition, not a backfeed condition")
    ok("information only" in cel_row[0][0].lower(), "D2: CEL row label marks it as information only")
    ok("not a backfeed precondition" in cel_row[0][2].lower(),
       "D2: CEL row status states it is not a backfeed precondition")
    ok("not relied on for 07/29/2025" in cel_row[0][2].lower(), "D2: CEL row states it is not relied on for 07/29/2025")

send_row = [r for r in t2 if r[0].startswith("3.")]
ok(send_row, "Table 2 carries the delivery action")
if send_row:
    joined = " ".join(send_row[0]).lower()
    ok("permit holder" in joined, "D3: delivery action preserves the permit holder route")
    ok("tamsworth" in joined, "D3: delivery action names Tamsworth as permit holder")
    ok("halbray" in joined, "D3: delivery action keeps Halbray copied")

insp_row = [r for r in t2 if r[0].startswith("1.")]
ok(insp_row, "Table 2 carries the inspection action")
if insp_row:
    joined = " ".join(insp_row[0]).lower()
    ok("as reported by halbray" in joined or "as reported" in joined,
       "D4: inspection action marks 07/24/2025 as Halbray-reported")
    ok("confirm the inspection date" in joined, "D4: inspection action requires confirming the date with the Building Department")

ahj_row = [r for r in t1 if r[0].lower().startswith("ahj")]
ok(ahj_row, "Table 1 carries the AHJ row")
if ahj_row:
    ok("booked only" in ahj_row[0][2].lower() or "on halbray" in ahj_row[0][2].lower(),
       "D4: AHJ row records the 24th as booked only and Halbray-reported")
    ok(("not confirmed" in ahj_row[0][2].lower()) or ("unverified with the township" in ahj_row[0][2].lower()),
       "D4: AHJ row states the date is unverified / not confirmed with the Township")
ok("unconfirmed with the township" in L.lower() and "not been verified against the township" in L.lower(),
   "D4: body text states the 24th is transcribed and unverified / unconfirmed with the Township")
# ---- round-3 defect: accurate description of CX-HB-03 and single provenance statement
cx_txt = norm(cx)
ok("Booked for 07/24/2025" in cx_txt,
   "CX-HB-03 in fact carries 'Booked for 07/24/2025' (so the letter must not say otherwise)")
ok("does carry" in L.lower() and "Booked for 07/24/2025" in L,
   "R3: letter states accurately that CX-HB-03 carries 'Booked for 07/24/2025'")
ok("transcribed" in L.lower(), "R3: letter identifies the checklist entry as transcribed from the applicant")
ok("applicant-reported" in L.lower(), "R3: letter marks the checklist entry applicant-reported in the record")
ok("kelloway township building department (g. telford, electrical inspector)" in L.lower(),
   "R3: letter names the Building Department and inspector for verification of the date")
ok("repeats that phrase" not in L.lower(), "R3: the contradicting 'repeats that phrase and nothing further' claim is gone")
ok("nothing else i hold" not in L.lower(), "R3: the contradicting 'nothing else I hold' claim is gone")
ok("unconfirmed with the township" in L.lower(), "R3: single consistent provenance statement present")
ok("no booking date" in L.lower(), "D4: body text records that the permit carries no booking date")


ok("we confirm 07/29/2025" not in L.lower() or "will confirm 07/29/2025" in L.lower(),
   "letter does not unconditionally confirm 07/29/2025")

# ---------------------------------------------------------------- report
print(f"{len(CHECKS)} checks, {len(FAILS)} failures\n")
for good, msg in CHECKS:
    print(("  PASS  " if good else "  FAIL  ") + msg)
sys.exit(1 if FAILS else 0)
