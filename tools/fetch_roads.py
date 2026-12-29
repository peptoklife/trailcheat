#!/usr/bin/env python3
"""Find roads the map lacks, from every public source, and save them as data/roads_more.geojson.

data/roads_added.geojson only holds roads the printed topo left out, so on satellite the rest
would be missing. Sources, most trusted first: Forest Service road database, USGS four-wheel-
drive roads, OpenStreetMap tracks. A piece is added only where nothing is drawn already.

    python3 tools/fetch_roads.py
    AREA=<id> python3 tools/fetch_roads.py --add-blm      for a square that is built: adds only the roads that BLM leaves open and the map lacks (then build_layers.py and
                                                          build_routes.py). Nothing already in the file changes, and only BLM is asked (Idaho and Oregon: its kept answer first). It stops when the square's
                                                          data folder, its built roads_added.json or the saved OpenStreetMap answer is missing, or when the data are not those the map was built from.
"""
import fcntl
import json
import math
import os
import re
import sys

import areas
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import roads

BOX = areas.BOX
FS = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_RoadBasic_01/MapServer/0"
BLM = "https://gis.blm.gov/orarcgis/rest/services/Facility/BLM_OR_GTRN_PUB_Roads/MapServer"   # 3 roads, 4 closed
# BLM Idaho keeps roads and trails in one inventory (ground transportation linear features)
BLM_ID = "https://gis.blm.gov/idarcgis/rest/services/transportation/BLM_ID_Ground_Transportation_Linear_Features_GTLF/MapServer/0"
ID_TRAIL = {"MOTORIZED SINGLE TRACK": "Motorcycle single track", "UTV": "UTV trail", "ATV": "ATV trail",
            "NON-MOTORIZED": "", "NON-MECHANIZED": ""}
USGS = "https://carto.nationalmap.gov/arcgis/rest/services/transportation/MapServer/35"
KX, KY = 111320 * math.cos(math.radians(44.8)), 111132
CELL, STEP, SHORTEST, JOIN, BRIDGE, ON_TOP, STUB = 14, 7, 120, 15, 80, 8, 60      # metres


def get(url, data=None):
    err = None
    for n in range(5):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": "backroad-country-maps/1.0"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            if "error" not in d:
                return d
            err = d["error"]
        except Exception as e:
            err = e
        time.sleep(2 + 2 * n)
    raise SystemExit(f"failed: {err}")


