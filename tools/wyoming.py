"""Wyoming's own sources, used by the fetch tools for an area marked "WY" in areas.py. Checked 26 Dec 2026.

- Who manages the land: BLM Wyoming, Surface Management Agency. Terms: "as is", neither a legal document nor a survey, cite BLM.
  Private land is in it, so a tap can say so.
- Hunting units: Wyoming Game and Fish Department, deer hunt areas, 2026. Terms: "as is"; get the data from the department itself
  (done: this tool asks its own service); not to be used at a scale larger than 1:100,000, so a boundary is only a guide and
  the written description decides. Credit: "Wyoming Game and Fish Department". New edition every spring.
- Public access areas: the same department, the same terms. Owned by the state or under long easements (2024 edition).
- Snowmobile trails: Wyoming State Trails, published by the Bridger-Teton avalanche center (Forest Service), winter 2020-21.
  Terms: no warranty; the user checks the limits. Old, so ask the state for the current grooming.
- BLM routes and recreation sites: blm_public.py. BLM lists only some 2,100 routes for Wyoming, nearly all of the motor
  routes between 43 and 45 degrees north, west of the Powder River: elsewhere the roads come from the Forest Service, USGS and
  OpenStreetMap, and nothing says which are open.

Left out on purpose:
- Parcels: no statewide layer that may be reused was found. A tap still says "Private land", from the land records above.
- Off-road vehicle trails: the state's trail program publishes no data for them that was found.
- Walk-in hunting areas and hunter management areas (Game and Fish): private land opened to hunters for one season. On 26 Dec 2026
  the service still held 2025's, and an old edition would send people onto land that may be closed now. Its closed pieces also lie
  partly under the open ones (236 square km of the hunter management areas), so they must be cut out before any of it is drawn.
- River access points, fishing guide boat ramps and access roads (All_River_Access_Points, Facilities_FishingGuide_PublicView,
  PAA_Access, WIH_Access, WIF_Access) and state parks (WyomingStateParks): Game and Fish states no terms for them: ask first.
- Elk, antelope and other hunt areas: each kind has its own map, and the hunting layer can show one.
"""
import areas
import blm_public
import montana

LAND = "https://gis.blm.gov/wyarcgis/rest/services/lands/BLM_WY_Surface_Management_Agency_HUB/MapServer/1"
WGFD = "https://services6.arcgis.com/cWzdqIyxbijuhPLw/arcgis/rest/services/"
DEER = WGFD + "DeerHuntAreas/FeatureServer/3"
PUBLIC = WGFD + "PublicAccessAreaBoundaries/FeatureServer/0"
SNOW = ("https://services1.arcgis.com/gGHDlz6USftL5Pau/arcgis/rest/services/"
        "Wyoming_State_Snowmobile_Trails_(Public_Read_Only_View)/FeatureServer/3")

LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "USFS NGA": "National forest", "PVT": "Private land", "ST": "State land",
             "STW": "State wildlife area", "STP": "State park", "LG": "Local government land", "BIA": "Tribal land",
             "NPS": "National Park Service land", "BOR": "Bureau of Reclamation land", "USFWS": "National wildlife refuge",
             "DOD": "Military land", "USACE": "Army Corps of Engineers land", "DOE": "Department of Energy land",
             "USDA": "Other federal land", "VA": "Other federal land", "GSA": "Other federal land"}
# "WTR" is left to the lakes layer; "UND" and records with no manager are left out and counted


def land(out, seen):
    import fetch_land
    forest, had = None, set()
    for f in montana.everything(LAND, "LAND_MNGR,GIS_ACRES", "GEO_ST='WY'", maxAllowableOffset=0.0003, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        who = a["LAND_MNGR"]
        kind = LAND_KIND.get(who)
        if not kind or not rings or who == "LG" and (a["GIS_ACRES"] or 0) < 10:
            seen[who] = seen.get(who, 0) + 1
            continue
        if who == "USFS" and not forest:
            forest = blm_public.forest_namer()
        # one national grassland and one reservation in the state
        name = {"USFS NGA": "Thunder Basin National Grassland", "BIA": "Wind River Reservation"}.get(who, "")
        for poly in fetch_land.clip(rings, areas.BOX):
            if (kind, str(poly)) in had:         # a few pieces are listed twice
                continue
            had.add((kind, str(poly)))
            out.append({"type": "Feature", "properties": {"kind": kind, "name": forest(poly[0]) if who == "USFS" else name},
                        "geometry": {"type": "Polygon", "coordinates": poly}})


def hunt_units(feature):
    """The label on the map reads "<name> unit <number>": "Fossil deer unit 134"."""
    got = [feature({"name": ((a["HUNTNAME"] or "").strip() + " deer").strip(), "num": a["HUNTAREA"], "far": True}, g)      # far: not to be used closer than 1:100,000, js/map.js hides the lines
           for a, g in blm_public.shapes(DEER, "HUNTAREA,HUNTNAME") if a["HUNTAREA"]]
    if not got:                   # inside Yellowstone nobody hunts: right, if the list itself is whole
        if (montana.ask(DEER, where="1=1", returnCountOnly="true").get("count") or 0) < 100:
            raise SystemExit("Wyoming's deer hunt areas did not come: ask again")
        print("Wyoming: no deer hunt area here")
    return got


def hunt_areas(feature):
    return [feature({"kind": "access", "name": (a["PAA_Name"] or "").strip() + " Public Access Area", "far": True}, g)
            for a, g in blm_public.shapes(PUBLIC, "PAA_Name", thin=0.00005)]


def snow(have, feature):
    """The state's groomed and marked trails, where the Forest Service's own list does not already draw them."""
    there = [line for f in have for line in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])]
    out = []
    for f in montana.everything(SNOW, "Trail_name,Range", "Status='ACTIVE'", 100, geometryPrecision=6):
        a = f["attributes"]
        letter = " ".join((a["Trail_name"] or "").split())            # the state names its trails with letters, range by range
        where = a["Range"] + {"Wyoming": " Range", "Wind River": " Range", "Snowy": " Range", "Teton": " Range"}.get(a["Range"], "")
        name = " ".join(f"Snowmobile trail {letter}".split()) + f", {where} (state list of 2020-21)"
        out += [feature({"name": name}, {"type": "LineString", "coordinates": line})
                for line in blm_public.new_lines((f.get("geometry") or {}).get("paths") or [], there)]
    return out
