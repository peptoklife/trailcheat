#!/usr/bin/env python3
"""Which record build_routes.py gives a road or trail near one that is closed by its own name, and which trailheads it ties to a road over parking aisles and sidewalks: made-up lines, no network.

    python3 tools/test_routes.py
"""
import json
import os
import subprocess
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
# An owner's rules never write over a condition that is there already
t = {"name": "Mount Washington Auto Road", "motor_vehicle:conditional": "no @ (snow)"}
br.owner(t, "whitemountains")
assert t["motor_vehicle:conditional"] == "no @ (snow); no @ (Nov 1-Mar 31)" and t["bicycle"] == "no", t
t = {"name": "Mount Washington Auto Road"}
br.owner(t, "granite")
assert t == {"name": "Mount Washington Auto Road"}, t

# What the planner makes of these words: judge() in js/plan-worker.js, run in node
JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "js")
js = open(os.path.join(JS, "plan-worker.js"), encoding="utf8").read()
row, rec = ["unclassified", {"motor_vehicle:conditional": "no @ (Dec 10-Mar 19)", "foot": "yes", "bicycle": "yes"}], ["R", "CHIMNEY TOP RIDGE", "1", "01/01-12/31", "01/01-12/31", ""]
DAYS = [(kind, day, kind in ("foot", "bicycle") or not (day >= 1210 or day <= 319)) for kind in ("car", "motorcycle", "bicycle", "foot") for day in (1209, 1210, 1228, 101, 319, 320, 701)]
asks = [[kind, day] for kind, day, _ in DAYS]
out = subprocess.run(["node", "-e", "var self = globalThis, postMessage = function () {};" + js + ";console.log(JSON.stringify(" + json.dumps(asks) + ".map(function (q) { return judge(" + json.dumps(row) + ","
                      + json.dumps(rec) + ", 1, q[0], q[1], true) !== null; })))"], capture_output=True, text=True, cwd=JS)
assert out.returncode == 0, out.stderr[-600:]
assert json.loads(out.stdout) == [ok for _, _, ok in DAYS], list(zip(asks, json.loads(out.stdout)))
print(f"roads closed in winter by OpenStreetMap: {len(DAYS)} days right")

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


def second(use, name="Hatfield-McCoy Rockhouse 14", at=9):
    """The same line cut in two: Rockhouse 12 for 900 m, then 100 m of another listed trail."""
    a, b = json.loads(json.dumps([LISTED[1], LISTED[1]]))
    a["geometry"]["coordinates"], b["geometry"]["coordinates"] = line()[:at + 1], line()[at:]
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
    (LISTED, "Rockhouse Trail 13 (RH-Easy)", BAN, 3, False),  # the outside review's case: an explicit number wins wherever it stands
    (LISTED, "Rockhouse Trail 13 (RH-#12-Easy)", BAN, 3, False),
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
    rec, sure, is_it = recs.settle_all([(line(off), name, tags, "")])[0]
    assert br.no_utv(tags) == {"noatv": "utv"}, tags
    assert (not (br.plain_no(tags) and is_it and recs.table[rec][2] in br.UTV_USES)) == want, (name, tags, off, "want", want)
    assert [rec, sure] == recs.settle(line(off), name, {}), "it says nothing about ATVs: their record stays"
assert br.no_utv({"utv": "yes"}) == br.no_utv({"atv": "no"}) == br.no_utv({"utv:conditional": "yes @ (May-Oct)"}) == {}
assert br.no_utv({"utv:conditional": "no @ (Dec 1-Mar 31)"}) == {"utv:conditional": "no @ (Dec 1-Mar 31)"}
assert br.no_utv({"utv:conditional": "no @ (Jan-Mar)", "side_by_side:conditional": "private @ (Jul-Aug)"}) == {"utv:conditional": "no @ (Jan-Mar); private @ (Jul-Aug)"}
# and through the whole build: two ways with the same tags but for the word, both on the listed trail and named like it
ways, nodes = {}, {}
for i, tags in enumerate((NO_UTV, {"utv": "private"}, {"side_by_side": "no"}, {"atv": "yes"})):
    for k, (x, y) in enumerate(line(i)):
        nodes[str(i * 100 + k)] = [x, y, None]
    ways[str(i)] = {"nodes": [i * 100 + k for k in range(11)], "tags": {"highway": "track", "name": NAME, **tags}}
