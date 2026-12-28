#!/usr/bin/env python3
"""A second name holds only on the ground of the way that has it, never for every line of that name in the square. Made-up lines: python3 tools/test_second.py"""
import trail_names

NORTH, SOUTH = ([[-122.60, y], [-122.60, y + 0.005], [-122.60, y + 0.01]] for y in (37.90, 37.70))
way = lambda name, line, also=None: {"properties": {"name": name, "kind": "path", **({"also": also} if also else {})}, "geometry": {"type": "LineString", "coordinates": line}}
trail_names.load = lambda name: [way("Coastal Trail", NORTH, "Bolinas Ridge Trail"), way("Coastal Trail", SOUTH), way("Pine Trail", NORTH, "Pine Trail North")] if name == "osm_names" else []
trail_names.sources = lambda: ([], [("Another Trail", [[-122.2, 37.8], [-122.2, 37.81]])], [])
trail_names.hard = lambda: trail_names.Names([])
trail_names.known = lambda: ([], {})
for what, name, line, want in (("on that very way", "Coastal Trail", NORTH, "Bolinas Ridge Trail"), ("twenty miles away", "Coastal Trail", SOUTH, None),
                               ("200 m beside it", "Coastal Trail", [[x + 0.0023, y] for x, y in NORTH], None), ("only a short first part on it", "Coastal Trail", NORTH[:2] + [[-122.62, 37.92]], None),
                               ("another trail on the same ground", "Ridge Trail", NORTH, None), ("the same words once more", "Pine Trail", NORTH, None), ("no name", None, NORTH, None)):
    got = trail_names.put([{"type": "Feature", "properties": {"name": name, "source": "USGS"}, "geometry": {"type": "LineString", "coordinates": line}}], trails=True)
    assert [f["properties"].get("also") for f in got] == [want], (what, got)
print("second names: right")
