"""Pennsylvania's own sources, used by the fetch tools for areas marked "PA" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

PASDA below is Pennsylvania Spatial Data Access (Penn State), the state's public clearing house:
https://mapservices.pasda.psu.edu/server/rest/services/pasda/ . Each set's metadata there carries the same liability words: files "as
is", no warranty, and the user holds those who made them harmless. None of the sets used here forbids reuse.

- Who manages the land: WeConservePA, Conserved Land, State, Federal and Local, December 2026, renewed four times a year.
  PASDA WeConservePA/MapServer (5 state, 2 federal, 3 local). Terms: access "None"; use: the words above, nothing on reuse.
  It says for each piece whether the public may enter; where it is closed, a tap says so. It has no military land and no private land.
- Military land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, records of February 2024.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  Terms: "in the public domain"; no warranty.
- Trails, snowmobile routes, roads and parking on state game lands: Pennsylvania Game Commission.
  PASDA PennsylvaniaGameCommission/MapServer (13 trails 2021, 8 roads 2020, 9 parking 2020).
  Terms: trails, use constraints "None"; roads and parking, "as is", no warranty. Credit "Pennsylvania Game Commission".
- Boat launches: Fish and Boat Commission, Access Points, December 2026. PASDA PAFishBoat/MapServer/0
  Terms: none, "provided credit is given to the Pennsylvania Fish and Boat Commission"; say what was changed, and never that they
  approved it. Changed here: fishing-only spots left out, words shortened.
- Parcels, 16 counties (COUNTY_PARCELS below): each county's own set at PASDA, where both access and use constraints read "None".
  The shape and record number of parcels of about 10 acres or more, nothing else. Some sets also hold names, addresses and lot
  numbers: never ask for them. The other counties: see "Left out".
- County lines, to know which parcel sets to ask: US Census Bureau, TIGERweb. A work of the US government.
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1

Rules read on DCNR's pages on 26 Dec 2026:
- "ATV riding is only permitted on designated trails in Pennsylvania state forests"; not on state forest roads, in state parks or on state
  game lands. Motorcycles and trail bikes are not allowed on the state forest ATV trails.
- Summer season: the Friday before Memorial Day through the last full weekend in September. Winter: the day after the last deer season to
  April 1, on some trails, weather permitting. The dates move each year, so the notes say it in words.
- Snowmobile trails in state forests: from the end of the rifle deer season to April 1 at the latest; on state game lands from the
  third Sunday in January to April 1.

Left out on purpose:
- DCNR's own trail lists (state parks, and ExplorePAtrails with the state forests' ATV and snowmobile trails): "for demonstration, education, planning, and
  monitoring purposes only". Whether a public map is that is for DCNR to say. So the state forests' ATV trails are missing here.
- Wildlife Management Units: the Game Commission's live service states no terms, and PASDA's copy is of 2021 and out of date. So no units are drawn.
- The Northcentral Regional ATV Trail (nearly 1,000 miles of roads and trails, permit needed): only a picture map (PDF) was found. Its roads must not be
  guessed. PennDOT's and townships' ATV roads: no public layer found.
- State forest roads: only the gated ones opened for deer season are published, and those dates change each year. So a road
  from OpenStreetMap or USGS may be gated without the map knowing.
- Routes for disabled hunters with an ATV permit, and trails of kind "other" or no kind, on state game lands.
- Hunter Access (private farms and woods): "Reuse without express written permission ... is strictly prohibited".
- DCNR's 801 campsites, state park boat launches and gates on game lands: no terms were found on those services.
- WeConservePA's private preserves and easements: private ground, or not looked into. Not shaded.
- Parcels of the other counties: some give no public set at PASDA, some bind the user to an agreement (Mifflin, Washington, York, Berks,
  Wyoming), Juniata's is for education only, and the rest (such as Bedford, Blair, Cambria, Erie, Pike) do not clearly allow reuse.
- Franklin County's parcels: the terms are fine, but on 26 Dec 2026 PASDA's service for it answered no query for shapes (error 500, then no
  answer in 60 seconds). To add it later: layer 0, record number OBJECTID.
- BLM: no land or routes here.
"""
import re

import areas
import blm_public
import montana

PASDA = "https://mapservices.pasda.psu.edu/server/rest/services/pasda/"
CONSERVED = PASDA + "WeConservePA/MapServer/"
STATE, FEDERAL, LOCAL = CONSERVED + "5", CONSERVED + "2", CONSERVED + "3"
PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
GAME = PASDA + "PennsylvaniaGameCommission/MapServer/"
GAME_ROADS, GAME_PARKING, GAME_TRAILS = GAME + "8", GAME + "9", GAME + "13"
LAUNCHES = PASDA + "PAFishBoat/MapServer/0"
COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"

