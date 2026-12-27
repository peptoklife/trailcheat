"""Test layers/permits.json, the hikes with permits, timed entry and closures that js/permits.js shows. The file is written by hand.

    python3 tools/check_permits.py [--store <folder with layers/<id>/<version>/>]

Each hike: "area" (square id), "names" (how the trail's name starts; "*": every hiking trail in the box, with "wild" only those in
wilderness), "not" (names that start the same and are not meant), "box" (west, south, east, north), "rules" ([what, plain sentence] in our own words), "by" and "link" (the official page),
"more" (other official pages), "read" (the day a person or tool read it there), "aka" ([name for Search, lng, lat]), "long" (long trails that Search knows by one point
only: said there too), "road" (also said to
trips by car), "land" (also said on a tap on the land of this name). A rule that cannot be read on an official page is left out.
A square whose trails are not on this computer is named and not tested. Rules older than 120 days are listed: read them again.
"""
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def bare(s):                                                # as bare() in js/map.js
    s = re.sub(r"['\u2018\u2019`.]", "", s.lower())
    s = re.sub(r"[-\u2013/,()]+", " ", re.sub(r"\s*&\s*", " and ", s))
    return re.sub(r"\s+", " ", s).strip()


def trails(area, store):
    tries = [os.path.join(ROOT, "layers", area["id"], "trails.json")]
    if area.get("from") and store:
        folder = os.path.join(store, "layers", area["id"])
        tries += [os.path.join(folder, v, "trails.json") for v in sorted(os.listdir(folder)) if v in area["from"]] if os.path.isdir(folder) else []
    for path in tries:
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)["features"]
    out = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:layers/{area['id']}/trails.json"], capture_output=True)
    return json.loads(out.stdout)["features"] if out.returncode == 0 else None


def main():
    store = sys.argv[sys.argv.index("--store") + 1] if "--store" in sys.argv else None
    with open(os.path.join(ROOT, "layers", "permits.json")) as f:
        hikes = json.load(f)["hikes"]
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    areas = {a["id"]: a for a in (areas["areas"] if isinstance(areas, dict) else areas)}
    with open(os.path.join(ROOT, "js", "permits.js")) as f:
        hosts = set(re.findall(r"'([a-z0-9.-]+\.[a-z]+)'", f.read().split("HOSTS = [")[1].split("]")[0]))
    bad, old, untested, seen, kept = [], [], [], set(), {}
    for h in hikes:
        def wrong(what):
            bad.append(f"{h['id']}: {what}")
        if h["id"] in seen:
            wrong("this id is used twice")
        seen.add(h["id"])
        w, s, e, n = h["box"]
        if not (w < e and s < n):
            wrong("the box is empty")
        for url in [h["link"]] + [m[1] for m in h.get("more", [])]:
            if not re.match(r"https://[a-z0-9.-]+/", url) or url.split("/")[2] not in hosts:
                wrong(f"{url} is not on a host js/permits.js allows")
        for kind, words in h["rules"]:
            if re.search(r"you may go|no permit (is )?(needed|required)", words, re.I):
                wrong("says that people may go: say what the official page asks for")
        read = datetime.date.fromisoformat(h["read"])
        if read > datetime.date.today():
            wrong("was read in the future")
        if (datetime.date.today() - read).days > 120:
            old.append(h["id"])
        for name, x, y in h.get("aka", []):
            if not (w <= x <= e and s <= y <= n):
                wrong(f"{name} is outside the box")
        if h["area"] not in areas:
            wrong(f"no square {h['area']}")
            continue
        if h["area"] not in kept:
            kept[h["area"]] = trails(areas[h["area"]], store)
        if kept[h["area"]] is None:
            untested.append(h["area"])
            continue
        hit = {}
        for t in kept[h["area"]]:
            p, g = t["properties"], t["geometry"]
            if p.get("motor") or p.get("vehicle"):
                continue
            lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            if not any(w <= c[0] <= e and s <= c[1] <= n for line in lines for c in line):
                continue
            mine = [bare(p[k]) for k in ("name", "part", "also") if p.get(k)]
            if any((m + " ").startswith(bare(name) + " ") for m in mine for name in h.get("not", [])):
                continue
            for name in h["names"]:
                if name == "*" and (not h.get("wild") or p.get("wilderness")) or any((m + " ").startswith(bare(name) + " ") for m in mine):
                    hit.setdefault(name, set()).add(p.get("name"))
        if not hit:
            wrong(f"no trail in {h['area']} by these names in the box")
        elif "-v" in sys.argv:
            print(h["id"], {k: sorted(str(x) for x in v)[:6] for k, v in hit.items()}, "| no trail:", [x for x in h["names"] if x not in hit])
    if untested:
        print("Not tested, their trails are not here:", ", ".join(sorted(set(untested))))
    if old:
        print("Read these again, over 120 days old:", ", ".join(old))
    print("\n".join(bad) if bad else f"{len(hikes)} hikes: right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
