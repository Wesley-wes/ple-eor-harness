#!/usr/bin/env python3
"""Builds design_state.json - the single source of truth for all Phase 3 L-4 deliverables."""
import json, math
from datetime import date, timedelta

OUT = "/app/files/build/design_state.json"

# ---------------------------------------------------------------- core numbers
SEGMENTS = [
    dict(id="S1", name="Windmill Ln. - north frontage, Phase 3 extension",
         basis="L-2 Streetscape Frontage Summary; Section C (CHL / PBR @ 20' O.C.)",
         frontage_lf=2560, shown=34),
    dict(id="S2", name="Phase 3 interior collector (Desert Sage Pkwy), both sides incl. median",
         basis="L-2 Streetscape Frontage Summary; Section B (PAR / PBR @ 20' O.C.)",
         frontage_lf=1180, shown=16),
    dict(id="S3", name="Rainbow Blvd. entry frontage (east side), entry monument reach",
         basis="L-2 Streetscape Frontage Summary; entry treatment per Sheet L-4",
         frontage_lf=420, shown=8),
]
for s in SEGMENTS:
    s["required"] = int(math.ceil(s["frontage_lf"] / 20.0))
    s["deficit"] = s["required"] - s["shown"]
    s["as_drawn_spacing_ft"] = round(s["frontage_lf"] / s["shown"], 1)
    s["pct_of_required"] = round(100.0 * s["shown"] / s["required"], 1)

FRONTAGE = sum(s["frontage_lf"] for s in SEGMENTS)
REQUIRED = sum(s["required"] for s in SEGMENTS)
SHOWN = sum(s["shown"] for s in SEGMENTS)
DEFICIT = REQUIRED - SHOWN
AVG_SPACING = round(FRONTAGE / SHOWN, 1)
PCT_INCREASE = round(100.0 * DEFICIT / SHOWN, 1)
MULTIPLE = round(REQUIRED / SHOWN, 2)

SPECIES_SHOWN = [
    dict(code="CHL", name="Chilopsis linearis (Desert Willow)", tier="street tree, 24\" box", count=18),
    dict(code="PAR", name="Parkinsonia x 'Desert Museum' (Palo Verde)", tier="street tree, 24\" box", count=22),
    dict(code="PBR", name="Prosopis 'Phoenix' (Thornless Mesquite)", tier="street tree, 24\" box", count=18),
    dict(code="PIE", name="Pistacia x 'Red Push' (Pistache)", tier="entry accent, 24\" box", count=6),
    dict(code="ULP", name="Ulmus parvifolia 'True Green' (Evergreen Elm)", tier="park shade, 36\" box", count=10),
]
STREET_SHOWN = sum(x["count"] for x in SPECIES_SHOWN if x["tier"].startswith("street"))

SPECIES_PROPOSED = [
    dict(seg="S1", code="CHL", count=64, note="alternating with PBR, Section C"),
    dict(seg="S1", code="PBR", count=64, note="alternating with CHL, Section C"),
    dict(seg="S2", code="PAR", count=30, note="alternating with PBR, Section B"),
    dict(seg="S2", code="PBR", count=29, note="alternating with PAR, Section B"),
    dict(seg="S3", code="CHL", count=11, note="entry alternation, L-4"),
    dict(seg="S3", code="PAR", count=10, note="entry alternation, L-4"),
]
PROP = {}
for x in SPECIES_PROPOSED:
    PROP[x["code"]] = PROP.get(x["code"], 0) + x["count"]
TREES_TOTAL_REVISED = sum(PROP.values())

# ---------------------------------------------------------------- irrigation
GAL_PER_ACFT = 325851.0
SF_PER_ACFT = 43560.0
TURF_SF = 18400
DRIP_SF = 22200
TREES_BASE = 74
TREES_REV = 208 + 6 + 10          # street + entry + park
TREE_GAL = 2000
irr = dict(
    gal_per_acft=GAL_PER_ACFT, turf_sf=TURF_SF, drip_sf=DRIP_SF,
    trees_base=TREES_BASE, trees_rev=TREES_REV, tree_gal=TREE_GAL,
    hz1_base=round(TURF_SF * 5.5 / SF_PER_ACFT, 2),
    hz2_base=round(DRIP_SF * 1.0 / SF_PER_ACFT, 2),
    hz3_base=round(TREES_BASE * TREE_GAL / GAL_PER_ACFT, 2),
    hz3_rev=round(TREES_REV * TREE_GAL / GAL_PER_ACFT, 2),
)
irr["total_base"] = round(irr["hz1_base"] + irr["hz2_base"] + irr["hz3_base"], 2)
irr["total_a"] = round(irr["hz1_base"] + irr["hz2_base"] + irr["hz3_rev"], 2)
irr["delta_a"] = round(irr["total_a"] - irr["total_base"], 2)
irr["pct_a"] = round(100 * irr["delta_a"] / irr["total_base"], 1)
irr["hz2_conv_sf"] = DRIP_SF + TURF_SF
irr["hz1_conv"] = 0.0
irr["hz2_conv"] = round(irr["hz2_conv_sf"] * 1.0 / SF_PER_ACFT, 2)
irr["total_b"] = round(irr["hz1_conv"] + irr["hz2_conv"] + irr["hz3_rev"], 2)
irr["delta_b"] = round(irr["total_b"] - irr["total_base"], 2)
irr["pct_b"] = round(100 * irr["delta_b"] / irr["total_base"], 1)
irr["added_gal"] = DEFICIT * TREE_GAL
irr["added_acft"] = round(irr["added_gal"] / GAL_PER_ACFT, 2)

