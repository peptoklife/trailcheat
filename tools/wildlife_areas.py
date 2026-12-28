"""The state wildlife areas that are closed in winter, most of them to all people: their rows in layers/permits.json.

    python3 tools/wildlife_areas.py --nets <folder with <square>.json, each a routes.json> --land <folder with <square>.json, each a land.json> [--again] [-v] [id ...]
    then: tools/check_permits.py, tools/check_shut.js, tools/check_wildlife.js, tools/build_sizes.py

The words, the days and the roads are typed in by hand in AREAS below, from the page that each row links to, on the day in "read". Read the page again before a day is changed.
The outlines come from the agency's own public boundary file (SOURCES), kept in ~/.cache/trailcheat/wildlife (--again: fetched anew, checked against the server's own count).

What a row gets:
  shape, parts   the outline, for a tap and for the words of a trip
  shut           what the trip planner leaves out: the roads and trails without a name, and those named in "roads", inside small boxes that lie wholly in the outline
  through        roads of a county or a forest that run through, where the rule does not say whether they stay open: used last, and said
  ways           roads and trails that the closure is not about (it is for motor vehicles): looked at, nothing done
  open           roads the rule leaves open, and highways: "clear", so that they are not told the closure, and cut out of the boxes
A closure that ends in the morning ("6 am on May 1") keeps that day as its last one: the words give the hour. An outline that is not sure gets no boxes: words only ("unsure").
"""
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon, box, shape
from shapely.ops import split, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = os.path.expanduser("~/.cache/trailcheat/wildlife")
KY = 111132.0
SOURCES = {
    "WY": ("https://services6.arcgis.com/cWzdqIyxbijuhPLw/arcgis/rest/services/WildlifeHabitatManagementAreaBoundaries/FeatureServer/0", "WHMA_Name"),
}
BY = {"WY": "Wyoming Game and Fish Department"}
WGFD = "https://wgfd.wyo.gov/Public-Access/WHMA/WHMA/"
WLIST = ["Wyoming: all closing days, November 12, 2026", "https://wgfd.wyo.gov/news-events/seasonal-closures-commission-owned-and-operated-lands-are-approaching"]
READ = "2026-12-28"
AGENCY = re.compile(r"\b(County|Forest (Service )?Road|FR|FS|FSR|FDR|NFR|CR|Bureau|BLM)\b")      # a road with the name or number of a county or an agency

SIX = " until 6 am on May 1"


def wy(id, name, square, page, title, first, last, until, extra="", who="all", **k):
    """One area of Wyoming. until: how the words end ("until 6 am on May 1")."""
    whom = "closed to all people, on foot too," if who == "all" else "closed to motor vehicles"
    month = lambda d: ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")[int(d[:2]) - 1] + " " + str(int(d[3:]))
    words = f"{title}: {whom} from {month(first)}{until} each year, for wintering wildlife."
    alert = f"{title.split(',')[0]} is {whom} from {month(first)}{until}."
    return dict(id=id, st="WY", name=name, area=square, link=WGFD + page, more=[WLIST], words=words + (" " + extra if extra else "") + " The outline we go by is approximate: the signs decide.", first=first, last=last, alert=alert, who=who, **k)


