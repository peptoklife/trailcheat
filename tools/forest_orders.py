#!/usr/bin/env python3
"""Forest Service closure orders for the regions whose list can be read: the Intermountain Region (R4: Utah, Nevada, southern Idaho,
western Wyoming) and the Southwestern Region (R3: Arizona, New Mexico). Writes js/forest-orders.json, a dated copy for the whole of both;
js/forest-orders.js draws it and, when somebody taps a spot or plans a trip there, reads today's list the same way: change FIELDS, OFFSET
and the rules in kind() together with it.

    python3 tools/forest_orders.py            take a new copy (about 15 requests, one at a time)
    python3 tools/forest_orders.py --list     write nothing: every order of every region, shown or not, and what the map makes of it

Terms (read December 26, 2026 on the services' own pages). R4 states no limit on use; it says the list is in development, may not hold
every prohibition, and that the forests' own pages have the current ones. R3 carries the Forest Service's usual words: no warranty, not a
legal document, not to be used to determine the restrictions in place, the user must verify. So the map says each time that the signed order
decides. The tool stops when a service's words are no longer the ones that were read: read them, then set TERMS.

What is drawn. The service's own order types do not tell: "Safety Closure" holds a nudity rule for a whole forest and "Other Restriction" a
closed trail. So only two things may look like a closure: ground, roads or trails nobody may enter ("shut") and places closed to motor
vehicles ("motor"; "snow" where it is snow machines only). Camping, fire, food, dog, boat, weight and parking orders are left out, and the
map says so. RULES was sorted by hand from the orders' names and words on December 26, 2026; an order that is not in it goes by its type,
and in doubt it is shown. After a new copy look at the lines marked NEW.

The Pacific Northwest Region (R6: Oregon, Washington) keeps its list in another shape (fields, areas and lines apart, old orders kept): north()
turns it into R4's. It is for emergency, mostly fire, closures only, and it lags: on December 27, 2026 seven of the 20 orders it called active
had been lifted or replaced on the forests' own pages, one of them four weeks before. So only orders marked active and not past their last day
count, and GONE holds those a person found gone. Its points (single campgrounds and trailheads) are not drawn. READ THE FORESTS' ALERTS PAGES AGAIN
(in a browser: they refuse scripts) before each new copy, and set R6_READ.

Other regions (checked December 26, 2026): R1, R2 and R5 publish no list for the whole region. The map says "not known" there."""
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "js", "forest-orders.json")
SERVER = "https://apps.fs.usda.gov/fsgisx02/rest/services/"
# THE ONE SETTING: the regions the site shows. R3's own words say its data may not be used to determine which restrictions are in place, so it
# stays off until the owner has decided (asked December 26, 2026): not in the copy, never asked for, and Arizona and New Mexico say "not known".
# To turn it on: SHOW = ("r4", "r3"), then run this tool, build_state_pages.py, build_sources.py and build_sizes.py. Nothing is edited by hand:
# this tool also writes the regions into js/forest-orders.js and the sentences that name them into js/map.js, map.html and index.html.
# R6's words hold the same sentence as R3's, so it waits for the same answer (December 27, 2026). To turn it on: SHOW = ("r4", "r6"), and see R6_READ.
SHOW = ("r4",)
STATES = {"r4": ("NV", "UT", "WY", "ID"), "r3": ("AZ", "NM"), "r6": ("OR", "WA")}
WHERE = {"r4": "most national forests in Utah, Nevada, southern Idaho and western Wyoming", "r3": "the national forests in Arizona and New Mexico",
         "r6": "the national forests in Oregon and Washington, only emergency and mostly fire closures"}
REGIONS = {"r4": ("Intermountain Region", "r04/R04_Alerts_And_Closures_01/MapServer", 0, "90d78aaeca101c13"),
           "r3": ("Southwestern Region", "r03/r03_ForestOrder_01/MapServer", 1, "5005f06d4d59e0ac"),
           "r6": ("Pacific Northwest Region", "R06_FireClosureOrders_PublicView/FeatureServer", 2, "8f8d9a594469ded6")}
