"""New Hampshire's own sources, used by the fetch tools for an area marked "NH" in areas.py. Checked 26 Dec 2026.

All five are public ArcGIS layers of the Fish and Game Department (services8.arcgis.com/hg1B9Egwk1I5p300), no account, no key. Each
says it is for information or general planning only and not for legal use; none forbids reuse. Credit: "NH Fish and Game Department,
NH GRANIT and contributing agencies, changed" (thinned and sorted here).

- Who manages the land: NH Conservation and Public Lands, the GRANIT layer with Fish and Game's newer changes (data of Sept 2026).
  Terms: "for information purposes only", not for legal, engineering or surveying use; boundaries approximate. Only land that is
  owned outright (PPTYPE "FO"), by the United States, the state, a county or a town, is used. Its easements and deed restrictions
  lie on private land, "typically ... not open for public access" (the layer's own standard), so they are never shaded as public.
- Trails and trailheads: NH Recreational Trails (data of Aug 2026). Terms: "Intended for general planning only, not for navigation or
  legal use"; trails change or close, also when a landowner takes back consent; "Activities listed are for the trail system, and
  activities allowed on individual trail segments may vary". So it is drawn as a record, never as proof that a trail is open.
- Off-highway vehicles (the state says OHRV): which trails, from that layer. Widths, machines and dates for the state's own trails:
  Bureau of Trails rule Ncr 800 (gc.nh.gov/rules/state_agencies/ncr800.html: nothing wider than 50 inches outside Coos County, except on
  the Ammonoosuc rail trail; no riding "from April or loss of continuous snow cover through May 23", except on the Ammonoosuc,
  Rockingham and Sugar River rail trails), its list of trail systems (nhstateparks.org, Trail Advisories and Closures) and its map of
  Feb 2022. Look at that list again each spring.
- Snowmobile trails: the same trail layer, where it lists snowmobiles. Clubs look after them, mostly on private land.
- Hunting: Wildlife Management Units (credit line 2026, shapes of Dec 2025). Terms: see the current Hunting Digest, not for legal use.
- Wildlife management areas open to hunting: Fish and Game's WMA guide. No terms stated on that service page.
- Boat ramps and hand launches: NH Access Sites to Public Waters (data of July 2026). Terms: users must make sure they are not trespassing.

Left out on purpose:
- Parcels (NH Parcel Mosaic, Department of Revenue Administration): "for estimation/planning purposes only", "owned and managed by"
  that department, and the copy the environmental agency serves says "Distribution is discouraged". Nothing clearly allows reuse,
  and the layer holds street addresses. Ask the department first. So there are no property lines in New Hampshire.
- Conservation land of land trusts, and easements on timber land (the Connecticut Lakes Headwaters among them), even where the record
  says the public may enter: the map has no kind of land for "private, public may enter" yet.
- Land whose record says public access is not allowed; colleges, prisons and hospitals; town land under 10 acres.
- Trail records with no use listed at all (about 3,800), private or closed ones, ski, winter-only and paddling ones.
- Motor use in the White Mountain National Forest (the motor vehicle use map decides there) and in Pawtuckaway State Park (the trail
  layer says yes, but the Bureau of Trails' list of riding areas does not have it).
- Beaches and shore spots without a boat launch, and launches for town residents only.
- The Bureau of Trails' own trail map site (trails-nhbot.hub.arcgis.com): it has no public trail layer.
"""
import re

import areas
import blm_public
import montana

NHFG = "https://services8.arcgis.com/hg1B9Egwk1I5p300/arcgis/rest/services/"
LAND = NHFG + "NH_Conservation_and_Public_Lands_view/FeatureServer/0"
TRAILS, POINTS = NHFG + "NH_Recreational_Trails/FeatureServer/1", NHFG + "NH_Recreational_Trails/FeatureServer/0"
UNITS = NHFG + "WMU/FeatureServer/0"
WMA = NHFG + "NHFG_WMA_online/FeatureServer/2"
WATER = NHFG + "nh_access_sites/FeatureServer/0"
BY = "New Hampshire trail records"

# Towns of 15,000 people and more, whose streets are left to the base map: for TOWNS in areas.py (west, south, east, north). Each box
# holds the census block groups of the town with more than 800 people to the square kilometre (2020 census).
TOWNS = ((-71.50, 42.89, -71.39, 43.04), (-71.53, 42.70, -71.44, 42.81), (-71.62, 43.18, -71.47, 43.27),      # Manchester; Nashua; Concord
         (-70.79, 43.03, -70.74, 43.10), (-70.91, 43.16, -70.85, 43.22), (-71.00, 43.28, -70.94, 43.32),      # Portsmouth; Dover; Rochester
         (-72.30, 42.92, -72.26, 42.96), (-71.50, 43.51, -71.45, 43.58), (-71.34, 42.86, -71.29, 42.91),      # Keene; Laconia; Derry
         (-71.25, 42.76, -71.19, 42.81))                                                                      # Salem


def words(v):
    return " ".join(str(v or "").split())


