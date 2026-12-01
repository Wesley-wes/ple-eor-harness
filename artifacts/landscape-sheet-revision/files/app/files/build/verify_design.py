#!/usr/bin/env python3
"""Independent hard-constraint verification for the DSR Phase 3 L-4 deliverable set.
Fails loudly if any number in the state, workbook, memo or PDF disagrees."""
import json, math, os, re, sys
from datetime import date, timedelta
import openpyxl, docx
from pypdf import PdfReader

BASE = "/app/files/build"
OUT = "/app/files/output"
S = json.load(open(os.path.join(BASE, "design_state.json")))
M = S["meta"]
fails, checks = [], 0


def ck(cond, msg):
    global checks
    checks += 1
    if not cond:
        fails.append(msg)


# ---------------- 1. L-4 arithmetic
segs = S["l4"]["segments"]
ck(sum(s["frontage_lf"] for s in segs) == 4160, "frontage sum != 4160")
ck(sum(math.ceil(s["frontage_lf"] / 20) for s in segs) == 208, "required sum != 208")
ck(sum(s["shown"] for s in segs) == 58, "shown sum != 58")
ck(S["l4"]["deficit"] == 150, "deficit != 150")
ck(S["l4"]["required"] - S["l4"]["shown"] == S["l4"]["deficit"], "deficit inconsistent")
ck(S["l4"]["frontage"] / 20 == 208.0, "4160/20 != 208")
ck(sum(x["count"] for x in S["l4"]["species_shown"] if x["tier"].startswith("street")) == 58, "street species != 58")
ck(sum(x["count"] for x in S["l4"]["species_shown"]) == 74, "total trees != 74")
props = S["l4"]["species_proposed"]
ck(sum(x["count"] for x in props) == 208, "proposed != 208")
for s in segs:
    ck(sum(x["count"] for x in props if x["seg"] == s["id"]) == s["required"], f"segment {s['id']} allocation != required")
ck(S["l4"]["revised_total"] == 208, "revised total != 208")

# ---------------- 2. Irrigation
ir = S["irrigation"]
ck(round(18400 * 5.5 / 43560, 2) == ir["hz1_base"] == 2.32, "HZ-1 baseline")
ck(round(22200 * 1.0 / 43560, 2) == ir["hz2_base"] == 0.51, "HZ-2 baseline")
ck(round(74 * 2000 / 325851, 2) == ir["hz3_base"] == 0.45, "HZ-3 baseline")
ck(round(224 * 2000 / 325851, 2) == ir["hz3_rev"] == 1.37, "HZ-3 revised")
ck(ir["total_base"] == 3.28, "baseline total != 3.28")
ck(ir["total_a"] == 4.20, "scenario A total != 4.20")
ck(ir["total_b"] == 2.30, "scenario B total != 2.30")
ck(ir["delta_a"] == 0.92, "scenario A delta != 0.92")
ck(ir["added_gal"] == 300000, "added gallons != 300,000")
ck(ir["trees_rev"] == 208 + 6 + 10 == 224, "revised tree total != 224")
ck(abs(ir["total_a"] - (ir["hz1_base"] + ir["hz2_base"] + ir["hz3_rev"])) < 0.005, "scenario A does not add up")
ck(abs(ir["total_b"] - (ir["hz2_conv"] + ir["hz3_rev"])) < 0.005, "scenario B does not add up")

# ---------------- 3. Estimate / bond
e = S["estimate"]
ck(e["tree_delta"] == 150 * 485.00, "tree delta")
ck(e["emit_delta"] == 150 * 12.50, "emitter delta")
ck(e["lat_delta"] == 150 * 20 * 3.15, "lateral delta")
ck(abs(e["l4_delta"] - (e["tree_delta"] + e["emit_delta"] + e["lat_delta"])) < 0.005, "L-4 delta sum")
ck(e["l4_delta"] == 84075.0, "L-4 delta != 84,075")
ck(abs(e["sec6_a"] - (e["sec6_now"] + e["l4_delta"])) < 0.005, "section 6 revised")
ck(e["sec6_a"] == 473415.0, "Section 6 != 473,415")
ck(e["bond_a"] == 5441000, "bond A != 5,441,000")
ck(e["bond_delta"] == 84000, "bond delta != 84,000")
ck(e["bond_a"] % 1000 == 0 and e["bond_a"] >= e["total_a_raw"], "bond A not rounded up to $1,000")
ck(e["bond_b"] % 1000 == 0 and e["bond_b"] >= e["total_b_raw"], "bond B not rounded up to $1,000")
ck(e["bond_now"] == 5357000, "existing bond basis changed")

