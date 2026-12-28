"""Count what the map holds, square by square and state by state, for the pages about states and places.

    ~/.cache/trailcheat/venv/bin/python tools/place_facts.py          count the squares that changed (build_state_pages.py asks for this)
    ~/.cache/trailcheat/venv/bin/python tools/place_facts.py --all    count every square again

Reads layers/<area>/*.json, writes data/place_facts.json (one square a line). A square whose files are not on this computer
(its "from" in layers/areas.json: it lives in the storage) keeps the numbers counted when they were here.

How the counting works, so that the pages can say it truthfully:
- Squares share their edges and a line that crosses one is stored whole in both. Each piece of a line is counted only in
  the square, and the state, its middle lies in. So nothing is counted twice over an edge.
- Miles are miles of line as drawn. Where two sources drew one trail side by side, both count.
- A site is counted once a square under its name and kind. Nameless ones are counted apart.
"""
import collections
import hashlib
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import old_names
import storage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "place_facts.json")
KINDS = ("trails", "mvum_roads", "mvum_trails", "sites", "wilderness", "land", "roads_added", "snow_trails", "tax_lots", "gates", "mines", "burns", "springs")
RULES = "5"            # raise it when the counting below changes: every square is then counted again
MILE = 1609.344


HOMES = {}             # area -> its folder: the copy the site serves, not an older one (storage.home), filled by update()


def load(area, kind):
    path = os.path.join(HOMES.get(area, os.path.join(ROOT, "layers", area)) or "", kind + ".json")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        got = json.load(f)["features"]
    if kind not in ("land", "tax_lots", "wilderness"):          # a square built before old_names.py may still hold an old name with a slur
        for x in got:
            q = x["properties"]
            now = old_names.fair(q.get("name"), kind, q.get("name") and old_names.ends(x["geometry"]))
            if now != q.get("name"):
                x["properties"] = {**q, "name": now}
    return got


def mark(area, sizes):
    """Changes when one of the files counted here changes size, so an unchanged square is not read again."""
    row = dict(zip(sizes["kinds"], sizes["areas"].get(area["id"], [])))
    return hashlib.md5(json.dumps([RULES, area["box"], [row.get(k) for k in KINDS]]).encode()).hexdigest()[:10]


def wild_name(name):
    """One spelling for a wilderness: BLM's records leave the word out, and write some names another way."""
    if not name:
        return None
    n = re.sub(r"\s*\((BLM|North|East|West|South)\)", "", name).replace(" - ", "-").replace("Mt. ", "Mount ").strip()
    n = re.sub(r"(Wilderness)( Area)?( Wilderness)?$", r"\1", n)          # "Petrified Forest National Wilderness Area"
    n = n if n.endswith("Wilderness") else n + " Wilderness"
    return {"Beaver Dam Wilderness": "Beaver Dam Mountains Wilderness"}.get(n, n)       # one wilderness on the line of Utah and Arizona


def forest_name(name):
    if name and re.match(r"(Mt\.?|Mount) Baker[- ]Snoqualmie", name):
        return "Mt. Baker-Snoqualmie National Forest"
    return name


def tidy(name):
    """A record in capitals reads better in small letters: 'DANSKIN #510' -> 'Danskin #510'."""
    name = re.sub(r"\s+", " ", str(name or "")).strip()
    if name.isupper() and re.search(r"[A-Z]{4}", name):
        name = re.sub(r"[A-Z][A-Z']*", lambda m: m[0] if m[0] in ("OHV", "ATV", "ORV", "UTV", "BLM", "CG", "TH", "II", "III", "IV") else m[0].capitalize(), name)
    name = re.sub(r"(?<=[a-z])'S\b", "'s", name)
    return re.sub(r"\b(\d+)(St|Nd|Rd|Th|ST|ND|RD|TH)\b", lambda m: m[1] + m[2].lower(), name)


# Not the name of a trail to list: roads kept in a trail list, winter trails, lines nobody named.
NO_TRAIL = re.compile(r"\b(road|rd|highway|hwy|unknown|unmarked|unnamed|un-named|snow\w*|snomo\w*|sno|sm|access|connector|ski|ditch|ohv|atv|orv|motorcycle|mc|4wd|jeep)\b|^(trail|path|the trail)$|^\W*\d+\W*$", re.I)
# A city street or a path beside it. Left out of the list of longer trails when only OpenStreetMap has the name; an agency's trail record of that name counts.
STREET = re.compile(r"\b(street|st|avenue|ave|boulevard|blvd|drive|dr|lane|ln|court|ct|place|pl|parkway|pkwy|circle|terrace|expressway)\.?( (north|south|east|west|[nsew]))?$", re.I)
VOLUNTEERS = ("O", "CHO")               # the codes of OpenStreetMap's lines (SRC_CODE in build_layers.py)


