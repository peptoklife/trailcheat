#!/usr/bin/env python3
"""Which copies of a trail fetch_trails.py takes for motor trails: made-up lines beside a made-up state motor trail, no network.

    python3 tools/test_motor.py
"""
import contextlib
import io
import os
import sys

os.environ["AREA"] = "berlinnh"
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


def line(beside, start=0, end=1000, step=20):
    return [[-71.3 + x / 79000, 44.5 + beside / 111000] for x in range(start, end + 1, step)]


def run(copy, motors, blm=()):
    name, record, beside, *part = copy
    usgs = [{"properties": {"name": name, "sourceoriginator": "New Hampshire GRANIT", **dict(zip(fetch_trails.MACHINES, record))}, "geometry": {"type": "LineString", "coordinates": line(beside, *part)}}]
    fetch_roads.arcgis = lambda url, *a, **k: usgs if url == fetch_trails.TRAILS else list(blm) if url == fetch_trails.BLM else []
    fetch_roads.overpass = lambda q: []
    washington.wilderness = lambda: []
    vermont.trails = lambda *a: None
    new_hampshire.trails = lambda add, parts, done: [add([line(b, s, e)], n, "New Hampshire", bool(use), use=use, note="State record: x" if use else "BLM: " + fetch_trails.blm_public.NO_DECISION, by="the state") for n, use, b, s, e in motors]
    got = {}
    fetch_trails.save = got.__setitem__
    fetch_trails.areas.fetched = lambda *a: None
    with contextlib.redirect_stdout(io.StringIO()):
        fetch_trails.main()
    left = [k for f in got["trails"] for k, v in f["properties"].items() if k == "own" or (k, v) == ("nomotor", "part")]      # "all" stays: build_layers.py reads it
    return sorted((p["name"], p["source"], p.get("use", "") if p.get("motor") else "not confirmed" if p.get("note") == fetch_trails.BESIDE else "not decided" if p.get("note", "").endswith(fetch_trails.blm_public.NO_DECISION) else None) for p in (f["properties"] for f in got["trails"])), left or (
        ["drawn twice"] if copy[2] < 15 and metres([f for f in got["trails"] if f["properties"].get("motor")]) > 1060 else [])


def metres(motors):
    """How long the motor trails on the map are together: a stretch drawn twice shows here."""
    return sum(abs(b[0] - a[0]) * 79000 for f in motors for a, b in zip(f["geometry"]["coordinates"], f["geometry"]["coordinates"][1:]))


wrong = 0
for what, copy, motors, want in CASES:
    found, left = run(copy, motors)
    if found != sorted(want) or left:
        wrong += 1
        print("WRONG:", what, "\n  want", sorted(want), "\n  got ", found, left)
