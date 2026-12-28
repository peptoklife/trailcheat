"""A state's motor trail with closed days (tools/seasons.py, or the state's own record) can run on a Forest Service route that is listed for longer.
build_layers.py draws such a stretch once, as the Forest Service's route, so the state's days would be lost. mark() writes them on it:
    state_trail  whose season it is, "Stony Spur II Trail"      state_off  the days it is closed, "11/01-04/30"
settle() in js/vehicles.js reads them for the popup, "What are you driving?" and the trip planner: on days the two disagree nothing is listed for sure.
A route is cut at its own points where the state's trail joins and leaves it. No point is moved, added or left out."""
import datetime
import math
import re

SIDE = 25.0          # metres between the two lines, and TURN degrees between their headings: as Records in build_routes.py
TURN = 30
LEAST = 200.0        # a shorter piece is a crossing, or the two lines drawing a bend differently
FIELDS = ("state_trail", "state_off")


def days(note):
    """"State record: closed November 1 - March 31" as "11/01-03/31". "" where the note has no closed days."""
    when = lambda m, d: f"{datetime.datetime.strptime(m[:3], '%b').month:02d}/{int(d):02d}"
    return ",".join(when(a, b) + "-" + when(c, d) for a, b, c, d in
                    re.findall(r"\bclosed ([a-z]{3,9}) (\d+) - ([a-z]{3,9}) (\d+)", note or "", re.I))


def parts(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []


def mark(routes, trails):
    # "USGS trail records": named a motor trail by its name only, its days in tools/seasons.py come from the Forest Service itself (Flambeau), not from a state
    trails = [f for f in trails if f["properties"].get("by") not in (None, "", "USGS trail records") and f["properties"].get("motor") and not f["properties"].get("wilderness") and days(f["properties"].get("note"))]
    if not trails:
        return routes
    ky = 111132.0
    kx = ky * math.cos(math.radians(parts(trails[0]["geometry"])[0][0][1]))
    grid, cell = {}, 50.0
    for f in trails:
        said = (f["properties"].get("name") or "", days(f["properties"]["note"]))
        for line in parts(f["geometry"]):
            for a, b in zip(line, line[1:]):
                ax, ay, bx, by = a[0] * kx, a[1] * ky, b[0] * kx, b[1] * ky
                n = int(math.hypot(bx - ax, by - ay) / 20) + 1
                for k in {(int((ax + (bx - ax) * i / n) // cell), int((ay + (by - ay) * i / n) // cell)) for i in range(n + 1)}:
                    grid.setdefault(k, []).append((ax, ay, bx, by, said))

    def beside(a, b):
        """The state's trail that this piece between two points runs on, or None: at least 80 percent of it, or 200 m of a long one (it cannot be cut there, so the stricter counts for all of it)."""
        ax, ay, bx, by = a[0] * kx, a[1] * ky, b[0] * kx, b[1] * ky
        n, head, votes = int(math.hypot(bx - ax, by - ay) / 25) + 1, math.atan2(by - ay, bx - ax), {}
        for i in range(n):
            x, y = ax + (bx - ax) * (i + 0.5) / n, ay + (by - ay) * (i + 0.5) / n
            here = set()
            for cx in (-1, 0, 1):
                for cy in (-1, 0, 1):
                    for px, py, qx, qy, said in grid.get((int(x // cell) + cx, int(y // cell) + cy), ()):
                        vx, vy = qx - px, qy - py
                        t = max(0, min(1, ((x - px) * vx + (y - py) * vy) / (vx * vx + vy * vy or 1)))
                        turn = abs(math.degrees(math.atan2(vy, vx) - head)) % 180
                        if math.hypot(px + t * vx - x, py + t * vy - y) <= SIDE and min(turn, 180 - turn) <= TURN:
                            here.add(said)
            for said in here:
                votes[said] = votes.get(said, 0) + 1
        best = max(sorted(votes), key=votes.get) if votes else None
        return best if best and (votes[best] >= 0.8 * n or votes[best] * math.hypot(bx - ax, by - ay) / n >= LEAST) else None

    out = []
    for f in routes:
        cut = []                                    # [whose season, the points]
        for line in parts(f["geometry"]):
            runs = []
            for a, b in zip(line, line[1:]):
                said = beside(a, b)
                if runs and runs[-1][0] == said:
                    runs[-1][1].append(b)
                else:
                    runs.append([said, [a, b]])
            size = lambda pts: sum(math.hypot((q[0] - p[0]) * kx, (q[1] - p[1]) * ky) for p, q in zip(pts, pts[1:]))
            for i, r in enumerate(runs):            # a short gap in a shared stretch belongs to it
                if r[0] is None and 0 < i < len(runs) - 1 and runs[i - 1][0] == runs[i + 1][0] and size(r[1]) < LEAST:
                    r[0] = runs[i - 1][0]
            joined = []
            for said, pts in runs:
                if joined and joined[-1][0] == said:
                    joined[-1][1] += pts[1:]
                else:
                    joined.append([said, list(pts)])
            joined = [[said if said and size(pts) >= LEAST else None, pts] for said, pts in joined]
            for said, pts in joined:
                if cut and cut[-1][0] == said and cut[-1][1][-1] == pts[0] and pts is not joined[0][1]:
                    cut[-1][1] += pts[1:]
                else:
                    cut.append([said, pts])
        if not any(said for said, _ in cut):
            out.append(f)
            continue
        for said in dict.fromkeys(said for said, _ in cut):
            lines = [pts for s, pts in cut if s == said]
            g = {"type": "LineString", "coordinates": lines[0]} if len(lines) == 1 else {"type": "MultiLineString", "coordinates": lines}
            out.append({**f, "geometry": g, "properties": {**f["properties"], **(dict(zip(FIELDS, said)) if said else {})}})
    return out