# ---------------- 4. Calendar / statutory clock
HOL = [date(2026, 11, 11), date(2026, 11, 26), date(2026, 11, 27), date(2026, 12, 25),
       date(2027, 1, 1), date(2027, 1, 18)]


def add_bd(d, n):
    c = 0
    while c < n:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in HOL:
            c += 1
    return d


def bd(a, b):
    c, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in HOL:
            c += 1
    return c


sc = S["schedule"]
ck(str(add_bd(date(2026, 11, 30), 20)) == "2026-12-29", "20 BD from 11/30 != 12/29/2026")
ck(bd(date(2026, 11, 30), date(2026, 12, 18)) == 14, "11/30->12/18 != 14 BD")
ck(bd(date(2026, 11, 30), date(2026, 12, 23)) == 17, "11/30->12/23 != 17 BD")
ck(str(add_bd(date(2026, 11, 12), 20)) == "2026-12-14", "11/12+20BD != 12/14")
ck(date(2024, 12, 23).replace(year=2026) == date(2026, 12, 23), "2-year clock")
ck((date(2026, 12, 23) - date(2026, 12, 18)).days == 5, "margin != 5 days")
ck(sc["shortfall_bd"] == 6 and sc["shortfall_pct"] == 30, "shortfall math")

# ---------------- 5. Tab cutoffs / other hard facts
tab = [("11/18/2026", "10/28/2026"), ("12/16/2026", "11/25/2026")]
ck(date(2026, 10, 28) < date(2026, 10, 31), "TAB 11/18 cutoff not in the past")
ck(date(2026, 11, 25) > date(2026, 10, 31), "TAB 12/16 cutoff")
ck(date(2025, 9, 30) < date(2026, 10, 31), "CCWRD not expired")
ck(date(2026, 7, 22).replace(year=2028) > date(2026, 12, 23), "will-serve not current to 2028")
ck(date(2027, 1, 1) > date(2026, 12, 23), "title report not current past 12/23")

# ---------------- 6. Turf
ck(len(S["turf_tests"]) == 5, "turf test count")
ck(all(t["result"].startswith("No") for t in S["turf_tests"]), "a turf test did not fail")
ck(18400 == S["irrigation"]["turf_sf"], "turf area")

# ---------------- 7. Gate register completeness
ids = [g["id"] for g in S["gates"]]
ck(len(ids) == len(set(ids)) == 14, "gate ids not unique/complete")
for g in S["gates"]:
    ck(all(k in g and str(g[k]).strip() for k in ("item", "owner", "basis", "status", "due", "blocks_1130", "blocks_1223")), f"gate {g['id']} incomplete")

# ---------------- 8. Workbook integrity
xlsx = os.path.join(OUT, M["workbook_file"])
ck(os.path.exists(xlsx) and os.path.getsize(xlsx) > 20000, "workbook missing/small")
wbv = openpyxl.load_workbook(xlsx, data_only=True)
wbf = openpyxl.load_workbook(xlsx, data_only=False)
need = ["Cover", "Executive Summary", "L-4 Verification", "L-4 Revised Tree Plan", "L-4 Design Impact",
        "Turf L-2 & L-3", "Schedule & Clock", "Gate Register", "Comment Responses", "Source Ledger"]
for n in need:
    ck(n in wbv.sheetnames, f"missing sheet {n}")