# ---------------------------------------------------------------- estimate
est = dict(
    tree_unit=485.00, emitter_unit=12.50, lateral_unit=3.15, lateral_lf_per_tree=20,
    qty_tree_now=64, qty_tree_rev=214,
    qty_emit_now=750, qty_emit_rev=900,
    qty_lat_now=3500, qty_lat_rev=6500,
    sec6_now=389340.00, subtotal_now=4856565.75, ls_now=500000.00,
    bond_now=5357000,
    turf_sod_sf=TURF_SF, turf_unit=2.15, spray_head_qty=40, spray_head_unit=42.00,
    dg_unit=1.15, drip_tubing_unit=0.65,
)
est["tree_delta"] = round((est["qty_tree_rev"] - est["qty_tree_now"]) * est["tree_unit"], 2)
est["emit_delta"] = round((est["qty_emit_rev"] - est["qty_emit_now"]) * est["emitter_unit"], 2)
est["lat_delta"] = round((est["qty_lat_rev"] - est["qty_lat_now"]) * est["lateral_unit"], 2)
est["l4_delta"] = round(est["tree_delta"] + est["emit_delta"] + est["lat_delta"], 2)
est["sec6_a"] = round(est["sec6_now"] + est["l4_delta"], 2)
est["subtotal_a"] = round(est["subtotal_now"] + est["l4_delta"], 2)
est["total_a_raw"] = round(est["subtotal_a"] + est["ls_now"], 2)
est["bond_a"] = int(math.ceil(est["total_a_raw"] / 1000.0) * 1000)
est["bond_delta"] = est["bond_a"] - est["bond_now"]
est["turf_remove"] = round(est["turf_sod_sf"] * est["turf_unit"] + est["spray_head_qty"] * est["spray_head_unit"], 2)
est["turf_add"] = round(est["turf_sod_sf"] * est["dg_unit"] + est["turf_sod_sf"] * est["drip_tubing_unit"], 2)
est["conv_net"] = round(est["turf_add"] - est["turf_remove"], 2)
est["total_b_raw"] = round(est["total_a_raw"] + est["conv_net"], 2)
est["bond_b"] = int(math.ceil(est["total_b_raw"] / 1000.0) * 1000)
est["bond_delta_b"] = est["bond_b"] - est["bond_now"]

# ---------------------------------------------------------------- schedule
HOL = [date(2026, 11, 11), date(2026, 11, 26), date(2026, 11, 27),
       date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 18)]


def add_bd(d, n):
    c = 0
    while c < n:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in HOL:
            c += 1
    return d


def bd_between(a, b):
    c, d = 0, a
    while d < b:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in HOL:
            c += 1
    return c


sched = dict(
    submittal=date(2026, 11, 30), record=date(2026, 12, 18),
    deadline=date(2026, 12, 23), bd_review=20,
    review_done=str(add_bd(date(2026, 11, 30), 20)),
    bd_to_record=bd_between(date(2026, 11, 30), date(2026, 12, 18)),
    bd_to_deadline=bd_between(date(2026, 11, 30), date(2026, 12, 23)),
    latest_submittal=str(add_bd(date(2026, 11, 12), 20)),
    latest_submittal_2=str(add_bd(date(2026, 11, 13), 20)),
)
sched["shortfall_bd"] = sched["bd_review"] - sched["bd_to_record"]
sched["shortfall_pct"] = round(100.0 * sched["shortfall_bd"] / sched["bd_review"], 0)
sched["margin_days"] = (sched["deadline"] - sched["record"]).days

MILESTONES = [
    ("08/21/2026", "Phase 3 first submittal (IP-26-100288 / FM-26-100290)", "Complete", "First-round plan check; map certificates unsigned, map not presented for recordation."),
    ("10/09/2026", "Clark County Public Works first-round comments", "Complete", "30 comments; 1st resubmittal required by 11/30/2026."),
    ("10/28/2026", "Enterprise TAB application cutoff for the 11/18/2026 meeting", "Passed - missed", "No application filed. A design-review item cannot be heard on 11/18."),
    ("10/31/2026", "This review (L-4 and resubmittal gate analysis)", "Complete", "Revised L-1..L-4 and revised water budget not yet in hand from Ocotillo."),
    ("11/04/2026", "Ocotillo revised L-1..L-4 and revised water budget (per 10/30 meeting)", "Open", "Required before any sealed landscape response can be assembled."),
    ("11/06/2026", "Comprehensive Planning written determination - Condition 14 / presentation deadline (tracker Outstanding #1, #9)", "Open", "Must precede any representation that the landscape revision needs no hearing."),
    ("11/06/2026", "Utility currency - CCWRD-SCC-2025-1187 renewal (tracker Outstanding #2)", "Open", "Confirmation expired 09/30/2026; Condition 22 requires it current at recordation."),
    ("11/06/2026", "Gate register - L-1/L-2/L-3/L-4 technical close-out", "Open", "Sealed sheets, irrigation worksheet, water budget, estimate."),
    ("11/10/2026", "CCFD coordination call - permanent second access (F-1; tracker Outstanding #5)", "Open", "Design item on C-2; a deviation from the tentative map must be pre-coordinated."),
    ("11/10-11/12/2026", "Latest resubmittal that can still support a 12/18/2026 recordation", "Calculated", "20 business days from 11/12 = 12/14/2026, leaving 4 days for the certificate set."),
    ("11/18/2026", "Enterprise TAB regular meeting", "Scheduled", "Phase 1/2 homeowners have organized to speak on the Phase 3 park during public comment (Sagebrook letter 10/17/2026)."),
    ("11/22/2026", "Tracker internal completion target for the resubmittal package", "Open", "Precedes the 11/30 transmittal."),
    ("11/25/2026", "Enterprise TAB application cutoff for the 12/16/2026 meeting", "Conditional", "The first meeting at which a design-review item could lawfully be heard."),
    ("11/30/2026", "Target resubmittal to Clark County Public Works", "Target", "20 business days from 11/30 = 12/29/2026; 12/18 recordation cannot follow."),
    ("12/16/2026", "Enterprise TAB regular meeting (earliest available)", "Conditional", "Planning Commission hearing would follow in January 2027."),
    ("12/18/2026", "Target recordation of FM-26-100290", "Not achievable from 11/30", "Requires second-round approval plus certificate-set signatures; only 14 business days after 11/30."),
    ("12/23/2026", "Statutory presentation deadline - successive final map", "Hard deadline", "Two years after the 12/23/2024 recording of NFM-24-0118 (Bk 175, Pg 60)."),
    ("12/31/2026", "SNWA nonfunctional turf conversion deadline", "Hard deadline", "18,400 sf of Parcel A turf is nonfunctional as currently designed."),
    ("01/2027", "Earliest Planning Commission hearing after a 12/16/2026 TAB recommendation", "Conditional", "Design review cannot conclude before the 12/23/2026 deadline."),
]

