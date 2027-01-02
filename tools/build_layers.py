#!/usr/bin/env python3
"""Turn the source GeoJSON in data/ into the small files the site loads from layers/.

Rounds coordinates to 5 decimals (about 1 metre), drops repeated points and unused
attributes, and writes compact JSON. Standard library only.

    python3 tools/build_layers.py
"""
import copy
import functools
import itertools
import json
import math
import os
import re
import unicodedata

import areas
import blm_disagree
import ebikes
import medical
import old_names
import pack_layers

import check_built
import fetch_mvum
import roads
import riding
import seasons
import shared_seasons
import trail_names
import fetch_lots

if areas.UTAH:
    import utah

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = areas.DATA
OUT = areas.LAYERS

# file -> attributes to keep
KEEP = {
    # state, said, differ (idaho_parks.py): how Idaho Parks lists it, its remark, and what to say where two sources disagree
    # note: BLM's own words where it limits a route. open: BLM lists it as open to every motor vehicle. off: on BLM ground where only listed
    # routes may be driven, and not listed. differs: OpenStreetMap says closed or private. via: whose land a route on BLM's list crosses where that list does not speak (state S, private P, other O), or B: a gap in the list. also, part, about, url: trail_names.py
    "roads_added": ["mnr", "kind", "id", "name", "note", "open", "off", "differs", "via", "also", "part", "about", "url", "nameby", "by", "hike", "park", "src", "state", "said", "differ"],
    "mvum_roads": ["id", "name", "symbol", "rule", "car", "motorcycle", "atv", "jeep", "wide", "undated", "park", "part", "about", "url", "state", "said", "differ", "doubt", "state_trail", "state_off"],
    "mvum_trails": ["id", "name", "symbol", "rule", "car", "motorcycle", "atv", "jeep", "wide", "undated", "park", "part", "about", "url", "state", "said", "differ", "doubt", "state_trail", "state_off"],
    "trails": ["uses", "org", "web", "onroad", "line", "name", "wilderness", "motor", "unsure", "shut", "rating", "use", "note", "via", "by", "also", "part", "about", "url", "level", "nameby", "vehicle", "status", "park", "closed_on", "listed", "src", "state", "said", "differ", "ebike"],   # listed: the line itself comes from the list of the agency that runs it; ebike: tools/ebikes.py; use: BLM Idaho's kind of motor trail; by: who lists it, when not BLM
    "wilderness": ["name"],
    "creeks": ["name"],
    "lakes": ["name"],
    "sites": ["by", "name", "icon", "fee", "toilets", "water", "url", "reserve", "note", "status", "boat", "on", "season", "motor", "what", "park", "src", "med", "er"],   # campgrounds, trailheads, cabins
    "hunt_units": ["name", "num", "far"],         # ODFW wildlife management units, Idaho Fish and Game units
    "hunt_areas": ["kind", "name", "num", "unit", "far"],
    "burns": ["name", "year", "acres"],
    "mines": ["name", "kind", "ore", "url"],
    "snow_trails": ["name", "id"],
    "ski_runs": ["name", "color", "drop_ft", "length_ft", "resort", "avg", "steep"],   # OpenStreetMap, import_ski.py
    "ski_lifts": ["name", "type", "resort", "src"],      # src: only Switzerland's (switzerland.py)
    "gates": ["kind", "name", "state", "src"],      # OpenStreetMap, fetch_osm_extra.py
    "springs": ["name"],                    # USGS, fetch_springs.py
    "plss": ["label", "town"],               # sections, fetch_plss.py
    "plss_towns": ["label"],
    "land": ["kind", "name"],     # who manages public land: for "what is this?" on a tap, not drawn
    "tax_lots": ["private"],  # lines only: no lot numbers, never owner names
}

# "source" in data/ -> "src" in the layer file: who drew the line. The words are in js/map.js (WHO): keep the two in step.
SRC_CODE = {"Forest Service": "F", "BLM": "B", "USGS": "U", "OpenStreetMap": "O", "by hand": "H", "Forest Service topo map": "T",
            "Washington DNR": "WA", "Washington State": "WA", "Utah UGRC": "UT", "Colorado Parks and Wildlife": "CO",
            "Arizona State Parks": "AZ", "New Mexico State Parks": "NM", "South Dakota Game, Fish and Parks": "SD",
            "National Park Service": "NP", "West Virginia": "WV", "Virginia": "VA", "Kentucky": "KY", "Tennessee": "TN", "Pennsylvania Game Commission": "PA", "North Carolina State Parks": "NC",
            "New Hampshire": "NH", "Vermont E911": "VT", "Oregon Department of Forestry": "OR", "El Dorado County": "ED", "Arkansas State Parks": "AR", "Idaho Parks and Recreation": "ID",
            "Utah UGRC / BLM": "UB", "OpenStreetMap / BLM Utah OHV area": "O", "swisstopo": "CH", "Ontario Trail Network": "ONT", "Ontario MNR": "ONM", "OpenStreetMap, Switzerland": "CHO"}


def drawn_by(name, p):
    """The code for one line. Granite's first files (24 Dec 2026) have no source in them, but the program that made them is known: its
    numbered roads are the Forest Service's and the others USGS's; its trails were traced from the Forest Service's topographic maps,
    with names from the Forest Service, USGS and OpenStreetMap."""
    said = p.get("source") or p.get("by")          # riding.py gives only "by"
    if not said and areas.AREA == "granite":
        said = "Forest Service topo map" if name == "trails" else "Forest Service" if p.get("id") else "USGS"
    if areas.ONTARIO and said == "OpenStreetMap":
        return "ONO"                      # its own words in js/ontario.js: the US ones speak of the Forest Service and BLM
    if said not in SRC_CODE:
        raise SystemExit(f"{name}: a line from {said!r}: give it a code in SRC_CODE, and its words in js/map.js")
    return SRC_CODE[said]


def copied():
    """The days this area's lines were copied from their sources, for areas.json. got: one day, or one for each kind where they differ;
    osm: the day of the OpenStreetMap copy (the oldest, where there are several). An area not fetched since 26 Dec 2026 has neither."""
    path = os.path.join(SRC, "fetched.json")
    if not os.path.exists(path):
        return {}
    with open(path) as f:
        days = json.load(f)
    got = {k: days[k]["day"] for k in ("roads", "trails", "mvum", "snow") if k in days}
    osm = [days[k]["osm"] for k in ("roads", "trails", "names") if days.get(k, {}).get("osm")]
    return {**({"got": got if len(set(got.values())) > 1 or len(got) < 4 else got["roads"]} if got else {}), **({"osm": min(osm)} if osm else {})}


EXTRA = ("hunt_units", "hunt_areas", "burns", "mines", "snow_trails",     # from fetch_extra.py
         "ski_runs", "ski_lifts",                                   # from import_ski.py
         "gates", "springs", "plss", "plss_towns")                   # fetch_osm_extra.py, fetch_plss.py


def plain(v):
    """Curly quotes and long dashes in a name become plain ones: the site's label font holds Latin letters only."""
    if isinstance(v, str):              # "Keg Knoll <Null>", a stray backspace, "Shoulder < 4": an agency's own slips
        v = " ".join(re.sub(r"<null>|[<>\x00-\x1f\x7f-\x9f]", " ", v, flags=re.I).split()).translate(PLAIN)
        v = re.sub(r"\bOhv\b", "OHV", re.sub(r"(?<=[a-z])'S\b", "'s", v))         # "King'S Canyon", "Sand Pit Ohv Area": a capital too many or too few
        v = "" if re.fullmatch(r"x{2,}", v, re.I) else v                          # "xxx": somebody's placeholder, not a name
        v = re.sub(r"(Wilderness) \((AZ|NM)\)$", r"\1", v.replace("R\u00eco ", "R\u00edo ").replace("Ricketts Glenn", "Ricketts Glen"))      # "Granite Mountain Wilderness (AZ)"; an accent the wrong way round
        # "17\u215c Street" (Yuma) -> "17 3/8 Street": the font has no eighths or thirds
        v = re.sub(r" ?([\u2150-\u215e])", lambda m: " " + unicodedata.normalize("NFKC", m[1]).replace("\u2044", "/"), v).strip()
        # "Gosg\u0105": the font has no such letter, and one letter it lacks can cost a whole piece of map its names. Letter and mark apart: the letter is drawn
        v = "".join(unicodedata.normalize("NFD", c) if "\u0100" <= c <= "\u024f" else c for c in v)
    return v


EASTERN = ("vermont", "virginia", "kentucky", "maryland", "ohio", "pennsylvania", "north carolina")
PLAIN = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u2026": "...", "\u00a0": " ",
                       "\u02bb": "'", "\u02bc": "'", "\u0141": "L", "\u0142": "l"})


VEHICLES = ("car", "motorcycle", "atv", "jeep", "wide")


def seasonal(props):
    """True when any vehicle class has dates other than all year."""
    dates = [props.get(k) for k in VEHICLES]
    return any(d and d != "01/01-12/31" for d in dates)


def season_text(props):
    dates = sorted({d for d in (props.get(k) for k in VEHICLES)
                    if d and d != "01/01-12/31"})
    return ", ".join(d.replace("-", " to ").replace(",", " and ") for d in dates)      # two seasons on one route


