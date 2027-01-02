"""Tennessee's own sources, used by the fetch tools for areas marked "TN" in areas.py. Checked 26 Dec 2026.
Its land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Boat ramps and paddling access: Tennessee Wildlife Resources Agency (TWRA).
  https://services3.arcgis.com/PWXNAH2YKmZY7lBq/arcgis/rest/services/ then Boat_Launch_Sites (678), Paddling_Access_Sites (34), FeatureServer/0.
  Terms: "a public resource of general information", no warranty of accuracy or placement, not a legal description.
- Off-highway trails of the North Cumberland Wildlife Management Area: TWRA, same address, NorthCumberland_Trails (151 lines, 334 miles). TWRA's
  page offers them to riders for download (shapefile, KML, GPX, dated 14 Nov 2024): tn.gov/twra/gis-maps/north-cumberland-ohv-riding-area.html
  Terms: none stated on the service. The state's linking policy (tn.gov/web-policies/linking-policy.html, read in a search result on 27 Dec 2026, as
  tn.gov refuses programs): what is posted on tn.gov "may be copied so long as it is presented in a non-misleading way", without implying the
  state's endorsement, naming the agency and its web address. Agreed on 27 Dec 2026.
- Trails of Great Smoky Mountains National Park, both states: National Park Service, GRSM_TRAILS (550 pieces, GPS lines, closures edited 21 Dec 2026).
  https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/GRSM_TRAILS/FeatureServer/0
  Terms: public domain (irma.nps.gov/DataStore/Reference/Profile/2202813); no liability, not a legal document. Its closures are as of the day it is
  fetched: fetch again now and then.
- State forests: Division of Forestry, Tennessee State Forest Boundaries (16), edited Nov 2026.
  https://services.arcgis.com/lvPBAGXeSupVUvx2/arcgis/rest/services/Tennessee_State_Forest_Boundaries/FeatureServer/0
  Terms: for "planning, management, analysis, and public information purposes", "as is", not a legal survey.
- State parks: Tennessee State Parks (Department of Environment and Conservation), TN State Parks Boundaries (66), edited Aug 2026.
  https://services5.arcgis.com/bPacKTm9cauMXVfn/arcgis/rest/services/TN_State_Parks_Boundaries/FeatureServer/0
  Terms, on its item page (read 28 Dec 2026): compiled by its staff, may change, no claim that it is right or complete, not a survey, not legally
  binding. Nothing against reuse. Added because PAD-US lacks Savage Gulf and most of Fiery Gizzard. It has fields with names, phones and addresses
  of park staff: only ever ask for PARK_NAME.
- Federal land and wildlife areas (as TWRA gave them in 2016 and 2017), city and county land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Tennessee. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0

Rules read on 26 Dec 2026, for whoever writes the notes on the map:
- North Cumberland Wildlife Management Area: since 1 July 2026 at least one adult in each vehicle needs its own riding permit, sold by TWRA; so do
  Jeeps and trucks on the trails. 25 mph. Fluorescent orange in the deer and elk gun and muzzleloader seasons. Signs at the trailheads
  show which kinds of vehicle a trail allows. Trails are marked apart from the access roads.
- Other wildlife areas: only where that area's own page allows riding, with a hunting or fishing license and area permit, or the High
  Impact Habitat Conservation Permit.
- State forests: each has its own public use map. Bledsoe's was cut back on 4 Sept 2026 to about 15.5 miles of roads open to motors.

Left out on purpose:
- TWRA's hunting lands, private pieces, wildlife area horse trails, campgrounds and deer units;
  the state natural areas, the state parks' trails, trailheads and campgrounds (Department of Environment and Conservation): their
  services state no terms. Ask both agencies. Park trails here are USGS's and OpenStreetMap's.
- Parcels (State of Tennessee, Tennessee_Property_Boundaries_Public_Use, 86 of 95 counties). Its page says "intended for public use" and "not
  intended for commercial use", but the layer's own text says "intended for use by state agencies with approved access": not a clear yes.
  It holds owner names, and has no acreage to pick the big parcels by. There is no lots() here.
- Off-highway roads in Natchez Trace State Forest (TDEC, Natchez_OHV_Roads): three lines of 2022, not checked against today's use map.
  No map layer of roads open to motors was found for any other state forest.
- Private and county riding parks (Windrock, Brimstone, Coalmont and others): no open map data found; their maps are their own.
- Boat ramps on private land: the list says one is only "currently being used by public". Fishing sites and marinas.
- The Statewide Recreation Areas layer: a compilation, with playing fields.
- Snowmobile trails: no official state list was found, so there is no snow() here.
"""
import datetime
import re

