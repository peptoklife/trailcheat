"""Who manages the land in Georgia, Alabama, South Carolina, Florida and Mississippi, from the national list (georgia.py, alabama.py, south_carolina.py, florida.py, mississippi.py), and in Illinois and Indiana (illinois.py, indiana.py).

PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of the state asked for. Terms: the dataset "is in the public domain"; no warranty.
National forest land is of October 2024 and park service tracts are of 2022. The states' own land is as old as the list each state sent in, named in "Agg_Src":
Alabama 2013, South Carolina 2014, Georgia 2020, Florida and Mississippi before 2016. Land bought or sold since then is missing or wrong.
Needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

Left out for every state: land trusts' and private land, mitigation banks, Georgia's lots of the Department of Transportation, Alabama's "State-owned Submerged Lands" (river
beds), Mississippi's 16th Section school land (rented out to farmers and hunters by the school boards: not public), parks under 10 acres, schools and ball fields.
"""
import re

import montana
from maine import cut_up, pieces, words
from new_york import PADUS
from padus import NOT_GROUND

FIELDS = "Unit_Nm,Mang_Name,Des_Tp,Agg_Src,Pub_Access,GIS_Acres"
NOT_LAND = re.compile(r"submerged|16th section|mitigation|office|hatchery|treatment|landfill|sprayfield|sports?plex|athletic|baseball|softball|soccer|recreation (center|department|complex)|\bschool\b|\bcollege\b|\bcampus\b|^unknown|^\d+-\d+$", re.I)
STATE_LAND = ("SDNR", "SFW", "SPR", "SDOL", "OTHS", "SDC")
WIDE = re.compile(r"\bWma\b")


def tidy(v):
    v = WIDE.sub("Wildlife Management Area", re.sub(r"\s*\([^)]*\)$", "", words(v)))
    v = re.sub(r"(?<= )(Of|And|The)(?= )", lambda m: m[1].lower(), v)
    return "" if v.lower() in ("sdnr", "sfw", "spr") else re.sub(r"\bSouth Par$", "South Park", v.replace("Desoto State Park", "DeSoto State Park").replace("Moriane", "Moraine").replace("Soliders", "Soldiers").replace("Mc Bennett", "McBennett").replace("Mcmillan", "McMillan"))      # the code of an office is no name


def sort_of(a):
    """One record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"] or "", tidy(a["Unit_Nm"])
    if who == "USFS":
        return 0, "National forest", name if name.endswith("National Forest") else ""
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return (1, "National wildlife refuge", name) if name.endswith("Refuge") else (1, "US Fish and Wildlife Service land", "" if name.startswith("Farm Service") else name)
    if who == "DOD" or use == "MIL":
        return (2, "Military land", name) if (a["GIS_Acres"] or 0) >= 100 else None
    if a["Pub_Access"] == "XA" or NOT_LAND.search(name):
        return None
    if who == "USACE":
        return 5, "Army Corps of Engineers land", name
    if who == "BLM":
        return 6, "BLM land", ""
    if who in STATE_LAND or who == "UNK" and "Wildlife Management Area" in name:
        if use == "SP" and "State Park" in name:
            return 3, "State park", name
        return 4, "State wildlife area" if re.search(r"Wildlife (Management|and Environmental) Area", name) else "State land", name
    if who == "RWD" and (a["GIS_Acres"] or 0) >= 10:
        return 5, "State land", name                 # Florida's water management districts
    if who in ("CITY", "CNTY") and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and name and not NOT_GROUND.search(name):
        return 6, "Local government land", name
    return None


def records(code):
    return montana.everything(PADUS, FIELDS, f"State_Nm='{code}'", 10, maxAllowableOffset=0.0001, geometryPrecision=5)


def land(out, seen, code, state, leave=None, more=()):
    """leave: names that are no public ground in this state (a pattern). more: (sort, record) of another source."""
    found = [(sort, p) for sort, f in more for p in pieces(f)]
    for f in records(code):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort or leave and re.search(leave, sort[2], re.I):
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, state)
