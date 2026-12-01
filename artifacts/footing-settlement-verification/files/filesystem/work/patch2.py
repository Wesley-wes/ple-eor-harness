import json, io, sys

# ---------------- 1. design_state.json ----------------
st = json.load(open('design_state.json'))
st['monitor']['mp6'] = 0.58
st['monitor']['loads'] = {'F-C6': 432, 'F-C7': 412}
st['monitor']['diff30_pairs'] = ['MP-7 / MP-3 (grid C/1\u2013C/2)',
                                 'MP-8 / MP-12 (grid D/2\u2013D/3)']
st['monitor']['distortion24'] = '1/1,250'
st['monitor']['distortion26'] = '1/1,360'
st['monitor']['distortion'] = '1/1,250'
st['calc']['bouss'] = {'own740': 1100, 'grp740': 91, 'own746': 586, 'grp746': 182, 'agree_pct': 0.01}
json.dump(st, open('design_state.json', 'w'), indent=1, ensure_ascii=False)

# ---------------- 2. build_deliverables.py ----------------
src = open('build_deliverables.py').read()

def rep(old, new, tag):
    global src
    assert src.count(old) == 1, (tag, src.count(old))
    src = src.replace(old, new)

# P1 - defect 1: "order of magnitude" -> factor of about six
rep(r"""'quantity the criteria govern, and the quantity omitted is larger than the one checked by an order of magnitude (4.2).', False)])""",
    r"""'quantity the criteria govern, and the quantity omitted is about six times the quantity that was checked (4.2).', False)])""",
    'P1')

# P2 - defect 5: state the influence-factor set and the two-method validation
old_c = r""" ('(c)', 'Stress distribution. \u0394\u03c3 at mid-depth of the clay (El. 729.0) was computed by linear-elastic Boussinesq superposition '
         'by Newmark corner-influence integration over the twelve footings of CB-GEO-007 Sheet 2, at their recorded sizes, net '
         'bearing pressures and 24 ft \u00d7 26 ft grid. The integration was validated against closed-form values (the centre of a '
         'square footing at z/B = 1 returns \u0394\u03c3/q = 0.34).'),"""
new_c = r""" ('(c)', 'Stress distribution. \u0394\u03c3 at mid-depth of the clay (El. 729.0) was computed by linear-elastic Boussinesq superposition '
         'over the twelve footings of CB-GEO-007 Sheet 2, at their recorded sizes, net bearing pressures and 24 ft \u00d7 26 ft grid, '
         'for a receiver at the centre of each footing. Each footing was taken as a uniformly loaded flexible square acting at the '
         'ground surface, no allowance being made for embedment or for footing stiffness (the calculation of record makes none), its '
         'contribution obtained from Newmark corner influence factors summed over the four quadrants about the receiver. Two '
         'independent implementations were run \u2014 that corner-influence superposition, and direct numerical integration of the '
         'Boussinesq point-load kernel over each loaded area \u2014 and they agree to within 0.01% at every footing at both founding '
         'elevations; the corner-influence implementation reproduces the closed-form value at the centre of a square footing at '
         'z/B = 1 (\u0394\u03c3/q = 0.336). The group contribution is modest at the calculated elevation because the footings are small '
         'relative to the depth and widely spaced: at F-C6 the footing itself contributes '
         f'{C["bouss"]["own740"]:,} psf and the other eleven {C["bouss"]["grp740"]} psf ({100*C["bouss"]["grp740"]/C["bouss"]["own740"]:.0f}%), and at '
         f'El. 746.0 {C["bouss"]["own746"]:,} and {C["bouss"]["grp746"]} psf ({100*C["bouss"]["grp746"]/C["bouss"]["own746"]:.0f}%). The influence factors, the '
         'footing set and this cross-check are stated because CB-GEO-007 states none of them, and A2 requires them to be shown in the '
         'revised calculation.'),"""
rep(old_c, new_c, 'P2')

# P3 - Table 2 note: own / group split
rep(r"""     'footings.', after=110)""",
    r"""     'footings. \u0394\u03c3 is taken at the centre of the footing named: at F-C6 the footing itself contributes '
     f'{C["bouss"]["own740"]:,} psf and the other eleven {C["bouss"]["grp740"]} psf at El. 740.5, and {C["bouss"]["own746"]:,} and {C["bouss"]["grp746"]} psf '
     'at El. 746.0, the group share rising as the founding elevation rises. The two independent methods described in 3.2(c) agree on '
     'every entry to within 0.01%.', after=110)""",
    'P3')

