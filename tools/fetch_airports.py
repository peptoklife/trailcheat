#!/usr/bin/env python3
"""Airports: terminals, gates, security, baggage claim, restrooms, food, parking, rental cars and curbs, from OpenStreetMap.

    ~/.cache/trailcheat/venv/bin/python tools/fetch_airports.py            ask Overpass (a dozen airports a question) and write
    ~/.cache/trailcheat/venv/bin/python tools/fetch_airports.py --cached   use the answers kept in ~/.cache/trailcheat/airports
    ... BOI SLC                                                            print what these two hold; nothing is written

Writes layers/airports/index.json (small: every airport, for the badges and Search) and layers/airports/<code>.json, which the map
loads only when that airport is on screen (js/airports.js). Run tools/build_sizes.py afterwards. Both are ODbL: the license line in them stays.

tools/airports.json lists the airports with each one's own page. A new map area: this tool names the airports from "outside" that it now
covers; look up their page and gates, and move them to "airports".

Gates are shown only when the airport's own page says which it has, or how many, and at least 80 percent of them are mapped. Only facts are
compared: an airport's terminal map is its own work, so it is linked and never copied. Where the airport names its gates, one that it does
not name is left out. Volunteers miss things and terminals get rebuilt: the map must never read as complete.
"""
import datetime
import json
import math
import os
import re
import sys

from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import polygonize, unary_union
from shapely.validation import make_valid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "layers", "airports")
CACHE = os.path.expanduser("~/.cache/trailcheat/airports")
LICENSE = "© OpenStreetMap contributors, Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/"
ENOUGH, BATCH = 0.8, 12
FOOD = ("restaurant", "cafe", "fast_food", "bar", "pub", "food_court", "ice_cream")
# Buildings tagged as terminals that no airline passenger uses: private aviation, offices, helicopters, the military, cargo.
NOT_AIRLINE = re.compile(r"aviation|jet cent|guardian jet|luxivair|general aviation|\bga terminal|private|flight school|helibase|space force|"
                         r"air shuttle|\btac air\b|kemp jet|air center|gateway center|cargo", re.I)
# Looked at one by one, 27 December 2026: a hangar at Portland's neighbor field, hangars and offices at SBD, Mesa and Ogden, Pullman's old terminal (closed 2024)
LEFT_OUT = {148484927, 1083434679, 1392436615, 27768340, 440750909, 834894949}
NOT_PUBLIC = re.compile(r"employ|staff|tenant|permit|hotel|\binn\b|suites|rental|museum|flight school|aviation|\bfbo\b|jet cent|taxi|truck|bus parking|hangar|crew|"
                        r"\bvalet only|contractor|faa\b|fire|police|commercial vehicle|network vehicle|station passenger|"
                        r"^(frontier|jetblue|american|delta|allegiant|southwest|united|alaska)( airlines)?$", re.I)
GATE = re.compile(r"^(?:gate )?((?:[A-Z]{0,2}\d{1,3}[A-Z]?(?: ?/ ?[A-Z]{0,2}\d{1,3}[A-Z]?)?|[A-Z])(?: [A-Z](?:/[A-Z])?)?)$", re.I)      # B5, 12, 1A, C10C/C10D, C2 A/B, A


def table():
    with open(os.path.join(ROOT, "tools", "airports.json"), encoding="utf-8") as f:
        return json.load(f)


def ask(rows):
    """All the OpenStreetMap elements around these airports, a batch at a time; kept, so a second look costs the server nothing."""
    os.makedirs(CACHE, exist_ok=True)
    os.environ["OSM"] = "overpass"            # the state files on this computer leave airports out
    found, days = {}, []
    for i in range(0, len(rows), BATCH):
        some = rows[i:i + BATCH]
        path = os.path.join(CACHE, "-".join(r["code"] for r in some) + ".json")
        if "--cached" not in sys.argv or not os.path.exists(path):
            from fetch_roads import overpass
            q = []
            for r in some:
                x, y, h = *r["near"], 0.045
                w = h / math.cos(math.radians(y))
                b = f"({y - h:.4f},{x - w:.4f},{y + h:.4f},{x + w:.4f})"
                q += [f'nwr[aeroway~"^(aerodrome|terminal|gate|baggage_claim)$"]{b};', f'nwr[room="baggage_carousel"]{b};',
                      f'nwr[amenity~"^({"|".join(FOOD)}|toilets|car_rental|baggage_claim|security.*)$"]{b};',
                      f'nwr[name~"baggage claim|checkpoint|security screening|^tsa$",i]{b};', f'nwr[amenity=parking][access!~"^(private|no|permit|employees)$"]{b};',
                      f'way[highway][name~"arrival|departure|pick.?up|drop.?off",i]{b};']
            got = overpass("[out:json][timeout:240];(" + "".join(q) + ");out geom;")
            if not got:
                raise SystemExit("OpenStreetMap sent nothing")
            with open(path + ".new", "w") as f:
                json.dump({"day": datetime.date.today().isoformat(), "elements": got}, f)
            os.replace(path + ".new", path)
            print(f"{', '.join(r['code'] for r in some)}: {len(got)} elements", flush=True)
        with open(path) as f:
            d = json.load(f)
        days.append(d["day"])
        found.update({(e["type"], e["id"]): e for e in d["elements"]})
    shapes = ((e, shape(e)) for e in found.values())
    return [(e, g) for e, g in shapes if g is not None and not g.is_empty], min(days)


