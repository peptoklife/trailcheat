#!/usr/bin/env python3
"""Take the names that lead to somebody's door out of squares that are already built, without building them again. Only names change: every line and badge stays.

  python3 tools/clean_names.py <area> ...          writes layers/<area>/*.json
  python3 tools/clean_names.py --look <area> ...   only says what it would change

The rules are in roads.py (public, hidden, ALLOW), the same ones every build uses. Trails that their own name calls closed or abandoned stay as they are.
It can be run twice. Afterwards: tools/storage.py --layers for squares in the storage, build_names.py, build_sizes.py.
"""
import json
import os
import sys

import areas
import pack_layers
import roads

LINES = ("roads_added", "trails", "mvum_roads", "mvum_trails", "sites")
KINDS = ("Road or street", "Road or trail", "Hiking trail", "Motor trail", "Motor route", "Route of several trails")


def in_search(name, kind):
    """Does this row stay in Search?"""
    if kind == "Town or place":
        return not roads.home(name) and not roads.lived_in(name)
    if kind == "Campground, trailhead or site":
        return roads.site_name(name, "badge") == name and not roads.lived_in(name)
    if kind not in KINDS or not roads.hidden(name):
        return True
    if roads.NO_NAME.match(name.strip()):
        return False
    return roads.public(name, True) == name            # closed and abandoned ones stay


def clean(area, look=False):
    said = {}
    for name in LINES + ("places", "routes"):
        path = os.path.join(areas.ROOT, "layers", area, name + ".json")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            text = f.read()
        d = json.loads(text)
        if name == "places":
            new = [r for r in d if in_search(r[0], r[1])]
            for r in d:
                if not in_search(r[0], r[1]):
                    said.setdefault((r[0], "not in Search"), set()).add(name)
        else:
            def put(old, icon=None):
                now = roads.site_name(old, icon) if name == "sites" else roads.public(old, name == "trails") if old else old
                if now != old:
                    said.setdefault((old, now or "no name"), set()).add(name)
                return now
            if name == "routes":
                new = {**d, "names": [put(n) or "" for n in d["names"]]}
            else:
                new = {**d, "features": []}
                for ft in d["features"]:
                    if name == "sites" and roads.lived_in(ft["properties"].get("name")):
                        said.setdefault((ft["properties"]["name"], "no badge"), set()).add(name)
                        continue
                    p = {k: put(v, ft["properties"].get("icon")) if k == "name" else v for k, v in ft["properties"].items()}
                    if "name" in p and not p["name"]:
                        del p["name"]
                    new["features"].append({**ft, "properties": p})
        if new != d and not look:
            pack_layers.invalidate(os.path.dirname(path), name)
            with open(path, "w") as f:
                json.dump(new, f, separators=(",", ":"), ensure_ascii=text.isascii())
    return said


if __name__ == "__main__":
    flags = {x for x in sys.argv[1:] if x.startswith("--")}
    if flags - {"--look"}:
        raise SystemExit(__doc__)
    for a in [x for x in sys.argv[1:] if x not in flags]:
        if not os.path.isdir(os.path.join(areas.ROOT, "layers", a)):
            raise SystemExit(f"layers/{a} is not on this computer")
        for (old, new), where in sorted(clean(a, "--look" in flags).items()):
            print(f"{a}: {old} -> {new} ({', '.join(sorted(where))})")
