No deliverable defect was raised in this audit; the one open item — that Table 2 had been confirmed only by spot-check — is now closed with an executed full re-computation, and the memo carries the influence factor needed for an exact hand check.

## Deliverable
`/filesystem/Thelbridge_Verification_Memo_Item051_BlockC.docx` — 11 pages, 5 tables, 381 paragraphs, sections 1–5 intact, Nimkar → Vance, Cc Marlbeck, 07/17/2026. `check_deliverables` `[OK]`; re-rendered PDF: 11 pages, zero layout issues (all table borders within 63.0–549.0 pt, no over-margin lines, page fields resolved on every page).

## Action taken on the recorded residual
**Table 2 — full 12-footing × 2-elevation grid re-executed as code.** New `/filesystem/work/verify_table2.py` (155 lines, self-contained, runs in 0.6 s) recomputes all 24 values by two independent routes and compares them to the values printed in Table 2 (`design_state.json`):

```
Table 2 carried (El. 740.5): [807,1006,984,785,1135,1191,1136,1071,971,968,814,777]
recomputed above  (El. 740.5): [807,1006,984,785,1135,1191,1136,1071,971,968,814,777]
Table 2 carried (El. 746.0): [479,620,607,465,694,768,734,651,572,600,510,455]
recomputed above  (El. 746.0): [479,620,607,465,694,768,734,651,572,600,510,455]
max |round(Newmark) − table| over 24 values : 0 psf
max |integration − Newmark| over 24 values : 0.0007 %
PASS all 24 tabulated dsigma values reproduced within 1 psf
PASS ranges 777–1,191 / 455–768 psf; Sc 4.80–6.80 / 3.01–4.75 in; differential 2.00 / 1.74 in
TABLE 2 FULLY REPRODUCED - ALL 24 VALUES
```
Output retained at `/filesystem/work/verify_table2_output.txt`. Table 2 is therefore confirmed by full independent re-computation, not spot-check, so the G=1 gate now holds on all 24 values.

**Hand-check discrepancy (1.6 %) explained, not a Table 2 error.** The audit's F-C6 estimate used an implicit single-footing influence factor of about 0.300; the exact Newmark factor is **0.295** at z/B = 1.095. §3.2(c) now states this explicitly: “at F-C6 the footing itself contributes 1,100 psf (a centre influence factor of 0.295 at z/B = 1.10, so that a hand check reproduces the tabulated value) and the other eleven 91 psf (8 %), and at El. 746.0 586 and 182 psf (31 %)”. With that factor a hand calculation returns 1,100 + 91 = 1,191 psf exactly.

## Re-verification after the edit
- `verify_design.py` — 90 checks, **ALL CHECKS PASSED** (Sc 5.42 in; total 6.32 in = 6.3×; Δσ_allow 140 psf; t₅₀ 379 d / t₉₀ 1,636 d; differential 2.00 / 1.74 in; MP-7 0.61, MP-6 0.58, MP-12 0.31 in; pairs 0.23 in; distortion 1/1,252 and 1/1,357; own/group 1,100/91 and 586/182; two-method agreement 0.001 %; 6.0× ratio).
- `verify_table2.py` — 8 checks, all PASS, all 24 values reproduced to 0 psf.
- Memo text unaffected elsewhere: only §3.2(c) changed; the findings, disposition and actions are as before.

## Disposition (unchanged, as audited and accepted)
**Item 051 = NOT VERIFIED (design review); item Open, no verification date.** Governing criteria R1–R7 (Spec 31 20 00 Rev.3 Art. 3.6.A/B/C; DBM CB-DBM-001 Rev.2 §1/§7.3/§9; GIR KGI-2024-0417 Rev.2 §9.1, §8.1 and Table 5-1; S-201 Rev.4 Detail 3). Key numbers: long-term consolidation settlement 4.80–6.80 in (5.42 in at the recorded 900 psf), total 6.32 in = 6.3× the 1.0-in tolerance, long-term differential 2.00 in vs 0.5 in over 30 ft, 0.61 in measured at 06/26/2026 with an increasing rate, tolerance exhausted 09/12–12/02/2026. Closure requires A1 (G. Nash, PE — 07/31/2026), A2 (07/08/2026 → 08/07/2026, now also requiring the group superposition and the MP-7/MP-6 load reconciliation), A3 (Rowan Bay / Kelbrook — 07/31/2026), supported by A4 (08/14/2026) and A5 (07/24/2026), with A6 register entry and Art. 3.6.B notice by A. Vance on 07/20/2026. No background processes remain.