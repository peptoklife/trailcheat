#!/usr/bin/env python3
"""Do the built layers of an area still say what its source files say?

    python3 tools/check_built.py creede salida       these areas (data/<id>/ must be on this computer. Without layers/<id>/ the stored version is looked at)

make_area.py runs it at its end, and storage.py --layers refuses an area that fails. Why it is here (28 Dec 2026): mvum_classes.py had mended the source
files and the stored copy of four areas, but not the older copy in layers/. That one was stored again later, and 200 routes lost what the Forest
Service says for jeeps and wide vehicles.

Three things are looked at:
  1. build_layers.py and build_routes.py write in data/<id>/built.json which source files they found (a sum of their contents). A source changed, added or
     taken away since is a FAIL: build again. An area built before 28 Dec 2026 has no such list, and that is only said.
  2. Every Forest Service route in the layers must have the same type, dates and classes as a record of that number in the source (but where Idaho Parks'
     stricter word is shown, "state"). It also finds the other way round: right layers over an old source, which the next build would spoil.
     Pieces of one number are not told apart, and a planner file that is older than a neighbour's layers is not seen.
  3. against_stored(), for storage.py: an area that is in the storage and was not built since may be stored again only when no route loses such a detail.
"""
import collections
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROUTES = ("land", "mvum_roads", "mvum_trails", "roads_added", "trails", "wilderness")      # what the planner's file is made from, besides OpenStreetMap
COURT = "Closed to off-highway riding"      # the words of tools/california.py for one court order; COURT in js/vehicles.js gives the reason for them, with BLM's page
DATES = ("symbol", "car", "motorcycle", "atv", "jeep", "wide", "undated")


def data(area):
    return os.path.join(ROOT, "data") if area == "granite" else os.path.join(ROOT, "data", area)


def sums(area):
    out, at = {}, data(area)
    for n in sorted(os.listdir(at)) if os.path.isdir(at) else ():
        if n.endswith(".geojson"):
            with open(os.path.join(at, n), "rb") as f:
                out[n] = hashlib.md5(f.read()).hexdigest()
    return out


def note(area, read, what="layers"):
    """read: sums() from before the build, so that a file changed while it ran is seen. what: "layers" or "routes"."""
    if not os.path.isdir(data(area)):
        return
    if what == "routes":
        read = {n: v for n, v in read.items() if n[:-8] in ROUTES}
    whole = {**(noted(area) or {}), what: read}
    with open(os.path.join(data(area), "built.json"), "w") as f:
        json.dump(whole, f, indent=0, sort_keys=True)


def noted(area):
    """{"layers": {file: sum}, "routes": {file: sum}}, or None"""
    try:
        with open(os.path.join(data(area), "built.json")) as f:
            return json.load(f)
    except FileNotFoundError:
        return None


def follow(area, before, changed):
    """The layers were changed together with these source files (mvum_classes.py): the list follows, but for a file that was already newer than the layers."""
    now = sums(area)
    for what, read in (noted(area) or {}).items():
        note(area, {**read, **{n: now[n] for n in changed if n in read and read[n] == before.get(n)}}, what)


def row(area):
    path = os.path.join(ROOT, "layers", "areas.json")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        return next((a for a in json.load(f) if a["id"] == area), {})


def stored(a):
    """The folder with the version the site points at, or None when it is not on this computer."""
    whole = ROOT.split(os.sep + os.path.join("workshop", "side-copies") + os.sep)[0]        # a side copy may use what the main copy and the others stored
    places = [os.path.join(ROOT, "workshop", w) for w in ("storage-files", "storage-vehicle-classes")] + [os.path.expanduser("~/.cache/trailcheat/stored")]
    places += [os.path.join(whole, "workshop", w) for w in ("storage-files", os.path.join("layer-store", "storage-files"))]
    return next((p for p in (os.path.join(x, a["from"]) for x in places) if os.path.isdir(p)), None) if a.get("from") else None