@contextmanager
def one_at_a_time():
    """Several areas may be fetched at once on one computer: only one of them asks OpenStreetMap at a time."""
    path = os.path.expanduser("~/.cache/trailcheat")
    os.makedirs(path, exist_ok=True)
    with open(os.path.join(path, "overpass.lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield                                    # closing the file, or the program ending, lets the next one in


def osm_day():
    """The day of the OpenStreetMap copy overpass() answers from."""
    import datetime
    import osm_local
    if os.environ.get("OSM") == "skip":
        return ""
    if osm_local.ready():
        with open(osm_local.region().replace(".osm.pbf", ".json")) as f:
            return json.load(f)["date"][:10]
    return datetime.date.today().isoformat()


def overpass(query, tries=12):
    """Ask OpenStreetMap's Overpass server, which is often full: wait and ask again, for up to about 20 minutes."""
    if os.environ.get("OSM") == "skip":      # a first build from agency data alone, while Overpass is down: run again without it
        print("OpenStreetMap skipped: this file is not complete")
        return []
    import osm_local
    if osm_local.ready():                    # the state files on this computer hold the same data
        return osm_local.answer(query)
    err = None
    for n in range(tries):
        for host in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
            try:
                req = urllib.request.Request(host, data=urllib.parse.urlencode({"data": query}).encode(),
                                             headers={"User-Agent": "backroad-country-maps/1.0"})
                with one_at_a_time():
                    d = json.load(urllib.request.urlopen(req, timeout=300))
                if "elements" in d and "remark" not in d:        # a remark means the answer was cut short
                    return d["elements"]
                err = d.get("remark")
            except Exception as e:
                err = e
        time.sleep(min(180, 20 + 15 * n))
    raise SystemExit(f"OpenStreetMap did not answer: {err}")


def arcgis(layer, size):
    cells, y = [], BOX[1]
    while y < BOX[3]:
        x = BOX[0]
        while x < BOX[2]:
            cells.append((x, y, min(x + size, BOX[2]), min(y + size, BOX[3])))
            x += size
        y += size

    def one(c):
        out, offset = [], 0
        while True:
            q = dict(where="1=1", geometry=",".join(f"{v:.4f}" for v in c), geometryType="esriGeometryEnvelope",
                     inSR=4326, outSR=4326, spatialRel="esriSpatialRelIntersects", outFields="*",
                     returnGeometry="true", resultOffset=offset, f="geojson")
            d = get(layer + "/query?" + urllib.parse.urlencode(q))
            if not d["features"] and not offset:       # a busy server at times sends nothing, without an error: ask how many there are
                for n in range(4):
                    if not get(layer + "/query?" + urllib.parse.urlencode({**q, "returnCountOnly": "true", "f": "json"})).get("count"):
                        break
                    time.sleep(2 + 3 * n)
                    d = get(layer + "/query?" + urllib.parse.urlencode(q))
                    if d["features"]:
                        break
                else:
                    raise SystemExit(f"{layer} holds data for {c} but sends none")
            out += d["features"]
            offset += len(d["features"])
            if not d["features"] or not (d.get("exceededTransferLimit")
                                         or d.get("properties", {}).get("exceededTransferLimit")):
                return out

    import blm_store
    routes = "blm.gov" in layer and ("GTLF" in layer or "GTRN" in layer)       # BLM's inventory: the trail step and the road step need the same answer
    whole = blm_store.kept(layer, BOX) if routes else None
    if whole is None:
        with ThreadPoolExecutor(4) as pool:
            whole = [f for feats in pool.map(one, cells) for f in feats]
        if routes:
            box = dict(where="1=1", geometry=",".join(f"{v:.4f}" for v in BOX), geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects", f="json")
            count = get(layer + "/query?" + urllib.parse.urlencode({**box, "returnCountOnly": "true"})).get("count")
            ids = get(layer + "/query?" + urllib.parse.urlencode({**box, "returnIdsOnly": "true"})).get("objectIds") or []
            if len(ids) < (count or 0):           # it can count a scrap a few metres outside the square and not list it (10 m of road beside northfork, 28 Dec 2026): found there one by one, or the answer is not whole
                wide = ",".join(f"{v:.4f}" for v in (BOX[0] - 0.005, BOX[1] - 0.005, BOX[2] + 0.005, BOX[3] + 0.005))
                near = sorted(set(get(layer + "/query?" + urllib.parse.urlencode({**box, "geometry": wide, "returnIdsOnly": "true"})).get("objectIds") or []) - set(ids))
                ids = ids + [i for i in near[:300] if get(layer + "/query?" + urllib.parse.urlencode({**box, "where": f"OBJECTID={i}", "returnCountOnly": "true"})).get("count")]
            once = {f["id"]: f for f in whole}
            left = sorted(set(ids) - set(once))              # over the whole square the server also counts some that lie just outside it: asked for one by one, so that nothing is left to doubt
            for k in range(0, len(left), 40):
                once.update((f["id"], f) for f in get(layer + "/query?" + urllib.parse.urlencode(dict(objectIds=",".join(map(str, left[k:k + 40])), outFields="*", outSR=4326, returnGeometry="true", f="geojson")))["features"])
            whole = [once[i] for i in sorted(once)]
            if len(ids) < (count or 0) or set(ids) - set(once):
                raise SystemExit(f"{layer} counts {count} records, lists {len(ids)} and sent {len(once)}")
            blm_store.keep(layer, BOX, count, whole)
    if routes:                      # one line in two records: the stricter one is the last, and stays
        whole.sort(key=lambda f: {"LIMITED": 1, "CLOSED": 2}.get(str(f["properties"].get("PLAN_OHV_ROUTE_DSGNTN") or "").upper(), 0))
    seen = {}
    for f in whole:
        if f.get("geometry"):
            seen[json.dumps(f["geometry"]["coordinates"])] = f
    return list(seen.values())


def idaho_routes():
    """BLM Idaho's inventory, sorted into roads and trails: (is a trail, properties, geometry) for each line.
    A trail is what BLM saw used as single track, ATV or UTV trail or on foot, or planned as a trail.
    name: BLM's route name. use: the kind of motor trail. closed: BLM's plan closes it to motor vehicles.
    note: BLM's own words where a route is limited ("Closed January 15 - July 31").
    What BLM allows comes before what it saw: a limited route that names no vehicle gets no kind (blm_public.only_seen).
    Where BLM saw riders and has decided nothing (some 4,200 records, most of them in the Grand View plan south of Boise, which
    BLM cancelled in April 2024), the trail is no motor trail and says so."""
    import blm_public
    out = []
    for f in arcgis(BLM_ID, 0.14):
        p = f["properties"]
        seen, plan = (p.get("OBSRVE_ROUTE_USE_CLASS") or "").upper(), (p.get("PLAN_ASSET_CLASS") or "").upper()      # some records are in small letters
        allow = (p.get("PLAN_ALLOW_MODE_TRNSPRT") or "").upper()
        trail = seen in ID_TRAIL or (seen == "UNKNOWN" and plan.endswith("TRAIL"))
        name = " ".join((p.get("ROUTE_PRMRY_NM") or "").split())
        name = "" if name.lower() in ("unknown", "unnamed", "none", "n/a", "unknown or not designated") else name.title() if name.isupper() else name
        motor = (seen in ("MOTORIZED SINGLE TRACK", "UTV", "ATV") or
                 (seen == "UNKNOWN" and (p.get("PLAN_MODE_TRNSPRT") or "").upper() == "MOTORIZED")) and \
            not allow.startswith(("NON_MOTO", "EQU", "HIK", "BIKE")) and not (p.get("PLAN_MODE_TRNSPRT") or "").upper().startswith("NON")
        limit = " ".join((p.get("OHV_DSGNTN_LIM_EXPLAIN") or "").split())
        use = ID_TRAIL.get(seen, "") if motor else ""
        if use and allow in blm_public.ALLOWED:
            use = blm_public.narrower(use, blm_public.ALLOWED[allow])
        elif use and blm_public.only_seen(p):
            use, limit = "", limit or blm_public.NOT_SAID
        elif use and allow not in ("", "UNK", "ALL_MOTO_VEH"):          # street-legal vehicles only, and the like: not for every machine seen there
            use, limit = "", limit or ("Street-legal vehicles only" if allow == "STRT_LGL_VEH" else blm_public.NOT_SAID)
        if use == "UTV trail" and p.get("COORD_SRC2") == "TMP - Murphy":
            # BLM's Murphy Subregion Travel Map (2012, still the one its trail pages point to) draws these as ATV trails, "50 inches
            # wide or less. UTV and vehicles wider than 50 inches are prohibited"; its route records say UTV. The stricter one counts.
            use, limit = "ATV trail", ". ".join(x for x in ("Only vehicles 50 inches wide or less", limit) if x)
        if trail and motor and (p.get("PLAN_OHV_ROUTE_DSGNTN") or "UNKNOWN").upper() == "UNKNOWN":
            motor, use, limit = False, "", ". ".join(x for x in (limit, blm_public.NO_DECISION) if x)
        out.append((trail, {"name": name, "use": use, "motor": motor,
                            "closed": (p.get("PLAN_OHV_ROUTE_DSGNTN") or "").upper() == "CLOSED",
                            "note": ("BLM: " + limit[:200]) if limit else ""}, f["geometry"]))
    return out


def shut(t):
    """OpenStreetMap says no motor vehicles, or private."""
    says = t.get("motor_vehicle") or t.get("vehicle") or t.get("access") or ""
    return says in ("no", "private")


def narrow(t):
    """OpenStreetMap says no cars, but ATVs or motorcycles: a narrow trail, not a closed one (Behind the Reef)."""
    return shut(t) and t.get("access") not in ("no", "private") and t.get("motorcycle") != "no" and any(t.get(k) in ("yes", "designated") for k in ("atv", "ohv"))


_beside = None


def next_door(p):
    """Is this point past the square's own edge, in another square of the map?"""
    global _beside
    if BOX[0] - 0.0005 <= p[0] <= BOX[2] + 0.0005 and BOX[1] - 0.0005 <= p[1] <= BOX[3] + 0.0005:
        return False
    if _beside is None:
        with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
            _beside = [a["box"] for a in json.load(f) if a["id"] != areas.AREA]
    return any(w <= p[0] <= e and s <= p[1] <= n for w, s, e, n in _beside)


CLOSED = re.compile(r"closed to (public )?motor vehicles|closed by its travel plan", re.I)


def parts(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]


def dense(line, step=STEP):
    out = []
    for a, b in zip(line, line[1:]):
        n = max(1, int(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    return out + [tuple(line[-1][:2])]


def key(p):
    return int(p[0] * KX // CELL), int(p[1] * KY // CELL)


class Drawn:
    """The lines already on the map. Those that BLM closed are kept apart: a route that BLM leaves open beside a closed one is a road of its own,
    and only where it lies right on the closed line is it the same road, which then stays closed."""
    def __init__(self):
        self.open, self.closed = {}, {}        # grid square -> points of the lines

    def mark(self, line, closed=False):
        for p in dense(line, 3):
            (self.closed if closed else self.open).setdefault(key(p), []).append(p)

    def near(self, there, p):
        x, y = key(p)
        return [q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in there.get((x + i, y + j), ())]

    def reach(self, p, listed=False):
        """How far, in metres, to the nearest line already drawn, and the spot on it. listed: a route BLM leaves open does not run into a closed one."""
        return min(((math.hypot((q[0] - p[0]) * KX, (q[1] - p[1]) * KY), q) for q in self.near(self.open, p) + ([] if listed else self.near(self.closed, p))), default=(1e9, None))

    def far(self, p):
        """No line at all within about 45 m."""
        x, y = key(p)
        return not any((x + i, y + j) in there for there in (self.open, self.closed) for i in range(-3, 4) for j in range(-3, 4))

    def covered(self, p, listed=False):
        x, y = key(p)
        if any((x + i, y + j) in self.open for i in (-1, 0, 1) for j in (-1, 0, 1)):
            return True
        there = self.near(self.closed, p)
        return bool(there) and (not listed or min(math.hypot((q[0] - p[0]) * KX, (q[1] - p[1]) * KY) for q in there) <= ON_TOP)


def loose_ends(out, before):
    """The open BLM pieces among the new ones that end nowhere within STUB metres: from the loose end over any further short pieces to the first line
    or fork, all together shorter than STUB. The photo showed no road at many of them. before: the points of the open lines that were there first."""
    lines = [f["geometry"]["coordinates"] for f in out]
    size = [sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(c, c[1:])) for c in lines]
    points = {}
    for i, c in enumerate(lines):
        if out[i]["properties"]["kind"] != "closed":
            for p in dense(c, 3):
                points.setdefault(key(p), []).append((i, p))

    def touches(p, own):
        x, y = key(p)
        cells = [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]
        near = lambda q: math.hypot((q[0] - p[0]) * KX, (q[1] - p[1]) * KY) <= ON_TOP + 2
        return {n for c in cells for n, q in points.get(c, ()) if n != own and n not in gone and near(q)} | ({-1} if any(near(q) for c in cells for q in before.get(c, ())) else set())

    gone, small = set(), [i for i, f in enumerate(out) if size[i] < STUB and f["properties"]["source"] == "BLM" and f["properties"]["kind"] != "closed"]
    again = True
    while again:                              # a stub that goes can leave the next one loose
        again = False
        for i in small:
            if i in gone:
                continue
            for end in (0, -1):
                if touches(lines[i][end], i):
                    continue
                way, here, far, total = [i], i, lines[i][-1 if end == 0 else 0], size[i]
                while total < STUB:
                    on = touches(far, here) - set(way)
                    if len(on) != 1 or -1 in on:
                        break
                    n = next(iter(on))
                    ends = sorted((lines[n][0], lines[n][-1]), key=lambda e: math.hypot((e[0] - far[0]) * KX, (e[1] - far[1]) * KY))
                    if math.hypot((ends[0][0] - far[0]) * KX, (ends[0][1] - far[1]) * KY) > ON_TOP + 2:
                        break                 # it ends on the middle of that line
                    way.append(n)
                    here, far, total = n, ends[1], total + size[n]
                if total < STUB:
                    gone.update(way)
                    again = True
                break
    return gone


def where_barred(line, barred):
    """The line cut where OpenStreetMap starts or stops calling it closed or private, for stretches of 300 m or more."""
    import utah
    runs = []                                            # [barred?, first, last point]
    for i in range(len(line) - 1):
        shut_here = utah.on(utah.spread(line[i:i + 2]), barred) > 0.5
        if runs and runs[-1][0] == shut_here:
            runs[-1][2] = i + 1
        else:
            runs.append([shut_here, i, i + 1])
    for r in runs:
        if (r[2] - r[1]) * STEP < 300:
            r[0] = None                                  # too short to say: goes with what comes before it
    cut = []
    for r in runs:
        if cut and (r[0] is None or r[0] == cut[-1][0]):
            cut[-1][2] = r[2]
        elif cut and cut[-1][0] is None:
            cut[-1] = [r[0], cut[-1][1], r[2]]
        else:
            cut.append(list(r))
    return [line[a:b + 1] for _, a, b in cut]


def saved(name, what):
    """A file that --add-blm needs. It fetches nothing in its place."""
    if not os.path.exists(name):
        raise SystemExit(f"{areas.AREA}: {what} is missing ({name}): nothing added")
    with open(name) as f:
        return json.load(f)


def saved_ways():
    """The square's OpenStreetMap roads out of the copy that the planner's file was made from (tools/build_routes.py), like overpass() gives them."""
    d = saved(os.path.join(os.environ.get("OSM_CACHE", os.path.expanduser("~/.cache/trailcheat/osm")), areas.AREA + ".json"), "the saved OpenStreetMap answer")
    ways = [{"tags": w["tags"], "geometry": [{"lon": n[0], "lat": n[1]} for n in (d["nodes"].get(str(i)) for i in w["nodes"]) if n]}
            for w in d["ways"].values() if w["tags"].get("highway") in ("track", "unclassified", "service", "residential")]
    if not ways:
        raise SystemExit(f"{areas.AREA}: the saved OpenStreetMap answer holds no roads: nothing added")
    return [w for w in ways if len(w["geometry"]) > 1]


def same_as_built(have):
    """The square's source file must be the one its map was built from: a map that draws roads the files lack was built from a newer one, and those would go."""
    row = next((a for a in saved(os.path.join(areas.ROOT, "layers", "areas.json"), "layers/areas.json") if a["id"] == areas.AREA), {})
    path = os.path.join(areas.ROOT, "layers", areas.AREA, "roads_added.json")
    if row.get("from"):          # a square in the file storage: the version the site uses, not an older copy that this folder may still hold
        path = os.path.join(os.path.expanduser("~/.cache/trailcheat/stored"), row["from"], "roads_added.json")
        if not os.path.exists(path):
            built = get("https://files.trailcheat.com/" + row["from"] + "roads_added.json")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(f"{path}.{os.getpid()}", "w") as f:
                json.dump(built, f, separators=(",", ":"))
            os.replace(f"{path}.{os.getpid()}", path)
    built = saved(path, "the square's built roads_added.json")["features"]
    total = lost = 0
    for f in built:
        if f["properties"].get("src") == "ID":       # only Idaho Parks lists it: tools/idaho_parks.py adds it while the layers are built, so it is in no data folder
            continue
        for line in parts(f["geometry"]):
            pts = dense(line)
            total, lost = total + len(pts), lost + sum(not have.covered(p) for p in pts)
    print(f"{areas.AREA}: {lost * STEP / 1000:.2f} of {total * STEP / 1000:.0f} km of the built map are not in the data folder")
    if not total or lost > 0.002 * total:
        raise SystemExit(f"{areas.AREA}: {lost * STEP / 1000:.1f} of {total * STEP / 1000:.0f} km on the built map are not in the data folder, which is older or another copy: nothing added")


def main(add=False):
    """add: only the roads that BLM leaves open and the square lacks go into its present roads_more.geojson; nothing that is there changes, and no other server is asked."""
    lines = Drawn()
    old = []
    if add:
        old = saved(os.path.join(areas.DATA, "roads_more.geojson"), "the square's data folder with roads_more.geojson")["features"]
        ways = saved_ways()
        for f in old:
            for line in parts(f["geometry"]):
                lines.mark(line, f["properties"]["kind"] == "closed" and f["properties"].get("source") == "BLM" or CLOSED.search(f["properties"].get("note") or ""))

    def join(pts, at, step, listed=False):
        """A new piece was cut where it came close to a line already drawn. Carry it on along its own
        course to where it actually meets that line, so no road stops 20 to 30 metres short of its junction."""
        best, add, walked = (JOIN, None), [], []
        for n in range(1, 8):
            i = at + n * step
            if not 0 <= i < len(pts) or not lines.covered(pts[i], listed):
                break
            walked.append(pts[i])
            d, q = lines.reach(pts[i], listed)
            if d < best[0]:
                best, add = (d, q), walked + [q]
            if d < 2:
                break
        return add

    for f in (roads.roads(more=False) + roads.streets() + roads.mains() + roads.load("mvum_roads")
              + roads.load("mvum_trails") + roads.load("trails")):
        for line in parts(f["geometry"]):
            lines.mark(line, CLOSED.search(f["properties"].get("note") or ""))

    if add:
        same_as_built(lines)

    osm_q = ('[out:json][timeout:180];way["highway"~"^(track|unclassified|service|residential)$"]'
             f"({BOX[1]},{BOX[0]},{BOX[3]},{BOX[2]});out tags geom;")
    fs = []
    for f in [] if add else arcgis(FS, 0.14):
        p = f["properties"]
        # A maintenance level says how a road is kept up, not that the public may drive it.
        level = str(p.get("oper_maint_level") or "")[:1]
        fs.append(("closed" if level == "1" else "unclear" if level == "2" else "other",
                   p.get("id") or "", f["geometry"]))
    # BLM's inventory covers its own roads and many county and forest roads the other two leave out
    blm = [(kind, (f["properties"].get("ROADNUM") or "").strip(), f["geometry"])
           for layer, kind in ((3, "other"), (4, "closed")) for f in arcgis(f"{BLM}/{layer}", 0.14)
           if not (areas.GRIDDED and kind == "other" and f.get("geometry")
                   and all(areas.in_metro(p) for line in parts(f["geometry"]) for p in line))] if areas.OREGON else []      # it holds city streets too
    if areas.IDAHO:
        blm += [("closed" if p["closed"] else "other", "", g, {k: p[k] for k in ("name", "note") if p[k]})
                for trail, p, g in idaho_routes() if not trail]
    if areas.MONTANA:
        import montana
        blm += [("closed" if p["closed"] else "other", "", g, {k: p[k] for k in ("name", "note") if p[k]})
                for trail, p, g in montana.routes() if not trail]
    for state in [s for s in ("UT", "WY", "CA", "CO", "AZ", "NM", "NV") if s in areas.STATES]:
        import blm_public
        blm += blm_public.road_items(state)
    blm.sort(key=lambda item: item[0] != "closed")      # the closed ones first, in every state: where two lines are one road, it is closed
    if add:
        # a road that BLM closed keeps an open one from lying on it, also where the map lacks the closed one
        for kind, _, g, *_ in blm:
            if kind == "closed":
                for line in parts(g):
                    lines.mark(line, True)
    dnr = []
    if areas.WASHINGTON and not add:
        import washington
        dnr = washington.roads()
    game = []
    for roads_of in () if add else areas.east("roads"):          # Pennsylvania's state game lands
        game += roads_of()
    usgs = [("other", "", f["geometry"]) for f in ([] if add else arcgis(USGS, 0.14))]
    riding = not add and areas.east("hatfield")               # West Virginia: which ways are Hatfield-McCoy trails
    ways = ways if add else overpass(osm_q)
    osm = [("track" if e.get("tags", {}).get("highway") == "track" else "other", "",
            {"type": "LineString", "coordinates": [(q["lon"], q["lat"]) for q in e["geometry"]]},
            {"park": "hatfield"} if riding and riding[0](e.get("tags", {}), (e["geometry"][0]["lon"], e["geometry"][0]["lat"])) else
            {"note": "OpenStreetMap: ATVs and motorcycles only, no cars"} if areas.UTAH and narrow(e.get("tags", {})) else {})
           for e in ([] if add else ways)
           # in the Boise metro box, town streets and driveways are left to the base map (areas.METRO)
           if not (areas.GRIDDED and e.get("tags", {}).get("highway") in ("residential", "service")
                   and areas.in_metro((e["geometry"][0]["lon"], e["geometry"][0]["lat"])))]

    free, closed = {}, {}             # Utah: points of the roads BLM lists as open to every motor vehicle, and of those it closed
    for kind, _, g, *more in blm if areas.UTAH else ():
        if kind == "closed" or more and more[0].get("open"):
            for line in parts(g):
                run = [(p[0] * KX, p[1] * KY) for p in dense(line)]
                for (x, y), (u, v) in zip(run, run[1:] + run[-2:-1]):
                    (closed if kind == "closed" else free).setdefault((int(x // 35), int(y // 35)), []).append((x, y, math.atan2(v - y, u - x)))

    def beside(line):
        """Is this line only another drawing of BLM's open road? Nine of ten points stay within 35 m of a road that runs the same way (25 degrees),
        both ends lie within 25 m of it, and the stretch of BLM's road beside it is about as long. A road of its own next to an open one is not."""
        pts, met = [(p[0] * KX, p[1] * KY) for p in line], []
        for k, (x, y) in enumerate(pts):
            i, j = int(x // 35), int(y // 35)
            if any((i + m, j + n) in closed for m in (-1, 0, 1) for n in (-1, 0, 1)):
                return False                          # a closed route is near: nothing is taken over
            (ax, ay), (bx, by) = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]
            way, best = math.atan2(by - ay, bx - ax), (1e9, None)
            for m in (-1, 0, 1):
                for n in (-1, 0, 1):
                    for a, b, h in free.get((i + m, j + n), ()):
                        turn = abs((way - h + math.pi / 2) % math.pi - math.pi / 2)
                        if turn <= math.radians(25):
                            best = min(best, (math.hypot(x - a, y - b), (a, b)))
            met.append(best)
        near = [q for d, q in met if d <= 35]
        if len(near) < 0.9 * len(met) or met[0][0] > 25 or met[-1][0] > 25:
            return False
        if any(math.dist(a, b) > 25 for a, b in zip(near, near[1:])):
            return False                              # BLM's road has a gap there
        own, its = sum(math.dist(a, b) for a, b in zip(pts, pts[1:])), sum(math.dist(a, b) for a, b in zip(near, near[1:]))
        return 0.75 * own <= its <= 1.33 * own

    listed = ground = None
    import utah
    barred = {s for e in ways if shut(e.get("tags", {})) for s in utah.spread([(q["lon"], q["lat"]) for q in e["geometry"]])}
    if areas.UTAH and not add:       # off: BLM allows motor vehicles only on the routes it lists there, and this one is not listed
        listed, ground = utah.only_listed_routes()
    # BLM cuts its routes into short records: where each of them runs, so that a short one that joins on to another is kept
    pieces = {}
    for n, line in enumerate(line for _, _, g, *_ in blm for line in parts(g)):
        for q in dense(line, 3):
            pieces.setdefault(key(q), []).append((n, q))

    def joined(p, own):
        """Does another record of BLM's, or a line on the map, pass this end?"""
        return lines.reach(p)[0] <= JOIN or any(n != own and math.hypot((q[0] - p[0]) * KX, (q[1] - p[1]) * KY) <= ON_TOP for n, q in lines.near(pieces, p))

    def apart(a, b):
        return math.hypot((a[0] - b[0]) * KX, (a[1] - b[1]) * KY)

    def short_one(pts, own, listed):
        """A record too short for the rule below: a part of a route when it joins on to another line and six tenths of it have no line beside them.
        A line that only meets it at one of its ends is not beside it."""
        ends = (pts[0], pts[-1])
        meets = joined(ends[0], own) + joined(ends[1], own)
        long = sum(math.hypot((b[0] - a[0]) * KX, (b[1] - a[1]) * KY) for a, b in zip(pts, pts[1:]))
        if not meets or long < CELL or meets == 1 and long < 28:      # a stub of a few metres would only cut the longer line beside it in two
            return False
        def alone(p):
            if not lines.covered(p, listed):
                return True
            d, q = lines.reach(p)
            if q is None:
                return False
            # a line that goes on from an end, or crosses there, touches that end and is about as far from p as the end is; one that runs along the record does not
            return (min(math.hypot((q[0] - e[0]) * KX, (q[1] - e[1]) * KY) for e in ends) <= ON_TOP
                    and d >= 0.75 * min(math.hypot((p[0] - e[0]) * KX, (p[1] - e[1]) * KY) for e in ends))
        inner = pts[1:-1] or [((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)]
        if listed and sum(1 for p in inner if min(apart(p, e) for e in ends) > ON_TOP + 2 and any(apart(p, q) <= ON_TOP for q in lines.near(lines.closed, p))) > 0.3 * len(inner):
            return False                      # it runs along a closed road for a part: below, only what lies clear of that one can stay
        return sum(map(alone, inner)) >= 0.6 * len(inner)

    out, there = [], {tuple(map(tuple, line)) for f in old for line in parts(f["geometry"])}
    last, before = -1, {k: list(v) for k, v in lines.open.items()}
    for source, items in ([("BLM", blm)] * 5 if add else
                          (("Forest Service", fs), ("BLM", blm), ("Washington DNR", dnr), ("Pennsylvania Game Commission", game), ("USGS", usgs), ("OpenStreetMap", osm))):
        if len(out) == last:
            break                             # add: a line drawn late can be what an earlier short record joins on to, so BLM's list is gone through until nothing is added
        last = len(out) if add else -1
        miles, short, own = 0, source == "BLM", -1
        for kind, rid, g, *more in items:
            open_too = source == "BLM" and kind != "closed"         # BLM leaves this one open: a closed line close beside it does not take its place
            for line in parts(g):
                own += 1
                if add and kind == "closed":
                    continue
                xs, ys = [c[0] for c in line], [c[1] for c in line]
                if areas.GRIDDED and (max(xs) < BOX[0] - 0.02 or min(xs) > BOX[2] + 0.02 or max(ys) < BOX[1] - 0.02 or min(ys) > BOX[3] + 0.02):
                    continue          # one Forest Service record can hold pieces far apart (one here had a piece in Virginia)
                run, runs, new, drawn, pts = [], [], [], [], dense(line)
                # BLM cuts its routes into short records, and leaving those out made holes in routes that it lists from end to end
                if short and len(pts) * STEP < SHORTEST + 60 and short_one(pts, own, open_too):
                    new.append(pts)
                for i, p in enumerate([] if new else pts + [None]):
                    # past the square's edge the next square draws the road, with what its agency says about it
                    if p is not None and not lines.covered(p, open_too) and not (areas.UTAH and source in ("USGS", "OpenStreetMap") and next_door(p)):
                        run.append(i)
                    elif run:
                        runs.append(run)
                        run = []
                # A road that only passes the end of a side road is "covered" there for a few steps.
                # That stretch is still this road: keep it, unless it lies right on a line already drawn.
                # Only between two pieces long enough to be kept anyway, so that a copy of a road already
                # drawn, running a few metres beside it, is not stitched together into a second line.
                whole = []
                for r in runs:
                    gap = range(whole[-1][-1] + 1, r[0]) if whole else ()
                    if (whole and min(len(whole[-1]), len(r)) * STEP >= SHORTEST and len(gap) * STEP <= BRIDGE
                            and max(lines.reach(pts[k])[0] for k in gap) > ON_TOP):
                        whole[-1] += list(gap) + r
                    else:
                        whole.append(list(r))
                for r in whole:
                    if len(r) * STEP >= SHORTEST or short and len(r) * STEP >= 28 and (kind == "closed" or len(r) >= 0.6 * len(pts)) and (
                            areas.UTAH or len(r) < len(pts) or joined(pts[r[0]], own) or joined(pts[r[-1]], own)) or (      # in Utah a record that stands alone stays too, as before
                            short and len(r) < len(pts) and len(r) * STEP >= 56 and any(lines.far(pts[k]) for k in r)):      # a bend, a loop or a spur that leaves the other line: not a second drawing of it
                        new.append(join(pts, r[0], -1, open_too)[::-1] + [pts[k] for k in r] + join(pts, r[-1], 1, open_too))
                if source == "BLM" and kind != "closed" and barred:
                    new = [part for r in new for part in where_barred(r, barred)]
                for r in new:
                    miles += len(r) * STEP / 1609
                    keep = list(r) if source == "BLM" and len(r) < 12 else r[::3] + ([r[-1]] if (len(r) - 1) % 3 else [])      # a short bend keeps its shape
                    here = tuple((round(x, 5), round(y, 5)) for x, y in keep)
                    if add and (here in there or here[::-1] in there):
                        continue
                    there.add(here)
                    drawn.append(here)
                    off = listed is not None and (kind == "track" or source == "USGS") and utah.unlisted(keep, listed, ground)
                    p = {"kind": "unclear" if off else "other" if kind == "track" else kind, "id": rid, "source": source, **(more[0] if more else {})}
                    if off:
                        p["off"] = True
                    elif free and source in ("USGS", "OpenStreetMap") and p["kind"] == "other" and not p.get("note") and len(r) * STEP < 500 and beside(keep):
                        p["beside"] = True       # tools/trail_names.py, whole(): on a well-known route BLM's answer holds for this drawing of it too
                    if source in ("BLM", "OpenStreetMap") and kind != "closed" and "no cars" not in p.get("note", "") and utah.on(utah.spread(keep), barred) > 0.7:
                        p["differs"] = True      # BLM's list and OpenStreetMap do not agree: never shown as listed open
                        p["kind"] = "unclear"
                        p.pop("open", None)
                    out.append({"type": "Feature", "properties": p,
                                "geometry": {"type": "LineString",
                                             "coordinates": [[round(x, 5), round(y, 5)] for x, y in keep]}})
                for r in drawn if add else new:          # as the file holds them: the next run sees the same lines
                    lines.mark(r, source == "BLM" and kind == "closed")
        print(f"{source}: {len(items)} checked, {miles:.0f} miles the map lacked")
    if add or not areas.UTAH:                 # a whole fetch in Utah keeps the stubs its map has always had
        gone = loose_ends(out, before)
        out = [f for i, f in enumerate(out) if i not in gone]
        print(f"{len(gone)} BLM pieces that end nowhere within {STUB} m left out")
    path = os.path.join(areas.DATA, "roads_more.geojson")
    if add:
        print(f"{areas.AREA}: {len(out)} pieces added to {len(old)}")
        if not out:
            return
    with open(path + ".new", "w") as f:
        json.dump({"type": "FeatureCollection", "features": old + out}, f, separators=(",", ":"))
    os.replace(path + ".new", path)
    print(len(old) + len(out), "pieces,", f"{os.path.getsize(path) / 1e6:.2f} MB")
    if not add:
        areas.fetched("roads", osm_day())


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--add-blm"]):
        raise SystemExit("AREA=<id> python3 tools/fetch_roads.py [--add-blm]")
    main(add=len(sys.argv) > 1)
