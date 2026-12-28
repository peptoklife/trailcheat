"""Maryland's own sources, used by the fetch tools for areas marked "MD" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

"iMAP terms" below are the words Maryland's open data catalog (MD iMAP) puts on its sets: "as is", no warranty, no liability; "can be
freely distributed as long as the metadata entry is not modified or deleted"; anything derived "must acknowledge the State of Maryland".
The old address geodata.md.gov showed a maintenance page on that day; mdgeodata.md.gov is the one that works.

- State land: DNR Owned Lands (Department of Natural Resources, DNR), MD iMAP.
  https://mdgeodata.md.gov/imap/rest/services/Environment/MD_ProtectedLands/FeatureServer/0
  iMAP terms. The same layer holds easements on private ground: only "DNR Owned Property" is used.
- Town and county parks: Local Protected Lands, Department of Planning, MD iMAP, layer 5 of the same service. iMAP terms.
  Only land a local government owns outright, that the record calls open to the public, 10 acres or more.
- Federal and military land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey. Terms: "in the public domain", no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
- Parcels: Maryland Parcel Boundaries, Department of Planning and State Department of Assessments and Taxation, MD iMAP. iMAP terms.
  https://mdgeodata.md.gov/imap/rest/services/PlanningCadastre/MD_ParcelBoundaries/MapServer/0
  Only the shape and the service's own record number are asked for. The layer also has owners' mailing addresses, account numbers and
  lot numbers: never ask for them.
- Hunting: Maryland has no numbered units. Its 2026-27 deer seasons go by Region A and Region B, whose line runs through Washington
  County. No public layer of that line was found, so counties are drawn and named with their region (REGION_A below). Region wording:
  https://www.eregulations.com/maryland/hunting/deer-seasons-bag-limits (updated 30 Sep 2026).
  County lines: US Census Bureau, TIGERweb, a work of the US government.
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1

Left out on purpose:
- DNR's Maryland Trail Atlas (trails, snowmobile and off-road vehicle trails, parking): it says "public domain", but its page also speaks of "accepting" terms,
  and accepting terms is for the owner of the site to decide.
- DNR's list of water access sites: no terms are stated.
- Wolf Den Run State Park's trails (more than 50 miles, the largest ORV system in the state): not in the atlas; DNR gives only picture maps.
- Backbone Mountain/Burkholder, Piney Mountain and Snaggy Mountain ORV trails: open by DNR's page, but the atlas has no line marked as
  one (only their snowmobile trails). OpenStreetMap or USGS may draw the roads; nothing here says they are open to ORVs.
- The atlas's motor marks elsewhere (Chicamuxen, Myrtle Grove, Indian Springs, Patapsco, one piece of Green Ridge Trail): those places are
  not on DNR's list of designated ORV trails. The two roads for disabled hunters in Garrett State Forest: by permit only.
- "Social trails" (unofficial paths, some 3,200 records), planned and unspecified ones, water trails.
- DNR's service roads: "not all road information and locations have been verified", "for planning purposes only". Only the ORV trails among
  them are used.
- Margraff Plantation snowmobile trail: open on DNR's page, but no line in the atlas is marked for snowmobiles there.
- iMAP's Federal Lands: names Jennings Randolph Lake as the Park Service's (it is the Army Corps of Engineers'); PAD-US is right.
- iMAP's Recreational Uses (hunting, off-highway vehicles and more): areas people drew at workshops for planning, not places that are open.
- The Department of Transportation's trail plan: paved paths, and planned ones among them.
- Easements, land trusts' and other private land. Private ORV map of Garrett County: a web map with no terms.
- Wildlife areas' roads and gates, and a public list of hunting tracts: not found as an open layer.
"""
import re

import areas
import blm_public
import montana

