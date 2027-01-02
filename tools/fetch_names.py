#!/usr/bin/env python3
"""Fetch the names of trails and jeep routes that no single line carries -> data/<area>/named.geojson.

- OpenStreetMap's route relations: "The Whole Enchilada" or "Mag 7" is one route over many trails. Needs the state files on this
  computer (osm_local.py). (c) OpenStreetMap contributors, ODbL 1.0.
- Utah: the state's trail list (UGRC, CC BY 4.0) also names the roads that trails and jeep routes run on, and says how hard a trail is.

Also drinking water and public toilets, which the shared OpenStreetMap file leaves out -> data/<area>/sites_services.geojson.

Nothing of named.geojson is drawn: tools/trail_names.py puts its names on the lines the map already has. Run it after fetch_osm_names.py.

    AREA=moab python3 tools/fetch_names.py
"""
import json
import os

import areas
import osm_local


NOTE = "From OpenStreetMap volunteers. It may be shut in winter or gone: check before you count on it."


def services(spots):
    """Drinking water and public toilets -> sites_services.geojson, one badge for those within about 100 m of each other."""
    feats, seen = [], []
    for t, (x, y) in spots:
        water = t["amenity"] == "drinking_water"
        if any(w == water and abs(x - a) < 0.0012 and abs(y - b) < 0.001 for w, a, b in seen):
            continue
        seen.append((water, x, y))
        feats.append({"type": "Feature", "properties": {"name": "Drinking water" if water else "Toilets", "icon": "siteWater" if water else "siteToilet", "note": NOTE},
                      "geometry": {"type": "Point", "coordinates": [round(x, 6), round(y, 6)]}})
    with open(os.path.join(areas.DATA, "sites_services.geojson"), "w") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, separators=(",", ":"))
    print(len(feats), "places with drinking water or toilets")


def main():
    out = []

    def add(props, lines):
        lines = [[[round(x, 6), round(y, 6)] for x, y in l] for l in lines if len(l) > 1]
        if lines and (props.get("name") or props.get("route")):
            out.append({"type": "Feature", "properties": {k: v for k, v in props.items() if v}, "geometry": {"type": "MultiLineString", "coordinates": lines}})

    if osm_local.ready() or "ND" in areas.STATES:      # North Dakota is in no joined file: its state file is read
        named, spots = osm_local.routes(areas.BOX)
        services(spots)
        for tags, lines in named:
            if tags.get("network") not in ("iwn", "nwn", "icn", "ncn"):          # a walk across the country names nothing here
                add({"route": " ".join(tags["name"].split()), "from": "OpenStreetMap"}, lines)
    else:
        print("no OpenStreetMap state files here: route relations left out")
    if areas.UTAH:
        import utah
        for props, lines in utah.named():
            add(props, lines)
    path = os.path.join(areas.DATA, "named.geojson")
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f, separators=(",", ":"))
    print(len(out), "named lines,", f"{os.path.getsize(path) / 1e6:.2f} MB;", len({f["properties"].get("route") for f in out}), "routes")


if __name__ == "__main__":
    main()