# a name longer than name_of() keeps, with another trail's number at its end
nodes.update({str(900 + k): [x, y, None] for k, (x, y) in enumerate(line(4))})
ways["9"] = {"nodes": [900 + k for k in range(11)], "tags": {"highway": "track", "name": "RH-Easy (Lick Creek Road, Upper Fork of the Little Creek Road, Rockhouse Trail 13)", **BAN}}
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
assert [kinds[e[3]][1].get("noatv") for e in sorted(seen[0], key=lambda e: e[0])] == [None, "utv", None, None, None], (seen, kinds)
assert [bool(e[6] & 16) for e in sorted(seen[0], key=lambda e: e[0])] == [False] * 4 + [True], seen
print(f"closed to side-by-sides: {len(UTVS)} of {len(UTVS)} cases right")

# A closed copy of the middle of a track, in reverse order, still blocks that
# part of the way. The open ends stay.
br.fetch = lambda: {
    "date": "2026-12-28",
    "nodes": {str(i): [x, y, None] for i, (x, y) in enumerate(line())},
    "ways": {
        "a": {"nodes": list(range(11)), "tags": {"highway": "track"}},
        "b": {"nodes": [6, 5, 4], "tags": {"highway": "track", "access": "no"}},
    },
}
br.layer = lambda layer, area=None: []
br.mend = mend
with tempfile.TemporaryDirectory() as folder:
    br.areas.LAYERS = folder
    br.build()
    with open(os.path.join(folder, "routes.json")) as f:
        network = json.load(f)
    lengths = sorted(metres for _, metres, _ in br.unpacked(network))
    assert lengths == [200, 400, 400], lengths
    assert ["track", {"access": "no"}] in network["tags"]



# Several ways at once, with the numbers of the outside review of 28 Dec 2026. Each way: its points, its name, its other names; then: is it the listed trail?
def way(east0, north0, east1, north1, step=25):
    n = max(1, round(((east1 - east0) ** 2 + (north1 - north0) ** 2) ** 0.5 / step))
    return [[X + (east0 + (east1 - east0) * k / n) / br.KX, Y + (north0 + (north1 - north0) * k / n) / br.KY] for k in range(n + 1)]


def beside(name, off):
    f = json.loads(json.dumps(LISTED[1]))
    f["properties"]["name"], f["geometry"]["coordinates"] = name, line(off)
    return "trails", f