GATES = [
    dict(id="G-01", item="L-4 street tree count corrected to 208 along 4,160 lf", owner="Bea Cortland, PLA (Ocotillo)",
         basis="CC-PW comment L-4 (10/09/2026); C.C. Code sec. 30.64.030(k); CP-PW-GM-2025-04 (Mar 2025)",
         status="Open - revised sheets not yet received", due="11/04/2026", type="Technical / sealed sheet",
         blocks_1130="Yes - County comment requires the revised plan and demand with the resubmittal",
         blocks_1223="Indirect - conditions the landscape approval, not the map certificate set"),
    dict(id="G-02", item="L-1 plant schedule and L-2 frontage table reconciled to the 208-tree plan (comment L-6); face-of-curb setback and desert-planting strip dimensioned on every L-2 typical section, no turf within 10 ft (comment L-5)", owner="Bea Cortland, PLA; checked by Sundial",
         basis="CC-PW comments L-4, L-5, L-6; C.C. Code sec. 30.64.030(j); TM-22-500041 Conditions 25 and 28",
         status="Open - schedule totals 58 vs. 208 required", due="11/04/2026", type="Technical / sealed sheet",
         blocks_1130="Yes", blocks_1223="No"),
    dict(id="G-03", item="Revised annual irrigation demand + 08/21 baseline comparison", owner="Bea Cortland, PLA; Priya Sarwal (review)",
         basis="CC-PW comment L-4 (revised annual irrigation demand); TM-22-500041 Condition 28",
         status="Open - worksheet and water budget still show 3.28 ac-ft/yr", due="11/04/2026", type="Technical / sealed worksheet",
         blocks_1130="Yes", blocks_1223="No"),
    dict(id="G-04", item="L-2/L-3 functional turf classification and conversion plan (18,400 sf)", owner="Callaway (program decision); Bea Cortland (design)",
         basis="CC-PW remarks preamble; comments L-2, L-3; SNWA WRC-2024-07 secs. 2, 3.1, 3.2; TM Conditions 25-28",
         status="Open - L-1 note asserts an exemption the governing bulletin does not support", due="11/06/2026 (client decision)", type="Client decision + technical",
         blocks_1130="Yes - L-2 and L-3 cannot be certified closed", blocks_1223="No - but 12/31/2026 conversion deadline is absolute"),
    dict(id="G-05", item="Condition 14 significant-change determination (streetscape + park palette)", owner="O. Marchetti, Clark County Comprehensive Planning",
         basis="TM-22-500041 Condition 14; pre-application notes 06/22/2026 sec. 3.3; CC-PW advisory A-3",
         status="Unresolved - pre-app action item 3 (red-line palette comparison) not prepared", due="Request 11/02; answer 11/06",
         type="Procedural / agency determination",
         blocks_1130="Yes - if a hearing is required the item cannot be filed as complete on 11/30",
         blocks_1223="Yes - TAB 12/16 + PC 01/2027 both fall after 12/23/2026"),
    dict(id="G-06", item="Statutory presentation deadline confirmation and recording reference", owner="O. Marchetti (confirmation); M. Braddock (submittal)",
         basis="CC-PW comment M-1; NRS 278.360 as quoted in TM-22-500041 and the 10/28/2024 EOT record",
         status="Open - tracker Outstanding #1; deadline computes to 12/23/2026", due="11/06/2026", type="Agency / schedule",
         blocks_1130="No - but it governs whether 11/30 has any schedule value", blocks_1223="Yes - hard statutory date"),
    dict(id="G-07", item="CCWRD sewer capacity confirmation renewal", owner="CCWRD Plan Review (V. Alarid); M. Braddock to file",
         basis="CCWRD-SCC-2025-1187 (expired 09/30/2026); TM Condition 22; CC-PW comment U-2",
         status="Expired - re-review and reissuance required", due="File 11/02/2026", type="Agency / hard gate",
         blocks_1130="Yes - package is not complete without a current confirmation", blocks_1223="Yes - Condition 22 requirement at recordation"),
    dict(id="G-08", item="Second permanent point of access (F-1) shown on C-2 and cleared by CCFD", owner="Priya Sarwal (Sundial); CCFD Capt. Roark",
         basis="CC-PW comment F-1; TM-22-500041 Condition 13; pre-application notes 06/22/2026",
         status="Open - single connection to Windmill Ln. as drawn; still open at 10/30", due="11/10/2026",
         type="Technical / agency",
         blocks_1130="Yes - a street-plan change is not a redline and drives the C-2 revision", blocks_1223="Yes"),
    dict(id="G-09", item="Engineer's estimate and performance bond re-set", owner="J. Kessler, PE (seal); Callaway (surety)",
         basis="TM Condition 8; CC-PW advisory A-6; CC Unit Cost Schedule notes (a) and (b)",
         status="Open - Section 6 carries 64 trees and 18,400 sf of turf priced as functional",
         due="11/06/2026", type="Commercial / sealed estimate",
         blocks_1130="Yes - A-6 requires a current itemized estimate with the resubmittal", blocks_1223="Yes - bond prior to recordation"),
    dict(id="G-10", item="Landscape subconsultant authorization for added scope", owner="Callaway (Garrett Nokes); Ocotillo",
         basis="Tracker Budget line B-04 ($14,300) - scoped for the six comments as originally understood",
         status="Open - shade exhibit, 208-position plan, conversion plan and alt-standards narrative are outside B-04",
         due="11/06/2026", type="Commercial", blocks_1130="Yes - Bea cannot start the added scope without authorization", blocks_1223="No"),
    dict(id="G-11", item="Map certificate set and signatory", owner="Callaway (M-5); County Surveyor, Zoning, DWR, SNHD",
         basis="CC-PW comment M-5; FM-26-100290 checkprint (certificates unsigned)",
         status="Open - signatory not confirmed; certificates will not be signed on a set that is still changing",
         due="11/06/2026", type="Procedural", blocks_1130="Yes", blocks_1223="Yes"),
    dict(id="G-12", item="HOA coordination on the Parcel A program", owner="M. Braddock; R. Meeker (Sagebrook)",
         basis="Sagebrook letter 10/17/2026; homeowners attending 11/18/2026 TAB public comment",
         status="Open - no written response issued", due="11/06/2026", type="Client / stakeholder",
         blocks_1130="No - but any TAB item will draw public comment", blocks_1223="No"),
    dict(id="G-13", item="Title report currency", owner="Silver Butte Title (N. Petrosyan)",
         basis="SBT-2026-04188 effective 07/01/2026, current through 01/01/2027; CC-PW comment M-4",
         status="Current through 01/01/2027", due="Re-order if recordation slips past 01/01/2027", type="Agency document",
         blocks_1130="No", blocks_1223="No - unless recordation moves into 2027"),
    dict(id="G-14", item="LVVWD will-serve", owner="LVVWD",
         basis="Will-serve issued 07/22/2026, valid to 07/22/2028 or until final map recordation",
         status="Current", due="n/a", type="Agency document", blocks_1130="No", blocks_1223="No"),
]