errs = []
for ws in wbv.worksheets:
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("#") and any(x in c.value for x in ("REF", "DIV", "VALUE", "NAME", "N/A", "NUM")):
                errs.append(f"{ws.title}!{c.coordinate}={c.value}")
            if isinstance(c.value, float) and (c.value != c.value or c.value in (float("inf"), float("-inf"))):
                errs.append(f"{ws.title}!{c.coordinate} non-finite")
ck(not errs, f"workbook error cells: {errs[:5]}")
# no formulas left without cached values
uncached = []
for ws in wbf.worksheets:
    wsv = wbv[ws.title]
    for row in ws.iter_rows():
        for c in row:
            if isinstance(c.value, str) and c.value.startswith("="):
                v = wsv[c.coordinate].value
                if v is None:
                    uncached.append(f"{ws.title}!{c.coordinate}")
ck(not uncached, f"formulas without cached values: {uncached[:5]}")

# key values present in workbook
def sheet_text(name):
    ws = wbv[name]
    out = []
    for row in ws.iter_rows(values_only=True):
        for v in row:
            if v is not None:
                out.append(str(v))
    return " | ".join(out)


v_txt = sheet_text("L-4 Verification")
for token in ["4,160", "208", "58", "150", "71.7"]:
    ck(token in v_txt, f"verification sheet missing {token}")
d_txt = sheet_text("L-4 Design Impact")
for token in ["4.20", "2.30", "3.28", "473415", "5441000", "84075"]:
    ck(token in d_txt, f"design impact missing {token}")
s_txt = sheet_text("Schedule & Clock")
for token in ["12/29/2026", "12/18/2026", "12/23/2026", "14"]:
    ck(token in s_txt, f"schedule sheet missing {token}")
g_txt = sheet_text("Gate Register")
for token in ["G-01", "G-14", "CCWRD", "Condition 14"]:
    ck(token in g_txt, f"gate register missing {token}")

# tree plan rows
ws = wbv["L-4 Revised Tree Plan"]
nums = []
for row in ws.iter_rows(min_row=7, values_only=True):
    if isinstance(row[1], int):
        nums.append(row[1])
ck(len(nums) == 208, f"tree plan rows {len(nums)} != 208")
ck(nums == list(range(1, 209)), "tree plan numbering not 1..208")

# ---------------- 9. Memo docx / pdf
docx_p = os.path.join(OUT, M["memo_file"])
pdf_p = os.path.join(OUT, M["pdf_file"])
ck(os.path.exists(docx_p) and os.path.getsize(docx_p) > 20000, "memo docx missing")
ck(os.path.exists(pdf_p) and os.path.getsize(pdf_p) > 20000, "memo pdf missing")
d = docx.Document(docx_p)
dtxt = "\n".join(p.text for p in d.paragraphs)
for t in d.tables:
    for r in t.rows:
        dtxt += "\n" + " | ".join(c.text for c in r.cells)
for token in ["October 31, 2026", "Garrett Nokes", "Max Braddock", "L-4", "208", "4,160", "150",
              "3.28", "4.20", "2.30", "5,441,000", "12/29/2026", "12/23/2026", "12/18/2026",
              "NFM-24-0118", "CCWRD-SCC-2025-1187", "Condition 14", "12/31/2026"]:
    ck(token in dtxt, f"memo missing {token}")
ck("Clerk" not in dtxt, "stray text")
ck(len(d.paragraphs) > 40, "memo too short")

pdf = PdfReader(pdf_p)
ptxt = "\n".join((pg.extract_text() or "") for pg in pdf.pages)
ck(len(pdf.pages) >= 4, f"pdf pages {len(pdf.pages)} < 4")
for token in ["October 31, 2026", "208", "4.20", "12/29/2026", "12/23/2026", "Condition 14"]:
    ck(token in ptxt, f"pdf missing {token}")


# ---------------- 10. Citation integrity (principal-engineer review items 1-5)
cm = {c["id"]: c["requirement"] for c in S["comments"]}
verb = {"L-1": "unsigned seal block",
        "L-2": "Include area, category, and configuration",
        "L-3": "shall be revised to cite the applicable code standard",
        "L-4": "one (1) tree per twenty (20) linear feet",
        "L-5": "ten (10) feet of a street or curb",
        "L-6": "graphic count on L-2 and L-3"}
