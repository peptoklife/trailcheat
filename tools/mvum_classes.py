#!/usr/bin/env python3
"""Add the vehicle classes the Forest Service's record states for jeeps to map areas that are already built, without building them again.

    python3 tools/mvum_classes.py --fetch              ask the service for the records that need it (about 8,000 of 189,000), once
    python3 tools/mvum_classes.py                      say what would change in every area
    python3 tools/mvum_classes.py --write [area ...]   change the files

fetch_mvum.classes() says which class is which. Areas made after 27 Dec 2026 have them from the start: this is for the older ones, and may be run
again at any time (what an area has is only replaced by what a record says, never taken away). Only the words of a route change, never a line: each file is compared before it is written.

What Idaho Parks' list took away stays away (tools/idaho_parks.py): a route that carries its words keeps the classes it has, and no road of the
planner loses a limit (tools/test_classes.py). Only a rebuild of the area may change those.

A route of ours is found again among the service's records by its number, its route type, its dates and its place: at least 70 percent of
it must lie on the record's line. One that fits none keeps what it has.

Areas in the storage (tools/storage.py) get a new version: all their files go to workshop/storage-vehicle-classes/, to be uploaded with
tools/upload_files.py before layers/areas.json is published. Files that are not on this computer come from the storage.
"""
import argparse
import base64
import collections
import filecmp
import gzip
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import arkansas
import build_layers
import build_routes
import check_built
import fetch_mvum
import pack_layers
import storage

CACHE = os.path.expanduser("~/.cache/trailcheat/mvum_classes.json")
KEPT = os.path.expanduser("~/.cache/trailcheat/stored")
STAGE = os.path.join(storage.ROOT, "workshop", "storage-vehicle-classes")
NAMES = {"mvum_roads": 1, "mvum_trails": 2}
OWN = ("jeep", "wide", "undated")
NEAR, SHARE, CELL = 15, 0.7, 200           # metres, share of the line, metres
CLASSES = ("passengervehicle", "highclearancevehicle", "atv", "motorcycle")


# ---- The service's records
def ask(layer, **k):
    data = urllib.parse.urlencode({"f": "json", **k}).encode()
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{fetch_mvum.MVUM}{layer}/query", data=data, headers={"User-Agent": "trailcheat-tools"}), timeout=120) as r:
                d = json.load(r)
            if "error" in d:
                raise ValueError(d["error"])
            time.sleep(0.7)
            return d
        except (OSError, ValueError) as e:
            wrong = e
            time.sleep(5 * (i + 1))
    raise SystemExit(f"the service does not answer: {wrong}")


def fetch():
    """Every record whose classes say more than "car" does, or name a class without dates we can read. The rest needs nothing."""
    none, got = (lambda f: f"({f} IS NULL OR {f}<='  ')"), (lambda f: f"{f}>'  '")
    car, high, wide = "passengervehicle_datesopen", "highclearancevehicle_datesopen", "fourwd_gt50_datesopen"
    wheres = [f"{none(car)} AND ({got(high)} OR {got(wide)})", f"{got(car)} AND {got(high)} AND {car}<>{high}", f"{got(car)} AND {none(high)}", f"{got(wide)} AND {none('atv_datesopen')}"]
    fields = "id,name,bmp,emp,symbol,mvum_symbol_name,forestname,fourwd_gt50inches,fourwd_gt50_datesopen," + ",".join(f"{c},{c}_datesopen" for c in CLASSES)
    out = {}
    for layer in (1, 2):
        extra = []
        for c in CLASSES:                 # dates nobody can read, found by reading each different text once
            extra.append(f"{got(c)} AND {none(c + '_datesopen')}")
            rows = ask(layer, where=got(c + "_datesopen"), groupByFieldsForStatistics=c + "_datesopen",
                       outStatistics=json.dumps([{"statisticType": "count", "onStatisticField": "objectid", "outStatisticFieldName": "n"}]))["features"]
            texts = {v for r in rows for k, v in r["attributes"].items() if k.lower() == c + "_datesopen" and not fetch_mvum.dates(v)}
            if texts:
                extra.append(f"{c}_datesopen IN (" + ",".join("'" + t.replace("'", "''") + "'" for t in sorted(texts)) + ")")
        ids = set()
        for w in wheres + extra:
            count, found = ask(layer, where=w, returnCountOnly="true")["count"], ask(layer, where=w, returnIdsOnly="true").get("objectIds") or []
            if count != len(found):
                raise SystemExit(f"layer {layer}: {len(found)} records, but the service counts {count}")
            ids |= set(found)
        ids, feats = sorted(ids), []
        for i in range(0, len(ids), 250):
            feats += ask(layer, objectIds=",".join(map(str, ids[i:i + 250])), outFields=fields, outSR=4326, geometryPrecision=5, maxAllowableOffset=0.00005, f="geojson")["features"]
        if len(feats) != len(ids):
            raise SystemExit(f"layer {layer}: {len(feats)} records came for {len(ids)}")
        print(f"layer {layer}: {len(feats)} records", flush=True)
        out[str(layer)] = feats
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    with open(CACHE, "w") as f:
        json.dump({"day": time.strftime("%Y-%m-%d"), **out}, f)