TURF_TESTS = [
    dict(test="1. Is the turf within an individual single-family residential lot?",
         evidence="Parcel A is Common-Area Parcel \"D\" on FM-26-100290, Sheet 3 - a dedicated HOA common-area parcel, not a lot.",
         result="No - carve-out does not apply",
         source="SNWA WRC-2024-07 sec. 2"),
    dict(test="2. Is the turf within a designated play area with installed playground amenities?",
         evidence="Phase 3 tabulation: \"Phase 3 turf located within a designated play area with playground amenities: 0 sf.\" Slides, swings and climbing structures were removed by the 07/28/2026 VE cut; L-3 shows bench nodes, path, fountain, receptacles and shade trees only.",
         result="No - 0 sf qualifies",
         source="SNWA WRC-2024-07 sec. 3.1; Turf & Planting Tabulation, Functional Turf Classification tab"),
    dict(test="3. Is the turf an athletic field with documented organized athletic use?",
         evidence="L-3 designates the lawn for \"passive use\"; no organized athletic use or field layout is documented for the 1.85-acre parcel.",
         result="No - passive lawn does not qualify",
         source="SNWA WRC-2024-07 sec. 3.2; L-3 park program note"),
    dict(test="4. Is the turf a pet relief area or a special-use area approved in writing?",
         evidence="No pet relief designation; no special-use application has been made to SNWA.",
         result="No",
         source="SNWA WRC-2024-07 secs. 3.3, 3.4"),
    dict(test="5. Does sec. 30.64.030(j) permission for park turf override the prohibition?",
         evidence="Sec. 30.64.030(j) governs turf placement (park turf is permitted and the 10-ft curb setback is met); it does not exempt park turf from the AB 356 / SNWA conversion requirement. CP-PW-GM-2025-04 sec. 5 makes the SNWA functional categories the operative test.",
         result="No - placement and classification are separate tests",
         source="L-1 General Note 2; CP-PW-GM-2025-04 sec. 5"),
]

COUNSEL_ROWS = [
    dict(assertion="\"The nonfunctional turf prohibition ... appl[ies] to non-single-family residential properties.\"",
         governing="Correct as far as it goes, but the carve-out is lot-based: \"A lot within a single-family residential subdivision is exempt ... The carve-out does not extend to common-area parcels, streetscape strips, medians, entry monuments, model-home complexes or HOA amenity areas ... The operative distinction is the lot line, not the zoning district.\"",
         gap="Quotes the zoning-level rule and omits the lot-line limitation."),
    dict(assertion="\"Phase 3 is zoned R-2 detached ... and is mapped as single-family residential ...\"",
         governing="\"... the presence of a single-family residential zoning designation on the underlying parcel does not confer the carve-out on common-area turf within that parcel.\"",
         gap="The memo's own premise (R-2 zoning, single-family map) is expressly held not to control."),
    dict(assertion="\"No turf within Phase 3 is subject to conversion ... inclusive of the common-area park parcel.\"",
         governing="Parcel A is a dedicated HOA common-area parcel (FM-26-100290, Sheet 3) with 0 sf of turf in a designated play area with installed amenities.",
         gap="Conclusion is the opposite of the result compelled by the bulletin; the 12/31/2026 conversion duty applies."),
    dict(assertion="\"The compliance note carried on the L-1 cover sheet correctly reflects this position and need not be revised.\"",
         governing="L-1 note states the project \"is exempt from the SNWA nonfunctional turf conversion mandate\" on the basis that it is a single-family subdivision.",
         gap="The note states the same incorrect project-level test; it must be replaced, not defended."),
]

COMMENTS = [
    dict(id="L-1", topic="Landscape sheets not sealed by the landscape architect of record",
         requirement="Landscape sheets L-1 through L-4 must be sealed by the landscape architect of record on the resubmittal. Current sheets bear an unsigned seal block.",
         status="OPEN", why="Revised sheets not yet delivered; seal follows the final revision.",
         action="Ocotillo to seal the revised L-1..L-4 and transmit with the resubmittal."),
    dict(id="L-2", topic="Functional turf tabulation for the common-area park",
         requirement="Provide the turf classification analysis and supporting tabulation required by the applicable code standard and SNWA guidance for turf areas within the common-area park. Include area, category, and configuration for each turf hydrozone.",
         status="CANNOT CLOSE ON COUNSEL OPINION", why="18,400 sf classifies as nonfunctional (0 sf qualifying play area); lot-line carve-out applies.",
         action="Client program decision, then classify and redesign per SNWA secs. 2-3; document conversion of 18,400 sf by 12/31/2026."),
    dict(id="L-3", topic="Compliance note does not reference C.C. Code sec. 30.64.030(j) or SNWA guidance",
         requirement="The compliance note on Sheet L-1 shall be revised to cite the applicable code standard and to address the functional turf classification requirements of Title 30 sec. 30.64.030(j) for all turf areas within common-area parcels. Provide the revised note with the resubmittal.",
         status="OPEN", why="Current note asserts a project-wide exemption; that position is contradicted by SNWA WRC-2024-07 sec. 2.",
         action="Replace the note with a classification statement keyed to the revised Parcel A program."),
    dict(id="L-4", topic="Street frontage planting - 1 tree per 20 lf",
         requirement="Street frontage planting shall meet the Title 30 ch. 30.64 standard of one (1) tree per twenty (20) linear feet of street frontage. Based on 4,160 linear feet of frontage, 208 trees are required; 58 trees are shown. Provide revised planting plan and a revised annual irrigation demand with the resubmittal.",
         status="OPEN - quantified", why="Verified: 4,160 lf / 20 = 208; sheets show 58. Deficit 150 trees (259% increase).",
         action="Revise L-1 schedule and L-2 plan to 208; re-take-off irrigation; revise the demand to 4.20 ac-ft/yr and the estimate to $5,441,000; seal."),
    dict(id="L-5", topic="L-2 streetscape typical sections do not dimension the planting setback from face of curb; 10-ft turf clearance unconfirmed",
         requirement="Streetscape sections on Sheet L-2 do not dimension the setback of planting from face of curb. Confirm no turf is placed within ten (10) feet of a street or curb per Title 30 sec. 30.64.030(j) and dimension the desert-planting strip on each typical section.",
         status="OPEN", why="The typical sections carry no face-of-curb to planting dimension, so the 10-ft turf clearance cannot be verified; the dimension must be added at every typical section on the revised L-2.",
         action="Add the face-of-curb to planting dimension and the desert-planting strip width on each L-2 typical section; confirm no turf within 10 ft of street or curb, and show the 10-ft strip against the 10-ft front-lot PUE."),
    dict(id="L-6", topic="Plant schedule quantities do not match the plan graphics",
         requirement="Update the plant schedule on Sheet L-1 so that quantities in the schedule match the quantities plotted on the plan. Current schedule totals do not agree with the graphic count on L-2 and L-3.",
         status="OPEN - root cause of L-4", why="Schedule 58 vs. graphic average 71.7 lf spacing vs. note 20 ft O.C.; drawn and checked by the same individual, no independent count.",
         action="Re-count from the revised L-2 after the 208-tree layout is complete; independent check by Sundial before seal."),
]

