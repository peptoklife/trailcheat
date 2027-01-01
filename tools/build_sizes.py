"""Write layers/area-cells.json and its two-degree cells alongside layers/sizes.json.

layers/sizes.json records how many bytes each file takes once it is saved, so "Save this area for offline" can say so truthfully.

    python3 tools/build_sizes.py            write it (make_area.py, build_names.py and build_cell.py do this by themselves)
    python3 tools/build_sizes.py --check    only say whether it is out of date

Sizes are of the files as they are, not as they are sent: a browser keeps the unpacked file. Only files that
layers/areas.json lists count. One that is not on this computer (a checkout with some areas left out) is measured in git.

    {"v": 1, "site": bytes of the site's own files, "files": {"areas": bytes, "names": bytes, "towns": bytes},
     "kinds": ["burns", ...], "areas": {"<id>": [bytes of each kind, in that order; null: the area has none]}}
"""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from html.parser import HTMLParser

import storage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = ["map.html", "index.html", "downloads.html"]                    # these, and ALSO: as copySite() in js/offline.js has them
ALSO = ["assets/globe-land.json", "assets/overview-states.json", "js/search-first.json", "vendor/fonts/Noto Sans Regular/0-255.pbf", "js/plan-worker.js", "js/idaho-closures.json", "js/forest-orders.json", "js/medical-records.json", "js/ski3d.js", "js/ironwork.js", "ski/app/js/cable.js", *(f"ski/app/img/lift-{n}.svg" for n in (1, 2, 3, 4, 6, 8))]


def in_git(root):
    """Sizes of the committed layer files. Asked only when a file is not on disk."""
    out = subprocess.run(["git", "-C", root, "ls-tree", "-r", "-l", "-z", "HEAD", "layers/"], check=True, capture_output=True, text=True).stdout
    rows = (row.split("\t", 1) for row in out.split("\0") if row)
    return {path: int(about.split()[3]) for about, path in rows}


def site(root):
    """The site's own files, found the way copySite() finds them."""
    files = set(PAGES + ALSO)

    class Page(HTMLParser):
        def handle_starttag(self, tag, attrs):
            u = dict(attrs).get({"script": "src", "img": "src", "link": "href"}.get(tag))
            if u and ":" not in u:
                files.add(u.split("?")[0].split("#")[0])

    for p in PAGES:
        with open(os.path.join(root, p), encoding="utf-8") as f:
            Page().feed(f.read())
    return sum(os.path.getsize(os.path.join(root, f)) for f in files)


def airports(root):
    """The airports' files (tools/fetch_airports.py), named airports/<code>: they belong to no area."""
    folder = os.path.join(root, "layers", "airports")
    names = os.listdir(folder) if os.path.isdir(folder) else [p.rsplit("/", 1)[1] for p in in_git(root) if p.startswith("layers/airports/")]     # a copy with only some folders on disk: git knows them
    return sorted("airports/" + n[:-5] for n in names if n.endswith(".json"))


