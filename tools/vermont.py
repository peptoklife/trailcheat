"""Vermont's own sources, used by the fetch tools for an area marked "VT" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library (~/.cache/trailcheat/venv/bin/python has it): run make_area.py with that Python.

- State forests, parks, wildlife management areas and access areas: Agency of Natural Resources (ANR), ANR Lands Dataset, only
  what the state owns outright ("Fee"). Terms: "free of known copyright restrictions"; no promise of accuracy, credit the source
  whenever the data is passed on. Credit: "Vermont Agency of Natural Resources".
- The other public land (national forest, refuges, national park land, Army Corps dams, town forests and parks): Vermont Protected
  Lands Database, 2025 update, Vermont Center for Geographic Information (VCGI). Terms: "not a legal survey", for planning
  only, errors and duplicates may exist, no warranty. Its federal land comes from USGS PAD-US 4.1.
- Trails: VCGI's E911 Trails. Terms: use constraints "None", no warranty; Vermont Open Geodata Policy 1.1 (10 Dec 2025):
  may be "downloaded, shared, and utilized", but not copied as it is to be sold.
- Snowmobile trails: the VAST trails in "Vermont Trails SCORP Public" (Department of Forests, Parks and Recreation, 2025). No formal
  terms; the state's own page gives "a unified trail reference for ... public-facing web maps" as its use, and says that VAST trails on
  private land are left out. So the lines have gaps: never call this the whole network.
- Hunting: Fish and Wildlife's 21 wildlife management units. Terms: "free of known copyright restrictions". The layer has no year in
  it. The deer rules changed for 2026 (which deer, how many), not these lines as far as was found: the rule book decides.
- Boat access: Fish and Wildlife's Fishing Access Areas. Terms: "free of known copyright restrictions".
- Trailheads and boat launches: "FPR Recreation Sites", which the agency publishes as its open data (Vermont Open Geodata Policy, above).
- Parcels: VCGI's Statewide Standardized Parcel Data. Terms: "not a legal survey", for planning only, no warranty, and the open
  data policy above. The layer is joined to the tax list, with owner names, addresses and values: never ask for those. Only the
  shape and the record number of parcels of about 10 acres or more are asked for.

Left out on purpose:
- ANR Travel Routes (trails and roads on state land; the state's few ATV trail records are in it) and the agency's Vermont State Parks
  points: no terms are stated for them and they are not marked as open data. Ask the agency first. The parks themselves are in the land lists.
- The ATV club trails of the Vermont ATV Sportsman's Association (VASA): its maps are in the Polaris Ride Command app, and no
  data file or terms were found. Nearly all of Vermont's ATV trails are therefore missing: say so on the map's pages.
- Trail Finder (trailfinder.info) and Trailforks: their terms forbid passing the data on. So the rest of the SCORP layer (half of it
  is marked Trail Finder, a quarter has no source) is not used, nor the E911 trails marked as coming from either. Some 6,700 of the
  10,395 E911 trails name no source at all: they are used as the state publishes them.
- ANR's older "Trails" layer (drawn by hand on paper maps), and private copies of the VAST network on ArcGIS Online: old, or no
  terms and not from the source.
- Ski trails, the Catamount Trail among them: open on snow only, much of it by leave of private owners. Not a trail to follow in summer.
- Conservation easements (some 9,600 private pieces) and land trusts' own land: the first is private land, and for the second the
  site has no kind of its own. Counted, not drawn.
- State game refuges and controlled hunting areas: no terms stated, and the legend has no sample for "no hunting here". The
  management areas that hold one say so in their name.
- Gates (ANR Gates and Barriers): no terms stated, and nothing says when one is shut. OpenStreetMap has gates.
"""
import math
import re

import areas
import blm_public
import montana

ANR = "https://anrmaps.vermont.gov/arcgis/rest/services/"
ANR_LANDS = ANR + "Open_Data/OPENDATA_ANR_CADASTRAL_SP_NOCACHE_v2/MapServer/39"
ANR_UNITS = ANR + "Open_Data/OPENDATA_ANR_CADASTRAL_SP_NOCACHE_v2/MapServer/38"
WMU = ANR + "Open_Data/OPENDATA_ANR_BOUNDARIES_SP_NOCACHE_v2/MapServer/164"
TOURISM = ANR + "Open_Data/OPENDATA_ANR_TOURISM_SP_NOCACHE_v2/MapServer/"
FISHING, SITES = TOURISM + "163", TOURISM + "162"
VCGI = "https://services1.arcgis.com/BkFxaEFNwHqX3tAw/arcgis/rest/services/"
PROTECTED = VCGI + "FS_VCGI_VT_Protected_Lands_Database_WM_v2/FeatureServer/0"
E911 = VCGI + "FS_VCGI_OPENDATA_Emergency_TRAILS_line_SP_v1/FeatureServer/0"
PARCELS = VCGI + "FS_VCGI_VTPARCELS_WM_NOCACHE_v2/FeatureServer/1"
SCORP = "https://services5.arcgis.com/Uzks6LSde6r23wwG/arcgis/rest/services/Vermont_Trails_SCORP_Public/FeatureServer/0"

