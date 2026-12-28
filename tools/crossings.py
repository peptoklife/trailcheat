"""Lines over open water (Ontario, 28 Dec 2026): a road or trail is let across a lake or river only where a crossing is on record.

    AREA=muskoka ~/.cache/trailcheat/venv/bin/python tools/crossings.py      lists what is cut in a square, and what is kept because of the photo

Old road surveys are in OpenStreetMap as they were imported in 2009, with roads that were planned and never built ("Douro Third Line" runs 800 m through Katchewanooka Lake),
and winter trails cross lakes on the ice. That a line is drawn there proves nothing. On record means, in OpenStreetMap: a bridge, ford, ferry, tunnel, embankment, pier or dam.
A numbered highway or another main road (tertiary and up) counts too, also for the path beside it. CHECKED holds the few that were looked at on the aerial photo.
A crossing: more than 100 m over water in one go, more than 25 m from the shore somewhere. A shore road drawn a little out in the water is not one.
Used by ontario.py (map) and build_routes.py (planner). Test: tools/test_crossings.py.
"""
import json
import math
import re
import warnings

import areas

warnings.filterwarnings("ignore", category=DeprecationWarning)
LONG, FAR = 100, 25                 # metres
MAIN = re.compile("motorway|trunk|primary|secondary|tertiary")
# The middle of each crossing with solid ground, a pier or a bridge under it on the province's photo, though nobody wrote that down (all 126 in 39 squares looked at on 28 Dec 2026):
# most are old railway beds that are trails now (K&P, Cataraqui, Hastings Heritage, Seguin), causeways to islands, and ground that the lake records take for water.
CHECKED = [       # by square; the name is only there to find it again
    (-78.63503, 45.17888, "Lipsy Lake Drive"), (-78.6338, 45.17974, "Lipsy Lake Drive"), (-78.45299, 45.13379, "West Settlement Road"), (-78.45346, 45.13491, "West Settlement Road"),      # algonquin
    (-78.12067, 45.1386, "Africa Trail"), (-77.86939, 45.18184, "Hastings Heritage Trail"), (-77.68372, 45.47867, "Mask Island Drive"), (-78.06065, 45.36168, "McKenzie Lake Road"),      # bancroft
    (-77.75697, 45.22806, "New Carlow Road"), (-77.8297, 45.55164, "Trail B"),      # bancroft
    (-77.71746, 44.87397, "Brinklow to Coe Hill Trail"), (-77.97598, 44.64907, "Fire Route 90"), (-77.64028, 44.54597, "Hastings Heritage Trail"), (-77.69353, 44.87294, "Hastings Heritage Trail"),      # bancroftsouth
    (-77.53893, 44.636, "Hastings Heritage Trail"), (-77.55309, 44.66938, "Hastings Heritage Trail"), (-77.60805, 44.81779, "Hastings Heritage Trail"), (-77.90569, 44.66969, "Multiuse Trail"),      # bancroftsouth
    (-77.48333, 44.52679, "Riggs Road"),      # bancroftsouth
    (-77.64186, 45.75465, "track"),      # barroncanyon
    (-77.21953, 44.70356, "Deer Rock Lake Road"), (-76.80047, 44.58265, "Fourth Lake Road"), (-76.87564, 44.87619, "Greer Road"), (-77.22544, 44.8214, "Hughes Landing Road"),      # bonecho
    (-76.68642, 44.84015, "K&P Trail"), (-76.66262, 44.68303, "K&P Trail"), (-76.66195, 44.68657, "K&P Trail"), (-76.68939, 44.74171, "K&P Trail"),      # bonecho
    (-77.23827, 44.51665, "Trans Canada Trail"), (-77.09362, 44.65752, "Trans Canada Trail"), (-76.59857, 44.81491, "path"),      # bonecho
    (-77.14771, 45.20179, "Flying Club Road"),      # calabogie
    (-78.21348, 44.13034, "Close Point Road"), (-78.20101, 44.43084, "Douro Third Line"),      # ganaraska
    (-78.41822, 44.49586, "Kawartha Hideaway Road"), (-78.3106, 45.04847, "Trappers Trail Road"), (-78.62624, 44.85618, "cycleway"), (-78.6006, 44.92405, "cycleway"),      # haliburton
    (-79.40012, 45.4685, "Fern Glen Road"), (-79.76775, 45.39013, "Seguin Trail / Park-to-Park Trail"), (-79.81774, 45.35545, "Seguin Trail / Park-to-Park Trail"),      # huntsvilleon
    (-81.89753, 45.99398, "Old Highway 6"), (-81.90348, 45.99258, "Old Highway 6"),      # killarneywest
    (-76.52433, 44.44985, "Cataraqui Trail"), (-76.46619, 44.48553, "Cataraqui Trail"), (-76.53028, 44.44164, "Cataraqui Trail"),      # kingston
    (-81.40554, 44.99816, "Gauleys Bay Road"), (-81.3855, 44.993, "Government Dock Road"), (-81.2558, 44.55572, "High Hill Road"), (-81.29267, 44.77954, "Ice Hut Lane"),      # lionshead
    (-81.35768, 44.95816, "Parker Island Road"), (-81.13488, 44.74504, "footway"), (-81.37454, 44.50145, "path"), (-81.33629, 44.52816, "track"),      # lionshead
    (-79.71213, 44.91958, "Hungry Bay Road"), (-79.75487, 44.79549, "Potato Island Road"), (-79.08173, 44.51559, "Simcoe Street"),      # muskoka
    (-79.29779, 42.89666, "service"), (-79.30059, 42.89604, "service"),      # niagara
    (-77.7479, 44.43072, "Dewey Road"), (-77.55295, 44.40838, "Trans Canada Trail"), (-77.79076, 44.43955, "path"),      # northumberland
    (-79.91984, 45.48464, "Manitou Drive"), (-79.87422, 45.32777, "Seguin Trail / Park-to-Park Trail"),      # parrysound
    (-76.39583, 44.54465, "Cataraqui Trail"), (-76.34466, 44.57257, "Cataraqui Trail"), (-76.58542, 44.72036, "Oak Bluffs Road"), (-76.44558, 44.84754, "Old Brooke Road"),      # perthon
    (-76.17563, 44.72096, "R30 Road"), (-75.81306, 45.04663, "Trail A104/Rideau Trail"), (-76.44562, 44.84656, "path"),      # perthon
    (-79.45649, 46.13715, "Callander Trail"), (-79.39675, 46.17369, "Hart Road"), (-79.33316, 46.15186, "Hills Siding Road"),      # restoule
    (-84.07783, 46.32532, "Pine Island Road"), (-84.07572, 46.32777, "Pine Island Road"), (-84.07481, 46.32401, "Pine Island Road"), (-84.34446, 46.51171, "path"),      # saultstemarie
    (-84.0795, 46.3307, "residential"), (-84.07795, 46.33468, "residential"), (-84.07716, 46.33275, "residential"), (-84.07468, 46.3214, "residential"),      # saultstemarie
    (-84.07393, 46.3217, "residential"), (-84.07392, 46.32248, "residential"),      # saultstemarie
    (-89.33378, 48.42811, "footway"), (-89.20818, 48.34361, "track"),      # sleepinggiant
    (-80.58813, 46.72105, "Kukagami Lake Road"), (-80.64654, 46.65317, "track"), (-81.27556, 46.63111, "unclassified"),      # sudbury
    (-81.58007, 45.19196, "Wild Garden Trail"),      # tobermory
    (-79.66567, 43.44, "Pier Walkway"), (-79.5396, 43.83476, "footway"),      # toronto
    (-76.29886, 44.5975, "Cataraqui Trail"), (-76.28443, 44.60526, "Cataraqui Trail"), (-81.27018, 44.7577, "Sugarbush Road"), (-81.63237, 46.1205, "footway"),      # perthon, lionshead, killarneywest
]
DRY = [(-84.0768, 46.3272, 700, "Pine Island near Sault Ste. Marie: the record of Lake Huron has no hole for it"),
       (-79.5405, 43.8358, 200, "a flood basin in Vaughan: a dry meadow with paths on the photo")]          # ground inside a lake: longitude, latitude, metres around it


