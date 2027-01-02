#!/usr/bin/env python3
"""The road network the trip planner (js/plan.js) finds its way on: layers/<area>/routes.json.

    AREA=boise python3 tools/build_routes.py            fetch (or read the cache) and build one area
    AREA=muskoka python3 tools/build_routes.py --land   only put the stretches of other land ("spans") into the file that is there
    python3 tools/build_routes.py --list                only write "routes" into layers/areas.json again

Why OpenStreetMap: its roads share a point where they meet. The agencies' lines the map draws stop 10 to 50 m short of
each other at many junctions, so no route can be found on them. They still say what a road is: a road here that lies on a
Forest Service or BLM line carries that agency's record (dates by vehicle, closed roads), matched by position and heading.

The file is a database derived from OpenStreetMap, (c) OpenStreetMap contributors, and stays under the Open Database
License (ODbL) 1.0. The answers from Overpass are kept in $OSM_CACHE (default ~/.cache/trailcheat/osm), never in the repo.

What is in it: js/plan-worker.js reads it, see unpack() there.
  tags    each different set of OSM tags once: [class, {tag: value}]
  names   road names and numbers
  recs    agency records: ["R" or "T", name, symbol, car, motorcycle, atv]  Forest Service MVUM (dates, "" = not listed; symbol "12/62": 62 inches wide or less),
                          then, as far as there is something to say: park (which permit), jeep, wide, undated (fetch_mvum.classes(); judge() in js/plan-worker.js), bars, state_trail, state_off (shared_seasons.py), second (another agency's closure of the same track, in its words)
                          ["B", name, use, note]  BLM motor trail; use "road": a road with a limit, "open": a road BLM lists as open to all    ["X", name]  listed closed (Forest Service level 1, or BLM)
                          ["X", name, "all"]  a trail whose own name says closed or abandoned: on no route, for walkers neither
                          ["C", name, dates]  a trail closed on these days, every year, to motor vehicles and bicycles, with no other record
                          ["A", name, use, list]  a trail on the official list of the agency that runs it (OFFICIAL below): that list beats OpenStreetMap for the vehicles it names
                          ["N", name, dates]  a state's motor trail that is closed on these days (tools/seasons.py). Any other record that fits as well goes before it.
                                                A fourth word, "50": no wider than 50 inches; dates may then be empty
                          ["S", class, shut]  Switzerland (swisstopo): 1 hiking, 2 mountain, 3 alpine trail, 4 via ferrata, 0 none; shut: 1 = closed to vehicles, 2 = traffic limited in some way, 3 = closed
  land    "CH" for a Swiss square: js/plan-worker.js then goes by the rules there (judgeSwiss). "ON": Ontario, the American rules with a few of its own
  nodes   ends and junctions; edges run between them. Numbers are packed (variable length, base64).
  spans   [edge, kind, from, to]: where a road lies on other land than most of it, in metres along it. kind as in the flags: 0 not on record as public, 1 public, 2 tribal or First Nation, 3 military
  stops   gates, fords and barriers on the road: [node, what, {tag: value}]
Areas join because a road that crosses a border is kept, in both, as far as its first point on the other side.
"""
import base64
import datetime
import heapq
import json
import math
import os
import re
import sys

import areas
import blm_disagree
import check_built
import fetch_mvum
import old_names
import roads
import shared_seasons
import trail_names

CLASSES = ("motorway trunk primary secondary tertiary unclassified residential living_street road service track path footway "
           "bridleway cycleway steps motorway_link trunk_link primary_link secondary_link tertiary_link").split()
# An area whose roads must reach past its box, over a gap in the map: {id: wider box}. Empty since eastern Oregon filled the gaps
# around granite and eaglecap (26 Dec 2026): two areas must not hold the same roads. Keep it the same in js/plan.js and check_area.py.
WIDER = {}
BOX = WIDER.get(areas.AREA, areas.BOX)
CACHE = os.environ.get("OSM_CACHE", os.path.expanduser("~/.cache/trailcheat/osm"))
ROUND = 100000                  # places are kept to 0.00001 degrees, about 3 ft


def fetch():
    """The roads and trails of the area, straight from OpenStreetMap or from the cache."""
    path = os.path.join(CACHE, areas.AREA + ".json")
    have = None
    if os.path.exists(path):
        with open(path) as f:
            have = json.load(f)
    if not have or not have.get("links"):       # a copy from before 27 Dec 2026 has no crossings, sidewalks and parking aisles: fetch it again
        import fetch_roads
        s, w, n, e = BOX[1], BOX[0], BOX[3], BOX[2]
        rows, cols = (2, 2) if areas.AREA in ("boise", "missoula", "homedale", "eaglecap") else (1, 1)       # many streets: four smaller questions
        ways, nodes = {}, {}      # with the sidewalks and parking aisles: LINK and joined() below
        for r in range(rows):
            for c in range(cols):
                box = f"{s + (n - s) * r / rows:.5f},{w + (e - w) * c / cols:.5f},{s + (n - s) * (r + 1) / rows:.5f},{w + (e - w) * (c + 1) / cols:.5f}"
                q = (f'[out:json][timeout:240];way["highway"~"^({"|".join(CLASSES)})$"]'
                     f'["service"!~"drive-through"]["area"!="yes"]({box})->.w;'
                     '.w out body qt;node(w.w)->.n;.n out skel qt;(node.n["barrier"];node.n["ford"];);out body qt;')
                try:
                    answer = fetch_roads.overpass(q)
                except (SystemExit, OSError) as problem:
                    if not have:
                        raise
                    print(f"{areas.AREA}: no new roads ({problem}); built from the old copy, WITHOUT THE LINKS TO TRAILHEADS", flush=True)
                    return have
                for el in answer:
                    if el["type"] == "way":
                        ways[el["id"]] = {"nodes": el["nodes"], "tags": el.get("tags", {})}
                    else:
                        old = nodes.get(el["id"], [0, 0, None])
                        nodes[el["id"]] = [el["lon"], el["lat"], el.get("tags") or old[2]]
        if not ways:
            raise SystemExit("OpenStreetMap sent no roads")
        os.makedirs(CACHE, exist_ok=True)
        with open(path + ".part", "w") as f:
            json.dump({"date": datetime.date.today().isoformat(), "links": True, "ways": ways, "nodes": nodes}, f)
        os.replace(path + ".part", path)
        print(areas.AREA, "fetched", len(ways), "ways", len(nodes), "points", flush=True)
        with open(path) as f:
            have = json.load(f)
    return have


# ---- Trails that begin at a parking lot or a sidewalk
LINK, FAR = re.compile(r"sidewalk|traffic_island|parking_aisle"), 250       # metres


def joined(ways, spare, place):
    """Cathedral Rock Trail in Sedona begins at an aisle of its parking lot, Angels Landing at a crossing: without those a trail hangs loose and the planner
    goes miles around. All of them would be far too many, so: from each loose end of a trail the shortest way over them to the next road or trail, and
    only that piece. ways: runs of points, each with True for a trail, False for a road, None for a road closed to walkers; spare: runs of points that are otherwise left out, each with True for an aisle, None for an aisle not for cars, False for a sidewalk or crossing. Gives the pieces."""
    ways = [w for w in ways if w[0] is not None]
    at, loose = {}, {}
    for i, (_, run) in enumerate(ways):
        for n in run:
            at.setdefault(n, set()).add(i)
    for i, (trail, run) in enumerate(ways):
        for n in (run[0], run[-1]):
            if trail and len(at[n]) == 1 and run.count(n) == 1:
                loose[n] = i
    step, walk = {}, {}

    def far(a, b):
        return math.hypot((place[a][0] - place[b][0]) * KX, (place[a][1] - place[b][1]) * KY)

    for net, runs in ((step, spare), (walk, ways)):
        for aisle, run in runs:
            for a, b in zip(run, run[1:]):
                if a != b:
                    d = far(a, b)
                    net.setdefault(a, []).append((b, d, aisle))
                    net.setdefault(b, []).append((a, d, aisle))

    def nearest(start, net, goal):
        """The shortest way from start to the first point that is a goal: (points, all of them aisles), or None within FAR."""
        heap, back, cost = [(0, start)], {}, {start: 0}
        while heap:
            c, n = heapq.heappop(heap)
            if c > cost[n]:
                continue
            if n != start and goal(n):
                run, aisles = [n], True
                while n != start:
                    n, aisle = back[n]
                    run.append(n)
                    aisles = aisles and aisle
                return run[::-1], aisles
            for b, d, aisle in net.get(n, ()):
                if c + d < min(FAR, cost.get(b, FAR)):
                    cost[b], back[b] = c + d, (n, aisle)
                    heapq.heappush(heap, (c + d, b))
        return None

    out, done = [], set()

    def add(found):
        run, aisles = found
        if (run[0], run[-1]) not in done:
            done.update({(run[0], run[-1]), (run[-1], run[0])})
            out.append((bool(aisles), run))
            for a, b in zip(run, run[1:]):
                walk.setdefault(a, []).append((b, far(a, b), aisles))
                walk.setdefault(b, []).append((a, far(a, b), aisles))

    for start, own in sorted(loose.items()):
        found = start in step and nearest(start, step, lambda n: at.get(n, set()) - {own})
        if found:
            add(found)
    # Calico Tanks: a footpath goes on past the aisle it touches, so the trail has no loose end there, and still no road.
    # So from every point where a trail touches an aisle and no road is near on foot: the shortest way over the aisles to one.
    road = {n for trail, run in ways if trail is False for n in run}
    for start in sorted(n for n in step if n in at and n not in road and any(aisle is not False for _, _, aisle in step[n])):
        if not nearest(start, walk, road.__contains__):
            found = nearest(start, step, road.__contains__)
            if found:
                add(found)
    return out


ANYONE = {"yes", "permissive", "designated", "public", "official"}


def may_walk(t):
    """Is this aisle, sidewalk or crossing open to a walker, always? The piece that joined() makes of it keeps no limits."""
    return not nobody(t) and {t.get("foot", "yes"), t.get("access", "yes")} <= ANYONE and not {"foot:conditional", "access:conditional"} & set(t)


def may_drive(t):
    """Is this aisle open to a car, always? The piece keeps no tags, so one limit of any kind, by a tag, by days or by its name, makes it a footway."""
    keys = ("access", "vehicle", "motor_vehicle", "motorcar")
    return (all(t.get(k, "yes") in ANYONE for k in keys) and not any(k + ":conditional" in t for k in keys + ("oneway",))
            and "seasonal" not in t and t.get("oneway", "no") == "no" and "junction" not in t and not re.search(r"\bclosed\b", t.get("name", ""), re.I))


# ---- What is kept of the tags
MODES = ("access", "vehicle", "motor_vehicle", "motorcar", "motorcycle", "atv", "ohv", "bicycle", "foot")
PAVED = {"asphalt", "paved", "concrete", "chipseal", "concrete:plates", "concrete:lanes", "cement", "paving_stones"}
GRAVEL = {"gravel", "fine_gravel", "compacted", "pebblestone"}
ROUGH = {"rock", "rocky", "stone", "sand", "mud", "clay", "earth", "cobblestone"}
DIRT = {"dirt", "ground", "unpaved", "grass", "woodchips", "soil"}
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def inches(v):
    """'50"', "50 in", "1.3", "4'2\"" as inches; None when it cannot be read."""
    n = [float(x) for x in NUMBER.findall(v)]
    if not n or len(n) > 2:
        return None
    if "'" in v:
        return round(n[0] * 12 + (n[1] if len(n) > 1 else 0))
    if '"' in v or "in" in v or n[0] > 30:
        return round(n[0])
    return round(n[0] * (12 if "ft" in v else 39.37))