def shape(e):
    """Its polygon, line or point; None when OpenStreetMap sent no usable geometry."""
    if e["type"] == "node":
        return Point(e["lon"], e["lat"])
    if e["type"] == "way":
        c = [(p["lon"], p["lat"]) for p in e.get("geometry") or [] if p]
        if len(c) > 3 and c[0] == c[-1] and "highway" not in e["tags"]:
            return make_valid(Polygon(c))
        return LineString(c) if len(c) > 1 else None

    def rings(role):
        lines = [LineString([(p["lon"], p["lat"]) for p in m["geometry"] if p]) for m in e.get("members", []) if m.get("role") == role and len(m.get("geometry") or []) > 1]
        return unary_union(list(polygonize(unary_union(lines)))) if lines else Polygon()
    whole = rings("outer").difference(rings("inner"))
    return None if whole.is_empty else whole


class Place:
    """Metres around one airport."""
    def __init__(self, lat):
        self.kx, self.ky = 111320 * math.cos(math.radians(lat)), 111132

    def m(self, g):
        from shapely.affinity import scale
        return scale(g, self.kx, self.ky, origin=(0, 0))

    def deg(self, g):
        from shapely.affinity import scale
        return scale(g, 1 / self.kx, 1 / self.ky, origin=(0, 0))


def clean(s):
    return re.sub(r"\s+", " ", (s or "").replace(";", ", ")).strip()


def level(t):
    v = clean(t.get("level"))
    return v if re.fullmatch(r"-?\d+(\.\d+)?([,-] ?-?\d+(\.\d+)?)*", v) else ""


def base(gate):
    """C10 of C10C/C10D, 2 of 2A, B5 of B5."""
    hit = re.match(r"[A-Z]*\d+", gate.upper())
    return hit[0] if hit else gate.upper()


def merged(items, reach):
    """Things of one kind that stand together become one badge, and keep each other's names. Never across two floors."""
    out = []
    for g, name, lv in items:
        for o in out:
            if o["lv"] == lv and o["g"].distance(g) < reach:
                if name and name not in o["names"]:
                    o["names"].append(name)
                break
        else:
            out.append({"g": g, "names": [name] if name else [], "lv": lv})
    return out


