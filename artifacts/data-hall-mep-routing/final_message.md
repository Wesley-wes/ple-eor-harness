The audit returned **PASS**; the only remaining item was the CRAH-reach figure being definitional (published 1415.1 mm vs auditor-recomputed 1353 mm). That ambiguity is now eliminated — three explicit metrics are published per CRAH and as maxima, all far below 2500 mm.

## Change made (defect 6 — CRAH reach definition)

`solution.py::crah_max_reach()` now returns, for all 10 CRAHs, three reproducible plan metrics from the baked geometry, published in `Pset`-independent form in `model_diagnostics.json → achieved` and per CRAH in `crah_reach_mm[]`, with `max_crah_to_chw_definition` stating each formula:

| Metric | Definition | Max |
|---|---|---|
| `max_crah_to_chw_mm` | CRAH footprint **centre** → CHW **centreline** | **1415.1 mm** (CRAH-E1/E2/E3 tie) |
| `max_crah_to_chw_surface_mm` | centre → **insulation surface** (minus 125.8 mm R) | **1289.7 mm** |
| `max_crah_to_chw_footprint_mm` | CRAH **solid** → CHW **insulation solid**, plan gap | **201.5 mm** |

Limit 2500 mm is satisfied under every definition; the reconciliation log records this closure (`defects_closed[5].id = 6`) with the recomputation recipe and no numeric drift.

## Final verified state

* **Deliverables** (all `[OK]`): `output/solution.py` (1031 lines, 0.77 s, deterministic — md5 `da974b43…` identical across `/tmp`, `output/`, `/filesystem/` views), `output/model.ifc` (IFC4, 10 067 entities, unit scale 0.001 m/unit, span 27.30 × 21.30 × 4.90 m, **`express_rules=True` → 0 errors**), `output/model_diagnostics.json`, `output/reconciliation.json`, `output/verify_design.py` (**RESULT: PASS**).
* **Gates**: 0 hard clashes (>2 mm, service↔background, service↔service, background↔background); 1 connected network per service reaching x = 0; row coverage **100 %** (all three services, ≤2500 mm); headroom soffit **2774.6 mm** ≥ 2600; deflector clearance **1125.0 mm** ≥ 460 with 0 hits in the 450 mm NFPA band; tray/busway **330 mm** ≥ 300; CHW in PDU 1800 mm zone **0**.
* **Diagnostics reconcile to the IFC** (independent cross-check recomputes every published number from geometry/Psets): 63 heads (F-101 9 × 7 grid, deflector plane = head bottom = 4350 mm); PDU vertical **774.6 mm**, 3-D solid **1845.1 / 1890.6 mm**; lengths Telecom **59.8 m**, Power **59.5 m**, CHW **76.2 m**, **0 m under-floor**; per-segment `Elevation_mm` / `ElevationStart_mm` / `ElevationEnd_mm` / `Vertical` / `ElevationZone` give every route segment an unambiguous elevation.
* **Provenance** honestly split `drawing-geometry` / `assumed-typical` / `code-requirement`; single busway entry datum **(0, 8580, 3675)** everywhere.