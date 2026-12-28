"""Utah's own sources, used by the fetch tools for an area marked "UT" in areas.py. Checked 26 Dec 2026.

- Who manages the land: Trust Lands Administration, Land Ownership Agency (its new service; the old Land_Ownership one stopped
  being updated on 1 Dec 2026). Terms: "for REFERENCE USE ONLY and is not suitable for legal, engineering, or surveying
  purposes"; no liability. Private land is in it, so a tap can say so.
- Trails, trailheads, boat ramps and parcels: Utah Geospatial Resource Center (UGRC). Terms: Creative Commons Attribution 4.0,
  "as is", for information only. Credit: "Utah Geospatial Resource Center (UGRC), CC BY 4.0, changed" (thinned and sorted here).
  Parcels: the shape and record number of parcels of about 10 acres or more, nothing else. The layers have no owner names, but
  do have addresses: never ask for them.
- Hunting units: Division of Wildlife Resources, 2026 general season deer units. Terms: "For reference only", "as is".
  A new layer comes out every year: change DEER when it does.
- Wildlife and waterfowl management areas, walk-in, hunter and angler access: Division of Wildlife Resources, Public Access
  Properties. Terms: no warranty, no liability; its page calls it "for administrative and public use".
- Snowmobile trailheads: Utah state parks (2019). Terms: check with the land manager for what is there now.
- BLM routes and recreation sites: blm_public.py. BLM Utah lists some 39,000 road pieces, few of them with a season.

Left out on purpose:
- The state's groomed snowmobile trails (DPRSnowmobileRoutes): "not recommended the user utilize this information for exact
  route locations or navigation", and not drawn from GPS. The snow layer holds the Forest Service's trails only.
- The state's ATV day rides (DPR_ATV_Route_South, DPR_Day_Rides_North): for planning only, may not be the actual roads.
- UGRC trails that are roads, sidewalks, town paths or links, are not there yet or not official, are marked private, or were
  copied from OpenStreetMap (OpenStreetMap is asked directly).
- BLM's off-highway vehicle areas (BLM_UT_OHV): whole areas open, limited or closed, not routes. The open ones BLM has a public page for (OPEN_AREAS)
  give their BLM land a name; the other open ones, most of them empty desert, are left without a word.
"""
import re

import areas
import blm_public
import montana

LAND = "https://gis.trustlands.utah.gov/mapping/rest/services/Land_Ownership_Agency/FeatureServer/0"
UGRC = "https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/"
DWR = "https://services.arcgis.com/ZzrwjTRez6FJiOq4/arcgis/rest/services/"
TRAILS, TRAILHEADS, RAMPS = (UGRC + n + "/FeatureServer/0" for n in ("TrailsAndPathways", "UtahTrailheads", "BoatRamps"))
COUNTIES = UGRC + "UtahCountyBoundaries/FeatureServer/0"
DEER = DWR + "2026MuleDeerGeneralSeason2/FeatureServer/0"
ACCESS = DWR + "ULTRA_Properties_2_view/FeatureServer/0"
SNOW_HEADS = DWR + "DPR_Snowmobile_Trailheads/FeatureServer/0"

LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "PVT": "Private land", "STL": "State land", "ST": "State land",
             "STF": "State land", "STW": "State wildlife area", "STP": "State park", "BIA": "Tribal land",
             "NPS": "National Park Service land", "BOR": "Bureau of Reclamation land", "USFWS": "National wildlife refuge",
             "DOD": "Military land", "USA": "Military land", "USAF": "Military land", "DOE": "Department of Energy land"}
SPELLING = {"Tmpanogos": "Timpanogos", "Escalate": "Escalante", "Uinta-Wasatch-Cache-National": "Uinta-Wasatch-Cache National"}


def labels():
    """The records hold short codes ("BRMBR"); the service's own list says what they stand for."""
    import fetch_roads
    fields = {f["name"]: f for f in fetch_roads.get(LAND + "?f=json")["fields"]}
    out = {}
    for name in ("label_federal", "label_state"):
        out[name] = {c["code"]: c["name"] for c in fields[name]["domain"]["codedValues"]}
        for code, text in out[name].items():
            for wrong, right in SPELLING.items():
                text = text.replace(wrong, right)
            out[name][code] = text
    return out


