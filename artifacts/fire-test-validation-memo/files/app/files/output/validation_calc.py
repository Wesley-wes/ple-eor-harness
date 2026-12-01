#!/usr/bin/env python3
"""
CFDME-2025-041 Section 7 validation arithmetic — single source of truth.
Reads the companion run CSV and computes every number used in the memo.
Writes validation_state.json. No numbers are typed into the memo by hand.
"""
import json, math, os, re
import pandas as pd

BASE = "/app/files/Projects/CFDME-2025-041_Ocotillo_WUI"
CSV = os.path.join(BASE, "Validation/E119_companion_sim_results.csv")
OUT = "/app/files/output/validation_state.json"

AMBIENT_C = 21.0                 # initial ambient, RBFMT-25-0918 Sec 3.4
SP_RISE_C = 181.0                # single-point criterion, RBFMT Sec 1, Sec 5.2
AV_RISE_C = 139.0                # average criterion, RBFMT Sec 1, Sec 5.1
D_CERT_MIN = 118.0               # RBFMT-25-0918 Sec 5.3 / Sec 6 (TC-6, single point)
D_TEST_AVG_MIN = 163.0           # RBFMT-25-0918 Sec 5.1 / 5.3
D_TEST_MEAN_AT_GOV_RISE_C = 96.0 # RBFMT-25-0918 Sec 5.2 ("approximately 96 degC")
D_CLIENT_MIN = 129.0             # Rennert transmittal 10/09/2025 (NOT admissible)
U_NUM, U_INP, U_EXP = 4.0, 6.0, 5.0   # Validation Procedure rev 2 Sec 4 defaults
PCT = 0.10                       # Validation Procedure rev 2 Sec 5

d = pd.read_csv(CSV, comment="#")
t = d["time_min"].to_numpy(float)
assert len(d) == 181 and t[0] == 0.0 and t[-1] == 180.0
assert abs(d["T_unexposed_max_C"].iloc[0] - AMBIENT_C) < 1e-9
assert abs(d["T_unexposed_avg_C"].iloc[0] - AMBIENT_C) < 1e-9
assert abs(d["T_exposed_C"].iloc[0] - AMBIENT_C) < 1e-9

def crossing(col, threshold_abs):
    """First crossing of an absolute-temperature threshold, linear interpolation
    between the 1-min samples. Returns (exact_min, bracketing_samples)."""
    v = d[col].to_numpy(float)
    for i in range(1, len(t)):
        if v[i] >= threshold_abs:
            f = (threshold_abs - v[i-1]) / (v[i] - v[i-1])
            return t[i-1] + f * (t[i] - t[i-1]), (float(t[i-1]), float(v[i-1]), float(t[i]), float(v[i]))
    raise RuntimeError(f"{col} never reaches {threshold_abs}")

sp_exact, sp_br = crossing("T_unexposed_max_C", AMBIENT_C + SP_RISE_C)
av_exact, av_br = crossing("T_unexposed_avg_C", AMBIENT_C + AV_RISE_C)
naive_sp, naive_sp_br = crossing("T_unexposed_max_C", SP_RISE_C)      # error mode: absolute column vs rise
naive_av, naive_av_br = crossing("T_unexposed_avg_C", AV_RISE_C)

import numpy as _np
mean_at_gov_abs = float(_np.interp(sp_exact, t, d["T_unexposed_avg_C"].to_numpy(float)))
mean_at_gov_rise = mean_at_gov_abs - AMBIENT_C
max_at_gov_rise = SP_RISE_C
excess_run = max_at_gov_rise - mean_at_gov_rise
excess_test = SP_RISE_C - D_TEST_MEAN_AT_GOV_RISE_C

# --- exposure audit against the published ASTM E119 curve -------------------------------------
# ASTM E119 tabulated time-temperature curve (degF at the tabulated times), converted with
# T[C] = (T[F] - 32)/1.8 (Units SOP Sec 3, absolute-temperature conversion).
E119_TABLE_F = [(0, 68), (5, 1000), (10, 1300), (15, 1399), (20, 1462), (30, 1550),
                (45, 1638), (60, 1700), (90, 1806), (120, 1883), (150, 1940), (180, 1985)]
tab_C = {tt: (ff - 32.0) / 1.8 for tt, ff in E119_TABLE_F}
exp_v = d["T_exposed_C"].to_numpy(float)

def _interp(tab, tt):
    ks = sorted(tab)
    if tt <= ks[0]:
        return tab[ks[0]]
    for a, b in zip(ks, ks[1:]):
        if a <= tt <= b:
            return tab[a] + (tab[b] - tab[a]) * (tt - a) / (b - a)
    return tab[ks[-1]]

expo_rows = []
for tt in sorted(tab_C):
    if tt == 0:
        continue
    dev = float(_np.interp(tt, t, exp_v)) - tab_C[tt]
    expo_rows.append({"t_min": tt, "std_C": round(tab_C[tt], 1),
                      "run_C": round(float(_np.interp(tt, t, exp_v)), 1),
                      "dev_C": round(dev, 1), "dev_pct": round(100.0 * dev / tab_C[tt], 1)})
worst = max(expo_rows, key=lambda r: abs(r["dev_C"]))
worst_pos = max(expo_rows, key=lambda r: r["dev_C"])
worst_neg = min(expo_rows, key=lambda r: r["dev_C"])
eq_C = {tt: 20.0 + 345.0 * math.log10(8.0 * tt + 1.0) for tt in sorted(tab_C) if tt > 0}
eq_rows = []
for tt in sorted(eq_C):
    run_C = float(_np.interp(tt, t, exp_v))
    eq_rows.append({"t_min": tt, "std_C": round(eq_C[tt], 1), "run_C": round(run_C, 1),
                    "dev_C": round(run_C - eq_C[tt], 1),
                    "dev_pct": round(100.0 * (run_C - eq_C[tt]) / eq_C[tt], 1)})
