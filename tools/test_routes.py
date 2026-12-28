#!/usr/bin/env python3
"""Which record build_routes.py gives a road or trail near one that is closed by its own name: made-up lines, no network.

    python3 tools/test_routes.py
"""
import json
import os
import subprocess

os.environ["AREA"] = "bigsur"
import build_routes as br      # noqa: E402

X, Y = (br.BOX[0] + br.BOX[2]) / 2, (br.BOX[1] + br.BOX[3]) / 2


def line(off=0):
    """1 km to the north, moved so many metres to the east."""
    return [[X + off / br.KX, Y + k * 100 / br.KY] for k in range(11)]


def feature(off, **p):
    return {"geometry": {"type": "LineString", "coordinates": line(off)}, "properties": p}


def trail(name, off=0):
    return "trails", feature(off, name=name, shut=1)


def mvum(name, off=0, layer="mvum_trails"):
    return layer, feature(off, name=name, id="", symbol="1", motorcycle="01/01-12/31")


CASES = [      # what lies there, the name of the way, the record it must get, for sure or not
    ([trail("Ridge Trail (Closed)"), mvum("Ridge Trail")], "Ridge Trail", "X", True),               # a use record does not open a closed trail
    ([trail("Ridge Trail (Closed)", 8), mvum("Ridge Trail")], "Ridge Trail", "X", True),            # nor when its line is the closer one
    ([trail("Ridge Trail (Closed)"), mvum("Creek Trail", 8)], "", "X", True),                       # no name: the closed line fits best
    ([trail("Ridge Trail (Closed)", 12), mvum("Creek Trail")], "", "T", True),                      # no name: the other line fits better
    ([trail("Ridge Trail (Closed)"), mvum("Creek Trail", 8)], "Creek Trail", "T", True),            # the open neighbor stays open
    ([trail("A Trail (Closed)")], "A Trail (Closed)", "X", True),                                   # names of short and common words only
    ([trail("A Trail (Closed)")], "A Trail", "X", True),
    ([trail("The Old Loop - Abandoned")], "The Old Loop", "X", True),
    ([trail("A Trail (Closed)")], "B Trail", "X", False),                                           # another trail: a warning, no closure
    ([trail("Ridge Trail (Closed)")], "Creek Trail", "X", False),
    ([trail("Ridge Trail (Closed)")], "", "X", True),
    ([trail(None)], "", "X", True),                                                                 # its name was an old slur (old_names.py): the closure still holds
    ([trail(None)], "Trail 137", "X", True),
    ([trail("Trail 137")], "Trail 137", "X", True),
]
br.near_areas = lambda: ["bigsur"]
for lie, name, kind, sure in CASES:
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in lie if n == layer]
    recs = br.Records()
    got, certain = recs.match(line(), name)
    assert got is not None and (recs.table[got][0], certain) == (kind, sure), (name, [f["properties"]["name"] for _, f in lie], got is not None and recs.table[got], certain)

# Roads closed for part of the year (SEASONAL): only the stretch in the box, never the state highway of the same name
place = {1: (-83.655, 37.8059), 2: (-83.6575, 37.8075), 3: (-83.66, 37.8058), 4: (-83.68, 37.82), 5: (-83.70, 37.917), 6: (-83.68, 37.92)}
road = lambda name, *nodes: br.by_season({"nodes": list(nodes), "tags": {"name": name, "highway": "track"}}, place, "redrivergorge")
got = [(w["nodes"], "motor_vehicle:conditional" in w["tags"]) for w in road("Tunnel Ridge Road", 1, 2, 3, 4)]
assert got == [([1, 2, 3], False), ([3, 4], True)], got                                             # open as far as Grays Arch
assert road("Indian Creek Road", 5, 6) == [{"nodes": [5, 6], "tags": {"name": "Indian Creek Road", "highway": "track"}}]      # KY 713
assert len(road("Other Road", 3, 4)) == 1 and "motor_vehicle:conditional" not in road("Other Road", 3, 4)[0]["tags"]

# What the planner makes of these words: judge() in js/plan-worker.js, run in node
JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "js")
js = open(os.path.join(JS, "plan-worker.js"), encoding="utf8").read()
row, rec = ["unclassified", {**br.GORGE, "foot": "yes", "bicycle": "yes"}], ["R", "CHIMNEY TOP RIDGE", "1", "01/01-12/31", "01/01-12/31", ""]
DAYS = [(kind, day, kind in ("foot", "bicycle") or not (day >= 1210 or day <= 319)) for kind in ("car", "motorcycle", "bicycle", "foot") for day in (1209, 1210, 1228, 101, 319, 320, 701)]
asks = [[kind, day] for kind, day, _ in DAYS]
out = subprocess.run(["node", "-e", "var self = globalThis, postMessage = function () {};" + js + ";console.log(JSON.stringify(" + json.dumps(asks) + ".map(function (q) { return judge(" + json.dumps(row) + ","
                      + json.dumps(rec) + ", 1, q[0], q[1], true) !== null; })))"], capture_output=True, text=True, cwd=JS)
assert out.returncode == 0, out.stderr[-600:]
assert json.loads(out.stdout) == [ok for _, _, ok in DAYS], list(zip(asks, json.loads(out.stdout)))
print(f"roads closed in winter: 3 shapes and {len(DAYS)} days right")
print(f"routes: {len(CASES)} of {len(CASES)} cases right")
