"""The ground in California's West Mojave that a federal court closed to off-highway recreation (BLM, since March 24, 2026): three rows of layers/permits.json.

    python3 tools/west_mojave.py [--again]      fetch (kept in ~/.cache/trailcheat/west-mojave; --again: anew) and write the rows
    then: tools/check_permits.py, tools/build_sizes.py

BLM's page (https://www.blm.gov/programs/planning-and-nepa/plans-development/california/west-mojave-plan-route-network) closes "all routes in desert tortoise and Lane
Mountain milk-vetch critical habitat" in its West Mojave plan. BLM gives maps (PDF) and no outline to download, so the outline is ours, from the agencies' own records:
  critical habitat (US Fish and Wildlife Service), only the pieces that lie in BLM's "CDCA - West Mojave" ground (the Ivanpah piece near Dumont and the Chuckwalla do not),
  only BLM land (BLM's land records), less the open riding areas BLM names (BLM's riding area records).
Held against BLM's six maps of September 30, 2026: the same pieces. Its edge is told as approximate, and 30 m beside it count as closed (js/permits.js).
"clear": the main roads (our own layers) and the roads San Bernardino County lists as its own there. The county's roads get a row of their own: open to normal traffic, not to
off-highway recreation. BLM's own list has the closed routes too (tools/california.py: "Closed to off-highway riding"): those were never green or in a trip. This adds the reason,
the street-legal vehicles, the ground, and the roads without a BLM record.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from shapely import affinity
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.ops import linemerge, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = os.path.expanduser("~/.cache/trailcheat/west-mojave")
READ = "2026-12-28"                    # the day BLM's page was read: read it again, then change this and LOOK
LOOK = "2027-01-27"
BLM = "https://gis.blm.gov/caarcgis/rest/services/"
HABITAT = "https://services.arcgis.com/QVENGdaPbd4LUkLV/arcgis/rest/services/USFWS_Critical_Habitat/FeatureServer/0"
COUNTY = "https://services.arcgis.com/ZZ0KZXZVmgB1v555/arcgis/rest/services/WEMO_CMRS_Update/FeatureServer/0"
PAGE = "https://www.blm.gov/programs/planning-and-nepa/plans-development/california/west-mojave-plan-route-network"
BOX = (-118.3, 33.8, -115.2, 35.6)
SQUARES = ("ridgecrest", "elmirage", "stoddardvalley", "rasor", "johnsonvalley", "joshuatree")
KX, KY = 91300.0, 110950.0             # metres in a degree here


def ask(url, **q):
    for k in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
                d = json.load(r)
            if "error" not in d:
                return d
            why = d["error"]
        except (OSError, ValueError) as e:
            why = e
        time.sleep(4 * (k + 1))
    raise SystemExit(f"{url}: {why}")


def fetch(name, url, where, fields):
    """Every record, checked against the server's own count."""
    path = os.path.join(KEEP, name + ".json")
    if os.path.exists(path) and "--again" not in sys.argv:
        with open(path) as f:
            return json.load(f)
    q = dict(where=where, geometry=",".join(map(str, BOX)), geometryType="esriGeometryEnvelope", inSR=4326)
    ids = ask(url + "/query", returnIdsOnly="true", f="json", **q).get("objectIds") or []
    count = ask(url + "/query", returnCountOnly="true", f="json", **q)["count"]
    out = []
    for i in range(0, len(ids), 100):
        out += ask(url + "/query", objectIds=",".join(map(str, ids[i:i + 100])), outFields=fields, outSR=4326, returnGeometry="true", f="json")["features"]
    if not count or len(out) != count or any(not f.get("geometry") for f in out):
        raise SystemExit(f"{name}: the server has {count}, {len(out)} came")
    print(f"{name}: {len(out)}")
    os.makedirs(KEEP, exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f)
    return out


def area(f):
    out = None
    for r in f["geometry"]["rings"]:
        p = Polygon(r).buffer(0)
        out = p if out is None else out.symmetric_difference(p)
    return out


