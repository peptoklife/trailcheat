"""North Carolina's own sources, used by the fetch tools for areas marked "NC" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land, two lists laid over each other so that the best record wins:
  1. PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of North Carolina: national forest land of October 2024, park
     service, refuges, military land, the Eastern Cherokee land, state forests, coastal reserves, lakes, town and county parks.
     https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
     Terms: "in the public domain"; no warranty. It overlaps itself and does not say where land is private.
  2. Game lands, Wildlife Resources Commission (WRC), "detail" for the land and "general" for the hunting layer, changed 22 Dec 2026.
     https://services1.arcgis.com/YfqBAUM5nWR3yhGP/arcgis/rest/services/gamelands_detail/FeatureServer/22 and gamelands_general/FeatureServer/21
     Terms: "for free and unrestricted use"; no warranty; boundaries "may be approximate and should not be used for regulatory purposes".
- State trails: Division of Parks and Recreation, December 2023, the sections it lists as designated or constructed.
  https://services6.arcgis.com/nRIB86xC7kq6wavB/arcgis/rest/services/State_Trails/FeatureServer/1
  Terms: name the source in what is made from it; no liability. A designated section "must be protected from motor vehicles".
- Boating access areas and public fishing areas: WRC, changed 2 Dec and 20 Nov 2026. Terms: "for free and unrestricted use"; no warranty.
  https://services1.arcgis.com/YfqBAUM5nWR3yhGP/arcgis/rest/services/ NCWRC_Boating_Access_Areas_view and NCWRC_Public_Fishing_Areas_view
- Hunting: the state has no numbered units. Deer seasons go by zone, and zones are lists of counties, so counties are drawn, each with its
  zone. Zones: WRC, "Hunting and Trapping Season Dates for July 1, 2026, through June 30, 2027"
  (https://www.ncwildlife.gov/regulations/2026-2027-season-dates-glance/download), read 26 Dec 2026: read it again each summer.
  County shapes: Census Bureau's TIGERweb (a U.S. government work, no terms on the service page).
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1
- Parcels: NC OneMap, all 100 counties (fetched from 10 acres, drawn from 20: build_layers.py). Terms (https://www.nconemap.gov/pages/terms): "at no charge", a "free and unrestricted use policy",
  no written release needed, no warranty; "Any sale of this data must not violate applicable state laws". This site sells nothing.
  https://services.nconemap.gov/secure/rest/services/NC1Map_Parcels/MapServer/1
  The layer holds owner names, addresses, values and parcel numbers: ask for the shape and the service's own record number, never for those.

Rule read on 26 Dec 2026, for whoever writes the notes on the map: on game lands motor vehicles may use only roads "opened for vehicular travel" and
trails posted for it, and vehicles not licensed for highway use are unlawful "except for designated areas on National Forests" (state code 15A NCAC 10D
.0102, as printed in a rule paper of the Commission, https://www.ncwildlife.gov/media/4603/download: check the code itself). Hence no motor trail here.

Left out on purpose:
- State park boundaries (Division of Parks and Recreation, NC_State_Parks_System) and the trails and roads of the game lands (WRC, GLtrails_roads):
  both state no terms. PAD-US has almost none of the state parks, so most are not shaded.
- Natural Heritage Program managed areas (the newer original of much of PAD-US here): its site asks users to accept terms and to state a purpose.
- State_Owned_Land_(Latest) of the Department of Natural and Cultural Resources: no description, no terms, nothing says it is meant for the public.
- In PAD-US: Registered Heritage Areas, Land and Water Fund projects, conservation and safe harbor agreements, mitigation and flood buyout
  lots, prisons, research farms, private and land trust preserves, city watersheds. Many are private or closed, so shading would mislead.
- Game lands on company land are not shaded as public land, only listed as hunting areas: hunting is by agreement, and that can end.
- State trail sections marked "Interim" (312 pieces, all East Coast Greenway) or "Planned", and paddle trails.
- Unnamed parking and camping points, blinds and shooting ranges on game lands.
- Paddle trails of the coastal plain (NC OneMap): no layer for them.
- Motor trails: no state riding area and no state list of motor trails was found. The public ones are the national forests' (motor vehicle use map).
- Snowmobile trails: no official list was found, so there is no snow() here.
"""
import re

import areas
import blm_public
import montana

PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
DPR = "https://services6.arcgis.com/nRIB86xC7kq6wavB/arcgis/rest/services/"
STATE_TRAILS = DPR + "State_Trails/FeatureServer/1"
WRC = "https://services1.arcgis.com/YfqBAUM5nWR3yhGP/arcgis/rest/services/"
GAME, GAME_WHOLE = WRC + "gamelands_detail/FeatureServer/22", WRC + "gamelands_general/FeatureServer/21"
BOATS, FISHING = WRC + "NCWRC_Boating_Access_Areas_view/FeatureServer/0", WRC + "NCWRC_Public_Fishing_Areas_view/FeatureServer/0"
PARCELS = "https://services.nconemap.gov/secure/rest/services/NC1Map_Parcels/MapServer/1"
COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"
THIN = dict(maxAllowableOffset=0.0002, geometryPrecision=5)


