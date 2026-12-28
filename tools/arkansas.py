"""Arkansas's own sources, used by the fetch tools for areas marked "AR" in areas.py. Checked 27 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Arkansas. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  National forest land is of October 2024, park service tracts of 2022. State parks, natural areas and wildlife management areas
  are old (2008), dam land of 2015: outlines may have changed. It does not say where land is private.
- State park and natural area trails: ARKANSAS_TRAILS, Arkansas State Parks and Arkansas Natural Heritage Commission, served by the
  Arkansas GIS Office. Terms: "a visual representation only", not for legal boundaries or ownership, changes without notice.
  https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Environment/FeatureServer/22
- Parcels: PARCEL_POLYGON_CAMP, county assessors, put together by the Arkansas GIS Office. Terms, in the layer's own record: it
  "may be downloaded and utilized in any manner", as is, no warranty; approximate, not a survey. The layer also holds owners'
  names, addresses and parcel numbers: never ask for them. Only the shape and the record number of parcels of 10 acres or more.
  https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Planning_Cadastre/FeatureServer/6

Left out on purpose:
- Boat ramps and other facilities of the Game and Fish Commission (OUTDOOR_RECREATIONAL_FACILITIES): its record still has the empty
  form text where the terms belong. Its newer wildlife management area outlines and its roads and trails inside them state no terms
  either. Ask the commission. Ramps come from OpenStreetMap.
- Hunting units: the only open layer has six large deer management units (2018), not the deer zones the season dates go by, and it
  would mislead. Wildlife management areas are drawn; the current guidebook decides.
- Land of the Nature Conservancy, and parks under 10 acres.
- Hot Springs Off-Road Park: private ground, open for a fee. No agency has a record of its trails; what shows is OpenStreetMap's.
- Snowmobile trails: there are none.
"""
import re

import areas
import blm_public
import montana
from kentucky import PADUS, PLAY, THIN, as_shape, counted, pieces, words

ASDI = "https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/"
TRAILS, PARCELS = ASDI + "Environment/FeatureServer/22", ASDI + "Planning_Cadastre/FeatureServer/6"
FIELDS = "Unit_Nm,Mang_Name,Des_Tp,Pub_Access,GIS_Acres,Src_Date"
FIX = {"Queen Wihelmina": "Queen Wilhelmina", "Gene Rush/buffalo River": "Gene Rush", "Kings River Fall Natural": "Kings River Falls Natural",
       "De Gray State Park": "DeGray Lake Resort State Park", "Crater Of": "Crater of", "State Park - Natural Area": "State Park-Natural Area",
       "Gordon/pt. Remove": "Gordon/Point Remove", "Gulf Mtn": "Gulf Mountain", "Sulpher Rec": "Sulphur Rec", "Yourth": "Youth", "Copmlex": "Complex", "Wildnerness": "Wilderness",
       "Wappappello": "Wappapello", "Chicot State Park District II": "Chicot State Park"}


# Private timber land the Game and Fish Commission leases for hunting; its page "Leased Land Permits", read 27 Dec 2026. PAD-US calls it state
# land. Not shaded as public land; in the hunting layer with LEASE_NOTE behind the name. https://www.agfc.com/hunting/where-to-hunt/leased-land-permits/
LEASED = re.compile(r"^(Big Timber|Casey Jones|Cedar Mountain|Cherokee|Jim Kress|Gum Flats|Howard County|Jack Mountain|Lafayette County|Lake Greeson|Provo)\b")
LEASE_NOTE = " (private timber land, leased for hunting, permit needed)"


def name_of(a):
    name = words(a["Unit_Nm"])
    for wrong, right in FIX.items():
        name = name.replace(wrong, right)
    return name


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"] or "", name_of(a)
    if a["Pub_Access"] == "XA" and use != "MIL":
        return None
    if who == "USFS":
        return 0, "National forest", "Ozark National Forest" if name.endswith("Purchase Unit") else name
    if who == "NPS":
        return 1, "National Park Service land", name
    # "Farm Service Agency Interest Of ...": ground the United States owns, not the easements on farms (those are in a PAD-US list we do not read).
    # Checked 28 Dec 2026 against the Fish and Wildlife Service's own FWSInterest_Simplified_Authoritative: Arkansas, Missouri and Texas agree. In
    # Louisiana about 2,140 of 6,030 acres (near -91.74, 32.84 and -91.60, 32.84) are no longer in it: look again before a square goes there.
    if who == "FWS" and "Farm Service Agency" in name:
        return 1, "US Fish and Wildlife Service land", "US Fish and Wildlife Service land (access restricted: ask the refuge)"
    if who == "FWS":
        return 1, "National wildlife refuge", name
    if who == "SPR" and use == "SP" or "State Park" in name:
        return 2, "State park", name
    if who == "OTHS" and name.endswith("Natural Area"):
        return 3, "State land", name
    if who in ("SFW", "SDNR") and use == "SCA":
        if LEASED.search(name):
            return None
        return 4, "State wildlife area", name if name.endswith("Wildlife Management Area") else name + " Wildlife Management Area"
    if who == "USACE":
        return 5, "Army Corps of Engineers land", name.replace("Dequeen", "De Queen").replace(" Recreation Area", " Lake")
    if who == "BLM":
        return 6, "BLM land", ""
    if use == "MIL":
        return 9, "Military land", name
    if who in ("CITY", "CNTY", "REG", "JNT", "UNKL") and use[:1] == "L" and (a["GIS_Acres"] or 0) >= 10 and not PLAY.search(name):
        return 8, "Local government land", name
    return None


