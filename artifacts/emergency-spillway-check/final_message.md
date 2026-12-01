## Updated final summary — both register defects closed

**Deliverable:** `/filesystem/Memo_to_Callaway_Spillway_2026-10-31.docx` — 663 paragraphs, 14 tables, 57,047 chars; `check_deliverables` **OK**; `work/verify_spillway.py` re-run clean (exit 0). Rebuilt end-to-end from `work/design_state.json` → `work/build_memo.py`.

### Defect register — closure evidence

**1. §6.1 dimension string (297.90 vs 297.8946 ft) — CLOSED.** The delivered text now derives and prints the dimension consistently in one place: present top of berm **194.60 ft wide × 293.89 ft long** (129.00 + 2×4×8.20; 228.2946 + 65.60 = 293.8946) → *"The revised top of berm is therefore **198.60 ft by 297.89 ft**, an area of **59,161.9 sf**, and the structural volume added … = **29,085.5 cf = 0.6677 acre-feet**."* Text search of the whole document (paragraphs + all 14 tables): `"297.90"` → **absent**; `"297.89"` → present; the carry-through **8.0215 + 0.6677 = 8.6892 ac-ft** matches Table 10/11 and the independent log (area @ 2,859.70 = 59,161.9 sf).

**2. Table 12 (Calculation Sheet block) rows 9 and 13, ungrounded "≥ 0.50 ft" criterion — CLOSED.**
- Row 9 (freeboard at design overflow = 0.7014 ft): criterion cell now reads *"Computed result — reported, not a criterion; the record freeboard criterion (1.00 ft static) is tested at line 10."*
- Row 13 (outlet-blocked 2,859.26 ft / 0.44 ft): *"Check case — water surface below top of berm, embankment not overtopped."*
- The only surviving `Criterion:` cell in the entire document is row 10 — **≥ 1.00 ft static, met at 1.79 ft** [C‑9 basin notes; MDS Table 4‑1; FCD].
- Table 11 caption now states the distinction explicitly and cites the record for the one real criterion.
- Same class of defect removed pre-emptively at row 19: "≥ 2.0" relabelled *"Design basis adopted — basin length exceeds the jump length (2.86 ×)"*, so no cell presents a house standard as an agency criterion.

### Engineering substance unchanged and re-verified
As drawn **fails**: 39.005 cfs over the 20‑ft weir at the 0.70 ft available vs **46.9 cfs** required; head needed **0.7915 ft** → WSEL **2,859.2915 ft** vs TOB 2,859.20 ft (**+0.0915 ft**; **+0.5078 ft** outlet blocked; 80.505 cfs total outflow capacity vs 88.4 cfs inflow). G‑4 **cannot** be answered from the 08/21/2026 sheet (no design discharge, no spillway section, apron short by **2.3925 ft**, crest callout wrong by **0.12 ft**, three QA/QC items falsely initialled). Revisions **do not** trigger an MDS amendment (no FCD/§4.4/§7.3 trigger engaged; DET‑P 09/25/2026 would, and is directed withdrawn). Revised C‑9 content **fixed**: 40‑ft weir, crest 2,858.50 ft, TOB **2,859.70 ft**, overflow WSEL **2,858.9986 ft**, freeboard **0.7014 ft** (1.79 ft static), capacity **175.096 cfs**, q **1.1725 cfs/ft**, arrival **19.5987 ft/s / Fr 14.12**, y₃ **1.1652 ft**, Lj **6.9909 ft** (20 ft = 2.86×), 40×20 ft concrete basin, swale 46.9 cfs @ **1.4295 ft / 3.3762 ft/s** and 88.4 cfs @ **1.9094 ft / 3.9782 ft/s**. Overflow **returns to the basin** as drawn (east berm faces the Phase 3 interior at 2,853.00 ft, inside the SB‑9/10/11 tributary → Line B inlets → S‑15); as revised it must run in the Parcel "E" swale to the existing shared outfall.

Signature (Jonathan R. Kessler, PE, NV #14203) and date (October 31, 2026) verified in the file; no `%`/`{}`/`None`/`NaN`/`Infinity` residue; every value carries units and its source record tag.