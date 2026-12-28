"""West Virginia's own sources, used by the fetch tools for areas marked "WV" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of West Virginia.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  Terms: the dataset "is in the public domain"; no warranty. It holds the state's own shapes of its parks, forests and wildlife
  management areas (sent in by the Division of Natural Resources, 2022), national forest land of October 2024, park service tracts of
  2022 and county and city parks. It overlaps itself, so land() lets the best record win. It does not say where land is private.
- Hatfield-McCoy trails and their parking: West Virginia Trail Inventory, WV GIS Technical Center (West Virginia University) for the
  Division of Highways; last updated October 2021.
  https://services.wvgis.wvu.edu/arcgis/rest/services/Applications/trails_trailService/MapServer (3 trails, 0 points)
  Its page, https://wvgis.wvu.edu/data/dataset.php?ID=413 , offers it for download, carries "all rights reserved" and states no other terms. The Division of
  Highways says of its own copy: "for general reference and is not warranted in any way". Credit: "WVGISTC, WVDOT".
  The lines carry dates of 2015 to 2020 and the words "continuously changing the trail system": they are drawn as a record, never as
  open, and a tap says the map is partial, a permit is needed, and links to the authority's own current maps.
- Hunting: West Virginia has no numbered hunting units; its 2026-2027 regulations go by county, or part of one. So the counties are
  drawn, from the Census Bureau's TIGERweb (a U.S. government work, no terms on the service page):
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1
  Wildlife management areas and state forests come from PAD-US, as above. The regulations booklet decides.

Rules read on 26 Dec 2026 in the 2026-2027 regulations (wvdnr.gov/hunting/hunting-regulations) and on trailsheaven.com, for whoever writes the notes on the map:
- "Use of ATVs and snowmobiles is prohibited" on wildlife management areas and state forests. Cabwaylingo State Forest is the
  exception by a rule of its own (state code 20-3-3a, state rule 58-36).
- Hatfield-McCoy: a permit for every driver and passenger, daylight only, helmets; open all year by its own word. Full-size vehicles
  only on Bearwallow, Cabwaylingo and Ivy Branch by its rules page (its trail list also names Big Coal River). No width was found.

Left out on purpose:
- The Division of Natural Resources' own services (wildlife areas, state forests, state parks, roads with season and public motor access,
  515 fishing and boating sites, 230 camping spots, 491 parking areas; services9.arcgis.com/SQbkdxLkuQJuLGtx). They allow use in apps,
  but "by accessing or using this dataset, you accept these terms": a credit with a link, a set notice shown in the app, and no
  re-hosting of the raw files. Accepting terms is for the owner of the site to decide.
- Parcels (WVGISTC, WV_Parcels). No clear permission: state rule 189-3-14 said they "shall not be copied, sold or distributed" without
  the county assessor's word, a newer rule of 30 Aug 2026 was not read, and the layer carries owner names. There is no lots() here.
- The rest of the state's trail inventory (parks, towns, resorts, water access): no terms are stated. USGS and OpenStreetMap have most of it.
- Burning Rock Off-Road Park (private): its own page, https://burningrockwv.com/, read December 28, 2026, says it "is pausing operations effective 11/1/2026".
  USGS's list has about 200 km of trails there with only a number for a name, and says no more than that motorcycles and ATVs use them. They stay on the map as
  they are, not as motor trails; layers/permits.json tells about the park at a tap, in Search and in a trip, and the trip planner sends no motor along them (private_park below).
- Hatfield-McCoy's own maps and app: "all rights reserved".
- Snowmobile trails: no official state list was found, so there is no snow() here.
"""
import json
import os
import re

import areas
import blm_public
import montana

PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
INVENTORY = "https://services.wvgis.wvu.edu/arcgis/rest/services/Applications/trails_trailService/MapServer/"
TRAILS, POINTS = INVENTORY + "3", INVENTORY + "0"
COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"
HERE = "State_Nm='WV'"
HATFIELD = ("West Virginia Trail Inventory, with Hatfield-McCoy lines of 2015 to 2020. These trails are moved often: get the current map and "
            "the permit you need at a trailhead")


def words(v):
    """Some fields hold control marks or only a space."""
    return " ".join(re.sub(r"[\x00-\x1f]", " ", "" if v is None else str(v)).split())