FINDINGS = [
    dict(id="F-01", finding="L-4 as issued is short 150 street trees: 208 required on 4,160 lf at 1 tree per 20 lf, 58 shown.",
         value="150 trees / 259% increase", evidence="L-2 Streetscape Frontage Summary; Turf & Planting Tabulation; C.C. Code sec. 30.64.030(k); CP-PW-GM-2025-04."),
    dict(id="F-02", finding="The sheets contradict themselves: L-1 General Note 7 and the L-2 note both require 20 ft O.C., but the plotted average is 71.7 lf (75.3 / 73.8 / 52.5 by segment).",
         value="71.7 lf average vs. 20 lf required", evidence="L-1 GN 7; L-2 streetscape notes; graphic counts."),
    dict(id="F-03", finding="Correcting L-4 raises annual irrigation demand by 0.92 ac-ft/yr (+28.0%), from 3.28 to 4.20 ac-ft/yr (224 trees on HZ-3).",
         value="3.28 -> 4.20 ac-ft/yr", evidence="Irrigation Demand Worksheet; Water Budget (3.28 totals); CC-PW comment L-4; TM-22-500041 Condition 28."),
    dict(id="F-04", finding="The 208-tree plan cannot be certified without sight-visibility triangles at every intersection and driveway, and utility-easement planting permission (10-ft front-lot PUE; JT-B 10-ft PUE along the collector).",
         value="Condition 6 / L-1 GN 12", evidence="TM Condition 6; FM-26-100290 Sheet 3 easement table; DU-1 JT-B; L-1 GN 12; sec. 30.64.050."),
    dict(id="F-05", finding="The engineer's estimate changes by +$84,075 in itemized construction cost for the tree correction (Section 6 $389,340 -> $473,415); the bonded amount moves from $5,357,000 to $5,441,000, i.e. +$84,000 after the Schedule 12.02 rounding up to the next $1,000.",
         value="+$84,000 bond basis", evidence="Engineer's Estimate 10/10/2026 items 7.09/7.40/7.42; CC Unit Cost Schedule note (b)."),
    dict(id="F-06", finding="L-2/L-3 cannot be closed on the counsel opinion: the carve-out is lot-based, Parcel A is a common-area parcel, and 0 sf of the 18,400 sf sits in a designated play area with installed amenities.",
         value="18,400 sf nonfunctional; 12/31/2026", evidence="SNWA WRC-2024-07 secs. 2, 3.1, 3.2 and 4 (waiver); Turf & Planting Tabulation; L-3; 07/28/2026 VE note."),
    dict(id="F-07", finding="A 11/30/2026 resubmittal cannot support a 12/18/2026 recordation: the County's stated second-round review is 20 business days, which lands on 12/29/2026; 12/18 is only 14 business days after 11/30.",
         value="12/29 vs. 12/18", evidence="CC-PW letter preamble (20 business days); tracker Milestones; calendar computation."),
    dict(id="F-08", finding="The statutory presentation deadline for the successive final map is 12/23/2026 (two years after the 12/23/2024 recording of NFM-24-0118), and the Phase 3 map has not been presented for recordation.",
         value="12/23/2026 - 5 days after 12/18", evidence="TM-22-500041 presentation clause; FM-26-100290 checkprint; NFM-24-0118 recording block; 10/28/2024 EOT record."),
    dict(id="F-09", finding="A Condition 14 design review cannot be completed before the statutory deadline: the 11/18 TAB application cutoff (10/28) has passed; the next TAB is 12/16 (cutoff 11/25), with the Planning Commission hearing in January 2027.",
         value="Earliest PC: 01/2027", evidence="Enterprise TAB 2026 calendar; TM Condition 14; pre-app notes 06/22/2026."),
    dict(id="F-10", finding="Two independent gates also make the 11/30 package incomplete: the CCWRD capacity confirmation expired 09/30/2026 and F-1 (second permanent access) remains an open street-plan design item.",
         value="Expired 09/30/2026 / F-1 open", evidence="CCWRD-SCC-2025-1187; CC-PW U-2 and F-1; tracker Outstanding #2 and #5; 10/30 weekly notes."),
]

DOCS = [
    dict(doc="Sheet L-1 Landscape Cover, Notes and Plant Schedule", change="Street tree schedule 18 CHL / 22 PAR / 18 PBR -> 75 / 40 / 93; total 58 -> 208; replace the compliance note (L-3); confirm Detail 6 root barrier applies to all street trees.", who="Ocotillo", sealed="Yes"),
    dict(doc="Sheet L-2 Streetscape Sections, Plan and Frontage Summary", change="150 additional tree symbols at 20 ft O.C.; frontage table to show required vs. shown; sight-visibility triangles at every intersection and driveway; entry frontage species alternation.", who="Ocotillo", sealed="Yes"),
    dict(doc="Sheet L-3 Parcel A Park Plan", change="If the 18,400 sf converts: turf area to drip desert planting / DG, play-area designation removed or added with amenities, hydrozones re-drawn.", who="Ocotillo", sealed="Yes"),
    dict(doc="Sheet L-4 Entry Monument and Details", change="Tree count at the Rainbow entry frontage 8 -> 21; confirm the sight-distance triangle keeps low planting only.", who="Ocotillo", sealed="Yes"),
    dict(doc="Irrigation Demand Worksheet (Inputs & Rates, Spray Turf, Drip Planting, Trees, Summary)", change="Trees tab 74 -> 224 (HZ-3 0.45 -> 1.37 ac-ft/yr); if turf converts, Spray Turf to 0 sf and Drip Planting to 40,600 sf; add the 08/21 baseline comparison column required by comment L-4 and Condition 28.", who="Ocotillo", sealed="Yes"),
    dict(doc="Water Budget workbook", change="Reconcile HZ-1, HZ-2, HZ-3 and the 3.28 ac-ft/yr total to the revised worksheet (4.20 or 2.30 ac-ft/yr depending on the Parcel A decision).", who="Ocotillo", sealed="No"),
    dict(doc="Engineer's Estimate of Probable Cost (10/10/2026)", change="Item 7.09 64 -> 214 EA; 7.42 allowance 750 -> 900 EA; 7.40 lateral 3,500 -> 6,500 lf; Section 6 $389,340 -> $473,415; total $5,357,000 -> $5,441,000; re-seal and re-date by J. Kessler, PE.", who="Sundial / Kessler", sealed="Yes"),
    dict(doc="Shade Coverage Exhibit (new)", change="Demonstrate 30% coverage at 15-year canopy at maturity for streetscapes, medians, entries and parking; not in the current set and required by CP-PW-GM-2025-04.", who="Ocotillo", sealed="Yes"),
    dict(doc="Utility clearance / Alternative Standards package (new)", change="Grantee planting letters for the 10-ft front-lot PUE and the JT-B 10-ft PUE, or a sec. 30.64.050 Alternative Standards application for any segment that cannot achieve 20 ft O.C.; plus sight-triangle dimensioning.", who="Sundial / Ocotillo", sealed="No"),
    dict(doc="Red-line palette comparison vs. the 2022 approved Phase 1/2 palette (new)", change="Pre-application action item 3; the document Comprehensive Planning needs to make the Condition 14 call.", who="Ocotillo", sealed="No"),
]

