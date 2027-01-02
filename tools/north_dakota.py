"""North Dakota's sources, used by the fetch tools for an area marked "ND" in areas.py. Checked 2 Jan 2027.
Its land() needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

- National grassland, national park, BLM, state parks and wildlife areas, school trust land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only
  records of North Dakota. Public domain, no warranty. The grassland is of October 2024, the park and BLM of 2022, all state land of 2008.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
- Private land, and state land the other list lacks: BLM's national Surface Management Agency map. A work of the United States, "no warranty".
  https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale/MapServer (29 state, 31 private or unknown: only its private records)
  It is here because the Little Missouri National Grassland is a checkerboard: over half of the two squares is private. "Private land" is never
  shaded, a tap says it. Compared over both squares on 2 Jan 2027: the two lists agree on the grassland to within 0.13 percent of the ground, on
  the park 0.07 and on state land 0.7; no private record lies on any public one, and together they cover 99.7 percent.

Trails: Forest Service, USGS and OpenStreetMap. Roads on the grassland: Forest Service roads and OpenStreetMap.

Missing, and said on the state's page:
- The Forest Service's motor vehicle use service has no route at all for the Dakota Prairie Grasslands: a missing route is neither open nor closed.

Left out on purpose:
- The state's own layers (ND GIS Hub: trust land, game areas, hunting units, parcels): their terms were not read yet. So no hunting units, no property lines.
- PLOTS, private land the state rents for walk-in hunting: it changes every year, and the Game and Fish Department's own guide decides.
"""
import montana
from maine import cut_up, pieces, words
from new_york import PADUS

SMA = "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale/MapServer/"
THIN = dict(maxAllowableOffset=0.0001, geometryPrecision=5)


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"], words(a["Unit_Nm"])
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return 1, "National wildlife refuge" if use == "NWR" else "US Fish and Wildlife Service land", name
    if who == "USFS":
        return 2, "National forest", name
    if who == "SPR":
        return 3, "State park", name
    if who == "SFW":
        return 3, "State wildlife area", name if name.endswith("Wildlife Management Area") else name + " Wildlife Management Area"
    if who == "BLM":
        return 4, "BLM land", ""
    if who == "SLB":
        return 5, "State land", "North Dakota school trust land"
    if who == "TRIB":
        return 7, "Tribal land", name
    return None


def land(out, seen):
    found = []
    for f in montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp", "State_Nm='ND'", 5, **THIN):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if sort:
            found += [(sort, p) for p in pieces(f)]
        else:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
    if not any(sort[1] == "National forest" for sort, _ in found):
        print("North Dakota: no grassland in this area")
    for layer, where, sort in (("29", "1=1", (6, "State land", "")), ("31", "ADMIN_AGENCY_CODE='PVT'", (8, "Private land", ""))):
        before = len(found)
        for f in montana.everything(SMA + layer, "ADMIN_AGENCY_CODE", where, 1, **THIN):
            found += [(sort, p) for p in pieces(f)]
        if len(found) == before:
            raise SystemExit(f"BLM's map sent no {sort[1].lower()} here: ask again")
    cut_up(found, out, "North Dakota")