def sizes(root=ROOT):
    git = None
    # Some sparse copies have only the index and size table for stored areas.
    # Carry those sizes forward only for whole absent folders.
    prior = {}
    table = os.path.join(root, "layers", "sizes.json")
    if os.path.exists(table):
        with open(table) as f:
            old = json.load(f)
        prior = {a: dict(zip(old["kinds"], row)) for a, row in old["areas"].items()}

    def size(path):
        nonlocal git
        area = path.split("/")[1] if path.count("/") == 2 else None
        full = os.path.join(root, path) if area not in homes else homes[area] and os.path.join(homes[area], os.path.basename(path))
        if full and os.path.exists(full):
            return os.path.getsize(full)
        if path in before:                                  # only in the storage: its files never change under their version, so the size stays
            return before[path]
        if area in homes:
            raise SystemExit(f"{path} is in the storage in a version that is not here, and its size was never written down: bring that version to workshop/storage-files/")
        if git is None:
            git = in_git(root)
        if path not in git:
            folder, filename = os.path.split(path)
            area = os.path.basename(folder)
            cached = prior.get(area, {}).get(filename[:-5])
            if not os.path.isdir(os.path.join(root, folder)) and type(cached) is int and cached > 0:
                return cached
            raise SystemExit(f"{path} is neither on disk nor in git: build it, or take it out of layers/areas.json")
        return git[path]

    with open(os.path.join(root, "layers", "areas.json")) as f:
        index = json.load(f)
    before, homes = {}, {a["id"]: storage.home(a, root) for a in index if a.get("from")}
    if any(a.get("from") for a in index):
        with open(os.path.join(root, "layers", "sizes.json")) as f:
            was = json.load(f)
        before = {f"layers/{a['id']}/{k}.json": n for a in index if a.get("from") for k, n in zip(was["kinds"], was["areas"].get(a["id"]) or []) if n is not None}
    # Offline saves use the original GeoJSON, including for packed layers.
    for area in index:
        area["files"] = [k for k in area["files"] if not k.endswith(".pack")]
    kinds = sorted({k for a in index for k in a["files"]})
    return {"v": 1, "site": site(root), "files": {n: size(f"layers/{n}.json") for n in ("areas", "names", "towns", "famous", "permits", "borders", *airports(root))}, "kinds": kinds,
            "areas": {a["id"]: [size(f"layers/{a['id']}/{k}.json") if k in a["files"] else None for k in kinds] for a in index}}


def stale(root=ROOT):
    """What layers/sizes.json has wrong, in words. The site's own files change with every edit: 5 percent off is fine."""
    try:
        with open(os.path.join(root, "layers", "sizes.json")) as f:
            old = json.load(f)
        new = sizes(root)
        if old["v"] != new["v"]:
            return ["the whole file (made by another version of this tool)"]
        had = {a: dict(zip(old["kinds"], v)) for a, v in old["areas"].items()}
        now = {a: dict(zip(new["kinds"], v)) for a, v in new["areas"].items()}
        wrong = [n for n in new["files"] if old["files"].get(n) != new["files"][n]]
        wrong += [a for a in sorted(had.keys() | now.keys()) if
                  {k: v for k, v in had.get(a, {}).items() if v is not None} != {k: v for k, v in now.get(a, {}).items() if v is not None}]
        wrong.extend(check_area_cells(root))
        return wrong + (["the site's own files"] if abs(old["site"] - new["site"]) > 0.05 * new["site"] else [])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ["the whole file (missing or unreadable)"]
    except (SystemExit, subprocess.CalledProcessError) as e:
        return [f"the whole file ({e})"]


def main():
    if "--check" in sys.argv:
        wrong = stale()
        print("Layer sizes or area cells are out of date: " + ", ".join(wrong[:12]) if wrong else "Layer sizes and area cells are right")
        return int(bool(wrong))
    write()
    return 0


def area_cell_files(root):
    """The starting cell and a directory of immutable two-degree cells.
    Keep the full list for old readers and for searches across the whole map.
    """
    with open(os.path.join(root, "layers", "areas.json"), encoding="utf-8") as f:
        areas = json.load(f)
    files = {}
    by_id = {a["id"]: i for i, a in enumerate(areas)}
    cells = {}
    for i, area in enumerate(areas):
        west, south, east, north = area["box"]
        for x in range(math.floor(west / 2), math.floor(east / 2) + 1):
            for y in range(math.floor(south / 2), math.floor(north / 2) + 1):
                cells.setdefault(x * 1000 + y, set()).add(i)
    for ids in cells.values():
        # A companion can lie outside the cell, but both are needed together.
        for i, area in enumerate(areas):
            if area.get("beside"):
                parent = by_id[area["beside"]]
                if i in ids or parent in ids:
                    ids.update((i, parent))

    def encode(value):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    home = -60 * 1000 + 22  # Granite, Oregon, js/map.js
    if home not in cells:
        raise ValueError("No areas in the starting cell")
    manifest = {"v": 1, "home": home, "cells": {}, "files": sorted({k for a in areas for k in a["files"]}),
                "cellStates": sorted({a["states"][0] for a in areas if "cell" in a["files"] and a.get("states")})}
    for key, ids in sorted(cells.items()):
        rows = [[i, areas[i]] for i in sorted(ids)]
        if key == home:
            manifest["start"] = rows
            manifest["cells"][key] = ""
            continue
        data = encode(rows)
        digest = hashlib.sha256(data).hexdigest()[:16]
        manifest["cells"][key] = digest
        files[f"area-cells/{key}-{digest}.json"] = data
    files["area-cells.json"] = encode(manifest)
    return files


