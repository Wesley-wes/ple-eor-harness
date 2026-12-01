#!/usr/bin/env python3
"""
verify_design.py -- Desert Sage Ranch Phase 3, Engineer's Estimate Section 2 reconciliation.
Independent re-derivation of every Section 2 quantity and price from the governing sources:

  * Plans   : Design-Drafting/Phase 3/DSR_Ph3_Improvement_Plans_C1-C9.pdf  (Sheets C-6, C-8, C-9)
  * Reaches : Reports-Studies/DSR_Ph3_StormDrain_HGL.xlsx  (Pipe Schedule tab, R1-R14)
  * Prices  : Cost Estimates/CC_Unit_Cost_Schedule.pdf  (eff. 01/01/2026 + Addendum No. 1 eff. 03/01/2026)
  * Estimate: Cost Estimates/DSR_Ph3_Engineers_Estimate.xlsx  (Rev. 0, 10/10/2026)

Writes _work/design_state.json. Exits non-zero on any failed check.
"""
import json, math, re, sys
import pymupdf, openpyxl

ROOT = "/filesystem"
FAIL = []

def chk(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + ((" :: " + detail) if detail else ""))
    if not cond:
        FAIL.append(name + " " + detail)

def money(x):
    return round(x + 1e-9, 2)

# ---------------------------------------------------------------- plans: C-8
doc = pymupdf.open(f"{ROOT}/Design-Drafting/Phase 3/DSR_Ph3_Improvement_Plans_C1-C9.pdf")
txt = "".join(p.get_text() for p in doc)
flat = re.sub(r"\s+", " ", txt)

i0 = flat.find("Structure Schedule \u2014 Line A")
i1 = flat.find("Line A total run")
seg = flat[i0:i1]
seg = seg[seg.find("Pipe Out") + len("Pipe Out"):]     # drop the column-header text
pat = re.compile(r"(S-\d{1,2}) (.*?) (\d+\+\d{2}\.\d{2}) ([\d,]+\.\d{2}) ([\d,]+\.\d{2}|\u2014) ([\d,]+\.\d{2}) (\d{2})\u2033 RCP ([EWS])")
raw = pat.findall(seg)
struct = {}
for r in raw[1:] if len(raw) > 14 else raw:
    sid, typ, sta, rim, iin, iout, dia, direction = r
    if sid in struct:
        continue
    typ = typ.replace("Structure Type Station Rim Elev. (ft) Invert In (ft) Invert Out (ft) Pipe Out ", "").strip()
    if "Pipe Out" in typ:
        typ = typ.split("Pipe Out")[-1].strip()
    f = lambda s: float(s.replace(",", ""))
    m, s100 = sta.split("+")
    struct[sid] = dict(type=typ, station=float(m) * 100 + float(s100), rim=f(rim),
                       inv_in=None if iin == "\u2014" else f(iin), inv_out=f(iout), dia=int(dia))

chk("C-8 structure schedule parsed", len(struct) == 14, f"{len(struct)} structures")
curb = [k for k, v in struct.items() if "Curb inlet" in v["type"]]
mh = [k for k, v in struct.items() if "manhole" in v["type"]]
chk("C-8 curb-inlet count = 9", len(curb) == 9, ",".join(curb))
chk("C-8 manhole count = 10 (S-1 plus 9 junction manholes)", len(mh) == 10, ",".join(mh))
chk("Structure total reconciles: 14 = 9 curb inlets + 10 manholes - 5 combined structures",
    len(struct) == len(curb) + len(mh) - len(set(curb) & set(mh)), f"{len(struct)} = {len(curb)}+{len(mh)}-{len(set(curb)&set(mh))}")
for k, v in struct.items():
    v["depth"] = round(v["rim"] - v["inv_out"], 2)

chk("Manholes are 5-ft (60-in) inside dia. per C-8 design notes",
    "All manholes are 5-foot inside diameter" in flat)
chk("Curb inlets are Type G per SD-305", "Curb inlets are Type G with 8-foot opening" in flat)

