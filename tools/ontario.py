#!/usr/bin/env python3
"""Ontario, Canada: trails, roads, waters, public land, badges, gates, hunting units and names for one square.

    AREA=algonquin ~/.cache/trailcheat/venv/bin/python tools/ontario.py      then fetch_osm_extra.py, build_layers.py, build_routes.py

Sources (checked 27 Dec 2026):
- Land Information Ontario, open services (LIO below). "Contains information licensed under the Open Government Licence - Ontario":
  https://www.ontario.ca/page/open-government-licence-ontario . Crown land, parks, the Ontario Trail Network, the ministry's roads and barriers,
  fishing access points, Wildlife Management Units, geographic names, the province's outline.
- OpenStreetMap (ODbL 1.0), Geofabrik's Ontario file: the other roads and paths, waters, campgrounds, parking, conservation areas, county forests.
  Before the first square: tools/osm_local.py --make ontario ontario, and the second extract named in EXTRA below.
Left out on purpose: parcels, roads marked private, any name of a cottage or a home, snowmobile trails (the OFSC's own map has them),
access points the province marks private or not for display. The barrier records hold inspectors' names: they are never copied.

Copies are kept in ~/.cache/trailcheat/ontario, never in the repository.
"""
import difflib
import json
import math
import os
import re
import subprocess
import sys
import time
import warnings
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

import areas

warnings.filterwarnings("ignore", category=DeprecationWarning)       # shapely's old name for transform
HOME = os.path.expanduser("~/.cache/trailcheat/ontario")
LIO = "https://ws.lioservices.lrc.gov.on.ca/arcgis2/rest/services/LIO_OPEN_DATA/"
WHOLE = {"otn": "LIO_Open04/MapServer/19", "park": "LIO_Open03/MapServer/4", "reserve": "LIO_Open03/MapServer/2", "federal": "LIO_Open03/MapServer/10",
         "municipal": "LIO_Open03/MapServer/3", "ngo": "LIO_Open06/MapServer/23", "military": "LIO_Open06/MapServer/0", "firstnation": "LIO_Open03/MapServer/12",
         "wmu": "LIO_Open05/MapServer/5", "fishing": "LIO_Open07/MapServer/15", "province": "LIO_Open03/MapServer/0"}
ROADS, BARRIERS, CROWN, NAMES = "LIO_Open09/MapServer/18", "LIO_Open09/MapServer/22", "LIO_Open08/MapServer/34", "LIO_Open09/MapServer/36"
FIELDS = {ROADS: "OBJECTID,ROAD_NAME,STATUS,OWNERSHIP_CLASS,ROAD_USE,NATIONAL_ROAD_CLASS,PASSABLE_IND,ROADBED_DESTROYED_IND,ROADBED_PLANTED_IND,WATER_CROSSING_REMOVED_IND,PRIVATE_ROAD_IND,"
                 "USE_RESTRICTION_DETAIL,VEHICLE_TYPE_RESTRICTION_IND,DATE_RESTRICTION_IND,ACTIVITY_RESTRICTION_IND,DESTINATION_RESTRICTION_IND",
          BARRIERS: "OBJECTID,GATE_IND,BERM_IND,DITCH_IND,FENCE_IND,BOULDER_IND,JERSEY_IND,SLASH_IND,WATER_CROSSING_IND,BARRIER_OTHER_IND",
          CROWN: "OBJECTID", NAMES: "OBJECTID,OFFICIAL_NAME,ENTITY_TYPE,GEONAME_STATUS,LATITUDE_DECIMAL_DEGREES,LONGITUDE_DECIMAL_DEGREES"}
EXTRA = os.path.join(HOME, "extra.osm.pbf")
EXTRA_TAGS = ("nwr/natural=water,cave_entrance,arch w/waterway=river,stream,canal nwr/leisure=nature_reserve,park nwr/boundary=protected_area,national_park,forest nwr/landuse=forest "
              "nwr/tourism=camp_site,caravan_site,viewpoint nwr/amenity=parking nwr/leisure=slipway n/highway=trailhead nwr/waterway=waterfall n/place n/natural=peak").split()


def ask(layer, q):
    for n in range(7):
        try:
            with urllib.request.urlopen(LIO + layer + "/query", data=urllib.parse.urlencode({"f": "json", **q}).encode(), timeout=180) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(d["error"])
            return d
        except (OSError, ValueError, RuntimeError) as e:
            err = e
            time.sleep(3 + 6 * n)
    raise SystemExit(f"{layer}: {err}")


def get(layer, path, box=None, fields="*"):
    """Every record of a layer (in a box), checked against the server's own list of ids. Kept on this computer."""
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)["features"]
    where = {"where": "1=1"}
    if box:
        where |= {"geometry": ",".join(map(str, box)), "geometryType": "esriGeometryEnvelope", "inSR": 4326, "spatialRel": "esriSpatialRelIntersects"}
    ids, out = sorted(ask(layer, {**where, "returnIdsOnly": "true"}).get("objectIds") or []), []
    for i in range(0, len(ids), 250):
        out += ask(layer, {"objectIds": ",".join(map(str, ids[i:i + 250])), "outFields": fields, "outSR": 4326, "geometryPrecision": 6, "f": "geojson"})["features"]
    if len(out) != len(ids):
        raise SystemExit(f"{layer}: {len(out)} records came, the server has {len(ids)}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w") as f:
        json.dump({"features": out}, f)
    os.replace(path + ".part", path)
    return out


def whole(name):
    return get(WHOLE[name], os.path.join(HOME, name + ".geojson"))


def here(layer):
    return get(layer, os.path.join(HOME, areas.AREA, layer.replace("/MapServer/", "_") + ".geojson"), areas.BOX, FIELDS[layer])


COTTAGE = re.compile(r"\bcottag|\bcabins?\b", re.I)
LITTLE = {"Of", "The", "And", "On", "At", "In", "To", "De", "Du", "La", "Des"}


HOME = re.compile(r"(the )?home", re.I)          # "The Home", a hill at Long Point: never printed, it reads like somebody's house


def said(name):
    """A record's name in plain capitals, without its class in brackets: "KILLARNEY PROVINCIAL PARK (WILDERNESS CLASS)" """
    n = " ".join(re.sub(r"\([^)]*CLASS\)", "", name or "", flags=re.I).split())
    n = re.sub(r"\bAreaww$", "Area", n)          # a slip in OpenStreetMap (Otter Lake)
    if n.isupper():
        n = re.sub(r"(?<=['\u2019])S\b", "s", n.title())
        n = " ".join(w.lower() if i and w in LITTLE else w for i, w in enumerate(n.split()))
    return n