AREAS = [
    # Jackson
    wy("whma-camp-creek", "Camp Creek", "alpine", "camp-creek", "Camp Creek habitat area, south of Jackson", "12-01", "05-01", SIX, through=["no name"]),
    wy("whma-horse-creek", "Horse Creek", "jackson", "horse-creek", "Horse Creek habitat area, south of Jackson", "12-01", "05-01", SIX, "The Horse Creek Trail is closed where it runs through it.", roads=["Horse Creek Trail"], through=["Horse Creek Road"]),
    wy("whma-south-park", "South Park", "jackson", "south-park", "South Park habitat area, south of Jackson", "01-01", "05-01", SIX, "From December 1 to December 31 it is for people who hunt waterfowl only, on foot, in the part with signs.",
       roads=["South Park Feedgrounds Road", "S. 89 Singletrack"], through=["JH Community Pathways", "Henrys Road", "Game Creek Access Trail", "Game Creek Road (FR 0455)"], open=["South Highway 89 (US 26, US 89, US 189, US)"], december=1),
    wy("whma-south-park-vehicles", "South Park", "jackson", "south-park", "South Park habitat area, south of Jackson", "12-01", "05-01", SIX, who="motor", twin="whma-south-park",
       roads=["South Park Feedgrounds Road"], ways=["JH Community Pathways", "S. 89 Singletrack", "Game Creek Access Trail"], through=["Henrys Road", "Game Creek Road (FR 0455)"], open=["South Highway 89 (US 26, US 89, US 189, US)"]),
    wy("whma-teton", "Teton", "jackson", "teton", "Teton habitat area, between the National Elk Refuge and the forest, east of Jackson", "12-01", "05-01", SIX, through=["Flat Creek Road (FR 30442)"]),
    wy("whma-patrol-cabin", "Patrol Cabin", "jackson", "patrol-cabin", "Patrol Cabin habitat area, on the upper Gros Ventre Road", "01-01", "05-01", SIX, through=["Breakneck Flat-Cottonwood Creek Road (FS 30410)", "Gros Ventre Road (FS 304)"]),
    wy("whma-woods-canyon", "Woods Canyon", "jackson", "woods-canyon", "Woods Canyon habitat area, off Cache Creek, east of Jackson", "12-01", "05-01", SIX,
       "The department’s page gives the area as closed on these days and does not add for whom; its other areas near Jackson are closed to all people. Ask its Jackson office, 307-733-2321.",
       roads=["Woods Canyon Trail", "Crystal Butte Trail"], doubt="The department’s page gives the area as closed on these days and does not say for whom."),
    wy("whma-greys-river", "Greys River", "alpine", "greys-river", "Greys River habitat area, at Alpine", "12-01", "05-01", SIX, through=["Sunset Drive", "Trail Drive Road"], open=["US 89"]),
    # Dubois
    wy("whma-inberg-roy", "Kirk Inberg/Kevin Roy", "togwotee", "kirk-inberg-kevin-roy", "Inberg/Roy habitat area, northeast of Dubois", "01-01", "05-16", " until 8 am on May 16", "Bear Creek Road is closed at its gate on the East Fork Road.",
       roads=["Bear Creek Road"], through=["North Mountain View Road", "Mountain View Drive"]),
    wy("whma-spence-moriarity", "Spence & Moriarity", "togwotee", "spence-moriarity", "Spence & Moriarity habitat area, northeast of Dubois", "01-01", "05-16", " until 8 am on May 16", "This is its part west of the East Fork Road. That road is not part of it, and neither is the ground east of the road.",
       roads=["Bear Creek Road", "Nat'l Elk Grnd Access Seaso"], through=["Mountain View Drive"], open=["East Fork Road"], west_of="East Fork Road"),
    wy("whma-whiskey-basin", "Whiskey Basin", "togwotee", "whiskey-basin", "Whiskey Basin habitat area, south of Dubois", "12-01", "05-16", " until 8 am on May 16", who="motor", auto=1),
    # Pinedale
    wy("whma-half-moon", "Half Moon", "pinedale", "half-moon", "Half Moon habitat area, northeast of Pinedale", "12-01", "05-01", SIX, through=["Little Half Moon Road"]),
    wy("whma-soda-lake", "Soda Lake", "pinedale", "soda-lake", "Soda Lake habitat area, north of Pinedale", "12-01", "05-01", SIX, "Its wetlands stay closed until July 1, for nesting birds.", through=["Willow Lake Road"]),
    wy("whma-fall-creek", "Fall Creek", "pinedale", "fall-creek", "Fall Creek habitat area, east of Pinedale", "12-01", "05-01", SIX, through=["Burnt Lake Road"]),
    wy("whma-luke-lynch", "Luke Lynch", "pinedale", "luke-lynch", "Luke Lynch habitat area, north of Pinedale", "12-01", "05-01", SIX, "Vehicles are kept out from November 1.", through=["Willow Lake Road"]),
    wy("whma-black-butte", "Black Butte", "pinedale", "black-butte", "Black Butte habitat area, northwest of Pinedale", "12-01", "05-01", SIX, "The CDK road is closed to the public all year.", ways=["C K D Road"]),
    # Cody and the Bighorns
    wy("whma-sunlight", "Sunlight Basin", "beartooth", "sunlight-basin", "Sunlight Basin habitat area, northwest of Cody", "12-16", "05-01", " until 8 am on May 1", "The rule excepts people on foot who fish along Sunlight Creek.",
       open=["Sunlight Road"], whom="everyone but people on foot who fish along Sunlight Creek"),
    wy("whma-sunshine", "Sunshine", "meeteetse", "sunshine", "Sunshine habitat area, southwest of Meeteetse", "01-01", "06-01", " until 8 am on June 1", "Vehicles are kept out all year.", through=["Forest Service Road 202", "Wood River Road"]),
    wy("whma-medicine-lodge", "Medicine Lodge", "cloudpeak", "medicine-lodge", "Medicine Lodge habitat area, northeast of Hyattville", "01-01", "06-01", " until 8 am on June 1", "In an earlier list the department said that the lower part with the campground stays open.",
       who="motor", ways=["Road 52 (CR R52)", "Cold Springs Road (CR CR)", "Dry Medicine Lodge Creek"], doubt="The department has said that the lower part with the campground stays open, and gives no line between the two."),
    wy("whma-renner", "Renner", "cloudpeak", "renner", "The upper part of Renner habitat area, southeast of Hyattville", "01-01", "06-01", " until 8 am on June 1",
       "The lower part stays open; the department gives no line between the two. Its list of closing days says all people, its page of the area says vehicles: ask its Cody office, 307-527-7125.",
       open=["Ten Sleep Hyattville Road", "Road 49 (CR R49)"], doubt="Only the upper part is closed, and the department gives no line between the two."),
    wy("whma-bud-love", "Bud Love", "buffalo", "bud-love", "Bud Love habitat area, northwest of Buffalo", "01-01", "05-15", " until 8 am on May 15", roads=["North Fork Sayles Creek"], through=["French Creek Road"]),
    wy("whma-ed-o-taylor", "Ed O. Taylor", "southbighorns", "ed-o-taylor", "Ed O. Taylor habitat area, west of Kaycee", "01-01", "05-15", " until 8 am on May 15", roads=["Bachus Pasture Road"]),
    wy("whma-ellis", "Ellis", "southbighorns", "ellis", "Ellis habitat area, west of Kaycee", "01-01", "06-01", " until 8 am on June 1", "Vehicles are kept out from September 1."),
    wy("whma-amsden-creek", "Amsden Creek", "northbighorns", "amsden-creek", "Amsden Creek habitat area, west of Dayton", "11-16", "05-15", " until 8 am on May 15", through=["Amsden Creek Road"]),
    wy("whma-amsden-creek-vehicles", "Amsden Creek", "northbighorns", "amsden-creek", "Amsden Creek habitat area, west of Dayton", "11-01", "05-15", " until 8 am on May 15", who="motor", twin="whma-amsden-creek", through=["Amsden Creek Road"]),
    wy("whma-kerns", "Kerns", "northbighorns", "kerns", "Kerns habitat area, west of Parkman", "11-16", "06-01", " until 8 am on June 1", through=["FSR 116", "FSR 114", "Forest Service Road 113"]),
    wy("whma-kerns-vehicles", "Kerns", "northbighorns", "kerns", "Kerns habitat area, west of Parkman", "11-01", "06-01", " until 8 am on June 1", who="motor", twin="whma-kerns", through=["FSR 116", "FSR 114", "Forest Service Road 113"]),
    # Lander, Laramie, Saratoga, Rawlins
    wy("whma-red-canyon", "Red Canyon", "southpass", "red-canyon", "Red Canyon habitat area, south of Lander", "12-01", "04-30", " to April 30", through=["Red Canyon Road"], open=["Highway 28 (WY 28)"]),
    wy("whma-forbes-sheep-mountain", "Forbes/Sheep Mountain", "laramie", "forbes-sheep-mountain", "Forbes/Sheep Mountain habitat area, west of Laramie", "01-01", "05-01", " until 8 am on May 1"),
    wy("whma-pilot-hill", "Pilot Hill", "laramie", "pilot-hill", "Pilot Hill habitat area, east of Laramie", "02-01", "05-01", " until 8 am on May 1", "It is the southern part of Pilot Hill; the recreation area with the bike and hiking trails is north of it.",
       roads=["Buck Sullivan Spring Road", "Laycock Springs Road"], through=["National Forest Road 703F (NFR 703F)", "Trail 13"]),
    wy("whma-wick-beumee", "Wick Brothers/Beumee", "hanna", "wick-brothers-beumee", "Wick/Beumee habitat area, west of Arlington", "12-01", "05-16", " until 8 am on May 16", "This is its land south of I-80; the land north of it stays open. The department leaves road FS-111 to the national forest open to vehicles.",
       through=["County Road 402 (CR 402)", "County Road 402", "Forest Service Road 101 (FS 101)", "East Fork Road (FS 107)", "Wagonhound Spur 1A Road (FS 110.1A)", "Elk Mountain Arlington Road", "East Fork Cabin Road (FS 104)", "Arlington Spur 1H Road (FS 111.1H)",
                "Stillwater Park Road (FS 105)", "Sink Hole Road (FR 117)", "Rock Creek Road"], open=["Dwight D. Eisenhower Highway (I 80)", "Forest Service Road 111 (FS 111)", "Arlington Road (FR 111)"], clearfor=["car", "atv", "utv", "motorcycle"], south_of="Dwight D. Eisenhower Highway (I 80)", aside=["111"]),
    wy("whma-pennock-mountain", "Pennock Mountain", "saratoga", "pennock-mountain", "Pennock Mountain habitat area, east of Saratoga", "11-15", "05-01", " until 8 am on May 1", who="motor", auto=1),
    wy("whma-morgan-creek", "Morgan Creek", "hanna", "morgan-creek", "Morgan Creek habitat area, north of Sinclair at Seminoe", "11-01", "04-30", " to April 30", "Seminoe Road is not part of it.", who="motor", auto=1, open=["Seminoe Road"]),
]


