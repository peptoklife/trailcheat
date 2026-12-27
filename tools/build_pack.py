#!/usr/bin/env python3
"""Make a trail pack: one GPX and one KML with the motor routes BLM and the Forest Service list as open around one place, for GPS units
and other apps. It writes to ~/.cache/trailcheat/packs, never into the site: a pack is a download, so the owner decides before one is
published or linked.

    python3 tools/build_pack.py moab

- BLM: its own lines, asked now through blm_public.routes(), which must lay BLM's travel plans over them: BLM's national list still shows
  as open some routes a plan has closed. Without that step (decided() in the state's module) this tool stops.
- Forest Service: the motor vehicle use map data in data/<area>/mvum_*.geojson, with its vehicles and dates.
Left out: what is closed, what does not say who may use it, lines mostly in a national park or on private ground, trails without motors, and every
OpenStreetMap, USGS or state line (so no ODbL, and no names from other sources either).
Every track says its limit or dates in its NAME, because many units show nothing else. Only tracks, never routes; under 4 MB (onX), 1,000
tracks (Gaia's website) and 10,000 points a track (Garmin): the tool stops when a file is over.
"""
import argparse
import collections
import datetime
import json
import math
import os
import re
import sys
from xml.sax.saxutils import escape

PACKS = {"moab": {"name": "Moab, Utah", "state": "UT", "module": "utah", "areas": ("moab", "lasal")}}
OUT = os.path.expanduser("~/.cache/trailcheat/packs")
MOST_BYTES, MOST_TRACKS, MOST_POINTS = 3_900_000, 1000, 10_000
THIN = 3.0                    # metres a thinned line may lie off the agency's
SHORT, NAMELESS = 400.0, 1609.0      # metres: a BLM road shorter than this is left out, and one without a name or number: spurs, and Gaia's 1,000
APART = 1609.0                # metres: pieces of one name farther apart than this are two tracks
COLOR = {"moto": "ff0000e6", "atv": "ff008cff", "utv": "ffc800c8", "road": "ff3d26d7", "fs": "ff2f8f2f"}        # KML writes blue first
FOLDER = {"moto": "BLM: motorcycle trails", "atv": "BLM: ATV trails", "utv": "BLM: UTV trails", "road": "BLM: roads open to all motor vehicles",
          "fs": "Forest Service: motor vehicle use map routes"}
LAW = ("This is not the legal authority. Before you go, check the current motor vehicle use map, BLM's travel map, closure orders and signs. "
       "Gates, snow, washouts and new closures are not in this file. Routes can cross state or private land: respect signs.")


def lines(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]


def metres(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111320


def length(line):
    return sum(metres(a, b) for a, b in zip(line, line[1:]))


def clip(line, box):
    """The stretches inside the box, each with the point just past the edge."""
    out, run = [], []
    keep = [box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3] for p in line]
    for i, p in enumerate(line):
        if any(keep[max(0, i - 1):i + 2]):
            run.append(p)
        elif run:
            out.append(run)
            run = []
    return [r for r in out + [run] if len(r) > 1]


def chain(pieces):
    """Joins lines only where exactly two of them share an end: nothing is drawn across a gap, and nothing is guessed at a junction."""
    def key(p):
        return round(p[0], 5), round(p[1], 5)
    left, ends = dict(enumerate(pieces)), collections.defaultdict(set)
    for i, c in left.items():
        ends[key(c[0])].add(i)
        ends[key(c[-1])].add(i)
    out = []
    while left:
        i, c = left.popitem()
        for _ in range(2):
            while True:
                k = key(c[-1])
                here = [j for j in ends[k] if j in left]
                if len(ends[k]) != 2 or len(here) != 1:
                    break
                n = left.pop(here[0])
                c = c + (n if key(n[0]) == k else n[::-1])[1:]
            c = c[::-1]
        out.append(c)
    return out


