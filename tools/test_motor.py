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
    ("its own yes for ATVs, two no, only nearby", ("Pine", ("N", "Y", "N"), 30), ROAD, [STATE, ("Pine", "USGS", "said yes")]),
    ("its own yes, nothing near", ("Pine", ATV, 400), ROAD, [STATE, ("Pine", "USGS", "said yes")]),
    ("the same, wide machines left blank", ("Pine", ATV, 30), ROAD, [STATE, ("Pine", "USGS", "said yes")]),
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
    return sorted((p["name"], p["source"], p.get("use", "") if p.get("motor") else "said yes" if p.get("yes") else "not confirmed" if p.get("note") == fetch_trails.BESIDE else "not decided" if p.get("note", "").endswith(fetch_trails.blm_public.NO_DECISION) else None) for p in (f["properties"] for f in got["trails"])), left or (
        ["drawn twice"] if copy[2] < 15 and metres([f for f in got["trails"] if f["properties"].get("motor")]) > 1060 else [])


def metres(motors):
    """How long the motor trails on the map are together: a stretch drawn twice shows here."""
    return sum(abs(b[0] - a[0]) * 79000 for f in motors for a, b in zip(f["geometry"]["coordinates"], f["geometry"]["coordinates"][1:]))


wrong = 0
# A "Yes" that only USGS's copy of the record has: (name, name of OpenStreetMap, words, page of a riding area) -> motor trail?, kind, first words of the note
SAYS = {"use": "ATV trail", "note": "", "by": "Bureau of Land Management trail records of 03/2026, from USGS", "yes": "motorcycles and ATVs"}
build_layers.roads.load = lambda name: [{"properties": {"kind": "Park Service land", "name": "A park"}, "geometry": {"type": "Polygon", "coordinates": [[[-71, 44], [-70.9, 44], [-70.9, 45], [-71, 45], [-71, 44]]]}},
    {"properties": {"kind": "BLM land"}, "geometry": {"type": "Polygon", "coordinates": [[[-71.4, 44.7], [-71.2, 44.7], [-71.2, 44.8], [-71.4, 44.8], [-71.4, 44.7]]]}}] if name == "land" else \
    [{"properties": {"source": "BLM"}, "geometry": {"type": "LineString", "coordinates": line(0)}}] if name == "trails" else []
PAGE = (-71.4, 44.7, -71.2, 44.9, ("motorcycles",), "https://www.blm.gov/visit/x", "December 28, 2026")
YES = [("Shoshone OHV Trail System - #1", None, 70000, (), (True, "ATV trail", "")), ("Williams Creek Trail", None, 70000, (), (None, None, "Motor use not confirmed: the USGS copy of the record says motorcycles and ATVs")),
       ("Soda Lake Boardwalk Trail", None, 70000, (), (None, None, None)), ("Colorado Trail", None, 70000, (), (None, None, None)), ("Pine", None, 3, (), (None, None, None)),
       ("Loop 3", None, 28000, (PAGE,), (True, "", "The page of this riding area names motorcycles. It does not say whether other motor vehicles may ride here")), ("Loop 3", None, 70000, (PAGE,), (None, None, "Motor use not confirmed: the USGS copy of the record says motorcycles and ATVs")),
       ("Loop 3", None, 36000, (PAGE,), (None, None, "Motor use not confirmed: the USGS copy of the record says motorcycles and ATVs")),      # in the page's box, but not on BLM land
       ("West Liston Avenue", None, 28000, (PAGE,), (None, None, "Motor use not confirmed: the USGS copy of the record says motorcycles and ATVs")),
       ("ATV Trail closed", None, 70000, (), (None, None, None)), ("ATV Boardwalk", None, 70000, (), (None, None, None)),
       ("", "Pine Ridge ATV Trail", 70000, (), (True, None, ""))]
for name, also, beside, pages, want in YES:
    build_layers.RIDE_PAGES = {"berlinnh": pages}
    f = {"properties": {"name": name, "source": "USGS", "yes": dict(SAYS)}, "geometry": {"type": "LineString", "coordinates": line(beside)}}
    build_layers.named_motor(build_layers.recorded_yes([f]))
    f["properties"]["also"] = also
    build_layers.recorded_yes(build_layers.named_motor([f], True), True)
    p = f["properties"]
    if (p.get("motor"), p.get("use"), p.get("note") or ("" if p.get("motor") else None)) != want or "yes" in p or p.get("motor") and (not p.get("by") or not p.get("unsure") and p.get("about") != build_layers.BY_NAME):
        wrong += 1
        print("WRONG: a Yes for", name or also, p)
