#!/usr/bin/env python3
"""Which lines count as listed by the Hatfield-McCoy trails' own list ("listed"): made-up lines beside a made-up list, no network.

    ~/.cache/trailcheat/venv/bin/python tools/test_listed.py
"""
import contextlib
import io
import os
import sys

os.environ["AREA"] = "loganwv"
import areas            # noqa: E402
import build_routes     # noqa: E402
import fetch_roads      # noqa: E402
import fetch_trails     # noqa: E402
import montana          # noqa: E402
import washington       # noqa: E402
import west_virginia    # noqa: E402

WV, KY = (-82.05, 37.78), (-82.55, 37.78)      # both in the square's box widened below; the first in West Virginia, the second in Kentucky


def line(at, start, end, beside=0, turn=None):
    """East for (end - start) metres; after `turn` metres it goes north."""
    out = []
    for x in range(start, end + 1, 20):
        east, north = (x, 0) if turn is None or x <= turn else (turn, x - turn)
        out.append([at[0] + east / 88000, at[1] + (beside + north) / 111000])
    return out


def run(listed, osm=(), usgs=()):
    names = {"trailName": "", "trailNumber": "12", "trailSystem": "Rockhouse Trail System", "mgmtArea": "", "trailStatus": "Open", "atv": "Yes", "dirtbike": "Yes", "UTV": "Yes"}
    montana.everything = lambda url, *a, **k: [{"attributes": names, "geometry": {"paths": [x]}} for x in listed] if url == west_virginia.TRAILS else []
    fetch_roads.arcgis = lambda url, *a, **k: [{"properties": {"name": n}, "geometry": {"type": "LineString", "coordinates": x}} for n, x in usgs] if url == fetch_trails.TRAILS else []
    fetch_roads.overpass = lambda q: [] if '"^(cycleway)$"' in q else [{"tags": t, "geometry": [{"lon": x, "lat": y} for x, y in g]} for t, g in osm]
    washington.wilderness = lambda: []
    areas.east = lambda what: [west_virginia.trails] if what == "trails" else []
    got = {}
    fetch_trails.save = got.__setitem__
    areas.fetched = lambda *a: None
    with contextlib.redirect_stdout(io.StringIO()):
        fetch_trails.main()
    out = []
    for f in got["trails"]:
        p, c = f["properties"], f["geometry"]["coordinates"]
        if any(key in p for key in ("more",)):
            raise SystemExit("a working key was left in the file")
        metres = sum((((b[0] - a[0]) * 88000) ** 2 + ((b[1] - a[1]) * 111000) ** 2) ** 0.5 for a, b in zip(c, c[1:]))
        out.append((p.get("listed", "-"), bool(p.get("motor")), p.get("park", "-"), "by" in p, bool(build_routes.official(p)), round(metres / 100)))
    return sorted(out)


L = "hatfield"
named = {"name": "Rockhouse Trail 12", "highway": "path"}
CASES = [      # (listed, motor, park, has "by", counts for the planner, length in 100 m)
    ("the list's own line", run([line(WV, 0, 1000)]), [(L, True, L, True, True, 10)]),
    ("a copy that lies on it: only the list's line is drawn", run([line(WV, 0, 1000)], osm=[(named, line(WV, 0, 1000, 8))]), [(L, True, L, True, True, 10)]),
    ("the copy came first, from USGS", run([line(WV, 0, 1000)], usgs=[("Rockhouse 12", line(WV, 0, 1000, 8))]), [(L, True, L, True, True, 10)]),
    ("a copy with a spur of 400 m: the spur is not listed", run([line(WV, 0, 1000)], usgs=[("Rockhouse 12", line(WV, 0, 1400, 8, 1000))]), [("-", True, L, True, False, 4), (L, True, L, True, True, 10)]),
    ("a namesake in Kentucky, alone", run([line(WV, 0, 1000)], osm=[(named, line(KY, 0, 1000))]), [("-", False, "-", False, False, 10), (L, True, L, True, True, 10)]),
    ("an OpenStreetMap path with the name, in West Virginia, not on the list", run([line(WV, 0, 1000)], osm=[(named, line(WV, 0, 1000, 3000))]), [("-", False, L, False, False, 10), (L, True, L, True, True, 10)]),
    ("a foot path that only crosses it", run([line(WV, 0, 1000)], osm=[({"name": "Pine", "highway": "path"}, [[WV[0] + 500 / 88000, WV[1] + y / 111000] for y in range(-500, 501, 20)])]), [("-", False, "-", False, False, 10), (L, True, L, True, True, 10)]),
]
wrong = 0
for what, found, want in CASES:
    near = len(found) == len(want) and all(a[:5] == b[:5] and abs(a[5] - b[5]) <= 1 for a, b in zip(found, sorted(want)))
    if not near:
        wrong += 1
        print("WRONG:", what, "\n  want", sorted(want), "\n  got ", found)
print("listed trails:", len(CASES) - wrong, "of", len(CASES), "cases right")
sys.exit(1 if wrong else 0)
