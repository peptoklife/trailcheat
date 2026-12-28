#!/usr/bin/env python3
"""Fetch named roads, main roads and named creeks from OpenStreetMap for the map area and
save them as data/osm_names.geojson. Standard library only. Data © OpenStreetMap contributors.

    python3 tools/fetch_osm_names.py
"""
import json
import os

import areas
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX = (areas.BOX[1], areas.BOX[0], areas.BOX[3], areas.BOX[2])  # south, west, north, east (20 mile maps)
MAIN = {"motorway", "trunk", "primary", "secondary", "tertiary"}
Q = f"""[out:json][timeout:240];
(
  way["highway"~"^(motorway|trunk|primary|secondary|tertiary)$"]({BOX[0]},{BOX[1]},{BOX[2]},{BOX[3]});
  way["highway"]["name"]({BOX[0]},{BOX[1]},{BOX[2]},{BOX[3]});
  way["waterway"~"^(river|stream)$"]["name"]({BOX[0]},{BOX[1]},{BOX[2]},{BOX[3]});
);
out tags geom;"""


def joined(feats):
    """Main roads in a town come in hundreds of short pieces with one name: pieces that share an end become one line."""
    town, out, ends = [], [], {}
    for f in feats:
        c = f["geometry"]["coordinates"]
        (town if f["properties"]["kind"] == "main" and areas.in_metro(c[0]) and areas.in_metro(c[-1]) else out).append(f)
    def key(f, p):
        return (f["properties"].get("name"), f["properties"].get("ref"), *p)
    for i, f in enumerate(town):
        c = f["geometry"]["coordinates"]
        for p in (c[0], c[-1]):
            ends.setdefault(key(f, p), []).append(i)
    used = set()
    for i, f in enumerate(town):
        if i in used:
            continue
        used.add(i)
        line = list(f["geometry"]["coordinates"])
        for turn in (0, 1):                    # on from the last point, then from the first
            while line[0] != line[-1]:
                at = ends[key(f, line[-1])]
                more = [k for k in at if k not in used]
                if len(at) != 2 or not more:   # an end, or a place where three pieces meet
                    break
                used.add(more[0])
                c = town[more[0]]["geometry"]["coordinates"]
                line += c[1:] if c[0] == line[-1] else c[-2::-1]
            line.reverse()
        out.append({**f, "geometry": {"type": "LineString", "coordinates": line}})
    return out


def main():
    import fetch_roads
    els = fetch_roads.overpass(Q)
    feats = []
    for e in els:
        t = e.get("tags", {})
        pts = [[round(p["lon"], 6), round(p["lat"], 6)] for p in e.get("geometry", [])]
        if len(pts) < 2:
            continue
        if areas.GRIDDED and t.get("highway") in ("residential", "living_street", "service") and areas.in_metro(pts[0]):
            continue  # town streets in the Boise metro box are left to the base map (areas.METRO)
        if "waterway" in t:
            kind = "water"
        elif t.get("highway") in MAIN:
            kind = "main"
        elif t.get("highway") in ("path", "footway", "bridleway", "cycleway", "steps"):
            if not t.get("name") or t.get("indoor") not in (None, "no"):
                continue
            kind = "path"  # trails come from the trails layer; tools/trail_names.py takes their names from here
        else:
            kind = "street"
        props = {"kind": kind}
        if t.get("name"):
            props["name"] = t["name"]
        if t.get("ref"):
            props["ref"] = t["ref"]
        if t.get("highway") == "track":
            props["track"] = True   # a road over open ground: fetch_roads.py finds its line, agencies first; only its name comes from here
        if kind in ("street", "path") and t.get("alt_name"):
            props["also"] = t["alt_name"]
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "LineString", "coordinates": pts}})
    if areas.GRIDDED:
        feats = joined(feats)
    out = os.path.join(areas.DATA, "osm_names.geojson")
    with open(out, "w") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, separators=(",", ":"))
    kinds = {}
    for ft in feats:
        kinds[ft["properties"]["kind"]] = kinds.get(ft["properties"]["kind"], 0) + 1
    print(len(feats), "features", kinds, f"{os.path.getsize(out) / 1e6:.2f} MB")
    areas.fetched("names", fetch_roads.osm_day())


if __name__ == "__main__":
    main()
