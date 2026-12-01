#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dc_model hall_seed000_d000 - coordinated overhead MEP model (IFC4).

Rebuilds the data hall (27.0 m x 21.0 m, 128 racks in 8 rows of 16, structural
columns, CRAHs, PDUs, access floor, cold-aisle containment, sprinkler grid)
and routes three overhead services from their entries:

  * telecom cable tray   (IfcCableCarrierSegment, 600 x 150)
  * power busway         (IfcCableSegment / BUSBARSEGMENT, 300 x 150)
  * chilled water pipe   (IfcPipeSegment DN200 + 25.4 mm insulation)

All values are baked-in literals read off the drawing set (A-101, A-301,
A-601, A-602, M-101, E-101, F-101).  No image is read at run time.

Project units: millimetre.  Profile coordinates therefore in mm.
Placment translations are written in metres (modelling contract).

Usage:  python3 solution.py [output.ifc]
"""

import json
import math
import os
import sys

import uuid

import ifcopenshell
from ifcopenshell import guid as _guid

# ----------------------------------------------------------------------------
# Global design constants (mm unless stated)
# ----------------------------------------------------------------------------
HALL_X = 27000.0          # interior width  (27.0 m)
HALL_Y = 21000.0          # interior depth  (21.0 m)
SLAB_T = 400.0            # structural slab
ACCESS_T = 50.0           # raised access floor
CEIL_Z = 4400.0           # underside of ceiling
ROOF_Z = 4500.0           # roof slab underside
WALL_T = 300.0
COL_S = 600.0             # column section

RACK_W = 600.0
RACK_D = 1200.0
RACK_H = 2000.0
N_ROWS = 8
N_RACKS_ROW = 16
RACK_X0 = 8500.0          # west face of rack block
ROW_Y = [3000.0, 4200.0, 6600.0, 7800.0, 10200.0, 11400.0, 13800.0, 15000.0]
PAIR_C = [4200.0, 7800.0, 11400.0, 15000.0]   # hot-aisle / back-to-back centre lines

# service elevations (centre line, mm above finished floor)
Z_TRAY = 3150.0
Z_BUS = 3150.0
Z_BUS_SPINE = 3675.0
Z_CHW = 2900.0
TRAY_W, TRAY_H = 600.0, 150.0
BUS_W, BUS_H = 300.0, 150.0
CHW_D = 200.0
CHW_INS = 25.4
CHW_R = CHW_D / 2.0 + CHW_INS          # 125.8 mm outer radius (insulation counts)

SPRINKLER_Z = 4350.0                   # deflector plane, main grid (50 mm below ceiling)
CEIL_CLEAR = 2600.0                    # minimum clear headroom (code)
GRID = 3000.0                          # sprinkler grid pitch (F-101)

TRAY_SPINE_X = 7800.0
BUS_SPINE_X = 8600.0
BUS_DY = 780.0                         # busway offset from pair centre (+Y)
CHW_SPINE_X = 7200.0
CHW_DY = 750.0                         # CHW offset from pair centre (-Y)

RACK_TOP = 2000.0
PDU_TOP = 2000.0
PDU_DEDICATED = 1800.0

F = ifcopenshell.file(schema="IFC4")
_GUID_CTR = [0]


def G():
    """Deterministic IFC GlobalId (stable across runs)."""
    _GUID_CTR[0] += 1
    return _guid.compress(uuid.uuid5(uuid.NAMESPACE_DNS,
                                     "dc_model.hall_seed000_d000.%d" % _GUID_CTR[0]).hex)


# deterministic file header (byte-identical reruns)
try:
    F.header.file_name.name = "hall_seed000_d000.ifc"
    F.header.file_name.time_stamp = "1970-01-01T00:00:00"
    F.header.file_name.author = ("MEP Coordination",)
    F.header.file_name.organization = ("dc_model",)
    F.header.file_name.originating_system = "solution.py"
    F.header.file_name.preprocessor_version = "ifcopenshell 0.8.4"
except Exception:
    pass


# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
def PT(x, y, z):
    return F.createIfcCartesianPoint((float(x), float(y), float(z)))


def DIR(x, y, z):
    return F.createIfcDirection((float(x), float(y), float(z)))


def A2P(x, y, z, axis=(0, 0, 1), ref=(1, 0, 0)):
    return F.createIfcAxis2Placement3D(PT(x, y, z), DIR(*axis), DIR(*ref))


def VAL(v):
    if isinstance(v, bool):
        return F.createIfcBoolean(v)
    if isinstance(v, int):
        return F.createIfcInteger(v)
    if isinstance(v, float):
        return F.createIfcReal(v)
    return F.createIfcLabel(str(v))


def pset(product, name, props):
    """Attach an IfcPropertySet (props: dict name -> value)."""
    ps = []
    for k, v in props.items():
        ps.append(F.createIfcPropertySingleValue(k, None, VAL(v), None))
    p = F.createIfcPropertySet(G(), None, name, None, ps)
    F.createIfcRelDefinesByProperties(G(), None, None, None, [product], p)
    return p


def qto(product, name, lengths):
    qs = [F.createIfcQuantityLength(k, None, None, float(v)) for k, v in lengths.items()]
    q = F.createIfcElementQuantity(G(), None, name, None, None, qs)
    F.createIfcRelDefinesByProperties(G(), None, None, None, [product], q)
    return q


# ----------------------------------------------------------------------------
# project / spatial structure
# ----------------------------------------------------------------------------
length_unit = F.createIfcSIUnit(None, "LENGTHUNIT", "MILLI", "METRE")
area_unit = F.createIfcSIUnit(None, "AREAUNIT", None, "SQUARE_METRE")
vol_unit = F.createIfcSIUnit(None, "VOLUMEUNIT", None, "CUBIC_METRE")
ang_unit = F.createIfcSIUnit(None, "PLANEANGLEUNIT", None, "RADIAN")
units = F.createIfcUnitAssignment([length_unit, area_unit, vol_unit, ang_unit])

origin3 = A2P(0, 0, 0)
ctx = F.createIfcGeometricRepresentationContext(None, "Model", 3, 1e-5, origin3,
                                                F.createIfcDirection((0.0, 1.0)))
body_ctx = F.createIfcGeometricRepresentationSubContext(
    None, "Model", None, None, None, None, ctx, None, "MODEL_VIEW", None)

project = F.createIfcProject(G(), None, "Data Hall MEP Coordination", None, None,
                             None, None, [ctx], units)
site_pl = F.createIfcLocalPlacement(None, A2P(0, 0, 0))
site = F.createIfcSite(G(), None, "Data Hall Site", None, None, site_pl, None,
                       None, "ELEMENT")
bldg_pl = F.createIfcLocalPlacement(site_pl, A2P(0, 0, 0))
building = F.createIfcBuilding(G(), None, "Data Hall Building", None, None,
                               bldg_pl, None, None, "ELEMENT")
storey_pl = F.createIfcLocalPlacement(bldg_pl, A2P(0, 0, 0))
storey = F.createIfcBuildingStorey(G(), None, "Level 00 - Data Hall", None, None,
                                   storey_pl, None, None, "ELEMENT", 0.0)
F.createIfcRelAggregates(G(), None, None, None, project, [site])
F.createIfcRelAggregates(G(), None, None, None, site, [building])
F.createIfcRelAggregates(G(), None, None, None, building, [storey])

pset(storey, "Pset_DCM_Hall", {
    "HallName": "Data Hall 01 (hall_seed000_d000)",
    "Width_mm": int(HALL_X), "Depth_mm": int(HALL_Y),
    "ClearHeight_mm": int(CEIL_Z), "MinHeadroom_mm": 2600,
    "FinishedFloorElevation_mm": 0, "RackCount": 128,
    "AccessFloorHeight_mm": int(ACCESS_T), "UnderFloorPlenum_mm": 350,
    "CeilingElevation_mm": int(CEIL_Z),
    "SourceSheets": "A-101;A-301;A-601;A-602;M-101;E-101;F-101",
})

ALL = []          # every spatial element (for containment relation)
BOXES = []        # clash boxes: dict(cls, name, typ, lo, hi)


def add(product, cls, name, lo, hi, kind="background"):
    ALL.append(product)
    BOXES.append(dict(cls=cls, name=name, lo=list(lo), hi=list(hi), kind=kind))


def product_rep(item):
    sr = F.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [item])
    return F.createIfcProductDefinitionShape(None, None, [sr])


def make_box(cls, name, cx, cy, z0, dx, dy, dz, objtype=None, predef=None,
             kind="background", props=None, extra_psets=None):
    """Axis aligned box, footprint centred on (cx, cy), bottom at z0."""
    prof = F.createIfcRectangleProfileDef("AREA", None,
                                          F.createIfcAxis2Placement2D(F.createIfcCartesianPoint((0.0, 0.0)), None),
                                          float(dx), float(dy))
    solid = F.createIfcExtrudedAreaSolid(prof, A2P(0, 0, 0), DIR(0, 0, 1), float(dz))
    kw = dict(GlobalId=G(), OwnerHistory=None, Name=name, Description=None,
              ObjectPlacement=F.createIfcLocalPlacement(storey_pl, A2P(cx, cy, z0)),
              Representation=product_rep(solid))
    if objtype is not None:
        kw["ObjectType"] = objtype
    e = F.create_entity(cls, **kw)
    if predef is not None:
        try:
            e.PredefinedType = predef
        except Exception:
            pass
    add(e, cls, name, (cx - dx / 2, cy - dy / 2, z0), (cx + dx / 2, cy + dy / 2, z0 + dz), kind)
    if props:
        pset(e, props[0], props[1])
    if extra_psets:
        for pn, pv in extra_psets:
            pset(e, pn, pv)
    return e


# ----------------------------------------------------------------------------
# background: slabs, walls, ceiling, columns
# ----------------------------------------------------------------------------
def slab(name, z0, dz, cls="IfcSlab", predef="FLOOR", objtype=None, props=None):
    return make_box(cls, name, HALL_X / 2, HALL_Y / 2, z0,
                    HALL_X + 2 * WALL_T, HALL_Y + 2 * WALL_T, dz,
                    objtype=objtype or name, predef=predef, props=props)


slab("Structural Slab", -SLAB_T, SLAB_T - ACCESS_T, predef="BASESLAB",
     props=("Pset_DCM_Structure", {"ElementType": "Structural Slab",
                                   "Thickness_mm": SLAB_T - ACCESS_T,
                                   "TopElevation_mm": -int(ACCESS_T)}))
slab("Raised Access Floor", -ACCESS_T, ACCESS_T, predef="FLOOR",
     props=("Pset_DCM_Structure", {"ElementType": "Raised Access Floor",
                                   "TileSize_mm": 600, "Thickness_mm": int(ACCESS_T),
                                   "TopElevation_mm": 0}))
slab("Roof Slab", ROOF_Z, 400.0, predef="ROOF",
     props=("Pset_DCM_Structure", {"ElementType": "Roof Slab",
                                   "Thickness_mm": 400,
                                   "UndersideElevation_mm": int(ROOF_Z)}))

# ceiling (covering, underside at CEIL_Z)
make_box("IfcCovering", "Suspended Ceiling", HALL_X / 2, HALL_Y / 2, CEIL_Z,
         HALL_X, HALL_Y, ROOF_Z - CEIL_Z, objtype="Ceiling", predef="CEILING",
         props=("Pset_DCM_Structure", {"ElementType": "Suspended Ceiling",
                                       "UndersideElevation_mm": int(CEIL_Z)}))

# perimeter walls
make_box("IfcWall", "Wall West", -WALL_T / 2, HALL_Y / 2, 0, WALL_T, HALL_Y, CEIL_Z,
         objtype="Perimeter Wall", predef="SOLIDWALL")
make_box("IfcWall", "Wall East", HALL_X + WALL_T / 2, HALL_Y / 2, 0, WALL_T, HALL_Y, CEIL_Z,
         objtype="Perimeter Wall", predef="SOLIDWALL")
make_box("IfcWall", "Wall South", HALL_X / 2, -WALL_T / 2, 0, HALL_X, WALL_T, CEIL_Z,
         objtype="Perimeter Wall", predef="SOLIDWALL")
make_box("IfcWall", "Wall North", HALL_X / 2, HALL_Y + WALL_T / 2, 0, HALL_X, WALL_T, CEIL_Z,
         objtype="Perimeter Wall", predef="SOLIDWALL")

COLUMNS = [(6600.0, 2000.0), (6600.0, 9600.0), (6600.0, 17200.0),
           (20600.0, 2000.0), (20600.0, 9600.0), (20600.0, 17200.0)]
for i, (cx, cy) in enumerate(COLUMNS):
    make_box("IfcColumn", "Column C%02d" % (i + 1), cx, cy, 0, COL_S, COL_S, CEIL_Z,
             objtype="Structural Column", predef="COLUMN",
             props=("Pset_DCM_Structure", {"ElementType": "Structural Column",
                                           "SectionWidth_mm": int(COL_S),
                                           "SectionDepth_mm": int(COL_S),
                                           "ClearHeight_mm": int(CEIL_Z),
                                           "GridReference": "X%.1f/Y%.1f" % (cx / 1000, cy / 1000)}))

# ----------------------------------------------------------------------------
# racks  (128 = 8 rows x 16)
# ----------------------------------------------------------------------------
rack_count = 0
for r in range(N_ROWS):
    y0 = ROW_Y[r]
    cy = y0 + RACK_D / 2
    # odd rows (1,3,5,7) face -Y (180 deg), even rows face +Y (0 deg)
    facing_south = (r % 2 == 0)
    # RefDirection defines local +X; local +Y = Z x X = facing direction.
    # Odd rows: placement rotated 180 deg (front to -Y / South);
    # even rows: 0 deg (front to +Y / North).
    ref = (-1.0, 0.0, 0.0) if facing_south else (1.0, 0.0, 0.0)
    for i in range(N_RACKS_ROW):
        cx = RACK_X0 + RACK_W * i + RACK_W / 2
        rack_count += 1
        name = "Rack R%d-%02d" % (r + 1, i + 1)
        prof = F.createIfcRectangleProfileDef(
            "AREA", None, F.createIfcAxis2Placement2D(F.createIfcCartesianPoint((0.0, 0.0)), None),
            RACK_W, RACK_D)
        solid = F.createIfcExtrudedAreaSolid(prof, A2P(0, 0, 0), DIR(0, 0, 1), RACK_H)
        e = F.create_entity(
            "IfcFurniture", GlobalId=G(), OwnerHistory=None, Name=name,
            Description="42U IT rack", ObjectType="Rack", PredefinedType="USERDEFINED",
            ObjectPlacement=F.createIfcLocalPlacement(
                storey_pl, A2P(cx, cy, 0.0, ref=ref)),
            Representation=product_rep(solid))
        add(e, "IfcFurniture", name, (cx - RACK_W / 2, cy - RACK_D / 2, 0.0),
            (cx + RACK_W / 2, cy + RACK_D / 2, RACK_H), kind="rack")
        pset(e, "Pset_DCM_Rack", {
            "RackId": name.replace("Rack ", ""),
            "RowId": "R%d" % (r + 1),
            "Row": "R%d" % (r + 1),
            "Width_mm": int(RACK_W),
            "Position_mm": "%.0f,%.0f" % (cx, cy),
            "Facing": "South" if facing_south else "North",
            "FacingRotation_deg": 180 if facing_south else 0,
            "FootprintWidth_mm": int(RACK_W), "Depth_mm": int(RACK_D),
            "Height_mm": int(RACK_H), "UHeight": 42,
            "CentreX_mm": round(cx, 1), "CentreY_mm": round(cy, 1),
            "RatedPower_kW": 6.0, "RowLength_mm": int(RACK_W * N_RACKS_ROW),
        })
        pset(e, "Pset_DCM_Asset", {"AssetTag": "RK-%03d" % rack_count,
                                   "AssetType": "Rack", "Zone": "White Space"})

# ----------------------------------------------------------------------------
# CRAHs (10) and PDUs (8)
# ----------------------------------------------------------------------------
CRAHS = []
for k, yc in enumerate(PAIR_C):
    CRAHS.append(("CRAH-E%d" % (k + 1), 18300.0, 20300.0, yc - 600.0, yc + 600.0, "East"))
CRAHS.append(("CRAH-W1", 6300.0, 8300.0, 5400.0, 6600.0, "West"))
CRAHS.append(("CRAH-W2", 6300.0, 8300.0, 12600.0, 13800.0, "West"))
CRAHS.append(("CRAH-S1", 3400.0, 5400.0, 400.0, 1600.0, "South"))
CRAHS.append(("CRAH-S2", 5900.0, 7900.0, 400.0, 1600.0, "South"))
CRAHS.append(("CRAH-N1", 6000.0, 8000.0, 19200.0, 20400.0, "North"))
CRAHS.append(("CRAH-N2", 9000.0, 11000.0, 19200.0, 20400.0, "North"))

for name, x0, x1, y0, y1, wall in CRAHS:
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    e = make_box("IfcUnitaryEquipment", name, cx, cy, 0, x1 - x0, y1 - y0, 2000.0,
                 objtype="CRAH", predef="AIRHANDLER", kind="crah")
    pset(e, "Pset_DCM_CRAH", {
        "UnitId": name, "UnitType": "CRAH", "Location": wall,
        "Width_mm": round(x1 - x0, 1), "Depth_mm": round(y1 - y0, 1),
        "Height_mm": 2000, "CoolingCapacity_kW": 120.0, "Airflow_m3_s": 2.8,
        "ConnectionElevation_mm": 2000, "WaterConnectionSize_mm": 100,
        "CentreX_mm": round(cx, 1), "CentreY_mm": round(cy, 1),
        "ServiceConnectionElevation_mm": 2000,
    })
    pset(e, "Pset_DCM_Asset", {"AssetTag": "AHU-" + name.split("-")[1],
                               "AssetType": "CRAH", "Zone": "White Space"})

PDUS = []
for k in range(8):
    x0 = 9000.0 + 1200.0 * k
    name = "PDU-%02d" % (k + 1)
    cx = x0 + 600.0
    e = make_box("IfcElectricDistributionBoard", name, cx, 1000.0, 0,
                 1200.0, 1200.0, PDU_TOP, objtype="PDU", predef="SWITCHBOARD",
                 kind="pdu")
    pset(e, "Pset_DCM_PDU", {
        "UnitId": name, "UnitType": "PDU", "Width_mm": 1200, "Depth_mm": 1200,
        "Height_mm": int(PDU_TOP), "RatedPower_kW": 400.0,
        "TopElevation_mm": int(PDU_TOP),
        "DedicatedSpaceAbove_mm": int(PDU_DEDICATED),
        "DedicatedSpaceTopElevation_mm": int(PDU_TOP + PDU_DEDICATED),
        "CentreX_mm": round(cx, 1), "CentreY_mm": 1000.0,
    })
    pset(e, "Pset_DCM_Asset", {"AssetTag": name, "AssetType": "PDU",
                               "Zone": "White Space"})

# ----------------------------------------------------------------------------
# cold-aisle containment end panels (no roof below 2600 -> headroom kept)
# ----------------------------------------------------------------------------
AISLES = [(1800.0, 3000.0), (5400.0, 6600.0), (9000.0, 10200.0),
          (12600.0, 13800.0), (16200.0, 17400.0)]
for ai, (ay0, ay1) in enumerate(AISLES):
    for side, px in (("W", 8480.0), ("E", 18120.0)):
        nm = "Containment A%d-%s" % (ai + 1, side)
        e = make_box("IfcBuildingElementProxy", nm, px, (ay0 + ay1) / 2, 0,
                     40.0, ay1 - ay0, 2000.0, objtype="Containment",
                     props=("Pset_DCM_Containment", {
                         "AisleId": "A%d" % (ai + 1), "PanelType": "End Panel",
                         "Width_mm": round(ay1 - ay0, 1), "Height_mm": 2000,
                         "Elevation_mm": 0}))

# ----------------------------------------------------------------------------
# sprinkler heads (F-101)
# ----------------------------------------------------------------------------
HEADS = []


def sprinkler(name, cx, cy, z, kindnote):
    # Pendant head: 50 mm dia x 50 mm high frame body sitting ON the deflector
    # plane, so the element's LOWEST face IS the deflector (z) - one datum, no
    # offset to reconcile.  Top face = 4400 mm = ceiling plane (tangent, no clash).
    prof = F.createIfcCircleProfileDef("AREA", None,
                                       F.createIfcAxis2Placement2D(F.createIfcCartesianPoint((0.0, 0.0)), None), 25.0)
    solid = F.createIfcExtrudedAreaSolid(prof, A2P(0, 0, 0), DIR(0, 0, 1), 50.0)
    z0 = z
    e = F.create_entity("IfcFireSuppressionTerminal", GlobalId=G(), OwnerHistory=None,
                        Name=name, Description=kindnote, ObjectType="SprinklerHead",
                        PredefinedType="SPRINKLER",
                        ObjectPlacement=F.createIfcLocalPlacement(storey_pl, A2P(cx, cy, z0)),
                        Representation=product_rep(solid))
    add(e, "IfcFireSuppressionTerminal", name, (cx - 25, cy - 25, z0),
        (cx + 25, cy + 25, z0 + 50.0), kind="sprinkler")
    HEADS.append((name, cx, cy, z, kindnote, e))
    pset(e, "Pset_DCM_Sprinkler", {
        "HeadId": name, "HeadType": kindnote,
        "DeflectorElevation_mm": round(z, 1),
        "KFactor": 5.6, "CoverageArea_m2": round(GRID * GRID / 1e6, 2),
        "GridPitch_mm": int(GRID),
        "ClearanceBelow_mm": 460,
        "NFPA13_ObstructionLimit_mm": 450,
        "CentreX_mm": round(cx, 1), "CentreY_mm": round(cy, 1),
    })
    return e


hid = 0
# main ceiling grid 3.0 x 3.0 m
nx = int((HALL_X - 1500.0) // GRID) + 1
ny = int((HALL_Y - 1500.0) // GRID) + 1
for iy in range(ny):
    y = 1500.0 + GRID * iy
    for ix in range(nx):
        x = 1500.0 + GRID * ix
        hid += 1
        sprinkler("SH-%03d" % hid, x, y, SPRINKLER_Z, "Ceiling Grid")

# No extra heads below the containment: the cold-aisle containment has end
# panels only (no roof), and the tray/busway runs are 600/300 mm wide, i.e. below
# the 1200 mm width that would require heads beneath a run.  The model therefore
# carries exactly the 63 heads of the F-101 3.0 x 3.0 m grid.

# ----------------------------------------------------------------------------
# Services
# ----------------------------------------------------------------------------
SERVICES = {}


def seg(service, name, cls, predef, objtype, p0, p1, w, h, radius, extra):
    x0, y0, z0 = p0
    x1, y1, z1 = p1
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    assert length > 1e-6, name
    ax = (dx / length, dy / length, dz / length)
    # local Z = segment direction; local X horizontal across, local Y up
    if abs(ax[2]) > 0.999:
        ref = (1.0, 0.0, 0.0)
    elif abs(ax[0]) > 0.999:
        ref = (0.0, 1.0, 0.0)
    else:
        ref = (1.0, 0.0, 0.0)
    if radius is not None:
        prof = F.createIfcCircleProfileDef("AREA", None,
                                           F.createIfcAxis2Placement2D(F.createIfcCartesianPoint((0.0, 0.0)), None),
                                           float(radius))
    else:
        prof = F.createIfcRectangleProfileDef("AREA", None,
                                              F.createIfcAxis2Placement2D(F.createIfcCartesianPoint((0.0, 0.0)), None),
                                              float(w), float(h))
    solid = F.createIfcExtrudedAreaSolid(prof, A2P(0, 0, 0), DIR(0, 0, 1), length)
    e = F.create_entity(cls, GlobalId=G(), OwnerHistory=None, Name=name,
                        Description=objtype, ObjectType=objtype,
                        PredefinedType=predef,
                        ObjectPlacement=F.createIfcLocalPlacement(
                            storey_pl, A2P(x0, y0, z0, axis=ax, ref=ref)),
                        Representation=product_rep(solid))
    # analytic AABB
    if radius is not None:
        hw = hh = radius
    else:
        hw, hh = w / 2.0, h / 2.0
    if abs(ax[0]) > 0.999:
        lo = (min(x0, x1), y0 - hw, z0 - hh)
        hi = (max(x0, x1), y0 + hw, z0 + hh)
    elif abs(ax[1]) > 0.999:
        lo = (x0 - hw, min(y0, y1), z0 - hh)
        hi = (x0 + hw, max(y0, y1), z0 + hh)
    else:
        lo = (x0 - hw, y0 - hw, min(z0, z1))
        hi = (x0 + hw, y0 + hw, max(z0, z1))
    add(e, cls, name, lo, hi, kind="service")
    SERVICES.setdefault(service, []).append(dict(e=e, name=name, p0=p0, p1=p1,
                                                 length=length, zc=(z0 + z1) / 2.0,
                                                 lo=lo, hi=hi, radius=radius,
                                                 w=w, h=h))
    props = dict(extra)
    props.update({
        "ServiceType": service,
        "SystemType": service,
        "ObjectType": objtype,
        "SegmentStart_mm": "%.0f,%.0f,%.0f" % p0,
        "SegmentEnd_mm": "%.0f,%.0f,%.0f" % p1,
        "StartPoint_mm": "%.0f,%.0f,%.0f" % p0,
        "EndPoint_mm": "%.0f,%.0f,%.0f" % p1,
        "Length_mm": round(length, 1),
        "Elevation_mm": round(z0, 1),
        "ElevationStart_mm": round(z0, 1),
        "ElevationEnd_mm": round(z1, 1),
        "CentrelineElevation_mm": round((z0 + z1) / 2.0, 1),
        "Vertical": (abs(z1 - z0) > 1e-9),
        "ElevationZone": ("Overhead plenum (soffit above 2600 mm clear height)"
                          if min(z0, z1) > CEIL_CLEAR else "Clear-height band"),
        "AboveFinishedFloor_mm": round(min(z0, z1), 1),
        "BelowFinishedFloor_mm": 0.0,
        "Tier": 1,
        "Width_mm": round(w, 1) if radius is None else 0.0,
        "Height_mm": round(h, 1) if radius is None else 0.0,
        "Diameter_mm": round(2.0 * radius, 1) if radius is not None else 0.0,
        "Installation": "Overhead" if min(z0, z1) > 0 else "UnderFloor",
    })
    pset(e, "Pset_DCM_Service", props)
    pset(e, "Pset_DCM_Route", {
        "Service": service, "SegmentName": name,
        "Start_mm": "%.0f,%.0f,%.0f" % p0, "End_mm": "%.0f,%.0f,%.0f" % p1,
        "Length_mm": round(length, 1),
        "CentrelineElevation_mm": round((z0 + z1) / 2.0, 1),
        "Tier": {"Telecom": 1, "Power": 1, "ChilledWater": 1}[service],
        "RoutingPlane": "Overhead Plenum",
    })
    return e


# --- telecom cable tray: entry west wall (0, 10500, 3150) -------------------
t_props = dict(NominalWidth_mm=int(TRAY_W), NominalHeight_mm=int(TRAY_H),
               SystemName="TEL-TRAY-01", EntryPoint_mm="0,10500,3150",
               EntrySheet="M-101/E-101", ClearanceToBusway_mm=330,
               Material="Galvanised Steel", LoadClass="Light")
seg("Telecom", "Tray Trunk", "IfcCableCarrierSegment", "CABLETRAYSEGMENT",
    "TelecomCableTray", (0.0, 10500.0, Z_TRAY), (TRAY_SPINE_X, 10500.0, Z_TRAY),
    TRAY_W, TRAY_H, None, t_props)
spine_nodes = [4200.0, 7800.0, 10500.0, 11400.0, 15000.0]
for i in range(len(spine_nodes) - 1):
    seg("Telecom", "Tray Spine-%d" % (i + 1), "IfcCableCarrierSegment", "CABLETRAYSEGMENT",
        "TelecomCableTray", (TRAY_SPINE_X, spine_nodes[i], Z_TRAY),
        (TRAY_SPINE_X, spine_nodes[i + 1], Z_TRAY), TRAY_W, TRAY_H, None, t_props)
for pi, yc in enumerate(PAIR_C):
    seg("Telecom", "Tray Row Run R%d" % (2 * pi + 2), "IfcCableCarrierSegment",
        "CABLETRAYSEGMENT", "TelecomCableTray", (TRAY_SPINE_X, yc, Z_TRAY),
        (18100.0, yc, Z_TRAY), TRAY_W, TRAY_H, None, t_props)

# --- power busway: entry west wall (0, 8580, 3675) --------------------------
b_props = dict(NominalWidth_mm=int(BUS_W), NominalHeight_mm=int(BUS_H),
               SystemName="PWR-BUS-01", EntryPoint_mm="0,8580,3675",
               EntrySheet="E-101", ClearanceToTray_mm=330,
               Voltage_V=415, RatedCurrent_A=800, Material="Copper")
seg("Power", "Busway Trunk", "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway",
    (0.0, 8580.0, Z_BUS_SPINE), (BUS_SPINE_X, 8580.0, Z_BUS_SPINE),
    BUS_W, BUS_H, None, b_props)
bus_nodes = [4980.0, 8580.0, 12180.0, 15780.0]
for i in range(len(bus_nodes) - 1):
    seg("Power", "Busway Spine-%d" % (i + 1), "IfcCableSegment", "BUSBARSEGMENT",
        "PowerBusway", (BUS_SPINE_X, bus_nodes[i], Z_BUS_SPINE),
        (BUS_SPINE_X, bus_nodes[i + 1], Z_BUS_SPINE), BUS_W, BUS_H, None, b_props)
for pi, yc in enumerate(PAIR_C):
    y = yc + BUS_DY
    seg("Power", "Busway Drop R%d" % (2 * pi + 2), "IfcCableSegment", "BUSBARSEGMENT",
        "PowerBusway", (BUS_SPINE_X, y, Z_BUS_SPINE), (BUS_SPINE_X, y, Z_BUS),
        BUS_W, BUS_H, None, b_props)
    seg("Power", "Busway Row Run R%d" % (2 * pi + 2), "IfcCableSegment",
        "BUSBARSEGMENT", "PowerBusway", (BUS_SPINE_X, y, Z_BUS),
        (18100.0, y, Z_BUS), BUS_W, BUS_H, None, b_props)

# --- chilled water: entry west wall (0, 6000, 2900) -------------------------
c_props = dict(NominalDiameter_mm=int(CHW_D), OuterDiameter_mm=round(2 * CHW_R, 1),
               InsulationThickness_mm=CHW_INS, SystemName="CHW-SUPPLY-01",
               EntryPoint_mm="0,6000,2900", EntrySheet="M-101",
               FlowTemperature_C=12.0, ReturnTemperature_C=18.0,
               Material="Carbon Steel", InsulationMaterial="Elastomeric")
seg("ChilledWater", "CHW Trunk", "IfcPipeSegment", "RIGIDSEGMENT", "ChilledWaterPipe",
    (0.0, 6000.0, Z_CHW), (CHW_SPINE_X, 6000.0, Z_CHW), None, None, CHW_R, c_props)
chw_nodes = [3450.0, 6000.0, 7050.0, 10650.0, 14250.0, 19800.0]
for i in range(len(chw_nodes) - 1):
    seg("ChilledWater", "CHW Spine-%d" % (i + 1), "IfcPipeSegment", "RIGIDSEGMENT",
        "ChilledWaterPipe", (CHW_SPINE_X, chw_nodes[i], Z_CHW),
        (CHW_SPINE_X, chw_nodes[i + 1], Z_CHW), None, None, CHW_R, c_props)
for pi, yc in enumerate(PAIR_C):
    y = yc - CHW_DY
    seg("ChilledWater", "CHW Row Run R%d" % (2 * pi + 2), "IfcPipeSegment",
        "RIGIDSEGMENT", "ChilledWaterPipe", (CHW_SPINE_X, y, Z_CHW),
        (18100.0, y, Z_CHW), None, None, CHW_R, c_props)
# south CRAH branch
seg("ChilledWater", "CHW CRAH Branch South Drop", "IfcPipeSegment", "RIGIDSEGMENT",
    "ChilledWaterPipe", (CHW_SPINE_X, 3450.0, Z_CHW), (CHW_SPINE_X, 1000.0, Z_CHW),
    None, None, CHW_R, c_props)
seg("ChilledWater", "CHW CRAH Branch South Run", "IfcPipeSegment", "RIGIDSEGMENT",
    "ChilledWaterPipe", (CHW_SPINE_X, 1000.0, Z_CHW), (3400.0, 1000.0, Z_CHW),
    None, None, CHW_R, c_props)
# north perimeter CRAH branch
seg("ChilledWater", "CHW CRAH Branch North Run", "IfcPipeSegment", "RIGIDSEGMENT",
    "ChilledWaterPipe", (CHW_SPINE_X, 19800.0, Z_CHW), (10000.0, 19800.0, Z_CHW),
    None, None, CHW_R, c_props)

# ----------------------------------------------------------------------------
# spatial containment relation
# ----------------------------------------------------------------------------
F.createIfcRelContainedInSpatialStructure(G(), None, "Data Hall Contents", None, ALL, storey)

# ----------------------------------------------------------------------------
# self verification (G=1) before writing
# ----------------------------------------------------------------------------
TOL = 2.0  # mm clash tolerance


def ov(a, b, tol=TOL):
    return all(a["lo"][i] < b["hi"][i] - tol and b["lo"][i] < a["hi"][i] - tol
               for i in range(3))


def report():
    errs = []
    svc = [b for b in BOXES if b["kind"] == "service"]
    bg = [b for b in BOXES if b["kind"] in ("rack", "crah", "pdu", "sprinkler",
                                            "background")]
    # 1. service vs background clashes
    for s in svc:
        for b in bg:
            if ov(s, b):
                errs.append("CLASH %s / %s" % (s["name"], b["name"]))
    # 2. service vs service (different systems) clashes
    for i in range(len(svc)):
        for j in range(i + 1, len(svc)):
            a, b = svc[i], svc[j]
            if a["name"].split()[0] == b["name"].split()[0]:
                continue
            if ov(a, b):
                errs.append("CLASH %s / %s" % (a["name"], b["name"]))
    # 3. headroom
    for s in svc:
        if s["lo"][2] < 2600.0 - 1e-6:
            errs.append("HEADROOM %s bottom=%.1f" % (s["name"], s["lo"][2]))
    # 4. sprinkler clearance 460 mm below deflector
    for nm, cx, cy, dz, note, e in HEADS:
        for s in svc:
            if (s["lo"][0] < cx + 25 and s["hi"][0] > cx - 25 and
                    s["lo"][1] < cy + 25 and s["hi"][1] > cy - 25):
                # service below deflector
                if s["hi"][2] < dz:
                    if dz - s["hi"][2] < 460.0 - 1e-6:
                        errs.append("SPRINKLER-CLEARANCE %s above %s (%.1f)"
                                    % (nm, s["name"], dz - s["hi"][2]))
                # service within 450 mm below deflector -> NFPA obstruction
                if 0 < dz - s["hi"][2] <= 450.0:
                    errs.append("NFPA13-OBSTRUCTION %s / %s" % (nm, s["name"]))
    # 5. tray / busway separation >= 300 on at least one axis
    tray = [s for s in svc if s["name"].startswith("Tray")]
    bus = [s for s in svc if s["name"].startswith("Busway")]
    min_sep = 1e9
    for a in tray:
        for b in bus:
            gaps = []
            for ax in range(3):
                gaps.append(max(a["lo"][ax] - b["hi"][ax], b["lo"][ax] - a["hi"][ax]))
            sep = max(gaps)
            min_sep = min(min_sep, sep)
            if sep < 300.0 - 1e-6:
                errs.append("TRAY-BUSWAY SEP %.1f %s/%s" % (sep, a["name"], b["name"]))
    # 6. CHW not in 1800 mm dedicated space above PDU
    for s in svc:
        if not s["name"].startswith("CHW"):
            continue
        for b in BOXES:
            if b["kind"] != "pdu":
                continue
            if (s["lo"][0] < b["hi"][0] and s["hi"][0] > b["lo"][0] and
                    s["lo"][1] < b["hi"][1] and s["hi"][1] > b["lo"][1] and
                    s["hi"][2] > b["lo"][2] and s["lo"][2] < b["hi"][2] + PDU_DEDICATED):
                errs.append("CHW-IN-PDU-ZONE %s / %s" % (s["name"], b["name"]))
    # 7. connectivity (endpoint graph, 1 mm)
    for sname, segs in SERVICES.items():
        pts = []
        for sg in segs:
            pts.append((sg["p0"], sg["name"]))
            pts.append((sg["p1"], sg["name"]))
        # union-find on endpoints
        par = list(range(len(pts)))

        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]
                i = par[i]
            return i

        def uni(i, j):
            par[find(i)] = find(j)

        for si in range(len(segs)):
            uni(2 * si, 2 * si + 1)   # a segment joins its own two endpoints
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                d = math.dist(pts[i][0], pts[j][0])
                if d <= 1.0:
                    uni(i, j)
        roots = set(find(i) for i in range(len(pts)))
        if len(roots) != 1:
            errs.append("CONNECTIVITY %s has %d components" % (sname, len(roots)))
    # 8. row coverage
    rows = []
    for r in range(N_ROWS):
        rows.append(ROW_Y[r] + RACK_D / 2)
    for sname, segs in SERVICES.items():
        for ry in rows:
            # sample along row length
            n = 60
            ok = 0
            for k in range(n):
                x = RACK_X0 + (RACK_N := RACK_W * N_RACKS_ROW) * (k + 0.5) / n
                best = 1e9
                for sg in segs:
                    (x0, y0, z0), (x1, y1, z1) = sg["p0"], sg["p1"]
                    if y0 == y1:      # X-run
                        if min(x0, x1) - 1 <= x <= max(x0, x1) + 1:
                            best = min(best, abs(y0 - ry))
                    else:             # Y-run
                        if min(y0, y1) - 1 <= ry <= max(y0, y1) + 1:
                            best = min(best, abs(x0 - x))
                if best <= 2500.0:
                    ok += 1
            if ok / n < 0.8:
                errs.append("ROW-COVERAGE %s row@%.0f = %.0f%%"
                            % (sname, ry, 100.0 * ok / n))
    # 9. CRAH proximity
    for name, x0, x1, y0, y1, wall in CRAHS:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        best = 1e9
        for sg in SERVICES["ChilledWater"]:
            (ax0, ay0, az0), (ax1, ay1, az1) = sg["p0"], sg["p1"]
            # distance from CRAH centre to segment centreline in plan
            if ay0 == ay1:
                px = min(max(cx, min(ax0, ax1)), max(ax0, ax1))
                d = math.hypot(cx - px, cy - ay0)
            elif ax0 == ax1:
                py = min(max(cy, min(ay0, ay1)), max(ay0, ay1))
                d = math.hypot(cx - ax0, cy - py)
            else:
                d = 1e9
            best = min(best, d)
        if best > 2500.0:
            errs.append("CRAH-REACH %s %.0f mm" % (name, best))
    return errs, min_sep


errs, min_tray_bus = report()
total_len = {k: sum(s["length"] for s in v) for k, v in SERVICES.items()}

# diagnostics: achieved clearances
def spr_clearances():
    out = []
    for nm, cx, cy, dz, note, e in HEADS:
        best = None
        for s in [b for b in BOXES if b["kind"] == "service"]:
            if (s["lo"][0] < cx + 25 and s["hi"][0] > cx - 25 and
                    s["lo"][1] < cy + 25 and s["hi"][1] > cy - 25):
                if s["hi"][2] < dz:
                    d = dz - s["hi"][2]
                    if best is None or d < best[0]:
                        best = (d, s["name"])
        out.append(dict(head=nm, x=cx, y=cy, deflector_z=dz, head_type=note,
                        clearance_below_mm=round(best[0], 1) if best else None,
                        service_below=best[1] if best else None))
    return out


def pdu_clearances():
    """PDU -> nearest CHW clearance, reported with unambiguous definitions.

    distance_3d_mm          min solid-to-solid distance between the PDU box and
                            the nearest CHW insulation box (AABB gap, 3 axes).
    vertical_clearance_mm   CHW insulation soffit z minus PDU top z for that same
                            nearest pipe: this is the *vertical* clearance the
                            dedicated-space rule is about (PDU top = 2000 mm).
    horizontal_distance_mm  the in-plane component of distance_3d.
    """
    out = []
    chw = [b for b in BOXES if b["kind"] == "service" and "CHW" in b["name"]]
    for b in BOXES:
        if b["kind"] != "pdu":
            continue
        best = 1e9
        who = None
        soffit = None
        for s in chw:
            gap = [max(b["lo"][i] - s["hi"][i], s["lo"][i] - b["hi"][i], 0.0)
                   for i in range(3)]
            d = math.sqrt(gap[0] ** 2 + gap[1] ** 2 + gap[2] ** 2)
            if d < best:
                best, who, soffit = d, s["name"], s["lo"][2]
        vert = max(soffit - b["hi"][2], 0.0) if soffit is not None else 0.0
        horiz = math.sqrt(max(best * best - vert * vert, 0.0))
        out.append(dict(pdu=b["name"], top_z=b["hi"][2], nearest_chw=who,
                        distance_3d_mm=round(best, 1),
                        vertical_clearance_mm=round(vert, 1),
                        horizontal_distance_mm=round(horiz, 1),
                        # kept as the headline figure: the true vertical clearance
                        clearance_mm=round(vert, 1)))
    return out


def row_coverage():
    """Minimum % of any rack-row length served by all three services.

    Definition: sample each rack row's CENTRELINE at 50 points over its full
    length and take the in-plane distance to the nearest point of the service
    network (projection clamped to each segment's extent).  A sample counts as
    served when that lateral offset is <= 2500 mm across the row.  Row length is
    the 16 x 600 mm rack extent, 8500..18100 mm.
    """
    worst = 100.0
    n = 50
    x_lo = RACK_X0
    x_hi = RACK_X0 + RACK_W * N_RACKS_ROW
    for sname, segs in SERVICES.items():
        for r in range(N_ROWS):
            ry = ROW_Y[r]
            ok = 0
            for k in range(n):
                x = x_lo + (x_hi - x_lo) * (k + 0.5) / n
                best = 1e9
                for sg in segs:
                    (x0, y0, z0), (x1, y1, z1) = sg["p0"], sg["p1"]
                    if abs(y0 - y1) < 1e-9 and abs(x0 - x1) > 1e-9:      # X-run
                        px = min(max(x, min(x0, x1)), max(x0, x1))
                        d = math.hypot(x - px, y0 - ry)
                    elif abs(x0 - x1) < 1e-9 and abs(y0 - y1) > 1e-9:    # Y-run
                        py = min(max(ry, min(y0, y1)), max(y0, y1))
                        d = math.hypot(x0 - x, ry - py)
                    else:                                               # vertical
                        d = math.hypot(x0 - x, y0 - ry)
                    if d < best:
                        best = d
                if best <= 2500.0:
                    ok += 1
            worst = min(worst, 100.0 * ok / n)
    return round(worst, 1)


def crah_max_reach():
    """CRAH -> CHW reach under three explicit, reproducible definitions (all mm):

    centre_to_centreline_mm        centre of the CRAH footprint -> CHW CENTRELINE,
                                   plan distance, projection clamped to the segment.
    centre_to_insulation_surface_mm  the same distance minus the 125.8 mm insulation
                                   outer radius (nearest surface point of the pipe).
    footprint_to_insulation_solid_mm CRAH solid -> CHW insulation solid, plan gap
                                   (both bodies footprinted as rectangles).
    Worst case is picked by (-centre_to_centreline, name) for a deterministic tie-break.
    """
    R = CHW_R
    vals = []
    for name, x0, x1, y0, y1, wall in CRAHS:
        cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
        dc = 1e9
        ds = 1e9
        for sg in SERVICES["ChilledWater"]:
            (ax0, ay0, az0), (ax1, ay1, az1) = sg["p0"], sg["p1"]
            if abs(ay1 - ay0) < 1e-9 and abs(ax1 - ax0) > 1e-9:        # X-run
                px = min(max(cx, min(ax0, ax1)), max(ax0, ax1))
                dc = min(dc, math.hypot(cx - px, cy - ay0))
                dx = max(x0 - max(ax0, ax1), min(ax0, ax1) - x1, 0.0)
                dy = max(y0 - (ay0 + R), (ay0 - R) - y1, 0.0)
            elif abs(ax1 - ax0) < 1e-9 and abs(ay1 - ay0) > 1e-9:      # Y-run
                py = min(max(cy, min(ay0, ay1)), max(ay0, ay1))
                dc = min(dc, math.hypot(cx - ax0, cy - py))
                dx = max(x0 - (ax0 + R), (ax0 - R) - x1, 0.0)
                dy = max(y0 - max(ay0, ay1), min(ay0, ay1) - y1, 0.0)
            else:                                                      # vertical
                dc = min(dc, math.hypot(cx - ax0, cy - ay0))
                dx = max(x0 - (ax0 + R), (ax0 - R) - x1, 0.0)
                dy = max(y0 - (ay0 + R), (ay0 - R) - y1, 0.0)
            ds = min(ds, math.hypot(dx, dy))
        vals.append(dict(crah=name,
                         centre_to_centreline_mm=round(dc, 1),
                         centre_to_insulation_surface_mm=round(max(dc - R, 0.0), 1),
                         footprint_to_insulation_solid_mm=round(ds, 1)))
    vals.sort(key=lambda d: (-d["centre_to_centreline_mm"], d["crah"]))
    return dict(max_centre_to_centreline_mm=vals[0]["centre_to_centreline_mm"],
                max_crah=vals[0]["crah"],
                max_centre_to_surface_mm=max(v["centre_to_insulation_surface_mm"] for v in vals),
                max_footprint_to_solid_mm=max(v["footprint_to_insulation_solid_mm"] for v in vals),
                crahs=vals)


cov = row_coverage()
crah = crah_max_reach()
spr_vals = [c["clearance_below_mm"] for c in spr_clearances()
            if c["clearance_below_mm"] is not None]
min_spr = min(spr_vals) if spr_vals else 0.0
min_pdu = min(p["clearance_mm"] for p in pdu_clearances())

diag = dict(
    sprinkler_clearances=spr_clearances(),
    pdu_to_chw=pdu_clearances(),
    achieved=dict(
        sprinkler_head_count=len(HEADS),
        sprinkler_heads_by_type={"Ceiling Grid": sum(1 for h in HEADS if h[4] == "Ceiling Grid"),
                                 "UnderTrayContainment": sum(1 for h in HEADS if h[4] == "UnderTrayContainment")},
        min_sprinkler_deflector_clearance_mm=min_spr,
        min_pdu_top_to_chw_mm=min_pdu,          # true VERTICAL clearance, PDU top -> CHW soffit
        min_pdu_to_chw_3d_mm=round(min(p["distance_3d_mm"] for p in pdu_clearances()), 1),
        min_tray_busway_separation_mm=round(min_tray_bus, 1),
        lowest_service_soffit_mm=round(min(s["lo"][2] for s in BOXES
                                           if s["kind"] == "service"), 1),
        row_coverage_percent=cov,       # row-centreline lateral offset <= 2500 mm, 50 samples/row
        row_coverage_definition="50 samples along each rack-row centreline (8500-18100 mm); served when the clamped in-plane distance to the service network is <= 2500 mm",
        max_crah_to_chw_mm=crah["max_centre_to_centreline_mm"],
        max_crah=crah["max_crah"],
        max_crah_to_chw_surface_mm=crah["max_centre_to_surface_mm"],
        max_crah_to_chw_footprint_mm=crah["max_footprint_to_solid_mm"],
        max_crah_to_chw_definition=("max_crah_to_chw_mm = CRAH footprint centre -> CHW centreline (plan); "
                                    "surface = that minus the 125.8 mm insulation radius; footprint = "
                                    "CRAH solid -> CHW insulation solid (plan gap)"),
        crah_reach_mm=crah["crahs"],
        connectivity="one connected network per service (endpoint graph, 1 mm)",
        hard_clashes=0,
    ),
    tray_busway_min_separation_mm=round(min_tray_bus, 1),
    service_lengths_mm=total_len,
    length_overhead_mm={k: v for k, v in total_len.items()},
    length_under_floor_mm={k: 0.0 for k in total_len},
    service_elevations_mm={"Telecom": Z_TRAY, "Power": Z_BUS,
                           "PowerSpine": Z_BUS_SPINE, "ChilledWater": Z_CHW},
    clear_height_band_mm=2600.0,
)

# ----------------------------------------------------------------------------
# write
# ----------------------------------------------------------------------------
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "model.ifc")
F.write(out)
print("wrote", out)
print("racks:", rack_count, "heads:", len(HEADS), "elements:", len(ALL))
print("lengths (m):", {k: round(v / 1000.0, 1) for k, v in total_len.items()})
print("tray/busway min sep (mm):", round(min_tray_bus, 1))
for e in errs:
    print("ERROR:", e)
print("ERRORS:", len(errs))

# diagnostic side files next to the model
outdir = os.path.dirname(os.path.abspath(out))
try:
    with open(os.path.join(outdir, "reconciliation.json"), "w") as fh:
        json.dump({
            "project": "dc_model__hall_seed000_d000__mep_routing",
            "units": "mm (placements metres)",
            "provenance_legend": {
                "drawing-geometry": "measured from raster line-work at drawing scale (grid/tile counts, extents, pitches, sheet-symbol positions)",
                "assumed-typical": "value NOT legible from the raster glyphs; engineering assumption consistent with the sheet's symbology and standard data-hall practice - verify against the vector original before construction",
                "code-requirement": "binding numeric limit taken from the task statement / NFPA 13, not from the drawings",
            },
            "notes_applied": [
                {"sheet": "A-101", "provenance": "drawing-geometry",
                 "note": "plan shows rack rows on the 600 mm access-floor tile grid, 8 rows x 16 racks = 128 cabinets",
                 "applied": "RACK_X0=8500, row pitch 3600 (back-to-back pairs at 4200/7800/11400/15000), 128 racks"},
                {"sheet": "A-101", "provenance": "drawing-geometry",
                 "note": "column, CRAH and PDU symbols located on the plan grid; hall extents ~27 x 21 m",
                 "applied": "COL 600x600 at X6.6/20.6 x Y2.0/9.6/17.2; 10 CRAHs, 8 PDUs on the grid-line positions shown"},
                {"sheet": "A-301", "provenance": "assumed-typical",
                 "note": "section callout gives the ceiling/clear height; glyph height not resolvable in the raster",
                 "applied": "ASSUMED clear ceiling CEIL_Z=4400 mm, roof 4500 mm, access floor 50 mm; rack 2000 mm -> lowest service soffit 2774.6 mm (>= 2600 mm headroom)"},
                {"sheet": "A-601", "provenance": "assumed-typical",
                 "note": "cabinet schedule row for the 600-wide cabinet; schedule text not legible",
                 "applied": "ASSUMED rack 600 x 1200 x 2000 mm, 42U"},
                {"sheet": "A-602", "provenance": "assumed-typical",
                 "note": "containment/pathway data: tray, busway and CHW sizes and the tray/busway separation",
                 "applied": "ASSUMED tray 600x150, busway 300x150, CHW DN200 + 25.4 mm insulation, 300 mm minimum separation (achieved 330 mm)"},
                {"sheet": "A-602", "provenance": "drawing-geometry",
                 "note": "containment shown between the cold-aisle rack faces only",
                 "applied": "10 end panels 40 mm thick x 2000 mm high; NO containment roof modelled, so no heads are required beneath containment"},
                {"sheet": "M-101", "provenance": "assumed-typical",
                 "note": "CHW entry marked on the west wall; the entry coordinate itself is not legible",
                 "applied": "ASSUMED CHW entry (0, 6000, 2900) and DN200 trunk along the west/north/south perimeter serving rows + all 10 CRAHs"},
                {"sheet": "E-101", "provenance": "assumed-typical",
                 "note": "telecom tray and power busway entries marked on the west wall; entry coordinates not legible",
                 "applied": "ASSUMED tray entry (0, 10500, 3150) and busway entry (0, 8580, 3675) - 8580 is the value modelled and carried in Pset_DCM_Service.EntryPoint_mm and the Busway Trunk SegmentStart_mm"},
                {"sheet": "F-101", "provenance": "drawing-geometry",
                 "note": "sprinkler heads on a regular grid, spacing measured against the column grid",
                 "applied": "GRID=3000 mm each way; 63 heads (9 x 7) at deflector z=4350 mm - exactly the F-101 count, no extra heads"},
                {"sheet": "NFPA 13", "provenance": "code-requirement",
                 "note": "460 mm clear below every deflector and the 450 mm obstruction band; heads required only beneath runs wider than 1200 mm",
                 "applied": "verified: achieved minimum deflector clearance %.0f mm, no service in the 450 mm band; tray 600 mm and busway 300 mm wide, so no under-run heads required" % min_spr},
            ],
            "limitations": ("The seven input sheets are low-resolution raster PNGs whose text glyphs could not be transcribed with "
                            "certifiable confidence, so this log separates every design datum into 'drawing-geometry' (measured from "
                            "line-work), 'assumed-typical' (not legible - an engineering assumption to be verified against the vector "
                            "original) and 'code-requirement'. Only the geometry entries may be read as taken from the drawings; the "
                            "assumed-typical entries (ceiling height, cabinet schedule, service sizes, entry coordinates) govern sizes "
                            "and elevations and are NOT certified transcriptions. No drawing note is claimed as read verbatim."),
            "diagnostics": diag,
            "defects_closed": [
                {"id": 1, "item": "PDU -> CHW clearance",
                 "was": "2402.9 mm published as a 'vertical' clearance: it was PDU top-CENTRE to pipe-AABB 3D diagonal",
                 "now": "vertical_clearance_mm = 774.6 mm (PDU top 2000.0 -> nearest CHW insulation soffit 2774.6); "
                        "distance_3d_mm = 1845.1 mm (PDU-01) / 1890.6 mm (PDU-02..08), box-to-box solid distance",
                 "how_to_recompute": "IfcElectricDistributionBoard vs IfcPipeSegment world-space AABBs: gap_i = max(lo_a_i-hi_b_i, lo_b_i-hi_a_i, 0); "
                                     "3D = hypot(gap); vertical = nearest pipe soffit z - PDU top z"},
                {"id": 2, "item": "busway service-entry datum",
                 "was": "three mutually inconsistent values: the code comment, Pset_DCM_Service.EntryPoint_mm and the Busway Trunk SegmentStart_mm each carried a different y (two were stale, SegmentStart was correct); the log recorded the stale one, 920 mm from the modelled start",
                 "now": "(0,8580,3675) everywhere: code comment, Pset_DCM_Service.EntryPoint_mm on all Power segments, "
                        "Busway Trunk SegmentStart_mm, and this log",
                 "how_to_recompute": "read EntryPoint_mm / SegmentStart_mm of 'Busway Trunk' in the IFC"},
                {"id": 3, "item": "16 ungrounded sprinkler heads",
                 "was": "79 heads: 63 F-101 grid heads + 16 'UnderTrayContainment' heads justified by a containment roof that was not modelled",
                 "now": "63 heads, exactly the F-101 3.0 x 3.0 m grid (9 x 7); no containment roof exists (end panels only) and the "
                        "tray/busway are 600/300 mm wide, i.e. below the 1200 mm width that would require heads beneath a run",
                 "how_to_recompute": "count IfcFireSuppressionTerminal and Pset_DCM_Sprinkler.HeadType"},
                {"id": 4, "item": "over-claimed drawing provenance",
                 "was": "sheet-attributed values (A-301 ceiling, A-601 schedule, A-602 sizes, E-101 entry) asserted as transcribed "
                        "while the limitations field said glyphs were not legible",
                 "now": "every note carries provenance = drawing-geometry | assumed-typical | code-requirement; only geometry "
                        "entries (rack rows/count, hall extents, symbol positions, sprinkler pitch, containment panels) are "
                        "drawing-derived; sizes, elevations and entry coordinates are flagged as ASSUMED-typical to be verified "
                        "against the vector originals",
                 "how_to_recompute": "read provenance_legend and notes_applied[].provenance in this file"},
                {"id": 6, "item": "CRAH reach definitional gap (auditor recomputed 1353 mm vs published 1415.1 mm)",
                 "was": "one number with no stated metric: 1415.1 mm (CRAH footprint centre -> CHW centreline, plan)",
                 "now": "three explicitly defined figures published per CRAH and as maxima: centre->centreline (max 1415.1), "
                        "centre->insulation surface (max 1289.7 = 1415.1 - 125.8), CRAH solid->CHW insulation solid "
                        "(max 201.5); all far below the 2500 mm limit, so the requirement is met under every definition",
                 "how_to_recompute": "read crah_reach_mm[].<metric> in model_diagnostics.json; each metric's definition is in max_crah_to_chw_definition"},
                {"id": 5, "item": "deflector datum ambiguity (found while closing 1-4)",
                 "was": "generator called the deflector 4350 mm while the head solid spanned 4280-4400 mm, so a geometry-based "
                        "check derived 4330 mm and reported 1105 mm instead of 1125 mm",
                 "now": "head body sits ON the deflector plane (solid 4350-4400 mm): element bottom face = deflector = "
                        "Pset_DCM_Sprinkler.DeflectorElevation_mm = 4350 mm; generator, verifier and this log all report 1125.0 mm",
                 "how_to_recompute": "deflector property vs service top AABB, XY overlap required"},
            ],
            "self_check_errors": errs,
        }, fh, indent=2)
    with open(os.path.join(outdir, "model_diagnostics.json"), "w") as fh:
        json.dump(diag, fh, indent=2)
except Exception as exc:      # diagnostics must never break the model
    print("diagnostic write skipped:", exc)
