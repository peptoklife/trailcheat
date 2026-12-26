"""Buildings a ski map lacks. OpenStreetMap leaves many out at ski areas; the national list has most of them.

    python3 tools/ski_buildings.py <slug> [--look]

Outlines: USA Structures (FEMA and Oak Ridge National Laboratory, CC BY 4.0: keep the credit on the page). A building OpenStreetMap already has stays as it is.
One that stands where a lift has its station is left out: tools/ski_cable.js draws that. The list was made from photos by a computer and is
sometimes wrong (a parked machine, a pile of gravel): run --look first, which draws every new outline in red on the page's own photo, and
put the wrong ones in WRONG. Heights are the list's own where it has them, else a guess from the size, as for the others.
After it: python3 tools/import_ski.py --towers, so the lifts and the page's worker know.
"""
import argparse
import json
import math
import os
import urllib.parse
import urllib.request
import warnings

import numpy as np
import storage
from shapely.geometry import LineString, Polygon, mapping, shape
from shapely.ops import transform

warnings.filterwarnings("ignore", category=DeprecationWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0/query"
CREDIT = "Some outlines: USA Structures (FEMA, ORNL), CC BY 4.0. "
ON_PAGE = ' Some buildings: USA Structures (FEMA, ORNL), <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.'
LOOK = os.path.expanduser("~/.cache/trailcheat/ski-buildings")
# Looked at on the photo and not a building, or not sure: a point inside each.
WRONG = {"bogus-basin": [(-116.10507, 43.76517), (-116.10319, 43.76373), (-116.10892, 43.76661), (-116.10177, 43.76496)],
         "mt-bachelor": [(-121.66081, 43.99217), (-121.68180, 43.99433), (-121.67392, 44.00287), (-121.66615, 43.99580), (-121.67959, 43.99016)],
         "mammoth-mountain": [(-119.03874, 37.65097), (-119.03023, 37.64210), (-119.03501, 37.64077), (-118.99672, 37.64596), (-119.00049, 37.64334),
          (-119.04350, 37.64619), (-119.03283, 37.63486), (-118.99040, 37.64690), (-119.02717, 37.65186), (-119.01698, 37.64319),
          (-119.04273, 37.64709), (-119.03680, 37.64248), (-119.03534, 37.64032), (-119.04095, 37.65139), (-119.03971, 37.65088),
          (-118.99901, 37.64871), (-119.02456, 37.64999), (-119.02341, 37.64139), (-119.04382, 37.64615), (-118.98947, 37.63785),
          (-119.03162, 37.64120), (-119.04152, 37.65144), (-118.99576, 37.64934), (-119.02075, 37.64258), (-119.00492, 37.64737),
          (-119.03287, 37.63468)],
         "northstar": [(-120.11931, 39.26015), (-120.13973, 39.25460), (-120.12633, 39.27164), (-120.12788, 39.26669), (-120.12485, 39.27465),
          (-120.12653, 39.27159), (-120.12351, 39.26432), (-120.12386, 39.27451), (-120.12490, 39.27059), (-120.12796, 39.27148),
          (-120.12154, 39.26429), (-120.12649, 39.27176)],
         "whitefish-mountain": [(-114.36474, 48.48125), (-114.35557, 48.48376), (-114.35337, 48.48379), (-114.35347, 48.48392),
          (-114.34158, 48.50252), (-114.35201, 48.48052), (-114.36799, 48.48222), (-114.35407, 48.48226), (-114.34209, 48.49253),
          (-114.34806, 48.48256), (-114.34773, 48.48260), (-114.35599, 48.48439), (-114.34885, 48.48051), (-114.36727, 48.48132),
          (-114.35737, 48.48057), (-114.34332, 48.49930), (-114.34772, 48.48240)],
         "snowbasin": [(-111.86868, 41.20018), (-111.85216, 41.20994), (-111.85952, 41.21650), (-111.85947, 41.20776), (-111.85977, 41.19941),
          (-111.88197, 41.19981), (-111.85840, 41.19718), (-111.86395, 41.21693), (-111.85968, 41.21676), (-111.85435, 41.22162)],
         "schweitzer": [(-116.62481, 48.36672), (-116.61916, 48.36558), (-116.62053, 48.36819), (-116.61404, 48.38138), (-116.60677, 48.38263),
          (-116.64463, 48.36648), (-116.63518, 48.37976), (-116.63242, 48.36442), (-116.61593, 48.36399)]}

# How far from a lift or run (metres) a building may stand: 600, but less where a town of houses reaches the runs
NEAR = {"mammoth-mountain": 150, "northstar": 150, "whitefish-mountain": 150, "schweitzer": 150}


def ask(box):
    """Every outline in the box, checked against the server's own count: an empty answer can hide an error."""
    q = dict(where="1=1", geometry=",".join(map(str, box)), geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects")
    def get(**more):
        with urllib.request.urlopen(LIST + "?" + urllib.parse.urlencode({**q, **more}), timeout=60) as r:
            d = json.load(r)
        if "error" in d:
            raise SystemExit(f"the building list answered with an error: {d['error']}")
        return d
    count, out = get(returnCountOnly="true", f="json")["count"], []
    while len(out) < count:
        got = get(outFields="OBJECTID,HEIGHT", outSR=4326, orderByFields="OBJECTID", resultOffset=len(out), resultRecordCount=1000, f="geojson")["features"]
        if not got:
            raise SystemExit(f"only {len(out)} of {count} buildings came")
        out += got
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--look", action="store_true", help="only draw what would be added on the photo, change nothing")
    a = ap.parse_args()
    data = os.path.join(ROOT, "ski", a.slug, "data")
    def load(name):
        with open(os.path.join(data, name), encoding="utf-8") as f:
            return json.load(f)
    built, lifts, runs = json.loads(storage.big(a.slug, "data/buildings.geojson")), load("lifts.geojson")["features"], load("runs.geojson")["features"]
    lon, lat = lifts[0]["geometry"]["coordinates"][0][:2]
    kx, ky = 111320 * math.cos(math.radians(lat)), 111000
    metres = lambda g: transform(lambda x, y, z=None: ((x - lon) * kx, (y - lat) * ky), g)
    back = lambda g: transform(lambda x, y: (np.round(x / kx + lon, 7), np.round(y / ky + lat, 7)), g)
    old = [f for f in built["features"] if "usa" not in f["properties"]]
    have = [metres(shape(f["geometry"])) for f in old]
    area = [metres(shape(f["geometry"])) for f in lifts + runs]
    stations = []
    for f in lifts:
        c, t = f["geometry"]["coordinates"], f["properties"].get("type", "")
        if "arpet" in t:
            continue
        n = f["properties"].get("seats")
        long = 26 if "ondola" in t or "ram" in t else 4.5 if not n else 21 if "igh-speed" in t or n >= 8 else 10      # as kind() in ski_cable.js
        for p, q in ((c[0], c[1]), (c[-1], c[-2])):
            line = metres(LineString([p[:2], q[:2]]))
            stations.append(LineString([line.interpolate(0), line.interpolate(min(long, line.length))]).buffer(4))
    ends = [p for g in area for p in (g.bounds,)]
    box = (min(p[0] for p in ends) / kx + lon - 0.002, min(p[1] for p in ends) / ky + lat - 0.002, max(p[2] for p in ends) / kx + lon + 0.002, max(p[3] for p in ends) / ky + lat + 0.002)
    wrong = [metres(shape({"type": "Point", "coordinates": p})) for p in WRONG.get(a.slug, [])]
    new, at_lift, away = [], 0, 0
    for f in ask(box):
        g = metres(shape(f["geometry"]))
        for g in getattr(g, "geoms", [g]):
            g = Polygon(g.exterior).buffer(0)
            if g.geom_type != "Polygon" or g.area < 20 or any(g.distance(h) < 4 for h in have) or any(g.distance(p) < 6 for p in wrong):
                continue
            if g.area < 400 and any(g.distance(s) < 1 for s in stations):
                at_lift += 1
                continue
            if min(g.distance(r) for r in area) > NEAR.get(a.slug, 600):          # the next town is not the ski area
                away += 1
                continue
            new.append((g, f["properties"].get("HEIGHT")))
    print(f"{a.slug}: {sum(f['properties']['k'] == 'wall' for f in old)} mapped, {len(new)} more in the national list, {at_lift} left to the lift stations, {away} too far away")
    if a.look:
        look(a.slug, new, have, back)
        return
    for g, h in new:
        # As the ski project draws its buildings: walls, then a roof of thin steps, each a bit smaller
        h = h if h and 2 < h < 60 else 4 if g.area < 60 else 6 if g.area < 250 else 7.5
        near = math.sqrt(g.area) / 2
        top = min(3, near * 0.45, h / 2)
        put = [(g, 0, h - top, "wall")]
        for i in range(6):
            put.append((g.buffer(0.5 if i == 0 else -near * 0.8 * i / 6, join_style=2), h - top + top * i / 6, h - top + top * (i + 1) / 6, "roof"))
        for q, lo, hi, k in put:
            for q in getattr(q, "geoms", [q]):
                if not q.is_empty and q.area > 0.5:
                    old.append({"type": "Feature", "properties": {"k": k, "lo": round(lo, 2), "hi": round(hi, 2), "usa": 1}, "geometry": mapping(back(q))})
    built["features"] = old
    built["attribution"] = built["attribution"].replace(CREDIT, "").replace("Heights", CREDIT + "Heights", 1) if new else built["attribution"].replace(CREDIT, "")
    page = os.path.join(ROOT, "ski", a.slug, "index.html")
    with open(page, encoding="utf-8") as f:
        html = f.read().replace(ON_PAGE, "")
    if new:
        if html.count("Elevation: USGS.") != 1:
            raise SystemExit("no place found for the credit: the ski page has changed")
        html = html.replace("Elevation: USGS.", "Elevation: USGS." + ON_PAGE)
    text = json.dumps(built, ensure_ascii=False, separators=(",", ":"))
    if storage.far(a.slug):
        storage.change(a.slug, "data/buildings.geojson", text, html)
        return
    with open(page, "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(data, "buildings.geojson"), "w", encoding="utf-8") as f:
        f.write(text)


def look(slug, new, have, back):
    from PIL import Image, ImageDraw
    from io import BytesIO
    photo = next((p for p in (os.path.join(ROOT, "ski", slug, "photo"), os.path.join(storage.STAGE, storage.far(slug), "photo")) if os.path.isdir(p)), "")
    z = max(int(d) for d in os.listdir(photo) if d.isdigit()) if photo else 17          # 17: the closest of every map so far
    n, size, shots = 2 ** z, 420, []
    def spot(x, y):
        return (x + 180) / 360 * n * 512, (1 - math.asinh(math.tan(math.radians(y))) / math.pi) / 2 * n * 512
    for g, _ in new:
        c = back(g).centroid
        x0, y0 = (int(v) - 105 for v in spot(c.x, c.y))
        im = Image.new("RGB", (210, 210), "#888")
        for x in range(x0 // 512, (x0 + 210) // 512 + 1):
            for y in range(y0 // 512, (y0 + 210) // 512 + 1):
                for ext in ("webp", "jpg", "png"):
                    p = storage.big(slug, f"photo/{z}/{x}/{y}.{ext}")
                    if p:
                        im.paste(Image.open(BytesIO(p)).convert("RGB").resize((512, 512)), (x * 512 - x0, y * 512 - y0))
        im = im.resize((size, size), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for shapes, color in ((have, "#00e05a"), ([q for q, _ in new], "#ff2020")):
            for q in shapes:
                if q.distance(g) < 120 and q.geom_type == "Polygon":
                    pts = [spot(*p) for p in back(q).exterior.coords]
                    d.line([((x - x0) * 2, (y - y0) * 2) for x, y in pts], fill=color, width=2)
        d.text((6, 6), f"{len(shots)}: {c.x:.5f},{c.y:.5f}", fill="#000", stroke_width=2, stroke_fill="#fff")
        shots.append(im)
    os.makedirs(LOOK, exist_ok=True)
    for page in range(0, len(shots), 20):
        part = shots[page:page + 20]
        sheet = Image.new("RGB", (5 * (size + 6), -(-len(part) // 5) * (size + 6)), "white")
        for i, im in enumerate(part):
            sheet.paste(im, (i % 5 * (size + 6), i // 5 * (size + 6)))
        out = os.path.join(LOOK, f"{slug}-{page // 20}.png")
        sheet.save(out)
        print(out)


if __name__ == "__main__":
    main()
