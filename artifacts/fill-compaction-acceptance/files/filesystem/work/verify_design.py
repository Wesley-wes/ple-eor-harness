#!/usr/bin/env python3
"""
verify_design.py -- Item 054 (Birchwood Village Expansion, Package A)
Independent re-evaluation of Field Density Report SF-26-0708 against
Specification Section 31 20 00, Earth Moving, Rev.3 (03/06/2026), Article 3.4.B.

Values are PARSED FROM THE SOURCE PDFs / XLSX (not hard-coded) so that the
computed acceptance state cannot drift from the record.  Any hard-constraint
assertion failure exits non-zero: no deliverable is generated from an
unverified state.
"""
import json, math, re, sys, os
import fitz
import openpyxl

BASE = "/filesystem/Birchwood/PackageA"
OUT  = "/filesystem/work/design_state.json"

# ----------------------------------------------------------------------------
# 1. Governing criteria -- parsed from the specification itself
# ----------------------------------------------------------------------------
spec_txt = "\n".join(p.get_text() for p in fitz.open(f"{BASE}/03_Specifications/Spec_312000_Earth_Moving_Rev3.pdf"))

def grab(pattern, text=spec_txt):
    m = re.search(pattern, text, re.S)
    return m.group(1) if m else None

spec_rev   = grab(r"Revision:\s*(Rev\.\d+)\s*\|\s*Issue Date:\s*([\d/]+)")
m = re.search(r"Revision:\s*(Rev\.\d+)\s*\|\s*Issue Date:\s*([\d/]+)\s*\|\s*Supersedes:\s*(Rev\.\d+)", spec_txt)
spec_rev, spec_date, spec_sup = m.groups()

art34b = grab(r"3\.4\s+COMPACTION(.*?)3\.5\s+BACKFILL")
assert art34b, "Article 3.4 not located in 31 20 00"
pct_min   = float(grab(r"not less than\s*(\d+)\s*% of the maximum dry density", art34b))
moist_lo  = -abs(float(grab(r"within\s*[−\-]\s*(\d+)%\s*to\s*\+\s*\d+%")))
moist_hi  = float(grab(r"within\s*[−\-]\s*\d+%\s*to\s*\+\s*(\d+)%", art34b) or re.search(r"to\s*\+\s*(\d+)%", art34b).group(1))
freq_sf   = float(grab(r"one test per\s*([\d,]+)\s*sf per lift", art34b).replace(",", ""))
# Article 3.7.A.1 absolute minimum tests per lift
art37 = grab(r"3\.7\s+FIELD QUALITY CONTROL(.*?)3\.8\s+PROTECTION")
mt = grab(r"not fewer than\s*(\d+|three|two|four)\s*tests per lift", art37)
min_tests_lift = int(mt) if mt.isdigit() else {"two": 2, "three": 3, "four": 4}[mt]
# Article 1.5.B.1 / 3.7.B reporting content
art15b = grab(r"1\.5\s+SUBMITTALS(.*?)1\.6\s+SEQUENCING")
art37b = grab(r"B\.\s+Reporting\.(.*?)C\.\s+Non-Conforming", art37)
report_items_req = "moisture deviation from optimum" in re.sub(r"\s+", " ", art15b + art37b)
d698_nonbinding = bool(re.search(r"not the acceptance basis for Package A structural fill", spec_txt))

assert abs(pct_min - 95.0) < 1e-9, pct_min
assert (moist_lo, moist_hi) == (-1.0, 2.0), (moist_lo, moist_hi)
assert freq_sf == 5000.0, freq_sf
assert min_tests_lift == 3, min_tests_lift
assert report_items_req, "Report content requirement (moisture deviation) not found"
assert d698_nonbinding, "D698 exclusion clause not found"

# ----------------------------------------------------------------------------
# 2. Laboratory curves of record -- parsed from the reports
# ----------------------------------------------------------------------------
d1557_txt = "\n".join(p.get_text() for p in fitz.open(f"{BASE}/04_Materials/Proctor_D1557_PackageA_Structural_Fill.pdf"))
d698_txt  = "\n".join(p.get_text() for p in fitz.open(f"{BASE}/04_Materials/Proctor_D698_Phase1_Borrow.pdf"))

d1557_no   = grab(r"Report No\.:\s*\n?\s*(VMT-[\dA-Z\-]+)", d1557_txt)
d1557_date = grab(r"Date of Report:\s*\n?\s*([\d/]+)", d1557_txt)
d1557_mdd  = float(grab(r"ρd,max\s*=\s*([\d.]+)\s*pcf", d1557_txt))
d1557_omc  = float(grab(r"wopt\s*=\s*([\d.]+)\s*%", d1557_txt))
d1557_src  = "Larchwood Pit"
d1557_95   = float(grab(r"95 % of maximum dry density \(for reference\)\s*\n?\s*([\d.]+) pcf", d1557_txt))