# A point inside, and the name on BLM's own page. BLM's record of the areas has no names.
OPEN_AREAS = {
    "Little Sahara": (-112.36, 39.66),                 # https://www.blm.gov/visit/little-sahara-recreation-area
    "Sand Mountain (Sand Hollow)": (-113.35, 37.08),   # https://www.blm.gov/visit/sand-mountain-open-highway-vehicle-area
    "White Wash Sand Dunes": (-110.03, 38.80),         # https://www.blm.gov/visit/whitewash-sand-dunes-open-ohv-area-and-trail-system
    "Swing Arm City": (-110.93, 38.37),                # https://www.blm.gov/visit/factory-butte-recreation-area
}


def riding_areas():
    """[(name, shape)] of the open areas in OPEN_AREAS that lie here. One whose point falls outside BLM's shapes stops the fetch."""
    from shapely.geometry import Point, shape
    found = [shape(g).buffer(0) for _, g in blm_public.shapes(OHV_AREAS, "LUP_OHV_DSGNTN", "LUP_OHV_DSGNTN='Open'", 0.0001)]
    got = [(name, g) for name, at in OPEN_AREAS.items() for g in found if g.contains(Point(at))]
    w, s, e, n = areas.BOX
    for name, (x, y) in OPEN_AREAS.items():
        if w <= x <= e and s <= y <= n and name not in {k for k, _ in got}:
            raise SystemExit(f"BLM's record has no open riding area at {name}")
    return got


def name_riding(out):
    """BLM land, cut at the edge of the open riding areas, which give it their name."""
    riding = riding_areas()
    if not riding:
        return
    from shapely.geometry import mapping, shape
    kept = []
    for f in out:
        g = shape(f["geometry"]).buffer(0) if f["properties"]["kind"] == "BLM land" and not f["properties"].get("name") else None
        if g is None or not any(g.intersects(r) for _, r in riding):
            kept.append(f)
            continue
        pieces = []
        for name, r in riding:
            pieces.append((f"{name}, an open riding area", g.intersection(r)))
            g = g.difference(r)
        for name, p in pieces + [("", g)]:
            for q in getattr(p, "geoms", [p]):
                if q.geom_type == "Polygon" and q.area > 1e-8:
                    kept.append({"type": "Feature", "properties": {**f["properties"], "name": name}, "geometry": mapping(q)})
    out[:] = kept