def line(coords, tol=2.5, digits=5):
    """Round to about 1 metre and drop points within 2.5 metres of a straight line."""
    pts = []
    for c in coords:
        p = [round(c[0], digits), round(c[1], digits)]
        if not pts or pts[-1] != p:
            pts.append(p)
    if len(pts) < 5:                      # short lines and simple lots stay exact
        return pts
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    if pts[0] == pts[-1]:                 # a closed ring: split it so it cannot collapse
        m = len(pts) // 2
        keep.add(m)
        stack = [(0, m), (m, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        x0, y0 = pts[i][0] * 78990, pts[i][1] * 111132
        dx, dy = pts[j][0] * 78990 - x0, pts[j][1] * 111132 - y0
        n, best, at = dx * dx + dy * dy, tol, None
        for k in range(i + 1, j):
            x, y = pts[k][0] * 78990 - x0, pts[k][1] * 111132 - y0
            t = min(1, max(0, (x * dx + y * dy) / n)) if n else 0      # distance to the piece itself, so a spur is kept
            d = math.hypot(x - t * dx, y - t * dy)
            if d > best:
                best, at = d, k
        if at:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return [pts[k] for k in sorted(keep)]


def rings(poly):
    """Outer edge first; if it would collapse, keep it as it was so a hole never takes its place."""
    if not poly:
        return []
    out = line(poly[0])
    return [out if len(out) > 3 else poly[0]] + [r for r in (line(x) for x in poly[1:]) if len(r) > 3]


def joined(feats):
    """A square with more than 5 MB of roads (27 Dec 2026): pieces of one road that meet end to end, where nothing else does, become one line, and
    the lines are drawn to 4 metres. No road is left out: about a fifth fewer bytes for a phone."""
    out, alike = [], {}
    for f in feats:
        c = f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "LineString" and c[0] != c[-1]:
            alike.setdefault(json.dumps(f["properties"], sort_keys=True), []).append(f)
        else:
            out.append(f)
    ends = {}
    for fs in alike.values():
        for f in fs:
            for q in (f["geometry"]["coordinates"][0], f["geometry"]["coordinates"][-1]):
                ends[tuple(q)] = ends.get(tuple(q), 0) + 1
    for fs in alike.values():
        lines, at = {i: f["geometry"]["coordinates"] for i, f in enumerate(fs)}, {}
        for i, c in lines.items():
            for q in (c[0], c[-1]):
                at.setdefault(tuple(q), []).append(i)
        for q in list(at):
            if len(at[q]) != 2 or at[q][0] == at[q][1] or ends[q] != 2:
                continue
            i, k = at[q]
            a, b = lines[i] if tuple(lines[i][-1]) == q else lines[i][::-1], lines[k] if tuple(lines[k][0]) == q else lines[k][::-1]
            if a[0] == b[-1]:
                continue                      # that would close a ring
            lines[i], far = a + b[1:], tuple(b[-1])
            del lines[k]
            at[far] = [i if x == k else x for x in at[far]]
        out += [{**fs[i], "geometry": {"type": "LineString", "coordinates": c}} for i, c in lines.items()]
    return [{**f, "geometry": {"type": "LineString", "coordinates": line(f["geometry"]["coordinates"], 4)}} if f["geometry"]["type"] == "LineString" else f for f in out]


def acres(g):
    """Of a parcel in one flat list of rings, holes among them: near enough to sort the big from the small."""
    def of(r):
        kx = 111320 * math.cos(math.radians(r[0][1]))
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip([[(p[0] - r[0][0]) * kx, (p[1] - r[0][1]) * 111132] for p in r], [[(p[0] - r[0][0]) * kx, (p[1] - r[0][1]) * 111132] for p in r[1:]]))) / 2 / 4046.86
    return sum(of(r) for r in g["coordinates"]) if g["type"] == "Polygon" else 1e9


def in_a_city():
    """Leaves out what of a property lies inside a city, by the Census Bureau (fetch_cities.py)? The owner, 27 Dec 2026: property lines only in the country."""
    boxes = []
    for f in roads.load("cities") if areas.AREA != "granite" else ():
        rings_of = f["geometry"]["coordinates"]
        xs, ys = zip(*[q[:2] for r in rings_of for q in r])
        boxes.append((min(xs), min(ys), max(xs), max(ys), rings_of))

    if not boxes and set(areas.STATES) & {"VT", "VA", "KY", "MD", "OH", "PA", "NC"} and not os.path.exists(os.path.join(SRC, "cities.geojson")):
        raise SystemExit("no cities.geojson here: run fetch_cities.py first, or the property lines of the cities would be shown")

    def test(r):
        x, y = fetch_lots.middle(r)
        return any(b[0] <= x <= b[2] and b[1] <= y <= b[3] and sum(fetch_lots.inside((x, y), c) for c in b[4]) % 2 for b in boxes)

    def country(g):                      # one record can hold pieces far apart: only those in the country stay
        if not boxes or g["type"] != "Polygon":
            return g
        rings_of, up = g["coordinates"], {}
        for i, r in enumerate(rings_of):                        # a hole (inside an odd number of rings) goes or stays with the piece around it
            around = [k for k, o in enumerate(rings_of) if k != i and len(rings_of) > 1 and fetch_lots.inside(r[0], o)]
            up[i] = min(around, key=lambda k: max(p[0] for p in rings_of[k]) - min(p[0] for p in rings_of[k])) if len(around) % 2 else i
        gone = {i: test(r) for i, r in enumerate(rings_of) if up[i] == i}
        c = [r for i, r in enumerate(rings_of) if not gone.get(up[i])]
        return {"type": "Polygon", "coordinates": c} if c else None
    return country


def nearby(g, name):
    """A long trail record, or a county's far-apart land in one record, keeps only what lies in or beside this area: the next one has the rest."""
    (w, s, e, n), pad = areas.BOX, 0.03
    t, c = g["type"], g["coordinates"]
    if name == "tax_lots" and t == "Polygon" and len(c) > 1:
        c = [r for r in c if min(p[0] for p in r) < e + pad and max(p[0] for p in r) > w - pad and min(p[1] for p in r) < n + pad and max(p[1] for p in r) > s - pad]
        return {"type": t, "coordinates": c} if c else None
    if name != "trails" or "Line" not in t:
        return g
    out, cut = [], False
    for part in ([c] if t == "LineString" else c):
        keep = [w - pad <= p[0] <= e + pad and s - pad <= p[1] <= n + pad for p in part]
        keep = [k or any(keep[max(0, i - 1):i + 2]) for i, k in enumerate(keep)]          # and the point just past the edge
        cut = cut or not all(keep)
        run = []
        for p, k in list(zip(part, keep)) + [(None, False)]:
            if k:
                run.append(p)
            else:
                if len(run) > 1:
                    out.append(run)
                run = []
    if not cut:
        return g
    return {"type": "LineString", "coordinates": out[0]} if len(out) == 1 else {"type": "MultiLineString", "coordinates": out} if out else None


def geom(g, fine=False, moved=False):
    if moved and "Line" in g["type"]:      # moved onto the photo: keep it there, to about 2 feet
        c = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        c = [line(x, 0.6, 6) for x in c]
        return {"type": g["type"], "coordinates": c[0] if g["type"] == "LineString" else c}
    if fine == "far":                     # Vermont and the states around West Virginia: surveyed corners by the hundred, 7 MB a square. To about 10 feet
        return {"type": "Polygon", "coordinates": [r for r in (line(r, 3.0, 5) for r in g["coordinates"]) if len(r) > 3]}
    if fine == "big":                     # a whole state's parcels of 10 acres or more, 200,000 of them: to about 3 feet, or a phone carries megabytes for nothing
        return {"type": "Polygon", "coordinates": [r for r in (line(r, 1.0, 5) for r in g["coordinates"]) if len(r) > 3]}
    if fine:                              # property lines: keep every corner, to about 4 inches
        return {"type": "Polygon", "coordinates": [line(r, 0.3, 6) for r in g["coordinates"]]}
    t, c = g["type"], g["coordinates"]
    if t == "LineString":
        c = line(c)
        return {"type": t, "coordinates": c} if len(c) > 1 else None
    if t == "MultiLineString":
        c = [l for l in (line(x) for x in c) if len(l) > 1]
        return {"type": t, "coordinates": c} if c else None
    if t == "Polygon":
        c = rings(c)
        return {"type": t, "coordinates": c} if c else None
    if t == "MultiPolygon":
        c = [rings(poly) for poly in c]
        c = [p for p in c if p]
        return {"type": t, "coordinates": c} if c else None
    return g


def steps(coords, step=10.0):
    """Points every 10 metres or so along a line, in metres."""
    out = []
    for a, b in zip(coords, coords[1:]):
        ax, ay, bx, by = a[0] * 78990, a[1] * 111132, b[0] * 78990, b[1] * 111132
        n = max(1, int(math.hypot(bx - ax, by - ay) / step))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n + 1)]
    return out


def lines(g):
    return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []


MOTOR_NAME = re.compile(r"(?<!non-)(?<!non )\bmotori[sz]ed\b|\bO ?H ?V\b|\bO ?R ?V\b|\bA ?T ?V\b|\bU ?T ?V\b|\b4x4\b", re.I)

ON_FOOT = re.compile(r"\b(foot|hik\w+|walk\w*|pedestrian|nature|horse|equestrian|bridle|access) (trail|path)\b", re.I)      # "Silver Lake State Park - Foot Trail", which OpenStreetMap calls "ORV Scramble Area Exit"