# ---- Land
NEIGHBOUR = re.compile(r" (Sp|Sf|Fma|Pfa|Wma|Nrma)\b|^Forbes State Forest|^Fort Frederick|^Quebec Run|^State Game Land|^Gathright")   # MD, PA and VA land that laps over
NOT_OPEN = re.compile(r"operations center|university camp", re.I)      # state offices and a former college camp, not land to visit


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, own, name, src = a["Mang_Name"], a["Des_Tp"], a["Own_Name"], words(a["Unit_Nm"]), a["Agg_Src"] or ""
    name = name.replace("Wilidlife", "Wildlife").replace("Slaty Fork", "Slatyfork")
    if words(a["Loc_Mang"]).startswith("MD ") or NEIGHBOUR.search(name) or NOT_OPEN.search(name) or re.match(r"unk|in-holding|unknown", name, re.I):
        return None
    old = 0 if src.startswith("WVDNR") else 3                 # the state's own shapes of 2022 before older copies of the same land
    state = who in ("SDNR", "SPR", "JNT") or who in ("OTHS", "UNK") and own in ("SDNR", "OTHS", "SPR")
    if who == "USFS":
        return 0, "National forest", name if name.endswith("National Forest") else ""
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return (1, "National wildlife refuge", name) if use == "NWR" else (1, "US Fish and Wildlife Service land", name)
    if use == "SP" and state:
        return 2 + old, "State park", re.sub(r" \(.*\?\?\)$", "", name)
    if use == "SRMA" and state:
        return 2 + old, "State land", name if "Forest" in name or "Access" in name else ""
    if "Wildlife Management Area" in name and own != "USFS":        # some are leased from companies and counties: hunting is public there
        return 3 + old, "State wildlife area", name
    if use == "SCA" and state and own != "USFS":
        return 3 + old, "State land", name
    if who == "USACE":
        return 7, "Army Corps of Engineers land", name
    if state and use in ("SREC", "SOTH", "LCA"):
        return 7, "State land", name
    if who == "DOD":
        return 9, "Military land", name
    if who in ("CITY", "CNTY", "REG", "UNKL", "JNT") or a["Own_Type"] == "LOC":
        return (8, "Local government land", name) if (a["GIS_Acres"] or 0) >= 10 else None
    return None


