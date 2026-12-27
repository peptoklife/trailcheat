"""Kentucky's own sources, used by the fetch tools for areas marked "KY" in areas.py. Checked 26 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

Nearly everything comes from one publisher: the Kentucky Division of Geographic Information (DGI, "KyGovMaps"), for the agencies.
https://services3.arcgis.com/ghsX9CKghMvyYjBU/arcgis/rest/services/ then <name>/FeatureServer/0. Terms: each item's page links to the
CC0 1.0 public domain dedication, with no warranty of accuracy or fitness. Credit the agency named here anyway: some items ask for it.
- State parks: Department of Parks, Ky_State_Park_Boundaries_WM_gdb (49, edited May 2025). "Not based on survey grade quality."
- State forests: Division of Forestry, Ky_KDF_State_Forest_Boundaries (56 pieces, May 2024). "For informational purposes."
- Nature preserves and state natural areas: Office of Kentucky Nature Preserves, Ky_State_NaturePreserves_WM_gdb (31) and
  Ky_StateNaturalAreas_WM_gdb (7), both edited spring 2025.
- Wildlife areas and all other public hunting areas: Department of Fish and Wildlife Resources (KDFWR), Ky_KDFWR_PublicHuntingAreas_WM_gdb
  (134, edited 15 Dec 2026). "Not all WMAs are in public ownership." The no-hunting and off-limits ground inside them:
  Ky_KDFWR_PublicHuntingAreasRestrictedAccess_WM_gdb (369, April 2026); only records marked PUBDISPLAY = 'Yes' may be shown.
- Trails: Ky_Recreational_Trails (894 lines of State Parks, KDFWR and Nature Preserves, edited 9 Oct 2026). None is listed for motor use.
- Trailheads: Ky_Recreational_Trailheads (422, Aug 2026) and Ky_KDFWR_Horse_Trailheads_WM_gdb (26, July 2025).
- Boat ramps: KDFWR, Ky_KDFWR_Fishing_Access_Sites_WM_gdb (1,088; most records last updated 2004 to 2019). "No access and use limitations";
  "acknowledge KDFWR as the data originator".
- Campgrounds: State Parks, Ky_State_Park_Campsites_WM_gdb (3,319 numbered sites, mostly gathered in 2008): one badge a park is made from them.
- Parcels: Webster County only, Ky_Webster_Parcels_WM_gdb (13,298, Feb 2026), the one county published this way. Shape and record number only.

One other:
- Federal, county and city land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Kentucky. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0

Rules read on 26 Dec 2026, for whoever writes the notes on the map:
- Wildlife areas: mechanized vehicles (bicycles too) only on maintained roads open to public use, unless the department says otherwise; horses only
  on trails marked for them or on public roads, and not in the firearms seasons for deer, elk, bear and turkey (301 KAR 3:010; fw.ky.gov).
- State forests: "off-road vehicles, including ATVs," are prohibited, says the page of each forest looked up (Pennyrile, Kentenia, Kentucky Ridge, Knobs,
  Marion County, Marrowbone); the state's Pennyrile page says so for all state forest land. Horses are banned in the last three. (eec.ky.gov)
- Which wildlife areas are private land on a short lease: KDFWR, No Net Loss of Hunting Land report, 4 Sept 2025, table 3.

Left out on purpose:
- Deer zones: Fish and Wildlife's own layer states no terms, and the state's CC0 copy still has old zones for 46 counties. So no hunting units are drawn here.
- Off-highway trails outside the national forests: no open map data found. The county park at Black Mountain (Harlan), Mine Made Adventure Park
  (Knott County) and the First Frontier trails have maps of their own, with no license for reuse found. The land of the Harlan park is drawn, from PAD-US.
- Shading for wildlife areas on private land (PRIVATE below, and those the state lists with a private manager): hunters may enter, but it is not public
  land. They are in the hunting layer.
- Parcels of the other 119 counties. Each county's assessor sets fees and a license; Jefferson County (Louisville) gives a disclaimer, no permission.
- Elk units and zones: they overlap the deer zones, and the map has room for one kind of unit. DGI's elk tracts and sign-up points likewise.
- Trails marked official use only, proposed or with restricted access, and water trails. DGI's frontier trails (lines of history, for a scale of
  1:341,536), its copies of Forest Service, park service and USGS trails, and the state's paths beside highways.
- Bank fishing and fishing piers, and ramps whose record says campers, guests or members only.
- Snowmobile trails: no official list found, so there is no snow() here.
"""
import math
import re

