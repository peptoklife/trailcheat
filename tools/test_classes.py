#!/usr/bin/env python3
"""tools/mvum_classes.py must add classes and never take away what Idaho Parks' list shuts out, on made-up routes: python3 tools/test_classes.py"""
import base64
import collections
import json
import sys

import build_routes as B
import mvum_classes as C

YEAR, SUMMER = "01/01-12/31", "06/01-09/30"
HERE, THERE = [[-115, 45], [-115, 45.01]], [[-115.01, 45], [-115.01, 45.01]]         # two roads 800 m apart
line = lambda pts: {"type": "LineString", "coordinates": pts}


def signed(out, v):
    B.number(out, 2 * v if v >= 0 else -2 * v - 1)


def packed(recs, roads):
    """A planner's file with these records and roads: (line, number of its record)."""
    nodes, edges, x, y, last = bytearray(), bytearray(), -115 * B.ROUND, 45 * B.ROUND, 0
    for pts, _ in roads:
        for q in (pts[0], pts[-1]):
            to = round(q[0] * B.ROUND), round(q[1] * B.ROUND)
            signed(nodes, to[0] - x), signed(nodes, to[1] - y)
            x, y = to
    for i, (_, rec) in enumerate(roads):
        B.number(edges, 2 * i - last), signed(edges, 1), B.number(edges, 0), B.number(edges, 0), B.number(edges, rec + 1)
        edges.append(0)
        B.number(edges, 1112), B.number(edges, 0)
        last = 2 * i
    return {"box": [-115, 45], "count": [2 * len(roads), len(roads)], "recs": recs, "nodes": base64.b64encode(nodes).decode(), "edges": base64.b64encode(edges).decode()}


def said(d):
    """The record of each road."""
    b, at, out = base64.b64decode(d["edges"]), [0], []
    for _ in range(d["count"][1]):
        C.number(b, at), C.signed(b, at), C.number(b, at), C.number(b, at)
        out.append(d["recs"][C.number(b, at) - 1])
        at[0] += 1
        C.number(b, at), C.number(b, at)
    return out


wrong = n = 0


def same(what, got, want):
    global wrong, n
    n += 1
    if got != want:
        wrong += 1
        print("WRONG:", what, "\n  want", want, "\n  got ", got)


# ---- The words of a route
class Found:
    find = staticmethod(lambda key, g: {"jeep": YEAR, "wide": YEAR})


def words(**p):
    f = {"type": "Feature", "properties": {"id": "1", "symbol": "2", "car": SUMMER, **p}, "geometry": line(HERE)}
    p = C.layer(json.dumps({"type": "FeatureCollection", "features": [f]}), Found, collections.Counter())["features"][0]["properties"]
    return p.get("jeep"), p.get("wide")


same("a route without words gets its classes", words(), (YEAR, YEAR))
same("Idaho Parks' shorter season for jeeps stays", words(jeep=SUMMER, state="Seasonal", differ="Idaho Parks lists less. The stricter is shown."), (SUMMER, None))
same("jeeps that Idaho Parks shut out stay out", words(state="Motorcycles only", differ="Idaho Parks lists less."), (None, None))
same("a doubt of one machine is enough", words(doubt="u"), (None, None))
same("words of another source do not count", words(differ="The county lists more."), (YEAR, YEAR))

# ---- The planner's records
route = lambda pts, **p: ("R", {"properties": {"name": "PALOUSE DIVIDE", "symbol": "2", "car": SUMMER, "motorcycle": SUMMER, "atv": SUMMER, **p}, "geometry": line(pts)})
rec = lambda f: B.mvum_record("R", f[1]["properties"])
plain, jeep, parks = route(HERE), route(THERE, jeep=YEAR), route(THERE, differ="Idaho Parks lists less.", doubt="u")
d, _ = C.split(packed([rec(plain)], [(HERE, 0), (THERE, 0)]), [plain, jeep])
same("one record for two routes becomes two, each road the nearer", said(d), [rec(plain), rec(jeep)])
same("a second run changes nothing", C.split(d, [plain, jeep])[0], d)
before = packed([rec(plain), rec(parks)], [(HERE, 1), (THERE, 1)])
same("a road keeps its limit though a route without one is nearer", said(C.split(before, [plain, parks])[0]), [rec(parks), rec(parks)])
same("... and also when no route of the area carries it", said(C.split(before, [plain])[0]), [rec(parks), rec(parks)])
same("nothing to change: the file as it was", C.split(packed([rec(parks), rec(plain)], [(THERE, 0), (HERE, 1)]), [plain, parks])[0]["recs"], [rec(parks), rec(plain)])
single = lambda pts, **p: ("trails", {"properties": {"name": "", "motor": True, "use": "ATV trail", "note": "BLM: Only vehicles 50 inches wide or less", **p}, "geometry": line(pts)})
free, shut = single(HERE, via="S"), single(THERE, via="S", state="Vehicles 50 inches or less")
row = lambda f: B.blm_record("trails", f[1]["properties"])
same("made-up BLM lines differ only by the limit", C.limits(row(shut)) > C.limits(row(free)), True)
same("a BLM trail keeps its limit", said(C.split(packed([row(free), row(shut)], [(HERE, 1), (THERE, 1)]), [free, shut])[0]), [row(shut), row(shut)])

print("vehicle classes:", n - wrong, "of", n, "cases right")
sys.exit(1 if wrong else 0)
