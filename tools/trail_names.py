"""Put names on the lines the map draws, and make the search rows of well-known trails. build_layers.py uses it for every area.

The agencies draw a jeep road best and leave its name out; OpenStreetMap has the name on its own copy of the road, a few metres
beside it. So a name goes from line to line by place and heading, and a road that has two names along it is cut where they meet.
- osm_names.geojson (fetch_osm_names.py): names of roads, tracks and paths. (c) OpenStreetMap contributors, ODbL 1.0.
- named.geojson (fetch_names.py), where an area has it: the state's names, and the longer routes a trail is part of.
- data/trail_names.json: the usual name of well-known trails, other spellings, what a visitor must know, and the public pages
  each name was checked on. No line, rating or description comes from there.
An agency's own name stays; the other name is kept beside it ("also"). A bare BLM number gives way to a name and becomes the id.
"""
import json
import math
import os
import re
import subprocess

import areas
import roads

NEAR, TURN, CELL, STEP, SHORT = 25.0, 35.0, 60.0, 10.0, 120.0      # metres, degrees, metres
KX, KY = 111320 * math.cos(math.radians((areas.BOX[1] + areas.BOX[3]) / 2)), 111132
CODE = re.compile(r"[A-Z]{1,2} ?\d{3,5}[A-Z]?")                      # "D0663": BLM's number for a route, not a name
ASIDE = re.compile(r"\s*\((?:[^()]*\b(?:closed|permit|private|do not enter|no motor)\b[^()]*)\)", re.I)


AID = re.compile(r"\bdisabled (persons?|hunters?) (access |atv )?(route|road|rd|trail|loop)\b|\bdisabled access (atv\b|route\b|road\b|rd\b)|\bhandicapp?(ed)?\b.*\bATV\b|\bATV\b.*\bhandicapp?(ed)?\b", re.I)      # for disabled persons, by permit (a "Disabled Access Trail" is a walking path): aid_routes() in build_layers.py, build_routes.py


def clean(name):
    """OpenStreetMap writes "(Closed)" and "(Permit Required)" into names: that is no name, and the agency's record decides."""
    return " ".join(re.sub(r"^(?:95\d{3}|\d{4}-LV|4104): +", "", ASIDE.sub("", roads.MARKS.sub("", (name or "").strip()).split("\r\n")[0]), flags=re.I).split())      # BLM Nevada's numbers, as in roads.public()


def plain(name):
    """The bare letters of a name: "Hell's Revenge" and "Hells Revenge", "Fins & Things" and "Fins and Things" are the same."""
    return re.sub(r"[^a-z0-9]", "", re.sub(r"\s*&\s*", " and ", (name or "").lower()))


def lines(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []


def length(line):
    return sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(line, line[1:]))