def on_record(t):
    """Do these tags say that something carries the line over the water?"""
    return any(t.get(k, "no") != "no" for k in ("bridge", "ford", "tunnel", "embankment")) or t.get("route") == "ferry" \
        or t.get("man_made") in ("bridge", "embankment", "pier", "breakwater", "dyke", "groyne") or t.get("waterway") in ("dam", "weir", "lock_gate") \
        or bool(MAIN.match(t.get("highway", "")))


class Water:
    """lakes: polygons, held: [(line, tags)] of the crossings on record, all in metres. checked: points."""

    def __init__(self, lakes, held, checked=()):
        from shapely import STRtree, ops
        self.ops, self.lakes = ops, [x for x in lakes if x.area > 5000]
        self.held = [g.buffer(15) for g in held]
        self.checked = list(checked)
        self.lake_tree, self.held_tree = STRtree(self.lakes), STRtree(self.held)

    def bare(self, lines):
        """The crossings with nothing on record, as lines in metres. Give all lines of a kind at once: a crossing can be cut into several."""
        wet = {}
        for g in lines:
            for i in self.lake_tree.query(g, predicate="intersects"):
                x = g.intersection(self.lakes[i])
                near = [self.held[j] for j in self.held_tree.query(x)]
                wet.setdefault(int(i), []).extend(y for y in pieces(x.difference(self.ops.unary_union(near)) if near else x) if y.length > 1)
        out = []
        for i, some in wet.items():
            one = self.ops.unary_union(some)
            shore = self.lakes[i].boundary
            runs = [z for z in pieces(self.ops.linemerge(one) if one.geom_type == "MultiLineString" else one)
                    if all(z.interpolate(.5, normalized=True).distance(p) > max(60, z.length / 4) for p in self.checked)]
            while runs:                                 # a side path in the middle of the lake does not make two short crossings of a long one
                net, more = [runs.pop()], True
                while more:
                    more = [z for z in runs if any(z.distance(x) < .5 for x in net)]
                    net += more
                    runs = [z for z in runs if not any(z is m for m in more)]
                x0, y0, x1, y1 = self.ops.unary_union(net).bounds
                if max(math.hypot(x1 - x0, y1 - y0), net[0].length if len(net) == 1 else 0) > LONG:
                    out += [z for z in net if max(shore.distance(z.interpolate(k / 20, normalized=True)) for k in range(21)) > FAR]
        return out


