"""California's own sources, used by the fetch tools for an area marked "CA" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library (~/.cache/trailcheat/venv/bin/python has it): run make_area.py with that Python.

- Who manages the land, with the names of parks, wildlife areas and state vehicular recreation areas: USGS Protected Areas
  Database (PAD-US) 4.1, fee owned land and tribal land. Terms: public domain, no warranty; cite the US Geological Survey. Its
  records here date from 2022 (state and local land, BLM) and October 2024 (Forest Service). Land it calls private or a land
  trust's is left out: no record here never means "private", only "not listed as public".
- The state line: US Census Bureau TIGERweb. Public domain, cite the Census Bureau.
- Forest names: the Forest Service's administrative boundaries, so the ground around Lake Tahoe reads "Lake Tahoe Basin Management
  Unit" and California's side of the Humboldt-Toiyabe reads that, on both sides of the state line.
- Deer zones: California Department of Fish and Wildlife (CDFW), ds342. Terms: Creative Commons Attribution 4.0; "an
  approximation", for general location only. The lines were drawn in 2014. The zones on CDFW's page for the 2026 season are the
  same ones, but section 360 of the regulations decides where a line runs: look again each year.
- Wildlife areas and public access: CDFW Public Access Lands, ds3077. Terms: Creative Commons Attribution 4.0, as is.
  Ecological reserves and hatcheries are not shown as hunting access.
- Sno-parks: the 18 places in the State Parks SNO-PARK brochure of 2025 (ohv.parks.ca.gov), typed over by hand: name, position and
  whether snowmobiles may start there. Facts only, no map or text of theirs. Look for a new brochure each winter.
- Parcels: shape and record number of parcels of about 10 acres or more, nothing else, from the two counties found that give theirs
  a license to reuse them. Nevada County (Truckee, Grass Valley): Creative Commons Attribution 4.0. Mono County (Mammoth Lakes,
  Bridgeport): Creative Commons Attribution-ShareAlike 4.0, to be cited "GIS data derived, modified, reduced, and/or processed
  from Mono County source data, available at http://gis.mono.ca.gov". Both layers also hold addresses: never ask for them.
- BLM's open riding areas, where a whole area is open to motor vehicles and not only its routes: BLM California's off-highway vehicle
  areas (BLM_CA_OHV), only those marked "Open". Terms: "as is", as BLM's other layers. They only give the land its name in a tap.
- BLM routes and recreation sites: blm_public.py. BLM California's own words for a limit are put into the site's words here.

Left out on purpose:
- State Parks' own layers (boundaries, routes, campgrounds, parking): "may not be sold or altered", and commercial use needs leave.
  We thin and sort what we draw. Its parks and vehicular recreation areas come from PAD-US, their trails and camps from USGS and
  OpenStreetMap. Ask geodata@parks.ca.gov before using them.
- The California Protected Areas Database (calands.org): free to use, but use counts as agreeing to cover its makers' legal costs.
  PAD-US holds a copy of it from 2022. CAL FIRE's land ownership layer is made from it as well.
- CAL FIRE's statewide parcels: licensed from a company, "prohibited from downloading, redistributing".
- Tuolumne County parcels: Open Database License, which cannot go into one file with Mono County's license. The other counties around
  the Sierra state no terms, or forbid reuse.
- Boat ramps: no state list that may be reused was found. Forest Service, BLM and OpenStreetMap ramps are drawn.
- The state's 29 snowmobile trailheads outside sno-parks: no list with positions was found. The Forest Service's are drawn.
- BLM California land records: they call private land "undetermined" and hold no names.
"""
import math
import re

import areas
import montana

PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
STATE = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0"
CDFW = "https://services2.arcgis.com/Uq9r85Potqm3MfRV/arcgis/rest/services/"
DEER, ACCESS = CDFW + "biosds342_fpu/FeatureServer/0", CDFW + "biosds3077_fpu/FeatureServer/0"
SHARED = "https://gis.blm.gov/arcgis/rest/services/recreation/BLM_Natl_Recreation/MapServer/9"
SHARED_NAME = "Johnson Valley Shared Use Area"                      # js/map.js knows it by this name
OHV = "https://gis.blm.gov/caarcgis/rest/services/transportation/BLM_CA_OHV/FeatureServer/0"
PARCELS = {     # county -> (service, parcels of 10 acres or more)
    "nevada county": ("https://maps.nevadacountyca.gov/arcgis/rest/services/web_public/Open_Data_Layers_Nevada_County_1/FeatureServer/200", "GISACRES>=10"),
    "mono": ("https://gis.mono.ca.gov/webgis/rest/services/OpenData/Cadastral/MapServer/1", "CalcAcres>=10"),
    # Left out (27 Dec 2026): San Bernardino County, whose terms are a disclaimer and nowhere say that the lines may be used again; Los Angeles County,
    # whose user must agree to "indemnify, defend and hold harmless" the county: the owner's to decide.
}