class Counter:
    def __init__(self):
        import numpy as np
        import shapely
        self.np, self.sh = np, shapely
        with open(os.path.join(ROOT, "data", "state_lines.geojson")) as f:
            got = json.load(f)["features"]
        self.states = {f["properties"]["state"]: shapely.make_valid(shapely.geometry.shape(f["geometry"])) for f in got}
        self.names = list(self.states)
        for g in self.states.values():
            shapely.prepare(g)

    def pieces(self, features, box):
        """Every piece of every line inside the square: which feature it belongs to, its middle, its miles."""
        np, own, a, b = self.np, [], [], []
        for i, f in enumerate(features):
            g = f["geometry"]
            if not g:
                continue
            for line in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]):
                for p, q in zip(line, line[1:]):
                    own.append(i), a.append(p[:2]), b.append(q[:2])
        if not own:
            return np.zeros(0, int), np.zeros((0, 2)), np.zeros(0)
        own, a, b = np.array(own), np.array(a, float), np.array(b, float)
        mid, d = (a + b) / 2, b - a
        miles = np.hypot(d[:, 0] * np.cos(np.radians(mid[:, 1])), d[:, 1]) * math.radians(1) * 6371008.8 / MILE
        ok = (mid[:, 0] >= box[0]) & (mid[:, 0] < box[2]) & (mid[:, 1] >= box[1]) & (mid[:, 1] < box[3])
        return own[ok], mid[ok], miles[ok]

    def which(self, shapes, mid):
        """For every point the number of the first shape it lies in, or -1."""
        np = self.np
        out = np.full(len(mid), -1)
        if shapes and len(mid):
            pt, sh = self.sh.STRtree(shapes).query(self.sh.points(mid), predicate="intersects")
            for p, s in sorted(zip(pt.tolist(), sh.tolist()), reverse=True):
                out[p] = s
        return out

    def state_of(self, mid):
        return self.which(list(self.states.values()), mid)

    def whole(self):
        """Square miles of each state, water included, on an equal-area map."""
        np, sh = self.np, self.sh
        r = 6371.0088 / 1.609344
        flat = {n: sh.transform(g, lambda c: np.column_stack([np.radians(c[:, 0]) * r, np.sin(np.radians(c[:, 1])) * r])) for n, g in self.states.items()}
        return {n: round(g.area) for n, g in flat.items()}

    def area(self, a, more, only=None):
        """What one square holds. only: count no further than this box (a place much smaller than its square)."""
        np, sh, box = self.np, self.sh, a["box"]
        if only:
            box = [max(box[0], only[0]), max(box[1], only[1]), min(box[2], only[2]), min(box[3], only[3])]
        square = sh.box(*box)
        st = {}

        def of(s):
            return st.setdefault(s, {"hike": 0, "motor": 0, "road": 0, "road_dates": 0, "road_street": 0, "track": 0, "track_dates": 0,
                                     "main": 0, "other": 0, "closed": 0, "snow": 0, "forest": {}, "wild": {}, "motor_use": {}, "track_kind": {}, "sites": {}, "plain": {}, "camp": 0, "camp_osm": 0, "gates": 0, "mines": 0})
        km = 111.195 ** 2 * math.cos(math.radians((box[1] + box[3]) / 2)) / 1.609344 ** 2          # square miles in a square degree
        for name, shape in self.states.items():
            here = shape.intersection(square).area * km
            if here > (0.1 if only else 1):
                of(name)["sq_mi"] = round(here, 1) if only else round(here)
        land = [f for f in load(a["id"], "land") if f["properties"].get("kind") == "National forest" and f["properties"].get("name")]
        forests = [sh.make_valid(sh.geometry.shape(f["geometry"])) for f in land]
        forest = [forest_name(f["properties"]["name"]) for f in land]
        wild_f = [f for f in load(a["id"], "wilderness") if wild_name(f["properties"].get("name"))]
        wilds = [sh.make_valid(sh.geometry.shape(f["geometry"])) for f in wild_f]
        wild = [wild_name(f["properties"]["name"]) for f in wild_f]
        for s in list(st):
            for n, g in zip(forest, forests):
                part = g.intersection(square).intersection(self.states[s]).area * km if g.intersects(square) else 0
                if part > 0:
                    st[s]["forest"].setdefault(n, [0, 0, 0])[0] += part
            for n, g in zip(wild, wilds):
                part = g.intersection(square).intersection(self.states[s]).area * km if g.intersects(square) else 0
                if part > 0.2:
                    st[s]["wild"].setdefault(n, [0, 0])[0] += part
        big = {"hike": collections.Counter(), "motor": {}, "track": {}, "road": {}, "snow": collections.Counter(), "back": collections.Counter()}

        def add(kind, sort):
            fs = load(a["id"], kind)
            own, mid, miles = self.pieces(fs, box)
            state = self.state_of(mid)
            inside, on = self.which(wilds, mid) if kind == "trails" else None, self.which(forests, mid) if kind != "snow_trails" else None
            for k in range(len(own)):
                if state[k] < 0:
                    continue
                q, s, mi = fs[own[k]]["properties"], of(self.names[state[k]]), float(miles[k])
                sort(q, s, mi, wild[inside[k]] if inside is not None and inside[k] >= 0 else None, forest[on[k]] if on is not None and on[k] >= 0 else None)

        agency = {tidy(f["properties"].get("name")) for f in load(a["id"], "trails") if f["properties"].get("src") not in VOLUNTEERS}

        def trail(q, s, mi, w, fo):
            key = "motor" if q.get("motor") else "hike"          # hike: every other trail; the legend says "motor use not confirmed"
            if key == "motor":
                s["motor_use"][q.get("use") or ""] = s["motor_use"].get(q.get("use") or "", 0) + mi
            s[key] += mi
            if w and key == "hike" and w in s["wild"]:
                s["wild"][w][1] += mi
            name = tidy(q.get("name"))
            if name and more and key == "hike" and not NO_TRAIL.search(name) and (name in agency or not STREET.search(name)):
                big["hike"][name] += mi
            if name and more and key == "motor":
                # one line for each limit: parts of a trail with other limits must not hide behind the first
                e = big["motor"].setdefault("|".join((name, q.get("use") or "", q.get("note") or "")), [0])
                e[0] += mi

        def road(q, s, mi, w, fo):
            s["road"] += mi
            s["road_dates"] += mi if q.get("seasonal") else 0
            s["road_street"] += mi if "highway legal" in (q.get("rule") or "") else 0
            if fo in s["forest"]:
                s["forest"][fo][1] += mi
            if more and q.get("seasonal") and q.get("name"):
                e = big["road"].setdefault(f"{q.get('id')}|{tidy(q['name'])}", [0, {}])
                e[0] += mi
                e[1][q.get("season") or ""] = e[1].get(q.get("season") or "", 0) + mi

        def track(q, s, mi, w, fo):
            s["track"] += mi
            s["track_dates"] += mi if q.get("seasonal") else 0
            s["track_kind"][kind_of(q.get("rule"))] = s["track_kind"].get(kind_of(q.get("rule")), 0) + mi
            if fo in s["forest"]:
                s["forest"][fo][2] += mi
            if more and (q.get("name") or q.get("id")):
                e = big["track"].setdefault(tidy(q.get("name") or q["id"]) + "|" + kind_of(q.get("rule")), [0, {}])
                e[0] += mi
                e[1][q.get("season") or ""] = e[1].get(q.get("season") or "", 0) + mi

        def snow(q, s, mi, w, fo):
            s["snow"] += mi
            if more and q.get("name"):
                big["snow"][tidy(q["name"])] += mi

        def plain_road(q, s, mi, w, fo):
            key = q.get("kind") if q.get("kind") in ("main", "closed") else "other"
            s[key] += mi
            name = tidy(q.get("name"))
            if more and key == "other" and re.search(r"[A-Za-z]{4}", name) and not re.search(r"\b(Lane|Ln|Drive|Dr|Street|St|Court|Ct|Avenue|Ave|Way|Circle|Place|Boulevard|Terrace)\b", name):
                big["back"][name] += mi

        add("roads_added", plain_road), add("trails", trail), add("mvum_roads", road), add("mvum_trails", track), add("snow_trails", snow)

        sites = [f for f in load(a["id"], "sites") if box[0] <= f["geometry"]["coordinates"][0] < box[2] and box[1] <= f["geometry"]["coordinates"][1] < box[3]]
        where = self.state_of(np.array([f["geometry"]["coordinates"][:2] for f in sites], float)) if sites else []
        seen, lists = set(), {"camp": {}, "ohv": {}}
        # fuel from the whole square, also for a small place: its towns may lie outside the box
        fuel = [[round(v, 3) for v in f["geometry"]["coordinates"][:2]] for f in load(a["id"], "sites") if f["properties"]["icon"] == "siteFuel"]
        for f, w in zip(sites, where):
            if w < 0:
                continue
            q, s = f["properties"], of(self.names[w])
            name, icon = tidy(q.get("name")), q["icon"]
            osm = "OpenStreetMap" in (q.get("note") or "")
            if icon == "siteCamp":
                x, y = f["geometry"]["coordinates"][:2]
                if osm and math.hypot((x - EVENT[0]) * 0.757, y - EVENT[1]) < 0.06:
                    continue
                if not osm and name.lower() not in PLAIN and (name.lower(), icon) in seen:
                    continue
                s["camp_osm" if osm else "camp"] += 1
            if not name or name.lower() in PLAIN:
                s["plain"][icon] = s["plain"].get(icon, 0) + 1
                continue
            if (name.lower(), icon) in seen:
                continue
            seen.add((name.lower(), icon))
            s["sites"][icon] = s["sites"].get(icon, 0) + 1
            agency = not osm and len(name) < 39      # a name cut short by its own list is not printed
            if icon == "siteCamp" and agency and re.search(r"camp(ground|site|ing)?\b", name, re.I) and "cabin" not in name.lower():
                lists["camp"][name] = [self.names[w], int(bool(q.get("reserve")))]
            if icon == "siteOhv" and len(name) < 39:
                lists["ohv"][name] = self.names[w]
        for kind in ("gates", "mines"):
            pts = [f["geometry"]["coordinates"][:2] for f in load(a["id"], kind) if f["geometry"]["type"] == "Point"]
            pts = [p for p in pts if box[0] <= p[0] < box[2] and box[1] <= p[1] < box[3]]
            for w in self.state_of(np.array(pts, float)) if pts else []:
                if w >= 0:
                    of(self.names[w])[kind] += 1
        lots = load(a["id"], "tax_lots")
        if lots:            # which side of a state line has property lines
            spots = np.array([q for q in (first(f["geometry"]) for f in lots) if box[0] <= q[0] < box[2] and box[1] <= q[1] < box[3]], float).reshape(-1, 2)
            sides = self.state_of(spots).tolist()
            for w in set(sides) - {-1}:
                if sides.count(w) >= (20 if only else 100):      # a few lots that lean over a state line are not that state's own
                    of(self.names[w])["lots"] = 1
        for s in st.values():
            for k, v in s.items():
                if isinstance(v, float):
                    s[k] = round(v, 1)
            s["motor_use"], s["track_kind"] = ({k: round(v, 1) for k, v in sorted(s[n].items())} for n in ("motor_use", "track_kind"))
            s["forest"] = {k: [round(x, 1) for x in v] for k, v in sorted(s["forest"].items()) if v[0] >= 1}
            s["wild"] = {k: [round(x, 1) for x in v] for k, v in sorted(s["wild"].items())}
        out = {"st": {k: st[k] for k in sorted(st)}}
        if more:
            def top(c, n=40, low=0.5):
                rows = [(k, v if isinstance(v, list) else [v]) for k, v in c.items()]
                rows = sorted((r for r in rows if r[1][0] >= low), key=lambda r: (-r[1][0], r[0]))[:n]
                return {k: [round(v[0], 1), *[{d: round(m, 1) for d, m in x.items()} if isinstance(x, dict) else x for x in v[1:]]] for k, v in rows}
            out["more"] = {k: top(v) for k, v in big.items()}
            out["more"].update(camp=dict(sorted(lists["camp"].items())), ohv=dict(sorted(lists["ohv"].items())), fuel=sorted(fuel))
        return out