R12, R13 = "Hatfield-McCoy Rockhouse 12", "Hatfield-McCoy Rockhouse 13"
CROSS = way(0, 500, 25 * 0.37461, 500 + 25 * 0.92718)          # 25 m at 22 degrees over the line
TOGETHER = [
    ([LISTED], [(way(0, 0, 0, 1000), "RH-Easy", ""), (way(10, 0, 10, 1000), "RH-Easy", "")], [True, False]),       # a path 10 m beside the trail
    ([LISTED], [(way(1, 0, 1, 1000), "", ""), (way(10, 0, 10, 1000), "RH-Easy", "")], [False, False]),              # the trail itself has no name in OpenStreetMap
    ([LISTED], [(way(12, 0, 12, 1000), "RH-#12-Easy", ""), (way(3, 0, 3, 1000), "RH-Easy", "")], [True, False]),    # the one with the number has it, also from farther off
    ([LISTED], [(way(1, 0, 1, 1000), "RH-#13-Easy", ""), (way(8, 0, 8, 1000), "RH-Easy", "")], [False, True]),      # a way that says it is another trail claims nothing here
    ([LISTED], [(CROSS, "RH-#12-Med", "")], [False]),                                                               # a short crossing
    ([LISTED], [(CROSS, "RH-Easy", ""), (way(0, 0, 0, 500), "RH-#12-Med", "")], [False, True]),                      # a spur of 25 m at 22 degrees
    ([LISTED], [(way(0, 500, 40, 530), "RH-#12-Med", ""), (way(0, 0, 0, 500), "RH-#12-Med", "")], [False, True]),   # it turns off the trail
    ([LISTED], [(way(0, 500, 0, 530), "RH-#12-Med", ""), (way(0, 0, 0, 500), "RH-#12-Med", "")], [True, True]),     # a short piece that goes on
    ([LISTED], [(way(0, 530, 0, 560), "RH-#12-Med", ""), (way(0, 500, 0, 530), "RH-#12-Med", ""), (way(0, 0, 0, 500), "RH-#12-Med", "")], [True, True, True]),
    ([LISTED], [(way(0, 500, 0, 530), "RH-#12-Med", "")], [False]),                                                 # and one alone
    ([beside(R12, 3), beside(R13, 0)], [(way(0, 0, 0, 1000), "RH-#12-Med", "")], [R12]),                            # 13 right underneath, 12 is 3 m off
    ([beside(R12, 3), beside(R13, 0)], [(way(0, 0, 0, 1000), "RH-#14-Med", "")], [False]),
    ([LISTED], [(way(0, 0, 0, 1000), "RH-Easy", "Rockhouse Trail 13")], [False]),                                   # the number stands in alt_name or ref
    ([LISTED], [(way(0, 0, 0, 1000), "RH-Easy", "Rockhouse Trail 12")], [True]),
    ([LISTED], [(way(0, 0, 0, 1000), "RH-#12-Easy", "13")], [False]),                                               # two numbers
    ([LISTED], [(way(0, 0, 0, 1000), "RH-Easy", "CR 10/14")], [True]),
    ([LISTED], [(way(10, 0, 10, 300), "RH-Easy", ""), (way(0, 0, 0, 20), "", "")], [False, False]),                  # a nearer way on the first 20 m, not joined to it
    (second("UTV trail", R13, 5), [(way(0, 0, 0, 1000), "RH-Easy", "")], [True]),                                   # half on 12 and half on 13
    (second("ATV trail", R13, 5), [(way(0, 0, 0, 1000), "RH-Easy", "")], [False]),
    ([LISTED], [(way(8, 0, 8, 1000), "RH-Easy", ""), (way(0, 0, 0, 300) + way(14, 350, 14, 1000), "", "")], [False, False]),      # nearer for 300 m, then farther off
    ([LISTED], [(way(10, 0, 10, 300), "RH-Easy", ""), (way(0, 0, 0, 20) + way(200, 60, 900, 60), "", "")], [False, None]),        # a rival that soon leaves the trail
    ([LISTED], [(way(0, 0, 0, 20) + way(8, 40, 8, 300), "RH-Easy", ""), (way(0, 0, 0, 18, 6), "RH-#12-Med", "")], [False, False]),      # a numbered rival from the same point
    ([LISTED], [(way(4, 0, 4, 240, 8), "RH-Easy", ""), (way(4, 0, 0, 8) + way(0, 8, 0, 16)[1:] + way(100, 16, 100, 300), "", "")], [False, None]),      # nearer for the first 16 m, from the same point
    ([LISTED], [(way(8, 0, 8, 1000), "RH-Easy", ""), (way(0, 0, 0, 51) + way(200, 90, 200, 900), "", "")], [False, None]),        # nearer for 51 of 1,000 m
    ([LISTED], [(way(8, 0, 8, 1000, 10), "RH-Easy", "")] + [(way(0, y - 7, 0, y + 7, 14), "RH-#12-Med", "") for y in (105, 305, 505, 705)], [False] * 5),      # four short claims of 14 m
    ([LISTED], [(way(0, 500, 0, 530), "RH-Easy", ""), (way(0, 0, 0, 500), "RH-#12-Med", "")], [False, True]),                     # straight on, but only one end is joined
    ([LISTED], [(way(0, 500, 0, 530), "RH-Easy", ""), (way(0, 0, 0, 500), "RH-#12-Med", ""), (way(0, 530, 0, 1000), "RH-#12-Med", "")], [True, True, True]),      # it closes the gap
    ([LISTED], [(way(0, 0, 0, 1000), "Lick Creek Road", "12")], [False]),                                           # a bare number beside a road's name may be the road's
]
FREE = [      # the same without a ban: no name is needed, but none may say otherwise
    ([LISTED], [(CROSS, "RH-#12-Med", "")], [False]),
    ([LISTED], [(CROSS, "", "")], [False]),
    ([LISTED], [(way(0, 500, 0, 530), "", ""), (way(0, 0, 0, 500), "", "")], [False, True]),
    ([LISTED], [(way(0, 500, 0, 530), "", ""), (way(0, 0, 0, 500), "", ""), (way(0, 530, 0, 1000), "", "")], [True, True, True]),
    ([LISTED], [(way(0, 0, 0, 1000), "RH-#12-Med", "13")], [False]),
    ([LISTED], [(way(0, 0, 0, 1000), "RH-#13-Med", "")], [False]),
    ([LISTED], [(way(0, 0, 0, 1000), "BW-Med", "")], [False]),
    ([LISTED], [(way(0, 0, 0, 1000), "", "")], [True]),
]
for lie, several, want in FREE:
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in lie if n == layer]
    got = br.Records().settle_all([(p, name, {"atv": "yes"}, also) for p, name, also in several])
    assert [g[1] for g in got] == want, (several[0][1:], got)