# Virtue Flat, Oregon: BLM's motor trail runs on a road the map draws anyway. Its record counts for USGS's copy, the line itself is not drawn
BLM_CASES = [
    ("on a road, same name", ("Flat Loop", BLANK, 0), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Flat Loop", "BLM", "")]),
    ("on a road, two records", ("Virtue Flat", BLANK, 0), [("Virtue Flat", "OHV", "Y", 0, 500), ("Virtue Flat 1", "OHV", "Y", 500, 1000)], [("Virtue Flat", "BLM", "")]),
    ("on a road, no copy of it", ("Pine", BLANK, 400), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Pine", "USGS", None)]),
    ("on a road, a path of the same name 40 m beside it", ("Virtue Flat Loop Trail", BLANK, 40), [("Virtue Flat Loop Trail", "OHV", "Y", 0, 1000)], [("Virtue Flat Loop Trail", "USGS", None)]),
    ("on a road, half of the copy leaves it", ("Virtue Flat Loop Trail", BLANK, 0), [("Virtue Flat Loop Trail", "OHV", "Y", 0, 700)], [("Virtue Flat Loop Trail", "USGS", None)]),
    ("one number is not another", ("Cline Buttes OHV Trail 26", BLANK, 30), [("Cline Buttes OHV Trail 27", "OHV", "N", 0, 1000)], [("Cline Buttes OHV Trail 27", "BLM", ""), ("Cline Buttes OHV Trail 26", "USGS", "not confirmed")]),
    ("on a road, the same ground, another number", ("Cline Buttes Trail 26", BLANK, 0), [("Cline Buttes Trail 27", "OHV", "Y", 0, 1000)], [("Cline Buttes Trail 26", "USGS", None)]),
    ("on a road, the record has only its two ends", ("Flat Loop", BLANK, 0), [("Flat Loop", "OHV", "Y", 0, 1000, 1000)], [("Flat Loop", "BLM", "")]),
    ("on a road 40 m away: as if no motor trail were there", ("Pine", ("Y", "N", "N"), 40), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Pine", "USGS", None)]),
    ("on a road under a part of it, a motor trail of its name 40 m away", ("Pine Loop", BLANK, 0), [("Flat Loop", "OHV", "Y", 0, 700), ("Pine Loop", "OHV", "N", 0, 1000, 1000, 40)], [("Pine Loop", "BLM", ""), ("Pine Loop", "USGS", None)]),
    ("on a road 40 m away, BLM has not decided on the trail itself", ("Pine", BLANK, 40), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Pine", "USGS", "not decided")], [("Pine", None, 40, 0, 1000)]),
    ("on a road of another name, BLM has not decided on the trail itself", ("Pine", BLANK, 0), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Pine", "USGS", "not decided")], [("Pine", None, 0, 0, 1000)]),
    ("on a road under most of it, another trail under the rest", ("Pine Loop", BLANK, 0), [("Oak Ridge", "ATV", "N", 0, 200), ("Pine Loop", "OHV", "Y", 200, 1000)], [("Oak Ridge", "BLM", ""), ("Pine Loop", "USGS", None)]),
    ("on a road, one of two numbers the same", ("Pine Loop 2024 Trail 26", BLANK, 0), [("Pine Loop 2024 Trail 27", "OHV", "Y", 0, 1000)], [("Pine Loop 2024 Trail 26", "USGS", None)]),
    ("on a road, a forest number beside the trail's", ("Pine OHV Trail 26 2157", BLANK, 0), [("Pine OHV Trail 26", "OHV", "Y", 0, 1000)], [("Pine OHV Trail 26 2157", "BLM", "")]),
    ("on a road, its number under most of it, another number under the rest", ("Pine Loop Trail 26", BLANK, 0), [("Pine Loop Trail 26", "OHV", "Y", 0, 700), ("Pine Loop Trail 27", "OHV", "Y", 700, 1000)], [("Pine Loop Trail 26", "USGS", None)]),
    ("on a road for a short stretch, the rest its own trail", ("Ohv #60 9060", BLANK, 0), [("Ohv #60 9060", "ATV", "N", 0, 920), ("Ohv #60 9060", "ATV", "Y", 920, 1000)], [("Ohv #60 9060", "BLM", "")]),
    ("on a road, on foot", ("Flat Loop", BLANK, 0), [("Flat Loop", "Hiking Only", "Y", 0, 1000)], [("Flat Loop", "USGS", None)]),
]
fetch_trails.areas.OREGON = True
for what, copy, blm, want, *more in BLM_CASES:
    lines = [{"properties": {"TRAILNAME": n, "TRAILUSE": use, "TRAILONROAD": road}, "geometry": {"type": "LineString", "coordinates": line(*(part[3:] or [0]), *part[:3])}} for n, use, road, *part in blm]      # start, end, metres from corner to corner, metres beside
    found, left = run(copy, *(more or [[]]), lines)
    if found != sorted(want) or left:
        wrong += 1
        print("WRONG:", what, "\n  want", sorted(want), "\n  got ", found, left)
CASES += BLM_CASES
print("motor trails:", len(CASES) - wrong, "of", len(CASES), "cases right")
sys.exit(1 if wrong else 0)
