"""Write immutable cell files first, then swap the index. Keep permits.json for old and saved pages."""
import collections
import gzip
import hashlib
import json
import math
import argparse
from pathlib import Path


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


def bounds(rows):
    if any(not r.get("box") for r in rows):
        return None  # no geographic limit: every scope needs this piece
    boxes = [r["box"] for r in rows]
    for row in rows:
        boxes.extend(row.get("parts", []))
        if isinstance(row.get("shut"), list):
            for rule in row["shut"]:
                boxes.extend(rule.get("in", []))
    return [(min if i < 2 else max)(b[i] for b in boxes) for i in range(4)]


def write(source, out):
    raw = source.read_bytes()
    data = json.loads(raw)
    rows = data["hikes"]
    if data["v"] != 1 or len(rows) != data["count"] or not rows:
        raise ValueError("Incomplete permits.json")
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate rule ID")
    cells = collections.defaultdict(list)
    for order, row in enumerate(rows):
        box = row.get("box")
        key = tuple(math.floor((box[i] + box[i + 2]) / 2) for i in (0, 1)) if box else (-999, -999)
        cells[key].append([order, row])
    index = {"v": 1, "count": len(rows), "states": data["states"], "cells": [],
             "aliases": [[r["area"], r["aka"]] for r in rows if r.get("aka") and not r.get("ride")]}
    out.mkdir(parents=True, exist_ok=True)
    sizes = []
    for key, entries in sorted(cells.items()):
        members = [r for _, r in entries]
        body = pack({"v": 1, "count": len(entries), "rows": entries})
        digest = hashlib.sha256(body).hexdigest()
        path = out / (digest + ".json")
        if not path.exists():
            temp = path.with_suffix(".new")
            temp.write_bytes(body)
            temp.replace(path)
        index["cells"].append([digest, bounds(members), len(entries),
                                sorted({r["area"] for r in members if r.get("long")})])
        sizes.append(len(gzip.compress(body, 6)))
    index["revision"] = hashlib.sha256(raw).hexdigest()
    body = pack(index)
    temp = out / "index.new"
    temp.write_bytes(body)
    temp.replace(out / "index.json")
    print(len(rows), "rows,", len(cells), "pieces, gzip:", len(gzip.compress(body, 6)),
          "index,", min(sizes), "to", max(sizes), "per piece,", sum(sizes), "total pieces")


def check(source, out):
    raw = source.read_bytes()
    data = json.loads(raw)
    index = json.loads((out / "index.json").read_bytes())
    if index["revision"] != hashlib.sha256(raw).hexdigest() or index["states"] != data["states"]:
        raise ValueError("The index does not match permits.json")
    rows = data["hikes"]
    aliases = [[r["area"], r["aka"]] for r in rows if r.get("aka") and not r.get("ride")]
    if index["aliases"] != aliases or index["count"] != len(rows) or len(rows) != data["count"]:
        raise ValueError("Wrong aliases or count")
    seen = set()
    for digest, box, count, places in index["cells"]:
        body = (out / (digest + ".json")).read_bytes()
        if hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"Wrong digest: {digest}")
        part = json.loads(body)
        entries = part["rows"]
        members = [row for _, row in entries]
        if (part["v"] != 1 or part["count"] != count or len(entries) != count or
                bounds(members) != box or sorted({r["area"] for r in members if r.get("long")}) != places):
            raise ValueError(f"Wrong coverage: {digest}")
        for number, row in entries:
            if number in seen or not 0 <= number < len(rows) or pack(row) != pack(rows[number]):
                raise ValueError(f"Changed or duplicated row: {number}")
            seen.add(number)
    if len(seen) != len(rows):
        raise ValueError("Missing rules")
    print(f"{len(rows)} rows and all wording match across {len(index['cells'])} pieces")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    source = Path("layers/permits.json")
    out = source.with_name("permit-cells")
    if not args.check:
        write(source, out)
    check(source, out)