# ---- Finding a route of ours among them
def key(p):
    return tuple(str(p.get(k) or "").strip() for k in ("id", "symbol", "car", "motorcycle", "atv"))


class Lines:
    """The service's lines on a grid, in metres."""
    def __init__(self, feats):
        self.at = collections.defaultdict(lambda: collections.defaultdict(list))         # key of the record -> cell -> pieces
        self.says = []
        for f in feats:
            f = {**f, "properties": fetch_mvum.later(f["properties"])}
            says, g = fetch_mvum.classes(f["properties"]), f.get("geometry")
            if re.match(r"WP\d", f["properties"].get("id") or ""):          # Wolf Pen Gap: its dates were made one, so they are here too
                says = arkansas.wolf_pen({"id": f["properties"]["id"], "name": "", **says})
            if not g:
                continue
            own = {k: says[k] for k in OWN if k in says}
            if not own:                   # nothing to add, but it may be the better fit
                own = {}
            i = len(self.says)
            self.says.append(own)
            cells = self.at[key({**f["properties"], **says})]
            for line in build_routes.lines(g):
                pts = [flat(q) for q in line]
                for a, b in zip(pts, pts[1:]):
                    n = max(1, int(math.dist(a, b) / (CELL / 2)))
                    for c in {cell((a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n)) for t in range(n + 1)}:
                        cells[c].append((a, b, i))

    def find(self, k, g):
        """What the record on this line says, None when none lies there, "?" when two that fit equally well differ."""
        cells = self.at.get(k)
        if not cells:
            return None
        hits, n = collections.defaultdict(lambda: [0, 0.0]), 0
        for x, y in points(g):
            n += 1
            cx, cy = cell((x, y))
            here = {}
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for (ax, ay), (bx, by), r in cells.get((cx + i, cy + j), ()):
                        vx, vy = bx - ax, by - ay
                        t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                        off = math.hypot(ax + t * vx - x, ay + t * vy - y)
                        if off <= NEAR and off < here.get(r, 1e9):
                            here[r] = off
            for r, off in here.items():
                hits[r][0] += 1
                hits[r][1] += off
        good = sorted(((-c / n, off / c, r) for r, (c, off) in hits.items() if c >= SHARE * n))
        if not good:
            return None
        best = [r for share, off, r in good if share <= good[0][0] + 0.02 and off <= good[0][1] + 5]
        return self.says[best[0]] if all(self.says[r] == self.says[best[0]] for r in best) else "?"


def flat(q):
    """Metres, with one width for a degree of longitude everywhere (that of 40 N): up to a seventh off sideways, which is enough here."""
    return q[0] * 85276, q[1] * 111132


