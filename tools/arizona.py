"""Arizona's own sources, used by the fetch tools for an area marked "AZ" in areas.py. Checked 26 Dec 2026.

- Who manages the land: BLM Arizona, Surface Management Agency (kept with the State Land Department). Terms: access constraint
  "None. These data are considered public domain"; "as is", neither a legal document nor a survey; good for 1:24,000 and smaller.
  Private land is in it, so a tap can say so. It has no names.
- State land there is nearly all State Trust land, which is not public land: the state asks for a recreation permit
  (State Parks, azstateparks.com/trails-on-state-trust-land). An off-highway vehicle decal lets its holder cross trust land under
  the permit's rules, and nothing more (Arizona Revised Statutes 28-1177). Licensed hunters and anglers in season need no permit, and some
  pieces are closed (State Land Department's questions and answers). So the name says "permit needed", and js/map.js adds the rest on a tap.
- Names for that land: national park units, wildlife refuges and reservations from the national outlines in new_mexico.py; BLM's monuments
  and conservation areas from MONUMENTS (BLM, "as is"); national forests from the Forest Service's own outlines.
- City and county parks (27 Dec 2026): the land records call several of them private (Camelback, the Phoenix Sonoran Preserve, the McDowell Sonoran Preserve). Phoenix: "Parks Boundaries",
  phoenixopendata.com, Creative Commons Attribution, credit "City of Phoenix". Maricopa and Pinal County's regional parks and the rest: USGS Protected Areas Database (california.PADUS, public
  domain), outlines of 2005 for many, so Scottsdale's newer preserve land still says private. Only private and local land is relabelled: federal, state and tribal records stay.
  Scottsdale's own "Preserve Boundary" layer states no terms, Maricopa County's is for its own use only: not used.
- Trails: Arizona State Parks & Trails, "TRAZ - TRails of AriZona", last changed 16 Dec 2026, updated twice a year. Terms:
  "as is", check with each trail's manager; commercial use must cite Arizona State Parks & Trails as the original provider, and
  changes must be put down to whoever made them. The user also agrees to hold the agency harmless: see NO_STATE_TRAILS. Credit: "Arizona State Parks & Trails, changed" (thinned and sorted here).
- Parcels: Navajo County only, its Parcels layer. Terms: Creative Commons Attribution 4.0, for general reference only. Credit:
  "Navajo County, CC BY 4.0, changed". Shape and record number of parcels of 10 acres or more, nothing else: the layer has
  owner names and addresses, never ask for them.
- BLM routes and recreation sites: blm_public.py with "AZ" (some 21,900 road pieces and 3,500 trail pieces in the state). They are
  uneven: none at all north of Kingman or around Yuma. A missing route is not listed, which does not mean closed.

Left out on purpose:
- Everything from the Arizona Game and Fish Department: hunting units, wildlife areas, hunt areas, boat ramps, docks. Its terms of use
  forbid batch downloads and copies of its layers without a written agreement, and name the unit boundaries as its own property.
  Its older "Game Management Units" item shows only a no-warranty text, but the same data is meant, and so are the copies others
  have posted. So Arizona has no hunting layer until the department agrees in writing.
- Boat ramps: no other state list with terms was found. BLM's sites and OpenStreetMap give some.
- TRAZ records marked for motor vehicles. On 26 Dec 2026, 7,045 of 7,118 were copies of the Forest Service's motor vehicle use map,
  which the site asks directly. The other 73 are mostly roads, a club's route along roads, and a river; few say which vehicles.
- TRAZ records of city paths and sidewalks, paved or unnamed ways in the town boxes, canals, ski runs and ski trails, river trips, and those copied from OpenStreetMap
  (asked directly), a hiking website or Game and Fish.
- Trailheads and parks from State Parks (TrailAccess, 2014; ArizonaRecreationSitesPoints, 2023): no terms stated.
- Parcels of the other counties. Yavapai: for non-commercial use by named groups. Pima: "not intended for use as a service within
  another public-facing application". Maricopa: written permission needed. Coconino and Cochise publish theirs "as is" and do not
  say whether they may be reused: ask them. The rest: no county service with terms found.
- BLM's off-highway vehicle areas (BLM_AZ_TMAP, layer 2): whole areas open, limited or closed, not routes; no layer for them yet.
- Snowmobile trails: no state list found. Of the Forest Service's 60 snow trails only those its record opens to snowmobiles are drawn
  (new_mexico.SNOW_WHERE): most are ski trails. Two with "snowmobile" in the name are marked "no" there (Sunrise): left out, ask the forest.
"""
import re

