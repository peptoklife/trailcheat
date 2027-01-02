"""Massachusetts' sources, used by the fetch tools for an area marked "MA" in areas.py. Checked 2 Jan 2027: Cape Cod only.
Its land() needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Massachusetts. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  The national seashore is the Park Service's own tracts (2022): houses and private lots inside the seashore are left open. The refuge is of 2021,
  state parks, wildlife areas and the towns' conservation land of 2003 to 2023.

Trails: USGS (the Park Service's among them) and OpenStreetMap.

Left out on purpose:
- MassGIS layers (open space, trails, parcels, wildlife zones): their terms were not read yet. So no property lines and no hunting zones.
- In PAD-US: land of land trusts, clubs and camps, water supply land, schools, cemeteries and golf courses, and any record that does not say "open".
"""
import re

import montana
from maine import cut_up, pieces, words
from new_york import PADUS, PLACE

NOT_GROUND = re.compile(r"school|water|well\s?field|athletic|field|playground|cemet|golf|club|unspecified|^town of|^city of|dump|landfill|seashore|rail trail|landing", re.I)

OWNER = re.compile(r"\b(property|gift|parcel|estate|purchase|acquisition|trust)\b|/", re.I)


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); None: left out."""
    who, owner, use, name = a["Mang_Name"], a["Own_Name"], a["Des_Tp"], re.sub(r"\s*\([^)]*\)$", "", words(a["Unit_Nm"]))
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return 1, "National wildlife refuge", name
    if owner == "SPR" and name.endswith("State Park"):
        return 2, "State park", name
    if owner in ("SFW", "SDNR") and name.endswith("Wildlife Management Area"):
        return 3, "State wildlife area", name
    if owner == "CITY" and use[:1] in "LS" and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and name and not NOT_GROUND.search(name):
        return 4, "Local government land", name if PLACE.search(name) and not OWNER.search(name) else ""      # named after who sold or gave it: no name
    return None


def land(out, seen):
    found = []
    for f in montana.everything(PADUS, "Unit_Nm,Own_Name,Mang_Name,Des_Tp,Pub_Access,GIS_Acres", "State_Nm='MA'", 50, maxAllowableOffset=0.0001, geometryPrecision=5):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if sort:
            found += [(sort, p) for p in pieces(f)]
        else:
            key = f"{a['Own_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
    cut_up(found, out, "Massachusetts")