def words(v):
    return " ".join(re.sub(r"[\x00-\x1f]", " ", str(v or "")).split())


def title(v):
    """WRC writes names in capitals: "NC 11 BRIDGE" reads "NC 11 Bridge"."""
    v = words(v).title().replace("'S", "'s")
    v = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m.group(1).upper(), v)
    return re.sub(r"\b(Nc|Us|Sr|Wrc|Ii|Iii)\b", lambda m: m.group(0).upper(), v)


# ---- Land
CLOSED = re.compile(r"registered heritage|land and water|safe harbor|conservation agreement|easement|mitigation|buyout|watershed|submerged|"
                    r"correctional|prison|wastewater|landfill|treatment|airport|heliport|cemetery|school|well site|open space$", re.I)
STATE_PLACE = re.compile(r"state forest|coastal reserve|estuarine research reserve|plant conservation preserve", re.I)
LAKES = re.compile(r"\b(lake|reservoir)\b", re.I)


def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, own, name = a["Mang_Name"], a["Des_Tp"], a["Own_Type"], words(a["Unit_Nm"])
    if who == "USFS":
        return 0, "National forest", name if name.endswith("National Forest") else ""
    if CLOSED.search(name):
        return None
    if who == "NPS":
        return 1, "National Park Service land", name
    if who == "FWS":
        return (1, "National wildlife refuge", name) if use == "NWR" else (1, "US Fish and Wildlife Service land", name)
    if who == "TRIB":
        return 1, "Tribal land", name
    if who == "SPR" and own == "STAT":
        return 3, "State park" if name.endswith("State Park") else "State land", name
    if own == "STAT" and STATE_PLACE.search(name):
        return 2, "State land", name.replace("Dupont", "DuPont")
    if who == "DOD" or use == "MIL" and own == "FED":
        return 6, "Military land", name
    if own == "FED" and use in ("UNK", "SREC") and LAKES.search(name):         # Falls, Jordan and Kerr: the record does not name the agency
        return 7, "Other federal land", name
    if own in ("LOC", "DIST") and use in ("LP", "LREC", "LRMA", "LCA") and (a["GIS_Acres"] or 0) >= 10:
        return 8, "Local government land", name
    return None


def game_name(v):
    v = words(v).replace("Pisgah WRC", "Pisgah").replace("Dupont", "DuPont")
    return v if re.search(r"forest$", v, re.I) else v + " Game Land" if v else ""