def pieces(g):
    return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "LineString" and not x.is_empty]


def cut(line, bare, left=30):
    """The parts of a line that are not over such a crossing."""
    near = [z.buffer(4) for z in bare if z.intersects(line.envelope)]
    if not near:
        return [line]
    from shapely import ops
    over = ops.unary_union(near)
    return [line] if line.intersection(over).length < left else [x for x in pieces(line.difference(over)) if x.length > 5]


def square(ways, spots, extra, metres):
    """What is known of the square: ways {id: {"nodes", "tags"}}, spots {id: [lon, lat, ...]}, extra: osm_local.read() with the waters. -> (Water, the bare crossings of its own roads and paths)"""
    from shapely import build_area, make_valid
    from shapely.geometry import LineString, MultiLineString, Point, Polygon
    dots = extra["node"]

    def ring(w):
        return [(dots[i]["lon"], dots[i]["lat"]) for i in w.get("nodes", []) if "lon" in dots.get(i, {})]

    def area(o):
        if o["type"] == "way":
            c = ring(o)
            return make_valid(metres(Polygon(c))) if len(c) > 3 and c[0] == c[-1] else None
        some = [LineString(c) for kind, i in o.get("members", []) if kind == "way" and i in extra["way"] and len(c := ring(extra["way"][i])) > 1]
        out = build_area(MultiLineString(some)) if some else None
        return make_valid(metres(out)) if out is not None and not out.is_empty else None

    lakes = [y for k in ("way", "relation") for o in extra[k].values() if o.get("tags", {}).get("natural") == "water" and (g := area(o)) is not None
             for x in getattr(g, "geoms", [g]) for y in getattr(x, "geoms", [x]) if y.geom_type == "Polygon"]
    held, roads = [], []
    for w in ways.values():
        c = [spots[i][:2] for i in w.get("nodes", []) if i in spots]
        if len(c) > 1:
            t = w.get("tags", {})
            if on_record(t):
                held.append(metres(LineString(c)))
            elif t.get("highway"):
                roads.append(metres(LineString(c)))
    held += [metres(LineString(c)) for w in extra["way"].values() if on_record(w.get("tags", {})) and len(c := ring(w)) > 1]
    for x, y, r, _ in DRY:
        if areas.BOX[0] < x < areas.BOX[2] and areas.BOX[1] < y < areas.BOX[3]:
            spot = metres(Point(x, y)).buffer(r)
            lakes = [z for g in lakes for z in ([g] if not g.intersects(spot) else [p for p in getattr(g.difference(spot), "geoms", [g.difference(spot)]) if p.geom_type == "Polygon"])]
    water = Water(lakes, held, [metres(Point(p[:2])) for p in CHECKED if areas.BOX[0] - .1 < p[0] < areas.BOX[2] + .1 and areas.BOX[1] - .1 < p[1] < areas.BOX[3] + .1])
    return water, water.bare(roads)