def build(r, els):
    x, y = r["near"]
    at, to = Place(y), box(x - 0.08, y - 0.05, x + 0.08, y + 0.05)
    here = [(e, e["tags"], at.m(g)) for e, g in els if to.intersects(g)]
    field = unary_union([g for e, t, g in here if t.get("aeroway") == "aerodrome" and g.geom_type != "Point" and t.get("iata") == r["code"]] or [Polygon()])
    halls = [(e, t, g) for e, t, g in here if t.get("aeroway") == "terminal" and g.geom_type.endswith("Polygon") and e["id"] not in LEFT_OUT
             and not NOT_AIRLINE.search(t.get("name", "")) and "disused" not in t and t.get("access") != "private" and t.get("building") != "roof"]
    if not halls:
        raise SystemExit(f"{r['code']}: no terminal")
    main = max(halls, key=lambda h: h[2].area)[2]
    halls = [h for h in halls if h[2].distance(main) < 2500]
    inside = unary_union([g for _, _, g in halls])
    near, features = inside.buffer(20), []

    def put(kind, g, name="", lv="", **more):
        p = {"kind": kind, **({"name": name} if name else {}), **({"level": lv} if lv else {}), **more}
        features.append({"type": "Feature", "properties": p, "geometry": rounded(mapping(at.deg(g)))})

    for _, t, g in sorted(halls, key=lambda h: -h[2].area):
        put("terminal", g.simplify(0.6), clean(t.get("name")) or ("Terminal" if len(halls) == 1 else ""))

    # ---- gates
    gates, says = {}, r.get("gates")
    names = {str(n).upper() for n in says} if isinstance(says, list) else None
    for _, t, g in here:
        if t.get("aeroway") != "gate" or inside.distance(g) > 150:
            continue
        for one in re.split(r"[;,]", t.get("ref") or t.get("name") or ""):
            hit = GATE.match(one.strip())
            if not hit or (names is None and not re.search(r"\d", hit[1])) or (names is not None and not {hit[1].upper(), base(hit[1])} & names):
                continue
            gates.setdefault(hit[1].upper(), (g.centroid, level(t)))
    total = len(names) if names else says or 0
    mapped = len({n if n in names else base(n) for n in gates}) if names else len({base(n) for n in gates})      # 2A and 2B are doors of one gate
    whole = bool(total) and mapped >= ENOUGH * total
    if whole:
        for n in sorted(gates, key=lambda n: (re.sub(r"\d.*", "", n), int(re.sub(r"\D", "", n) or 0), n)):
            put("gate", gates[n][0], n, gates[n][1])

    # ---- inside the terminal
    def pick(test, reach, where=near):
        return merged([(g.centroid if g.geom_type != "Point" else g, clean(t.get("name")), level(t)) for _, t, g in here if where.intersects(g) and test(t)], reach)

    security = pick(lambda t: t.get("aeroway") != "terminal" and (re.match(r"security.(control|zone)", t.get("amenity", "")) or
                                                                 re.search(r"checkpoint|security screening|^tsa$", t.get("name", ""), re.I)), 15)
    for o in security:
        put("security", o["g"], ", ".join(n for n in o["names"] if n != "TSA"), o["lv"])
    bags = pick(lambda t: "baggage_claim" in (t.get("aeroway"), t.get("amenity")) or t.get("room") == "baggage_carousel" or
                re.search(r"^baggage claim", t.get("name", ""), re.I), 60)
    for o in bags:
        put("bags", o["g"], "", o["lv"])
    for o in pick(lambda t: t.get("amenity") == "toilets" and t.get("access") not in ("private", "no", "customers"), 6):
        put("toilet", o["g"], "", o["lv"])
    for o in pick(lambda t: t.get("amenity") in FOOD and t.get("access") not in ("private", "no"), 4):
        put("food", o["g"], ", ".join(o["names"]), o["lv"])

    # ---- outside it
    ground = field.union(inside.buffer(500))
    cars = [(g.centroid, clean(t.get("name")), level(t)) for _, t, g in here if t.get("amenity") == "car_rental" and ground.intersects(g)
            and not re.search(r"moped|motorcycle|truck", t.get("name", ""), re.I)]
    for o in merged(cars, 60):
        put("rental", o["g"], ", ".join(sorted(o["names"])), o["lv"])
    lots = [(g, clean(t.get("name")), t) for _, t, g in here if t.get("amenity") == "parking" and g.geom_type != "LineString" and ground.intersects(g.centroid)
            and t.get("access") not in ("private", "no", "permit", "employees", "customers") and not NOT_PUBLIC.search(t.get("name", "") + " " + t.get("operator", ""))]
    named = [o for o in lots if o[1]]
    if not named:                             # a small airport: the biggest lot right at the door
        close = sorted((o for o in lots if o[0].distance(inside) < 200), key=lambda o: -o[0].area)
        named = close[:1]
    drawn = []
    for g, name, t in sorted(named, key=lambda o: -o[0].area):      # the pieces of one lot share one badge
        spot = g if g.geom_type == "Point" else g.representative_point()
        if (g.geom_type == "Point" or g.area > 300) and not any(n == name and s.distance(spot) < 400 for n, s in drawn):
            drawn.append((name, spot))
            put("parking", spot, name)
    curbs, ends, roads = {}, [], {"dropoff": 0, "pickup": 0}
    for _, t, g in here:
        n = clean(t.get("name"))
        if "highway" in t and g.geom_type == "LineString" and inside.distance(g) < 150 and re.search(r"\b(arrivals?|departures?|pick.?up|drop.?off)\b", n, re.I):
            curbs.setdefault(n, []).append(g)
    for n, lines in sorted(curbs.items()):    # one badge a road, on the piece nearest the terminal
        best = min(lines, key=lambda g: (round(g.distance(inside), -1), -g.length))
        spot, way = best.interpolate(0.5, normalized=True), "in" if re.search(r"arrival|pick.?up", n, re.I) else "out"
        if not any(way == w and s.distance(spot) < 80 for w, s in ends):
            ends.append((way, spot))
            put("curb", spot, n)
        if not re.search(r"\bTNC\b", n):        # a zone for ride apps alone is not everybody's road
            roads["pickup"] += bool(re.search(r"arrival|pick.?up", n, re.I))
            roads["dropoff"] += bool(re.search(r"departure|drop.?off", n, re.I))

    pts = [c for f in features for c in corners(f["geometry"]["coordinates"])]
    lng, lat = [c[0] for c in pts], [c[1] for c in pts]
    mid = at.deg(main.representative_point())
    about = {"id": r["code"].lower(), "code": r["code"], "name": r["name"], "town": r["town"], "state": r["state"], "at": [round(mid.x, 5), round(mid.y, 5)],
             "box": [round(v, 4) for v in (min(lng) - 0.002, min(lat) - 0.002, max(lng) + 0.002, max(lat) + 0.002)], "page": r["page"], "map": r["map"],
             "gates": len(gates) if whole else 0, "has": mapped, "says": total, "named": bool(names)}
    about.update(roads)
    about["hall"] = [round(v, 5) for v in at.deg(inside).bounds]
    for k in ("security", "bags", "toilet", "food", "parking", "rental", "curb"):
        about[k] = sum(f["properties"]["kind"] == k for f in features)
    return about, features, mapped


