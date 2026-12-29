#!/usr/bin/env python3
"""Two of BLM's routes side by side, one closed and one open: both stay, each with its own words. Right on each other they are one road, and it is closed.
And BLM's short records: kept where they join on to another line, left out where they stand alone. Made-up lines, no network.

    ~/.cache/trailcheat/venv/bin/python tools/test_open_beside.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile

os.environ["AREA"] = "tuscarora"          # a square in Nevada: BLM's list and nothing else
import areas            # noqa: E402
import blm_public       # noqa: E402
import fetch_roads      # noqa: E402
import utah as rules    # noqa: E402

LON, LAT = (areas.BOX[0] + areas.BOX[2]) / 2, (areas.BOX[1] + areas.BOX[3]) / 2
NOTE = "BLM: closed to motor vehicles"
rules.only_listed_routes = lambda: (None, None)
SAME, SAVED, ARCGIS = fetch_roads.same_as_built, fetch_roads.saved, fetch_roads.arcgis      # run() puts others in their place


def line(north, start=0, end=1000):
    return {"type": "LineString", "coordinates": [[LON + x / fetch_roads.KX, LAT + north / fetch_roads.KY] for x in range(start, end + 1, 10)]}


def shut(north, *at):
    return ("closed", "", line(north, *at), {"note": NOTE})


def free(north, *at):
    return ("open", "", line(north, *at), {"open": True})


def hump(high):
    """600 m on a road, but for a bend that goes `high` metres to the side."""
    at = [(0, 0), (240, 0), (270, high), (330, high), (360, 0), (600, 0)]
    return ("open", "", {"type": "LineString", "coordinates": [[LON + x / fetch_roads.KX, LAT + y / fetch_roads.KY] for x, y in at]}, {"open": True})


def run(blm, trails=(), osm_on_map=(), osm=(), total=False, utah=False, old=None):
    areas.UTAH = utah
    blm_public.road_items = lambda state: list(blm) if state == "NV" else []
    fetch_roads.arcgis = lambda *a, **k: []
    fetch_roads.overpass = lambda q: [{"tags": {"highway": "track"}, "geometry": [{"lon": x, "lat": y} for x, y in g["coordinates"]]} for g in osm]
    r = fetch_roads.roads
    r.roads, r.streets, r.mains = (lambda **k: []), (lambda: []), (lambda: [])
    r.load = lambda name: [{"properties": {"note": NOTE}, "geometry": g} for g in trails] if name == "trails" else [{"properties": {}, "geometry": g} for g in osm_on_map] if name == "mvum_roads" else []
    areas.fetched, areas.east = (lambda *a: None), (lambda what: [])
    fetch_roads.osm_day = lambda: ""
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        areas.DATA = d
        if old is not None:           # --add-blm on a square that holds these lines
            fetch_roads.saved, fetch_roads.saved_ways, fetch_roads.same_as_built = (lambda path, what: {"features": old}), (lambda: []), (lambda have: None)
            with open(os.path.join(d, "roads_more.geojson"), "w") as f:
                json.dump({"features": old}, f)
        fetch_roads.main(add=old is not None)
        out = json.load(open(os.path.join(d, "roads_more.geojson")))["features"]
    if old is not None:
        assert out[:len(old)] == old          # nothing that was there changes
        return out
    got = []
    for f in out:
        p, c = f["properties"], f["geometry"]["coordinates"]
        assert (p["kind"] == "closed") == (p.get("note") == NOTE) and (p["kind"] == "open") == bool(p.get("open")), p      # each with its own words
        got.append((p["kind"], round(abs(c[-1][0] - c[0][0]) * fetch_roads.KX / 100)))
    return sorted(got) if not total else (len(got), round(sum(abs(f["geometry"]["coordinates"][-1][0] - f["geometry"]["coordinates"][0][0]) for f in out) * fetch_roads.KX))


CASES = [      # (kind, length in 100 m)
    ("10 m apart: both stay", run([free(10), shut(0)]), [("closed", 10), ("open", 10)]),
    ("the same, the closed one first in the list", run([shut(0), free(10)]), [("closed", 10), ("open", 10)]),
    ("20 m apart", run([shut(0), free(20)]), [("closed", 10), ("open", 10)]),
    ("4 m apart: one road, and it is closed", run([free(4), shut(0)]), [("closed", 10)]),
    ("the closed one lies beside the first half only", run([shut(0, 0, 500), free(10)]), [("closed", 5), ("open", 10)]),
    ("the closed one is a trail that is on the map already", run([free(10)], trails=[line(0)]), [("open", 10)]),
    ("two open ones 10 m apart: one road drawn twice", run([free(10), free(0)]), [("open", 10)]),
    ("two closed ones 10 m apart", run([shut(10), shut(0)]), [("closed", 10)]),
    ("an OpenStreetMap track beside a closed one is no road of its own", run([shut(0)], osm=[line(10)]), [("closed", 10)]),
]
chain = [free(0, x, x + 60) for x in range(0, 600, 60)]
SHORT = [      # (pieces, metres)
    ("a chain of ten records of 60 m", run(chain, total=True), (10, 600)),
    ("the same out of order", run(chain[::-1], total=True), (10, 600)),
    ("a closed chain", run([shut(0, x, x + 60) for x in range(0, 600, 60)], total=True), (10, 600)),
    ("one record of 60 m alone", run([free(0, 0, 60)], total=True), (0, 0)),
    ("one of 60 m that goes on from a road on the map", run([free(0, 1000, 1060)], trails=[line(0)], total=True), (1, 60)),
    ("one of 60 m that lies on a road on the map", run([free(3, 500, 560)], trails=[line(0)], total=True), (0, 0)),
    ("a chain of 20 m records: all but the two loose ends", run([free(0, x, x + 20) for x in range(0, 600, 20)], total=True), (28, 560)),
    ("a stub of 20 m that only touches a road", run([free(0, 1000, 1020)], trails=[line(0)], total=True), (0, 0)),
    ("the last 100 m of a closed record, the rest of it on a road on the map", run([shut(0, 0, 1100)], trails=[line(0)], total=True), (1, 100)),
    ("a chain of 20 m records, each of them twice in BLM's list: drawn once", run([free(0, x, x + 20) for x in range(0, 600, 20) for _ in "ab"], total=True), (30, 600)),
    ("a chain of 20 m records that lies on a road", run([free(2, x, x + 20) for x in range(100, 700, 20)], trails=[line(0)], total=True), (0, 0)),
    ("a chain of 30 m records, a copy of a road 12 m beside it", run([free(12, x, x + 30) for x in range(0, 600, 30)], osm_on_map=[line(0)], total=True), (0, 0)),
    ("a loop that leaves a road for 90 m and comes back to it", run([hump(60)], trails=[line(0)], total=True)[0], 1),
    ("the same, but never more than 28 m away: another drawing of the road", run([hump(26)], trails=[line(0)], total=True)[0], 0),
    ("a record of 60 m alone in Utah: stays, as it did before", run([free(0, 0, 60)], total=True, utah=True), (1, 60)),
    ("a chain of 60 m records that is a copy of a road 12 m beside it", run([shut(12, x, x + 60) for x in range(0, 600, 60)], trails=[line(0)], total=True), (0, 0)),
    ("an OpenStreetMap track of 60 m keeps its rule", run([], osm=[line(0, 0, 60)], total=True), (0, 0)),
]


def had(kind, source, north, **more):
    return {"type": "Feature", "properties": {"kind": kind, "id": "", "source": source, **more}, "geometry": line(north)}


def twice(blm, old):
    """How many pieces a first and a second run add."""
    first = run(blm, old=old)
    return len(first) - len(old), len(run(blm, old=first)) - len(first)


curl = ("open", "", {"type": "LineString", "coordinates": [[LON + x / fetch_roads.KX, LAT + y / fetch_roads.KY] for x, y in ((0, 0), (12, 9), (24, 0), (12, -9), (3, -3))]}, {"open": True})
SHORT += [
    ("add: an open line 10 m beside a road that the Forest Service closed", twice([free(10)], [had("closed", "Forest Service", 0)]), (0, 0)),
    ("add: the same beside one that BLM closed", twice([free(10)], [had("closed", "BLM", 0, note=NOTE)]), (1, 0)),
    ("add: right on one that BLM closed since", twice([free(3), shut(0)], []), (0, 0)),
    ("add: a chain of 60 m records, and again", twice(chain, []), (10, 0)),
    ("add: a small loop at the end of a road, and again", twice([curl, free(0, -300, 0)], []), (2, 0)),
    ("add: 40 m that touch a road at one end only", twice([free(0, 1000, 1040)], [had("open", "BLM", 0)]), (0, 0)),
    ("add: 70 m that touch a road at one end only", twice([free(0, 1000, 1070)], [had("open", "BLM", 0)]), (1, 0)),
    ("add: three of 30 m in a row from the end of a road: 90 m in all", twice([free(0, 1000 + x, 1030 + x) for x in (0, 30, 60)], [had("open", "BLM", 0)]), (3, 0)),
    ("add: two of 25 m in a row from the end of a road", twice([free(0, 1000 + x, 1025 + x) for x in (0, 25)], [had("open", "BLM", 0)]), (0, 0)),
    ("add: 40 m between two roads", twice([free(0, 1000, 1040)], [had("open", "BLM", 0), {**had("open", "BLM", 0), "geometry": line(0, 1040, 2000)}]), (1, 0)),
    ("add: 40 m from a road to one that BLM closed", twice([free(0, 1000, 1040)], [had("open", "BLM", 0), {**had("closed", "BLM", 0, note=NOTE), "geometry": line(0, 1040, 2000)}]), (0, 0)),
    ("a short open record, half of it on a closed road: only what lies clear of that one, with the closed road itself", run([shut(0), ("open", "", {"type": "LineString", "coordinates": [[LON + x / fetch_roads.KX, LAT + y / fetch_roads.KY]
     for x, y in ((920, 0), (940, 0), (960, 0), (970, 0), (980, 0), (1000, 0), (1020, 0), (1040, 30), (1050, 60))]}, {"open": True})], total=True), (2, 1045)),
]
wrong = 0
for what, found, want in SHORT:
    if isinstance(want, int):
        found, want = (found, 0), (want, 0)
    if found[0] != want[0] or abs(found[1] - want[1]) > (0 if what.startswith("add:") else 20 if "lies clear" in what else 40):
        wrong += 1
        print("WRONG:", what, "\n  want", want, "\n  got ", found)
print("short records:", len(SHORT) - wrong, "of", len(SHORT), "cases right")
bad, wrong = wrong, 0
for what, found, want in CASES:
    if len(found) != len(want) or any(a[0] != b[0] or abs(a[1] - b[1]) > 1 for a, b in zip(found, want)):
        wrong += 1
        print("WRONG:", what, "\n  want", want, "\n  got ", found)


def fits(*built):
    """Does --add-blm take a data folder that holds one road, where the built map draws these?"""
    fetch_roads.saved = lambda path, what: [{"id": areas.AREA}] if path.endswith("areas.json") else {"features": list(built)}
    have = fetch_roads.Drawn()
    have.mark(line(0)["coordinates"], False)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            SAME(have)
        return True
    except SystemExit:
        return False
    finally:
        fetch_roads.saved = SAVED


far = lambda src: {"properties": {"kind": "other", "src": src}, "geometry": line(500)}
for what, found, want in (("a road of the map is in the folder", fits(had("open", "BLM", 0)), True), ("one is missing: an older folder", fits(had("open", "BLM", 0), far("B")), False),
                          ("only Idaho Parks lists the missing one: idaho_parks.py adds it later", fits(had("open", "BLM", 0), far("ID")), True)):
    if found != want:
        wrong += 1
        print("WRONG:", what)


def listed(near):
    """BLM's server lists road 1 in the square but counts two; "near": the roads it lists when asked a little wider, and what it says of road 2. The roads taken, or "stops"."""
    import blm_store
    from urllib.parse import parse_qs, urlparse
    road = lambda i: {"id": i, "properties": {}, "geometry": line(100 * i)}
    square = ",".join(f"{v:.4f}" for v in areas.BOX)

    def get(url):
        q = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        if "objectIds" in q:
            return {"features": [road(int(i)) for i in q["objectIds"].split(",")]}
        if "returnIdsOnly" in q:
            return {"objectIds": [1] if q["geometry"] == square else near[0]}
        if "returnCountOnly" in q:
            return {"count": 2 if q["where"] == "1=1" else near[1] if q["where"] == "OBJECTID=2" else 0}
        return {"features": [road(1)]}

    was = fetch_roads.get, blm_store.kept, blm_store.keep
    fetch_roads.get, blm_store.kept, blm_store.keep = get, lambda *a: None, lambda *a: None
    try:
        return len(ARCGIS("https://gis.blm.gov/x/BLM_GTLF/0", 9))
    except SystemExit:
        return "stops"
    finally:
        fetch_roads.get, blm_store.kept, blm_store.keep = was


for what, found, want in (("counted, not listed, just outside the square: taken", listed(([1, 2], 1)), 2), ("counted, and found nowhere", listed(([1], 0)), "stops"),
                          ("a road lies outside, but the square does not count that one", listed(([1, 2], 0)), "stops")):
    if found != want:
        wrong += 1
        print("WRONG:", what, "\n  want", want, "\n  got ", found)
print("open beside closed:", len(CASES) + 6 - wrong, "of", len(CASES) + 6, "cases right")
sys.exit(1 if wrong or bad else 0)