# ---- Land
MANAGER = {        # PAD-US manager -> the kind on the map. Where two records overlap, the one higher in this list wins.
    "TRIB": "Tribal land", "DOD": "Military land", "SPR": "State park", "SFW": "State wildlife area", "NPS": "National Park Service land",
    "FWS": "US Fish and Wildlife Service land", "USFS": "National forest", "BLM": "BLM land", "USBR": "Bureau of Reclamation land",
    "USACE": "Army Corps of Engineers land", "OTHF": "Other federal land", "SDNR": "State land", "SDC": "State land", "SDOL": "State land",
    "OTHS": "State land", "CNTY": "Local government land", "REG": "Local government land", "RWD": "Local government land",
    "JNT": "Local government land", "CITY": "Local government land"}
# PAD-US keeps the names from before forests were joined
TODAY = {f"{old} National Forest": f"{now} National Forest" for old, now in (
    ("Toiyabe", "Humboldt-Toiyabe"), ("Humboldt", "Humboldt-Toiyabe"), ("Shasta", "Shasta-Trinity"), ("Trinity", "Shasta-Trinity"))} | {f"{old} National Forest": "Rogue River-Siskiyou National Forests" for old in ("Rogue River", "Siskiyou")}      # as the Forest Service writes it
LOCAL_ACRES = 10            # state and local ground: town lots (the Tahoe Conservancy has some 1,800) and ball fields are left to the base map
LOCAL = ("State land", "Local government land")
NO_PLACE = re.compile(r"^(unnamed|unknown|farm service agency interest)|\b(field office|holding \d+|outliers|purchase unit|other|usfs|usa|cemetery|school|fields?|golf|proposed|united states)\b"
                      r"|^(blm|(city )?open space|flood control|wetlands?|welands|regional park|city park.*)$", re.I)
NOT_NOW = ("McClellan Air Force Base", "Point Arena Air Force Station")      # closed long ago: a business park, and grazing land


def owner_name(owner):
    """"Placer, County of" -> "Placer County", "South Lake Tahoe, City of" -> "City of South Lake Tahoe"."""
    owner = " ".join((owner or "").split())
    m = re.fullmatch(r"(.+), (County|City|Town) of", owner)
    if m:
        return f"{m[1]} County" if m[2] == "County" else f"{m[2]} of {m[1]}"
    return owner if re.match(r"California |University of California|Los Angeles", owner) else ""


def place_name(kind, unit, owner):
    unit = re.sub(r"'S\b", "'s", " ".join((unit or "").split()))
    if kind == "BLM land":
        return unit if re.search(r"national (monument|conservation area)|reserve$", unit, re.I) else ""
    if not unit or NO_PLACE.search(unit) or unit == owner:
        return owner_name(owner)
    if " " not in unit and re.search(r"Water District", owner or ""):      # ranches a water district bought keep the name of who had them: name the district
        return " ".join(owner.split())
    return unit


def not_public(a):
    """Ground of a company, a land trust or an owner the record does not know, closed or with no word on access: private ground a public agency only looks after.
    PAD-US has it among the public land (San Geronimo, a closed golf course). Easements are in another list of PAD-US, which we do not read."""
    return a["Own_Type"] in ("PVT", "NGO", "UNK") and a["Pub_Access"] in ("XA", "UK") and a["Unit_Nm"] not in PUBLIC_NOW


# Bought by the public since the record was made (PAD-US 4.1 still has California's list of 2022): its name in the record -> its name today, checked by hand on the agency's own page.
# San Geronimo, Marin County: the old golf course, there the Trust for Public Land's. Marin County Parks manages the park (sunrise to sunset; walking, bicycles, horses), the county's
# Fire Department the Commons with the parking. No motor use is listed. The county's own page on San Geronimo Park, read by hand 28 Dec 2026 (layers/permits.json has its link)
PUBLIC_NOW = {"San Geronimo County Park": "San Geronimo Park and Commons"}


