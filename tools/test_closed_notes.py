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

# Inside an open riding area BLM's own records can disagree (data/blm_disagree.geojson): the planner warns there, and refuses the rest of the same line
with open(os.path.join(ROOT, "data", "blm_disagree.geojson")) as f:
    asked = json.load(f)["features"]
shut = {"src": "B", "note": "BLM: closed to public motor vehicles"}
for g in asked:
    assert br.disagree(shut, g["geometry"]) == ([], [g["geometry"]]), g["properties"]
    assert br.disagree({"src": "O"}, g["geometry"]) == ([g["geometry"]], []), "only for a line of BLM's list"
line = asked[1]["geometry"]["coordinates"]
far = [[x, y + .02] for x, y in line[::-1]]
no, ask = br.disagree(shut, {"type": "LineString", "coordinates": line + far})
assert [len(a["coordinates"]) for a in ask] == [len(line)] and [len(a["coordinates"]) for a in no] == [len(far) + 1], "cut where the stretch ends"
said = """
const W = require('./js/plan-worker.js'), rec = JSON.parse(require('fs').readFileSync(0, 'utf8')), out = [];
for (const kind of ['car', 'utv', 'atv', 'motorcycle']) for (const way of ['track', 'unclassified']) { const j = W.judge([way, {}], rec, 0, kind, 715, true); out.push(!!j && !!(j.say & W.F.unread) && !(j.say & W.F.listed) && j.cost > 2.5); }
console.log(out.every(Boolean));"""
assert subprocess.run(["node", "-e", said], cwd=ROOT, input=json.dumps(["B", "", "road", br.DISAGREE]), capture_output=True, text=True).stdout.strip() == "true", "warned, not refused, not listed"
print(f"BLM's records disagree: {len(asked)} stretches warn")
