"""Build local sidecars with AREA --list. --check verifies the published set without writing.
"""
import argparse
from decimal import Decimal
import gzip
import hashlib
import json
import os
from pathlib import Path
import zlib

LAYERS = Path(__file__).resolve().parents[1] / "layers"
DEPTH = {"Point": 0, "LineString": 1, "MultiPoint": 1, "Polygon": 2,
         "MultiLineString": 2, "MultiPolygon": 3}


def dump(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def precision(coords):
    if isinstance(coords, list):
        return max(map(precision, coords), default=0)
    # Use the shortest decimal that reads back to the same number.
    digits, _, exponent = str(coords).partition("e")
    return max(0, len(digits.partition(".")[2]) - int(exponent or 0))


def coordinates(coords, depth, scale, origin, decode=False):
    if depth > 1:
        return [coordinates(part, depth - 1, scale, origin, decode) for part in coords]
    # Restart the differences for every line or ring. A point is a line of length one.
    x = y = 0
    result = []
    if decode:
        for i in range(0, len(coords), 2):
            x += coords[i]
            y += coords[i + 1]
            result.append([(x + origin[0] * scale) / scale, (y + origin[1] * scale) / scale])
        return result if depth else result[0]
    for lon, lat in (coords if depth else [coords]):
        if any(origin):
            a = int(Decimal(str(lon)) * scale) - origin[0] * scale
            b = int(Decimal(str(lat)) * scale) - origin[1] * scale
        else:
            a, b = round(lon * scale), round(lat * scale)
        if max(abs(a), abs(b), abs(a - x), abs(b - y)) > 2**53 - 1:
            raise ValueError("coordinate outside JavaScript safe integer range")
        result.extend((a - x, b - y))
        x, y = a, b
    return result


def encode(source, name, digest):
    features = source["features"]
    scale = 10 ** max((precision(f["geometry"]["coordinates"]) for f in features), default=0)
    origin = [0, 0]
    if scale > 10**13:
        # Some boundaries have 15 decimals. Keep offsets small enough for JS.
        point = features[0]["geometry"]["coordinates"]
        while isinstance(point[0], list):
            point = point[0]
        origin = list(map(round, point))
    keys, values, table, rows = {}, {}, [], []
    for feature in features:
        props = []
        for key, value in feature["properties"].items():
            token = dump(value)  # distinguish true from 1, false from 0
            if token not in values:
                values[token] = len(table)
                table.append(value)
            props.extend((keys.setdefault(key, len(keys)), values[token]))
        g = feature["geometry"]
        kind = g["type"]
        rows.append([props, kind, coordinates(g["coordinates"], DEPTH[kind], scale, origin)])
    # Check the exact ASCII prefix, including the layer identity, before decoding.
    prefix = dump([2, name, scale, origin, list(keys), table, rows, digest])[:-1].encode("ascii")
    return prefix + b"," + str(zlib.adler32(prefix)).encode() + b"]"


def verify(data, source, name, digest):
    version, layer, scale, origin, keys, values, rows, recorded, checksum = json.loads(data)
    if recorded != digest:
        raise ValueError(f"{name}: stale pack (source SHA-256 changed)")
    if version != 2 or layer != name or checksum != zlib.adler32(data.rsplit(b",", 1)[0]):
        raise ValueError("bad header or checksum")
    features = []
    for props, kind, coords in rows:
        properties = {keys[props[i]]: values[props[i + 1]] for i in range(0, len(props), 2)}
        geometry = {"type": kind, "coordinates": coordinates(coords, DEPTH[kind], scale, origin, True)}
        features.append({"type": "Feature", "properties": properties, "geometry": geometry})
    restored = {"type": "FeatureCollection", "features": features}
    if restored != source:
        raise ValueError("round trip changed the layer")


def write(path, data):
    temp = path.with_name(f"{path.name}.{os.getpid()}")
    temp.write_bytes(data)
    os.replace(temp, path)


FIRST = "roads_added.first.pack.json"


def first_roads(source, digest):
    """Whole features intersecting the default town view, with room for wide screens."""
    x, y = -118.4175, 44.8097
    subset = []
    for feature in source["features"]:
        geo = feature["geometry"]
        lines = [geo["coordinates"]] if geo["type"] == "LineString" else geo["coordinates"]
        for line in lines:
            xs, ys = zip(*line)
            if min(xs) <= x + 0.07 and max(xs) >= x - 0.07 and min(ys) <= y + 0.05 and max(ys) >= y - 0.05:
                subset.append(feature)
                break
    if not subset:
        raise ValueError("empty Granite first view")
    preview = {"type": "FeatureCollection", "features": subset}
    data = encode(preview, "granite/roads_added.first", digest)
    verify(data, preview, "granite/roads_added.first", digest)
    return data


def set_packs(area, hashes):
    if area["id"] == "granite" and "roads_added" in hashes:
        area["firstRoads"] = hashes["roads_added"]
    else:
        area.pop("firstRoads", None)
    if hashes:
        area["packed"] = list(hashes)
        area["packHashes"] = hashes
    else:
        area.pop("packed", None)
        area.pop("packHashes", None)


def reconcile(area, folder):
    """Keep only listed sidecars that still describe the local source."""
    area["files"] = [n for n in area["files"] if not n.endswith(".pack")]
    hashes = {}
    for name in area.get("packed", []):
        path = folder / (name + ".json")
        target = folder / (name + ".pack.json")
        if name in area["files"] and path.is_file() and target.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest == area.get("packHashes", {}).get(name):
                hashes[name] = digest
    for target in folder.glob("*.pack.json"):
        if target.name == FIRST and area["id"] == "granite" and "roads_added" in hashes:
            continue
        if target.name.removesuffix(".pack.json") not in hashes:
            target.unlink()
    set_packs(area, hashes)


def invalidate(folder, name):
    """Unpublish before touching the source, even if the build stops midway."""
    folder = Path(folder)
    target = folder / (name + ".pack.json")
    path = folder.parent / "areas.json"
    if not path.exists():
        target.unlink(missing_ok=True)
        return
    index = json.loads(path.read_bytes())
    for area in index:
        if area["id"] == folder.name:
            hashes = area.get("packHashes", {})
            if name in hashes or name in area.get("packed", []):
                set_packs(area, {n: hashes[n] for n in area.get("packed", []) if n != name and n in hashes})
                write(path, json.dumps(index, separators=(",", ":")).encode())
            break
    target.unlink(missing_ok=True)
    if folder.name == "granite" and name == "roads_added":
        (folder / FIRST).unlink(missing_ok=True)


def check_area(area, folder):
    files = area["files"]
    listed = area.get("packed", [])
    hashes = area.get("packHashes", {})
    if (not isinstance(files, list) or len(set(files)) != len(files)
            or not isinstance(listed, list) or not isinstance(hashes, dict)
            or len(set(listed)) != len(listed) or set(listed) != set(hashes)
            or set(listed) - set(files) or set(listed) & {"places", "routes"}
            or any(n.endswith(".pack") for n in files)):
        raise ValueError(f"{folder}: invalid pack list")
    actual = {p.name.removesuffix(".pack.json") for p in folder.glob("*.pack.json")}
    if area["id"] == "granite" and "roads_added" in listed:
        if area.get("firstRoads") != hashes["roads_added"] or "roads_added.first" not in actual:
            raise ValueError("Granite first view missing or stale")
        actual.remove("roads_added.first")
    elif "firstRoads" in area:
        raise ValueError("unexpected first view")
    if actual != set(listed):
        raise ValueError(f"{folder}: missing or orphan sidecars: {sorted(actual ^ set(listed))}")
    for name in listed:
        raw = (folder / (name + ".json")).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        identity = area["id"] + "/" + name
        if hashes[name] != digest:
            raise ValueError(f"{identity}: stale index hash")
        source = json.loads(raw)
        data = (folder / (name + ".pack.json")).read_bytes()
        verify(data, source, identity, digest)
        if data != encode(source, identity, digest):
            raise ValueError(f"{identity}: pack differs from rebuilt bytes")
        if identity == "granite/roads_added" and (folder / FIRST).read_bytes() != first_roads(source, digest):
            raise ValueError("Granite first view differs from rebuilt bytes")
    return len(listed)


def build(area, listed_only=False, folder=None):
    folder = Path(folder) if folder else LAYERS / area["id"]
    packed = {}
    files = [n for n in area["files"] if not n.endswith(".pack")]
    eligible = set(files) - {"places", "routes"}
    listed = set(area.get("packed", []))
    for target in folder.glob("*.pack.json"):
        name = target.name.removesuffix(".pack.json")
        if name not in eligible or (listed_only and name not in listed):
            target.unlink()
    for name in files:
        if name not in eligible or (listed_only and name not in listed):
            continue
        path = folder / (name + ".json")
        target = folder / (name + ".pack.json")
        raw = path.read_bytes()
        source = json.loads(raw)
        identity = area["id"] + "/" + name
        digest = hashlib.sha256(raw).hexdigest()
        data = encode(source, identity, digest)
        verify(data, source, identity, digest)
        before, after = len(gzip.compress(raw)), len(gzip.compress(data))
        if after * 100 <= before * 85:
            packed[name] = digest
            write(target, data)
            if identity == "granite/roads_added":
                write(folder / FIRST, first_roads(source, digest))
        else:
            target.unlink(missing_ok=True)
        print(identity, before, after, "packed" if name in packed else "skip")
    return files, packed


def update(area, listed_only=False, folder=None):
    area["files"], hashes = build(area, listed_only, folder)
    set_packs(area, hashes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if args.all and args.ids or not (args.ids or args.all or args.check or args.list):
        parser.error("choose area ids or --all")
    path = LAYERS / "areas.json"
    raw = path.read_bytes()
    index = json.loads(raw)
    ids = set(args.ids)
    selected = [a for a in index if a["id"] in ids or
                (not ids and (LAYERS / a["id"]).is_dir())]
    if (not selected and not args.check) or ids - {a["id"] for a in selected}:
        parser.error("missing or unknown area")
    if args.check:
        known = {a["id"] for a in index}
        if len(known) != len(index):
            raise ValueError("duplicate area")
        if not ids:
            for path in LAYERS.glob("*/*.pack.json"):
                if path.parent.name not in known:
                    raise ValueError(f"unknown area: {path}")
            selected = [a for a in index if (LAYERS / a["id"]).is_dir() or a.get("packed")
                        or a.get("packHashes") or any(n.endswith(".pack") for n in a["files"])]
        def folder_for(a):
            if a.get("from") and a.get("packed"):
                return LAYERS.parent / "workshop/storage-files" / a["from"]
            return LAYERS / a["id"]
        count = sum(check_area(a, folder_for(a)) for a in selected)
        print(f"{count} packs verified in {len(selected)} areas")
        return
    if not args.list:
        parser.error("use --list to write packs and update areas.json together")
    for area in selected:
        if area.get("from"):
            if ids:
                raise ValueError("Use storage.py --stage-packs for stored areas")
            continue
        update(area)
    if path.read_bytes() != raw:
        raise SystemExit("areas.json changed during packing, run again")
    text = json.dumps(index, separators=(",", ":"), ensure_ascii=False)
    write(path, text.encode() + (b"\n" if raw.endswith(b"\n") else b""))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
        raise SystemExit(f"FAIL {exc}")
