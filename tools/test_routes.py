#!/usr/bin/env python3
"""Which record build_routes.py gives a road or trail near one that is closed by its own name, and which trailheads it ties to a road over parking aisles and sidewalks: made-up lines, no network.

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

# joined(): points 5 m apart on a line; True = a trail (ways) or an aisle for cars (spare)
SPOT = {n: (X + n * 5 / br.KX, Y) for n in range(100)}
TIED = [      # trails and roads, aisles and sidewalks, the pieces it must keep
    ([(True, [1, 2, 3]), (False, [11, 12])], [(True, [3, 10, 11])], [(True, [3, 10, 11])]),                                  # a loose end at an aisle (Cathedral Rock)
    ([(True, [1, 2, 3]), (False, [11, 12])], [(False, [3, 10, 11])], [(False, [3, 10, 11])]),                                # at a sidewalk, or an aisle closed to cars: a footway
    ([(True, [1, 2, 3]), (True, [3, 4]), (False, [11, 12])], [(True, [3, 10, 11])], [(True, [3, 10, 11])]),                  # the path goes on past the aisle (Calico Tanks)
    ([(True, [1, 2, 3]), (True, [3, 4]), (False, [4, 5]), (False, [11, 12])], [(True, [3, 10, 11])], []),                    # and reaches a road: nothing to add
    ([(True, [1, 2, 3]), (True, [3, 4]), (None, [4, 5]), (False, [11, 12])], [(True, [3, 10, 11])], [(True, [3, 10, 11])]),   # and reaches only a road closed to walkers
    ([(True, [1, 2, 3]), (True, [3, 4]), (None, [4, 5]), (False, [5, 60]), (False, [11, 12])], [(True, [3, 10, 11])], [(True, [3, 10, 11])]),      # a road only over one closed to walkers
    ([(True, [1, 2, 3]), (True, [3, 4]), (False, [11, 12])], [(None, [3, 10, 11])], [(False, [3, 10, 11])]),                 # a one-way aisle: tied, as a footway (Humpback Rocks)
    ([(True, [1, 2, 3]), (True, [3, 4]), (False, [11, 12])], [(False, [3, 10, 11])], []),                                    # sidewalks along a joined path: left out
    ([(True, [1, 2, 3]), (False, [60, 61])], [(True, [3, 60])], []),                                                         # more than 250 m
    ([(True, [1, 2, 3]), (False, [11, 12])], [(True, [3, 10, 11, 20, 21])], [(True, [3, 10, 11])]),                          # only the piece it needs
]
for ways, spare, want in TIED:
    got = br.joined(ways, spare, SPOT)
    assert got == want, (ways, spare, got, want)
walker = {"service": "parking_aisle", "highway": "service"}
assert br.may_walk(walker) and not any(br.may_walk({**walker, **t}) for t in ({"access": "private"}, {"foot": "no"}, {"access": "customers"}, {"access": "delivery", "motorcar": "yes"}, {"foot:conditional": "no @ (Nov-May)"}))
assert br.may_drive(walker) and br.may_drive({**walker, "access": "yes"}) and not any(br.may_drive({**walker, **t}) for t in (
    {"motor_vehicle": "private"}, {"motorcar:conditional": "no @ (Jul 01-Jul 31)"}, {"access": "permit"}, {"seasonal": "yes"}, {"oneway": "yes"}, {"oneway": "-1"}, {"oneway:conditional": "yes @ (Sa,Su)"}, {"junction": "roundabout"}, {"name": "Lot B (Closed in Winter)"}))
print(f"trailheads: {len(TIED)} of {len(TIED)} cases right")
