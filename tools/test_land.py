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
# Short stretches between two pieces of BLM land: (states, ground, metres, the "via" of each piece from west to east)
M = 1 / 87600                                       # degrees of longitude in a metre at 38.05 N
SHORT = [(("UT",), "P", 20, [None, "P", None]), (("UT",), "T", 5, [None, "O", None]), (("UT",), "S", 29, [None, "S", None]), (("UT",), "O", 12, [None, "O", None]),
         (("UT",), "P", 1, [None]), (("UT",), None, 20, [None]), (("OR",), None, 5, [None]), (("OR",), None, 20, [None, "O", None])]
for states, whose, wide, want in SHORT:
    e = -109.99 + wide * M
    shapes, whom = [box(-110.00, 38.0, -109.99, 38.1), box(e, 38.0, -109.97, 38.1)], ["B", "B"]
    if whose:
        shapes, whom = shapes + [box(-109.99, 38.0, e, 38.1)], whom + [whose]
    areas.STATES, trail_names._land, trail_names._boxes = states, (shapely.STRtree(shapes), whom), [areas.BOX] if states[0] == "OR" else []
    corners = [[-109.995, 38.05], [-109.99, 38.05], [e, 38.05], [-109.98, 38.05]]
    got = trail_names.across([{"type": "Feature", "properties": {"source": "BLM", "motor": True}, "geometry": {"type": "LineString", "coordinates": corners}}], trails=True)
    assert [f["properties"].get("via") for f in got] == want, (states, whose, wide, [f["properties"].get("via") for f in got])
# a gap of 20 m between BLM's land and a private lot: the stricter side has it
trail_names._land, trail_names._boxes = (shapely.STRtree([box(-110.00, 38.0, -109.99, 38.1), box(-109.99 + 20 * M, 38.0, -109.97, 38.1)]), ["B", "P"]), []
a, b = trail_names.across([{"type": "Feature", "properties": {"source": "BLM", "motor": True}, "geometry": {"type": "LineString", "coordinates": corners}}], trails=True)
assert "via" not in a["properties"] and b["properties"]["via"] == "P" and b["geometry"]["coordinates"][0] == [-109.99, 38.05]
# 20 m of BLM land between 5 m of a private lot and the forest: the private side has it
w, m, e = -109.99, -109.99 + 5 * M, -109.99 + 25 * M
trail_names._land = shapely.STRtree([box(-110.0, 38.0, w, 38.1), box(w, 38.0, m, 38.1), box(m, 38.0, e, 38.1), box(e, 38.0, -109.97, 38.1)]), ["B", "P", "B", "O"]
got = trail_names.across([{"type": "Feature", "properties": {"source": "BLM", "motor": True}, "geometry": {"type": "LineString", "coordinates": [[-109.995, 38.05], [w, 38.05], [m, 38.05], [e, 38.05], [-109.98, 38.05]]}}], trails=True)
assert [f["properties"].get("via") for f in got] == [None, "P", "O"] and got[1]["geometry"]["coordinates"][-1] == [e, 38.05]
CASES += SHORT + [None, None]
print(f"land: {len(CASES) + 1} of {len(CASES) + 1} cases right")