build_layers.RIDE_PAGES = {"berlinnh": [(*PAGE[:4], ("motorcycles", "ATVs", "OHVs over 50 inches wide"), *PAGE[5:])]}
only = {"properties": {"name": "Pine", "source": "USGS", "yes": {**SAYS, "note": "State record: ATVs only", "yes": "ATVs"}}, "geometry": {"type": "LineString", "coordinates": line(28000)}}
if [build_layers.recorded_yes([only], True)[0]["properties"].get(k) for k in ("motor", "use", "note")] != [True, "ATV trail", "State record: ATVs only"]:      # the page names all three: the limit is the record's
    wrong += 1
    print("WRONG: the record allows less than the page", only)
hole = {"properties": {"kind": "BLM land"}, "geometry": {"type": "Polygon", "coordinates": [[[-71.4, 44.7], [-71.2, 44.7], [-71.2, 44.8], [-71.4, 44.8], [-71.4, 44.7]], [[-71.3005, 44.70], [-71.2995, 44.70], [-71.2995, 44.8], [-71.3005, 44.8], [-71.3005, 44.70]]]}}
load, build_layers.roads.load = build_layers.roads.load, lambda name: [hole] if name == "land" else []
across = {"properties": {"name": "Pine", "source": "USGS", "yes": dict(SAYS)}, "geometry": {"type": "LineString", "coordinates": [[-71.32, 44.75], [-71.28, 44.75]]}}
if build_layers.recorded_yes([across], True)[0]["properties"].get("motor"):      # both ends on BLM land, private ground between them
    wrong += 1
    print("WRONG: a stretch over other ground", across)
build_layers.roads.load = load
blank = {"properties": {"name": "Pine", "source": "USGS", "yes": {**SAYS, "note": "", "use": "", "yes": "motorcycles"}}, "geometry": {"type": "LineString", "coordinates": line(28000)}}
if [build_layers.recorded_yes([blank], True)[0]["properties"].get(k) for k in ("motor", "use", "note")] != [True, "", "The USGS copy of the record names motorcycles. It does not say whether other motor vehicles may ride here"]:      # blank fields are no "no"
    wrong += 1
    print("WRONG: a blank field is no no", blank)
park = {"properties": {"name": "Pine", "source": "USGS", "yes": dict(SAYS)}, "geometry": {"type": "LineString", "coordinates": [[-70.95, 44.5], [-70.94, 44.51]]}}
if build_layers.recorded_yes([park], True)[0]["properties"] != {"name": "Pine", "source": "USGS", "nomotor": "all"}:
    wrong += 1
    print("WRONG: in a national park", park)
# Sources fetched before "yes" was there call a USGS copy of the state's old record a motor trail outright (New Hampshire, December 27, 2026: Town Line Road, East Weare Road)
for by, name, want in (("New Hampshire trail records, from USGS", "Town Line Road", (None, None, "Motor use not confirmed: the USGS copy of the record says motor vehicles")), ("New Hampshire trail records, from USGS", "ATV Trail", (True, True, None)),
                       ("New Hampshire trail records", "Town Line Road", (True, None, None)), ("Michigan state trail records of 06/2025, from USGS", "Town Line Road", (True, None, None))):
    f = {"properties": {"name": name, "source": "USGS", "motor": True, "by": by}, "geometry": {"type": "LineString", "coordinates": line(70000)}}
    p = build_layers.recorded_yes(build_layers.recorded_yes([f]), True)[0]["properties"]
    if tuple(p.get(k) for k in ("motor", "unsure", "note")) != want or "yes" in p or bool(p.get("by")) != bool(want[0]):
        wrong += 1
        print("WRONG: a copy in sources of the older form", p)
was_load = build_layers.roads.load      # a trail whose middle lies outside a wilderness and whose end lies inside
build_layers.roads.load = lambda name: [{"properties": {}, "geometry": {"type": "Polygon", "coordinates": [[[-71.5, 44], [-71.4, 44], [-71.4, 45], [-71.5, 45], [-71.5, 44]]]}}] if name == "wilderness" else []
for line_, note in (([[-71.55, 44.5], [-71.52, 44.5], [-71.49, 44.5]], None), ([[-71.55, 44.5], [-71.52, 44.5]], "Motor use not confirmed")):
    f = {"properties": {"name": "Pine", "source": "USGS", "yes": dict(SAYS)}, "geometry": {"type": "LineString", "coordinates": line_}}
    if (build_layers.recorded_yes([f], True)[0]["properties"].get("note") or "x").split(":")[0] != (note or "x"):
        wrong += 1
        print("WRONG: partly in a wilderness", f)
