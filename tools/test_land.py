#!/usr/bin/env python3
"""Checks of trail_names.across(): a route BLM lists is shown as listed on BLM land only. Made-up land and lines: python3 tools/test_land.py"""
import areas
import shapely
from shapely.geometry import box
import trail_names

# strips one hundredth of a degree wide, west to east: BLM, then the ground asked about
CASES = [  # ground, states, square, source, more properties, "via" of the second piece
    ("S", ("UT",), "moab", "BLM", {}, "S"), ("P", ("UT",), "moab", "BLM", {}, "P"), ("T", ("UT",), "moab", "BLM", {}, "O"),
    ("O", ("UT",), "moab", "BLM", {}, "O"),                                                  # national forest, park, refuge, Reclamation
    (None, ("OR",), "granite", "BLM", {}, "O"), (None, ("MT",), "butte", "BLM", {}, "O"),       # no private land in these states' files
    (None, ("UT",), "moab", "BLM", {}, None), (None, ("CA",), "moab", "BLM", {}, None),         # a gap: not known, so nothing is said
    ("S", ("UT",), "moab", "USGS", {"use": "ATV trail"}, "S"), ("S", ("UT",), "moab", "OpenStreetMap", {"note": "BLM: Motorcycles only"}, "S"),
    ("S", ("UT",), "moab", "USGS", {"use": "ATV trail", "note": "State record: ATVs only"}, None),   # the state's own record decides there
    ("S", ("UT",), "moab", "USGS", {"use": "ATV trail", "by": "Utah"}, None),
]
for whose, states, square, source, more, want in CASES:
    shapes = [box(-110.00, 38.0, -109.99, 38.1)] + ([box(-109.99, 38.0, -109.98, 38.1)] if whose else [])
    trail_names._land = shapely.STRtree(shapes), ["B", whose]
    areas.STATES, areas.AREA, areas.BOX = states, square, (-110.0, 38.0, -109.0, 38.5)
    trail_names._boxes = [areas.BOX] if states[0] in ("OR", "MT") else []
    line = {"type": "Feature", "properties": {"source": source, "motor": True, **more}, "geometry": {"type": "LineString", "coordinates": [[-109.995, 38.05], [-109.985, 38.05]]}}
    got = trail_names.across([line], trails=True)
    assert got[0]["properties"].get("via") is None and got[-1]["properties"].get("via") == want, (whose, states, source, more, [f["properties"] for f in got])
    assert got[0]["geometry"]["coordinates"][0] == [-109.995, 38.05] and got[-1]["geometry"]["coordinates"][-1] == [-109.985, 38.05]
road = {"type": "Feature", "properties": {"kind": "open", "open": True}, "geometry": {"type": "LineString", "coordinates": [[-109.995, 38.05], [-109.985, 38.05]]}}
areas.STATES, trail_names._boxes, trail_names._land = ("OR",), [areas.BOX], (shapely.STRtree([box(-110.00, 38.0, -109.99, 38.1)]), ["B"])
a, b = trail_names.across([road])
assert a["properties"].get("open") and not b["properties"].get("open") and b["properties"]["kind"] == "other" and b["properties"]["via"] == "O"
print(f"land: {len(CASES) + 1} of {len(CASES) + 1} cases right")
