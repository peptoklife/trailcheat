"""Colorado's own sources, used by the fetch tools for an area marked "CO" in areas.py. Checked 26 Dec 2026.

- Who manages the land: BLM Colorado, Surface Management Agency (updated daily). Terms: a "reasonably accurate depiction" for
  maps of 1:24,000 and smaller; cite BLM Colorado. Private land is in it, so a tap can say so. Forests are named from the Forest
  Service's own boundaries (by_forest).
- State trust land: MOST OF IT IS CLOSED to the public. Only properties leased by Colorado Parks and Wildlife (CPW) are open, usually
  from Sept 1 to the end of February, for hunting and fishing with a license: those are drawn as access areas, and a tap on any
  state trust land says so (js/map.js looks for "State Trust Land" at the end of a name).
- Access areas, big game management units (2026), state park trails and boat ramps: Colorado Parks and Wildlife, CPWAdminData, "for
  distributing Colorado state parks and wildlife GIS data for public distribution", edition of 5 Nov 2026. Terms: "as is", no
  warranty, no liability. Credit: "Colorado Parks and Wildlife". New units every February, new properties every August.
- Parcels: State of Colorado Public Parcels, Office of Information Technology. Terms: no warranty; the data may not be sold; free and
  commercial use allowed with this credit: "State of Colorado Public parcels were accessed on 26 December 2026 from
  https://gis.colorado.gov/public/rest/services/Address_and_Parcel". The layer has owner and address fields: NEVER ask for them. Only
  the shape and the record number are asked for, about 10 acres or more. 44 of 64 counties are in it; MISSING says which mountain
  and western ones are not.
- BLM routes and recreation sites: blm_public.py. BLM Colorado words its limits its own way: words() below puts them into the form
  blm_public.limits() reads.

Left out on purpose:
- COTREX, the state's trail explorer (trails, trailheads, snowmobile grooming and winter trailheads). CPW's file above holds a copy,
  but the terms of COTREX (trails.colorado.gov/terms, 25 Oct 2018) cover its "data and geographical locations" and forbid copying or
  publishing them without a written agreement, and using them "to create or augment any other data set". Ask CPW before using it.
  The trails come from the Forest Service, USGS, BLM and OpenStreetMap instead. So there is no list of snowmobile trailheads.
- CPW's walk-in access: private farm land opened to hunters for one season, nearly all on the plains. An old edition would send
  people onto land that is closed again.
- CPW's Boatable Waters and State Land Board maps: no terms stated, and the land board's copy is from 2019.
"""
import math
import hashlib
import re

import areas
import blm_public
import montana

LAND = "https://gis.blm.gov/coarcgis/rest/services/lands/BLM_Colorado_Surface_Management_Agency/MapServer/1"
CPW = "https://services5.arcgis.com/ttNGmDvKQA7oeDQ3/ArcGIS/rest/services/CPWAdminData/FeatureServer/"
FACILITIES, TRAILS, PROPERTIES, UNITS = CPW + "0", CPW + "2", CPW + "5", CPW + "6"
PARCELS = "https://gis.colorado.gov/public/rest/services/Address_and_Parcel/Colorado_Public_Parcels/FeatureServer/0"
MISSING = "Alamosa, Chaffee, Conejos, Costilla, Delta, Fremont, Jackson, Las Animas, Mineral and Montrose"      # and ten on the plains

FORESTS = []
LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "USFS_NG": "National forest", "USFS_LU": "National forest", "PRI": "Private land",
             "STA": "State land", "LOCAL": "Local government land", "BIA": "Tribal land", "NPS": "National Park Service land",
             "BOR": "Bureau of Reclamation land", "USFW": "US Fish and Wildlife Service land", "DOD": "Military land", "OTHER": "Other federal land"}
TRIBES = {"Southern Ute Tribe": "Southern Ute Indian Reservation", "Ute Mountain Ute Tribe": "Ute Mountain Ute Reservation"}
# Names that lead to somebody's home: the road stays, the name goes (CLAUDE.md: no home is ever labelled). Forest roads keep their number.
# "Stock Driveway" is a cattle trail, and a street called "Homestead Drive" or "Bob's Place" in a town is only a street: those stay.
HOME = re.compile(r"\bresidences?\b|\bsummer homes?\b|\b(rec|recreation)\.? ?cabins\b|^(trail cr(eek)?|sundog) homes?\b|\bdriveway to\b|driveway t0"
                  r"|^(?!private|long|stock)\S+ driveway$|^fye'?s place\b|^horse access to cabin$|^(1395|8500|9000) \D+ (drive|road)$|\bremoved\b.*\bprivate\b", re.I)