print(f"ways without a ban: {len(FREE)} of {len(FREE)} cases right")
for k, (lie, several, want) in enumerate(TOGETHER):
    br.layer = lambda layer, area=None, lie=lie: [f for n, f in lie if n == layer]
    recs = br.Records()
    got = recs.settle_all([(p, name, BAN, also) for p, name, also in several])
    for (rec, sure, is_it), w, (_, name, _) in zip(got, want, several):
        assert is_it == bool(w) and sure == bool(w), (k, name, "want", w, got)
        assert not isinstance(w, str) or recs.table[rec][1] == w, (k, name, recs.table[rec])
print(f"ways side by side and end to end: {len(TOGETHER)} of {len(TOGETHER)} cases right")
print(f"bans beside a listed trail: {len(BANS)} of {len(BANS)} cases right")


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
    assert row[0] in "RT" and certain and (row[13] if len(row) > 13 else None) == want, (name, want, row, certain)
    assert recs.match(line(), name, big)[0] == got
br.layer = lambda layer, area=None: [f for n, f in (blm("Ridge Trail", "BLM: Only vehicles 50 inches wide or less"), blm("Ridge Trail", SHUT, 3)) if n == layer]
recs = br.Records()
row = recs.table[recs.match(line(), "Ridge Trail")[0]]
assert "50 inches" in row[3] and SHUT in row[3], row
# The same BLM trail is open on most of this edge but motorcycle-only on
# a 100 m stretch. A different trail beside it must not narrow the route.
for trail_name, use in [("Ridge Trail", "Motorcycle single track"), ("Creek Trail", "open")]:
    road = feature(0, name="Ridge Trail", src="B", open=True, kind="open")
    single = feature(0, name=trail_name, motor=True, src="B", use="Motorcycle single track", note="BLM: Motorcycles only")
    single["geometry"]["coordinates"] = line()[4:6]
    br.layer = lambda layer, area=None: {"roads_added": [road], "trails": [single]}.get(layer, [])
    recs = br.Records()
    rec, sure = recs.match(line(), "Ridge Trail")
    rec, sure = br.track_record(recs, line(), "Ridge Trail", rec, sure)
    assert sure and recs.table[rec][2] == use, recs.table[rec]

# Named and unnamed pieces of a width limit cover only part of a track.
# The planner should warn, without listing the whole track.
for second, expected in [(66, True), (64, False)]:
    features = []
    for name, inches, start, end in [("", 66, 2, 5), ("Horse Heaven", second, 5, 8)]:
        f = feature(0, name=name, src="B", use="UTV trail", motor=True,
                    note=f"BLM: Only vehicles {inches} inches wide or less")
        f["geometry"]["coordinates"] = line()[start:end]
        features.append(f)
    br.layer = lambda layer, area=None: features if layer == "trails" else []
    recs = br.Records()
    rec, sure = recs.match(line(), "")
    assert rec is None
    rec, sure = br.track_record(recs, line(), "", rec, sure)
    assert not sure and (rec is not None) == expected
    if expected:
        assert recs.table[rec][3] == "BLM: Only vehicles 66 inches wide or less"
    assert br.track_record(recs, line(50), "", None, False) == (None, False)

# An opening on most of a track does not cover a shortcut in the middle.
for gap, expected in [(50, False), (200, True)]:
    road = feature(0, name="Ridge Road", src="B", open=True, kind="open")
    road["geometry"] = {"type": "MultiLineString", "coordinates": [
        line()[:5], [[X, Y + (400 + gap) / br.KY], *line()[6:]]]}
    br.layer = lambda layer, area=None: [road] if layer == "roads_added" else []
    recs = br.Records()
    assert recs.has_blm_gap(line(), {0}) == expected, gap