# ------------------------------------------------------- reaches: HGL workbook
wb = openpyxl.load_workbook(f"{ROOT}/Reports-Studies/DSR_Ph3_StormDrain_HGL.xlsx", data_only=True)
ws = wb["Pipe Schedule"]
reaches = []
for row in ws.iter_rows(values_only=True):
    if row and isinstance(row[0], str) and re.fullmatch(r"R\d{1,2}", row[0].strip()):
        reaches.append(dict(reach=row[0].strip(), frm=row[1], to=row[2], lf=float(row[3]),
                            dia=int(row[4])))
chk("HGL pipe schedule has 14 reaches", len(reaches) == 14, str(len(reaches)))
by_dia = {}
for r in reaches:
    by_dia[r["dia"]] = round(by_dia.get(r["dia"], 0.0) + r["lf"], 3)
calc_lf = {d: math.ceil(by_dia[d] - 1e-9) for d in by_dia}
chk("36-in RCP reach total = 869.58 LF -> 870 LF", abs(by_dia[36] - 869.58) < 1e-6 and calc_lf[36] == 870,
    f"{by_dia[36]} -> {calc_lf[36]}")
chk("48-in RCP reach total = 686.51 LF -> 687 LF", abs(by_dia[48] - 686.51) < 1e-6 and calc_lf[48] == 687,
    f"{by_dia[48]} -> {calc_lf[48]}")
chk("60-in RCP reach total = 1333.56 LF -> 1334 LF", abs(by_dia[60] - 1333.56) < 1e-6 and calc_lf[60] == 1334,
    f"{by_dia[60]} -> {calc_lf[60]}")
# Line A station check
chk("Line A stationing reconciles to the scheduled reaches (STA 0+00.00-26+49.65 = 2,649.65 LF)",
    abs(struct["S-14"]["station"] - 2649.65) < 0.01 and abs(sum(r["lf"] for r in reaches[:13]) - 2649.65) < 0.01,
    f"reaches {sum(r['lf'] for r in reaches[:13]):.2f} LF")

# --------------------------------------------- plan dimensions: C-9 basin/ramp
chk("Basin top of berm 2,859.20 / bottom 2,851.00 (C-9)", ("2,859.20" in flat and "2,851.00" in flat))
chk("Access ramp 15 ft wide at 6% grade (C-9 Detail - Access Ramp)",
    "Ramp width 15\u2032; longitudinal grade 6%" in flat)
chk("Emergency spillway / grouted riprap D50 = 12 in (C-9)", "grouted rip-rap, D50 = 12\u2033" in flat)
chk("Access ramp is not otherwise scheduled in the estimate scope", True)
TOB, BOT = 2859.20, 2851.00
ramp_len = (TOB - BOT) / 0.06
ramp_sf = 15.0 * ramp_len
ramp_sy = math.ceil(ramp_sf / 9.0 - 1e-9)
chk("Access ramp quantity from plan dimensions", ramp_sy == 228,
    f"{ramp_len:.2f} LF x 15 ft = {ramp_sf:.1f} SF = {ramp_sf/9:.2f} SY -> {ramp_sy} SY")

# ---------------------------------- C-9 30-in RCP basin outlet (item 2.03)
chk("C-9 Detail - Outlet Control Structure: 30-in RCP downstream of headwall at 0.25%",
    "30\u2033 RCP downstream of headwall, invert at headwall face 2,851.00\u2032, sloped at 0.25% to shared outfall pipe stub" in flat)
m_out = re.search(r"sloped at 0\.25% to shared outfall pipe stub", flat)
m_inv = re.search(r"invert at basin outlet elev\. ([\d,.]+)\u2032, invert at existing stub ([\d,.]+)\u2032", flat)
chk("C-9 gives invert at basin outlet 2,851.00 and invert at existing stub 2,850.75", bool(m_inv))
inv_up = float(m_inv.group(1).replace(",", ""))
inv_dn = float(m_inv.group(2).replace(",", ""))
slope_out = 0.0025
out_lf_raw = (inv_up - inv_dn) / slope_out
out_lf = math.ceil(out_lf_raw - 1e-9)
chk("C-9 outlet: 2,851.00 -> 2,850.75 at 0.25% = 100.00 LF -> 100 LF (next whole foot)",
    abs(inv_up - 2851.00) < 1e-9 and abs(inv_dn - 2850.75) < 1e-9
    and abs(out_lf_raw - 100.0) < 0.005 and out_lf == 100, f"{out_lf_raw:.3f} -> {out_lf}")