LIVE_IN = re.compile(r"^Tennyson Center for Children|^Camp Skyline Ranch|^Athens YMCA Camp|^Camp (Chattooga|Chatuga|Merrie-Woode|Cheerful|Christopher|George Forbes|Manatoc|Lawrence|To-Pe-Ne-Bee)$|^Hiram House Camp|^Valley Overlook at Camp Mueller")       # a place where people may live, listed as a clinic, and children's camps: not marked at all
YOUTH = {"shawnee": re.compile(r"^(Amantacha|Aonnetta|Brebeuf|Brebeuf Flats-tents|Camp Ondessonk|Chabnel|Chiwaenhwa|Daniel|Garnier|Goupil|Lakeside|Lalamont|Lalandale|Raganeau|Tekakwitha)$")}      # a children's camp (Camp Ondessonk) that OpenStreetMap lists unit by unit: not marked either
YOUTH["bigcypress"] = re.compile(r"^Outdoor Resorts of Chokoloskee$")      # trailer and RV parks, where people live, and a stretching studio listed as a clinic
YOUTH["everglades"] = re.compile(r"^(Captain Jax Trailer Resort|King's Kamp RV Park and Marina|Miami Everglades RV Resort|RV park|Stretch Zone)$")
# Family villages, private camps and land named for who sold it: the ground stays, the name goes. Kept as check sums (nameless()), because this file is public too
NAMELESS = {"bigcypress": ["2eac744140d3", "25ab47ae09e5", "c63337812354", "cd695a318eb2", "6247ca5783d6", "c0b213cac10c"],
            "everglades": ["2fd05f31385c", "1f9664f18856", "b06c7f9c5b52", "96044d9734b6", "cbfd29283936"]}
# An old mine named only for its owner ("Jesse Hooper Farm", "Will Hood"): the mine stays, the name does not.
MINE_WORD = re.compile(r"(mines?|pits?|quarr(y|ies)|prospects?|placers?|mills?|deposits?|veins?|banks?|plant|claims?|tunnel|shaft|cut|areas?|districts?|occurrence|clay|lot|mt|mountain|knob|creek|branch|hollow|gap|grove|run|lands?|lowlands|cove)\b|^(?!.*\b(property|farm|estate|place|home)\b).*\b(no|number)\b|^(unknown|not known)", re.I)
OWNED = re.compile(r"\b(property|farm|estate|place|home|homestead|ranch)\b(?!.*\b(mines?|pits?|quarry|prospects?)\b)", re.I)


def mine_name(name):
    return name if MINE_WORD.search(name) and not OWNED.search(name) else ""


def nameless(name):
    return hashlib.sha256(name.lower().encode()).hexdigest()[:12] in NAMELESS.get(areas.AREA, ())


def public_name(name):
    """The name to show for a road or place: "" when it would lead to a home."""
    if re.search(r"\bprivate drive\b", name, re.I) and not re.fullmatch(r"private drive", name, re.I):
        return "Private Drive"           # "too short, private drive", or with a house number: only the warning stays
    return "" if HOME.search(name) or nameless(name) else name


SPELLING = {"Sout Republican": "South Republican", "Picenance": "Piceance", "Resrvoir": "Reservoir", "Russel Lakes": "Russell Lakes",
            "National National": "National", "Aresenal": "Arsenal", "Arkasas": "Arkansas", "Arkansas headwaters": "Arkansas Headwaters",
            "Park&": "Park &", "Wildlfe": "Wildlife", "Wildlfie": "Wildlife", "Michican": "Michigan", "Long Mesa State": "Lone Mesa State",
            "Turks's": "Turks", "Turks’s": "Turks", "Cimmaron": "Cimarron", "Aubrury": "Aubrey"}
SHORT = ((r"\bSWA\b", "State Wildlife Area"), (r"\bSHA\b", "State Habitat Area"), (r"\bSTL\b", "State Trust Land"),
         (r"\bRA\b", "Recreation Area"), (r"\bNF\b", "National Forest"), (r"\bWWA\b", "Watchable Wildlife Area"))
WILDLIFE = re.compile(r"State Wildlife Area|State Habitat Area|Watchable Wildlife Area")
PARK = re.compile(r"State Park|State Recreation Area|Arkansas Headwaters Recreation Area|State Forest State Park")