# Who asks for a pass or permit on the trails it runs: the words and links are PASSES in js/ontario.js. The months without motors were read on
# the forests' own pages on 27 Dec 2026: https://grca.on.ca/Forest-Trails and Northumberland County's page on off-road riding.
def permit(who, motor, name=""):
    if "Ganaraska" in who and re.search(r"\bForest\b", name):
        return "ganaraska", "Closed December 1 - April 30" if motor else ""
    if who == "Northumberland County" and "Forest" in name:
        return "northumberland", "Closed November 1 - May 15" if motor else ""
    if motor and who == "County of Renfrew" and "Ottawa Valley" in name:
        return "ovrt", "Closed December 1 - April 30"
    if motor and who == "County of Lanark" and "Ottawa Valley" in name:
        return "ovrtlanark", ""
    if motor and "Victoria Rail Trail" in name:
        return "vrt", "Closed December 1 - April 30"      # the city says "winter and early spring" and April, no dates: counted from December 1, and the popup says so
    if motor and who == "County of Renfrew" and name.startswith("K & P"):
        return "renfrew", ""
    if motor and who == "Bruce County":
        return "bruce", ""
    if motor and ("Seguin" in name or "Park to Park" in who):
        return "seguin", "Closed December 1 - March 31" if name.startswith("Seguin") else ""
    if who.startswith("Haliburton Forest"):
        return "haliburton", ""
    if "Pukaskwa" in name or "Pukaskwa" in who or who == "Parks Canada" and "Coastal" in name:
        return "pukaskwa", ""
    if motor and who == "Grey County":
        return "grey", "Closed December 1 - April 30" if "CP Rail" in name else ""
    if motor and who.startswith("St. Williams"):
        return "stwilliams", ""
    if who == "Conservation Halton":
        return "halton", ""
    if who == "Hamilton Conservation Authority":
        return "hamilton", ""
    if who.startswith("Georgian Bay Islands"):
        return "gbislands", ""
    if "Eastern Ontario Trails Alliance" in who:
        return "eota", ""
    if motor and re.search(r"\b(ATV|Motorcycle|Off.?road)\b", who):
        return "club", ""
    if "Provincial Park" in who or who == "Ontario Parks":
        return "provpark", ""
    return "ask" if motor else "", ""


# Uses that the park's own page says otherwise (read December 27, 2026): name -> (taken away, added)
USES = {"La Cloche Silhouette Trail": ("Paddling", ""),             # https://www.ontarioparks.ca/park/killarney/activities : a hiking trail
        "Stubb's Falls Trail": ("", "Snowshoeing"), "Mayflower Lake Trail": ("", "Snowshoeing"),       # https://www.ontarioparks.ca/park/arrowhead/activities
        "Tiny Trail": ("All-Terrain Vehicles (ATV)", "")}           # the township says no ATVs or side-by-sides on it (https://www.tiny.ca/node/1234 and /node/42, read December 28, 2026)


def bare(name):
    """A trail's name without the words two records write differently: The "Crack" Trail and Crack Trail are one."""
    return " ".join(w for w in re.sub(r"[^a-z0-9 ]", "", name.lower().replace("-", " ").replace("&", " and ")).split() if w not in ("the", "trail", "trails", "loop", "hiking", "backpacking", "path"))


PLACES = {"Town": "Town or place", "Village": "Town or place", "City": "Town or place", "Hamlet": "Town or place", "Settlement": "Town or place", "Compact Rural Community": "Town or place",
          "Dispersed Rural Community": "Town or place", "Community": "Town or place", "Urban Community": "Town or place", "Suburban Community": "Town or place", "Locality": "Town or place", "Police Village": "Town or place", "Lake": "Lake", "Lac": "Lake", "Lakes": "Lake", "Pond": "Lake", "Ponds": "Lake", "Reservoir": "Reservoir",
          "Bay": "Bay", "Baie": "Bay", "Harbour": "Bay", "Cove": "Bay", "Inlet": "Bay", "Island": "Island", "Islands": "Island", "Point": "Cape", "Peninsula": "Cape", "Head": "Cape", "Falls": "Falls", "Chute": "Falls", "Chutes": "Falls",
          "Rapids": "Rapids", "Rapides": "Rapids", "Hill": "Summit", "Hills": "Summit", "Mountain": "Summit", "Mountains": "Summit", "Mount": "Summit", "Peak": "Summit", "Summit": "Summit", "Cliff": "Cliff", "Cliffs": "Cliff", "Bluff": "Cliff",
          "Bluffs": "Cliff", "Ridge": "Ridge", "Escarpment": "Ridge", "Canyon": "Valley", "Gorge": "Valley", "Valley": "Valley", "Cave": "Cave", "Caves": "Cave", "Lookout": "Viewpoint", "Beach": "Beach", "Portage": "Portage", "Portages": "Portage",
          "Creek": "Creek or river", "River": "Creek or river", "Brook": "Creek or river", "Ruisseau": "Creek or river", "Rivi\u00e8re": "Creek or river", "Conservation Area": "Park", "Provincial Park": "Park", "National Park": "Park",
          "Federal Park": "Park", "Narrows": "Narrows", "Channel": "Channel", "Locks": "Lock", "Lock": "Lock", "Dam": "Dam", "Marsh": "Marsh"}
MOTORWAY = re.compile("motorway|trunk|primary|secondary|tertiary")
# Whose a local reserve or forest is. Its own name says it is public, or an official page did (read 27 Dec 2026: rvca.ca, leedsgrenville.com's forest map, lakeheadca.com,
# heritagetrust.on.ca, simcoe.ca). The others (land trusts, nature clubs, research forests) are shaded too, and a tap says that this map does not know whose they are.
PUBLIC = re.compile(r"\bconservation (area\w*|reserve|park)\b|^frontenac provincial park$|\b(county|regional|community|municipal|township|town) (forest|tract)|management area|"
                    r"^(ganaraska|limerick|larose|marlborough) forest|^snyder's flats|^dryden tract \(grca\)|^wishart conservation forest|fleetwood creek|^scout valley|^north barr forest tract|^niagara glen", re.I)      # Niagara Parks, the United Counties of Prescott and Russell, the City of Ottawa and the Grand River authority say so on their own pages, read 28 Dec 2026
# The York Regional Forest, as york.ca lists its tracts (read 28 Dec 2026): only in that square, "North Tract" can be anybody's elsewhere
YORK = re.compile(r"^(bendor and graves|brown hill|clarke|cronsberry|dainty|davis drive|eldred king|hall|happy valley|hollidge|metro road|mitchell|north|patterson|pefferlaw|porritt|robinson|"
                  r"scout|zephyr (north|south)) tract$", re.I)
NO_PARK = re.compile(r"\bski\b|\bwaterworks\b|\btrails?( system| map)?$|^crown land\b|^dofasco", re.I)      # a business, a trail, a parcel: not shaded