def corners(c):
    return [c] if isinstance(c[0], (int, float)) else [p for part in c for p in corners(part)]


def rounded(g):
    def walk(c):
        return [round(v, 6) for v in c] if isinstance(c[0], (int, float)) else [walk(p) for p in c]
    return {"type": g["type"], "coordinates": walk(g["coordinates"])}


def newly_covered(outside):
    """Airports that were outside the map when the table was made: named, so a new area does not leave its airport out."""
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    path = os.path.join(CACHE, "outside.json")
    if "--cached" not in sys.argv or not os.path.exists(path):
        from fetch_roads import overpass
        got = overpass('[out:json][timeout:120];nwr[aeroway=aerodrome][iata~"^(' + "|".join(outside.split()) + ')$"](24,-125,50,-66);out tags center;')
        with open(path, "w") as f:
            json.dump([[e["tags"]["iata"], *((e.get("center") or e)[k] for k in ("lon", "lat"))] for e in got], f)
    with open(path) as f:
        return sorted({c for c, x, y in json.load(f) if any(a["box"][0] <= x < a["box"][2] and a["box"][1] <= y < a["box"][3] for a in areas)})


def main():
    d = table()
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    els, day = ask(d["airports"])
    index = []
    if not only:
        os.makedirs(OUT, exist_ok=True)
    for r in d["airports"]:
        if only and r["code"] not in only:
            continue
        about, features, mapped = build(r, els)
        index.append(about)
        print(f"{r['code']}  gates {mapped} mapped, airport says {about['says'] or 'nothing'}: {'shown' if about['gates'] else 'LEFT OUT'}; " +
              ", ".join(f"{k} {sum(f['properties']['kind'] == k for f in features)}" for k in ("terminal", "security", "bags", "toilet", "food", "parking", "rental", "curb")))
        if only:
            for f in features:
                if f["properties"]["kind"] not in ("gate", "food"):
                    print("     ", f["properties"])
            continue
        write(os.path.join(OUT, about["id"] + ".json"), {"type": "FeatureCollection", "id": about["id"], "license": LICENSE, "copied": day, "features": features})
    if only:
        return
    write(os.path.join(OUT, "index.json"), {"v": 1, "license": LICENSE, "copied": day, "airports": index})
    keep = {a["id"] + ".json" for a in index} | {"index.json"}
    for name in set(os.listdir(OUT)) - keep:
        os.remove(os.path.join(OUT, name))
    print(f"{len(index)} airports, {sum(bool(a['gates']) for a in index)} with gates")
    new = newly_covered(d["outside"])
    if new:
        print("now inside the map, so look them up for tools/airports.json: " + ", ".join(new))


def write(path, d):
    with open(path + ".new", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".new", path)


if __name__ == "__main__":
    main()