build_layers.roads.load = was_load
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
for name, also, want in (("Kentuck ORV Loop 4", None, True), ("Silver Lake State Park - Foot Trail", "ORV Scramble Area Exit", None), ("Headquarters Lake Equestrian Trail", "ORV Route 3", None), ("Prt", "Pine Ridge ORV Trail", True), ("No ORV Trail", None, None),
                         ("Illegal ATV Trail-Old Skid Road", None, None), ("Unofficial Use Trail (no bikes or motorized)", None, None), ("Trail No. 5 ATV", None, True), ("No Name ATV 725", None, True)):
    got = build_layers.named_motor([{"properties": {"name": name, "also": also, "source": "USGS"}}], True)[0]["properties"].get("motor")
    if got != want:
        wrong += 1
        print("WRONG:", name, also, got)
GAME = {"by": "Pennsylvania Game Commission trail records of 06/2020, from USGS", "yes": "ATVs"}      # its routes for disabled persons: by permit, never a motor trail
AID = "Disabled person access route"
for name, yes, states, want, note in (("ATV\\ Disabled Person Route", None, ("PA",), AID, "GAME"), ("ATV/Disabled Person Route", GAME, ("PA",), AID, "GAME"), ("Disabled Person Route", None, ("PA", "NJ"), AID, "GAME"),
                                      ("ATV ONLY Disabled Access Rd", GAME, ("NY", "PA"), AID, "GAME"), ("Mud Pond", GAME, ("PA",), "Mud Pond", "GAME"), ("", GAME, ("PA",), AID, "GAME"),
                                      ("Brooks Brake Handicap ATV Trail", None, ("LA",), "Brooks Brake Handicap ATV Trail", "AID"), ("Disabled Hunter Loop", None, ("MD", "PA"), "Disabled Hunter Loop", "AID"),
                                      ("White Handicap Trail", None, ("WA",), "White Handicap Trail", None), ("Disabled Access Ramp", None, ("CO",), "Disabled Access Ramp", None), ("Rocky Gap ATV", None, ("PA",), "Rocky Gap ATV", None)):
    was, build_layers.areas.STATES = build_layers.areas.STATES, states
    f = {"properties": {"name": name, "source": "USGS", "motor": False, **({"yes": dict(yes, use="ATV trail", note="")} if yes else {})}, "geometry": {"type": "LineString", "coordinates": line(0)}}
    got = build_layers.recorded_yes(build_layers.named_motor(build_layers.recorded_yes(build_layers.named_motor(build_layers.aid_routes(build_layers.aid_routes([f])))), True), True)[0]["properties"]
    build_layers.areas.STATES = was
    words = {"GAME": build_layers.GAME_LANDS["note"], "AID": build_layers.AID_WORDS["note"]}.get(note)
    if got.get("name") != want or bool(got.get("motor")) != (name == "Rocky Gap ATV") or got.get("note") != words or bool(got.get("url")) != (note == "GAME"):
        wrong += 1
        print("WRONG: a route for disabled persons", name, got)
for name, note, want in (("Engineer Pass Road", "Motor use not confirmed: x", True), ("County Road 33a", "Motor use not confirmed: x", True), ("Silver Creek Trail", "Motor use not confirmed: x", False), ("Alaska Basin Road", None, False)):
    if build_layers.road_said({"note": note}, name) != want:
        wrong += 1
        print("WRONG: a road in Search", name)
near, far = ({"type": "LineString", "coordinates": line(b)} for b in (0, 30000))      # Search: a listed "Loop 3" says nothing about another one 30 km away
guess = {"properties": {"name": "Loop 3", "motor": True, "unsure": True}, "geometry": far}
rows = [["Loop 3", "Motor trail", -71.3, 44.5, -71.28, 44.5], ["Loop 3", "Motor trail", -71.3, 44.77, -71.28, 44.771]]
if [r[1] for r in build_layers.unconfirmed(rows, [{"properties": {"name": "Loop 3", "motor": True}, "geometry": near}, guess], [])] != ["Motor trail", build_layers.NOT_CONFIRMED] \
        or build_layers.unconfirmed(rows, [guess], [{"properties": {"id": "Loop 3"}, "geometry": far}]) != rows:
    wrong += 1
    print("WRONG: Search and a second trail of the same name")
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
    ("on a road 40 m away: as if no motor trail were there", ("Pine", ("Y", "N", "N"), 40), [("Flat Loop", "OHV", "Y", 0, 1000)], [("Pine", "USGS", "said yes")]),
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
fetch_trails.areas.OREGON = False
two = [{"properties": {"name": "Pine", "sourceoriginator": "New Hampshire GRANIT", **dict(zip(fetch_trails.MACHINES, ATV))},
        "geometry": {"type": "MultiLineString", "coordinates": [line(400, 0, 400), line(400, 600, 1000)]}}]      # one record, two lines (Farmington's Glade Run stopped the fetch)