def land(out, seen):
    import fetch_land
    words, forest = labels(), None
    for f in montana.everything(LAND, "land_mngr,label_federal,label_state,label_tribe", maxAllowableOffset=0.0003, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        who, kind = a["land_mngr"], LAND_KIND.get(a["land_mngr"])
        name = words["label_federal"].get(a["label_federal"], "") or words["label_state"].get(a["label_state"], "")
        if not kind or not rings or name == "Utah Department of Transportation Lands":      # highway yards and roadsides
            seen[name or who] = seen.get(name or who, 0) + 1
            continue
        if who == "BIA":
            name = a["label_tribe"] or ""
            if "Uintah" in name and float(areas.BOX_TEXT.split(",")[3]) < 38.7:      # the state's slip near Hovenweep, 150 miles from that reservation: no name rather than a wrong one
                name = ""
        elif who == "PVT" or name.endswith("Lands") and who != "STL" or who == "BLM" and "Monument" not in name:
            name = ""                    # "Bureau of Land Management Lands" says nothing new; wilderness has a layer of its own
        elif who == "STW" and not re.search("Management Area|Access|Game Area", name):
            kind = "State land"          # hatcheries and offices
        if who == "USFS" and not forest:
            forest = blm_public.forest_namer()
        for poly in fetch_land.clip(rings, areas.BOX):
            out.append({"type": "Feature", "properties": {"kind": kind, "name": forest(poly[0]) if who == "USFS" else name},
                        "geometry": {"type": "Polygon", "coordinates": poly}})
    name_riding(out)


def trails(add, parts, done):
    """BLM's routes first, then the state's: whatever an earlier source has is not added again."""
    blm_public.add_trails("UT", add, parts)
    done()
    known = [line for trail, p, g in blm_public.routes("UT") if trail or p["closed"] for line in parts(g)]
    where = ("Status='EXISTING' AND Class='Trail' AND (CartoCode LIKE '1%' OR CartoCode LIKE '2%' OR CartoCode LIKE '5%' OR CartoCode LIKE '6%') "
             "AND (DataSource IS NULL OR DataSource NOT LIKE '%OSM%') AND (OtherRestrictions IS NULL OR OtherRestrictions<>'Known Private Access')")
    for f in montana.everything(TRAILS, "PrimaryName,MotorizedAllowed,DataSource", where, 200, geometryPrecision=6):
        p, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        name = " ".join((p["PrimaryName"] or "").split())
        name = "" if name.lower() in blm_public.NO_NAME else name
        # In a national forest the motor vehicle use map decides, not the state's copy of the forest's trails.
        fs = re.search("USFS|NFS|Forest Service", p["DataSource"] or "")
        motor = p["MotorizedAllowed"] == "Yes" and not fs
        for line in paths:                    # where BLM has a record of its own, BLM's vehicles and dates stand
            says = motor and any(True for _ in blm_public.new_lines([line], known))
            add([line], name, "Utah UGRC", says, note="State record: motor vehicles allowed, kinds not listed" if says else "")


def lots(have, on_public, added):
    import fetch_lots
    w, s, e, n = areas.BOX
    # The layer measures in web Mercator, which stretches land here: 10 acres is about 40,470 square metres on the ground.
    import math
    least = round(40470 / math.cos(math.radians((s + n) / 2)) ** 2)
    counties, total = [f["attributes"]["NAME"] for f in montana.everything(COUNTIES, "NAME")], 0
    if not counties:
        raise SystemExit("no Utah county touches this area, though it is marked UT")
    for county in sorted(counties):
        service, count, twins = UGRC + "Parcels_" + county.title().replace(" ", "") + "/FeatureServer/0", 0, set()
        for ft in montana.everything(service, "OBJECTID", f"Shape__Area>={least}", 200, geometryPrecision=6):
            count += 1
            key = ("utah " + county.lower(), "", str(ft["attributes"]["OBJECTID"]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if not rings or str(rings) in twins:  # one shape is at times listed under several numbers
                continue
            twins.add(str(rings))
            if key in have:
                continue
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
        total += count
        print(f"utah, {county.title()} County: {count} parcels of about 10 acres or more in the area")
    if not total:
        raise SystemExit("Utah's counties sent no parcels at all: ask again")


def hunt_units(feature):
    """The label on the map reads "<name> unit <number>". Utah's units have names only."""
    got = [feature({"name": a["boundary_name"].strip() + " deer"}, g) for a, g in blm_public.shapes(DEER, "boundary_name")]
    if not got:                   # the Book Cliffs are drawn for limited hunts only and lie in none of these units: right, if the list itself is whole
        if (montana.ask(DEER, where="1=1", returnCountOnly="true").get("count") or 0) < 25:
            raise SystemExit("Utah's deer units did not come: ask again")
        print("Utah: no general season deer unit covers this area")
    return got


def hunt_areas(feature):
    out = []
    for a, g in blm_public.shapes(ACCESS, "name,type_,closureDates", "type_ IN ('Wildlife Management Area','Waterfowl Management Area',"
                                  "'Walk-In Access','Walk In Access','Angler Access','Hunter Access')", 0.00005):
        name, shut = " ".join((a["name"] or a["type_"]).split()), " ".join((a["closureDates"] or "").split()).strip(" .")
        name = name.replace("WMA", a["type_"]) if a["type_"].endswith("Management Area") else re.sub(r"\bWIA\b", "walk-in access", name)
        if a["type_"].startswith("Walk") and "walk" not in name.lower():
            name += " walk-in access"
        if shut and not re.match("no seasonal|none|null", shut, re.I):
            shut = "closed " + shut[0].upper() + shut[1:] if re.match("jan|feb|mar|nov|dec", shut, re.I) else shut[0].lower() + shut[1:]
            name += f" ({shut})"
        out.append(feature({"kind": "access", "name": name}, g))
    return out


def access(add):
    """Boat ramps, trailheads and snowmobile trailheads, for fetch_access.py. Private ramps are left out: who may use them is not said."""
    boat = {"any": "Boat ramp", "small motorized": "Ramp for small motorboats", "float": "For rafts, canoes and kayaks",
            "airboat": "Airboat ramp"}
    for f in montana.everything(RAMPS, "Name,Water_body,Vessels,AGENCY", "AGENCY<>'Private'", 200, geometryPrecision=6):
        a, g = f["attributes"], f["geometry"]
        add([g["x"], g["y"]], a["Name"], "siteBoat", "Utah state list of boat ramps. Water levels, fees and closures change: check before you go.",
            boat=boat.get(a["Vessels"], ""), on=a["Water_body"])
    for f in montana.everything(TRAILHEADS, "PrimaryName", "PrimaryName IS NOT NULL", 200, geometryPrecision=6):
        name, g = f["attributes"]["PrimaryName"].strip(), f["geometry"]
        add([g["x"], g["y"]], name if re.search(r"trail ?head", name, re.I) else name + " Trailhead", "siteTrailhead",
            "Utah state list of trailheads, gathered in 2014: it may have moved or closed.")
    for f in montana.everything(SNOW_HEADS, "Name", "Name IS NOT NULL", 200, geometryPrecision=6):
        g, name = f["geometry"], f["attributes"]["Name"].strip()
        add([g["x"], g["y"]], "Snowmobile trailhead" if name.lower() == "site" else name, "siteSno", "Utah state parks list of snowmobile trailheads, 2019. Ask the land manager what is there now.")


# ---- BLM's travel decisions, route by route, closed ones too: the national layers above list only what is open to the public.
# Read 26 Dec 2026. A decision holds until BLM signs another one: look again before every rebuild.
# - Labyrinth Rims/Gemini Bridges (north and west of Moab), signed 28 Sep 2023. BLM's own copy (eplanning.blm.gov, layer
#   "..._Travel_Management_Plan_Final_Decision") did not answer; this is the same BLM file as kept by the State of Utah (credit: BLM Moab
#   Field Office; no warranty). BLM is looking at the closed routes again since 24 Sep 2025: "All 2023 ... route designations will remain in
#   effect during the reassessment" (blm.gov/announcement/blm-reassesses-routes-labyrinthgemini-bridges-area). No new decision was found.
# - San Rafael Swell, signed 31 Dec 2024 (BLM's own layer). Two court cases against it are open; no ruling against it was found.
# Not on any public layer found: the closed routes of Canyon Rims (2021), San Rafael Desert (2020) and Henry Mountains (2025).
PLANS = (
    ("https://maps.publiclands.utah.gov/server/rest/services/Hosted/Labyrinth_Gemini_TMP_Final_Decision/FeatureServer/0", "decision",
     "BLM: closed to motor vehicles by the 2023 travel plan", False),
    ("https://services1.arcgis.com/KbxwQRRfWyEYLgp4/arcgis/rest/services/SRS_Travel_Network_12312024/FeatureServer/0", "Rev_AltE",
     "BLM: closed to motor vehicles by the 2024 travel plan", True),       # True: newer than the national layers, so its open routes count too
)
DIFFER = "BLM: closed by its travel plan, though a newer BLM list shows it open. Ask BLM first"
OHV_AREAS = "https://gis.blm.gov/utarcgis/rest/services/transportation/BLM_UT_OHV/MapServer/0"


def spread(line, cell=0.0002):
    """The squares of about 20 m a line runs through."""
    out = []
    for a, b in zip(line, line[1:]):
        n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / cell * 2))
        out += [(int((a[0] + (b[0] - a[0]) * i / n) // cell), int((a[1] + (b[1] - a[1]) * i / n) // cell)) for i in range(n + 1)]
    return out


def on(squares, there):
    """How much of a line lies on others, within 20 to 40 m."""
    return sum(any((x + i, y + j) in there for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in squares) / max(1, len(squares))


def parts(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]


def decided(out):
    """BLM's list of routes with BLM's travel decisions laid over it. What a decision closes is closed, whatever the list says."""
    shut, more, close, fresh, silent = set(), [], [], set(), []
    listed = {s for _, _, g in out for line in parts(g) for s in spread(line)}
    barred = {s for _, p, g in out if p["closed"] for line in parts(g) for s in spread(line)}
    for url, field, words, newer in PLANS:
        for f in montana.everything(url, field, "1=1", 200, geometryPrecision=6):
            says, paths = f["attributes"][field] or "", [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
            if not paths:
                continue
            g = {"type": "MultiLineString", "coordinates": paths}
            row = {"name": "", "use": "", "motor": False, "closed": False, "open": False, "note": ""}
            if says.startswith("Closed") or re.search("e-?bike|aircraft", says, re.I):
                close.append((False, {**row, "closed": True, "note": words + (". Bicycles are allowed" if "bike use authorized" in says else "")}, g))
                shut.update(s for p in paths for s in spread(p))
            elif not newer and says == "Open":
                # BLM's list leaves out routes that its own signed plan opens (Poison Spider Mesa and Blue Hills Road, 160 km around Moab):
                # not on the list is then a hole in the list. Where the list has a record, the list is the newer word.
                left = [p for p in paths if on(spread(p), listed) < 0.4]
                if left:
                    silent.append((False, {**row, "open": True}, {"type": "MultiLineString", "coordinates": left}))
            elif newer and says.startswith(("Open", "L")):
                width = re.search(r"(\d\d) inch", says)
                use = blm_public.SINGLE if "Sgl Trk" in says else "UTV trail" if width else ""
                note = "Motorcycles only" if "Sgl Trk" in says else f"Only vehicles {width.group(1)} inches wide or less" if width else \
                    "Closed part of the year, dates not listed" if "Seasonal" in says else ""
                more.append((bool(use), {**row, "use": use, "motor": bool(use), "open": says == "Open", "note": "BLM: " + note if note else ""}, g))
                fresh.update(s for p in paths for s in spread(p))
    if not close and not more:
        return out
    kept, differ = [], 0
    for trail, p, g in out:
        bad, good = [], []                              # one record can hold several lines, and a decision close only some of them
        for line in parts(g):
            squares = spread(line)
            closed = on(squares, shut)
            (bad if not p["closed"] and closed > 0.6 and closed > on(squares, fresh) else good).append(line)
        if good:
            kept.append((trail, p, {"type": "MultiLineString", "coordinates": good}))
        if bad:
            differ += 1
            kept.append((False, {**p, "motor": False, "use": "", "closed": True, "open": False, "note": DIFFER}, {"type": "MultiLineString", "coordinates": bad}))
    names = [(p["name"], g) for _, p, g in out if p["name"]]
    known = {}
    for name, g in names:
        for line in parts(g):
            known.update((s, name) for s in spread(line))
    for _, p, g in more + close:                    # the decision's file has no names: take the list's, where it has the same route
        squares = [s for line in parts(g) for s in spread(line)]
        got = [known[s] for s in squares if s in known]
        if len(got) > 0.6 * len(squares):
            p["name"] = max(set(got), key=got.count)
    for item in silent:                             # never open where any decision closes it
        item[2]["coordinates"] = [p for p in item[2]["coordinates"] if on(spread(p), shut) < 0.3 and on(spread(p), barred) < 0.1]
    silent = [item for item in silent if item[2]["coordinates"]]
    print(f"BLM travel plans: {len(silent)} open routes that the list leaves out, {len(close)} closed routes, {len(more)} from a plan newer than the list; {differ} listed open but closed by the plan: shown as closed")
    # A newer plan's line first, then the list: fetch_roads.py and fetch_trails.py keep the first they get for a stretch
    return close + more + kept + silent


def unlisted(line, listed, ground):
    """On BLM land where motor vehicles must stay on BLM's listed routes, and this one is not listed."""
    some = line[::max(1, len(line) // 12)]
    return sum(map(ground, some)) > 0.7 * len(some) and on(spread(line), listed) < 0.4


def only_listed_routes():
    """(squares of every route BLM lists here, a test for "BLM land where only listed routes may be driven")."""
    import fetch_land
    import roads
    listed = {s for _, p, g in blm_public.routes("UT") for line in parts(g) for s in spread(line)}
    land = [f["geometry"] for f in roads.load("land") if f["properties"].get("kind") == "BLM land"]
    land = [(min(x for x, _ in r), min(y for _, y in r), max(x for x, _ in r), max(y for _, y in r), g["coordinates"])
            for g in land for r in [g["coordinates"][0]]]
    limited = [g for a, g in blm_public.shapes(OHV_AREAS, "LUP_OHV_DSGNTN,OHV_LMTN_CD", "LUP_OHV_DSGNTN='Closed' OR OHV_LMTN_CD='Designated'", 0.00005)]
    limited = [poly for g in limited for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])]

    def within(p, poly):
        return sum(fetch_land.inside(p, r) for r in poly) % 2

    def ground(p):
        return any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] and within(p, b[4]) for b in land) and any(within(p, poly) for poly in limited)
    return listed, ground


def named():
    """The state's names for trails, and for the roads trails and jeep routes run on: for fetch_names.py. OrbitalView surveyed for the state;
    lines the state took from OpenStreetMap, clubs, races and bike parks are left out. How hard a trail is comes only from an agency's own entry."""
    where = "Status='EXISTING' AND (OtherRestrictions IS NULL OR OtherRestrictions<>'Known Private Access')"
    for f in montana.everything(TRAILS, "PrimaryName,SystemName,HikeDifficulty,BikeDifficulty,DataSource,CartoCode", where, 200, geometryPrecision=6):
        a, paths = f["attributes"], [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
        source = a["DataSource"] or ""
        if not paths or re.search(r"OSM|OpenStreetMap|KML|\.com|\.org|Foundation", source, re.I):
            continue
        name, system = " ".join((a["PrimaryName"] or "").split()), " ".join((a["SystemName"] or "").split())
        name = "" if name.lower() in blm_public.NO_NAME else name
        agency = source and source != "OrbitalView" and not (a["CartoCode"] or "").startswith("4")
        yield ({"name": name, "route": system, "from": "Utah UGRC", "hike": (a["HikeDifficulty"] or "").strip() if agency else "",
                "bike": (a["BikeDifficulty"] or "").strip() if agency else ""}, paths)


PARKS = ("Arches", "Canyonlands")


def park_roads(feats):
    """In Arches and Canyonlands no ATV or UTV may be driven, street-legal or not (nps.gov/arch/planyourvisit/regulations.htm and
    nps.gov/cany/planyourvisit/parkregulations.htm, read 26 Dec 2026), and a motorcycle must be licensed for the road."""
    import fetch_land
    import roads
    parks = [f["geometry"]["coordinates"] for f in roads.land_around() if f["properties"].get("kind") == "National Park Service land"
             and any(p in (f["properties"].get("name") or "") for p in PARKS)]
    if not parks:
        return feats
    boxes = [(min(x for x, _ in p[0]), min(y for _, y in p[0]), max(x for x, _ in p[0]), max(y for _, y in p[0]), p) for p in parks]

    def within(q):
        return any(b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3] and sum(fetch_land.inside(q, r) for r in b[4]) % 2 for b in boxes)
    out = []
    for f in feats:
        c = f["geometry"]["coordinates"] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"][0]
        some = c[::max(1, len(c) // 8)]
        if f["properties"].get("kind") != "closed" and sum(map(within, some)) > 0.6 * len(some):
            p = {k: v for k, v in f["properties"].items() if k not in ("open", "off")}
            f = {**f, "properties": {**p, "kind": "other" if p["kind"] in ("open", "unclear") and not p.get("differs") else p["kind"], "note": "Park rule: street-legal vehicles only, no ATVs or UTVs"}}
        out.append(f)
    return out
