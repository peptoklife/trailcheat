#!/usr/bin/env python3
"""Mountain passes a county says are closed (Colorado's San Juan Mountains), written into js/county-closures.js.

    python3 tools/county_closures.py

No county here publishes a list a program could read, so the words below are typed in by hand from the county's own page: what it says, and the
day it was read. READ THE PAGES AGAIN before the passes reopen (tools/check_first.py reminds of it) and whenever this tool is run: a pass stays
closed on the map until somebody has read that it is open. "seen": False means the county's site refused our tools, so its words came to
us second hand: the map says that they are not confirmed. In doubt a pass is closed.
The lines are our own (layers/ophir, layers/animas, from git, so they need not be on the disk); the county's border is the Census Bureau's.
"""
import json
import os
import re
import subprocess
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "js", "county-closures.js")
READ = "2026-12-27"
MIGUEL = {"county": "San Miguel County", "url": "https://www.sanmiguelcountyco.gov/406/Pass-Conditions", "seen": True}
JUAN = {"county": "San Juan County", "url": "https://sanjuancounty.colorado.gov/road", "seen": True}
WINTER = "Closed for the winter, by the county’s notice of November 3, 2026. No opening day is given: the county reopens it when it is safe, in summer."
SPRING = "The county’s table gives December 1 to May 15 as closed to motor vehicles on this Forest Service road. The same table still called the pass open when we read it, so ask before you go."
ROADS = "All of the county’s backcountry roads are closed, this pass by name, says its list of November 2, 2026. No opening day is given: passes are usually open by mid to late July."
# id, name, whose word, what it says, the weeks of each year it holds ("" = until somebody reads that it is open), the lines: (layer, field, values, only this part)
PASSES = [
    ("imogene", "Imogene Pass", MIGUEL, WINTER, "", [("mvum_roads", "id", ("869",), None)]),
    ("blackbear", "Black Bear Pass", MIGUEL, WINTER, "", [("mvum_roads", "id", ("648", "823"), None)]),
    ("ophirpass", "Ophir Pass", JUAN, ROADS, "", [("mvum_roads", "id", ("630", "679"), None)]),
    ("lastdollar", "Last Dollar Road, Forest Service part", MIGUEL, SPRING, "12-01/05-15", [("mvum_roads", "id", ("638",), None)]),
    ("engineer", "Engineer Pass", JUAN, ROADS, "", [("mvum_roads", "id", ("878",), None), ("trails", "name", ("County Road 2",), 37.927)]),      # County Road 2 from Animas Forks up; the rest of it is under the county's line
    ("cinnamon", "Cinnamon Pass", JUAN, ROADS, "", [("trails", "name", ("County Road 5",), None)]),
    ("corkscrew", "Corkscrew Pass", JUAN, ROADS, "", [("mvum_roads", "id", ("886",), None), ("trails", "name", ("County Road 11",), None)]),
]
AREA = ("sanjuan", "San Juan County backcountry roads", JUAN, "All of the county’s backcountry roads are closed, says its list of November 2, 2026. No opening day is given. US 550 and the streets of Silverton are not meant.", "")
TOWN = [-107.672, 37.804, -107.655, 37.8185]       # the streets of Silverton
BORDER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1/query?where=GEOID%3D%2708111%27&outFields=GEOID&outSR=4326&geometryPrecision=4&maxAllowableOffset=0.0012&f=geojson"


def layer(area, name):
    d = json.loads(subprocess.run(["git", "-C", ROOT, "show", f"HEAD:layers/{area}/{name}.json"], capture_output=True, check=True).stdout)
    return d["features"]


def thin(line, far=0.00007):                 # Douglas and Peucker, about 7 m
    if len(line) < 3:
        return line
    (ax, ay), (bx, by) = line[0], line[-1]
    n = ((bx - ax) ** 2 + (by - ay) ** 2) ** .5
    off = [abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / n if n else ((x - ax) ** 2 + (y - ay) ** 2) ** .5 for x, y in line]
    i = max(range(len(line)), key=off.__getitem__)
    return thin(line[:i + 1], far)[:-1] + thin(line[i:], far) if off[i] > far else [line[0], line[-1]]


def main():
    have = {(a, n): layer(a, n) for a in ("ophir", "animas") for n in ("mvum_roads", "trails")}
    out = []
    for id, name, who, words, weeks, picks in PASSES:
        lines = []
        for kind, field, values, south in picks:
            got = 0
            for area in ("ophir", "animas"):
                for f in have[area, kind]:
                    if str(f["properties"].get(field)) not in values:
                        continue
                    g = f["geometry"]
                    for l in [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]:
                        l = thin([[round(p[0], 5), round(p[1], 5)] for p in l])
                        if l not in lines and (south is None or min(p[1] for p in l) >= south - 0.0005):
                            lines.append(l)
                            got += 1
            if not got:
                raise SystemExit(f"{name}: no line for {values} in {kind}. Was the area built anew? Nothing written.")
        out.append({"id": id, "name": name, **who, "words": words, "weeks": weeks, "lines": lines})
    try:
        with urllib.request.urlopen(urllib.request.Request(BORDER, headers={"User-Agent": "map-build"}), timeout=60) as r:
            border = json.load(r)["features"]
    except OSError as e:                     # a border does not move: keep the one in the file
        with open(OUT, encoding="utf-8") as f:
            old = json.loads(re.search(r"LIST = (\[.*\]);$", f.read(), re.M)[1])
        border = [{"geometry": {"type": "Polygon", "coordinates": c["poly"]}} for c in old if c.get("poly")]
        print(f"Census: {e}. The border already in the file is kept.")
    if len(border) != 1 or border[0]["geometry"]["type"] != "Polygon":
        raise SystemExit("The county's border did not come. Nothing written.")
    id, name, who, words, weeks = AREA
    but = []                                 # the list does not mean US 550
    for f in layer("animas", "roads_added"):
        if f["properties"].get("name") in ("US 550", "Million Dollar Highway"):
            g = f["geometry"]
            but += [thin([[round(p[0], 5), round(p[1], 5)] for p in l]) for l in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"])]
    if not but:
        raise SystemExit("US 550 not found in layers/animas. Nothing written.")
    out.append({"id": id, "name": name, **who, "words": words, "weeks": weeks, "poly": border[0]["geometry"]["coordinates"], "but": but, "town": TOWN})
    with open(OUT, encoding="utf-8") as f:
        js = f.read()
    data = "  var READ = '%s', LIST = %s;" % (READ, json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    new, n = re.subn(r"^  var READ = .*$", lambda m: data, js, flags=re.M)
    if n != 1:
        raise SystemExit("js/county-closures.js: the line to write was not found")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(new)
    print(f"{len(out)} entries, {sum(len(l) for p in out for l in p.get('lines', []))} points, {len(data) // 1024} KB")


if __name__ == "__main__":
    main()