IMAP = "https://mdgeodata.md.gov/imap/rest/services/"
STATE, LOCAL = IMAP + "Environment/MD_ProtectedLands/FeatureServer/0", IMAP + "Environment/MD_ProtectedLands/FeatureServer/5"
PARCELS, PARCEL_WHERE = IMAP + "PlanningCadastre/MD_ParcelBoundaries/MapServer/0", "POLYACRES>=10"
PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"
COUNTIES = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1"


def words(v):
    return " ".join(str(v or "").split())


# ---- Land
KIND = {"SF": ("State land", "State Forest"), "SFD": ("State land", "State Forest"), "SFN": ("State land", ""), "CFL": ("State land", ""),
        "SP": ("State park", "State Park"), "SP-B": ("State park", ""), "WMA": ("State wildlife area", "Wildlife Management Area"),
        "NRMA": ("State land", "Natural Resources Management Area"), "NEA": ("State land", "Natural Environment Area"),
        "FMA": ("State land", "Fisheries Management Area"), "FMA-PFA": ("State land", "Public Fishing Area"), "HCF": ("State land", "Heritage Conservation Fund site"),
        "RT": ("State land", "Rail Trail"), "UNDESIGNATED": ("State land", "")}      # not here: fire towers and marine police docks
SHORT = r"\b(SF|SP|WMA|NRMA|NEA|FMA PFA|FMA|PFA|HCF|RT)\b.*$"


def state_name(name, desig):
    if desig == "CFL":
        return "Chesapeake Forest Lands (some tracts are leased to hunting clubs)"
    if desig == "UNDESIGNATED":
        return ""
    long = KIND[desig][1]
    name = re.sub(r"\bSB$", "State Battlefield", words(name)) if desig == "SP-B" else re.sub(SHORT, "", words(name)).strip(" -")
    name = name.title().replace("'S", "'s").replace(" Of ", " of ").replace(" The ", " the ") if name.isupper() else name
    name = {"St Marys River": "St. Mary's River", "Dans Mountain": "Dan's Mountain", "Potomac": "Potomac-Garrett", "Garrett": "Potomac-Garrett", "Pocomoke": "Pocomoke River"}.get(name, name) \
        if desig in ("SF", "SP", "WMA") else name
    return name if not long or long.lower() in name.lower() or name.endswith(" Forest") else f"{name} {long}"


FEDERAL = {"NPS": "National Park Service land", "FWS": "National wildlife refuge", "USACE": "Army Corps of Engineers land", "DOD": "Military land",
           "BLM": "BLM land"}
CLUB = re.compile(r"\bgolf\b|\bcountry club\b|\bschool\b|\blandfill\b|\bcemetery\b", re.I)


