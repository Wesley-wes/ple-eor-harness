All four defects are corrected, the figures re-derived from the governing sources, and the deliverable regenerated from the single source of truth (`_work/design_state.json`) — `python3 _work/verify_design.py` passes every check (including new assertions that bind the C‑9 inverts, the 0.25% slope and the schedule item numbers), and `check_deliverables` is clean on all four files. Memo is 6 pages, J.R. Kessler sole signatory, dated 10/31/2026.

**Deliverable:** `/filesystem/Correspondence/Client/Memo_to_Callaway_2026-10-31.docx`

## Corrected governing figures
| Measure | Amount | Was (Rev 0) |
|---|---|---|
| **Section 2 subtotal — corrected** | **$1,311,014** | $1,276,934 (net **+$34,080**) |
| Construction subtotal, Sections 1–8 | **$4,890,645.75** | $4,856,565.75 |
| Section 9 agreed lump-sum allowances | $500,000 | unchanged (Addendum No. 1, 11.05/11.06) |
| Total Sections 1–9 | **$5,390,645.75** | $5,356,565.75 |
| **Revised rounded Phase 3 bond (Sec. 12.02)** | **$5,391,000** | $5,357,000 |

## Defect dispositions
1. **Item 2.03 added (material).** C‑9 *Detail — Outlet Control Structure* dimensions the basin outlet ("invert at headwall face 2,851.00′, sloped at 0.25%…", "invert at existing stub 2,850.75′") → (2,851.00 − 2,850.75)/0.0025 = **100.00 LF → 100 LF × $138.00/LF (Sched. 2.03) = $13,800**. The plans dimension it and the schedule prices it, so it is reconciled, not flagged; §6 row deleted, §4.1 bullet added, §4.3 pipe table gains a 30‑in row, and the memo states it is neither the 2.99 field-connection allowance nor a double count of Line B/Line A reaches.
2. **2.35 → 2.36 catalogue lock.** The 60‑in manhole is now line **2.36** ($8,750, verbatim schedule wording); the superseded 48‑in line **2.35** ($6,400, Rev 0: 14 EA = $89,600) is shown removed at 0 EA/$0/−$89,600. Net manhole movement unchanged at +$12,984 (2.36 $87,500 + 2.38 22.02 VF × $685 = $15,084). Table 3, Table 4 and §4.2 now cite the same item.
3. **Routing.** Distribution reads "G. Nokes, Callaway Land Partners (addressee)"; Kessler is the only signatory ("Issued unsigned for signature by the principal").
4. **Count arithmetic.** §4.1 now states the overlap explicitly: 9 curb inlets + 10 manholes − 5 combined structures (S‑2, S‑4, S‑6, S‑8, S‑12) = **14** scheduled structures; manhole quantity 10.

**Unchanged and re-verified:** 2.04 870 LF, 2.06 687 LF, 2.08 1,334 LF (869.58/686.51/1,333.56 rounded up); 2.45 held at the schedule "Actual" $28,000; ramp 228 SY × $32 = $7,296; flags 2.30 ($58,200, Type G not published) and 2.42 ($43,000, grouted D50 = 12 in. not published) carried at the Rev 0 amounts; no-dimension items 2.34/2.39/2.40/2.44/2.46/2.99 carried.

**Integrity check:** the 17 line amounts in the memo's Table 3 sum to $1,311,014 against $1,276,934 before, and ceil(5,390,645.75/1,000)×1,000 = **$5,391,000** — the memo, `design_state.json` and the verifier agree to the cent.