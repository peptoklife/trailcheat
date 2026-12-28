"""Lines over open water (Ontario, 28 Dec 2026): a road or trail is let across a lake or river only where a crossing is on record.

    AREA=muskoka ~/.cache/trailcheat/venv/bin/python tools/crossings.py      lists what is cut in a square, and what is kept because of the photo

Old road surveys are in OpenStreetMap as they were imported in 2009, with roads that were planned and never built ("Douro Third Line" runs 800 m through Katchewanooka Lake),
and winter trails cross lakes on the ice. That a line is drawn there proves nothing. On record means, in OpenStreetMap: a bridge, ford, ferry, tunnel, embankment, pier or dam.
A numbered highway or another main road (tertiary and up) counts too, also for the path beside it. data/ontario_crossings.json holds those that were looked at on the aerial photo.
A crossing: more than 100 m over water in one go, more than 25 m from the shore somewhere. A shore road drawn a little out in the water is not one.
Used by ontario.py (map) and build_routes.py (planner). Test: tools/test_crossings.py.
"""
import json
import math
import os
import re
import warnings

import areas

warnings.filterwarnings("ignore", category=DeprecationWarning)
LONG, FAR = 100, 25                 # metres
MAIN = re.compile("motorway|trunk|primary|secondary|tertiary")
# The middle of each crossing with solid ground, a pier or a bridge under it on the province's photo, though nobody wrote that down, with the photo's year (data/ontario_crossings.json):
# most are old railway beds that are trails now (K&P, Cataraqui, Hastings Heritage, Seguin), causeways to islands, and ground that the lake records take for water.
# Where the photo leaves a doubt the line stays out ("doubt" in that file).
with open(os.path.join(areas.ROOT, "data", "ontario_crossings.json"), encoding="utf-8") as f:
    CHECKED = [(*r["at"], r["name"]) for r in json.load(f)["solid"]]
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