import areas
import blm_public
import montana

TWRA = "https://services3.arcgis.com/PWXNAH2YKmZY7lBq/arcgis/rest/services/"
SMOKIES = "https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/GRSM_TRAILS/FeatureServer/0"
RAMPS, PADDLING, NORTH_CUMBERLAND = (TWRA + n + "/FeatureServer/0" for n in ("Boat_Launch_Sites", "Paddling_Access_Sites", "NorthCumberland_Trails"))
FORESTS = "https://services.arcgis.com/lvPBAGXeSupVUvx2/arcgis/rest/services/Tennessee_State_Forest_Boundaries/FeatureServer/0"
PARKS = "https://services5.arcgis.com/bPacKTm9cauMXVfn/arcgis/rest/services/TN_State_Parks_Boundaries/FeatureServer/0"
PADUS = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0"


def words(v):
    return " ".join(re.sub(r"[\x00-\x1f]", " ", str(v or "")).split())


def counted(url, least):
    """An empty answer for a square is fine only while the service still holds its whole list."""
    n = montana.ask(url, where="1=1", returnCountOnly="true").get("count") or 0
    if n < least:
        raise SystemExit(f"{url} holds only {n} records, not {least} or more: ask again")


# ---- Land
def sort_of(a):
    """One PAD-US record -> (rank, kind on the map, name); the lowest rank wins where records overlap. None: left out."""
    who, use, name = a["Mang_Name"], a["Des_Tp"], words(a["Unit_Nm"])
    if who == "USFS" and use == "NF":
        return 0, "National forest", name if name.endswith("National Forest") else name.replace(" Other", "") if name.startswith("Land Between") else ""
    if who == "NPS":
        return 1, "National Park Service land", name
    if use == "NWR":
        return 1, "National wildlife refuge", name
    if a["Own_Name"] == "DOE" and who != "CITY":
        return 6, "Department of Energy land", ""
    if who == "USACE":
        return 7, "Army Corps of Engineers land", name
    if who == "TVA":
        return 7, "Other federal land", "Tennessee Valley Authority"
    if who == "TRIB":
        return 2, "Tribal land", ""
    if who in ("CITY", "CNTY", "REG", "UNKL", "JNT") and use != "SCA":
        return (8, "Local government land", "" if name.lower().startswith("unk") else name) if (a["GIS_Acres"] or 0) >= 10 else None
    if who == "DOD":
        return 9, "Military land", name
    if use == "SP":
        return None                     # from the state parks themselves: PAD-US lacks Savage Gulf and has old names
    if who == "SFW" and use in ("SCA", "SRMA"):
        # Tackett Creek: 45,000 acres that belong to somebody else, listed because the state manages the hunting there
        return 5, "State wildlife area", name.replace("Kyle's", "Kyles") + (" (private land the state manages)" if a["Own_Name"] == "PVT" else "")
    if a["Own_Type"] == "STAT" and "State Natural Area" in name:
        return 4, "State land", name.replace(" Designated", "")
    return None                         # state forests come from the state itself; land trusts and private parks are not public land


