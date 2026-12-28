"""The tall buildings of a city as solid shapes for the 3D view -> layers/<id>/buildings.json

    AREA=boise python3 tools/build_city_buildings.py --fetch      bring the lidar squares (slow server: one at a time, goes on where it stopped)
    AREA=boise python3 tools/build_city_buildings.py              build the file, print what was drawn and what was left out and why
    AREA=boise python3 tools/build_city_buildings.py --look DIR   also a picture of every building from the lidar, to check by eye

Then python3 tools/build_layers.py is NOT needed: this tool lists the file in layers/areas.json itself. Run tools/build_sizes.py last.

Which buildings: over about five floors (LOW, 18 m to a roof of some size). Nothing is guessed:
- Outlines: OpenStreetMap (ODbL), and USA Structures (FEMA and Oak Ridge National Laboratory, CC BY 4.0) where OpenStreetMap has none.
- Heights and steps (a tower on a wide base): USGS 3DEP lidar, public domain, top of the roof less the ground around the building.
- A building put up after the lidar flight: the height OpenStreetMap gives, else its number of floors times the middling height of
  a floor in the same city, worked out from the buildings that have both (apartments apart from the rest). Such a building carries "s": "floors", and a tap says "about".
- None of these: left out, and listed.
No addresses, uses or owners are kept, and no building is named or called a home: write() stops if anything outside KEYS slips in.

MapLibre seats a block on the ground under the block's middle, so heights are measured from the lidar ground at that same point.
Needs numpy, scipy, shapely, pyproj, laspy and lazrs, and the osmium command. The state files of OpenStreetMap: see tools/osm_local.py.
Raw lidar is not kept: each square becomes a small height picture in ~/.cache/trailcheat/lidar/.
"""
import concurrent.futures
import http.client
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request

import numpy as np
from pyproj import Transformer
from scipy import ndimage
import shapely
from shapely import GEOSException, STRtree, affinity, contains_xy
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.ops import transform, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~/.cache/trailcheat")
AREA = os.environ.get("AREA", "")

# A new city: its boxes (west, south, east, north), the state file of OpenStreetMap, the lidar project as The National Map names it ("lidar") or as the fast store does ("store"), the year it
# was flown and its UTM zone. A box covers the places that have tall buildings, not the whole city: every square kilometre is about 75 MB.
CITIES = {
    "boise": {"osm": "idaho", "lidar": "ID_SouthernGaps_2_D23", "year": 2023, "utm": 26911, "boxes": [
        ("Downtown and the university", (-116.2172, 43.5975, -116.1862, 43.6230)),
        ("West side", (-116.2620, 43.6040, -116.2540, 43.6135)),
        ("West Boise", (-116.2800, 43.5890, -116.2735, 43.5945)),
        ("Meridian, along the freeway", (-116.3600, 43.6005, -116.3480, 43.6120)),
        ("Airport", (-116.2205, 43.5550, -116.2185, 43.5570))]},
    "pikespeak": {"osm": "colorado", "store": "CO_Eastern_ElPaso_2018", "year": 2018, "utm": 26913, "boxes": [      # Colorado Springs
        ("Downtown", (-104.8340, 38.8220, -104.8120, 38.8420))]},
    "cedropeak": {"osm": "new-mexico", "store": "NM_MRCOG_B1_2018", "year": 2018, "utm": 26913, "boxes": [          # Albuquerque
        ("Downtown and the university", (-106.6620, 35.0760, -106.6200, 35.0980)),
        ("Uptown", (-106.5880, 35.0950, -106.5620, 35.1120))]},
    "evergreen": {"osm": "colorado", "store": "CO_DRCOG_2_2020", "year": 2020, "utm": 26913, "boxes": [             # Denver
        ("Downtown", (-105.0220, 39.7220, -104.9650, 39.7720)),
        ("Cherry Creek", (-104.9650, 39.7060, -104.9340, 39.7220)),
        ("The university", (-104.9700, 39.6700, -104.9550, 39.6880)),
        ("South, along the freeway", (-104.9120, 39.5980, -104.8820, 39.6600))]},
    "redrocknv": {"osm": "nevada", "store": "NV_ClarkCo_2_B22", "year": 2022, "utm": 26911, "boxes": [              # Las Vegas
        ("The Strip, south", (-115.2010, 36.0800, -115.1360, 36.1180)),
        ("The Strip, north", (-115.2010, 36.1180, -115.1360, 36.1500)),
        ("Downtown", (-115.1720, 36.1500, -115.1330, 36.1810)),
        ("South, along the freeway", (-115.1800, 35.9950, -115.1680, 36.0130)),
        ("Summerlin", (-115.2960, 36.1630, -115.2880, 36.1700)),
        ("Whitney Ranch", (-115.0940, 36.0190, -115.0890, 36.0240))]},
    "phoenix": {"osm": "arizona", "store": "AZ_MaricopaPinal_1_2020", "year": 2020, "utm": 26912, "boxes": [        # Phoenix up to the map area's edge, and Tempe
        ("Phoenix, downtown", (-112.0900, 33.4320, -112.0550, 33.4649)),
        ("The airport", (-112.0040, 33.4320, -111.9820, 33.4400)),
        ("Tempe", (-111.9580, 33.4020, -111.9010, 33.4649))]},
    "lakepleasant": {"osm": "arizona", "store": "AZ_MaricopaPinal_1_2020", "year": 2020, "utm": 26912, "boxes": [   # Phoenix north of that edge, and Scottsdale
        ("Phoenix, midtown", (-112.0900, 33.4651, -112.0550, 33.5160)),
        ("Camelback", (-112.0340, 33.5030, -112.0140, 33.5130)),
        ("Scottsdale", (-111.9380, 33.4830, -111.9180, 33.5100)),
        ("Grand Canyon University", (-112.1270, 33.5050, -112.1110, 33.5210))]},
    "tucson": {"osm": "arizona", "store": "AZ_PimaCo_2_2021", "year": 2021, "utm": 26912, "boxes": [
        ("Downtown", (-110.9880, 32.2140, -110.9620, 32.2430)),
        ("The university", (-110.9620, 32.2270, -110.9400, 32.2440)),
        ("East Broadway", (-110.9090, 32.2170, -110.8800, 32.2380))]},
    "estacada": {"osm": "oregon", "lidar": "OR_PortlandMetro_1_B24", "year": 2024, "utm": 26910, "square": 750, "boxes": [              # Portland
        ("Downtown and both sides of the river", (-122.7050, 45.4880, -122.6450, 45.5480))]},
    "asheville": {"osm": "north-carolina", "store": "NC_Phase5_Buncombe_2017", "year": 2017, "utm": 26917, "boxes": [
        ("Downtown", (-82.5690, 35.5850, -82.5450, 35.6030)),
        ("The hospital", (-82.5560, 35.5700, -82.5450, 35.5800))]},
    "royalblue": {"osm": "tennessee", "store": "USGS_LPC_TN_Eastern_2_16_B16_Del2_2016_LAS_2017", "year": 2016, "utm": 26917, "boxes": [   # Knoxville
        ("Downtown and the university", (-83.9480, 35.9380, -83.9080, 35.9740))]},
    "spokane": {"osm": "washington", "store": "WA_NorthEast_2_B22", "year": 2022, "utm": 26911, "boxes": [
        ("Downtown", (-117.4400, 47.6480, -117.4001, 47.6700))]},
    "truckee": {"osm": "nevada", "store": "USGS_LPC_NV_Reno_Carson_QL1_2017_LAS_2018", "year": 2017, "utm": 26911, "boxes": [
        ("Reno, downtown", (-119.8260, 39.5100, -119.8001, 39.5445))]},
    "reno": {"osm": "nevada", "store": "USGS_LPC_NV_Reno_Carson_QL1_2017_LAS_2018", "year": 2017, "utm": 26911, "boxes": [
        ("Reno, the east side", (-119.7999, 39.4870, -119.7650, 39.5350))]},
    "saltlakecity": {"osm": "utah", "lidar": "UT_2023_SaltLakeCo_1_C24", "year": 2023, "utm": 26912, "boxes": [
        ("Downtown", (-111.9180, 40.7500, -111.8680, 40.7840)),
        ("The university", (-111.8580, 40.7565, -111.8325, 40.7742)),
        ("Sugar House", (-111.8640, 40.7225, -111.8520, 40.7265)),
        ("Murray", (-111.8935, 40.6565, -111.8890, 40.6625)),
        ("Airport", (-111.9860, 40.7960, -111.9852, 40.7968))]},
}
# Still a building site when the lidar was flown, and OpenStreetMap does not say when it opened: what the laser saw there is not the building.
LATER = {"a985758940": 2025,                # opened in May 2025 (Wikipedia)
         "a2638358742": 2021}               # opened in the fall of 2021 (its developer's page), the flight was in November 2020
