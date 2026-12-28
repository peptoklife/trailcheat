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


# Two agencies on one track: who may use it comes from the record that fits best, and a closure of the other one is kept with it (28 Dec 2026)
def blm(name, note, off=0, layer="trails", **p):
    return layer, feature(off, name=name, motor=1, use="ATV trail", src="B", **({"note": note} if note else {}), **p)


SHUT = "BLM: Closed May 1 - October 31"
TWO = [      # what lies there, the name of the way, is it a highway, what the record says of the other one
    ([mvum("Ridge Trail"), blm("Ridge Trail", SHUT, 3)], "Ridge Trail", False, SHUT),
    ([mvum("Ridge Trail"), blm("Ridge Trail", SHUT, 3)], "", False, SHUT),
    ([mvum("Ridge Trail"), blm("", SHUT, 3)], "Ridge Trail", False, SHUT),
    ([mvum("Ridge Trail"), blm("Ridge Trail", "BLM: Listed as impassable", 3)], "Ridge Trail", False, "BLM: Listed as impassable"),
    ([mvum("Ridge Trail"), blm("Creek Trail", SHUT, 3)], "Ridge Trail", False, None),             # another trail beside it
    ([mvum("Ridge Trail"), blm("Ridge Trail", None, 3)], "Ridge Trail", False, None),             # nothing closed
    ([mvum("Ridge Trail"), blm("Ridge Trail", SHUT, 40)], "Ridge Trail", False, None),            # too far away
    ([mvum("Ridge Road", layer="mvum_roads"), blm("Ridge Road", SHUT, 3)], "Ridge Road", True, None),      # a trail beside a highway
]
for lie, name, big, want in TWO:
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in lie if n == layer]
    recs = br.Records()
    got, certain = recs.match(line(), name, big)
    row = recs.table[got]
    assert row[0] in "RT" and certain and (row[11] if len(row) > 11 else None) == want, (name, want, row, certain)
    assert recs.match(line(), name, big)[0] == got
br.layer = lambda layer, area=None: [f for n, f in (blm("Ridge Trail", "BLM: Only vehicles 50 inches wide or less"), blm("Ridge Trail", SHUT, 3)) if n == layer]
recs = br.Records()
row = recs.table[recs.match(line(), "Ridge Trail")[0]]
assert "50 inches" in row[3] and SHUT in row[3], row
DAYS = {"Loop (Closed in Winter)": br.WINTER, "Loop (Closed May 1 - October 31)": "05/01-10/31", "Loop closed May - October": "05/01-10/31", "Loop (Closed 11/15-4/30)": "11/15-04/30", "Loop (Closed Nov 15 through Apr 30)": "11/15-04/30",
        "Dog Slaughter Trail #414 CLOSED 4/19/2024": "01/01-12/31", "Loop (Closed for Mud Season)": "01/01-12/31", "Loop (Closed)": "", "Loop (Closed to ATVs)": "", "Closed Creek Trail": "", "Loop": ""}      # the same names as in tools/check_vehicles.js
assert {n: br.name_days(n) for n in DAYS} == DAYS, {n: br.name_days(n) for n in DAYS}
print(f"two agencies: {len(TWO) + 1} of {len(TWO) + 1} right; days in names: {len(DAYS)} of {len(DAYS)}")
print(f"routes: {len(CASES)} of {len(CASES)} cases right")