for k, v in verb.items():
    ck(k in cm and v in cm[k], f"comment {k} requirement not verbatim ({v})")
ck("CC&R" not in cm.get("L-5", ""), "L-5 still carries the CC&R exhibit mis-transcription")
cr_txt = sheet_text("Comment Responses")
for v in verb.values():
    ck(v in cr_txt, f"Comment Responses missing verbatim text: {v}")

# no phantom SNWA section 3.5 and no misattributed advisory A-4
all_state = json.dumps(S)
for bad in ["3.5;", "secs. 2, 3.1, 3.2, 3.5", "advisory A-4", "advisory A4"]:
    ck(bad not in all_state, f"state still carries {bad}")
ck("3.5" not in sheet_text("Executive Summary"), "Executive Summary still cites sec. 3.5")
ck("A-4" not in g_txt, "Gate Register still cites advisory A-4")
ck("A-4" not in dtxt, "memo still cites advisory A-4 for irrigation")
ck("advisory A-4" not in sheet_text("Source Ledger"), "Source Ledger attributes irrigation baseline to A-4")

# counsel memorandum date = 20 October 2026 (email of record)
ck("20 October 2026" in dtxt, "memo does not date the counsel memorandum 20 October 2026")
ck("10/30/2026" not in dtxt, "memo still dates counsel memorandum 10/30/2026")
ck("10/30/2026" not in sheet_text("Turf L-2 & L-3"), "Turf tab still dates counsel memorandum 10/30/2026")
led = sheet_text("Source Ledger")
ck("10/20/2026" in led and "20261020-vm-dsr-ph3-l2" in led, "Source Ledger counsel row not corrected to 10/20/2026")

# one governing client-decision date: 11/06/2026
ck("11/03" not in dtxt, "memo still shows a 11/03 client-decision date")
ck("11/03" not in g_txt, "Gate Register still shows a 11/03 client-decision date")
for g in S["gates"]:
    if g["id"] in ("G-04", "G-10"):
        ck("11/06/2026" in g["due"], f"{g['id']} due date not 11/06/2026")
dec_rows = [r for t in d.tables for r in t.rows if r.cells[0].text.strip() in ("3", "4") and "Callaway" in r.cells[-2].text]
ck(len(dec_rows) == 2, "memo decision rows 3-4 not found")
for r in dec_rows:
    ck(r.cells[-1].text.strip().startswith("11/06"), f"memo decision row {r.cells[0].text} not 11/06")


# ---------------- 11. Credential / cross-reference integrity (review round 3)
ck("Braddock, P.E." not in dtxt, "memo still attaches an unsupported P.E. to the signatory")
ck("Max Braddock, P.E." not in dtxt, "signature block still claims P.E.")
ck("NV PE #14203" in dtxt and "NV LA #742" in dtxt, "memo does not attribute sealed content to the licensees of record")
ck("certificate of authorization" in dtxt, "memo lacks the COA basis statement")
ws = wbv["Executive Summary"]
c23 = None
for row in ws.iter_rows():
    for c in row:
        if isinstance(c.value, str) and "Four client decisions" in c.value:
            c23 = c.value
ck(c23 is not None, "executive summary decision line not found")
if c23:
    for tok in ["G-04", "G-10", "G-11", "filing strategy"]:
        ck(tok in c23, f"decision line missing {tok}")
    ck("rows G-03" not in c23 and "G-03, G-04" not in c23, "decision line still cites G-03 as a client decision")
    ck("Ocotillo" in c23 and "11/04/2026" in c23, "decision line does not clarify G-03 owner/due")
g03 = [g for g in S["gates"] if g["id"] == "G-03"][0]
ck("11/04/2026" in g03["due"] and "Cortland" in g03["owner"], "G-03 owner/due inconsistent with the decision line")

print(f"checks run: {checks}")
if fails:
    print("FAILURES:")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("ALL CHECKS PASSED")