d698_no    = grab(r"Report No\.\s*\n?\s*(VMT-[\dA-Z\-]+)", d698_txt)
d698_date  = grab(r"Report Date\s*\n?\s*([\d/]+)", d698_txt)
d698_mdd   = float(re.search(r"Maximum Dry Density \(γ_d,max\)\s*\n?\s*([\d.]+) pcf", d698_txt).group(1))
d698_omc   = float(re.search(r"Optimum Moisture Content \(w_opt\)\s*\n?\s*([\d.]+)%", d698_txt).group(1))
d698_src   = grab(r"Sample Source\s*\n?\s*([^\n]+)", d698_txt)
d698_uscs  = grab(r"USCS Classification\s*\n?\s*([^\n]+)", d698_txt)
d698_p200  = float(grab(r"Passing No\. 200 Sieve\s*\n?\s*(\d+)%", d698_txt))
d698_pi    = float(grab(r"Plasticity Index \(PI\)\s*\n?\s*(\d+)", d698_txt))

assert (d1557_mdd, d1557_omc) == (128.4, 9.2), (d1557_mdd, d1557_omc)
assert (d698_mdd, d698_omc) == (118.6, 12.1), (d698_mdd, d698_omc)

# ----------------------------------------------------------------------------
# 3. Field density results -- parsed from SF-26-0708
# ----------------------------------------------------------------------------
fdr_txt = "\n".join(p.get_text() for p in fitz.open(f"{BASE}/04_Materials/Field_Density_Report_SF-26-0708.pdf"))
row_re = re.compile(
    r"(FD-\d{2})\s*\n\s*([\d.]+)\s*\n\s*(Block A, Grid [A-Z]-\d[^\n]*)\s*\n\s*(Lift \d+)\s*\n"
    r"\s*([\d.]+)\s*\n\s*([\d.]+)\s*\n\s*([\d.]+)\s*\n\s*(PASS|FAIL)")
tests = []
for m in row_re.finditer(fdr_txt):
    tests.append(dict(id=m.group(1), elev=float(m.group(2)), location=m.group(3).strip(),
                      lift=m.group(4), dry_density=float(m.group(5)), moisture=float(m.group(6)),
                      reported_compaction=float(m.group(7)), reported_disposition=m.group(8)))
assert len(tests) == 4, [t["id"] for t in tests]
assert [t["id"] for t in tests] == ["FD-14", "FD-15", "FD-16", "FD-17"]

fdr_no    = grab(r"Report No\.\s*\n?\s*(SF-[\dA-Z\-]+)", fdr_txt)
fdr_tested = grab(r"Date Tested:\s*([\d/]+)", fdr_txt)
fdr_issued = grab(r"Date Issued:\s*([\d/]+)", fdr_txt)
fdr_probe  = float(grab(r"Probe Depth\s*\n?\s*(\d+) in", fdr_txt))
fdr_cal    = grab(r"Calibration Date\s*\n?\s*([\d/]+)", fdr_txt)
fdr_gauge  = grab(r"Gauge\s*\n?\s*(Troxler[^\n]+)", fdr_txt)
fdr_refstd = grab(r"Reference Method\s*\n?\s*([^\n]+)", fdr_txt)
assert "D698" in fdr_refstd, fdr_refstd

# ----------------------------------------------------------------------------
# 4. Placement record -- parsed from the Contractor's log
# ----------------------------------------------------------------------------
wb = openpyxl.load_workbook("/filesystem/Fill_Placement_Records_BlockA_SlabOnGrade.xlsx", data_only=True)
log = {}
for row in wb["Cover"].iter_rows(values_only=True):
    if row[0] and row[1]:
        log[str(row[0]).strip()] = row[1]
dpl = wb["Daily Placement Log"]
lifts = []
for row in dpl.iter_rows(values_only=True):
    if isinstance(row[0], int) and len(row) > 12:
        lifts.append(dict(lift=row[0], date=row[1], elev=row[2], loose=row[3], compacted=row[4],
                          area=row[5], loads=row[6], passes_sd=row[8], passes_pn=row[9],
                          tests=row[11]))
assert len(lifts) == 6, len(lifts)
lift6 = lifts[-1]
area = float(lift6["area"])
loose = float(lift6["loose"])
total_thk = 6 * float(lift6["compacted"]) / 12.0

# ----------------------------------------------------------------------------
# 5. Acceptance evaluation (G = 1 gate) -- every location, both criteria
# ----------------------------------------------------------------------------
mdd, omc = d1557_mdd, d1557_omc
dens_min = pct_min / 100.0 * mdd
w_lo, w_hi = omc + moist_lo, omc + moist_hi
req_tests = max(math.ceil(area / freq_sf), min_tests_lift)

for t in tests:
    t["compaction_D1557"] = round(t["dry_density"] / mdd * 100.0, 1)
    t["deviation"]        = round(t["moisture"] - omc, 1)
    t["density_ok"]       = t["dry_density"] >= dens_min - 1e-9
    t["moisture_ok"]      = (w_lo - 1e-9) <= t["moisture"] <= (w_hi + 1e-9)
    t["accept"]           = t["density_ok"] and t["moisture_ok"]
    t["density_margin"]   = round(t["dry_density"] - dens_min, 1)
    t["reported_vs_correct"] = round(t["reported_compaction"] - t["compaction_D1557"], 1)
    t["compaction_D698"]  = round(t["dry_density"] / d698_mdd * 100.0, 1)
    t["dev_vs_D698_omc"]  = round(t["moisture"] - d698_omc, 1)