DAYS = {"Loop (Closed in Winter)": br.WINTER, "Loop (Closed May 1 - October 31)": "05/01-10/31", "Loop closed May - October": "05/01-10/31", "Loop (Closed 11/15-4/30)": "11/15-04/30", "Loop (Closed Nov 15 through Apr 30)": "11/15-04/30",
        "Dog Slaughter Trail #414 CLOSED 4/19/2024": "01/01-12/31", "Loop (Closed for Mud Season)": "01/01-12/31", "Loop (Closed)": "", "Loop (Closed to ATVs)": "", "Closed Creek Trail": "", "Loop": ""}      # the same names as in tools/check_vehicles.js
assert {n: br.name_days(n) for n in DAYS} == DAYS, {n: br.name_days(n) for n in DAYS}
IDP, FIFTY = {"motor": True, "use": "ATV trail", "name": "Loop", "by": "Idaho Parks and Recreation", "state": "Vehicles 50 inches wide or less"}, [      # a state's list: its real limit of 50 inches is kept, silence is not a limit
    ({}, ["N", "Loop", "", "50"]), ({"note": "State record: Closed November 1 - March 31"}, ["N", "Loop", "11/01-03/31", "50"]), ({"note": "State record: Closed part of the year, dates not listed"}, None), ({"state": ""}, None), ({"use": "UTV trail"}, None),
    ({"wilderness": True}, None), ({"by": "Minnesota state trail records of 05/2020, from USGS", "state": ""}, ["N", "Loop", "", "50"]), ({"by": "Washington State trails database", "state": ""}, None),
    ({"by": "New Hampshire trail records", "state": "", "note": "State record: only vehicles 50 inches wide or less"}, ["N", "Loop", "", "50"]), ({"by": ""}, None)]
for more, want in FIFTY:
    assert br.season({**IDP, **more}) == want, (more, br.season({**IDP, **more}))
print(f"50 inches on a state's list: {len(FIFTY)} of {len(FIFTY)} right")
print(f"two agencies: {len(TWO) + 1} of {len(TWO) + 1} right; days in names: {len(DAYS)} of {len(DAYS)}")
print(f"routes: {len(CASES)} of {len(CASES)} cases right")

for tags, want in [({"highway": "track", "winter_road": "yes"}, True), ({"highway": "path", "winter_road": "yes", "foot": "yes"}, True), ({"highway": "unclassified", "ice_road": "yes"}, True), ({"highway": "path", "ice_road": "yes"}, True),
                   ({"highway": "secondary", "winter_road": "yes", "name": "Winter Road"}, True), ({"highway": "track", "winter_road": "no"}, False), ({"highway": "track", "ice_road": "no"}, False), ({"highway": "track", "name": "Winter Road"}, False),
                   ({"highway": "unclassified", "seasonal": "yes", "surface": "ice"}, True), ({"highway": "footway", "seasonal": "winter"}, True), ({"highway": "cycleway", "ice_road": "yes", "surface": "gravel", "bicycle": "designated"}, False), ({"highway": "cycleway", "ice_road": "yes", "surface": "gravel", "snowmobile": "yes"}, False)]:
    assert br.for_snow(dict(tags)) == want, tags          # a road over ice is on no route, and no trail
print("winter roads: 12 of 12 cases right")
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

# spans(): a road along the x axis, by metres; the land there
def on(*kinds):                         # [(until metre, kind)]
    class Land:
        def at(self, p):
            return next(k for m, k in kinds if (p[0] - X) * br.KX < m)
    return Land()


ROAD = [(X, Y), (X + 1000 / br.KX, Y), (X + 3000 / br.KX, Y)]
SPANS = [      # the land, what most of it is, the stretches kept
    (on((9e9, 1)), 1, []),
    (on((2000, 1), (2200, 2), (9e9, 1)), 1, [[2, 2000, 2200]]),
    (on((150, 0), (2900, 1), (9e9, 3)), 1, [[0, 0, 150], [3, 2900, 3000]]),
    (on((2000, 1), (2020, 2), (9e9, 1)), 1, []),                       # the edge of a square, not a crossing
    (on((900, 1), (1100, 0), (9e9, 2)), 2, [[1, 0, 900], [0, 900, 1100]]),
]
for land, most, want in SPANS:
    got = br.spans(ROAD, most, land)
    assert got == want, (got, want)
assert br.spans(ROAD, 1, on((1000, 1), (2000, 2), (9e9, 1)), 6000) == [[2, 2000, 4000]]      # a simplified line of 3 km, a road of 6
print(f"stretches of other land: {len(SPANS)} of {len(SPANS)} cases right")
