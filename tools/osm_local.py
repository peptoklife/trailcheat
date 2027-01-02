#!/usr/bin/env python3
"""Answer the fetch tools' OpenStreetMap questions from files on this computer, so a big build does not lean on the
public Overpass servers (often full). fetch_roads.overpass() and fetch_osm_extra.ask() come here by themselves when the
region file holds every state of the area; without it they ask Overpass as before.

    python3 tools/osm_local.py --make      join ~/.cache/trailcheat/pbf/<state>/<state>-latest.osm.pbf into the region file
    python3 tools/osm_local.py --make southwest arizona new-mexico      only these states, into a file of their own (southwest.osm.pbf)
    python3 tools/osm_local.py --make states-east south-dakota new-hampshire vermont maine new-york massachusetts west-virginia virginia kentucky maryland ohio pennsylvania tennessee north-carolina
    python3 tools/osm_local.py --make states-south arkansas oklahoma texas tennessee north-carolina      (and states-lakes michigan minnesota wisconsin; states-middle missouri louisiana arkansas; delaware new-jersey pennsylvania new-york)
    python3 tools/osm_local.py --make states-southeast georgia alabama south-carolina florida mississippi tennessee north-carolina
    python3 tools/osm_local.py --make states-plains nebraska kansas
    python3 tools/osm_local.py --make ohio-valley illinois indiana kentucky
    AREA=<id> python3 tools/osm_local.py   how many of each kind the area holds

The state files are Geofabrik's daily copies of OpenStreetMap (https://download.geofabrik.de/north-america/us.html,
ODbL 1.0, the same data and license as Overpass): download them again, check their md5, and run --make to bring the roads
up to date. Needs the osmium command (brew install osmium-tool). Nothing of this is kept in the repository.

Only the few forms of question our tools use are understood. Anything else stops the tool instead of guessing.
"""
import datetime
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

import areas

HOME = os.path.expanduser("~/.cache/trailcheat")
FILES = ("region", "southwest", "states-east", "states-south", "states-lakes", "states-middle", "states-southeast", "states-plains", "ohio-valley", "delaware", "capital", "switzerland", "ontario")          # <name>.osm.pbf, and <name>.json that says which states it holds: the first that holds them all is read
CODE = {"idaho": "ID", "montana": "MT", "oregon": "OR", "nevada": "NV", "washington": "WA", "utah": "UT", "wyoming": "WY", "california": "CA", "colorado": "CO",
        "arizona": "AZ", "new-mexico": "NM",
        "south-dakota": "SD", "new-hampshire": "NH", "vermont": "VT", "west-virginia": "WV", "maine": "ME", "new-york": "NY", "massachusetts": "MA",
        "virginia": "VA", "kentucky": "KY", "maryland": "MD", "district-of-columbia": "DC", "ohio": "OH", "pennsylvania": "PA", "new-jersey": "NJ",
        "arkansas": "AR", "oklahoma": "OK", "texas": "TX", "tennessee": "TN", "north-carolina": "NC", "michigan": "MI", "minnesota": "MN", "wisconsin": "WI", "missouri": "MO", "louisiana": "LA",
        "georgia": "GA", "alabama": "AL", "south-carolina": "SC", "florida": "FL", "mississippi": "MS", "nebraska": "NE", "kansas": "KS", "illinois": "IL", "indiana": "IN", "north-dakota": "ND",
        "switzerland": "CH", "liechtenstein": "LI", "ontario": "ON"}      # https://download.geofabrik.de/europe.html for the last two
ABROAD = ("switzerland", "liechtenstein", "ontario")      # never in the US region file: python3 tools/osm_local.py --make switzerland switzerland liechtenstein
# every tag a question may start from; the points and lines these are made of come along
KEEP = ["w/highway", "w/waterway=river,stream", "nwr/leisure=slipway,marina", "nwr/man_made=pier,tower",
        "nwr/tourism=camp_site,caravan_site", "nwr/amenity=fuel,hospital,clinic,ranger_station,parking",
        "nwr/natural=hot_spring", "n/barrier", "n/ford"]
MARGIN = 0.05            # degrees around the area: a road with no point inside it can still cross a corner


