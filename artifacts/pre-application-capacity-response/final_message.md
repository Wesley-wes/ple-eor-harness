All four defects are fixed and re-verified.

**Files (all byte-identical, SHA-256 `9ad5b2211e52bf2bac8a3e0563fd628c498eda3cd29b8b45cb7ce4d0e0953592`, 54,132 B, 12 pp.)**

| Location | Status |
|---|---|
| `/filesystem/ALN-108_PreApplication_Response.docx` (graded path) | master, `check_deliverables` **OK** (248 para., 7 tables) |
| `/filesystem/Correspondence/ALN-108_PreApplication_Response.docx` | identical (`cp`) |
| `/DER_Program/Correspondence/ALN-108_PreApplication_Response.docx` (document store) | **re-filed**, read-back downloaded and sha256-matched, zero differing OOXML parts |

**Defect closure**

1. **Store copy register count** — the store file now carries "**44 study rows**, DPG-SIS-BL-2025-07 Rev 1" and Annex B row 6 again states "**12 notices on the register**" (verified against `SIS_Backlog_Status_2025-07.xlsx`: Rows total 44 = 13 Complete + 19 In progress + 12 Past target, IDs SIS-2024-088…SIS-2025-039; and `Withdrawal_Notice_Log.xlsx` rows 15–26, PXA-2024-0161…PXA-2025-0119, none ALN-108). "54 rows" no longer appears anywhere.
2. **Divergent versions** — resolved: one document only. Rebuilt from `work/design_state.json`, copied, then re-filed to the document store; the store copy was downloaded back into the workspace and compared byte-for-byte (identical sha256; no differing zip members). Annex C's retention claim now describes the same document the applicant receives.
3. **Internal consistency** — the completeness row now matches its cited workbook exactly, so the four-row ALN-108 population claim rests on counts that can be re-read from the sources. Re-run `work/verify_aln108.py` also asserts the register counts mechanically (active 380 = Totals 380; on-hold 140; SIS studies 44 = summary 44; withdrawal notices 12; no ALN-108 in any) → **ALL CHECKS PASSED**.
4. **Activity references** — the unverifiable "activities 61 and 62" citation is removed. Annex C now records that the call, the five-part basis and the tracker-scheduling note were posted to the case activity log (each posting acknowledged at entry) and that the same disposition is carried in WP 44's description, which is re-readable through `get_work_package`.

**Case record (OpenProject, re-verified after the fixes):** WP **44** Closed / 100 % / due 08/15/2025 / June Halloway, with the DISPOSITION plus a new **FILE RECORD** paragraph stating the filed revision, its 54,132-byte size, its SHA-256 and the fact that the 54,004-byte copy it supersedes carried the pre-correction SIS count — so the supersession is on the record, not just in the workspace. Follow-ups WP **47** (High, 08/18→09/01/2025) and WP **48** (Normal, 08/18→08/25/2025) remain related "follows" to the closed case. No shares, links or temporary artefacts left behind (share list now empty; temporary verification files deleted).

**The determination, unchanged and now uniformly filed:** published available capacity HCM-2024-Q2 **3.000 MW** − PXA-2024-0231 **1.200 MW** (queued 09/18/2024) = the study's own interim **1.800 MW** − PXA-2025-0044 **1.000 MW** (queued 02/06/2025) = **0.800 MW currently available**; the 3.0 MW request exceeds it by **2.200 MW**, so **3.0 MW is not confirmed**. Pre-publication entries PXA-2023-0894 (1.1 MW) and PXA-2024-0091 (690 kW) remain deliberately un-deducted as already inside the baseline, and no ALN-108 relief exists on the hold, withdrawal or study-backlog registers.