def name_of(v):
    """A name as it should read: "FOURMILE BROOK RD TRL" -> "Fourmile Brook Road"."""
    v = words(v)
    if v.lower() in ("", "na", "n/a", "none", "unknown", "unnamed", "trail", "trl", "no name"):
        return ""
    if v.isupper():
        v = re.sub(r"\b(\w+) TRL$", lambda m: {"RD": "ROAD", "TRAIL": "TRAIL"}.get(m[1], m[1] + " TRAIL"), v)
        v = v.title().replace("'S", "'s")
        for short, full in (("Rd", "Road"), ("Trl", "Trail"), ("Mtn", "Mountain"), ("Rec", "Recreational"), ("Nh", "NH"), ("Atv", "ATV"), ("Wma", "WMA")):
            v = re.sub(rf"\b{short}\b", full, v)
    return v


# ---- Land
FEDERAL = {22000: "National forest", 21000: "US Fish and Wildlife Service land", 21100: "National Park Service land",
           21200: "National Park Service land", 23000: "Army Corps of Engineers land", 23100: "Military land", 20000: "Other federal land"}
NOT_LAND = (38000, 39000)                    # prisons, hospitals
# Some tracts carry the name of the person or company they were bought from: only a name that says what the place is stays.
PLACE = re.compile(r"park|forest|\bwma\b|wildlife|refuge|area|recreation|trail|natural|histor|access|marsh|pond|lake|island|river|dam\b|wayside|conservation|"
                   r"beach|brook|bog|preserve|reserv|falls|mountain|notch|town of|city of|watershed", re.I)


