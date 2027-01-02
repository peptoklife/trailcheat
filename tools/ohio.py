"""Ohio's own sources, used by the fetch tools for areas marked "OH" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

ODNR below is the Ohio Department of Natural Resources. Its map server: https://gis.ohiodnr.gov/arcgis/rest/services/ ,
its hosted layers: https://services5.arcgis.com/ajRlmtxbNBjZggOT/arcgis/rest/services/ .

- State land: ODNR, DNR_Land/FeatureServer/0 (hosted), renewed every two weeks. Terms: "general information only", "not intended for
  resale"; ODNR "reserves the publication rights", and "if these data are used in the compilation of other data sets or maps for
  distribution or publication, this source must be referenced"; no warranty. So: always credit ODNR, with the date the data was fetched.
- Federal land, park districts, towns, counties and the Muskingum Watershed Conservancy District: PAD-US 4.1, "Fee Managers", U.S. Geological Survey.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  Terms: "in the public domain"; no warranty.
- Land open to hunting: the state land layer says it for every piece.
- Boat ramps and river access: ODNR, Facility_Guide_And_Stream_Access/FeatureServer/0 (hosted), renewed daily. Terms: "as is", no warranty, no liability.
- Parcels: State of Ohio (OGRIP), Ohio Statewide Parcels Public View, gathered from the 88 counties.
  https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/OhioStatewidePacels_full_view/FeatureServer/0
  Terms: "available for public use at the user's own risk and provided for informational purposes only"; "as is".
  Shape and record number of parcels of 10 acres or more, nothing else. The layer also holds addresses and lot numbers: never ask for them.

Rules read in the Ohio Administrative Code on 26 Dec 2026 (codes.ohio.gov, chapter 1501:3-4):
- 1501:3-4-12, in force since 28 Aug 2026: in the state forests' all-purpose vehicle (APV) areas motorcycles, all-purpose vehicles and utility vehicles may be
  ridden, registered, none wider than 62 inches. Registered snowmobiles: only the Maumee area and the marked Mohican trails.
- 1501:3-4-15: "unless otherwise posted", Pike, Perry and Richland Furnace are closed "beginning on the second Monday morning in December and ending on the first
  Friday morning in April". Maumee does not close.
  The forest's own page (ohiodnr.gov, Perry State Forest, read 27 Dec 2026) closed its area on December 7, 2026, a week before the rule's day, and opens it on April 2, 2027.
- Perry State Forest's all-purpose vehicle trails are drawn from OpenStreetMap (first_trails() below), where they are marked for ATVs and motorcycles, 62 inches wide at most, as in the rule.
  USGS has the same lines without a word on who may ride, and they would show as hiking trails. Closed on the map from December 1 to April 6: the days that are closed in any year.
- 1501:3-4-04: in state forests vehicles, bicycles, snowmobiles and horses stay on roads and trails marked for them.

Left out on purpose:
- ODNR's three trail lists (with the state forests' all-purpose vehicle trails), wildlife area roads and parking, its deer rules by county and its points of
  interest: no terms are stated on them. So Ohio has no hunting units here.
- Trail records ODNR marks closed, planned, internal or taken out, and those whose source is given as OpenStreetMap, Strava or Trailforks (not ODNR's own
  to give; OpenStreetMap is asked directly).
- "4x4 recommended" on Mohican, Dean and Blue Rock horse and bicycle trails: against the rules above, so it is not shown.
- Land where the state holds only an easement, preserves of other owners marked "POA" (see PRESERVES), trails and trailheads of all preserves so marked, offices and fish hatcheries.
- American Electric Power's land (PAD-US has over 100,000 acres as open): it is private, much of it has been sold, and its rules were not confirmed.
  Pieces ODNR itself lists as open to hunters are in the hunting layer, not shaded as public.
- ODNR's Statewide Trails layer (249 lines) and its Federal Lands layer: old or copied from the agencies; USGS and PAD-US are used.
- Points ODNR gathered from other bodies (POI_NonDNR), and roads of type "APV" or "Service Road" in wildlife areas: who may use them is not said.
- The gis2 copy of the hunting service: its title says 2019-2020.
- Private riding parks: no open data found. BLM: no land or routes here.
"""
import re

