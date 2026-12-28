#!/usr/bin/env python3
"""State lines for the squares that lie in more than one state -> layers/borders.json, so that a popup says the rule of the state you tapped in.

    python3 tools/build_borders.py           writes the file
    python3 tools/build_borders.py --check   tells whether it is up to date

From data/state_lines.geojson (US Census Bureau, TIGERweb, a work of the US government), cut to each square and thinned to about 90 m. js/map.js (statesAt)
names both states within about 400 m of the line, and in a square that is not in the file: then every state of the square is named, as before.
tools/build_state_pages.py runs this, so a new square gets its line by itself once every one of its states has an outline."""
import json
import os
import sys

from shapely.geometry import box, shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "layers", "borders.json")


def build():
    with open(os.path.join(ROOT, "data", "state_lines.geojson")) as f:
        lines = {x["properties"]["state"]: shape(x["geometry"]).buffer(0) for x in json.load(f)["features"]}
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    out, lost = {}, {}
    for a in areas["areas"] if isinstance(areas, dict) else areas:
        states = a.get("states", [])
        if len(states) < 2 or a.get("country", "United States") != "United States":
            continue
        missing = [s for s in states if s not in lines]
        if missing:
            lost[a["id"]] = missing
            continue
        w, s, e, n = a["box"]
        ground, mine = box(w - 0.01, s - 0.01, e + 0.01, n + 0.01), {}
        for code in states:
            part = lines[code].intersection(ground).simplify(0.0008)
            polygons = [p for p in getattr(part, "geoms", [part]) if p.geom_type == "Polygon"]
            # rings, holes too: a spot is inside when it is inside an odd number of them
            mine[code] = [[round(v, 4) for q in ring.coords for v in q] for p in polygons for ring in (p.exterior, *p.interiors)]
        out[a["id"]] = mine
    return out, lost


def main():
    out, lost = build()
    text = json.dumps({"v": 1, "areas": out}, separators=(",", ":")) + "\n"
    old = open(OUT).read() if os.path.exists(OUT) else ""
    if lost:
        print("No outline for a state, so every state of the square is named:", ", ".join(f"{k} ({' '.join(v)})" for k, v in sorted(lost.items())))
    if "--check" in sys.argv:
        print("layers/borders.json is right" if old == text else "layers/borders.json is old: run tools/build_borders.py")
        return old != text
    with open(OUT, "w") as f:
        f.write(text)
    print(f"{len(out)} border squares, {len(text) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