import areas
import blm_public
import montana

LAND = "https://gis.blm.gov/azarcgis/rest/services/lands/BLM_AZ_SMA/FeatureServer/0"
MONUMENTS = "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_NLCS_NM_NCA_poly/MapServer/1"
TRAILS = "https://services2.arcgis.com/gdcQ6sUWKP8qwBmV/arcgis/rest/services/TRAZ_Trails_of_Arizona/FeatureServer/0"
PHOENIX = "https://maps.phoenix.gov/pub/rest/services/Public/ParksOpenData/MapServer/10"
NAVAJO = "https://services.arcgis.com/cghC2lEIpJ2TRrs5/arcgis/rest/services/Parcels/FeatureServer/0"

LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "PVT": "Private land", "ST": "State land", "STL": "State land",
             "STP": "State park", "STW": "State wildlife area", "LG": "Local government land", "BIA": "Tribal land",
             "NPS": "National Park Service land", "BOR": "Bureau of Reclamation land", "USFWS": "National wildlife refuge",
             "USACE": "Army Corps of Engineers land", "DOD": "Military land", "USA": "Military land", "USAF": "Military land",
             "USMC": "Military land", "USN": "Military land", "FAA": "Other federal land", "OTHFE": "Other federal land"}
# "UND" (not determined) and "BOP" (prisons) are left out and counted
TRUST = "Arizona state land, mostly State Trust land (permit needed)"      # js/map.js knows this name and says more on a tap. The records do not tell trust land from the little other state land

# The Bureau of Indian Affairs' short names -> what the tribe is called
TRIBE = {"Navajo": "Navajo Nation", "Hopi": "Hopi Tribe", "Havasupai": "Havasupai Tribe", "Hualapai": "Hualapai Tribe",
         "Big Sandy (Truxton Canyon)": "Hualapai Tribe (Big Sandy)", "Kaibab": "Kaibab Band of Paiute Indians", "Camp Verde": "Yavapai-Apache Nation",
         "Yavapai": "Yavapai-Prescott Indian Tribe", "Tonto Apache": "Tonto Apache Tribe", "Fort Apache": "White Mountain Apache Tribe",
         "San Carlos": "San Carlos Apache Tribe", "Fort McDowell": "Fort McDowell Yavapai Nation", "Salt River": "Salt River Pima-Maricopa Indian Community",
         "Gila River": "Gila River Indian Community", "Maricopa (Ak-Chin)": "Ak-Chin Indian Community", "Tohono O'odham": "Tohono O'odham Nation",
         "San Xavier": "Tohono O'odham Nation (San Xavier)", "Gila Bend": "Tohono O'odham Nation (Gila Bend)", "Pascua Yaqui": "Pascua Yaqui Tribe",
         "Colorado River": "Colorado River Indian Tribes", "Fort Mojave": "Fort Mojave Indian Tribe", "Fort Yuma (Quechan)": "Quechan Tribe (Fort Yuma)",
         "Cocopah": "Cocopah Indian Tribe", "Chemehuevi": "Chemehuevi Indian Tribe", "Zuni": "Zuni Pueblo", "Fort Sill Arizona": "Fort Sill Apache Tribe"}

BY = "Arizona State Parks & Trails records"
CITY = re.compile(r"multi-?use path|shared[- ]use|side ?path|sidewalk|walking path|off-street|fitness|canal|urban|utility|"
                  r"crossing|steps|ski|snow|paddle", re.I)
NOT_WALKED = re.compile(r"\bski|raft|boat|paddle|disc golf|closed", re.I)
NOT_THEIRS = re.compile(r"openstreetmap|hikearizona|hiketravel|game and fish", re.I)
PAVED = re.compile(r"hard|paved$|asphalt|concrete", re.I)
MONTHS = montana.MONTHS


def monument(name):
    name = " ".join((name or "").replace(" - ", "-").split())
    kind = "National Conservation Area" if re.search(r"Riparian|Las Cienegas|Red Rock|Sloan|Black Rock", name) else "National Monument"
    return name if re.search(r"National (Monument|Conservation Area)$", name) else (name + " " + kind if name else "")


def names_for(who):
    """The outlines that name one manager's land, as fetch_land.forest_name() wants them. Asked for only when the area holds such land."""
    import new_mexico
    if who == "BLM":
        return new_mexico.outlines(MONUMENTS, "NCA_NAME", clean=monument)
    if who == "BIA":
        return new_mexico.outlines(new_mexico.TRIBES, "LARNAME", clean=lambda v: TRIBE.get(new_mexico.words(v), ""))
    return new_mexico.names_for(who) if who in ("NPS", "USFWS") else []