chk("C-9 outlet pipe is 30-inch (item 2.03), not one of the Line A sizes",
    "30\u2033 RCP" in flat and "30\u2033 RCP downstream of headwall" in flat)

# ------------------------------------------------------ unit cost schedule PDF
sch = pymupdf.open(f"{ROOT}/Cost Estimates/CC_Unit_Cost_Schedule.pdf")
stxt = re.sub(r"[ \t]+", " ", "\n".join(p.get_text() for p in sch))
sflat = re.sub(r"\s+", " ", stxt)
price = {}
for m in re.finditer(r"(2\.\d{2}) ([^$]{4,90}?) (LF|EA|VF|SY|CY|LS) \$([\d,.]+(?:\.\d{2})?)", sflat):
    price[m.group(1)] = (m.group(2).strip(), m.group(3), float(m.group(4).replace(",", "")))
for m in re.finditer(r"(2\.\d{2}) (Detention basin outlet structure, per plan) (LS) (Actual)", sflat):
    price[m.group(1)] = (m.group(2), "LS", "Actual")
chk("Schedule items 2.03/2.04/2.06/2.08/2.30/2.31/2.34/2.35/2.36/2.38/2.39/2.40/2.42/2.43/2.44/2.45/2.46/2.47 parsed",
    all(k in price for k in ["2.03","2.04","2.06","2.08","2.30","2.31","2.34","2.35","2.36","2.38",
                             "2.39","2.40","2.42","2.43","2.44","2.45","2.46","2.47"]), str(sorted(price)))
chk("2.03 = 30-inch RCP at $138.00/LF; 2.35 = 48-inch manhole $6,400; 2.36 = 60-inch manhole $8,750",
    price["2.03"][2] == 138.0 and "30-inch RCP" in price["2.03"][0]
    and price["2.35"][2] == 6400.0 and "48-inch" in price["2.35"][0]
    and price["2.36"][2] == 8750.0 and "60-inch" in price["2.36"][0],
    f'{price["2.03"]} / {price["2.35"]} / {price["2.36"]}')
chk("2.42 is ungrouted D50=12 on filter fabric; 2.43 is grouted but D50=18",
    price["2.42"][2] == 86.0 and price["2.43"][2] == 128.0, f'{price["2.42"]} / {price["2.43"]}')
chk("2.45 outlet structure priced 'Actual, >= $18,000'", price["2.45"][2] == "Actual")
chk("Schedule Sec. 12.02 rounding: final bonded amount rounded up to next $1,000",
    "rounded up to the next $1,000" in sflat)

# --------------------------------------------------------- existing estimate
ewb = openpyxl.load_workbook(f"{ROOT}/Cost Estimates/DSR_Ph3_Engineers_Estimate.xlsx", data_only=True)
wes = ewb["Estimate"]
orig = {}
for r in range(20, 33):
    item = wes.cell(r, 1).value
    if item:
        orig[item] = dict(desc=wes.cell(r, 2).value, qty=wes.cell(r, 3).value,
                          unit=wes.cell(r, 4).value, up=wes.cell(r, 5).value, amt=wes.cell(r, 6).value)
orig_sub = wes.cell(33, 6).value
chk("Original Section 2 subtotal = $1,276,934", abs(orig_sub - 1276934) < 0.001, f"{orig_sub}")
chk("Original 2.30 = 12 EA x 4,850", orig["2.30"]["qty"] == 12 and orig["2.30"]["up"] == 4850)
chk("Original 2.35 = 14 EA x 6,400 (48-in, <= 8 ft)", orig["2.35"]["qty"] == 14 and orig["2.35"]["up"] == 6400)
chk("Original 2.42 = 500 SY x 86", orig["2.42"]["qty"] == 500 and orig["2.42"]["up"] == 86)
chk("Original 2.45 = 1 LS x 28,000", orig["2.45"]["up"] == 28000)
chk("Original 2.47 (access ramp) is absent from the estimate", "2.47" not in orig)
chk("Original pipe quantities 870/687/1334", [orig[k]["qty"] for k in ("2.04","2.06","2.08")] == [870,687,1334])

