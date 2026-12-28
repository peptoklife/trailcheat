"""Test layers/permits.json, the hikes and riding places with permits, fees, timed entry and closures that js/permits.js shows. The file is written by hand.

    python3 tools/check_permits.py [--store <folder with layers/<id>/<version>/>]

Each hike: "area" (square id), "names" (how the trail's name starts, or the number of a Forest Service route without a name; "*": every hiking trail in the box, with "wild" only those in
wilderness), "not" (names that start the same and are not meant), "box" (west, south, east, north), "rules" ([what, plain sentence] in our own words), "by" and "link" (the official page),
"more" (other official pages), "read" (the day a person or tool read it there), "aka" ([name for Search, lng, lat]), "long" (long trails that Search knows by one point
only: said there too), "road" (also said to
trips by car), "land" (also said on a tap on land of these names or, where it has none, of this kind), "parts" (several boxes for a long place; "box" is the one around them).
"from": whose words these are, where it was not simply an official page read by us (said instead of "Read on the official page"); "alert": one sentence
for hours or closed ground without an outline, and "marks" ([lng, lat, words] at a staging area): js/place-alerts.js puts them on the map and on the riding card; "along": its motor trails carry the words "No motor vehicles from sunset to sunrise"; "trails": said on its trails only, not on roads and streets between them;
"water": also said on a tap on a lake or creek in the box. "land" may name a wilderness too.
"ride": a riding place. It is said on motor trails, motor routes and roads and to trips with a motor; with "foot" also on hiking trails and to
walkers and cyclists, with "bike" also to trips by bicycle.
"ground": closed to everyone, on foot too: said at any tap and pin inside, with or without a land record and whatever is switched off, and as CLOSED GROUND at the start of the name of a track in a saved file.
"alertfor": ["foot", "bicycle"] where the closure told in "alert" is for walkers and cyclists too, ["bicycle"] for cyclists only: a trip of theirs then says it at the top. Without it an alert is for motor vehicles.
"states": what a state asks of an off-highway vehicle, one sentence each ("say", "by", "link", "more", "read"). A state that is not there gets
the words "could not be read" from js/permits.js. A rule that cannot be read on an official page is left out.
A square whose trails are not on this computer is named and not tested. Rules older than 120 days are listed: read them again.
"""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORBIDDEN = r"you may go|no permit (is )?(needed|required)"
MOTOR = ("trails", "mvum_trails", "mvum_roads", "roads_added")


def bare(s):                                                # as bare() in js/map.js
    s = re.sub(r"['\u2018\u2019`.]", "", s.lower())
    s = re.sub(r"[-\u2013/,()]+", " ", re.sub(r"\s*&\s*", " and ", s))
    return re.sub(r"\s+", " ", s).strip()


def lines_of(area, store, name):
    """The lines of one layer of a square: [] when it has no such layer, None when its file is not here."""
    if name not in area["files"]:
        return []
    tries = [os.path.join(ROOT, "layers", area["id"], name + ".json")]
    if area.get("from") and store:
        folder = os.path.join(store, "layers", area["id"])
        tries += [os.path.join(folder, v, name + ".json") for v in sorted(os.listdir(folder)) if v in area["from"]] if os.path.isdir(folder) else []
    for path in tries:
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)["features"]
    out = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:layers/{area['id']}/{name}.json"], capture_output=True)
    return json.loads(out.stdout)["features"] if out.returncode == 0 else None


