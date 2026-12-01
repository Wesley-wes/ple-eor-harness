"""Independent, self-contained re-computation of every value in Table 2 of the Item 051 memo.

Two independent Boussinesq implementations are run for all twelve footings of CB-GEO-007 Sheet 2
at both founding elevations (El. 740.5, z = 11.5 ft; El. 746.0, z = 17.0 ft):

  A. Newmark corner-influence superposition (Newmark 1935 influence factors, four quadrants).
  B. Direct numerical integration of the Boussinesq point-load kernel over each loaded area.

Consolidation settlement is then recomputed from GIR Rev.2 Table 5-1 parameters.
The script compares the result against the values carried in design_state.json (which are the
values printed in Table 2 of the memo) and exits non-zero on any disagreement above tolerance.
Run:  python3 verify_table2.py
"""
import json, math, sys

BASE = '/filesystem/'
Cc, Cr, e0, H, sig0 = 0.28, 0.045, 0.92, 18.0, 1850.0

# ---- CB-GEO-007 Sheet 2 footing schedule (mark, B=L ft, q_net psf) ----
SCHED = [('F-C1', 8.5, 3590), ('F-C2', 9.5, 3720), ('F-C3', 9.5, 3635), ('F-C4', 8.5, 3495),
         ('F-C5', 10.5, 3650), ('F-C6', 10.5, 3730), ('F-C7', 10.5, 3555), ('F-C8', 10.5, 3450),
         ('F-C9', 9.5, 3660), ('F-C10', 9.5, 3570), ('F-C11', 8.5, 3540), ('F-C12', 8.5, 3480)]
# 4 columns on grid A-D at 24 ft, 3 rows on grid 1-3 at 26 ft (Sheet 2 note: 24 ft x 26 ft typ.)
POS = {}
for i, (m, B, q) in enumerate(SCHED):
    r, c = divmod(i, 4)
    POS[m] = ((c - 1.5) * 24.0, (r - 1.0) * 26.0)


def Icorner(x, y, z):
    """Newmark corner influence factor, area x by y at depth z below the corner."""
    if x <= 0 or y <= 0:
        return 0.0
    m, n = x / z, y / z
    s = m * m + n * n
    R = math.sqrt(s + 1.0)
    num = 2.0 * m * n * R
    t1 = num / (s + 1.0 + m * m * n * n) * (s + 2.0) / (s + 1.0)
    t2 = math.atan2(num, s + 1.0 - m * m * n * n)
    if t2 < 0:
        t2 += math.pi
    return (t1 + t2) / (4.0 * math.pi)


def F(x, y, z):
    if x == 0 or y == 0:
        return 0.0
    return (1 if x > 0 else -1) * (1 if y > 0 else -1) * Icorner(abs(x), abs(y), z)


def ds_newmark(q, B, z, dx, dy):
    x0, x1, y0, y1 = dx - B / 2, dx + B / 2, dy - B / 2, dy + B / 2
    return q * (F(x1, y1, z) - F(x0, y1, z) - F(x1, y0, z) + F(x0, y0, z))


def pt(dx, dy, z):
    R2 = dx * dx + dy * dy + z * z
    return 3.0 * z ** 3 / (2.0 * math.pi * R2 ** 2.5)


def ds_integral(q, B, z, cx, cy, n):
    da = (B / n) * (B / n)
    s = 0.0
    for i in range(n):
        x = cx - B / 2 + (i + 0.5) * B / n
        for j in range(n):
            y = cy - B / 2 + (j + 0.5) * B / n
            s += pt(x, y, z)
    return q * da * s


def Sc(d):
    return Cc * H / (1 + e0) * math.log10((sig0 + d) / sig0) * 12.0


state = json.load(open(BASE + 'work/design_state.json'))
FTAB = state['footings']

print('%-7s %-4s %-6s | %-8s %-8s %-8s %-8s | %-7s %-7s | %-7s %-7s' %
      ('ftg', 'B', 'q_net', 'own740', 'grp740', 'own746', 'grp746', 'sN740', 'sI740', 'Sc740', 'Sc746'))