SHUT_OUT = " (no public access on record)"
# The record is a yearly list (GreenInfo Network's, through PAD-US). Where the agency's own page says that a place is open, put its name here with the page: then nothing is added.
# The agency's own page says otherwise. Ocotillo Wells: 467 acres in the north that the park's map (January 2018) shows as
# "Travel on Trails and Roads Only", and its page names no closed ground (both read 28 Dec 2026)
OPEN_AFTER_ALL = {"Ocotillo Wells State Vehicular Recreation Area"}
IMPACT = "Carrizo Impact Area, Anza-Borrego Desert State Park (closed to everyone: unexploded bombs)"      # California Code of Regulations, title 14, section 4604, read 28 Dec 2026


def shut_out(a, kind, name):
    """The name with a word that a public place is closed, when the record says so. Military land has its own warning, tribal land its own words."""
    if a["Pub_Access"] != "XA" or a["Mang_Name"] in ("DOD", "TRIB") or a["Unit_Nm"] in OPEN_AFTER_ALL:
        return name
    if a["Unit_Nm"] == "Anza-Borrego Desert State Park" and (a["GIS_Acres"] or 0) > 20000:
        return IMPACT
    return (name or kind) + SHUT_OUT


def outline():
    """California, as one shape, a little beyond this area."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    got = montana.ask(STATE, where="STATE='06'", outFields="NAME", outSR=4326, geometryPrecision=5)["features"]
    rings = [r for f in got for r in f["geometry"]["rings"]]
    if len(got) != 1 or not rings:
        raise SystemExit("the Census Bureau sent no state line: ask again")
    return unary_union([Polygon(r).buffer(0) for r in rings])


def pieces(g, thin=False):
    """The polygons of a shape; thin: without the slivers that cutting leaves, less than about 15 m wide."""
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon" and p.area > 1e-8 and not (thin and p.buffer(-0.00008).is_empty):
            yield p


def feature(kind, name, p):
    rings = [[[round(x, 5), round(y, 5)] for x, y in r.coords] for r in (p.exterior, *p.interiors)]
    return {"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": rings}}


def shared(out):
    """The part of Johnson Valley the public shares with the Marines gets a name of its own (the military list calls it all the base).
    BLM's record, read 27 Dec 2026: "open to public recreation use for 10 months and for two months by the DOD for military training purposes".
    It stays "Military land", so a trip still warns; the tap says how it is shared. The rest of the base stays as it is."""
    import blm_public
    from shapely.geometry import shape
    from shapely.ops import unary_union
    near = [i for i, f in enumerate(out) if f["properties"]["kind"] == "Military land" and "Twentynine Palms" in (f["properties"]["name"] or "")]
    if not near:
        return
    got = montana.everything(SHARED, "FET_NAME", "FET_NAME='Johnson Valley Shared'", geometryPrecision=5)
    rings = [blm_public.shape((f.get("geometry") or {}).get("rings") or []) for f in got]
    if not any(rings):
        print("  Johnson Valley's shared part does not reach this square")
        return
    g = unary_union([shape(r).buffer(0) for r in rings if r])
    new = []
    for i in near:
        p, was = shape(out[i]["geometry"]).buffer(0), out[i]["properties"]
        new += [feature(was["kind"], was["name"], q) for q in pieces(p.difference(g), True)]
        new += [feature(was["kind"], SHARED_NAME, q) for q in pieces(p.intersection(g), True)]
    out[:] = [f for i, f in enumerate(out) if i not in near] + new


def land(out, seen):
    """Runs after the neighbours: what they hold on this side of the state line is cut off, and PAD-US is cut at the line."""
    try:
        from shapely.geometry import Polygon, box, shape
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("california.land needs shapely: run this with ~/.cache/trailcheat/venv/bin/python")
    import fetch_land
    here = outline().intersection(box(*areas.BOX).buffer(0.1))
    if here.is_empty:
        raise SystemExit("this area is marked CA but lies outside California")

    forests = {}
    for f in fetch_land.page(fetch_land.FORESTS, {"where": "1=1", "geometry": areas.BOX_TEXT, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                                                  "outSR": 4326, "outFields": "forestname", "maxAllowableOffset": 0.0003, "f": "geojson"}):
        if f.get("geometry"):
            name = f["properties"]["forestname"]
            forests[name] = unary_union([forests[name], shape(f["geometry"]).buffer(0)]) if name in forests else shape(f["geometry"]).buffer(0)

    def by_forest(p, name):
        """National forest land, cut where one forest's administration ends and the next begins."""
        rest = p
        for forest, g in forests.items():
            if rest.is_empty or not rest.intersects(g):
                continue
            for q in pieces(rest.intersection(g), True):
                yield forest, q
            rest = rest.difference(g)
        for q in pieces(rest, True):               # outside every administrative line: the record's own name, if it is a forest's
            yield TODAY.get(name, name), q

    kept = []
    for f in out:                                  # the neighbours' land
        for p in pieces(shape(f["geometry"]).buffer(0).difference(here), True):
            kind, name = f["properties"]["kind"], f["properties"]["name"]
            kept += [feature(kind, nm, q) for nm, q in (by_forest(p, name) if kind == "National forest" else [(name, p)])]
    out[:] = kept

    import blm_public
    riding = []                                    # (its MapServer twin sends these records without their shapes, and no error)
    for f in montana.everything(OHV, "OHV_AREA_NM", "LUP_OHV_DSGNTN='Open'", maxAllowableOffset=0.0002, geometryPrecision=5):
        g = blm_public.shape((f.get("geometry") or {}).get("rings") or [])
        if not g and not f.get("geometry"):
            raise SystemExit(f"{OHV}: {f['attributes']['OHV_AREA_NM']} came without its shape")
        if g:
            riding.append((f["attributes"]["OHV_AREA_NM"], shape(g).buffer(0)))

    def by_riding(p, name):
        """BLM land, cut at the edge of BLM's open riding areas (Johnson Valley, the Imperial Sand Dunes), which give it their name."""
        for area, g in riding:
            if p.intersects(g):
                yield from ((f"{area}, an open riding area", q) for q in pieces(p.intersection(g), True))
                p = p.difference(g)
        yield from ((name, q) for q in pieces(p))

    found = {}                                     # the place in MANAGER -> [(kind, name, polygon)]
    order = list(MANAGER)
    for f in montana.everything(PADUS, "Mang_Name,Own_Name,Own_Type,Pub_Access,Loc_Own,Unit_Nm,GIS_Acres", batch=10, maxAllowableOffset=0.0002, geometryPrecision=5):
        a = f["attributes"]
        if a["Mang_Name"] == "NGO" and a["Own_Name"] == "SPR" and a["Pub_Access"] == "OA":      # a state park that a friends' group runs for State Parks, open to all:
            a["Mang_Name"] = "SPR"                                                             # Austin Creek and Mendocino Woodlands (State Parks' own list has Austin Creek as a "Park Unit operated by other entity", 28 Dec 2026)
        who, kind = a["Mang_Name"], MANAGER.get(a["Mang_Name"])
        if not kind or a["Unit_Nm"] in NOT_NOW:
            seen[f"PAD-US {who}"] = seen.get(f"PAD-US {who}", 0) + 1
            continue
        if not_public(a):
            seen["PAD-US private, closed"] = seen.get("PAD-US private, closed", 0) + 1
            continue
        name = place_name(kind, a["Unit_Nm"], a["Loc_Own"])
        if kind == "Local government land" and name.startswith("California "):      # the state owns it, someone else looks after it
            name = ""
        if kind == "US Fish and Wildlife Service land" and "Refuge" in name:
            kind = "National wildlife refuge"
        name = PUBLIC_NOW.get(a["Unit_Nm"]) or shut_out(a, kind, name)
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            for p in pieces(Polygon(poly[0], poly[1:]).buffer(0).intersection(here)):
                found.setdefault(order.index(who), []).extend(
                    (kind, nm, q) for nm, q in (by_forest(p, name if name.endswith(("Forest", "Grassland")) else "") if who == "USFS"
                    else by_riding(p, name) if who == "BLM" else [(name, p)]))
    rows = []
    for k in sorted(found):                        # neighbouring lots of one owner are one piece
        same = {}
        for kind, name, p in found[k]:
            same.setdefault((kind, name), []).append(p)
        acre = 4047 / 111320 ** 2 / math.cos(math.radians(areas.BOX[1]))
        rows += [(kind, name, p) for (kind, name), ps in sorted(same.items(), key=lambda x: not x[0][1].endswith((SHUT_OUT, "bombs)"))) for p in pieces(unary_union(ps))
                 if kind not in LOCAL or p.area > LOCAL_ACRES * acre]
    if not rows:
        raise SystemExit("PAD-US sent no public land at all for this area: ask again")
    tree = STRtree([p for _, _, p in rows])
    for i, (kind, name, p) in enumerate(rows):      # nothing is shaded twice
        over = [rows[j][2] for j in tree.query(p, predicate="intersects") if j < i]
        rest = p.difference(unary_union(over)) if over else p
        out += [feature(kind, name, q) for q in pieces(rest, bool(over))]
    shared(out)