def records():
    fields = "Unit_Nm,Mang_Name,Loc_Mang,Own_Type,Own_Name,Des_Tp,Agg_Src,Src_Date,GIS_Acres"
    return montana.everything(PADUS, fields, HERE, 20, maxAllowableOffset=0.0002, geometryPrecision=5)


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("west_virginia.land needs shapely")
    import fetch_land
    found = []
    for f in records():
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found += [(sort, a["Src_Date"] or "", q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8]
    if not found:
        raise SystemExit("no public land of West Virginia at all in this area: ask again")
    found.sort(key=lambda t: t[1], reverse=True)              # the newest first,
    found.sort(key=lambda t: t[0][0])                         # inside each rank
    tree, cut = STRtree([p for _, _, p in found]), 0
    for i, ((_, kind, name), _, p) in enumerate(found):
        over = [found[j][2] for j in tree.query(p, predicate="intersects") if j < i]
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
    print(f"West Virginia: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Trails
GROUND = []


def hatfield(tags, at):
    """Is this OpenStreetMap way, which starts at this spot, one of the Hatfield-McCoy trails? By its operator, or in West Virginia by its name.
    Good for the words about the permit only: a name proves no listing ("listed" below does)."""
    if re.match(r"Hatfield.{1,3}McCoy", tags.get("operator", ""), re.I):
        return True
    if not re.match(r"Rockhouse Trail \d|Hatfield.{1,3}McCoy.* trail", tags.get("name", ""), re.I):
        return False
    from shapely.geometry import Point, shape
    if not GROUND:
        with open(os.path.join(areas.ROOT, "data", "state_lines.geojson")) as f:
            GROUND.append(next(shape(x["geometry"]).buffer(0) for x in json.load(f)["features"] if x["properties"]["state"] == "WV"))
    return GROUND[0].contains(Point(at))


def trails(add, parts, done):
    """The Hatfield-McCoy lines of the state's inventory, after USGS and before OpenStreetMap. "park" gives the tap its words and links (PARKS in js/map.js).
    "listed" says that the line itself comes from the list of the agency that runs the trails; no other line may get it (fetch_trails.py)."""
    count = 0
    fields = "trailName,trailNumber,trailSystem,mgmtArea,trailStatus,atv,dirtbike,UTV"
    for f in montana.everything(TRAILS, fields, "manageOrg LIKE 'Hatfield%'", 100, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        if words(a["trailStatus"]).lower() in ("closed", "proposed"):
            continue
        yes = {k: words(a[k]) == "Yes" for k in ("atv", "dirtbike", "UTV")}
        # On 28 Dec 2026 all 306 records had a blank status, a plain Yes or No for each machine, and none listed UTVs without ATVs.
        # "UTV trail" is read as ATVs listed too, so a record that says otherwise needs a rule of its own first.
        if words(a["trailStatus"]).lower() not in ("", "open") or any(words(a[k]) not in ("Yes", "No") for k in yes) or yes["UTV"] and not yes["atv"]:
            raise SystemExit(f"a Hatfield-McCoy record this tool cannot read, look at it first: {a}")
        name, number = words(a["trailName"]), words(a["trailNumber"])
        name = "" if name.lower() in blm_public.NO_NAME else name
        system = re.sub(r" trail system$", "", words(a["trailSystem"]) or words(a["mgmtArea"]), flags=re.I)
        name = " ".join(x for x in ("Hatfield-McCoy", system, name or number) if x)
        # The popup says motorcycles are listed on every kind of motor trail, so the kind is given only where the record lists them.
        use = "" if not yes["dirtbike"] else "UTV trail" if yes["UTV"] else "ATV trail" if yes["atv"] else "Motorcycle single track"
        for line in paths:
            if len(line) > 1:
                count += 1
                add([line], name, "West Virginia", True, use=use, by=HATFIELD, park="hatfield", listed="hatfield")
    print("Hatfield-McCoy lines of the state's inventory:", count)


# ---- Hunting
def hunt_units(feature):
    """The label on the map is the name alone where there is no number: "Randolph County"."""
    got = [feature({"name": a["NAME"]}, g) for a, g in blm_public.shapes(COUNTIES, "NAME", "STATE='54'")]
    if not got:
        raise SystemExit("no West Virginia county touches this area, though it is marked WV")
    return got


def hunt_areas(feature):
    """Wildlife management areas and state forests. PAD-US lists some twice: the state's own shape of 2022 stands."""
    best = {}
    for f in records():
        a = f["attributes"]
        name = words(a["Unit_Nm"]).replace("Wilidlife", "Wildlife").replace("Slaty Fork", "Slatyfork")
        if not re.search(r"(Wildlife Management Area|State Forest)$", name) or words(a["Loc_Mang"]).startswith("MD ") or NEIGHBOUR.search(name):
            continue
        own, g = (a["Agg_Src"] or "").startswith("WVDNR"), blm_public.shape((f.get("geometry") or {}).get("rings") or [])
        if g:
            best.setdefault(name, []).append((own, g))
    return [feature({"kind": "access", "name": name}, g) for name, all_ in sorted(best.items())
            for own, g in all_ if own or not any(o for o, _ in all_)]


BURNING_ROCK = (-81.375, 37.64, -81.24, 37.73)
NUMBERED = re.compile(r"(\d{1,3}(-?[A-Z])?|[A-Z]\d?|Connector|Unlabelled Trail)$")


def private_park(p, geometry):
    """Is this line of layers/<id>/trails.json one of the numbered trails that seem to belong to Burning Rock Off-Road Park? No record says whose they are."""
    if p.get("src") != "U" or not NUMBERED.match(p.get("name") or ""):
        return False
    w, s, e, n = BURNING_ROCK
    return all(w <= x <= e and s <= y <= n for line in ([geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]) for x, y in line)


# ---- Trail parking
def access(add):
    """For fetch_access.py: where the Hatfield-McCoy trails start."""
    had = []
    for f in montana.everything(POINTS, "AssociatedName", "Points_Of_Interest='Parking' AND AssociatedName LIKE '%Trail System'", 200, geometryPrecision=6):
        name, g = words(f["attributes"]["AssociatedName"]), f.get("geometry") or {}
        if "x" not in g or any(n == name and abs(x - g["x"]) < 0.0025 and abs(y - g["y"]) < 0.002 for n, x, y in had):      # one badge for lots side by side
            continue
        had.append((name, g["x"], g["y"]))
        add([g["x"], g["y"]], "Hatfield-McCoy " + name + " parking", "siteOhv",
            "West Virginia Trail Inventory, 2021. Permit needed for every rider. Check that it is open.", park="hatfield")
