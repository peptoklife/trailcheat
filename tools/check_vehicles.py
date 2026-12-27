#!/usr/bin/env python3
"""Do the popup, "What are you driving?" and the planner say what the Forest Service's own record says? Two steps:

    python3 tools/check_vehicles.py --ask sample.json      pick routes at random from the finished files (40 in each of 10 states, and 150 more among
                                                           those with no dates for passenger cars) and ask the service for the record at the middle of each
    node tools/check_vehicles.js sample.json               compare; it exits with 1 when something differs

Each route is asked for by its place, one small question at a time. Nothing of tools/mvum_classes.py is used to find it, so this tests that too."""
import json
import math
import os
import random
import sys

import build_routes
import mvum_classes
import storage

STATES = "OR ID MT CO UT CA AZ NM WY WA SD NV NH".split()
FIELDS = ("id,name,symbol,mvum_symbol_name,forestname,passengervehicle,passengervehicle_datesopen,highclearancevehicle,highclearancevehicle_datesopen,"
          "fourwd_gt50inches,fourwd_gt50_datesopen,atv,atv_datesopen,motorcycle,motorcycle_datesopen")


def middle(g):
    line = max(build_routes.lines(g), key=lambda c: sum(math.dist(a, b) for a, b in zip(c, c[1:])))
    left = sum(math.dist(a, b) for a, b in zip(line, line[1:])) / 2
    for a, b in zip(line, line[1:]):
        d = math.dist(a, b)
        if left <= d and d:
            return [a[0] + (b[0] - a[0]) * left / d, a[1] + (b[1] - a[1]) * left / d]
        left -= d
    return line[0]


def main():
    out, dice = sys.argv[sys.argv.index("--ask") + 1], random.Random(20261227)
    routes = {}
    for a in json.loads(storage.read("layers", "areas.json")):
        state = (a.get("states") or ["OR"])[0]
        if state not in STATES:
            continue
        for n in mvum_classes.NAMES:
            if n in a["files"]:
                with open(mvum_classes.folder(a) + "/" + n + ".json") as f:
                    for i, x in enumerate(json.load(f)["features"]):
                        routes.setdefault(state, []).append((a["id"], n, i, x))
    states = [s for s in STATES if len(routes.get(s, ())) >= 40][:10]
    pick = [(s, "random", *r) for s in states for r in dice.sample(routes[s], 40)]
    rest = [(s, *r) for s in states for r in routes[s] if not r[3]["properties"].get("car") and r[3]["properties"].get("symbol") in ("1", "2", "3", "4", "5", "6", "11", "12")]
    pick += [(s, "no passenger car", *r) for s, *r in dice.sample(rest, 150)]
    said = []
    if os.path.exists(out + ".part"):                    # goes on where an earlier run lost the service
        with open(out + ".part") as f:
            said = json.load(f)
        if [(s["area"], s["layer"], s["n"], s["ours"]) for s in said] != [(a, n, i, f["properties"]) for _, _, a, n, i, f in pick[:len(said)]]:
            said = []
    for state, why, area, layer, i, f in pick[len(said):]:
        (x, y), p = middle(f["geometry"]), f["properties"]
        got = mvum_classes.ask(mvum_classes.NAMES[layer], geometry=f"{x - .0004:.6f},{y - .0004:.6f},{x + .0004:.6f},{y + .0004:.6f}", geometryType="esriGeometryEnvelope",
                               inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields=FIELDS, geometryPrecision=6, f="geojson")["features"]
        near = sorted((round(mvum_classes.away({"type": "LineString", "coordinates": [[x, y], [x + 1e-6, y]]}, [g["geometry"]]), 1), n, g["properties"])
                      for n, g in enumerate(got) if (g["properties"]["id"] or "") == (p.get("id") or "") and g.get("geometry"))
        said.append({"state": state, "why": why, "area": area, "layer": layer, "n": i, "at": [round(x, 5), round(y, 5)], "ours": p,
                     "records": [r for d, _, r in near if d <= near[0][0] + 3]})
        if len(said) % 10 == 0:
            with open(out + ".part", "w") as f:
                json.dump(said, f)
        if len(said) % 50 == 0:
            print(len(said), "of", len(pick), flush=True)
    with open(out, "w") as f:
        json.dump(said, f)
    os.path.exists(out + ".part") and os.remove(out + ".part")
    print(len(said), "routes,", sum(not s["records"] for s in said), "with no record of that number there now")


if __name__ == "__main__":
    main()
