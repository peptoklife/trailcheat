#!/usr/bin/env python3
"""National forests, parks, monuments, refuges, recreation areas and state forests by their full official name -> data/unit_names.json, so that Search finds them.
    ~/.cache/trailcheat/venv/bin/python tools/fetch_units.py
Sources, both public domain: USGS PAD-US 4.1 (names and outlines) and the Forest Service's list of national forests as it runs them today
("Uinta-Wasatch-Cache National Forest"). Only a name, a kind and one point inside the place are kept: in the square of ours that holds most of it.
A place that a square's own list (places.json) already has as a park is left out by tools/build_names.py, not here."""
import collections
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import areas
from shapely.geometry import LinearRing, Polygon, box
from shapely.ops import unary_union

PAD = "https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/%s/FeatureServer/0/query"
FORESTS = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_ForestSystemBoundaries_01/MapServer/0/query"
ASK = ((PAD % "Proclamation_and_Other_Planning_Boundaries_PADUS", "Mang_Name IN ('USFS','NPS','FWS') AND Des_Tp='PROC'", "Unit_Nm"),
       (PAD % "Manager_Name_PADUS", "(Des_Tp IN ('NM','NRA','NCA','SREC') AND Mang_Type IN ('FED','STAT')) OR (Mang_Type='STAT' AND Unit_Nm LIKE '%State Forest')", "Unit_Nm"),
       (FORESTS, "1=1", "forestname"))
KINDS = (("National Forests?|National Grassland", "National forest"), ("State Forest", "State forest"), ("(?:National )?Wildlife Refuge", "Wildlife refuge"),
         ("State Vehicular Recreation Area", "Riding place: read its rules first"),
         ("National (?:Park(?: (?:and|&) Preserve)?|Monument|Recreation Area|Preserve|Reserve|Seashore|Lakeshore|River|River and Recreation Area|Conservation Area|Scenic Area|Volcanic Monument)|State Recreation Area", "Park"))
LEAST = 0.05            # a corner of a place far away is not a place to send people to


def ask(url, **k):
    for i in range(5):
        try:
            with urllib.request.urlopen(url, urllib.parse.urlencode({"f": "json", **k}).encode(), timeout=120) as r:
                d = json.load(r)
            if "error" not in d:
                return d
            print(d["error"], flush=True)
        except OSError as e:
            print(type(e).__name__, flush=True)
        time.sleep(5 * (i + 1))
    raise SystemExit("no answer from " + url)


def kind(name):
    return next((k for words, k in KINDS if re.search(f"(?:{words})$", name)), None)


def main():
    parts = collections.defaultdict(list)
    for url, where, field in ASK:
        count, ids = ask(url, where=where, returnCountOnly="true")["count"], ask(url, where=where, returnIdsOnly="true")["objectIds"]
        got = 0
        for i in range(0, len(ids), 50):
            for f in ask(url, objectIds=",".join(map(str, ids[i:i + 50])), outFields=field, outSR=4326, maxAllowableOffset=0.005, geometryPrecision=4)["features"]:
                got += 1
                name = " ".join((f["attributes"][field] or "").split())
                if kind(name):
                    rings = [LinearRing(r) for r in (f.get("geometry") or {}).get("rings", []) if len(r) > 3]
                    if rings:                           # the service draws land clockwise, and land left out inside it the other way round
                        land, out = (unary_union([Polygon(r).buffer(0) for r in rings if r.is_ccw == way]) for way in (False, True))
                        parts[name].append(land.difference(out))
        if got != count or not count:
            raise SystemExit(f"{url}: {got} of {count}")
        print(got, "records", flush=True)
    squares = [(a, box(*v["box"])) for a, v in areas.AREAS.items() if v.get("country", "United States") == "United States"]
    out = collections.defaultdict(list)
    for name, g in sorted(parts.items()):
        if not g or unary_union(g).is_empty:
            continue
        whole = unary_union(g)
        inside, a, b = max(((whole.intersection(b).area, a, b) for a, b in squares if b.intersects(whole)), default=(0, 0, 0), key=lambda x: x[0])
        if inside <= 0 or inside / whole.area < LEAST:
            continue
        here = whole.intersection(b)
        p = max(getattr(here, "geoms", [here]), key=lambda x: x.area).representative_point()
        plain = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode()
        for n in {name, plain, name.replace("State Vehicular Recreation Area", "SVRA")}:   # both are on the signs; "Cesar" and "Rio" as people type them
            out[a].append([n, kind(name), round(p.x, 4), round(p.y, 4)])
    with open(os.path.join(areas.ROOT, "data", "unit_names.json"), "w") as f:
        f.write("{\n" + ",\n".join(json.dumps(a) + ": " + json.dumps(sorted(out[a]), ensure_ascii=False) for a in sorted(out)) + "\n}\n")
    print(sum(map(len, out.values())), "names in", len(out), "squares")


if __name__ == "__main__":
    main()