def region():
    """The file that holds every state of this area, or None."""
    for name in FILES:
        path, about = os.path.join(HOME, name + ".osm.pbf"), os.path.join(HOME, name + ".json")
        if os.path.exists(path) and os.path.exists(about):
            with open(about) as f:
                if set(areas.AREAS[areas.AREA].get("osm_states", areas.STATES)) <= set(json.load(f)["states"]):
                    return path


def ready():
    return os.environ.get("OSM") != "overpass" and region() is not None


def make(name="region", states=()):
    if name not in FILES:
        raise SystemExit(f"{name}: not one of {FILES}")
    here = {os.path.basename(p)[:-15]: p for p in glob.glob(os.path.join(HOME, "pbf", "*", "*-latest.osm.pbf"))}
    lost = [s for s in states if s not in here or s not in CODE]
    if lost or not here:
        raise SystemExit(f"no state files for {lost or 'any state'} in " + os.path.join(HOME, "pbf"))
    files = {CODE[s]: p for s, p in here.items() if (s in states if states else s in CODE and s not in ABROAD)}
    dates = {s: subprocess.run(["osmium", "fileinfo", "-g", "header.option.osmosis_replication_timestamp", p], check=True,
                               capture_output=True, text=True).stdout.strip() for s, p in files.items()}
    if len(set(dates.values())) > 1:          # one road in two versions would come out twice
        raise SystemExit(f"the state files are not from the same day, download them again: {dates}")
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        small = []
        for s, p in files.items():
            small.append(os.path.join(tmp, s + ".osm.pbf"))
            subprocess.run(["osmium", "tags-filter", "--no-progress", "-o", small[-1], p, *KEEP], check=True)
        out, path = os.path.join(tmp, "out.osm.pbf"), os.path.join(HOME, name + ".osm.pbf")
        subprocess.run(["osmium", "merge", "--no-progress", "-o", out, *small], check=True)
        os.replace(out, path)
    with open(os.path.join(HOME, name + ".json"), "w") as f:
        json.dump({"states": sorted(files), "date": next(iter(dates.values())), "made": datetime.date.today().isoformat()}, f)
    print(name, "file:", sorted(files), next(iter(dates.values())), f"{os.path.getsize(path) / 1e6:.0f} MB")


ESC = re.compile(r"%([0-9a-f]+)%")


def state_files():
    """The state file of every state this area lies in. One that is missing stops the tool: with less, routes, water and toilets would be lost without a word."""
    here = {CODE.get(os.path.basename(p)[:-15]): p for p in glob.glob(os.path.join(HOME, "pbf", "*", "*-latest.osm.pbf")) if os.path.getsize(p)}
    names = {code: name for name, code in CODE.items()}
    need = areas.AREAS[areas.AREA].get("osm_states", areas.STATES)
    lost = [names.get(s, s) for s in need if s not in here]
    if lost:
        raise SystemExit(f"{areas.AREA}: no OpenStreetMap state file for {', '.join(lost)} in {os.path.join(HOME, 'pbf')}: download it again, nothing is built with less")
    return [here[s] for s in need]


def routes(box):
    """Named routes (relations) for bicycles, walkers and off-highway machines around the box: (tags, lines). The region file leaves
    these out, so they are read from the state files; one that crosses a state line comes once from each.
    And drinking water and toilets anyone may use: (tags, spot)."""
    out, spots = {}, {}
    for p in state_files():
        with tempfile.TemporaryDirectory(dir=HOME) as tmp:
            cut, small = os.path.join(tmp, "cut.osm.pbf"), os.path.join(tmp, "small.osm.pbf")
            w, s, e, n = box
            subprocess.run(["osmium", "extract", "--no-progress", "-s", "smart", "-S", "types=any", "-b", f"{w},{s},{e},{n}", "-o", cut, p], check=True)
            subprocess.run(["osmium", "tags-filter", "--no-progress", "-o", small, cut, "r/route=mtb,bicycle,hiking,foot,motorcycle,atv,ohv,4wd",
                            "nw/amenity=drinking_water,toilets"], check=True)
            all_ = read(box, small)
        for i, r in all_["relation"].items():
            if r.get("tags", {}).get("route") in ("mtb", "bicycle", "hiking", "foot", "motorcycle", "atv", "ohv", "4wd") and r["tags"].get("name"):
                lines = [[(all_["node"][k]["lon"], all_["node"][k]["lat"]) for k in all_["way"][m].get("nodes", []) if "lon" in all_["node"].get(k, {})]
                         for kind, m in r.get("members", []) if kind == "way" and m in all_["way"]]
                out.setdefault(i, (r["tags"], [l for l in lines if len(l) > 1]))
        for kind in ("node", "way"):
            for i, x in all_[kind].items():
                t, ids = x.get("tags", {}), x.get("nodes", [])
                at = all_["node"].get(ids[0], {}) if ids else x
                if t.get("amenity") in ("drinking_water", "toilets") and "lon" in at and t.get("access") not in ("private", "no", "customers") \
                        and t.get("drinking_water") != "no" and w <= at["lon"] <= e and s <= at["lat"] <= n:
                    spots[kind, i] = (t, [at["lon"], at["lat"]])
    return list(out.values()), list(spots.values())


