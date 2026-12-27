#!/usr/bin/env python3
"""Take the names that lead to somebody's door out of squares that are already built, without building them again: only names change, every line stays.

  python3 tools/clean_names.py <area> ...          writes layers/<area>/*.json
  python3 tools/clean_names.py --look <area> ...   only says what it would change

The rules are roads.public() and roads.hidden(), the same ones every build uses. A hiking trail whose own name says it is private is left out of the trails
(as roads.open_trails does); a road stays, without the name. A badge on a place where people live goes (roads.home). Afterwards: tools/storage.py --layers for squares in the storage, build_names.py, build_sizes.py.
"""
import json
import os
import sys

import roads
import areas

LINES = ("roads_added", "trails", "mvum_roads", "mvum_trails")
KINDS = ("Road or street", "Road or trail", "Hiking trail", "Motor trail", "Motor route", "Route of several trails")


def clean(area, look=False):
    said = {}

    def note(old, new, where):
        said.setdefault((old, new), set()).add(where)

    homes = set()
    for name in LINES + ("sites", "places", "routes"):
        path = os.path.join(areas.ROOT, "layers", area, name + ".json")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            text = f.read()
        d = json.loads(text)
        if name == "places":
            new = []
            for r in d:
                if r[0] in homes and r[1] not in KINDS or r[1] == "Town or place" and roads.home(r[0]) or r[1] in KINDS and roads.hidden(r[0]) and (r[1] == "Hiking trail" or roads.public(r[0]) != r[0]):
                    note(r[0], "", name)
                else:
                    new.append(r)
        elif name == "routes":
            new = {**d, "names": [n if not n or roads.public(n) == n else roads.public(n) or "" for n in d["names"]]}
            for a, b in zip(d["names"], new["names"]):
                if a != b:
                    note(a, b, name)
        else:
            feats = []
            for ft in d["features"]:
                p = dict(ft["properties"])
                old = p.get("name")
                if name == "sites" and roads.home(old, p.get("icon")):
                    note(old, "(no badge)", name)
                    homes.add(old)
                    continue
                if old and name == "trails" and roads.shut(old) and old != "Private Road":      # that one was named by an earlier run
                    note(old, "(no longer a trail)", name)
                    continue
                if old and name != "sites" and roads.public(old) != old:
                    p["name"] = roads.public(old)
                    note(old, p["name"] or "", name)
                    if not p["name"]:
                        del p["name"]
                feats.append({**ft, "properties": p})
            new = {**d, "features": feats}
        if name == "sites":              # a rental that keeps its badge stays in Search too
            homes -= {f["properties"].get("name") for f in new["features"]}
        if new != d and not look:
            ascii_only = text.isascii()
            with open(path, "w") as f:
                json.dump(new, f, separators=(",", ":"), ensure_ascii=ascii_only)
    return said


if __name__ == "__main__":
    look = "--look" in sys.argv
    for a in [x for x in sys.argv[1:] if x != "--look"]:
        for (old, new), where in sorted(clean(a, look).items()):
            print(f"{a}: {old} -> {new or 'no name'} ({', '.join(sorted(where))})")
