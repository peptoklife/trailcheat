"""Write layers/names.json: the landmarks of every area (towns, lakes, summits, campgrounds and so on), so Search knows them all
over the map without loading every area's full list of names. Run it after the areas are built.

    python3 tools/build_names.py
"""
import json
import os

import areas

KINDS = {"Town or place", "Wilderness", "Lake", "Reservoir", "Summit", "Gap", "Range", "Falls", "Campground, trailhead or site"}


def main():
    out, seen, old = {}, set(), {}
    with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
        stored = {x["id"] for x in json.load(f) if x.get("from")}
    if stored:
        with open(os.path.join(areas.ROOT, "layers", "names.json")) as f:
            old = json.load(f)
    for a in areas.AREAS:
        path = os.path.join(areas.ROOT, "layers", a, "places.json")
        if not os.path.exists(path):
            if a in stored:                             # only in the storage, not on this computer: keep what the list had
                out[a] = [r for r in old.get(a) or [] if tuple(r) not in seen]
                seen.update(map(tuple, out[a]))
            continue
        rows = []
        with open(path) as f:
            for name, kind, *at in json.load(f):
                if kind not in KINDS:
                    continue
                if kind not in ("Wilderness", "Lake", "Reservoir") and len(at) == 4:
                    at = [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
                row = [name, kind] + [round(v, 4) for v in at]
                if tuple(row) not in seen:              # on a border both areas have it
                    seen.add(tuple(row))
                    rows.append(row)
        out[a] = rows
    path = os.path.join(areas.ROOT, "layers", "names.json")
    with open(path + ".new", "w") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".new", path)
    print(f"{sum(map(len, out.values()))} landmarks in {len(out)} areas, {os.path.getsize(path) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
