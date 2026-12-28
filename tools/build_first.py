"""Small first Search list. Rebuilt by build_names.py, or run this file alone."""
import gzip
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 40000


def write(areas, towns, famous):
    # The area directory supplies the state and the public map name. Start with
    # the hand-picked destinations and towns named in the area titles.
    first = {}
    seen = set()
    for area in areas:
        key = area["id"]
        title = re.split(r",| and | \(", area["name"].casefold())[0]
        rows = [r[:4] for r in famous.get(key, []) if len(r) == 5 and r[4] == 100]
        rows.extend(r for r in famous.get(key, []) if r[1] == "Park" and len(r) == 6
                    and re.search(r"\b(?:National|State) Park\b", r[0]))
        for row in towns.get(key, []):
            name = row[0].casefold()
            town = (name, tuple(area["states"]))
            if town not in seen and name == title:
                seen.add(town)
                rows.append(row[:4])
        if rows:
            first[key] = [area["states"], rows]

    # The resort cards already live in map.js. Keep their search names in step.
    source = (ROOT / "js/map.js").read_text()
    resorts = source.split("var SKI = [", 1)[1].split("var BACKCOUNTRY", 1)[0]
    ski = re.findall(r"id: '([^']+)', name: '([^']+)', state: '([^']+)'", resorts)
    if not ski:
        raise ValueError("No ski areas in the first Search list")
    data = {"areas": first, "ski": ski}
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    size = len(gzip.compress(packed, compresslevel=6))
    if size > LIMIT:
        raise ValueError(f"First Search list is {size} bytes compressed, maximum {LIMIT}")
    path = ROOT / "js/search-first.json"
    temp = path.with_suffix(".new")
    temp.write_bytes(packed)
    temp.replace(path)
    print(f"search-first.json: {size} bytes compressed, {len(ski)} ski areas")


if __name__ == "__main__":
    def read(name):
        return json.loads((ROOT / "layers" / (name + ".json")).read_text())

    write(read("areas"), read("towns"), read("famous"))
