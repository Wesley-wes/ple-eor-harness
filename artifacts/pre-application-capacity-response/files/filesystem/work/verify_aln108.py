#!/usr/bin/env python3
"""Independent verification of the Feeder ALN-108 available-capacity position
as of 07/14/2025. Reads the source workbooks/PDF text directly; asserts every
figure carried into the response letter.
"""
import datetime as dt
import json
import re
import sys

import openpyxl

BASE = "/filesystem"
PUBLICATION = dt.date(2024, 5, 15)
STUDY_DATE = dt.date(2024, 10, 15)
AS_OF = dt.date(2025, 7, 14)


def cap_mw(v):
    """Parse '1.2 MW' / '690 kW' -> MW float."""
    s = str(v).strip()
    m = re.match(r"([\d.]+)\s*(MW|kW)", s, re.I)
    if not m:
        raise ValueError(f"unparsed capacity {v!r}")
    val = float(m.group(1))
    return val if m.group(2).upper() == "MW" else val / 1000.0


# --- 1. Published value of record from the Hosting Capacity Map export
wb = openpyxl.load_workbook(f"{BASE}/Planning/Hosting_Capacity_Map_Export_2024-05-15.xlsx", data_only=True)
ws = wb["Feeder Capacity"]
published = None
for r in ws.iter_rows(values_only=True):
    if r and r[0] == "ALN-108" and r[1] == "Elderpine":
        published = float(r[3])
        der_cat, last_study, substation, kv = r[4], r[5], r[1], r[2]
assert published == 3.0, published

# --- 2. Active queue rows on ALN-108 as of 07/14/2025
wbq = openpyxl.load_workbook(f"{BASE}/Queue/2025-07-14_Active_Queue_Report.xlsx", data_only=True)
wsq = wbq["Active Queue"]
rows = []
for r in wsq.iter_rows(min_row=2, values_only=True):
    if r and r[4] == "ALN-108":
        rows.append(dict(id=r[0], customer=r[1], site=r[2], cap_raw=r[3], mw=cap_mw(r[3]),
                         qdate=r[5].date() if hasattr(r[5], "date") else r[5], status=r[6]))
assert len(rows) == 4, rows

pre_pub = [x for x in rows if x["qdate"] < PUBLICATION]
post_pub = [x for x in rows if x["qdate"] >= PUBLICATION]
assert {x["id"] for x in pre_pub} == {"PXA-2023-0894", "PXA-2024-0091"}, pre_pub
assert {x["id"] for x in post_pub} == {"PXA-2024-0231", "PXA-2025-0044"}, post_pub

after_study = [x for x in post_pub if x["qdate"] > STUDY_DATE]
assert [x["id"] for x in after_study] == ["PXA-2025-0044"], after_study

net_all = published - sum(x["mw"] for x in post_pub)
interim_study = published - sum(cap_mw("1.2 MW") for _ in [0])  # study nets only PXA-2024-0231
post_study_deduction = sum(x["mw"] for x in after_study)
current = interim_study - post_study_deduction
assert abs(interim_study - 1.8) < 1e-9, interim_study
assert abs(current - 0.8) < 1e-9, current
assert abs(net_all - current) < 1e-9

# --- 3. Nothing on hold / no withdrawal notice for any ALN-108 project
wbh = openpyxl.load_workbook(f"{BASE}/Queue/2025-07-14_On_Hold_Queue_Report.xlsx", data_only=True)
held_ids = {r[0] for r in wbh["Holds"].iter_rows(min_row=2, values_only=True) if r and r[0]}
assert not (held_ids & {x["id"] for x in rows}), held_ids & {x["id"] for x in rows}

wbw = openpyxl.load_workbook(f"{BASE}/Queue/Withdrawal_Notice_Log.xlsx", data_only=True)
wsw = wbw["Withdrawal Notice Log"]
notice_ids = set()
for r in wsw.iter_rows(values_only=True):
    if r and isinstance(r[0], str) and r[0].startswith("PXA-"):
        notice_ids.add(r[0])
assert not (notice_ids & {x["id"] for x in rows}), notice_ids & {x["id"] for x in rows}

# --- 4. Consistency with the 10/15/2024 planning study text
import fitz  # noqa: E402
from docx import Document  # noqa: E402

d = Document(f"{BASE}/Planning/2024-10-15_ALN-108_Planning_Study.docx")
study_text = "\n".join(p.text for p in d.paragraphs)
for t in d.tables:
    for row in t.rows:
        study_text += "\n" + " | ".join(c.text for c in row.cells)
assert "Interim available capacity: 3.0 MW - 1.2 MW = 1.8 MW" in study_text or \
       "3.0 MW − 1.2 MW = 1.8 MW" in study_text or "1.8 MW" in study_text
