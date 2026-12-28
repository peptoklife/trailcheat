#!/usr/bin/env python3
"""Which record build_routes.py gives a road or trail near one that is closed by its own name: made-up lines, no network.

    python3 tools/test_routes.py
"""
import json
import os
import tempfile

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
# A listed trail (Hatfield-McCoy) and a way with OpenStreetMap's own ban: the list counts only where the way is that trail, by name or number and by place
LISTED = "trails", feature(0, name="Hatfield-McCoy Rockhouse 12", motor=True, use="UTV trail", park="hatfield", listed="hatfield", by="West Virginia Trail Inventory, x")
UNLISTED = "trails", {**LISTED[1], "properties": {k: v for k, v in LISTED[1]["properties"].items() if k != "listed"}}
BAN, NONE = {"motor_vehicle": "no"}, {}
BANS = [      # what lies there, the way's name, its tags, metres beside: does the list count for it?
    (LISTED, "Rockhouse Trail 12", BAN, 3, True),
    (LISTED, "Trail 12", {"atv": "no"}, 3, True),
    (LISTED, "", BAN, 3, False),                              # no name: nothing says that it is the listed trail
    (LISTED, "", BAN, 20, False),                             # Codex's case: a path beside it
    (LISTED, "Rockhouse Trail 12", BAN, 20, False),           # the name, but it does not lie on it
    (LISTED, "Rockhouse Trail 13", BAN, 3, False),
    (LISTED, "Buffalo Mountain 12", BAN, 3, False),           # another system's number
    (LISTED, "Creek Path", {"motorcycle": "private"}, 3, False),
    (LISTED, "Creek Path", {"atv": "yes", "motor_vehicle:conditional": "no @ (Nov-Mar)"}, 3, False),
    (LISTED, "RH-#12-Med", BAN, 3, True),                     # as OpenStreetMap writes nearly all of them
    (LISTED, "RH_#12-Very Hard", BAN, 3, True),
    (LISTED, "Lick Creek Road (RH-#12-Easy)", BAN, 3, True),
    (LISTED, "RH-Easy (CR 10/14)", BAN, 3, True),             # the system without a number, and it lies on the line
    (LISTED, "RH-Easy", BAN, 20, False),
    (LISTED, "RH-#13-Med", BAN, 3, False),
    (LISTED, "BW-#12-Med", BAN, 3, False),                    # Bearwallow 12 is another trail
    (LISTED, "DA-Med", BAN, 3, False),
    (LISTED, "????", BAN, 3, False),
    (LISTED, "", NONE, 3, True),                              # no ban: as before
    (UNLISTED, "Rockhouse Trail 12", BAN, 3, None),           # a copy without the mark is no list at all
]


def second(use, name="Hatfield-McCoy Rockhouse 14"):
    """The same line cut in two: Rockhouse 12 for 900 m, then 100 m of another listed trail."""
    a, b = json.loads(json.dumps([LISTED[1], LISTED[1]]))
    a["geometry"]["coordinates"], b["geometry"]["coordinates"] = line()[:10], line()[9:]
    b["properties"].update(name=name, use=use)
    return [("trails", a), ("trails", b)]


part = json.loads(json.dumps(LISTED[1]))
part["geometry"]["coordinates"] = line()[:10]                 # 900 of the 1,000 m
PART = "trails", part
BANS += [      # its system without a number: nearly all of it on that system's lines, and nothing else in the name
    (PART, "RH-Easy", BAN, 3, False),
    (PART, "RH-#12-Easy", BAN, 3, True),
    (second("UTV trail"), "RH-Easy", BAN, 3, True),           # along two listed trails, both for side-by-sides
    (second("ATV trail"), "RH-Easy", BAN, 3, False),
    (second("UTV trail", "Hatfield-McCoy Bearwallow 14"), "RH-Easy", BAN, 3, False),
    (LISTED, "Lick Creek Road (RH-Easy)", BAN, 3, True),
    (LISTED, "RH-Easy (BW-Med)", BAN, 3, False),
    (LISTED, "RH-Easy (Bearwallow)", BAN, 3, False),
    (LISTED, "RH-Easy 13", BAN, 3, False),
    (PART, "Rockhouse Trail 12 (RH-Med)", BAN, 3, True),      # its number is there, in full
    (PART, "Rockhouse Trail 13 (RH-Med)", BAN, 3, False),
    (LISTED, "Private Road (RH-Easy)", BAN, 3, False),
    (LISTED, "Great Eastern Trail (RH-Easy)", BAN, 3, False),
]
for lie, name, tags, off, want in BANS:
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in (lie if isinstance(lie, list) else [lie]) if n == layer]
    recs = br.Records()
    got, certain = recs.settle(line(off), name, tags)
    found = None if got is None or recs.table[got][0] != "A" else certain
    assert found == want, (name, tags, off, "want", want, "got", found, got is not None and recs.table[got])