# ---- BLM's routes: California's words for a limit -> the ones blm_public.limits() reads
SHUT = "authorized use only"
NO_MOTOR = re.compile(r"without motors|non-mechanized|non-motorized|foot and equestrian", re.I)


def blm_words(p):
    text = " ".join((p.get("OHV_DSGNTN_LIM_EXPLAIN") or "").split())
    p = dict(p, OHV_DSGNTN_LIM_EXPLAIN=text)
    if re.search(r"authorized/permitted|contractor staff|competitive|disturbance/closed", text, re.I):
        p["OHV_DSGNTN_LIM_EXPLAIN"] = SHUT
    elif NO_MOTOR.search(text):
        p.update(OHV_DSGNTN_LIM_EXPLAIN="", PLAN_OHV_ROUTE_DSGNTN="Closed")
    elif text.lower().startswith("closed to ohv recreation"):
        p["OHV_DSGNTN_LIM_EXPLAIN"] = "Closed to off-highway riding; only designated county roads and highways are open"
    elif text == "Street Legal Only":
        p.update(OHV_DSGNTN_LIM_EXPLAIN="", PLAN_ALLOW_MODE_TRNSPRT="STRT_LGL_VEH")
    elif text == "ATV\\UTV":
        p.update(OHV_DSGNTN_LIM_EXPLAIN="", PLAN_ALLOW_MODE_TRNSPRT="MTC_ATV_UTV_SHARED")
    elif text == "Motorized,No Designation Given" and p.get("PLAN_ALLOW_MODE_TRNSPRT") == "ALL_MOTO_VEH":
        p["OHV_DSGNTN_LIM_EXPLAIN"] = ""           # the desert plan's words for a motor route with no narrower limit
    elif text == "Motorized,No Designation Given":
        p["OHV_DSGNTN_LIM_EXPLAIN"] = "Used by motor vehicles, but BLM has not said which are allowed"
    return p