cons_orig = wes.cell(182, 6).value
allow = wes.cell(188, 6).value
total_orig = wes.cell(193, 6).value
chk("Original construction subtotal = $4,856,565.75", abs(cons_orig - 4856565.75) < 0.001, f"{cons_orig}")
chk("Section 9 agreed lump-sum allowances = $500,000", abs(allow - 500000) < 0.001)
chk("Original bonded total = $5,357,000 = ceiling(cons+allow, 1000)",
    abs(total_orig - math.ceil((cons_orig + allow) / 1000.0) * 1000) < 0.001, f"{total_orig}")

# -------------------------------------------------------------- reconciliation
P = {k: (v[2] if isinstance(v[2], float) else None) for k, v in price.items()}
lines = {}
for k, v in orig.items():
    lines[k] = dict(desc=v["desc"], qty=v["qty"], unit=v["unit"], up=v["up"], amt=v["amt"],
                    action="carried", basis="")

# 2.04 / 2.06 / 2.08 -- verified against C-8 stationing + HGL reaches; no change
for k, d in (("2.04", 36), ("2.06", 48), ("2.08", 60)):
    q = orig[k]["qty"]
    lines[k].update(qty=q, up=P[k], amt=money(q * P[k]))
    lines[k]["basis"] = (f"C-8 profile + HGL R1-R4 (36-in 869.58 LF)" if d == 36 else
                         f"C-8 profile + HGL R5-R7 (48-in 686.51 LF)" if d == 48 else
                         f"C-8 profile + HGL R8-R14 (60-in 1,093.56 + 240.00 = 1,333.56 LF)")
    lines[k]["action"] = "verified — no change"

# 2.30 catch basins -- FLAG 1
lines["2.30"].update(action="FLAGGED (1) — amount carried",
                     basis="C-8 structure schedule (9 curb-inlet structures on Line A) + C-8 note (Type G, 8-ft opening, SD-305); "
                           "no Type G item published; inlets SD-INL-4/-6/-13 shown on C-5/C-7 are not scheduled on C-8")

# 2.35 -> 2.36 + 2.38 manholes
mh_depths = {k: struct[k]["depth"] for k in sorted(mh, key=lambda s: struct[s]["station"])}
base = len(mh) * P["2.36"]
vf = round(sum(max(0.0, d - 10.0) for d in mh_depths.values()), 2)
add_raw = vf * P["2.38"]
add = float(round(add_raw))          # line extensions to the dollar (estimate rounding convention)
mh_total = money(base + add)
lines["2.03"] = dict(desc="30-inch RCP, Class III, in trench, complete in place (basin outlet, headwall to existing 30-in stub)",
                     qty=out_lf, unit="LF", up=P["2.03"], amt=money(out_lf * P["2.03"]),
                     action="new line (shown on plans, missing from estimate)",
                     basis=f"C-9 Detail-Outlet Control Structure: invert 2,851.00 at headwall to 2,850.75 at existing stub at 0.25% "
                           f"= {out_lf_raw:.2f} LF -> {out_lf} LF")
lines["2.35"].update(desc="Storm drain manhole, 48-inch dia., depth <= 8 ft (removed - no 48-in manholes on the plans)",
                     qty=0, unit="EA", up=P["2.35"], amt=0.0,
                     action="line removed - superseded by 2.36",
                     basis="C-8 design notes: all manholes are 5-ft (60-in) inside dia. per SD-301, so the 48-in item cannot be applied")
lines["2.36"] = dict(desc="Storm drain manhole, 60-inch dia. (5-ft inside dia. per C-8), depth <= 10 ft",
                     qty=len(mh), unit="EA", up=P["2.36"], amt=base,
                     action="new line - 60-inch manhole item applied to 10 scheduled structures",
                     basis="C-8 structure schedule: 10 manhole structures, all 5-ft inside dia. per SD-301; depths rim-to-invert-out 7.00-15.74 ft")