import areas
import blm_public
import montana

DGI = "https://services3.arcgis.com/ghsX9CKghMvyYjBU/arcgis/rest/services/"
PARKS, FORESTS, PRESERVES, NATURAL, HUNTING, NO_HUNTING, TRAILS, TRAILHEADS, HORSE_HEADS, RAMPS, CAMPSITES, PARCELS = (
    DGI + n + "/FeatureServer/0" for n in (
        "Ky_State_Park_Boundaries_WM_gdb", "Ky_KDF_State_Forest_Boundaries", "Ky_State_NaturePreserves_WM_gdb", "Ky_StateNaturalAreas_WM_gdb",
        "Ky_KDFWR_PublicHuntingAreas_WM_gdb", "Ky_KDFWR_PublicHuntingAreasRestrictedAccess_WM_gdb", "Ky_Recreational_Trails",
        "Ky_Recreational_Trailheads", "Ky_KDFWR_Horse_Trailheads_WM_gdb", "Ky_KDFWR_Fishing_Access_Sites_WM_gdb",
        "Ky_State_Park_Campsites_WM_gdb", "Ky_Webster_Parcels_WM_gdb"))
PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
PRIVATE = {"Boone Forestlands WMA", "Elk Forest WMA", "Fortner-Davis WMA", "Hoskins WMA", "Legacy WMA", "Pocahontas WMA",
           "University of the Cumberlands WMA"}
THIN = dict(maxAllowableOffset=0.0002, geometryPrecision=5)


def words(v):
    return " ".join(re.sub(r"<[^>]*>|[\x00-\x1f]", " ", str(v or "")).split())


def title(name):
    """"CARTER CAVES" -> "Carter Caves"; a name already in small letters stays as it is."""
    if name.isupper():
        name = name.title().replace("'S", "'s").replace(" And ", " and ").replace(" Of ", " of ")
        name = re.sub(r"\b(Ky|Us|Sw|Wma)\b", lambda m: m[0].upper(), name)
    name = re.sub(r"\s*1023$", "", name)                       # a date somebody left in the name
    return re.sub(r"^(Spur|Connector)-(.+)$", lambda m: f"{m[1]}: " + m[2].replace("PMSST", "Pine Mountain Trail").replace("-", ", "), name)


def counted(url, least):
    """An empty answer for a square is fine only while the service still holds its whole list."""
    n = montana.ask(url, where="1=1", returnCountOnly="true").get("count") or 0
    if n < least:
        raise SystemExit(f"{url} holds only {n} records, not {least} or more: ask again")


def pieces(f):
    """The polygons of one record, cut to the area."""
    import fetch_land
    from shapely.geometry import Polygon
    for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
        p = Polygon(poly[0], poly[1:]).buffer(0)
        yield from (q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)


def rings(p):
    return [[[round(x, 5), round(y, 5)] for x, y in e.coords] for e in (p.exterior, *p.interiors)]


def as_shape(g):
    """A shapely shape -> GeoJSON, polygons only; None when nothing is left."""
    polys = [rings(p) for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 1e-8]
    return {"type": "MultiPolygon", "coordinates": polys} if polys else None


# ---- Land
def area_name(name):
    name = re.sub(r"\bW(MA|ildlife Mange?ment Area)\b", "Wildlife Management Area", words(name))
    return name.replace("WIldlife", "Wildlife").replace("Mangement", "Management")


def park_name(a):
    name = words(a["PUBLIC_NAM"])
    if re.search(r"Trail$|Cemetery|House|Simon Kenton|Interstate", name):
        return name + " Park" if name.endswith("Interstate") else name
    return name + {"Resort": " State Resort Park", "Recreation": " State Park", "Historic": " State Historic Site"}.get(a["PARK_TYPE"], "")