# A name that says no to motor vehicles: "Unofficial Use Trail (no bikes or motorized)", "Illegal ATV Trail" (Jay Peak)
SHUT_NAME = re.compile(r"\bclosed\b|\bprivate\b|\bno\b(?! name\b)[^.;()]{0,25}\b(motor|ohv|orv|atv|utv)|\bpropos|\babandon|\billegal|\bunauthori[sz]ed|\bprohibited\b|\bnot allowed\b", re.I)


BY_NAME = "The name says motor vehicles use it. No record here says which ones, or when: ask the ranger district or land manager."      # js/map.js knows these lines by these very words: keep the two the same
NOT_CONFIRMED = "Motor trail, not confirmed"      # the same trails in Search: also in build_names.py, clean_names.py and js/map.js (RANK)


def named_motor(feats, given=False):
    """"Maverick Motorized 655" is no hiking trail, though its source (USGS, OpenStreetMap, a state list) has no word on motors and the forest's motor route record lacks it.
    Drawn as a motor trail nobody lists: dashed for a driver, never "listed open". Not in a wilderness.
    given: once more for the names that trail_names.put() took from OpenStreetMap, too. Never a name that OpenStreetMap itself marks closed or private, nor a trail whose state record says no to every machine (nomotor, tools/fetch_trails.py)."""
    shut = {trail_names.clean(n) for f in trail_names.load("osm_names") for n in [f["properties"].get("name") or ""] if trail_names.ASIDE.search(n)}
    for f in feats:
        p = f["properties"]
        if not p.get("motor") and not p.get("nomotor") and not p.get("wilderness") and p.get("source") != "BLM" and any(MOTOR_NAME.search(n) and n not in shut for n in (p.get("name") or "", given and not ON_FOOT.search(p.get("name") or "") and p.get("also") or "")) and not SHUT_NAME.search(f"{p.get('name')} {p.get('also')} {p.get('note')} {p.get('status')}"):
            p["motor"], p["by"] = True, p.get("by") or ("USGS trail records" if p.get("source") == "USGS" else p.get("source") or "Trail records")
            if areas.AREA == "uwharrie" and fetch_mvum.badin_trail(p.get("name")):
                p["park"] = "badin"
                p["closed_on"] = fetch_mvum.BADIN_OFF             # closed on these days: js/ride.js hides it then
            p.setdefault("about", BY_NAME)
    return feats


# Routes for people who cannot walk far: "ATV/Disabled Person Route", "Handicap ATV Trail". The ATV in the name is their aid, not an invitation to ride.
AID_NAME = trail_names.AID
AID_WORDS = {"note": "Motor vehicles only with a permit for disabled persons. Ask the land manager"}
# Title 58, sections 135.49 to 135.53, of the Pennsylvania Code and the Game Commission's own pages (read December 28, 2026). The machines with a "Y" in its records are on these routes only.
GAME_LANDS = {"note": "Motor vehicles, ATVs too, only with the Game Commission\u2019s Disabled Persons Access Permit",
              "about": "A designated route on state game lands for persons with a mobility disability. Holders of the permit may use it from 14 days before the archery season opens until the late muzzleloader and archery season closes, "
                       "and in the spring turkey season. Some of these routes are for ATVs and other mobility devices only, not for cars. Riding an ATV without the permit is unlawful.",
              "url": "https://www.pa.gov/agencies/pgc/huntingandtrapping/licenses-and-permits/permits-for-hunters-with-disabilities"}


def aid_routes(feats):
    """Never a motor trail, whatever the name and the record say: a trail with words on who may ride. The Pennsylvania Game Commission's records in USGS's list say "ATV" for these routes only."""
    for f in feats:
        p = f["properties"]
        game, called = ((p.get("yes") or {}).get("by") or "").startswith("Pennsylvania Game Commission"), AID_NAME.search(p.get("name") or "")
        if not game and not called or p.get("source") == "BLM" or p.get("note") in (GAME_LANDS["note"], AID_WORDS["note"]):      # asked twice of the same line: done
            continue
        pennsylvania = game or "PA" in (areas.STATES or ()) and re.search(r"\bATV\b|^disabled person route$", p.get("name") or "", re.I)      # a square can reach into another state: only the names the Commission uses
        if called or not p.get("name"):
            p["name"] = "Disabled person access route" if pennsylvania else p["name"].replace("\\ ", " / ").replace("\\", " / ")
        for k in ("yes", "motor", "unsure", "use", "by"):
            p.pop(k, None)
        p.update({"motor": False, "nomotor": "all", **(GAME_LANDS if pennsylvania else AID_WORDS)})
    return feats


# Walking paths by their names, whatever a copied record says: BLM's records in USGS's list call the Soda Lake Boardwalk and the Colorado Trail motor trails
WALK_NAME = re.compile(ON_FOOT.pattern + r"|\bboardwalk\b|\binterpretive\b|\bnature (loop|walk)\b|\boverlook trail\b|\bcolorado trail\b|\bcontinental divide\b|\bpacific crest\b|\barizona (national scenic )?trail\b|\bnon-?motori[sz]ed\b", re.I)
RIDE_NAME = re.compile(MOTOR_NAME.pattern + r"|\bmotor ?cycles?\b|\bdirt ?bikes?\b|\b4 ?x ?4\b|\b4wd\b|\bjeep trail\b", re.I)
# Riding areas whose own page says what may ride there: {area: [(west, south, east, north, machines the page names, the page, read on, names of land)]}. A "Yes" in USGS's list is drawn as
# a motor trail inside the box, for these machines only. The page must be read first.
# A name of land behind the date is ground inside the box that the page does not speak for: a line that touches it stays a trail with the note.
RIDE_PAGES = {
    "farmington": [(-108.215, 36.76, -108.085, 36.92, ("motorcycles",), "https://www.blm.gov/visit/glade-run", "December 28, 2026")],      # Glade Run: "marked trails for motorized trail bike and mountain bike riders"
    "valleyoffire": [(-114.56, 36.51, -114.44, 36.61, ("motorcycles", "ATVs", "OHVs over 50 inches wide"), "https://www.blm.gov/visit/logandale-trails", "December 28, 2026", "Valley of Fire State Park")],
}
UNSURE = "Motor use not confirmed: the USGS copy of the record says {}"
OLD_COPY = re.compile(r"^(?!(Minnesota|Michigan|Wisconsin) state trail records).* trail records.*, from USGS$")      # the three states send their present records through USGS (fetch_trails.state_motor)


def road_said(p, name):
    """Engineer Pass Road and "County Road 17" in Colorado's trail list: a road by its name whose record says motor use is no hiking trail in Search."""
    return str(p.get("note") or "").startswith(UNSURE.split(":")[0]) and bool(STREET_NAME.search(name or "") or re.search(r"\b(county|forest) (road|rd) \w+$", name or "", re.I))