print('-' * 118)
rows = {}
fail = 0
worst_int = 0.0
worst_tab = 0.0
for m, B, q in SCHED:
    x, y = POS[m]
    rec = {}
    for z, tag in ((11.5, '740'), (17.0, '746')):
        own_n = ds_newmark(q, B, z, 0.0, 0.0)
        grp_n = 0.0
        own_i = ds_integral(q, B, z, 0.0, 0.0, 160)
        grp_i = 0.0
        for m2, B2, q2 in SCHED:
            if m2 == m:
                continue
            x2, y2 = POS[m2]
            grp_n += ds_newmark(q2, B2, z, x2 - x, y2 - y)
            grp_i += ds_integral(q2, B2, z, x2 - x, y2 - y, 80)
        tot_n, tot_i = own_n + grp_n, own_i + grp_i
        rec['own' + tag] = own_n
        rec['grp' + tag] = grp_n
        rec['nm' + tag] = tot_n
        rec['int' + tag] = tot_i
        rec['Sc' + tag] = Sc(tot_n)
        worst_int = max(worst_int, abs(tot_i - tot_n) / tot_n * 100)
        tab = FTAB[m]['ds' + tag]
        worst_tab = max(worst_tab, abs(round(tot_n) - tab))
    rows[m] = rec

for m, B, q in SCHED:
    r = rows[m]
    print('%-7s %-4.1f %-6d | %-8.0f %-8.1f %-8.0f %-8.1f | %-7.0f %-7.0f | %-7.2f %-7.2f' %
          (m, B, q, r['own740'], r['grp740'], r['own746'], r['grp746'],
           r['nm740'], r['int740'], r['Sc740'], r['Sc746']))

t740 = [round(rows[m]['nm740']) for m, _, _ in SCHED]
t746 = [round(rows[m]['nm746']) for m, _, _ in SCHED]
Sc740 = [rows[m]['Sc740'] for m, _, _ in SCHED]
Sc746 = [rows[m]['Sc746'] for m, _, _ in SCHED]

print('-' * 118)
print('Table 2 carried in the memo / design_state.json (El. 740.5): ',
      [FTAB[m]['ds740'] for m, _, _ in SCHED])
print('recomputed above                                  (El. 740.5): ', t740)
print('Table 2 carried in the memo / design_state.json (El. 746.0): ',
      [FTAB[m]['ds746'] for m, _, _ in SCHED])
print('recomputed above                                  (El. 746.0): ', t746)
print('\nmax |round(Newmark) - table| over 24 values: %d psf' % worst_tab)
print('max |integration - Newmark| over 24 values : %.4f %%' % worst_int)
print('dsigma range El. 740.5: %d-%d psf ; Sc %.2f-%.2f in ; differential %.2f in'
      % (min(t740), max(t740), min(Sc740), max(Sc740), max(Sc740) - min(Sc740)))
print('dsigma range El. 746.0: %d-%d psf ; Sc %.2f-%.2f in ; differential %.2f in'
      % (min(t746), max(t746), min(Sc746), max(Sc746), max(Sc746) - min(Sc746)))
print('F-C6 single-footing centre influence factor, El. 740.5 (z/B=1.095): %.3f'
      % (rows['F-C6']['own740'] / 3730.0))
print('F-C6 single-footing centre influence factor, El. 746.0 (z/B=1.619): %.3f'
      % (rows['F-C6']['own746'] / 3730.0))

checks = [
    ('all 24 tabulated dsigma values reproduced within 1 psf', worst_tab <= 1),
    ('two independent methods agree within 0.01 %', worst_int <= 0.01),
    ('range El. 740.5 = 777-1191 psf', (min(t740), max(t740)) == (777, 1191)),
    ('range El. 746.0 = 455-768 psf', (min(t746), max(t746)) == (455, 768)),
    ('Sc range El. 740.5 = 4.80-6.80 in', (round(min(Sc740), 2), round(max(Sc740), 2)) == (4.80, 6.80)),
    ('Sc range El. 746.0 = 3.01-4.75 in', (round(min(Sc746), 2), round(max(Sc746), 2)) == (3.01, 4.75)),
    ('differential El. 740.5 = 2.00 in', round(max(Sc740) - min(Sc740), 2) == 2.00),
    ('differential El. 746.0 = 1.74 in', round(max(Sc746) - min(Sc746), 2) == 1.74),
]
print()
for lbl, good in checks:
    print(('PASS ' if good else 'FAIL ') + lbl)
    fail += (not good)
print('\nTABLE 2 FULLY REPRODUCED - ALL 24 VALUES' if fail == 0 else '\nTABLE 2 DISCREPANCY FOUND')
sys.exit(0 if fail == 0 else 1)