BY = "Vermont E911 trail records"
EMPTY = ("", "null", "<null>", "none", "n/a", "unknown", "unnamed", "<unnamed>", "road", "trail", "forest road", "logging rd.")


def words(v):
    return " ".join(str(v or "").split())


def name_of(v):
    v = words(v)
    return "" if v.lower() in EMPTY else v.title().replace("'S", "'s") if v.isupper() and len(v) > 4 else v


def paths(f):
    return [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]


def spot(f):
    g = f.get("geometry") or {}
    return (g["x"], g["y"]) if isinstance(g.get("x"), (int, float)) else None


def whole(url, least, what):
    """Nothing in this area is an answer only when the service still holds its whole list."""
    if (montana.ask(url, where="1=1", returnCountOnly="true").get("count") or 0) < least:
        raise SystemExit(f"Vermont's {what} did not come: ask again")
    print(f"Vermont: no {what} in this area")


# ---- Land
STATE_KIND = {"WMA": "State wildlife area", "SP": "State park"}         # every other type of state land is "State land"
FEDERAL = {"2000032000": "National forest", "2000031000": "US Fish and Wildlife Service land", "2000031100": "National Park Service land",
           "2000033000": "Army Corps of Engineers land"}                # the database's codes for the agencies
FED_NAME = {"Mabi": "Marsh-Billings-Rockefeller National Historical Park", "Appa": "Appalachian National Scenic Trail"}