def land(out, seen):
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("tennessee.land needs shapely")
    import fetch_land
    found, thin = [], dict(maxAllowableOffset=0.0002, geometryPrecision=5)

    def shapes_of(f):
        for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
            p = Polygon(poly[0], poly[1:]).buffer(0)
            yield from (q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)

    def left(why):
        seen[why] = seen.get(why, 0) + 1

    counted(FORESTS, 14)
    for f in montana.everything(PADUS, "Unit_Nm,Mang_Name,Own_Name,Own_Type,Des_Tp,Agg_Src,GIS_Acres", "State_Nm='TN'", 20, **thin):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            left(f"PAD-US {a['Mang_Name']} {a['Des_Tp']}")
            continue
        new = 0 if "PADUS4" in (a["Agg_Src"] or "") else 1            # some refuges are in it twice: the newer shape first
        found += [(sort, new, q) for q in shapes_of(f)]
    for f in montana.everything(FORESTS, "StateForestName", batch=10, **thin):
        found += [((3, "State land", words(f["attributes"]["StateForestName"])), 0, q) for q in shapes_of(f)]
    counted(PARKS, 60)
    for f in montana.everything(PARKS, "PARK_NAME", batch=10, **thin):
        found += [((3, "State park", words(f["attributes"]["PARK_NAME"])), 0, q) for q in shapes_of(f)]
    if not found:
        raise SystemExit("no public land of Tennessee at all in this area: ask again")
    found.sort(key=lambda t: (t[0][0], t[1]))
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
    print(f"Tennessee: {len(found)} pieces, {cut} cut where a better record already had the ground")


# ---- Trails
# Closed on the park's page (nps.gov/grsm/planyourvisit/temproadclose.htm, 16 Dec 2026), and still open in its trail list
CLOSED_ON_PAGE = {"Spruce Mountain Trail": "Closed to hikers after Hurricane Helene, says the park's page of December 16, 2026."}


