#!/usr/bin/env python3
"""Fetch trails and wilderness for an area other than Granite -> data/<area>/trails.geojson, wilderness.geojson.
Trails come from the USGS National Map, which gathers Forest Service, BLM and state trails (the Forest Service's
own trail service returns nothing for the Wallowa-Whitman side). Wilderness comes from the Forest Service.
For Granite, whose trails were gathered earlier straight from the Forest Service, it only adds what is missing.

    AREA=eaglecap python3 tools/fetch_trails.py
"""
from collections import ChainMap
import importlib
import itertools
import json
import math
import re
import os
import urllib.parse

import areas
import blm_public
import fetch_roads
import roads

NO_TRAIL = re.compile(r"\bnon-system\b|\bnot a trail\b", re.I)      # the name itself says that nobody should walk it
TRAILS = "https://carto.nationalmap.gov/arcgis/rest/services/transportation/MapServer/37"
BLM = "https://gis.blm.gov/orarcgis/rest/services/Facility/BLM_OR_GTRN_PUB_Trails/MapServer/0"
WILD = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_Wilderness_01/MapServer/0"
BLM_WILD = "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/0"     # BLM's own wilderness (the Owyhee canyons)


LISTS = re.compile(r"(Fairfax|Loudoun|Prince William) County Trails?|(City Of )?Fairfax Trails|Burke Center Trails|Reston Pathways|(Alexandria|Arlington|Herndon) Trails|"
                   r"Town Of Herndon Regional Trails|C-Request|Road Row|Social Trail|(Paved|Unpaved|Parking Lot) Trails|.*Side(walks?|path)( Ext)?", re.I)      # USGS around Washington
SEGMENT = re.compile(r"\s*\((?:segment [a-z]{1,2}|aka [^()]*|to [^()]*)\)", re.I)      # "John Muir Trail (Segment N)": the park's own bookkeeping


