#!/usr/bin/env python3
"""Independent verification of the Section 7 validation memo and its arithmetic.
Re-derives every quantity from the source CSV (own interpolation, no import of
validation_calc.py), then checks the Word document against the derived values and
against the governing constraints. Exit code 0 = all checks pass."""
import math, sys, os
import numpy as np, pandas as pd
from docx import Document

CSV = "/app/files/Projects/CFDME-2025-041_Ocotillo_WUI/Validation/E119_companion_sim_results.csv"
DOCX = "/app/files/output/CFDME-2025-041_Validation_Memo_E119_Section7.docx"
fails, checks = [], 0

def chk(cond, msg):
    global checks
    checks += 1
    if not cond: fails.append(msg)

# ---- independent arithmetic -------------------------------------------------
d = pd.read_csv(CSV, comment="#")
t = d.time_min.to_numpy(float); amb = d.T_unexposed_avg_C.to_numpy(float)[0]
sp = d.T_unexposed_max_C.to_numpy(float); av = d.T_unexposed_avg_C.to_numpy(float)
def cross(v, thr):
    for i in range(1, len(v)):
        if v[i] >= thr:
            return t[i-1] + (thr - v[i-1]) / (v[i] - v[i-1]) * (t[i] - t[i-1])
    raise SystemExit("no crossing")
sp_t = cross(sp, amb + 181.0); av_t = cross(av, amb + 139.0)
S = round(sp_t); D = 118.0; E = S - D; crit = 0.10 * D
u = math.sqrt(4**2 + 6**2 + 5**2); uv = round(u); smax = D + crit
mean_gov = float(np.interp(sp_t, t, av)) - amb
chk(round(av_t) == 176, "average crossing != 176 min")
chk(S == 131, "single-point crossing != 131 min")
chk(abs(sp_t - 130.94) < 0.02, "single-point exact crossing changed")
chk(abs(E - 13.0) < 1e-9, "E != +13 min")
chk(abs(crit - 11.8) < 1e-9, "criterion != 11.8 min")
chk(abs(u - 8.77496) < 1e-4 and uv == 9, "u_val RSS != 8.77 -> 9 min")
chk(abs(smax - 129.8) < 1e-9, "largest clearing prediction != 129.8 min")
chk(abs((av_t - sp_t) - 45.16) < 0.05 and round(av_t - sp_t) == 45, "run separation != 45 min")
chk(abs(mean_gov - 89.83) < 0.05, "run mean-at-governance changed")
chk(abs((181.0 - mean_gov) - 91.17) < 0.05, "run governance excess != 91.2 C")
chk(abs((181.0 - 96.0) - 85.0) < 1e-9, "test governance excess != 85 C")
chk(S > D + crit and abs(E) > crit and abs(E) > uv, "constraint outcome inconsistent: must fail both tests")
chk(abs(abs(E) - crit - 1.2) < 1e-6 and abs(abs(E) - uv - 4.0) < 1e-6, "failure margins changed")

# ---- exposure audit against the published ASTM E119 tabulated curve ----------
E119_F = [(0, 68), (5, 1000), (10, 1300), (15, 1399), (20, 1462), (30, 1550),
          (45, 1638), (60, 1700), (90, 1806), (120, 1883), (150, 1940), (180, 1985)]
tab = {tt: (ff - 32) / 1.8 for tt, ff in E119_F}
ex = d.T_exposed_C.to_numpy(float)
def ex_at(tt): return float(np.interp(tt, t, ex))
d5, d10, d60, d180 = ex_at(5) - tab[5], ex_at(10) - tab[10], ex_at(60) - tab[60], ex_at(180) - tab[180]
chk(abs(d5 - 31.72) < 0.05 and round(100 * d5 / tab[5], 1) == 5.9, "5-min exposure deviation changed")
chk(abs(d10 + 23.14) < 0.05 and round(100 * d10 / tab[10], 1) == -3.3, "10-min exposure deviation changed")
chk(abs(d60 + 2.07) < 0.05, "60-min exposure deviation changed")
chk(abs(d180 + 19.9) < 0.05, "180-min exposure deviation changed")
def interp_tab(tt):
    ks = sorted(tab)
    for a, b in zip(ks, ks[1:]):
        if a <= tt <= b: return tab[a] + (tab[b] - tab[a]) * (tt - a) / (b - a)
    return tab[ks[-1]]
