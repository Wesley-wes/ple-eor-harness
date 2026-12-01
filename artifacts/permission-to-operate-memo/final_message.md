Both defects are corrected in the memo and in the OpenProject register, and every check passes.

## Fix 1 — `/filesystem/Corwyn_PTO_Memo.docx` §5.3, offset arithmetic

Replaced the uniform-offset sentence with the back-calculated values, shown with their arithmetic:

> "On the face of this record UF1 sits **0.3 Hz** below the Category III default (58.8 − 58.5 = 0.3 Hz) and UF2 sits **0.5 Hz** below it (57.0 − 56.5 = 0.5 Hz); those are the settings Exhibit B.1 requires the Facility to have, and the two offsets are not equal; the record therefore does not establish conformity. Permission to Operate may not issue while that is so."

The paragraph also now records the overfrequency pair exactly as the auditor noted, so the two elements read as a pair and the hold is visibly confined to the underfrequency elements:

> "The overfrequency pair does not found the hold: OF2 62.0 Hz / 0.16 s is the Category III default, and OF1 61.2 Hz / 300 s (0.8 Hz low) agrees with the certificate's ride-through row — continuous to 61.2 Hz, mandatory 61.2 to 61.8 Hz for at least 299 s — so it trips at the top of its declared band, not inside it."

The determination ("PTO may not issue on 08/04/2025 on the record as it stands…"), the three release routes, Table 1 row 5 ("Met as to listing; settings not established (5.3)") and §9.1/9.2 are unchanged, as the audit directed. Memo re-rendered at **6 pages** (signature and distribution on p. 6); incidental pagination trims were made only in non-substantive wording (§2.5, §6.1, §7.1, §8 registers line, distribution line) and the records list now sets at 8.8 pt.

## Fix 2 — OpenProject work package 47, "WHAT STANDS IN THE WAY — item 5.3"

The clause now reads:

> "**UF1 58.5 Hz / 300 s and UF2 56.5 Hz / 0.16 s**, which is **UF1 0.3 Hz below the default (58.8 − 58.5) and UF2 0.5 Hz below the default (57.0 − 56.5) — the offsets are not equal**."

with the same overfrequency paragraph, the same release routes and actors, and a revision note recording both corrections so the register and the deliverable reconcile. Read back via `get_work_package` (updated 2026-11-30T19:03:44Z): determination, actors, Corwyn obligation and exclusions all persist; no duplicate work package.

## Verification

- `verify_design.py` extended to **98 checks, 0 failed**, with new primary-record arithmetic: parses UF1/UF2/OF1/OF2 from `VX-CC-25-0522` and asserts 58.8 − 58.5 = **0.3 Hz**, 57.0 − 56.5 = **0.5 Hz**, offsets unequal; asserts the memo states both offsets and that the uniform-0.3 Hz phrasing is **absent**; asserts the OF1 61.2 Hz / 300 s note (0.8 Hz low) and OF2 62.0 Hz default; keeps all prior witness-test, CEL, AHJ, hold-register and memo-consistency checks (including absence of the stale `0.10–20.8 s` band).
- `check_deliverables`: **[OK]** `/filesystem/Corwyn_PTO_Memo.docx` (125 paragraphs, 3 tables, 26,057 chars), plus `design_state.json` and `verify_design.py`. No background processes left.

Key numbers stand as verified: 700 kW ac (5 × 140 kW), acceptances 07/08/2025, AHJ final approval 07/02/2025, CEL-2025-Q2 Inverters row 18, clearing band 0.13–299.7 s, **UF1 0.3 Hz / UF2 0.5 Hz below the 58.8 / 57.0 Hz Category III defaults — the single item that stands in the way of Permission to Operate on 08/04/2025.**