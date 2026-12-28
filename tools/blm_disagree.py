"""Where two records of BLM's disagree about a road (data/blm_disagree.geojson, each stretch looked up by hand).

BLM's route list keeps these stretches for authorized or permitted users, so they would be "closed to public motor vehicles". Inside a riding area that BLM designates Open the map and
the planner warn instead, in the words of ASK. A stretch with "says" gets those words, because BLM's own page settles it (McCain Valley Road: street-legal vehicles go to its
campground, off-highway vehicles may not). A stretch with "riders" is one that the list closes to off-highway riding only (the court's closure of March 24, 2026,
which leaves the open riding areas out): the words of RIDERS. build_layers.py and build_routes.py both read it, so that the popup and the planner say the same."""
import json
import math
import os

ASK = "BLM: its records disagree. The riding area is open to motor vehicles, but this route is listed for permitted users. Ask the field office"
RIDERS = "BLM: its records disagree. The riding area is open to motor vehicles, but its list of routes keeps riders off this one. Ask the field office"
NEAR = 5            # metres
_stretches = []


def stretches():
    if not _stretches:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "blm_disagree.geojson")) as f:
            _stretches.extend((g["geometry"]["coordinates"], g["properties"].get("says") or (RIDERS if g["properties"].get("riders") else ASK), bool(g["properties"].get("riders"))) for g in json.load(f)["features"])
    return _stretches


def words(a, b, riders=False):
    """The words for the piece of road from a to b (lon, lat), or None: not on such a stretch. riders: for a line closed to off-highway riding only."""
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    kx, ky = 111320 * math.cos(math.radians(y)), 111132
    for line, says, theirs in stretches():
        if theirs != riders or abs(line[0][1] - y) > .2 or abs(line[0][0] - x) > .2:
            continue
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            vx, vy, px, py = (bx - ax) * kx, (by - ay) * ky, (x - ax) * kx, (y - ay) * ky
            t = max(0, min(1, (px * vx + py * vy) / (vx * vx + vy * vy or 1)))
            if math.hypot(t * vx - px, t * vy - py) < NEAR:
                return says
    return None


def split(p, geometry):
    """A line of roads_added that BLM's list closes to the public -> [(geometry, words or None)], cut where a stretch begins or ends."""
    note = p.get("note") or ""
    riders = p.get("kind") == "other" and note.startswith("BLM: Closed to off-highway riding")
    if p.get("src") != "B" or not riders and (p.get("kind") != "closed" or "closed to public motor vehicles" not in note):
        return [(geometry, None)]
    out = []
    for line in [geometry["coordinates"]] if geometry["type"] == "LineString" else geometry["coordinates"]:
        run, last = [line[0]], False
        for a, b in zip(line, line[1:]):
            now = words(a, b, riders)
            if last is not False and now != last:
                out.append(({"type": "LineString", "coordinates": run}, last))
                run = [a]
            run.append(b)
            last = now
        if last is not False:
            out.append(({"type": "LineString", "coordinates": run}, last))
    return out if any(says for _, says in out) else [(geometry, None)]


def put(feats):
    """The same for the layer: such a stretch is a road with a limit, no closed road."""
    return [{**f, "properties": {**f["properties"], "kind": "other", "note": says} if says else f["properties"], "geometry": g} for f in feats for g, says in split(f["properties"], f["geometry"])]
