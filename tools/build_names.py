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
         "Arch", "Pillar", "Glacier", "Island", "Beach", "Park",
         "4x4 road or trail (jeep, UTV)", "Motorcycle trail", "ATV trail", "Bicycle trail"}      # well-known trails, data/trail_names.json


def main():
    out, towns, seen, old = {}, {}, set(), {}
    with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
        listing_now = json.load(f)
    stored = {x["id"]: x["from"].split(".com/", 1)[-1] for x in listing_now if x.get("from")}
    known = {x["id"] for x in listing_now}
    for name in ("names", "towns"):
        path = os.path.join(areas.ROOT, "layers", name + ".json")
        if os.path.exists(path):
            with open(path) as f:
                old[name] = json.load(f)
    with open(os.path.join(areas.ROOT, "data", "switzerland_towns.json")) as f:
        villages = json.load(f)                         # tools/switzerland.py --towns
    for a in areas.AREAS:
        abroad = areas.AREAS[a].get("country") == "Switzerland"
        path = os.path.join(areas.ROOT, "layers", a, "places.json")
        if not os.path.exists(path) and a in stored:    # the copy made for the storage, when it is on this computer
            path = os.path.join(areas.ROOT, "workshop", "storage-files", stored[a], "places.json")
        if not os.path.exists(path):
            if a in known:                              # not on this computer (in the storage, or a copy with only some areas): keep what the list had
                if a not in old.get("names", {}):
                    raise SystemExit(f"{a}: its places.json is not here and layers/names.json has nothing of it")
                out[a] = [r for r in old["names"].get(a) or [] if tuple(r) not in seen]
                towns[a] = old["towns"].get(a) or []
                seen.update(map(tuple, out[a]))
            continue
        rows, towns[a] = [], []
        with open(path) as f:
            for name, kind, *at in json.load(f):
                if abroad and kind == "Town or place" and not any(abs(x - at[0]) < 0.001 and abs(y - at[1]) < 0.001 for x, y in villages.get(name, ())):
                    continue                            # a farm or a city quarter: only in the square's own list
                if kind == "Town or place" and [name, kind, *at] not in towns[a]:
                    towns[a].append([name, kind, *at])      # not rounded: the same spot as in the area's own list
                if kind not in KINDS:
                    continue
                if kind not in ("Wilderness", "Lake", "Reservoir", "Park") and len(at) == 4:
                    at = [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
                row = [name, kind] + [round(v, 4) for v in at]
                if tuple(row) not in seen:              # on a border both areas have it
                    seen.add(tuple(row))
                    rows.append(row)
        out[a] = rows
    # the same landmarks once more, a file for each state (an area's first one), so that Search loads only what is near:
    # js/map.js finds the file by "namesIndex" in areas.json, and takes names.json when there is none or nothing near fits
    folder, listing = os.path.join(areas.ROOT, "layers", "names"), os.path.join(areas.ROOT, "layers", "areas.json")
    with open(listing) as f:
        listed = json.load(f)
    regions = {}
    for x in listed:
        if x["id"] in out:
            code = (x.get("states") or ["OR"])[0]
            regions.setdefault(code, {})[x["id"]] = out[x["id"]]
            x["namesIndex"] = f"layers/names/{code}.json"
    os.makedirs(folder, exist_ok=True)
    for code, d in regions.items():
        with open(os.path.join(folder, code + ".json.new"), "w") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(os.path.join(folder, code + ".json.new"), os.path.join(folder, code + ".json"))
    print(f"names/: {len(regions)} states, the largest {max(os.path.getsize(os.path.join(folder, c + '.json')) for c in regions) / 1e6:.2f} MB")
    with open(listing + ".new", "w") as f:
        json.dump(listed, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(listing + ".new", listing)
    for name, d in (("names", out), ("towns", towns)):
        path = os.path.join(areas.ROOT, "layers", name + ".json")
        with open(path + ".new", "w") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".new", path)
        print(f"{name}.json: {sum(map(len, d.values()))} names in {len(d)} areas, {os.path.getsize(path) / 1e6:.2f} MB")
    build_sizes.write()


if __name__ == "__main__":
    main()