SAC = {"hiking": 1, "mountain_hiking": 2, "demanding_mountain_hiking": 3, "alpine_hiking": 4, "demanding_alpine_hiking": 5, "difficult_alpine_hiking": 6}


CLIMB = re.compile(r"ferrata|klettersteig", re.I)
APPROACH = re.compile(r"(acc[e\u00e8\u00e9]s|accesso|avvicinamento|approche|retour|chemin|sentiero|zugang|zustieg|abstieg|ausstieg|einstieg|\bzur?\b).*(ferrata|klettersteig)"
                      r"|klettersteig.*(zugang|zustieg|abstieg|ausstieg|einstieg)", re.I)


def climbs(t):
    """Is this OpenStreetMap path a climb (1: a via ferrata or a rope-secured route; 0.5: fixed ladders, scale 0; 0: no)? Its own tag or its name says so.
    "Zustieg Klettersteig" is only the way there."""
    if t.get("highway") not in ("path", "footway", "steps", "track", "bridleway"):
        return 0
    name, scale = t.get("name", ""), t.get("via_ferrata_scale", "").strip()
    if CLIMB.search(name) and not APPROACH.search(name):
        return 1
    if scale:
        n = re.match(r"\d+", scale)
        return 1 if not n or int(n[0]) >= 1 else 0.5              # "3+" is 3, "K2" cannot be read: a climb
    return 0


def tidy(t):
    out = {}
    if areas.SWITZERLAND:                # how hard a path is (Swiss Alpine Club scale), and roads for cars only
        if t.get("sac_scale"):
            out["sac"] = max(SAC.get(s.strip(), 6) for s in t["sac_scale"].split(";"))
        if climbs(t):                    # over 4: never on a route (judgeSwiss in js/plan-worker.js). 4: only where nothing else gets there, and always said
            out["sac"] = max(out.get("sac", 0), 6 if climbs(t) == 1 else 4)
        if t.get("motorroad") == "yes":
            out["motorroad"] = "yes"
    elif t.get("sac_scale"):              # elsewhere only what is a climb: a walker is sent there last, and told (dress() in js/plan-worker.js)
        hard = max(SAC.get(s.strip(), 0) for s in t["sac_scale"].split(";"))
        if hard >= 5:
            out["sac"] = hard
    for k in MODES:
        for key in (k, k + ":conditional"):
            if t.get(key):
                out[key] = t[key].strip().lower()[:80] if key == k else t[key].strip()[:80]
    s = t.get("surface", "").split(";")[0].strip()
    kind = "paved" if s in PAVED else "gravel" if s in GRAVEL else "rough" if s in ROUGH else "dirt" if s in DIRT else None
    if kind:
        out["surface"] = kind
    for k in ("tracktype", "smoothness"):
        if t.get(k):
            out[k] = t[k][:20]
    if t.get("4wd_only") in ("yes", "recommended"):
        out["4wd_only"] = t["4wd_only"]
    if t.get("seasonal") and t["seasonal"] != "no":
        out["seasonal"] = t["seasonal"][:30]
    wide = [inches(t[k]) for k in ("maxwidth", "maxwidth:physical", "width", "est_width") if t.get(k)]
    wide = [w for w in wide if w and w <= 80]                 # wider than that and everything here fits
    if wide:
        out["inches"] = min(wide)
    if BIG.match(t["highway"]):          # the posted limit, for the driving time: speed() in js/plan-worker.js
        limit = re.fullmatch(r"(\d+)( mph)?", t.get("maxspeed", "").strip())
        if limit and int(limit[1]):
            out["kmh"] = round(int(limit[1]) * (1.609 if limit[2] else 1) / 5) * 5
    one = t.get("oneway")
    if one in ("yes", "true", "1", "-1") or t["highway"] == "motorway" or t.get("junction") in ("roundabout", "circular"):
        out["oneway"] = "-1" if one == "-1" else "yes"
        if t.get("oneway:bicycle") == "no":
            out["bikes_both_ways"] = "yes"
    return out


def shown(name):
    """The name as the map shows it: in the states of areas.NO_HOMES, none that leads to somebody's home (colorado.py)."""
    if areas.NO_HOMES and name:
        import colorado
        return colorado.public_name(name)
    return name


def name_of(t, at):
    """at: points of the road, for the few old names that are kept in one place only (old_names.py)."""
    n, r = " ".join((old_names.fair_road(shown(t.get("name", "")), at) or "").replace(">", " to ").replace("<", " ").split())[:60], " ".join(t.get("ref", "").replace(";", ", ").split())[:24]
    return f"{n} ({r})" if n and r and r not in n else n or r


# ---- Ground the roads cross: a coarse picture of the land and wilderness layers, 40 m a dot
KX, KY = 111320 * math.cos(math.radians((BOX[1] + BOX[3]) / 2)), 111132
DOT = 40
PUBLIC, TRIBAL, MILITARY = 1, 2, 3


class Ground:
    def __init__(self):
        self.w, self.h = int((BOX[2] - BOX[0]) * KX / DOT) + 2, int((BOX[3] - BOX[1]) * KY / DOT) + 2
        self.dots, self.shapes = bytearray(self.w * self.h), []

    def paint(self, geometry, value):
        polys = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
        self.shapes.append(polys)
        for poly in polys:
            cross = {}
            for ring in poly:
                for a, b in zip(ring, ring[1:]):
                    ax, ay, bx, by = (a[0] - BOX[0]) * KX / DOT, (a[1] - BOX[1]) * KY / DOT, (b[0] - BOX[0]) * KX / DOT, (b[1] - BOX[1]) * KY / DOT
                    if ay > by:
                        ax, ay, bx, by = bx, by, ax, ay
                    for y in range(max(0, math.ceil(ay - 0.5)), min(self.h, math.ceil(by - 0.5))):
                        cross.setdefault(y, []).append(ax + (y + 0.5 - ay) * (bx - ax) / (by - ay))
            for y, xs in cross.items():
                xs.sort()
                for x0, x1 in zip(xs[::2], xs[1::2]):
                    i, j = max(0, round(x0)), min(self.w, round(x1))
                    if j > i:
                        self.dots[y * self.w + i:y * self.w + j] = bytes([value]) * (j - i)

    def edge(self, p):
        """Metres from a point to the nearest edge of what was painted here."""
        best, x, y = 1e9, p[0] * KX, p[1] * KY
        for polys in self.shapes:
            for poly in polys:
                for ring in poly:
                    for a, b in zip(ring, ring[1:]):
                        ax, ay = a[0] * KX - x, a[1] * KY - y
                        vx, vy = b[0] * KX - x - ax, b[1] * KY - y - ay
                        t = max(0, min(1, -(ax * vx + ay * vy) / (vx * vx + vy * vy or 1)))
                        best = min(best, math.hypot(ax + t * vx, ay + t * vy))
        return best

    def at(self, p):
        x, y = int((p[0] - BOX[0]) * KX / DOT), int((p[1] - BOX[1]) * KY / DOT)
        return self.dots[y * self.w + x] if 0 <= x < self.w and 0 <= y < self.h else 0


def layer(name, area=None):
    path = os.path.join(areas.ROOT, "layers", area or areas.AREA, name + ".json")
    if not os.path.exists(path):
        with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
            if any(a["id"] == (area or areas.AREA) and name in a["files"] for a in json.load(f)):       # git may have taken it off the disk: closed land would look open
                raise SystemExit(f"{path} is not here, and the area has one: put its layers back first")
        return []
    with open(path) as f:
        return json.load(f)["features"]


def near_areas():
    """This area, and those whose ground its wider road box reaches into."""
    return [a for a, d in areas.AREAS.items() if a == areas.AREA or areas.AREA in WIDER and
            d["box"][0] <= BOX[2] and d["box"][2] >= BOX[0] and d["box"][1] <= BOX[3] and d["box"][3] >= BOX[1]]


