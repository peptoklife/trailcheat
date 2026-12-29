"""BLM's own answer for a square, kept on this computer for three days, so that the trail step, the road step and every builder ask its server once.
One file for each service and box:  ~/.cache/trailcheat/blm-raw/<service>_<west>_<south>_<east>_<north>.json.gz
  {"layer": the service's address, "box": [w, s, e, n], "asked": "2026-12-28T15:40:00", "count": how many records the server itself counts in the box,
   "features": the records as they came, GeoJSON in WGS84, all fields, each record once, also those without a line}
Only an answer with as many records as the server counts is kept. Delete a file to ask again."""
import gzip
import json
import os
import re
import time

FOLDER = os.path.expanduser("~/.cache/trailcheat/blm-raw")
DAYS = 3


def path(layer, box):
    name = re.search(r"/([^/]+)/MapServer/?(\d*)", layer)
    return os.path.join(FOLDER, "_".join([re.sub(r"\W", "", name[1]) + name[2]] + [f"{v:.4f}" for v in box]) + ".json.gz")


def kept(layer, box):
    """The records, or None: nothing kept, too old, or not whole."""
    p = path(layer, box)
    try:
        if time.time() - os.path.getmtime(p) > DAYS * 86400:
            return None
        with gzip.open(p, "rt") as f:
            d = json.load(f)
    except (OSError, EOFError, ValueError):
        return None
    return d["features"] if d["layer"] == layer and d["count"] == len(d["features"]) else None


def keep(layer, box, count, features):
    """features: every record once. False, and nothing kept, when they are not as many as the server counts."""
    if count != len(features):
        return False
    os.makedirs(FOLDER, exist_ok=True)
    p = path(layer, box)
    with gzip.open(f"{p}.{os.getpid()}", "wt", compresslevel=5) as f:
        json.dump({"layer": layer, "box": list(box), "asked": time.strftime("%Y-%m-%dT%H:%M:%S"), "count": count, "features": features}, f, separators=(",", ":"))
    os.replace(f"{p}.{os.getpid()}", p)
    return True