# Small roofs full of machines that measure as rough as a tree, looked at one by one: three in Asheville.
ROOFS = {"a758940560", "a980471272", "a980897056"}
LOW = 18.0               # metres: about five floors and a roof
STEP = 3.5               # a roof this much higher than the one around it is a step of its own
CELL = 0.5
NOISE = (7, 18)          # classes of points a flight calls noise: see solid()
FLOORS = 6               # with no height at all: more than five floors
CLOSE = 1                # files at a time from the USGS server
ROOM = 30e9              # bytes that must stay free on the disk
KEYS = {"b", "h", "c", "t", "s", "f", "x", "y"}      # all that a block may carry: never a name
NOT_CITY = {"industrial", "warehouse", "silo", "storage_tank", "digester", "construction", "ruins", "roof", "grandstand", "bridge"}
HOMES = {"apartments", "residential", "dormitory"}
SMALL = {"house", "detached", "semidetached_house", "garage", "garages", "shed", "carport", "bungalow", "hut", "cabin", "static_caravan", "terrace"}
ABOUT = "Outlines: © OpenStreetMap contributors, ODbL 1.0 (this file stays under it); USA Structures (FEMA, ORNL), CC BY 4.0. Heights: USGS 3DEP lidar; where a flight could not measure one, OpenStreetMap or the number of floors."
TNM = "https://tnmaccess.nationalmap.gov/api/v1/products?"
STORE = "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/"
FEMA = "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0/query?"