def flat(g, back=False):
    return affinity.scale(g, 1 / KX if back else KX, 1 / KY if back else KY, origin=(0, 0))


def ground():
    habitat = unary_union([area(f) for f in fetch("habitat", HABITAT, "comname IN ('Desert tortoise','Lane Mountain milk-vetch')", "comname")]).intersection(box(*BOX))
    riding = fetch("riding", BLM + "transportation/BLM_CA_OHV/FeatureServer/0", "LUP_OHV_DSGNTN='Open' OR LUP_NM LIKE '%West Mojave%' OR OHV_AREA_NM LIKE 'Johnson%'", "OHV_AREA_NM,LUP_NM")
    plan = unary_union([area(f) for f in riding if "West Mojave" in f["attributes"]["LUP_NM"]])
    free = unary_union([area(f) for f in riding if f["attributes"]["OHV_AREA_NM"]])
    mine = unary_union([p for p in habitat.geoms if p.intersection(plan).area > 0.2 * p.area])
    land = unary_union([area(f) for f in fetch("land", BLM + "lands/BLM_CA_Surface_Management_Agency_and_Land_Status/MapServer/0", "LAND_MNGR='BLM'", "LAND_MNGR")])
    shut = flat(mine.intersection(land).difference(free))
    shut = shut.buffer(12).buffer(-12).simplify(12)            # the slits between two records, then fewer points: 12 m, on an edge told as approximate
    return MultiPolygon([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > 20000]) for p in getattr(shut, "geoms", [shut]) if p.area > 20000]), mine


def pairs(g):
    return [[round(x / KX, 5), round(y / KY, 5)] for x, y in g.coords]


def ways(lines, shut):
    near = unary_union(lines).intersection(shut.buffer(40))
    near = linemerge(near) if near.geom_type == "MultiLineString" else near
    return [pairs(g.simplify(5)) for g in getattr(near, "geoms", [near]) if g.length > 5]