def read(box, source=None):
    """{kind: {id: object}} of everything in and just around the box."""
    w, s, e, n = box
    got = {"node": {}, "way": {}, "relation": {}}
    with tempfile.TemporaryDirectory(dir=HOME) as tmp:
        cut = os.path.join(tmp, "cut.opl")
        subprocess.run(["osmium", "extract", "--no-progress", "-s", "smart", "-b", f"{w - MARGIN},{s - MARGIN},{e + MARGIN},{n + MARGIN}",
                        "-o", cut, "-f", "opl,add_metadata=false", source or region()], check=True)
        with open(cut, encoding="utf-8") as f:
            for line in f:
                kind = {"n": "node", "w": "way", "r": "relation"}.get(line[0])
                if not kind:
                    continue
                parts = line.rstrip("\n").split(" ")
                o = {"type": kind, "id": int(parts[0][1:])}
                for p in parts[1:]:
                    c, v = p[:1], p[1:]
                    if c == "T" and v:
                        o["tags"] = {plain(k): plain(x) for k, x in (t.split("=", 1) for t in v.split(","))}
                    elif c == "x" and v:
                        o["lon"] = float(v)
                    elif c == "y" and v:
                        o["lat"] = float(v)
                    elif c == "N" and v:
                        o["nodes"] = [int(x[1:].split("x")[0]) for x in v.split(",")]
                    elif c == "M" and v:
                        o["members"] = [({"n": "node", "w": "way", "r": "relation"}[m[0]], int(m[1:].split("@")[0])) for m in v.split(",")]
                got[kind][o["id"]] = o
    return got


def plain(text):
    return ESC.sub(lambda m: chr(int(m.group(1), 16)), text)


def crosses(a, b, box):
    """Does the straight line from a to b touch the box?"""
    t0, t1 = 0.0, 1.0
    for p, d, lo, hi in ((a[0], b[0] - a[0], box[0], box[2]), (a[1], b[1] - a[1], box[1], box[3])):
        if d == 0:
            if p < lo or p > hi:
                return False
            continue
        u, v = sorted(((lo - p) / d, (hi - p) / d))
        t0, t1 = max(t0, u), min(t1, v)
        if t0 > t1:
            return False
    return True


class Data:
    def __init__(self, box):
        self.box, self.all = box, read(box)
        if "AZ" in areas.STATES and box[1] < areas.MEXICO[0][1] or "NM" in areas.STATES and box[1] < 31.7838:
            self.trim()

    def trim(self):
        """A road over the border with Mexico ends at the border: its longest piece on this side stays."""
        south = {i for i, n in self.all["node"].items() if "lon" in n and areas.in_mexico([(n["lon"], n["lat"])])}
        for o in self.all["way"].values():
            if south.isdisjoint(o.get("nodes", ())):
                continue
            runs = [[]]
            for i in o["nodes"]:
                if i in south:
                    runs.append([])
                else:
                    runs[-1].append(i)
            best = max(runs, key=len)
            o["nodes"] = best if len(best) > 1 else []

    def points(self, o):
        """Every point of a thing, as (lon, lat)."""
        if o["type"] == "node":
            return [(o["lon"], o["lat"])] if "lon" in o else []
        if o["type"] == "way":
            nodes = self.all["node"]
            return [(nodes[i]["lon"], nodes[i]["lat"]) for i in o.get("nodes", []) if i in nodes and "lon" in nodes[i]]
        return [p for kind, i in o.get("members", []) if kind != "relation" and i in self.all[kind] for p in self.points(self.all[kind][i])]

    def inside(self, o):
        if o["type"] == "relation":
            return any(self.inside(self.all[k][i]) for k, i in o.get("members", []) if k != "relation" and i in self.all[k])
        pts, b = self.points(o), self.box
        if any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for x, y in pts):
            return True
        return any(crosses(p, q, b) for p, q in zip(pts, pts[1:]))


