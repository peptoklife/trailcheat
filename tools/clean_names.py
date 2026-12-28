#!/usr/bin/env python3
"""Take the names that lead to somebody's door out of squares that are already built, without building them again. Only names change: every line and badge stays,
but for places of care for children or patients (roads.care), whose badge goes too.

  python3 tools/clean_names.py <area> ...          writes layers/<area>/*.json
  python3 tools/clean_names.py --look <area> ...   only says what it would change

The rules are in roads.py (public, hidden, ALLOW), the same ones every build uses. Trails that their own name calls closed or abandoned
stay, drawn as closed.
It can be run twice. Afterwards: tools/storage.py --layers for squares in the storage, build_names.py, build_sizes.py.
"""
import base64
import json
import os
import sys

import areas
import old_names
import pack_layers
import roads

LINES = ("roads_added", "trails", "mvum_roads", "mvum_trails", "sites")
OTHERS = ("creeks", "lakes", "springs", "mines", "burns", "snow_trails", "ski_runs", "ski_lifts", "hunt_areas", "gates")      # only old names with a slur (old_names.py)
KINDS = ("Road or street", "Road or trail", "Hiking trail", "Motor trail", "Motor trail, not confirmed", "Motor route", "Route of several trails")


def in_search(name, kind):
    """Does this row stay in Search?"""
    if kind == "Town or place":
        return not roads.home(name) and not roads.lived_in(name)
    if kind == "Campground, trailhead or site":
        return roads.site_name(name, "badge") == name and not roads.lived_in(name)
    if kind not in KINDS or not roads.hidden(name):
        return True
    if roads.NO_NAME.match(name.strip()):
        return False
    return roads.public(name, True) == name            # closed and abandoned ones stay


def planner_places(d):
    """Where the planner's names and records are: ({number of the name: [points of a road, ...]}, the same for the records)."""
    names, recs, raw, at = {}, {}, base64.b64decode(d.get("edges", "")), [0]

    def number(data=raw, at=at):
        v = shift = 0
        while True:
            b = data[at[0]]
            at[0] += 1
            v |= (b & 127) << shift
            shift += 7
            if b < 128:
                return v

    def signed(*where):
        v = number(*where)
        return (v >> 1) ^ -(v & 1)

    if not raw:
        return names, recs
    spots, there = [], (base64.b64decode(d["nodes"]), [0])
    x, y = round(d["box"][0] * 100000), round(d["box"][1] * 100000)          # ROUND in build_routes.py
    for _ in range(d["count"][0]):
        x, y = x + signed(*there), y + signed(*there)
        spots.append([x / 100000, y / 100000])
    last = 0
    for _ in range(d["count"][1]):
        last += number()
        far = last + signed()
        number()
        name, rec = number(), number()
        at[0] += 1                                       # flags
        number()                                         # length
        pts, (x, y) = [spots[last]], (round(v * 100000) for v in spots[last])
        for _ in range(number()):
            x, y = x + signed(), y + signed()
            pts.append([x / 100000, y / 100000])
        pts.append(spots[far])
        names.setdefault(name, []).append(pts)
        if rec:
            recs.setdefault(rec - 1, []).append(pts)
    return names, recs


def planner_name(name, roads_):
    """One name serves many roads: it is kept as they all may keep it, by where each lies."""
    return old_names.fair_road(name, [p for pts in roads_ for p in pts]) if old_names.slur(name) else name


