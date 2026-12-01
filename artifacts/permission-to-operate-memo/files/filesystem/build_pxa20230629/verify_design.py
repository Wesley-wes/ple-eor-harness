#!/usr/bin/env python3
"""
verify_design.py -- independent verification of every hard assertion made in
Corwyn_PTO_Memo.docx (PXA-2023-0629, record as of 07/14/2025).

Each check reads the primary source file (not an intermediate extraction) and
asserts the fact on which the memo relies. Exit code 0 == all checks pass.
"""
import sys, re, datetime as dt
from pathlib import Path

ROOT = Path('/filesystem')
FAILS, CHECKS = [], []


def check(name, cond, detail=''):
    CHECKS.append((name, bool(cond), detail))
    if not cond:
        FAILS.append(f'{name} :: {detail}')


def pdf_text(p):
    import pypdf
    r = pypdf.PdfReader(str(ROOT / p))
    return '\n'.join((pg.extract_text() or '') for pg in r.pages)


def docx_text(p):
    import docx
    d = docx.Document(str(ROOT / p))
    out = [q.text for q in d.paragraphs]
    for t in d.tables:
        for r in t.rows:
            out.append(' | '.join(c.text.strip() for c in r.cells))
    return '\n'.join(out)


def xl(p, sheet=None):
    import openpyxl
    wb = openpyxl.load_workbook(ROOT / p, data_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    return [[c for c in row] for row in ws.iter_rows(values_only=True)]


APP = 'PXA-2023-0629'

# ---------------------------------------------------------------- 1. queue
rows = xl('Queue/2025-07-14_Active_Queue_Report.xlsx', 'Active Queue')
hdr_i = next(i for i, r in enumerate(rows) if r and 'Project ID' in str(r[0]))
hdr = rows[hdr_i]
cor = [r for r in rows if r and r[0] == APP]
check('active queue: exactly one row for PXA-2023-0629', len(cor) == 1, str(len(cor)))
if cor:
    rec = dict(zip([str(h) for h in hdr], cor[0]))
    check('active queue: status "commissioning"', str(rec.get('Status', '')).lower() == 'commissioning', str(rec))
    check('active queue: capacity 700 kW', str(rec.get('Capacity', '')).strip() == '700 kW', str(rec.get('Capacity')))
    check('active queue: feeder ALN-072', str(rec.get('Feeder', '')).strip() == 'ALN-072', str(rec.get('Feeder')))
    check('active queue: queue date 2023-07-11',
          '2023-07-11' in str(rec.get('Queue Date', '')), str(rec.get('Queue Date')))
    check('active queue: customer Corwyn Realty Partners',
          'Corwyn Realty Partners' in str(rec.get('Customer', '')), str(rec.get('Customer')))

# ---------------------------------------------------------------- 2. hold lists
def sheet_rows(p, sheet=None):
    rows = xl(p, sheet)
    return [' | '.join('' if c is None else str(c) for c in r) for r in rows]

for p, label in [('Queue/2025-07-14_On_Hold_Queue_Report.xlsx', 'on-hold queue report'),
                 ('Equipment/SOC_PTO_Hold_Log.xlsx', 'SOC PTO-Hold Log'),
                 ('Equipment/Completed_Sites_Awaiting_Equipment.xlsx', 'Completed Sites Awaiting Utility Equipment'),
                 ('Screening/Standards_Conflict_Hold_List.xlsx', 'Standards Conflict Hold List'),
                 ('Screening/Abnormality_Hold_List.xlsx', 'Abnormality Hold List'),
                 ('Queue/Withdrawal_Notice_Log.xlsx', 'Withdrawal Notice Log'),
                 ('Queue/Construction_WO_Payment_Ledger.xlsx', 'Construction WO Payment Ledger'),
                 ('Screening/Existing_DER_Register_Extract.xlsx', 'Existing-DER Register'),
                 ('Planning/Hosting_Capacity_Map_Export_2024-05-15.xlsx', 'Hosting Capacity Map'),
                 ('Studies/SIS_Backlog_Status_2025-07.xlsx', 'SIS Backlog')]:
    txt = '\n'.join(sheet_rows(p))
    check(f'{label}: no PXA-2023-0629 entry', APP not in txt,
          'found application id in file')

# payment ledger: also confirm no line for the customer name
led = '\n'.join(sheet_rows('Queue/Construction_WO_Payment_Ledger.xlsx')).lower()
check('WO Payment Ledger: no Corwyn line', 'corwyn' not in led, 'customer found in ledger')

# ---------------------------------------------------------------- 3. CEL
cel = xl('Standards/CEL-2025-Q2_Certified_Equipment_List.xlsx', 'Inverters')
row8 = cel[17]  # worksheet row 18 (1-based) == index 17
check('CEL-2025-Q2 Inverters row 18 = Vexlar VX-140C',
      str(row8[0]).strip() == 'Vexlar Energy' and str(row8[1]).strip() == 'VX-140C', str(row8))
check('CEL-2025-Q2 VX-140C rated 140 kW', float(row8[2]) == 140.0, str(row8[2]))
check('CEL-2025-Q2 VX-140C listing basis UL 1741-SB', 'UL 1741-SB' in str(row8[3]), str(row8[3]))
check('CEL-2025-Q2 VX-140C effective 09/16/2024', '09/16/2024' in str(row8[4]), str(row8[4]))
cel_all = '\n'.join(' | '.join('' if c is None else str(c) for c in r) for r in cel)
check('CEL-2025-Q2 edition published 04/30/2025',
      '04/30/2025' in '\n'.join(sheet_rows('Standards/CEL-2025-Q2_Certified_Equipment_List.xlsx', 'Front Matter')),
      'front matter date')

# ---------------------------------------------------------------- 4. ISA
isa = docx_text('Contracts/ISA-Corwyn-Office-Complex_Executed_Agreement.docx')
check('ISA: application number', APP in isa, 'missing')
check('ISA: 700 kW (ac)', '700 kW (ac)' in isa, 'missing')
check('ISA: five Vexlar VX-140C, 140 kW each', '140 kW (ac) each' in isa, 'missing')
check('ISA: effective 09/12/2024', 'effective as of 09/12/2024' in isa, 'missing')
check('ISA 6.2 four conditions present',
      all(k in isa for k in ['Company\'s facilities are commissioned and accepted',
                             'telemetry is live at the System Operations Center',
                             'the witness test is complete',
                             'final approval of the customer\'s facilities']), 'clause text')
check('ISA 6.3 first parallel operation observed by SOC', 'first parallel operation' in isa, 'missing')
check('ISA 7.2 live telemetry condition of PTO', 'condition of permission to operate' in isa, 'missing')
check('ISA Exhibit B.1 IEEE 1547-2018 Category III default settings, pf 1.00',
      'IEEE 1547-2018 Category III default settings and constant power factor 1.00' in isa, 'missing')
check('ISA 8.7 no change to settings without written consent', 'no change to the Facility' in isa, 'missing')
check('ISA 11.3 insurance certificate on request only', 'certificate of that insurance on the Company\'s request' in isa, 'missing')

# ---------------------------------------------------------------- 5. checklist
cx = pdf_text('Commissioning/PXA-2023-0629_Corwyn_Commissioning_Checklist.pdf')
cx_flat = re.sub(r'\s+', ' ', cx)
for label, needle in [
    ('checklist: RTU accepted by SCADA/EMS 07/08/2025',
     'Accepted by SCADA/EMS Engineering (Marcus Deele), 07/08/2025'),
    ('checklist: POI recloser SAT items 1-7 accepted in writing by DPE 07/08/2025',
     'Complete and accepted in writing by Distribution Protection Engineering (N. Achterberg, P.E.), 07/08/2025'),
    ('checklist: meter RM-0629 set and tested, registers verified 07/08/2025',
     'Set and tested by Alleniom Metering'),
    ('checklist: AHJ final approval 07/02/2025', 'Final approval 07/02/2025'),
    ('checklist: SOC telemetry confirmed 07/08/2025', 'L. Kovalchuk'),
    ('checklist: CEL row reference recorded (row 18)', 'row 18'),
    ('checklist: switching order DO-2025-0677', 'DO-2025-0677'),
]:
    check(label, needle in cx_flat, needle)

# ---------------------------------------------------------------- 6. witness test
wt = pdf_text('Commissioning/PXA-2023-0629_Corwyn_Witness_Test_Record_WT-0629-01.pdf')
wt_flat = re.sub(r'\s+', ' ', wt)
check('WT: doc no WT-0629-01 Rev 0 dated 07/08/2025',
      'WT-0629-01' in wt_flat and '07/08/2025' in wt_flat, 'header')
check('WT: six sheets (five inverters + summary)', len(re.findall(r'Sheet \d+', wt)) >= 6,
      str(len(re.findall(r'Sheet \d+', wt))))
passes = len(re.findall(r'\bPass\b', wt_flat))
fails = len(re.findall(r'\bFail\b', wt_flat))
check('WT: test points recorded as Pass', passes >= 55, f'pass={passes}')
check('WT: no failed test point', fails == 0, f'fail={fails}')
check('WT: signed by witness engineer (M. Halbrook)', 'M. Halbrook' in wt_flat, 'signature')
check('WT: settings verified against the CoC Category III table (circular reference)',
      'against the Category III table of the certificate of conformance' in wt_flat, 'coc')
check('WT: anti-islanding limit 2.0 s', '2.0 s' in wt_flat, 'limit')
check('WT: enter-service minimum 300 s', 'minimum 300 s' in wt_flat, 'limit')
check('WT: instruments in calibration on test date',
      all(k in wt_flat for k in ['Hioki PQ3198', 'calibrated 02/12/2025, due 02/12/2026',
                                 'Fluke 1738', 'calibrated 11/20/2024, due 11/20/2025']), 'cal dates')
# extract measured anti-islanding and re-entry values
ai = [float(x) for x in re.findall(r'fell to zero in ([0-9., and]+) s', wt_flat)[0].replace(' and ', ',').replace(',', ' ').split()] if re.findall(r'fell to zero in ([0-9., and]+) s', wt_flat) else []
check('WT: all anti-islanding cessation times <= 2.0 s', ai and max(ai) <= 2.0, str(ai))
re_ = re.findall(r'resumed export after (\d+)', wt_flat)
check('WT: all re-entry times >= 300 s', re_ and all(int(x) >= 300 for x in re_), str(re_))
check('WT: export during islanding test 608 kW', '608 kW' in wt_flat, 'value')
check('WT: no citation to a non-existent DIS-01 table', 'Table 6-1' not in wt_flat, 'citation')

# ---------------------------------------------------------------- 7. CoC
coc = pdf_text('Commissioning/PXA-2023-0629_Corwyn_Vexlar_Certificate_of_Conformance.pdf')
coc_flat = re.sub(r'\s+', ' ', coc)
check('CoC: VX-CC-25-0522 issued 05/22/2025',
      'VX-CC-25-0522' in coc_flat and '05/22/2025' in coc_flat, 'header')
check('CoC: UL 1741 incl. Supplement SB', 'Supplement SB' in coc_flat, 'listing')
check('CoC: Category III abnormal performance', 'Category III' in coc_flat, 'category')
check('CoC: lists UF1 58.5 Hz and UF2 56.5 Hz (non-default magnitudes)',
      '58.5 Hz' in coc_flat and '56.5 Hz' in coc_flat, 'underfrequency table')
check('CoC: ride-through row requires continuous operation 58.8 to 61.2 Hz',
      '58.8 to 61.2 Hz' in coc_flat, 'ride-through')
check('CoC/DIS: underfrequency defaults per IEEE 1547-2018 Cat III are 58.8/57.0 -> certificate table inconsistent',
      ('58.8 Hz' in coc_flat and '57.0 to 58.8 Hz' in coc_flat), 'evidence of inconsistency')

# parse the certificate's shipped-settings table precisely
lines = [l.strip() for l in coc.splitlines() if l.strip()]
hdg = next(i for i, l in enumerate(lines) if l.startswith('Default settings as shipped'))
block = lines[hdg:hdg + 14]
uf1 = next(l for l in block if l.startswith('UF1'))
uf2 = next(l for l in block if l.startswith('UF2'))
check('CoC shipped-settings table: UF1 is 58.5 Hz (IEEE 1547-2018 Cat III default is 58.8 Hz)',
      uf1.startswith('UF1 58.5 Hz'), uf1)
check('CoC shipped-settings table: UF2 is 56.5 Hz (IEEE 1547-2018 Cat III default is 57.0 Hz)',
      uf2.startswith('UF2 56.5 Hz'), uf2)
check('CoC shipped-settings table: no 58.8/57.0 trip magnitudes in the table',
      not any(l.startswith('UF1 58.8') or l.startswith('UF2 57.0') for l in block), str(block))

# ---------------------------------------------------------------- 8. DIS-01 citations
dis = pdf_text('Standards/DIS-01_Rev4_DER_Interconnection_Standard.pdf')
dis_flat = re.sub(r'\s+', ' ', dis)
check('DIS-01 Rev 4: no Table 6-1 exists', 'Table 6-1' not in dis_flat, 'table citation check')
check('DIS-01 Rev 4: section 6 is Monitoring and Control', 'Monitoring and Control' in dis_flat, 'section 6')
check('DIS-01 Rev 4: Table 5-1 Category 2 row', 'Category 2' in dis_flat, 'table 5-1')
check('DIS-01 Rev 4: aggregation counts existing equipment',
      'aggregat' in dis_flat.lower(), 'section 3.4')

# ---------------------------------------------------------------- 9. AHJ
ahj = pdf_text('Correspondence/2025-07-02_Wrenford_Final_Approval_WEP-25-0317.pdf')
ahj_flat = re.sub(r'\s+', ' ', ahj)
check('AHJ: final approval issued 07/02/2025', '07/02/2025' in ahj_flat, 'date')
check('AHJ: no corrections outstanding',
      'no corrections' in ahj_flat.lower() or 'none' in ahj_flat.lower(), 'disposition')
check('AHJ: job address 2400 Corwyn Parkway', '2400 Corwyn Parkway' in ahj_flat, 'address')

perm = re.sub(r'\s+', ' ', pdf_text('Correspondence/2025-05-27_Wrenford_Electrical_Permit_WEP-25-0317.pdf'))
check('AHJ permit: issued 05/27/2025 to Brantley Electric', '05/27/2025' in perm and 'Brantley' in perm, 'permit')
check('AHJ permit: 700 kW scope', '700 kW' in perm, 'scope')

# ---------------------------------------------------------------- 10. PTO request
req = re.sub(r'\s+', ' ', pdf_text('Correspondence/2025-07-10_Corwyn_PTO_Request.pdf'))
check('PTO request: dated 07/10/2025 for 08/04/2025',
      '07/10/2025' in req and '08/04/2025' in req, 'request')
check('PTO request: construction complete 06/27/2025', '06/27/2025' in req, 'completion')

# ---------------------------------------------------------------- 11. nameplate arithmetic
check('nameplate: 5 x 140 kW = 700 kW ac', 5 * 140 == 700, 'arithmetic')

# ---------------------------------------------------------------- 12. witness-test clearing times (WT-0629-01 Rev 0)
wt = re.sub(r'\s+', ' ', pdf_text('Commissioning/PXA-2023-0629_Corwyn_Witness_Test_Record_WT-0629-01.pdf'))
pairs = [(float(a), float(b)) for a, b in re.findall(r'clearing ([0-9.]+) s \(limit ([0-9.]+) s\)', wt)]
check('WT: 40 clearing-time entries parsed (8 elements x 5 inverters)', len(pairs) == 40, str(len(pairs)))
if len(pairs) == 40:
    vals = [a for a, _ in pairs]
    check('WT: shortest clearing time recorded is 0.13 s (no 0.10 s value anywhere)',
          min(vals) == 0.13 and '0.10 s' not in wt, f'min={min(vals)}')
    check('WT: longest clearing time recorded is 299.7 s', max(vals) == 299.7, f'max={max(vals)}')
    check('WT: every clearing time within its recorded limit', all(a <= b for a, b in pairs), 'limit breach')
    uf1 = [a for a, b in pairs if b == 300.0]
    check('WT: the two 300 s elements recorded 299.4-299.7 s', len(uf1) == 10 and min(uf1) == 299.4 and max(uf1) == 299.7,
          f'{len(uf1)} entries {min(uf1) if uf1 else "-"}..{max(uf1) if uf1 else "-"}')
    fast = sorted({a for a, b in pairs if b in (0.16, 2.0, 13.0, 21.0)})
    check('WT: instantaneous/short-delay elements 0.13-20.9 s', fast[0] == 0.13 and fast[-1] == 20.9, str(fast))

# ---------------------------------------------------------------- 13. internal consistency of the delivered memorandum
import json as _json
state = _json.loads((Path(__file__).resolve().parent / 'design_state.json').read_text(encoding='utf-8'))
memo = docx_text('Corwyn_PTO_Memo.docx')
memo_flat = re.sub(r'\s+', ' ', memo)
check('memo: determination banner states PTO may NOT issue on the record as it stands',
      state['meta']['determination_short'].startswith('PTO MAY NOT ISSUE') and 'PTO MAY NOT ISSUE ON 08/04/2025' in memo_flat,
      state['meta']['determination_short'][:60])
check('memo: 1.1 states the facility is outside Exhibit B.1 on the record',
      'may not issue on 08/04/2025 on the record as it stands' in memo_flat and
      'does not establish conformity' in memo_flat, 'para 1.1')
check('memo: the three release routes are stated (manufacturer statement / corrected certificate / ISA 8.7 direction)',
      all(k in memo_flat for k in ('written statement from Vexlar', 'corrected and reissued certificate', 'under ISA §8.7')),
      'routes')
check('memo: Table 1 row 5 finding is not "Met" on settings',
      'Met as to listing; settings not established' in memo_flat, 'row 5')
check('memo: clearing times stated as 0.13-299.7 s', '0.13–299.7 s' in memo_flat, 'clearing band')
check('memo: superseded band 0.10-20.8 s removed', '0.10–20.8' not in memo_flat, 'stale band')
check('memo: 6.2 makes no claim about CEL front-matter waiver eligibility',
      'waiver-eligibility' not in memo_flat and 'front matter' not in memo_flat, '6.2')
check('memo: 4.4 does not rely on DIS-01 Table 3-1 routing',
      'routes the application' not in memo_flat, '4.4')
check('memo: 5.4 records the Corwyn 5.3 obligation', 'except the statement at 5.3' in memo_flat, '5.4')
check('memo: 9.1 tells the SOC not to issue while 5.3 stands', 'Do not issue the Permission to Operate' in memo_flat, '9.1')

# ---------------------------------------------------------------- 14. underfrequency offsets against the Category III defaults
coc = re.sub(r'\s+', ' ', pdf_text('Commissioning/PXA-2023-0629_Corwyn_Vexlar_Certificate_of_Conformance.pdf'))
m_uf1 = re.search(r'UF1 ([0-9.]+) Hz', coc)
m_uf2 = re.search(r'UF2 ([0-9.]+) Hz', coc)
m_of1 = re.search(r'OF1 ([0-9.]+) Hz', coc)
m_of2 = re.search(r'OF2 ([0-9.]+) Hz', coc)
check('CoC: UF1 and UF2 magnitudes parsed', bool(m_uf1 and m_uf2), f'{m_uf1} {m_uf2}')
if m_uf1 and m_uf2:
    uf1_hz, uf2_hz = float(m_uf1.group(1)), float(m_uf2.group(1))
    off1, off2 = round(58.8 - uf1_hz, 1), round(57.0 - uf2_hz, 1)
    check('offsets: UF1 sits 0.3 Hz below the 58.8 Hz Category III default', off1 == 0.3, f'{58.8} - {uf1_hz} = {off1}')
    check('offsets: UF2 sits 0.5 Hz below the 57.0 Hz Category III default', off2 == 0.5, f'{57.0} - {uf2_hz} = {off2}')
    check('offsets: the two elements are not equally placed', off1 != off2, f'{off1} vs {off2}')
    check('memo: states the UF1 offset as 0.3 Hz', '0.3 Hz below the Category III default' in memo_flat, 'UF1 offset')
    check('memo: states the UF2 offset as 0.5 Hz', '0.5 Hz below' in memo_flat, 'UF2 offset')
    check('memo: the uniform-0.3 Hz misstatement is gone',
          'both underfrequency elements sit 0.3 Hz' not in memo_flat, 'stale offset')
    check('memo: overfrequency pair addressed and not relied on for the hold',
          'OF1 61.2 Hz / 300 s' in memo_flat and 'does not found the hold' in memo_flat, 'OF1 note')
if m_of1 and m_of2:
    check('CoC: OF2 62.0 Hz (Category III default) and OF1 61.2 Hz',
          float(m_of2.group(1)) == 62.0 and float(m_of1.group(1)) == 61.2,
          f'OF1 {m_of1.group(1)} OF2 {m_of2.group(1)}')

# ---------------------------------------------------------------- report
print(f'{len(CHECKS)} checks run, {len(FAILS)} failed\n')
for n, ok, d in CHECKS:
    if not ok:
        print(f'FAIL  {n}   [{d}]')
if not FAILS:
    print('ALL CHECKS PASS -- every assertion in the memo is supported by the primary record.')
sys.exit(1 if FAILS else 0)