def ask(url, **q):
    for k in range(6):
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


def fetch(st):
    """Every outline of a state, checked against the server's own count."""
    path, url = os.path.join(KEEP, st.lower() + "-0.geojson"), SOURCES[st][0]
    if os.path.exists(path) and "--again" not in sys.argv:
        with open(path) as f:
            return json.load(f)["features"]
    count = ask(url + "/query", where="1=1", returnCountOnly="true", f="json")["count"]
    ids, out = ask(url + "/query", where="1=1", returnIdsOnly="true", f="json")["objectIds"], []
    for i in range(0, len(ids), 100):
        out += ask(url + "/query", objectIds=",".join(map(str, ids[i:i + 100])), outFields="*", outSR=4326, returnGeometry="true", f="geojson")["features"]
    if not count or len(out) != count or any(not f.get("geometry") for f in out):
        raise SystemExit(f"{st}: the server has {count}, {len(out)} came")
    os.makedirs(KEEP, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f)
    return out


def arg(n):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None


def unpack(d):
    """The roads of a square's routes.json, as unpack() in js/plan-worker.js: (name, class, line in degrees)."""
    import base64

    def numbers(text):
        v, k, out = 0, 1, []
        for b in base64.b64decode(text):
            v += (b & 127) * k
            k *= 128
            if b < 128:
                out.append(v)
                v, k = 0, 1
        return out
    sign = lambda v: -((v + 1) // 2) if v % 2 else v // 2
    raw, x, y, nodes = numbers(d["nodes"]), round(d["box"][0] * 1e5), round(d["box"][1] * 1e5), []
    for i in range(d["count"][0]):
        x, y = x + sign(raw[2 * i]), y + sign(raw[2 * i + 1])
        nodes.append((x, y))
    data, p, out, last = base64.b64decode(d["edges"]), 0, [], 0

    def number():
        nonlocal p
        v, k = 0, 1
        while True:
            b = data[p]
            p += 1
            v += (b & 127) * k
            k *= 128
            if b < 128:
                return v
    for _ in range(d["count"][1]):
        last += number()
        other, row, name = last + sign(number()), number(), number()
        number()                                            # the record
        p += 1                                              # the flags
        number()                                            # the length
        a, b = nodes[last], nodes[other]
        line = [a]
        for _ in range(number()):
            line.append((line[-1][0] + sign(number()), line[-1][1] + sign(number())))
        line.append(b)
        if len(set(line)) > 1:
            out.append((d["names"][name] or "", d["tags"][row][0], LineString([(u / 1e5, v / 1e5) for u, v in line])))
    return out


held = {}


def square(folder, id):
    key = folder, id
    if key not in held:
        path = os.path.join(folder, id + ".json")
        with open(path) as f:
            d = json.load(f)
        held[key] = unpack(d) if "edges" in d else [(f["properties"].get("name") or f["properties"].get("kind"), shape(f["geometry"]).buffer(0)) for f in d["features"]]
    return held[key]


def polygons(g):
    return [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and p.area]


def lines(g):
    return [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length]


def side(g, road, keep):
    """The part of g on one side of a road that runs through it. keep: a test for a piece."""
    kx = KY * math.cos(math.radians(g.centroid.y))
    cut = unary_union([l.buffer(6 / kx) for l in road])     # 6 m of road divide it; a gap in the line would leave one piece, which main() refuses
    return [p for p in polygons(g.difference(cut)) if keep(p)]


def strips(g, most, small):
    """Boxes [west, south, east, north] that lie wholly inside g, in rows: as high as possible while they still hold most of it."""
    w, s, e, n = g.bounds
    best = None
    for rows in (6, 9, 13, 18, 25, 34, 46, 60):
        h, out, got = (n - s) / rows, [], 0
        for i in range(rows):
            a, b = s + i * h, s + (i + 1) * h
            free = box(w, a, e, b).difference(g)
            blocked = sorted((q.bounds[0], q.bounds[2]) for q in getattr(free, "geoms", [free]) if not q.is_empty)
            x = w
            for lo, hi in blocked + [(e, e)]:
                if lo - x > small:
                    out.append([math.ceil(x * 1e4) / 1e4, math.ceil(a * 1e4) / 1e4, math.floor(lo * 1e4) / 1e4, math.floor(b * 1e4) / 1e4])
                    got += (lo - x) * h
                x = max(x, hi)
        if best is None or got > best[0] * 1.02 and len(out) <= most:
            best = (got, out)
        if best[0] > 0.93 * g.area:
            break
    return [b for b in best[1] if b[0] < b[2] and b[1] < b[3]], best[0] / g.area if g.area else 0


def around(g):
    """Boxes that hold all of g: rows, a little higher than they must be."""
    w, s, e, n = g.bounds
    rows = max(1, min(9, round((n - s) / 0.012)))
    h, out = (n - s) / rows, []
    for i in range(rows):
        q = g.intersection(box(w, s + i * h, e, s + (i + 1) * h))
        spans = sorted((p.bounds[0], p.bounds[2]) for p in getattr(q, "geoms", [q]) if not p.is_empty)
        join = []
        for a, b in spans:
            if join and a - join[-1][1] < 0.004:
                join[-1][1] = max(join[-1][1], b)
            else:
                join.append([a, b])
        out += [[a, s + i * h, b, s + (i + 1) * h] for a, b in join]
    return [[math.floor(b[0] * 1e4 - 1) / 1e4, math.floor(b[1] * 1e4 - 1) / 1e4, math.ceil(b[2] * 1e4 + 1) / 1e4, math.ceil(b[3] * 1e4 + 1) / 1e4] for b in out]


def ring(r):
    out = []
    for x, y in r.coords:
        q = [round(x, 4), round(y, 4)]
        if not out or q != out[-1]:
            out.append(q)
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def build(a, areas):
    url, key = SOURCES[a["st"]]
    found = [shape(f["geometry"]).buffer(0) for f in fetch(a["st"]) if f["properties"][key] == a["name"]]
    if not found:
        raise SystemExit(f"{a['id']}: no outline by the name {a['name']}")
    g = unary_union(found)
    kx = KY * math.cos(math.radians(g.centroid.y))
    near = [x["id"] for x in areas if "routes" in x["files"] and box(*x["box"]).intersects(g.buffer(0.002))]
    roads = [r for i in near for r in square(arg("--nets"), i) if r[2].intersects(g.buffer(0.0006))]
    if a.get("west_of") or a.get("south_of"):
        name = a.get("west_of") or a["south_of"]
        road = [l for n, _, l in roads if n == name]
        every = unary_union(road)

        def keep(p):                                        # the closed side: seen from a point of the piece, the road lies east (or north) of it
            q = p.representative_point()
            r = every.interpolate(every.project(q))
            return r.x > q.x if a.get("west_of") else r.y > q.y
        pieces = side(g, road, keep)
        rest = [p for p in polygons(g) if not p.intersects(every)]
        if len(pieces) + len(rest) < 1 or sum(p.area for p in pieces) > 0.98 * g.area:
            raise SystemExit(f"{a['id']}: {name} does not divide it")
        g = unary_union(pieces)
    g = unary_union([p for p in polygons(g) if p.area * kx * KY > 4000])
    # The outline as it is told: about 10 m rough
    soft = unary_union(polygons(g.simplify(0.0001)))
    shape_ = [[ring(p.exterior)] + [ring(h) for h in p.interiors if Polygon(h).area * kx * KY > 20000] for p in polygons(soft)]
    shape_ = [p for p in shape_ if len(p[0]) > 3]
    told = unary_union([Polygon(p[0], [h for h in p[1:] if len(h) > 3]).buffer(0) for p in shape_])
    shape_ = [[r for r in p if len(r) > 3] for p in shape_]
    parts = around(told)
    whole = [f(b[i] for b in parts) for i, f in enumerate((min, min, max, max))]
    names = Counter()
    inside = {}
    for n, c, l in roads:
        m = l.intersection(g).length / l.length
        if m > 0.02:
            names[n] += m * l.length * 95000
            inside[n] = c
    a = dict(a)
    listed = set(a.get("roads", [])) | set(a.get("through", [])) | set(a.get("open", [])) | set(a.get("ways", []))
    if a.get("auto"):                                       # a closure for motor vehicles alone: every named road in it that is not one of a county or forest
        a["roads"] = [n for n in names if n and n not in listed and inside[n] == "track" and not AGENCY.search(n)]
        a["through"] = a.get("through", []) + [n for n in names if n and n not in listed and (inside[n] not in ("track", "path", "footway", "cycleway", "bridleway", "steps") or inside[n] == "track" and AGENCY.search(n))]
        listed = set(names)
    for n, m in names.items():
        if n and n not in listed and m > 60:
            print(f"  {a['id']}: {n} [{inside[n]}] {m / 1000:.1f} km runs in it and is in none of the lists")
    for n in listed:
        if n not in names and n != "no name" and n not in a.get("open", []) and not a.get("auto"):
            print(f"  {a['id']}: {n} does not run in it")
    # What the planner leaves out: 50 m inside the outline (Wyoming calls its lines good to 1:100,000, about 50 m on the ground), 25 m from the roads that stay or may stay open, also those without a name that are no track or path
    big = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "motorway_link", "trunk_link", "living_street")
    beside = [l for n, c, l in roads if n in a.get("through", []) or n in a.get("open", []) or not n and c in big]
    flat = lambda q, back=False: affinity.scale(q, 1 / kx if back else kx, 1 / KY if back else KY, origin=(0, 0))
    inner = flat(flat(g).buffer(-50).difference(unary_union([flat(l).buffer(25) for l in beside]) if beside else Polygon()), True)
    boxes, share = strips(inner, 90, 0.0004) if not a.get("doubt") and not inner.is_empty else ([], 0)
    days, wheels = [a["first"], a["last"]], a["who"]
    title = a["words"].split(":")[0].split(",")[0].replace("The upper part of ", "")
    shut = []
    if a.get("doubt"):
        shut.append({"name": title, "who": wheels, "days": days, "in": parts, "unsure": a["doubt"], **({"not": a["open"]} if a.get("open") else {})})
    elif boxes and any((not n and c not in big or n in a.get("roads", [])) and l.intersection(inner).length * 95000 > 30 for n, c, l in roads):
        shut.append({"name": title, "who": wheels, "days": days, "in": boxes, "on": ["no name"] + a.get("roads", [])})
    if a.get("through"):
        shut.append({"name": title, "who": wheels, "days": days, "in": parts, "on": a["through"], "unsure": "The rule closes the area and does not say whether this road through it stays open."})
    if a.get("december"):
        shut.append({"name": title + ", in December", "who": ["foot", "bicycle"], "days": ["12-01", "12-31"], "in": boxes, "on": ["no name"] + a.get("roads", []), "unsure": "In December the part with signs is for people who hunt waterfowl, on foot."})
    kinds = Counter()
    for i in [x["id"] for x in areas if "land" in x["files"] and box(*x["box"]).intersects(g)]:
        for n, q in square(arg("--land"), i):
            if q.intersects(g):
                kinds[n] += q.intersection(g).area / g.area
    land = [n for n, m in kinds.most_common() if n and m >= 0.02]
    row = {"id": a["id"], "area": a["area"], "names": ["*"], "box": whole, "parts": parts, "shape": shape_}
    clear = [l for n, _, l in roads if n in a.get("open", [])]
    if clear:
        room = box(*whole).buffer(0.0015)
        row["clear"] = [[[round(x, 5), round(y, 5)] for x, y in q.simplify(0.00003).coords] for l in clear for q in lines(l.intersection(room))]
        row["clear"] = [l for l in row["clear"] if len(l) > 1 and l[0] != l[-1]]
        if a.get("clearfor"):
            row["clearfor"] = a["clearfor"]
    row["rules"] = [["Closed", a["words"], *days]]
    row.update(by=BY[a["st"]], link=a["link"], more=a["more"], read=a.get("read", READ), ride=1)
    if wheels == "all":
        row["foot"] = 1
    else:
        row["lines"] = 1
    if a.get("whom"):
        row["whom"] = a["whom"]
    if land:
        row["land"] = land
    if a.get("twin"):
        row["twin"] = a["twin"]
    if a.get("aside"):
        row["aside"] = a["aside"]
    row["alert"] = [[a["alert"], *days]]
    if wheels == "all":
        row["alertfor"] = ["foot", "bicycle"]
    row["shut"] = shut or "The rule closes an area without a road or trail of the planner in it: the trip says the words where it comes near."
    size = len(json.dumps(row, ensure_ascii=False))
    print(f"{a['id']}: {near}, {len(boxes)} boxes hold {share:.0%}, {len(parts)} parts, {size / 1000:.1f} KB, land {land}")
    if "-v" in sys.argv:
        print("   ", "; ".join(f"{n or '(no name)'} [{inside[n]}] {m / 1000:.1f}" for n, m in names.most_common()))
    return row


