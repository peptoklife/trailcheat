"""Virginia's own sources, used by the fetch tools for areas marked "VA" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: Virginia Conservation Lands, Department of Conservation and Recreation (DCR), Natural Heritage; service changed
  March 2026, DCR says the database is updated every quarter.
  https://services1.arcgis.com/PxUNqSbaWFvFgHnJ/arcgis/rest/services/VAConservationLands/FeatureServer/0
  Terms: "freely accessible to the public. The re-distribution of this dataset for profit is prohibited" (this site is free and has no
  ads). Not for legal use, no warranty. It holds national and state forests, parks, refuges, wildlife areas, city and county parks,
  and says who may enter. Shapes of different agencies overlap, so land() lets the best record win. It does not say where land is private.
- Trails in state parks: Virginia State Parks trails (DCR), changed December 2026.
  https://services1.arcgis.com/PxUNqSbaWFvFgHnJ/arcgis/rest/services/SP_Trails/FeatureServer/0
  Terms: not a legal document, no warranty, no liability; the user must use the data "appropriately".
- Boat ramps, launches and river access in state parks: State Parks points of interest (DCR). Terms as for the state park trails.
  https://services1.arcgis.com/PxUNqSbaWFvFgHnJ/arcgis/rest/services/SP_POI_assets/FeatureServer/12
- Boating access sites the state looks after: Virginia Landmarks, Virginia Geographic Information Network (VGIN), points marked "DWR Boating
  Access & Ramps", checked November 2026. Terms: Creative Commons CC0 1.0 (public domain). It does not say ramp or hand launch.
  https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Landmarks/FeatureServer/1
- Parcels: Virginia Parcels, VGIN with the counties and cities, fourth quarter of 2026. Terms: CC0 1.0 on VGIN's own listing
  (https://www.arcgis.com/home/item.html?id=29627d7c051a47dc8ce71b4484531ab3); for maps and analysis, not a survey.
  https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer/0
  Only the shape and the service's own record number are asked for. It has no owner names, but it has parcel numbers: never ask for them.
- Hunting: Virginia has no numbered hunting units; its 2026-2027 seasons go by county and city, with other rules east and west of the Blue Ridge
  and on national forest land. So counties and cities are drawn, from the Census Bureau's TIGERweb (a U.S. government work, no terms stated):
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1
  Wildlife management areas come from the conservation lands above. The regulations decide: https://dwr.virginia.gov/hunting/regulations/
- State forests with hunting: Department of Forestry, State Forests, boundaries of 2023. Terms: "no special restrictions or limitations for
  using the content", no warranty.
  https://services1.arcgis.com/zdPnl7ASQIo6PX54/arcgis/rest/services/VDOF_State_Forests/FeatureServer/0

Motor trails: the state parks' list has none. The national forest's (Peters Mill Run and Taskers Gap, South Pedlar, Rocky Run, the Virginia
Highlands motorcycle trail) come with vehicles and dates from the Forest Service's motor vehicle use map, which fetch_mvum.py reads. On state forests
only highway-legal vehicles on open roads (4VAC10-30-250), on state wildlife land only roads open to traffic (4VAC15-20-100).

Left out on purpose:
- DCR's Managed Trails (state, city and county trails, 2024): no terms of use are stated.
- The Department of Wildlife Resources' own services (wildlife area roads, gates and parking, 237 boating sites with ramp type, huntable lands).
  Its data page (https://dwr.virginia.gov/gis/data/) says that by accepting data "you must agree" to its conditions, with an "I Agree" button.
  Accepting terms is for the owner of the site to decide.
- Spearhead Trails, the ATV, UTV and dirt bike trails of the southwest: its site's content may not be reproduced or distributed "without prior
  written permission". Copies of its lines on ArcGIS Online (The Nature Conservancy's, a student's) state no terms and are not used either.
- The Department of Transportation's view of the trail list (2026): "for use in performing the official business of the Commonwealth".
- DCR's water access lists: "for planning purposes only", or no terms and gathered from other agencies' lists.
- Trails that DCR lists for the Forest Service, the Park Service and refuges (USGS has them), for the Department of Wildlife Resources (mostly gated
  roads), for private resorts, and sidewalks, paved paths and roads.
- Conservation easements, land trusts' and other private land, the state's tidal bottoms, and layers that only repeat others (wilderness).
- Snowmobile trails: no official state list was found, so there is no snow() here.
"""
import math
import re

import areas
import blm_public
import montana