# "utv=no" and "side_by_side=no" shut out side-by-sides only. The list wins by the same rule, and where it names them
ATV_LIST = "trails", {**LISTED[1], "properties": {**LISTED[1]["properties"], "use": "ATV trail"}}
NO_UTV, NAME = {"utv": "no"}, "Rockhouse Trail 12"
UTVS = [      # what lies there, the way's name, its tags, metres beside: does it stay closed to side-by-sides?
    (LISTED, NAME, NO_UTV, 3, False),
    (LISTED, NAME, {"side_by_side": "no"}, 3, False),
    (LISTED, "", NO_UTV, 3, True),
    (LISTED, NAME, NO_UTV, 20, True),                         # the name, but it does not lie on it
    (LISTED, "Rockhouse Trail 13", NO_UTV, 3, True),
    (ATV_LIST, NAME, NO_UTV, 3, True),                        # the list has it for ATVs
    (UNLISTED, NAME, NO_UTV, 3, True),
    (LISTED, NAME, {"utv": "private"}, 3, True),
    (LISTED, NAME, {"utv": "no", "side_by_side": "private"}, 3, True),
    (LISTED, NAME, {"utv": "no", "utv:conditional": "yes @ (May-Oct)"}, 3, True),
]
for lie, name, tags, off, want in UTVS:
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in [lie] if n == layer]
    recs = br.Records()
    rec, sure = recs.settle(line(off), name, tags)
    assert br.no_utv(tags) == {"noatv": "utv"}, tags
    assert (not (br.plain_no(tags) and recs.opens_utv(rec, sure, line(off), name))) == want, (name, tags, off, "want", want)
    assert (rec, sure) == recs.settle(line(off), name, {}), "it says nothing about ATVs: their record stays"
assert br.no_utv({"utv": "yes"}) == br.no_utv({"atv": "no"}) == br.no_utv({"utv:conditional": "yes @ (May-Oct)"}) == {}
assert br.no_utv({"utv:conditional": "no @ (Dec 1-Mar 31)"}) == {"utv:conditional": "no @ (Dec 1-Mar 31)"}
assert br.no_utv({"utv:conditional": "no @ (Jan-Mar)", "side_by_side:conditional": "private @ (Jul-Aug)"}) == {"utv:conditional": "no @ (Jan-Mar); private @ (Jul-Aug)"}
# and through the whole build: two ways with the same tags but for the word, both on the listed trail and named like it
ways, nodes = {}, {}
for i, tags in enumerate((NO_UTV, {"utv": "private"}, {"side_by_side": "no"}, {"atv": "yes"})):
    for k, (x, y) in enumerate(line(i)):
        nodes[str(i * 100 + k)] = [x, y, None]
    ways[str(i)] = {"nodes": [i * 100 + k for k in range(11)], "tags": {"highway": "track", "name": NAME, **tags}}
seen, mend = [], br.mend
br.fetch, br.near_areas = lambda: {"date": "2026-12-28", "ways": ways, "nodes": nodes}, lambda: ["bigsur"]
br.layer = lambda layer, area=None: [LISTED[1]] if layer == "trails" else []


def watched(edges, *rest):
    seen.append([e[:] for e in edges])
    return mend(edges, *rest)


br.mend = watched
with tempfile.TemporaryDirectory() as folder:
    br.areas.LAYERS = folder
    br.build()
    with open(os.path.join(folder, "routes.json")) as f:
        kinds = json.load(f)["tags"]
assert [kinds[e[3]][1].get("noatv") for e in sorted(seen[0], key=lambda e: e[0])] == [None, "utv", None, None], (seen, kinds)
print(f"closed to side-by-sides: {len(UTVS)} of {len(UTVS)} cases right")
print(f"bans beside a listed trail: {len(BANS)} of {len(BANS)} cases right")
print(f"routes: {len(CASES)} of {len(CASES)} cases right")