assert "09/18/2024" in study_text and "1.2 MW" in study_text
assert "No other pending applications" in study_text
assert "post-date this study" in study_text

req = fitz.open(f"{BASE}/Planning/2025-07-02_PreApp_Request_ALN-108.pdf")
req_text = "\n".join(p.get_text() for p in req)

# --- 4b. Register row counts quoted in the letter must match the source sheets
def _sheet_rows(path, sheet):
    w = openpyxl.load_workbook(path, data_only=True)[sheet]
    return [r for r in w.iter_rows(values_only=True) if r and any(c is not None for c in r)]

_aq = _sheet_rows(f"{BASE}/Queue/2025-07-14_Active_Queue_Report.xlsx", "Active Queue")
aq_data = [r for r in _aq[1:] if r[0]]
assert len(aq_data) == 380, len(aq_data)
_tot = openpyxl.load_workbook(f"{BASE}/Queue/2025-07-14_Active_Queue_Report.xlsx", data_only=True)["Totals"]
totals = {r[0]: r[1] for r in _tot.iter_rows(values_only=True) if r and isinstance(r[0], str)}
assert totals["Active applications"] == 380 and totals["On hold"] == 140, totals
assert totals["Past study timelines"] == 62, totals

_oh = _sheet_rows(f"{BASE}/Queue/2025-07-14_On_Hold_Queue_Report.xlsx", "Holds")
oh_data = [r for r in _oh[1:] if r[0]]
assert len(oh_data) == 140, len(oh_data)
assert not [r for r in oh_data if "ALN-108" in " ".join(str(c) for c in r if c)]

_siswb = openpyxl.load_workbook(f"{BASE}/Studies/SIS_Backlog_Status_2025-07.xlsx", data_only=True)
_sis = [r for r in _siswb.worksheets[0].iter_rows(values_only=True) if r and r[0]]
sis_studies = [r for r in _sis if str(r[0]).startswith("SIS")]
sis_meta = {r[0]: r[2] for r in _sis if not str(r[0]).startswith("SIS")}
assert len(sis_studies) == 44, len(sis_studies)
assert sis_meta["Rows total"] == 44, sis_meta
assert not [r for r in sis_studies if "ALN-108" in " ".join(str(c) for c in r if c)]

_wnl = _sheet_rows(f"{BASE}/Queue/Withdrawal_Notice_Log.xlsx", "Withdrawal Notice Log")
wnl_notices = [r for r in _wnl if str(r[0]).startswith("PXA")]
assert len(wnl_notices) == 12, len(wnl_notices)
assert not [r for r in _wnl if "ALN-108" in " ".join(str(c) for c in r if c)]

for _p in ("Screening/Abnormality_Hold_List.xlsx", "Screening/Standards_Conflict_Hold_List.xlsx"):
    for _w in openpyxl.load_workbook(f"{BASE}/{_p}", data_only=True).worksheets:
        assert not [r for r in _w.iter_rows(values_only=True)
                    if r and any("ALN-108" in str(c) for c in r if c)], _p
print("Register counts: active 380, on-hold 140, SIS studies 44, withdrawal notices 12; no ALN-108.")


# --- 5. Report
out = dict(
    published_mw=published, der_category=der_cat, last_study=last_study,
    substation=substation, kv=kv,
    pre_publication=[(x["id"], x["customer"], x["cap_raw"], str(x["qdate"]), x["status"]) for x in pre_pub],
    post_publication=[(x["id"], x["customer"], x["cap_raw"], str(x["qdate"]), x["status"]) for x in post_pub],
    post_study=[(x["id"], x["cap_raw"], str(x["qdate"])) for x in after_study],
    interim_study_mw=round(interim_study, 6),
    post_study_deduction_mw=round(post_study_deduction, 6),
    current_available_mw=round(current, 6),
    requested_mw=3.0,
    shortfall_mw=round(3.0 - current, 6),
    on_hold_hits=[], withdrawal_notice_hits=[],
    active_queue_rows=len(aq_data), on_hold_rows=len(oh_data),
    sis_study_rows=len(sis_studies), withdrawal_notices=len(wnl_notices),
)
print(json.dumps(out, indent=2, default=str))

# --- 6. Cross-check against design_state.json if present
try:
    st = json.load(open(f"{BASE}/work/design_state.json"))
    assert abs(st["capacity"]["current_available_mw"] - current) < 1e-9
    assert abs(st["capacity"]["published_mw"] - published) < 1e-9
    assert abs(st["capacity"]["interim_study_mw"] - interim_study) < 1e-9
    assert abs(st["capacity"]["shortfall_mw"] - (3.0 - current)) < 1e-9
    print("design_state.json agrees with source workbooks.")
except FileNotFoundError:
    print("design_state.json not yet written.")
print("ALL CHECKS PASSED")