def main():
    want = {x for x in sys.argv[1:] if any(x == a["id"] for a in AREAS)}
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    rows = {a["id"]: build(a, areas) for a in AREAS if not want or a["id"] in want}
    path = os.path.join(ROOT, "layers", "permits.json")
    with open(path) as f:
        text = f.read().split("\n")
    line = lambda r: json.dumps(r, ensure_ascii=False)
    start = next(i for i, l in enumerate(text) if '"hikes": [' in l)
    left, last = dict(rows), None
    for i in range(start, len(text)):
        m = re.match(r'\{"id": "([a-z0-9-]+)"', text[i])
        if m and m.group(1) in left:
            text[i] = line(left.pop(m.group(1))) + ("," if text[i].rstrip().endswith("},") else "")
        if m:
            last = i
    if left:                                                # new ones behind the last row
        text[last] = text[last].rstrip(",") + ","
        text[last + 1:last + 1] = [line(r) + "," for r in left.values()]
        text[last + len(left)] = text[last + len(left)].rstrip(",")
    d = json.loads("\n".join(text))
    text[0] = re.sub(r'"count": \d+', f'"count": {len(d["hikes"])}', text[0])
    if json.loads("\n".join(text))["count"] != len(d["hikes"]):
        raise SystemExit("the count did not go in")
    with open(path, "w") as f:
        f.write("\n".join(text))
    print(f"{len(rows)} rows written, {len(left)} of them new; {len(d['hikes'])} places in all")


if __name__ == "__main__":
    main()
