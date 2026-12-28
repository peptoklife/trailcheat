"""Which trails around Moab are on BLM's list for class 1 electric bicycles (from March 1, 2026).

    python3 tools/ebikes.py --fetch                 BLM's own lines into data/ebikes_moab.geojson
    python3 tools/ebikes.py                         what each trail gets, by name
    python3 tools/ebikes.py --write moab lasal ...  put it on layers/<id>/trails.json without building the square again

build_layers.py calls put() by itself. Each hiking or bicycle trail (never a motor trail: those are ruled by the vehicle) gets "ebike":
  1  on BLM's list: two thirds of it lie on a line of BLM's map
  2  BLM's page names it among the trails that will not allow e-bikes. The page goes before the map: Zephyr is on the map too
  3  a trail on BLM land in the same country that is not on the list. That is all we know: never "forbidden"
  4  BLM has a trail of this name here, but its line fits ours only in part or not at all
layers/permits.json has the words for each (rules with "ebike"), with BLM's page and the day it was read.

Source: BLM Utah, Moab Field Office, "Class 1 E-Bike Trails" (decision DOI-BLM-UT-Y010-2024-0051-EA), the map behind https://www.blm.gov/e-bikes-moab-field-office.
"Access constraints: none, these data are considered public domain"; BLM asks to be named as the source.
"""
import argparse
import collections
import json
import os
import re
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = os.path.join(ROOT, "data", "ebikes_moab.geojson")
URL = "https://services1.arcgis.com/KbxwQRRfWyEYLgp4/arcgis/rest/services/UT_MB_Class_1_Ebike_Trails/FeatureServer/1/query?"
AREAS = ("moab", "greenriverut", "cisco", "lasal")
COUNTRY = (-109.95, 38.35, -109.2, 38.85)      # where BLM's list has its trails (Athena and Kokopelli lie farther out)
NO = re.compile(r"^(?:lower porcupine|porcupine rim|eagle eye|fisher mesa|hidden valley|mill creek rim|old mail trail|zephyr)\b", re.I)      # read on BLM's page, 28 Dec 2026
OTHERS = re.compile(r"\b(?:path|pathway|parkway|pkwy|multiuse|road|rest area|boat ramp)\b", re.I)      # paved ways of the state, the county and the town, and roads
NEW = ("Chain Reaction", "Geiger Grind", "Jackpot", "RADium", "Ready Ore Not", "Up235", "YellowCakeWalk", "Old Highway Road")      # Mud Springs, younger than the list: its own rule
METRES = (87000.0, 111000.0)


def fetch():
    def ask(**q):
        with urllib.request.urlopen(URL + urllib.parse.urlencode({"where": "1=1", **q}), timeout=60) as r:
            return json.load(r)
    count = ask(returnCountOnly="true", f="json")["count"]
    got = ask(outFields="NAME,AREA", outSR=4326, f="geojson")["features"]
    if not count or len(got) != count:
        raise SystemExit(f"BLM has {count} lines, {len(got)} came")
    out = []
    for f in got:
        g = f["geometry"]
        cut = lambda line: [[round(x, 5), round(y, 5)] for x, y, *_ in line]
        g["coordinates"] = cut(g["coordinates"]) if g["type"] == "LineString" else [cut(line) for line in g["coordinates"]]
        out.append({"type": "Feature", "properties": {"name": f["properties"]["NAME"], "system": f["properties"]["AREA"]}, "geometry": g})
    with open(FILE, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f, separators=(",", ":"))
    print(f"{len(out)} lines, {len({f['properties']['name'] for f in out})} names, {os.path.getsize(FILE) / 1e3:.0f} KB")


def plain(name):
    return re.sub(r"[^a-z0-9]", "", re.sub(r"^magnificent 7 - |^the ", "", (name or "").lower()))


def put(feats, area):
    """The same trails, with "ebike" where BLM's list says something about them."""
    if area not in AREAS:
        return feats
    from shapely import affinity
    from shapely.geometry import shape
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    flat = lambda g: affinity.scale(shape(g), *METRES, origin=(0, 0))
    with open(FILE) as f:
        theirs = [(plain(x["properties"]["name"]), flat(x["geometry"])) for x in json.load(f)["features"]]
    near = unary_union([g for _, g in theirs]).buffer(30)
    with open(os.path.join(ROOT, "data", area, "land.geojson")) as f:
        land = [shape(x["geometry"]).buffer(0) for x in json.load(f)["features"] if x["properties"].get("kind") == "BLM land"]
    tree, out = STRtree(land), []
    for f in feats:
        p = {k: v for k, v in f["properties"].items() if k != "ebike"}
        out.append({**f, "properties": p})
        name = p.get("name") or ""
        if p.get("motor") or p.get("vehicle") or OTHERS.search(name) or name in NEW:
            continue
        line, mid = flat(f["geometry"]), shape(f["geometry"]).interpolate(0.5, normalized=True)
        on = line.intersection(near).length / max(line.length, 1)
        ours = any(land[i].contains(mid) for i in tree.query(mid))
        if NO.match(name) and (ours or name.startswith("Lower Porcupine")) and COUNTRY[0] < mid.x < COUNTRY[2] and COUNTRY[1] < mid.y < COUNTRY[3]:
            p["ebike"] = 2
        elif on >= 0.66:
            p["ebike"] = 1
        elif name and any(n.startswith(plain(name)) or plain(name).startswith(n) for n, g in theirs if g.distance(line) < 200):
            if on >= 0.2 or any(n == plain(name) and g.distance(line) < 200 for n, g in theirs):
                p["ebike"] = 4
        elif ours and COUNTRY[0] < mid.x < COUNTRY[2] and COUNTRY[1] < mid.y < COUNTRY[3]:
            p["ebike"] = 3
    return out


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--fetch", action="store_true")
    ask.add_argument("--write", action="store_true")
    ask.add_argument("areas", nargs="*")
    o = ask.parse_args()
    if o.fetch:
        return fetch()
    said = collections.defaultdict(collections.Counter)
    for area in o.areas or AREAS:
        path = os.path.join(ROOT, "layers", area, "trails.json")
        with open(path) as f:
            d = json.load(f)
        d["features"] = put(d["features"], area)
        for f in d["features"]:
            said[f["properties"].get("ebike", 0)][f["properties"].get("name")] += 1
        if o.write:
            with open(path, "w") as f:
                json.dump(d, f, separators=(",", ":"))
    for k in sorted(said):
        if k:
            print(k, sum(said[k].values()), "lines:", ", ".join(f"{n} {c}" for n, c in sorted(said[k].items(), key=str)))
    with open(FILE) as f:
        named = {x["properties"]["name"] for x in json.load(f)["features"]}
    ours = {plain(n) for n in said[1] | said[4] | said[2]}
    print("On BLM's map and not found by name here:", ", ".join(sorted(n for n in named if plain(n) not in ours)))


if __name__ == "__main__":
    main()