def check_area_cells(root=ROOT):
    """Check the contents, including changes to a storage hash of the same length."""
    wrong = []
    for name, data in area_cell_files(root).items():
        try:
            with open(os.path.join(root, "layers", name), "rb") as f:
                if f.read() == data:
                    continue
        except OSError:
            pass
        wrong.append(name)
    return wrong


def live_cells(root):
    """The list of cells on main, which is what the site serves; None when git can not say."""
    try:
        return subprocess.run(["git", "-C", root, "show", "origin/main:layers/area-cells.json"], capture_output=True, check=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def write_area_cells(root=ROOT, output=None):
    folder = output or os.path.join(root, "layers")
    chunks = os.path.join(folder, "area-cells")
    os.makedirs(chunks, exist_ok=True)
    files = area_cell_files(root)
    manifest = os.path.join(folder, "area-cells.json")
    previous = os.path.join(chunks, "previous.json")

    def put(path, data):
        if os.path.exists(path):
            with open(path, "rb") as f:
                if f.read() == data:
                    return
        with open(f"{path}.{os.getpid()}", "wb") as f:
            f.write(data)
        os.replace(f.name, path)

    # Keep the release that is live for tabs still using its manifest. Builds
    # in between were never on the site: main says which list is.
    old, live = {}, live_cells(root)
    if live and live != files["area-cells.json"]:
        old = json.loads(live)["cells"]
    elif os.path.exists(manifest):             # nothing new since the release, or no git here: as the last build left it
        with open(manifest, "rb") as f:
            raw = f.read()
        if raw == files["area-cells.json"] and os.path.exists(previous):
            with open(previous) as f:
                old = json.load(f)
        elif raw != files["area-cells.json"]:
            old = json.loads(raw)["cells"]
    keep = {f"{key}-{digest}.json" for key, digest in old.items() if digest}
    for name, data in files.items():
        put(os.path.join(folder, name), data)  # manifest last
        keep.add(os.path.basename(name))
    put(previous, json.dumps(old, separators=(",", ":")).encode())
    for name in os.listdir(chunks):
        if re.fullmatch(r"-?\d+-[0-9a-f]{16}\.json", name) and name not in keep:
            os.unlink(os.path.join(chunks, name))


def write():
    d = sizes()
    write_area_cells()
    path = os.path.join(ROOT, "layers", "sizes.json")
    head = json.dumps({k: v for k, v in d.items() if k != "areas"}, separators=(",", ":"))
    with open(f"{path}.{os.getpid()}", "w") as f:           # one area a line, so git can join two people's areas
        f.write(head[:-1] + ',"areas":{\n' + ",\n".join(f'"{a}":' + json.dumps(v, separators=(",", ":"))
                                                             for a, v in d["areas"].items()) + "\n}}\n")
    os.replace(f.name, path)
    print(f"sizes: {len(d['areas'])} areas, {os.path.getsize(path) / 1e3:.0f} KB; the site itself {d['site'] / 1e6:.2f} MB")


if __name__ == "__main__":
    sys.exit(main())
