"""A trail that BLM's plan closed to motor vehicles stays closed in the trip planner: the note on the trail, through the record build_routes.py makes of it, to what
js/plan-worker.js says for each vehicle. Made-up lines, no network (it needs node):  python3 tools/test_closed_notes.py"""
import json
import os
import subprocess

import build_routes as br

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
X, Y = (br.BOX[0] + br.BOX[2]) / 2, (br.BOX[1] + br.BOX[3]) / 2
LINE = [[X, Y + k * 100 / br.KY] for k in range(11)]
ALL, NONE = [115, 715], []
NOTES = [      # the note, the days (month and day) on which no motor vehicle may use it
    ("BLM: closed to motor vehicles by the 2023 travel plan", ALL),           # Moab, San Rafael: the planner did not read it until December 28, 2026
    ("BLM: closed to motor vehicles by the 2024 travel plan", ALL),
    ("BLM: closed to motor vehicles by the 2031 travel plan", ALL),
    ("BLM: closed to motor vehicles by the 2023 travel plan. Bicycles are allowed", ALL),
    ("BLM: closed to motor vehicles by its travel plan", ALL),
    ("BLM: closed to motor vehicles", ALL),
    ("BLM: closed to public motor vehicles", ALL),
    ("BLM: Closed to all motorized use under the new plan", ALL),              # words nobody has written yet
    ("BLM: a closure of the field office holds here", ALL),
    ("State record: closed to motor vehicles", ALL),
    ("BLM: closed by its travel plan, though a newer BLM list shows it open. Ask BLM first", ALL),
    ("BLM: Closed January 1 - April 30", [115]),
    ("", NONE),
]
br.near_areas = lambda: ["bigsur"]
tries = []
for name in ("Dead Cow", None):
    for note, shut in NOTES:
        p = {"name": name, "note": note, "motor": False, "wilderness": False}
        br.layer = lambda layer, area=None, p=p: [{"geometry": {"type": "LineString", "coordinates": LINE}, "properties": p}] if layer == "trails" else []
        recs = br.Records()
        got, sure = recs.match(LINE, name or "")
        assert bool(shut) == (got is not None), (note, "no record")
        assert got is None or sure, (note, "not sure")
        tries.append({"note": note, "name": name or "", "rec": None if got is None else recs.table[got], "shut": shut})
JS = """
const W = require('./js/plan-worker.js'), wrong = [];
for (const t of JSON.parse(require('fs').readFileSync(0, 'utf8'))) for (const day of [115, 715]) for (const kind of ['car', 'utv', 'atv', 'motorcycle', 'bicycle', 'foot']) {
  // a dirt track that the map itself has open to every vehicle, and a path for motorcycles
  for (const row of [['track', { motor_vehicle: 'yes' }], ['path', { motorcycle: 'designated' }]]) {
    if (row[0] === 'path' && kind !== 'motorcycle') continue;
    const goes = !!W.judge(row, t.rec, 0, kind, day, t.rec ? W.sameRoad(t.name, t.rec) : undefined), may = !(t.shut.includes(day) && !/bicycle|foot/.test(kind));
    if (goes !== may) wrong.push([t.note, t.name, kind, day, row[0], goes ? 'offered' : 'refused']);
  }
}
console.log(JSON.stringify(wrong));
"""
wrong = json.loads(subprocess.run(["node", "-e", JS], cwd=ROOT, input=json.dumps(tries), capture_output=True, text=True, check=True).stdout)
assert not wrong, wrong
print(f"trails closed by a note: {len(NOTES)} notes right, for every vehicle")