import areas
import blm_public
import montana

HOSTED = "https://services5.arcgis.com/ajRlmtxbNBjZggOT/arcgis/rest/services/"
STATE = HOSTED + "DNR_Land/FeatureServer/0"
BOATS = HOSTED + "Facility_Guide_And_Stream_Access/FeatureServer/0"
PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
PARCELS = "https://services2.arcgis.com/MlJ0G8iWUyC7jAmu/arcgis/rest/services/OhioStatewidePacels_full_view/FeatureServer/0"
PARCEL_WHERE = "Shape__Area>=435600"      # square feet on the ground (checked against the shapes): 10 acres


def words(v):
    return " ".join(str(v or "").split())


def tidy(v):
    """ "Ale'S Run" -> "Ale's Run" """
    return re.sub(r"(?<=\w)(['’])S\b", r"\1s", words(v))


def whole(url, least, where="1=1"):
    """Stops when a list has shrunk to nothing like its size of 26 Dec 2026, so that "nothing here" can be believed."""
    if (montana.ask(url, where=where, returnCountOnly="true").get("count") or 0) < least:
        raise SystemExit(f"{url} does not hold its whole list: ask again")


# ---- Land
OFFICE = {"Headquarters", "Forestry Office", "Office", "District Office", "Fish Hatchery", "Other", "Nursery"}
KIND = {"Division of Parks and Watercraft": (1, "State park"), "Division of Forestry": (1, "State forest"), "Division of Wildlife": (2, "State wildlife area")}


# ODNR marks 55 pieces "POA" and does not say what that means. Nearly all are nature preserves, many of them known to need a written permit
# (rule 1501:17-1-03), so for preserves it is read as "ask first"; the one state park among them, Nelson-Kennedy Ledges, is open.
PRESERVES = "Division of Natural Areas and Preserves"


def state_kind(a):
    """(rank, kind, name) of a piece of state land, or None. Hunting areas on other owners' land are only in hunt_areas()."""
    use, own, name = words(a["PROP_TYPE"]), words(a["OWN_TYPE"]), words(a["LANDS_NAME"])
    if use in OFFICE or use == "Hunting Area" or "asement" in own:
        return None
    permit = a["SHOW"] == "POA" and a["DIV_CODE_desc"] == PRESERVES
    if permit and own != "Own":
        return None
    rank, kind = KIND.get(words(a["DIV_CODE_desc"]), (3, "State land"))
    if kind == "State forest":
        kind = "State land"                           # the name says forest; js/map.js colors "State land", not "State forest"
    elif kind == "State park" and "State Park" not in name or kind == "State wildlife area" and not re.search("Wildlife|Refuge", name):
        kind = "State land"
    return rank, kind, name + (" (ask ODNR first: a permit may be needed)" if permit else "")


FEDERAL = {"USFS": "National forest", "NPS": "National Park Service land", "FWS": "National wildlife refuge", "DOD": "Military land",
           "USACE": "Army Corps of Engineers land", "OTHF": "Other federal land"}
NOT_PARK = re.compile(r"golf|country club|cemeter|school|athletic|stadium|ball ?(field|park)|soccer|softball|swim|pool|fairground|retention|basin|marina|\bgc\b|landfill|airport|library|sewer|water treatment", re.I)


