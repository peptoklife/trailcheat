"""A trail whose own name says closed is drawn as closed, whoever takes that word out of the name first. Made-up lines: python3 tools/test_closed.py"""
import roads
import trail_names

LINE = [[-105.0300, 39.1100], [-105.0300, 39.1150], [-105.0300, 39.1200]]


def trail(name, line=LINE):
    return {"type": "Feature", "properties": {"name": name, "source": "OpenStreetMap"}, "geometry": {"type": "LineString", "coordinates": line}}


def built(name, others):
    """The trail as build_layers.py makes it, in a square where the names file has these other names."""
    trail_names.sources = lambda: ([], others, [])
    trail_names.hard = lambda: trail_names.Names([])
    trail_names.volunteers = lambda: set()
    trail_names.known = lambda: ([], {})
    return [f["properties"] for f in roads.open_trails(trail_names.put([trail(name)], trails=True))]


far = [("Some Other Trail", [[-105.2, 39.3], [-105.2, 39.31]])]      # put() does nothing at all in a square without names
for others in (far, [("Pine Road", LINE)], [("Creek Trail", LINE)], []):
    for name in ("Pine Road (Closed)", "Pine Road (abandoned)", "Pine Road (Section Closed)"):
        got = built(name, others)
        assert got and all(p.get("shut") is True for p in got), (name, others, got)
    for name in ("Pine Road", "Pine Road (Permit Required)", "Closed Canyon Trail", None):
        got = built(name, others)
        assert got and not any(p.get("shut") for p in got), (name, others, got)
print("closed trails stay closed: right")
