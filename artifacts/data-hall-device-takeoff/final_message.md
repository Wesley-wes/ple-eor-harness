All seven items are addressed, the whole deliverable was regenerated from the single source, and `check_deliverables` is **OK** on the archive and all five members (zip byte-identical to the working copies).

## Dispositions

**1. Grid-bay convention (E-001 note 7) — FIXED.** `bay_of` now implements the note literally: **NUMBER = 1 + number of VERTICAL grid lines west of the device**, **LETTER = one on from the number of HORIZONTAL grid lines south of it**. The invented 372/331 constants are gone; the six vertical structural grid lines were read from the column bubbles drawn at the south edge of E-201 (x = 386, 858.5, 1331, 1803.5, 2276, 2748.5 image units, an equal 472.5-unit module) and the same module taken horizontally from the north wall line at y = 700. The `modulo` keyed spread is gone: keynote `<1>` is carried **one device per column bay** in row A (south wall) and row F (north wall); every keyed device the note itself says is *not shown* is reported as **`NOT-SHOWN`**, not invented.

**2. ADD-02 item 02-1 — RE-APPLIED ON ITS OWN TERMS.** Deletion count now honours the addendum's "first and second … from the south" wording (which presupposes more than two): **3 `R1` deleted, 2 `R2` added** at those first and second positions. The `A1POS` override is deleted — the affected devices are reported **in the bays they actually stand in** (B5/B6). `basis.md` §3 states the residual limit (the revision cloud could not be isolated in the raster; no `R1` stands in the south-west cell the convention gives as A1) and the sensitivity: *if the cloud holds one more duplex, R1 = 46 and nothing else changes.* **R1 = 47, R2 = 8.**

**3. A-102 partition types — APPLICABILITY LIMIT STATED, NOT GUESSED.** A-102 notes 2–4 (P1 steel stud/gypsum + plaster ring; **P2** nominal 200 mm CMU with masonry box and **no** ring; **P3** two-hour pipe-rated, firestopped per 07 84 00) are cited, but the wall-type tags that tie an individual wall to P1/P2/P3 are not resolvable from the raster set (only the note text is legible). Register **E-14** and `basis.md` §6/§7 now record this explicitly — what each device would take if its wall were P2 (`BOX-MAS-4KO/6KO`) or P3 (`ACC-FIRESTOP-PAD` + 300 mm separation) — instead of asserting a derived measurement that does not exist. No masonry box or firestop pad is carried on speculation.

**4. R5 damp split — FIXED.** A-102 note 5 (damp = condensate apron of each **PERIMETER** unit + entry vestibule) against A-601 (CRAH-01…04 PERIMETER QTY 4; CRAH-A/B/C/D/E/P QTY 12 in-row): **R5 = 4 DAMP + 12 DRY-STUD**, carried as two `locations.csv` rows and two attribution pairs. Inventory is unchanged (still 16 boxes, 16 rings, 16 GFCI devices).

**5. R7 — FIXED.** The two `R7` glyphs stand on the **PDU GALLERY** enlarged plans (E-232/E-233), the area where the six A-601 PDUs stand, so they are **two of the six** keynote `<3>` requires. **R7 = 6**, `BOX-FLOOR-2G` required 6 (was 8), purchase 7, attribution $626.16.

**6. Register — FIXED.** `E-03` now states the actual method (18 lines: header + 17 legend entries; zero marks keep their row and description). `E-04` lists the one device-shaped glyph that matches no legend symbol — **E-211, x≈729, y≈3085, 37×38 px, best score 0.596 vs R5** — as *unresolved, carried at zero*, and it appears in `basis.md` §5 with sheet and position. `E-06` records that **E-211 keynote `<1>` restates E-201 keynote `<1>` verbatim and is censused once** (14), so the F1 basis is complete without doubling.

**7. Descriptions — FIXED to E-002 verbatim** (all 17 rows programmatically diffed against the schedule table: 17/17 exact, including `R7` "BOX, OUTLET, FLOOR, TWO-GANG, IN ACCESS FLOOR", `D1` without ", AT UNIT", `R5` "RECEPTACLE, DUPLEX, WEATHER-RESISTANT, WITH EXTRA-DUTY WHILE-IN-USE COVER").

## Final numbers (all re-verified after the rebuild)

| | value |
|---|---|
| devices | **189** — R1 47, R2 8, R3 7, R5 16, R7 6, J1 43, P1 6, F1 16, F2 4, F3 3, F4 6, D1 27; R4/R6/R8/F5/F6 = 0 |
| conditions | DRY-STUD 132 (R1,R2,J1,P1,F1,F2,F3 + 12 in-row R5) · DAMP 11 (R3 + 4 perimeter R5) · CEILING 33 · ACCESS-FLOOR 6 · EMERGENCY 0 |
| required / purchased | BOX-4SQ-15 177/200 · RING-1G-58 101/125 · DEV-DUP-20 55/60 · DEV-GFCI-20 23/30 · CVR-4SQ-BLANK 43/50 · BOX-FLOOR-2G 6/7 · BOX-PULL-12 6/7 · APP-STROBE-120 16/17 · APP-HS-24 4/5 · APP-PULL 3/4 · DET-PHOTO 6/7 · INS-DUCT-DET 27/29 |
| bom | 32 ATTRIBUTION + 12 `(PURCHASE)`/`(STOCK)` rows |
| **basket total** | **$10,757.41** |

Rates were re-checked **directly against the printed price list** (27 lines parsed; 44 bom rows; 0 mismatches — bands are each line's own breaks, per the list's instruction), every extended price = qty × rate, every purchase is ≥ 1.05 × required and a whole carton multiple, `locations` per-(sheet,type) sums equal `takeoff` exactly, the bom pair set equals the locations pair set, and all 12 tables in `basis.md` are column-consistent. No background processes left running.

Deliverable: `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`.