def land(out, seen):
    """State, federal and local public land. Where lists overlap the first wins, so nothing is shaded twice."""
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("maryland.land needs shapely")
    import fetch_land
    found, thin = [], dict(maxAllowableOffset=0.0003, geometryPrecision=5)

    def skip(why):
        seen[why] = seen.get(why, 0) + 1

    def take(f, *sort):
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            found.extend((sort, q) for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)

    for f in montana.everything(STATE, "DNRType,DNRName,DESIG,LandIntere", **thin):
        a = f["attributes"]
        desig = words(a["DESIG"])
        if a["DNRType"] != "DNR Owned Property" or a["LandIntere"] != "OWN" or desig not in KIND:
            skip(f"{words(a['DNRType'])}, {desig}")
            continue
        take(f, 1, KIND[desig][0], state_name(a["DNRName"], desig))
    for f in montana.everything(PADUS, "Mang_Name,Unit_Nm,GIS_Acres,Pub_Access", "State_Nm='MD' AND Mang_Type='FED' AND GIS_Acres>=10", 20, **thin):
        a = f["attributes"]
        kind, name = FEDERAL.get(a["Mang_Name"]), words(a["Unit_Nm"])
        if not kind:
            skip("federal, " + name)
            continue
        if a["Mang_Name"] == "BLM":
            name = "Lower Potomac River tract" if name.startswith("Lower Potomac") else name
        name += " (closed to the public)" if a["Pub_Access"] == "XA" and a["Mang_Name"] != "DOD" else ""
        take(f, 0 if a["Mang_Name"] != "USACE" else 2, kind, name)        # DNR runs a part of Jennings Randolph: its own record stands there
    for f in montana.everything(LOCAL, "Loc_Nm,GIS_Acres", "Category='Fee' AND Own_Type='LOC' AND Access IN ('OA','Open Access') AND GIS_Acres>=10", 100, **thin):
        name = words(f["attributes"]["Loc_Nm"])
        if CLUB.search(name):
            skip("town or county, golf, school, landfill or cemetery")
            continue
        take(f, 3, "Local government land", name.title() if name.isupper() else name)
    if "DC" in areas.STATES:        # Washington: the same national list; its circles and street corners (under 2 acres) are left out
        for f in montana.everything(PADUS, "Mang_Name,Unit_Nm,GIS_Acres,Pub_Access", "State_Nm='DC' AND Mang_Name IN ('NPS','DOD','CITY') AND GIS_Acres>=2", 20, **thin):
            a = f["attributes"]
            kind, name = FEDERAL.get(a["Mang_Name"], "Local government land"), words(a["Unit_Nm"])
            take(f, 0 if a["Mang_Name"] != "CITY" else 3, kind, name + (" (closed to the public)" if a["Pub_Access"] == "XA" and a["Mang_Name"] != "DOD" else ""))
    if not found:
        print("Maryland: no public land in this area (the services' own counts say so too)")
        return
    found.sort(key=lambda t: t[0][0])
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
    print(f"Maryland: {len(found)} pieces of public land, {cut} cut where another list already had the ground")


# ---- Parcels
def lots(have, on_public, added):
    """For fetch_lots.py, called as utah.lots is: shape and record number only, 10 acres or more."""
    import fetch_lots
    west, south, east, north = areas.BOX
    count, twins = 0, set()
    for ft in montana.everything(PARCELS, "OBJECTID", PARCEL_WHERE, 200, geometryPrecision=6, maxAllowableOffset=0.00001):     # thinned to about a metre
        count += 1
        key = ("maryland", "", str(ft["attributes"]["OBJECTID"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        rings = [r for r in rings if max(p[0] for p in r) >= west and min(p[0] for p in r) <= east
                 and max(p[1] for p in r) >= south and min(p[1] for p in r) <= north]       # a parcel can have parts far away
        if not rings or str(rings) in twins:
            continue
        twins.add(str(rings))
        if key in have:
            continue
        big = max(rings, key=len)
        added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": "maryland",
                                                        "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                      "geometry": {"type": "Polygon", "coordinates": rings}}
    print(f"maryland: {count} parcels of 10 acres or more in the area")


# ---- Hunting
REGION_A = ("Garrett County", "Allegany County")


def hunt_units(feature):
    """Counties, named with their deer region: there is no number, so the label is the name alone."""
    got = []
    for a, g in blm_public.shapes(COUNTIES, "NAME", "STATE='24'"):
        region = "deer region A" if a["NAME"] in REGION_A else "deer region A in the west, B in the east" if a["NAME"] == "Washington County" else "deer region B"
        got.append(feature({"name": f"{a['NAME']} ({region})"}, g))
    if not got:
        raise SystemExit("no Maryland county touches this area, though it is marked MD")
    return got


def hunt_areas(feature):
    """Wildlife management areas and state forests. Not Chesapeake Forest Lands: some of its tracts are leased to hunting clubs."""
    return [feature({"kind": "access", "name": state_name(a["DNRName"], words(a["DESIG"]))}, g) for a, g in blm_public.shapes(
        STATE, "DNRName,DESIG", "DNRType='DNR Owned Property' AND LandIntere='OWN' AND DESIG IN ('WMA','SF','SFD')", 0.0001)]
