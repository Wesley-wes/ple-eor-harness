The pricing defect was a genuine code bug in the cl.3.10 a apportionment loop, now fixed at source and re-derived into every deliverable.

## Root cause

In `build.py`, the skid unit-day apportionment test was inverted:

```python
if a['skid_id'] != sk and d in days_of(a):   # WRONG — charged the other skid's hours
```

so each `(skid, day)` charge was divided using the hours of the activities that did **not** hold that unit that day. Totals were unaffected (`skid_cost` never depended on it, hence `total_usd` 59,806.81 and `skid_unit_days` 18 reconciled), but every per-circuit share was wrong — exactly the pattern the review found (C1 under one unit-day, C4 absorbing ~8.9 of the 11 `FS-600-A` days). The test is now `if a['skid_id'] != sk or d not in days_of(a): continue`, with the overlap merge inside the circuit unchanged.

## Corrected per-circuit shares (resources.json `cost.per_circuit_usd`, repeated in MOP §9)

| circuit | skid | crew | water | effluent | chemicals | total |
|---|---|---|---|---|---|---|
| C1 | **3270.14** | 4320.58 | 2490.22 | 2112.00 | 2244.00 | 14436.95 |
| C2 | 1517.07 | 2320.29 | 391.86 | 368.22 | 726.00 | 5323.44 |
| C3 | 897.18 | 2058.55 | 490.51 | 413.88 | 726.00 | 4586.12 |
| C4 | **547.47** | 1975.28 | 586.50 | 2338.94 | 1020.00 | 6468.19 |
| C5 | 1335.53 | 3551.18 | 689.35 | 2594.34 | 1020.00 | 9190.40 |
| C6 | 919.61 | 2789.11 | 412.62 | 1699.79 | 892.00 | 6713.13 |
| C7 | 891.76 | 2675.07 | 404.01 | 1680.15 | 798.00 | 6448.99 |
| C8 | 881.23 | 2449.95 | 382.55 | 2217.86 | 708.00 | 6639.59 |
| **programme** | **10260.00** | **22140.00** | **5847.62** | **13425.18** | **8134.00** | **59806.81** |

Every column now sums **exactly** to its `cost` line item, and the eight circuit totals sum exactly to `total_usd` 59,806.81.

- **C1 skid = $3,270.14**, not $776.45. It includes the whole of calendar day 3 ($790.00), where `C1-CHEM_CLEAN-01` occupies [72,96) exclusively, plus $790.00 on days 2, 4 and 5, a $62.57 share of day 7 (1.90 of 24 h, shared with C3) and a $87.66 share of day 23.
- **C4 skid = $547.47** (was $3,830.41). The schedule does *not* give C4 day 1 exclusively, and cl.3.10 a divides a shared unit-day in proportion to hours held: day 0 $430.00 (`C4-CHEM_CLEAN-01` fills [0,24)) + day 1 $430 × 3.2562/24 = $58.34 (C8 holds the remaining 20.74 h, `C8-INITIAL_FLUSH-01` starting at 27.2562 h and `C8-CHEM_CLEAN-01` running on) + day 23 $430 × 0.6194/4.504 = $59.13 = **$547.47**. The reviewer's $919.11 applied the full day-1 rate to C4, which the clause does not permit while C8 is on the unit for 20.74 of those 24 hours; assigning day 1 wholly to C4 would also over-credit C8's own $881.23.

## Consequential fixes

- **MOP §9** now carries the per-circuit table above, generated from the same apportionment the JSON exports (real numbers, not rounded), with the cl.3.10 a/b basis stated in the preamble, so the narrative and `schedule.csv` cannot drift again. MOP §1's programme total is unchanged at USD 59,806.81.
- All other figures re-derived and re-checked: skid 18 unit-days / $10,260.00; crew 27 shifts / $22,140.00; water 472,124 metered + 147,498 trucked / $5,847.62; sewer 482,180 gal / $4,532.49; tanker 52,933 gal / $8,892.69; chemicals $8,134.00.

## Re-verification

- `verify_design.py`: **0 errors** (velocity, Reynolds, head, occupied-time durations, water/effluent balance, daily caps, sewer cap, local limits, skid vocabulary, register document whitelist).
- `check_deliverables`: clean on `output/submission.zip` — 7 flat entries, 27,371 bytes, CSVs/JSON parse.
- Milestones unchanged: TM-1 8.0 h, TM-2 219.7 h, TM-3 557.2 h, TM-4 561.7 h (limits 144 / 528 / 1056 / 1128 h); register 72 rows; 8 `GOVERNING CONSTRAINT` lines intact.