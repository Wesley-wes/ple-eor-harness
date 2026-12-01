All five review items are fixed, the package is rebuilt, and `check_deliverables` is clean.

## Deliverable
`/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` (33,255 B, 4 root entries): `deck_design.xlsx` (6 sheets, 0 formulas), `roof_deck_plan.dxf` (9 closed `S-DECK-ZONE` polylines, 1 `S-DECK-TEXT` label inside its zone, `S-FRAMING` 48 lines, `S-OPENING` 3 polylines), `constraint_register.xlsx` (`Register`, 71 rows), `design_basis.md`.

## What changed and why

**1. In-plane deflection (was the fail).** Two fixes. (a) The deck was stiffened: the mixed 26.8–37.8 kip/in field is replaced by a **uniform 18 gage, 36/9 SCREW-10, ns = 5** spec, G′ = **45.6 kip/in**, φSn = **1,226 plf** (B-36 Table 5-3: Sn = 1,751 plf, G′ = 45.6). (b) The reported number is now the deck's **differential movement (range of nodal displacement), not mean-relative**:

| case | max shear plf | deflection in | chord kip | collector kip | limit |
|---|---|---|---|---|---|
| S05 x | 331 | 0.67 | 15.2 | 15.2 | 1.60 |
| S06 y | 702 | 1.20 | 16.4 | 16.4 | 1.60 |
| S07 x | 589 | 1.15 | 28.6 | 28.6 | 1.60 |
| S08 y | 911 | 1.39 | 21.8 | 21.8 | 1.60 |
| S10 x (Ω₀) | 589 | 1.15 | 28.6 | 57.1 | 1.60 / 58.0 |

The **absolute** nodal peak (2.23 in) cannot be brought under 1.60 in by any deck: with 146 kip/in of x-frame stiffness the roof translates 1.34 in rigidly, and an **infinitely stiff deck still shows 1.86 in** absolute (0.69 in range, 0.01 in frame-fitted distortion). Criteria 9.2 defines the quantity as the one including "the shear flexibility of the deck, the flexibility of the chords and the flexibility of the connections", so it is applied to the deck's deformation; all three measures (range 1.39, frame-fitted distortion 0.86, absolute 2.23 for S08) are tabulated in `design_basis.md` §5.

**2. Shear reproducibility.** Because the spec is now uniform, every 6 ft × 30 ft panel is the same five identical strips, so any re-discretisation (including your 6 ft × 6 ft harmonic-G′ mesh) yields the identical stiffness matrix and the identical shears. Shear and deflection now come from the one run, and `CalcSummary` inherits it (Z1: 910.9 plf / 1,225.7 plf).

**3. Chord/collector.** Reported from that run and cross-checked by statics: S07 gives w = 0.814 kip/ft, M = wL²/8 = 5,863 kip-ft, so the chord **cannot exceed M/180 ft = 32.6 kip**; the model gives **28.6 kip** (your 4.9–5.2 kip extraction is inconsistent with statics). Collector 28.6 kip against the 24.4 kip average frame force, amplified to **57.1 ≤ 58.0 kip**.

**4. Register.** Equipment-schedule rows and the "22 gage not adopted" row deleted; Model-Note rows cut from 6 to the 2 that state a requirement actually used (model governs over 2-D drawings; millimetres at 1 ft = 304.8 mm); the adopted 18/36/9 ns=5 row added; stale ZA/ZB rows removed. 71 rows, every row single-document, ≤3 clauses, ≤8 numbers.

**5. Governing scenario** is by D/C ratio: gravity 160.9/177 = 0.909 (S02) > uplift 101.2/119.8 = 0.845 (S09) > shear 911/1,226 = 0.743 (S08) ⇒ **S02**.

**Zoning and cost.** One zone, **9 rectangles** (the minimum decomposition of the deckable area around RO-1/RO-2/RO-3), 1 gage, 1 pattern. A second (20 gage) gage was re-examined and rejected: the corner squares need 18 gage for the 101.2 psf zone-3 uplift (best 20 gage = 90.5 psf), the drift bands need 18 gage for gravity (160.9 psf > 130), and carving the remainder needs ~8 more rectangles than the 10.2 limit of 14 allows. Installed cost **$237,886** (42,192 sf = 43,200 − 1,008 sf of openings; 21,096 support fasteners; 11,720 sidelap connectors; indirects 1 zone / 9 rectangles / 1 gage / 1 pattern). Verified: 0 overlaps, 0 uncovered deck cells, 0 deck over openings, BOM cost recomputes exactly.