def main():
    shut, _ = ground()
    print("closed ground:", round(shut.area / 1e6), "square km,", len(shut.geoms), "pieces")
    county = {}
    for f in fetch("county", COUNTY, "1=1", "ROAD_NAME"):
        g = flat(unary_union([shape({"type": "LineString", "coordinates": p}) for p in f["geometry"]["paths"]]))
        if g.distance(shut) < 40:
            county.setdefault((f["attributes"]["ROAD_NAME"] or "a county road").title(), []).append(g)
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = {a["id"]: a for a in json.load(f)}
    big = []
    for s in SQUARES:
        path = os.path.join(KEEP, s + ".json")
        if not os.path.exists(path) or "--again" in sys.argv:
            with open(path, "w") as f:
                json.dump(ask(f"https://files.trailcheat.com/{areas[s]['from']}roads_added.json"), f)
        with open(path) as f:
            big += [flat(shape(x["geometry"])) for x in json.load(f)["features"] if x["properties"].get("kind") == "main"]
    named = [(n, w) for n in sorted(county) for w in ways(county[n], shut)]
    roads, side, high = [n for n, _ in named], [w for _, w in named], ways(big, shut)
    print("county roads:", sorted(set(roads)))
    rings = [[pairs(p.exterior)] + [pairs(r) for r in p.interiors] for p in shut.geoms]
    print("points of the outline:", sum(len(r) for p in rings for r in p), "| county roads:", len(side), "lines | main roads:", len(high), "lines")
    parts = []                                                 # the boxes around it: one for each part of the desert
    for g in getattr(shut.buffer(1500), "geoms", [shut.buffer(1500)]):
        w, s, e, n = flat(shut.intersection(g), True).bounds
        parts.append([round(w - .0005, 4), round(s - .0005, 4), round(e + .0005, 4), round(n + .0005, 4)])
    around = [min(p[0] for p in parts), min(p[1] for p in parts), max(p[2] for p in parts), max(p[3] for p in parts)]
    print("parts:", parts)
    more = [["BLM: map of the closed routes", "https://www.blm.gov/sites/default/files/docs/2026-03/WEMO_CourtOrder_20260323small.pdf"]]
    source = {"by": "BLM, West Mojave routes and the court order", "link": PAGE, "more": more, "read": READ, "ride": 1}
    alert = "West Mojave: BLM's routes in desert tortoise habitat are closed to off-highway recreation in any vehicle, by court order."
    rows = [
        {"id": "west-mojave-tortoise", "area": "stoddardvalley", "names": ["*"], "box": around, "parts": parts, "shape": rings, "clear": high + side, "highways": len(high),
         "whom": "off-highway recreation, street-legal vehicles too",
         "rules": [["Closed", "Since March 24, 2026 a federal court order closes all BLM routes in this desert tortoise habitat to off-highway recreation in any vehicle, until further notice. "
                              "County roads and highways stay open to normal traffic. The edge used here is approximate: look at BLM's map.", "", LOOK, "look"]],
         "land": ["BLM land"], "alert": [[alert, "", LOOK, "look"]], **source,
         "shut": [{"name": "BLM routes in West Mojave tortoise habitat (court order; our outline is approximate)", "who": "motor", "days": ["", ""], "shape": 1, "bare": 1,
                   # inside the outline, but not BLM land in this map's own land layer (Fort Irwin, a state reserve, two pieces nobody is named for): only the warning there
                   "out": [[-116.8188, 35.0825, -116.8011, 35.1112], [-117.1002, 35.0379, -117.0914, 35.0416], [-117.1179, 35.1693, -117.1001, 35.1853], [-117.7207, 35.2727, -117.7021, 35.2878]]}]},
        {"id": "west-mojave-county-roads", "area": "stoddardvalley", "names": ["*"], "box": None, "way": side, "roads": roads, "tight": 1,
         "rules": [["County road", "A county road: BLM says it stays open to normal traffic, but not for off-highway recreation. "
                                   "Tracks beside it and BLM routes that leave it are closed: a court order closes all BLM routes here to off-highway recreation in any vehicle."]], **source},
    ]
    # The outline of this one is only in a brochure: a box read from BLM's map of September 30, 2026, and the words name the place.
    rand = {"id": "rand-mountains", "area": "ridgecrest", "names": ["*"], "box": [-117.925, 35.265, -117.615, 35.43],
            "rules": [["Permit", "BLM's Rand Mountains Management Area, between Koehn Dry Lake and Randsburg, requires its free permit of every driver of a motor vehicle. It is a page to download and sign. "
                                 "The court's closure of routes in tortoise habitat covers most of this area too."]], "land": ["BLM land"], **source,
            "more": [["BLM: Rand Mountains permit and brochure", "https://www.blm.gov/sites/default/files/docs/2026-03/RandMountainsManagementArea_Brochure_Final_23March2026_saa_508.pdf"]]}
    rows.append(rand)
    xs, ys = [q[0] for w in side for q in w], [q[1] for w in side for q in w]
    rows[1]["box"] = [round(min(xs) - .001, 4), round(min(ys) - .001, 4), round(max(xs) + .001, 4), round(max(ys) + .001, 4)]
    path = os.path.join(ROOT, "layers", "permits.json")
    with open(path) as f:
        text = f.read()
    for r in rows:
        line = json.dumps(r, ensure_ascii=text.isascii())
        line = re.sub(r"(?<=\d), (?=-?[\d.]+\])|(?<=\]), (?=\[)", ",", line)
        old = re.search(r'^\{"id": "' + r["id"] + r'".*?(?=,?$)', text, re.M)
        if old:
            text = text[:old.start()] + line + text[old.end():]
        else:
            text = re.sub(r'^(\{"id": "carrizo-impact-area")', lambda m: line + ",\n" + m.group(1), text, count=1, flags=re.M)
        print(r["id"], len(line) // 1000, "KB", "changed" if old else "new")
    text = re.sub(r'"count": \d+', '"count": %d' % len(json.loads(text)["hikes"]), text, count=1)
    with open(path, "w") as f:
        f.write(text)


if __name__ == "__main__":
    main()
