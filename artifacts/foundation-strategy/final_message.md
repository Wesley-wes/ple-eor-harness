Both residual items are now closed with independent, machine-produced evidence; the rebuilt archive (36,572 B, 6 root-level files) passes `check_deliverables` on every member.

## 1. Governing constraint at CR‑P3 / CR‑P5 — the 3‑in‑step test was executed, not asserted

I wrote and ran `/work/verify_step.py`, which uses the sizing engine itself: for the **binding foundation of each pad** it takes one 3‑in step off the plan width, **re-derives the shear thickness at the smaller width**, holds the designed pier count/depth, and re‑runs bearing, total settlement and angular distortion. (The same script also independently reproduces the reported settlements — 0.615 / 0.686 / 0.653 / 0.547 / 0.486 / 0.615 in vs the reported values to 0.001 in, confirming the settlement procedure.)

| Pad | Binding ftg | B → B−3 (in) | q/q_a at B | q/q_a at B−3 | Violated by the step |
|---|---|---|---|---|---|
| CR‑P1 | F2 | 186 → 183 | 0.984 | **1.017** | BEARING |
| CR‑P2 | W1 | 186 → 183 | 0.984 | **1.003** | BEARING |
| CR‑P3 | F1 | 111 → 108 | 0.981 | **1.045** | BEARING |
| CR‑P4 | F1 | 99 → 96 | 0.995 | **1.064** | BEARING |
| CR‑P5 | F1 | 84 → 81 | 0.970 | **1.053** | BEARING |
| CR‑P6 | W1 | 180 → 177 | 0.991 | **1.011** | BEARING |

So `BEARING` is selected on **both** limbs of the acceptance rule at every pad, CR‑P3 and CR‑P5 included — the pad‑level value no longer rests on the "somewhere on the pad" limb alone. This full table and the method statement are now in `design_basis.md` §10, next to the per‑pad utilisation table (the F2 figure you cite, 0.686, is a non‑binding foundation; F1 at 0.981 is the pad's binding unit).

## 2. Register precision — every clause string‑matched against the source files

I wrote and ran `/work/verify_register.py`, which extracts every cited document to text and matches each row's paragraph / table / equation / section / RFI / amendment token. Result: **0 unmatched clause tokens across the 62 live citations.** Four real mis‑citations were found and corrected:

- **R‑31** "Chapter 4 / Section 1905" → **"Section 1905 – Modifications to ACI 318 (IBC Chapter 19 adoption)"** — verified in UFC 3‑301‑01 as §6‑4.3.
- **R‑15** "Eq. 4‑1" → **"Chapter 4, Equation 4‑1 with Table 4‑1"** — matches EM 1110‑1‑1905 verbatim ("general bearing capacity Equation … (4‑1)").
- **R‑12** → **"para 5‑3.1.2, Equation 5‑15 with Equation 5‑14"** — both verified on UFC 3‑220‑20 p. 288/279.
- **R‑01 / R‑22** → now cite the AHJ letter in its own heading form **"AMENDMENT 4 – geotechnical report"** / **"AMENDMENT 3 – frost protection of shallow foundations"**.

Also confirmed positively: R‑30's authority trace (load‑combination memo §3 → EM 1110‑2‑2502 limit equilibrium), the R‑44/44A/44B/45 mapping (GEC 13 **Eq. 5‑12** top‑of‑pier stress, **Eq. 5‑11** two‑layer total, **§4.2.3.1**, **Eq. 5‑13** upper zone, **Eq. 5‑14** lower zone — all present in the GEC 13 text), the Kettleridge section numbers 2/3/4/5, the civil record sections 2/3, GDR sections 2/4/7, LCM sections 2/3, bid‑schedule sheets `unit_prices`/`notes` and lab sheets `lab_results`/`notes`. The register stands at **70 data rows** (≤96 read), 62 live + 8 neutral set‑asides.

## Unchanged, re‑verified numbers
Campus **$516,151.47** (2 rigs × 2 pads, 4 pads improved: CR‑P1, CR‑P2, CR‑P4, CR‑P6); 42 in frost depth from AFI **556 °F·days** (1981‑2010; 416 set aside); FS 3.5/3.5/3.5/3.0/2.5/3.5; settlements 0.49–0.72 in < 1 in; AD ≤ 0.49 of 1/500; R_a 0.33–0.395; q_g ≤ 12.9 ksf < 18 ksf; W1 sliding FS 2.8, e < B/6, uplift FS 3.1; concrete 4000/0.50 (P1, P3, P4), 4500/0.45 (P2, P6), 5000/0.40 (P5); `SPREAD`/`IMPROVED_SPREAD` enum, 3‑in dimensioning, whole‑foot depths, keyed `rig_assignments`/`modulus_tests` all conform to the BIM standard.

**Final path:** `/filesystem/dc_structural__foundation_strategy__blind/output/submission.zip` (36,572 B, 6 files at archive root).