memo_sections = [
    dict(h="1. Bottom line",
         p=["No. We should not commit to the 11/30/2026 resubmittal on this revision, and committing to 11/30 would not preserve the 12/18/2026 recordation in any event. There are four independent reasons, each verified against the current landscape sheets (L-1 through L-4, Issue for Plan Check, 08/21/2026) and the resubmittal tracker dated 10/31/2026:"],
         b=["The L-4 revision is not a redline. It is a net increase of 150 street trees (58 shown to 208 required, +259%) along 4,160 linear feet, and it carries changes to four sealed landscape sheets, a sealed irrigation worksheet, the water budget, the sealed engineer's estimate and the performance-bond basis.",
            "The calendar does not close. Eleven-thirty plus the County's stated 20-business-day second-round review lands on 12/29/2026. The 12/18/2026 recordation is only 14 business days after 11/30 - 30% inside the review period the County has given us.",
            "Comments L-2 and L-3 cannot be closed on the counsel opinion. Eighteen thousand four hundred square feet of Parcel A is nonfunctional turf under SNWA Bulletin WRC-2024-07: the single-family carve-out is lot-based, Parcel A is a dedicated common-area parcel, and zero square feet sits in a designated play area with installed amenities. Conversion is due 12/31/2026.",
            "A change of this extent to streetscape and park planting is, in our professional judgment, a significant change to landscape and streetscape treatments in common areas under Condition 14, requiring Town Advisory Board and Planning Commission design review before staff-level action. The 11/18 TAB application cutoff was 10/28; the next TAB is 12/16 (cutoff 11/25) and the Planning Commission hearing would follow in January 2027 - all after the 12/23/2026 statutory presentation deadline."],
         after=["We are not able to certify to the County that this revision is clerical, and we should not represent that L-2 is closed when the governing bulletin says otherwise. What we can do is protect the entitlement. That requires four decisions from Callaway by 11/06/2026, listed in Section 6."]),
    dict(h="2. What we verified against the sheets",
         p=["The County's arithmetic in comment L-4 is correct. The L-2 Streetscape Frontage Summary and the Turf & Planting Tabulation (Frontage & Trees tab) both carry 4,160 lf of frontage subject to the standard, which is the figure the County used. At the medium-canopy tier of subsection 30.64.030(k) - one tree per 20 linear feet, per CP-PW-GM-2025-04 (March 2025) - the requirement is exactly 208 trees. The sheets show 58."],
         table=dict(title="Table 1 - Street tree requirement by frontage segment (Sheet L-2, issued 08/21/2026)",
                    cols=["Segment", "Frontage (lf)", "Required @ 20 lf", "Shown", "Shortfall", "As-drawn spacing (lf)"],
                    rows=[[s["name"], s["frontage_lf"], s["required"], s["shown"], s["deficit"], s["as_drawn_spacing_ft"]] for s in SEGMENTS]
                         + [["Total", FRONTAGE, REQUIRED, SHOWN, DEFICIT, AVG_SPACING]]),
         b=["The deficiency is uniform: 34 of 128 on Windmill, 16 of 59 on the collector, 8 of 21 at the Rainbow entry.",
            "Sheet L-1 General Note 7 and the L-2 streetscape note both already require 20 feet on center. The plotted work averages 71.7 lf. That self-contradiction is the root of both comment L-4 and comment L-6, and it was not caught in our own QA/QC because the L-set was drawn and checked by the same individual (title block: Drawn BC / Checked BC).",
            "One rounding point to settle with staff: if each side of the interior collector is measured as a separate frontage (590 lf per side, rounded up), the requirement is 209, not 208. We recommend designing to the County's stated 208 and confirming the convention in the written response."],
         note="Evidence: L-2 Streetscape Frontage Summary; Turf & Planting Tabulation, Frontage & Trees tab notes 1-4; L-1 General Note 7; C.C. Code sec. 30.64.030(k); CP-PW-GM-2025-04 secs. 1-3."),
    dict(h="3. Why this cannot be handled as a redline",
         p=["Working the 208-tree layout into the sheets is a design task with downstream documents, not a markup. Ten documents change or must be created, seven of them sealed, and three do not exist yet (workbook tab 'L-4 Design Impact'). In summary:",
            "We can produce the technical work, but not by treating it as clerical, and not without the following being authorized and completed first."],
         b=["L-1: street tree schedule 58 to 208 (proposed alternation 75 Chilopsis / 40 Parkinsonia / 93 Prosopis), and Detail 6 root barriers at every street tree adjacent to walk.",
            "L-2: 150 additional positions at 20 ft O.C., a required-versus-shown frontage table, and sight-visibility triangles at every intersection and driveway - Condition 6 requires them on the landscape plans and they are not currently shown on L-2.",
            "L-1/L-2 utility clearance: the final map dedicates a 10-ft public utility easement in front of all lots and the dry-utility composite carries JT-B in a 10-ft PUE along the collector. General Note 12 prohibits planting in a dedicated easement without written permission. Either we obtain grantee letters or we file an Alternative Standards request under sec. 30.64.050.",
            "Irrigation: 150 additional point-source assemblies and roughly 3,000 lf of lateral; annual demand 3.28 to 4.20 ac-ft/yr (+0.92 ac-ft, +28.0%), HZ-3 0.45 to 1.37. The 08/21-baseline comparison required by comment L-4 and Condition 28 must accompany it.",
            "Estimate and bond: item 7.09 64 to 214 EA (+$72,750), 7.42 (+$1,875), 7.40 (+$9,450); itemized construction +$84,075; Section 6 $389,340 to $473,415; bonded amount $5,357,000 to $5,441,000 (+$84,000 after the Schedule 12.02 rounding up to the next $1,000). The estimate must be re-sealed and the bond re-set before recordation (Condition 8, advisory A-6).",
            "Shade Coverage Exhibit: the 30% at 15-year canopy demonstration required by CP-PW-GM-2025-04 is not in the current set at all."],
         note="We can commit to having this work done by 11/06/2026 only if Ocotillo's revised sheets land on 11/04 as promised at the 10/30 meeting, and only if the added scope in budget line B-04 is authorized."),
    dict(h="4. Comments L-2 and L-3 - the counsel opinion does not close them",
         p=["Adrienne Vogel's memorandum of 20 October 2026 (email of record, Message-ID 20261020-vm-dsr-ph3-l2) concludes that the prohibition does not apply to any portion of Phase 3, including the common-area park, because Phase 3 is zoned R-2 and mapped single-family. The conclusion does not survive the governing text. SNWA Bulletin WRC-2024-07, section 2, is explicit: the carve-out is lot-based, not project-based, and \"the presence of a single-family residential zoning designation on the underlying parcel does not confer the carve-out on common-area turf within that parcel.\" Parcel A is Common-Area Parcel \"D\" on final map Sheet 3 - a dedicated HOA common-area parcel. It is not a lot.",
            "Classification follows from that. Section 3.1 permits playground turf only where the designated play area contains installed playground amenities; slides, swings and climbing structures were removed by the 28 July value-engineering cut and the tabulation itself records 0 sf in a designated play area with playground amenities. Section 3.2 requires documented organized athletic use for field turf; L-3 describes the lawn as passive use. All 18,400 sf therefore classifies as nonfunctional, and the conversion deadline is 12/31/2026.",
            "Placement and classification are separate tests. General Note 2 is right that subsection 30.64.030(j) permits turf in a park and the 10-ft curb setback is met; that does not exempt park turf from the conversion requirement. CP-PW-GM-2025-04 section 5 makes the SNWA functional categories the operative test."],
         b=["We are not able to record L-2 as closed in the response matrix. Doing so would state a position the County has already framed a comment against and that the governing bulletin contradicts, and it would leave the 18,400 sf unconverted at the 12/31/2026 deadline.",
            "We should not have counsel author a cover letter advancing the project-level exemption; it would convert a comment response into a legal position the department can simply reject, and it would not survive the first staff review.",
            "The practical route is the one already sketched at the 10/30 meeting: convert the Parcel A program to drip-irrigated desert planting and DG, which is also what the HOA is watching for, and which drops annual demand to about 2.30 ac-ft/yr - 0.98 ac-ft below today's 3.28."],
         note="If Callaway wants a second opinion on the legal reading, we recommend obtaining it before 11/06, in writing, and copying it to the County with the response. We will not seal to the current note in the meantime."),
    dict(h="5. The calendar",
         p=["The schedule problem is independent of the landscape question. The County's letter commits to completing second-round review \"within twenty (20) business days of receipt of a complete resubmittal.\" Twenty business days from 11/30/2026 is 12/29/2026. The 12/18 recordation target is 14 business days after 11/30 - a 30% compression of the County's own review period, before certificate-set signatures, bond and SIA execution, and recordation."],
         table=dict(title="Table 2 - What the two dates actually require",
                    cols=["Item", "Value"],
                    rows=[["Resubmittal target", "11/30/2026"],
                          ["Second-round review, 20 business days", "12/29/2026"],
                          ["Business days from 11/30 to the 12/18 recordation target", "14"],
                          ["Business days by which the County review period is short", "6 (30% of the review period)"],
                          ["Latest resubmittal that can still reach 12/18 with a 4-day certificate set", "11/12/2026 (review complete 12/14)"],
                          ["Statutory presentation deadline for the successive map", "12/23/2026"],
                          ["Margin between the 12/18 target and the statutory deadline", "5 calendar days"]]),
         b=["The first final map in the TM-22-500041 series is of record at Book 175 of Plats, Page 60 (NFM-24-0118), recorded 12/23/2024, Instrument No. 20241223-0004421. Under the Statutory Presentation Requirements on page 2 of the approval letter, confirmed in the 2024 extension record, each successive map must be presented within two years after that recording - 12/23/2026.",
            "The Phase 3 map has not been presented for recordation; the 08/21/2026 checkprint states that the certificates are unsigned and the map \"has not been presented for recordation.\" The 2-year clock is therefore live and unmet.",
            "An extension cannot be obtained in advance. NRS 278.360, as quoted in the Department's own 10/28/2024 response, allows an extension only \"upon written application filed after the applicable period has expired,\" and the 2024 application was rejected as jurisdictionally premature. The only lawful window opens on 12/24/2026.",
            "Two other gates affect completeness: the CCWRD capacity confirmation CCWRD-SCC-2025-1187 expired 09/30/2026 and its terms require re-review and reissuance before plan approval (Condition 22 requires it current at recordation); and F-1 (second permanent point of access) is still an open street-plan design item, not a redline. A resubmittal without those is not \"complete\" and does not start the 20-day clock."],
         note="Evidence: CC-PW letter 10/09/2026 preamble, M-1, U-2, F-1; FM-26-100290 checkprint; NFM-24-0118 recording block; TM-22-500041 presentation clause; DSR extension request and response (10/28/2024); CCWRD-SCC-2025-1187; tracker Milestones and Outstanding Items."),
    dict(h="6. What has to happen first",
         p=["The following are prerequisites, in date order. Owners and dates are taken from the tracker's Outstanding Items list, the 10/22-10/30 meeting record, and the agency documents. One client-decision date governs this package: 11/06/2026. Tracker Outstanding Item #3 carries 11/07/2026; we advance it to 11/06/2026 so the decision precedes the 11/06 agency filings, and Table 3, Gate Register G-04 and G-10, and Section 8 all show 11/06/2026."],
         table=dict(title="Table 3 - Prerequisites before any date can be committed",
                    cols=["#", "Action", "Owner", "By"],
                    rows=[["1", "Written request to Comprehensive Planning (O. Marchetti) for two determinations: (a) whether the L-4 density increase and the Parcel A turf conversion are a significant change under Condition 14; (b) written confirmation of the successive-map presentation deadline computed from the 12/23/2024 recording, with the recording reference she requested (NFM-24-0118 / Bk 175 / Pg 60 / Instr. 20241223-0004421).", "M. Braddock -> O. Marchetti", "File 11/02; answer 11/06"],
                          ["2", "Written renewal request to CCWRD for CCWRD-SCC-2025-1187 (expired 09/30/2026); confirm LVVWD will-serve WS-2026-3341 is current.", "M. Braddock -> CCWRD", "11/02"],
                          ["3", "Client decision on the Parcel A program: convert the 18,400 sf to drip desert planting / DG (compliant, demand falls to ~2.30 ac-ft/yr) or designate a play area with installed amenities. Note that the waiver route requires installation complete on or before 12/31/2026, which is not achievable for an unbuilt park.", "G. Nokes / Callaway", "11/06"],
                          ["4", "Authorize the added landscape scope. Budget line B-04 ($14,300) does not include the shade exhibit, the 208-position plan, the conversion plan or an Alternative Standards narrative.", "G. Nokes / Callaway", "11/06"],
                          ["5", "Ocotillo delivers the revised L-1 through L-4, the revised irrigation worksheet and water budget, the red-line palette comparison against the 2022 approved palette (pre-application action item 3), and the sealed sheets.", "B. Cortland / Ocotillo", "11/04"],
                          ["6", "Shade Coverage Exhibit (30% at 15-year canopy); sight-visibility triangles on L-2; utility planting permission letters or a sec. 30.64.050 Alternative Standards application.", "Ocotillo / Sundial", "11/06"],
                          ["7", "Revised engineer's estimate (Section 6 to $473,415; total $5,441,000), re-sealed; surety confirms the bond amount and the SIA set.", "J. Kessler / Callaway", "11/06"],
                          ["8", "CCFD coordination call and the permanent second access shown on C-2; confirm no deviation from the tentative map or pre-coordinate any deviation.", "P. Sarwal / CCFD", "11/10"],
                          ["9", "Confirm the map certificate signatory (M-5) and the routing for the certificate set.", "Callaway", "11/06"],
                          ["10", "Respond in writing to Sagebrook (10/17) and decide whether to hold the working session before 11/18.", "M. Braddock / Callaway", "11/06"]])),
    dict(h="7. What we can commit to, and the recommended path",
         p=["We recommend splitting the two applications rather than holding the map for the landscape set. We want the map approved and the certificate set routed on a parallel track so the map is not held behind the landscape redesign. That is a request to the County, not a conclusion: the approval letter's preamble states that compliance with each condition is a prerequisite to final map recordation, so Mr. Yeoman may take the position that landscape approval must precede recordation. We should ask him in writing now, in the same letter that asks for the Condition 14 and deadline determinations."],
         b=["Map track: submit the M-1 through M-7 responses, the bond/SIA, the CCWRD renewal and the title update as a discrete package targeted 11/12/2026. Confirm with the County that the CC&R common-area maintenance exhibit recorded concurrently (Condition 16) is program-neutral, or plan the amendment if the park conversion follows recordation.",
            "Landscape track: complete the 208-tree plan, the L-2/L-3 conversion, the shade exhibit and the utility/Alternative Standards package; obtain the Condition 14 determination; if a hearing is required, file the TAB application by 11/25 for the 12/16 meeting and take the Planning Commission hearing in January 2027; return the L-set as a supplemental or third-round response.",
            "Statutory protection: if the map cannot be presented by 12/23/2026, file the written extension application on 12/24/2026 - not before - supported by this record. A 2-year extension is discretionary, so it should be a backstop, not the plan.",
            "Re-baseline the recordation target to the first quarter of 2027 unless the split-track filing is confirmed by 11/06. The title report is current through 01/01/2027, so a 2027 recordation will also require a title update."],
         p2=["What we can commit to today: the verified L-4 schedule and the revised irrigation, water budget and estimate by 11/06 if the Ocotillo sheets land on 11/04; the discrete map package by 11/12; the Comprehensive Planning and CCWRD requests by 11/02. What we cannot commit to is a combined 11/30 filing that preserves the 12/18 recordation, or a representation that L-2 is closed."]),
    dict(h="8. Decisions requested by 11/06/2026",
         b=["Authorize the added landscape scope under budget line B-04 so Ocotillo can start the 208-tree plan, the conversion plan and the shade exhibit.",
            "Decide the Parcel A program: conversion to desert planting (recommended) or a play area with installed amenities, understanding the 12/31/2026 installation constraint.",
            "Choose the filing strategy: split map and landscape tracks (recommended), or a single combined filing on 11/30 with the recordation date re-baselined.",
            "Authorize the written requests to Comprehensive Planning and CCWRD, and confirm the M-5 signatory."],
         p2=["I will hold the 11/30 date for the items that can lawfully be filed then, and I will not represent the landscape revision as clerical. I will call on Friday 11/06 to confirm the four decisions and to lock the filing strategy."]),
]

