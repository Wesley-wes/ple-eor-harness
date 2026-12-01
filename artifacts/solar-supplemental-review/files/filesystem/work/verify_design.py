#!/usr/bin/env python3
"""Independent verification of the issued memo against the primary records."""
import datetime, openpyxl, docx, sys

FAIL = []
def chk(cond, msg):
    print(('PASS  ' if cond else 'FAIL  ') + msg)
    if not cond:
        FAIL.append(msg)

# ---------- 1. independent Screen D recomputation (raw openpyxl, no pandas) ----------
wb = openpyxl.load_workbook('/filesystem/Studies/ALN-214_AMI_Interval_Load_Export.xlsx', data_only=True)
ws = wb['AMI Interval Load']
vals = []
for row in ws.iter_rows(min_row=5, values_only=True):
    ts, kw = row[0], row[1]
    if isinstance(ts, datetime.datetime) and isinstance(kw, (int, float)):
        vals.append((ts, float(kw)))
chk(len(vals) == 35040, f'interval count 35040 (got {len(vals)})')
chk(vals[0][0] == datetime.datetime(2024, 7, 1, 0, 0), 'window start 2024-07-01 00:00')
chk(vals[-1][0] == datetime.datetime(2025, 6, 30, 23, 45), 'window end 2025-06-30 23:45')
per_day = {}
for ts, _ in vals:
    per_day[ts.date()] = per_day.get(ts.date(), 0) + 1
chk(len(per_day) == 365, f'365 distinct days (got {len(per_day)})')
chk(all(v == 96 for v in per_day.values()), 'every day has 96 intervals')

day = [(ts, kw) for ts, kw in vals if 10 <= ts.hour < 16]
chk(len(day) == 8760, f'daytime intervals 8760 (got {len(day)})')
dmin_ts, dmin = min(day, key=lambda x: x[1])
chk(dmin == 2400.0, f'daytime minimum 2400 kW (got {dmin:g})')
chk(dmin_ts == datetime.datetime(2025, 2, 12, 11, 30), f'daytime minimum timestamp (got {dmin_ts})')
chk(sum(1 for _, kw in day if kw < 1800) == 0, 'zero daytime intervals below 1800 kW')
amin_ts, amin = min(vals, key=lambda x: x[1])
chk(amin == 1100.0 and amin_ts == datetime.datetime(2025, 3, 23, 3, 45),
    f'whole-record minimum 1100 kW at 2025-03-23 03:45 (got {amin:g} at {amin_ts})')
chk(sum(1 for _, kw in vals if kw < 1800) == 1, 'exactly one interval in the whole record below 1800 kW')
clean = [kw for ts, kw in vals if ts not in (datetime.datetime(2025, 3, 23, 3, 45), datetime.datetime(2025, 2, 12, 11, 30))]
dclean = [kw for ts, kw in vals if 10 <= ts.hour < 16 and ts not in (datetime.datetime(2025, 3, 23, 3, 45), datetime.datetime(2025, 2, 12, 11, 30))]
chk(min(dclean) == 2418.0, f'sensitivity minimum excluding dips = 2418 kW (got {min(dclean):g})')

# ---------- 2. memo content assertions ----------
d = docx.Document('/filesystem/Bramwick_Commons_Screen_Memo.docx')
from docx.table import Table
from docx.text.paragraph import Paragraph
parts = []
for child in d.element.body.iterchildren():
    if child.tag.endswith('}p'):
        parts.append(Paragraph(child, d).text)
    elif child.tag.endswith('}tbl'):
        for r in Table(child, d).rows:
            parts.append(' || '.join(c.text for c in r.cells))
T = '\n'.join(parts)

must = [
    'ADVANCE WITHOUT STUDY AGREEMENT',
    'IS-BRAM-2025-06-25',
    'IS-BRAM-2025-07-14',
    '2,400 kW',
    '1,800 kW',
    '600 kW',
    '8,760',
    '35,040',
    '10:00\u201316:00',
    '2025-02-12 11:30',
    '2025-03-23 03:45',
    '1,100 kW',
    'PASS',
    'SUPERSEDED',
    '07/14/2025',
]
for m in must:
    chk(m in T, f'memo contains {m!r}')
chk('§6(a)' in T and '§6(b)' in T and '§6(c)' in T and '§6(d)' in T and '§6(e)' in T and '§6(f)' in T,
    'memo addresses SRP-3 §6 elements (a)-(f)')
chk(T.count('FAIL') >= 1 and 'FAILED' in T, 'superseded memo FAILED finding recorded')
chk('absolute overnight minimum' in T.lower(), 'absolute-overnight-minimum prohibition stated')
for scr in ['Screen A', 'Screen B', 'Screen C', 'Screen D', 'Screen E']:
    chk(scr in T, f'{scr} determined')
chk(not any(x in T for x in ['#REF', '#DIV', 'NaN', 'nan%']), 'no spreadsheet/formula artefacts in text')

# cross-reference arithmetic
import re
chk('1,300 kW' in T, 'difference vs v1 (1,300 kW) stated')
chk(2400 - 1100 == 1300, 'arithmetic 2400-1100=1300')
chk(abs(1800 / 2400 * 100 - 75.0) < 0.05, 'requested = 75.0% of minimum')
chk(abs(1800 / 4900 * 100 - 36.7) < 0.05, 'requested = 36.7% of published available capacity')
chk(abs(1800 / (3 ** 0.5 * 12470) * 1000 - 83.35) < 0.1, 'rated current 83.3 A at 12.47 kV')
chk(abs(125 / 12500 * 100 - 1.0) < 0.05 and abs(125 / 8000 * 100 - 1.5625) < 0.05, 'fault contribution percentages')

# ---------- 3. superseded memo annotation ----------
v1 = docx.Document('/filesystem/Studies/Bramwick_Commons_Screening_Memo_v1.docx')
v1t = '\n'.join(p.text for p in v1.paragraphs[:8])
chk('SUPERSEDED' in v1t and 'IS-BRAM-2025-07-14' in v1t, 'v1 cover carries SUPERSEDED cross-reference annotation')

# ---------- 4. HCM / queue record assertions ----------
wb = openpyxl.load_workbook('/filesystem/Planning/Hosting_Capacity_Map_Export_2024-05-15.xlsx', data_only=True)
rows = list(wb['Feeder Capacity'].iter_rows(values_only=True))
aln214 = [r for r in rows if r[0] == 'ALN-214' and isinstance(r[3], (int, float))][0]
chk(aln214[3] == 4.9 and aln214[4] == 'Pure Generation' and aln214[5] == '12/2023',
    f'ALN-214 published available 4.9 MW / Pure Generation / 12/2023 (got {aln214[3:6]})')
wb = openpyxl.load_workbook('/filesystem/Queue/2025-07-14_Active_Queue_Report.xlsx', data_only=True)
act = [r for r in wb['Active Queue'].iter_rows(min_row=2, values_only=True) if r and r[0]]
chk(len(act) == 380 and not any(str(r[4]).strip().upper() == 'ALN-214' for r in act),
    f'380 active applications, none on ALN-214 (got {len(act)})')
wb = openpyxl.load_workbook('/filesystem/Queue/2025-07-14_On_Hold_Queue_Report.xlsx', data_only=True)
ho = [r for r in wb['Holds'].iter_rows(min_row=2, values_only=True) if r and r[0] and str(r[0]).startswith('PXA')]
chk(len(ho) == 140, f'140 on-hold applications (got {len(ho)})')

print()
print('TOTAL FAILURES:', len(FAIL))
sys.exit(1 if FAIL else 0)