def inside(p, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            c = not c
    return c


GENERIC = {"trail", "trails", "state", "system", "loop", "spur", "north", "south", "east", "west", "the", "and"}
BESIDE = "Motor use not confirmed: a motor trail runs here or beside it, and no record names this one"
MACHINES = ("motorcycle", "ohvisorunder50inches", "ohvover50inches")
YES_NO = {"y": "Y", "yes": "Y", "n": "N", "no": "N", "": None, "null": None}      # every spelling in the whole list on December 28, 2026, but one "1" in New Hampshire


def yes_no(p, k):
    """One machine's word in a USGS record. A word nobody has looked at stops the fetch: read as a blank, "Yes" once turned hundreds of miles of motor trail into footpaths."""
    word = str(p.get(k) or "").strip().lower()
    if word == "1" and "New Hampshire" in str(p.get("sourceoriginator")):
        print("not understood, read as a blank:", k, "= 1 on", p.get("name"), "by", p.get("sourceoriginator"))
        return None
    if word not in YES_NO:
        raise SystemExit(f"{k} = {p.get(k)!r} on {p.get('name')!r} by {p.get('sourceoriginator')}: a word this tool does not know. Look at it and add it to YES_NO")
    return YES_NO[word]


def state_motor(p):
    """Minnesota, Michigan and Wisconsin: the state's own trail records come with USGS's list, which is public domain, and say which machines.
    by: shown as the state's list, for information, never as listed open. Left without a kind where the record names only ATVs, or only motorcycles (it does not say single track)."""
    who = {"Minnesota Department of Natural Resources": "Minnesota", "Michigan Department of Natural Resources": "Michigan",
           "Wisconsin Department of Natural Resources": "Wisconsin"}.get(p.get("sourceoriginator"))
    p = {**p, **{k: yes_no(p, k) for k in MACHINES}}      # "Y" in the older records, "Yes" in those since 2025, "Null" for a blank
    said = [p.get(k) for k in MACHINES]
    if said.count("N") >= 2 and "Y" not in said:
        return {"nomotor": "all" if said.count("N") == 3 else "part"}      # in every state. part: the third machine is left blank
    cycle, small, wide = (k == "Y" for k in said)
    if not (cycle or small or wide) or (p.get("sourceoriginator") or "").startswith("MassGIS"):      # Massachusetts' list of 2020 calls foot paths around Nickerson's ponds fit for wide OHVs: not believed
        return {}
    if not who or not {"MN", "WI", "MI"} & set(areas.STATES):      # used only where the line runs beside another agency's motor trail
        origin = {"New Hampshire GRANIT": "New Hampshire", "New Hampshire Department of Information Technology": "New Hampshire"}.get(p.get("sourceoriginator"), p.get("sourceoriginator") or "")
        blm = origin == "Bureau of Land Management"          # an old copy: BLM's present lists are read by blm_public.py and its friends
        when = re.findall(r"\d\d/\d{4}", p.get("sourcedatadecscription") or "")
        lead = "BLM: " if blm else "State record: "
        note = lead + "motorcycles only" if said == ["Y", "N", "N"] else lead + "ATVs only" if said == ["N", "Y", "N"] else ""      # a blank is no "no"
        return {"own": {"use": "UTV trail" if cycle and small and wide else "ATV trail" if small and (cycle or note) else "", "note": note, "by": (origin or "Unnamed") + " trail records" + (f" of {when[0]}" if when else "") + ", from USGS",
                        "yes": " and ".join(w for w, k in (("motorcycles", cycle), ("ATVs", small), ("OHVs over 50 inches wide", wide)) if k)}}
    when = re.findall(r"\d\d/\d{4}", p.get("sourcedatadecscription") or "")       # "Michigan State Trails Update 06/2025"
    use = "" if not cycle else "UTV trail" if wide and small else "ATV trail" if small else ""
    only = "State record: motorcycles only" if cycle and p.get("ohvisorunder50inches") == p.get("ohvover50inches") == "N" else ""      # a blank is no "no"
    return {"motor": True, "use": use, "note": only, "by": f"{who} state trail records" + (f" of {when[0]}" if when else "") + ", from USGS"}


def same_ground(line, motors):
    """The motor record this line lies on nearly from end to end: within 15 m and in the same direction, at 95 of 100 places. None: it only runs beside."""
    kx, ky = 111320 * math.cos(math.radians(line[0][1])), 110950
    flat = [[(x * kx, y * ky) for x, y in m["line"]] for m in motors]
    pts = [(x * kx, y * ky) for x, y in line]
    legs = [(a, b, math.dist(a, b)) for a, b in zip(pts, pts[1:]) if a != b]
    whole = sum(leg[2] for leg in legs)
    if not whole:
        return None
    votes, tested = {}, max(20, min(200, int(whole / 25)))
    for n in range(tested + 1):
        want = whole * n / tested
        for a, b, size in legs:
            if want <= size or (a, b, size) == legs[-1]:
                break
            want -= size
        t = min(1, want / size)
        x, y, best = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, (15.0, None)
        for i, m in enumerate(flat):
            for c, d in zip(m, m[1:]):
                dx, dy = d[0] - c[0], d[1] - c[1]
                long = math.hypot(dx, dy)
                if not long:
                    continue
                k = max(0, min(1, ((x - c[0]) * dx + (y - c[1]) * dy) / long ** 2))
                far = math.hypot(x - c[0] - k * dx, y - c[1] - k * dy)
                if far <= best[0] and (whole < 25 or abs((b[0] - a[0]) * dx + (b[1] - a[1]) * dy) >= 0.82 * size * long):      # 35 degrees
                    best = (far, i)
        if best[1] is not None:
            votes[best[1]] = votes.get(best[1], 0) + 1
    if sum(votes.values()) < 0.95 * (tested + 1):
        return None
    first = max(votes, key=votes.get)
    under = [motors[i] for i in votes if votes[i] > 0.1 * tested]
    kinds, road = [(m["name"], m["source"], m["more"]) for m in under], any(m.get("on_road") for m in under)
    return {**motors[first], "road": any(motors[i].get("on_road") for i in votes), "mixed": any(k != kinds[0] for k in kinds) and not road}      # mixed: more than one record lies under it, and each is drawn itself


def save(name, feats):
    path = os.path.join(areas.DATA, name + ".geojson")
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": feats}, f, separators=(",", ":"))
    print(f"{name}: {len(feats)} features, {os.path.getsize(path) / 1e6:.2f} MB")


def main():
    granite = areas.AREA == "granite"
    wild, rings, seen = [], [], set()
    # Granite's wilderness and its Forest Service trails were gathered earlier and stay as they are:
    # for Granite this tool only adds trails that file lacks.
    found = roads.load("wilderness") if granite else fetch_roads.arcgis(WILD, 2.0)
    if areas.IDAHO or areas.NEVADA or areas.MONTANA or areas.WASHINGTON or areas.UTAH or areas.WYOMING or areas.CALIFORNIA or areas.COLORADO or areas.ARIZONA or areas.NEW_MEXICO or areas.SOUTH_DAKOTA or areas.NEW_HAMPSHIRE or areas.VERMONT or areas.EAST:
        found = found + fetch_roads.arcgis(BLM_WILD, 2.0)
    if areas.WASHINGTON or areas.NEVADA or areas.CALIFORNIA or areas.ARIZONA or areas.NEW_MEXICO or areas.SOUTH_DAKOTA or areas.NEW_HAMPSHIRE or areas.VERMONT or areas.EAST:
        import washington
        found = found + washington.wilderness()       # the national parks' and refuges' own
    if areas.CALIFORNIA:
        import california
        found = california.wilderness(found)
    for more in areas.east("wilderness"):             # New York's own wilderness areas
        found = found + more()
    for f in found:
        g, name = f.get("geometry"), (f["properties"].get("wildernessname") or f["properties"].get("name")
                                      or f["properties"].get("NLCS_NAME"))
        if not g or (name in seen and not granite):
            continue
        seen.add(name)
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            poly = [[[round(x, 5), round(y, 5)] for x, y in (p[:2] for p in r)] for r in poly]
            for r in poly:               # separate areas are sometimes stored as extra rings: test each
                xs, ys = zip(*r)
                rings.append((min(xs), min(ys), max(xs), max(ys), r, poly[1:] if f.get("holes") else ()))
                if f.get("holes"):
                    break                    # its other rings are holes, private land inside the wilderness
            wild.append({"type": "Feature", "properties": {"name": name}, "geometry": {"type": "Polygon", "coordinates": poly}})
    if not granite:
        save("wilderness", wild)

    def in_wild(p):
        return any(b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3] and inside(p, b[4]) and not any(inside(p, h) for h in b[5]) for b in rings)

    out = roads.load("trails") if granite else []
    cell, motor_cell, note_cell, by_cell, park_cell, undecided, count, foot_cell, road_cell = {}, {}, {}, {}, {}, {}, {}, {}, {}

    winter = None
    if areas.NEW_HAMPSHIRE or areas.VERMONT:            # snowmobile routes over private land, open with snow only: fetch_extra.py has them, a hiker must not be sent there
        import vermont
        winter = re.compile(vermont.SNOW_ONLY.pattern + "|snowmobile", re.I)
    elif {"ME", "NY", "MN", "WI", "MI"} & set(areas.STATES):    # the same for Maine's ITS routes, and trails that are not built yet
        winter = re.compile(r"snowmobile|\bits ?\d|^future\b|under construction", re.I)

    def cells(line):
        return [(round(x * 2000), round(y * 2800)) for x, y in line]          # about 40 m squares

    def share(line, where):
        return sum(any((a + i, b + j) in where for i in (-1, 0, 1) for j in (-1, 0, 1)) for a, b in cells(line)) / len(line)

    records, near_cell, barred, drop = [], {}, {}, set()               # every line an agency lists for motor use; which lie near a square; where BLM has closed a trail or not decided

    def name_words(name):
        return {w for w in re.findall(r"[a-z]{3,}|\d[\da-z]+", (name or "").lower()) if w not in GENERIC}

    def whole(name):
        """A name without what lists write differently ("West Side Rd", "Ridge 2157"), and the Forest Service's number at its end."""
        n = re.sub(r"\brd\b", "road", re.sub(r"\brec\b\.?", "recreational", re.sub(r"\b(unknown|unnamed|no name)\b", "", (name or "").lower()))).strip()
        number = re.search(r"(?<=[a-z]) #?(\d{3,})[a-z]?$", n)
        words = re.findall(r"[a-z\d]+", n[:number.start()] if number else n)
        return " ".join(w for w in words if w not in ("trail", "trails", "the")), number[1] if number else ""

    def other_number(a, b):
        """"Cline Buttes OHV Trail 26" is not "Cline Buttes OHV Trail 27"."""
        one, two = (set(re.findall(r"\d+", x or "")) for x in (a, b))
        return bool(one and two and not one <= two and not two <= one)      # a forest number may stand beside it

    def same_name(a, b):
        """Two words in common, or the whole name the same ("Rubicon Trail", "Rubicon"; not "BLM 4206" and "BLM 4207"): the same trail."""
        (one, n), (two, m) = whole(a), whole(b)
        if other_number(a, b):
            return False
        return len(name_words(a) & name_words(b)) >= 2 or bool(one) and one == two and (n.endswith(m) or m.endswith(n))

    def same_trail(a, b, no):
        """For a line on the ground of the motor trail b from end to end. no: its own record says no to motorcycles and ATVs, so only the same name, or none, will do."""
        (one, n), (two, k) = whole(a), whole(b)
        if other_number(a, b):
            return False
        if not one or (one == two and (n.endswith(k) or k.endswith(n)) if no else same_name(a, b)):
            return True
        words = (set(one.split()) & set(two.split())) - GENERIC - {"road", "ohv", "atv", "utv", "orv"}
        return not no and (not two or bool(words) or bool(re.search(r"\b(ohv|atv|utv|orv)s?\b", one)))

    def add(lines, name, source, motor=False, on_road=False, **more):
        """Adds the lines no earlier source already has. A source is marked only when it is finished.
        on_road: the trail runs on a road the map draws anyway: its record counts for other copies of it, the line is not drawn."""
        if winter and source in ("USGS", "OpenStreetMap") and winter.search(name or ""):
            count["snow season or unfinished routes left out"] = count.get("snow season or unfinished routes left out", 0) + 1
            return
        name = SEGMENT.sub("", name or "")
        listed = more.pop("listed", None)               # the line itself comes from the list of the agency that runs the trail: never handed on to another line
        for line in lines:
            line = [[round(c[0], 6), round(c[1], 6)] for c in line]
            if motor and len(line) > 1:
                dense = [[a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n] for a, b in zip(line, line[1:])
                         for n in [max(1, math.ceil(max(abs(b[0] - a[0]) * 2000, abs(b[1] - a[1]) * 2800)))] for k in range(n + 1)] if on_road else line      # a straight road has few corners, a copy of it may have many
                (road_cell if on_road else motor_cell).update((k, more.get("use") or 1) for k in cells(dense))
                for k in cells(dense):
                    near_cell.setdefault(k, set()).add(len(records))
                records.append({"line": line, "name": name or "", "source": source, "more": {k: v for k, v in more.items() if v}, "on_road": on_road, "listed": listed})
                if more.get("by"):
                    by_cell.update((k, more["by"]) for k in cells(line))
                if more.get("park"):
                    park_cell.update((k, more["park"]) for k in cells(line))
                if more.get("note"):
                    note_cell.update((k, more["note"]) for k in cells(line))
            elif more.get("note", "").endswith(blm_public.NO_DECISION):
                undecided.update((k, 1) for k in cells(line))
            elif more.get("note") and (areas.ARIZONA or areas.NEW_MEXICO):
                foot_cell.update((k, more["note"]) for k in cells(line))
            if not on_road and len(line) > 1 and share(line, cell) <= 0.6:
                out.append({"type": "Feature", "properties": {"name": name, "wilderness": bool(in_wild(line[len(line) // 2])),
                                                              "source": source, "motor": motor,
                                                              **{k: v for k, v in more.items() if v}, **({"listed": listed} if listed else {})},
                            "geometry": {"type": "LineString", "coordinates": line}})
                count[source] = count.get(source, 0) + 1

    def done():
        for f in out:
            cell.update((k, 1) for k in cells(f["geometry"]["coordinates"]))

    def parts(g):
        return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]

    def tidy(name, num):
        name = (name or "").strip()
        name = name.title() if name.isupper() else name
        num = (num or "").strip()
        return f"{name} {num}".strip() if num and num not in name else name

    done()
    for trails in areas.east("first_trails"):           # the Smokies: the park's own lines before USGS's copies
        trails(add, done)
    for f in fetch_roads.arcgis(TRAILS, 0.25):          # USGS: Forest Service, BLM and state trails
        p = f["properties"]
        if p.get("trailtype") == "Snow Trail":
            continue                                    # over snow only: fetch_extra.py puts these in the snowmobile layer
        if p.get("trailtype") == "Water Trail" or ((p.get("nationaltraildesignation") or "").startswith("NHT") and not p.get("hikerpedestrian")
                                                   and "Washington State" in (p.get("sourceoriginator") or "")):
            continue                                    # a way for boats, or the line of an old journey: neither is a trail to walk
        number = "" if re.match(r"TRA-\d", p.get("trailnumber") or "") else p.get("trailnumber")          # Nebraska's state parks: a number of their own books, on no sign
        name = tidy(p.get("name"), number if p.get("name") else "")
        if NO_TRAIL.search(name):
            continue
        if areas.WASHINGTON and washington.GENERIC.fullmatch(name):
            name = ""                                   # "State Government Trail" is no name
        if re.search(r"\bunnamed\b", name, re.I):
            name = ""                                   # "Unnamed Franklin Cyn" is no name either
        if re.match(r"Towpath, Mile", name):
            name = "C&O Canal Towpath"                   # the park lists it mile by mile
        if areas.EAST and LISTS.fullmatch(name):
            name = ""                                   # the list a path stands in, or a sidewalk: no name of a trail
        lines = [x for x in parts(f["geometry"]) if len(x) > 1]
        if areas.GRIDDED and not name and lines and areas.in_metro(lines[0][0]):
            continue                                    # around Denver the USGS list holds 13,000 sidewalks and park paths
        add(lines, name, "USGS", **state_motor(p))
    done()
    for f in (fetch_roads.arcgis(BLM, 0.25) if areas.OREGON else []):      # BLM's inventory, which also holds forest trails
        p = f["properties"]
        motor, on_road = p.get("TRAILUSE") in ("ATV", "OHV"), p.get("TRAILONROAD") == "Y"
        if motor or not on_road:                        # Virtue Flat Loop: on a road for most of its way, and USGS has a copy of it
            add(parts(f["geometry"]), tidy(p.get("TRAILNAME"), p.get("TRAILNUM")), "BLM", motor, on_road)
    if areas.IDAHO:                 # BLM Idaho: single track, ATV and UTV trails are motor trails unless the plan closes them
        for trail, p, g in fetch_roads.idaho_routes():
            if trail:
                add(parts(g), p["name"], "BLM", p["motor"] and not p["closed"], use=p["use"],
                    note=p["note"] or ("BLM: closed to motor vehicles" if p["closed"] and p["motor"] else ""))
    if areas.MONTANA:
        import montana
        for trail, p, g in montana.routes():
            if trail:
                add(parts(g), p["name"], "BLM", p["motor"], use=p["use"], note=p["note"])
    if areas.UTAH:
        import utah
        utah.trails(add, parts, done)
    for state in [s for s in ("WY", "CA", "NV") if s in areas.STATES]:
        blm_public.add_trails(state, add, parts)
    if areas.COLORADO:
        import colorado
        colorado.trails(add, parts, done)
    if areas.ARIZONA:
        import arizona
        arizona.trails(add, parts, done)
    if areas.NEW_MEXICO:
        import new_mexico
        new_mexico.trails(add, parts, done)
    if areas.SOUTH_DAKOTA:
        import south_dakota
        south_dakota.trails(add, parts, done)
    if areas.NEW_HAMPSHIRE:
        import new_hampshire
        new_hampshire.trails(add, parts, done)
    if areas.VERMONT:
        import vermont
        vermont.trails(add, parts, done)
    for trails in areas.east("trails"):
        trails(add, parts, done)
    if areas.WASHINGTON:            # the state's trail records; by: a tap then names the state, not BLM
        for p, g in washington.trails():
            if p["name"] or not areas.in_metro(g["coordinates"][0][0]):
                add(parts(g), p["name"], "Washington State", p["motor"], use=p["use"], note=p["note"], by=p["by"])
    done()
    w, s, e, n = areas.BOX                              # OpenStreetMap paths, where the agencies publish nothing
    q = ('[out:json][timeout:180];way["highway"~"^(path|footway|bridleway)$"]["access"!~"^(private|no)$"]'
         f"({s},{w},{n},{e});out tags geom;")
    ways = list(fetch_roads.overpass(q))
    if areas.EAST:                                      # named trails without paving that OpenStreetMap calls cycleways, such as the McDade Recreational Trail
        ways += [e for e in fetch_roads.overpass(q.replace("path|footway|bridleway", "cycleway"))
                 if (t := e.get("tags", {})).get("name") and t.get("foot") != "no" and t.get("surface", "" if "rail" in t["name"].lower() else "paved") not in
                 ("paved", "asphalt", "concrete", "concrete:plates", "paving_stones", "wood", "metal")]
    for el in ways:
        tags, pts = el.get("tags", {}), [(p["lon"], p["lat"]) for p in el.get("geometry", [])]
        if areas.GRIDDED and pts and ((tags.get("highway") == "footway" and tags.get("footway")) or
                                    (areas.in_metro(pts[0]) and not tags.get("name"))):
            continue          # sidewalks and crossings; in the Boise metro box a path must have a name to be a trail
        if NO_TRAIL.search(tags.get("name", "")):
            continue
        if tags.get("indoor") not in (None, "no"):
            continue          # corridors inside a building (a hospital in Bethlehem, Pennsylvania)
        if tags.get("foot") == "no" and tags.get("snowmobile") in ("yes", "designated"):
            continue          # a snowmobile trail without a name
        riding = "west_virginia" in areas.EAST and importlib.import_module("west_virginia").hatfield(tags, pts[0])
        add([pts], tags.get("name", ""), "OpenStreetMap", **({"park": "hatfield"} if riding else {}))
    if areas.UTAH:                                      # a path on a route BLM closed says so: people may still walk it
        plan = {s: p["note"] for _, p, g in blm_public.routes("UT") if p["closed"] and "travel plan" in p["note"] for line in utah.parts(g) for s in utah.spread(line)}
        for f in out:
            squares = utah.spread(f["geometry"]["coordinates"])
            if f["properties"]["source"] != "BLM" and "closed" not in f["properties"].get("note", "") and utah.on(squares, plan) > 0.7:
                for k in ("use", "by"):                 # the state's list may still show it for motor use: BLM's decision comes first
                    f["properties"].pop(k, None)
                f["properties"]["motor"] = False
                f["properties"]["note"] = next((plan[s] for s in squares if s in plan), "BLM: closed to motor vehicles by its travel plan")
    either = ChainMap(motor_cell, road_cell)
    said_yes = {}
    for f in out:                                       # any copy of a trail BLM lists for motor use is one too
        no, own = f["properties"].get("nomotor"), f["properties"].pop("own", None)
        if own:
            said_yes[id(f)] = dict(own)                 # a copy: the lines of one record share theirs
        if no == "part":
            del f["properties"]["nomotor"]              # the mark stays only where the record says no to every machine: build_layers.py reads it
        if no == "all":
            continue                                    # the record says no to every machine: that beats any name or place, such as a foot trail beside the Silver Lake ORV area
        if f["properties"].get("note", "").endswith(blm_public.NO_DECISION) or re.search(r"closed to (public )?motor vehicles|closed by its travel plan", f["properties"].get("note", "")):
            barred.update((k, 1) for k in cells(f["geometry"]["coordinates"]))
            continue                                    # beside a motor trail or not: BLM has not decided on this one, or has closed it
        near = share(f["geometry"]["coordinates"], motor_cell) > 0.6
        m = None
        if not f["properties"].get("motor") and (near or road_cell and share(f["geometry"]["coordinates"], either) > 0.6):
            p, line = f["properties"], f["geometry"]["coordinates"]
            beside = [records[n] for n in sorted({n for a, b in cells(line) for i in (-1, 0, 1) for j in (-1, 0, 1) for n in near_cell.get((a + i, b + j), ())})]
            named = [m for m in beside if same_name(p.get("name"), m["name"])]
            on = same_ground(line, named)
            m = on or same_ground(line, beside)
            # The record of a trail on a road speaks only for a line on that very ground, and for any other line it is as if it were not there.
            # With the line's own name, other trails of that name may make up the rest of it; without, the roads alone must lie under it.
            if any(n["on_road"] for n in beside):
                if not on or not near and not on["road"]:
                    road = same_ground(line, [n for n in beside if n["on_road"] and not other_number(p.get("name"), n["name"])])
                    named, beside = ([n for n in some if not n["on_road"]] for some in (named, beside))
                    m = near and same_ground(line, named) or road or near and same_ground(line, beside) or None
                    if road and not near:
                        named = []
        if not f["properties"].get("motor") and (near or m):
            if m and not p.get("note") and (no or not named) and same_trail(p.get("name"), m["name"], no):      # the same trail drawn twice: the agency's record holds, and it stands as the source
                if m["mixed"]:
                    drop.add(id(f))                     # the agency's own lines, each with its own record, are drawn in its place
                    continue
                p.update({"motor": True, "name": p["name"] if whole(p.get("name"))[0] else m["name"] or p.get("name") or "", "source": m["source"], **m["more"]})
                continue
            if no or not named:
                if not m and not no and not own:        # its own record names machines: said_yes below
                    p.setdefault("note", BESIDE)        # beside one is no proof: a foot trail, the paved Mesabi Trail
                if not near and not p.get("motor") and share(line, undecided) > 0.6:
                    p.setdefault("note", "BLM: " + blm_public.NO_DECISION)
                continue                                # two names on one ground: both lines stay, each with its own record
            if m:
                if m["mixed"] and not p.get("note"):
                    drop.add(id(f))
                    continue
                p["source"] = m["source"]
            f["properties"]["motor"] = True
            if share(f["geometry"]["coordinates"], park_cell) > 0.6:
                f["properties"]["park"] = next(iter(park_cell.values()))
                who = [by_cell[a + i, b + j] for a, b in cells(f["geometry"]["coordinates"]) for i in (-1, 0, 1) for j in (-1, 0, 1) if (a + i, b + j) in by_cell]
                f["properties"]["by"] = max(set(who), key=who.count)      # so it is never taken for BLM's, nor for listed open
            if not f["properties"].get("by") and share(f["geometry"]["coordinates"], by_cell) > 0.3:      # it takes over a class below: never without saying whose
                who = [by_cell[a + i, b + j] for a, b in cells(f["geometry"]["coordinates"]) for i in (-1, 0, 1) for j in (-1, 0, 1) if (a + i, b + j) in by_cell]
                f["properties"]["by"] = max(set(who), key=who.count)          # New Hampshire's and Vermont's lists meet in some squares
            uses = [motor_cell[k] for k in cells(f["geometry"]["coordinates"]) if isinstance(motor_cell.get(k), str)]
            if uses:                                    # BLM Idaho's kind of motor trail comes along with it
                f["properties"]["use"] = max(set(uses), key=uses.count)
            said = [note_cell[k] for k in cells(f["geometry"]["coordinates"]) if k in note_cell]
            if said and not f["properties"].get("note") and share(f["geometry"]["coordinates"], note_cell) > 0.6:
                f["properties"]["note"] = max(set(said), key=said.count)      # and so does its limit, such as winter closing dates
                if f["properties"]["note"].endswith("BLM has not said which"):          # blm_public.NOT_SAID: then no kind either
                    f["properties"].pop("use", None)
                elif not f["properties"]["note"].startswith("State record") and sum("otorcycles only" in n for n in said) > 0.2 * len(said):      # where kinds are mixed along it, the narrower one (a crossing is no mix)
                    f["properties"]["use"] = "Motorcycle single track"
        if not f["properties"].get("motor") and not f["properties"].get("wilderness") and share(f["geometry"]["coordinates"], undecided) > 0.6:
            f["properties"].setdefault("note", "BLM: " + blm_public.NO_DECISION)      # any copy of a trail BLM has not decided on
    for f in out:                                       # its own record says yes, and nothing else does: build_layers.recorded_yes() decides what that is worth
        p = f["properties"]
        if id(f) in said_yes and not (p.get("motor") or p.get("note") or p.get("wilderness") or p.get("nomotor")):
            p["yes"] = said_yes[id(f)]
    out = [f for f in out if id(f) not in drop]
    if records:                                         # an agency's motor trail was left out as a copy of a line that has no motor use in the end: draw it after all
        have, back = set(), {}                          # back: square -> which sources' lines were put back there

        def dense(line):
            """The line with a point at least every 20 m."""
            full = [line[0]]
            for a, b in zip(line, line[1:]):
                n = int(math.hypot((b[0] - a[0]) * 80000, (b[1] - a[1]) * 111000) / 20) + 1
                full += [[round(a[0] + (b[0] - a[0]) * i / n, 6), round(a[1] + (b[1] - a[1]) * i / n, 6)] for i in range(1, n)] + [b]
            return full

        def fine(line):
            return [(round(x * 4000), round(y * 5600)) for x, y in line]          # about 20 m squares

        # Another source's line that runs along a trail of the agency's own list (listed): only the list's line proves the listing. The part of the copy that lies on it makes
        # room for that line, drawn below with its own record; what is left of the copy, such as a spur, stays without the mark.
        listed_cell = {k for m in records if m["listed"] for k in fine(dense(m["line"]))}
        cut = []
        for f in out:
            line = f["geometry"]["coordinates"]
            if not listed_cell or f["properties"].get("listed") or not f["properties"].get("motor") or share(line, barred) > 0.6:
                cut.append(f)
                continue
            line = dense(line)
            on = [any((a + i, b + j) in listed_cell for i in (-1, 0, 1) for j in (-1, 0, 1)) for a, b in fine(line)]
            runs = [[k, len(list(g))] for k, g in itertools.groupby(on)]
            for k, r in enumerate(runs):                # a crossing, under about 120 m, is no shared way; nor is a short gap a spur
                if r[1] < 6 and 0 < k < len(runs) - 1:
                    r[0] = not r[0]
            if not any(k for k, _ in runs):
                cut.append(f)
                continue
            n = 0
            for k, size in runs:
                piece = line[max(0, n - 1):n + size + 1]
                n += size
                if not k and size > 2:
                    cut.append({**f, "properties": dict(f["properties"]), "geometry": {"type": "LineString", "coordinates": piece}})
        out = cut
        for f in out:
            if f["properties"].get("motor"):
                have.update(fine(dense(f["geometry"]["coordinates"])))
        for m in records:
            if m["on_road"] or len(m["line"]) < 2 or share(m["line"], barred) > 0.6:
                continue
            if areas.UTAH and utah.on(utah.spread(m["line"]), plan) > 0.7:
                continue                                # BLM closed it
            line, runs, n = dense(m["line"]), [], 0
            gone = [not any((a + i, b + j) in have or back.get((a + i, b + j), {m["source"]}) - {m["source"]} for i in (-1, 0, 1) for j in (-1, 0, 1)) for a, b in fine(line)]
            if all(gone):
                runs = [m["line"]]
            else:                                       # only the parts that are missing, with the point before and after
                while n < len(line):
                    a = n
                    while n < len(line) and gone[n]:
                        n += 1
                    if n - a > 2:
                        runs.append(line[max(0, a - 1):n + 1])
                    n += 1
            for run in runs:
                out.append({"type": "Feature", "properties": {"name": m["name"], "wilderness": bool(in_wild(run[len(run) // 2])), "source": m["source"], "motor": True, **m["more"], **({"listed": m["listed"]} if m["listed"] else {})},
                            "geometry": {"type": "LineString", "coordinates": run}})
                for k in fine(dense(run)):
                    back.setdefault(k, set()).add(m["source"])
                count["motor trails drawn beside another trail"] = count.get("motor trails drawn beside another trail", 0) + 1
    for f in out:                                       # a season or a limit is kept when an earlier source has already drawn the trail
        line = f["geometry"]["coordinates"]
        if foot_cell and not f["properties"].get("motor") and not f["properties"].get("note") and share(line, foot_cell) > 0.6:
            said = [foot_cell[k] for a, b in cells(line) for k in [(a + i, b + j) for i in (0, -1, 1) for j in (0, -1, 1)] if k in foot_cell]
            if said:
                f["properties"]["note"] = max(set(said), key=said.count)
    print("added:", count, "| motor trails:", sum(bool(f["properties"].get("motor")) for f in out),
          "| in wilderness:", sum(bool(f["properties"].get("wilderness")) for f in out))
    if "VA" in areas.STATES:
        import virginia
        out = virginia.closed(out)
    save("trails", out)
    areas.fetched("trails", fetch_roads.osm_day())


if __name__ == "__main__":
    main()