def full(name):
    """The records' short forms in whole words: "Alma SWA" -> "Alma State Wildlife Area"."""
    name = " ".join((name or "").replace("'", "’").split()).strip(" ’")
    for wrong, right in SPELLING.items():
        name = name.replace(wrong, right)
    for short, long in SHORT:
        name = re.sub(short, long, name)
    return name


def manager(code, name, acres):
    """(kind on the map, name) for one land record, or (None, why it is left out)."""
    kind, name = LAND_KIND.get(code), full(name)
    if not kind:
        return None, code
    if code in ("STA", "LOCAL"):               # Parks and Wildlife's own places are listed under either
        if re.search(r"\b(Hunting|Fishing) Lease|\bEase?ment", name):      # a right to hunt or fish on somebody's land
            return None, "private land under a lease or easement"
        if WILDLIFE.search(name):
            return "State wildlife area", name
        if PARK.search(name):
            return "State park", name
        if "State Trust Land" in name:
            return "State land", name[:name.index("State Trust Land")] + "State Trust Land"
        if re.search(r"\b(SFU|SAA)\b", name):  # hatcheries and offices
            return "State land", ""
        if code == "STA":
            return "State land", "" if name else "Colorado State Trust Land"
        if (acres or 0) < 10:
            return None, "local government land under 10 acres"
        return kind, name
    if code == "NPS":
        name = re.split(r" - |Department of", name)[0]
    elif code == "USFW" and "Refuge" in name:
        kind = "National wildlife refuge"
    elif code == "USFW" and "Conservation Area" in name:      # mostly easements on private ranches: the record does not say which these are
        return None, "conservation area, owner not clear"
    elif code == "BIA":
        name = TRIBES.get(name, "")
    elif code == "DOD" and "Cemetery" in name:
        kind = "Other federal land"
    elif code == "OTHER":
        if not name or "Camp George West" in name or "Hunter Ed" in name:
            return None, "other, not named"
        if re.search(r"\b(DOE|AEC)\b|Rocky Flats|Renewable Energy", name):
            kind, name = "Department of Energy land", ""
    elif code == "USFS_NG" and "Grassland" not in name or code == "BLM" and "Monument" not in name or code in ("PRI", "BOR", "USFS_LU"):
        name = ""                              # most of these name the neighbor, not the land
    return kind, name


def by_forest(poly):
    """[(forest's name, polygon)]: a piece that lies in more than one forest is cut where they meet. Needs shapely."""
    import fetch_land
    from shapely import set_precision
    from shapely.geometry import mapping, shape
    if not FORESTS:
        FORESTS.extend((a["forestname"], shape(g).buffer(0)) for a, g in blm_public.shapes(fetch_land.FORESTS[:-len("/query?")], "forestname", thin=0.0005))
    whole, out = shape({"type": "Polygon", "coordinates": poly}).buffer(0), []
    rest = whole
    for name, forest in FORESTS:
        part = whole.intersection(forest)
        if part.area > 0.98 * whole.area:
            return [(name, poly)]
        if part.area > 0.01 * whole.area:
            out.append((name, part))
            rest = rest.difference(forest)
    if len(out) == 1 and rest.area < 0.2 * whole.area:        # the two records draw the forest's edge a little apart: one name
        return [(out[0][0], poly)]
    done = []
    for name, part in out + [("", rest)]:
        part = set_precision(part, 0.00001)
        for g in getattr(part, "geoms", [part]):
            if g.geom_type == "Polygon" and g.area > 1e-8:       # slivers under about 100 square metres
                near = name or (min(FORESTS, key=lambda f: f[1].distance(g))[0] if g.area < 2e-5 else "")      # a gap under about 50 acres: the nearest forest's
                done.append((near, [[list(p) for p in ring] for ring in mapping(g)["coordinates"]]))
    return done