def flat():
    """(to metres, back) around the middle of the square, as in ontario.py."""
    import pyproj
    from shapely import ops
    x0, y0 = (areas.BOX[0] + areas.BOX[2]) / 2, (areas.BOX[1] + areas.BOX[3]) / 2
    crs = pyproj.CRS.from_proj4(f"+proj=laea +lat_0={y0} +lon_0={x0} +datum=WGS84 +units=m")
    there, back = pyproj.Transformer.from_crs(4326, crs, always_xy=True).transform, pyproj.Transformer.from_crs(crs, 4326, always_xy=True).transform
    return lambda g: ops.transform(there, g), lambda g: ops.transform(back, g)


def planner(raw, spots):
    """For build_routes.py: is the piece from one point to the next over water with nothing on record? None where there is no such water."""
    import ontario
    import osm_local
    from shapely import STRtree
    from shapely.geometry import LineString
    metres = flat()[0]
    bare = square(raw["ways"], spots, osm_local.read(areas.BOX, ontario.EXTRA), metres)[1]
    if not bare:
        return None
    over = [z.buffer(4) for z in bare]
    tree = STRtree(over)

    def wet(a, b):
        g = metres(LineString([a, b]))
        near = [over[i] for i in tree.query(g, predicate="intersects")]
        return any(g.intersection(z).length > min(20, g.length / 2) for z in near)
    print(f"{areas.AREA}: {len(bare)} crossings of water with no bridge or ferry on record are left out, {sum(z.length for z in bare) / 1000:.1f} km")
    return wet


if __name__ == "__main__":
    import build_routes
    import ontario
    import osm_local
    raw = build_routes.fetch()
    to, fro = flat()
    for z in square(raw["ways"], {int(k): v for k, v in raw["nodes"].items()}, osm_local.read(areas.BOX, ontario.EXTRA), to)[1]:
        p = fro(z.interpolate(.5, normalized=True))
        print(json.dumps({"area": areas.AREA, "metres": round(z.length), "at": [round(p.x, 5), round(p.y, 5)]}))