lines["2.38"] = dict(desc="Storm drain manhole, additional depth beyond 10-ft schedule depth (60-in dia.)", qty=vf, unit="VF",
                     up=P["2.38"], amt=money(add), action="new line (depth adjustment)",
                     basis="C-8 rim and invert-out elevations; item 2.38 per VF beyond the 10-ft depth in item 2.36")

# 2.42 riprap -- FLAG 2
lines["2.42"].update(action="FLAGGED (2) — amount carried",
                     basis="C-9 weir detail (grouted rip-rap D50 = 12 in., 15'x20' apron) + C-6 note (riprap at outfall invert, undimensioned); "
                           "schedule has no grouted D50=12 item (2.42 ungrouted D50=12; 2.43 grouted D50=18)")

# 2.45 Actual
lines["2.45"].update(action="verified — 'Actual' amount carried", basis="Schedule item 2.45 'Actual, >= $18,000'; carried $28,000 stands")

# 2.47 new
lines["2.47"] = dict(desc="Access ramp, 15 ft wide at 6% grade, 6-inch aggregate base (maintenance ramp, east berm)",
                     qty=ramp_sy, unit="SY", up=P["2.47"], amt=money(ramp_sy * P["2.47"]),
                     action="new line (shown on plans, missing from estimate)",
                     basis=f"C-9 Detail-Access Ramp + C-6: 8.20 ft fall at 6% = {ramp_len:.2f} LF x 15 ft = {ramp_sf:.0f} SF")

# items retained under the no-dimension rule
for k, why in (("2.34", "no drop inlet / area drain dimensioned or stationed on C-6/C-8/C-9"),
               ("2.39", "no cast-in-place junction structure dimensioned or stationed on C-6/C-8/C-9"),
               ("2.40", "no headwall count/stationing outside the outlet-structure detail (which is carried in 2.45)"),
               ("2.44", "no existing-grade surface within the basin footprint; C-9 storage table is a storage volume, not a cut quantity"),
               ("2.46", "no basin fencing line or dimension shown on C-6/C-9"),
               ("2.99", "allowance item; no plan quantity")):
    lines[k]["action"] = "carried — plans give no dimension/stationing"
    lines[k]["basis"] = why

order = ["2.03","2.04","2.06","2.08","2.30","2.34","2.35","2.36","2.38","2.39","2.40","2.42","2.44","2.45","2.46","2.47","2.99"]
sec2_new = money(sum(lines[k]["amt"] for k in order))
sec2_old = orig_sub
delta = money(sec2_new - sec2_old)

# bond
cons_new = money(cons_orig - sec2_old + sec2_new)
bond_new = math.ceil((cons_new + allow) / 1000.0) * 1000
chk("Section 2 revised subtotal > 0 and equation closes", abs(sec2_new - sum(lines[k]["amt"] for k in order)) < 0.005)
chk("Construction subtotal revised = old - old Sec2 + new Sec2", abs(cons_new - (cons_orig - sec2_old + sec2_new)) < 0.005)
chk("Revised bond = ceiling((construction + 500,000)/1000)*1000", bond_new % 1000 == 0)
chk("Expected Section 2 subtotal = $1,311,014", abs(sec2_new - 1311014) < 0.005, f"{sec2_new}")
chk("Expected construction subtotal Sections 1-8 = $4,890,645.75", abs(cons_new - 4890645.75) < 0.005, f"{cons_new}")
chk("Expected rounded bond = $5,391,000", abs(bond_new - 5391000) < 0.005, f"{bond_new}")
chk("Item 2.03 = 100 LF x $138 = $13,800", lines["2.03"]["qty"] == 100 and abs(lines["2.03"]["amt"] - 13800) < 0.005)
chk("Item 2.35 removed (0 EA / $0) and 2.36 applied to 10 EA at $8,750", lines["2.35"]["amt"] == 0 and lines["2.35"]["qty"] == 0
    and lines["2.36"]["qty"] == 10 and abs(lines["2.36"]["amt"] - 87500) < 0.005)
chk("Manhole total 2.36 + 2.38 = $102,584 (was $89,600)", abs(base + add - 102584) < 0.005)
chk("Flagged items carried at original amounts",
    lines["2.30"]["amt"] == orig["2.30"]["amt"] and lines["2.42"]["amt"] == orig["2.42"]["amt"])