def main():
    store = sys.argv[sys.argv.index("--store") + 1] if "--store" in sys.argv else None
    with open(os.path.join(ROOT, "layers", "permits.json")) as f:
        data = json.load(f)
    hikes = data["hikes"]
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    with open(os.path.join(ROOT, "data", "riding_places.json")) as f:
        riding = json.load(f)
    areas = {a["id"]: a for a in (areas["areas"] if isinstance(areas, dict) else areas)}
    with open(os.path.join(ROOT, "js", "permits.js")) as f:
        hosts = set(re.findall(r"'([a-z0-9.-]+\.[a-z]+)'", f.read().split("HOSTS = [")[1].split("]")[0]))
    bad, old, untested, seen, kept = [], [], [], set(), {}
    known = {c for a in areas.values() if a.get("country", "United States") == "United States" for c in a.get("states", [])}
    for code, s in data["states"].items():
        if code not in known:
            bad.append(f"{code}: no square of this state")
        for url in [s["link"]] + [m[1] for m in s.get("more", [])]:
            if url.split("/")[2] not in hosts:
                bad.append(f"{code}: {url} is not on a host js/permits.js allows")
        if s["say"].count(". ") or re.search(FORBIDDEN, s["say"], re.I):
            bad.append(f"{code}: one sentence, and never that people may go")
        day = datetime.date.fromisoformat(s["read"])
        if day > datetime.date.today():
            bad.append(f"{code}: was read in the future")
        if (datetime.date.today() - day).days > 120:
            old.append(code)
    print("No state rule, so the map says it could not be read:", ", ".join(sorted(known - set(data["states"]))))
    for h in hikes:
        def wrong(what):
            bad.append(f"{h['id']}: {what}")
        if h["id"] in seen:
            wrong("this id is used twice")
        seen.add(h["id"])
        w, s, e, n = h["box"]
        if not (w < e and s < n):
            wrong("the box is empty")
        parts = h.get("parts", [h["box"]])
        if any(not (b[0] < b[2] and b[1] < b[3]) for b in parts) or [f(b[i] for b in parts) for i, f in enumerate((min, min, max, max))] != h["box"]:
            wrong("its parts do not fit its box")
        if any(h.get(k, 1) != 1 for k in ("ride", "foot", "bike", "road", "wild", "along", "trails", "water", "ground")):
            wrong("a switch is 1 or not there")
        if (h.get("foot") or h.get("bike")) and not h.get("ride"):
            wrong("foot and bike are for riding places")
        if "alertfor" in h and not (h.get("alert") and h["alertfor"] in (["foot", "bicycle"], ["bicycle"])):
            wrong("alertfor names foot and bicycle, or bicycle, and needs an alert")
        if h.get("ground") and not (h.get("ride") and h.get("foot") and h.get("bike") and h.get("alert") and h.get("alertfor") == ["foot", "bicycle"] and h["names"] == ["*"] and h["rules"][0][0] == "Closed"):
            wrong("ground is for a place closed to everyone: ride, foot, bike, an alert for everyone, every name, and Closed as its first rule")
        for url in [h["link"]] + [m[1] for m in h.get("more", [])]:
            if not re.match(r"https://[a-z0-9.-]+/", url) or url.split("/")[2] not in hosts:
                wrong(f"{url} is not on a host js/permits.js allows")
        for kind, words in h["rules"]:
            if re.search(FORBIDDEN, words, re.I):
                wrong("says that people may go: say what the official page asks for")
        read = datetime.date.fromisoformat(h["read"])
        if read > datetime.date.today():
            wrong("was read in the future")
        if (datetime.date.today() - read).days > 120:
            old.append(h["id"])
        for name, x, y in h.get("aka", []):
            if h.get("ride") and [name, x, y] not in [r[:3] for r in riding.get(h["area"], [])]:
                wrong(f"{name} is not in data/riding_places.json: Search would not find it")
            if not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in parts):
                wrong(f"{name} is outside the box")
        if h["area"] not in areas:
            wrong(f"no square {h['area']}")
            continue
        found = []
        for name in ([m for m in MOTOR if not h.get("trails") or m.endswith("trails")] if h.get("ride") else ("trails",)):
            key = h["area"], name
            if key not in kept:
                kept[key] = lines_of(areas[h["area"]], store, name)
            if kept[key] is None:
                untested.append("/".join(key))
            found += [(t, name != "trails" or bool(t["properties"].get("motor") or t["properties"].get("vehicle"))) for t in kept[key] or []]
        if not found:
            continue
        hit = {}
        for t, motor in found:
            p, g = t["properties"], t["geometry"]
            if motor != bool(h.get("ride")) and not (h.get("foot") and not motor):
                continue
            lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            if not any(b[0] <= c[0] <= b[2] and b[1] <= c[1] <= b[3] for b in parts for line in lines for c in line):
                continue
            mine = [bare(p[k]) for k in ("name", "part", "also") if p.get(k)]
            if not p.get("name") and p.get("symbol") and p.get("id"):          # a Forest Service route without a name goes by its number
                mine.append(bare(str(p["id"])))
            if any((m + " ").startswith(bare(name) + " ") for m in mine for name in h.get("not", [])):
                continue
            for name in h["names"]:
                if name == "*" and (not h.get("wild") or p.get("wilderness")) and not (h.get("ride") and p.get("kind") == "main") or any((m + " ").startswith(bare(name) + " ") for m in mine):
                    hit.setdefault(name, set()).add(p.get("name"))
        if not hit:                                         # a rule for a badge or for a piece of land has no line of its own
            for f in [f for name in ("sites", "land") for f in lines_of(areas[h["area"]], store, name) or []]:
                mine = [bare(f["properties"][k]) for k in ("name", "kind") if f["properties"].get(k)]
                for name in h["names"] + h.get("land", []):
                    if any((m + " ").startswith(bare(name) + " ") for m in mine):
                        hit.setdefault(name, set()).add(f["properties"].get("name"))
        if not hit:
            wrong(f"no {'road or trail' if h.get('ride') else 'trail'} in {h['area']} by these names in the box")
        elif "-v" in sys.argv:
            print(h["id"], {k: sorted(str(x) for x in v)[:6] for k, v in hit.items()}, "| no trail:", [x for x in h["names"] if x not in hit])
    if untested:
        print("Not tested, their trails are not here:", ", ".join(sorted(set(untested))))
    if old:
        print("Read these again, over 120 days old:", ", ".join(old))
    print("\n".join(bad) if bad else f"{sum(not h.get('ride') for h in hikes)} hikes, {sum(bool(h.get('ride')) for h in hikes)} riding places, {len(data['states'])} states: right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
