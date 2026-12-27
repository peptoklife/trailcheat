"""Write layers/names.json: the landmarks of every area (towns, lakes, summits, campgrounds and so on), so Search knows them all
over the map without loading every area's full list of names, and layers/towns.json: only the towns, small, which Search reads
first. The site needs both, always made together. Run it after the areas are built.

    python3 tools/build_names.py
"""
import json
import os

import areas
import build_sizes

KINDS = {"Town or place", "Wilderness", "Lake", "Reservoir", "Summit", "Gap", "Range", "Falls", "Campground, trailhead or site",
         "4x4 road or trail (jeep, UTV)", "Motorcycle trail", "ATV trail", "Bicycle trail"}      # well-known trails, data/trail_names.json


def main():
    out, towns, seen, old = {}, {}, set(), {}
    with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
        stored = {x["id"] for x in json.load(f) if x.get("from")}
    if stored:
        for name in ("names", "towns"):
            with open(os.path.join(areas.ROOT, "layers", name + ".json")) as f:
                old[name] = json.load(f)
    for a in areas.AREAS:
        path = os.path.join(areas.ROOT, "layers", a, "places.json")
        if not os.path.exists(path):
            if a in stored:                             # only in the storage, not on this computer: keep what the list had
                out[a] = [r for r in old["names"].get(a) or [] if tuple(r) not in seen]
                towns[a] = old["towns"].get(a) or []
                seen.update(map(tuple, out[a]))
            continue
        rows, towns[a] = [], []
        with open(path) as f:
            for name, kind, *at in json.load(f):
                if kind == "Town or place" and [name, kind, *at] not in towns[a]:
                    towns[a].append([name, kind, *at])      # not rounded: the same spot as in the area's own list
                if kind not in KINDS:
                    continue
                if kind not in ("Wilderness", "Lake", "Reservoir") and len(at) == 4:
                    at = [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
                row = [name, kind] + [round(v, 4) for v in at]
                if tuple(row) not in seen:              # on a border both areas have it
                    seen.add(tuple(row))
                    rows.append(row)
        out[a] = rows
    for name, d in (("names", out), ("towns", towns)):
        path = os.path.join(areas.ROOT, "layers", name + ".json")
        with open(path + ".new", "w") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".new", path)
        print(f"{name}.json: {sum(map(len, d.values()))} names in {len(d)} areas, {os.path.getsize(path) / 1e6:.2f} MB")
    build_sizes.write()


if __name__ == "__main__":
    main()
