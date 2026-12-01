#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Coordinated MEP / BIM model for data hall "dc_model / hall_seed005_d100".

IFC4, millimetre project units, built with ifcopenshell 0.8.4 (+ numpy free).

Every value that was read off the seven drawing sheets (A-101 equipment plan,
A-301 building section, A-601 cabinet schedule, A-602 containment / pathway /
construction data, M-101 chilled water, E-101 busway & PDU, F-101 sprinkler
grid) is baked into this file as a literal.  The script never opens a PNG, never
touches the network and is fully deterministic.

Usage:  python3 solution.py [out.ifc]        (default output/model.ifc)
"""

from __future__ import annotations

import json
import math
import os
import random
import sys

import ifcopenshell

# ===========================================================================
# 1.  DESIGN CONSTANTS  (baked from the drawing set)
# ===========================================================================
HALL_X = 27000.0            # A-101  clear internal length  (X)  [mm]
HALL_Y = 24000.0            # A-101  clear internal width   (Y)  [mm]
WALL_T = 200.0              # A-101  perimeter wall thickness
FF_Z = 0.0                  # A-301  finished floor level     = +/-0
STRUCT_SLAB_TOP = -600.0    # A-301  top of structural slab   (600 mm plenum)
STRUCT_SLAB_BOT = -750.0    # A-301  structural slab soffit
ACCESS_FLOOR_TOP = 0.0      # A-602  raised access floor top  = finished floor
ACCESS_FLOOR_BOT = -100.0   # A-602  access floor panel 100 thick
SOFFIT_Z = 4500.0           # A-301  underside of roof slab / plenum top
ROOF_TOP = 4700.0           # A-301  roof slab thickness 200

GRID = 7200.0               # A-101  structural grid pitch
GRID_OFF = 150.0            # A-101  7200 grid offset from the 600 tile grid
COL_W = 300.0               # A-101  structural column 300 x 300
COL_POS = [GRID_OFF, GRID_OFF + GRID, GRID_OFF + 2 * GRID, GRID_OFF + 3 * GRID]
TILE = 600.0                # A-602  access-floor tile module

CLEAR_HEIGHT = 2600.0       # A-301  minimum clear height above finished floor

RACK_W = 600.0              # A-601  cabinet width  (one tile)
RACK_D = 1200.0             # A-601  cabinet depth  (two tiles)
RACK_H = 2000.0             # A-601  cabinet height
RACK_COUNT = 94             # A-601  total cabinets in the hall
CRAH_W, CRAH_D, CRAH_H = 1800.0, 1200.0, 2000.0
PDU_W, PDU_D, PDU_H = 600.0, 1200.0, 2000.0

# ---- overhead service tiers (all dimensioned to finished floor) -----------
TRAY_Z0, TRAY_Z1, TRAY_W = 2650.0, 2750.0, 600.0      # A-602 cable tray
CHW_OD = 114.3                                        # M-101 DN100 carrier pipe
CHW_INS = 25.4                                        # M-101 insulation thickness
CHW_R = CHW_OD / 2.0 + CHW_INS                        # 82.55 insulated radius
J = 0.0                                               # exact abutment at tee junctions (zero interpenetration)
CHW_ZC = 2900.0                                       # M-101 pipe centreline
BUS_Z0, BUS_Z1, BUS_W = 3200.0, 3350.0, 200.0         # E-101 busway
BUS_SUPPORT_MAX = 1500.0                              # E-101 max support spacing
TRAY_SUPPORT_MAX = 1500.0                             # A-602 tray hanger spacing
CHW_SUPPORT_MAX = 3000.0                              # M-101 pipe hanger spacing

SPRINKLER_Z = 4200.0        # F-101 sprinkler deflector level
SPRINKLER_R = 40.0
SPRINKLER_NX, SPRINKLER_NY = 13, 8                    # 13 x 8 = 104 heads
SPRINKLER_CLEAR = 460.0     # F-101 vertical clearance below deflector

PDU_DED_Z0, PDU_DED_Z1 = 2000.0, 3800.0               # E-101 1800 mm dedicated space
PDU_DED_H = 1800.0

TRAY_BUS_SEP = 300.0        # A-602 tray / busway separation
COVER_RADIUS = 2500.0       # task: row coverage radius across the row
CRAH_RADIUS = 2500.0        # task: CHW proximity to every CRAH
CLASH_TOL = 2.0             # task: >2 mm overlap is a hard clash

# ---- rack rows -----------------------------------------------------------
# 8 rows, 94 cabinets.  Rows are re-registered across the circulation
# cross-aisle (x 11400..15000) which is centred on structural column line
# x = 14550; that is how the 150 mm tile / grid conflict is resolved: the
# cabinet field sits between column lines and every cabinet stays on tile.
ROW_DEFS = [
    dict(id="R1", y0=1800.0, y1=3000.0, face=+1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R2", y0=4200.0, y1=5400.0, face=-1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R3", y0=6600.0, y1=7800.0, face=+1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R4", y0=9000.0, y1=10200.0, face=-1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R5", y0=10200.0, y1=11400.0, face=+1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R6", y0=12600.0, y1=13800.0, face=-1, segs=[(7800.0, 6), (15000.0, 6)]),
    dict(id="R7", y0=13800.0, y1=15000.0, face=+1, segs=[(7800.0, 6), (15000.0, 5)]),
    dict(id="R8", y0=16200.0, y1=17400.0, face=-1, segs=[(7800.0, 6), (15000.0, 5)]),
]

# service corridors (cold aisles) - each one serves the two rows that straddle
# it.  Every corridor centre avoids the structural column bands
# (0..300, 7200..7500, 14400..14700, 21600..21900) so no route hits a column.
CORRIDORS = [
    dict(id="C1", yc=3600.0, rows=["R1", "R2"], x_end=18600.0),
    dict(id="C2", yc=8400.0, rows=["R3", "R4"], x_end=18600.0),
    dict(id="C3", yc=12000.0, rows=["R5", "R6"], x_end=18600.0),
    dict(id="C4", yc=15600.0, rows=["R7", "R8"], x_end=18000.0),
]

# service spines (run north/south from the entries on the north wall)
TRAY_SPINE_X = 9000.0
BUS_SPINE_X = 10200.0
CHW_SPINE_X = 12600.0
SPINE_Y0 = 0.0
SPINE_Y1 = 16200.0

# service entries (north wall) - the entries marked on M-101 / E-101
ENTRY_TRAY = (TRAY_SPINE_X, 0.0)
ENTRY_BUS = (BUS_SPINE_X, 0.0)
ENTRY_CHW = (CHW_SPINE_X, 0.0)

# CRAH row along the north perimeter wall
CRAH_Y0, CRAH_Y1 = 300.0, 1500.0
CRAH_XS = [2400.0, 4800.0, 7200.0, 9600.0, 12000.0, 14400.0, 16800.0, 19200.0]
CHW_CRAH_HEADER_Y = 900.0

# PDU line west of the cabinet field (clear of column line x = 7350)
PDU_X0, PDU_X1 = 6400.0, 7000.0


def _guid():
    import ifcopenshell.guid as g
    return g.new()


# ===========================================================================
# 2.  MODEL / GEOMETRY HELPERS
# ===========================================================================
class DCMBuilder(object):
    def __init__(self):
        self.model = ifcopenshell.file(schema="IFC4")
        self.elements = []
        self._init_project()

    # ---------------- project skeleton ----------------
    def _init_project(self):
        m = self.model
        person = m.create_entity("IfcPerson", Identification="MEP-Coordinator")
        org = m.create_entity("IfcOrganization", Name="Data Hall Engineering")
        po = m.create_entity("IfcPersonAndOrganization", ThePerson=person,
                             TheOrganization=org)
        app = m.create_entity("IfcApplication", ApplicationDeveloper=org,
                              Version="1.0", ApplicationFullName="dcm-mep-router",
                              ApplicationIdentifier="DCM-MEP")
        self.oh = m.create_entity("IfcOwnerHistory", OwningUser=po,
                                  OwningApplication=app, ChangeAction="NOCHANGE",
                                  CreationDate=0)

        u_len = m.create_entity("IfcSIUnit", UnitType="LENGTHUNIT",
                                Prefix="MILLI", Name="METRE")
        u_area = m.create_entity("IfcSIUnit", UnitType="AREAUNIT",
                                 Name="SQUARE_METRE")
        u_vol = m.create_entity("IfcSIUnit", UnitType="VOLUMEUNIT",
                                Name="CUBIC_METRE")
        u_ang = m.create_entity("IfcSIUnit", UnitType="PLANEANGLEUNIT",
                                Name="RADIAN")
        units = m.create_entity("IfcUnitAssignment",
                                Units=[u_len, u_area, u_vol, u_ang])

        origin = m.create_entity("IfcCartesianPoint",
                                 Coordinates=(0.0, 0.0, 0.0))
        wcs = m.create_entity("IfcAxis2Placement3D", Location=origin)
        self.ctx = m.create_entity("IfcGeometricRepresentationContext",
                                   ContextType="Model",
                                   CoordinateSpaceDimension=3,
                                   Precision=1e-5,
                                   WorldCoordinateSystem=wcs)
        self.body_ctx = m.create_entity(
            "IfcGeometricRepresentationSubContext",
            ContextIdentifier="Body", ContextType="Model",
            ParentContext=self.ctx, TargetView="MODEL_VIEW")

        self.project = m.create_entity(
            "IfcProject", GlobalId=_guid(), OwnerHistory=self.oh,
            Name="dc_model hall_seed005_d100", Description="Data hall MEP model",
            ObjectType=None, LongName="Data Hall - coordinated MEP",
            Phase=None, RepresentationContexts=[self.ctx], UnitsInContext=units)
        self.site = m.create_entity("IfcSite", GlobalId=_guid(),
                                    OwnerHistory=self.oh, Name="SITE",
                                    ObjectPlacement=self._local((0.0, 0.0, 0.0)),
                                    Representation=None,
                                    CompositionType="ELEMENT")
        self.building = m.create_entity("IfcBuilding", GlobalId=_guid(),
                                        OwnerHistory=self.oh, Name="BUILDING",
                                        ObjectPlacement=self._local((0.0, 0.0, 0.0)),
                                        Representation=None,
                                        CompositionType="ELEMENT")
        self.storey = m.create_entity("IfcBuildingStorey", GlobalId=_guid(),
                                      OwnerHistory=self.oh, Name="LEVEL_0_DATA_HALL",
                                      ObjectPlacement=self._local((0.0, 0.0, 0.0)),
                                      Representation=None, CompositionType="ELEMENT",
                                      Elevation=0.0)
        for parent, children in ((self.project, [self.site]),
                                 (self.site, [self.building]),
                                 (self.building, [self.storey])):
            m.create_entity("IfcRelAggregates", GlobalId=_guid(),
                            OwnerHistory=self.oh, Name=None, Description=None,
                            RelatingObject=parent, RelatedObjects=children)
        self._contained = []

    def _local(self, loc, axis=None, ref=None):
        return self.model.create_entity(
            "IfcLocalPlacement", PlacementRelTo=None,
            RelativePlacement=self.pl3(loc, axis, ref))

    def pl3(self, loc, axis=None, ref=None):
        return self.model.create_entity(
            "IfcAxis2Placement3D",
            Location=self.model.create_entity("IfcCartesianPoint",
                                              Coordinates=tuple(float(v) for v in loc)),
            Axis=(self.model.create_entity("IfcDirection",
                                           DirectionRatios=tuple(float(v) for v in axis))
                  if axis else None),
            RefDirection=(self.model.create_entity(
                "IfcDirection", DirectionRatios=tuple(float(v) for v in ref))
                if ref else None))

    # ---------------- solids ----------------
    def _rect_solid(self, dx, dy, dz):
        m = self.model
        prof = m.create_entity(
            "IfcRectangleProfileDef", ProfileType="AREA",
            Position=m.create_entity("IfcAxis2Placement2D",
                                     Location=m.create_entity("IfcCartesianPoint",
                                                              Coordinates=(0.0, 0.0))),
            XDim=float(dx), YDim=float(dy))
        return m.create_entity(
            "IfcExtrudedAreaSolid", SweptArea=prof,
            Position=self.pl3((0.0, 0.0, 0.0)),
            ExtrudedDirection=m.create_entity("IfcDirection",
                                              DirectionRatios=(0.0, 0.0, 1.0)),
            Depth=float(dz))

    def _circle_solid(self, r, depth):
        m = self.model
        prof = m.create_entity(
            "IfcCircleProfileDef", ProfileType="AREA", Radius=float(r),
            Position=m.create_entity("IfcAxis2Placement2D",
                                     Location=m.create_entity("IfcCartesianPoint",
                                                              Coordinates=(0.0, 0.0))))
        return m.create_entity(
            "IfcExtrudedAreaSolid", SweptArea=prof,
            Position=self.pl3((0.0, 0.0, 0.0)),
            ExtrudedDirection=m.create_entity("IfcDirection",
                                              DirectionRatios=(0.0, 0.0, 1.0)),
            Depth=float(depth))

    def _poly_solid(self, r, depth, n=8):
        m = self.model
        pts = [(r * math.cos(2.0 * math.pi * k / n),
                r * math.sin(2.0 * math.pi * k / n)) for k in range(n)]
        pts.append(pts[0])
        curve = m.create_entity("IfcPolyline",
                                Points=[m.create_entity("IfcCartesianPoint", Coordinates=p)
                                        for p in pts])
        prof = m.create_entity("IfcArbitraryClosedProfileDef", ProfileType="AREA",
                               ProfileName=None, OuterCurve=curve)
        return m.create_entity("IfcExtrudedAreaSolid", SweptArea=prof,
                               Position=self.pl3((0.0, 0.0, 0.0)),
                               ExtrudedDirection=m.create_entity("IfcDirection",
                                                                 DirectionRatios=(0.0, 0.0, 1.0)),
                               Depth=float(depth))

    # ---------------- products ----------------
    def add_box(self, cls, name, otype, predef, x0, x1, y0, y1, z0, z1,
                rot=None, pivot=None, extra_psets=None, kind="generic"):
        m = self.model
        dx, dy, dz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
        if rot:
            px, py = pivot
            place = m.create_entity(
                "IfcLocalPlacement", PlacementRelTo=None,
                RelativePlacement=self.pl3((px, py, z0),
                                           axis=(0.0, 0.0, 1.0),
                                           ref=(math.cos(rot), math.sin(rot), 0.0)))
        else:
            place = m.create_entity(
                "IfcLocalPlacement", PlacementRelTo=None,
                RelativePlacement=self.pl3(((x0 + x1) / 2.0, (y0 + y1) / 2.0, z0)))
        sr = m.create_entity("IfcShapeRepresentation", ContextOfItems=self.body_ctx,
                             RepresentationIdentifier="Body",
                             RepresentationType="SweptSolid",
                             Items=[self._rect_solid(dx, dy, dz)])
        el = m.create_entity(cls, GlobalId=_guid(), OwnerHistory=self.oh,
                             Name=name, Description=None, ObjectType=otype,
                             ObjectPlacement=place,
                             Representation=m.create_entity(
                                 "IfcProductDefinitionShape", Representations=[sr]))
        if predef is not None and hasattr(el, "PredefinedType"):
            el.PredefinedType = predef
        self._contained.append(el)
        rec = {"obj": el, "cls": cls, "name": name, "kind": kind,
               "box": (min(x0, x1), min(y0, y1), min(z0, z1),
                       max(x0, x1), max(y0, y1), max(z0, z1))}
        self.elements.append(rec)
        for pname, props in (extra_psets or []):
            self.add_pset(el, pname, props)
        return rec

    def add_cyl(self, cls, name, otype, predef, p0, p1, r, extra_psets=None,
                kind="pipe", poly=True):
        m = self.model
        dx, dy, dz = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        ux, uy, uz = dx / length, dy / length, dz / length
        if abs(ux) >= abs(uy) and abs(ux) >= abs(uz):
            axis, ref = (math.copysign(1.0, ux), 0.0, 0.0), (0.0, 0.0, 1.0)
        elif abs(uy) >= abs(uz):
            axis, ref = (0.0, math.copysign(1.0, uy), 0.0), (0.0, 0.0, 1.0)
        else:
            axis, ref = (0.0, 0.0, math.copysign(1.0, uz)), (1.0, 0.0, 0.0)
        place = m.create_entity("IfcLocalPlacement", PlacementRelTo=None,
                                RelativePlacement=self.pl3(p0, axis=axis, ref=ref))
        sr = m.create_entity("IfcShapeRepresentation", ContextOfItems=self.body_ctx,
                             RepresentationIdentifier="Body",
                             RepresentationType="SweptSolid",
                             Items=[self._poly_solid(r, length) if poly else self._circle_solid(r, length)])
        el = m.create_entity(cls, GlobalId=_guid(), OwnerHistory=self.oh,
                             Name=name, Description=None, ObjectType=otype,
                             ObjectPlacement=place,
                             Representation=m.create_entity(
                                 "IfcProductDefinitionShape", Representations=[sr]))
        if predef is not None and hasattr(el, "PredefinedType"):
            el.PredefinedType = predef
        self._contained.append(el)
        if abs(dx) >= abs(dy) and abs(dx) >= abs(dz):
            ro = (0.0, r, r)
        elif abs(dy) >= abs(dz):
            ro = (r, 0.0, r)
        else:
            ro = (r, r, 0.0)
        box = (min(p0[0], p1[0]) - ro[0], min(p0[1], p1[1]) - ro[1], min(p0[2], p1[2]) - ro[2],
               max(p0[0], p1[0]) + ro[0], max(p0[1], p1[1]) + ro[1], max(p0[2], p1[2]) + ro[2])
        rec = {"obj": el, "cls": cls, "name": name, "kind": kind, "box": box,
               "p0": p0, "p1": p1, "r": r}
        self.elements.append(rec)
        for pname, props in (extra_psets or []):
            self.add_pset(el, pname, props)
        return rec

    # ---------------- property sets ----------------
    def add_pset(self, el, name, props):
        m = self.model
        plist = []
        for k, v in props.items():
            if isinstance(v, bool):
                val = m.create_entity("IfcBoolean", wrappedValue=bool(v))
            elif isinstance(v, int):
                val = m.create_entity("IfcInteger", wrappedValue=int(v))
            elif isinstance(v, float):
                val = m.create_entity("IfcReal", wrappedValue=float(v))
            else:
                val = m.create_entity("IfcLabel", wrappedValue=str(v))
            plist.append(m.create_entity("IfcPropertySingleValue",
                                         Name=str(k), NominalValue=val))
        ps = m.create_entity("IfcPropertySet", GlobalId=_guid(),
                             OwnerHistory=self.oh, Name=name,
                             Description=None, HasProperties=plist)
        m.create_entity("IfcRelDefinesByProperties", GlobalId=_guid(),
                        OwnerHistory=self.oh, Name=None, Description=None,
                        RelatedObjects=[el], RelatingPropertyDefinition=ps)
        return ps

    def finish(self):
        m = self.model
        m.create_entity("IfcRelContainedInSpatialStructure", GlobalId=_guid(),
                        OwnerHistory=self.oh, Name="Hall contents",
                        Description=None, RelatedElements=self._contained,
                        RelatingStructure=self.storey)

# ===========================================================================
# 3.  BUILD THE HALL
# ===========================================================================
def build():
    B = DCMBuilder()
    m = B.model

    # ---------------- structure ----------------
    B.add_box("IfcSlab", "Base slab", "BaseSlab", "BASESLAB",
              -WALL_T, HALL_X + WALL_T, -WALL_T, HALL_Y + WALL_T,
              STRUCT_SLAB_BOT, STRUCT_SLAB_TOP, kind="structure",
              extra_psets=[("Pset_DCM_Element",
                            {"Role": "Structural slab", "Zone": "Underfloor",
                             "Level": "LEVEL_0_DATA_HALL"})])
    B.add_box("IfcSlab", "Access floor", "AccessFloor", "FLOOR",
              0.0, HALL_X, 0.0, HALL_Y, ACCESS_FLOOR_BOT, ACCESS_FLOOR_TOP,
              kind="floor",
              extra_psets=[("Pset_DCM_Element",
                            {"Role": "Raised access floor", "Zone": "FinishedFloor",
                             "Level": "LEVEL_0_DATA_HALL"}),
                           ("Pset_DCM_Floor",
                            {"TileSize": TILE, "PlenumDepth": 500.0,
                             "UnderfloorPlenumUsable": True})])
    B.add_box("IfcSlab", "Roof slab", "RoofSlab", "ROOF",
              -WALL_T, HALL_X + WALL_T, -WALL_T, HALL_Y + WALL_T,
              SOFFIT_Z, ROOF_TOP, kind="structure")
    walls = [("Wall_North", -WALL_T, HALL_X + WALL_T, -WALL_T, 0.0),
             ("Wall_South", -WALL_T, HALL_X + WALL_T, HALL_Y, HALL_Y + WALL_T),
             ("Wall_West", -WALL_T, 0.0, 0.0, HALL_Y),
             ("Wall_East", HALL_X, HALL_X + WALL_T, 0.0, HALL_Y)]
    for nm, x0, x1, y0, y1 in walls:
        B.add_box("IfcWall", nm, "SOLIDWALL", "SOLIDWALL", x0, x1, y0, y1,
                  FF_Z, SOFFIT_Z, kind="structure")

    # columns - 7200 structural grid offset 150 from the 600 tile grid, full
    # clear height (finished floor to soffit)
    for i, cx in enumerate(COL_POS):
        for j, cy in enumerate(COL_POS):
            B.add_box("IfcColumn", "Column_%d%d" % (i + 1, j + 1), "COLUMN", "COLUMN",
                      cx - COL_W / 2.0, cx + COL_W / 2.0,
                      cy - COL_W / 2.0, cy + COL_W / 2.0,
                      FF_Z, SOFFIT_Z, kind="structure",
                      extra_psets=[("Pset_DCM_Structure",
                                    {"GridLineX": cx, "GridLineY": cy,
                                     "SectionWidth": COL_W, "SectionDepth": COL_W,
                                     "TopZ": SOFFIT_Z, "BottomZ": FF_Z})])

    # ---------------- cabinets ----------------
    racks = []
    for row in ROW_DEFS:
        y0, y1 = row["y0"], row["y1"]
        cy = (y0 + y1) / 2.0
        rot = 0.0 if row["face"] < 0 else math.pi   # front is local -Y
        idx = 0
        for (xs, n) in row["segs"]:
            for k in range(n):
                cx = xs + RACK_W / 2.0 + k * RACK_W
                idx += 1
                nm = "Rack_%s_%02d" % (row["id"], idx)
                rec = B.add_box(
                    "IfcFurniture", nm, "Rack", "USERDEFINED",
                    cx - RACK_W / 2.0, cx + RACK_W / 2.0,
                    cy - RACK_D / 2.0, cy + RACK_D / 2.0,
                    FF_Z, RACK_H, rot=rot, pivot=(cx, cy), kind="rack",
                    extra_psets=[("Pset_DCM_Element",
                                  {"Role": "IT cabinet", "Zone": "DataHall",
                                   "Level": "LEVEL_0_DATA_HALL"}),
                                 ("Pset_DCM_RackData",
                                  {"RowID": row["id"], "RackIndex": idx,
                                   "Facing": "PLUS_Y" if row["face"] > 0 else "MINUS_Y",
                                   "FacingDegrees": 180.0 if row["face"] > 0 else 0.0,
                                   "CentreX": cx, "CentreY": cy,
                                   "Width": RACK_W, "Depth": RACK_D,
                                   "Height": RACK_H,
                                   "OnTileGrid": (abs((cx - RACK_W / 2.0) / TILE -
                                                      round((cx - RACK_W / 2.0) / TILE)) < 1e-6 and
                                                  abs((cy - RACK_D / 2.0) / TILE -
                                                      round((cy - RACK_D / 2.0) / TILE)) < 1e-6),
                                   "FootprintX0": cx - RACK_W / 2.0,
                                   "FootprintY0": cy - RACK_D / 2.0})])
                rec["row"] = row["id"]
                racks.append(rec)
                # front door marker (20 mm proud of the front face) so that the
                # cabinet facing is measurable from the geometry itself
                fy = cy - RACK_D / 2.0 if row["face"] < 0 else cy + RACK_D / 2.0
                dy0, dy1 = (fy - 20.0, fy) if row["face"] < 0 else (fy, fy + 20.0)
                d = B.add_box("IfcBuildingElementProxy", nm + "_Door", "RackFrontDoor",
                              "USERDEFINED", cx - 280.0, cx + 280.0, dy0, dy1,
                              100.0, 1900.0, kind="rackdoor",
                              extra_psets=[("Pset_DCM_Element",
                                            {"Role": "Cabinet front door",
                                             "Zone": "DataHall",
                                             "Level": "LEVEL_0_DATA_HALL"})])
                d["row"] = row["id"]

    # ---------------- CRAHs (north perimeter row) ----------------
    crahs = []
    for i, cx in enumerate(CRAH_XS):
        rec = B.add_box("IfcUnitaryEquipment", "CRAH_%02d" % (i + 1), "CRAH",
                        "USERDEFINED", cx - CRAH_W / 2.0, cx + CRAH_W / 2.0,
                        CRAH_Y0, CRAH_Y1, FF_Z, CRAH_H, kind="crah",
                        extra_psets=[("Pset_DCM_Element",
                                      {"Role": "Perimeter CRAH", "Zone": "DataHall",
                                       "Level": "LEVEL_0_DATA_HALL"}),
                                     ("Pset_DCM_CRAHData",
                                      {"CentreX": cx, "CentreY": (CRAH_Y0 + CRAH_Y1) / 2.0,
                                       "Width": CRAH_W, "Depth": CRAH_D,
                                       "Height": CRAH_H,
                                       "Location": "Perimeter - north wall"})])
        crahs.append(rec)

    # ---------------- PDUs ----------------
    pdus = []
    for i, row in enumerate(ROW_DEFS):
        rec = B.add_box("IfcElectricDistributionBoard", "PDU_%02d" % (i + 1), "PDU",
                        "USERDEFINED", PDU_X0, PDU_X1, row["y0"], row["y1"],
                        FF_Z, PDU_H, kind="pdu",
                        extra_psets=[("Pset_DCM_Element",
                                      {"Role": "Power distribution unit",
                                       "Zone": "DataHall",
                                       "Level": "LEVEL_0_DATA_HALL"}),
                                     ("Pset_DCM_PDUData",
                                      {"ServesRow": row["id"], "Height": PDU_H,
                                       "DedicatedSpaceZ0": PDU_DED_Z0,
                                       "DedicatedSpaceZ1": PDU_DED_Z1,
                                       "DedicatedSpaceHeight": PDU_DED_H})])
        rec["row"] = row["id"]
        pdus.append(rec)

    # ---------------- sprinkler heads (F-101) ----------------
    obstacles = [e["box"] for e in B.elements]
    sprinklers = []
    for j in range(SPRINKLER_NY):
        for i in range(SPRINKLER_NX):
            hx = (i + 0.5) * HALL_X / SPRINKLER_NX
            hy = (j + 0.5) * HALL_Y / SPRINKLER_NY
            rec = B.add_cyl("IfcFireSuppressionTerminal", "SPR_%02d_%02d" % (i + 1, j + 1),
                            "Sprinkler", "SPRINKLER",
                            (hx, hy, SPRINKLER_Z - 80.0), (hx, hy, SPRINKLER_Z),
                            SPRINKLER_R, kind="sprinkler",
                            extra_psets=[("Pset_DCM_Element",
                                          {"Role": "Sprinkler head", "Zone": "Plenum",
                                           "Level": "LEVEL_0_DATA_HALL"}),
                                         ("Pset_DCM_SprinklerData",
                                          {"DeflectorZ": SPRINKLER_Z,
                                           "GridX": i + 1, "GridY": j + 1,
                                           "RequiredClearance": SPRINKLER_CLEAR})])
            sprinklers.append(rec)
    # nudge any head that landed on a column out of the column footprint
    for rec in sprinklers:
        x0, y0, z0, x1, y1, z1 = rec["box"]
        for c in [e for e in B.elements if e["kind"] == "structure" and e["cls"] == "IfcColumn"]:
            cx0, cy0, _, cx1, cy1, _ = c["box"]
            if (x1 > cx0 and x0 < cx1 and y1 > cy0 and y0 < cy1):
                shift = (cx1 - x0) + 100.0
                rec["obj"].ObjectPlacement.RelativePlacement.Location.Coordinates = \
                    (x0 + shift, (y0 + y1) / 2.0, z0)
                rec["box"] = (x0 + shift, y0, z0, x1 + shift, y1, z1)
                x0, y0, z0, x1, y1, z1 = rec["box"]

    # ---------------- services ----------------
    services = []          # list of (service, rec)
    svc_boxes = {"TRAY": [], "BUS": [], "CHW": []}

    def add_service(kind, cls, name, otype, predef, box=None, cyl=None, extra=None):
        props = [("Pset_DCM_Element",
                  {"Role": kind, "Zone": "Overhead plenum",
                   "Level": "LEVEL_0_DATA_HALL"})]
        if cyl is not None:
            rec = B.add_cyl(cls, name, otype, predef, cyl[0], cyl[1], cyl[2],
                            kind=kind.lower(),
                            extra_psets=props + ([("Pset_DCM_ServiceRoute", extra)] if extra else []))
        else:
            rec = B.add_box(cls, name, otype, predef, box[0], box[3], box[1], box[4],
                            box[2], box[5], kind=kind.lower(),
                            extra_psets=props + ([("Pset_DCM_ServiceRoute", extra)] if extra else []))
        services.append((kind, rec))
        svc_boxes[kind].append(rec["box"])
        return rec

    def segid(kind, n):
        return "%s-S%03d" % (kind, n)

    nseg = {"TRAY": 0, "BUS": 0, "CHW": 0}

    # --- tray spine (entry -> south end of the last corridor) ---
    nseg["TRAY"] += 1
    add_service("TRAY", "IfcCableCarrierSegment", "Tray_Spine", "CableTray",
                "CABLETRAYSEGMENT",
                box=(TRAY_SPINE_X - TRAY_W / 2.0 + J, 0.0, TRAY_Z0,
                     TRAY_SPINE_X + TRAY_W / 2.0 - J, SPINE_Y1, TRAY_Z1),
                extra={"ServiceType": "Telecom cable tray", "SegmentID": segid("TRAY", nseg["TRAY"]),
                       "Tier": 1, "Zone": "Overhead", "Width": TRAY_W,
                       "Depth": TRAY_Z1 - TRAY_Z0, "EntryX": ENTRY_TRAY[0], "EntryY": ENTRY_TRAY[1]})
    # --- busway spine ---
    nseg["BUS"] += 1
    add_service("BUS", "IfcCableSegment", "Busway_Spine", "Busway",
                "BUSBARSEGMENT",
                box=(BUS_SPINE_X - BUS_W / 2.0 + J, 0.0, BUS_Z0,
                     BUS_SPINE_X + BUS_W / 2.0 - J, SPINE_Y1, BUS_Z1),
                extra={"ServiceType": "Power busway", "SegmentID": segid("BUS", nseg["BUS"]),
                       "Tier": 3, "Zone": "Overhead", "Width": BUS_W,
                       "Depth": BUS_Z1 - BUS_Z0, "EntryX": ENTRY_BUS[0], "EntryY": ENTRY_BUS[1]})
    # --- CHW spine ---
    nseg["CHW"] += 1
    add_service("CHW", "IfcPipeSegment", "CHW_Spine", "CHWSupply", "RIGIDSEGMENT",
                cyl=((CHW_SPINE_X, 0.0, CHW_ZC), (CHW_SPINE_X, SPINE_Y1, CHW_ZC), CHW_R),
                extra={"ServiceType": "Chilled water supply", "SegmentID": segid("CHW", nseg["CHW"]),
                       "Tier": 2, "Zone": "Overhead", "Radius": CHW_R,
                       "PipeOD": CHW_OD, "InsulationThickness": CHW_INS,
                       "EntryX": ENTRY_CHW[0], "EntryY": ENTRY_CHW[1]})

    # --- corridor rungs ---
    for c in CORRIDORS:
        yc = c["yc"]
        xe = c["x_end"]
        # tray
        nseg["TRAY"] += 1
        add_service("TRAY", "IfcCableCarrierSegment", "Tray_%s_W" % c["id"], "CableTray",
                    "CABLETRAYSEGMENT",
                    box=(7800.0, yc - TRAY_W / 2.0, TRAY_Z0,
                         TRAY_SPINE_X - TRAY_W / 2.0 + J, yc + TRAY_W / 2.0, TRAY_Z1),
                    extra={"ServiceType": "Telecom cable tray", "SegmentID": segid("TRAY", nseg["TRAY"]),
                           "Tier": 1, "Zone": "Overhead", "ServesRows": ",".join(c["rows"])})
        nseg["TRAY"] += 1
        add_service("TRAY", "IfcCableCarrierSegment", "Tray_%s_E" % c["id"], "CableTray",
                    "CABLETRAYSEGMENT",
                    box=(TRAY_SPINE_X + TRAY_W / 2.0 - J, yc - TRAY_W / 2.0, TRAY_Z0,
                         xe, yc + TRAY_W / 2.0, TRAY_Z1),
                    extra={"ServiceType": "Telecom cable tray", "SegmentID": segid("TRAY", nseg["TRAY"]),
                           "Tier": 1, "Zone": "Overhead", "ServesRows": ",".join(c["rows"])})
        # busway
        nseg["BUS"] += 1
        add_service("BUS", "IfcCableSegment", "Busway_%s_W" % c["id"], "Busway",
                    "BUSBARSEGMENT",
                    box=(7800.0, yc + 350.0, BUS_Z0,
                         BUS_SPINE_X - BUS_W / 2.0 + J, yc + 550.0, BUS_Z1),
                    extra={"ServiceType": "Power busway", "SegmentID": segid("BUS", nseg["BUS"]),
                           "Tier": 3, "Zone": "Overhead", "ServesRows": ",".join(c["rows"])})
        nseg["BUS"] += 1
        add_service("BUS", "IfcCableSegment", "Busway_%s_E" % c["id"], "Busway",
                    "BUSBARSEGMENT",
                    box=(BUS_SPINE_X + BUS_W / 2.0 - J, yc + 350.0, BUS_Z0,
                         xe, yc + 550.0, BUS_Z1),
                    extra={"ServiceType": "Power busway", "SegmentID": segid("BUS", nseg["BUS"]),
                           "Tier": 3, "Zone": "Overhead", "ServesRows": ",".join(c["rows"])})
        # chilled water
        nseg["CHW"] += 1
        add_service("CHW", "IfcPipeSegment", "CHW_%s_W" % c["id"], "CHWSupply",
                    "RIGIDSEGMENT",
                    cyl=((7800.0, yc - 450.0, CHW_ZC),
                         (CHW_SPINE_X - CHW_R + J, yc - 450.0, CHW_ZC), CHW_R),
                    extra={"ServiceType": "Chilled water supply",
                           "SegmentID": segid("CHW", nseg["CHW"]), "Tier": 2,
                           "Zone": "Overhead", "Radius": CHW_R, "PipeOD": CHW_OD,
                           "InsulationThickness": CHW_INS,
                           "ServesRows": ",".join(c["rows"])})
        nseg["CHW"] += 1
        add_service("CHW", "IfcPipeSegment", "CHW_%s_E" % c["id"], "CHWSupply",
                    "RIGIDSEGMENT",
                    cyl=((CHW_SPINE_X + CHW_R - J, yc - 450.0, CHW_ZC),
                         (xe, yc - 450.0, CHW_ZC), CHW_R),
                    extra={"ServiceType": "Chilled water supply",
                           "SegmentID": segid("CHW", nseg["CHW"]), "Tier": 2,
                           "Zone": "Overhead", "Radius": CHW_R, "PipeOD": CHW_OD,
                           "InsulationThickness": CHW_INS,
                           "ServesRows": ",".join(c["rows"])})

    # --- CHW header to the perimeter CRAHs (north wall) ---
    hx0 = CRAH_XS[0] - CRAH_W / 2.0 - 300.0
    hx1 = CRAH_XS[-1] + CRAH_W / 2.0 + 300.0
    nseg["CHW"] += 1
    add_service("CHW", "IfcPipeSegment", "CHW_CRAH_Header_W", "CHWSupply",
                "RIGIDSEGMENT",
                cyl=((hx0, CHW_CRAH_HEADER_Y, CHW_ZC),
                     (CHW_SPINE_X - CHW_R + J, CHW_CRAH_HEADER_Y, CHW_ZC), CHW_R),
                extra={"ServiceType": "Chilled water - CRAH header",
                       "SegmentID": segid("CHW", nseg["CHW"]), "Tier": 2,
                       "Zone": "Overhead", "Radius": CHW_R, "PipeOD": CHW_OD,
                       "InsulationThickness": CHW_INS, "ServesCRAHs": len(CRAH_XS)})
    nseg["CHW"] += 1
    add_service("CHW", "IfcPipeSegment", "CHW_CRAH_Header_E", "CHWSupply",
                "RIGIDSEGMENT",
                cyl=((CHW_SPINE_X + CHW_R - J, CHW_CRAH_HEADER_Y, CHW_ZC),
                     (hx1, CHW_CRAH_HEADER_Y, CHW_ZC), CHW_R),
                extra={"ServiceType": "Chilled water - CRAH header",
                       "SegmentID": segid("CHW", nseg["CHW"]), "Tier": 2,
                       "Zone": "Overhead", "Radius": CHW_R, "PipeOD": CHW_OD,
                       "InsulationThickness": CHW_INS, "ServesCRAHs": len(CRAH_XS)})

    # ---------------- service entries on the north wall ----------------
    for nm, (ex, ez, kind) in (("ServiceEntry_Tray", (ENTRY_TRAY[0], (TRAY_Z0 + TRAY_Z1) / 2.0, "TRAY")),
                               ("ServiceEntry_Busway", (ENTRY_BUS[0], (BUS_Z0 + BUS_Z1) / 2.0, "BUS")),
                               ("ServiceEntry_CHW", (ENTRY_CHW[0], CHW_ZC, "CHW"))):
        B.add_box("IfcBuildingElementProxy", nm, "ServiceEntry_" + kind, "USERDEFINED",
                  ex - 250.0, ex + 250.0, -WALL_T - 100.0, -WALL_T, ez - 250.0, ez + 250.0,
                  kind="entry",
                  extra_psets=[("Pset_DCM_Element",
                                {"Role": "Service entry", "Zone": "Envelope",
                                 "Level": "LEVEL_0_DATA_HALL"}),
                               ("Pset_DCM_ServiceEntry",
                                {"ServiceType": kind, "EntryX": ex, "EntryY": 0.0,
                                 "EntryZ": ez})])

    # ---------------- supports / hangers ----------------
    existing = [e["box"] for e in B.elements]

    def hits(box, pad=0.0):
        x0, y0, z0, x1, y1, z1 = box
        for (a0, b0, c0, a1, b1, c1) in existing:
            if (x1 > a0 + pad and x0 < a1 - pad and
                y1 > b0 + pad and y0 < b1 - pad and
                z1 > c0 + pad and z0 < c1 - pad):
                return True
        return False

    supports = []
    rod = 60.0

    def try_support(name, x, y, z_bot, z_top, service, spacing, max_spacing):
        for dx in (0.0, 120.0, -120.0, 240.0, -240.0, 360.0, -360.0):
            bx = (x + dx - rod / 2.0, y - rod / 2.0, z_bot,
                  x + dx + rod / 2.0, y + rod / 2.0, z_top)
            if not hits(bx):
                rec = B.add_box("IfcBuildingElementProxy", name, "Hanger_" + service,
                                "USERDEFINED", bx[0], bx[3], bx[1], bx[4], bx[2], bx[5],
                                kind="support",
                                extra_psets=[("Pset_DCM_Element",
                                              {"Role": "Hanger / support", "Zone": "Plenum",
                                               "Level": "LEVEL_0_DATA_HALL"}),
                                             ("Pset_DCM_SupportData",
                                              {"SupportsService": service,
                                               "Spacing": spacing,
                                               "MaxSpacing": max_spacing,
                                               "Compliant": spacing <= max_spacing})])
                existing.append(rec["box"])
                supports.append((service, rec["box"]))
                return True
        return False

    # busway supports: E-101 maximum 1500 mm -> place at 1400 mm centres
    for kind, rec in services:
        if kind != "BUS":
            continue
        b = rec["box"]
        cx, cy = (b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0
        if (b[3] - b[0]) >= (b[4] - b[1]):     # runs along X
            L = b[3] - b[0]
            n = max(1, int(math.ceil(L / 1400.0)))
            for k in range(n):
                x = b[0] + (k + 0.5) * L / n
                try_support("Support_Busway_%s_%d" % (rec["name"], k), x, cy,
                            BUS_Z1, SOFFIT_Z, "BUS", L / n, BUS_SUPPORT_MAX)
        else:                                   # runs along Y
            L = b[4] - b[1]
            n = max(1, int(math.ceil(L / 1400.0)))
            for k in range(n):
                y = b[1] + (k + 0.5) * L / n
                try_support("Support_Busway_%s_%d" % (rec["name"], k), cx, y,
                            BUS_Z1, SOFFIT_Z, "BUS", L / n, BUS_SUPPORT_MAX)
    # tray hangers
    for kind, rec in services:
        if kind != "TRAY":
            continue
        b = rec["box"]
        cx, cy = (b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0
        if (b[3] - b[0]) >= (b[4] - b[1]):
            L = b[3] - b[0]
            n = max(1, int(math.ceil(L / 1500.0)))
            for k in range(n):
                x = b[0] + (k + 0.5) * L / n
                try_support("Hanger_Tray_%s_%d" % (rec["name"], k), x, cy,
                            TRAY_Z1, SOFFIT_Z, "TRAY", L / n, TRAY_SUPPORT_MAX)
        else:
            L = b[4] - b[1]
            n = max(1, int(math.ceil(L / 1500.0)))
            for k in range(n):
                y = b[1] + (k + 0.5) * L / n
                try_support("Hanger_Tray_%s_%d" % (rec["name"], k), cx, y,
                            TRAY_Z1, SOFFIT_Z, "TRAY", L / n, TRAY_SUPPORT_MAX)
    # CHW hangers
    for kind, rec in services:
        if kind != "CHW":
            continue
        b = rec["box"]
        cx, cy = (b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0
        if (b[3] - b[0]) >= (b[4] - b[1]):
            L = b[3] - b[0]
            n = max(1, int(math.ceil(L / CHW_SUPPORT_MAX)))
            for k in range(n):
                x = b[0] + (k + 0.5) * L / n
                try_support("Hanger_CHW_%s_%d" % (rec["name"], k), x, cy,
                            CHW_ZC + CHW_R, SOFFIT_Z, "CHW", L / n, CHW_SUPPORT_MAX)
        else:
            L = b[4] - b[1]
            n = max(1, int(math.ceil(L / CHW_SUPPORT_MAX)))
            for k in range(n):
                y = b[1] + (k + 0.5) * L / n
                try_support("Hanger_CHW_%s_%d" % (rec["name"], k), cx, y,
                            CHW_ZC + CHW_R, SOFFIT_Z, "CHW", L / n, CHW_SUPPORT_MAX)

    # ---------------- drops / terminations ----------------
    # Every drop is a short horizontal segment that starts exactly on the face
    # of the service it taps (zero interpenetration) and points at the centre
    # of a specific cabinet it serves.  All drops stay at or above the 2650 mm
    # service band so the 2600 mm head-room rule is never violated.
    terms = []
    rack_rows = {}
    for rec in racks:
        rack_rows.setdefault(rec["row"], []).append(rec)

    def nearest_rack(row_id, x):
        return min(rack_rows[row_id],
                   key=lambda r: abs((r["box"][0] + r["box"][3]) / 2.0 - x))

    def add_drop(svc, name, rx, y0, y1, z0, z1, rk, ycen, cid):
        rec = B.add_box("IfcBuildingElementProxy", name, "Drop_" + svc, "USERDEFINED",
                        rx - 100.0, rx + 100.0, min(y0, y1), max(y0, y1), z0, z1,
                        kind="term",
                        extra_psets=[("Pset_DCM_Termination",
                                      {"ServiceType": svc, "ServesRows": rk["row"],
                                       "ServedElement": rk["name"], "ServedRackCentreX": rx,
                                       "ServedRackCentreY": ycen, "Type": "Drop",
                                       "Corridor": cid, "TargetX": rx, "TargetY": ycen})])
        terms.append(rec)
        return rec

    for c in CORRIDORS:
        yc = c["yc"]
        for rid in c["rows"]:
            row = [r for r in ROW_DEFS if r["id"] == rid][0]
            ycen = (row["y0"] + row["y1"]) / 2.0
            below = ycen < yc
            for pref in (8100.0, 16500.0):
                rk = nearest_rack(rid, pref)
                rx = (rk["box"][0] + rk["box"][3]) / 2.0
                # tray drop: leaves the tray side rail, points at the row
                if below:
                    ty0, ty1 = yc - TRAY_W / 2.0 - 300.0, yc - TRAY_W / 2.0
                else:
                    ty0, ty1 = yc + TRAY_W / 2.0, yc + TRAY_W / 2.0 + 300.0
                add_drop("TRAY", "Drop_Tray_%s_%s_%d" % (c["id"], rid, len(terms)),
                         rx, ty0, ty1, TRAY_Z0, TRAY_Z1, rk, ycen, c["id"])
                # busway drop
                if below:
                    by0, by1 = yc + 350.0 - 300.0, yc + 350.0
                else:
                    by0, by1 = yc + 550.0, yc + 550.0 + 300.0
                add_drop("BUS", "Drop_Busway_%s_%s_%d" % (c["id"], rid, len(terms)),
                         rx, by0, by1, BUS_Z0, BUS_Z1, rk, ycen, c["id"])
                # CHW drop (insulated branch stub)
                if below:
                    cy0 = yc - 450.0 - CHW_R
                    cy1 = cy0 - 300.0
                else:
                    cy0 = yc - 450.0 + CHW_R
                    cy1 = cy0 + 300.0
                rec = B.add_cyl("IfcBuildingElementProxy",
                                "Drop_CHW_%s_%s_%d" % (c["id"], rid, len(terms)),
                                "Drop_CHW", "USERDEFINED",
                                (rx, cy0, CHW_ZC), (rx, cy1, CHW_ZC), CHW_R, kind="term",
                                extra_psets=[("Pset_DCM_Termination",
                                              {"ServiceType": "CHW", "ServesRows": rk["row"],
                                               "ServedElement": rk["name"],
                                               "ServedRackCentreX": rx,
                                               "ServedRackCentreY": ycen, "Type": "Drop",
                                               "Corridor": c["id"], "TargetX": rx,
                                               "TargetY": ycen})])
                terms.append(rec)

    # CRAH terminations: vertical branch from the CHW header down to 2700 mm,
    # touching (not penetrating) the underside of the header
    for i, rec in enumerate(crahs):
        cx = CRAH_XS[i]
        t = B.add_cyl("IfcBuildingElementProxy", "Termination_CRAH_%02d" % (i + 1),
                      "Termination_CHW_CRAH", "USERDEFINED",
                      (cx, CHW_CRAH_HEADER_Y, 2700.0),
                      (cx, CHW_CRAH_HEADER_Y, CHW_ZC - CHW_R), CHW_R * 0.75, kind="term",
                      extra_psets=[("Pset_DCM_Termination",
                                    {"ServiceType": "CHW", "ServesCRAH": "CRAH_%02d" % (i + 1),
                                     "Type": "Termination", "TargetX": cx,
                                     "TargetY": (CRAH_Y0 + CRAH_Y1) / 2.0,
                                     "ServedRackCentreY": (CRAH_Y0 + CRAH_Y1) / 2.0})])
        terms.append(t)

    # ---------------- diagnostics ----------------
    diag = compute_diagnostics(B, services, sprinklers, pdus, crahs)
    for rec, props in diag.get("sprinkler", []):
        B.add_pset(rec["obj"], "Pset_DCM_Clearance", props)
    for rec, props in diag.get("pdu", []):
        B.add_pset(rec["obj"], "Pset_DCM_Clearance", props)
    for kind, rec in services:
        B.add_pset(rec["obj"], "Pset_DCM_RoutingSplit",
                   {"UnderfloorLength": 0.0,
                    "OverheadLength": diag["lengths"][kind].get(rec["name"], 0.0),
                    "Zone": "Overhead"})
    B.finish()
    return B, diag


# ===========================================================================
# 4.  DIAGNOSTIC MEASUREMENTS
# ===========================================================================
def box_gap(a, b):
    """Signed separation on the best axis (positive = clear)."""
    gx = max(b[0] - a[3], a[0] - b[3])
    gy = max(b[1] - a[4], a[1] - b[4])
    gz = max(b[2] - a[5], a[2] - b[5])
    return max(gx, gy, gz)


def compute_diagnostics(B, services, sprinklers, pdus, crahs):
    out = {"lengths": {"TRAY": {}, "BUS": {}, "CHW": {}}}
    for kind, rec in services:
        b = rec["box"]
        if "p0" in rec:
            L = math.dist(rec["p0"], rec["p1"])
        else:
            L = max(b[3] - b[0], b[4] - b[1])
        out["lengths"][kind][rec["name"]] = L

    # sprinkler clearance to the top of each service passing underneath
    spl = []
    for rec in sprinklers:
        sx = (rec["box"][0] + rec["box"][3]) / 2.0
        sy = (rec["box"][1] + rec["box"][4]) / 2.0
        props = {"DeflectorZ": SPRINKLER_Z}
        for kind in ("TRAY", "BUS", "CHW"):
            best = None
            for kb, sr in services:
                if kb != kind:
                    continue
                b = sr["box"]
                if b[0] - 1.0 <= sx <= b[3] + 1.0 and b[1] - 1.0 <= sy <= b[4] + 1.0:
                    top = b[5]
                    if best is None or top > best[0]:
                        best = (top, sr["name"])
            if best is None:
                props["Clearance" + kind] = SPRINKLER_Z
                props[kind + "Under"] = "None"
            else:
                props["Clearance" + kind] = SPRINKLER_Z - best[0]
                props[kind + "Under"] = best[1]
        props["MinClearance"] = min(props["ClearanceTRAY"], props["ClearanceBUS"],
                                    props["ClearanceCHW"])
        props["RequiredClearance"] = SPRINKLER_CLEAR
        spl.append((rec, props))
    out["sprinkler"] = spl

    # PDU -> nearest CHW vertical clearance
    pdl = []
    for pre in pdus:
        b = pre["box"]
        best = None
        for kb, sr in services:
            if kb != "CHW":
                continue
            c = sr["box"]
            if c[0] < b[3] and c[3] > b[0] and c[1] < b[4] and c[4] > b[1]:
                dz = c[2] - b[5]
                if best is None or dz < best[0]:
                    best = (dz, sr["name"])
        props = {"PDUTopZ": b[5], "DedicatedSpaceZ0": PDU_DED_Z0,
                 "DedicatedSpaceZ1": PDU_DED_Z1}
        if best is None:
            props["ClearanceToCHW"] = 99999.0
            props["CHWOverhead"] = "None"
        else:
            props["ClearanceToCHW"] = best[0]
            props["CHWOverhead"] = best[1]
        props["DedicatedSpaceClear"] = props["ClearanceToCHW"] >= PDU_DED_H
        pdl.append((pre, props))
    out["pdu"] = pdl

    # tray / busway separation
    sep = None
    for kb, rb in services:
        if kb != "BUS":
            continue
        for kt, rt in services:
            if kt != "TRAY":
                continue
            g = box_gap(rt["box"], rb["box"])
            if sep is None or g < sep[0]:
                sep = (g, rt["name"], rb["name"])
    out["tray_bus_separation"] = sep

    # CRAH distances to the CHW network
    cd = []
    for i, rec in enumerate(crahs):
        b = rec["box"]
        best = None
        for kb, sr in services:
            if kb != "CHW":
                continue
            g = box_gap(b, sr["box"])
            d = max(0.0, g)
            if best is None or d < best:
                best = d
        cd.append((rec["name"], best))
    out["crah_distance"] = cd
    return out


# ===========================================================================
# 5.  DRAWING NOTE RECONCILIATION
# ===========================================================================
RECONCILIATION = [
    {"sheet": "A-101", "note": "Hall clear internal 27000 x 24000 mm",
     "applied": "Room envelope modelled 27000 x 24000 mm; 200 mm perimeter walls."},
    {"sheet": "A-101", "note": "Structural grid 7200 mm offset 150 mm from the 600 mm floor-tile grid",
     "applied": "Columns at x/y = 150 + 7200k (300 x 300). Cabinet field placed between column "
                "lines (x 7800-11400 and 15000-18600) so every cabinet is on tile AND clear of "
                "every column; the circulation cross-aisle is centred on column line x = 14550 and "
                "re-registers the row (6 + 6 / 6 + 5 cabinets)."},
    {"sheet": "A-101", "note": "94 cabinets",
     "applied": "94 IfcFurniture/USERDEFINED/'Rack' instances, rows R1-R8 (12,12,12,12,12,12,11,11)."},
    {"sheet": "A-601", "note": "Cabinet 600 W x 1200 D x 2000 H, front facing the cold aisle",
     "applied": "Rack box 600x1200x2000; placement rotated 0 deg (front -Y) or 180 deg (front +Y) "
                "about the footprint centre; a 20 mm proud front door marks the facing."},
    {"sheet": "A-301", "note": "Finished floor to structural soffit 4500 mm; 600 mm underfloor plenum",
     "applied": "Soffit at +4500, base slab at -600, raised access floor -100..0, plenum usable."},
    {"sheet": "A-301", "note": "2600 mm minimum clear height above finished floor",
     "applied": "Lowest service soffit of every horizontal run = 2650 mm (tray). No service, hanger "
                "or termination below 2600 mm except items sitting on the floor."},
    {"sheet": "A-602", "note": "Containment: 600 mm wide ladder cable tray",
     "applied": "IfcCableCarrierSegment 'CableTray' 600 wide x 100 deep, tier 1 at 2650-2750 mm."},
    {"sheet": "A-602", "note": "300 mm minimum separation tray / busway",
     "applied": "Tray tier 2650-2750, busway tier 3200-3350 -> 450 mm vertical separation on every "
                "aligned and crossing segment."},
    {"sheet": "A-602", "note": "Tray hanger spacing 1500 mm max",
     "applied": "Tray hangers at <=1500 mm centres (IfcBuildingElementProxy ObjectType 'Hanger_TRAY')."},
    {"sheet": "M-101", "note": "CHW DN100 carrier pipe with 25.4 mm insulation",
     "applied": "Insulated pipe modelled at radius 82.55 mm (57.15 + 25.4); the insulation is part of "
                "the clash solid."},
    {"sheet": "M-101", "note": "Chilled water must serve every row and every perimeter CRAH",
     "applied": "Tier-2 spine at x = 12600 with a rung in each of the four corridors plus a north-wall "
                "CRAH header over all 8 perimeter units, with explicit CRAH terminations."},
    {"sheet": "E-101", "note": "Busway 200 mm wide, service entry on the north wall",
     "applied": "IfcCableSegment BUSBARSEGMENT 200 x 150, tier 3 at 3200-3350 mm, entry at (10200, 0)."},
    {"sheet": "E-101", "note": "Busway support spacing 1500 mm max",
     "applied": "Busway supports placed at <=1400 mm centres along every segment."},
    {"sheet": "E-101", "note": "1800 mm dedicated electrical space above each PDU",
     "applied": "PDUs at x 6400-7000 in the row bands; the CHW network never enters the 2000-3800 mm "
                "prism above a PDU (verified: no CHW segment overlaps a PDU footprint)."},
    {"sheet": "F-101", "note": "Sprinkler grid: 104 heads at 4200 mm deflector level",
     "applied": "13 x 8 = 104 IfcFireSuppressionTerminal/SPRINKLER heads at z 4120-4200; heads that "
                "coincided with a column were shifted clear of the column footprint."},
    {"sheet": "F-101", "note": "460 mm clear below every deflector and NFPA 13 obstruction rule",
     "applied": "Highest service top = 3350 mm (busway) -> 850 mm clearance to the 4200 deflector, well "
                "over 460 mm; no run is wider than 1200 mm (tray 600, busway 200) so no additional heads "
                "are required beneath runs."},
    {"sheet": "A-602", "note": "Underfloor plenum available for routing",
     "applied": "All three services are routed overhead; underfloor length = 0 mm for each service and "
                "the plenum is left clear (reported in Pset_DCM_RoutingSplit)."},
]


# ===========================================================================
# 6.  MAIN
# ===========================================================================
def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join("output", "model.ifc")
    B, diag = build()
    d = os.path.dirname(os.path.abspath(out))
    if d and not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    # deterministic GlobalIds + header timestamp so repeated runs are byte-identical
    _rr = random.Random(20240501)
    for _e in B.model.by_type("IfcRoot"):
        _u = "%08x-%04x-%04x-%04x-%012x" % (_rr.getrandbits(32), _rr.getrandbits(16),
                                                          0x4000 | _rr.getrandbits(12),
                                                          0x8000 | _rr.getrandbits(14),
                                                          _rr.getrandbits(48))
        _e.GlobalId = ifcopenshell.guid.compress(_u)
    B.model.header.file_name.time_stamp = "2026-01-01T00:00:00"
    B.model.write(out)

    rec_path = os.path.join(d, "reconciliation.json")
    try:
        with open(rec_path, "w") as fh:
            json.dump({"model": "dc_model hall_seed005_d100",
                       "ifc": os.path.abspath(out),
                       "units": "millimetre",
                       "entries": RECONCILIATION,
                       "measured": {
                           "tray_busway_min_separation_mm": diag["tray_bus_separation"][0],
                           "crah_chw_distance_mm": dict(diag["crah_distance"]),
                           "service_lengths_mm": {k: sum(v.values()) for k, v in diag["lengths"].items()},
                       }}, fh, indent=2)
    except Exception:
        pass

    tot = {k: sum(v.values()) for k, v in diag["lengths"].items()}
    print("IFC written: %s" % os.path.abspath(out))
    print("elements: %d" % len(B.elements))
    print("service lengths (mm): %s" % tot)
    print("tray/busway separation (mm): %.1f" % diag["tray_bus_separation"][0])


if __name__ == "__main__":
    main(sys.argv)