def land(out, seen):
    """State land first, then federal, then towns: where two lists hold the same ground the first wins, so nothing is shaded twice.
    Call it after the neighbours' land(). Vermont has no list of private land: a private lot is told by its parcel."""
    try:
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("vermont.land needs shapely: run this with ~/.cache/trailcheat/venv/bin/python")
    import fetch_land

    def pieces(g, thin=False):       # thin: drop the slivers that cutting leaves, less than about 15 m wide
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and p.area > 1e-8 and not (thin and p.buffer(-0.00008).is_empty):
                yield p

    found, thinner = [], dict(maxAllowableOffset=0.0002, geometryPrecision=5)

    def take(f, kind, name):
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            found.extend((kind, name, p) for p in pieces(Polygon(poly[0], poly[1:]).buffer(0)))

    for f in montana.everything(ANR_LANDS, "NAME,ANRUnitType,PUBACCESS", "SOVInterest='Fee'", 100, **thinner):
        a = f["attributes"]
        name = name_of(a["NAME"]).replace("WMA", "Wildlife Management Area")
        if a["PUBACCESS"] in ("3", "4"):
            name = (name + " (public access limited)").strip()
        take(f, STATE_KIND.get(a["ANRUnitType"], "State land"), name)
    rows = list(montana.everything(PROTECTED, "NAME,PAGENCY1,INT_ORGTYP,DESIGNAT,PUBACCESS,GISACRES", "PTYPE1='FEE_OWN'", 50, **thinner))
    for f in sorted(rows, key=lambda f: ("FED", "STAT", "LOC").index(f["attributes"]["INT_ORGTYP"]) if f["attributes"]["INT_ORGTYP"] in ("FED", "STAT", "LOC") else 3):
        a = f["attributes"]
        who, name, kind = a["INT_ORGTYP"], name_of(a["NAME"]), None
        if re.search(r"\beasement\b", name, re.I):
            name = ""                                  # a town owns it, a trust holds an easement on it: the record is named after the easement (Hancock's town forest)
        if who == "FED":
            kind, name = FEDERAL.get(a["PAGENCY1"]), FED_NAME.get(name, name)
            if kind == "National forest":
                name = "Green Mountain National Forest"           # the only one in the state; checked against the Forest Service's own ownership map
            elif "Refuge" in name:
                kind = "National wildlife refuge"
        elif who == "STAT":
            kind = STATE_KIND.get(a["DESIGNAT"], "State land")        # mostly the same ground as above, which won; the rest is other departments'
        elif who == "LOC" and (a["GISACRES"] or 0) >= 10 and a["PUBACCESS"] != "3":
            kind = "Local government land"
        if not kind:
            seen[f"fee land, {who}"] = seen.get(f"fee land, {who}", 0) + 1
            continue
        take(f, kind, name)
    if not found:
        raise SystemExit("no public land at all in this part of Vermont: ask again")
    tree, cut = STRtree([p for _, _, p in found]), 0
    for i, (kind, name, p) in enumerate(found):
        over = [found[j][2] for j in tree.query(p, predicate="intersects") if j < i]
        rest = p.difference(unary_union(over)) if over else p
        cut += rest.area < p.area * 0.99
        for q in pieces(rest, bool(over)):
            out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {
                "type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in r.coords] for r in (q.exterior, *q.interiors)]}})
    print(f"Vermont: {len(found)} pieces, {cut} cut where another list already had the ground")


# ---- Trails
# How the state words it -> the trail's note. An ATV trail's dates are the club's own and no opening day was found: js/ride.js
# cannot read this note, so the trail is never shown as listed open.
ATV_NOTE = "State record: ATV club trail. Closed part of the year, dates not listed: ask VASA. Its Trail Access Decal is needed"
NOT_OURS = re.compile(r"trail *(finder|find\b|forks)|strav", re.I)
SNOW_ONLY = re.compile(r"\bvast\b|\bcatamount trail\b|^c-?\d|\bcorridor \d", re.I)      # a VAST trail is one in the snow season only: walking it later can be trespass
E911_NOTE = {"T3": "State record: mountain bike trail"}


def trails(add, parts, done):
    """The E911 trails: what an earlier source has is not added again."""
    left = {}

    def skip(why):
        left[why] = left.get(why, 0) + 1

    for f in montana.everything(E911, "TRAILNAME,TRAILTYPE,TRAILSYSTEM,SOURCE", "VISIBLE='Y'", 200, geometryPrecision=6):
        a, kind = f["attributes"], f["attributes"]["TRAILTYPE"]
        name, system = name_of(a["TRAILNAME"]), name_of(a["TRAILSYSTEM"])
        if NOT_OURS.search(words(a["SOURCE"])):
            skip("from Trail Finder or Trailforks")
        elif kind in ("T7", "T8") or SNOW_ONLY.search(name) or not name and SNOW_ONLY.search(system):
            skip("ski or winter only")
        elif kind == "T2":
            name = f"ATV trail {name}" if name.isdigit() else name or "ATV trail"
            add(paths(f), f"{name}, {system}" if "Club" in system else name, "Vermont E911", True, use="ATV trail", note=ATV_NOTE, by=BY)
        else:
            add(paths(f), name or system, "Vermont E911", note=E911_NOTE.get(kind, ""))
    print("Vermont trail records left out:", left or "none")


def snow(have, feature):
    """VAST's snowmobile trails that the state publishes, where the Forest Service's own list does not already draw them."""
    there = [line for f in have for line in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])]
    out = []
    for f in montana.everything(SCORP, "TrailName", "DataSource='VAST' AND SNOMBL=1 AND Audience='Public'", 200, geometryPrecision=6):
        trail = name_of(f["attributes"]["TrailName"])
        trail = re.sub(r"\bcorridor (?=\d)|\bvast(?: trail)? (?=\d)", "C-", trail, flags=re.I)
        trail = words(re.sub(r"\bvast\b( trail)?", "", trail, flags=re.I))
        out += [feature({"name": f"VAST snowmobile trail {trail}".strip()}, {"type": "LineString", "coordinates": line})
                for line in blm_public.new_lines(paths(f), there)]
    print(f"Vermont: {len(out)} stretches of snowmobile trail added (public land only, so with gaps)")
    return out


# ---- Hunting
def hunt_units(feature):
    """The label on the map reads "<name> unit <number>": "Vermont wildlife management unit F1"."""
    got = [feature({"name": "Vermont wildlife management", "num": a["BOUNDARY"]}, g) for a, g in blm_public.shapes(WMU, "BOUNDARY")]
    if not got:
        whole(WMU, 21, "wildlife management units")
    return got


REFUGE = {"Dead Creek", "East Creek", "Mud Creek", "Sandbar", "Sand Bar"}      # state game refuges and controlled hunting areas (ANR layer 181, 13 pieces)