def land(out, seen):
    import colorado
    import fetch_land
    names, had = {}, 0
    for f in montana.everything(LAND, "LAND_MNGR,LAND_OWNER,GIS_ACRES", maxAllowableOffset=0.0003, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        who = a["LAND_MNGR"] or a["LAND_OWNER"]          # a few private pieces have an owner's kind and no manager
        kind = LAND_KIND.get(who)
        if not kind or not rings or who == "LG" and (a["GIS_ACRES"] or 0) < 10:
            seen[who] = seen.get(who, 0) + 1
            continue
        if who not in names:
            names[who] = names_for(who)
        for poly in fetch_land.clip(rings, areas.BOX):
            had += 1
            name = TRUST if who in ("ST", "STL") else fetch_land.forest_name(poly, names[who]) if names[who] else ""
            for name, piece in (colorado.by_forest(poly) if who == "USFS" else [(name, poly)]):
                out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": piece}})
    if not had:
        raise SystemExit("BLM Arizona sent no land records: they cover the state, so ask again")
    parks(out)


NOT_A_PARK = ("Golf Course", "Stadium", "Event Space", "Cemetery", "Museum", "Mixed Use", "Educational", "Undeveloped Site", "Other")
USUAL = {"South Mountain": "South Mountain Park", "Echo Canyon Camelback Mountain": "Camelback Mountain and Echo Canyon", "Stoney Mountain": "Stoney Mountain", "Papago Park I": "Papago Park",
         "Buckeye Hills Regioutstanding Natural Areal Park": "Buckeye Hills Regional Park", "Mcdowell Sonoran Preserve": "McDowell Sonoran Preserve"}
OTHER_PARKS = ("State_Nm='AZ' AND Mang_Type IN ('LOC','DIST') AND Pub_Access IN ('OA','RA') AND GIS_Acres>=100 AND (Unit_Nm LIKE '%Regional Park' OR Unit_Nm LIKE 'Buckeye Hills Reg%' OR "
               "Unit_Nm LIKE 'M%onoran Preserve' OR Unit_Nm='Thunderbird Park' OR Unit_Nm='Sunrise Mountain Preserve')")


def parks(out):
    """City and county parks get their name, and lose "Private land" where the land records have it wrong."""
    import california
    from shapely.geometry import Polygon, mapping, shape
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    got = {}

    def add(name, f):
        rings = [Polygon(r).buffer(0) for r in (f.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        whole = Polygon()                        # one ring inside another is a hole: the symmetric difference of one record's rings keeps it out
        for ring in sorted(rings, key=lambda r: -r.area):
            whole = whole.symmetric_difference(ring)
        got.setdefault(name, []).append(whole.buffer(0))
    for f in montana.everything(PHOENIX, "PROPERTY_NAME,PROPERTY_TYPE,PARK_TYPE,PARK_ACRES", maxAllowableOffset=0.00015, geometryPrecision=6):
        a = f["attributes"]
        if a["PROPERTY_TYPE"] != "Non-Park" and a["PARK_TYPE"] not in NOT_A_PARK and (a["PARK_ACRES"] or 0) >= 10 and a["PROPERTY_NAME"]:
            name = " ".join(a["PROPERTY_NAME"].split())
            add(USUAL.get(name, name) + " (City of Phoenix)", f)
    first = set(got)
    for f in montana.everything(california.PADUS, "Unit_Nm,Mang_Type,Mang_Name,Loc_Mang", OTHER_PARKS, 10, maxAllowableOffset=0.0001, geometryPrecision=6):
        a = f["attributes"]
        who = "City of Scottsdale" if "onoran" in a["Unit_Nm"] else a["Loc_Mang"] if (a["Loc_Mang"] or "").startswith(("City of", "Town of")) else "county park" if a["Mang_Type"] == "DIST" else ""
        if a["Loc_Mang"] != "City of Phoenix" and a["Unit_Nm"] != "Regional Park":
            add(USUAL.get(a["Unit_Nm"], a["Unit_Nm"]) + (f" ({who})" if who else ""), f)
    if not got:
        return
    box = Polygon([(areas.BOX[0], areas.BOX[1]), (areas.BOX[2], areas.BOX[1]), (areas.BOX[2], areas.BOX[3]), (areas.BOX[0], areas.BOX[3])])
    whole = {}
    for name, records in got.items():
        g = unary_union(records).intersection(box)          # one park can have several records, and they can overlap
        if not g.is_empty:
            whole[name] = g
    land = [(f, shape(f["geometry"]).buffer(0)) for f in out]
    kept = [(f, g) for f, g in land if f["properties"]["kind"] not in ("Private land", "Local government land")]
    tree, taken = STRtree([g for _, g in kept]), Polygon()
    ready = []
    for name in sorted(whole, key=lambda n: (n not in first, whole[n].area)):      # Phoenix's own outline before the national one, a small park before the big one around it
        g = whole[name].difference(taken)
        near = [kept[i][1] for i in tree.query(g)]
        g = (g.difference(unary_union(near)) if near else g).buffer(-0.00002, join_style="mitre").buffer(0.00002, join_style="mitre")       # no slivers along a border
        if g.area > 1e-6:                                                    # about 2.5 acres
            ready.append((name, g))
            taken = taken.union(g)

    def pieces(g):
        return [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 2e-8]

    def put(kind, name, p):
        rings = [[[round(x, 5), round(y, 5)] for x, y in r] for r in mapping(p)["coordinates"]]
        out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": rings}})
    for f, g in land:
        if f["properties"]["kind"] in ("Private land", "Local government land") and g.intersection(taken).area > 1e-8:
            out.remove(f)
            for p in pieces(g.difference(taken)):
                put(f["properties"]["kind"], f["properties"]["name"], p)
    for name, g in ready:
        for p in pieces(g):
            put("Local government land", name, p)
    print("city and county parks:", ", ".join(name for name, _ in ready))


def blm_words(p):
    """BLM Arizona's and New Mexico's words for a limit, in the form blm_public.limits() reads. All that stood in the records on 26 Dec 2026
    (tools/arizona.py was written from the full list); words not known here stay as they are, so a tap still says them."""
    text = " ".join((p.get("OHV_DSGNTN_LIM_EXPLAIN") or "").split())
    p, low = dict(p, OHV_DSGNTN_LIM_EXPLAIN=text), text.lower()

    def say(words="", **more):
        p.update(more, OHV_DSGNTN_LIM_EXPLAIN=words)

    # only a closing date by itself, or with its reason: anything more in the words must not be lost, so then they stay whole
    m = re.fullmatch(r"(?:closed to motorized use|closed) (\w+) (\d+)(?:st|nd|rd|th)? *- *(\w+) (\d+)(?:st|nd|rd|th)?\.?(?: closed to address the [^.;]*\.?)?", text, re.I)
    opened = re.fullmatch(r"open (\w+) (\d+) *- *(\w+) (\d+)", text, re.I)
    if m and m[1].title() in MONTHS and m[3].title() in MONTHS:
        say(f"closed from {m[1]} {m[2]} - {m[3]} {m[4]}")
    elif opened and opened[1].title() in MONTHS and opened[3].title() in MONTHS:
        a, b, c, d = opened.groups()
        say(f"limited to {MONTHS.index(a.title()) + 1}/{b} - {MONTHS.index(c.title()) + 1}/{d}")
    elif "not in effect" in low:
        say("May be closed for part of the year; no such closure was in effect when this was listed", PLAN_SEASON_RSTRCT_CODE="NO", OHV_ROUTE_DSGNTN_LIM="")
    elif low.startswith("adaptive management- day use"):
        say("Day use only, no overnight camping")
    elif low == "high ground clearance vehicles":
        say(PLAN_ALLOW_MODE_TRNSPRT="TECH_HI_CLEAR_VEH_ONLY")
    elif low == "modified 4-wheel drive vehicles only":
        say("Modified four-wheel-drive vehicles only", OBSRVE_ROUTE_USE_CLASS="")      # what BLM saw there (single track) is not what it allows
    elif low == "street legal vehicles":
        say(PLAN_ALLOW_MODE_TRNSPRT="STRT_LGL_VEH")
    elif low.startswith(("close during drought", "closed during drought")):
        say("Closed in drought (Palmer Drought Severity Index), for wildlife water" if "palmer" in low else "Closed in drought when Game and Fish advises it")
    elif low.startswith("close during the summer"):
        say("Closed in summer and in severe winter drought")
    elif "landfill" in low:
        say("Open only during the landfill's hours")
    elif low == "atv or smaller vehicle only":
        say(PLAN_ALLOW_MODE_TRNSPRT="MTC_ATV_ONLY")
    elif low == "atv only":                       # whether a motorcycle may go is not said: the words stay, so "What are you driving?" does not call it open
        say("ATVs only", PLAN_ALLOW_MODE_TRNSPRT="MTC_ATV_ONLY")
    elif low in ("motorcycle only", "limited to motorcycles"):
        say("single track")
    elif low == "vehicles 24in or less":
        say("24 inch", PLAN_ALLOW_MODE_TRNSPRT="MTC_ONLY")
    elif low in ("equestrian only", "non motorized trail"):
        say(PLAN_OHV_ROUTE_DSGNTN="Closed")
    elif low == "unknown":
        say()
    return p


def season(text):
    """The record's season as a note. It does not say whether "05/01-10/31" is when a trail is open or closed: repeat it, do not guess."""
    text = " ".join((text or "").split())
    m = re.fullmatch(r"(\d\d)/(\d\d)-(\d\d)/(\d\d)", text)
    if m and all(1 <= int(m[i]) <= 12 for i in (1, 3)):
        a, b, c, d = map(int, m.groups())
        return f"State record: lists a season, {MONTHS[a - 1]} {b} to {MONTHS[c - 1]} {d}. Ask the land manager"
    if text == "Heat Closures":
        return "State record: closed at times in extreme heat"
    if text.startswith("Road access from north"):
        return "State record: road access from the north is open May 16 to November 30"
    return "" if text in ("", "N", "<Null>") else "State record: limited to part of the year, ask the land manager"


# The terms of the state's trail records (read again January 1, 2027) end with "the user agrees to indemnify and hold harmless Arizona State Parks & Trails".
# That is the owner's decision, so new squares do without them: USGS, BLM and OpenStreetMap only. The Arizona squares made before still have them.
NO_STATE_TRAILS = {"gilabend", "kanabcreek", "winslow"}


def trails(add, parts, done):
    """BLM's routes first, then the state's trails for people on foot, bicycles and horses: what an earlier source has is not added again."""
    blm_public.add_trails("AZ", add, parts)
    done()
    if areas.AREA in NO_STATE_TRAILS:
        print("Arizona trail records: not used here, see NO_STATE_TRAILS")
        return
    left, count = {}, 0
    for f in montana.everything(TRAILS, "TrailName,Type,PrimeUse,Surface,Seasonal,Source,Manager", "Motorized='N' AND Status='Verified'", 200, geometryPrecision=6):
        a, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        kind, use = (a["Type"] or "").strip(), (a["PrimeUse"] or "").strip()
        why = "no line" if not paths else "city path or snow" if CITY.search(kind) else "not a trail to walk" if NOT_WALKED.search(use) else \
            "another source's" if NOT_THEIRS.search((a["Source"] or "") + " " + (a["Manager"] or "")) else ""
        name = " ".join((a["TrailName"] or "").split())
        name = "" if name.lower() in blm_public.NO_NAME else name.title().replace("'S", "'s") if name.isupper() and " " in name else name
        paved, town = PAVED.match((a["Surface"] or "").strip()), areas.in_metro(paths[0][0]) if paths else False      # needs the town boxes in areas.TOWNS
        if not why and (town or kind == "Path"):
            why = "paved, in town" if paved else "" if name or not town else "no name, in town"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        count += 1
        add(paths, name, "Arizona State Parks", False, note=season(a["Seasonal"]), by=BY)
    print(f"Arizona trail records: {count}; left out: {left or 'none'}")


def lots(have, on_public, added):
    """Navajo County's parcels of 10 acres or more: shape and record number only."""
    import california
    count, twins = 0, set()
    for ft in montana.everything(NAVAJO, "OBJECTID", "Acreage>=10", 200, geometryPrecision=6):
        count += 1
        key = ("navajo", "", str(ft["attributes"]["OBJECTID"]))
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        if not rings or str(rings) in twins or key in have:
            continue
        twins.add(str(rings))
        big = max(rings, key=len)
        added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                        "private": not california.mostly_public(big, on_public)},
                      "geometry": {"type": "Polygon", "coordinates": rings}}
    if not count and (montana.ask(NAVAJO, where="Acreage>=10", returnCountOnly="true").get("count") or 0) < 10000:
        raise SystemExit("Navajo County's parcels did not come: ask again")
    print(f"arizona, Navajo County: {count} parcels of 10 acres or more in the area" if count else "arizona: no parcels here (Navajo County only)")


def hunt_units(feature):
    print("Arizona: no hunting units, Game and Fish does not allow copies of them")
    return []


def hunt_areas(feature):
    return []


def access(add):
    """No state list of boat ramps or trailheads may be used: BLM's sites, the Forest Service and OpenStreetMap are asked elsewhere."""
    print("Arizona: no state list of boat ramps or trailheads that may be used")