def cell(p):
    return int(p[0] // CELL), int(p[1] // CELL)


def points(g):
    """Places along a line, 25 m apart, or 200 of them on a long one."""
    parts = [[flat(q) for q in line] for line in build_routes.lines(g)]
    total = sum(math.dist(a, b) for line in parts for a, b in zip(line, line[1:]))
    step = max(25, total / 200)
    for line in parts:
        left = min(step, total) / 2
        for a, b in zip(line, line[1:]):
            d = math.dist(a, b)
            while left < d:
                yield a[0] + (b[0] - a[0]) * left / d, a[1] + (b[1] - a[1]) * left / d
                left += step
            left -= d


# ---- Changing the files
def dressed(p, says, seasons=True):
    """The same properties with these classes, in the order build_layers.py writes them."""
    p = {k: v for k, v in p.items() if k not in OWN + (("season", "seasonal") if seasons else ())}
    out = {}
    for k, v in p.items():
        if k == "park":
            out.update(says)
        out[k] = v
    if "park" not in p:
        out.update(says)
    if seasons:
        out["seasonal"] = build_layers.seasonal(out)
        if out["seasonal"]:
            out["season"] = build_layers.season_text(out)
    return out


def text(d, like):
    """JSON as the file had it."""
    tight = '": ' not in like[:300]
    return json.dumps(d, separators=(",", ":") if tight else None, ensure_ascii="\\u" in like or like.isascii())


def layer(raw, found, tally):
    d = json.loads(raw)
    if text(d, raw) != raw.rstrip("\n"):
        tally["files written in another style"] += 1
    for f in d["features"]:
        p = f["properties"]
        says = None if "more than one record" in (p.get("differ") or "") else found.find(key(p), f["geometry"])      # settled at the fetch (against() in fetch_mvum.py)
        if says == "?":
            tally["two records, not the same"] += 1
        if limited(p):                      # Idaho Parks' dates were laid over the record's: the record alone would bring back what they took away
            tally["kept as Idaho Parks limits it"] += 1
            says = None
        if says in (None, "?"):             # no such record among those asked for: what an area already has, stays
            says = {k: p[k] for k in OWN if k in p}
        f["properties"] = dressed(p, says, "seasonal" in p)
        tally["routes"] += 1
        for k in says:
            tally[k] += 1
        tally["changed"] += f["properties"] != p
    return d


def limited(p):
    """Has tools/idaho_parks.py put its words on this route of the Forest Service?"""
    return bool(p.get("state") or p.get("doubt") or "Idaho Parks" in (p.get("differ") or ""))


def split(d, feats):
    """The planner's file: each record gets the classes of the routes it was made from. Where one record stands for routes that now differ, it
    becomes several, and each road takes the one whose line it lies on. Nothing else in the packed numbers changes."""
    mine = collections.defaultdict(list)
    for kind, f in feats:
        new = build_routes.mvum_record(kind, f["properties"]) if kind in ("R", "T") else build_routes.blm_record(kind, f["properties"])
        if not new:
            continue
        mine[json.dumps(bare(new))].append((new, f["geometry"]))
    recs, first, choose, places = [], {}, {}, {}

    def put(row):
        """Where this record stands in the new list, each of them once."""
        k = json.dumps(row)
        if k not in places:
            places[k] = len(recs)
            recs.append(row)
        return places[k]

    for i, r in enumerate(d["recs"]):
        if r[0] not in ("R", "T", "B"):
            first[i] = len(recs)
            recs.append(r)
            continue
        if len(r) > 11:                                       # another agency's closure on the same track (Records.match): it stays with the record
            found = {json.dumps(new): new for new, _ in mine.get(json.dumps(bare(r[:11])), ()) if limits(new) >= limits(r)}
            new = next(iter(found.values())) if len(found) == 1 else None
            first[i] = put(new + [""] * (11 - len(new)) + r[11:] if new else r)
            continue
        same = json.dumps(bare(r))
        rows = {json.dumps(new): new for new, _ in mine.get(same, ()) if limits(new) >= limits(r)} or {"": r}       # never one that says less than Idaho Parks does
        first[i] = put(next(iter(rows.values())))
        if len(rows) > 1:
            choose[i] = {k: (put(row), [g for new, g in mine[same] if json.dumps(new) == k]) for k, row in rows.items()}
    old, new = base64.b64decode(d["edges"]), bytearray()
    if first == {i: i for i in first} and not choose:
        return {**d, "recs": recs}, 0
    moved = False
    nodes, at, x, y = [], [0], round(d["box"][0] * build_routes.ROUND), round(d["box"][1] * build_routes.ROUND)
    raw = base64.b64decode(d["nodes"])
    for _ in range(d["count"][0]):
        x, y = x + signed(raw, at), y + signed(raw, at)
        nodes.append((x, y))
    at, last = [0], 0
    for _ in range(d["count"][1]):
        begin = at[0]
        last += number(old, at)
        far = last + signed(old, at)
        number(old, at), number(old, at)
        middle = at[0]
        rec = number(old, at)
        after = at[0]
        at[0] += 1                                       # flags
        number(old, at)                                  # length
        x, y = nodes[last]
        pts = [(x, y)]
        for _ in range(number(old, at)):
            x, y = x + signed(old, at), y + signed(old, at)
            pts.append((x, y))
        pts.append(nodes[far])
        if rec:
            i = rec - 1
            to = first[i]
            if i in choose:
                road = {"type": "LineString", "coordinates": [[a / build_routes.ROUND, b / build_routes.ROUND] for a, b in pts]}
                far = [(away(road, lines), to) for to, lines in choose[i].values()]
                near = [c for c in far if c[0] <= min(far)[0] + 5]
                to = min([c for c in near if shuts(recs[c[1]])] or near)[1]           # as near as makes no difference: the one Idaho Parks shuts
            moved |= recs[to] != d["recs"][i]
            rec = to + 1
        new += old[begin:middle]
        build_routes.number(new, rec)
        new += old[after:at[0]]
    if at[0] != len(old):
        raise SystemExit("the roads of the planner were not read to the end")
    if not moved:                          # every road says what it said: no new version for a list in another order
        return d, 0
    return {**d, "recs": recs, "edges": base64.b64encode(new).decode()}, len({json.dumps(bare(d["recs"][i])) for i in choose})


def bare(rec):
    """A record without the three classes and without what Idaho Parks' record shuts out."""
    if rec[0] == "B":
        return rec[:4] + (["land"] if "land" in rec[4:] else [])          # not one of the classes: it says whose land it is
    also, rec = rec[11:], list(rec[:7])
    while len(rec) > 6 and not rec[-1]:
        rec.pop()
    return rec + (["also"] + also if also else [])


def limits(rec):
    """What Idaho Parks' words shut out in a record: letters of vehicles (bars() in build_routes.py), and "parks", where a blank is a "no"."""
    if rec[0] == "B":
        return {c for w in rec[4:] if w != "land" for c in w}
    return set(rec[10] if len(rec) > 10 else "") | ({"parks"} if len(rec) > 9 and "parks" in rec[9] else set())


def shuts(rec):
    return any(w != "land" for w in rec[4:]) if rec[0] == "B" else bool(rec[10:11] and rec[10])


def away(road, lines):
    """How far a road lies from these lines, on average."""
    segs = [(flat(a), flat(b)) for g in lines for line in build_routes.lines(g) for a, b in zip(line, line[1:])]
    total = n = 0
    for x, y in points(road):
        n += 1
        best = 1e9
        for (ax, ay), (bx, by) in segs:
            vx, vy = bx - ax, by - ay
            t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
            best = min(best, math.hypot(ax + t * vx - x, ay + t * vy - y))
        total += min(best, 200)
    return total / max(1, n)


def number(b, at):
    v, k = 0, 0
    while True:
        c = b[at[0]]
        at[0] += 1
        v |= (c & 127) << k
        k += 7
        if c < 128:
            return v


def signed(b, at):
    v = number(b, at)
    return -(v + 1) // 2 if v % 2 else v // 2


def folder(a):
    """Where an area's files are on this computer. A version that is not here any more (another session made a newer one) comes from the storage."""
    if not a.get("from"):
        return os.path.join(storage.ROOT, "layers", a["id"])
    for at in (storage.STAGE, STAGE):
        if os.path.isdir(os.path.join(at, a["from"])):
            return os.path.join(at, a["from"])
    to = os.path.join(KEPT, a["from"])
    names = storage.layer_names(a)
    for n in names:
        path = os.path.join(to, n)
        if not os.path.exists(path):
            os.makedirs(to, exist_ok=True)
            with urllib.request.urlopen(urllib.request.Request(storage.address() + a["from"] + n, headers={"Accept-Encoding": "gzip", "User-Agent": "trailcheat-tools"}), timeout=120) as r:
                body = r.read()
                body = gzip.decompress(body) if r.headers.get("Content-Encoding") == "gzip" else body
            json.loads(body)
            with open(path, "wb") as f:
                f.write(body)
    if storage.version(to, names) != a["from"].split("/")[2]:
        raise SystemExit(f"{a['id']}: the files that came are not version {a['from']}")
    return to


def packs(a, at, names):
    """The packed copies (tools/pack_layers.py) of the files just written, where the area has one."""
    for n in names:
        if n not in a.get("packed", []):
            continue
        with open(os.path.join(at, n + ".json"), "rb") as f:
            raw = f.read()
        source, who, digest = json.loads(raw), a["id"] + "/" + n, hashlib.sha256(raw).hexdigest()
        data = pack_layers.encode(source, who, digest)
        pack_layers.verify(data, source, who, digest)
        with open(os.path.join(at, n + ".pack.json"), "wb") as f:
            f.write(data)
        a["packHashes"][n] = digest


def in_layers(a, here, new, was, mended):
    """The working copy of a stored area, layers/<id>/, must say it too: stored again as it was, it would take the classes away (28 Dec 2026).
    A copy that is not the stored one is left alone, and tools/storage.py will not take it before it is built again."""
    folder = os.path.join(storage.ROOT, "layers", a["id"])
    names = [n + ".json" for n in (*NAMES, "routes") if n in a["files"]]
    if not os.path.isdir(folder):
        return
    if any(not os.path.exists(os.path.join(folder, n)) or not filecmp.cmp(os.path.join(folder, n), os.path.join(here, n), False) for n in names):
        print(f"{a['id']}: layers/{a['id']}/ is not the copy in the storage. Left alone: build it again before you store it")
        return
    for n, t in new.items():
        with open(os.path.join(folder, n + ".json"), "w", encoding="utf-8") as f:
            f.write(t)
    packs(a, folder, new)
    check_built.follow(a["id"], was, mended)


def git(*words, **k):
    return subprocess.run(["git", "-C", storage.ROOT, *words], capture_output=True, **k)


def sources(area, name, found):
    """Change data/<area>/<name>.geojson. In a copy of the repository without the data folders it is changed in git's own list of files."""
    path = "/".join(["data"] + ([] if area == "granite" else [area]) + [name + ".geojson"])
    full = os.path.join(storage.ROOT, path)
    here = os.path.exists(full)
    if here:
        with open(full, encoding="utf-8") as f:
            raw = f.read()
    else:
        r = git("show", ":" + path)
        if r.returncode:
            return 0                       # this area's sources are not in the repository
        raw = r.stdout.decode()
    d = layer(raw, found, collections.Counter())
    if d == json.loads(raw):
        return 0
    new = text(d, raw) + ("\n" if raw.endswith("\n") else "")
    if here:
        with open(full, "w", encoding="utf-8") as f:
            f.write(new)
        return 1
    blob = git("hash-object", "-w", "--stdin", input=new.encode(), check=True).stdout.decode().strip()
    git("update-index", "--cacheinfo", f"100644,{blob},{path}", check=True)
    git("update-index", "--skip-worktree", path, check=True)
    return 1


def main():
    ask_for = argparse.ArgumentParser()
    ask_for.add_argument("--fetch", action="store_true")
    ask_for.add_argument("--write", action="store_true")
    ask_for.add_argument("areas", nargs="*")
    o = ask_for.parse_args()
    if o.fetch:
        return fetch()
    with open(CACHE) as f:
        source = json.load(f)
    found = {n: Lines(source[str(i)]) for n, i in NAMES.items()}
    index = json.loads(storage.read("layers", "areas.json"))
    total, moved, touched = collections.Counter(), [], []
    for a in index:
        names = [n for n in NAMES if n in a["files"]]
        if not names and "routes" not in a["files"] or o.areas and a["id"] not in o.areas:
            continue
        here, new, tally, feats = folder(a), {}, collections.Counter(), []
        for n in names:
            with open(os.path.join(here, n + ".json"), encoding="utf-8") as f:
                raw = f.read()
            d = layer(raw, found[n], tally)
            before = json.loads(raw)
            if [f["geometry"] for f in d["features"]] != [f["geometry"] for f in before["features"]]:
                raise SystemExit("a line changed")
            feats += [("R" if n == "mvum_roads" else "T", f) for f in d["features"]]
            if d != before:
                new[n] = text(d, raw)
        if "routes" in a["files"]:
            with open(os.path.join(here, "routes.json"), encoding="utf-8") as f:
                raw = f.read()
            build_routes.areas.COLORADO = "CO" in (a.get("states") or ())       # names as the map shows them there
            before = json.loads(raw)
            for n in ("trails", "roads_added"):          # BLM's lines that Idaho Parks has words on: build_routes.bars()
                if n in a["files"] and any(r[0] == "B" for r in before["recs"]):
                    with open(os.path.join(here, n + ".json"), encoding="utf-8") as f:
                        feats += [(n, f) for f in json.load(f)["features"]]
            d, several = split(before, feats)
            tally["planner records split"] += several
            if d != before:
                new["routes"] = text(d, raw)
        if o.write:                                      # what the area is built from must say it too, or the next build loses it
            was = check_built.sums(a["id"])
            mended = [n + ".geojson" for n in names if sources(a["id"], n, found[n])]
            tally["source files changed"] += len(mended)
        total += tally
        if not new:
            if o.write and a.get("from"):
                in_layers(a, here, new, was, mended)
            continue
        touched.append(a["id"])
        print(a["id"], dict(tally), "->", " ".join(new), flush=True)
        if o.write and not a.get("from"):
            for n, t in new.items():
                with open(os.path.join(here, n + ".json"), "w", encoding="utf-8") as f:
                    f.write(t)
            packs(a, here, new)
            check_built.follow(a["id"], was, mended)
        elif o.write:
            os.makedirs(STAGE, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=STAGE) as tmp:
                files = storage.layer_names(a)
                for n in files:
                    if subprocess.run(["cp", "-c", os.path.join(here, n), tmp], stderr=subprocess.DEVNULL).returncode:
                        subprocess.run(["cp", os.path.join(here, n), tmp], check=True)
                for n, t in new.items():
                    os.remove(os.path.join(tmp, n + ".json"))
                    if n in a.get("packed", []):
                        os.remove(os.path.join(tmp, n + ".pack.json"))
                    with open(os.path.join(tmp, n + ".json"), "w", encoding="utf-8") as f:
                        f.write(t)
                packs(a, tmp, new)
                pack_layers.check_area(a, Path(tmp))
                keep, storage.STAGE = storage.STAGE, STAGE
                a["from"] = storage.stage(tmp, files, "layers", a["id"])
                storage.STAGE = keep
            in_layers(a, here, new, was, mended)
            moved.append(a["from"])
    if o.write and touched:
        storage.write(json.dumps(index, separators=(",", ":"), ensure_ascii=False), "layers", "areas.json")
    if o.write:                                          # how much an area takes when it is saved for offline
        table = json.loads(storage.read("layers", "sizes.json"))
        for a in index:                                  # every stored area that is on this computer, also one another change left out of the list
            at = next((d for d in (os.path.join(x, a["from"]) for x in (STAGE, storage.STAGE)) if os.path.isdir(d)), None) if a.get("from") else None
            if at:
                table["areas"][a["id"]] = [os.path.getsize(os.path.join(at, k + ".json")) if k in a["files"] else None for k in table["kinds"]]
        storage.write(json.dumps(table, separators=(",", ":")), "layers", "sizes.json")
        subprocess.run([sys.executable, os.path.join(storage.ROOT, "tools", "build_sizes.py")], check=True)
    print(len(touched), "areas to change;", dict(total))
    if moved:
        print(f"to upload, {len(moved)} areas: python3 tools/upload_files.py {STAGE}\n" + "\n".join(moved))


if __name__ == "__main__":
    main()