def clean(area, look=False):
    ontario = "ON" in areas.AREAS.get(area, {}).get("states", ())
    said, cared, stays = {}, set(), set()          # what changes, and the names of the badges that go

    def say(old, now, layer):
        said.setdefault((old, now), set()).add(layer)

    for layer in LINES + OTHERS + ("places", "routes"):
        path = os.path.join(areas.ROOT, "layers", area, layer + ".json")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            text = f.read()
        d = json.loads(text)
        if layer == "sites":                       # a trailhead can have the name of a clinic that goes: then its row in Search stays
            stays = {f["properties"].get("name") for f in d["features"] if not roads.care(f["properties"].get("name"), f["properties"].get("icon"))}
        if layer == "places":
            new = []
            for r in d:
                if r[1] == "Campground, trailhead or site" and r[0] in cared - stays or not in_search(r[0], r[1]):
                    say(r[0], "not in Search", layer)
                else:
                    if ontario and r[1] not in KINDS:
                        r, was = [roads.without_address(r[0]), *r[1:]], r[0]
                        if r[0] != was:
                            say(was, r[0] or "not in Search", layer)
                        if not r[0]:
                            continue
                    now = old_names.fair(roads.capitals(roads.MARKS.sub("", r[0]) if r[1] in KINDS else r[0]), r[1], old_names.corners(r))
                    if now != r[0]:
                        say(r[0], now or "not in Search", layer)
                    if now and [now, *r[1:]] not in new:
                        new.append([now, *r[1:]])
        elif layer == "routes":
            at = planner_places(d) if any(old_names.slur(n) for n in [*d["names"], *(r[1] for r in d["recs"] if len(r) > 1 and isinstance(r[1], str))]) else ({}, {})
            new = {**d, "names": [planner_name(roads.public(n), at[0].get(i, ())) if n else n for i, n in enumerate(d["names"])]}
            new["recs"] = [[r[0], planner_name(r[1], at[1].get(i, ())), *r[2:]] if len(r) > 1 and isinstance(r[1], str) else r for i, r in enumerate(d["recs"])]
            for old, now in zip(d["names"], new["names"]):
                if old != now:
                    say(old, now or "no name", layer)
        else:
            new = {**d, "features": []}
            for ft in d["features"]:
                p = dict(ft["properties"])
                old = p.get("name")
                where = old_names.ends(ft["geometry"])
                for k in ("name", "also", "part"):
                    now = old_names.fair(p.get(k), layer, where)
                    if now != p.get(k):
                        now = now or (roads.PLAIN_SITE.get(p.get("icon"), "Public site") if layer == "sites" and k == "name" else None)
                        say(p[k], now or "no name", layer)
                        p[k] = now
                        if not now:
                            del p[k]
                if layer in OTHERS:
                    new["features"].append({**ft, "properties": p})
                    continue
                old = p.get("name")
                if layer == "sites" and ontario and roads.without_address(old) != old:
                    p["name"] = roads.without_address(old) or {"siteBoat": "Boat launch", **roads.PLAIN_SITE}.get(p.get("icon"), "Public site")
                    say(old, p["name"], layer)
                    old = p["name"]
                if layer == "sites" and roads.lived_in(old):
                    say(old, "no badge", layer)
                    continue
                if layer == "sites" and roads.care(old, p.get("icon")):
                    cared.add(old)
                    say(old, "no badge", layer)
                    continue
                if old:
                    now = roads.site_name(old, p.get("icon")) if layer == "sites" else roads.public(old, layer == "trails")
                    if now != old:
                        say(old, now or "no name", layer)
                        p["name"] = now
                if "name" in p and not p["name"]:
                    del p["name"]
                if layer == "trails" and roads.closed_name(old):
                    if not p.get("shut"):
                        say(old, "drawn as closed", layer)
                    p["shut"] = True
                new["features"].append({**ft, "properties": p})
        if new != d and not look:
            pack_layers.invalidate(os.path.dirname(path), layer)
            with open(path, "w") as f:
                json.dump(new, f, separators=(",", ":"), ensure_ascii=text.isascii())
    return said


if __name__ == "__main__":
    flags = {x for x in sys.argv[1:] if x.startswith("--")}
    if flags - {"--look"}:
        raise SystemExit(__doc__)
    for a in [x for x in sys.argv[1:] if x not in flags]:
        if not os.path.isdir(os.path.join(areas.ROOT, "layers", a)):
            raise SystemExit(f"layers/{a} is not on this computer")
        for (old, new), where in sorted(clean(a, "--look" in flags).items()):
            print(f"{a}: {old} -> {new} ({', '.join(sorted(where))})")