rad_gov = 100 * (sum((ex[i] + 273.15) ** 4 for i in range(0, int(round(sp_t)) + 1)) /
                 sum((interp_tab(t[i]) + 273.15) ** 4 for i in range(0, int(round(sp_t)) + 1)) - 1)
chk(round(rad_gov, 1) == -2.8, f"radiative gap to governance changed: {rad_gov:.2f}%")
chk(max(abs(ex_at(tt) - tab[tt]) for tt in tab if tt > 0) > 0.02 * tab[5], "exposure deviation below the audit threshold")

# ---- document presence ------------------------------------------------------
chk(os.path.exists(DOCX) and os.path.getsize(DOCX) > 20000, "docx missing/too small")
doc = Document(DOCX)
texts = [p.text for p in doc.paragraphs]
for tb in doc.tables:
    for row in tb.rows:
        for c in row.cells:
            texts.append(c.text)
full = "\n".join(texts)
required = [
    "131 min", "118 min", "+13 min", "11.8 min", "±9 min", "129.8 min", "45 min",
    "85 °C", "91.2 °C", "6.2 °C", "10% of D", "S = S − D".replace("S = S", "E = S"),
    "CFD thermal analysis only. Fire-resistance rating certified separately by others.",
    "IWFPE-CERT-25-0374", "RBFMT-25-0918", "item 6", "OAS-WUI-01_revC", "revD",
    "181 °C", "139 °C", "163 min", "176 min", "202.0 °C", "160.0 °C",
    "Ironwood", "Marla Kettering", "AZ PE #45106", "1.4 W/(m·K)", "2200 kg/m³", "900 J/(kg·K)",
    "resolved model error", "documented finding", "ASTM E2707", "Wildfire", "wildfire",
    "+31.7", "+5.9", "2.8 %", "both faces, not just the ambient side", "Table 3.1",
    "not verified on the file server", "surface temperature",
]
for s in required:
    chk(s in full, f"missing required text: {s!r}")
forbidden = ["S = 118 min", "D = 129 min is adopted", "D = 129.0 min is adopted", "the simulation is validated",
             "+1.1 \u00b0C", "568.5", "923.6", "confirmed to within", "reproduces the ASTM E119"]
for s in forbidden:
    chk(s not in full, f"forbidden statement present: {s!r}")

# ---- table caption numbering -------------------------------------------------
import re as _re
caps = _re.findall(r"Table (\d+\.\d+) \u2014", full)
dups = sorted({c for c in caps if caps.count(c) > 1})
chk(len(dups) == 0, f"duplicate table numbers: {dups}")
chk("Table 3.1" in full and "Table 3.2" in full, "Section 3 tables not numbered 3.1/3.2")

# ---- structural checks ------------------------------------------------------
chk(len(doc.tables) >= 12, "expected at least 12 tables")
for ti, tb in enumerate(doc.tables):
    w = sum((c.width.inches if c.width else 0) for c in tb.rows[0].cells)
    if w: chk(w <= 6.55, f"table {ti} width {w:.2f} in exceeds text width")
# every H1 numbered
h1 = [p.text for p in doc.paragraphs if p.style.name == "Heading 1"]
nums = [h.split(".")[0] for h in h1 if h[:2].strip().rstrip(".").isdigit()]
chk(len(h1) >= 14, f"expected 13 sections + appendices, found {len(h1)} headings")
# units on key numbers in the rollup table
roll = None
for tb in doc.tables:
    if tb.rows[0].cells[0].text.strip() == "Quantity":
        roll = tb; break
chk(roll is not None, "rollup table not found")
if roll:
    vals = {r.cells[0].text.strip(): [c.text.strip() for c in r.cells] for r in roll.rows[1:]}
    chk("131 min" in vals.get("Simulation prediction", ["", "", ""])[2], "S cell not 131 min")
    chk("118 min" in vals.get("Experimental value", ["", "", ""])[2], "D cell not 118 min")
    chk("+13 min" in vals.get("Model error", ["", "", ""])[2], "E cell not +13 min")
    chk("11.8 min" in vals.get("Acceptance criterion", ["", "", ""])[2], "criterion cell not 11.8 min")
    chk("±9 min" in vals.get("Validation uncertainty", ["", "", ""])[2], "u_val cell not ±9 min")
    chk("129.8 min" in vals.get("Largest prediction that clears the criterion", ["", "", ""])[2], "smax cell not 129.8 min")

print(f"checks run: {checks}; failures: {len(fails)}")
for f in fails: print("FAIL:", f)
sys.exit(1 if fails else 0)
