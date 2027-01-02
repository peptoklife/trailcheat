"""Small first Search list. Rebuilt by build_names.py, or run this file alone."""
import gzip
import json
import re
from collections import Counter, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIMIT = 40000
NATIONAL = 1000
PREVIEW = 1932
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
    for item in re.finditer(r"""id: '([^']+)', name: (?:'([^']+)'|"([^"]+)"), state: '([^']+)'([^}]*)""", resorts):
        acres = re.search(r"acres: (\d+)", item[5])
        ski.append((int(acres[1]) if acres else 0, (item[1], item[2] or item[3], item[4])))
    ski.sort(key=lambda pair: -pair[0])
    first = [pair for pair in parks if pair[1][0].startswith(WELL_KNOWN)]
    parks = [pair for pair in parks if not pair[1][0].startswith(WELL_KNOWN)]
    return first + known + places + [(None, row) for _, row in ski] + forests + parks


def preview_order(rows, states):
    """Keep the leading destinations and share the remaining space by state."""
    ordered = rows[:NATIONAL]
    regions = {}
    destinations = Counter(key for key, row in ordered)
    for key, row in rows[NATIONAL:]:
        if key is None:
            ordered.append((key, row))
        else:
            state = states[key][0]
            regions.setdefault(state, deque()).append((key, row))
    # Within each state, put towns with several known destinations first.
    # Preserve the original order for equal scores and all other places.
    def priority(item):
        key, row = item
        return -destinations[key] if row[1] == "Town or place" else 0

    for state, queue in regions.items():
        regions[state] = deque(sorted(queue, key=priority))
    while regions and len(ordered) < PREVIEW:
        for state in sorted(regions):
            queue = regions[state]
            ordered.append(queue.popleft())
            if not queue:
                del regions[state]
            if len(ordered) == PREVIEW:
                break
    return ordered


def pack(rows):
    # Put the short resort list first to keep nearby map rows together in gzip.
    data = {"ski": [], "areas": {}}
    for key, row in rows:
        if key is None:
            data["ski"].append(row)
        else:
            # Search reads state codes from the area directory. Keep the
            # two-slot format for older offline readers without repeating them.
            data["areas"].setdefault(key, [[], []])[1].append(row)
    # Keep each area's rows in ranked order. Nearby areas share coordinate
    # prefixes, so writing them east to west saves space in the gzip stream.
    data["areas"] = dict(sorted(data["areas"].items(), key=lambda item: -item[1][1][0][2]))
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    return packed, len(gzip.compress(packed, compresslevel=6))


def write(areas, towns, famous):
    states = {area["id"]: area["states"] for area in areas}
    candidates_all = candidates(areas, towns, famous)
    # Add these routes after the state allocation so they do not displace
    # the last parks in a state with a short list.
    priority = {"moab": {"Grand View Viewpoint", "Red Lake Canyon",
                         "Dellenbaugh Tunnel Foot Trail", "Lower Gemini Bridges Trail",
                         "Anticline Overlook", "Jewel Tibbets Arch"},
                "greenriverut": {"Primitive Loop", "Broken Arch Connector",
                                 "Sand Dune and Broken Arch Access", "Windows Sand Loop", "Dinosaur Tracks", "Dinosaur Bone",
                                 "Copper Ridge Dinosaur Tracks", "Dinosaur Stomping Ground Trail"}}
    # These six roads already take part in the original state allocation.
    original_roads = {"D0649", "D0650", "D1415", "D1452", "D1683", "D1822"}
    priority_rows = [item for item in candidates_all if item[1][0] in priority.get(item[0], ())
                     or (item[0] in ("moab", "greenriverut") and item[1][1] == "Road or street" and
                         item[1][0] in ("Tenmile Wash Trail", "Tenmile Wash Midpoint Access Road", "Dead Cow",
                                        "Dead Cow Road", "Dead Cow ATV Trail", "Salt Wash-Oil Well Wash Link ATV Trail"))
                     or (item[0] == "moab" and item[1][1] == "BLM route" and item[1][0] not in original_roads)]
    rows = preview_order([item for item in candidates_all if item not in priority_rows], states)
    rows.extend(priority_rows)
    # Search resolves these BLM numbers to their named trails. Add the
    # targets after regional selection to keep the existing state mix.
    for row in famous.get("moab", []):
        if row[0] in ("South Wipeout Hill", "Dubinky Wash", "Bartlett Flat Singletrack", "Above Abyss", "Updraft Point"):
            rows.append(("moab", row[:4]))
    for row in famous.get("greenriverut", []):
        if row[0] in ("Kid's East", "Kid's West", "Red Wash-No Name Link", "Dead Cow Motorcycle Trail",
                      "Dead Cow Cutoff", "Ruby Fenceline", "Salt Wash", "Upper Salt Wash", "Tri Tip", "TriTip ATV Trail",
                      "Red Slot", "Bartlett Flat Singletrack", "Oil Well Wash", "Oil Well Wash Road", "Stone Figure", "Stone Figures", "North Fork 10 Mile Wash", "N Fork Ten Mile Wash", "Brian's Trail",
                      "Big Drop", "Big Drop Bail Road", "Duma Mine Cutoff", "Enduro Loop Viewpoint",
                      "Petrified Forest Singletrack", "Rim of the Rim Hillclimb"):
            entry = ("greenriverut", row[:4])
            if entry not in rows:
                rows.append(entry)
    count = len(rows)
    packed, size = pack(rows)
    if size > LIMIT:
        # Measure the actual wire size, including repeated names and states.
        low, high = 0, count
        while low + 1 < high:
            middle = (low + high) // 2
            if pack(rows[:middle])[1] <= LIMIT:
                low = middle
            else:
                high = middle
        count = low
        packed, size = pack(rows[:count])
    path = ROOT / "js/search-first.json"
    temp = path.with_suffix(".new")
    temp.write_bytes(packed)
    temp.replace(path)
    print(f"search-first.json: {size} bytes compressed, {count} rows, {len(candidates_all) - count} left out")


if __name__ == "__main__":
    def read(name):
        return json.loads((ROOT / "layers" / (name + ".json")).read_text())

    write(read("areas"), read("towns"), read("famous"))