def clusters(pieces):
    """The pieces of one name, sorted into groups no more than APART from each other."""
    groups = []
    for c in pieces:
        some = c[::max(1, len(c) // 20)] + [c[-1]]
        near = [g for g in groups if any(metres(p, q) < APART for p in some for q in g[1])]
        groups = [g for g in groups if g not in near]
        groups.append(([c] + [x for g in near for x in g[0]], some + [q for g in near for q in g[1]]))
    return [g[0] for g in groups]


def day(text):
    y, m, d = map(int, text.split("-"))
    return f"{datetime.date(y, m, d):%b} {d}, {y}"


def blm(pack, box, ground, taken):
    """(kind, name or '', limit for the name, what BLM says, lines) for each BLM route a machine may use."""
    import blm_public
    module = __import__(pack["module"])
    if not hasattr(module, "decided"):
        raise SystemExit(f"tools/{pack['module']}.py has no decided(): BLM's travel plan closures would be missing, so no pack is made")
    def same(c):
        return min(str(c), str(c[::-1]))
    routes, rows, seen, left = blm_public.routes(pack["state"]), [], set(), collections.Counter()
    order = ("Motorcycle single track", "ATV trail", "UTV trail")        # one line in two records: the stricter one stands, a closed one above all
    routes = sorted(routes, key=lambda r: (not r[1]["closed"], order.index(r[1]["use"]) if r[1]["use"] in order else 3, not r[1]["note"]))
    for trail, p, g in routes:
        if p["closed"]:
            seen.update(same(c) for whole in lines(g) for c in clip([q[:2] for q in whole], box))
        kind = {"Motorcycle single track": "moto", "ATV trail": "atv", "UTV trail": "utv"}.get(p["use"], "") if trail and p["motor"] else \
            "road" if not trail and p.get("open") and not p["note"] else ""
        if p["closed"] or not kind:
            left["closed" if p["closed"] else "does not say who may use it" if not trail else "no motor vehicles"] += 1
            continue
        note = re.sub("^BLM: ", "", p["note"])
        if re.search("not listed|not said|closed", note, re.I) and not re.search(r"Closed \w+ \d+ - \w+ \d+", note):
            left["limit without details"] += 1
            continue
        limit = note or {"atv": "ATVs and motorcycles only", "utv": "UTVs, ATVs and motorcycles only", "road": ""}.get(kind, "")
        for whole in lines(g):
            for c in clip([q[:2] for q in whole], box):
                if same(c) in seen:
                    continue
                seen.add(same(c))
                why = "in a national park" if ground(c, "National Park Service land") else "on private ground" if ground(c, "Private land") else \
                    "also on the motor vehicle use map" if taken(c) else ""
                if why:
                    left[why] += 1
                    continue
                rows.append((kind, p["name"], limit, note or ("BLM lists it as open to all motor vehicles" if kind == "road" else f"BLM lists it as: {p['use']}"), c))
    print("BLM pieces:", len(rows), "| left out:", dict(left))
    return rows


def dates(p):
    """The limit of a motor vehicle use map route in a few words for the name, and in full; None where no machine is listed."""
    import build_layers
    names = (("jeep", "jeeps and pickups") if p.get("jeep") else ("car", "cars and jeeps") if p.get("car") or not p.get("wide") else ("wide", "4x4s over 50 inches wide"),
             ("atv", "ATVs"), ("motorcycle", "motorcycles"))        # as js/vehicles.js
    symbol = str(p.get("symbol"))        # a record that contradicts itself: the stricter half, as js/vehicles.js
    never = {"9": ("car", "jeep", "wide", "atv"), "10": ("car", "jeep", "wide", "atv"), "3": ("atv", "motorcycle"), "4": ("atv", "motorcycle")}.get(symbol, ("car", "jeep", "wide") if symbol in ("7", "8", "16", "17") else ())
    on = [(word, p[k].strip()) for k, word in names if k not in never and (p.get(k) or "").strip()]
    if not on:
        return None
    narrow = symbol in ("7", "8", "16", "17") and any(w == "ATVs" for w, _ in on)
    who = "; ".join(x for x in ("" if len(on) == 3 and not names[0][0] == "wide" else "only " + " and ".join(w for w, _ in on), "50 inches wide or less" if narrow else "") if x)
    when = {d for _, d in on}
    if len(when) > 1:                                    # each machine has its own dates
        words = "; ".join(f"{w} " + ("all year" if d == "01/01-12/31" else "open " + d.replace(",", " and ")) for w, d in on) + ("; 50 inches wide or less" if narrow else "")
        return words, f"{p['rule']}. {words}."
    season = "" if when == {"01/01-12/31"} else "open " + build_layers.season_text(p)
    return "; ".join(x for x in (who, season) if x), f"{p['rule']}. Open to " + ", ".join(w for w, _ in on) + (f", {season}" if season else ", all year") + (". Only 50 inches wide or less" if narrow else "") + "."


def forest(files, box):
    rows, gone = [], 0
    for word, feats in files:
        for f in feats:
            p, says = f["properties"], dates(f["properties"])
            if not says:
                gone += 1
                continue
            name = " ".join(re.sub(r"un-?named|\*", " ", str(p.get("name") or ""), flags=re.I).split())
            name = name.title().replace("'S", "'s") if name.isupper() else name
            number = str(p.get("id") or "")
            name = f"{word} {number}" + (f" {name}" if name and name != number else "")
            for whole in lines(f["geometry"]):
                rows += [("fs", name, says[0], says[1], c) for c in clip([q[:2] for q in whole], box)]
    print("Forest Service pieces:", len(rows), "| left out, open to no listed vehicle:", gone)
    return rows


def tracks(rows, thin):
    groups = collections.defaultdict(list)
    for kind, name, limit, says, c in rows:
        groups[kind, name, limit, says].append(c)
    out, short, gone = [], 0, 0
    for (kind, name, limit, says), pieces in groups.items():
        for some in (clusters(pieces) if name else [[c] for c in chain(pieces)]):
            segs = chain(some)
            far = sum(map(length, segs))
            if kind == "road" and far < (SHORT if name else NAMELESS):
                short, gone = short + 1, gone + far / 1609.344
                continue
            called = name if kind == "fs" else f"BLM {name}" if name else "BLM road, no name" if kind == "road" else "BLM trail, no name"
            segs = [thin(s) for s in sorted(segs, key=length, reverse=True)]
            out.append({"kind": kind, "name": called + (f" ({limit[0].lower() + limit[1:] if limit[1:2].islower() else limit})" if limit else ""),
                        "says": says.rstrip(".") + ".", "segs": [s for s in segs if len(s) > 1]})
    twice = collections.Counter(t["name"] for t in out)      # the same name in two places: say so, or an app may keep only one
    count = collections.Counter()
    for t in out:
        if twice[t["name"]] > 1:
            count[t["name"]] += 1
            t["name"] += f", {count[t['name']]}"
    print(f"short BLM roads left out: {short}, {gone:.0f} miles")
    return sorted(out, key=lambda t: (list(FOLDER).index(t["kind"]), "no name" in t["name"], t["name"])), short, gone


def number(v):
    return f"{v:.5f}".rstrip("0").rstrip(".")


def gpx(title, about, made, all_):
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Trailcheat" xmlns="http://www.topografix.com/GPX/1/1">\n'
           f"<metadata><name>{escape(title)}</name><desc>{escape(about)}</desc><time>{made}T00:00:00Z</time></metadata>\n"]
    for t in all_:
        out.append(f"<trk><name>{escape(t['name'])}</name><desc>{escape(t['desc'])}</desc>" + "".join(
            "<trkseg>" + "".join(f'<trkpt lat="{number(y)}" lon="{number(x)}"/>' for x, y in s) + "</trkseg>" for s in t["segs"]) + "</trk>\n")
    return "".join(out) + "</gpx>\n"


def kml(title, about, all_):
    def words(s):                       # Google Earth reads a description as a web page
        return escape(s.replace("&", "and").replace("<", " ").replace(">", " "))
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>'
           f"<name>{words(title)}</name><description>{words(about)}</description>\n"]
    out += [f'<Style id="{k}"><LineStyle><color>{c}</color><width>3</width></LineStyle></Style>\n' for k, c in COLOR.items()]
    for kind, label in FOLDER.items():
        mine = [t for t in all_ if t["kind"] == kind]
        if not mine:
            continue
        out.append(f"<Folder><name>{words(label)}</name>\n")
        for t in mine:
            shape = "".join("<LineString><tessellate>1</tessellate><coordinates>" + " ".join(f"{number(x)},{number(y)}" for x, y in s) + "</coordinates></LineString>" for s in t["segs"])
            out.append(f"<Placemark><name>{words(t['name'])}</name><description>{words(t['desc'])}</description><styleUrl>#{kind}</styleUrl>"
                       + (f"<MultiGeometry>{shape}</MultiGeometry>" if len(t["segs"]) > 1 else shape) + "</Placemark>\n")
        out.append("</Folder>\n")
    return "".join(out) + "</Document>\n</kml>\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack", choices=PACKS)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    pack = PACKS[a.pack]
    os.environ["AREA"] = pack["areas"][0]                # before areas.py is read
    import areas
    boxes = [areas.AREAS[x]["box"] for x in pack["areas"]]
    box = areas.BOX = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    areas.BOX_TEXT = ",".join(map(str, box))             # the fetch tools ask for this box
    import build_layers
    import fetch_land

    def load(area, name):
        path = os.path.join(areas.ROOT, "data", area, name + ".geojson")
        if not os.path.exists(path):
            if name == "land":
                raise SystemExit(f"{path} is missing: park and private ground could not be told apart")
            return []
        with open(path) as f:
            return json.load(f)["features"]

    land = collections.defaultdict(list)
    for x in pack["areas"]:
        for f in load(x, "land"):
            g = f["geometry"]
            for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
                xs, ys = [q[0] for q in poly[0]], [q[1] for q in poly[0]]
                land[f["properties"]["kind"]].append((min(xs), min(ys), max(xs), max(ys), poly))

    def ground(line, kind):                              # half of the line or more
        some = line[::max(1, len(line) // 12)]
        return 2 * sum(any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] and sum(fetch_land.inside(p, r) for r in b[4]) % 2 for b in land[kind])
                       for p in some) >= len(some)

    fs = [(word, [f for x in pack["areas"] for f in load(x, name)]) for word, name in (("FS road", "mvum_roads"), ("FS trail", "mvum_trails"))]
    if not any(feats for _, feats in fs):
        raise SystemExit("no motor vehicle use map data for this pack")
    once = set()                                         # a route that crosses from one area to the next is in both files, whole
    for _, feats in fs:
        feats[:] = [f for f in feats if not ((k := json.dumps([f["properties"], f["geometry"]], sort_keys=True)) in once or once.add(k))]

    def squares(line):
        out = []
        for p, q in zip(line, line[1:]):
            n = max(1, int(metres(p, q) / 10))
            out += [(int((p[0] + (q[0] - p[0]) * i / n) // 0.0003), int((p[1] + (q[1] - p[1]) * i / n) // 0.0002)) for i in range(n + 1)]
        return out
    mvum = {s for _, feats in fs for f in feats for line in lines(f["geometry"]) for s in squares(line)}
    shut = {s for _, feats in fs for f in feats if not dates(f["properties"]) for line in lines(f["geometry"]) for s in squares(line)}

    def taken(line):                                     # the Forest Service's map decides on its own routes
        s = squares(line)

        def share(there):
            return sum(any((x + i, y + j) in there for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in s) / len(s)
        return bool(s) and (share(mvum) > 0.7 or share(shut) > 0.1)

    rows = forest(fs, box) + blm(pack, box, ground, taken)
    all_, short, gone = tracks(rows, lambda c: build_layers.line(c, tol=THIN))
    made, days = datetime.date.today().isoformat(), []
    for x in pack["areas"]:                              # the days the Forest Service data was copied
        with open(os.path.join(areas.ROOT, "data", x, "fetched.json")) as f:
            days.append(json.load(f)["mvum"]["day"])
    source = {"fs": f"Source: Forest Service motor vehicle use map data, copied {' and '.join(day(d) for d in sorted(set(days)))}.", "blm": f"Source: BLM, copied {day(made)}."}
    for t in all_:
        t["desc"] = f"{t['says']} {source['fs' if t['kind'] == 'fs' else 'blm']} Not the legal authority: check signs and closures."
    title = f"Trailcheat: motor trails and roads around {pack['name']}, {day(made)}"
    about = (f"Motor routes that BLM and the Forest Service list as open around {pack['name']}. {source['blm']} {source['fs']} Lines are thinned to within about "
             f"{THIN * 3.281:.0f} feet. Limits and dates are in each name. Routes listed as closed, routes in national parks and routes mostly on private ground are left out, and so are "
             f"{short} short BLM roads ({gone:.0f} miles: under a quarter mile, or under a mile without a name or number). {LAW} trailcheat.com")
    if not all_:
        raise SystemExit("nothing is listed as open here: no pack")
    if max(sum(map(len, t["segs"])) for t in all_) > MOST_POINTS:
        raise SystemExit("a track has more than 10,000 points: a Garmin would drop the rest")
    if len(all_) > MOST_TRACKS:
        raise SystemExit(f"{len(all_)} tracks: Gaia's website takes {MOST_TRACKS} in a file")
    os.makedirs(a.out, exist_ok=True)
    texts = {"gpx": gpx(title, about, made, all_), "kml": kml(title, about, all_)}
    for kind, text in texts.items():
        if len(text.encode()) > MOST_BYTES:
            raise SystemExit(f"the {kind} would be {len(text.encode()) / 1e6:.1f} MB: over the 4 MB onX takes")
    for kind, text in texts.items():
        path = os.path.join(a.out, f"trailcheat-{a.pack}-motor-trails-{made}.{kind}")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(path, f"{len(text.encode()) / 1e6:.2f} MB")
    for kind, label in FOLDER.items():
        mine = [t for t in all_ if t["kind"] == kind]
        print(f"{label}: {len(mine)} tracks, {sum(length(s) for t in mine for s in t['segs']) / 1609.344:.0f} miles")


if __name__ == "__main__":
    sys.exit(main())