def fill(state, sort, out, seen, least, label, more=()):
    """PAD-US records of one state into out, each cut where a better record already has the ground. more: the state's own records,
    as ((rank, kind, name), date, polygon). Used by oklahoma.py too."""
    try:
        from shapely import set_precision
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("land() needs shapely: run this with a Python that has it")
    from kentucky import rings
    if (montana.ask(PADUS, where=f"State_Nm='{state}'", returnCountOnly="true").get("count") or 0) < least:
        raise SystemExit(f"PAD-US does not hold {label}'s whole list: ask again")
    found = list(more)
    for f in montana.everything(PADUS, FIELDS, f"State_Nm='{state}'", 20, **THIN):
        a = f["attributes"]
        kind = sort(a)
        if not kind:
            key = f"PAD-US {a['Mang_Name']} {a['Des_Tp']}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(kind, a["Src_Date"] or "", p) for p in pieces(f)]
    if not found:
        print(f"{label}: no public land in this area")
        return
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
                    out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": rings(r)}})
    print(f"{label}: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Wolf Pen Gap
def wolf_pen(p):
    """The Forest Service's file gives one trail different dates for ATVs and for motorcycles: WP8 all year for motorcycles and a season for
    ATVs, WP3 the other way round, though the trail's own rule says "Seasonal". The shorter season stands for both (fetch_mvum.py), the
    popup says so ("park": "wolfpen", PARKS in js/map.js), and the trail gets its name, which the file leaves out."""
    if not re.match(r"WP\d", p["id"] or ""):
        return p
    kinds = [p[k] for k in ("atv", "motorcycle") if p[k] and p[k] != "01/01-12/31"]
    differ = p["atv"] and p["motorcycle"] and p["atv"] != p["motorcycle"]
    if differ and len(kinds) != 1:
        raise SystemExit(f"Wolf Pen Gap {p['id']}: two different seasons, {kinds}: read them before they go on the map")
    if differ:
        p = {**p, "atv": kinds[0], "motorcycle": kinds[0], **({"wide": kinds[0]} if p.get("wide") else {})}
    return {**p, "name": p["name"] or "Wolf Pen Gap " + p["id"][2:], "park": "wolfpen"}


def land(out, seen):
    fill("AR", sort_of, out, seen, 700, "Arkansas")


# ---- Trails
def trails(add, parts, done):
    """State park and natural area trails, after USGS: whatever an earlier source has is not added again. The record says nothing about motors."""
    counted(TRAILS, 350)
    done()
    left = 0
    for f in montana.everything(TRAILS, "name", batch=100, geometryPrecision=6):
        name, paths = words(f["attributes"]["name"]), [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
        if not paths or re.search(r"\b(paddle|water|canoe|kayak) trail", name, re.I):
            left += 1
            continue
        name = re.sub(r"\s*\((ADPT|Hwy [^)]*)\)$", "", name)
        add(paths, "" if name.lower() in blm_public.NO_NAME or name == "Access Trail" else name, "Arkansas State Parks")
    if left:
        print(f"Arkansas: {left} trail records left out (on water, or empty)")


# ---- Hunting
def hunt_areas(feature):
    """Wildlife management areas, from PAD-US, the leased timber land too."""
    def sort(a):
        name = name_of(a)
        if LEASED.search(name) and a["Des_Tp"] == "SCA":
            return 4, "State wildlife area", (name if name.endswith("Wildlife Management Area") else name + " Wildlife Management Area") + LEASE_NOTE
        return sort_of(a)
    return wildlife("AR", sort, feature)


def wildlife(state, sort, feature, who="'SFW','SDNR'"):
    from shapely.ops import unary_union
    named = {}
    for f in montana.everything(PADUS, FIELDS, f"State_Nm='{state}' AND Mang_Name IN ({who})", 20, maxAllowableOffset=0.0001, geometryPrecision=5):
        kind = sort(f["attributes"])
        if kind and kind[1] == "State wildlife area":
            named.setdefault(kind[2], []).extend(pieces(f))
    shapes = ((name, as_shape(unary_union(ps))) for name, ps in sorted(named.items()) if ps)
    return [feature({"kind": "access", "name": name}, g) for name, g in shapes if g]


# ---- Property lines
def lots(have, on_public, added):
    """Shape and record number of parcels of 10 acres or more (the layer measures in true square metres). Never the parcel number, owner or address."""
    import fetch_lots
    counted(PARCELS, 1500000)
    count = 0
    for ft in montana.everything(PARCELS, "objectid", "Shape__Area>=40470", 200, geometryPrecision=6):
        count += 1
        key = ("arkansas", "", str(ft["attributes"]["objectid"]))
        got = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if got and key not in have:
            big = max(got, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": got}}
    print(f"arkansas: {count} parcels of 10 acres or more in the area")