R6_SERVER = "https://services1.arcgis.com/gGHDlz6USftL5Pau/arcgis/rest/services/"
R6_ITEM = "35b11d7829c94594a788e79d1cc327ff"      # its terms stand here
R6_READ = "2026-12-27"                        # the day the forests' alerts pages were last read for GONE
# Orders the list still calls active that are gone from, or replaced on, the forest's own alerts page. The value: why.
GONE = {"06-06-01-26-18": "Grasshopper: lifted December 1, 2026", "06-06-05-26-20": "Austin: replaced by 06-06-05-27-03",
        "06-22-01-26-04": "Eagle Creek: replaced by 06-22-01-26-05, Oneonta Gorge only",
        "06-05-26-17": "Miners: no longer on the forest's page", "06-04-01-26-13": "Salmon Olive Butte: no longer on the forest's page"}
# Eagle Creek: before R6 is switched on, read the new order in full and move it to NEWER, or Oneonta Gorge has no word.
# Orders replaced by a newer one: number, name, words, first and last day, page of the newer one. The newer one can close less than the old shape: then the words say what.
NEWER = {"06-17-03-26-07": ("06-17-03-2026-49", "Gold Creek Area Winter Closure", "Nobody may enter the area, its trails and its roads: Gold Creek Pond, Gold Creek Trail 1314 and Road 4832-142.",
                            "2026-12-01", "2027-03-31", "https://www.fs.usda.gov/r06/okanogan-wenatchee/alerts/gold-creek-area-winter-closure-cle-elum-ranger-district"),
         "06-18-10-26-04": ("06-18-10-26-17", "Cedar Creek Fire Closure", "A smaller closure than the ground drawn here: Roads 2418 from the 280 spur, 2419 from the 341 spur, 1934-736 and 1944 from the 750 spur, with their spurs and 100 feet on each side, and the Blair Lake, Harralson, Islet, North Waldo and Gander Lake sites.",
                            "2026-12-22", "2027-12-31", "https://www.fs.usda.gov/r06/willamette/alerts/cedar-creek-fire-closure"),
         "06-21-09-26-15": ("06-21-09-26-17", "Sinlahekin Road and Trail Closures", "A smaller closure than the ground drawn here: Road 3800000 from milepost 2.45 to 6.50, spur roads that the order lists, and Trail 372 from milepost 0.5 to 2.5.",
                            "2026-12-01", "2027-03-31", "https://www.fs.usda.gov/r06/colville/alerts/road-and-trail-closures-due-sinlahekin-salvage-activity")}
FOREST_EDGES = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_ForestSystemBoundaries_01/MapServer/0"
FIELDS = "forestname,unitid,ordername,ordernum,ordertype,description,temporaltype,startdate,enddate,rescinddate,hyperlink,pub_date"
R6_FIELDS = "ForestUnit,FireName,ClosureOrderName,ClosureOrderNumber,ClosureDescription,ClosureStartDate,ClosureEndDate,ClosureURLlink"
OFFSET = 0.0002                               # degrees, about 20 m: the server fails when it is asked for every point