# ---- Wilderness
def wilderness(found):
    """One wilderness can be looked after by two agencies, and each lists its own part under the same name ("Granite Mountain
    Wilderness (CA)" at the Forest Service, without the state at BLM). fetch_trails.py takes a name once: join the parts first."""
    from shapely.geometry import Polygon, mapping
    from shapely.ops import unary_union

    def solid(rings):           # some records keep separate areas as extra rings of one shape: a ring inside another is a hole, one beside it is not
        g = Polygon()
        for ring in sorted((Polygon(r).buffer(0) for r in rings if len(r) > 3), key=lambda q: -q.area):
            g = g.symmetric_difference(ring)
        return g

    parts = {}
    for f in found:
        p = f["properties"]
        name = re.sub(r" \((CA|NV)\)$", "", p.get("wildernessname") or p.get("name") or p.get("NLCS_NAME") or "")
        g = f.get("geometry")
        if g:
            parts.setdefault(name, []).extend(solid(poly) for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]))
    out = []
    for name, gs in parts.items():
        g = unary_union(gs)
        whole = [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon"]
        out.append({"properties": {"name": name}, "geometry": {"type": "MultiPolygon", "coordinates": [mapping(q)["coordinates"] for q in whole]}})
    return out


# ---- Parcels
def mostly_public(ring, on_public):
    """The counties do not say who owns a parcel. A large one can be partly public: call it private only when little of it is (under about 30 percent)."""
    from shapely.geometry import Point, Polygon
    g = Polygon(ring).buffer(0)
    x0, y0, x1, y1 = g.bounds
    spots = [(x0 + (x1 - x0) * (i + 0.5) / 7, y0 + (y1 - y0) * (j + 0.5) / 7) for i in range(7) for j in range(7)]
    w, s, e, n = areas.BOX                    # the land records stop at the edge of the square: past it nothing is known
    spots = [q for q in spots if w <= q[0] <= e and s <= q[1] <= n and g.contains(Point(q))] or [g.representative_point().coords[0]]
    return sum(bool(on_public(q)) for q in spots) > 0.3 * len(spots)


def lots(have, on_public, added):
    import fetch_lots
    for county, (service, where) in PARCELS.items():
        count, twins = 0, set()
        for ft in montana.everything(service, "OBJECTID", where, 100, geometryPrecision=6):
            count += 1
            key = ("california " + county, "", str(ft["attributes"]["OBJECTID"]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if not rings or str(rings) in twins:      # a parcel with several owners is listed once for each
                continue
            twins.add(str(rings))
            if key not in have:
                big = max(rings, key=len)
                added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                                "private": not mostly_public(big, on_public)},
                              "geometry": {"type": "Polygon", "coordinates": rings}}
        print(f"california, {county}: {count} parcels of 10 acres or more in the area")


# ---- Hunting
def hunt_units(feature):
    """The zones have a letter and a number and no name: "California deer zone X8"."""
    import blm_public
    got = [feature({"name": "California deer zone " + re.sub(r" \((\w+) Unit \d+\)", lambda m: f" ({m[1].lower()} unit)", a["Zone_Nam"].strip())}, g)
           for a, g in blm_public.shapes(DEER, "Zone_Nam")]
    if not got and areas.AREA not in ("santacruzisland", "santarosaisland"):   # CDFW draws no zone on the northern Channel Islands (asked 28 Dec 2026: 0 of its 46 there)
        raise SystemExit("CDFW sent no deer zones: they cover the state, so ask again")
    return got


def hunt_areas(feature):
    import blm_public
    return [feature({"kind": "access", "name": " ".join(a["PROP_NAME"].split())}, g)
            for a, g in blm_public.shapes(ACCESS, "PROP_NAME", "PROP_TYPE IN ('Wildlife Area','Public Access')", 0.00005)]


# ---- Sno-parks: name, latitude, longitude (degrees, minutes, seconds, as printed), snowmobiles
SNO_PARKS = (
    ("Yuba Pass", (39, 37, 1.20), (120, 29, 23.10), True), ("Donner Summit", (39, 20, 23.54), (120, 20, 38.25), False),
    ("Blackwood Canyon", (39, 6, 50.77), (120, 9, 30.12), True), ("Taylor Creek", (38, 55, 56.95), (120, 3, 27.61), False),
    ("Echo Lake", (38, 49, 26.63), (120, 2, 2.69), False), ("Hope Valley", (38, 44, 53.70), (119, 56, 23.34), True),
    ("Carson Pass", (38, 41, 42.72), (119, 59, 22.50), False), ("Meiss Meadow", (38, 41, 46.81), (119, 59, 30.28), False),
    ("Iron Mountain", (38, 37, 44.19), (120, 12, 49.87), True), ("Round Valley", (38, 29, 5.69), (120, 1, 10.63), False),
    ("Lake Alpine", (38, 28, 54.20), (120, 1, 2.46), True), ("Spicer", (38, 25, 44.44), (120, 4, 38.01), True),
    ("Highway 108", (38, 16, 1.47), (119, 59, 30.31), True), ("Tamarack", (37, 9, 45.02), (119, 12, 8.50), True),
    ("Coyote", (37, 10, 3.20), (119, 12, 22.92), False), ("Eastwood", (37, 15, 21.04), (119, 9, 39.10), True),
    ("Huntington Lake", (37, 15, 5.30), (119, 10, 27.23), True), ("Rock Creek", (37, 29, 40.18), (118, 43, 3.39), False))


def access(add):
    """The state's sno-parks, for fetch_access.py, which keeps those in the area."""
    def degrees(v):
        return v[0] + v[1] / 60 + v[2] / 3600
    for name, lat, lon, snowmobiles in SNO_PARKS:
        add([-degrees(lon), degrees(lat)], name + " Sno-Park", "siteSno",
            "California sno-park. " + ("For snowmobiles and others. " if snowmobiles else "Not for snowmobiles. ") +
            "Plowing, grooming and permits change: check before you go.", fee="Sno-Park permit needed November 1 to May 30")