n_fail = sum(1 for t in tests if not t["accept"])
n_dens_fail = sum(1 for t in tests if not t["density_ok"])
n_moist_fail = sum(1 for t in tests if not t["moisture_ok"])

# Hard-constraint assertions: the acceptance state must be internally exact.
for t in tests:
    assert abs(t["compaction_D698"] - t["reported_compaction"]) < 0.06, (t["id"], t["compaction_D698"], t["reported_compaction"])
assert n_dens_fail == 0, "density evaluation changed -- re-derive conclusion"
assert n_moist_fail == 2, n_moist_fail
assert [t["id"] for t in tests if not t["moisture_ok"]] == ["FD-14", "FD-17"]
assert req_tests == 3 and len(tests) == 4, (req_tests, len(tests))   # frequency satisfied
assert abs(dens_min - 121.98) < 1e-9 and abs(dens_min - 122.0) < 0.05
assert (w_lo, w_hi) == (8.2, 11.2)
# "both criteria must be satisfied for each test location" -> lift not acceptable
lift_accepted = (n_fail == 0)
assert lift_accepted is False

state = dict(
    task=dict(register_item="054", area="Block A slab-on-grade structural fill, Lift 6 (El. 748.6)",
              fdr=fdr_no, tested=fdr_tested, issued=fdr_issued,
              record_date="07/20/2026"),
    spec=dict(section="31 20 00", title="Earth Moving", rev=spec_rev, issue=spec_date,
              supersedes=spec_sup, pct_min=pct_min, moist_lo=moist_lo, moist_hi=moist_hi,
              freq_sf=freq_sf, min_tests_lift=min_tests_lift),
    d1557=dict(report=d1557_no, date=d1557_date, source=d1557_src, mdd=d1557_mdd, omc=d1557_omc,
               mdd_95=d1557_95),
    d698=dict(report=d698_no, date=d698_date, source=d698_src, uscs=d698_uscs, mdd=d698_mdd,
              omc=d698_omc, p200=d698_p200, pi=d698_pi),
    field=dict(gauge=fdr_gauge, cal=fdr_cal, probe_in=fdr_probe, reference_method=fdr_refstd,
               area_sf=area, loose_in=loose, lifts=len(lifts), total_thk_ft=round(total_thk, 1),
               req_tests=req_tests, tests_performed=len(tests), lift6=lift6, lifts_all=lifts),
    limits=dict(density_min_pcf=round(dens_min, 2), density_min_pcf_1dp=round(dens_min, 1),
                moisture_lo_pct=w_lo, moisture_hi_pct=w_hi, optimum_pct=omc),
    tests=tests,
    outcome=dict(n=len(tests), density_fail=n_dens_fail, moisture_fail=n_moist_fail,
                 total_fail=n_fail, lift_accepted=lift_accepted,
                 failing=[t["id"] for t in tests if not t["accept"]],
                 passing=[t["id"] for t in tests if t["accept"]]),
)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(state, open(OUT, "w"), indent=2)

print(f"Spec {state['spec']['section']} {state['spec']['rev']} ({state['spec']['issue']}): "
      f">= {pct_min:.0f}% MDD, w {w_lo:.1f}-{w_hi:.1f}%, {freq_sf:.0f} sf/test, min {min_tests_lift}/lift")
print(f"D1557 curve {d1557_no} {d1557_date}: gd,max {d1557_mdd} pcf, wopt {d1557_omc}%  -> min density {dens_min:.2f} pcf")
print(f"D698 curve used in FDR {d698_no} {d698_date}: gd,max {d698_mdd} pcf, wopt {d698_omc}% ({d698_uscs}, {d698_src})")
print(f"Pad {area:,.0f} sf, {len(tests)} tests vs {req_tests} required")
hdr = f"{'ID':6}{'gd pcf':>9}{'w %':>7}{'comp%':>8}{'as rpt':>8}{'dev%':>7}{'dens':>7}{'moist':>7}{'ACCEPT':>8}"
print(hdr); print("-"*len(hdr))
for t in tests:
    print(f"{t['id']:6}{t['dry_density']:9.1f}{t['moisture']:7.1f}{t['compaction_D1557']:8.1f}"
          f"{t['reported_compaction']:8.1f}{t['deviation']:7.1f}{'PASS' if t['density_ok'] else 'FAIL':>7}"
          f"{'PASS' if t['moisture_ok'] else 'FAIL':>7}{'PASS' if t['accept'] else 'FAIL':>8}")
print(f"\nDensity failures {n_dens_fail}; moisture failures {n_moist_fail}; locations failing {n_fail}/4")
print(f"LIFT 6 ACCEPTED = {lift_accepted}  -> DETERMINATION: {'ACCEPTED' if lift_accepted else 'REJECTED'}")
print(f"state written: {OUT}")
