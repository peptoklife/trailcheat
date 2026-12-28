#!/usr/bin/env python3
"""Which record build_routes.py gives a road or trail near one that is closed by its own name: made-up lines, no network.

    python3 tools/test_routes.py
"""
import os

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
print(f"routes: {len(CASES)} of {len(CASES)} cases right")

for tags, want in [({"highway": "track", "winter_road": "yes"}, True), ({"highway": "path", "winter_road": "yes", "foot": "yes"}, True), ({"highway": "unclassified", "ice_road": "yes"}, True), ({"highway": "path", "ice_road": "yes"}, True),
                   ({"highway": "secondary", "winter_road": "yes", "name": "Winter Road"}, True), ({"highway": "track", "winter_road": "no"}, False), ({"highway": "track", "ice_road": "no"}, False), ({"highway": "track", "name": "Winter Road"}, False),
                   ({"highway": "unclassified", "seasonal": "yes", "surface": "ice"}, True), ({"highway": "footway", "seasonal": "winter"}, True), ({"highway": "cycleway", "ice_road": "yes", "surface": "gravel", "bicycle": "designated"}, False), ({"highway": "cycleway", "ice_road": "yes", "surface": "gravel", "snowmobile": "yes"}, False)]:
    assert br.for_snow(dict(tags)) == want, tags          # a road over ice is on no route, and no trail
print("winter roads: 12 of 12 cases right")