def records():
    """(rank, date, kind, name, rings) from the two lists."""
    out, left = [], {}
    fields = "Unit_Nm,Mang_Name,Own_Type,Des_Tp,Src_Date,GIS_Acres"
    for f in montana.everything(PADUS, fields, "State_Nm='NC'", 20, **THIN):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            key = f"{a['Mang_Name']} {a['Des_Tp']} {a['Own_Type']}"
            left[key] = left.get(key, 0) + 1
            continue
        out.append((sort[0], a["Src_Date"] or "", sort[1], sort[2], (f.get("geometry") or {}).get("rings") or []))
    for f in montana.everything(GAME, "GML_HAB,GML_STATUS", "GML_STATUS IN ('OWN','STATE','LOCGOV')", 20, **THIN):
        a = f["attributes"]
        out.append((4, "", "State wildlife area", game_name(a["GML_HAB"]), (f.get("geometry") or {}).get("rings") or []))
    return out, left


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("north_carolina.land needs shapely")
    import fetch_land
    found = []
    got, left = records()
    for k, n in left.items():
        seen[k] = seen.get(k, 0) + n
    for rank, date, kind, name, rings in got:
        for poly in fetch_land.clip(rings, areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found += [(rank, date, kind, name, q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8]
    if not found:
        raise SystemExit("no public land of North Carolina at all in this area: ask again")
    found.sort(key=lambda t: t[1], reverse=True)              # the newest first,
    found.sort(key=lambda t: t[0])                            # inside each rank
    shapes = [t[4] for t in found]
    tree, cut = STRtree(shapes), 0
    for i, (_, _, kind, name, p) in enumerate(found):
        over = [shapes[j] for j in tree.query(p, predicate="intersects") if j < i]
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
    print(f"North Carolina: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Trails and roads
WATER = ("Dan River State Trail", "French Broad River Trail", "Haw River ST", "Roanoke River", "Yadkin River Trail")      # for boats
NUMBER = re.compile(r"TRP?\s?-?\d+\w?")                      # a forest's record number, not a name


def trails(add, parts, done):
    """The state's records, after USGS: whatever an earlier source has is not added again. None of them is a motor trail."""
    left = {}
    for f in montana.everything(STATE_TRAILS, "SYSTEMNAME,TRAILNAME,OtherName,USE_", "TRAILSTAT IN ('Designated','Constructed')", 100,
                                geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        system, use = words(a["SYSTEMNAME"]), words(a["USE_"])
        if use == "Paddle" or system in WATER:
            left["for boats"] = left.get("for boats", 0) + 1
            continue
        name = next((n for n in (words(a["TRAILNAME"]), words(a["OtherName"])) if n and not NUMBER.fullmatch(n)), "") or system
        name = "Mountains-to-Sea Trail" if name.lower() in ("mountains to sea", "mountains to sea trail", "mst") else name
        for line in paths:
            if len(line) > 1:
                add([line], name, "North Carolina State Parks", by="North Carolina Division of Parks and Recreation, state trails, 2023")
    done()
    print("North Carolina trail records left out:", left or "none")


# ---- Property lines
def lots(have, on_public, added):
    """Shape and record number only. The record number changes when the state loads a county again: refetch an area whole."""
    import fetch_lots
    count, twins = 0, set()
    for ft in montana.everything(PARCELS, "objectid", "gisacres>=10", 200, geometryPrecision=6):
        count += 1
        key = ("north carolina", "", str(ft["attributes"]["objectid"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if not rings or str(rings) in twins:                  # one shape listed under several numbers
            continue
        twins.add(str(rings))
        if key not in have:
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
    if not count:
        raise SystemExit("NC OneMap sent no parcels at all: ask again")
    print(f"north carolina: {count} parcels of 10 acres or more in the area")


# ---- Hunting
ZONES = {     # deer zones, 2026-2027 season
    "Northeastern": "Bertie Camden Chowan Currituck Edgecombe Franklin Gates Greene Halifax Hertford Johnston Martin Nash Northampton Pasquotank "
                    "Perquimans Pitt Vance Wake Warren Wayne Wilson",
    "Southeastern": "Beaufort Bladen Brunswick Carteret Columbus Craven Dare Duplin Harnett Hoke Hyde Jones Lenoir Moore New_Hanover Onslow Pamlico "
                    "Pender Richmond Robeson Scotland Tyrrell Washington Cumberland Sampson",
    "Central": "Alamance Anson Cabarrus Caswell Chatham Davidson Durham Granville Guilford Lee Mecklenburg Montgomery Orange Person Randolph "
               "Rockingham Rowan Stanly Union",
    "Northwestern": "Alexander Alleghany Ashe Catawba Cleveland Davie Gaston Iredell Lincoln Polk Rutherford Watauga Forsyth Stokes Surry Wilkes Yadkin",
    "Western": "Avery Burke Caldwell Madison Mitchell Yancey Buncombe Henderson McDowell Cherokee Clay Haywood Jackson Macon Swain Transylvania Graham"}
ZONE = {c.replace("_", " "): z for z, all_ in ZONES.items() for c in all_.split()}
CWD = "Cumberland Sampson Forsyth Stokes Surry Wilkes Yadkin".split()      # chronic wasting disease management area: seasons of its own


def hunt_units(feature):
    """The map's label is the name alone where there is no number: "Haywood County, Western deer zone"."""
    got = []
    for a, g in blm_public.shapes(COUNTIES, "BASENAME", "STATE='37'"):
        name = a["BASENAME"]
        zone = f"{ZONE[name]} deer zone" + (" (disease management area)" if name in CWD else "")
        got.append(feature({"name": f"{name} County, {zone}"}, g))
    if not got:
        raise SystemExit("no North Carolina county touches this area, though it is marked NC")
    return got


def hunt_areas(feature):
    """Game lands, national forest ones and company land included: hunting there is by the state's game land rules."""
    return [feature({"kind": "access", "name": game_name(a["GML_HAB"])}, g) for a, g in blm_public.shapes(GAME_WHOLE, "GML_HAB")]


# ---- Water access
def access(add):
    """For fetch_access.py. A place the state lists as not its own (NON-NCWRC) is left out of the fishing areas."""
    def status(a):
        return "Closed for now on the state's list" if words(a["Site_Status"]).upper().startswith("CLOSED") else ""

    for f in montana.everything(BOATS, "BAA_Name,Water_Access,Site_Status,Launch_Lane_No,Non_Motorized_Access,Motorboats_Restricted,Restroom", "1=1", 200,
                                geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" not in g:
            continue
        lanes = a["Launch_Lane_No"] or 0
        boat = f"Boat ramp{f', {lanes} lanes' if lanes > 1 else ''}" if lanes else "Hand carry only" if a["Non_Motorized_Access"] else "Boat access"
        add([g["x"], g["y"]], title(a["BAA_Name"]) + " Boating Access", "siteBoat",
            "North Carolina Wildlife boating access area. Conditions and closures change: check before you go.",
            status=status(a), boat=boat + (", motorboats restricted" if a["Motorboats_Restricted"] else ""), on=title(a["Water_Access"]),
            toilets="yes" if a["Restroom"] else "")
    for f in montana.everything(FISHING, "PFA_Name,Water_Access,Site_Status,Portable_Boat_Access,Restroom", "Site_Status<>'NON-NCWRC'", 200,
                                geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" not in g:
            continue
        hand = a["Portable_Boat_Access"]
        add([g["x"], g["y"]], title(a["PFA_Name"]) + " Public Fishing Area", "siteBoat" if hand else "siteInfo",
            "North Carolina Wildlife public fishing area. Conditions and closures change: check before you go.",
            status=status(a), boat="Hand carry only" if hand else "", on=title(a["Water_Access"]), toilets="yes" if a["Restroom"] else "")
