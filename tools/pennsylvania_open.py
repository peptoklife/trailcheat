"""Pennsylvania from the national lists alone, for every square that is not in areas.PASDA. Checked 1 Jan 2027.

The sets at PASDA that pennsylvania.py reads (WeConservePA's land, the Game Commission's trails, roads and parking, the Fish and Boat Commission's access
points, the counties' parcels) all say in their metadata, under "Distribution_Liability" or "Use_Constraints", that the user "shall indemnify, save harmless,
and, if requested, defend" those who made them (the Game Commission's roads and parking: "shall save the Commonwealth ... harmless"). That promise is for the
owner of the site to make, not for a tool: new squares do without them, and areas.PASDA lists the squares that were live before this was read.

- Who manages the land, and the state game lands: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Pennsylvania. Terms: the dataset "is in
  the public domain"; no warranty. Its Pennsylvania land is older than the state's own lists: land bought or sold since then is missing or wrong.
Trails come from the Forest Service, USGS and OpenStreetMap, roads too, boat ramps and parking from OpenStreetMap, snowmobile trails from the Forest Service.
Needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

Left out: Bucktail State Park, the name of 75 miles of valley with towns and private land in it (the state forest there is drawn); land trusts' and private land; parks under 10 acres.
"""
import re

import montana
from maine import cut_up, pieces, words
from new_york import PADUS
from padus import NOT_GROUND

STATE = ("PASDA_", "DU_", "USGS_")                 # where the records of the state's own land in PAD-US come from
NO_PARK = re.compile(r"\bsoccer\b|\bleague\b|expansion|acquisition|acquision|recreation center|community center park|^title \d", re.I)      # purchases and ball fields by their file names
GAME = re.compile(r"^(?:State Game Lands?|Sgl)\s*(?:No\.?\s*)?0*(\d+)", re.I)


def tidy(v):
    v = GAME.sub(r"State Game Lands \1", words(v))
    return re.sub(r"\s*\([^)]*\)$", "", v)


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"] or "", tidy(a["Unit_Nm"])
    if who == "USFS":
        return 0, "National forest", "Allegheny National Forest" if name.startswith("Allegheny") else name
    if who == "NPS":
        return 0, "National Park Service land", name
    if who == "FWS":
        return 0, "National wildlife refuge" if name.endswith("Refuge") else "US Fish and Wildlife Service land", name
    if who == "USACE":
        return 1, "Army Corps of Engineers land", name
    if who == "DOD":
        return (5, "Military land", name) if (a["GIS_Acres"] or 0) >= 100 else None
    if name == "Bucktail State Park" or re.search(r"hatchery|headquarters|\boffices?\b", name, re.I):
        return None
    closed = " (closed to the public)" if a["Pub_Access"] == "XA" else ""
    if who in ("SPR", "SDNR", "SFW") and (a["Agg_Src"] or "").startswith(STATE):
        if use == "SP" and "State Park" in name:
            return 1, "State park", name + closed
        if GAME.match(name):
            return 1, "State wildlife area", name + closed
        return (2 if "State Forest" in name else 3), "State land", ("" if name in ("Forest", "Restricted Area") else name) + closed      # a natural area inside a state forest: the forest's name
    if who in ("UNKL", "CITY", "CNTY", "REG") and a["Pub_Access"] == "OA" and use in ("LP", "LREC", "LCA") and (a["GIS_Acres"] or 0) >= 10 \
            and name and not NOT_GROUND.search(name) and not NO_PARK.search(name):
        return 4, "Local government land", name
    return None


def records(where=""):
    return montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp,Agg_Src,Pub_Access,GIS_Acres", "State_Nm='PA'" + where, 10, maxAllowableOffset=0.0001, geometryPrecision=5)


def land(out, seen):
    found = []
    for f in records():
        a = f["attributes"]
        sort = sort_of(a)
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, "Pennsylvania")


def hunt_areas(feature):
    """State game lands. State forests are open to hunting too, but they are on the map as land already."""
    found, out = [], []
    for f in records(" AND Mang_Name='SFW'"):
        sort = sort_of(f["attributes"])
        if sort and GAME.match(sort[2]):
            found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, "Pennsylvania, state game lands")
    return [feature({"kind": "access", "name": f["properties"]["name"]}, f["geometry"]) for f in out]