# (order number, words its name or description must hold or "", kind). The first that fits counts. "" as kind: left out.
RULES = [(n, "", "") for n in """
04-19-452 04-19-109 04-19-26-720 04-18-96-02 04-15-23-217 04-15-23-202 04-15-23-203 04-13-23-002 0412-318 04-19-101 04-19-22-532 04-19-434 04-19-36
04-19-26 04-19-91 04-03-311 0412-620 0414-00-029 04-19-22 0412-543 0412-198 04-2026-01 01/04-0000-2102 04-19-44 0412-258 0412-167 04-19-158
04-15-23-207 04-19-519 0412-199 0407-26-006 0412-00-420 0412-570 0412-0156 04-19-100 04-19-362 0412-616 0412-614 04-18-96-06 04-19-32 0412-612
04-03-24-203 04-19-22-537 0408-07/13 04-19-82 04-19-48 04-19-463 04-19-525 04-19-526 0412-615 0412-613 04-19-85 04-19-61 0407-22-003 0407-26-005
0407-26-004 04-19-22-536 04-17-02-26-01 04-19-22-535 04-19-22-534 04-19-22-533 04-19-22-538 04-19-22-531 04-19-116 0402-04-51 04-19-521 04-15-25-219
04-03-24-204 04-19-50 04-19-26-729 04-19-58 04-19-241 04-19-51 04-19-47 04-19-23-602 04-15-23-210 04-03-310 04-17-05-26-03
03-08-01-24-007 03-05-05-25-012 03-05-05-26-004 03-12-03-26-00 03-02-00-26-08 03-10-00-26-02 03-09-05-24-09 03-09-03-26-04 03-04-00-26-08
03-05-05-26-003 03-12-00-23-36 10-494 03-12-02-26-06 03-05-03-23-010 03-02-07-26-09""".split()] + [
    ("04-19-33", "Discharging", ""), ("04-19-33", "", "motor"),
    ("04-03-24-205", "Area C", "shut"), ("04-03-24-205", "2,200", ""), ("04-03-24-205", "", "snow"),
    ("03-04-08-24-04", "Going into", "shut"), ("03-04-08-24-04", "", ""),
    ("04-15-23-212", "", "shut"), ("04-12-302", "", "snow"), ("0412-637", "", "snow"), ("0412-638", "", "snow"), ("0412-635", "", "snow"), ("04-17-26-01-09", "", "snow")] + [
    (n, "", "motor") for n in """
0402-01-111 04-19-185 04-19-108 04-19-84 04-19-94 04-19-56 04-19-39 04-19-23-578 04-19-35 04-19-52 0402-03-141
03-12-04-24-25 03-12-06-24-09 03-12-06-24-27 03-05-01-26-010 03-04-06-26-06 03-12-02-26-42 03-12-02-26-43""".split()]
SHUT = r"\bclos(ed|ure|ures)\b"             # in the type or the name of an order that is in no rule
SEEN = "2026-12-26"                           # orders published after this day were not sorted by hand


def digits(n):
    return re.sub(r"\D", "", n or "").lstrip("0")


def region(n):
    return "r3" if n.startswith(("03-", "10-")) else "r6" if n.startswith("06-") else "r4"


def kind(p):
    n, words = digits(p["ordernum"]), f"{p['ordername']} {p['description']}"
    for number, has, k in RULES:
        if digits(number) == n and has in words:
            return k
    if p["ordertype"] == "Motor Vehicle Use Prohibition":
        return "motor"
    if re.search("Firearm|Fire Restriction", p["ordertype"]):
        return ""
    return "shut" if re.search(SHUT, f"{p['ordertype']} {p['ordername']}", re.I) else ""


def stamp(p):
    """Name, type and rule as one number, as in js/forest-orders.js: when it changes there, the order counts as new and is asked for in full."""
    h, s = 5381, "|".join(p[k] or "" for k in ("ordername", "ordertype", "description")).encode("utf-16-le")
    for i in range(0, len(s), 2):
        h = (h * 33 + s[i] + 256 * s[i + 1]) % 4294967296
    return h


def get(url, **q):
    err = None
    if q:
        url += "?" + urllib.parse.urlencode(q)
    for n in range(4):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "trailcheat-map-build/1.0"}), timeout=60))
            if "error" not in d:
                return d
            err = d["error"]
        except Exception as e:
            err = e
        time.sleep(5 + 10 * n)
    raise SystemExit(f"The Forest Service did not answer: {err}")


def plain(s):
    return " ".join(re.sub(r"<[^>]+>|&nbsp;", " ", s or "").split())