# Names that say what a site is, not which one it is.
PLAIN = {"campsite", "designated campsite", "designated walk-in campsite", "campground", "campsites", "fuel", "boat ramp", "trailhead", "hot spring", "spring", "ranger station",
         "picnic area", "picnic site", "hospital or clinic", "information", "ohv staging area", "ohv parking", "sno-park", "lookout", "viewpoint", "parking", "boat launch", "marina", "dock"}

EVENT = (-119.2066, 40.7864)       # Black Rock City: for a week a year volunteers map its theme camps, which are no campgrounds


def first(g):
    c = g["coordinates"]
    while isinstance(c[0], list):
        c = c[0]
    return c[:2]


def kind_of(rule):
    """The class of a Forest Service motor trail, in short words."""
    r = rule or ""
    return ("motorcycles only" if "motorcycles" in r else "vehicles 50 inches wide or less" if '50"' in r else
            "all vehicles" if "all vehicles" in r.lower() else "vehicles 62 inches wide or less" if "62 inches" in r else "special rules" if "Special" in r else "class not given")


def write(facts):
    with open(OUT + ".new", "w") as f:
        f.write("{\n" + ",\n".join(f'"{k}":' + json.dumps(v, separators=(",", ":"), ensure_ascii=False) for k, v in sorted(facts.items())) + "\n}\n")
    os.replace(f.name, OUT)


