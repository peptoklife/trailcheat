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

import areas
import roads

NEAR, TURN, CELL, STEP, SHORT = 25.0, 35.0, 60.0, 10.0, 120.0      # metres, degrees, metres
KX, KY = 111320 * math.cos(math.radians((areas.BOX[1] + areas.BOX[3]) / 2)), 111132
CODE = re.compile(r"[A-Z]{1,2} ?\d{3,5}[A-Z]?")                      # "D0663": BLM's number for a route, not a name
ASIDE = re.compile(r"\s*\((?:[^()]*\b(?:closed|permit|private|do not enter|no motor)\b[^()]*)\)", re.I)


def clean(name):
    """OpenStreetMap writes "(Closed)" and "(Permit Required)" into names: that is no name, and the agency's record decides."""
    return " ".join(ASIDE.sub("", name or "").split())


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
            for name in t.get("lines", []) + [t["name"]] + t.get("also", []):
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
            if name and p["kind"] in ("street", "path"):
                road.append((name, line))
                trail.append((name, line))
        for f in load("named"):
            p = f["properties"]
            for line in lines(f["geometry"]):
                if p.get("name"):
                    trail.append((p["name"], line))
                    road.append((p["name"], line))
                if p.get("route") and not re.match(r"Number \d", p["route"]):
                    part.append((p["route"], line))
        _sources = road, trail, part
    return _sources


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
    """The well-known trail that goes by this name here. box: where a name is used twice, the ground that is meant."""
    for t in known()[1].get(plain(clean(name)), ()) if name else ():
        b = t.get("box")
        if (not b or not at or b[0] <= at[0] <= b[2] and b[1] <= at[1] <= b[3]) and not (road and t["kind"] == "hike"):
            return t


def core(name):
    """The name without the words that only say what it is: "Hell's Revenge 4x4 Trail" is Hell's Revenge, "Hell's Gate 4x4 Trail" is not."""
    return plain(re.sub(r"\b(trails?|roads?|route|jeep|safari|4x4|4wd|atv|motorcy\w*|motocycle|single ?track|bike|hiking|loop|the)\b", " ", clean(name), flags=re.I)) or plain(name)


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
                    if core(q["name"]) == core(t["name"]):
                        q["name"] = t["name"]
                        if core(q.get("also") or "") == core(t["name"]):
                            q.pop("also", None)
                    elif t["name"] != q["name"]:
                        q["also"] = t["name"]            # "Hell's Gate 4x4 Trail" keeps its name and says it is Hell's Revenge too
                    for k in ("about", "url"):
                        if t.get(k):
                            q[k] = t[k]
                if trails:
                    level = levels.along(piece) if len(piece) > 1 else [(None, None)]
                    most = mostly(level, piece)
                    if most:
                        q["level"] = most
                out.append({**f, "properties": q, "geometry": {"type": "LineString", "coordinates": piece}})
    print(f"names: {given} pieces of {'trail' if trails else 'road'} got one; {len(feats)} lines became {len(out)}")
    return out


def hard():
    """How hard a trail is, from the state's list, only where a land agency gave the entry (utah.named())."""
    items = []
    for f in load("named"):
        p = f["properties"]
        words = ", ".join(f"{p[k].lower()} {who}" for k, who in (("hike", "on foot"), ("bike", "by bicycle")) if p.get(k))
        if words:
            items += [(words[0].upper() + words[1:], line) for line in lines(f["geometry"])]
    return Names(items)


KIND = {"4x4": "4x4 road or trail (jeep, UTV)", "moto": "Motorcycle trail", "atv": "ATV trail", "bike": "Bicycle trail", "hike": "Hiking trail"}


def rows(have):
    """Search rows for what the drawn lines do not name: well-known trails by their usual name and other names, routes made of several
    trails, and roads OpenStreetMap names that the map draws from an agency's nameless line. have: rows already there, [name, kind, box]."""
    road, trail, part = sources()
    b, boxes, ordinary, out = areas.BOX, {}, {}, []

    def grow(store, key, line):
        xs, ys = [p[0] for p in line], [p[1] for p in line]
        store.setdefault(key, []).append([min(xs), min(ys), max(xs), max(ys)])

    own = [(f["properties"]["name"], line) for f in load("trails") + load("roads_more") if f["properties"].get("name") for line in lines(f["geometry"])]
    for name, line in own + trail + part:
        if any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] for p in line):
            t = famous(name, line[len(line) // 2])
            grow(boxes if t else ordinary, t["name"] if t else name, line)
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
            box = join(boxes[t["name"]])
            for name in [t["name"]] + t.get("also", []):
                if name == t["name"] or core(name) != core(t["name"]) or plain(name) in seen and plain(name) != plain(t["name"]):      # another place may have the short name
                    out.append([name, KIND[t["kind"]], box])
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
                if re.fullmatch(rule["match"], p.get("name", ""), re.I) and p.get("icon") in rule["icons"]:
                    p.update({k: rule[k] for k in ("fee", "url", "reserve", "status", "season", "water", "toilets") if rule.get(k)})
    return out