TEST = re.compile(r'\["([^"]+)"(?:(=|!=|~|!~)"((?:[^"\\]|\\.)*)")?\]')
ONE = re.compile(r'^(node|way|nwr)((?:\["[^"]+"(?:(?:=|!=|~|!~)"(?:[^"\\]|\\.)*")?\])+)(?:\(([-\d.,]+)\))?$')


def fits(tags, tests):
    for key, how, value in tests:
        have = tags.get(key)
        if not how and have is None or how == "=" and have != value or how == "!=" and have == value:
            return False
        if how == "~" and (have is None or not re.search(value, have)) or how == "!~" and have is not None and re.search(value, have):
            return False
    return True


HELD = {}


def data(box):
    if box not in HELD:
        HELD.clear()
        HELD[box] = Data(box)
    return HELD[box]


def pick(one, everywhere):
    m = ONE.match(one)
    if not m:
        raise SystemExit("osm_local.py does not understand: " + one[:200])
    kind, tests, box = m.group(1), TEST.findall(m.group(2)), m.group(3)
    s, w, n, e = map(float, (box or everywhere).split(","))
    d = data((w, s, e, n))
    return d, [o for k in (("node", "way", "relation") if kind == "nwr" else (kind,)) for o in d.all[k].values()
               if o.get("tags") and fits(o["tags"], tests) and d.inside(o) and not areas.in_mexico(d.points(o))]


def answer(query):
    """The elements Overpass would send for one of our tools' questions."""
    query = re.sub(r"\s*\n\s*", "", query.strip())
    head = re.match(r"^((?:\[(?:out|timeout|bbox):[^\]]*\])+);", query)
    if not head:
        raise SystemExit("osm_local.py does not understand: " + query[:200])
    everywhere, body = (re.findall(r"\[bbox:([^\]]+)\]", head.group(1)) or [""])[0], query[head.end():]
    if "->.w;" in body:                      # build_routes.py: the roads, all their points, and the gates and fords among those
        one, rest = body.split("->.w;", 1)
        if rest != '.w out body qt;node(w.w)->.n;.n out skel qt;(node.n["barrier"];node.n["ford"];);out body qt;':
            raise SystemExit("osm_local.py does not understand: " + rest[:200])
        d, ways = pick(one, everywhere)
        nodes = d.all["node"]
        used = {i for o in ways for i in o["nodes"]}
        lost = [i for i in used if i not in nodes or "lon" not in nodes[i]]
        if lost:
            raise SystemExit(f"{len(lost)} points of roads are missing from the region file")
        return (ways + [{"type": "node", "id": i, "lon": nodes[i]["lon"], "lat": nodes[i]["lat"]} for i in used]
                + [nodes[i] for i in used if {"barrier", "ford"} & set(nodes[i].get("tags", {}))])
    m = re.match(r"^(.*);out( tags geom| center|);$", body)
    if not m:
        raise SystemExit("osm_local.py does not understand: " + body[:200])
    ones, how = m.group(1), m.group(2).strip()
    if ones.startswith("(") and ones.endswith(";)"):
        ones = ones[1:-2]
    found, d = {}, None
    for one in re.split(r";(?=node|way|nwr)", ones):
        d, some = pick(one, everywhere)
        found.update({(o["type"], o["id"]): o for o in some})
    out = []
    for key in sorted(found):
        o = dict(found[key])
        pts = d.points(o)
        if how == "tags geom":
            o["geometry"] = [{"lon": x, "lat": y} for x, y in pts]
        elif how == "center" and o["type"] != "node" and pts:
            o["center"] = {"lon": (min(p[0] for p in pts) + max(p[0] for p in pts)) / 2, "lat": (min(p[1] for p in pts) + max(p[1] for p in pts)) / 2}
        out.append(o)
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--make"]:
        make(*sys.argv[2:3], states=sys.argv[3:])
    else:
        w, s, e, n = areas.BOX
        found = data((w, s, e, n))
        print(areas.AREA, {k: len(v) for k, v in found.all.items()})