# county: (layer of its service at PASDA, what that layer calls the record number)
COUNTY_PARCELS = {"Adams": (2, "OBJECTID"), "Bradford": (5, "OBJECTID_12"), "Chester": (11, "OBJECTID_1"), "Columbia": (2, "OBJECTID"),
                  "Cumberland": (4, "OBJECTID"), "Fayette": (2, "OBJECTID"), "Forest": (3, "OBJECTID"),
                  "Fulton": (0, "OBJECTID_1"), "Indiana": (5, "OBJECTID"), "Lehigh": (5, "OBJECTID"), "Lycoming": (0, "OBJECTID"),
                  "Monroe": (1, "OBJECTID"), "Montour": (2, "OBJECTID"), "Perry": (1, "OBJECTID"), "Venango": (1, "OBJECTID"),
                  "Warren": (0, "OBJECTID")}
PARCEL_WHERE = "Shape_Area>=435600"       # square feet on the ground in every one of them (checked against the shapes): 10 acres


def words(v):
    return " ".join(str(v or "").split())


def name_of(v):
    v = words(v)
    return "" if re.fullmatch(r"unk(nown)?( trail name)?|un-?named( trail| route)?|n/?a|none|no name|designated route|trail|<null>|", v, re.I) else v


def game_land(v):
    """ "SGL 026" -> "State Game Lands 26" """
    return re.sub(r"\bSGL\s*0*(\d+)", r"State Game Lands \1", words(v), flags=re.I)


# ---- Land
OPEN_LOCAL = re.compile(r"park|recreation|conservation|watershed", re.I)
CLUB = re.compile(r"\b(country|golf|swim|gun|sportsm[ae]n'?s?) club\b|\bcountry club\b|\bgolf\b|\bprivate\b", re.I)     # often members only


def state_kind(a):
    who, use, name = words(a["loc_own"]), words(a["loc_ds"]), game_land(a["sitename"])
    if re.search(r"headquarters|offices?\b|hatchery|fish cultur", name, re.I):
        return None
    if who == "Bureau of Forestry":
        return 1, "State land", name                  # the name says forest; js/map.js has no color for "State forest"
    if who == "Bureau of State Parks":
        return 1, "State park", name
    if who == "PA Game Commission":
        return 1, "State wildlife area" if name.startswith("State Game Lands") else "State land", name
    if who in ("PA Fish & Boat Commission", "PA Historical & Museum Commission"):
        return 2, "State land", name
    return None


def federal_kind(a):
    who, name = words(a["loc_own"]), words(a["sitename"])
    if who == "US Forest Service":
        return 0, "National forest", "Allegheny National Forest" if name.startswith("Allegheny National Forest") else name
    if who == "National Park Service":
        return 0, "National Park Service land", name
    if who == "US Fish and Wildlife Service":
        return 0, "National wildlife refuge" if "Refuge" in name else "US Fish and Wildlife Service land", name
    if who == "U.S. Army Corps of Engineers":
        return 0, "Army Corps of Engineers land", name
    return None