def ask(url, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                d = json.load(r)
            if "error" in d:
                raise ValueError(d["error"])
            return d
        except (OSError, http.client.HTTPException, ValueError) as e:
            if n == tries - 1:
                raise SystemExit(f"no answer from {url.split('?')[0]}: {e}")
            time.sleep(min(30, 5 * (n + 1)))


# ---- Lidar ------------------------------------------------------------------------------------------------------------------------
def squares(city):
    """The lidar files under the boxes, in the order of the boxes: {name: (address, bytes)}. Asked a piece at a time and kept: the index often fails on more."""
    path = os.path.join(folder(city), "index.json")
    kept = {}
    if os.path.exists(path):
        with open(path) as f:
            kept = json.load(f)
    out = {}
    for _, (w, s, e, n) in city["boxes"]:
        across, up = math.ceil((e - w) / 0.02), math.ceil((n - s) / 0.02)
        for i in range(across * up):
            x, y = i % across, i // across
            b = [round(v, 5) for v in (w + (e - w) * x / across, s + (n - s) * y / up, w + (e - w) * (x + 1) / across, s + (n - s) * (y + 1) / up)]
            key = ",".join(map(str, b))
            if key not in kept:
                d = ask(TNM + urllib.parse.urlencode({"datasets": "Lidar Point Cloud (LPC)", "bbox": key, "max": 500}), 15)
                if d["total"] > len(d["items"]):
                    raise SystemExit("the index gave only part of its list: " + key)
                kept[key] = {}
                for t in d["items"]:
                    m = re.search(r"/%s/LAZ/([^/]+)\.laz$" % re.escape(city["lidar"]), t["downloadURL"])
                    q = t["boundingBox"]
                    if m and q["minX"] < b[2] and q["maxX"] > b[0] and q["minY"] < b[3] and q["maxY"] > b[1]:
                        kept[key][m[1]] = (t["downloadURL"], t["sizeInBytes"])
                with open(path, "w") as f:
                    json.dump(kept, f)
            out.update(kept[key])
    if not out:
        raise SystemExit("The National Map lists no such lidar here: check the project's name")
    return out


def folder(city):
    p = os.path.join(HOME, "lidar", city.get("store") or city["lidar"])
    os.makedirs(p, exist_ok=True)
    return p


def room():
    if shutil.disk_usage(HOME).free < ROOM:
        raise SystemExit("less than 30 GB free on the disk: stopped, the next run goes on from here")


def bring(url, size, path):
    """One file, going on where an earlier try stopped."""
    for n in range(40):
        have = os.path.getsize(path) if os.path.exists(path) else 0
        if have == size:
            return
        if have > size:
            os.remove(path)
            have = 0
        try:
            q = urllib.request.Request(url, headers={"Range": f"bytes={have}-"} if have else {})
            with urllib.request.urlopen(q, timeout=60) as r, open(path, "ab" if r.status == 206 else "wb") as f:
                if r.status == 206 and r.headers.get("Content-Range") != f"bytes {have}-{size - 1}/{size}":
                    raise SystemExit("the lidar server sent another piece than was asked for: " + url)
                while chunk := r.read(1 << 18):
                    f.write(chunk)
        except (OSError, http.client.HTTPException):
            time.sleep(min(60, 3 * (n + 1)))
    if os.path.getsize(path) != size:
        raise SystemExit("the lidar server gave up on " + os.path.basename(path))


def picture(laz, out, utm):
    """One square of points as two height pictures: the highest point in each half metre, and the lowest ground point in each metre."""
    import laspy
    l = laspy.read(laz)
    crs = l.header.parse_crs()
    units = {a.unit_name for c in ([crs] if crs and not crs.sub_crs_list else (crs.sub_crs_list if crs else [])) for a in c.axis_info}
    if not units or units - {"metre", "meter"}:
        raise SystemExit(f"lidar in {units}: only metres are understood")
    if crs.sub_crs_list[0].utm_zone[:-1] != str(utm)[-2:]:
        raise SystemExit("the lidar lies in UTM zone " + crs.sub_crs_list[0].utm_zone)
    x, y, z, c = (np.asarray(v) for v in (l.x, l.y, l.z, l.classification))
    e0, n0 = math.floor(x.min()), math.floor(y.min())
    wide = math.ceil(max(x.max() - e0, y.max() - n0))

    def grid(keep, cell, lowest):
        k = int(wide / cell)
        i, j = ((x[keep] - e0) / cell).astype(int), ((y[keep] - n0) / cell).astype(int)
        ok = (i >= 0) & (i < k) & (j >= 0) & (j < k)
        a = np.full((k, k), np.inf if lowest else -np.inf)
        (np.minimum if lowest else np.maximum).at(a, (j[ok], i[ok]), z[keep][ok])
        a[~np.isfinite(a)] = np.nan
        return a.astype("f4")
    withheld = np.asarray(l.withheld).astype(bool)
    np.savez_compressed(out, at=[e0, n0], top=grid(~np.isin(c, NOISE) & ~withheld, CELL, False), high=grid(np.isin(c, NOISE) | withheld, CELL, False), ground=grid((c == 2) & ~withheld, 1.0, True))


# The same lidar in one tree of small files (Entwine Point Tiles) in USGS's public store: many times faster, but it lacks the newest flights.
def store(city):
    import laspy
    base, count = STORE + city["store"], {}

    def get(path):
        for n in range(6):
            try:
                with urllib.request.urlopen(f"{base}/{path}", timeout=60) as r:
                    return r.read()
            except (OSError, http.client.HTTPException) as e:
                if n == 5 or getattr(e, "code", 0) in (403, 404):
                    raise SystemExit(f"the lidar store gave no {path}: {e}")
                time.sleep(2 * (n + 1))

    about = json.loads(get("ept.json"))
    west, south, _, east, north, _ = about["bounds"]
    if about["srs"].get("horizontal") != "3857" or about["dataType"] != "laszip":
        raise SystemExit("the lidar store holds this project in another form than this tool reads")
    web, back = Transformer.from_crs(4326, 3857, always_xy=True), Transformer.from_crs(3857, city["utm"], always_xy=True)
    to = Transformer.from_crs(4326, city["utm"], always_xy=True)
    count.update(json.loads(get("ept-hierarchy/0-0-0-0.json")))

    def nodes(key, box):
        """Every file of the tree that touches the box, from the coarse ones down: together they hold all points."""
        d, i, j, k = key
        size = (east - west) / 2 ** d
        w, s = west + i * size, south + j * size
        name = "-".join(map(str, key))
        if name not in count or w > box[2] or w + size < box[0] or s > box[3] or s + size < box[1]:
            return
        if count[name] == -1:                  # the list goes on in a file of its own
            count.update(json.loads(get(f"ept-hierarchy/{name}.json")))
        if count[name] > 0:
            yield name
        for n in range(8):
            yield from nodes((d + 1, 2 * i + (n & 1), 2 * j + (n >> 1 & 1), 2 * k + (n >> 2)), box)

    for title, b in city["boxes"]:
        done = os.path.join(folder(city), "_".join(map(str, b)) + ".npz")
        if os.path.exists(done):
            continue
        x0, y0, x1, y1 = web.transform_bounds(*b)
        room()
        todo = list(nodes((0, 0, 0, 0), (x0 - 80, y0 - 80, x1 + 80, y1 + 80)))
        e0, n0, e1, n1 = to.transform_bounds(*b)
        e0, n0, e1, n1 = math.floor(e0) - 50, math.floor(n0) - 50, math.ceil(e1) + 50, math.ceil(n1) + 50
        top = np.full((round((n1 - n0) / CELL), round((e1 - e0) / CELL)), -np.inf, "f4")
        high = np.full(top.shape, -np.inf, "f4")
        low = np.full((n1 - n0, e1 - e0), np.inf, "f4")
        lock = threading.Lock()

        def one(name):
            l = laspy.read(io.BytesIO(get(f"ept-data/{name}.laz")))
            x, y = back.transform(np.asarray(l.x), np.asarray(l.y))
            z, c = np.asarray(l.z).astype("f4"), np.asarray(l.classification)
            here = (x >= e0) & (x < e1) & (y >= n0) & (y < n1)
            noise = np.isin(c, NOISE) | np.asarray(l.withheld).astype(bool)
            for a, keep, cell, best in ((top, here & ~noise, CELL, np.maximum), (high, here & noise, CELL, np.maximum), (low, here & ~noise & (c == 2), 1.0, np.minimum)):
                i, j = ((x[keep] - e0) / cell).astype(int), ((y[keep] - n0) / cell).astype(int)
                with lock:
                    best.at(a, (j, i), z[keep])

        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            list(pool.map(one, todo))
        for a in (top, high, low):
            a[~np.isfinite(a)] = np.nan
        metre = true_height(low, e0, n0, city)
        top, high, low = top * metre, high * metre, low * metre
        np.savez_compressed(done[:-4] + ".tmp.npz", at=[e0, n0], top=top, high=high, ground=low)
        os.replace(done[:-4] + ".tmp.npz", done)
        print("have", title, len(todo), "files", flush=True)


def true_height(low, e0, n0, city):
    """How many metres one unit of these heights is. The store does not say: compare the ground with USGS's own elevation at five spots. Counted from
    the ellipsoid it may be some 30 m off, so near sea level feet and metres cannot be told apart: the tool then stops."""
    J, I = np.nonzero(np.isfinite(low))
    if not J.size:
        return 1.0                             # no ground at all: nothing here can be measured, whatever the unit
    back, fits = Transformer.from_crs(city["utm"], 4326, always_xy=True), []
    for part in (0.1, 0.3, 0.5, 0.7, 0.9):
        j, i = J[int(J.size * part)], I[int(J.size * part)]
        lon, lat = back.transform(e0 + i + 0.5, n0 + j + 0.5)
        true = float(ask(f"https://epqs.nationalmap.gov/v1/json?x={lon:.6f}&y={lat:.6f}&units=Meters&wkid=4326")["value"])
        fits.append([abs(low[j, i] * u - true) < 60 for u in (1.0, 0.3048)])
    metre, foot = (sum(f) >= n for f, n in zip(zip(*fits), (4, 5)))
    if metre == foot:
        raise SystemExit("the unit of the heights in the lidar store is not clear: look at the project's own description")
    return 1.0 if metre else 0.3048


def corner(name):
    """South-west corner of a lidar file, from its name: ...10TER000522750005037000."""
    m = re.search(r"(\d{9})(\d{9})$", name)
    return float(m[1]), float(m[2])


def fetch(city):
    if "store" in city:
        store(city)
        return

    def one(item):
        key, (url, size) = item
        done = os.path.join(folder(city), key + ".npz")
        if not os.path.exists(done):
            room()
            laz = done[:-4] + ".laz"
            bring(url, size, laz)
            try:
                picture(laz, done[:-4] + ".tmp.npz", city["utm"])
            except Exception:
                os.remove(laz)                 # damaged, or changed on the server half way: the next run starts it afresh
                raise
            os.replace(done[:-4] + ".tmp.npz", done)
            os.remove(laz)
            print("have", os.path.basename(done), flush=True)
    todo = squares(city)
    if "square" in city:                       # a slow server: only the squares that hold a building over five floors on record
        to, hold = Transformer.from_crs(4326, city["utm"], always_xy=True), set()
        for g, p in outlines(city, to)[0]:
            if number(p.get("building:levels")) >= FLOORS or number(p.get("height")) >= LOW:
                hold |= {n for n in todo if g.distance(box(*(c := corner(n)), c[0] + city["square"], c[1] + city["square"])) < 15}
        todo = {n: v for n, v in todo.items() if n in hold}
        with open(os.path.join(folder(city), "wanted.json"), "w") as f:
            json.dump(sorted(todo), f)
    print(len(todo), "lidar squares,", round(sum(s for _, s in todo.values()) / 1e6), "MB", flush=True)
    with concurrent.futures.ThreadPoolExecutor(CLOSE) as pool:
        list(pool.map(one, todo.items()))


def solid(top, high):
    """Where points that the flight calls noise are a roof after all, as on every tower over 50 m in Reno 2017: a patch without holes, level or evenly
    sloped, at least five metres across and 60 square metres. Birds, haze and a crane's arm are none of these."""
    m = np.isfinite(high) & ~(high < np.nan_to_num(top, nan=-1e9) + 3)
    if not m.any():
        return m
    share = ndimage.uniform_filter(m.astype("f4"), 9)
    z = np.where(m, high - np.nanmedian(high[m]), 0).astype("f8")
    mean = ndimage.uniform_filter(z, 9) / np.maximum(share, 1e-6)
    rough = np.sqrt(np.maximum(ndimage.uniform_filter(z * z, 9) / np.maximum(share, 1e-6) - mean ** 2, 0))
    good = ndimage.binary_opening(ndimage.binary_closing(m, iterations=2) & (share > 0.45) & (rough < 2.5), np.ones((10, 10)))
    n, count = ndimage.label(good)
    size = np.bincount(n.ravel()) * CELL ** 2
    size[0] = 0
    return ndimage.binary_dilation(size[n] >= 60, iterations=4) & m


class Heights:
    def __init__(self, city):
        self.tiles, self.kept = [], 0.0
        need = {"_".join(map(str, b)) for _, b in city["boxes"]} if "store" in city else set(squares(city)) if os.path.exists(os.path.join(folder(city), "index.json")) else set()
        if "square" in city:
            with open(os.path.join(folder(city), "wanted.json")) as f:
                need = set(json.load(f))
        gone = [n for n in sorted(need) if not os.path.exists(os.path.join(folder(city), n + ".npz"))]
        if gone and "--partly" not in sys.argv:
            raise SystemExit(f"{len(gone)} of {len(need)} lidar squares are not here yet: run --fetch first (--partly builds without them, never to publish)")
        for name in sorted(os.listdir(folder(city))):
            if name.endswith(".npz") and not name.endswith(".tmp.npz"):
                with np.load(os.path.join(folder(city), name)) as d:
                    top = d["top"]
                    if "high" in d:
                        roof = solid(top, d["high"])
                        top[roof] = d["high"][roof]
                        self.kept += roof.sum() * CELL ** 2
                    self.tiles.append((d["at"], top, d["ground"]))
        print(len(self.tiles), "lidar squares here;", round(self.kept), "square metres of roof that the flight calls noise")

    def at(self, x, y, ground=False):
        out = np.full(x.shape, np.nan)
        cell = 1.0 if ground else CELL
        for (e0, n0), top, low in self.tiles:
            a = low if ground else top
            if x.max() < e0 or y.max() < n0 or x.min() > e0 + a.shape[1] * cell or y.min() > n0 + a.shape[0] * cell:
                continue
            j, i = np.floor((y - n0) / cell).astype(int), np.floor((x - e0) / cell).astype(int)
            ok = (j >= 0) & (i >= 0) & (j < a.shape[0]) & (i < a.shape[1]) & np.isnan(out)
            out[ok] = a[j[ok], i[ok]]
        return out


# ---- Outlines ----------------------------------------------------------------------------------------------------------------------
def number(v):
    """48, "48 m" or 157'6" in metres; 0 when it is none of these."""
    v = (v or "").strip().replace(",", ".")
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:'|ft|feet)\s*(?:(\d+(?:\.\d+)?)\s*\")?", v)
    if m:
        return (float(m[1]) + float(m[2] or 0) / 12) * 0.3048
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*m?", v)
    return float(m[1]) if m else 0


def state_file(city):
    return os.path.join(HOME, "pbf", city["osm"], city["osm"] + "-latest.osm.pbf")


def outlines(city, to):
    """[(polygon in metres, tags)], OpenStreetMap first, USA Structures where it has nothing."""
    pbf = state_file(city)
    found = {}
    with tempfile.TemporaryDirectory() as t:
        for n, (_, b) in enumerate(city["boxes"]):
            cut, some, js = (os.path.join(t, f"{n}{e}") for e in (".osm.pbf", "b.osm.pbf", ".geojson"))
            subprocess.run(["osmium", "extract", "-s", "smart", "-S", "types=any", "-b", ",".join(map(str, b)), pbf, "-o", cut], check=True, capture_output=True)
            subprocess.run(["osmium", "tags-filter", cut, "wr/building", "-o", some], check=True, capture_output=True)
            subprocess.run(["osmium", "export", some, "-u", "type_id", "--geometry-types=polygon", "-o", js], check=True, capture_output=True)
            with open(js) as f:
                for x in json.load(f)["features"]:
                    p = x["properties"]
                    if p.get("building", "no") != "no":
                        p["opened"] = LATER.get(x["id"]) or int((re.match(r"\d{4}", p.get("start_date", "")) or [0])[0])
                        p["sure"] = x["id"] in ROOFS
                        found[x["id"]] = (transform(to.transform, shape(x["geometry"])).buffer(0), p)
    osm = sorted(((g, p) for g, p in found.values() if g.area > 80), key=lambda x: x[0].area)
    tree = STRtree([g for g, _ in osm])
    whole = [g for g, _ in osm]
    for i, (g, p) in enumerate(osm):           # a tower drawn on top of its garage: the ground under it counts once, for the smaller one
        for j in sorted(int(k) for k in tree.query(g)):
            if j < i and g.intersection(whole[j]).area > 10:
                g = g.difference(whole[j]).buffer(-0.5, join_style="mitre").buffer(0.5, join_style="mitre")
        osm[i] = (g, p)
    osm = [(g, p) for g, p in osm if g.area > 80]
    tree = STRtree([g for g, _ in osm])
    more = []
    for _, b in city["boxes"]:
        at = 0
        while True:
            d = ask(FEMA + urllib.parse.urlencode({"where": "SQMETERS>=200", "geometry": ",".join(map(str, b)), "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                "outSR": 4326, "outFields": "BUILD_ID", "orderByFields": "OBJECTID", "resultOffset": at, "resultRecordCount": 1000, "f": "geojson"}))["features"]
            for x in d:
                g = transform(to.transform, shape(x["geometry"])).buffer(0)
                if not any(osm[i][0].intersection(g).area > 0.15 * g.area for i in tree.query(g)):
                    more.append((g, {"fema": x["properties"]["BUILD_ID"]}))
            at += len(d)
            if len(d) < 1000:
                break
    return osm, more


# ---- One building ------------------------------------------------------------------------------------------------------------------
def common(a, b):
    """What two shapes share. Edges that all but touch can stop the plain cut: only then it is done again on a grid of 1 cm."""
    try:
        return a.intersection(b)
    except GEOSException:
        return shapely.intersection(a.buffer(0), b.buffer(0), grid_size=0.01)


def biggest(g):
    return max(g.geoms, key=lambda p: p.area) if isinstance(g, MultiPolygon) else g


class Block:
    """A building's roof in a small height picture that is turned to the building's own walls, so that steps come out with straight sides."""
    def __init__(self, g, sky, tall, beside=None):
        ring = np.array(g.minimum_rotated_rectangle.exterior.coords)
        d = np.diff(ring, axis=0)[:2]
        a = d[np.hypot(*d.T).argmax()]
        self.angle = math.degrees(math.atan2(a[1], a[0]))
        self.mid = g.centroid
        t = affinity.rotate(g, -self.angle, origin=self.mid)
        x0, y0, x1, y1 = t.bounds
        for rim in (12, 45):                       # further out where roofs stand all around
            self.x = np.arange(x0 - rim + CELL / 2, x1 + rim, CELL)
            self.y = np.arange(y0 - rim + CELL / 2, y1 + rim, CELL)
            X, Y = np.meshgrid(self.x, self.y)
            r = math.radians(self.angle)
            ex, ny = X - self.mid.x, Y - self.mid.y
            E, N = self.mid.x + ex * math.cos(r) - ny * math.sin(r), self.mid.y + ex * math.sin(r) + ny * math.cos(r)
            top, low = sky.at(E, N), sky.at(E, N, True)
            if np.isfinite(low).sum() >= 20:
                break
        some = ndimage.binary_dilation(np.isfinite(top), iterations=2)           # a point within a metre: older flights have only three a square metre
        self.known = float(np.mean(some[contains_xy(t, X, Y)])) if t.area else 0
        self.E, self.N = E, N
        self.floor = None
        self.low = False
        if np.isfinite(low).sum() < 20 or self.known < 0.5:
            return
        if not tall and np.nanpercentile(top[contains_xy(t, X, Y)], 97) < np.nanpercentile(low, 5) + LOW:
            self.low = True                    # a low building, as most are: no need to look closer
            return
        # under a building there is no ground: the nearest ground beside it, smoothed
        at = ndimage.distance_transform_edt(~np.isfinite(low), return_distances=False, return_indices=True)
        self.floor = ndimage.uniform_filter(low[tuple(at)], 41)
        # The wall of a taller neighbour stands up to four metres inside this outline: the strip beside it takes this building's own nearest roof
        if beside is not None:
            strip = contains_xy(affinity.rotate(beside, -self.angle, origin=self.mid).buffer(4.5), X, Y)
            mine = ~strip & contains_xy(t, X, Y) & np.isfinite(top)
            if mine.sum() * CELL ** 2 > 0.3 * t.area:
                strip &= contains_xy(t.buffer(3), X, Y)
                at = ndimage.distance_transform_edt(~mine, return_distances=False, return_indices=True)
                top[strip] = top[tuple(at)][strip]     # from inside this outline only, never from the neighbour
        at = ndimage.distance_transform_edt(~np.isfinite(top), return_distances=False, return_indices=True)
        self.roof = ndimage.median_filter(top[tuple(at)], 5)
        # A crane's arm is thin and hangs high over everything under it: nothing under about five metres across that stands 20 m clear is a roof
        flat = ndimage.grey_opening(self.roof, 11)
        self.roof = np.where(self.roof - flat > 20, flat, self.roof)
        # outlines are drawn from photos and sit a little off: slide them onto the lidar roof when that fits better
        high = (self.roof - self.floor) > 5
        best = None
        for dx in np.arange(-3, 3.1, 1):
            for dy in np.arange(-3, 3.1, 1):
                m = contains_xy(affinity.translate(t, dx, dy), X, Y)
                s = high[m].mean() - high[ndimage.binary_dilation(m, iterations=4) & ~m].mean() - 0.004 * math.hypot(dx, dy)
                if best is None or s > best[0]:
                    best = (s, dx, dy, m)
        _, dx, dy, self.inside = best
        self.t = affinity.translate(t, dx, dy)
        self.slid = math.hypot(dx, dy)
        self.gap = float(np.mean(~some[self.inside]))         # how much of the roof sent nothing back: dark glass, or taken out by those who flew it
        self.level = self.ground(self.t)       # every height of this building is counted from here, so a level roof on a slope stays level

    def next_door(self, q, high, near, most=0.2):
        """Whether this step is the edge of a taller neighbour that hangs over the outline: drawn, since it is there, but not this building's height."""
        if q.area > most * self.t.area * 1.001:
            return False
        X, Y = np.meshgrid(self.x, self.y)
        for p in near:
            p = affinity.rotate(p, -self.angle, origin=self.mid)
            m = contains_xy(p, X, Y)
            if p.distance(q) < 6 and m.sum() > 40:
                z = (self.roof - self.level)[m]
                # its roof, or the machine room on it: that one only when more of it stands on the neighbour than here
                if abs(np.median(z) - high) < 5 or (abs(z - high) < 3).sum() * CELL ** 2 > q.area:
                    return True
        return False

    def strays(self, near):
        """Whether the high roof in this outline is the corner of a building that no outline knows: more of it stands outside than inside.
        So it is where an old building was flown over and the outline is of the new one."""
        X, Y = np.meshgrid(self.x, self.y)
        high = (self.roof - self.level) >= LOW
        for p in near:
            high &= ~contains_xy(affinity.rotate(p, -self.angle, origin=self.mid).buffer(4.5), X, Y)
        lab, _ = ndimage.label(high)
        mine = np.isin(lab, np.setdiff1d(lab[self.inside], 0))
        return (mine & ~self.inside).sum() > (mine & self.inside).sum()

    def share(self, high):
        """Square metres of roof at least this high."""
        return float(((self.roof - self.level)[self.inside] >= high).sum() * CELL ** 2)

    def built(self):
        """How much of the outline had a building on it when the lidar was flown."""
        return float(np.mean((self.roof - self.floor)[self.inside] > 3))

    def back(self, p):
        """From the turned picture to metres on the map."""
        return affinity.rotate(p, self.angle, origin=self.mid)

    def ground(self, p):
        c = p.centroid
        return float(self.floor[np.abs(self.y - c.y).argmin(), np.abs(self.x - c.x).argmin()])

    def smooth(self, m):
        """How much of it is a flat or evenly sloping surface: a roof is, a tree is not."""
        z = self.roof
        gy, gx = np.gradient(z)
        bend = np.abs(np.gradient(gx, axis=1)) + np.abs(np.gradient(gy, axis=0))
        m = ndimage.binary_erosion(m, iterations=2)
        return float(np.mean(bend[m] < 0.25)) if m.sum() > 20 else 0.0

    def outline(self, m, below):
        """The cells of a step as polygons with straight sides, flush with the wall of the block below where they come within 1.5 m of it."""
        lab, n = ndimage.label(m)
        out = []
        for k in range(1, n + 1):
            rows = []
            here = lab == k
            if here.sum() * CELL ** 2 < 25:
                continue
            for j in np.flatnonzero(here.any(1)):
                e = np.flatnonzero(np.diff(np.r_[0, here[j].astype(int), 0]))
                rows += [Polygon([(self.x[a] - CELL / 2, self.y[j] - CELL / 2), (self.x[b - 1] + CELL / 2, self.y[j] - CELL / 2),
                                  (self.x[b - 1] + CELL / 2, self.y[j] + CELL / 2), (self.x[a] - CELL / 2, self.y[j] + CELL / 2)])
                         for a, b in zip(e[::2], e[1::2])]
            p = biggest(unary_union(rows).buffer(0.01))
            p = Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > 60])
            p = p.simplify(1.6).buffer(0)
            rim = common(p.buffer(1.5, join_style="mitre"), below.boundary.buffer(1.5, join_style="mitre"))
            p = common(unary_union([p, rim]), below).buffer(-0.8, join_style="mitre").buffer(0.8, join_style="mitre")
            p = biggest(common(p.simplify(0.6).buffer(0), below))
            if isinstance(p, Polygon) and p.area >= 25:
                out.append(p)
        return out

    def steps(self):
        """[(polygon, from, to)]: the outline up to its lowest roof, then every higher roof on top of it."""
        out = []

        def up(m, poly, base, depth):
            z = (self.roof - self.level)[m]
            size = z.size * CELL ** 2
            # the lowest level that holds a real piece of this roof
            order = np.sort(z)
            need = max(30, min(80, 0.12 * size))
            here = None
            for lo in order[::max(1, order.size // 60)]:
                if lo < max(2.5, base + 1.5):
                    continue
                band = (z >= lo) & (z < lo + STEP)
                if band.sum() * CELL ** 2 < need:
                    continue
                flat = np.zeros_like(m)
                flat[m] = band
                if ndimage.binary_opening(flat, iterations=3).sum() * CELL ** 2 >= 25:      # not a thin rim: the laser catches the wall there
                    here = float(np.median(z[band]))
                    break
            if here is None:
                here = float(np.median(z))
            if here < base + 1.5 and depth:
                return
            out.append((poly, base, here))
            if depth > 14:
                return
            higher = np.zeros_like(m)
            higher[m] = z > here + STEP
            higher = ndimage.binary_opening(higher, iterations=2)
            higher = ndimage.binary_closing(higher, iterations=2) & m
            for p in self.outline(higher, poly):
                X, Y = np.meshgrid(self.x, self.y)
                mm = contains_xy(p, X, Y) & higher
                size = mm.sum() * CELL ** 2
                if size < 60 and np.median((self.roof - self.level)[mm]) > here + 12:
                    continue                   # a sliver that shoots up is a neighbour's wall
                if size >= 25:
                    up(mm, p, here, depth + 1)
        for part in (self.t.geoms if isinstance(self.t, MultiPolygon) else [self.t]):
            X, Y = np.meshgrid(self.x, self.y)
            m = contains_xy(part, X, Y)
            if m.sum() > 60:
                up(m, part, 0.0, 0)
        return out


def shaped(g, h, p):
    """The blocks of a building known only by its height: one, or a stack that narrows where the record says that its roof is a pyramid or a dome."""
    kind = p.get("roof:shape")
    if kind not in ("pyramidal", "dome"):
        return [(g, 0.0, h, 0.0)]
    ring = np.array(g.minimum_rotated_rectangle.exterior.coords)
    half = float(np.hypot(*np.diff(ring, axis=0)[:2].T).min()) / 2
    roof = min(h, number(p.get("roof:height")) or half)
    base, n = h - roof, max(2, round(roof / 6))
    out = [(g, 0.0, base, 0.0)] if base > 2 else []
    for i in range(n):
        t = (i + 0.5) / n
        k = 1 - t if kind == "pyramidal" else math.sqrt(1 - t * t)
        out.append((affinity.scale(g, k, k, origin=g.centroid), base + roof * i / n if out else 0.0, base + roof * (i + 1) / n, 0.0))
    return out


def main():
    if AREA not in CITIES:
        raise SystemExit("AREA=<id> of a city in CITIES")
    city = CITIES[AREA]
    if "--fetch" in sys.argv:
        fetch(city)
        return
    if not os.path.exists(state_file(city)):
        raise SystemExit("no OpenStreetMap file for " + city["osm"] + ": fetch it again, see tools/osm_local.py")
    to, back = (Transformer.from_crs(a, b, always_xy=True) for a, b in ((4326, city["utm"]), (city["utm"], 4326)))
    sky = Heights(city)
    osm, fema = outlines(city, to)
    # A city may lie in two map areas: a building on their border belongs to the one that holds its middle, or it would stand there twice
    with open(os.path.join(ROOT, "layers", "areas.json"), encoding="utf-8") as f:
        w, s, e, n = next(a["box"] for a in json.load(f) if a["id"] == AREA)
    everyone = [g for g, _ in osm + fema]

    def ours(g):
        x, y = back.transform(g.centroid.x, g.centroid.y)
        return w <= x < e and s <= y < n
    osm, fema = ([x for x in part if ours(x[0])] for part in (osm, fema))
    look = sys.argv[sys.argv.index("--look") + 1] if "--look" in sys.argv else None
    done, late, left, both = [], [], [], {}
    tree = STRtree(everyone)
    for g, p in osm + fema:
        floors, told = number(p.get("building:levels")), number(p.get("height"))
        kind = p.get("building", "")
        c = back.transform(g.centroid.x, g.centroid.y)
        who = {"at": [round(v, 5) for v in c], "kind": kind or "no outline in OpenStreetMap", "floors": floors, "told": round(told, 1), "p": p, "g": g}
        if told and floors and not 2.5 <= told / floors <= 7:
            told = floors = who["told"] = who["floors"] = 0      # feet written as metres, or a mast: such a record says nothing
        tall = floors >= FLOORS or told >= LOW
        if kind in SMALL and not tall:
            continue
        near = [everyone[i] for i in tree.query(g, predicate="dwithin", distance=9) if everyone[i] is not g]
        b = Block(g, sky, tall, unary_union(near) if near else None)
        if b.low:
            continue
        if b.floor is None:
            if tall:
                late.append(who | {"why": "no lidar"})
            continue
        steps = b.steps()
        roofs = [(q.area, h) for q, _, h in steps if not b.next_door(q, h, near)]
        top = max((h for a, h in roofs if a >= min(60, 0.5 * g.area)), default=0)
        if not tall and b.share(LOW) < min(300, max(60, 0.25 * g.area)):
            top = min(top, LOW - 0.1)          # only a corner of it is high
        who |= {"top": round(top, 1), "smooth": round(b.smooth(b.inside & (b.roof - b.floor > 5)), 2), "slid": round(b.slid, 1), "gap": round(b.gap, 2)}
        # A roof with a big hole in the lidar (whole towers in Denver 2020), or cut by the edge of our square, looks as low as what stands
        # beside the hole: the height on record speaks. With a third of the roof missing, the lidar counts only when it agrees with that height.
        if tall and b.gap > 0.15 and top < 0.9 * told:
            late.append(who)
            continue
        if b.gap > 0.3 and not (told and top < 1.3 * told):
            (late if tall else left).append(who | {"why": "too much of its roof is missing in the lidar"})
            continue
        # Height and floors agree with each other, and the lidar leaves under 2.5 m a floor: it was still going up when it was flown over
        if tall and (p.get("opened", 0) > city["year"] or told and floors and top < 2.5 * floors and top < 0.9 * told):
            late.append(who)
            continue
        # Tall on record, but the lidar saw nothing there but trees: built since
        if tall and top < 32 and who["smooth"] < 0.4:
            late.append(who)
            continue
        if tall and top < 0.6 * max(told, floors * 3.0):
            if b.built() > 0.6:
                left.append(who | {"why": "a lower building stood here in the lidar: replaced since, or the record is wrong"})
            else:
                late.append(who)
            continue
        if top < LOW:
            if tall:
                left.append(who | {"why": "the lidar roof is lower than 18 m"})
            continue
        # Seen in Colorado Springs and Albuquerque: a tall building that only the older national list has was pulled down after the flight
        if "fema" in p and city["year"] < 2022:
            left.append(who | {"why": "OpenStreetMap has no building here: probably gone since the flight"})
            continue
        # Some volunteers call a hotel of forty floors a tower as well. A tower without floors, or a sight to visit, is not a building of floors.
        floored = p.get("man_made") == "tower" and floors >= FLOORS and p.get("tourism") != "attraction"
        if kind in NOT_CITY or p.get("man_made") and not floored and p.get("tower:type") != "atc_tower":
            left.append(who | {"why": "works, a store or not finished"})
            continue
        if not tall and top >= LOW:
            if g.buffer(-3).is_empty and b.next_door(*max(((q, h) for q, _, h in steps), key=lambda x: x[1]), near, 1):
                left.append(who | {"why": "a strip too narrow to tell from the taller building beside it"})
                continue
            if b.share(LOW) < 0.25 * g.area and b.strays(near):
                left.append(who | {"why": "the high roof is the corner of a building that is not in the outlines"})
                continue
        # A tall building on record, and anything higher than trees grow here, is one however full of machines its roof is
        if who["smooth"] < (0.5 if g.area > 400 else 0.65) and floors < 5 and told < LOW and top < 32 and not p.get("sure"):
            left.append(who | {"why": "trees over it, or too rough to be a roof"})
            if look:
                draw(os.path.join(look, "left"), b, steps, who, len(left))
            continue
        who["top"] = round(max(h for _, h in roofs), 1)
        if floors >= FLOORS and kind != "parking":
            both.setdefault(kind in HOMES, []).append(top / floors)
        done.append(who | {"steps": [(b.back(q), lo, hi, b.ground(q) - b.level) for q, lo, hi in steps], "s": city["year"]})
        if look:
            draw(look, b, steps, who, len(done))
    every = {k: float(np.median(v)) for k, v in both.items() if len(v) >= 5}          # too few to know: a number of floors then says nothing
    for w in late:
        # Homes have lower floors than offices. Where the record does not say what it is, and for a parking garage, the lower figure counts, and with many floors neither
        # does: two apartment towers in Tempe came out at 97 m that way, and their builder gives 63 to 70.
        each = every.get(w["kind"] in HOMES, 0) if w["kind"] not in ("yes", "parking", "garage") else min(every.values(), default=0) if w["floors"] <= 10 else 0
        if w["kind"] in NOT_CITY:
            left.append(w | {"why": "works, a store or not finished"})
        elif w["told"] >= LOW or w["floors"] >= FLOORS and w["floors"] * each >= LOW:
            h = w["told"] if w["told"] >= LOW else w["floors"] * each
            done.append(w | {"steps": shaped(w["g"], h, w["p"]), "s": "told" if w["told"] >= LOW else "floors", "top": round(h, 1)})
        else:
            left.append(w | {"why": w.get("why") or f"newer than the lidar, and its {w['floors']:.0f} floors come to less than 18 m or nothing tells how high a floor is"})
    write(done, back, city)
    for k, v in both.items():
        print(f"\na floor of {'homes' if k else 'other buildings'} is {np.median(v):.2f} m high (middle of {len(v)}, {np.percentile(v, 10):.2f} to {np.percentile(v, 90):.2f})")
    print(f"drawn {len(done)}: {sum(w['s'] == city['year'] for w in done)} measured, {sum(w['s'] == 'told' for w in done)} from a height in OpenStreetMap, "
          f"{sum(w['s'] == 'floors' for w in done)} from floors; {sum('fema' in w['p'] for w in done)} outlines from USA Structures")
    for w in sorted(done, key=lambda w: -w["top"]):
        print(f"  {w['top']:6.1f} m  {len(w['steps']):2d} steps  {w['s']}  floors {w['floors']:.0f}  told {w['told']}  smooth {w.get('smooth', '')}  slid {w.get('slid', '')}  {w['at']}  {w['kind']}")
    far = [w for w in done if w["told"] and abs(w["top"] / w["told"] - 1) > 0.1]
    print(f"{len(far)} of {sum(bool(w['told']) for w in done)} differ by more than a tenth from the height in OpenStreetMap, to be looked at:")
    for w in sorted(far, key=lambda w: w["top"] / w["told"]):
        print(f"  DIFFERS lidar {w['top']} told {w['told']} floors {w['floors']:.0f} {w['at']} {w['kind']}")
    for w in done:
        if w.get("gap", 0) > 0.15:
            print(f"  GAP {w['gap']:.0%} of the roof is missing in the lidar: drawn {w['top']} ({w['s']}), measured {w['steps'][0][2] if w['s'] == city['year'] else '-'}, told {w['told']} floors {w['floors']:.0f} {w['at']} {w['kind']}")
    print(f"left out {len(left)}:")
    for w in left:
        print(f"  {w['why']}: lidar {w.get('top', '-')} m, floors {w['floors']:.0f}, told {w['told']}, smooth {w.get('smooth', '')}, {w['at']} {w['kind']}")


def draw(where, b, steps, who, n):
    from PIL import Image, ImageDraw
    os.makedirs(where, exist_ok=True)
    z = b.roof - b.floor
    a = np.clip(z / max(20, np.nanmax(z[b.inside]) if b.inside.any() else 20) * 255, 0, 255).astype("u1")[::-1]
    im = Image.fromarray(a).convert("RGB").resize((a.shape[1] * 4, a.shape[0] * 4))
    d = ImageDraw.Draw(im)
    for q, lo, hi in steps:
        pts = [((x - b.x[0]) / CELL * 4 + 2, im.height - ((y - b.y[0]) / CELL * 4 + 2)) for x, y in q.exterior.coords]
        d.line(pts, fill=(255, 80, 40), width=2)
        d.text(pts[0], f"{hi:.0f}", fill=(80, 220, 255))
    im.save(os.path.join(where, f"{who['top']:05.1f}-{n}_{who['at'][0]}_{who['at'][1]}.png"))


def whole(path, text):
    with open(path + ".part", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".part", path)


def write(done, back, city):
    feats = []
    for w in done:
        g = biggest(w["g"])
        spot = back.transform(*(g.centroid if g.contains(g.centroid) else g.representative_point()).coords[0])
        more = {"t": round(w["top"], 1), "s": w["s"], "x": round(spot[0], 6), "y": round(spot[1], 6)}         # x, y: one spot for a tap on any of its blocks
        if w["s"] == "floors":
            more["f"] = int(w["floors"])
        for q, lo, hi, ground in w["steps"]:
            for part in getattr(q.simplify(0.4).buffer(0), "geoms", None) or [q.simplify(0.4).buffer(0)]:
                if part.area < 20:
                    continue
                part = [[[round(v, 6) for v in back.transform(x, y)] for x, y in r.coords]
                        for r in [part.exterior, *(k for k in part.interiors if Polygon(k).area >= 20)]]
                # MapLibre seats each block on the ground under its own middle ("ground": how much higher that is than under the building's).
                # An upper block starts a metre inside the one below, so that no daylight shows between them.
                feats.append({"type": "Feature", "properties": {"b": round(max(0, lo - ground - 1), 1) if lo else 0, "h": round(hi - ground, 1), "c": "wall", **more},
                              "geometry": {"type": "Polygon", "coordinates": part}})
    for r in feats:
        p = r["properties"]
        if set(p) - KEYS or p["c"] != "wall" or p["s"] not in ("told", "floors", city["year"]) or any(type(v) not in (int, float) for k, v in p.items() if k not in "cs"):
            raise SystemExit(f"a name or something else that must not be published slipped in, nothing was written: {p}")
    path = os.path.join(ROOT, "layers", AREA, "buildings.json")
    path2 = os.path.join(ROOT, "layers", "areas.json")
    with open(path2, encoding="utf-8") as f:
        before = f.read()
    areas = json.loads(before)
    here = next(a for a in areas if a["id"] == AREA)
    ways = [w for w in (False, True) if json.dumps(areas, separators=(",", ":"), ensure_ascii=w) == before.rstrip("\n")]
    if not ways:
        raise SystemExit("layers/areas.json is not written the way this tool writes it: list the file by hand")
    here["files"] = sorted({*here["files"], "buildings"})
    # The list was checked first, and each file is put in place whole: a run that stops half way breaks nothing
    text = json.dumps({"type": "FeatureCollection", "about": ABOUT, "features": feats}, separators=(",", ":"), ensure_ascii=False)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    whole(path, text)
    if here.get("from"):                       # its files are in the storage, where nothing changes under its name: a new version of them all
        import storage
        old, names = os.path.join(storage.STAGE, here["from"]), storage.layer_names(here)
        with tempfile.TemporaryDirectory(dir=storage.STAGE) as t:
            for n in names:
                shutil.copyfile(path if n == "buildings.json" else os.path.join(old, n), os.path.join(t, n))
            at = f"layers/{AREA}/{storage.version(t, names)}/"
            ready = os.path.join(storage.STAGE, at)
            if all(os.path.exists(os.path.join(ready, n)) for n in names) and storage.version(ready, names) == storage.version(t, names):
                here["from"] = at              # the same files as before: a finished version is never written again
            else:
                here["from"] = storage.stage(t, names, "layers", AREA)
        print("a new version to upload before publishing (tools/upload_files.py):", here["from"])
    new = json.dumps(areas, separators=(",", ":"), ensure_ascii=ways[0]) + before[len(before.rstrip("\n")):]
    if new != before:
        whole(path2, new)
    print(len(feats), "blocks,", round(os.path.getsize(path) / 1e3), "KB")


if __name__ == "__main__":
    main()