# "Conservation Area" in the name, but no authority's: a land trust's own private ground, open with a pass (its page read 28 Dec 2026, words in js/ontario.js and layers/permits.json)
TRUST = {"Rock Dunder Conservation Area": "Rock Dunder"}
# Neither in the conservation authorities' own directory (ontarioconservationareas.ca, all names compared 28 Dec 2026) nor with an owner in any record we have
UNSURE = re.compile(r"^(otter lake|beautiful joe|kalmo park|shagbark) conservation", re.I)


def local(name):
    return None if NO_PARK.search(name) else "Private reserve, open with a pass" if name in TRUST else "Nature reserve or forest, owner not on record" if UNSURE.search(name) else "Conservation area or local forest" if PUBLIC.search(name) or areas.AREA == "york" and YORK.search(name) else "Nature reserve or forest, owner not on record"


CITY = re.compile(r"(city|town|region|municipality|regional municipality) of\b", re.I)
LANES = re.compile(r"cycle track|^(city|town) of .* multi-?use trails?$|\b(road|rd|street|st|avenue|ave|parkway|blvd|boulevard|drive|dr|line|hwy) multi-?use trail$|on road|bicycle route|\b(dr|ave|st|rd)( [ew](est|ast)?)?( trail)?$", re.I)
LOCAL = re.compile(r"conservation (area|lands?|reserve)|\b(county|regional|town|township|municipal|agreement|community|demonstration|research) (forest|tract)|\bforest (tract|preserve)\b|\btract\b|ganaraska forest|larose forest|"
                   r"\b(haliburton|limerick|dufferin|simcoe|northumberland|york|lanark|ferguson) .*forest|nature reserve|nature preserve|wildlife (area|reserve)|wilderness (area|park)|\bpark reserve\b", re.I)


TWICE = 250           # metres between two lines of one trail with one name
BESIDE = 60           # and with two names

STREET = re.compile(r"\b(bicycle|cycling|bike) lanes?\b|\bbikeway\b|\bsidewalk\b|\bsigned route\b|\bsharrows?\b|\bpaved shoulder\b|\bedgeline\b|\b(cycling|bicycle) track\b|^Route [A-Z]: ", re.I)      # paint on a street, no trail
PRIVATE = re.compile(r"\bprivate\b|\bmembers only\b", re.I)
SOMEBODY = re.compile(r"\bpermanently closed\b|^RKY Camp$|\bInterVarsity\b|\bHair Care\b|^(\w+ |Accessible-Only )?Lot \w+$|\bCamp Wahanowin\b|\bPentecostal\b|\bHela camp\b|^Onondaga Camp$|^Ringtail Camp$|^U Of T Survey Camp$|^\w+['\u2019]s House$", re.I)


def keep(layer, p):
    """Whether a finished trail or badge may be shown; a name that must not be printed goes. Also run over squares that are already built."""
    name = p.get("name", "")
    if layer == "trails":
        if STREET.search(name) or PRIVATE.search(name):
            return False
        if re.search(r"\bcabins?\b|\bovergrown\b", name, re.I):
            p["name"] = ""
    return not (layer == "sites" and (SOMEBODY.search(name) or PRIVATE.search(name)))