# P4 - defect 3: reconcile MP-7 with the load take-off
rep(r"""       f'The governing point is {M["worst_point"]}, an interior footing with the heaviest tributary load, at {M["mp7"]:.2f} in cumulative. The '
       'round-by-round record is set out below.', False)])""",
    r"""       f'The largest measured settlement is {M["mp7"]:.2f} in at {M["worst_point"]}. F-C7 is an interior footing carrying '
       f'{M["loads"]["F-C7"]:,} kips service D+L on CB-GEO-007 Sheet 2, against {M["loads"]["F-C6"]:,} kips at F-C6, the heavier footing and the one '
       'the calculation identifies as governing for stress increase and immediate settlement (q_net 3,730 psf); F-C6 is measured at '
       f'MP-6, {M["mp6"]:.2f} in. The monitoring log describes MP-7 as carrying the \u201cheaviest tributary load\u201d, which the calculation\u2019s own '
       f'load take-off does not bear out. The two pins are {M["mp7"]-M["mp6"]:.2f} in apart, inside the {M["prec_in"]:.2f}-in reading precision, so the record '
       'cannot discriminate between the two footings; the writer takes 0.61 in as the largest measured value and does not attribute it '
       'to load. The round-by-round record for MP-7 is set out below.', False)])""",
    'P4')

# P5 - Table 3 caption
rep(r"""caption('Table 3 — Block C settlement at the governing point (MP-7 / FTG-C7), inches')""",
    r"""caption('Table 3 — Block C settlement at the largest measured point (MP-7 / FTG-C7), inches')""",
    'P5')

# P6 - defect 2: both tied pairs, both bay lengths
rep(r"""bullet([('Differential. ', True), (f'On the 30-ft gauge required by R1, the largest differential at 06/26/2026 is {M["diff30"]:.2f} in, between '
        f'{M["diff30_pair"]} — {M["diff30_pct"]:.0f}% of the 0.5-in differential tolerance — and it is growing at about {M["diff30_rate"]:.4f} in/day, which '
        f'would exhaust the differential tolerance in about {M["diff30_days"]} days ({M["diff30_date"]}). Angular distortion over that gauge is about '
        f'{M["distortion"]}, against the {C["report_distortion"]} reported in CB-GEO-007.', False)])""",
    r"""bullet([('Differential. ', True), (f'On the 30-ft gauge required by R1, the largest differential at 06/26/2026 is {M["diff30"]:.2f} in, at two pairs '
        f'of adjacent pins one bay apart: {M["diff30_pairs"][0]} and {M["diff30_pairs"][1]}, each therefore well inside the 30-ft gauge. The '
        f'{M["diff30"]:.2f} in is {M["diff30_pct"]:.0f}% of the 0.5-in differential tolerance, and both pairs are growing at about {M["diff30_rate"]:.4f} in/day '
        f'over the last three rounds, which would exhaust the differential tolerance in about {M["diff30_days"]} days ({M["diff30_date"]}). Angular '
        f'distortion across a bay is {M["distortion24"]} at 24 ft and {M["distortion26"]} at 26 ft, against the {C["report_distortion"]} reported in CB-GEO-007.', False)])""",
    'P6')

# P7 - 5.1 wording
rep(r""" f'the monitoring record already shows {M["mp7"]:.2f} in at the governing point with an increasing rate, and on that trend the total tolerance is exhausted between '""",
    r""" f'the monitoring record already shows {M["mp7"]:.2f} in at the largest measured point (MP-7) with an increasing rate, and on that trend the total tolerance is exhausted between '""",
    'P7')

# P8 - defect 4: register row read in full
rep(r"""     'is not itself a check of their use.', after=120)""",
    r"""     'is not itself a check of their use. The Item 051 entry itself (REGISTER sheet, row 53) was read in full and Section 1 '
     'follows it: discipline Geotechnical, category Design, raised by R. Nimkar on 07/10/2026, response \u201cAssigned to Rahul Nimkar '
     '\u2014 Geotechnical Reviewer. Verification memo pending. Required by 07/20/2026.\u201d, status Open, verification date \u201c\u2014\u201d.', after=120)""",
    'P8')

# P9 - A2: influence factors and load reconciliation
rep(r"""        'per-footing \u0394\u03c3 calculation (footing set, elevation, influence factors) presented; secondary compression addressed; total '""",
    r"""        'per-footing \u0394\u03c3 calculation (footing set, elevation, influence factors and the group superposition shown, not a single '
        '\u201c\u2248 900 psf\u201d figure) presented; the MP-7 / MP-6 readings reconciled with the load take-off; secondary compression addressed; total '""",
    'P9')

open('build_deliverables.py', 'w').write(src)
print('build_deliverables.py patched OK')