class Names:
    """Finds the name of the line that runs along a spot."""

    def __init__(self, items):                       # (name, line)
        self.grid = {}
        for name, line in items:
            for a, b in zip(line, line[1:]):
                ax, ay, bx, by = a[0] * KX, a[1] * KY, b[0] * KX, b[1] * KY
                seg, n = (ax, ay, bx, by, name), max(1, int(math.hypot(bx - ax, by - ay) / 25))
                for k in {(int((ax + (bx - ax) * t / n) // CELL), int((ay + (by - ay) * t / n) // CELL)) for t in range(n + 1)}:
                    self.grid.setdefault(k, []).append(seg)

    def at(self, x, y, way):
        best = (NEAR, None)
        i, j = int(x // CELL), int(y // CELL)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for ax, ay, bx, by, name in self.grid.get((i + a, j + b), ()):
                    vx, vy = bx - ax, by - ay
                    t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                    off = math.hypot(ax + t * vx - x, ay + t * vy - y)
                    if off < best[0]:
                        turn = abs(math.degrees(math.atan2(vy, vx) - way)) % 180
                        if min(turn, 180 - turn) <= TURN:
                            best = (off, name)
        return best[1]

    def along(self, line):
        """[(name or None, piece of the line)], cut where the name changes. Short stretches go with what is around them."""
        pts, said = [line[0]], []
        for a, b in zip(line, line[1:]):
            dx, dy = (b[0] - a[0]) * KX, (b[1] - a[1]) * KY
            n = max(1, math.ceil(math.hypot(dx, dy) / STEP))
            way = math.atan2(dy, dx)
            for i in range(n):
                said.append(self.at((a[0] + (b[0] - a[0]) * (i + .5) / n) * KX, (a[1] + (b[1] - a[1]) * (i + .5) / n) * KY, way))
                pts.append([a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n] if i < n - 1 else b)
        if not any(said):
            return [(None, line)]
        far = [math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(pts, pts[1:])]
        runs = []                                    # [name, first, last + 1, length]
        for i, name in enumerate(said):
            if runs and runs[-1][0] == name:
                runs[-1][2:] = [i + 1, runs[-1][3] + far[i]]
            else:
                runs.append([name, i, i + 1, far[i]])
        while len(runs) > 1:
            k = min(range(len(runs)), key=lambda k: runs[k][3])
            if runs[k][3] >= SHORT:
                break
            around = [runs[m] for m in (k - 1, k + 1) if 0 <= m < len(runs)]
            to = max(around, key=lambda r: r[3])
            to[1], to[2], to[3] = min(to[1], runs[k][1]), max(to[2], runs[k][2]), to[3] + runs[k][3]
            del runs[k]
            merged = [runs[0]]
            for r in runs[1:]:
                if r[0] == merged[-1][0]:
                    merged[-1][2:] = [r[2], merged[-1][3] + r[3]]
                else:
                    merged.append(r)
            runs = merged
        if len(runs) == 1:
            return [(runs[0][0], line)]
        return [(name, pts[i:j + 1]) for name, i, j, _ in runs]


def load(name):
    return roads.load(name) if os.path.exists(os.path.join(areas.DATA, name + ".geojson")) else []


_known = None


def known():
    """The well-known trails that touch this area, and every spelling that leads to one."""
    global _known
    if _known is None:
        path, trails, by = os.path.join(areas.ROOT, "data", "trail_names.json"), [], {}
        with open(path) as f:
            for part in json.load(f)["regions"]:
                w, s, e, n = part["box"]
                b = areas.BOX
                if w < b[2] and e > b[0] and s < b[3] and n > b[1]:
                    trails += part["trails"]
        for t in trails:
            if t.get("mvum"):                    # known by its road numbers only: the town street "Soldier Pass Road" needs no permit
                continue
            for name in t.get("lines", []) + [t["name"]] + t.get("also", []) + t.get("roads", []):
                if t not in by.setdefault(plain(clean(name)), []):
                    by[plain(clean(name))].append(t)
        _known = trails, by
    return _known


_sources = None


def sources():
    """Names for roads, names for trails, and routes made of several trails: each an answer to "what runs along here?"."""
    global _sources
    if _sources is None:
        road, trail, part = [], [], []
        osm = [(f["properties"], line) for f in load("osm_names") for line in lines(f["geometry"])]
        for p, line in osm:
            name = clean(p.get("name"))
            if name and p["kind"] in ("street", "path") and not roads.NOT_THERE.search(p["name"]):      # the line of a planned trail names no real one beside it
                road.append((name, line))
                trail.append((name, line))
        for f in load("named"):
            p = f["properties"]
            if roads.NOT_THERE.search((p.get("name") or "") + " " + (p.get("route") or "")):
                continue
            for line in lines(f["geometry"]):
                if p.get("name"):
                    trail.append((p["name"], line))
                    road.append((p["name"], line))
                if p.get("route") and not re.match(r"Number \d", p["route"]):
                    part.append((p["route"], line))
        _sources = road, trail, part
    return _sources


_second = None


def second(name, line):
    """The other name volunteers give the road or trail of this name on this very ground ("Waucoba Saline Road" is also "Saline Valley Road"). Not by the name alone:
    one stretch of the Coastal Trail north of the Golden Gate is also the Bolinas Ridge Trail, and the Coastal Trail in San Francisco is not."""
    global _second
    if _second is None:
        every = {}
        for f in load("osm_names"):
            p = f["properties"]
            if p.get("name") and p["kind"] in ("street", "path") and clean(p.get("also")):
                every.setdefault(plain(clean(p["name"])), []).extend((clean(p["also"]), c) for c in lines(f["geometry"]) if len(c) > 1)
        _second = {k: Names(v) for k, v in every.items()}
    there = _second.get(plain(name)) if name and len(line or ()) > 1 else None
    also = mostly(there.along(line), line) if there else None
    return also if also and ";" not in also and not CODE.fullmatch(also) and plain(also) not in plain(name) and plain(name) not in plain(also) else None


_volunteers = None


def volunteers():
    """Every name that OpenStreetMap gives a road, trail or route here. A line that carries one owes them the credit ("nameby": "O")."""
    global _volunteers
    if _volunteers is None:
        _volunteers = {plain(clean(p[k])) for f in load("osm_names") for p in [f["properties"]] for k in ("name", "also") if p.get(k)}
        _volunteers |= {plain(clean(f["properties"]["route"])) for f in load("named")
                        if f["properties"].get("from") == "OpenStreetMap" and f["properties"].get("route")}
    return _volunteers


def famous(name, at=None, road=False):
    """The well-known trail that goes by this name here. box: where a name is used twice, the ground that is meant.
    roads: names that mean this trail only on a road (BLM calls a piece of the Hell's Revenge road "Slickrock", after the bike trail beside it)."""
    for t in known()[1].get(plain(clean(name)), ()) if name else ():
        b = t.get("box")
        if (not b or not at or b[0] <= at[0] <= b[2] and b[1] <= at[1] <= b[3]) and not (road and t["kind"] in ("hike", "both")) \
                and (road or plain(clean(name)) not in map(plain, t.get("roads", ()))):
            return t


def core(name):
    """The name without the words that only say what it is: "Hell's Revenge 4x4 Trail" is Hell's Revenge, "Hell's Gate 4x4 Trail" is not."""
    return plain(re.sub(r"\(blm \d+\)|\b(trails?|roads?|rd|route|jeep|safari|4x4|4wd|atv|motorcy\w*|motocycle|single ?track|bike|hiking|loop|the)\b", " ", clean(name), flags=re.I)) or plain(name)


def usual(name, at=None):
    t = famous(name, at)
    return t["name"] if t else name


def mostly(runs, line):
    """What holds for more than half of the line."""
    far = {}
    for name, piece in runs:
        far[name] = far.get(name, 0) + length(piece or ())
    best = max(far, key=far.get)
    return best if far[best] > 0.5 * length(line) else None


def maze_hike(p):
    """Keep the road approach advice at the trailhead and use the park's hiking advice on the path."""
    if p.get("name") == "Chimney Rock to Plug Route" and not p.get("motor"):
        p["about"] = ("The Maze is remote. Expect steep slickrock and drop-offs on many trails. "
                      "Carry drinking water and be prepared for self-rescue. Overnight trips require a permit.")
        p["url"] = "https://www.nps.gov/cany/planyourvisit/maze.htm"


def put(feats, trails=False):
    """Names on the road pieces (or the trails) that have none, or only a number."""
    road, trail, part = sources()
    if not (trail if trails else road) and not part:
        return feats
    names, routes, levels = Names(trail if trails else road), Names(part), hard() if trails else None
    out, given = [], 0
    for f in feats:
        p, g = f["properties"], f.get("geometry")
        if not g or "Line" not in g["type"] or p.get("kind") == "main":
            out.append(f)
            continue
        old = clean(p.get("name"))
        for line in lines(g):
            got = names.along(line) if len(line) > 1 else [(None, line)]
            if old and not CODE.fullmatch(old):              # it has a name: the other name counts only where it holds for most of the line
                most = max(got, key=lambda r: length(r[1]))
                got = [(most[0] if length(most[1]) > 0.6 * length(line) else None, line)]
            for name, piece in got:
                q, credit = dict(p), False               # "source" stays: build_layers.py tells who drew the line
                if trails and roads.closed_name(p.get("name") or ""):
                    q["shut"] = True                     # clean() takes "(Closed)" out of the name: the line must still be drawn as closed
                if name and (not old or CODE.fullmatch(old)):
                    given += 1
                    if old and not q.get("id"):
                        q["id"] = old
                    q["name"] = name
                    credit = plain(clean(name)) in volunteers()
                elif name and plain(name) not in plain(old) and plain(old) not in plain(name):
                    q["also"] = name
                    credit = plain(clean(name)) in volunteers()
                elif old:
                    q["name"] = old
                if q.get("name") and not q.get("also") and second(q["name"], piece):
                    q["also"] = second(q["name"], piece)
                    credit = True
                at = routes.along(piece) if len(piece) > 1 else [(None, None)]
                most = mostly(at, piece)
                here = piece[len(piece) // 2]
                if most and usual(most, here) != usual(q.get("name") or "", here) and core(most) != core(q.get("name") or ""):
                    q["part"] = usual(most, here)
                    credit = credit or plain(clean(most)) in volunteers()
                if credit and p.get("source") != "OpenStreetMap":
                    q["nameby"] = "O"
                t = famous(q.get("name"), here, not trails) or famous(q.get("also"), here, not trails)
                if t:
                    if core(q["name"]) == core(t["name"]) or not trails and q["name"] in t.get("roads", ()):
                        q["name"] = t["name"]
                        if core(q.get("also") or "") == core(t["name"]):
                            q.pop("also", None)
                    elif t["name"] != q["name"]:
                        q["also"] = t["name"]            # "Hell's Gate 4x4 Trail" keeps its name and says it is Hell's Revenge too
                    for k in ("about", "url"):
                        if t.get(k):
                            q[k] = t[k]
                    if trails and t.get("rule") and not re.search("closed", f"{q.get('note')} {q.get('status')}", re.I) and (q["name"] == t["name"] or q["name"] in t["lines"]):
                        # BLM's page says who may ride the whole trail; its records (and the state's) say it differently piece by piece
                        q.update(t["rule"])
                        for k in [k for k, v in q.items() if v is None]:
                            q.pop(k)
                        q.pop("also", None)
                    if not trails and t.get("road_rule"):          # shut to all but the holders of a permit: drawn, filtered and planned as closed
                        q.update(t["road_rule"])
                        for k in [k for k, v in q.items() if v is None]:
                            q.pop(k)
                whole = famous(q.get("part"), here, not trails) if q.get("part") and not q.get("about") else None
                if whole and whole.get("tell") and whole.get("about"):      # a piece with no words of its own says what the whole trail is
                    q["about"] = f'{whole["name"]}: {whole["about"]}'
                    if whole.get("url") and not q.get("url"):
                        q["url"] = whole["url"]
                if trails and t and t.get("system"):           # one loop of a bigger set of trails that people look for by its name
                    q["part"] = t["system"]
                if trails:
                    if areas.AREA == "moab":
                        maze_hike(q)
                    level = [(None, None)] if t and t.get("rule") else levels.along(piece) if len(piece) > 1 else [(None, None)]
                    most = mostly(level, piece)
                    if most:
                        q["level"] = most
                out.append({**f, "properties": q, "geometry": {"type": "LineString", "coordinates": piece}})
    print(f"names: {given} pieces of {'trail' if trails else 'road'} got one; {len(feats)} lines became {len(out)}")
    return out


OTHERS = {"Tribal land", "Military land", "Local government land"}
# Squares where BLM's national land layer says BLM runs the ground that our file gives to Reclamation (San Joaquin River Gorge; asked at every route on December 27, 2026)
BLM_RUNS = {"huntingtonlake": {"Bureau of Reclamation land"}}
_land, _boxes = None, []      # _boxes: the squares whose land file is known and names everything but private land
SLIVER = 30.0       # metres: a shorter stretch on BLM land, or on ground nothing is known of, is not cut out
TOUCH = 2.0         # metres: a shorter stretch on land that has a manager or an owner on record is only a corner touched


def git(*words):
    """What git says. When it fails the build stops: a failed git must never look like "no land there"."""
    try:
        r = subprocess.run(["git", "-C", areas.ROOT, *words], capture_output=True)
    except OSError as e:
        raise SystemExit(f"git does not run ({e}): the land records of the neighbors cannot be read. Nothing was built.")
    if r.returncode:
        raise SystemExit(f"git {' '.join(words)} failed ({r.returncode}): {r.stderr.decode(errors='replace').strip()[:300]}\nThe land records of the neighbors cannot be read. Nothing was built.")
    return r.stdout


def land_of(area):
    """The land records of a neighbor, also when this copy of the project does not have that square's files on disk: then as last committed."""
    path = "data/land.geojson" if area == "granite" else f"data/{area}/land.geojson"
    if os.path.exists(os.path.join(areas.ROOT, path)):
        with open(os.path.join(areas.ROOT, path)) as f:
            return json.load(f)["features"]
    if not git("ls-tree", "--name-only", "HEAD", "--", path).strip():      # git answers, and has no such file: nothing is known of that neighbor
        return []
    return json.loads(git("show", "HEAD:" + path))["features"]


def ground(points):
    """Whose land each point is on: S state, P private, B BLM, T tribal, military or local land, O another manager (national forest, park), "" not known.
    N: in Oregon, Washington and Montana our land file has all of BLM's land and no private land, so ground that is not in it is not BLM's. Asked of BLM's own
    layer on December 27, 2026: private at 203 of 209 places. In the other states such ground is a gap at a border (Utah: BLM land at 58 of 62) and stays unknown."""
    global _land, _boxes
    import numpy
    import shapely
    from shapely.geometry import shape
    if _land is None:
        shapes, whose = [], []
        # The land records stop at the edge of the square, and a line may run on past it: the squares around it know the rest
        w, s, e, n = areas.BOX
        around = [i for i, a in areas.AREAS.items() if i != areas.AREA and a["box"][0] <= e and a["box"][2] >= w and a["box"][1] <= n and a["box"][3] >= s]
        feats = load("land")
        _boxes = [areas.BOX] if {"OR", "WA", "MT"} & set(areas.STATES) else []
        for i in around:
            got = land_of(i)
            if not got and os.path.isdir(os.path.join(areas.ROOT, "layers", i)):
                print("land records of the neighbor", i, "are not in this copy: lines past that edge are not cut there")
            feats += got
            if got and {"OR", "WA", "MT"} & set(areas.AREAS[i].get("states", ("OR",))):
                _boxes.append(areas.AREAS[i]["box"])
        for f in feats:
            kind = f["properties"].get("kind") or ""
            shapes.append(shape(f["geometry"]).buffer(0))
            whose.append("S" if kind.startswith("State") else "P" if kind == "Private land" else "B" if kind == "BLM land" or kind in BLM_RUNS.get(areas.AREA, ()) else "T" if kind in OTHERS else "O")
        _land = shapely.STRtree(shapes), whose
    tree, whose = _land
    got = [""] * len(points)
    if whose and points:
        at, which = tree.query(shapely.points(numpy.array([p[:2] for p in points])), predicate="intersects")
        for i, j in zip(at.tolist(), which.tolist()):
            got[i] = got[i] or whose[j]
        got = [g or ("N" if any(w <= p[0] <= e and s <= p[1] <= n for w, s, e, n in _boxes) else "") for g, p in zip(got, points)]
    return got


def by_land(line):
    """[(whose land, piece)]: the line cut where it crosses a land border. The pieces meet, and together they are the line."""
    fine = [line[0]]                               # its own corners, and points between them so that none lie more than STEP apart
    for a, b in zip(line, line[1:]):
        n = max(1, int(length([a, b]) / STEP))
        fine += [[a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n] for k in range(1, n)] + [b]
    corner = {i for i, p in enumerate(fine) if any(p is q for q in line)}
    mids = ground([[(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] for a, b in zip(fine, fine[1:])])
    runs = []                                      # [whose, first point, last point]
    for i, w in enumerate(mids):
        if runs and runs[-1][0] == w:
            runs[-1][2] = i + 1
        else:
            runs.append([w, i, i + 1])
    # Slivers go to a neighbour, the stricter one first, then the longer. A short stretch on private, tribal, military, state or park land stays a piece
    # of its own: it needs the owner's leave however short it is. N is no BLM land either; under STEP it is only the gap between two outlines.
    least = {"": SLIVER, "B": SLIVER, "N": STEP}
    strict = {"": 0, "B": 0, "N": 1, "P": 3, "T": 3}
    while len(runs) > 1:
        far = [length(fine[a:b + 1]) for _, a, b in runs]
        short = [k for k in range(len(runs)) if far[k] < least.get(runs[k][0], TOUCH)]
        if not short:
            break
        k = min(short, key=lambda k: far[k])
        side = max((m for m in (k - 1, k + 1) if 0 <= m < len(runs)), key=lambda m: (strict.get(runs[m][0], 2), far[m]))
        runs[side][1], runs[side][2] = min(runs[side][1], runs[k][1]), max(runs[side][2], runs[k][2])
        del runs[k]
        joined = []
        for r in runs:
            if joined and joined[-1][0] == r[0]:
                joined[-1][2] = r[2]
            else:
                joined.append(r)
        runs = joined
    return [(w, [fine[i] for i in range(a, b + 1) if i in (a, b) or i in corner]) for w, a, b in runs]


def across(feats, trails=False):
    """BLM's list speaks for BLM land only. A route it lists as open is cut at the border of land that BLM does not manage, and
    the piece there is not shown as listed open: "via" says whose land it crosses. In a national forest the motor vehicle use map has its own lines. So are the well-known 4x4 routes where BLM's list has a gap."""
    out, km = [], {}
    for f in feats:
        p, g = f["properties"], f.get("geometry")
        # a line drawn by USGS or OpenStreetMap that took its kinds and dates from BLM's record (fetch_trails.py) is BLM's listing too
        blm = p.get("source") == "BLM" or p.get("source") in ("USGS", "OpenStreetMap") and not p.get("by") and (p.get("use") or (p.get("note") or "").startswith("BLM: ")) and "State record" not in (p.get("note") or "")
        listed = p.get("motor") and blm and not p.get("wilderness") if trails else p.get("open")
        if listed and g and g["type"] == "MultiLineString":
            feats_in = [{**f, "geometry": {"type": "LineString", "coordinates": line}} for line in lines(g)]
            out += across(feats_in, trails)
            continue
        line = lines(g)[0] if g and g["type"] == "LineString" else ()
        t = not listed and not trails and len(line) > 1 and p.get("kind") == "other" and \
            (famous(p.get("name"), line[len(line) // 2], True) or famous(p.get("also"), line[len(line) // 2], True))
        if len(line) < 2 or not (listed or t and t["kind"] == "4x4"):
            out.append(f)
            continue
        for w, piece in by_land(line):
            q = dict(p)
            if listed and w in ("S", "P", "T", "O", "N"):
                q["via"] = w if w in ("S", "P") else "O"
                if not trails:
                    q.pop("open", None)
                    q["kind"] = "other"
                km[w] = km.get(w, 0) + length(piece) / 1000
            elif listed and not trails:
                km["open"] = km.get("open", 0) + length(piece) / 1000
            out.append({**f, "properties": q, "geometry": {"type": "LineString", "coordinates": piece}})
    if km:
        print("BLM's open routes, km:", {k: round(v, 1) for k, v in sorted(km.items())})
    return out


def whole(feats):
    """One route, one answer. BLM lists a well-known 4x4 route as open, but its list stops where the route crosses state or private land, and an
    old line of the route that BLM does not list may lie beside it. "via" says why a piece has no record of its own (never that it is open: the
    list does not cover it), and a line that is not on BLM's list does not carry the route's name."""
    routes = {}
    for f in feats:
        p, line = f["properties"], lines(f["geometry"])[0] if f.get("geometry") and "Line" in f["geometry"]["type"] else ()
        t = len(line) > 1 and p.get("kind") != "main" and (famous(p.get("name"), line[len(line) // 2], True) or famous(p.get("also"), line[len(line) // 2], True))
        if t and t["kind"] == "4x4":
            routes.setdefault(t["name"], (t, []))[1].append((p, line))
    for name, (t, pieces) in routes.items():
        listed, rest = sum(length(line) for p, line in pieces if p.get("open")), sum(length(line) for p, line in pieces if not p.get("open") and not p.get("via"))
        if listed < 1000 or listed < rest:              # BLM's record does not carry this route: every piece says what it says
            continue
        for p, line in pieces:
            if p.get("off") or p.get("kind") == "closed" and p.get("name") != name:
                for k in ("about", "url", "also"):
                    p.pop(k, None)
                if p.get("off"):
                    p["name"] = None
            elif p.get("kind") == "other" and not p.get("differs") and (not p.get("note") or p["note"].startswith("OpenStreetMap: ")):
                p["via"] = p.get("via") or ground([line[len(line) // 2]])[0].replace("T", "O").replace("N", "O") or "O"
                if p["via"] == "B" and p.get("beside"):      # BLM's own line runs along it, all open: the same road drawn twice
                    del p["via"]
                    p.update(kind="open", open=True)
    return feats


def numbered(feats):
    """Official routes an agency lists by Forest Road number ("mvum" in data/trail_names.json): said on the MVUM lines with those numbers.
    "near": a number used for other pieces too counts only where the piece lies wholly inside that box. partly: the road goes on past the route."""
    for f in feats:
        for t in known()[0]:
            if on_route(t, f):
                p = f["properties"]
                p.update({"part": t["name"] + (" (this road also goes on past the route)" if number(p) in t.get("partly", []) else "")})
                for k in ("about", "url"):
                    if t.get(k):
                        p[k] = t[k]
    return feats


def number(p):
    return str(p.get("id") or "").strip().lstrip("0")


def on_route(t, f):
    if number(f["properties"]) not in t.get("mvum", ()) or not f.get("geometry"):
        return False
    w, s, e, n = t["near"]
    return all(w <= x <= e and s <= y <= n for line in lines(f["geometry"]) for x, y, *_ in line)


def hard():
    """How hard a trail is, from the state's list, only where a land agency gave the entry (utah.named())."""
    items = []
    for f in load("named"):
        p = f["properties"]
        words = ", ".join(f"{p[k].lower()} {who}" for k, who in (("hike", "on foot"), ("bike", "by bicycle")) if p.get(k))
        if words:
            items += [(words[0].upper() + words[1:], line) for line in lines(f["geometry"])]
    return Names(items)


KIND = {"4x4": "4x4 road or trail (jeep, UTV)", "moto": "Motorcycle trail", "atv": "ATV trail", "road": "Rough road (street-legal vehicles)", "bike": "Bicycle trail", "both": "Bicycle and motorcycle trail", "hike": "Hiking trail"}


def rows(have):
    """Search rows for what the drawn lines do not name: well-known trails by their usual name and other names, routes made of several
    trails, and roads OpenStreetMap names that the map draws from an agency's nameless line. have: rows already there, [name, kind, box]."""
    road, trail, part = sources()
    b, boxes, ordinary, out = areas.BOX, {}, {}, []

    def grow(store, key, line):
        xs, ys = [p[0] for p in line], [p[1] for p in line]
        store.setdefault(key, []).append([min(xs), min(ys), max(xs), max(ys)])

    own = [(clean(f["properties"]["name"]), line) for f in load("trails") + load("roads_more") if f["properties"].get("name") for line in lines(f["geometry"])]
    own += [(clean(f["properties"]["name"]), line) for f in load("mvum_trails") + load("mvum_roads")      # the Paiute ATV Trail is only in the motor vehicle use map
            if famous(f["properties"].get("name")) for line in lines(f["geometry"])]
    for name, line in own + trail + part:
        if any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] for p in line):
            t = famous(name, line[len(line) // 2])
            grow(boxes if t else ordinary, t["name"] if t else name, line)
            if t and t.get("system"):
                grow(boxes, t["system"], line)
    for f in load("mvum_roads") + load("mvum_trails"):
        for t in known()[0]:
            if on_route(t, f):
                for line in lines(f["geometry"]):
                    w, s, e, n = t.get("frame") or t["near"]
                    here = [p for p in line if w <= p[0] <= e and s <= p[1] <= n]
                    if here:
                        grow(boxes, t["name"], here)
    words = lambda n: set(re.findall(r"[a-z0-9]+", n.lower().replace("'", "")))

    def same_row(name, t):
        """"Broken Arrow 4x4" and "... Jeep Trail" are found by the row "Broken Arrow OHV Route": every word is in its name or its kind (Search reads both)."""
        bare = lambda n: core(re.sub(r"\bohv\b", " ", n, flags=re.I))
        return core(name) == core(t["name"]) or bare(name) == bare(t["name"]) and words(name) <= words(t.get("search", t["name"]) + " " + KIND[t["kind"]])

    routes = {name for name, _ in part}
    seen = {plain(n) for n, *_ in have}

    def join(bs):
        """One box, unless parts lie more than about 5 miles apart: then the biggest group."""
        groups = []
        for x in bs:
            touch = [g for g in groups if x[0] < g[2] + .08 and x[2] > g[0] - .08 and x[1] < g[3] + .08 and x[3] > g[1] - .08]
            one = [min([x[0]] + [g[0] for g in touch]), min([x[1]] + [g[1] for g in touch]), max([x[2]] + [g[2] for g in touch]),
                   max([x[3]] + [g[3] for g in touch]), sum(g[4] for g in touch) + math.hypot(x[2] - x[0], x[3] - x[1])]
            groups = [g for g in groups if g not in touch] + [one]
        return max(groups, key=lambda g: g[4])[:4]

    for t in known()[0]:
        if t["name"] in boxes:
            box = [*t["at"], *t["at"]] if t.get("at") else join(boxes[t["name"]])      # at: the trailhead of a set of loops, on its agency's page
            for name in [t["name"]] + t.get("also", []):
                if name == t["name"] or not same_row(name, t) or plain(name) in seen and plain(name) != plain(t["name"]):      # another place may have the short name
                    out.append([t.get("search", name) if name == t["name"] else name, KIND[t["kind"]], box])      # search: the name with the place people look for it under
    done = {plain(r[0]) for r in out}
    for name, bs in ordinary.items():
        if plain(name) not in seen | done and len(name) > 2:
            out.append([name, "Route of several trails" if name in routes else "Road or trail", join(bs)])
            done.add(plain(name))
    return out


def places(sites):
    """Fees, permits and official pages for camps and trailheads ("sites" in data/trail_names.json)."""
    import copy
    b, out = areas.BOX, copy.deepcopy(sites)
    with open(os.path.join(areas.ROOT, "data", "trail_names.json")) as f:
        regions = [r for r in json.load(f)["regions"] if r["box"][0] < b[2] and r["box"][2] > b[0] and r["box"][1] < b[3] and r["box"][3] > b[1]]
    for r in regions:
        w, s, e, n = r["box"]
        for f in out:
            p, (x, y) = f["properties"], f["geometry"]["coordinates"][:2]
            if not (w <= x <= e and s <= y <= n):
                continue
            for rule in r.get("sites", []):
                bw, bs, be, bn = rule.get("box", r["box"])
                if re.fullmatch(rule["match"], p.get("name", ""), re.I) and p.get("icon") in rule["icons"] and bw <= x <= be and bs <= y <= bn:
                    p.update({k: rule[k] for k in ("name", "fee", "url", "reserve", "status", "season", "water", "toilets", "note") if rule.get(k)})
                    if rule.get("at"):                # the agency's own page has another spot than an older list
                        f["geometry"]["coordinates"] = list(rule["at"])
    return out