def main():
    import shapely
    from shapely import STRtree, build_area, make_valid, set_precision, simplify
    from shapely import ops
    from shapely.errors import GEOSException
    from shapely.geometry import LineString, MultiLineString, Point, Polygon, box, mapping, shape
    import pyproj

    import build_routes
    import crossings
    import osm_local
    import roads as names

    os.makedirs(HOME, exist_ok=True)
    if not os.path.exists(EXTRA):
        subprocess.run(["osmium", "tags-filter", "--no-progress", "-o", EXTRA, os.path.expanduser("~/.cache/trailcheat/pbf/ontario/ontario-latest.osm.pbf"), *EXTRA_TAGS], check=True)
    square = box(*areas.BOX)
    x0, y0 = (areas.BOX[0] + areas.BOX[2]) / 2, (areas.BOX[1] + areas.BOX[3]) / 2
    flatmap = pyproj.CRS.from_proj4(f"+proj=laea +lat_0={y0} +lon_0={x0} +datum=WGS84 +units=m")
    there, back = pyproj.Transformer.from_crs(4326, flatmap, always_xy=True).transform, pyproj.Transformer.from_crs(flatmap, 4326, always_xy=True).transform
    metres = lambda g: ops.transform(there, g)
    frame = metres(square.segmentize(0.02))

    def deg(g):
        g = ops.transform(back, g)
        try:
            return set_precision(g, 1e-6)
        except GEOSException:                      # a hole that touches the edge: rounded point by point instead
            return set_precision(g, 1e-6, mode="pointwise")

    def short(c):
        return round(c, 6) if isinstance(c, float) else [short(x) for x in c]

    def write(name, feats):
        feats = [(p, g) for p, g in feats if keep(name, p)]
        with open(os.path.join(areas.DATA, name + ".geojson"), "w") as f:
            json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {k: v for k, v in p.items() if v not in ("", None)},
                                                                 "geometry": {"type": g.geom_type, "coordinates": short(mapping(g)["coordinates"])}} for p, g in feats]}, f, separators=(",", ":"), ensure_ascii=False)
        print(f"{name}: {len(feats)}", flush=True)

    def parts(g, what):
        return [x for x in getattr(g, "geoms", [g]) if x.geom_type == what and not x.is_empty] if g is not None else []

    def polys(g):
        return [y for x in getattr(g, "geoms", [g]) for y in getattr(x, "geoms", [x]) if y.geom_type == "Polygon" and not y.is_empty]

    def shaped(some, clip=frame):
        """The ground of some records inside the square, in metres."""
        out = []
        for f in some:
            if f.get("geometry"):
                g = shape(f["geometry"])
                if g.intersects(square):
                    g = make_valid(metres(g)).intersection(clip)
                    if not g.is_empty:
                        out.append((f["properties"], g))
        return out

    # ---- Public land. The first to claim a piece of ground keeps it, so nothing is shaded twice.
    taken, land = Polygon(), []

    def claim(kind, name, g, least=2000):
        nonlocal taken
        g = make_valid(g).difference(taken)
        for x in polys(g):
            if x.area >= least:
                x = simplify(x, 4)
                if x.is_valid and x.geom_type == "Polygon":
                    land.append(({"kind": kind, "name": name}, deg(x)))
        taken = ops.unary_union([taken, *polys(g)])

    home = ops.unary_union([g for _, g in shaped(whole("province"))])
    if home.is_empty:
        raise SystemExit("this square is not in Ontario")
    claim("No data", "Outside Ontario", frame.difference(home))
    for p, g in shaped(whole("firstnation")):
        claim("First Nation land", said(p["OFFICIAL_NAME"]), g)
    for p, g in shaped(whole("military")):
        if p["FEDERAL_LAND_OTHER_TYPE"] == "Military Base":
            claim("Military land", said(p["OFFICIAL_NAME"]), g)
    for p, g in shaped(whole("federal")):
        t = p["PROTECTED_AREA_TYPE"]
        claim("National park" if t in ("National Park", "National Marine Conservation Area") else "Other federal land", said(p["OFFICIAL_NAME"]).replace(" of Canada", ""), g)
    for p, g in shaped(whole("park")):
        running = "" if p["OPERATING_STATUS_IND"] == "Yes" else ", no staff or services"
        claim("Provincial park" + running, said(p["PROTECTED_AREA_NAME_ENG"]), g)
    for p, g in shaped(whole("reserve")):
        claim("Conservation reserve", said(p["PROTECTED_AREA_NAME_ENG"]), g)

    os.makedirs(os.path.join(HOME, areas.AREA), exist_ok=True)
    osm = osm_local.read(areas.BOX, EXTRA)
    dots = osm["node"]

    def ring(w):
        return [(dots[i]["lon"], dots[i]["lat"]) for i in w.get("nodes", []) if "lon" in dots.get(i, {})]

    def area(o):
        """A closed way or a multipolygon, in metres; None when it is neither."""
        if o["type"] == "way":
            c = ring(o)
            return make_valid(metres(Polygon(c))) if len(c) > 3 and c[0] == c[-1] else None
        lines = [LineString(c) for kind, i in o.get("members", []) if kind == "way" and i in osm["way"] and len(c := ring(osm["way"][i])) > 1]
        if not lines:
            return None
        out = build_area(MultiLineString(lines))        # an outline inside another is a hole, one inside a hole is ground again (Lake Huron has thousands)
        return make_valid(metres(out)) if out is not None and not out.is_empty else None

    bare = lambda n: re.sub(r"\([^)]*\)|conservation reserve|[^a-z]", "", (n or "").lower())
    reserves = {bare(f["properties"]["PROTECTED_AREA_NAME_ENG"]) for f in whole("reserve")}
    every = [o for k in ("way", "relation") for o in osm[k].values() if o.get("tags")]
    for o in every:            # the province's record of this park stops in 2018, at 19 of its 79 square kilometres; the volunteers' outline has all of it (measured 28 Dec 2026)
        if o["tags"].get("boundary") == "national_park" and o["tags"].get("name") == "Rouge National Urban Park" and (g := area(o)) is not None:
            claim("National park", "Rouge National Urban Park", g.intersection(frame))
    for o in every:
        t = o["tags"]
        name = t.get("name", "")
        if not (t.get("leisure") in ("nature_reserve", "park") or t.get("boundary") in ("protected_area", "forest") or t.get("landuse") == "forest"):
            continue
        if not LOCAL.search(name) and not (t.get("leisure") == "nature_reserve" and name) or t.get("access") in ("private", "no") or t.get("ownership") == "private" or re.search(r"provincial|national|private|\bcamp\b", name, re.I):
            continue
        g = area(o)
        kind = local(name)
        if re.search(r"\bconservation reserve\b", name, re.I):     # the province keeps the record of these: its outline is drawn above, and strips of the volunteers' outline beside it are nobody's word (28 Dec 2026)
            kind = None if difflib.get_close_matches(bare(name), reserves, 1, 0.8) else "Nature reserve or forest, owner not on record"
        if g is not None and g.area > 40000 and kind:
            claim(kind, TRUST.get(name) or said(name), g.intersection(frame), 5000)
    for p, g in shaped(whole("ngo")):
        if local(p["OFFICIAL_NAME"] or ""):
            claim(local(p["OFFICIAL_NAME"] or ""), said(p["OFFICIAL_NAME"]), g)
    crown = shaped(here(CROWN))
    claim("Crown land", "", ops.unary_union([g for _, g in crown]) if crown else Polygon(), 4000)
    write("land", land)
    print("  ", Counter(p["kind"] for p, _ in land))
    write("wilderness", [])

    # ---- Trails: the province's network first, then OpenStreetMap's paths that it does not have
    def edges(g):
        return [x for x in parts(g.intersection(frame), "LineString") if x.length > 5]

    # A canoe route comes whole, lakes and all: only its carries on land are trails
    waters = [shapely.simplify(a, 3).intersection(frame).buffer(0) for o in every if o["tags"].get("natural") == "water" and (a := area(o)) is not None and a.area > 500]
    wet = [a.buffer(1) for a in waters]
    wet += [metres(LineString(c)).buffer(12) for w in osm["way"].values() if w.get("tags", {}).get("waterway") in ("river", "stream", "canal") and len(c := ring(w)) > 1]
    wets = STRtree(wet) if wet else None

    def carries(g):
        here_ = [wet[i] for i in wets.query(g.buffer(30))] if wets else []
        if not here_:
            return [g] if g.length <= 6000 else []
        water = ops.unary_union(here_)
        shore = water.buffer(25)
        return [x for x in edges(g.difference(water)) if (60 if g.intersects(water) else 5) <= x.length <= 6000 and x.intersection(shore).length < 0.5 * x.length]

    big = [x for a in waters if a.area > 100000 for x in polys(a.buffer(-10))]
    bigs = STRtree(big) if big else None

    ways = osm_local.read(areas.BOX)
    # what OpenStreetMap has a bridge, ford, ferry, dam or bank for, and the crossings of its own roads and paths that have none of it (crossings.py)
    water, bare_ways = crossings.square(ways["way"], {i: (n["lon"], n["lat"]) for i, n in ways["node"].items() if "lon" in n}, osm, metres)
    gone_over = []

    def unheld(x):
        """The parts of it with no crossing on record within 40 m. That a road or path is drawn there too is no record."""
        near = [water.held[i].buffer(25) for i in water.held_tree.query(x.buffer(25))]
        return [y for y in parts(x.difference(ops.unary_union(near)), "LineString") if y.length > 100] if near else [x]

    def ashore(g, whose=None):
        """Without the runs of more than 500 m over open water: a boat's or a winter's line, never one to walk. Short ones stay (a coarse line), and so does a walk along the beach of a wide lake that is drawn a little out in the water (the Voyageur Trail at Marathon, looked at on the photo)."""
        motor = (whose or {}).get("motor")
        near = [big[i] for i in bigs.query(g, predicate="intersects")] if bigs and not motor else []
        if motor and (over := water.bare([g])):         # a motor trail: the planner's rule, from 100 m
            gone_over.extend({**whose, "metres": round(x.length), "line": mapping(deg(x))} for x in over)
            return [x for y in crossings.cut(g, over) for x in edges(y)]
        if not near:
            return [g]
        lake = ops.unary_union(near).buffer(12).buffer(-12)           # a lake drawn in several pieces is one lake
        on = g.intersection(lake)
        over = [x for x in parts(ops.linemerge(on) if on.geom_type == "MultiLineString" else on, "LineString") if x.length > 500]
        over = [x for x in over if x.intersection(lake.buffer(-60)).length > 0.2 * x.length or x.intersection(lake.buffer(-150).buffer(300)).length < 0.8 * x.length]      # 60 m from the shore, or on a river
        over = [y for x in over for y in unheld(x)]
        gone_over.extend({**(whose or {}), "metres": round(x.length), "line": mapping(deg(x))} for x in over)
        return edges(g.difference(ops.unary_union(over).buffer(1))) if over else [g]

    trails, otn = [], []
    for f in whole("otn"):
        p, g = f["properties"], shape(f["geometry"]) if f.get("geometry") else None
        if g is None or not g.intersects(square):
            continue
        uses = [u.strip() for u in (p["PERMITTED_USES"] or "").split(",") if u.strip()]
        less, more = USES.get(" ".join((p["TRAIL_NAME"] or "").split()), ("", ""))
        uses = [u for u in uses if u != less] + ([more] if more and more not in uses else [])
        ground = [u for u in uses if u in ("Hiking or Walking", "Cycling", "Equestrian", "Portage", "Wheelchair Accessible", "All-Terrain Vehicles (ATV)", "Off-Road Motorcycle")]
        if not ground:                              # skating, paddling, winter only
            continue
        atv, moto = "All-Terrain Vehicles (ATV)" in uses, "Off-Road Motorcycle" in uses
        who, name = " ".join((p["TRAIL_ASSOCIATION"] or "").split()), " ".join((p["TRAIL_NAME"] or "").split())
        pass_, dates = permit(who, atv or moto, name)
        both = moto or pass_ in ("ganaraska", "northumberland")         # both forests' own pages speak of motorcycles
        note = ". ".join(x for x in ("ATVs only" if atv and not both else "", dates) if x)
        q = {"name": "Portage: " + name if ground == ["Portage"] and "ortage" not in name else name, "motor": True if atv or moto else "", "use": "ATV trail" if atv else "Motorcycle single track" if moto else "",
             "note": note, "park": pass_, "uses": ", ".join(uses), "org": who, "web": "" if "@" in (p["TRAIL_ASSOCIATION_WEBSITE"] or "") else re.sub(r"^https?://", "", (p["TRAIL_ASSOCIATION_WEBSITE"] or "").strip()).rstrip("/"),
             "onroad": True if p["ON_ROAD_FLG"] == "Yes" else "", "source": "Ontario Trail Network"}
        merged = ops.linemerge(g) if g.geom_type == "MultiLineString" else g
        some = edges(metres(merged))
        if ground == ["Portage"]:
            some, q["uses"] = [y for x in some for y in carries(x)], "Portage"
        else:
            some = [y for x in some for y in ashore(x, {"name": name, "org": who, "uses": ", ".join(uses), "motor": atv or moto})]
        otn += [(q, x) for x in some]

    def beside(some, reach):
        """How much of a line runs within reach of the others."""
        fat = [g.buffer(reach) for _, g in some]
        tree = STRtree(fat)

        def share(g, skip=None):
            near = [fat[i] for i in tree.query(g) if i != skip]
            return g.intersection(ops.unary_union(near)).length / g.length if near else 0
        return share

    # Inside a city (areas.TOWNS): the river, ravine and waterfront trails, not every park's path and not the bicycle lanes beside streets
    town = lambda g: areas.in_metro(back(*g.interpolate(0.5, normalized=True).coords[0]))
    whole_km = Counter()
    least = 2 if areas.AREA in ("toronto", "york", "niagara", "hamilton", "ottawa", "ottawawest", "longpoint") else 0.9      # km: a smaller town's waterfront trail is what people come for (Owen Sound)
    for q, g in otn:
        whole_km[q["org"], q["name"]] += g.length / 1000
    otn = [(q, g) for q, g in otn if q["motor"] is True or not CITY.match(q["org"] or "") or not town(g) or whole_km[q["org"], q["name"]] >= least and not LANES.search(q["name"] or "")]

    otn.sort(key=lambda t: (t[0]["motor"] is not True, -t[1].length))
    kept = []
    motors = [t for t in otn if t[0]["motor"] is True]
    on_motor = beside(motors, 12) if motors else lambda g: 0
    for q, g in otn:                                # a route is drawn once: the walkers' record of a trail that vehicles may use would hide that
        if q["motor"] is not True and on_motor(g) > 0.8:
            continue
        kept.append((q, g))
    same = set()
    for q, g in kept:
        key = (q["name"], q["org"], round(g.length), tuple(round(v, -1) for v in g.bounds))
        if key not in same:
            same.add(key)
            trails.append((q, g))
    n_otn = len(trails)
    with open(os.path.join(HOME, areas.AREA, "over-water.json"), "w") as f:      # to look at: what ashore() left out
        json.dump(gone_over, f)
    if os.environ.get("ONLY") == "water":
        return

    spots = ways["node"]
    paths, tracks, volunteers, everyway = [], [], defaultdict(list), []
    has = beside(trails, 22) if trails else lambda g: 0
    def on_ground():
        """The volunteers' roads and paths, without what is over water with no crossing on record."""
        for w in ways["way"].values():
            c = [(spots[i]["lon"], spots[i]["lat"]) for i in w.get("nodes", []) if "lon" in spots.get(i, {})]
            if len(c) > 1 and w.get("tags", {}).get("highway"):
                line = metres(LineString(c))
                yield from ((w["tags"], x) for x in ([line] if crossings.on_record(w["tags"]) else crossings.cut(line, bare_ways)))

    for t, line in on_ground():
        h = t.get("highway")
        if h not in build_routes.CLASSES or t.get("area") == "yes" or build_routes.for_snow(t) or build_routes.nobody(t) or t.get("access") in ("private", "no") and not t.get("foot"):
            continue
        name = names.public(t.get("name", "").strip()) or ""
        if names.shut(t.get("name")) or names.NO_NAME.match(name):
            name = ""
        if COTTAGE.search(name) or re.search(r"\bcabins?\b", name, re.I):
            name = ""
        if not line.intersects(frame):
            continue
        q = {"name": name, "source": "OpenStreetMap"}
        if h in ("path", "footway", "bridleway", "cycleway", "steps"):
            if t.get("footway") in ("sidewalk", "crossing", "traffic_island") or t.get("golf") or t.get("indoor") == "yes" or (town(line) and not name) or h in ("footway", "steps", "cycleway") and not name and t.get("surface") in build_routes.PAVED:
                continue
            motor = any(t.get(k) in ("yes", "designated") for k in ("atv", "ohv"))
            moto = t.get("motorcycle") in ("yes", "designated")
            if motor or moto:
                q |= {"motor": True, "use": "ATV trail" if motor else "Motorcycle single track"}
            share = has(line)
            if share < 0.65:
                paths += [(q, x) for x in edges(line)]
            everyway += [(q, x, share < 0.65) for x in edges(line)]
            if name and bare(name):
                volunteers[bare(name)] += [(x, share < 0.65) for x in edges(line)]
        else:
            if t.get("service") in ("driveway", "parking_aisle", "drive-through", "emergency_access") or h == "service" and not name or town(line) and not MOTORWAY.match(h):
                continue
            if "proposed" in h or t.get("ice_road") == "yes" or t.get("winter_road") == "yes":
                continue
            ref = t.get("ref", "").split(";")[0].strip()
            shut = t.get("motor_vehicle", t.get("vehicle", t.get("access", ""))) in ("no", "private") or bool(re.search(r"\bclosed\b", t.get("name") or "", re.I))      # "Closed Trail"
            tracks.append(({"kind": "closed" if shut else "main" if MOTORWAY.match(h) else "other", "name": name or (f"Highway {ref}" if ref.isdigit() and MOTORWAY.match(h) else ref), "source": "OpenStreetMap"}, line))

    def joined(some):
        """Lines with the same words, joined end to end where just two of them meet, and cut at the edge of the square."""
        groups, out = defaultdict(list), []
        for q, g in some:
            groups[json.dumps(q)].append(g)
        for key, lines in groups.items():
            g = ops.linemerge(MultiLineString(lines)) if len(lines) > 1 else lines[0]
            out += [(json.loads(key), x) for x in edges(g)]
        return out

    # One trail drawn twice: the network's line of it is often 30 to 250 m off, and the volunteers' line of the same name runs beside it. The record then goes onto the
    # volunteers' line (it is on the ground, and the planner uses it), and the network's own line stays only where they have none.
    records, swapped = defaultdict(list), 0
    for i, (q, g) in enumerate(trails):
        records[bare(q["name"])].append(i)
    gone, moved = set(), []
    for key, lines in volunteers.items():
        mine = records.get(key)
        if not mine:
            continue
        near = ops.unary_union([trails[i][1].buffer(TWICE) for i in mine])
        lines = list({x.normalize().wkb: (x, new) for x, new in lines if x.intersection(near).length > 0.7 * x.length}.values())
        if sum(x.length for x, new in lines if new) < 60:
            continue
        whole_ = ops.linemerge(MultiLineString([x for x, _ in lines])) if len(lines) > 1 else lines[0][0]
        zone = whole_.buffer(TWICE, cap_style="flat")             # flat: what the network draws past the ends of the volunteers' line stays
        # record by record: a second line of the same name that the volunteers do not have stays as it is
        mine = [i for i in mine if whole_.intersection(trails[i][1].buffer(TWICE)).length >= 0.75 * trails[i][1].intersection(zone).length > 0]
        if not mine:
            continue
        for x, _ in lines:                           # each piece gets the record that runs nearest to it; a long one is cut where two records could share it
            n = math.ceil(x.length / 100) if len({json.dumps(trails[i][0]) for i in mine}) > 1 else 1
            for k in range(n):
                y = ops.substring(x, k / n, (k + 1) / n, normalized=True)
                i = min(mine, key=lambda i: trails[i][1].distance(y.interpolate(0.5, normalized=True)))
                moved.append(({**trails[i][0], "line": "osm"}, y))
        for i in mine:
            gone.add(i)
            moved += [(trails[i][0], y) for y in edges(trails[i][1].difference(zone)) if y.length > 60]
        swapped += 1
        drop = {x.normalize().wkb for x, _ in lines}
        paths = [(q, g) for q, g in paths if g.normalize().wkb not in drop]
    trails = [t for i, t in enumerate(trails) if i not in gone] + joined(moved)

    # The same with other names: the Voyageur Trail and the Coastal Trail are the park's own Orphan Lake loop there. Only close by, and only where the volunteers have
    # one line of about the same length: two real trails side by side both stay.
    def cut_up(x):
        n = math.ceil(x.length / 150)
        return [ops.substring(x, k / n, (k + 1) / n, normalized=True) for k in range(n)]

    paths = [(q, y) for q, x in paths for y in cut_up(x)]
    pool = [(q, y, new) for q, x, new in everyway for y in cut_up(x)]
    tree, gone, moved, taken, twins = STRtree([y for _, y, _ in pool]), set(), [], set(), 0
    for i, (q, g) in enumerate(trails):
        if q.get("line") or not pool:
            continue
        fat_ = g.buffer(BESIDE)
        mine = [k for k in tree.query(fat_) if (q["motor"] is True) == bool(pool[k][0].get("motor")) and pool[k][1].intersection(fat_).length > 0.8 * pool[k][1].length]
        if sum(pool[k][1].length for k in mine if pool[k][2]) < 100:
            continue
        zone = ops.unary_union([pool[k][1].buffer(BESIDE, cap_style="flat") for k in mine] + [pool[k][1].buffer(BESIDE / 3) for k in mine])
        cut, have = g.intersection(zone).length, sum(pool[k][1].length for k in mine)
        if cut < 100 or not 0.75 <= have / cut <= 1.3:
            continue
        twins += 1
        gone.add(i)
        for k in mine:
            other = pool[k][0]["name"]
            moved.append(({**q, "line": "osm", "also": other if other and bare(other) != bare(q["name"]) else ""}, pool[k][1]))
            taken.add(pool[k][1].normalize().wkb)
        moved += [(q, y) for y in edges(g.difference(zone)) if y.length > 60]
    trails = [t for i, t in enumerate(trails) if i not in gone] + joined(moved)
    paths = [(q, g) for q, g in paths if g.normalize().wkb not in taken]
    print(f"   {twins} more under two names")
    print(f"   {swapped} trails were drawn twice")
    paths = [(q, g) for q, g in joined(paths) if q["name"] or g.length > 60]
    trails += paths
    print(f"   trails: {n_otn} from the Ontario Trail Network, {len(paths)} from OpenStreetMap, {sum(q.get('motor') is True for q, _ in trails)} with motor use on record")
    # "Part of this trail runs along roads" is said of a whole record: only where a road of the volunteers' map really runs along this line
    streets = STRtree(fat := [metres(LineString(c)).buffer(18) for w in ways["way"].values() if re.match("motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service", w.get("tags", {}).get("highway", ""))
                              and len(c := [(spots[i]["lon"], spots[i]["lat"]) for i in w.get("nodes", []) if "lon" in spots.get(i, {})]) > 1])
    trails = [(dict(q), g) for q, g in trails]
    for q, g in trails:
        if q.get("onroad"):
            near = [fat[i] for i in streets.query(g)]
            if not near or g.intersection(ops.unary_union(near)).length < max(150, 0.02 * g.length):
                q["onroad"] = ""
    write("trails", [(q, deg(g)) for q, g in trails])

    # ---- Roads: OpenStreetMap's, and the ministry's own list of resource roads, whose word on closed and restricted roads goes first
    ministry, seen = [], Counter()
    for f in here(ROADS):
        p = f["properties"]
        if not f.get("geometry"):
            continue
        seen[p["STATUS"]] += 1
        if p["ROADBED_DESTROYED_IND"] == "Yes" or p["ROADBED_PLANTED_IND"] == "Yes" or "Winter" in (p["NATIONAL_ROAD_CLASS"] or ""):
            continue
        if p["STATUS"] not in ("Open", "Restricted", "Closed"):
            if p["STATUS"] not in (None, "Unknown", "Proposed", "Decommissioned"):
                raise SystemExit(f"new words in the ministry's road list: {p['STATUS']!r}")
            continue
        name = names.public(said(p["ROAD_NAME"])) or ""
        if COTTAGE.search(name + (p["ROAD_USE"] or "")):
            name = ""
        kind = {"Open": "other", "Restricted": "unclear", "Closed": "closed"}[p["STATUS"]]
        said_ = "" if kind == "other" else kind if kind == "closed" else "restricted"
        if p["PASSABLE_IND"] == "No" or p["WATER_CROSSING_REMOVED_IND"] == "Yes":
            said_ += ("; " if said_ else "") + ("a crossing is removed" if p["WATER_CROSSING_REMOVED_IND"] == "Yes" else "not passable")
            kind = "unclear" if kind == "other" else kind
        if p["PRIVATE_ROAD_IND"] == "Yes" or p["OWNERSHIP_CLASS"] == "Private":      # never as an ordinary road, never with a name
            kind, said_, name = "closed", "private", ""
        g = metres(shape(f["geometry"]))
        ministry += [({"kind": kind, "name": name, "mnr": said_ or "open", "source": "Ontario MNR"}, x) for x in edges(ops.linemerge(g) if g.geom_type == "MultiLineString" else g)]
    ours = joined(tracks)
    has_road = beside(ours, 20) if ours else lambda g: 0
    limits = [(q, g) for q, g in ministry if q["kind"] != "other" and (q["mnr"] != "private" or has_road(g) >= 0.6)]      # a private one only where another source draws it
    fresh = [(q, g) for q, g in ministry if q["kind"] == "other" and has_road(g) < 0.6]
    ruled = STRtree([g.buffer(14) for _, g in limits]) if limits else None
    roads = []
    for q, g in ours:                               # the piece of a road that the ministry lists as closed is drawn as closed, once
        if ruled is not None and q["kind"] != "main":
            near = [ruled.geometries[i] for i in ruled.query(g)]
            if near:
                over = ops.unary_union(near)
                on = g.intersection(over).length
                if on > 0.75 * g.length:
                    continue
                if on > 60:
                    g = g.difference(over)
        roads += [(q, x) for x in parts(g, "LineString") if x.length > 12]
    mains = beside([t for t in ours if t[0]["kind"] == "main"], 14) if any(t[0]["kind"] == "main" for t in ours) else lambda g: 0
    roads += joined(fresh) + joined([(q, g) for q, g in limits if mains(g) < 0.6])
    print(f"   the ministry's roads: {dict(seen)}; drawn from it: {len(fresh)} more roads, {len(limits)} closed or restricted")
    if not trails or not roads:
        raise SystemExit("no trails or no roads")
    write("roads_added", [(q, deg(g)) for q, g in roads])

    # ---- Waters
    creeks = [({"name": said(t["name"])}, metres(LineString(c))) for w in osm["way"].values() if (t := w.get("tags", {})).get("waterway") in ("river", "stream", "canal") and t.get("name") and t.get("tunnel") != "yes" and len(c := ring(w)) > 1]
    write("creeks", [(q, deg(simplify(g, 4))) for q, g in joined(creeks) if g.length > 50])
    lakes = []
    for o in every:
        t = o["tags"]
        if t.get("natural") != "water" or t.get("water") in ("river", "stream", "canal", "wastewater", "basin", "pool", "ditch"):
            continue
        g = area(o)
        if g is None or g.area < (3000 if t.get("name") else 15000):
            continue
        for x in polys(g.intersection(frame)):
            x = simplify(x, 6 if x.area < 1e6 else 9)
            x = Polygon(x.exterior, [r for r in x.interiors if Polygon(r).area > 1500]) if x.geom_type == "Polygon" else x
            if x.is_valid and x.geom_type == "Polygon" and x.area > 1500:
                lakes.append(({"name": said(t.get("name", ""))}, deg(x)))
    write("lakes", lakes)

    # ---- Badges
    sites, lines = [], beside([(q, g) for q, g in trails], 70)
    fat = STRtree([g.buffer(70) for _, g in trails])

    def at(o):
        if o["type"] == "node":
            return metres(Point(o["lon"], o["lat"])) if "lon" in o else None
        g = area(o)
        return g.representative_point() if g is not None and not g.is_empty else None

    NOBODY = ("private", "no", "customers", "members")
    CHILDREN = re.compile(r"^(\w+ )?Camp [A-Z][a-z]")          # "Camp Pathfinder": a summer camp for children, mapped as a campground
    KIDS = re.compile(r"\b(pentecostal|gospel|baptist|scouts?|guides?|girl|boy|bible|youth|kids|children|christian|summer camp|YMCA|cadet|association|members|nudist|naturist|private)\b", re.I)
    for o in [*[n for n in osm["node"].values() if n.get("tags")], *every]:
        t, name = o["tags"], o["tags"].get("name", "").strip()
        icon, what = "", ""
        if t.get("access") in NOBODY or COTTAGE.search(name) or names.home(name, "siteCamp"):
            continue
        if t.get("tourism") in ("camp_site", "caravan_site"):
            if KIDS.search(name) or CHILDREN.search(name) or t.get("leisure") == "summer_camp" or t.get("group_only") == "yes" or t.get("permanent_camping") == "only" or t.get("camp_site") == "camp_pitch" and not t.get("backcountry"):
                continue
            wild = t.get("backcountry") == "yes" or t.get("camp_site") in ("basic", "camp_pitch") or re.fullmatch(r"(camp ?)?(site )?#?\w{0,3}\d+\w?", name, re.I) or not name
            icon, what = "siteCamp", "Backcountry campsite" if wild else ""
            if wild and re.fullmatch(r"#?\w{0,3}\d+\w?", name):
                name = "Campsite " + name.lstrip("#")
            name = name or "Campsite"
        elif t.get("highway") == "trailhead":
            icon, name = "siteTrailhead", name or "Trailhead"
        elif t.get("leisure") == "slipway":
            icon, name = "siteBoat", name or "Boat launch"
        elif t.get("amenity") == "parking" and t.get("parking") not in ("street_side", "lane", "underground", "multi-storey"):
            g = at(o)
            if g is None or not len(fat.query(g, predicate="intersects")) or areas.in_metro(back(g.x, g.y)):
                continue
            icon, name = "siteTrailhead" if re.search(r"trail|access|conservation|forest|lookout", name, re.I) else "siteParking", name or "Parking by a trail"
        if not icon:
            continue
        g = at(o)
        if g is not None and frame.contains(g):
            sites.append(({"name": names.without_address(said(name)) or {"siteCamp": "Campground", "siteBoat": "Boat launch", "siteTrailhead": "Trailhead"}.get(icon, "Parking by a trail"), "icon": icon, "what": what, "fee": {"yes": "Yes", "no": "No"}.get(t.get("fee"), "") if icon != "siteCamp" or what == "" else "", "src": "ON", "by": "O"}, g))
    here_too = Point(there(-78.5882, 45.2251))      # by its base camp, a little apart from the fuel badge there. People search for the forest, not for its trails: its own page says who may enter (PASSES in js/ontario.js)
    if frame.contains(here_too):
        sites.append(({"name": "Haliburton Forest", "icon": "siteInfo", "what": "Private forest with trails", "park": "haliburton", "src": "ON", "by": "O"}, here_too))
    boats = []
    for f in whole("fishing"):
        p = f["properties"]
        if p["VISIBILITY_IND"] != "Yes" or p["SITE_OWNERSHIP_TYPE"] == "Private" or not f.get("geometry"):
            continue
        g = shape(f["geometry"])
        g = metres(g if g.geom_type == "Point" else g.representative_point())
        name = names.without_address(re.sub(r"^\d{6,} ", "", said(p["SITE_NAME"])))          # "11 Trent Drive Campbellford" is a boat launch, "400169092 Lake" a number of the ministry's
        if not frame.contains(g) or COTTAGE.search(name) or names.home(name) or re.search(r"private|resort|lodge|marina|\bcamp\b", name, re.I):
            continue
        launch = p["FISHING_ACCESS_POINT_TYPE"] == "Boat Launch"
        facts = ["Boat launch" if launch else "Fishing access from the shore", {"Yes": "parking", "No": "no parking"}.get(p["PARKING_PRESENCE_FLG"], ""), {"Concrete": "concrete ramp", "Gravel": "gravel ramp", "Natural": "natural surface"}.get(p["MATERIAL_TYPE"], "") if launch else "",
                 {"Provincial": "on provincial land", "Municipal": "municipal", "Federal": "federal"}.get(p["SITE_OWNERSHIP_TYPE"], "owner not on record")]
        boats.append(({"name": name or facts[0], "icon": "siteBoat" if launch else "siteInfo", "what": ", ".join(x for x in facts if x), "fee": {"Yes": "Yes", "No": "No"}.get(p["USER_FEE_FLG"], ""), "src": "ON", "by": "L"}, g))
    known = [g for _, g in boats]
    sites = [(q, g) for q, g in sites if q["icon"] != "siteBoat" or all(g.distance(k) > 200 for k in known)]
    out, held = [], []
    for q, g in boats + sorted(sites, key=lambda s: s[0]["name"] in ("Campsite", "Parking by a trail", "Trailhead", "Boat launch")):          # one badge a place, the one with a name first
        if any(k["icon"] == q["icon"] and g.distance(h) < (25 if q["what"].startswith("Backcountry") else 90) for k, h in held[-4000:]):
            continue
        held.append((q, g))
        out.append((q, deg(g)))
    write("sites", out)
    print("  ", Counter((q["icon"], q["what"][:12]) for q, _ in out).most_common(12))

    # ---- Gates and other barriers on the ministry's roads (OpenStreetMap's come from fetch_osm_extra.py)
    words = (("GATE_IND", "gate"), ("BERM_IND", "berm"), ("DITCH_IND", "ditch"), ("FENCE_IND", "fence"), ("BOULDER_IND", "boulders"), ("JERSEY_IND", "concrete blocks"), ("SLASH_IND", "logs and brush"), ("WATER_CROSSING_IND", "crossing removed"))
    gates = []
    for f in here(BARRIERS):
        p = f["properties"]
        if f.get("geometry") and square.contains(shape(f["geometry"])):
            what = [w for k, w in words if p[k] == "Yes"]
            gates.append(({"kind": "Gate" if what == ["gate"] else "Road barrier", "state": "On the ministry's list of road barriers" + (": " + ", ".join(what) if what and what != ["gate"] else ""), "src": "ON"}, shape(f["geometry"])))
    write("barriers", gates)

    # ---- Hunting: Wildlife Management Units, whole
    write("hunt_units", [({"name": "Wildlife Management Unit " + p["OFFICIAL_NAME"], "num": p["OFFICIAL_NAME"]}, deg(simplify(x, 25))) for p, g in shaped(whole("wmu"), frame.buffer(3000)) for x in polys(g) if x.area > 1e6])

    # ---- Names for Search
    places, had, other = [], set(), Counter()
    for f in here(NAMES):
        p = f["properties"]
        kind = PLACES.get(re.sub(r" \(\d+\)$", "", p["ENTITY_TYPE"] or ""))
        name, x, y = p["OFFICIAL_NAME"], p["LONGITUDE_DECIMAL_DEGREES"], p["LATITUDE_DECIMAL_DEGREES"]
        if not kind:
            other[p["ENTITY_TYPE"]] += 1
            continue
        if not name or x is None or not square.contains(Point(x, y)) or names.home(name) or HOME.fullmatch(name) or (name, kind, round(x, 2), round(y, 2)) in had:
            continue
        had.add((name, kind, round(x, 2), round(y, 2)))
        places.append(({"name": name, "kind": kind}, Point(x, y)))
    for o in [*[n for n in osm["node"].values() if n.get("tags")], *every]:
        t = o["tags"]
        kind = "Viewpoint" if t.get("tourism") == "viewpoint" else "Falls" if t.get("waterway") == "waterfall" else "Summit" if t.get("natural") == "peak" else "Cave" if t.get("natural") == "cave_entrance" else "Arch" if t.get("natural") == "arch" else ""
        g = at(o) if kind and t.get("name") and not names.home(t["name"]) and not HOME.fullmatch(t["name"]) and t.get("access") not in NOBODY else None
        if g is not None and frame.contains(g):
            q = deg(g)
            if (t["name"], kind, round(q.x, 2), round(q.y, 2)) not in had:
                places.append(({"name": t["name"], "kind": kind}, q))
    write("places", places)
    print("   kinds of names left out:", dict(other.most_common(8)))
    areas.fetched("roads", osm_day())
    areas.fetched("trails", osm_day())


def osm_day():
    with open(os.path.expanduser("~/.cache/trailcheat/ontario.json")) as f:
        return json.load(f)["date"][:10]


if __name__ == "__main__":
    if not areas.ONTARIO:
        raise SystemExit("AREA is not a square in Ontario")
    main()