def first_trails(add, done):
    """The park's own trail lines, before USGS: names, who may use them, and what the park has closed."""
    counted(SMOKIES, 450)
    today = datetime.date.today()
    n = 0
    for f in montana.everything(SMOKIES, "TRAILNAME,TRLUSE,ACCESS,NOTES", "TRAILSTATUS='Existing'", 100, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        use, shut, said = words(a["TRLUSE"]), words(a["ACCESS"]), words(a["NOTES"])
        note = {"Hiker/Horse": "Park list: for hikers and horses", "Hiker": "Park list: for hikers, no horses"}.get(use, "")
        if words(a["TRAILNAME"]) in CLOSED_ON_PAGE:
            shut, said = "Closed", CLOSED_ON_PAGE[words(a["TRAILNAME"])]
        if shut in ("Closed", "Caution") and "icy" not in said:      # ice is gone before this map is read
            if "18 months" in said:        # the park's page of 16 Dec 2026 is newer than this line of its list
                said = "Closed since January 2025 for rehabilitation work. The park expects to open it again sometime in 2027."
            note = f"Park list, {today:%B} {today.day}, {today.year}: {'closed' if shut == 'Closed' else 'caution'}. {said}".strip()
        for line in paths:
            if len(line) > 1:
                n += 1
                add([line], words(a["TRAILNAME"]), "National Park Service", note=note, status="Closed" if shut == "Closed" and "icy" not in said else "")
    done()
    print("Great Smoky Mountains National Park's own lines here:", n)


CODE = re.compile(r"path|gr|(r|s|sw|swg)\d+", re.I)           # "SW30" and "GR" are the agency's own marks, not names


def trails(add, parts, done):
    """The state's North Cumberland riding trails, after USGS. The list names no vehicle but "ATV" and gives no season, so no kind ("use") is given:
    the map then says "for information only" and never lists a vehicle as allowed. "park" gives the tap the permit and the links (PARKS in js/map.js)."""
    counted(NORTH_CUMBERLAND, 120)
    kinds = {}
    for f in montana.everything(NORTH_CUMBERLAND, "TYPE,NUMBER,NAME,Difficulty,NC_Unit", "1=1", 100, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        kind, name, number, hard = words(a["TYPE"]), words(a["NAME"]), words(a["NUMBER"]), words(a["Difficulty"]).lower()
        kinds[kind] = kinds.get(kind, 0) + 1
        name = "" if CODE.fullmatch(name) else name.replace("RoadTrail", "Road Trail")
        unit = words(a["NC_Unit"]).replace(" Unit", "")
        name = f"{name} ({unit} {number})" if name and number else name or f"North Cumberland, {unit}"
        by = "Tennessee Wildlife Resources Agency, North Cumberland trails, November 14, 2024"
        by += {"ATV": ". The list calls it an ATV trail and names no other vehicle", "Access Road": ". The list calls it an access road",
               "Unmaintained": ". Listed as unmaintained: use extreme caution"}.get(kind, "")
        by += f". Rated {hard}" if hard in ("easy", "more difficult", "most difficult") else ""
        # js/ride.js counts a motor trail with a note it cannot read as closed: right for the hunters' roads, so only they get one.
        note = "Restricted: hunter access in season only" if kind.startswith("Restricted") else ""
        for line in paths:
            if len(line) > 1:
                add([line], name, "Tennessee", True, note=note, by=by, park="northcumberland")
    print("North Cumberland lines here:", kinds)
    done()


# ---- Boats
WINTER = re.compile(r"nov|oct|winter", re.I)


def access(add):
    """For fetch_access.py. OpenStreetMap's ramps and camps come after these; build_layers.py joins the doubles."""
    counted(RAMPS, 500)
    for f in montana.everything(RAMPS, "Name,Waterway,Owner,Manager,Ramps,Lanes,Launchable,AccessFee,Restrooms,OpenYearRound,ClosedMonths",
                                "Type='Boat Launch'", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" not in g or re.search("private", f"{a['Owner']} {a['Manager']}", re.I):
            continue
        size, months = re.search(r"\d+", a["Launchable"] or ""), words(a["ClosedMonths"])
        boat = "Boat ramp" if a["Ramps"] != 0 else "Water access"
        boat += f", boats up to {size[0]} ft" if size else ""
        season = f"Closed part of the year: {months}" if WINTER.search(months) else "Not open all year" if a["OpenYearRound"] == "No" else ""
        add([g["x"], g["y"]], words(a["Name"]), "siteBoat", "Tennessee Wildlife Resources Agency list. Water levels, fees and closures change: check before you go.",
            boat=boat, on=words(a["Waterway"]), fee="Use fee" if a["AccessFee"] == "Yes" else "", toilets="yes" if a["Restrooms"] == "Yes" else "", season=season)
    for f in montana.everything(PADDLING, "Name,Waterway,Owner,Manager,AccessFee,Restrooms", "1=1", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        if "x" in g and not re.search("private", f"{a['Owner']} {a['Manager']}", re.I):
            add([g["x"], g["y"]], words(a["Name"]), "siteBoat", "Tennessee Wildlife Resources Agency list of paddling access. Check before you go.",
                boat="For canoes and kayaks", on=words(a["Waterway"]), fee="Use fee" if a["AccessFee"] == "Yes" else "", toilets="yes" if a["Restrooms"] == "Yes" else "")
    # A badge for each of the two big riding areas with the permit and links to their own maps (PARKS in js/map.js).
    # Places: OpenStreetMap's points for the park's general store at the trail head and for the Royal Blue wildlife area.
    add([-84.33113, 36.08457], "Windrock Park", "siteOhv", "Private riding park. Its trails are not on this map: get the park's own map. Place from OpenStreetMap.", park="windrock")
    add([-84.29993, 36.42647], "North Cumberland Wildlife Management Area: Royal Blue", "siteOhv",
        "State riding area. This badge marks the area, not a trailhead.", park="northcumberland")
