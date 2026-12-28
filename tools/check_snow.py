"""Are the snowmobile trails still told apart rightly? A tap on one names its maker by a rule (SNOW_FROM and snowFrom() in js/map.js), not by a word in
the file: a line with a number is the Forest Service's, "VAST snowmobile trail ..." is Vermont's, any other in a square of Washington or New Hampshire is
that state's. This tool asks the three states for their lines, checks the number of records against the server's own count, and looks whether every line
the rule gives to a state lies on that state's lines. Run it after every rebuild of a snow_trails file there, and before a state is added.

    python3 tools/check_snow.py [--store <folder of the stored layer files>]        exits with 1 when a line is on the wrong list
"""
import json
import os
import subprocess
import sys
import urllib.parse
import urllib.request

import new_hampshire
import vermont
import washington

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
STORE = sys.argv[sys.argv.index("--store") + 1] if "--store" in sys.argv else ""
CELL = 0.0007                               # degrees: squares of 60 to 80 m
STATES = {"WA": (washington.SNOW, "1=1"),   # the same service and the same question as in each state's own file
          "NH": (new_hampshire.TRAILS, "SNOWMACHINE='Y'"),
          "VT": (vermont.SCORP, "DataSource='VAST' AND SNOMBL=1 AND Audience='Public'")}


def ask(url, **p):
    data = urllib.parse.urlencode({**p, "f": "json"}).encode()
    got = json.load(urllib.request.urlopen(urllib.request.Request(url + "/query", data=data, headers={"User-Agent": "Mozilla/5.0 (map data check)"}), timeout=120))
    if "error" in got:
        raise SystemExit(f"{url}: {got['error']}")
    return got


def squares(line):
    for a, b in zip(line, line[1:]):
        n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / CELL * 2))
        for i in range(n + 1):
            yield int((a[0] + (b[0] - a[0]) * i / n) // CELL), int((a[1] + (b[1] - a[1]) * i / n) // CELL)


def on(state):
    url, where = STATES[state]
    ids = ask(url, where=where, returnIdsOnly="true")["objectIds"] or []
    count, got, out = ask(url, where=where, returnCountOnly="true")["count"], 0, set()
    for i in range(0, len(ids), 200):
        part = ask(url, objectIds=",".join(map(str, ids[i:i + 200])), outSR=4326, geometryPrecision=6)["features"]
        got += len(part)
        for f in part:
            for line in (f.get("geometry") or {}).get("paths", []):
                out.update(squares(line))
    if not count or got != count:
        raise SystemExit(f"{state}: the server counts {count} records and sent {got}")
    print(f"{state}: {got} records, as the server counts")
    return out


def rule(p, states):                        # as snowFrom() in js/map.js: change both
    if p.get("id"):
        return None
    if (p.get("name") or "").startswith("VAST snowmobile trail"):
        return "VT"
    return "NH" if "NH" in states else "WA" if "WA" in states else ""


def layer(area):
    tail = f"{area['id']}/snow_trails.json"
    places = [os.path.join(ROOT, "layers", tail)]
    if area.get("from") and STORE:
        places = [os.path.join(STORE, area["from"], "snow_trails.json"), os.path.join(STORE, "layers", area["id"], area["from"].split("/")[-1], "snow_trails.json")]
    for f in places:
        if os.path.exists(f):
            return json.load(open(f))["features"]
    got = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:layers/{tail}"], capture_output=True)      # a copy of the repository without its layers
    if got.returncode or area.get("from"):
        raise SystemExit(f"{area['id']}: its snow_trails file is not here" + ("" if STORE else " (give --store)"))
    return json.loads(got.stdout)["features"]


def main():
    lines, right, numbered, wrong = {s: on(s) for s in STATES}, dict.fromkeys(STATES, 0), 0, 0
    for area in json.load(open(os.path.join(ROOT, "layers", "areas.json"))):
        states = area.get("states") or []
        if not set(states) & set(STATES) or "snow_trails" not in area["files"]:
            continue
        for f in layer(area):
            state, g = rule(f["properties"], states), f["geometry"]
            if state is None:
                numbered += 1
                continue
            at = [q for line in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]) for q in squares(line)]
            near = sum(any((x + i, y + j) in lines.get(state, ()) for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in at)
            if state and at and near > 0.8 * len(at):
                right[state] += 1
            else:
                wrong += 1
                print(f"WRONG {area['id']}: \"{f['properties'].get('name', '')}\" is taken for {state or 'no state'}, but does not lie on its lines")
    print(f"{sum(right.values())} lines right {right}, {wrong} wrong, {numbered} with a Forest Service number")
    return 1 if wrong or not sum(right.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