# A track that runs on a closed line only in part, or on several pieces of it: the planner must not send motors through. [(record, metres east, from, to)], the way's name, the share, sure enough to refuse?
SHUT, NOTE, OPEN = ["X", ""], ["B", "Dead Cow", "", NOTES[0][0]], ["B", "", "open", ""]
ALONG = [
    ([(SHUT, 5, 0, 500), (NOTE, 5, 500, 1000)], "", 1, True),            # two pieces of one closure
    ([(SHUT, 5, 0, 500)], "", .5, True),                                 # the first half only: still no way through
    ([(SHUT, 5, 0, 500)], "Old Mine Road", .5, True),
    ([(SHUT, 5, 0, 1000), (OPEN, 1, 0, 1000)], "", 0, False),            # the open road is the track, the closed one lies beside it
    ([(SHUT, 1, 0, 1000), (OPEN, 9, 0, 1000)], "", 1, True),
    ([(SHUT, 5, 0, 1000), (["N", "Loop", "", "50"], 1, 0, 1000)], "", 1, True),       # a state's list beside it opens nothing
    ([(SHUT, 5, 0, 1000), (["B", "Loop", "", "State record: no bicycles"], 1, 0, 1000)], "", 1, True),
    ([(SHUT, 20, 0, 1000)], "", 0, False),                               # too far beside
    ([(SHUT, 5, 0, 200)], "", .2, False),                                # a short part: said, not refused
    ([(["X", "Ridge Trail (Closed)", "all"], 5, 0, 1000)], "", 0, False),        # closed by its own name: match() decides
    ([(["B", "Loop", "", "BLM: Closed January 1 - April 30"], 5, 0, 1000)], "", 0, False),       # closed on some days only
    ([(["B", "Loop", "", "BLM: closed to motor vehicles from January 1 - April 30"], 5, 0, 1000)], "", 0, False),
]
br.layer = lambda layer, area=None: []
for lines, name, want, refuse in ALONG:
    recs = br.Records()
    for row, off, a, b in lines:
        recs.table.append(row)
        recs.number.append("")
        for k in range(a, b, 50):
            x, y = (X * br.KX) + off, Y * br.KY + k
            for cell in {(int(x // 100), int(q // 100)) for q in (y, y + 50)}:
                recs.grid.setdefault(cell, []).append((x, y, x, y + 50, len(recs.table) - 1))
    rec, share, longest = recs.closed_along(LINE, name)
    assert abs(share - want) < .03 and (share >= br.MAYBE) == refuse and (rec is None) == (not want), (lines, name, rec, share, longest)
print(f"tracks along a closed line: {len(ALONG)} of {len(ALONG)} cases right")

# Where a track is cut: its closed stretch, so that the rest stays open
CUT = [([(SHUT, 5, 0, 500)], [5]), ([(SHUT, 5, 300, 600)], [3, 6]), ([(SHUT, 5, 0, 1000)], []), ([(SHUT, 5, 0, 50)], []), ([(OPEN, 5, 0, 1000)], []),
       ([(SHUT, 5, 0, 500), (SHUT, 5, 550, 1000)], [])]          # a gap of 50 m opens nothing
for lines, want in CUT:
    recs = br.Records()
    for row, off, a, b in lines:
        recs.table.append(row)
        recs.number.append("")
        for k in range(a, b, 50):
            x, y = (X * br.KX) + off, Y * br.KY + k
            for cell in {(int(x // 100), int(q // 100)) for q in (y, y + 50)}:
                recs.grid.setdefault(cell, []).append((x, y, x, y + 50, len(recs.table) - 1))
    assert recs.cuts(LINE, "") == want, (lines, want, recs.cuts(LINE, ""))
print(f"closed stretches cut out: {len(CUT)} of {len(CUT)} cases right")

# A BLM road record on the rest of a track must not hide a short closed stretch.
for length, expected in ((20, (1, True)), (50, (0, False)), (400, (0, True))):
    def piece(start, end, kind):
        return {"geometry": {"type": "LineString", "coordinates": [[X, Y + m / br.KY] for m in (start, end)]},
                "properties": {"kind": kind, "src": "B", "open": kind == "open"}}
    roads = [piece(0, length, "closed"), piece(length, 1000, "open")]
    br.layer = lambda layer, area=None: roads if layer == "roads_added" else []
    records = br.Records()
    assert br.track_record(records, LINE, "", 1, True) == expected, length

# A short link with the first two thirds on a closure still carries the warning.
br.layer = lambda layer, area=None: [piece(0, 15, "closed")] if layer == "roads_added" else []
assert br.track_record(br.Records(), [[X, Y], [X, Y + 22 / br.KY]], "", None, False) == (0, False)

# One closed road in pieces of several names: together they close it. Half of it closed, or one half that says something else, is only a warning
SAID = "BLM: Closed to off-highway riding; only designated county roads and highways are open"
half = lambda a, b, name, note: {"geometry": {"type": "LineString", "coordinates": LINE[a:b + 1]}, "properties": {"kind": "other", "src": "B", "name": name, "note": note}}
for lines, want in (([half(0, 5, "OM7349", SAID), half(5, 10, "OM7350", SAID)], True), ([half(0, 5, "OM7349", SAID)], False), ([half(0, 6, "OM7349", SAID), half(6, 10, "OM7350", "BLM: Street-legal vehicles only")], False)):
    br.layer = lambda layer, area=None, lines=lines: lines if layer == "roads_added" else []
    assert br.Records().match(LINE, "")[1] == want, (lines, want)
# A track that BLM closes to off-highway riding on its first 600 m: cut there, and that stretch is closed to riding. A closure to everybody beside it does not open it
br.layer = lambda layer, area=None: [half(0, 6, "OM7349", SAID)] if layer == "roads_added" else []
recs = br.Records()
assert recs.cuts(LINE, "") == [6] and recs.closed_along(LINE[:7], "", br.closed_to_riding)[1] > .95 and recs.closed_along(LINE, "")[0] is None, "closed to riding"
br.layer = lambda layer, area=None: [half(0, 6, "OM7349", SAID), {**half(0, 6, "", "BLM: closed to public motor vehicles"), "properties": {"kind": "closed", "note": "BLM: closed to public motor vehicles"}}] if layer == "roads_added" else []
assert br.Records().closed_along(LINE[:7], "", br.closed_to_riding)[1] > .95, "a closure opens nothing"
# Closed to riding first, to everybody after it: cut between the two, for a car is only warned on the first (CL8315 near Rasor). A short gap between them goes to the longer one
full = lambda a, b: {"geometry": {"type": "LineString", "coordinates": LINE[a:b + 1]}, "properties": {"kind": "closed", "src": "B", "note": "BLM: closed to public motor vehicles"}}
for lines, want in (([half(0, 6, "OM7349", SAID), full(6, 10)], [6]), ([half(0, 3, "OM7349", SAID), full(3, 10)], [3]), ([full(0, 4), full(4, 10)], [])):
    br.layer = lambda layer, area=None, lines=lines: lines if layer == "roads_added" else []
    assert br.Records().cuts(LINE, "") == want, (want, br.Records().cuts(LINE, ""))
# A full closure of 60 m on a long track: too short to cut out, but said where it is this track's own (its name, or a line that lies on it as a whole). Not where a closed branch leaves at a small angle
bit = lambda c, name: {"geometry": {"type": "LineString", "coordinates": c}, "properties": {"kind": "closed", "src": "B", "name": name, "note": "BLM: closed to public motor vehicles"}}
on = lambda m, off=0: [X + off / br.KX, Y + m / br.KY]
for lines, name, want in (([bit([on(420), on(480)], "")], "", True), ([bit([on(420), on(480), on(700, 200)], "Pipkin Road")], "Pipkin Road", True), ([bit([on(0), on(50, 10), on(400, 150)], "")], "Pipkin Road", False)):
    br.layer = lambda layer, area=None, lines=lines: lines if layer == "roads_added" else []
    recs = br.Records()
    assert recs.cuts(LINE, name) == [] and recs.closed_along(LINE, name)[2] < 100 and (max(recs.own.values(), default=0) >= 30) == want, (name, want, recs.own)
# Plain closures of two names on one road (East High Chaparral Road in Idaho) are not added up: a car is warned there, not refused
closed = lambda a, b, name: {"geometry": {"type": "LineString", "coordinates": LINE[a:b + 1]}, "properties": {"kind": "closed", "src": "B", "name": name, "note": "BLM: closed to public motor vehicles"}}
br.layer = lambda layer, area=None: [closed(0, 5, "High Chaparell Rd"), closed(5, 10, "East High Chaparral Road")] if layer == "roads_added" else []
assert br.Records().match(LINE, "East High Chaparral Road")[1] is False, "two closures of other names on an ordinary road"
br.layer = lambda layer, area=None: []
print("one closed road in several pieces: 4 of 4 cases right")

# A road that is cut at a closure: a piece on the edge of a wilderness does not become a wilderness trail, one well inside it does (Paiute, 767 m from the edge)
class East:
    at = staticmethod(lambda p: p[1] >= LINE[5][1])
    def __init__(self, deep):
        self.edge = lambda p: deep
near, deep = East(8), East(767)
assert not br.in_wilderness(near, LINE, LINE[5:]) and br.in_wilderness(deep, LINE, LINE[5:]) and not br.in_wilderness(deep, LINE, LINE[:6]), "the edge, or well inside"
goes_in, along = East(0), East(0)          # as measured: a track into the Kingston Range, and a road along an edge
for ground, depths in ((goes_in, [54, 100, 140, 209, 254]), (along, [9, 49, 96, 38, 17])):
    ground.edge = lambda p, d=dict(zip([tuple(q) for q in br.middles(LINE[4:])], depths)): d[tuple(p)]
    ground.at = lambda p: p[1] >= LINE[4][1]
assert br.in_wilderness(goes_in, LINE, LINE[4:]) and not br.in_wilderness(along, LINE, LINE[4:]), "the middle one of the depths"
assert br.in_wilderness(near, LINE[5:], LINE[5:]) and not br.in_wilderness(deep, LINE, LINE), "a way that was not cut: as before"
square = br.Ground()
x0, y0 = br.BOX[0] + .1, br.BOX[1] + .1
square.paint({"type": "Polygon", "coordinates": [[[x0, y0], [x0 + .1, y0], [x0 + .1, y0 + .1], [x0, y0 + .1], [x0, y0]]]}, 1)
assert abs(square.edge([x0 + .05, y0 + .001]) - .001 * br.KY) < 1, "metres to the edge"

# BLM's own records can disagree (data/blm_disagree.geojson): there the map and the planner warn, or say what BLM's page says, and the rest of the same line stays closed
import blm_disagree as bd
with open(os.path.join(ROOT, "data", "blm_disagree.geojson")) as f:
    asked = json.load(f)["features"]
shut = {"src": "B", "kind": "closed", "note": "BLM: closed to public motor vehicles"}
ridden = {"src": "B", "kind": "other", "note": SAID}
for g in asked:
    mine, theirs, words = (ridden, shut, bd.RIDERS) if g["properties"].get("riders") else (shut, ridden, bd.ASK)
    assert bd.split(mine, g["geometry"]) == [(g["geometry"], g["properties"].get("says") or words)] and bd.split(theirs, g["geometry"]) == [(g["geometry"], None)], g["properties"]
    if mine is ridden:
        continue
    for other in ({"src": "O"}, {"kind": "other"}, {"note": "BLM: closed to motor vehicles by its travel plan"}):
        assert bd.split({**shut, **other}, g["geometry"]) == [(g["geometry"], None)], "only for a line that BLM's list keeps for permitted users"
line = asked[1]["geometry"]["coordinates"]
far = [[x, y + .02] for x, y in line[::-1]]
both = bd.put([{"type": "Feature", "properties": shut, "geometry": {"type": "LineString", "coordinates": line + far}}])
assert [(f["properties"]["kind"], len(f["geometry"]["coordinates"])) for f in both] == [("other", len(line)), ("closed", len(far) + 1)], "cut where the stretch ends"
JUDGE = """
const W = require('./js/plan-worker.js'), V = require('./js/vehicles.js'), says = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(['car', 'utv', 'atv', 'motorcycle'].map(k => ['track', 'unclassified'].map(w => { const j = W.judge([w, {}], ['B', '', 'road', says], 0, k, 715, true); return !j ? 'no' : j.say & W.F.listed ? 'listed' : j.say & W.F.unread ? 'ask' : 'yes'; }).join()
  + ' ' + V.verdict('roads_added', { kind: 'other', src: 'B', note: says }, k, 715).v).join(' | '));"""
judged = {w: subprocess.run(["node", "-e", JUDGE], cwd=ROOT, input=json.dumps(w), capture_output=True, text=True).stdout.strip() for w in {w for _, w, _ in bd.stretches()}}
assert judged == {bd.ASK: " | ".join(["ask,ask limited"] * 4), bd.RIDERS: " | ".join(["ask,ask limited"] * 4), "BLM: Street-legal vehicles only": "yes,yes none | " + " | ".join(["no,no no"] * 3)}, judged
print(f"BLM's records disagree: {len(asked)} stretches, the same words on the map and in the planner")

# A trail closed to motor vehicles that follows a road is not the road
HORSE, CANYON = ["B", "Navajo Lake Horse Trail 83", "", "BLM: closed to motor vehicles"], ["B", "Black Canyon Trail", "", "BLM: closed to motor vehicles"]
BESIDE = [("unclassified", "Delasso Loos Road (CR 363)", HORSE, True), ("unclassified", "Maggie Mine Road", CANYON, True), ("track", "Smith Pass Road", HORSE, True), ("service", "", HORSE, True),
          ("track", "", HORSE, False), ("track", "Black Canyon Trail (BCT)", CANYON, False), ("path", "Some Other Trail", CANYON, False), ("service", "Black Canyon Trail", CANYON, False),
          ("unclassified", "East Hilton Ranch Road (910-B)", ["B", "East Hilton Ranch Road", "", "BLM: closed to motor vehicles"], False),
          ("track", "Castle Creek Road (FR 684)", ["B", "Castle Creek Road", "", "BLM: closed to motor vehicles"], False),
          ("track", "Water Tank Trail", ["B", "4466", "", "BLM: closed to motor vehicles"], False), ("unclassified", "", ["B", "1004", "", "BLM: closed to motor vehicles"], False),
          ("unclassified", "Castle Creek Road (FR 684)", ["B", "Castle Creek Trail 239", "", "BLM: closed to motor vehicles"], True),       # one name, another number
          ("track", "Castle Creek Road 684", ["B", "Castle Creek Trail 684", "", "BLM: closed to motor vehicles"], False),
          ("service", "", ["B", "", "", "BLM: closed to motor vehicles"], False), ("unclassified", "Some Road", ["X", "Old Trail"], False),
          ("unclassified", "Some Road", ["B", "Old Trail", "", "BLM: Closed January 1 - April 30"], False)]
for cls, name, row, want in BESIDE:
    assert br.trail_beside(cls, name, row) == want, (cls, name, row)
print(f"trails that follow a road: {len(BESIDE)} of {len(BESIDE)} cases right")

# A closed trail that only crosses a track without a name, or cuts over it on the slant, says nothing about the track. The same line along it does.
for (ax, ay, bx, by), want in (((-300, 500, 300, 500), False), ((-250, 200, 250, 800), False), ((5, 0, 5, 1000), True)):
    recs = br.Records()
    recs.table.append(CANYON)
    recs.number.append("")
    recs.shuts.append("")
    n = 20
    for k in range(n):
        x, y, u, v = (X * br.KX + ax + (bx - ax) * k / n, Y * br.KY + ay + (by - ay) * k / n, X * br.KX + ax + (bx - ax) * (k + 1) / n, Y * br.KY + ay + (by - ay) * (k + 1) / n)
        for cell in {(int(q // 100), int(r // 100)) for q in (x, u) for r in (y, v)}:
            recs.grid.setdefault(cell, []).append((x, y, u, v, 0))
    got, share = recs.match(LINE, "")[0], recs.closed_along(LINE, "")[1]
    assert (got is not None, share >= br.MAYBE, recs.cuts(LINE, "")) == (want, want, []), ((ax, ay, bx, by), got, share)
print("a closed trail across a track without a name leaves it alone, along it closes it")