DCR = "https://services1.arcgis.com/PxUNqSbaWFvFgHnJ/arcgis/rest/services/"
LAND, PARK_TRAILS = DCR + "VAConservationLands/FeatureServer/0", DCR + "SP_Trails/FeatureServer/0"
PARK_POINTS = DCR + "SP_POI_assets/FeatureServer/12"
FORESTS = "https://services1.arcgis.com/zdPnl7ASQIo6PX54/arcgis/rest/services/VDOF_State_Forests/FeatureServer/0"
VGIN = "https://vginmaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/"
LANDMARKS, PARCELS = VGIN + "VA_Landmarks/FeatureServer/1", VGIN + "VA_Parcels/FeatureServer/0"
COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"
PARCEL_ACRES = 10


def words(v):
    return " ".join(str(v or "").split())


# ---- Land. What MATYPE says -> (rank, kind on the map); the lowest rank wins where records overlap. What is not here is left out and counted.
SORT = {
    "National Forest": (0, "National forest"), "USFS Holding": (0, "National forest"),
    "National Park": (1, "National Park Service land"), "NPS Holding": (1, "National Park Service land"),
    "National Monument": (1, "National Park Service land"),
    "National Wildlife Refuge": (1, "National wildlife refuge"), "Federal Wildlife Sanctuary": (6, "Other federal land"),
    "National Fish Hatchery": (1, "US Fish and Wildlife Service land"),
    "State Park": (2, "State park"), "Interstate Park": (2, "State park"), "State Forest": (3, "State land"),
    "State Wildlife Management Area": (3, "State wildlife area"),
    "State Natural Area Preserve": (4, "State land"), "State Conservation Area": (4, "State land"), "DCR Land Holding": (4, "State land"),
    "DWR Land Holding": (4, "State land"), "DWR Conservation Area": (4, "State land"), "State Scenic Holding": (4, "State land"),
    "VA Outdoors Foundation Property": (4, "State land"), "VOF Holding": (4, "State land"), "DWR Water Access": (4, "State land"),
    "BLM Special Management Area": (1, "BLM land"),
    "Reservoir": (7, ""),                                              # the Army Corps of Engineers', or a city's: see sort_of()
    "Regional Park": (8, "Local government land"), "Local Park": (8, "Local government land"), "Local Open Space": (8, "Local government land"),
    "Local Battlefield Park": (8, "Local government land"), "Local Natural Area": (8, "Local government land"),
    "Military Installation": (6, "Military land"), "Military Recreation Area": (6, "Military land"),
    "Tribal Land Holding": (5, "Tribal land"), "Joint Resolution": (5, "Tribal land"),
}
SPELLING = {"Rapahannock": "Rappahannock", "Reservior": "Reservoir", "Kerr Reservoir/Buggs": "Kerr Reservoir (Buggs", "Hydro_Elec": "Hydroelectric"}


def tidy(name):
    name = words(name)
    for wrong, right in SPELLING.items():
        name = name.replace(wrong, right)
    if "(Buggs Island Lake" in name and ")" not in name:
        name += ")"
    name = re.sub(r"\bWMA\b", "Wildlife Management Area", name)
    name = re.sub(r" - water$", "", name)
    name = name.replace(" Park National Park", " Park")      # "Great Falls Park National Park"
    return name.replace("App Trail Corridor Land", "Appalachian Trail land").replace("State Natural Area Preserve", "Natural Area Preserve")