def land(out, seen):
    import fetch_land
    for f in montana.everything(LAND, "adm_manage,adm_name,GIS_acres", maxAllowableOffset=0.0003, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        kind, name = manager(a["adm_manage"], a["adm_name"], a["GIS_acres"])
        if not kind or not rings:
            seen[name] = seen.get(name, 0) + 1
            continue
        plain = a["adm_manage"] == "USFS" and not re.search("National (Recreation Area|Monument)", name)
        for poly in fetch_land.clip(rings, areas.BOX):
            for name, piece in (by_forest(poly) if plain else [(name, poly)]):
                out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": piece}})


NOTHING = re.compile(r"limited to (designated|existing) routes( for motorized and mechanical vehicles\. open to foot and horse traffic)?|open to motorized|"
                     r"road and trail|crown ea|hardscrabble ea.*|collected 2018.*|current existing route|atv( area)?|motorcycle|mapping error.*", re.I)
SPAN = r"(\w+) (\d+) *(?:-|to|thru|through) *(\w+) (\d+)"


def words(text):
    """BLM Colorado's words for a limit, in the form blm_public.limits() reads. Bare dates are the closed ones: the same offices write
    "Closed December 1 - May 1" on the next route, and every bare range is a winter or mud season one. What cannot be read stays."""
    text = " ".join((text or "").split()).strip()
    if NOTHING.fullmatch(text.strip(" .")):                # says no more than that the route is on the list
        return ""
    if re.search(r"closed to motorized|administrative and authorized|rental cabin|limited non-m", text, re.I):
        return "authorized use only"
    text = re.sub(r"(\d+)/(\d+) *- *(\d+)/(\d+)", lambda m: f"{blm_public.MONTHS[int(m[1]) - 1]} {m[2]} - {blm_public.MONTHS[int(m[3]) - 1]} {m[4]}", text)
    if re.search("rifle season", text, re.I):              # a date range alone would drop the condition
        return text
    m = re.search(r"\bopen " + SPAN, re.sub(r"\b(to|for) open\b", "", text), re.I)
    months = {n[:3].lower(): i + 1 for i, n in enumerate(blm_public.MONTHS)}
    if m and "bike" not in text.lower() and m[1][:3].lower() in months and m[3][:3].lower() in months:
        return f"limited to {months[m[1][:3].lower()]}/{m[2]} - {months[m[3][:3].lower()]}/{m[4]}"
    m = re.fullmatch(r"(?:.*\bclosed |no motorized travel )?" + SPAN + r"[ .]*(; open to blm admin access)?", text, re.I)
    if m and m[1][:3].lower() in months and m[3][:3].lower() in months:
        kept = "class 1 ebikes only. " if "ebike" in text.lower() else ""
        return f"{kept}closed from {blm_public.MONTHS[months[m[1][:3].lower()] - 1]} {m[2]} - {blm_public.MONTHS[months[m[3][:3].lower()] - 1]} {m[4]}"
    if re.match("limited to motorcycles", text, re.I):
        return "single track"
    return text


def trails(add, parts, done):
    """BLM's routes first, then the trails in state parks and wildlife areas."""
    blm_public.add_trails("CO", add, parts)
    done()
    for f in montana.everything(TRAILS, "name,d_motorcyc,d_atv,d_ohv_gt_5,d_highway_,access", "d_hiking<>'No' OR d_motorcyc='Yes' OR d_atv='Yes'", 200, geometryPrecision=6):
        p, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        name = " ".join((p["name"] or "").split())
        name = "" if name.lower() in blm_public.NO_NAME else name
        bike, atv, wide = (p[k] == "Yes" for k in ("d_motorcyc", "d_atv", "d_ohv_gt_5"))
        use = "" if wide or not (bike or atv) else "ATV trail" if atv else blm_public.SINGLE
        when = (p["access"] or "").strip()
        m = re.fullmatch(r"(\d+)/(\d+) *- *(\d+)/(\d+)", when)
        note = blm_public.closed_outside(*map(int, m.groups())) if m else "" if when in ("", "Year Round") else \
            "Closed March 15 - July 31" if re.search(r"march 15.*july 31", when, re.I) else "Closed part of the year, dates not listed"
        if use == blm_public.SINGLE:
            note = "Motorcycles only" + (". " + note if note else "")
        add(paths, name, "Colorado Parks and Wildlife", bike or atv or wide, use=use, note="State record: " + note if note else "",
            by="Colorado Parks and Wildlife trail records" if bike or atv or wide else "")          # else the map takes a motor trail for one BLM lists


def snow(have, feature):
    """Snowmobile trails in state parks, where the Forest Service's own list does not already draw them."""
    there = [line for f in have for line in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])]
    out = []
    for f in montana.everything(TRAILS, "name,d_Snowmobi,PropName", "d_Snowmobi IN ('Groomed','Not Groomed')", 200, geometryPrecision=6):
        a = f["attributes"]
        name = " ".join((a["name"] or "Snowmobile trail").split()) + ", " + full(a["PropName"]) + (" (groomed)" if a["d_Snowmobi"] == "Groomed" else " (not groomed)")
        out += [feature({"name": name}, {"type": "LineString", "coordinates": line})
                for line in blm_public.new_lines((f.get("geometry") or {}).get("paths") or [], there)]
    return out