eq_worst = max(eq_rows, key=lambda r: abs(r["dev_C"]))

def _rad_gap(t_end):
    num = sum((exp_v[i] + 273.15) ** 4 for i in range(0, t_end + 1))
    den = sum((_interp(tab_C, t[i]) + 273.15) ** 4 for i in range(0, t_end + 1))
    return 100.0 * (num / den - 1.0)

exposure = {
    "table_F": E119_TABLE_F,
    "rows": expo_rows,
    "worst": worst, "worst_pos": worst_pos, "worst_neg": worst_neg,
    "eq_rows": eq_rows, "eq_worst": eq_worst,
    "eq_5": [r for r in eq_rows if r["t_min"] == 5][0],
    "eq_60": [r for r in eq_rows if r["t_min"] == 60][0],
    "rad_gap_to_governance_pct": round(_rad_gap(int(round(sp_exact))), 1),
    "rad_gap_full_pct": round(_rad_gap(180), 1),
    "verified": False,
}

S = float(round(sp_exact))                 # nearest minute
D = D_CERT_MIN
E = S - D
criterion = PCT * D
u_val_exact = math.sqrt(U_NUM**2 + U_INP**2 + U_EXP**2)
u_val = float(round(u_val_exact))          # Procedure Sec 4: reported to whole minutes
S_max_clear = D + criterion
sep_test = D_TEST_AVG_MIN - D_CERT_MIN
sep_run = av_exact - sp_exact
E_client = S - D_CLIENT_MIN
criterion_client = PCT * D_CLIENT_MIN

state = {
    "run": {
        "file": os.path.relpath(CSV, "/app/files"),
        "n_rows": int(len(d)), "t_start_min": float(t[0]), "t_end_min": float(t[-1]),
        "geometry": "OAS-WUI-01_revC",
    },
    "ambient_C": AMBIENT_C,
    "exposure": exposure,
    "criteria": {
        "single_point_rise_C": SP_RISE_C, "single_point_abs_C": AMBIENT_C + SP_RISE_C,
        "average_rise_C": AV_RISE_C, "average_abs_C": AMBIENT_C + AV_RISE_C,
    },
    "crossings": {
        "single_point_exact_min": sp_exact, "single_point_min": int(round(sp_exact)),
        "average_exact_min": av_exact, "average_min": int(round(av_exact)),
        "naive_single_point_min": naive_sp, "naive_average_min": naive_av,
        "governing_criterion": "single-point (earlier of the two)",
    },
    "test": {
        "D_min": D, "single_point_min": D, "average_min": D_TEST_AVG_MIN,
        "mean_at_governance_rise_C": D_TEST_MEAN_AT_GOV_RISE_C,
        "excess_at_governance_C": excess_test, "separation_min": sep_test,
    },
    "run_governance": {
        "mean_rise_at_governance_C": mean_at_gov_rise,
        "mean_rise_at_governance_C_1dp": round(mean_at_gov_rise, 1),
        "excess_at_governance_C": excess_run,
        "excess_at_governance_C_1dp": round(excess_run, 1),
        "separation_exact_min": sep_run, "separation_min": int(round(sep_run)),
        "lag_min": int(round(sp_exact)) - int(D),
    },
    "comparisons": {
        "separation_test_min": sep_test, "separation_run_min": int(round(sep_run)),
        "excess_test_C": excess_test, "excess_run_C": round(excess_run, 1),
        "excess_delta_C": round(excess_run - excess_test, 1),
        "excess_delta_pct": round(100.0 * (excess_run - excess_test) / excess_test, 1),
        "lag_single_point_min": int(round(sp_exact)) - int(D),
        "lag_average_min": int(round(av_exact)) - int(D_TEST_AVG_MIN),
    },
    "rollup": {
        "S_min": S, "D_min": D, "E_min": E, "sign": "positive (over-prediction of endurance)",
        "criterion_min": criterion, "criterion_pct": PCT * 100,
        "u_num_min": U_NUM, "u_inp_min": U_INP, "u_exp_min": U_EXP,
        "u_val_exact_min": round(u_val_exact, 2), "u_val_min": u_val,
        "E_vs_criterion": "%s" % ("MET" if abs(E) <= criterion else "NOT MET"),
        "E_over_criterion_min": round(abs(E) - criterion, 1),
        "E_over_criterion_pct": round(100.0 * (abs(E) - criterion) / criterion, 1),
        "E_vs_uval": "%s" % ("within" if abs(E) <= u_val else "EXCEEDED"),
        "E_over_uval_min": round(abs(E) - u_val, 1),
        "S_max_clear_min": S_max_clear, "S_max_clear_whole_min": int(math.floor(S_max_clear)),
        "S_over_limit_min": round(S - S_max_clear, 1),
    },
    "client_figure": {
        "D_client_min": D_CLIENT_MIN, "E_client_min": E_client,
        "criterion_client_min": criterion_client,
        "passes_criterion": abs(E_client) <= criterion_client,
        "within_uval": abs(E_client) <= u_val,
    },
    "rating": {"certified_h": 1, "certified_min": 60, "next_rung_min": 120,
               "D_short_of_2h_min": 120 - D, "D_client_above_2h_min": D_CLIENT_MIN - 120,
               "authority": "Ironwood Fire Protection Engineering, Marla Kettering, PE, AZ PE #45106"},
}

with open(OUT, "w") as f:
    json.dump(state, f, indent=2)

print(json.dumps(state, indent=2))
print("\nBRACKETS single-point:", sp_br, " average:", av_br)
print("NAIVE (rise/absolute error) single-point:", naive_sp, " average:", naive_av)