def recorded_yes(feats, last=False):
    """A trail that only USGS's copy of its record calls a motor trail ("yes", tools/fetch_trails.py). The copies are old and rough: the same words stand on boardwalks.
    With a riding name, or inside a riding area whose own page says so: a dashed motor trail, with whose record it is and its date, never listed open. A walking path by its
    name, or in a national park: nothing. BLM's present list has the same line: that one decides, nothing. Any other: it stays a trail, and a tap tells of the record.
    Asked twice: before the names that trail_names.put() brings (only riding names count then) and, last, with them."""
    for f in feats:
        p = f["properties"]
        if p.get("motor") and not p.get("unsure") and OLD_COPY.search(p.get("by") or ""):      # sources fetched before "yes" was there: the copy stood in them as if the state's present list had the line
            p["yes"] = {"use": p.pop("use", ""), "note": p.pop("note", ""), "by": p.pop("by"), "yes": "motor vehicles"}
            del p["motor"]
    for f in feats:
        if f["properties"].get("yes") and not any(len(c) > 1 for c in lines(f.get("geometry") or {"type": ""})):
            del f["properties"]["yes"]
    asked = [f for f in feats if f["properties"].get("yes")]
    if not asked:
        return feats
    parks = [ring for f in roads.load("land") if re.search(r"national park(?! service land)|park service", f"{f['properties'].get('kind')} {f['properties'].get('name')}", re.I)
             for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]) for ring in poly[:1]]
    @functools.lru_cache(None)
    def wild():
        rings = [poly for f in roads.load("wilderness") for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])]
        return [(min(q[0] for q in r[0]), min(q[1] for q in r[0]), max(q[0] for q in r[0]), max(q[1] for q in r[0]), r) for r in rings]

    def in_wild(spots):                                 # how many of these points, 10 m apart, lie in a wilderness
        at = [(x / 78990, y / 111132) for x, y in spots]
        return sum(any(w <= x <= e and s <= y <= n and in_ring((x, y), r[0]) and not any(in_ring((x, y), hole) for hole in r[1:]) for w, s, e, n, r in wild()) for x, y in at)

    def named(name):
        return [poly[0] for f in roads.load("land") if f["properties"].get("name") == name for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])]
    @functools.lru_cache(None)
    def blm_land():
        pages = RIDE_PAGES.get(areas.AREA, ())          # only the pieces that reach a page's box: many large ones lie elsewhere
        return [poly for poly in every_blm() if any(min(x for x, y in poly[0]) <= r[2] and max(x for x, y in poly[0]) >= r[0] and min(y for x, y in poly[0]) <= r[3] and max(y for x, y in poly[0]) >= r[1] for r in pages)]
    def every_blm():
        return [poly for f in roads.load("land") if f["properties"].get("kind") == "BLM land" for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])]
    cell, blm = 25.0, set()
    for name in ("trails", "roads_added"):
        for f in roads.load(name):
            if f["properties"].get("source") == "BLM" and f.get("geometry"):
                blm.update((int(x // cell), int(y // cell)) for c in lines(f["geometry"]) for x, y in steps(c))

    for f in asked:
        p, own = f["properties"], f["properties"]["yes"]
        names = f"{p.get('name') or ''} | {p.get('also') or ''}"
        if not last and not RIDE_NAME.search(names):
            continue
        del p["yes"]
        if p.get("motor") or p.get("note") or p.get("wilderness") or p.get("nomotor") or SHUT_NAME.search(names):
            continue
        if WALK_NAME.search(names):
            p["nomotor"] = "all"                        # named_motor() must not take "OHV Overlook Trail" for one either
            continue
        spots = [s for c in lines(f["geometry"]) for s in steps(c)]
        if blm and sum(any((int(x // cell) + i, int(y // cell) + j) in blm for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in spots) > 0.6 * len(spots):
            continue
        if not RIDE_NAME.search(names) and in_wild(spots) >= 5:      # its middle lies outside (p["wilderness"]), a part of it inside: Bear Creek Trail and the Uncompahgre Wilderness
            continue
        line = [q for c in lines(f["geometry"]) for q in c]
        if parks and sum(any(in_ring(q, r) for r in parks) for q in line) > 0.5 * len(line):
            p["nomotor"] = "all"
            continue
        page = next((r for r in RIDE_PAGES.get(areas.AREA, ()) if all(r[0] <= x <= r[2] and r[1] <= y <= r[3] for x, y in line) and not any(in_ring(q, ring) for name in r[7:] for ring in named(name) for q in line)), None)
        if page and (STREET_NAME.search(names.split(" | ")[0]) or not all(any(in_ring(q, poly[0]) and not any(in_ring(q, hole) for hole in poly[1:]) for poly in blm_land()) for q in [(x / 78990, y / 111132) for x, y in spots])):      # every 10 m of it, not only its points
            page = None                                 # BLM's page speaks for BLM's ground, not for the streets and fields of the town beside it
        ridden = [w for w in ("motorcycles", "ATVs", "OHVs over 50 inches wide") if w in own["yes"] and (not page or w in page[4])]
        if RIDE_NAME.search(names) or page and ridden:
            p.update({"motor": True, "by": own["by"], **{k: own[k] for k in ("use", "note") if own.get(k)}})
            if page and not RIDE_NAME.search(names):    # only what both the record and the page name
                p.pop("note", None)
                p["use"] = "UTV trail" if len(ridden) == 3 else "ATV trail" if ridden == ["motorcycles", "ATVs"] else ""
                if own.get("note"):                      # the record says no to the others (fetch_trails.py): its own words
                    p.update({"note": own["note"], "use": own.get("use", "")})
                elif len(ridden) == 1:                  # a blank field is no "no", and a page that names one machine does not say "only"
                    p["note"] = f"{'The page of this riding area' if len(page[4]) == 1 else 'The USGS copy of the record'} names {ridden[0]}. It does not say whether other motor vehicles may ride here"
            p["unsure"] = True                          # drawn dashed, "not confirmed", like a trail known by its name only
            p["about"] = "Drawn as a motor trail because " + (f"the page of this riding area names {' and '.join(ridden)} (read {page[6]})" if page and not RIDE_NAME.search(names) else "its name and its record say so") + ". For information: ask the land manager."
        else:
            p["note"] = UNSURE.format(own["yes"])
    return feats


def in_ring(q, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > q[1]) != (y2 > q[1]) and q[0] < (x2 - x1) * (q[1] - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def unconfirmed(rows, trails, routes):
    """Search rows of motor trails that only their name, or an old copy of a record, calls one: Search says so too. A record counts for a row where it
    lies: a listed "Loop 3" says nothing about another "Loop 3" twenty miles away."""
    guessed, sure = {}, {}
    for f in trails:
        p = f["properties"]
        if p.get("motor"):
            for n in {str(p.get(k) or "").lower() for k in ("name", "also")} - {""}:
                (guessed if p.get("unsure") or p.get("about") == BY_NAME else sure).setdefault(n, []).append(f["geometry"])
    for f in routes:
        for n in {str(f["properties"].get(k) or "").lower() for k in ("name", "id")} - {""}:
            sure.setdefault(n, []).append(f["geometry"])

    def on(row, shapes):
        w, s, e, n = row[2] - 0.0001, row[3] - 0.0001, row[-2] + 0.0001, row[-1] + 0.0001
        return any(w <= x <= e and s <= y <= n for g in shapes for c in lines(g or {"type": ""}) for x, y, *_ in c)
    return [[r[0], NOT_CONFIRMED, *r[2:]] if r[1] == "Motor trail" and on(r, guessed.get(r[0].lower(), ())) and not on(r, sure.get(r[0].lower(), ())) else r for r in rows]


STREET_NAME = re.compile(r"\b(street|st|avenue|ave|boulevard|blvd|drive|dr|lane|ln|court|ct|circle|cir|place|pl|parkway|pkwy|way|terrace|road|rd|highway|hwy|freeway|expressway)\.?( (north|south|east|west|n|s|e|w|ne|nw|se|sw))?$", re.I)

TRAIL_TOO = re.compile(r"\b(parkway|pkwy|circle|cir|way|place|pl|terrace)\.?( (north|south|east|west|n|s|e|w|ne|nw|se|sw))?$", re.I)      # words that end the name of a trail as well

def not_streets(trails, drawn=None):
    """Streets are no trails: USGS lists some among its trails (West Liston Avenue in Logandale), and OpenStreetMap has sidewalks that carry their street's name.
    Left out only with a street's name AND on a road this map draws: at least four fifths of a USGS line within about 25 m of roads, and of an OpenStreetMap path
    within about 40 m of the road of that very name. An old roadbed called "Old Tin Mine Road" stays when no road is drawn there; so does every motor trail,
    and a road that a long trail follows (part: the Cohos Trail on Sophie's Lane)."""
    if drawn is None:
        drawn = roads.roads() + roads.streets() + roads.mains() + roads.on_photo(roads.load("mvum_roads"))
    long = {"pkwy": "parkway", "cir": "circle", "pl": "place"}
    plain = lambda n: " ".join(long.get(w, w) for w in re.findall(r"[a-z0-9]+", (n or "").lower()))
    cell, near, own = 15.0, set(), {}
    doubt = [f for f in trails if f["properties"].get("source") in ("USGS", "OpenStreetMap") and not f["properties"].get("motor") and not f["properties"].get("part") and STREET_NAME.search(f["properties"].get("name") or "")
             and not re.search(r"trail|path|multi[- ]use|walk|bike|bicycle|greenway|hik(e|ing)|horse|bridle|stairs|\bto\b", f["properties"]["name"], re.I)]      # Jackson's "Multi Use Pathway Sagebrush Lane"; "stairs to Carlsbad State Beach - near Maple Ave"
    if not doubt:
        return trails
    names = {plain(f["properties"]["name"]) for f in doubt}
    for f in drawn:
        at = {(int(x // cell), int(y // cell)) for c in lines(f.get("geometry") or {"type": ""}) for x, y in steps(c)}
        near |= at
        for n in {plain(f["properties"].get(k)) for k in ("name", "ref")} & names:
            own.setdefault(n, set()).update(at)
    gone = set()
    for f in doubt:
        usgs = f["properties"]["source"] == "USGS"
        # "Winchester Green Circle" runs on streets and "Provo River Pkwy" is a path beside one: none of those streets has its name
        there, r = (near, 1) if usgs and not TRAIL_TOO.search(f["properties"]["name"]) else (own.get(plain(f["properties"]["name"]), set()), 2)
        at = [(int(x // cell), int(y // cell)) for c in lines(f["geometry"]) for x, y in steps(c)]
        if at and sum(any((i + a, j + b) in there for a in range(-r, r + 1) for b in range(-r, r + 1)) for i, j in at) >= 0.8 * len(at):
            gone.add(id(f))
    if gone:
        print("streets, not trails:", len(gone), sorted({f["properties"]["name"] for f in doubt if id(f) in gone})[:40])
    return [f for f in trails if id(f) not in gone]


def not_motor(trails):
    """Hiking trails only: a trail that is also a motor route on the MVUM is drawn once, as the motor route.

    The trail data lists some motor trails too. Drawn in green over the MVUM line they hid its color.
    """
    def number(v):          # a forest's trail numbers are its own: the same number is the same trail. "Dickey Bell OHV TRBL91" is the MVUM's TR91, "White Sulphur OHV Trail - A 124A" its 124A
        return (re.search(r"\bTR[A-Z]*\d+[A-Z]?$|(?:^|(?<= ))\d{2,}[A-Z]?$", v or "") or [""])[0].replace("TRBL", "TR")
    same, wide = {}, 250.0
    for f in roads.on_photo(roads.load("mvum_trails")):
        if number(f["properties"].get("id")):
            same.setdefault(number(f["properties"]["id"]), []).extend(p for c in lines(f["geometry"]) for p in steps(c))
    cell, near = 30.0, set()
    for name in ("mvum_trails", "mvum_roads"):
        for f in roads.on_photo(roads.load(name)):
            for c in lines(f["geometry"]):
                for x, y in steps(c):
                    near.add((int(x // cell), int(y // cell)))

    def motor(x, y):
        i, j = int(x // cell), int(y // cell)
        return any((i + a, j + b) in near for a in (-1, 0, 1) for b in (-1, 0, 1))

    keep, gone = [], 0
    for f in trails:
        pts = [p for c in lines(f["geometry"]) for p in steps(c)]
        name = f["properties"].get("name") or ""                  # the same trail by its number, where it ran in an older record. Only one its own record calls
        twin = same.get(number(name)) if re.search(r"\bOHV\b", name, re.I) or f["properties"].get("motor") else None      # a motor trail: a neighbor forest may use the number for a path
        if twin and pts and all(any(abs(x - u) < wide and abs(y - v) < wide for u, v in twin) for x, y in pts):
            gone += 1
            continue
        if pts and sum(motor(x, y) for x, y in pts) > 0.8 * len(pts):
            gone += 1
        else:
            keep.append(f)
    print(f"trails: {gone} left out because the MVUM shows the same route as a motor route")
    return keep


def drawn_twice(trails, wide=400.0):
    """BLM's list also holds trails of the national forest next door ("OHV #81 9081" at East Fort Rock), drawn up to 400 m beside the forest's own line. On ground that is not
    BLM's (via, from trail_names.across()) a trail with the number of a motor trail on the forest's MVUM is that trail: drawn once, as the MVUM has it."""
    same = {}
    for f in roads.on_photo(roads.load("mvum_trails")):
        if re.fullmatch(r"\d{4}", str(f["properties"].get("id") or "")):
            same.setdefault(str(f["properties"]["id"]), []).extend(p for c in lines(f["geometry"]) for p in steps(c, 50.0))
    keep = []
    for f in trails:
        p = f["properties"]
        number = re.search(r"\bOHV\b.* (\d{4})$", p.get("name") or "", re.I) if p.get("motor") and p.get("via") == "O" else None
        twin = same.get(number[1]) if number else None
        if not (twin and all(any(math.hypot(x - u, y - v) < wide for u, v in twin) for c in lines(f["geometry"]) for x, y in steps(c, 50.0))):
            keep.append(f)
    if len(trails) > len(keep):
        print(f"trails: {len(trails) - len(keep)} more left out, the MVUM has the same number")
    return keep


def beside_confirmed(trails, routes, wide=15.0, least=100.0):
    """A motor trail that is "not confirmed" (its name or an old record says so) is not drawn beside a confirmed motor route: the stretches within 15 m of one go, the rest stays.
    Confirmed: a motor trail with a record, a trail of the MVUM, a road of the MVUM that lists ATVs (beside a road for street-legal vehicles only, the trail is another way).
    A crossing or a junction, under 100 m, is no shared way, and a gap under 100 m between two shared stretches is no trail of its own. What is left under 100 m goes too."""
    def guess(p):
        return p.get("motor") and (p.get("unsure") or p.get("about") == BY_NAME)
    if not any(guess(f["properties"]) for f in trails):
        return trails
    first = next(c[0] for f in trails if guess(f["properties"]) for c in lines(f["geometry"]))
    east, north, cell, near = math.cos(math.radians(first[1])) * 111320, 111132, 50.0, {}
    for f in [f for f in trails if f["properties"].get("motor") and not guess(f["properties"])] + routes:
        for c in lines(f["geometry"]):
            for a, b in zip(c, c[1:]):
                ax, ay, bx, by = a[0] * east, a[1] * north, b[0] * east, b[1] * north
                n = int(math.hypot(bx - ax, by - ay) / cell) + 1
                for k in {(int((ax + (bx - ax) * i / n) // cell), int((ay + (by - ay) * i / n) // cell)) for i in range(n + 1)}:
                    near.setdefault(k, []).append((ax, ay, bx - ax, by - ay))

    def beside(x, y):
        i, j = int(x // cell), int(y // cell)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for ax, ay, dx, dy in near.get((i + a, j + b), ()):
                    s = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1)))
                    if math.hypot(ax + s * dx - x, ay + s * dy - y) <= wide:
                        return True
        return False

    out, cut, gone = [], 0, 0
    for f in trails:
        if not guess(f["properties"]):
            out.append(f)
            continue
        kept, shared = [], False
        for c in lines(f["geometry"]):
            at, corner, go = [c[0][:2]], [True], [0.0]                       # a point at least every 10 m, which of them are the line's own, how far along
            for a, b in zip(c, c[1:]):
                long = math.hypot((b[0] - a[0]) * east, (b[1] - a[1]) * north)
                n = int(long / 10) + 1
                for i in range(1, n + 1):
                    at.append(b[:2] if i == n else [round(a[0] + (b[0] - a[0]) * i / n, 6), round(a[1] + (b[1] - a[1]) * i / n, 6)])
                    corner.append(i == n)
                    go.append(go[-1] + long / n)
            on = [beside(q[0] * east, q[1] * north) for q in at]
            for want, now, short in ((True, False, 40.0), (False, True, least), (True, False, least)):      # crossings, then gaps, then what is still too short to be shared
                n = 0
                for is_on, some in itertools.groupby(list(on)):
                    size = len(list(some))
                    a, n = n, n + size
                    inside = a > 0 and n < len(on)
                    if is_on == want and size < len(on) and (inside or want) and go[n - 1] - go[a] < short:
                        on[a:n] = [now] * size
            if not any(on):
                kept.append(c)
                continue
            shared, n = True, 0
            for is_on, some in itertools.groupby(on):
                a = n
                n += len(list(some))
                if is_on or go[n - 1] - go[a] < least:
                    continue
                a, z = max(0, a - 1), min(len(at), n + 1)                    # up to the route it leaves or meets
                kept.append([at[i] for i in range(a, z) if corner[i] or i in (a, z - 1)])
        if not shared:
            out.append(f)
        elif kept:
            cut += 1
            out.append({**f, "geometry": {"type": "LineString", "coordinates": kept[0]} if len(kept) == 1 else {"type": "MultiLineString", "coordinates": kept}})
        else:
            gone += 1
    if cut or gone:
        print(f"trails: {gone} not confirmed left out and {cut} cut, a confirmed motor route runs there")
    return out


def within(p, ring):
    n, c = len(ring), False
    for i in range(n - 1):
        (x1, y1), (x2, y2) = ring[i][:2], ring[i + 1][:2]
        if (y1 > p[1]) != (y2 > p[1]) and p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            c = not c
    return c


def separate(features):
    """Some sources list separate areas as if they were holes in the first one. Give each its own shape."""
    out = []
    for f in features:
        g = f.get("geometry")
        if not g or g["type"] != "Polygon":
            out.append(f)
            continue
        polys = [[g["coordinates"][0]]]
        for ring in g["coordinates"][1:]:
            some = ring[::max(1, len(ring) // 25)]
            if sum(within(p, polys[0][0]) for p in some) * 2 > len(some):
                polys[0].append(ring)             # a real hole
            else:
                polys.append([ring])              # an area of its own
        geom_ = g if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}
        out.append({"type": "Feature", "properties": f.get("properties"), "geometry": geom_})
    return out


def parking_and_boats(sites):
    """Join sites_access (fetch_access.py) to the agencies' sites: a place both know is drawn once, the agency's words first.
    OHV parking gets its own badge, and a camp or parking area says how far the nearest motor trail is."""
    def at(f):
        return f["geometry"]["coordinates"]

    def metres(a, b):
        return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111320

    def words(p):
        return set(re.findall(r"[a-z]{4,}", p.get("name", "").lower())) - {
            "boat", "ramp", "launch", "site", "campground", "campsite", "camp", "area", "park", "recreation", "access", "trailhead",
            "parking", "staging", "lake", "creek", "river", "reservoir", "marina", "public", "county", "state", "fishing", "lower", "upper"}

    def one_place(p, q, d):                          # near is not enough: a shared name, or no name at all, or all but the same spot
        a, b = words(p), words(q)
        return d < 60 or bool(a & b) or not a

    out = [{**f, "properties": dict(f["properties"])} for f in sites]
    for f in out:
        p = f["properties"]
        if p.get("icon") == "siteCabin" and re.search(r"cabins", p.get("name", ""), re.I):      # the word is never printed (CLAUDE.md)
            p["name"] = re.sub(r"\s*\bcabins\b", "", p["name"], flags=re.I).strip()
            p["name"] = p["name"].title() if p["name"].split()[0].isupper() else p["name"]
        if p.get("icon") == "siteTrailhead" and (re.search(r"\b(OHV|ATV|UTV|ORV|Motorcycle|Staging)\b", p.get("name", ""), re.I)
                                                 or re.search(r"\((staging area|ohv)", p.get("note", ""))):
            p["icon"] = "siteOhv"
    path = os.path.join(SRC, "sites_access.geojson")
    if os.path.exists(path):
        with open(path) as fh:
            for f in json.load(fh)["features"]:
                p, twin = f["properties"], None
                if p["icon"] == "siteCamp" and re.fullmatch(r"#?\d+[A-Za-z?]?", p.get("name", "")):      # one numbered site of a campground: a bare number says nothing
                    p["name"] = "Campsite " + p["name"].strip("#?")
                same = {"siteOhv": ("siteOhv", "siteTrailhead"), "siteInfo": ("siteBoat", "siteInfo")}.get(p["icon"], (p["icon"],))
                near = {"siteBoat": 250, "siteOhv": 400, "siteInfo": 250}.get(p["icon"], 300)
                for g in sorted(out, key=lambda g: metres(at(f), at(g))):     # the nearest one; two entries of one list are two places
                    if metres(at(f), at(g)) >= near:
                        break
                    if g["properties"].get("icon") in same and (g["properties"].get("note") or "")[:20] != p["note"][:20] \
                            and one_place(p, g["properties"], metres(at(f), at(g))):
                        twin = g["properties"]
                        break
                if not twin:
                    out.append({**f, "properties": dict(p)})
                    continue
                if p["icon"] == "siteOhv":
                    twin["icon"] = "siteOhv"
                for k in ("status", "boat", "on", "season", "toilets", "fee"):
                    if p.get(k) and not twin.get(k):
                        twin[k] = p[k]
                sleds = re.search(r"(Not for|For) snowmobiles[^.]*\. ", p.get("note") or "")
                if sleds and p["icon"] == "siteSno" and "snowmobiles" not in (twin.get("note") or ""):
                    twin["note"] = sleds[0] + (twin.get("note") or "")
    grid = {}
    motor = [f for f in roads.load("mvum_trails")] + [f for f in roads.load("trails") if f["properties"].get("motor")]
    for f in motor:
        g = f.get("geometry") or {}
        for line in [g["coordinates"]] if g.get("type") == "LineString" else g.get("coordinates", []):
            for a, b in zip(line, line[1:]):
                n = max(1, int(metres(a, b) / 60))
                for i in range(n + 1):
                    q = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                    grid.setdefault((int(q[0] * 50), int(q[1] * 50)), []).append(q)
    for f in out:
        p = f["properties"]
        if p.get("icon") not in ("siteCamp", "siteOhv"):
            continue
        x, y = at(f)[:2]
        d = min((metres((x, y), q) for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((int(x * 50) + i, int(y * 50) + j), ())), default=9e9)
        if d < 1609:
            p["motor"] = "right here" if d < 160 else f"about {d / 1000:.1f} km, straight line" if areas.ONTARIO else f"about {d / 1609.34:.1f} mi, straight line"
    out = [f for f in out if not roads.care(f["properties"].get("name"), f["properties"].get("icon"))]
    if areas.ONTARIO:
        import ontario
        out = [f for f in out if ontario.keep("sites", f["properties"])]
    for f in out:
        f["properties"]["name"] = roads.site_name(f["properties"].get("name"), f["properties"].get("icon"))
    return [f for f in out if not roads.lived_in(f["properties"].get("name"))]


def sound(g):
    """The shape without what thinning squashed flat: rings that hold no ground, lines that go nowhere."""
    def ring(r):
        return len(r) >= 4 and abs(sum((a[0] - r[0][0]) * (b[1] - r[0][1]) - (b[0] - r[0][0]) * (a[1] - r[0][1]) for a, b in zip(r, r[1:]))) > 1e-12

    def poly(rings):
        return [rings[0]] + [r for r in rings[1:] if ring(r)] if rings and ring(rings[0]) else None

    def line(c):
        return c if len({tuple(p[:2]) for p in c}) > 1 else None

    one = {"Polygon": poly, "LineString": line}.get((g or {}).get("type", "").replace("Multi", ""))
    if not one:
        return g
    if not g["type"].startswith("Multi"):
        c = one(g["coordinates"])
        return {**g, "coordinates": c} if c else None
    c = [x for x in map(one, g["coordinates"]) if x]
    return {**g, "coordinates": c} if c else None


def in_wilderness(p):
    for f in separate(roads.load("wilderness")) if not hasattr(in_wilderness, "of") else ():
        in_wilderness.of = getattr(in_wilderness, "of", []) + ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"])
    return any(within(p, poly[0]) and not any(within(p, hole) for hole in poly[1:]) for poly in getattr(in_wilderness, "of", []))


def in_parts(g):
    """A parcel in several pieces comes as one list of rings. A ring outside the first is ground of its own, not a hole in it:
    left as it came, the map shades only the first piece and a tap on the others finds nothing."""
    if g["type"] != "Polygon" or len(g["coordinates"]) < 2:
        return g
    size = lambda r: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(((x - r[0][0], y - r[0][1]) for x, y in r), ((x - r[0][0], y - r[0][1]) for x, y in r[1:]))))

    def within(p, r):
        odd = False
        for a, b in zip(r, r[1:]):
            if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]:
                odd = not odd
        return odd
    polys, seen = [], []                              # seen: (ring, how many rings it lies in, its parcel piece), biggest first
    for r in sorted(g["coordinates"], key=size, reverse=True):
        some = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(r, r[1:])]        # middles: corners are often shared
        around = [x for x in seen if 2 * sum(within(q, x[0]) for q in some) > len(some)]
        if len(around) % 2:                           # inside ground: a hole in the innermost of them
            piece = around[-1][2]
            piece.append(r)
        else:                                         # by itself, or an island in a hole
            piece = [r]
            polys.append(piece)
        seen.append((r, len(around), piece))
    return {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys}


def main():
    path, read = os.path.join(ROOT, "layers", "areas.json"), check_built.sums(areas.AREA)
    if not os.path.isdir(OUT) and os.path.exists(path) and any(a["id"] == areas.AREA and a.get("from") for a in json.load(open(path))):
        raise SystemExit(f"layers/{areas.AREA} is only in the storage: put its folder back first, or its cell coverage and trip roads would be lost")
    os.makedirs(OUT, exist_ok=True)
    parks = None
    if os.path.exists(os.path.join(SRC, "idaho_parks.geojson")):
        import idaho_parks
        parks = idaho_parks.Join(SRC, areas.BOX)
        ours = roads.roads() + roads.streets() + roads.mains() + roads.routes()
    state = None
    for name, keep in KEEP.items():
        if name == "roads_added":     # cleaned roads plus named town streets
            src = {"features": roads.roads() + [
                {"type": "Feature", "geometry": f["geometry"], "moved": f.get("moved"),
                 "properties": {"kind": kind, "name": f["properties"].get("name") or f["properties"].get("ref"), "source": "OpenStreetMap"}}
                for kind, group in (("other", roads.streets()), ("main", roads.mains())) for f in group]}
            src["features"] = trail_names.whole(trail_names.across(trail_names.put(utah.park_roads(src["features"]) if areas.UTAH else src["features"])))
        elif name == "tax_lots":      # fitted to the ground in town, see fit_lots.py
            src = {"features": roads.load("tax_lots_fitted") or roads.load("tax_lots")}
        elif name == "trails":
            src = {"features": seasons.put(drawn_twice(trail_names.across(not_streets(recorded_yes(named_motor(trail_names.put(named_motor(recorded_yes(not_motor(aid_routes(roads.on_photo(roads.load(name)))))), trails=True), True), True)), trails=True)), areas.AREA)}
        elif name == "wilderness":
            src = {"features": separate(roads.load(name))}
        elif name in EXTRA:
            if not os.path.exists(os.path.join(SRC, name + ".geojson")):
                if os.path.exists(os.path.join(OUT, name + ".json")):
                    pack_layers.invalidate(OUT, name)
                    os.remove(os.path.join(OUT, name + ".json"))
                continue                  # this area has none (fetch_extra.py left it out)
            src = {"features": roads.load(name) + (roads.load("barriers") if name == "gates" and areas.ONTARIO else [])}      # ontario.py: the ministry's list
        elif name == "sites":                # sites_more: a few added by hand from an agency's own map
            src = {"features": list(roads.load(name))}     # sites_osm: fuel, hospitals, lookouts (fetch_osm_extra.py)
            for more in ("sites_more", "sites_osm", "sites_services"):
                more = os.path.join(SRC, more + ".geojson")
                if os.path.exists(more):
                    with open(more) as fh:
                        src["features"] += json.load(fh)["features"]
            src["features"] = medical.sites(parking_and_boats(src["features"]))      # the red cross only for a hospital, urgent care or an ordinary clinic
            if parks:                         # trailheads and OHV areas only Idaho Parks lists
                src["features"] += idaho_parks.new_points(SRC, src["features"])
            src["features"] = trail_names.places(src["features"])
        else:
            src = {"features": roads.on_photo(roads.load(name))}
        if name == "roads_added":
            for f in src["features"]:
                if trail_names.AID.search(f["properties"].get("name") or "") and f["properties"].get("kind") != "closed":
                    f["properties"].setdefault("note", AID_WORDS["note"])
        if name in ("roads_added", "trails"):
            src["features"] = riding.merge(src["features"], name)
            if name == "trails":
                src["features"] = roads.open_trails(src["features"])
        elif name == "mvum_trails":
            src["features"] = riding.named_mvum(src["features"])
        if name.startswith("mvum"):
            src["features"] = trail_names.numbered(src["features"])
            if state is None:                   # the state's motor trails, before the ones that run on a Forest Service route are left out below
                state = seasons.put(trail_names.put(named_motor(aid_routes(copy.deepcopy(roads.on_photo(roads.load("trails"))))), trails=True), areas.AREA)
            src["features"] = shared_seasons.mark(src["features"], state)
        if parks and name in ("roads_added", "mvum_roads", "mvum_trails", "trails"):
            src["features"] = [{**f, "properties": dict(f.get("properties") or {})} for f in src["features"]]
            say = parks.mvum if name.startswith("mvum") else parks.road if name == "roads_added" else parks.trail
            for f in src["features"]:
                say(f)
            if not name.startswith("mvum"):
                src["features"] += parks.missing(ours, name == "trails", in_wilderness)
        feats, urban = [], name == "tax_lots" and in_a_city()
        for ft in src["features"]:
            if not ft.get("geometry"):
                continue
            if urban and not (left := urban(ft["geometry"])):
                continue
            if urban and str((ft.get("properties") or {}).get("county")).startswith("north carolina") and acres(left) < 20:
                continue                      # so many farms and lots that a square took 9 MB
            ft = {**ft, "geometry": left} if urban else ft
            whole = (ft.get("properties") or {}).get("whole")      # lines that may not be changed: Oregon's hunting units (fetch_extra.py)
            g = nearby(ft["geometry"], name)
            county = str((ft.get("properties") or {}).get("county"))
            g = geom(g, name == "tax_lots" and ("big" if county.startswith(("washington", "utah", "colorado", "maine", "arkansas", "navajo", "nevada d", "nevada h", "nevada l", "nevada p")) else "far" if county.startswith(EASTERN) else True), ft.get("moved")) if g and not whole else g
            g = sound(in_parts(g) if name == "tax_lots" else g) if g and not whole else g
            if not g:
                continue
            p = ft.get("properties") or {}
            if name.startswith("mvum"):          # a blank for a date means not listed
                p = {k: v.strip() if isinstance(v, str) else v for k, v in p.items()}
                if re.fullmatch(r"[\W0]+", p.get("name") or ""):          # "0" (the Enoree OHV Trail) or "." is a blank too
                    p["name"] = None
            if name in ("roads_added", "trails", "mvum_roads", "mvum_trails") and p.get("name"):
                p = {**p, "name": roads.public(p["name"], name == "trails")}
            if name in ("roads_added", "trails"):
                p = {**p, "src": drawn_by(name, p)}
            props = {k: plain(p[k]) for k in keep if p.get(k) not in (None, "")}
            if "Rcreation" in props.get("name", ""):      # BLM's own typing error at Little Sahara; its page has it right
                props["name"] = props["name"].replace("Rcreation", "Recreation")
            if name == "mines" and re.fullmatch(r"(the )?(home|cabins?)", props.get("name", ""), re.I):      # a mine called Cabin must not read as somebody's
                del props["name"]
            if name == "trails" and areas.ARKANSAS and re.match("Wolf Pen Gap", p.get("name") or ""):       # motor trails, all of them: the motor route layer has those in use
                continue
            if areas.NO_HOMES and props.get("name"):      # no name that leads to somebody's home
                import colorado
                if name == "sites" and (colorado.LIVE_IN.search(props["name"]) or areas.AREA in colorado.YOUTH and colorado.YOUTH[areas.AREA].search(props["name"])):
                    continue
                props["name"] = colorado.public_name(colorado.mine_name(props["name"]) if name == "mines" else props["name"])
                if not props["name"]:
                    del props["name"]
            if name not in ("land", "tax_lots", "wilderness"):
                for k in ("name", "also", "part"):              # old names with a slur in them: the place stays, the word goes
                    now = old_names.fair(roads.capitals(props[k]) if props.get(k) else props.get(k), name, old_names.ends(g))
                    if now != props.get(k):
                        props[k] = now or (roads.PLAIN_SITE.get(props.get("icon"), "Public site") if name == "sites" and k == "name" else None)
                        if not props[k]:
                            del props[k]
            if name.startswith("mvum"):
                props["seasonal"] = seasonal(p)
                if props["seasonal"]:
                    props["season"] = season_text(p)
            feats.append({"type": "Feature", "properties": props, "geometry": g})
        if areas.AREAS[areas.AREA].get("beside"):
            feats = not_twice(name, feats, areas.AREAS[areas.AREA]["beside"])
            if name != "hunt_units":              # those are kept or left out whole, never cut
                feats = [{**f, "geometry": g} for f in feats if (g := sound(f["geometry"]))]      # the cut can leave slivers
        if name == "roads_added" and areas.GRIDDED and len(json.dumps(feats, separators=(",", ":"))) > 5e6:
            feats = joined(feats)
        if name == "trails":
            feats = beside_confirmed(feats, roads.on_photo(roads.load("mvum_trails")) + [f for f in roads.on_photo(roads.load("mvum_roads")) if (f["properties"].get("atv") or "").strip()])
            feats = ebikes.put(feats, areas.AREA)
        if name == "roads_added":
            feats = blm_disagree.put(feats)
        path = os.path.join(OUT, name + ".json")
        pack_layers.invalidate(OUT, name)
        with open(path, "w") as f:
            json.dump({"type": "FeatureCollection", "features": feats}, f,
                      separators=(",", ":"))
        print(f"{name}: {len(feats)} features, {os.path.getsize(path) / 1e6:.2f} MB")
    if parks:
        print("Idaho Parks:", parks.count)
    places()
    index = []                              # what the site may load, and where each area is
    path = os.path.join(ROOT, "layers", "areas.json")
    before = {}                             # a copy of the repository may hold only some areas' files: the others keep the entry they have
    if os.path.exists(path):
        with open(path) as f:
            before = {x["id"]: x for x in json.load(f)}
    for a, d in areas.AREAS.items():
        folder = os.path.join(ROOT, "layers", a)
        was = {"was": list(d["was"])} if d.get("was") else {}
        if a != areas.AREA and before.get(a, {}).get("from"):
            index.append({**before[a], **was})         # its files are in the storage (tools/storage.py): what is on this disk may be a part or older
        elif os.path.isdir(folder):
            index.append({"id": a, "name": d["name"], "box": list(d["box"]),
                          "states": list(d.get("shown_as") or d.get("states", ("OR",))),      # the state it is mostly in comes first
                          **({"beside": d["beside"]} if d.get("beside") else {}), **was,
                          **({"country": d["country"], "region": d["regions"][0], "regions": list(d["regions"])} if d.get("country") else {}),
                          **({"open": list(d["open"])} if d.get("open") else {}),      # what "go there" shows, where the middle of the square is sea or a border
                          **(copied() if a == areas.AREA else {k: before[a][k] for k in ("got", "osm") if k in before.get(a, {})}),
                          **{k: before[a][k] for k in ("packed", "packHashes", "namesIndex") if k in before.get(a, {})},
                          "files": sorted(n[:-5] for n in os.listdir(folder) if n.endswith(".json") and not n.endswith(".pack.json"))})
            pack_layers.reconcile(index[-1], pack_layers.LAYERS / a)
        elif a in before:
            index.append({**before[a], **was})         # in another copy of the repository, not on this disk
    with open(f"{path}.{os.getpid()}", "w") as f:       # swapped in whole: another area may be built at the same time
        json.dump(index, f, separators=(",", ":"))
    os.replace(f.name, path)
    check_built.note(areas.AREA, read)


def not_twice(name, feats, other):
    """An area that touches another: leave out what the other area's files already draw, so nothing is drawn
    or shaded twice along the seam. Lines go when most of their length lies on the other area's lines, points
    when the other has one within 30 m, named areas when the other has the same one, and public land is cut
    off where the other area's land ends."""
    def load(n):
        path = os.path.join(ROOT, "layers", other, n + ".json")
        return json.load(open(path))["features"] if os.path.exists(path) else []

    def lines(g):
        return [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"] if g["type"] == "MultiLineString" else []

    def cells(c):
        out = []
        for a, b in zip(c, c[1:]):
            n = max(1, int(max(abs(b[0] - a[0]) * 79000, abs(b[1] - a[1]) * 111000) / 8))
            out += [(round((a[0] + (b[0] - a[0]) * i / n) * 5300), round((a[1] + (b[1] - a[1]) * i / n) * 7400)) for i in range(n + 1)]
        return out                               # a point every 8 m, in squares of about 15 m

    kind = next((f["geometry"]["type"] for f in feats), "")
    if "Line" in kind:
        there = {c for f in load(name) for line in lines(f["geometry"]) for c in cells(line)}   # the same layer only
        keep = []
        for f in feats:
            pts = [c for line in lines(f["geometry"]) for c in cells(line)]
            on = sum(any((a + i, b + j) in there for i in (-1, 0, 1) for j in (-1, 0, 1)) for a, b in pts)
            if on < 0.6 * len(pts):
                keep.append(f)
        return keep
    if kind == "Point":
        there = [f["geometry"]["coordinates"] for f in load(name)]
        return [f for f in feats if not any(abs(f["geometry"]["coordinates"][0] - x) < 0.0004 and
                                            abs(f["geometry"]["coordinates"][1] - y) < 0.0003 for x, y in there)]
    if name != "land":
        if not any(f["properties"] for f in feats):
            return feats                         # nothing to tell them apart by (lakes, lots)
        there = {json.dumps(f["properties"], sort_keys=True) for f in load(name)}
        return [f for f in feats if json.dumps(f["properties"], sort_keys=True) not in there]
    edge = max((p[1] for f in load(name) for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon"
                else f["geometry"]["coordinates"]) for p in poly[0]), default=None)
    if edge is None or edge <= areas.BOX[1]:
        return feats

    def north(ring):                             # the part of a ring north of the edge
        out = []
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if a[1] >= edge:
                out.append(a)
            if (a[1] >= edge) != (b[1] >= edge):
                out.append([round(a[0] + (b[0] - a[0]) * (edge - a[1]) / (b[1] - a[1]), 6), edge])
        return out + out[:1] if len(out) >= 3 else None

    keep = []
    for f in feats:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        cut = [[r for r in (north(ring[:-1]) for ring in poly) if r] for poly in polys if north(poly[0][:-1])]
        if cut:
            keep.append({**f, "geometry": {"type": "MultiPolygon", "coordinates": cut}})
    return keep


def places():
    """The search list: every name on the map with where it is. One row per name and place:
    [name, kind, lon, lat] for a point, [name, kind, west, south, east, north] for a line or area."""
    def flat(g):
        c, t = g["coordinates"], g["type"]
        return ([c] if t == "Point" else c if t in ("LineString", "MultiPoint") else [p for part in c for p in part] if t in
                ("MultiLineString", "Polygon") else [p for poly in c for part in poly for p in part])

    def layer(name):
        if not os.path.exists(os.path.join(OUT, name + ".json")):
            return []
        with open(os.path.join(OUT, name + ".json")) as f:
            return json.load(f)["features"]

    named = []       # (name, kind, box)
    for src, key, kind in (("roads_added", "name", "Road or street"), ("roads_added", "id", "Forest road"), ("roads_added", "also", "Road or street"), ("trails", "also", "Hiking trail"),
                           ("mvum_roads", "id", "Motor route"), ("mvum_trails", "name", "Motor trail"),
                           ("mvum_trails", "id", "Motor trail"), ("trails", "name", "Hiking trail"),
                           ("creeks", "name", "Creek or river"), ("lakes", "name", "Lake"),
                           ("wilderness", "name", "Wilderness"),
                           ("sites", "name", "Campground, trailhead or site"),
                           ("mines", "name", "Old mine or prospect"), ("burns", "name", "Past wildfire"),
                           ("hunt_units", "name", "Hunting unit"), ("hunt_areas", "name", "Hunting area"),
                           ("snow_trails", "name", "Snowmobile trail"), ("springs", "name", "Spring"),
                           ("ski_runs", "name", "Ski run"), ("ski_lifts", "name", "Ski lift")):
        for f in layer(src):
            n = f["properties"].get(key)
            if src == "sites" and f["properties"].get("src") == "CH" and (f["properties"]["icon"] != "siteParking" or n == "Public parking"):
                continue                     # Switzerland's own list of names has the huts, camps and stations already
            if src == "sites" and areas.ONTARIO and n in ("Campsite", "Parking by a trail", "Trailhead", "Boat launch", "Campground", "Fishing access from the shore"):
                continue
            if src == "roads_added" and key == "id" and trail_names.CODE.fullmatch(str(n or "")):
                kind = "BLM route"
            elif src == "roads_added" and key == "id":
                kind = "Forest road"
            if src == "trails" and f["properties"].get("motor"):
                kind = trail_names.KIND["both"] if str(f["properties"].get("about")).startswith("Open to bicycles, motorcycles") else "Motor trail"
            elif src == "trails":
                kind = f["properties"].get("use") if areas.SWITZERLAND else "Hiking trail"      # there the class: a climbing route is no hiking trail
                if road_said(f["properties"], n):
                    kind = "Road or trail"
            if n and not (src == "sites" and n in roads.PLAIN_SITE.values()):
                xs, ys = zip(*[(p[0], p[1]) for p in flat(f["geometry"])])
                what = kind
                if src == "trails" and f["properties"].get("by") in riding.SOURCES:
                    what = "Motor trail" if f["properties"].get("motor") else "Hiking trail"
                named.append((str(n), what, [min(xs), min(ys), max(xs), max(ys)]))
    rows, groups = [], {}
    for n, kind, box in named:
        groups.setdefault((n.lower(), kind), []).append([n, list(box)])

    def near(a, b):
        return a[0] < b[2] + 0.01 and a[2] > b[0] - 0.01 and a[1] < b[3] + 0.01 and a[3] > b[1] - 0.01

    for (_, kind), gs in groups.items():
        # pieces of one road or creek join; two creeks of the same name far apart stay separate
        joined = True
        while joined:
            joined = False
            for a in range(len(gs)):
                for b in range(len(gs) - 1, a, -1):
                    if near(gs[a][1], gs[b][1]):
                        A, B = gs[a][1], gs.pop(b)[1]
                        gs[a][1] = [min(A[0], B[0]), min(A[1], B[1]), max(A[2], B[2]), max(A[3], B[3])]
                        joined = True
        for n, box in gs:
            if kind == "Wilderness" and not near(box, areas.BOX):
                continue                      # a wilderness comes whole: a part of it far away belongs to another area's list
            n = n.title().replace("Atv", "ATV").replace("Ohv", "OHV").replace("'S ", "'s ") if n.isupper() else n
            rows.append([n, kind] + [round(v, 5) for v in box])
    parks, city = {}, set()                   # a park by its own name: "Hollister Hills", "Oceano Dunes"
    for f in layer("land"):
        p = f["properties"]
        name = p.get("name") or ""
        if name.endswith(", an open riding area") or name == "Johnson Valley Shared Use Area":      # "Johnson Valley OHV" is what people type
            name = name.replace(", an open riding area", " OHV riding area")
        elif p.get("kind") == "BLM land" and name.endswith((" National Conservation Area", " National Monument")):      # "Red Rock Canyon"
            pass
        elif p.get("kind") == "Local government land" and name.endswith((" (City of Phoenix)", " (City of Scottsdale)", " (county park)")):      # tools/arizona.py, parks()
            name = name.rsplit(" (", 1)[0]
            city.add(name)
        elif p.get("kind") not in ("State park", "National Park Service land", "National park", "Conservation reserve", "Conservation area or local forest") and not str(p.get("kind")).startswith("Provincial park"):
            name = ""
        if name:
            xs, ys = zip(*[(q[0], q[1]) for q in flat(f["geometry"])])
            b = parks.setdefault(name, [min(xs), min(ys), max(xs), max(ys)])
            parks[name] = [min(b[0], *xs), min(b[1], *ys), max(b[2], *xs), max(b[3], *ys)]
    for n in list(parks):                     # "Sand Mountain (Sand Hollow) OHV riding area": found by its second name too
        two = re.fullmatch(r".+ \((.+)\) OHV riding area", n)
        if two:
            parks.setdefault(two[1] + " OHV riding area", parks[n])
    rows = [r for r in rows if r[0] not in parks or r[1] not in ("Hiking trail", "Motor trail", "Road or street") or not near(r[2:] if len(r) > 4 else r[2:4] * 2, parks[r[0]])]      # a path that a list calls by the park's own name: the park is the row
    rows += [[n, "Park"] + [round(v, 5) for v in b] for n, b in parks.items() if n not in city or max(b[2] - b[0], b[3] - b[1]) > 0.012]      # a city's: about a mile or more
    systems = {}                    # Hatfield-McCoy: one row for each trail system besides its numbered trails, so that "Rockhouse" finds it
    for n, kind, *b in rows:
        m = re.match(r"Hatfield-McCoy (.+?) [\w-]*\d[\w-]*$", n) if kind == "Motor trail" else None
        if m:
            c = systems.setdefault(m[1] + ", Hatfield-McCoy trails", [b[0], b[1], b[-2], b[-1]])
            systems[m[1] + ", Hatfield-McCoy trails"] = [min(c[0], b[0]), min(c[1], b[1]), max(c[2], b[-2]), max(c[3], b[-1])]
    rows += [[n, "Route of several trails", *b] for n, b in systems.items()]
    extra = trail_names.rows(rows)
    extra = [r for r in extra if not roads.hidden(r[0]) or roads.closed_name(r[0])]                    # "Mojo Way (Private)" must not push "Mojo Way" out
    placed = {t["search"] for t in trail_names.known()[0] if t.get("search")}                         # "Behind the Reef (San Rafael Swell)"
    best = {trail_names.plain(n) for r in extra for n in ((r[0], r[0].split(" (")[0]) if r[0] in placed else r[:1])}           # a well-known trail once, not again as "Road or street"
    rows = [r for r in rows if r[1] not in ("Road or street", "Hiking trail", "Motor trail") or trail_names.plain(r[0]) not in best]
    rows += [[n, kind] + [round(v, 5) for v in box] for n, kind, box in extra]
    rows = [r for r in rows if not (r[1] in ("Road or street", "Road or trail", "Hiking trail", "Motor trail", "Motor route") and
                                    roads.hidden(r[0]) and not (r[1] in ("Hiking trail", "Motor trail") and roads.closed_name(r[0])))]      # what the map leaves out, Search does too
    with open(os.path.join(areas.DATA, "places.geojson")) as f:
        for ft in json.load(f)["features"]:
            p, all_c, b = ft["properties"], flat(ft["geometry"]), areas.BOX
            if roads.home(p["name"]) or roads.lived_in(p["name"]):
                continue
            if areas.NO_HOMES:
                import colorado
                if not colorado.public_name(p["name"]):
                    continue
            # a creek's entry holds several spots, its mouth first: take the first that lies in this area
            c = next((q for q in all_c if b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3]), all_c[0])
            if p["kind"] not in ("Lake", "Reservoir") or not any(r[0] == p["name"] and r[1] == "Lake" for r in rows):
                rows.append([p["name"], p["kind"], round(c[0], 5), round(c[1], 5)])
    if areas.NO_HOMES:                       # the names that came straight from OpenStreetMap too
        import colorado
        rows = [r for r in rows if colorado.public_name(r[0]) == r[0]]
    rows = unconfirmed(rows, layer("trails"), layer("mvum_trails"))
    rows = [[now, *r[1:]] for r in rows if (now := old_names.fair(roads.capitals(r[0]), r[1], old_names.corners(r)))]
    rows = [list(r) for r in dict.fromkeys(map(tuple, rows))]              # the USGS file holds some places twice, such as the Mesabi Range
    rows.sort(key=lambda r: r[0].lower())
    path = os.path.join(OUT, "places.json")
    with open(path, "w") as f:
        json.dump(rows, f, separators=(",", ":"))
    print(f"places: {len(rows)} names to search, {os.path.getsize(path) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
