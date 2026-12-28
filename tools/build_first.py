"""Small first Search list. Rebuilt by build_names.py, or run this file alone."""
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 40000
# State parks people search for by name: before the others, which fall out first when the list is full
WELL_KNOWN = ("Palo Duro Canyon", "Rifle Falls", "Steamboat Lake", "Ridgway", "Lake Livingston")


def candidates(areas, towns, famous):
    """Keep an ordered prefix. A growing map must never stop the full build."""
    known, places, forests, parks = [], [], [], []
    seen = set()
    for area in areas:
        key = area["id"]
        title = re.split(r",| and | \(", area["name"].casefold())[0]
        for row in famous.get(key, []):
            name, kind = row[:2]
            selected = len(row) == 5 and row[4] == 100
            point = row[:4] if len(row) == 5 else row
            if kind == "Park" and "State Park" in name:
                parks.append((key, point))
            elif "ON" in area["states"] and "Forest" in name and not selected:
                continue          # Ontario's small forest reserves come with the full list: they pushed Dead Horse Point out of this one
            elif "forest" in kind.lower() or "Forest" in name and kind == "Park":
                forests.append((key, point))
            elif selected or kind == "Park" and "National Park" in name:
                known.append((key, point))
        for row in towns.get(key, []):
            name = row[0].casefold()
            town = (name, tuple(area["states"]))
            if town not in seen and name == title:
                seen.add(town)
                places.append((key, row[:4]))

    # The resort cards already live in map.js. Keep their search names in step.
    source = (ROOT / "js/map.js").read_text()
    resorts = source.split("var SKI = [", 1)[1].split("var BACKCOUNTRY", 1)[0]
    ski = []
    for item in re.finditer(r"id: '([^']+)', name: '([^']+)', state: '([^']+)'([^}]*)", resorts):
        acres = re.search(r"acres: (\d+)", item[4])
        ski.append((int(acres[1]) if acres else 0, item.groups()[:3]))
    ski.sort(key=lambda pair: -pair[0])
    parks.sort(key=lambda pair: not pair[1][0].startswith(WELL_KNOWN))
    return known + places + [(None, row) for _, row in ski] + forests + parks


def pack(rows, states):
    data = {"areas": {}, "ski": []}
    for key, row in rows:
        if key is None:
            data["ski"].append(row)
        else:
            data["areas"].setdefault(key, [states[key], []])[1].append(row)
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return packed, len(gzip.compress(packed, compresslevel=6))


def write(areas, towns, famous):
    states = {area["id"]: area["states"] for area in areas}
    rows = candidates(areas, towns, famous)
    count = len(rows)
    packed, size = pack(rows, states)
    if size > LIMIT:
        # Measure the actual wire size, including repeated names and states.
        low, high = 0, count
        while low + 1 < high:
            middle = (low + high) // 2
            if pack(rows[:middle], states)[1] <= LIMIT:
                low = middle
            else:
                high = middle
        count = low
        packed, size = pack(rows[:count], states)
    path = ROOT / "js/search-first.json"
    temp = path.with_suffix(".new")
    temp.write_bytes(packed)
    temp.replace(path)
    print(f"search-first.json: {size} bytes compressed, {count} rows, {len(rows) - count} left out")


if __name__ == "__main__":
    def read(name):
        return json.loads((ROOT / "layers" / (name + ".json")).read_text())

    write(read("areas"), read("towns"), read("famous"))