def update(detailed, small=None, everything=False):
    """The facts of every square on the map. detailed: ids of the squares whose names of trails and camps are wanted too.
    small: {name: (squares, box)}, places counted inside their own box; they come back as facts["@name"][square]."""
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        index = json.load(f)
    with open(os.path.join(ROOT, "layers", "sizes.json")) as f:
        sizes = json.load(f)
    old = {}
    if os.path.exists(OUT):
        with open(OUT) as f:
            old = json.load(f)
    facts, count, lost = {}, None, []
    HOMES.update((a["id"], storage.home(a, ROOT)) for a in index)
    here = lambda a: HOMES[a["id"]] and all(os.path.exists(os.path.join(HOMES[a["id"]], k + ".json")) for k in a["files"] if k in KINDS)
    for n, a in enumerate(index):
        if a.get("country"):
            continue                            # the counting knows American records only
        have, now, more = old.get(a["id"]), mark(a, sizes), a["id"] in detailed
        if have and have["mark"] == now and (not more or "more" in have) and not everything:
            facts[a["id"]] = have
            continue
        if not here(a):
            lost.append(a["id"])                # in the storage, not on this computer: the last count stands
            if have:
                facts[a["id"]] = have
            continue
        count = count or Counter()
        facts[a["id"]] = {"mark": now, **count.area(a, more)}
        print(f"{n + 1}/{len(index)} {a['id']}", flush=True)
    by_id = {a["id"]: a for a in index}
    for name, (ids, box) in (small or {}).items():
        key, now = "@" + name, hashlib.md5(json.dumps([box] + [mark(by_id[i], sizes) for i in ids]).encode()).hexdigest()[:10]
        have = old.get(key)
        if have and have["mark"] == now and not everything:
            facts[key] = have
        elif all(here(by_id[i]) for i in ids):
            count = count or Counter()
            facts[key] = {"mark": now, "in": {i: count.area(by_id[i], True, box) for i in ids}}
        elif have:
            facts[key] = have
        else:
            raise SystemExit(f"{name} was never counted, and {', '.join(ids)} are not all on this computer: bring them back into layers/ first")
    with open(os.path.join(ROOT, "data", "state_lines.geojson")) as f:
        lines = {x["properties"]["state"] for x in json.load(f)["features"]}
    if set(old.get("states") or ()) != lines:          # the first run, or a state's outline was added
        count = count or Counter()
        old["states"] = None
        facts["states"] = count.whole()
    else:
        facts["states"] = old["states"]
    if facts != old:
        write(facts)
    if lost:
        never = [a for a in lost if a not in facts]
        print(f"{len(lost)} squares are not on this computer: the last count is used" + (f"; never counted and left out: {', '.join(never)}" if never else ""))
        if [a for a in never if a in detailed] or [a for a in lost if a in detailed and "more" not in facts.get(a, {})]:
            raise SystemExit("a page needs one of them: bring its folder back into layers/ first")
    return index, facts


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import build_state_pages
    update(build_state_pages.wanted(), build_state_pages.small(), "--all" in sys.argv)