def says(p):
    return tuple(str(p.get(k) or "").strip() for k in DATES)


def problems(area):
    """(what is wrong, what could not be looked at)"""
    wrong, unseen = [], []
    if not os.path.isdir(data(area)):
        return [], ["its source files are not on this computer"]
    folder, was, now = os.path.join(ROOT, "layers", area), noted(area), sums(area)
    if not os.path.isdir(folder):
        folder = stored(row(area))
        if not folder:
            return [], [f"neither layers/{area}/ nor its stored version is on this computer: nothing compared"]
    if "CA" not in (row(area).get("states") or ["OR"]):
        for n in ("roads_added.json", "routes.json"):
            path = os.path.join(folder, n)
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    if COURT in f.read():
                        wrong.append(f'{n} says "{COURT}" outside California: js/vehicles.js would tell of the court order for the West Mojave there. Give that closure words of its own')
    if was is None:
        unseen.append("built before 28 Dec 2026: no list of the source files it was built from")
    else:
        for what, read in sorted(was.items()):
            here = now if what == "layers" else {n: v for n, v in now.items() if n[:-8] in ROUTES}
            other = [n for n in sorted(set(read) | set(here)) if read.get(n) != here.get(n)]
            if other:
                wrong.append(f"source files changed since its {what} were built: " + ", ".join(other))
        if "routes" not in was and os.path.exists(os.path.join(folder, "routes.json")):
            wrong.append("its layers were built, the planner's routes.json was not (build_routes.py)")
    for n in ("mvum_roads", "mvum_trails"):
        path, source = os.path.join(folder, n + ".json"), os.path.join(data(area), n + ".geojson")
        if not os.path.exists(path):
            if os.path.exists(source):
                unseen.append(f"{n}.json is not among its layer files")
            continue
        with open(path) as f:
            here = json.load(f)["features"]
        if not os.path.exists(source):
            if here:
                unseen.append(f"data/{area}/{n}.geojson is not on this computer")
            continue
        records = collections.defaultdict(set)
        with open(source) as f:
            for x in json.load(f)["features"]:
                records[str(x["properties"].get("id") or "").strip()].add(says(x["properties"]))
        bad = [x["properties"] for x in here if not x["properties"].get("state") and says(x["properties"]) not in records.get(str(x["properties"].get("id") or "").strip(), ())]
        if bad:
            wrong.append(f"{n}: {len(bad)} of {len(here)} routes do not say what the source says, such as {bad[0].get('id')} {bad[0].get('name') or ''}".rstrip())
    return wrong, unseen


def against_stored(a, kept):
    """a: its line in layers/areas.json. kept: the folder with the stored version, or None. What storing layers/<id>/ again would take away."""
    if not a.get("from") or not kept:
        return []
    import check_area
    wrong = []
    for n in ("mvum_roads", "mvum_trails"):
        old, new = (os.path.join(at, n + ".json") for at in (kept, os.path.join(ROOT, "layers", a["id"])))
        if os.path.exists(old) and os.path.exists(new):
            with open(old) as f, open(new) as g:
                lost = check_area.lost_details(json.load(f)["features"], json.load(g)["features"])
            wrong += [f"{n}: '{k}' on {had} routes in the storage, on {has} here" for k, (had, has) in lost.items()]
    return wrong


def main(ids):
    failed = 0
    for i in ids:
        wrong, unseen = problems(i)
        for w in wrong:
            print(f"FAIL {i}: {w}. Is the source the newer one? tools/make_area.py {i} --only build_layers build_routes. Is it the older one? The same with fetch_mvum before them")
        for w in unseen:
            print(f"LOOK {i}: {w}")
        if not wrong and not unseen:
            print(f"{i}: the layers say what the sources say")
        failed += bool(wrong)
    return failed


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sys.exit(1 if main(sys.argv[1:]) else 0)
