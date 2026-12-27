#!/usr/bin/env python3
"""Where the cities are -> data/<area>/cities.geojson. Not drawn: build_layers.py leaves out the property lines inside them
(the owner, 27 Dec 2026: property lines only in the country, never inside cities).

U.S. Census Bureau, TIGERweb (a U.S. government work, no terms on the service page): cities, towns and villages with limits of their own,
and the 2020 urban areas, for places that are built up without being a city by law. Granite keeps its town lots.

    AREA=stowe python3 tools/fetch_cities.py"""
import json
import os
import urllib.request

import areas
import montana

TIGER = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
LAYERS = (("Places_CouSub_ConCity_SubMCD/MapServer/", "Incorporated Places"), ("Urban/MapServer/", "2020 Urban Areas"))


def main():
    if areas.AREA == "granite":
        return
    out, box = [], dict(where="1=1", geometry=areas.BOX_TEXT, geometryType="esriGeometryEnvelope", inSR=4326)
    for service, name in LAYERS:
        with urllib.request.urlopen(urllib.request.Request(f"{TIGER}{service}?f=json", headers={"User-Agent": "map-build/1.0"}), timeout=120) as r:
            found = [x["id"] for x in json.load(r)["layers"] if x["name"] == name]        # the numbers move from year to year
        if not found:
            raise SystemExit(f"the Census Bureau's service has no layer called {name}")
        url = f"{TIGER}{service}{found[0]}"
        got = montana.ask(url, outFields="BASENAME", outSR=4326, returnGeometry="true", geometryPrecision=5, maxAllowableOffset=0.0001, **box)
        count = montana.ask(url, returnCountOnly="true", **box).get("count")
        if got.get("exceededTransferLimit") or count != len(got["features"]):
            raise SystemExit(f"{name}: {count} counted, {len(got['features'])} sent")
        for f in got["features"]:
            out.append({"type": "Feature", "properties": {"name": f["attributes"]["BASENAME"]}, "geometry": {"type": "Polygon", "coordinates": f["geometry"]["rings"]}})
        print(f"{name}: {count}")
    with open(os.path.join(areas.DATA, "cities.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": out}, fh, separators=(",", ":"))


if __name__ == "__main__":
    main()
