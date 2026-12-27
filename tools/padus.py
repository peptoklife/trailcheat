"""Who manages the land, from the national list, for a state whose own layers come with a contract: minnesota.py, wisconsin.py, michigan.py.

PAD-US 4.1, "Fee Managers", U.S. Geological Survey, the same list as new_york.py. Terms: the dataset "is in the public domain"; no warranty.
Needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.
"""
import re

import montana
from maine import cut_up, pieces, words
from new_york import PADUS

DULL = {"", "Miscellaneous", "Unknown Park", "Private Land", "Gift Lands", "Forest Management", "Scattered Wildlife", "Statewide Habitat Areas", "Northeastern States District Office"}
NOT_GROUND = re.compile(r"school|elementary|water|arena|field|rink|playground|cemet|cemeb|unknown|golf|club", re.I)


def tidy(v):
    v = re.sub(r"\s*\([^)]*\)$", "", words(v))
    for wrong, right in (("Foreset", "Forest"), ("Willdlife", "Wildlife"), ("Towhship", "Township"), ("Mc Millan", "McMillan"), ("Mcmillan", "McMillan")):      # the record's own typing errors
        v = v.replace(wrong, right)
    v = re.sub(r"\s*-\s*(Wd|Iansr)$", "", v)
    if re.match(r"Rem-|MNRTF Parcel|Statewide |Scattered |Stream Bank Protection", v):
        return ""                                    # the office's word for a leftover or a program, no name
    return "" if v in DULL else re.sub(r"\bOf\b", "of", v)


def sort_of(a, state_sources):
    """One record -> (rank, kind on the map, name); None: left out. state_sources: the beginnings of "Agg_Src" that hold this state's own land."""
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
    if who in ("SPR", "SDNR", "SFW") and src.startswith(state_sources):
        if use == "SP" and "Trail" not in name:
            return 3, "State park", name
        return 4, "State wildlife area" if re.search(r"Wildlife (Management )?Area", name) else "State land", name
    if who == "CNTY" and re.search(r"\bforest\b", name, re.I):
        return 5, "Local government land", name      # Wisconsin's county forests
    if who in ("CITY", "CNTY", "REG") and "National Wildlife" not in name and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and name and not NOT_GROUND.search(name):
        return 5, "Local government land", name
    return None


def land(out, seen, code, state, state_sources):
    found = []
    for f in montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp,Agg_Src,Pub_Access,GIS_Acres", f"State_Nm='{code}'", 10, maxAllowableOffset=0.0001, geometryPrecision=5):
        a, sort = f["attributes"], sort_of(f["attributes"], state_sources)
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, state)
