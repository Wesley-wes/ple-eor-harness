All five deliverables are written, cross-checked against each other, and zipped flat at the graded path.

## Deliverable
`/filesystem/final_batch4__structural_task6_seismic_diaphragm_shear__blind/output/submission.zip` — 5 flat entries, byte-identical to the loose copies in `output/`:
`design_record.json` · `diaphragm_plan.dxf` · `seismic_calculations.xlsx` · `constraint_register.xlsx` · `design_basis.md`

## Governing criteria applied
- **SDC-02 Rev 2** (2026-08-14): codes, RC III, hazard, Ω₀ = 2.0 for collectors, diaphragm method, k_a, drift limit, cases S01–S12, LRFD, envelope, budget cap.
- **DAP-2 Rev 1**: protocol governs analysis — Stage B membrane model (A′ = 1740 kip/in, ν = 0, 10 ft mesh), 12-case × {flexible, rigid, semi-rigid} envelope (§6.3), 100/30 combination (§6.4), A_x from rigid-model wall-line displacements (§5 / ASCE 7-22 §12.8.4.3).
- **BDS-2026 Rev 6 Table 4** (φ = 0.60), **RPC Rev 3** (φ = 0.75), **PROC-114 Rev 2** rates and $395,000 cap, **OBD Rev 4**, **RFI-041 (CLOSED — as-built governs)**, **T-2026-118** (A-101 Rev 3 current), **GEO-2026-071** (Site Class D), erection log / shop tickets (81 panels), AISC 360-22 §D2/§E3 member checks. Superseded A-101 Rev 1, Building A summary, wind memo, Parcel 4B geotech and the 2019/RC-II USGS sets are excluded and are not cited.

## Verified key numbers
| quantity | value |
|---|---|
| S_DS / S_D1, R, I_e | 0.44 g / 0.24 g, 4.0, 1.25 (RC III, SDC D) |
| Effective weight W | **2270.5 kip** (future 2286.5) |
| Base shear V = C_s·W, C_s | **312.2 kip**, C_s = **0.1375** |
| Diaphragm force F_px | **198.9 kip E-W** (w_px 829 plf) / **227.2 kip N-S** (w_px 1262 plf) |
| Zone design shear (envelope, DAP-2) | 667 plf E-W (Z1) / **951 plf N-S (Z1)**; max deck D/C 0.91 |
| Deck assignment | Z1 P5 · Z2/Z3/Z10/Z11 P3 · Z4/Z5/Z8/Z9/Z12 P4 · Z6/Z7 P2 |
| Wall-line force F_x (envelope, 12 cases) | **157.2 kip** on each of S, N, W, E |
| Wall anchorage | k_a = 2.0 (capped) → F_p = **755 plf**; WA1 @ 8 ft = 881 plf, D/C 0.86 |
| Building drift vs 4.0 in | 0.67 in (E-W) / 2.90 in (N-S) |
| Chord/collector max D/C (Ω₀ = 2.0) | 0.56 (CH-S, C2) / 0.60 (C1 drags) |
| Installed cost vs cap | **$356,357 vs $395,000** — margin $38,643 (9.8 %) |

Register: 70 requirement rows (document / clause / value / items bound / hard-soft), above the 60 % coverage threshold, with no superseded, wrong-building or wrong-load-case citations. Design basis records each document conflict and the reading taken, the governing check on every wall line, the rejected alternatives with their cost deltas, and the cost build-up.