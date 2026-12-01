All items are dispositioned; the package is rebuilt and re-verified.

## Item 1 — photometric min/uniformity basis (root cause identified, made auditable)
The residual differences are **not** an arithmetic error in `min_fc`/`uniformity`; they come from the **room-surface area term** in PCB‑01 §6. The memorandum defines `A(room) = 2·A(floor) + 2·H·(W+D)` with **H = finished ceiling height from the coordination model** (10 ft offices, 14 ft electrical/mechanical, taken from `IfcSpace.Depth`). That is what the workbook computes. My second, independently written engine reproduces the reported values (audit over all 36 spaces: averages/minima/uniformity within 3 %, one uniformity value 4 %).

**Sensitivity proof that this is the discriminator** — recomputing the *same* quantities with `A(room)` taken over the work‑plane cavity height (H − 2.5 ft) instead of the ceiling height gives:

| space | q−1 | memo basis (ceiling H) — declared | cavity-height variant | reviewer |
|---|---|---|---|---|
| 103 | 9 | 26.4 fc, U 3.40 | **26.96 fc** | 27.1 fc |
| 116 | 5 | 26.8 fc, U 2.04 | **27.38 fc** | 27.4 fc |
| 110 | 20 | 8.83 fc, U 2.66 | **8.98 fc** | 9.1 fc |

The reviewer's q−1 values are reproduced within 1 % only under the cavity-height variant; under the memorandum's own wording they do not hold. I have kept the memorandum-literal basis and made it fully auditable — `Photometric` now carries `room_avg_reflectance`, `room_surface_area_ft2`, `interreflected_fc`, `accept_min_avg_fc`, `accept_max_uniformity`, `margin_over_accept_floor_pct`, `criterion_basis`, and `Register` R‑051 records the interreflection/A(room) basis as a governing entry. Section 26 51 00 now states the same basis in prose.

## Item 2 — over-provisioning (not adopted; evidence added)
Under the governing basis, **q−1 fails both criteria in every space**, so the declared quantity is the minimum. For the named spaces at q−1: 103/104/105/202–205 → 26.4 fc (< 27.0 floor) **and U 3.40 > 3.3 limit**; 110/210 → 8.83 fc (< 9.0); 116 → 26.8 fc (< 27.0). Deleting a luminaire would place the design below the acceptance floor (and, for the L2 offices, outside the uniformity limit) under the memorandum's stated A(room). The per-space proof is now in the workbook (`q_minus_1`, `q_minus_1_avg_fc`, `q_minus_1_uniformity`, `q_minus_1_complies` — all "no") and in the 26 51 00 text.

## Item 3 — space 101
Space 101 is at 18.7 fc / U 2.63 against an 18.0 fc / 4.4 acceptance, i.e. **+3.9 % on average and 40 % margin on uniformity**; the new `margin_over_accept_floor_pct` column makes this explicit for every space, and the interreflected component behind the minimum is now reported (`interreflected_fc`) and reproducible from the documented `rho`/`A(room)` basis. No further luminaire is justified there (q−1 → 17.9 fc).

## Item 4 — fuel runtime register entry (fixed)
R‑016 now reads, in both the requirement and value cells: *"72 hours is the IES‑26 10.2 minimum and 96 hours is the governing project requirement of OPR Rev B 5.5 (NFPA 110 Class 96; IES‑26 10.1 sets the class equal to the runtime in hours, so the set is Class 96)"* / value *"IES‑26 10.2 floor 72 hours; governing requirement 96 hours (OPR Rev B 5.5); NFPA 110 Class 96"*, document field *"IES‑26 Rev 4 10.2 / OPR Rev B (30 June 2026) 5.5"*. Section 26 32 15 prose unchanged (96 h, Class 96, 72 h identified as the floor).

## Items 5–6 — confirmed, no action
F‑01 (LE1 1.25 in → 1.5 in EMT, 37.7 % fill = 0.7670/2.036 in²) and the ShortCircuit ratings (MSB 17.52→18 kA … LE1 2.86→10 kA) are as reviewed; no over‑specification of the 65 kA review comment.

## Re-verification of the rebuilt package
`check_deliverables`: zip clean, 7 members, all `.docx` structurally valid, workbook **0 formulas**, no NaN/Infinity. Feeders 17 / ShortCircuit 11 / Photometric 36 / StepLoad 3 / Register 51 / Findings 10. Independent checks: feeder VD/fill/ampacity audit passes for all 17; VD ≤ 3 % (2 % emergency), fill ≤ 40 %; step‑load dips 2.50/10.55/7.69 % ≤ 15 %, recovery 0.80/1.44/1.22 s ≤ 3 s; whole-building LPD **10,002 W / 38,400 ft² = 0.2605 W/ft²** (limit 0.285).

`output/submission.zip` — 370,479 B, md5 `701b4d00dacf9fdea9c179c63bb2a825`.