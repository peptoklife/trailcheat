#!/usr/bin/env python3
"""Which copies of a trail fetch_trails.py takes for motor trails: made-up lines beside a made-up state motor trail, no network.

    python3 tools/test_motor.py
"""
import contextlib
import io
import os
import sys

os.environ["AREA"] = "berlinnh"
import build_layers     # noqa: E402
import fetch_roads      # noqa: E402
import fetch_trails     # noqa: E402
import new_hampshire    # noqa: E402
import vermont          # noqa: E402
import washington       # noqa: E402

NO3, NO2, BLANK, ATV = ("N", "N", "N"), ("N", "N", None), (None, None, None), ("N", "Y", None)
ROAD = [("Oak Hill Road", "ATV trail", 0, 0, 1000)]
STATE, STATE2 = ("Oak Hill Road", "New Hampshire", "ATV trail"), ("Ridge 2158", "New Hampshire", "ATV trail")
# what it shows, the copy in USGS's list (name, its record, metres beside), the state's motor trails, what must come out: (name, source, kind), kind None: no motor trail
CASES = [
    ("a record with three no", ("Oak Hill Road", NO3, 3), ROAD, [STATE, ("Oak Hill Road", "USGS", None)]),
    ("two no, same name", ("Oak Hill Rd", NO2, 3), ROAD, [("Oak Hill Rd", "New Hampshire", "ATV trail")]),
    ("two no, other name", ("Pine", NO2, 3), ROAD, [STATE, ("Pine", "USGS", None)]),
    ("two no, no name", ("", NO2, 3), ROAD, [STATE]),
    ("two no, other number", ("Ridge 2157", NO2, 3), [("Ridge 2158", "ATV trail", 0, 0, 1000)], [("Ridge 2157", "USGS", None), STATE2]),
    ("no record, no name", ("", BLANK, 3), ROAD, [STATE]),
    ("no record, one word shared", ("Oak Loop", BLANK, 3), ROAD, [("Oak Loop", "New Hampshire", "ATV trail")]),
    ("no record, other name", ("Pine", BLANK, 3), ROAD, [STATE, ("Pine", "USGS", None)]),
    ("no record, OHV in its name", ("Ohv # 24", BLANK, 3), ROAD, [("Ohv # 24", "New Hampshire", "ATV trail")]),
    ("no record, only nearby", ("Pine", BLANK, 30), ROAD, [STATE, ("Pine", "USGS", "not confirmed")]),
    ("its own yes for ATVs, two no, only nearby", ("Pine", ("N", "Y", "N"), 30), ROAD, [STATE, ("Pine", "USGS", "ATV trail")]),
    ("the same, wide machines left blank", ("Pine", ATV, 30), ROAD, [STATE, ("Pine", "USGS", "")]),
    ("its own yes, no name", ("", ATV, 3), ROAD, [STATE]),
    ("half of the motor trail missing: only that half is put back", ("Oak Hill Road", ATV, 3, 0, 560), ROAD, [STATE, ("Oak Hill Road", "New Hampshire", "ATV trail")]),
    ("two motor trails under one copy", ("", BLANK, 3), [("Elm", "ATV trail", 0, 0, 500), ("Ash", "UTV trail", 0, 500, 1000)], [("Ash", "New Hampshire", "UTV trail"), ("Elm", "New Hampshire", "ATV trail")]),
]


def line(beside, start=0, end=1000):
    return [[-71.3 + x / 79000, 44.5 + beside / 111000] for x in range(start, end + 1, 20)]


def run(copy, motors):
    name, record, beside, *part = copy
    usgs = [{"properties": {"name": name, "sourceoriginator": "New Hampshire GRANIT", **dict(zip(fetch_trails.MACHINES, record))}, "geometry": {"type": "LineString", "coordinates": line(beside, *part)}}]
    fetch_roads.arcgis = lambda url, *a, **k: usgs if url == fetch_trails.TRAILS else []
    fetch_roads.overpass = lambda q: []
    washington.wilderness = lambda: []
    vermont.trails = lambda *a: None
    new_hampshire.trails = lambda add, parts, done: [add([line(b, s, e)], n, "New Hampshire", True, use=use, note="State record: x", by="the state") for n, use, b, s, e in motors]
    got = {}
    fetch_trails.save = got.__setitem__
    fetch_trails.areas.fetched = lambda *a: None
    with contextlib.redirect_stdout(io.StringIO()):
        fetch_trails.main()
    left = [k for f in got["trails"] for k, v in f["properties"].items() if k == "own" or (k, v) == ("nomotor", "part")]      # "all" stays: build_layers.py reads it
    return sorted((p["name"], p["source"], p.get("use", "") if p.get("motor") else "not confirmed" if p.get("note") == fetch_trails.BESIDE else None) for p in (f["properties"] for f in got["trails"])), left or (
        ["drawn twice"] if copy[2] < 15 and metres([f for f in got["trails"] if f["properties"].get("motor")]) > 1060 else [])


def metres(motors):
    """How long the motor trails on the map are together: a stretch drawn twice shows here."""
    return sum(abs(b[0] - a[0]) * 79000 for f in motors for a, b in zip(f["geometry"]["coordinates"], f["geometry"]["coordinates"][1:]))


wrong = 0
for record, want in (((None, "Yes", None), (True, "", "")), (("Yes", "Yes", "No"), (True, "ATV trail", "")), (("Yes", "No", "No"), (True, "", "State record: motorcycles only")), (("Y", "Y", "Y"), (True, "UTV trail", "")),
                     (("No", "No", "No"), (None, None, None)), (("Null", None, " "), (None, None, None))):      # Michigan's records of 2025 say "Yes" where the older ones say "Y"
    was, fetch_trails.areas.STATES = fetch_trails.areas.STATES, ("MI",)
    got = fetch_trails.state_motor({"sourceoriginator": "Michigan Department of Natural Resources", **dict(zip(fetch_trails.MACHINES, record))})
    fetch_trails.areas.STATES = was
    if (got.get("motor"), got.get("use"), got.get("note")) != want:
        wrong += 1
        print("WRONG: Michigan's record", record, got)
try:
    fetch_trails.state_motor({"motorcycle": "Seasonal"})
    wrong += 1
    print("WRONG: an unknown word was read as nothing")
except SystemExit:
    pass
for name, also, want in (("Kentuck ORV Loop 4", None, True), ("Silver Lake State Park - Foot Trail", "ORV Scramble Area Exit", None), ("Prt", "Pine Ridge ORV Trail", True), ("No ORV Trail", None, None)):
    got = build_layers.named_motor([{"properties": {"name": name, "also": also, "source": "USGS"}}], True)[0]["properties"].get("motor")
    if got != want:
        wrong += 1
        print("WRONG:", name, also, got)
for what, copy, motors, want in CASES:
    found, left = run(copy, motors)
    if found != sorted(want) or left:
        wrong += 1
        print("WRONG:", what, "\n  want", sorted(want), "\n  got ", found, left)
print("motor trails:", len(CASES) + 11 - wrong, "of", len(CASES) + 11, "cases right")
sys.exit(1 if wrong else 0)