def lots(have, on_public, added):
    import california
    w, s, e, n = areas.BOX
    # Several counties leave the acres empty, so the shape's own area is asked for. The service measures it in square degrees.
    least = 40470 / (111132 * 111320 * math.cos(math.radians((s + n) / 2)))
    count, twins = 0, set()
    tiles = [f"{w + (e - w) * i / 8:.6f},{s + (n - s) * j / 8:.6f},{w + (e - w) * (i + 1) / 8:.6f},{s + (n - s) * (j + 1) / 8:.6f}" for i in range(8) for j in range(8)]
    asked = set()                              # the service gives up on a whole square of the Front Range at once: 64 pieces, up to 16 seconds each
    for ft in (f for part in tiles for f in montana.everything(PARCELS, "OBJECTID", f"Shape__Area>={least:.10f}", 200, part, geometryPrecision=6)):
        key = ("colorado", "", str(ft["attributes"]["OBJECTID"]))
        if key in asked:
            continue                           # it lies in two of the pieces
        asked.add(key)
        count += 1
        rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
        xs, ys = [p[0] for r in rings for p in r], [p[1] for r in rings for p in r]
        if not rings or str(rings) in twins or max(xs) < w or min(xs) > e or max(ys) < s or min(ys) > n:
            continue                           # one shape is listed several times where it has several owners
        twins.add(str(rings))
        if areas.in_metro(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)):
            continue                           # in town: schools, malls and strips of common ground, by the thousand around Denver
        if key in have:
            continue
        added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": "colorado",
                                                        "private": not california.mostly_public(max(rings, key=len), on_public)},
                      "geometry": {"type": "Polygon", "coordinates": rings}}
    if count < 100:
        # Bent, Otero and Las Animas counties share none: an empty square is right only when the service, with its whole list, counts none there
        whole = montana.ask(PARCELS, where="1=1", returnCountOnly="true").get("count") or 0
        here = montana.ask(PARCELS, where="1=1", geometry=areas.BOX_TEXT, geometryType="esriGeometryEnvelope", inSR=4326, returnCountOnly="true").get("count")
        if whole < 2500000 or here != 0:
            raise SystemExit("Colorado's parcels did not come: ask again")
    print(f"colorado: {count} parcels of about 10 acres or more in the area")


def hunt_units(feature):
    """The label on the map reads "<name> unit <number>": "Big game unit 36"."""
    got = [feature({"name": "Big game", "num": str(a["GMUID"])}, g) for a, g in blm_public.shapes(UNITS, "GMUID")]
    if not got:
        raise SystemExit("Colorado's game management units cover the state: ask again")
    return got


def hunt_areas(feature):
    out = []
    for a, g in blm_public.shapes(PROPERTIES, "PropName,PropType", "PropType IN ('STL','SWA','WWA','Other','Fishing Access','Hunting Access (Non-STL)')", 0.00005):
        name = re.sub(r" *[-(]* *Fishing (Easement|Lease)\)?", "", full(a["PropName"])).strip()
        if a["PropType"] == "STL":
            name += " (hunting and fishing only, usually Sept 1 to end of February, license required)"
        elif a["PropType"] == "Fishing Access":
            name += " (fishing access only)"
        elif WILDLIFE.search(name):
            name += " (hunting or fishing license or wildlife area pass required)"
        elif a["PropType"] == "Other":
            continue
        out.append(feature({"kind": "access", "name": name}, g))
    return out


def access(add):
    """Boat ramps at state parks and wildlife areas, for fetch_access.py."""
    for f in montana.everything(FACILITIES, "PROPNAME,FAC_NAME,d_TYPE_DET,COMMENTS", "d_FAC_TYPE IN ('Boat Ramp','Marina')", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry")
        if not g:
            continue
        where, own = full(a["PROPNAME"]), full(a["FAC_NAME"])
        said = " ".join(str(a[k] or "") for k in ("FAC_NAME", "d_TYPE_DET", "COMMENTS")).lower()
        kind = "Hand carry only" if "hand launch" in said else "No motors" if "non motor" in said else \
            "Boat ramp for low water" if "low water" in said else "Boat ramp for high water" if "high water" in said else "Boat ramp"
        own = "" if own.lower() in ("boat ramp", "state wildlife area", "") or "only" in own.lower() else own.title() if own.islower() else own
        add([g["x"], g["y"]], where + (": " + own if own else ""), "siteBoat",
            "Colorado Parks and Wildlife record. Water levels, inspections, fees and closures change: check before you go.", boat=kind)