def orders(path, layer):
    url = f"{SERVER}{path}/{layer}/query"
    d = get(url, where="1=1", outFields=FIELDS, outSR=4326, f="geojson", geometryPrecision=5, maxAllowableOffset=OFFSET)
    n = get(url, where="1=1", returnCountOnly="true", f="json")["count"]
    if not n or len(d["features"]) != n:
        raise SystemExit(f"{path}: {len(d['features'])} came, the server counts {n}. Run it again")
    bare = [f["properties"]["ordernum"] for f in d["features"] if not (f.get("geometry") or {}).get("coordinates")]
    if bare:
        raise SystemExit(f"{path}: orders without a shape: {bare}")
    return d["features"]


def north():
    """R6's list as R4's: active orders that have not ended, one shape of areas and one of lines for each order and its dates."""
    new_of = {digits(k): v for k, v in NEWER.items()}
    gone, out = {digits(k) for k in GONE}, {}
    today = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()      # a day of slack for time zones: the phone drops the ended ones itself
    for layer in (2, 1):
        url = f"{R6_SERVER}{REGIONS['r6'][1]}/{layer}/query"
        d = get(url, where="ClosureStatus='Active'", outFields=R6_FIELDS, outSR=4326, f="geojson", geometryPrecision=5, maxAllowableOffset=OFFSET)
        n = get(url, where="ClosureStatus='Active'", returnCountOnly="true", f="json")["count"]      # none at all is possible here, in spring
        if len(d["features"]) != n or d.get("exceededTransferLimit") or (d.get("properties") or {}).get("exceededTransferLimit"):
            raise SystemExit(f"r6: {len(d['features'])} came, the server counts {n}. Run it again")
        for f in d["features"]:
            a, g = f["properties"], f.get("geometry") or {}
            num, last = plain(a["ClosureOrderNumber"]), a["ClosureEndDate"]
            new = new_of.get(digits(num))
            if digits(num) in gone or (new[4] if new else last and day_of(last) or today) < today:
                continue
            if not g.get("coordinates"):
                raise SystemExit(f"r6: order {num} has no shape")
            say = plain(a["ClosureDescription"])
            p = {"forestname": plain(a["ForestUnit"]), "unitid": "06", "ordername": plain(a["ClosureOrderName"]) or plain(a["FireName"]), "ordernum": num, "ordertype": "Closure",
                 "description": say if len(say) > 60 else "", "temporaltype": "", "startdate": a["ClosureStartDate"], "enddate": last, "rescinddate": None,
                 "hyperlink": (a["ClosureURLlink"] or "").split("?")[0], "pub_date": None}
            if new:
                p.update(ordernum=new[0], ordername=new[1], description=new[2], startdate=stamp_of(new[3]), enddate=stamp_of(new[4]), hyperlink=new[5])
            kind_ = "area" if layer == 2 else "line"
            one = out.setdefault((p["ordernum"], p["ordername"], p["startdate"], p["enddate"], kind_), {"type": "Feature", "properties": p, "geometry": {"type": "MultiPolygon" if layer == 2 else "MultiLineString", "coordinates": []}})
            one["properties"]["forestname"] = one["properties"]["forestname"] or p["forestname"]
            one["geometry"]["coordinates"] += [g["coordinates"]] if g["type"] in ("Polygon", "LineString") else g["coordinates"]
    return list(out.values())


def day_of(t):
    return datetime.datetime.fromtimestamp(t / 1000, datetime.timezone.utc).date().isoformat()


def stamp_of(day):
    return int(datetime.datetime.fromisoformat(day + "T12:00:00+00:00").timestamp() * 1000)


def edges(codes):
    """Rough outlines (about 500 m) of the forests that have at least one order on the list: only there may the map say "none listed"."""
    d = get(FOREST_EDGES + "/query", where="forestorgcode in (" + ",".join(f"'{c}'" for c in sorted(codes)) + ")", outFields="forestname,forestorgcode",
            outSR=4326, f="geojson", geometryPrecision=3, maxAllowableOffset=0.005)
    got = {f["properties"]["forestorgcode"] for f in d["features"]}
    if got != codes:
        raise SystemExit(f"No outline for {codes - got}")
    out = []
    for f in d["features"]:
        g = f["geometry"]
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            if len(poly[0]) > 3:
                out.append([poly[0]])          # no holes: private ground inside a forest has no list either, but its roads do
    return sorted(p["properties"]["forestname"] for p in d["features"]), out


