#!/usr/bin/env python3
"""Put the ski runs and lifts of one map area (data/<id>/ski_*.geojson, written by import_ski.py) on the main map and in Search,
and leave every other layer of that area byte for byte as it is.

    python3 tools/ski_layers.py mccloud                          # files in the repository
    python3 tools/ski_layers.py ruidoso --from <storage copy>    # files in the storage: makes a new version to upload

<storage copy> is a folder that holds layers/<id>/<version>/ as the site has it now (layers/areas.json says which version). Afterwards:
build_names, build_state_pages, make_sitemap, build_sources, build_sizes. An area is done by itself: AREA is set here.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKI = ("ski_lifts", "ski_runs")
KINDS = ("Ski run", "Ski lift")


def one(folder):
    """Runs with AREA set: the two layers and the search list, made by build_layers.py's own rules."""
    import build_layers as B
    old = json.load(open(os.path.join(folder, "places.json")))
    with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as empty:
        json.dump({"features": []}, open(os.path.join(empty, "places.geojson"), "w"))
        index = os.path.join(B.ROOT, "layers", "areas.json")
        before = open(index, "rb").read()
        B.OUT, B.KEEP, B.areas.DATA, real = out, {k: B.KEEP[k] for k in SKI}, empty, B.areas.DATA
        load = B.roads.load
        B.roads.load = lambda name: json.load(open(os.path.join(real, name + ".geojson")))["features"] if name in SKI else load(name)
        B.pack_layers.reconcile = lambda *a: None
        try:
            B.main()
        finally:                                # main() also lists the files of every area: not wanted here
            open(index, "wb").write(before)
        rows = [r for r in old if r[1] not in KINDS] + [r for r in json.load(open(os.path.join(out, "places.json"))) if r[1] in KINDS]
        rows.sort(key=lambda r: r[0].lower())
        for n in SKI:
            shutil.copyfile(os.path.join(out, n + ".json"), os.path.join(folder, n + ".json"))
        with open(os.path.join(folder, "places.json"), "w") as f:
            json.dump(rows, f, separators=(",", ":"))
    print(f"{B.areas.AREA}: {sum(r[1] == KINDS[0] for r in rows)} runs and {sum(r[1] == KINDS[1] for r in rows)} lifts in Search")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--from", dest="source")
    ap.add_argument("--inside", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.inside:
        return one(a.inside)
    import storage
    path = os.path.join(ROOT, "layers", "areas.json")
    for i in a.ids:
        index = json.load(open(path))
        area = next(x for x in index if x["id"] == i)
        if any(n in area.get("packed", []) for n in (*SKI, "places")):
            raise SystemExit(f"{i}: these layers are packed: use storage.py --stage-packs")
        with tempfile.TemporaryDirectory() as work:
            folder = os.path.join(ROOT, "layers", i)
            if area.get("from"):
                if not a.source:
                    raise SystemExit(f"{i} is in the storage: say where a copy is with --from")
                folder = work
                for n in storage.layer_names(area):
                    shutil.copyfile(os.path.join(a.source, area["from"], n), os.path.join(work, n))
            subprocess.run([sys.executable, os.path.abspath(__file__), i, "--inside", folder], check=True, env={**os.environ, "AREA": i})
            area["files"] = sorted({*area["files"], *SKI})
            if area.get("from"):
                was, area["from"] = area["from"], storage.stage(work, storage.layer_names(area), "layers", i)
                print(f"{i}: {was} -> {area['from']}, to be uploaded")
        with open(path, "w") as f:
            json.dump(index, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