def land(out, seen):
    """1 town, 2 United States, 3 state, 4 county; 5, private groups, is counted and left out."""
    import fetch_land
    for f in montana.everything(LAND, "NAME,PPAGENCY,PPAGENTYPE,ACCESS,CSIZE", "PPTYPE='FO'", maxAllowableOffset=0.0002, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        who, sort, name, way = a["PPAGENCY"] or 0, a["PPAGENTYPE"], name_of(a["NAME"]), a["ACCESS"]
        why = ("private conservation land" if sort not in (1, 2, 3, 4) else "no public access" if way == 3 else
               "prisons and hospitals" if who in NOT_LAND else "colleges" if 34000 <= who < 35000 and way != 1 else
               "small town land" if sort in (1, 4) and (a["CSIZE"] or 0) < 10 else "" if rings else "no shape")
        if why:
            seen[why] = seen.get(why, 0) + 1
            continue
        if not PLACE.search(name) or re.search(r"\b(llc|inc|trust|estate|heirs|fee)\b", name, re.I):
            name = ""
        if sort in (1, 4):
            kind = "Local government land"
        elif sort == 2:
            kind = FEDERAL.get(who, "Other federal land")
            if who == 21000 and re.search(r"refuge|\bN[A-Z]?WR\b", name, re.I):
                kind = "National wildlife refuge"
        else:
            kind = "State park" if "State Park" in name else "State wildlife area" if re.search(r"\bWMA\b|Wildlife Management", name) else "State land"
        if way == 2 and name:
            name += " (record: access limited)"
        for poly in fetch_land.clip(rings, areas.BOX):
            out.append({"type": "Feature", "properties": {"kind": kind, "name": "White Mountain National Forest" if kind == "National forest" else name},
                        "geometry": {"type": "Polygon", "coordinates": poly}})


# ---- Trails. js/ride.js reads "Closed March 1 - May 22" and "only vehicles 50 inches wide or less"; words it cannot read hide a trail there.
MUD = "Closed March 1 - May 22"             # no date for the start: "from April or loss of continuous snow cover", so from March here. Opens May 23 (the Bureau's list, read 27 Dec 2026)
W50, W65 = ("only vehicles %d inches wide or less" % n for n in (50, 65))
SYSTEM = (       # as the Bureau of Trails lists them: system -> (kind, note)
    ("hopkinton-everett lakes ohrv", "ATV trail", f"{W50}. {MUD}"), ("pisgah state park", "ATV trail", f"{W50}. {MUD}"),
    ("hillsborough recreational rail", "ATV trail", f"{W50}. {MUD}"), ("rockingham recreational trail, fremont", "ATV trail", W50),
    ("sugar river recreational rail", "ATV trail", W50), ("ammonoosuc recreational rail", "UTV trail", W65),
    ("warren recreational rail", "UTV trail", f"{W65}. {MUD}"), ("jericho mountain state park", "UTV trail", f"{W65}. {MUD}"))
LISTED = ("hillsborough recreational rail", "sugar river recreational rail", "warren recreational rail")    # riding areas on the Bureau's list that the layer does not mark
UNSURE = "Machines and dates not listed: closed in the spring mud season and often from late fall. Look at the state's list of trail closures"


def records(where, fields):
    keep = "(NOTES IS NULL OR (NOTES NOT LIKE '%CLOSED%' AND NOTES NOT LIKE '%rivate access%'))"
    for f in montana.everything(TRAILS, "TRAILNAME,TRAILSYSTEM,ALIAS1," + fields, f"({where}) AND {keep}", 200, geometryPrecision=6):
        paths = [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
        if paths:
            yield f["attributes"], paths


def trails(add, parts, done):
    """parts is not needed: these records come as plain lines. Riding trails go first, so that a hiking copy does not hide them."""
    listed = " OR ".join(f"UPPER(TRAILSYSTEM) LIKE '%{s.upper()}%'" for s in LISTED)
    walk = []
    for a, paths in records(f"HIKING='Y' OR MTNBIKE='Y' OR HORSE='Y' OR OHRV='Y' OR {listed}", "OHRV,SEASONAL"):
        system = words(a["TRAILSYSTEM"])
        low, name, winter = system.lower(), name_of(a["TRAILNAME"]), a["SEASONAL"] == "WINTER_ONLY"
        motor = (a["OHRV"] == "Y" or low.startswith(LISTED)) and not winter and "pawtuckaway" not in low and "white mountain national" not in low
        if winter:
            continue                         # ski, snowshoe and other snow season trails
        if not motor:
            walk.append((paths, name or name_of(system)))
            continue
        use, note = next(((u, n) for s, u, n in SYSTEM if low.startswith(s)), ("", UNSURE))
        add(paths, name or name_of(system), "New Hampshire", True, use=use, note="State record: " + note, by=BY + (". The spring closure begins when the snow cover ends, which can be in March or April; the state opens these trails on May 23" if MUD in note else ""))
    done()
    for paths, name in walk:
        add(paths, name, "New Hampshire")


def snow(have, feature):
    """Snowmobile trails the Forest Service's own list (have) does not already draw."""
    there = [line for f in have for line in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "LineString" else f["geometry"]["coordinates"])]
    out = []
    for a, paths in records("SNOWMACHINE='Y'", "SEASONAL"):
        name, other = name_of(a["TRAILNAME"]), name_of(a["ALIAS1"])
        if re.match(r"(Corridor|Primary) \w", other) and other.lower() not in name.lower():
            name = f"{name} ({other})" if name else other
        out += [feature({"name": name or "Snowmobile trail"}, {"type": "LineString", "coordinates": line}) for line in blm_public.new_lines(paths, there)]
    return out


def lots(have, on_public, added):
    print("New Hampshire: no parcels, their terms do not clearly allow reuse (see new_hampshire.py)")


# ---- Hunting
def hunt_units(feature):
    """The label on the map reads "<name> unit <number>": "Wildlife management unit D2E"."""
    got = [feature({"name": "Wildlife management", "num": a["WMU"]}, g) for a, g in blm_public.shapes(UNITS, "WMU")]
    if not got:
        raise SystemExit("New Hampshire's wildlife management units did not come: they cover the state, so ask again")
    return got


def hunt_areas(feature):
    return [feature({"kind": "access", "name": re.sub(r"\bWMA\b", "Wildlife Management Area", words(a["NAME"]))}, g)
            for a, g in blm_public.shapes(WMA, "NAME", "HUNTING='Y'", 0.00005)]


# ---- Boat ramps and trailheads, for fetch_access.py
def access(add):
    for f in montana.everything(WATER, "FACILITY,WATER_BODY,TOWN,OWNERSHIP,FGTYPE,RAMP,DOCK,FEE,REST,ADDITIONAL", "FGTYPE IN ('RAMP','CARTOP')", 200,
                                geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        said, water, name = words(a["ADDITIONAL"]), words(a["WATER_BODY"]), name_of(a["FACILITY"])
        town_only = a["FEE"] == "R" or re.search("residents|HOA", said) and not re.search(r"beach[^;]*resident", said, re.I)
        if not isinstance(g.get("x"), (int, float)) or town_only or re.search("private|homeowner|association", words(a["OWNERSHIP"]), re.I) or \
                re.search("site closed|temporarily closed", said, re.I):
            continue
        if water and water.lower() not in name.lower():              # "Boat Launch" alone says nothing
            name = f"{water} {name}".strip()
        boat = "Hand carry only" if a["FGTYPE"] == "CARTOP" else "Boat ramp" + (", dock beside it" if a["DOCK"] == "Y" else "")
        limits = [s.strip() for s in said.split(";") if re.search(r"motor|ski craft|road subject|\bHP\b|horsepower", s, re.I)]
        add([g["x"], g["y"]], name or "Boat access", "siteBoat", "New Hampshire state list of access to public waters. " +
            (". ".join(limits) + ". " if limits else "") + "Water levels, fees and closures change: check before you go.",
            boat=boat, on=water, fee="Fee charged" if a["FEE"] == "Yes" else "", toilets="yes" if a["REST"] in ("Yes", "Y") else "")
    for f in montana.everything(POINTS, "POINAME", "TYPE='Trailhead' AND POINAME IS NOT NULL AND POINAME<>' ' AND POINAME<>''", 200, geometryPrecision=6):
        name, g = name_of(f["attributes"]["POINAME"]), f.get("geometry") or {}
        if name and isinstance(g.get("x"), (int, float)):
            add([g["x"], g["y"]], name if re.search(r"trail ?head", name, re.I) else name + " Trailhead", "siteTrailhead",
                "New Hampshire state trail records, for planning only: it may have moved or closed.")