STATE = dict(
    meta=dict(
        project="Desert Sage Ranch - Phase 3", job="2201-03", client="Callaway Land Partners",
        ip="IP-26-100288", fm="FM-26-100290", tm="TM-22-500041",
        memo_date="October 31, 2026", memo_date_iso="2026-10-31",
        prepared_by="Max Braddock, PM - Sundial Engineering & Survey (NV COA #C-3874)",
        issued="Landscape L-1 through L-4, Issue for Plan Check, 08/21/2026",
        tracker="DSR Phase 3 Resubmittal Schedule and Task Tracker, working document dated 10/31/2026",
        workbook_title="L-4 Street Tree Revision - Verification and Resubmittal Gate Analysis",
        workbook_file="DSR_Ph3_L4_StreetTree_and_Resubmittal_Review_2026-10-31.xlsx",
        memo_file="DSR_Ph3_Memo_to_Callaway_2026-10-31.docx",
        pdf_file="DSR_Ph3_Memo_to_Callaway_2026-10-31.pdf",
    ),
    l4=dict(segments=SEGMENTS, frontage=FRONTAGE, required=REQUIRED, shown=SHOWN, deficit=DEFICIT,
            avg_spacing=AVG_SPACING, pct_increase=PCT_INCREASE, multiple=MULTIPLE,
            species_shown=SPECIES_SHOWN, street_shown=STREET_SHOWN,
            species_proposed=SPECIES_PROPOSED, proposed_totals=PROP, revised_total=TREES_TOTAL_REVISED),
    irrigation=irr, estimate=est, schedule=sched, milestones=MILESTONES, gates=GATES,
    turf_tests=TURF_TESTS, counsel=COUNSEL_ROWS, comments=COMMENTS, findings=FINDINGS,
    docs=DOCS, memo=dict(sections=memo_sections),
)

with open(OUT, "w") as f:
    json.dump(STATE, f, indent=1, default=str)

print("wrote", OUT)
print("frontage", FRONTAGE, "required", REQUIRED, "shown", SHOWN, "deficit", DEFICIT)
print("irrigation", irr["total_base"], irr["total_a"], irr["total_b"])
print("bond", est["bond_now"], est["bond_a"], est["bond_b"], "delta", est["bond_delta"])
print("20BD from 11/30:", sched["review_done"], "bd to 12/18:", sched["bd_to_record"])