one = []
run(CASES[0][1], ROAD)                              # sets the made-up servers
fetch_roads.arcgis = lambda url, *a, **k: two if url == fetch_trails.TRAILS else []
fetch_trails.save = lambda name, feats: one.extend(feats) if name == "trails" else None
with contextlib.redirect_stdout(io.StringIO()):
    fetch_trails.main()
if [bool(f["properties"].get("yes")) for f in one if f["properties"]["name"] == "Pine"] != [True, True]:
    wrong += 1
    print("WRONG: two lines of one record", one)
# "Not confirmed" beside a confirmed route (build_layers.beside_confirmed): made-up lines, metres along and beside. want: the stretches that stay
def shape(*pts):
    return {"type": "LineString", "coordinates": [[round(-71.3 + x / 79400, 6), round(44.5 + y / 111132, 6)] for x, y in pts]}


GUESS, SURE = {"name": "Pine ORV Trail", "motor": True, "about": build_layers.BY_NAME}, {"name": "Oak", "motor": True, "use": "UTV trail"}
OAK = [(SURE, [(0, 0), (1000, 0)])]
BESIDE_CASES = [
    ("beside it all the way", [(0, 8), (1000, 8)], OAK, []),
    ("20 m away", [(0, 20), (1000, 20)], OAK, [(0, 1000)]),
    ("the last 500 m its own", [(0, 8), (1500, 8)], OAK, [(1012, 1500)]),
    ("60 m its own", [(0, 8), (1075, 8)], OAK, []),
    ("both ends its own, a piece in the middle shared", [(-500, 8), (1500, 8)], OAK, [(-500, -12), (1012, 1500)]),
    ("only a crossing", [(500, -400), (500, 400)], OAK, [(500, 500)]),
    ("two crossings 60 m apart", [(500, -400), (500, 30), (560, 30), (560, -400)], OAK, [(500, 560)]),
    ("80 m shared at a junction", [(920, 5), (1000, 5), (1000, 600)], OAK, [(920, 1000)]),
    ("70 m apart in the middle", [(0, 8), (400, 8), (410, 30), (460, 30), (470, 8), (1000, 8)], OAK, []),
    ("short, and its own", [(0, 50), (60, 50)], OAK, [(0, 60)]),
    ("beside another one that is not confirmed", [(0, 8), (1000, 8)], [(GUESS, [(0, 0), (1000, 0)])], [(0, 1000)]),
    ("beside a hiking trail", [(0, 8), (1000, 8)], [({"name": "Oak", "motor": False}, [(0, 0), (1000, 0)])], [(0, 1000)]),
    ("its record only unsure", [(0, 8), (1000, 8)], OAK, [], {"name": "Pine", "motor": True, "unsure": True}),
    ("confirmed itself", [(0, 8), (1000, 8)], OAK, [(0, 1000)], {"name": "Pine", "motor": True}),
    ("a hiking trail beside it", [(0, 8), (1000, 8)], OAK, [(0, 1000)], {"name": "Pine", "motor": False}),
]
for what, pts, others, want, *own in BESIDE_CASES:
    for by_forest in (False, True):                     # the confirmed one among the trails, or a route of the MVUM
        if by_forest and others is not OAK:
            continue
        rest = [{"properties": dict(p), "geometry": shape(*q)} for p, q in others]
        with contextlib.redirect_stdout(io.StringIO()):
            got = build_layers.beside_confirmed([{"properties": dict((own or [GUESS])[0]), "geometry": shape(*pts)}] + ([] if by_forest else rest), rest if by_forest else [])
        got = [f for f in got if f["properties"]["name"].startswith("Pine")][:1]
        left = [(min(q), max(q)) for f in got for c in build_layers.lines(f["geometry"]) for q in [[(x + 71.3) * 79400 for x, _ in c]]]
        if len(left) != len(want) or any(abs(a - b) > 16 for one, two in zip(left, want) for a, b in zip(one, two)):
            wrong += 1
            print("WRONG: beside a confirmed route:", what, "\n  want", want, "\n  got ", left)
CASES += BLM_CASES + BESIDE_CASES
print("motor trails:", len(CASES) + 47 - wrong, "of", len(CASES) + 47, "cases right")
sys.exit(1 if wrong else 0)