def hunt_areas(feature):
    out = []
    for a, g in blm_public.shapes(ANR_UNITS, "NAME", "ANRUnitType='WMA' AND SOVInterest='Fee'", 0.00005):
        name = name_of(a["NAME"])
        part = any(name.startswith(r) for r in REFUGE)
        out.append(feature({"kind": "access", "name": name.replace("WMA", "Wildlife Management Area") +
                            (" (part is a refuge or controlled hunting area: check the rules)" if part else "")}, g))
    return out


# ---- Parcels
def lots(have, on_public, added):
    """Shape and record number only, as in utah.py. Flats in one building are listed as several parcels of one shape: drawn once."""
    import california
    w, s, e, n = areas.BOX
    least = round(40470 / math.cos(math.radians((s + n) / 2)) ** 2)      # 10 acres, in the layer's stretched web Mercator metres
    count, twins, where = 0, set(), f"SHAPE__Area>={least} AND PROPTYPE='PARCEL'"
    for ft in montana.everything(PARCELS, "OBJECTID", where, 200, geometryPrecision=6):
        count += 1
        key = ("vermont", "", str(ft["attributes"]["OBJECTID"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if not rings or str(rings) in twins:
            continue
        twins.add(str(rings))
        if key not in have:
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": "vermont",
                                                            "private": not california.mostly_public(big, on_public)},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
    if not count:
        whole(PARCELS, 300000, "parcels of 10 acres or more")
    print(f"vermont: {count} parcels of about 10 acres or more in the area")


# ---- Places
def listed(url, fields, where):
    """montana.everything() for the recreation sites: that layer gives several sites one record number, so they cannot be asked for
    by number. One area holds a few hundred at most, so one answer holds them all, checked against the service's own count."""
    box = dict(where=where, geometry=areas.BOX_TEXT, geometryType="esriGeometryEnvelope", inSR=4326)
    d = montana.ask(url, outFields=fields, outSR=4326, returnGeometry="true", geometryPrecision=6, **box)
    count = montana.ask(url, returnCountOnly="true", **box).get("count")
    if d.get("exceededTransferLimit") or count != len(d["features"]):
        raise SystemExit(f"{url} counts {count} records but sent {len(d['features'])}")
    return d["features"]


def access(add):
    """Boat access and trailheads, for fetch_access.py."""
    for f in montana.everything(FISHING, "AccessName,WaterBody,AccessType,RampType,Dock,SummerPortolet", batch=200, geometryPrecision=6):
        a, at = f["attributes"], spot(f)
        ramp, shore = words(a["RampType"]), a["AccessType"] == "Shore Fishing"
        boat = "" if shore else {"Steps": "Hand carry only, down steps", "None": "Boat access, no ramp listed", "": "Boat access"}.get(ramp, f"Boat ramp ({ramp.lower()})")
        if boat and a["Dock"] == "Yes":
            boat += ", dock"
        name = name_of(a["AccessName"]) or name_of(a["WaterBody"])
        if at and name:
            add(at, name + ("" if "access" in name.lower() else " Access Area"), "siteInfo" if shore else "siteBoat",
                "Vermont Fish and Wildlife access area. " + ("Listed for fishing from the shore. " if shore else "") + "Rules, water levels and closures change: check before you go.",
                boat=boat, on=words(a["WaterBody"]), toilets="portable, in summer" if a["SummerPortolet"] == "Yes" else "")
    had = []
    kinds = {"Trailhead": ("siteTrailhead", ""), "Boat Launch": ("siteBoat", "Boat launch"), "Cartop Boat Launch": ("siteBoat", "Hand carry only")}
    for f in listed(SITES, "Name,SType,Access", "SType IN ('Trailhead','Boat Launch','Cartop Boat Launch') AND Name IS NOT NULL"):
        a, at, name = f["attributes"], spot(f), name_of(f["attributes"]["Name"])
        icon, boat = kinds[a["SType"]]
        if not at or not name or any(k == (name.lower(), icon) and abs(x - at[0]) < 0.004 and abs(y - at[1]) < 0.003 for k, x, y in had):             # many are listed two or three times
            continue
        had.append(((name.lower(), icon), *at))
        add(at, name, icon, "Vermont Agency of Natural Resources site. Check seasons and closures before you go.", boat=boat,
            season={"Seasonal": "Open part of the year, dates not listed", "Winter": "Winter only"}.get(a["Access"], ""))
