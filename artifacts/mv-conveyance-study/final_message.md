All defects fixed, workbook and report regenerated from one source of truth, and the package re-verified.

## Fixes applied

**1 & 2 — Area cost factor / 16 % basis error.** `Markups!B9` is now `1.00`; the roll-up in `build_deliverables` no longer multiplies by an ACF. Register `R-31` and Finding `F-12` were rewritten around the verbatim UFS 3-701-01 Ch. 4 rule (“Do not use the MILCON ACFs to modify detailed quantity take-offs…”) and RFP §3.1/§3.6, recording 1.16 as informational only. Every alternative and item now equals the review’s independent recompute:

| Item | Total project cost (new) | Review recompute | Δ |
|---|---|---|---|
| C01 | 327,356.63 (359.73 $/LF) | 326,446 | +0.28 % |
| C02 | 384,915.39 (328.43) | 383,857 | +0.28 % |
| C03 | 111,587.27 (234.43) | 111,408 | +0.16 % |
| C04 | 339,132.70 (252.71) | 338,191 | +0.28 % |
| C05 | 208,705.55 (521.76) | 208,707 | −0.00 % |
| C06 | 406,806.19 (208.35) | 405,169 | +0.40 % |
| C07 | 213,073.66 (320.89) | 212,619 | +0.21 % |

**3 — Manhole / cover basis.** Paved CE runs (C01, C02, C04, C06, C07) now carry the 24 in pavement cover of UFGS 33 71 02 3.7.9 (C03 stays 18 in off-pavement with its 24 in reinforced crossing). C01 `EX-MACH` = 553.45 BCY = 296.5 CY trench + 2 × 128.5 CY prismoidal, sloped 1:1 manholes, i.e. identical per-manhole basis to C03; Register `R-36` records the 128.5 CY/MH derivation (8 ft deep, 11.33 × 13.33 ft bottom, 27.33 × 29.33 ft at grade).

**4 — Dewatering.** 25 LF per manhole is now priced in every ductbank alternative: C01 50, C02 50, C03 25, C04 100, C06 100, C07 50 LF; `F-07` rewritten to match what is actually priced.

**5 — Register R-08.** Now states that no segment or structure is shared, that C01 (bus A) and C02 (bus B) are separate runs ≥ 20 ft apart, and that 1/k = 1.0 — consistent with the blank `shared_with` column.

**6 — Citations.** R-33 → PCSFA-IEDS Rev 3 **para 5.3**; R-20 → **UFGS 33 71 02 para 3.7.9** (18 in off-pavement / 24 in under pavement) with UFC 3-550-01 3-11.2.1 for encasement.

**7 — Report vs sheet.** Sections 6 and 7 are now generated from the workbook: max tension **1,583 lb** (C03/P02), max sidewall **68.9 lb/ft**, max fill **31.68 %**, max jam ratio 3.786 (the 3.077 sleeve case documented).

**8 — Spacers.** Quantity now follows ducts × (floor(L/5)+1) over the alternative: C03 = **192 EA** (was 200).

## Final verification
`verify_design.py`: **PASS** — quantities (incl. SPACER), ampacity for all 7 circuits, all 23 pulls within limits, and the 34-row roll-up reconcile to the cent. `check_deliverables`: zip 78,096 B, 2 root entries (`conveyance_study.xlsx` 11 sheets / 553 live formulas with cached values, `conveyance_study_report.md` 591 lines), CRCs match the working copies.

Graded path: `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`