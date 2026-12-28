#!/usr/bin/env python3
"""Fetch named places (towns, summits, valleys, flats, springs and the like) from the USGS
Geographic Names service for the area the other layers reach, and save them as
data/places.geojson. The site's search box uses them. Standard library only.

    python3 tools/fetch_places.py      then      python3 tools/build_layers.py
"""
import json
import os

import areas
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://carto.nationalmap.gov/arcgis/rest/services/geonames/MapServer/%d/query"
BOX = areas.BOX_TEXT
LAYERS = (3, 5, 7)     # populated places, landforms, springs and other water points


def ask(layer, q):
    with urllib.request.urlopen(URL % layer + "?" + urllib.parse.urlencode(q), timeout=120) as r:
        return json.load(r)


def main():
    out = []
    for layer in LAYERS:
        q = dict(where="1=1", geometry=BOX, geometryType="esriGeometryEnvelope", inSR=4326, outSR=4326,
                 outFields="gaz_name,gaz_featureclass", geometryPrecision=5, f="geojson")
        d = ask(layer, q)
        if "features" not in d:
            raise SystemExit(f"layer {layer}: the service did not send everything")
        got = d["features"]
        if d.get("exceededTransferLimit") or d.get("properties", {}).get("exceededTransferLimit"):      # around a big city: in pages, against the service's own count
            got, want = [], ask(layer, dict(q, returnCountOnly="true", f="json"))["count"]
            while len(got) < want:
                page = ask(layer, dict(q, outFields=q["outFields"] + ",OBJECTID", orderByFields="OBJECTID", resultOffset=len(got), resultRecordCount=1000)).get("features")
                if not page:
                    raise SystemExit(f"layer {layer}: {len(got)} of {want} names came")
                got += page
            if len(got) != want or len({f["properties"]["OBJECTID"] for f in got}) != want:
                raise SystemExit(f"layer {layer}: {len(got)} names came, the service counts {want}")
        for f in got:
            p = f["properties"]
            if f.get("geometry") and p.get("gaz_name"):
                kind = "Town or place" if p["gaz_featureclass"] == "Populated Place" else p["gaz_featureclass"]
                out.append({"type": "Feature", "properties": {"name": p["gaz_name"], "kind": kind},
                            "geometry": f["geometry"]})
    with open(os.path.join(areas.DATA, "places.geojson"), "w") as fh:
        json.dump({"type": "FeatureCollection", "features": out}, fh, separators=(",", ":"))
    print(len(out), "named places:", ", ".join(sorted(f["properties"]["name"] for f in out
                                                       if f["properties"]["kind"] == "Town or place")))


if __name__ == "__main__":
    main()