PLAY = re.compile(r"golf|country club|pub links|fair ?grounds?|ball ?(field|park)|soccer|sports complex|water ?park", re.I)      # not land to walk or ride on


def federal(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"] or "", words(a["Unit_Nm"])
    if who == "USFS":
        return 0, "National forest", "Land Between the Lakes" if name.startswith("Land Between") else \
            "Daniel Boone National Forest" if name.startswith("Redbird") else name
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return 1, "National wildlife refuge", name.replace(" And Conservation Partnership Area", "")
    if who == "USACE":
        return 7, "Army Corps of Engineers land", re.sub(r"\bRv\b", "River", name)
    if who == "TVA":
        return 7, "Other federal land", "Tennessee Valley Authority"
    if use == "MIL":
        return 9, "Military land", name
    if who in ("CITY", "CNTY", "REG", "JNT", "UNKL") and use[:1] == "L" and a["Pub_Access"] in ("OA", "RA") and (a["GIS_Acres"] or 0) >= 10 and not PLAY.search(name):
        return 8, "Local government land", "" if name.lower().startswith("unk") else name
    return None                         # state land comes from the state itself; land trusts, camps and river records are not public land


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("kentucky.land needs shapely")
    found = []

    def left(why):
        seen[why] = seen.get(why, 0) + 1

    for url, least in ((PARKS, 45), (FORESTS, 50), (PRESERVES, 28), (NATURAL, 6), (HUNTING, 120)):
        counted(url, least)
    if (montana.ask(PADUS, where="State_Nm='KY'", returnCountOnly="true").get("count") or 0) < 1900:
        raise SystemExit("PAD-US does not hold Kentucky's whole list: ask again")
    for f in montana.everything(PADUS, "Unit_Nm,Mang_Name,Des_Tp,Pub_Access,GIS_Acres", "State_Nm='KY'", 20, **THIN):
        sort = federal(f["attributes"])
        if not sort:
            left(f"PAD-US {f['attributes']['Mang_Name']} {f['attributes']['Des_Tp']}")
            continue
        found += [(sort, q) for q in pieces(f)]
    for f in montana.everything(PARKS, "PUBLIC_NAM,PARK_TYPE", batch=20, **THIN):
        found += [((2, "State park", park_name(f["attributes"])), q) for q in pieces(f)]
    for f in montana.everything(FORESTS, "NAME", batch=20, **THIN):
        found += [((3, "State land", area_name(f["attributes"]["NAME"])), q) for q in pieces(f)]
    for url in (PRESERVES, NATURAL):
        for f in montana.everything(url, "MANAME,PUB_ACCESS", batch=20, **THIN):
            if f["attributes"]["PUB_ACCESS"] != "Open":
                left("nature preserve not open to all")
                continue
            found += [((4, "State land", words(f["attributes"]["MANAME"])), q) for q in pieces(f)]
    for f in montana.everything(HUNTING, "AREANAME,MANAGER", "WMA='Yes'", 20, **THIN):
        a = f["attributes"]
        if words(a["AREANAME"]) in PRIVATE or a["MANAGER"] == "Private":
            left("wildlife area on private land")
            continue
        found += [((5, "State wildlife area", area_name(a["AREANAME"])), q) for q in pieces(f)]
    if not found:                         # every list above was whole, so this is true: two squares hold only a corner of the state
        print("Kentucky: no public land in this area")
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
                    out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": rings(r)}})
    print(f"Kentucky: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Trails
NOT_FOR_ALL = re.compile(r"official use|closed to public|proposed|potential|transmission|delta gas|restricted access", re.I)
CODE = re.compile(r"(horse )?trail \d+|\d+|[a-z0-9]{2,8}( \d+){1,3}|trails?|access trail|connector|quickcapture.*|none|unnamed", re.I)      # record numbers and dates, not names


def trails(add, parts, done):
    """The state's trails, after USGS: whatever an earlier source has is not added again. None of them is for motors."""
    counted(TRAILS, 800)
    skipped = 0
    for f in montana.everything(TRAILS, "TRAIL_NAME,ATT_SOURCE,HIKING,BIKING,HORSE,MOTORCYCLE,ATV,WATER_TRL", batch=100, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        yes = {k: words(a[k]).lower() == "yes" for k in ("HIKING", "BIKING", "HORSE", "MOTORCYCLE", "ATV", "WATER_TRL")}
        if yes["MOTORCYCLE"] or yes["ATV"]:                    # none on 26 Dec 2026: read the record before it goes on the map
            raise SystemExit(f"Kentucky now lists a trail for motor use ({a['TRAIL_NAME']}): kentucky.trails() must learn to say so")
        name = title(words(a["TRAIL_NAME"]))
        if not paths or yes["WATER_TRL"] or NOT_FOR_ALL.search(f"{name} {a['ATT_SOURCE']}"):
            skipped += 1
            continue
        name = ("Horse trail" if name.lower().startswith("horse") else "") if CODE.fullmatch(name) else name
        if not name and areas.in_metro(paths[0][0]):
            skipped += 1
            continue
        uses = [w for k, w in (("HIKING", "hiking"), ("BIKING", "bicycles"), ("HORSE", "horses")) if yes[k]]
        add(paths, name, "Kentucky", note="State list: for " + ", ".join(uses) if uses else "")
    done()
    print("Kentucky trails skipped (not for the public, on water, or a nameless path in town):", skipped)


# ---- Hunting


def hunt_areas(feature):
    """Every public hunting area, less the ground inside it where nobody may hunt or enter."""
    from shapely.ops import unary_union
    counted(HUNTING, 120)
    counted(NO_HUNTING, 300)
    holes = [p for f in montana.everything(NO_HUNTING, "Type", "PUBDISPLAY='Yes' AND Type IN ('No Hunting Area','No hunting area','Off Limits Area')", 40,
                                           maxAllowableOffset=0.0001, geometryPrecision=5) for p in pieces(f)]
    hole, out = unary_union(holes) if holes else None, []
    for f in montana.everything(HUNTING, "AREANAME,MANAGER", "AREANAME NOT LIKE '%Campground%'", 20, maxAllowableOffset=0.0001, geometryPrecision=5):
        a, polys = f["attributes"], unary_union(list(pieces(f)))
        g = as_shape(polys.difference(hole) if hole is not None else polys)
        if g:
            private = a["MANAGER"] == "Private" or words(a["AREANAME"]) in PRIVATE
            out.append(feature({"kind": "access", "name": area_name(a["AREANAME"]) + (" (private land, open to hunters under its own rules)" if private else "")}, g))
    return out


# ---- Property lines
def lots(have, on_public, added):
    """Webster County only. Shape and record number of parcels of about 10 acres or more."""
    import fetch_lots
    s, n = areas.BOX[1], areas.BOX[3]
    least = round(40470 / math.cos(math.radians((s + n) / 2)) ** 2)       # the layer measures in web Mercator, which stretches land
    counted(PARCELS, 13000)
    count = 0
    for ft in montana.everything(PARCELS, "OBJECTID", f"Shape__Area>={least}", 200, geometryPrecision=6):
        count += 1
        key = ("kentucky webster", "", str(ft["attributes"]["OBJECTID"]))
        got = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if got and key not in have:
            big = max(got, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": got}}
    print(f"kentucky, Webster County: {count} parcels of about 10 acres or more in the area; no other county publishes its parcels for reuse")


# ---- Boats, trailheads, camps
NOT_PUBLIC = re.compile(r"campers only|registered campers|campground users|paid campers|private resort|patron use only|not a public launch|member lake|private owned", re.I)


def access(add):
    """For fetch_access.py. OpenStreetMap's ramps and camps come after these; build_layers.py joins the doubles."""
    counted(RAMPS, 1000)
    left = 0
    for f in montana.everything(RAMPS, "Type,WaterBody,SiteName,Boat_Ramp,Surface,Lanes,Fee,Restroom,Notes",
                                "Boat_Ramp<>'None' OR Type='Carrydown Only'", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        notes, ramp = words(a["Notes"]), a["Boat_Ramp"] or ""
        if "x" not in g or a["Type"] in ("Bank Access", "Fishing Pier") or NOT_PUBLIC.search(notes):
            left += 1
            continue
        if a["Type"] == "Carrydown Only":
            boat = "Hand carry only"
        else:
            boat = ("Boat ramp" if a["Type"] == "Any Boat" else "Ramp for small boats") + (", unpaved" if a["Surface"] == "Unpaved" else "") + \
                (", more than one lane" if a["Lanes"] == "Multiple" else "")
        motor = re.search(r"electric motors? only|no boats allowed|idle speed only", notes, re.I)
        season = "Open part of the year" if ramp.startswith("Seasonal") else "Limited hours" if "Limited" in ramp else ""
        if re.search(r"temporarily closed", notes, re.I):
            season = "The state's list says temporarily closed"
        add([g["x"], g["y"]], words(a["SiteName"]), "siteBoat",
            "Kentucky Department of Fish and Wildlife Resources list, some of it old. Water levels, fees and closures change: check before you go."
            + (f" {motor[0].capitalize()}." if motor else ""),
            boat=boat, on=words(a["WaterBody"]), fee="Use fee" if a["Fee"] == "Yes" else "",
            toilets="yes" if (a["Restroom"] or "").startswith("Year") else "part of the year" if (a["Restroom"] or "").startswith("Seasonal") else "", season=season)

    counted(TRAILHEADS, 380)
    known = []
    for f in montana.everything(TRAILHEADS, "NAME,TRAIL_NAME,AGENCY,PARKING,DESCRIPTN", batch=200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        # The parks list every place a path starts: only those with parking. The other agencies list real trailheads.
        if "x" not in g or words(a["AGENCY"]) == "Parks" and words(a["PARKING"]).lower() != "yes":
            continue
        name = next((n for n in (title(words(a[k])) for k in ("TRAIL_NAME", "NAME")) if n and not CODE.fullmatch(n)), "")
        name = re.sub(r" \d+$", "", name) if re.search(r"trail ?head|access", name, re.I) else re.sub(r" trail$", "", name, flags=re.I) + " Trailhead"
        if name == " Trailhead" or re.search(r"\bprivate\b", name, re.I) or \
                any(n == name.lower() and abs(x - g["x"]) < 0.01 and abs(y - g["y"]) < 0.01 for n, x, y in known):      # one badge a trail within about a kilometre
            continue
        known.append((name.lower(), g["x"], g["y"]))
        add([g["x"], g["y"]], name, "siteTrailhead",
            "Kentucky state list of trailheads. Check for closures before you go.")
    for f in montana.everything(HORSE_HEADS, "WMANAME", batch=200, geometryPrecision=6):
        g = f.get("geometry") or {}
        if "x" in g:
            add([g["x"], g["y"]], area_name(f["attributes"]["WMANAME"]) + " horse trailhead", "siteTrailhead",
                "Kentucky Fish and Wildlife horse trailhead. Horses may not be ridden here in the firearms seasons for deer, elk, bear and turkey.")

    counted(CAMPSITES, 3000)
    camps = {}
    for f in montana.everything(CAMPSITES, "PARK_NAME,SITE_TYPE,COMMENT", batch=200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" in g and "relinquished" not in (a["COMMENT"] or ""):
            camps.setdefault(words(a["PARK_NAME"]).upper().replace("FT.B", "FORT B"), []).append((g["x"], g["y"], a["SITE_TYPE"]))
    for park, sites in camps.items():
        x, y = (sum(s[i] for s in sites) / len(sites) for i in (0, 1))
        near = min(sites, key=lambda s: (s[0] - x) ** 2 + (s[1] - y) ** 2)      # a real site, not a point between two loops
        horses = ", with sites for horses" if any(s[2] == "Equestrian" for s in sites) else ""
        add(near[:2], title(park) + " campground", "siteCamp", f"Kentucky State Parks list of campsites{horses}, gathered years ago. Check that it is open and reserve before you go.")
    print(f"Kentucky: {left} ramps left out (campers, guests or members only, or no launch)")
