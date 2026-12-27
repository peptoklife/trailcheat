"""Minnesota's sources, used by the fetch tools for an area marked "MN" in areas.py. Checked 27 Dec 2026.
Its land() needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

The state's own layers come with a contract, so this file uses one national list:

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey (the same list as new_york.py), only records of Minnesota.
  Terms: the dataset "is in the public domain"; no warranty. Its state land is what the Minnesota DNR gave in 2015: state forests, parks, waysides,
  scientific and natural areas and aquatic management areas. Land the state bought or sold since then is missing or wrong, and the counties'
  tax-forfeited land, a large part of the ground there, is not in it at all. The site says so.

The Boundary Waters Canoe Area Wilderness, forest roads and motor routes come from the Forest Service, trails from the Forest Service, USGS and
OpenStreetMap, as in every state.

Left out on purpose:
- Everything of the Minnesota DNR (trails with their uses, state forest roads, state land, water accesses, deer permit areas): its General Data and
  Software License Agreement (dnr.state.mn.us/sitetools/data_software_license.html) grants a "personal, non-exclusive, non-transferrable, limited
  license" and says "Your use of the data and/or software is acceptance on your part". Accepting terms is for the owner of the site to decide.
- The Superior Hiking Trail Association's own files: theirs, not asked for. The trail here is OpenStreetMap's.
"""
import re

import montana
from maine import cut_up, pieces, words
from new_york import PADUS


def tidy(v):
    v = re.sub(r"\s*\([^)]*\)$", "", words(v))
    return "" if v in ("Miscellaneous", "Unknown Park", "Northeastern States District Office") else re.sub(r"\bOf\b", "of", v)


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); None: left out."""
    who, use, name, src = a["Mang_Name"], a["Des_Tp"], tidy(a["Unit_Nm"]), a["Agg_Src"] or ""
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return 1, "National wildlife refuge" if use == "NWR" else "US Fish and Wildlife Service land", name
    if who == "USFS":
        return 2, "National forest", name
    if who == "DOD":
        return 6, "Military land", name
    if who == "BLM":
        return 6, "BLM land", name
    if who == "TRIB" and use == "TRIBL":
        return 7, "Tribal land", name                # the outline of a reservation: other owners' land lies inside, and theirs comes first
    if src.startswith("MNDNR_") and who in ("SPR", "SDNR", "SFW"):
        if use == "SP":
            return 3, "State park", name
        return 4, "State wildlife area" if "Wildlife Management Area" in name else "State land", name
    if who in ("CITY", "CNTY", "REG") and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and not re.search(
            r"school|elementary|water|arena|field|rink|playground|cemetery|unknown", name, re.I) and name:
        return 5, "Local government land", name
    return None


def land(out, seen):
    found = []
    for f in montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp,Agg_Src,Pub_Access,GIS_Acres", "State_Nm='MN'", 10, maxAllowableOffset=0.0001, geometryPrecision=5):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, "Minnesota")
