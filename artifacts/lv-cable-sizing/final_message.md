All five deliverables are complete, rebuilt from the single verified `design_state.json`, and validated.

## Deliverable
`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (50,987 B, 5 top-level files):
`wire_schedule.csv` · `E-621_wire_schedule.dxf` · `calc_book.xlsx` · `design_basis.md` · `constraint_register.xlsx`

## Governing criteria verified
- **Codes of record:** NFPA 70‑2023 / IBC‑2024, adopted by UFC 1‑200‑01 (1 Sep 2022 + Change 4, 17 Dec 2024); precedence = most restrictive governs; EDS‑26 Rev 2 and E‑601 Rev A recorded as superseded/non‑governing; Meridian datasheet not basis of design.
- **Ampacity basis:** Cascadia Engineering Data §4 heat‑balance methods (raceway / free‑air tray / Neher–McGrath duct bank) under NFPA 70 Art. 310.15; EDS‑26 §5.2–5.5 corrections, §5.7 EGC rules.
- **Environment:** outdoor 42 °C, roof 46 °C, earth 27.4 °C, soil ρ 0.60 K·m/W (native 0.95 rejected, recorded separately), encasement 0.55, solar 1030 W/m², load factor 1.0, 8 ft termination allowance per end.
- **Voltage drop:** start at T‑1 480Y/277 V secondary lugs, no reset below 1000 V; feeder 3 % / branch 3 % / total 5 % (fire pump 15 % LR / 5 % running).

## Key verified numbers
- 32 circuits, 27 columns; worst own VD 2.98 %, worst cumulative 4.93 % (B‑17); fire pump 1.67 % LR own / 2.71 % cumulative vs 15 %.
- Service entrance SE‑1: 6 × 500 kcmil CU in D1/D2/D5/D6/D9/D10, 348 A/set, EGC 250 kcmil on the 1600 A main device; 1.043 % drop at the device‑rating load (2000 A design current).
- F‑05: 3 × 600 kcmil AL in E1–E3, EGC 500 kcmil by 250.122(B) ratio 9.04 against the 2 AWG AL ampacity‑only size; F‑01/F‑07/F‑10 ampacity‑governed (ratio 1.0).
- Tray CT‑R1: 4 × 4/0 AL, 18 ccc, k_t = 1.90, Σ O.D. 3.468 in ≤ 16.2 in; duct assignment 11 sets (SE‑1 6, F‑10 2, F‑05 3); mutual heating 31.09 K max (SE‑1), 23.53 K (F‑10), 3.63 K (F‑05).
- Standardisation: 3 phase sizes > #1 AWG (4/0, 500, 600 kcmil) ≤ 5; ≤ 6 sets; ≤ 1/0 AWG paralleled.
- **Installed cost $158,698.36** = material $104,019.47 + labour $54,678.89, including the −$6,447.13 campus quantity break on 41,032 ft of conductor (≥ 38,000 ft); ledger Total matches the front sheet exactly.
- Register: 130 rows, one requirement/one clause each; `verify_design.py` → **FAILS: 0**; `check_deliverables` OK on all six paths, no stray processes.