R6_FORESTS = {"0601", "0602", "0603", "0604", "0605", "0606", "0607", "0609", "0610", "0612", "0614", "0615", "0616", "0617", "0618", "0621", "0622"}
CELL = 0.125                                  # degrees


def cells(orders, zone):
    """Where a phone needs the copy at all: rows of squares from the south-west corner, "2" where an order lies, "1" where there is only a forest
    with a list, "0" elsewhere. It sits in js/forest-orders.js, so nobody loads the copy who is nowhere near."""
    marks = {}

    def mark(polys, v, line=False):
        for rings in polys:
            ring = rings[0]
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                n = max(1, int(max(abs(x2 - x1), abs(y2 - y1)) / 0.02))
                for i in range(n + 1):
                    k = (int((x1 + (x2 - x1) * i / n) // CELL), int((y1 + (y2 - y1) * i / n) // CELL))
                    marks[k] = max(v, marks.get(k, 0))
            if line:
                continue
            # A square wholly inside is crossed by no edge: its middle says so.
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            for i in range(int(min(xs) // CELL), int(max(xs) // CELL) + 1):
                for j in range(int(min(ys) // CELL), int(max(ys) // CELL) + 1):
                    x, y, inside = (i + .5) * CELL, (j + .5) * CELL, False
                    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                            inside = not inside
                    if inside:
                        marks[(i, j)] = max(v, marks.get((i, j), 0))

    mark(zone, 1)
    for f in orders:
        g = f["geometry"]
        mark([[l] for l in g["coordinates"]] if g["type"] == "MultiLineString" else [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"], 2, "Line" in g["type"])
    x0, x1 = min(k[0] for k in marks), max(k[0] for k in marks)
    y0, y1 = min(k[1] for k in marks), max(k[1] for k in marks)
    return [x0, y0], ["".join(str(marks.get((x, y), 0)) for x in range(x0, x1 + 1)) for y in range(y0, y1 + 1)]


def between(path, a, b, text):
    path = os.path.join(ROOT, path)
    with open(path, encoding="utf-8") as f:
        s = f.read()
    if s.count(a) != 1 or b not in s[s.index(a):]:
        raise SystemExit(f"{path}: the words {a!r} are gone")
    i = s.index(a) + len(a)
    s = s[:i] + text + s[s.index(b, i):]
    with open(path, "w", encoding="utf-8") as f:
        f.write(s)


def GONE_JS():
    """For today's list on the phone (js/forest-orders.js, north()): digits of a number that is gone: 0, or replaced: the newer order's number, name, words, days and page."""
    return {**{digits(n): 0 for n in GONE}, **{digits(n): list(v[:3]) + [stamp_of(v[3]), stamp_of(v[4]), v[5]] for n, v in NEWER.items()}}


def words(out):
    """The regions and the sentences that name them, in the site's own files."""
    rows = []
    for r in SHOW:
        name, path, layer, _ = REGIONS[r]
        corner, rows_ = cells(out["regions"][r]["orders"], out["regions"][r]["zone"])
        own = (", old: " + json.dumps(GONE_JS(), separators=(",", ":"))) if r == "r6" else ""
        rows.append(f"    {r}: {{ server: '{(R6_SERVER if r == 'r6' else SERVER) + path}/{layer}', list: 'the Forest Service’s {'list of emergency closures' if r == 'r6' else 'list'} for its {name}', name: '{name}', legal: {str(r != 'r4').lower()}{own}, corner: {corner},\n"
                    f"      cells: '{' '.join(rows_)}'.split(' ') }}")
    between("js/forest-orders.js", "var REGIONS = {      // written by tools/forest_orders.py\n", "\n  };", ",\n".join(rows))
    between("js/forest-orders.js", "var CELL = ", ";", f"{CELL}, COPIED = '{out['date']}'")
    where = ", and ".join(WHERE[r] for r in SHOW)
    between("js/map.js", "They cover Idaho and ", ". Elsewhere closures", where)
    between("index.html", "the Forest Service’s closure orders for ", "; and Idaho Parks", where)
    one = len(SHOW) == 1
    between("map.html", "They come from the Forest Service’s own ", ". Only closures", ("list" if one else "lists") + " for its " + ", and for its ".join(f"{REGIONS[r][0]} ({WHERE[r]})" for r in SHOW))
    between("map.html", "does not learn where you are looking.<!-- orders -->", "Where the map says “not known”", " The list does not hold every order: the signed order, the signs and the ranger district decide. "
            + ("The Southwestern Region’s data is not a legal document and may not be used to settle which restrictions are in place. " if "r3" in SHOW else "")
            + ("The Pacific Northwest Region’s data is not a legal document and may not be used to settle which restrictions are in place. It holds emergency, mostly fire, closures only and can be weeks behind: look at the forest’s own alerts page. " if "r6" in SHOW else ""))


def main():
    look = "--list" in sys.argv
    out = {"date": datetime.date.today().isoformat(), "rules": [[digits(n), has, k] for n, has, k in RULES if region(n) in SHOW], "regions": {}}
    for r in REGIONS if look else SHOW:
        name, path, layer, mark = REGIONS[r]
        if r == "r6":
            d = get("https://www.arcgis.com/sharing/rest/content/items/" + R6_ITEM, f="json")
            terms = plain(d.get("licenseInfo")) + " | " + plain(d.get("accessInformation"))
        else:
            d = get(f"{SERVER}{path}", f="json")
            terms = plain(d.get("description")) + " | " + plain(d.get("copyrightText"))
        now = hashlib.sha256(terms.encode()).hexdigest()[:16]
        if now != mark:
            raise SystemExit(f"{r}: the terms are not the ones that were read. Read them, then set the mark to {now}:\n{terms}")
        feats, keep = north() if r == "r6" else orders(path, layer), []
        if r == "r6":
            print("r6: the forests' own alerts pages were last read on", R6_READ)
        for f in sorted(feats, key=lambda f: [str(f["properties"][k] or "") for k in ("ordernum", "ordername", "description", "startdate")]):
            p = f["properties"]
            k = kind(p)
            new = datetime.datetime.fromtimestamp((p["pub_date"] or 0) / 1000, datetime.timezone.utc).date().isoformat() > SEEN
            if look or new:
                print(("NEW " if new else "") + f"{k or '-':6}{p['ordernum'] or '':18}{p['ordertype'][:22]:24}{plain(p['ordername'])[:60]:62}{plain(p['description'])[:90]}")
            if k:
                keep.append(f)
        # The numbers the map never draws: js/forest-orders.js asks for the rest only, a fifth of the size.
        drawn = {f["properties"]["ordernum"] for f in keep}
        skip = sorted({f["properties"]["ordernum"] for f in feats} - drawn - {None})      # an order without a number is always asked for
        if any("'" in n for n in skip):
            raise SystemExit(f"{r}: a quote mark in an order number")
        # R6 keeps one list for all its forests, also when no order of theirs is on it.
        codes = R6_FORESTS if r == "r6" else {f["properties"]["unitid"][:4] for f in feats} - {"04", "03"}
        names, zone = edges(codes)
        out["regions"][r] = {"name": name, "skip": {n: sorted({stamp(f["properties"]) for f in feats if f["properties"]["ordernum"] == n}) for n in skip}, "forests": names, "zone": zone, "orders": keep}
        print(r, len(feats), "orders,", len(keep), "drawn;", len(names), "forests, outline", sum(len(p[0]) for p in zone), "points")
        time.sleep(1)
    if look:
        return
    with open(OUT, "w") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    words(out)
    print(f"{os.path.getsize(OUT) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