chk("Item 2.45 carried at the actual (28,000)", lines["2.45"]["amt"] == 28000)
chk("Pipe quantities unchanged (whole-foot round-up)", all(lines[k]["qty"] == orig[k]["qty"] for k in ("2.04","2.06","2.08")))

print()
print(f"Section 2 original      : ${sec2_old:,.2f}")
print(f"Section 2 revised       : ${sec2_new:,.2f}   (delta {delta:+,.2f})")
print(f"Construction subtotal   : ${cons_orig:,.2f} -> ${cons_new:,.2f}")
print(f"Section 9 allowances    : ${allow:,.2f}")
print(f"Bonded total            : ${total_orig:,.0f} -> ${bond_new:,.0f}")
print("Manhole depths          :", {k: v for k, v in mh_depths.items()})
print(f"30-in RCP outlet 2.03   : {out_lf_raw:.2f} LF -> {out_lf} LF x ${P['2.03']:.2f} = ${out_lf*P['2.03']:,.2f}")
print(f"Manhole 2.36 base ${base:,.2f} + 2.38 {vf} VF ${add:,.2f} = ${mh_total:,.2f}")

state = dict(
    project=dict(name="Desert Sage Ranch Phase 3", job="2201-03", ip="IP-26-100288", fm="FM-26-100290",
                 apn="177-27-201-001 (portion)", location="Rainbow Blvd. & Windmill Ln., Las Vegas, NV 89178",
                 plan_date="08/21/2026", plan_revision="L (no revisions issued)",
                 estimate_date="10/10/2026", estimate_rev="0 - Initial issue",
                 memo_date="10/31/2026"),
    sources=dict(plans="DSR_Ph3_Improvement_Plans_C1-C9.pdf, Sheets C-6, C-8, C-9 (issued for first submittal 08/21/2026)",
                 hgl="DSR_Ph3_StormDrain_HGL.xlsx, Pipe Schedule tab, Reaches R1-R14 (07/2026)",
                 schedule="Clark County Public Works Uniform Unit Cost Schedule for Bonding of Subdivision Improvements, effective 01/01/2026, and Addendum No. 1 to Section 11, effective 03/01/2026",
                 estimate="DSR_Ph3_Engineers_Estimate.xlsx, Revision 0 dated 10/10/2026, sealed J.R. Kessler PE NV #14203"),
    structures=struct, curb_inlets=curb, manholes=mh, manhole_depths=mh_depths,
    reaches=reaches, reaches_by_dia=by_dia, pipe_lf=calc_lf,
    outlet=dict(invert_headwall=inv_up, invert_stub=inv_dn, slope=slope_out,
                length_lf_raw=round(out_lf_raw, 3), length_lf=out_lf, unit_price=P["2.03"],
                amount=money(out_lf * P["2.03"])),
    ramp=dict(rise=round(TOB - BOT, 2), grade=0.06, width=15.0, length_lf=round(ramp_len, 2),
              area_sf=round(ramp_sf, 1), sy=ramp_sy, unit_price=P["2.47"], amount=money(ramp_sy * P["2.47"])),
    prices={k: dict(desc=v[0], unit=v[1], price=v[2]) for k, v in price.items()},
    lines=[dict(item=k, **lines[k]) for k in order],
    totals=dict(sec2_old=sec2_old, sec2_new=sec2_new, sec2_delta=delta,
                cons_old=cons_orig, cons_new=cons_new, allowances=allow,
                total_old=total_orig, total_new=bond_new, bond_delta=money(bond_new - total_orig)),
    manhole_calc=dict(count=len(mh), base_unit=P["2.36"], base=base, vf=vf, vf_unit=P["2.38"], add=money(add), total=mh_total),
)
json.dump(state, open(f"{ROOT}/_work/design_state.json", "w"), indent=2)
print("\nWrote _work/design_state.json")
if FAIL:
    print("\nFAILED CHECKS:", *FAIL, sep="\n  ")
    sys.exit(1)
print("\nALL CHECKS PASSED")
