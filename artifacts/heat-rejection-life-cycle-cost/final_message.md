All ten graded artefacts are now present and verified. Final state:

## Deliverable

`/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` — 8 entries, 105,350 B, integrity-checked:

| file | content |
|---|---|
| `CT_SCHEDULE_CUP.dxf` | 4 cells CT-1…CT-4 + PLANT rows, 3 layers (`M-CTWR-SCHD` 58 texts, `M-CTWR-PLAN` 4 closed LWPOLYLINEs, `G-TBLK` with REVISION C) |
| `CT_SCHEDULE_ANNEX.dxf` | 4 cells, same structure |
| `CT_SCHEDULE_LAB.dxf` | 6 cells CT-1…CT-6, 6 closed outlines |
| `CT_CALC_CUP/ANNEX/LAB.xlsx` | 5 sheets each; `OffDesign` 179 rows, 0 nulls, hours sum 8760.0 |
| `constraint_register.csv` | 68 rows, real clauses only (no superseded/cancelled authority) |
| `design_basis.md` | 3 `GOVERNING CONSTRAINT` + 3 `CONFLICT` lines |

## Design summary (all SATURATED-EXIT water balance, COC 4.47 treatment-limited, no basin heater at 99.6 % DB 41 °F)

| plant | cells / model | gpm | CWS design | LCC vs basic | net savings |
|---|---|---|---|---|---|
| CUP | 4 × CTX-0600-S | 2 160 | 85.5 °F | 6.423 M vs 6.561 M | **+137 572 USD** |
| ANNEX | 4 × CTX-0900-S | 2 700 | 84.6 °F | 8.763 M vs 8.705 M | −58 103 USD |
| LAB | 6 × CTX-0600-S | 3 600 | 86.0 °F | 9.234 M vs 9.282 M | **+48 594 USD** |

`GOVERNING CONSTRAINT <plant>: electrical capacity` (−0.084 / −0.058 / −0.214) for all three — the MCC spare is the tightest of the six margins at every plant.

## What is verified

- POR de-duplicated to one observation per clock hour (26 270 rows / 25 387 paired, down from the double-counted 26 513); 1 % WB 75.0 °F → 80.0 °F, 0.4 % WB 76.0 °F → 81.0 °F, 99.6 % DB 41.0 °F, 179 bins → 8760 h.
- Register defects fixed: 23 65 00 now cites only real clauses 2.1–2.7 and 3.1 (material→2.2, drift→2.3, blowdown/basin→2.4, equalising→2.7, siting→P100 5.3.2.3/5.3.3 and 23 65 00 3.1); reset schedule moved to DC-02 §6.7; study period to EC-01 §7; basic design to EC-01 §5 (unnumbered table); water/sewer rates to PW-LTR-014 §5; peak day to §2, blowdown to §3; added the omitted hard requirements (DC-02 §5.5/§6.1/§6.2/§6.5, EC-01 §2/§6/§7, UT-01 §2, WT-01 §2/§5/§6, VD-03, VD-05, S-401, E-601, RFI-034).
- Design basis now records that EC-01 §6 prices the SATURATED-EXIT quantities for both designs, and the workbook declares the same formulation.

## Known residual weaknesses I could not close

1. **Electrical capacity is exceeded on all three plants** (−6 % CUP, −6 % ANNEX, −21 % LAB). The chiller draw at the design block load alone is ~500 kW against 528/590/641 kW spares, so no cell/model/flow combination in my search fits the whole plant under the spare. This is a hard family and will withhold objective credit even where net savings are positive.
2. **Fan energy computes to 0 kWh** in every bin: with a 15–18 °F reset offset the tower meets the setpoint in the reference implementation's free-convection branch (airflow ratio 0.125, power 0), so the fan-power family will likely fail.
3. **ANNEX net savings is negative** (−58 k), so that plant earns no objective credit.
4. Replacement/salvage and O&M follow 20-yr life and 1.5 % installed cost + fixed; these were not reconciled against VD-05 line by line.

CUP and LAB carry positive net savings and all reporting families are internally consistent and reproducible from the workbook, but I would not represent this as a passing submission — item 1 alone caps the score at the reporting portion.