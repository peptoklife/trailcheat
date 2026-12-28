#!/usr/bin/env python3
"""Fetch trails and wilderness for an area other than Granite -> data/<area>/trails.geojson, wilderness.geojson.
Trails come from the USGS National Map, which gathers Forest Service, BLM and state trails (the Forest Service's
own trail service returns nothing for the Wallowa-Whitman side). Wilderness comes from the Forest Service.
For Granite, whose trails were gathered earlier straight from the Forest Service, it only adds what is missing.

    AREA=eaglecap python3 tools/fetch_trails.py
"""
import importlib
import json
import re
import os
import urllib.parse

import areas
import blm_public
import fetch_roads
import roads

TRAILS = "https://carto.nationalmap.gov/arcgis/rest/services/transportation/MapServer/37"
BLM = "https://gis.blm.gov/orarcgis/rest/services/Facility/BLM_OR_GTRN_PUB_Trails/MapServer/0"
WILD = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_Wilderness_01/MapServer/0"
BLM_WILD = "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/0"     # BLM's own wilderness (the Owyhee canyons)


def inside(p, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            c = not c
    return c


def state_motor(p):
    """Minnesota, Michigan and Wisconsin: the state's own trail records come with USGS's list, which is public domain, and say which machines.
    by: shown as the state's list, for information, never as listed open. Left without a kind where the record names only ATVs, or only motorcycles (it does not say single track)."""
    who = {"Minnesota Department of Natural Resources": "Minnesota", "Michigan Department of Natural Resources": "Michigan",
           "Wisconsin Department of Natural Resources": "Wisconsin"}.get(p.get("sourceoriginator"))
    if not who or not {"MN", "WI", "MI"} & set(areas.STATES):
        return {}
    cycle, small, wide = (p.get(k) == "Y" for k in ("motorcycle", "ohvisorunder50inches", "ohvover50inches"))
    if not (cycle or small or wide):
        return {"nomotor": True} if all(p.get(k) == "N" for k in ("motorcycle", "ohvisorunder50inches", "ohvover50inches")) else {}
    when = re.findall(r"\d\d/\d{4}", p.get("sourcedatadecscription") or "")       # "Michigan State Trails Update 06/2025"
    use = "" if not cycle else "UTV trail" if wide and small else "ATV trail" if small else ""
    only = "State record: motorcycles only" if cycle and p.get("ohvisorunder50inches") == p.get("ohvover50inches") == "N" else ""      # a blank is no "no"
    return {"motor": True, "use": use, "note": only, "by": f"{who} state trail records" + (f" of {when[0]}" if when else "") + ", from USGS"}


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
    if areas.WASHINGTON or areas.CALIFORNIA or areas.ARIZONA or areas.NEW_MEXICO or areas.SOUTH_DAKOTA or areas.NEW_HAMPSHIRE or areas.VERMONT or areas.EAST:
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
    cell, motor_cell, note_cell, by_cell, park_cell, undecided, count, foot_cell = {}, {}, {}, {}, {}, {}, {}, {}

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

    name_cell = {}

    def name_words(name):
        return {w for w in re.findall(r"[a-z]{3,}", (name or "").lower()) if w not in ("trail", "trails", "state", "system", "loop", "spur", "north", "south", "east", "west", "the", "and")}

    def add(lines, name, source, motor=False, **more):
        """Adds the lines no earlier source already has. A source is marked only when it is finished."""
        if winter and source in ("USGS", "OpenStreetMap") and winter.search(name or ""):
            count["snow season or unfinished routes left out"] = count.get("snow season or unfinished routes left out", 0) + 1
            return
        for line in lines:
            line = [[round(c[0], 6), round(c[1], 6)] for c in line]
            if motor:
                motor_cell.update((k, more.get("use") or 1) for k in cells(line))
                for k in cells(line):
                    name_cell.setdefault(k, set()).update(name_words(name))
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
            if len(line) > 1 and share(line, cell) <= 0.6:
                out.append({"type": "Feature", "properties": {"name": name, "wilderness": bool(in_wild(line[len(line) // 2])),
                                                              "source": source, "motor": motor,
                                                              **{k: v for k, v in more.items() if v}},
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
        name = tidy(p.get("name"), p.get("trailnumber") if p.get("name") else "")
        if areas.WASHINGTON and washington.GENERIC.fullmatch(name):
            name = ""                                   # "State Government Trail" is no name
        lines = parts(f["geometry"])
        if areas.GRIDDED and not name and lines and areas.in_metro(lines[0][0]):
            continue                                    # around Denver the USGS list holds 13,000 sidewalks and park paths
        add(lines, name, "USGS", **state_motor(p))
    done()
    for f in (fetch_roads.arcgis(BLM, 0.25) if areas.OREGON else []):      # BLM's inventory, which also holds forest trails
        p = f["properties"]
        if p.get("TRAILONROAD") != "Y":
            add(parts(f["geometry"]), tidy(p.get("TRAILNAME"), p.get("TRAILNUM")), "BLM", p.get("TRAILUSE") in ("ATV", "OHV"))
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
    for el in fetch_roads.overpass(q):
        tags, pts = el.get("tags", {}), [(p["lon"], p["lat"]) for p in el.get("geometry", [])]
        if areas.GRIDDED and pts and ((tags.get("highway") == "footway" and tags.get("footway")) or
                                    (areas.in_metro(pts[0]) and not tags.get("name"))):
            continue          # sidewalks and crossings; in the Boise metro box a path must have a name to be a trail
        if tags.get("foot") == "no" and tags.get("snowmobile") in ("yes", "designated"):
            continue          # a snowmobile trail without a name
        riding = "west_virginia" in areas.EAST and importlib.import_module("west_virginia").hatfield(tags)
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
    for f in out:                                       # any copy of a trail BLM lists for motor use is one too
        if f["properties"].pop("nomotor", None):
            continue                                    # the state's own record says no to every machine: that beats any name or place, such as a foot trail beside the Silver Lake ORV area
        if f["properties"].get("note", "").endswith(blm_public.NO_DECISION) or "closed to motor vehicles" in f["properties"].get("note", "") or "closed by its travel plan" in f["properties"].get("note", ""):
            continue                                    # beside a motor trail or not: BLM has not decided on this one, or has closed it
        if not f["properties"].get("motor") and {"MN", "WI", "MI"} & set(areas.STATES):
            beside = {w for a, b in cells(f["geometry"]["coordinates"]) for i in (-1, 0, 1) for j in (-1, 0, 1) for w in name_cell.get((a + i, b + j), ())}
            if len(beside & name_words(f["properties"].get("name") or "")) < 2:
                continue                                # one shared word is no proof ("Silver Lake" stands in every name there), nor another name than the motor trail beside it: the paved Mesabi Trail, a riding stable's loop, or a path without one
        if not f["properties"].get("motor") and share(f["geometry"]["coordinates"], motor_cell) > 0.6:
            f["properties"]["motor"] = True
            if share(f["geometry"]["coordinates"], park_cell) > 0.6:
                f["properties"]["park"] = next(iter(park_cell.values()))
                who = [by_cell[a + i, b + j] for a, b in cells(f["geometry"]["coordinates"]) for i in (-1, 0, 1) for j in (-1, 0, 1) if (a + i, b + j) in by_cell]
                f["properties"]["by"] = max(set(who), key=who.count)      # so it is never taken for BLM's, nor for listed open
            if not f["properties"].get("by") and share(f["geometry"]["coordinates"], by_cell) > 0.6:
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