def lines(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []


# ---- Agency records, matched to the roads
LIES, SHORTEST = 15, 50          # metres: this near, a way lies on a listed trail; a shorter way needs one that it goes on from


def bend(v, w, way=False):
    """Degrees between two directions; between two lines, whichever way they are drawn, unless way."""
    turn = abs(math.degrees(math.atan2(v[1], v[0]) - math.atan2(w[1], w[0]))) % 360
    turn = min(turn, 360 - turn)
    return turn if way else min(turn, 180 - turn)


CLOSE, TURN, SURE, MAYBE, STEP = 25, 30, 0.8, 0.35, 25          # metres, degrees, share of the road that lies on the line


ROAD_NO = re.compile(r"\b(?:NF|NFD|FS|FR|FSR|USFS|Nf|Forest Road|Forest Service Road|Development Road|Road)[ -]*#?(\d{3,7})\b")


def same_road(name, number):
    """False when both sides give a Forest Service number and the two are different roads. OpenStreetMap often has only the last
    three digits (NF 350 is 5450350), or the main number (NF 73 is 7300000)."""
    a, b = ROAD_NO.findall(name), re.match(r"\d{4,7}", str(number or ""))
    if not a or not b:
        return True
    b = b.group()
    return any(b.endswith(n) or b.startswith(n) or b.rstrip("0") == n.rstrip("0") for n in a)


NARROW = re.compile(r"(track|path|footway|bridleway|cycleway)$")
PART = 100          # metres: a closed stretch shorter than this is not cut out of its track
ON_IT = 12          # metres: a closed line this near a track, in its direction, is the track


def plainly_closed(row):
    """Closed to every motor vehicle on every day, by the land agency's list or a note without dates. Not a trail closed by its own name ("all"): match() weighs that name."""
    return row[0] == "X" and row[2:] != ["all"] or row[0] == "B" and bool(re.search(r"closed to (public )?motor vehicles(?! *(from|between|for|,)? *[A-Z]?[a-z]* ?\d)|closed by its travel plan", row[3] if len(row) > 3 else "", re.I))


def closed_to_riding(row):
    """BLM's road that is closed to off-highway recreation; a car is warned, not refused, for county roads stay open and BLM's list does not name them: "Closed to off-highway riding; only designated county roads and highways are open"."""
    return row[0] == "B" and row[2] == "road" and bool(re.search("closed to off-highway riding", row[3] if len(row) > 3 else "", re.I))


def closed_so(row):
    return plainly_closed(row) or closed_to_riding(row)


def trail_beside(cls, name, row):
    """Is this closure to motor vehicles that of a trail along the road, not of the road? Navajo Lake Horse Trail 83 follows County Road 363, the Black Canyon Trail a stretch
    of Maggie Mine Road: an ordinary road, or a track with a name of its own, beside a trail of another name. The road stays, with a warning. A track without a name is the trail."""
    if not plainly_closed(row) or row[0] != "B" or row[2] or not re.search("[a-z]{4}", row[1], re.I) or cls != "track" and NARROW.match(cls):
        return False
    if not re.search("[a-z]{4}", name or "", re.I):
        return cls != "track"
    mine, its = (set(re.findall(r"\d+", n)) for n in (name, row[1]))
    return not same_trail(name, row[1]) or bool(mine and its and not mine & its)        # one name, two numbers: two ways


def bars(p):
    """The vehicles that Idaho Parks' own words on a line shut out: letters of c (cars), m, a, u. As barred() in js/vehicles.js: change both."""
    out, said = p.get("doubt") or "", p.get("said") or ""
    dated = any(p.get(k) and p[k] != "01/01-12/31" for k in ("car", "jeep", "wide", "atv", "motorcycle")) or re.search(r"\b(closed|open) \w+ \d", p.get("note") or "", re.I)
    if re.search("State record: (?!motor vehicles allowed)", p.get("note") or "") and not p.get("by") and (p.get("motor") and p.get("use") or p.get("open")):
        out = "cmau"
    for s in (p.get("state") or "").split(" / "):
        out += "cmau" if re.match("Not for motor|Foot and horse", s, re.I) or re.search("part of the year", s, re.I) and not dated else \
            next((v for k, v in (("Highway-legal", "mau"), ("Motorcycles only", "cau"), ("Vehicles 50", "cu"), ("Wide trail", "c")) if s.lower().startswith(k.lower())), "")
    if re.search(r"\bOHV use (is )?prohibited", said, re.I):
        out += "mau"
    if re.search(r"\bclosed\b|\bclosure\b|authorized[- ]use[- ]only|(non-?motorized|pedestrian)[- ](access |public )?only", said, re.I) or \
            re.search(r"motorized (& mechanized )?use (is )?prohibited", said, re.I) and not dated:
        out += "cmau"
    return "".join(k for k in "cmau" if k in out)


def mvum_record(kind, p):
    """One Forest Service route as the planner keeps it. What is empty at the end is left off."""
    row = [kind, shown(p.get("name") or "") or p.get("id") or "", p.get("symbol", "") + ("/62" if "62 inches" in (p.get("rule") or "") else "")]
    row += [p.get(k) or "" for k in ("car", "motorcycle", "atv", "park", "jeep", "wide", "undated")]
    if p.get("differ"):                     # Idaho Parks lists less: a blank is a "no" there, not a gap (settle() in js/vehicles.js)
        row[-1] = (row[-1] + " parks").strip()
    row += [bars(p), p.get("state_trail") or "", p.get("state_off") or ""]
    while len(row) > 6 and not row[-1]:
        row.pop()
    return row


# Idaho Parks' words for a trail without motor vehicles, one class or both ("Not for motor vehicles / Foot and horse only: ...")
NO_MOTORS = r"(Not for motor vehicles|Foot and horse only)[^/]*( / (Not for motor vehicles|Foot and horse only)[^/]*)*"


def no_bikes(p):
    """What to add to a record's note where Idaho Parks lists foot and horse only: noBikes() in js/vehicles.js reads it, for the planner's bicycle."""
    return ". State record: no bicycles" if "no bicycles" in (p.get("state") or "") and "no bicycles" not in (p.get("note") or "") else ""


def blm_record(name, p):
    """The same for a line of the trails or roads_added that BLM lists: ["B", name, use, note], then bars where there are any, then "land" where it
    crosses land that BLM's list does not cover ("via"). None: not such a line. Read them by what they are, not by their place: either can be alone."""
    if name == "trails":
        if p.get("status") == "Closed" or not p.get("motor") or p.get("wilderness") or p.get("by"):      # by: a state's list, for information only: no proof of access
            return None
        out = ["B", p.get("name", ""), p.get("use", ""), ((p.get("note") or "") + no_bikes(p)).lstrip(". ")]
    else:
        land = p.get("via") in ("S", "P", "O")
        if p.get("kind") == "closed" or p.get("note") or not (p.get("open") or land):
            return None
        out = ["B", str(p.get("name") or p.get("id") or ""), "road" if land else "open", ""]
    return out + ([bars(p)] if bars(p) else []) + (["land"] if p.get("via") in ("S", "P", "O") or name == "trails" and p.get("via") else [])


# Official trail lists: {"park" of the trail: (how its "by" begins, what the site says is in LISTS of js/plan.js)}. Only for an agency that runs the trails itself.
# There a plain "no" of OpenStreetMap for motor vehicles gives way for the vehicles the list names; a closure with dates, a gate, a word for that one machine and a
# "closed" in the name still win (judge() in js/plan-worker.js). Other states' lists are for information only and stay out of the planner.
OFFICIAL = {"hatfield": "West Virginia Trail Inventory"}         # the Hatfield-McCoy Regional Recreation Authority's own lines, in the state's inventory


def official(p):
    """["A", name, use, list] for a line of layers/<id>/trails.json that itself comes from such a list ("listed") with its vehicles, else None. A name or a park proves nothing."""
    by = OFFICIAL.get(p.get("park"))
    if not by or p.get("listed") != p["park"] or not p.get("motor") or p.get("wilderness") or p.get("shut") or p.get("status") == "Closed" or not (p.get("by") or "").startswith(by) \
            or p.get("use") not in ("Motorcycle single track", "ATV trail", "UTV trail", "All vehicles") or re.search(r"closed", p.get("note") or "", re.I):
        return None
    return ["A", p.get("name") or "", p["use"], p["park"]]


BANS = ("motor_vehicle", "vehicle", "access", "ohv", "atv", "motorcycle")


UTV = ("utv", "side_by_side")


def no_utv(tags):
    """What OpenStreetMap's own word for side-by-sides takes away: {"noatv": "utv"} for a "no" or "private", {"utv:conditional": ...} for one on some days, else {}. It says
    nothing about ATVs, and a "yes" is not taken: it would open what other tags close."""
    if any((tags.get(k) or "").strip().lower() in ("no", "private") for k in UTV):
        return {"noatv": "utv"}
    some = [tags[k + ":conditional"].strip()[:80] for k in UTV if re.search(r"\b(no|private)\s*@", tags.get(k + ":conditional") or "", re.I)]
    return {"utv:conditional": "; ".join(some)} if some else {}


def plain_no(tags):
    """Its word for side-by-sides is "no" and nothing more: neither private nor for some days only. That alone can give way to an official list."""
    said = {(tags.get(k) or "no").strip().lower() for k in UTV}
    return no_utv(tags) == {"noatv": "utv"} and said == {"no"} and not any(tags.get(k + ":conditional") for k in UTV)


def banned(tags):
    """Does OpenStreetMap itself keep motors, or a kind of them, off this way, always or on some days?"""
    return any(tags.get(k) in ("no", "private") or re.match(r"(no|private)\b", tags.get(k + ":conditional") or "") for k in BANS)


# How OpenStreetMap writes the Hatfield-McCoy trails: "BW-#28-Med" is Bearwallow 28, medium; "RH-Easy (CR 10/14)" an easy trail of Rockhouse on a county road, its number not given.
SYSTEMS = {"BW": "bearwallow", "RH": "rockhouse", "BUF": "buffalo mountain", "PC": "pinnacle creek", "IR": "indian ridge", "War": "warrior", "PO": "pocahontas", "DA": "devil anse"}
SHORT = re.compile(r"(?<![A-Za-z])(" + "|".join(SYSTEMS) + r")(?:[-_ ]*#?(\d+))?[-_](?:very |single )?(?:easy|med|hard|track)", re.I)

HATFIELD = re.compile("hatfield", re.I)
UTV_USES = ("UTV trail", "All vehicles")


def split_name(*texts):
    """What the names of a way say about a trail of this list: (its systems, its numbers). Every number counts but a county road's ("CR 10/14")."""
    text = re.sub(r"\b(CR|County (Road|Route)) ?\d+(/\d+)?", " ", " ; ".join(t for t in texts if t), flags=re.I)
    codes = {next(v for k, v in SYSTEMS.items() if k.lower() == m[1].lower()) for m in SHORT.finditer(text)}
    return codes | {v for v in SYSTEMS.values() if re.search(v + r"\b", text, re.I)}, set(re.findall(r"\d+", text))


def same_listed(name, listed, also=""):
    """Is a way's name (also: its other names) that of a trail on an official list ("Rockhouse Trail 12", "RH-#12-Med", "Hatfield-McCoy Rockhouse 12")? "number": it has that trail's number and
    names no other number or system. "system": it has only the short name of the system ("RH-Easy") and nothing else that matters. "" else."""
    systems, numbers = split_name(name, also)
    own = set(re.findall(r"\d+", listed or ""))

    def words(t):
        return {w for w in re.findall(r"[a-z]+", re.sub(r"hatfield.{1,3}mccoy", " ", (t or "").lower())) if w not in ("trail", "trails", "system", "no", "the")}
    if len(numbers) > 1 or any(v not in (listed or "").lower() for v in systems):
        return ""
    if numbers:
        return "number" if numbers <= own and (systems or not words(name) or not words(listed) or words(name) & words(listed)) else ""
    if not own:
        return "number" if words(name) and words(name) == words(listed) else ""
    text = f"{name} {also or ''}"
    return "system" if HATFIELD.match(listed) and SHORT.search(text) and not re.search(r"\btrail|private", text, re.I) else ""


def another(name, listed, also=""):
    """Do the names of a way say that it is another trail than this listed one: another number, two numbers, another system?"""
    systems, numbers = split_name(name, also)
    return bool(numbers) and same_listed(name, listed, also) != "number" or any(v not in listed.lower() for v in systems)


WIDTH = re.compile(r"only vehicles (4\d|50) inches wide or less", re.I)


def fifty(p):
    """Does a state's list have this ATV trail with a real limit of 50 inches? The same trails as atvTrail() in js/vehicles.js: change both."""
    by = p.get("by") or ""
    return bool(by and p.get("use") == "ATV trail" and (WIDTH.search(p.get("note") or "") or by.startswith("Idaho Parks") and "50 inches wide or less" in (p.get("state") or "") or
                                                        re.match("(Minnesota|Michigan) state trail records", by)))


def season(p):
    """["N", name, "11/01-03/31"] for a motor trail on a state's list with closed days in its note. The list opens nothing in the planner, but its closed days count,
    and so does its width: [..., "50"], with "" for no closed days."""
    if p.get("by") in (None, "", "USGS trail records") or not p.get("motor") or p.get("wilderness"):      # USGS: known by its name only, on no state's list (Flambeau: the Forest Service's own record has its days)
        return None
    off = shared_seasons.days(p.get("note"))
    if fifty(p) and not re.search("dates not listed", p.get("note") or ""):      # those: Records.__init__, as a limit nobody can read
        return ["N", p.get("name") or "", off or "", "50"]
    return ["N", p.get("name") or "", off] if off else None


# Private roads whose owner's own rules OpenStreetMap does not hold, by name and area: these words replace the map's.
# Mount Washington Auto Road, read 27 Dec 2026: mt-washington.com/atvs-utvs ("Open to ATVs / UTVs to share the road", by reservation; "No dirt bikes or trail bikes allowed"),
# /vehicle-restrictions ("No bicycles"), /hours-and-dates-of-operation (cars from early April, at first on weekends only, to October 31), /faq (28 Dec 2026: no hiking on it in winter). The rest, the winter closure for walkers too, is said by layers/permits.json.
OWNERS = {("whitemountains", "Mount Washington Auto Road"): {"bicycle": "no", "motorcycle": "no", "motor_vehicle:conditional": "no @ (Nov 1-Mar 31)"}}

# Closures an agency tells in words, a winter's or one without an end, are never written into the roads here: they belong in layers/permits.json ("shut"), with their year and their day to look again.


def owner(tags, area):
    """An owner's own rules put on a road (OWNERS). A condition that the map has already stays, and theirs is added to it."""
    for k, v in OWNERS.get((area, tags.get("name")), {}).items():
        had = tags.get(k) if k.endswith(":conditional") else None
        tags[k] = f"{had}; {v}" if had and v not in had else had or v


PARK_CLOSED = re.compile(r"Park list, [^:]+: closed\b")          # tennessee.py: trails the Smokies had closed on the day of the copy


CLOSED_ROAD = re.compile(r"^(?!.*\btrail\b).*\b(road|rd|NF|FS|FR|FSR|NFD|\d+[NSEW]\d+)\b", re.I)      # "Forest Road 206 (Closed)": closed to motors, people may still walk there


def words(name):
    return set(re.findall(r"[a-z0-9]{3,}", name.lower())) - {"trail", "road", "loop", "the", "old", "closed", "abandoned"}


# The days a name closes, and the machines: nameDays() and closedTo() in js/vehicles.js read the names of the agencies' lines the same way. Change both.
WINTER, MONTHS, LAST = "12/01-03/31", "jan feb mar apr may jun jul aug sep oct nov dec".split(), [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
NAME_DAY = r"(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?(?: (\d{1,2})(?:st|nd|rd|th)?(?!\d))?|(\d{1,2})/(\d{1,2})(?![\d/]))"
NAME_SPAN = re.compile(NAME_DAY + " ?(?:-|\u2013|to|through) ?" + NAME_DAY, re.I)


def name_days(name):
    """"12/01-03/31" for "(Closed in Winter)", the days of "(Closed May 1 - October 31)", the whole year for a season or date that cannot be read, "" for a name that names none."""
    said = re.search(r"\bclosed\b(?! to (?!all\b|(?:the )?public|every))[^)\]]*", name or "", re.I)
    if not said or roads.shut(name):
        return ""
    out = [WINTER] if re.search(r"\bclosed (in |for |during )?(the )?winter", said[0], re.I) else []

    def day(word, d, m, md, last):
        month = MONTHS.index(word.lower()) + 1 if word else int(m)
        return f"{month:02d}/{int(d or (LAST[month - 1] if last else 1)) if word else int(md):02d}" if 0 < month < 13 else ""
    for g in NAME_SPAN.findall(said[0]):
        a, b = day(*g[:4], False), day(*g[4:], True)
        if a and b:
            out.append(a + "-" + b)
    return ",".join(out) or ("01/01-12/31" if roads.PARTLY.search(name) else "")


def closed_to(name):
    m = re.search(r"\bclosed to ([^)\]]*)", name or "", re.I)
    return re.split(r";|\b(?:open|except|but)\b", m[1], flags=re.I)[0] if m else ""


def same_trail(one, two):
    """Are these names of one trail? The same name but for "closed" ("A Trail", "A Trail (Closed)"), or a word in common that means something."""
    def plain(name):
        return [w for w in re.findall(r"[a-z0-9]+", name.lower()) if w not in ("closed", "abandoned")]
    return plain(one) == plain(two) or bool(words(one) & words(two))


PAUSED = ["X", "Private park, paused", "park"]              # west_virginia.private_park()
CLOSES = re.compile(r"\bclos(ed|ure)\b|\bimpassable\b|\bno bicycles\b", re.I)        # a note that shuts a route, on some days or always


class Records:
    def __init__(self, park_closed=False):
        self.table, self.grid, self.number, self.shuts = [], {}, [], []
        self.widths = set()
        self.short = set()                      # the pieces of closed lines that are shorter than PART as a whole
        ids = {}

        def add(row, geometry, number="", shuts=""):
            """shuts: the closure in it, which must also hold where another agency's record of the same track is the one used."""
            i = ids.setdefault(json.dumps([row, number, shuts]), len(ids))
            if i == len(self.table):
                self.table.append(row)
                if row[0] == "B" and row[2] == "UTV trail" and re.fullmatch(
                        r"BLM: Only vehicles (under \d+ inches wide|\d+ inches wide or less)", row[3]):
                    self.widths.add(i)
                self.number.append(number)
                self.shuts.append(shuts or (row[3] if row[0] == "B" and CLOSES.search(row[3]) else ""))
            for line in lines(geometry):
                short = plainly_closed(row) and metres(line) < PART
                for a, b in zip(line, line[1:]):
                    ax, ay, bx, by = a[0] * KX, a[1] * KY, b[0] * KX, b[1] * KY
                    if short:
                        self.short.add((ax, ay, bx, by, i))
                    seg, n = (ax, ay, bx, by, i), max(1, int(math.hypot(bx - ax, by - ay) / 50))
                    for k in {(int((ax + (bx - ax) * t / n) // 100), int((ay + (by - ay) * t / n) // 100)) for t in range(n + 1)}:
                        self.grid.setdefault(k, []).append(seg)

        if park_closed:
            for f in layer("trails"):
                if PARK_CLOSED.match(f["properties"].get("note") or ""):
                    add(["X", f["properties"].get("name") or ""], f["geometry"])
            return
        if areas.SWITZERLAND:                                  # nothing of the US records fits: the class of the signs, and roads closed to vehicles
            classes = {"Hiking trail": 1, "Mountain hiking trail": 2, "Alpine hiking trail": 3, "Via ferrata": 4}
            def limit(p):
                note = p.get("note", "")
                return 3 if re.search(r"\bClosed\b|(Tank|Race|Test) track", note) else 1 if p.get("kind") == "closed" or "No vehicles" in note else \
                    2 if re.search("restricted|certain times|Military road", note) else 0
            for f in layer("trails"):
                p = f["properties"]
                sign, shut = classes.get(p.get("use"), 0), limit(p)
                if "climbing" in p.get("note", ""):
                    sign = 3 if sign in (1, 2, 3) else 4           # a via ferrata stays one: never on a route
                if sign or shut:
                    add(["S", sign, shut], f["geometry"])
            for f in layer("roads_added"):
                p = f["properties"]
                shut = limit(p)
                if p.get("hike") or shut:
                    add(["S", classes.get(p.get("hike"), 0), shut], f["geometry"])
            return
        for area in near_areas():
            for kind, name in (("R", "mvum_roads"), ("T", "mvum_trails")):
                for f in layer(name, area):
                    p = f["properties"]
                    add(mvum_record(kind, p), f["geometry"], p.get("id") if kind == "R" else "")
            private = areas.east("private_park")          # West Virginia: a private park that paused
            for f in layer("trails", area):
                p = f["properties"]
                if any(mine(p, f["geometry"]) for mine in private):
                    add(PAUSED, f["geometry"])            # one record for all of them: a track may lie on two of the numbered lines
                elif p.get("park") == "badin":             # no word in a record on who may ride it, but the order closes it (tools/fetch_mvum.py)
                    add(["C", p.get("name") or "", fetch_mvum.BADIN_OFF], f["geometry"])
                elif p.get("shut"):                        # closed or abandoned by its own name (roads.closed_name), and drawn so
                    name = p.get("name") or ""
                    add(["X", name] if CLOSED_ROAD.search(name) else ["X", name, "all"], f["geometry"])
                elif p.get("status") == "Closed":
                    import virginia
                    everybody = p.get("note") == virginia.CREEPER["note"]      # destroyed ground, closed to walkers and bicycles too
                    add(["X", p.get("name") or ""] + ["all"] * everybody, f["geometry"])
                elif official(p):
                    add(official(p), f["geometry"])
                elif (not areas.ONTARIO or p.get("src") == "ONT") and blm_record("trails", p):
                    add(blm_record("trails", p), f["geometry"])
                elif not p.get("motor") and (re.fullmatch(NO_MOTORS, p.get("state") or "") or no_bikes(p)):       # Idaho Parks: it can only take away
                    add(["B", p.get("name", ""), "", (("State record: Not for motor vehicles" if re.fullmatch(NO_MOTORS, p["state"]) else "") + no_bikes(p)).lstrip(". ")], f["geometry"])
                elif not p.get("motor") and not p.get("wilderness") and not p.get("by") and re.match(r"(BLM|State record): .*\bclos(ed|ure)\b", p.get("note") or "", re.I):       # "Closed January 1 - April 30. People ride here, but BLM has no decision": its closure, for the days it holds
                    add(["B", p.get("name", ""), p.get("use", ""), p["note"]], f["geometry"])
                elif season(p):
                    add(season(p), f["geometry"])
                elif p.get("by") and p.get("motor") and not p.get("wilderness") and re.search("dates not listed", p.get("note") or ""):       # a state's trail with a season nobody can read: said, and used last
                    add(["B", p.get("name", ""), "", p["note"]] + ["50"] * fifty(p), f["geometry"])
            for f in layer("roads_added", area):
                p = f["properties"]
                if p.get("kind") == "closed":
                    for part, says in blm_disagree.split(p, f["geometry"]):
                        if says:
                            add(["B", str(p.get("name") or p.get("id") or ""), "road", says], part)
                        else:
                            add(["X", str(p.get("id") or p.get("name") or "")] + (["all"] if areas.ONTARIO and re.search(r"\bclosed\b", p.get("name") or "", re.I) else []), part, p.get("id", ""))
                elif areas.ONTARIO:
                    if re.search("crossing is removed|not passable", p.get("mnr") or ""):
                        add(["X", str(p.get("name") or "")], f["geometry"])
                    elif p.get("kind") == "unclear":      # the ministry lists limits, not which
                        add(["O", str(p.get("name") or "")], f["geometry"])
                elif p.get("note"):
                    for part, says in blm_disagree.split(p, f["geometry"]):
                        add(["B", str(p.get("name") or p.get("id") or ""), "open" if p.get("open") and p.get("via") not in ("S", "P", "O") else "road", (says or p["note"]) + no_bikes(p)] + ([bars(p)] if p.get("open") and bars(p) else []) + (["land"] if p.get("via") in ("S", "P", "O") else []), part)
                elif blm_record("roads_added", p):
                    add(blm_record("roads_added", p), f["geometry"])
                elif p.get("off"):           # not on BLM's list, where motors may use only the listed routes: js/plan-worker.js warns, and goes there last
                    add(["O", str(p.get("name") or p.get("id") or "")], f["geometry"])

    def along(self, line, recs, distance=LIES):
        """Every 10 m of a way: (metres it stands for, {record: (how far off, the spot on that record's line, does it run the same way)}) for the lines within the given distance."""
        out, pts = [], [(p[0] * KX, p[1] * KY) for p in line]
        for a, b in zip(pts, pts[1:]):
            steps = max(1, round(math.dist(a, b) / 10))
            for k in range(steps):
                x, y, here = a[0] + (b[0] - a[0]) * (k + 0.5) / steps, a[1] + (b[1] - a[1]) * (k + 0.5) / steps, {}
                for ax, ay, bx, by, q in (s for i in (-1, 0, 1) for j in (-1, 0, 1) for s in self.grid.get((int(x // 100) + i, int(y // 100) + j), ()) if s[4] in recs):
                    vx, vy = bx - ax, by - ay
                    t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                    spot = ax + t * vx, ay + t * vy
                    off = math.dist(spot, (x, y))
                    same = bend((vx, vy), (b[0] - a[0], b[1] - a[1])) <= TURN
                    if off <= distance and (q not in here or (same, -off) > (here[q][2], -here[q][0])):
                        here[q] = off, spot, same
                out.append((math.dist(a, b) / steps, here))
        return out

    def has_blm_gap(self, line, records):
        """A continuous gap in the listed lines, using the same distance and heading as match()."""
        gap = 0
        for length, here in self.along(line, records, CLOSE):
            gap = 0 if any(same for _, _, same in here.values()) else gap + length
            if gap >= PART:
                return True
        return False

    def settle(self, line, name, tags, also=""):
        return self.settle_all([(line, name, tags, also)])[0][:2]

    def settle_all(self, ways):
        """match() for ways of [points, name, tags, other names, is it a highway], and more for the trails of an official list: [record, sure, is it that listed trail].
        A ban of OpenStreetMap on the way itself gives way to the list only where the way is the listed trail. Else it is unsure: js/plan-worker.js then does not read the list for it.
        By number: the listed line of that number, also where another lies nearer, with 80 percent of the way on it. By the system's name alone: 95 percent on that system's lines, the same way (where they
        are several trails, side-by-sides on each), and no other way lies nearer to them. Under 50 m: with the number only as the straight continuation of a way that is that trail, without it only as the piece between two of them."""
        out = [[*self.match(w[0], w[1], *w[4:5]), False] for w in ways]
        listed = {i for i, r in enumerate(self.table) if r[0] == "A"}
        if not listed:
            return out
        long = [metres(w[0]) for w in ways]
        by_system, near = [], {}
        for i, (line, name, tags, also, *_) in enumerate(ways):
            if out[i][0] is None or out[i][0] not in listed:
                continue
            near[i] = self.along(line, listed)
            share = {}
            for m, here in near[i]:
                for r, (off, *_) in here.items():
                    n = share.setdefault(r, [0, 0])
                    n[0] += m
                    n[1] += m * off
            total = sum(m for m, _ in near[i])
            mine = [r for r, (m, _) in share.items() if m >= SURE * total and same_listed(name, self.table[r][1], also) == "number"]
            if mine:
                out[i] = [min(mine, key=lambda r: share[r][1] / share[r][0]), True, True]
            elif same_listed(name, self.table[out[i][0]][1], also) == "system":
                by_system.append(i)
        spots = {}                                  # where on the lists' lines a way lies: (record, 10 m square) -> [(way, off, spot)]
        for i in range(len(ways)) if by_system else ():      # every way, also one that leaves the trail soon
            for _, here in near.get(i) or self.along(ways[i][0], listed):
                for r, (off, spot, same) in here.items():
                    if same:
                        spots.setdefault((r, int(spot[0] // 10), int(spot[1] // 10)), []).append((i, off, spot))
        for i in by_system:
            system = next(iter(split_name(ways[i][1], ways[i][3])[0]))
            lines_ = {r for r in listed if system in self.table[r][1].lower()}
            on, met, rivals = [], set(), {}
            for k, (m, here) in enumerate(near[i]):
                mine = {r: v for r, v in here.items() if r in lines_ and v[2]}
                if not mine:
                    continue
                on.append(k)
                met |= set(mine)
                r, (off, spot, _) = min(mine.items(), key=lambda v: v[1][0])
                there = {}
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        for j, off_j, spot_j in spots.get((r, int(spot[0] // 10) + dx, int(spot[1] // 10) + dy), ()):
                            if j != i and math.dist(spot, spot_j) <= 7.5:      # half the widest step: beside it, not before or behind it
                                there[j] = min((math.dist(spot, spot_j), off_j), there.get(j, (1e9, 0)))      # right here, not somewhere near
                for j, (_, off_j) in there.items():
                    rivals.setdefault(j, []).append((k, off_j < off, r))
            lost = set()
            for j, shared in rivals.items():
                for k, nearer, r in shared:         # 10 m by 10 m: what a rival leaves later does not make up for it
                    if same_listed(ways[j][1], self.table[r][1], ways[j][3]) == "number" or nearer and not another(ways[j][1], self.table[r][1], ways[j][3]):
                        lost.add(k)
            kept = sum(near[i][k][0] for k in on if k not in lost) - 10 * sum(k - 1 not in lost for k in lost)      # each separate piece can reach one step farther than was measured
            several = len({self.table[r][1] for r in met}) > 1
            if out[i][0] in met and kept >= 0.95 * long[i] and not (several and any(self.table[r][2] not in UTV_USES for r in met)):
                out[i][1:] = [True, True]
        # A way without a ban needs no name, but none may say that it is another trail
        good = {i: out[i][2] or out[i][1] and not banned(ways[i][2]) and not another(ways[i][1], self.table[out[i][0]][1], ways[i][3]) for i in near}
        ends, short = {}, [i for i in near if good[i] and long[i] < SHORTEST]
        for i in short:
            good[i] = False
        for i in near:
            for p, q in ((ways[i][0][0], ways[i][0][1]), (ways[i][0][-1], ways[i][0][-2])):
                ends.setdefault(tuple(p), []).append((i, ((q[0] - p[0]) * KX, (q[1] - p[1]) * KY)))

        def goes_on(i, p):
            """The matched ways of the same trail that way i goes straight on from at its end p."""
            return {j for me, v in ends[tuple(p)] if me == i for j, w in ends[tuple(p)]
                    if j != i and good[j] and self.table[out[j][0]][1] == self.table[out[i][0]][1] and 180 - bend(v, w, True) <= TURN}

        def joined(i):
            """With a number one matched neighbor is enough. Without, it has to close the gap between two."""
            a, b = goes_on(i, ways[i][0][0]), goes_on(i, ways[i][0][-1])
            return bool(a | b) if split_name(ways[i][1], ways[i][3])[1] else bool(a and b and len(a | b) > 1)
        while short:
            now = [i for i in short if joined(i)]
            if not now:
                break
            for i in now:
                good[i] = True
            short = [i for i in short if i not in now]
        for i in near:
            out[i][1:] = [out[i][1] and good[i], out[i][2] and good[i]]
        return out

    def match(self, line, name, big=False):
        """(record, is it sure) for a road, or (None, False). Only a line that runs along the road counts, not one that crosses it. big: a highway, which a trail's closure beside it does not close."""
        hits, n, best, blm, over = {}, 0, None, 0, []
        pts = [(p[0] * KX, p[1] * KY) for p in line]
        total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        step, left = max(STEP, total / 400), 0      # fine enough on a long road not to step over a short crossing of private land
        left = step / 2 if total > step else total / 2
        for a, b in zip(pts, pts[1:]):
            d = math.dist(a, b)
            while left < d:
                x, y, n = a[0] + (b[0] - a[0]) * left / d, a[1] + (b[1] - a[1]) * left / d, n + 1
                heading, here = math.atan2(b[1] - a[1], b[0] - a[0]), {}
                cx, cy = int(x // 100), int(y // 100)
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        for ax, ay, bx, by, r in self.grid.get((cx + i, cy + j), ()):
                            vx, vy = bx - ax, by - ay
                            t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                            off = math.hypot(ax + t * vx - x, ay + t * vy - y)
                            if off > CLOSE or off >= here.get(r, 1e9):
                                continue
                            turn = abs(math.degrees(math.atan2(vy, vx) - heading)) % 180
                            if min(turn, 180 - turn) <= TURN:
                                here[r] = off
                blm += any(self.table[r][0] == "B" for r in here)
                over.append(set(here))
                for r, off in here.items():
                    h = hits.setdefault(r, [0, 0])
                    h[0] += 1
                    h[1] += off
                left += step
            left -= d
        closed = None                           # the best of the trails that are closed by their own name
        for r, (count, off) in hits.items():
            row, share = self.table[r], count / max(1, n)
            shut = row[0] == "X" and row[2:] == ["all"]
            # an open trail of another name beside the closed one is not the closed one
            sure = share >= SURE and same_road(name, self.number[r]) and not (shut and name and row[1] and not same_trail(name, row[1]))
            # the Forest Service's own use map outranks its road list; then the closer line. Ontario: two records of one trail, one with a season: the season holds
            rank = (sure, row[0] != "N", row[0] in ("X" if areas.ONTARIO else "RT"), sure and areas.ONTARIO and "Closed" in str(row[3:4]), share, -off / count)
            if share >= MAYBE and shut and (closed is None or rank > closed[0]):
                closed = (rank, r, sure)
            elif share >= MAYBE and not shut and (best is None or rank > best[0]):
                best = (rank, r, sure)
        # A use record says who may drive, not that a closed trail is open: the closure holds where the name is the trail's own, or where the way has no name and the closed line fits it as well
        if closed and (best is None or closed[2] and (not best[2] or name and self.table[closed[1]][1] or closed[0][-2:] >= best[0][-2:]) or closed[2] == best[2] and closed[0] > best[0]):
            best = closed
        # One closed road can stand in BLM's list in pieces of several names or numbers: the pieces that say the same count together (OM7349 at Stoddard Valley, 28 Dec 2026)
        if best and not best[2] and not big:
            row = self.table[best[1]]
            if row[0] == "B" and row[2] == "road" and self.shuts[best[1]]:       # not the plain closures: on ordinary roads they would shut out cars, on half a road of another name
                one = {r for r in hits if self.table[r][0] == "B" and self.table[r][2:] == row[2:] and same_road(name, self.number[r])}
                if sum(bool(one & here) for here in over) >= SURE * max(1, n):
                    best = (best[0], best[1], True)
        # BLM's route runs on over state or private land for a part of this road: then the whole piece carries that warning, not "listed"
        land = [r for r in hits if "land" in self.table[r][4:]]
        if land and blm / n >= SURE and (best is None or self.table[best[1]][0] == "B"):
            row = self.table[best[1] if best else max(land, key=lambda r: hits[r][0])]        # the record that fits best says who may use it
            row = row if "land" in row[4:] else [*row, "land"]
            best = (None, self.place(row), True)
        # Two agencies on one track: the record that fits best says who may use it, and a closure of the other one holds as well (the stricter of the two, 28 Dec 2026)
        if best and best[2] and self.table[best[1]][0] in "RTB":
            row, also = self.table[best[1]], []
            for r, (count, off) in hits.items():
                other = self.table[r]
                if self.shuts[r] and count / max(1, n) >= SURE and same_road(name, self.number[r]) and not (name and other[1] and row[1] and not same_trail(name, other[1]) and not same_trail(row[1], other[1])) and \
                        not (big and other[0] == "B" and other[2] not in ("road", "open")) and self.shuts[r] not in also and not (row[0] == "B" and self.shuts[r] in row[3]):
                    also.append(self.shuts[r])
            if also and row[0] == "B":
                return self.place([*row[:3], ". ".join([row[3]] * bool(row[3]) + sorted(also)), *row[4:]]), True
            if also:
                return self.place(row + [""] * (13 - len(row)) + [". ".join(sorted(also))]), True
        return (best[1], best[2]) if best else (None, False)

    def place(self, row):
        """Where this record stands in the table: at its end when it is new."""
        if row not in self.table:
            self.table.append(row)
            self.number.append("")
            self.shuts.append("")
        return self.table.index(row)

    def closed_along(self, line, name, shuts=plainly_closed):
        """(record, share, longest stretch in metres) of the plain closures to motor vehicles that lie on this track or path, added up over all of them: BLM cuts one closed
        route into pieces, and one track may run on several. Not where a record that opens it lies as near. (None, 0, 0): none."""
        pts = [(p[0] * KX, p[1] * KY) for p in line]
        total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        count = max(1, math.ceil(total / 10))
        step, left, hits, run, longest = total / count, total / count / 2, {}, 0, 0
        own = {}                                # steps on a closure of this very track: of its name, or a short line that lies here. Not one that only leaves or crosses it at a small angle
        marks = []                              # for each step: 0 no closed line here, 2 closed to every motor vehicle, 1 to off-highway riding only
        for a, b in zip(pts, pts[1:]):
            d = math.dist(a, b)
            while left < d:
                x, y, heading = a[0] + (b[0] - a[0]) * left / d, a[1] + (b[1] - a[1]) * left / d, math.atan2(b[1] - a[1], b[0] - a[0])
                shut, other, mine = (ON_IT, None), 1e9, False
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        for ax, ay, bx, by, r in self.grid.get((int(x // 100) + i, int(y // 100) + j), ()):
                            vx, vy = bx - ax, by - ay
                            t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                            off, turn = math.hypot(ax + t * vx - x, ay + t * vy - y), abs(math.degrees(math.atan2(vy, vx) - heading)) % 180
                            if min(turn, 180 - turn) > TURN:
                                continue
                            if shuts(self.table[r]):
                                if off <= shut[0] and same_road(name, self.number[r]):
                                    shut, mine = (off, r), (ax, ay, bx, by, r) in self.short or bool(name and self.table[r][1] and same_trail(name, self.table[r][1]))
                            elif not plainly_closed(self.table[r]) and self.table[r][0] != "N" and not (self.table[r][0] == "B" and not self.table[r][2]):      # those open nothing: a state's list, or a trail nobody lists for motors
                                other = min(other, off)
                on = shut[1] is not None and other > shut[0] + 3
                if on:
                    hits[shut[1]] = hits.get(shut[1], 0) + 1
                    if mine:
                        own[shut[1]] = own.get(shut[1], 0) + step
                marks.append(0 if not on else 2 if plainly_closed(self.table[shut[1]]) else 1)
                run = run + step if on else 0
                longest = max(longest, run)
                left += step
            left -= d
        self.marks, self.own = (step, marks), own
        return (max(hits, key=hits.get), sum(hits.values()) / count, longest) if hits else (None, 0, 0)

    def cuts(self, line, name):
        """Where to cut a track that is closed on one stretch and not on the next: numbers of its points. So the closed part is refused and the rest stays."""
        if self.closed_along(line, name, closed_so)[0] is None:
            return []
        step, marks = self.marks
        runs = []                               # [how it is closed, steps], short ones given to their neighbors. A car is warned on a stretch closed to off-highway recreation and refused on a full closure, so the two are cut apart
        for on in marks:
            if runs and runs[-1][0] == on:
                runs[-1][1] += 1
            else:
                runs.append([on, 1])
        while len(runs) > 1 and min(n for _, n in runs) * step < PART:
            i = min(range(len(runs)), key=lambda k: runs[k][1])
            lo, hi = max(0, i - 1), min(len(runs) - 1, i + 1)
            if lo < i < hi and runs[lo][0] != runs[hi][0]:      # between two different kinds: to the longer one
                lo, hi = (lo, i) if runs[lo][1] >= runs[hi][1] else (i, hi)
            runs[lo:hi + 1] = [[runs[lo if lo < i else hi][0], sum(n for _, n in runs[lo:hi + 1])]]        # the neighbors are of one other kind
        away, at = [0], 0
        for a, b in zip(line, line[1:]):
            away.append(away[-1] + metres([a, b]))
        out = []
        for _, n in runs[:-1]:
            at += n * step
            i = min(range(len(line)), key=lambda k: abs(away[k] - at))
            if 0 < i < len(line) - 1 and i not in out and min(away[i], away[-1] - away[i]) >= PART / 2:
                out.append(i)
        return out


def middles(pts):
    return [pts[len(pts) * k // 6] for k in range(1, 6)] if len(pts) > 5 else [[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] for a, b in zip(pts, pts[1:])]


DEEP = 60                               # metres. Measured 28 Dec 2026: the middle one of the depths is 4 to 49 on roads along an edge, 140 and more where a track goes in


def in_wilderness(wild, whole, piece):
    """A piece that cuts() made of a way: in a wilderness if the whole way is, or if the piece goes well inside (the
    middle one of its depths: it begins at the edge). A road along the edge (Pole Line Road, 8 m outside Cleghorn Lakes) or
    between two of them (Canyon Route, up to 50 m off) has pieces that only seem to lie inside, and each would be closed to motors and bicycles."""
    if all(wild.at(p) for p in middles(whole)):
        return True
    mids = middles(piece)
    return len(piece) < len(whole) and all(wild.at(p) for p in mids) and sorted(wild.edge(p) for p in mids)[len(mids) // 2] > DEEP


# ---- The network
def inside(p):
    return BOX[0] <= p[0] <= BOX[2] and BOX[1] <= p[1] <= BOX[3]


def simplify(pts, tol):
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    m = [(p[0] * KX, p[1] * KY) for p in pts]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by), far, at = m[a], m[b], tol, None
        vx, vy = bx - ax, by - ay
        for i in range(a + 1, b):
            t = max(0, min(1, ((m[i][0] - ax) * vx + (m[i][1] - ay) * vy) / (vx * vx + vy * vy or 1)))
            d = math.hypot(ax + t * vx - m[i][0], ay + t * vy - m[i][1])
            if d > far:
                far, at = d, i
        if at is not None:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [pts[i] for i in sorted(keep)]


def metres(line):
    return sum(math.hypot((b[0] - a[0]) * math.cos(math.radians((a[1] + b[1]) / 2)) * 111320, (b[1] - a[1]) * KY) for a, b in zip(line, line[1:]))


def number(out, v):
    """One whole number, 7 bits a byte, the smallest first."""
    while v > 127:
        out.append(v & 127 | 128)
        v >>= 7
    out.append(v)


def signed(out, v):
    number(out, v * 2 if v >= 0 else -v * 2 - 1)


def mend(edges, oneways, kept):
    """A road split where nothing meets it becomes one again. kept: points that must stay a junction."""
    touch = {}
    for i, e in enumerate(edges):
        touch.setdefault(e[0], []).append(i)
        touch.setdefault(e[1], []).append(i)
    for n, both in touch.items():
        if len(both) != 2 or n in kept or both[0] == both[1]:
            continue
        a, b = edges[both[0]], edges[both[1]]
        if a[3:] != b[3:] or a[0] == a[1] or b[0] == b[1]:
            continue
        one = a[3] in oneways
        if a[1] != n:
            if one or a[0] != n:
                continue
            a[0], a[1], a[2] = a[1], a[0], a[2][::-1]
        if b[0] != n:
            if one:
                continue
            b[0], b[1], b[2] = b[1], b[0], b[2][::-1]
        far = b[1]
        a[2] = a[2] + b[2][1:]
        a[1] = far
        edges[both[1]] = None
        touch[far] = [both[0] if i == both[1] else i for i in touch[far]]
    return [e for e in edges if e]


OPEN = ("yes", "designated", "permissive")
BIG = re.compile("motorway|trunk|primary|secondary|tertiary")
SNOW_NAME = re.compile(r"\bVAST\b|\bsno(w|-)?mobile\b|^corridor \d|^primary \d+", re.I)          # Vermont's and New Hampshire's snowmobile trails


def on_ice(t):
    """A winter road: it runs over frozen lakes and bogs, and in summer there is nothing to drive or walk on. A gravel trail that somebody tagged ice_road (the Cataraqui Trail) is none."""
    ground = t.get("surface") in PAVED | GRAVEL | ROUGH | DIRT and t.get("snowmobile") != "designated"
    return t.get("surface") in ("ice", "snow") or t.get("winter_road", "no") != "no" or t.get("seasonal") == "winter" or t.get("ice_road", "no") != "no" and not ground


def for_snow(t):
    """A line that is only there when snow is: a snowmobile trail or a ski run, with no word that anybody may use it in summer. A track is left in when
    something says that it is a road: a road's name or number, a hard surface, the census. Where only a walker or a bicycle is let on it, no motor may."""
    if on_ice(t):
        return True
    sled = t.get("snowmobile") in OPEN or "snowmobile" in t.get("route", "")
    marked = sled or t.get("piste:type")
    called = bool(SNOW_NAME.search(t.get("name", "")))
    if t["highway"] == "path":
        return bool(marked or called) and not any(t.get(k) in OPEN for k in MODES)
    if t["highway"] not in ("track", "service") or not (marked or called):
        return False
    road = not called and (t["highway"] == "service" or t.get("ref") or t.get("tiger:cfcc") or t.get("tracktype") in ("grade1", "grade2", "grade3")
                           or t.get("surface") in PAVED | GRAVEL or re.search(r"\b(road|rd|street|lane|drive|avenue|highway|(FR|FS|NF|FSR) ?\d+)\b", t.get("name", ""), re.I))
    if road:
        return False
    if (sled or called) and not any(t.get(k) in OPEN for k in MODES):
        return True                                       # a ski trail on a track stays for walkers and bicycles
    if not any(t.get(k) in OPEN for k in MODES[:3]):
        t.setdefault("motor_vehicle", "no")               # an ATV or a motorcycle with a word of its own keeps it
    return False


def nobody(t):
    """Private or closed for a walker, a bicycle and a car alike."""
    def shut(*keys):
        v = next((t[k] for k in keys if t.get(k)), "")
        return v in ("no", "private", "customers", "delivery", "agricultural", "forestry", "military") and not any(k + ":conditional" in t for k in keys)
    return shut("foot", "access") and shut("bicycle", "vehicle", "access") and shut("motorcar", "motor_vehicle", "vehicle", "access")


def grounds():
    """The land of the area by who has it, and its wilderness (or, in Ontario, its parks)."""
    land, wild = Ground(), Ground()
    for area in near_areas():
        for f in layer("land", area):
            k = f["properties"].get("kind")
            if areas.SWITZERLAND:                # 1 = a federal wildlife reserve or the National Park: stay on the ways
                if re.search("reserve|national park", k, re.I):
                    land.paint(f["geometry"], PUBLIC)
            elif areas.ONTARIO:
                if k not in ("No data", "Nature reserve or forest, owner not on record", "Private reserve, open with a pass"):      # not known whose: the planner says it may be private
                    land.paint(f["geometry"], TRIBAL if k == "First Nation land" else MILITARY if k == "Military land" else PUBLIC)
                if re.match("Provincial park|National park|Conservation reserve", k):
                    wild.paint(f["geometry"], 1)          # not Crown land: judge() in js/plan-worker.js keeps off-highway vehicles to what is on record
            elif k != "Private land":
                land.paint(f["geometry"], TRIBAL if k == "Tribal land" else MILITARY if k == "Military land"
                           or "access restricted" in (f["properties"].get("name") or "") else PUBLIC)      # Idaho National Laboratory too
        for f in layer("wilderness", area):
            wild.paint(f["geometry"], 1)
    return land, wild


SPAN = 30                               # metres: a shorter stretch of other land is the edge of the 40 m squares, not a crossing


def spans(pts, most, land, whole=0):
    """Where a road lies on other land than most of it: [kind, from, to] in metres along it. One kind for the whole piece would hide 200 m of a First Nation's land in a road of 3 km.
    whole: the road's own length, where pts is the simplified line of a finished file, which is shorter."""
    runs, far, more = [], 0, whole / (metres(pts) or 1) if whole else 1
    for a, b in zip(pts, pts[1:]):
        long = metres([a, b]) * more
        steps = max(1, round(long / 10))
        for k in range(steps):
            t, end = (k + 0.5) / steps, far + long * (k + 1) / steps
            kind = land.at((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            if runs and runs[-1][0] == kind:
                runs[-1][2] = end
            else:
                runs.append([kind, runs[-1][2] if runs else 0, end])
        far += long
    return [[kind, round(a), round(b)] for kind, a, b in runs if kind != most and b - a >= SPAN]


def unpacked(data):
    """The roads of a finished routes.json, one after the other: (points, metres, flags)."""
    def reader(text):
        raw = iter(base64.b64decode(text))

        def number():
            v, k = 0, 0
            while True:
                b = next(raw)
                v |= (b & 127) << k
                k += 7
                if b < 128:
                    return v

        def signed_one():
            v = number()
            return -(v + 1) // 2 if v % 2 else v // 2
        return raw, number, signed_one
    _, _, step = reader(data["nodes"])
    x, y, nodes = round(data["box"][0] * ROUND), round(data["box"][1] * ROUND), []
    for _ in range(data["count"][0]):
        x, y = x + step(), y + step()
        nodes.append((x, y))
    raw, num, step = reader(data["edges"])
    at = 0
    for _ in range(data["count"][1]):
        at += num()
        end = at + step()
        num(), num(), num()
        flag, long = next(raw), num()
        x, y = nodes[at]
        pts = [(x, y)]
        for _ in range(num()):
            x, y = x + step(), y + step()
            pts.append((x, y))
        pts.append(nodes[end])
        yield [(a / ROUND, b / ROUND) for a, b in pts], long, flag


def add_land():
    """Put the stretches of other land into a routes.json that was built before they were kept (28 Dec 2026). Nothing else in it changes, and nothing is fetched."""
    path = os.path.join(areas.LAYERS, "routes.json")
    with open(path) as f:
        data = json.load(f)
    if areas.SWITZERLAND:
        return
    land, _ = grounds()
    found = [[i, *s] for i, (pts, long, flag) in enumerate(unpacked(data)) for s in spans(pts, flag & 3, land, long)]
    data["spans"] = found
    with open(path + ".part", "w") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(path + ".part", path)
    say_spans(found)


def say_spans(found):
    for kind, what in ((TRIBAL, "tribal or First Nation land"), (MILITARY, "restricted land"), (0, "land not on record as public")):
        mine = [b - a for _, k, a, b in found if k == kind]
        print(f"{areas.AREA}: {len(mine)} stretches of {what} inside roads that mostly lie elsewhere, {sum(mine) / 1609.344:.1f} miles")


def track_record(recs, pts, name, rec, sure):
    """Apply closures along a track even if a different part has an open BLM record."""
    open_blm = rec is not None and recs.table[rec][0] == "B" and recs.table[rec][2:] == ["open", ""]
    if open_blm and sure and recs.table[rec][1]:
        # BLM can list one named trail as open in pieces and limit other
        # stretches to motorcycles. Keep the narrower rule where it follows
        # the same track, even if the open records cover most of the edge.
        label = recs.table[rec][1].casefold()
        limits = {i for i, row in enumerate(recs.table) if row[0] == "B"
                  and row[2] == "Motorcycle single track" and row[1].casefold() == label}
        if limits:
            stretch = 0
            for length, hits in recs.along(pts, limits):
                near = [i for i, (off, _, same) in hits.items() if same and off <= ON_IT]
                stretch = stretch + length if near else 0
                if stretch >= 30:
                    return min(near), True
    if not sure or rec is None or open_blm:
        by, share, stretch = recs.closed_along(pts, name)
        if share >= MAYBE and share * metres(pts) >= 50:       # nobody drives through without the closed part
            rec, sure = by, True
        elif rec is None and share > 0.5 and metres(pts) < 50:
            # A short link can be mostly on a closure even when its midpoint misses it.
            rec, sure = by, False
        elif rec is None and stretch >= 200:                   # a short part of a long track: said
            rec = by
        elif rec is None and max(recs.own.values(), default=0) >= 30:      # shorter still, and surely of this track (Pipkin Cindercone Road, 59 m)
            rec = max(recs.own, key=recs.own.get)
        # An open record on one part must not hide a closure on another.
        # A shorter stretch gets a warning, as for a track with no record.
        elif open_blm and stretch >= 30 and recs.table[by][0] == "X":
            rec, sure = by, False
        if not sure and not (rec is not None and plainly_closed(recs.table[rec])):      # the same where only off-highway vehicles are kept off. A warning of a full closure stays: it is for cars too
            by, share, _ = recs.closed_along(pts, name, closed_to_riding)
            if share >= MAYBE and share * metres(pts) >= 50:
                rec, sure = by, True
    if rec is None and recs.widths:
        # One width limit can span several named and unnamed pieces. Count
        # each metre once and pass on a warning only, never a listing.
        near = {}
        for length, hits in recs.along(pts, recs.widths, ON_IT):
            aligned = [i for i, (_, _, same) in hits.items() if same]
            if aligned:
                i = min(aligned, key=lambda k: hits[k][0])
                near[i] = near.get(i, 0) + length
        limits = {recs.table[i][3] for i in near}
        if len(limits) == 1 and sum(near.values()) >= max(PART, MAYBE * metres(pts)):
            return max(near, key=near.get), False
    return rec, sure


def barred_track_segments(ways):
    """One track may appear twice in OSM, once with access=no. A coincident
    copy without any access tags must not let the planner bypass the ban."""
    blocked = set()
    for way in ways:
        tags = way["tags"]
        if tags.get("highway") != "track" or tags.get("access") not in ("no", "private"):
            continue
        if any(key.endswith(":conditional") or key in MODES[1:] for key in tags):
            continue
        nodes = way["nodes"]
        blocked.update((min(a, b), max(a, b)) for a, b in zip(nodes, nodes[1:]))
    return blocked


def restrict_park_vehicles(edges, place, rows):
    """Arches and Canyonlands prohibit ATVs and UTVs throughout the parks.
    An OSM edge can have no matching road record, including at a parking lot.
    An edge crossing a park boundary cannot be driven through. A road that
    only touches the boundary at a junction remains available."""
    if not areas.UTAH:
        return
    import utah
    from shapely.geometry import LineString, shape
    from shapely.ops import unary_union
    from shapely.prepared import prep
    parks = [shape(f["geometry"]) for f in layer("land")
             if f["properties"].get("kind") == "National Park Service land"
             and f["properties"].get("name") in {name + " National Park" for name in utah.PARKS}]
    if not parks:
        return
    boundary = unary_union(parks)
    inside_park = prep(boundary)
    by_row = {i: json.loads(key) for key, i in rows.items()}
    for edge in edges:
        line = LineString([place[n][:2] for n in edge[2]])
        if inside_park.intersects(line) and boundary.intersection(line).length > 0:
            kind, tags = by_row[edge[3]]
            key = json.dumps([kind, {**tags, "noatv": "both"}])
            edge[3] = rows.setdefault(key, len(rows))


def build():
    in_town = areas.in_metro
    if areas.SWITZERLAND:                                     # there the towns are known by their outlines
        import switzerland
        built = Ground()
        for g in switzerland.towns(BOX):
            built.paint({"type": "Polygon", "coordinates": [list(g.exterior.coords)]}, 1)

        def in_town(p):
            return built.at(p) == 1
    raw = fetch()
    place = {int(k): v for k, v in raw["nodes"].items()}
    rows, names, stops = {}, {}, {}
    for i, (x, y, t) in place.items():
        if not t:
            continue
        what = t.get("barrier") or ("ford" if t.get("ford") not in (None, "no") else "")
        if what and what not in ("cattle_grid", "entrance", "kerb", "toll_booth", "border_control", "height_restrictor", "no", "sump_buster"):
            keep = {**{k: t[k].lower()[:40] for k in MODES + ("locked",) if t.get(k)}, **no_utv(t)}
            stops[i] = [what[:24], keep]

    ways, used, spare, wet = [], {}, [], None
    blocked = barred_track_segments(raw["ways"].values())
    if areas.ONTARIO:                                         # a line over a lake with no bridge or ferry on record is no way (crossings.py)
        import crossings
        wet = crossings.planner(raw, place)
    def put(row, name, line, rest, into, dry=False, omit=False):       # as far as the first point past the border
        run = []
        for a, b in zip(line, line[1:]):
            duplicate = omit and (min(a, b), max(a, b)) in blocked
            if not duplicate and a != b and (inside(place[a]) or inside(place[b])) and not (dry and wet(place[a][:2], place[b][:2])):
                run = run or [a]
                run.append(b)
            elif run:
                into.append((row, name, run, *rest))
                run = []
        if run:
            into.append((row, name, run, *rest))
    for w in raw["ways"].values():
        t = w["tags"]
        owner(t, areas.AREA)
        line = [n for n in w["nodes"] if n in place]
        town = in_town(place[line[0]]) if line else False
        if (areas.SWITZERLAND or areas.ONTARIO) and (nobody(t) or t.get("service") in ("driveway", "parking")):
            continue
        if len(line) < 2 or for_snow(t) or t.get("motorroad") == "never" or (town and t.get("service") == "driveway"):
            continue
        if roads.shut(t.get("name")) and not BIG.match(t["highway"]):      # "Rob Brook Trail (Closed)", "Private Drive"
            continue
        if t.get("name") and roads.public(t["name"]) != t["name"]:      # it leads to one house: the road stays, without its name
            t["name"] = roads.public(t["name"])
            if not t["name"]:
                t.pop("name")
        if LINK.search(t.get("footway", "") + " " + t.get("service", "")):
            if may_walk(t):
                spare.append(((may_drive(t) or None) if t.get("service") == "parking_aisle" else False, line))       # an aisle a car may not always use, both ways, becomes a footway
            continue
        called = t.get("name", "")
        # BLM directs riders downhill on both halves of Captain Ahab.
        # https://www.blm.gov/visit/amasa-back-trailhead
        # The upper path runs from the western junction to the lower trail.
        if areas.AREA == "moab" and called == "Upper Captain Ahab Trail" and t["highway"] == "path":
            ends = [tuple(round(v, 5) for v in place[n][:2]) for n in (line[0], line[-1])]
            downhill = [(-109.61857, 38.51822), (-109.60993, 38.51349)]
            if ends == downhill or ends[::-1] == downhill:
                t["oneway"] = "yes" if ends == downhill else "-1"
                t.pop("oneway:bicycle", None)
        who = closed_to(called)                               # as named() in js/vehicles.js
        if re.match(r"(motor(?! ?-?(cycle|bike))|vehic|traffic)", who, re.I):
            t["motor_vehicle"] = "no"
        if re.search(r"\bcars\b", who, re.I):
            t["motorcar"] = "no"
        if re.search(r"\bohv", who, re.I):
            t["ohv"] = t["atv"] = "no"
        if re.search(r"\bmotor ?-?(cycle|bike)|\bdirt ?bike", who, re.I):
            t["motorcycle"] = "no"
        if trail_names.AID.search(called) and t["highway"] not in ("footway", "steps"):
            t.setdefault("motor_vehicle", "permit")      # "Disabled Hunters Road": the planner says that a permit is needed
        street, tags = town and t["highway"] in ("residential", "living_street", "service"), tidy(t)
        if street and not areas.SWITZERLAND:
            tags = {**{k: v for k, v in tags.items() if k not in ("smoothness", "tracktype")}, "surface": "paved"}
        days = name_days(called)
        if days:
            tags.setdefault("seasonal", "closed in winter, by its name" if days == WINTER else "closed for a time, by its name")
            tags["winter"] = "closed" if days == WINTER else days                     # judge() in js/plan-worker.js: December to March, or its own days, but for a walker
        plain = json.dumps([t["highway"], tags])
        tags.update(no_utv(t))
        if re.search(r"\b[au]tv", who, re.I):
            tags["noatv"] = "both" if re.search(r"\batv", who, re.I) else "utv"      # by its name: a car or a motorcycle may still go
        if town and not areas.SWITZERLAND and t["highway"] in ("footway", "steps", "service") and not t.get("name"):       # city paving: the base map has it
            if t.get("footway") == "crossing" and may_walk(t):
                spare.append((False, line))
            continue
        row = rows.setdefault(json.dumps([t["highway"], tags]), len(rows))
        without = rows.setdefault(plain, len(rows)) if plain_no(t) and not re.search(r"\b[au]tv", who, re.I) else None      # the same way without its "utv=no", should a list win
        name = names.setdefault("" if street else name_of(t, [place[n][:2] for n in (line[0], line[len(line) // 2], line[-1])]), len(names))       # town streets: the way through, not each name
        also = " ; ".join(t[k] for k in ("name", "alt_name", "ref") if t.get(k))      # the name in full: name_of() cuts it
        omit = t["highway"] == "track" and not any(k in MODES or k.endswith(":conditional") for k in t)
        put(row, name, line, (t.get("ford") not in (None, "no"), without, also), ways, wet and not crossings.on_record(t), omit)
    kinds = [(bool(re.match("path|footway|bridleway|cycleway|steps|track", c)), tags) for c, tags in map(json.loads, rows)]
    kinds = [None if tags.get("foot") in ("no", "private") and not trail else trail for trail, tags in kinds]
    links = joined([(kinds[row], run) for row, _, run, *_ in ways], spare, place)
    links = [k for k in links if any(inside(place[n]) for n in k[1])]      # past the border it is the next area's
    for aisles, run in links:
        put(rows.setdefault(json.dumps(["service" if aisles else "footway", {}]), len(rows)), names.setdefault("", len(names)), run, (False, None, ""), ways)      # these too end just past the border
    print(areas.AREA, len(links), "loose trail ends joined over a parking lot or sidewalk", flush=True)
    ends, border = set(stops), set()
    for _, _, run, *_ in ways:
        ends.update((run[0], run[-1]))
        for a, b in zip(run, run[1:]):                       # both sides of a border are junctions, in both areas
            if inside(place[a]) != inside(place[b]):
                border.update((a, b))
        for n in run:
            used[n] = used.get(n, 0) + 1
    ends.update(n for n, c in used.items() if c > 1)
    ends |= border

    (land, wild), recs, park = grounds(), Records(), Records(park_closed=True)
    blm_records = {i for i, row in enumerate(recs.table) if row[0] == "B"}
    plain_of = {v: k for k, v in rows.items()}
    called, tags_of, bans = list(names), {v: json.loads(k)[1] for k, v in rows.items()}, []
    big = {v for k, v in rows.items() if re.match("(motorway|trunk|primary|secondary)", json.loads(k)[0])}
    edges = []                              # [from, to, points, row, name, record, flags]
    pieces = []
    for row, name, run, ford, without, also in ways:
        at = 0
        for i in range(1, len(run)):
            if run[i] not in ends and i < len(run) - 1:
                continue
            pts = [place[n][:2] for n in run[at:i + 1]]
            if not (park.table and park.match(pts, "")[1]):      # else closed to everybody, walkers too
                cut = recs.cuts(pts, called[name]) if NARROW.match(json.loads(plain_of[row])[0]) and not areas.SWITZERLAND and not areas.ONTARIO else []
                for p, q in zip([0, *cut], [*cut, len(pts) - 1]):
                    pieces.append((run[at + p:at + q + 1], pts[p:q + 1], row, name, ford, without, also, pts))
            at = i
    settled = recs.settle_all([(pts, called[name], tags_of[row], also, row in big) for _, pts, row, name, _, _, also, _ in pieces])
    for (nodes, pts, row, name, ford, without, _, whole), (rec, sure, listed) in zip(pieces, settled):
        if rec is not None and recs.table[rec] == PAUSED:         # the park's own tracks and paths, also where only a part lies on its lines. A road with a name or a county number is everybody's
            sure = json.loads(plain_of[row])[0] in ("track", "path", "footway", "bridleway", "cycleway") or not called[name]
            rec = rec if sure else None
        if NARROW.match(json.loads(plain_of[row])[0]) and not areas.SWITZERLAND and not areas.ONTARIO:
            rec, sure = track_record(recs, pts, called[name], rec, sure)
        if sure and rec is not None and not areas.SWITZERLAND and not areas.ONTARIO and trail_beside(json.loads(plain_of[row])[0], called[name], recs.table[rec]):
            sure = False
        if rec is not None and recs.table[rec][0] == "A" and banned(tags_of[row]):
            bans.append((listed, not listed and recs.match(pts, called[name], row in big)[1], metres(pts), called[name], recs.table[rec][1], tags_of[row], pts))
        of = without if without is not None and listed and recs.table[rec][2] in UTV_USES else row
        # A matched OSM road may span a gap between two BLM lines. Check its
        # own geometry before treating the whole edge as listed.
        if sure and rec is not None:
            record = recs.table[rec]
            if record[0] == "B" and record[2] == "open" and "land" not in record[4:]:
                # A gap along a boundary can extend beyond the land records
                # of both squares. Do not extend a listing through that gap.
                if any(owner in ("S", "P", "T", "O", "N") or not owner and trail_names.length(piece) >= SPAN
                       for owner, piece in trail_names.by_land(pts)):
                    rec = recs.place([*record, "land"])
        # An otherwise close match can skip a shortcut. Keep the possible
        # record without extending listed access through the gap.
        if sure and rec is not None and recs.table[rec][0] == "B" and recs.table[rec][2:] == ["open", ""]:
            sure = not recs.has_blm_gap(pts, blm_records)
        kinds = [land.at(p) for p in middles(pts)]
        flags = max(set(kinds), key=kinds.count) | (4 if in_wilderness(wild, whole, pts) else 0) | (8 if ford else 0) | (16 if rec is not None and not sure else 0)
        edges.append([nodes[0], nodes[-1], nodes, of, name, rec, flags])

    if bans:
        print(f"beside a listed trail and banned to motors by OpenStreetMap: {sum(b[2] for b in bans if b[0]):.0f} m are the listed trail itself, {sum(b[2] for b in bans if b[1]):.0f} m keep their ban")
        if os.environ.get("BANS"):              # to look at them on the photo
            with open(os.path.join(os.environ["BANS"], areas.AREA + ".json"), "w") as f:
                json.dump([b for b in bans if b[0] or b[1]], f)
    oneways = {v for k, v in rows.items() if "oneway" in json.loads(k)[1]}
    kept = set(stops) | border | {n for e in edges for n in e[:2] if not inside(place[n])}
    if areas.SWITZERLAND:                                     # city paving goes, but not where a signed trail runs along it
        paving = {v for k, v in rows.items() if json.loads(k)[0] in ("footway", "steps", "service", "path")}
        edges = [e for e in edges if not (e[3] in paving and e[5] is None and not called[e[4]] and in_town(place[e[0]]) and in_town(place[e[1]]))]
    edges = mend(edges, oneways, kept)
    # In the big towns, dead-end streets under 150 m are left out: a trip starts from the street they leave
    towny = {v for k, v in rows.items() if json.loads(k)[0] in ("residential", "living_street", "service")}
    ways_at = {}
    for e in edges:
        for n in e[:2]:
            ways_at[n] = ways_at.get(n, 0) + 1
    edges = mend([e for e in edges if not (e[3] in towny and in_town(place[e[0]]) and min(ways_at[e[0]], ways_at[e[1]]) == 1
                                           and metres([place[n][:2] for n in e[2]]) < 150)], oneways, kept)

    restrict_park_vehicles(edges, place, rows)

    def grid(p):
        return round(p[0] * ROUND), round(p[1] * ROUND)

    def curve(p):                           # neighbours on the ground stay neighbours in the file: smaller steps, a smaller file
        x, y, z = int((p[0] - BOX[0]) * KX / 300) & 1023, int((p[1] - BOX[1]) * KY / 300) & 1023, 0
        for b in range(10):
            z |= (x >> b & 1) << 2 * b | (y >> b & 1) << 2 * b + 1
        return z

    order = sorted({n for e in edges for n in e[:2]}, key=lambda n: (curve(place[n]), n))
    index = {n: i for i, n in enumerate(order)}
    out, x, y = bytearray(), round(BOX[0] * ROUND), round(BOX[1] * ROUND)
    for n in order:
        gx, gy = grid(place[n])
        signed(out, gx - x)
        signed(out, gy - y)
        x, y = gx, gy
    packed, last, count = bytearray(), 0, 0
    used_rec = sorted({e[5] for e in edges if e[5] is not None})
    fold = {json.dumps(recs.table[r]): r for r in used_rec}                 # records that say the same are kept once
    rec_at = {r: list(fold).index(json.dumps(recs.table[r])) + 1 for r in used_rec}
    used_name, other = {}, []
    miles = 0
    for e in sorted(edges, key=lambda e: (index[e[0]], index[e[1]])):
        pts = [place[n][:2] for n in e[2]]
        long = metres(pts)
        miles += long / 1609.344
        a, b = index[e[0]], index[e[1]]
        number(packed, a - last)
        signed(packed, b - a)
        number(packed, e[3])
        number(packed, used_name.setdefault(e[4], len(used_name)))
        number(packed, rec_at.get(e[5], 0))
        packed.append(e[6])
        number(packed, max(1, round(long)))
        mid = [grid(p) for p in simplify(pts, 10 if e[3] in towny and in_town(pts[0]) else 4)][1:-1]
        number(packed, len(mid))
        gx, gy = grid(pts[0])
        for px, py in mid:
            signed(packed, px - gx)
            signed(packed, py - gy)
            gx, gy = px, py
        if not areas.SWITZERLAND:
            other.extend([count, *x] for x in spans(pts, e[6] & 3, land))
        last, count = a, count + 1
    text = [n for n, _ in sorted(names.items(), key=lambda kv: kv[1])]
    data = {"v": 1, "area": areas.AREA, "from": raw["date"], "box": list(BOX),
            "license": "Road network derived from OpenStreetMap, (c) OpenStreetMap contributors, under the Open Database License (ODbL) 1.0: "
                       "https://opendatacommons.org/licenses/odbl/1-0/ . Changed: simplified, joined at junctions, "
                       + ("trail classes and closed roads from swisstopo matched to it." if areas.SWITZERLAND else "trails of the Ontario Trail Network and roads of the Ministry of Natural Resources (Open Government Licence - Ontario) matched to it." if areas.ONTARIO else "US Forest Service and BLM records matched to it."),
            **({"land": "CH"} if areas.SWITZERLAND else {"land": "ON"} if areas.ONTARIO else {}),
            "tags": [json.loads(k) for k, _ in sorted(rows.items(), key=lambda kv: kv[1])],
            "names": [text[i] for i in used_name], "recs": [json.loads(k) for k in fold], "bikes": 1,      # 1: the records say where bicycles are not allowed; js/plan-worker.js doubts an older file
            **({"spans": other} if other else {}),
            "stops": [[index[n], *s] for n, s in stops.items() if n in index],
            "count": [len(order), count],
            "nodes": base64.b64encode(out).decode(), "edges": base64.b64encode(packed).decode()}
    path = os.path.join(areas.LAYERS, "routes.json")
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False)
    sure = sum(e[5] is not None and not e[6] & 16 for e in edges)
    print(f"{areas.AREA}: {len(order)} junctions, {count} roads, {miles:.0f} miles, {sure} carry an agency record, "
          f"{len(stops)} gates and fords, {os.path.getsize(path) / 1e6:.2f} MB")


def list_files(built=None):
    """layers/areas.json tells the site, and the offline copy, which files an area has."""
    path = os.path.join(areas.ROOT, "layers", "areas.json")
    with open(path) as f:
        text = f.read()
    have = json.loads(text)
    for a in have:
        if a["id"] == built:
            a.pop("from", None)               # what was just built is not in the storage yet (tools/storage.py)
        if not os.path.isdir(os.path.join(areas.ROOT, "layers", a["id"])):
            continue                          # not on this disk: its entry stays
        names = {n for n in a["files"] if n != "routes"}
        if os.path.exists(os.path.join(areas.ROOT, "layers", a["id"], "routes.json")):
            names.add("routes")
        a["files"] = sorted(names)
    with open(f"{path}.{os.getpid()}", "w") as f:       # swapped in whole: another area may be built at the same time
        json.dump(have, f, separators=(",", ":"))
    os.replace(f.name, path)
    print("routes in", sum("routes" in a["files"] for a in have), "of", len(have), "areas")


if __name__ == "__main__":
    if "--land" in sys.argv:                  # only the stretches of other land, for a file built before they were kept
        add_land()                            # check_built.note() stays as it was: the records in the file are as old as before
    elif "--list" not in sys.argv:
        read = (check_built.noted(areas.AREA) or {}).get("layers") or check_built.sums(areas.AREA)      # it reads the layer files: what those were built from
        build()
        check_built.note(areas.AREA, read, "routes")
    list_files(None if "--list" in sys.argv else areas.AREA)
