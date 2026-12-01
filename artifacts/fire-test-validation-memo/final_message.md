The duplicate table number is corrected and the fix is locked into the independent verifier.

**Correction made**
- **§3.2 exposure table** stays **Table 3.1** ("Exposed-face history against the ASTM E119 tabulated curve"), which is what the §3.2 body text already cross-references.
- **§3.1 criteria/crossing table** is renumbered to **Table 3.2** ("E119 criteria and the times at which the run reaches them (nearest minute)").

No other table numbers existed in duplicate; the full sequence now reads 2.1, 3.1, 3.2, 4.1, 5.1, 6.1, 7.1, 11.1, A.1, A.2, B.1, C.1, and no in-text reference pointed at the criteria table by number, so nothing else needed re-referencing.

**Verifier strengthened** — two new checks: every "Table N.N —" caption must be unique, and Section 3 must carry both 3.1 and 3.2. The suite now runs **101 checks with 0 failures** (arithmetic, exposure audit against the published E119 tabulated curve, radiative-potential gap, document presence, forbidden-claim scan, table widths, rollup cells, caption numbering).

All previously verified content is unchanged and re-confirmed: S = 131 min (single point dominates; mean 176 min), D = 118 min, E = +13 min, criterion 11.8 min, u_val ±9 min (8.775 → ±9), clearing limit 129.8 min (≤ 129 whole), 45.2 vs 45 min separation, 91.2 vs 85 °C governance excess (+6.2 °C), exposure unverified (+31.7 °C / +5.9 % at 5 min; −2.8 % radiative potential to governance), furnace side not excluded, client 129 min inadmissible, 1 h rating with Ironwood (Marla Kettering, AZ PE #45106) as sole authority, stamp verbatim, checklist 6 closed only, 2/3/4/5/7/9/10 open.

**Deliverables** (`/app/files/output/`, all clean under `check_deliverables`):
`CFDME-2025-041_Validation_Memo_E119_Section7.docx` (22 pp, 19 tables) + `.pdf`; `CFDME-2025-041_Bianca_Rennert_note_20251010.docx` + `.pdf`; `validation_calc.py` → `validation_state.json` → `build_deliverables.py`; `verify_validation_memo.py` (101 checks, 0 failures).