def local_kind(a):
    if (a["acres_gis"] or 0) < 10 or a["pub_access"] == "Closed" or not OPEN_LOCAL.search(words(a["loc_ds"])) \
            or CLUB.search(words(a["sitename"])):
        return None
    return 3, "Local government land", words(a["sitename"])


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("pennsylvania.land needs shapely")
    import fetch_land
    found, thin = [], dict(maxAllowableOffset=0.0003, geometryPrecision=5)
    fields = "sitename,loc_own,loc_ds,pub_access,acres_gis"

    def take(f, sort):
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found.extend((sort, q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)

    for url, kind_of in ((FEDERAL, federal_kind), (STATE, state_kind), (LOCAL, local_kind)):
        for f in montana.everything(url, fields, **thin):
            a = f["attributes"]
            sort = kind_of(a)
            if not sort:
                key = f"{words(a['loc_own']) if url != LOCAL else 'town or county'}, {words(a['loc_ds'])}"
                seen[key] = seen.get(key, 0) + 1
                continue
            # The list calls George W. Childs Park closed; the National Park Service's own page has it open (December 16, 2026)
            if a["pub_access"] == "Closed" and "Childs" not in (a["sitename"] or ""):
                sort = (sort[0], sort[1], sort[2] + " (closed to the public)")
            take(f, sort)
    for f in montana.everything(PADUS, "Unit_Nm,GIS_Acres", "State_Nm='PA' AND Mang_Name='DOD' AND GIS_Acres>=100", 20, **thin):
        take(f, (4, "Military land", words(f["attributes"]["Unit_Nm"]).replace("Distrib Depot Susq", "Distribution Depot Susquehanna")))
    if not found:
        print("Pennsylvania: no public land in this area (the services' own counts say so too)")
        return
    found.sort(key=lambda t: t[0][0])                 # where two lists overlap, the lower rank wins: nothing is shaded twice
    tree, cut = STRtree([p for _, p in found]), 0
    for i, ((_, kind, name), p) in enumerate(found):
        over = [found[j][1] for j in tree.query(p, predicate="intersects") if j < i]
        rest = p.difference(unary_union(over)) if over else p
        cut += rest.area < p.area * 0.99
        for q in getattr(rest, "geoms", [rest]):      # slivers left by the cutting, less than about 15 m wide, are dropped
            if q.geom_type != "Polygon" or q.area < 1e-8 or over and q.buffer(-0.00008).is_empty:
                continue
            q = set_precision(q, 0.00001)
            for r in getattr(q, "geoms", [q]):
                if r.geom_type == "Polygon" and not r.is_empty:
                    out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {
                        "type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in e.coords] for e in (r.exterior, *r.interiors)]}})
    print(f"Pennsylvania: {len(found)} pieces of public land, {cut} cut where another list already had the ground")


# ---- Trails


SNOW_NAME = re.compile(r"snowmobile", re.I)


def trails(add, parts, done):
    """Trails on state game lands, after USGS and before OpenStreetMap: whatever an earlier source has is not added again."""
    for f in montana.everything(GAME_TRAILS, "SGL,NAME,TRAIL_TYPE", "CURRENT_='Y' AND TRAIL_TYPE IN ('H','RT','Ho','B','DR')", 200, geometryPrecision=6):
        a = f["attributes"]
        name = name_of(a["NAME"])
        name = "" if re.search(r"digiti[sz]ed|gpsed", name, re.I) else name
        for line in (f.get("geometry") or {}).get("paths") or []:
            if len(line) > 1:
                add([line], name or f"State Game Lands {a['SGL']} trail", "Pennsylvania Game Commission")


def snow_trails(have=()):
    """(properties, geometry) of the state's snowmobile trails, without stretches already in have or drawn twice by its own lists."""
    def cells(line):
        out = []
        for a, b in zip(line, line[1:]):
            n = max(1, int(max(abs(b[0] - a[0]) * 84000, abs(b[1] - a[1]) * 111000) / 20))
            out += [(round((a[0] + (b[0] - a[0]) * i / n) * 1700), round((a[1] + (b[1] - a[1]) * i / n) * 2200)) for i in range(n + 1)]
        return out                                    # a point every 20 m, in squares of about 50 m

    def lines_of(g):
        return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]

    def records():
        for f in montana.everything(GAME_TRAILS, "SGL,NAME", "CURRENT_='Y' AND TRAIL_TYPE='S'", 200, geometryPrecision=6):
            a = f["attributes"]
            name = name_of(a["NAME"])
            yield 2, (f"State Game Lands {a['SGL']} snowmobile route" if not name or SNOW_NAME.match(name) else name), (f.get("geometry") or {}).get("paths") or []

    drawn = {c for f in have for line in lines_of(f["geometry"]) for c in cells(line)}
    out, twice, source, fresh = [], 0, None, set()
    for which, name, paths in records():
        if which != source:                           # a list is marked only when it is finished, so its own pieces do not cut each other
            drawn, source, fresh = drawn | fresh, which, set()
        for line in paths:
            if len(line) < 2:
                continue
            at = cells(line)
            if sum(any((x + i, y + j) in drawn for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in at) > 0.6 * len(at):
                twice += 1
                continue
            fresh.update(at)
            out.append(({"name": name}, {"type": "LineString", "coordinates": [[round(x, 6), round(y, 6)] for x, y in (p[:2] for p in line)]}))
    print(f"Pennsylvania snowmobile trails: {len(out)} pieces, {twice} already drawn")
    return out


# ---- Roads
def roads():
    """Roads on state game lands: (kind, number, geometry, {name, note}), as fetch_roads.py wants them. Township roads are left to USGS."""
    rule = {"G": ("other", ""), "S": ("other", "Game Commission: open part of the year, dates not listed"),
            "A": ("closed", "Game Commission: closed to vehicles")}
    out = []
    for f in montana.everything(GAME_ROADS, "STNAME,USE_TYPE", "USE_TYPE IN ('G','S','A') AND RDCLASS IN (0,4,5,7)", 200, geometryPrecision=6):
        a, paths = f["attributes"], [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
        if paths:
            kind, note = rule[a["USE_TYPE"]]
            name = words(a["STNAME"])
            name = "" if re.match(r"unnamed|unknown|unk\b|n/?a$", name, re.I) else name
            out.append((kind, "", {"type": "MultiLineString", "coordinates": paths}, {k: v for k, v in (("name", name), ("note", note)) if v}))
    return out


# ---- Hunting


def hunt_areas(feature):
    """State game lands. State forests are open to hunting too, but they are on the map as land already."""
    out = []
    for a, g in blm_public.shapes(STATE, "sitename,pub_access", "loc_own='PA Game Commission' AND sitename LIKE 'SGL%'"):
        out.append(feature({"kind": "access", "name": game_land(a["sitename"]) + (" (closed to the public)" if a["pub_access"] == "Closed" else "")}, g))
    return out


# ---- Places
def access(add):
    """Boat launches and state game land parking, for fetch_access.py."""
    had = []

    def once(at, name, *rest, **more):                # one badge for lots of one name within about 200 m
        if not any(n == name and abs(x - at[0]) < 0.0025 and abs(y - at[1]) < 0.002 for n, x, y in had):
            had.append((name, *at))
            add(at, name, *rest, **more)

    limit = {"Electric Motors Only": "electric motors only", "Unpowered Boats Only": "boats without motors only",
             "Unpowered/Electric Boats": "electric motors only", "10 hp": "10 horsepower at most", "7.5 hp": "7.5 horsepower at most",
             "60 hp": "60 horsepower at most"}
    for f in montana.everything(LAUNCHES, "ACC_NAME,WATERBODY,LOCATION_U,RAMP,RAMP_PAVE,DOCK,FEE,HP_FullDes,OWNERSHIP", "1=1", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        hp, water = words(a["HP_FullDes"]), words(a["WATERBODY"])
        low = re.search(r"\s*\b(drawdown|drained)\b", water, re.I) or hp == "Drained"
        if "x" not in g or words(a["LOCATION_U"]).lower() == "fishing only" or hp == "No Boating Permitted" or words(a["OWNERSHIP"]) == "Private":
            continue
        boat = "Paved boat ramp" if a["RAMP"] == "Y" and a["RAMP_PAVE"] == "Y" else "Boat ramp" if a["RAMP"] == "Y" else "Water access, no ramp listed"
        boat += (", dock" if a["DOCK"] == "Y" else "") + (", " + limit[hp] if hp in limit else "")
        water = re.sub(r"\s*\b(drawdown|drained)\b", "", water, flags=re.I)
        once([g["x"], g["y"]], re.sub(r"\s*\b(drawdown|drained)\b", "", words(a["ACC_NAME"]), flags=re.I) or water, "siteBoat",
             "Pennsylvania Fish and Boat Commission list, December 2026, shortened here. Water levels, fees and closures change: check before you go.",
             boat=boat, on=water, fee="Fee charged" if a["FEE"] == "Y" else "", status="Water let down (December 2026 list)" if low else "")
    for f in montana.everything(GAME_PARKING, "SGL", "1=1", 200, geometryPrecision=6):
        g = f.get("geometry") or {}
        if "x" in g and f["attributes"]["SGL"]:
            once([g["x"], g["y"]], f"State Game Lands {f['attributes']['SGL']} parking", "siteTrailhead",
                 "Pennsylvania Game Commission parking area, list of 2020. Check hunting seasons before you walk here.")


# ---- Parcels
def lots(have, on_public, added):
    """County by county, the way utah.lots does it: shape and record number only, 10 acres or more."""
    import fetch_lots
    counties = sorted(f["attributes"]["BASENAME"] for f in montana.everything(COUNTIES, "BASENAME", "STATE='42'", maxAllowableOffset=0.01))
    if not counties:
        raise SystemExit("no Pennsylvania county touches this area, though it is marked PA")
    without = [c for c in counties if c not in COUNTY_PARCELS]
    for county in (c for c in counties if c in COUNTY_PARCELS):
        layer, oid = COUNTY_PARCELS[county]
        count, twins = 0, set()
        for ft in montana.everything(f"{PASDA}{county}County/MapServer/{layer}", oid, PARCEL_WHERE, 200, geometryPrecision=6):
            count += 1
            key = ("pennsylvania " + county.lower(), "", str(ft["attributes"][oid]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if not rings or str(rings) in twins:
                continue
            twins.add(str(rings))
            if key in have:
                continue
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
        print(f"pennsylvania, {county} County: {count} parcels of about 10 acres or more in the area")
    if without:
        print("pennsylvania, no parcels we may use from:", ", ".join(without))
