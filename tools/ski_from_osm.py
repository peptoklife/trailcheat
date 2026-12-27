"""What would change on a 3D ski map if the names and ratings of its runs came from OpenStreetMap wherever it has them. A report only: it writes nothing.

    python3 tools/ski_from_osm.py vail            the list for one resort (ski/<slug>/data/runs.geojson against its OpenStreetMap file)
    python3 tools/ski_from_osm.py vail --osm F    with the OpenStreetMap file somewhere else

No line would go: a piece keeps the name or rating it has now where OpenStreetMap has none, and those are listed as "no source left".
"""
import argparse
import collections
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLOR = {"novice": "green", "easy": "green", "intermediate": "blue", "advanced": "black", "expert": "expert", "extreme": "expert", "freeride": "expert"}

ORDER = ("green", "blue", "black", "expert")


def plain(n):
    return re.sub(r"[^a-z0-9]", "", (n or "").lower().replace("&", "and"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--osm")
    a = ap.parse_args()
    osm = a.osm or next((p for p in (os.path.join(ROOT, *up, "workshop", d, "resorts", a.slug, "data", "osm.json") for up in ((), ("..", "..", ".."))
                                     for d in ("ski-maps-overnight", "ski-maps")) if os.path.exists(p)), None)
    if not osm:
        raise SystemExit(f"no OpenStreetMap file found for {a.slug}: say where it is with --osm")
    with open(osm) as f:
        every = json.load(f)["elements"]
    tags = {e["id"]: e.get("tags") or {} for e in every if e["type"] == "way"}
    above = collections.defaultdict(list)                       # a way can have its name or rating from the relation it is in
    for e in every:
        if e["type"] == "relation" and any(k.startswith("piste:") for k in e.get("tags") or {}):
            for m in e.get("members", []):
                if m["type"] == "way":
                    above[m["ref"]].append(e["tags"])
            tags.setdefault(e["id"], e["tags"])
    path = os.path.join("ski", a.slug, "data", "runs.geojson")
    if os.path.exists(os.path.join(ROOT, path)):
        with open(os.path.join(ROOT, path)) as f:
            text = f.read()
    else:                                                       # a copy of the repository that holds only some of the ski maps
        text = subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + path], capture_output=True, text=True, check=True).stdout
    runs = [x["properties"] for x in json.loads(text)["features"]]
    known = {plain(t.get(k)) for t in list(tags.values()) + [t for v in above.values() for t in v] for k in ("name", "piste:name", "alt_name") if t.get(k)}

    def find(i, *keys):
        return next((t[k] for t in [tags.get(i, {})] + above[i] for k in keys if t.get(k)), None)
    spelled, other, bare, gone, colors, unrated, same, after = [], [], [], [], [], [], 0, set()
    for p in runs:
        i, now = p.get("osm_id"), p.get("name")
        name = find(i, "piste:name") or find(i, "name")      # a run along a road has the road's name in "name" and its own in "piste:name"
        level = COLOR.get(find(i, "piste:difficulty"))
        after.add(plain(name or now))
        if name and now != name:
            (spelled if plain(name) == plain(now) else other).append((now, name, i))
        elif now and not name:
            (bare if plain(now) in known else gone).append((now, i))
        if level and p.get("color") != level:
            colors.append((now or "(no name)", p.get("color"), level, i))
        elif not level:
            unrated.append((now or "(no name)", p.get("color"), i))
        same += (now or None) == name and p.get("color") == level
    print(f"{a.slug}: {len(runs)} pieces of run, {len({p['name'] for p in runs if p.get('name')})} names. {same} pieces would stay exactly as they are. No piece would go.")
    lost = sorted({(p["name"], p["osm_id"]) for p in runs if p.get("name") and plain(p["name"]) not in after})
    softer = [r for r in colors if r[2] in ORDER and r[1] in ORDER and ORDER.index(r[2]) < ORDER.index(r[1])]
    for title, rows in (("Names that would no longer be on the map, because every piece takes another name: keep these", lost), ("Ratings that would become EASIER than now: keep the harder one", [(n, f"{x} -> {y}", i) for n, x, y, i in softer]),
                        ("Only the spelling of the name would change (now -> OpenStreetMap)", spelled), ("The name would change (now -> OpenStreetMap)", other),
                        ("The rating would change (name: now -> OpenStreetMap)", colors),
                        ("NO SOURCE LEFT for the name: OpenStreetMap has it nowhere in its file for this resort", gone),
                        ("OpenStreetMap has the name on another piece, not on this one", bare), ("NO SOURCE LEFT for the rating: OpenStreetMap has none on the piece", unrated)):
        print(f"\n{title}: {len(rows)}")
        for k, n in sorted(collections.Counter((*map(str, r[:-1]),) for r in rows).items()):
            print("  " + (f"{k[0]}: {k[1]} -> {k[2]}" if len(k) == 3 else " -> ".join(k) if rows is spelled or rows is other else ", ".join(k)) + (f"  ({n} pieces)" if n > 1 else ""))


if __name__ == "__main__":
    main()