def sort_of(a):
    """One record -> (rank, kind, name), or None: left out."""
    what, level, layer = a["MATYPE"], a["MALEVEL"], a["LAYER"] or ""
    if what not in SORT or layer in ("EASEMENT", "COHOLD") or level == "Private" or layer == "FEE-P" and level != "State":
        return None
    rank, kind = SORT[what]
    name, may = tidy(a["LABEL"]), words(a["PUBACCESS"]).lower()
    if rank == 8 and ((a["TRACTACRE"] or 0) < 10 or re.search(r"\b(school|athletic|sports)\b", name, re.I)):      # ball fields, corner parks, schools
        return None
    if what == "Reservoir":
        kind = "Army Corps of Engineers land" if re.search("corps", words(a["MAAGENCY"]), re.I) else \
            "Other federal land" if level == "Federal" else "Local government land"
    if rank == 0:
        name = name if name.endswith("National Forest") else ""
    if kind == "State land" and re.fullmatch("DWR Holding|VOF Holding", name):
        name = ""
    # The record says who may enter; a tap has to say so too. Military and tribal land have a warning of their own.
    said = "closed to the public" if may.startswith("closed") and may != "closed-presumed" else "probably closed to the public: ask first" if may == "closed-presumed" else \
        "ask before you visit" if re.match("by |open by request|restricted", may) else "open part of the year" if "season" in may else ""
    if said and kind not in ("Military land", "Tribal land"):
        name = f"{name or kind} ({said})"
    return rank, kind, name


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("virginia.land needs shapely")
    import fetch_land
    found = []
    for f in montana.everything(LAND, "LABEL,MATYPE,MAAGENCY,MALEVEL,LAYER,PUBACCESS,TRACTACRE", "LAYER NOT IN ('EASEMENT','COHOLD')", 40,
                                maxAllowableOffset=0.0002, geometryPrecision=5):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            seen[a["MATYPE"]] = seen.get(a["MATYPE"], 0) + 1
            continue
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found += [(sort, q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8]
    if not found:
        print("Virginia: no public land in this area (the service's own count says so too)")
        return
    found.sort(key=lambda t: t[0][0])
    tree, cut = STRtree([p for _, p in found]), 0
    for i, ((_, kind, name), p) in enumerate(found):
        over = [found[j][1] for j in tree.query(p, predicate="intersects") if j < i]
        rest = p.difference(unary_union(over)) if over else p
        cut += rest.area < p.area * 0.99
        for q in getattr(rest, "geoms", [rest]):              # slivers left by the cutting, less than about 15 m wide, are dropped
            if q.geom_type != "Polygon" or q.area < 1e-8 or over and q.buffer(-0.00008).is_empty:
                continue
            q = set_precision(q, 0.00001)                     # five decimals, and still a sound shape after the rounding
            for r in getattr(q, "geoms", [q]):
                if r.geom_type == "Polygon" and not r.is_empty:
                    out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {
                        "type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in e.coords] for e in (r.exterior, *r.interiors)]}})
    print(f"Virginia: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Trails
USERS = {"H": "hikers", "B": "bicycles", "E": "horses"}
PLAIN = re.compile(r"(?:(?:un)?named |park |hiking |walking |nature |connector |red |blue |yellow |orange |white |green )*(?:trails?|connector|loop|path)?", re.I)


def called(name, place):
    """"Blue Trail" says little: with the place it does."""
    name, place = words(name), re.sub(r"\bNAP$", "Natural Area Preserve", re.sub(r"\bSF$", "State Forest", re.sub(r"\bSP$", "State Park", words(place))))
    name = re.sub(r" ?\((out|hiking only)\)$", "", name, flags=re.I)          # "(out)": the part outside the park
    name = "" if name.lower() in blm_public.NO_NAME else name
    if place and PLAIN.fullmatch(name):
        return f"{place}: {name}" if name else f"{place} trail"
    return name


def trails(add, parts, done):
    """The state parks' list, after USGS: whatever an earlier source has is not added again. No motor trail is in them."""
    left = {}

    def skip(why):
        left[why] = left.get(why, 0) + 1

    for f in montana.everything(PARK_TRAILS, "Trail_Name,Trail_User,LABEL,Status", "1=1", 100, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        who = words(a["Trail_User"])
        if words(a["Status"]) != "Open" or who in ("Staff", "W") or not paths:
            skip("state park: not open, staff only or water")
            continue
        may = [USERS[c] for c in who if c in USERS]
        note = "State parks list it for " + (", ".join(may[:-1]) + " and " + may[-1] if len(may) > 1 else may[0]) if may else ""
        add([p for p in paths if len(p) > 1], called(a["Trail_Name"], a["LABEL"]), "Virginia", note=note, by="Virginia State Parks")
    print("Virginia trail records left out:", left)


# ---- Parcels
# The Virginia Creeper Trail east of Damascus: destroyed by Hurricane Helene (September 2024), closed by the Forest Service, which said in July 2026 that it opens on March 31, 2027
# (Cardinal News, July 22, 2026; read 27 Dec 2026). Take this out once it is open. Abingdon to Damascus is open.
CREEPER = {"west": -81.775, "note": "Closed between Damascus and Whitetop since Hurricane Helene (2024). In July 2026 the Forest Service set March 31, 2027 for the opening. Ask before you go."}


def closed(features):
    """The trails, with the closed part of the Virginia Creeper Trail marked. A line that runs through Damascus is cut there."""
    out = []
    for f in features:
        g = f["geometry"]
        if "virginia creeper" not in (f["properties"].get("name") or "").lower() or g["type"] != "LineString" or max(c[0] for c in g["coordinates"]) <= CREEPER["west"]:
            out.append(f)
            continue
        runs = []
        for a, b in zip(g["coordinates"], g["coordinates"][1:]):
            east = (a[0] + b[0]) / 2 > CREEPER["west"]
            if runs and runs[-1][0] == east:
                runs[-1][1].append(b)
            else:
                runs.append((east, [a, b]))
        for east, line in runs:
            out.append({**f, "geometry": {"type": "LineString", "coordinates": line},
                        "properties": {**f["properties"], **({"status": "Closed", "note": CREEPER["note"]} if east else {})}})
    return out


def lots(have, on_public, added):
    """For fetch_lots.py, called as utah.lots is: shape and record number only, about 10 acres or more."""
    import fetch_lots
    west, south, east, north = areas.BOX

    def near(ring):
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        return max(xs) >= west and min(xs) <= east and max(ys) >= south and min(ys) <= north

    # The layer measures in web Mercator, which stretches land here.
    least, count, twins = round(PARCEL_ACRES * 4046.86 / math.cos(math.radians((south + north) / 2)) ** 2), 0, set()
    for ft in montana.everything(PARCELS, "OBJECTID", f"Shape__Area>={least}", 200, geometryPrecision=6,
                                  maxAllowableOffset=0.00001):                            # thinned to about a metre
        count += 1
        key = ("virginia", "", str(ft["attributes"]["OBJECTID"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        rings = [r for r in rings if near(r)]                 # the national forest is a few parcels of hundreds of parts: only those here
        if not rings or str(rings) in twins:                  # one shape is at times listed under several numbers
            continue
        twins.add(str(rings))
        if key in have:
            continue
        big = max(rings, key=len)
        added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": "virginia",
                                                        "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                      "geometry": {"type": "Polygon", "coordinates": rings}}
    print(f"virginia: {count} parcels of about {PARCEL_ACRES} acres or more in the area")
    if not count:
        print("virginia: the service counts none here")


# ---- Hunting
def hunt_units(feature):
    """The label on the map is the name alone where there is no number: "Bath County"."""
    got = [feature({"name": a["NAME"]}, g) for a, g in blm_public.shapes(COUNTIES, "NAME", "STATE='51'")]
    if not got:
        raise SystemExit("no Virginia county touches this area, though it is marked VA")
    return got


def hunt_areas(feature):
    """Wildlife management areas the record calls open, and the state forests that the Department of Forestry lists for hunting."""
    out = [feature({"kind": "access", "name": tidy(a["LABEL"])}, g) for a, g in
           blm_public.shapes(LAND, "LABEL", "MATYPE='State Wildlife Management Area' AND PUBACCESS='open' AND LAYER='FEE-S'", 0.0001)]
    out += [feature({"kind": "access", "name": words(a["Name"]) + " (state forest use permit needed)"}, g) for a, g in
            blm_public.shapes(FORESTS, "Name", "public_access='Yes' AND hunting_trapping='Yes'", 0.0001)]
    return out


# ---- Boats
def access(add):
    """For fetch_access.py. What kind of launch it is, is said only where the record says it. One badge for places side by side."""
    had = []

    def put(at, name, note, boat):
        if any(abs(x - at[0]) < 0.0025 and abs(y - at[1]) < 0.002 for x, y in had):
            return
        had.append(at)
        add(at, name, "siteBoat", note, boat=boat)

    kind = {"Boat Ramp": "Boat ramp", "Boat Launch Small Boat": "Launch for small boats", "River Access": "River access"}
    parks = [(words(a["LABEL"]), g) for a, g in blm_public.shapes(LAND, "LABEL", "MATYPE='State Park' AND LAYER='FEE-S'", 0.0001)]
    import fetch_land
    for f in montana.everything(PARK_POINTS, "OS_Type,OS_Name", "OS_Type IN ('Boat Ramp','Boat Launch Small Boat','River Access') AND Goes_on_OS='Yes'",
                                200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" not in g:
            continue
        at, what, name = [g["x"], g["y"]], kind[a["OS_Type"]], words(a["OS_Name"])
        park = next((n for n, s in parks for poly in (s["coordinates"] if s["type"] == "MultiPolygon" else [s["coordinates"]])
                     if sum(fetch_land.inside(at, r) for r in poly) % 2), "")
        if not name or name.lower() == a["OS_Type"].lower():
            name = f"{park} {what.lower()}" if park else what
        put(at, name[:1].upper() + name[1:], "Virginia State Parks record. Parking or launch fees may apply: check before you go.", what)
    for f in montana.everything(LANDMARKS, "LandmkName", "PlaceType='DWR Boating Access & Ramps'", 200, geometryPrecision=6):
        g, name = f.get("geometry") or {}, re.sub(r"^DWR (Boat(ing)? Access )?", "", words(f["attributes"]["LandmkName"]))
        if "x" in g and name and not re.search("storage|office", name, re.I):
            put([g["x"], g["y"]], name, "State boating access, from Virginia's list of landmarks. Ramp or hand launch: not stated. "
                "Some sites need a permit or license: check before you go.", "Boating access")