def padus_kind(a):
    who, name, sort = words(a["Mang_Name"]), words(a["Unit_Nm"]), words(a["Mang_Type"])
    name = "" if name == "Land" else name      # a city's piece with no name of its own
    if "Muskingum Watershed" in words(a["Loc_Mang"]):
        return 5, "Local government land", name + " (Muskingum Watershed Conservancy District)"
    if who in FEDERAL:
        rank = 4 if who == "USACE" else 0             # the state runs parks and wildlife areas on Corps lakes: the state's record goes first
        name = {"Us Army Joint Sys Mfg CtrLima": "Joint Systems Manufacturing Center, Lima", "Wayne Purchase Unit": "Wayne National Forest"}.get(name, name)
        return rank, FEDERAL[who], name + (" (no public access)" if a["Pub_Access"] == "XA" and who != "DOD" else "")
    if sort in ("LOC", "DIST") and a["Pub_Access"] == "OA" and (a["GIS_Acres"] or 0) >= 10 and not NOT_PARK.search(name):
        return 6, "Local government land", "" if re.match("unknown|vacant|park$", name, re.I) else name
    return None


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("ohio.land needs shapely")
    import fetch_land
    whole(STATE, 850)
    whole(PADUS, 6000, "State_Nm='OH'")
    found, thin = [], dict(maxAllowableOffset=0.0003, geometryPrecision=5)

    def take(f, sort):
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found.extend((sort, q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)

    for f in montana.everything(STATE, "PROP_TYPE,OWN_TYPE,LANDS_NAME,DIV_CODE_desc,SHOW", **thin):
        a = f["attributes"]
        sort = state_kind(a)
        if sort:
            take(f, sort)
        else:
            key = f"ODNR {words(a['PROP_TYPE'])}, {words(a['OWN_TYPE'])}"
            seen[key] = seen.get(key, 0) + 1
    for f in montana.everything(PADUS, "Unit_Nm,Loc_Mang,Mang_Name,Mang_Type,Pub_Access,GIS_Acres", "State_Nm='OH' AND Mang_Type<>'STAT' AND Mang_Type<>'PVT'", 20, **thin):
        sort = padus_kind(f["attributes"])
        if sort:
            take(f, sort)
        else:
            key = f"PAD-US {f['attributes']['Mang_Name']}"
            seen[key] = seen.get(key, 0) + 1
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
    print(f"Ohio: {len(found)} pieces of public land, {cut} cut where another list already had the ground")


# ---- Trails
PERRY = (-82.30, 39.70, -82.05, 39.82)
PERRY_NOTE = "Closed December 1 - April 6; only vehicles 62 inches wide or less"


def first_trails(add, done):
    """The riding trails of Perry State Forest, before USGS's copies, which do not say that they are for riding."""
    import build_routes
    import fetch_roads
    w, s, e, n = areas.BOX
    if w >= PERRY[2] or e <= PERRY[0] or s >= PERRY[3] or n <= PERRY[1]:
        return
    count = 0
    for el in fetch_roads.overpass('[out:json][timeout:180];way["highway"~"^(path|footway|bridleway)$"]["access"!~"^(private|no)$"]' + f"({s},{w},{n},{e});out tags geom;"):
        tags, line = el.get("tags", {}), [(p["lon"], p["lat"]) for p in el.get("geometry", [])]
        if len(line) < 2 or not (PERRY[0] < line[0][0] < PERRY[2] and PERRY[1] < line[0][1] < PERRY[3]) or not tags.get("atv") == tags.get("motorcycle") == "designated":
            continue
        letter = re.match(r"Trail ([A-Z])\s*-\s*(\w+)$", tags.get("name", ""))
        add([line], "Perry State Forest " + (f"Trail {letter[1]} ({letter[2].title()})" if letter else "riding trail"), "OpenStreetMap", True, use="ATV trail" if build_routes.no_utv(tags) else "UTV trail", note=PERRY_NOTE,
            by="OpenStreetMap volunteers. Season and width: Ohio’s rules for state forests")
        count += 1
    if not count and w <= -82.2 <= e:
        raise SystemExit("no riding trail of Perry State Forest in OpenStreetMap: look at first_trails() in ohio.py")
    done()
    print("Perry State Forest riding trails:", count)


# ---- Hunting


def hunt_areas(feature):
    """State land, the national forest and lands others open to hunters by agreement, as ODNR lists them."""
    out = []
    whole(STATE, 850)
    for a, g in blm_public.shapes(STATE, "LANDS_NAME,PROP_TYPE,OWN_TYPE,HUNTING_STATUS", "HUNTING_STATUS IN ('OPEN','RESTRICTED') AND SHOW<>'POA'"):
        name = words(a["LANDS_NAME"])
        notes = []
        if a["PROP_TYPE"] == "Hunting Area" and a["OWN_TYPE"] == "Agreement" and not re.search("National Forest|Lake Hunt Area|Dam Hunt Area", name):
            notes.append("by agreement with its owner")            # who owns it is not in the record
        if a["HUNTING_STATUS"] == "RESTRICTED":
            notes.append("hunting restricted: see its own map and rules")
        name += f" ({'; '.join(notes)})" if notes else ""
        out.append(feature({"kind": "access", "name": name}, g))
    return out


# ---- Places
def access(add):
    """Boat ramps and river access, for fetch_access.py."""
    had = []

    def once(at, name, icon, *rest, near=0.0025, **more):       # one badge for points of one name and kind within about 200 m
        if not any(n == (name, icon) and abs(x - at[0]) < near and abs(y - at[1]) < near * 0.8 for n, x, y in had):
            had.append(((name, icon), *at))
            add(at, name, icon, *rest, **more)

    whole(BOATS, 1800)
    limit = {"Electric Only": "electric motors only", "No Motors": "boats without motors only"}
    for f in montana.everything(BOATS, "SiteName,Facility_Type,Public_,AdminType,Waterbody,Horsepower,SeasonOpen,UserFee,HandLaunchOnly,Comments",
                                "Status='Active' AND Facility_Type IN ('Boat Launch','Dock and Launch','Paddling Access','Stream Access')", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        ramp = a["Facility_Type"] in ("Boat Launch", "Dock and Launch")
        if "x" not in g or a["AdminType"] == "Club" or a["Public_"] == "No" or ramp and a["Public_"] != "Yes" or re.search("non-?public|private|proposed", a["Comments"] or "", re.I):
            continue
        water, power = words(a["Waterbody"]), words(a["Horsepower"]).rstrip("*").strip()
        boat = ("Hand launch only" if a["HandLaunchOnly"] == "Yes" else "Boat ramp") if ramp else "For canoes and kayaks"
        if ramp and power in limit:
            boat += ", " + limit[power]
        elif ramp and re.fullmatch(r"\d+ HP", power):
            boat += f", {power[:-3]} horsepower at most"
        season = words(a["SeasonOpen"])
        once([g["x"], g["y"]], tidy(a["SiteName"]) or (water + " access" if water else "River access"), "siteBoat",
             "Ohio Department of Natural Resources list. Water levels, fees and closures change: check before you go.",
             boat=boat, on=water, fee="Fee charged" if a["UserFee"] == "Yes" else "",
             season="" if season in ("", "All Year") else re.sub(r"\s*(-|to )\s*", " to ", re.sub(r"(?<=[a-z])(?=\d)", " ", season)))


# ---- Parcels
def lots(have, on_public, added):
    """The whole state from one layer, the way utah.lots does it: shape and record number only, 10 acres or more."""
    import fetch_lots
    count, twins = 0, set()
    for ft in montana.everything(PARCELS, "OBJECTID", PARCEL_WHERE, 200, geometryPrecision=6):
        count += 1
        key = ("ohio", "", str(ft["attributes"]["OBJECTID"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if not rings or str(rings) in twins:          # one shape is at times listed under several numbers
            continue
        twins.add(str(rings))
        if key not in have:
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": "ohio",
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
    if not count and areas.AREAS[areas.AREA]["states"][0] == "OH":      # a square that is mainly Ohio has thousands: an empty answer is a fault
        raise SystemExit("Ohio's parcel service sent nothing for this square: ask again")
    if not count:
        whole(PARCELS, 5000000)
    print(f"ohio: {count} parcels of 10 acres or more in the area")
