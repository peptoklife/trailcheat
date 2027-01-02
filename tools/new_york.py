"""New York's sources, used by the fetch tools for an area marked "NY" in areas.py. Checked 27 Dec 2026.
Its land() needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

The state's own trail, land and hunting layers may not be passed on, so this file uses one national list:

- Who manages the land, and the state's wilderness: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of New York.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  Terms: the dataset "is in the public domain"; no warranty. Its New York land comes from the state's Department of Environmental
  Conservation (DEC) as it stood on 13 Oct 2021: land the state bought or classified again after that is missing or has its old name.
  Only those records are used for the state; the older ones of 2011 to 2017 in the same list are not.

Trails come from USGS and OpenStreetMap, which also has the lean-tos, trailheads and boat launches.

Left out on purpose:
- DEC's layers on ArcGIS Online: DEC Trails and Campsites ("Data is not for distribution to third parties"), NYS DEC Lands, Wildlife Management
  Units, Wildlife Management Areas, Campgrounds and Boat Launches ("Secondary Distribution of the data is not allowed"), State Land Assets
  ("may NOT be distributed outside DEC without permission by the Division of Lands and Forests, GIS Section"). Ask landsforests@dec.ny.gov
  first. So there are no hunting units in New York.
- State Parks' layers (land, trails, snowmobile trails of 2026/27): "By accessing or using the OPRHP data ... you agree to be bound", for
  non-commercial use. Accepting terms is for the owner of the site to decide.
- data.ny.gov (lean-tos, primitive campsites, parking lots and boat launches on DEC land; the snowmobile network of 2019/20): the terms are among
  the freest anywhere ("you may use it as you wish"), but "Using Content from OPEN-NY constitutes your agreement". The owner's decision too.
- New York Protected Areas Database: "The user will not distribute the spatial data files". PAD-US holds an edition of it.
- Adirondack Park Agency's land classes: no terms found on its pages.
- Parcels: the state's public file has 38 counties, and neither Essex, Franklin nor Clinton is one of them. There is no lots() here.
- Trails of the Adirondack Mountain Club, Trailforks and the like: not theirs to give or not ours to take.
"""
import re

import areas
import blm_public
import montana
from maine import cut_up, pieces, words

PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
PRESERVE = "New York Forest Preserve"
PLACE = re.compile(r"\b(park|parks|parklands?|lands?|area|reservation|preserve|forest|woods|woodland|field|fields|lake|pond|trail|trailway|nature|center|sanctuary|arboretum|beach|landing|farm|open space|wetlands?|canal|common|green|property|garden|gardens|point|mountain|hill|hills|brook|creek|river)\b", re.I)


def tidy(v):
    v = re.sub(r"\bWma\b", "Wildlife Management Area", words(v)).replace("Primtive", "Primitive").replace("Mckenzie", "McKenzie")
    v = re.sub(r"\bMacintyre\b", "MacIntyre", v).replace("John Browns Farm", "John Brown's Farm")
    v = re.sub(r"^(.+?) Fp Deta(?:t)?ched Parcel$", r"New York Forest Preserve (detached parcel, \1)", v).replace("'S ", "'s ").replace("The Comeau", "Comeau")
    v = re.sub(r"\b[A-Z]{3,}\b", lambda m: m[0].capitalize(), v).replace(" OF ", " of ").replace("Vlg of", "Village of").replace(" + ", " ")
    v = re.sub(r"\bOf\b", "of", v)
    return "" if v in ("Unclassified", "Unknown Park") else v


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); None: left out."""
    who, use, name, src = a["Mang_Name"], a["Des_Tp"], tidy(a["Unit_Nm"]), a["Agg_Src"] or ""
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return 1, "National wildlife refuge" if use == "NWR" else "US Fish and Wildlife Service land", name
    if who == "DOD":
        return 5, "Military land", name
    if who == "SPR" and src.startswith("NYNHP_PADUS4"):
        return 2, "State park" if use == "SP" else "State land", name
    if who == "SDC" and src.startswith("NYNHP_PADUS4"):
        if "Wildlife Management Area" in name:
            return 3, "State wildlife area", name
        if use == "SW":                      # the wilderness layer has the name: a tap there reads "Land: New York Forest Preserve"
            return 3, "State land", PRESERVE
        return 4, "State land", name or PRESERVE
    if who in ("CITY", "CNTY", "UNKL") and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and not re.search(r"school|water|arena|unknown|finch pruyn|tennis|housing|little league|recreation center|athletic|\bcamp\b|35-406", name, re.I):
        return 6, "Local government land", name if PLACE.search(name) else ""      # a bare name is often a person's
    return None


def records(where="State_Nm='NY'"):
    return montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp,Agg_Src,Pub_Access,GIS_Acres", where, 10, maxAllowableOffset=0.0001, geometryPrecision=5)


def land(out, seen):
    found = []
    for f in records():
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    if not found and len(areas.STATES) > 1:        # a corner of the state only: records() has checked the empty answer against the service's count
        print("New York: no public land in this corner (the service's own count says so too)")
        return
    cut_up(found, out, "New York")


def wilderness():
    """The Forest Preserve's wilderness areas, whole, for fetch_trails.py: state rules (6 NYCRR 196.7) keep bicycles out of each of them, as federal law does elsewhere."""
    from shapely.geometry import mapping, shape
    from shapely.ops import unary_union
    where, by_name = "State_Nm='NY' AND Mang_Name='SDC' AND Des_Tp='SW' AND Agg_Src LIKE 'NYNHP_PADUS4%'", {}
    for a, g in blm_public.shapes(PADUS, "Unit_Nm", where, 0.0001):
        by_name.setdefault(tidy(a["Unit_Nm"]), []).append(shape(g).buffer(0))
    # one shape a name: fetch_trails.py keeps the first record of a name only. "holes": private land inside stays out.
    return [{"properties": {"name": name}, "geometry": mapping(unary_union(found)), "holes": True} for name, found in sorted(by_name.items())]
