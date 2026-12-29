"""Make the pages about states and places: /places, /oregon, /oregon/<place> and so on.

    python3 tools/build_state_pages.py            write the pages (needs shapely only when squares have to be counted again:
                                                  then run it with ~/.cache/trailcheat/venv/bin/python)
    python3 tools/build_state_pages.py --check    only say whether a page on disk differs from what the tool would write

Run it after map squares or ski maps are added, then tools/make_sitemap.py. The words are in state_pages_text.py, the
counting in place_facts.py (numbers kept in data/place_facts.json, also for squares that live in the storage).
Never edit the pages by hand: the next run writes over them.
"""
import collections
import functools
import html
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_borders
import check_first
import forest_orders
import place_facts
from sources import NATIONAL_ONLY

LATER = {"DC"}          # only corners of squares reach into it
SKI_ONLY = {"IL": "Illinois", "MA": "Massachusetts"}       # ski maps, but no map square yet: named on the front page's list; the state page comes with its first square
from state_pages_text import EDGE, PLACES, STATES

ROOT = place_facts.ROOT
SITE = "https://trailcheat.com"
MONTHS = "January February March April May June July August September October November December".split()
esc = html.escape


def wanted():
    """The squares whose trails and camps are listed by name on a page."""
    return {a for p in PLACES if "box" not in p for a in p["areas"]}


def small():
    """The places counted inside their own box, not over whole squares."""
    return {p["slug"]: (p["areas"], p["box"]) for p in PLACES if "box" in p}


# ---------- numbers ----------

def num(v):
    """A count of miles the way a person would say it: 7, 340, 1,240, 23,900."""
    step = 1 if v < 1000 else 10 if v < 10000 else 100
    return f"{int(round(v / step) * step):,}"


def some(n, one, many=None):
    return f"{n:,} {one if n == 1 else many or one + 's'}"


def total(parts):
    """Add up what the squares hold: numbers, and lists of numbers by name."""
    out = {"forest": {}, "wild": {}, "sites": {}, "plain": {}, "motor_use": {}, "track_kind": {}}
    for part in parts:
        for k, v in part.items():
            if not isinstance(v, dict):
                out[k] = out.get(k, 0) + v
                continue
            for name, x in v.items():
                if k == "wild":
                    name = place_facts.wild_name(name)       # data/place_facts.json can hold an older spelling
                if isinstance(x, list):
                    was = out[k].setdefault(name, [0] * len(x))
                    out[k][name] = [a + b for a, b in zip(was, x)]
                else:
                    out[k][name] = out[k].get(name, 0) + x
    return collections.defaultdict(float, out)


def day(text):
    """'04/11' -> 'April 11'"""
    return re.sub(r"(\d\d)/(\d\d)", lambda m: f"{MONTHS[int(m[1]) - 1]} {int(m[2])}", text)


def dates(seasons):
    """What the Forest Service lists as dates for a trail, from {season: miles}."""
    if len(seasons) > 1:
        return "dates differ from section to section"
    only = next(iter(seasons))
    return "listed " + day(only) if only else "no season listed"


# ---------- ski maps ----------

def inside(shape, x, y):
    polys = shape["coordinates"] if shape["type"] == "MultiPolygon" else [shape["coordinates"]]
    hit = False
    for rings in polys:
        for ring in rings:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    hit = not hit
    return hit


def ski_maps():
    """Every 3D ski map: from the list in js/map.js, with the runs and lifts in its own files."""
    with open(os.path.join(ROOT, "js", "map.js"), encoding="utf-8") as f:
        text = f.read()
    text = text[text.index("var SKI = ["):]
    text = text[:text.index("}];") + 1]
    with open(os.path.join(ROOT, "data", "state_lines.geojson")) as f:
        lines = {x["properties"]["state"]: x["geometry"] for x in json.load(f)["features"]}
    out = []
    for m in re.finditer(r"\{ ?id: '([^']+)', name: ('(?:[^'\\]|\\.)*'|\"[^\"]*\"), state: '(\w\w)'(.*?)box: \[([^\]]+)\]", text, re.S):
        box = [float(v) for v in m[5].split(",")]
        folder = os.path.join(ROOT, "ski", m[1])
        if not os.path.exists(os.path.join(folder, "index.html")):
            raise SystemExit(f"js/map.js names the ski map {m[1]}, but ski/{m[1]} is not here")
        spots = [((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)] + [(x, y) for x in (box[0], box[2]) for y in (box[1], box[3])]
        states = {m[3]} | {s for s, g in lines.items() if any(inside(g, *p) for p in spots)}
        many = {}
        for kind in ("runs", "lifts"):
            with open(os.path.join(folder, "data", kind + ".geojson")) as f:
                got = [x["properties"].get("name") for x in json.load(f)["features"]]
            many[kind] = len({n for n in got if n}) if kind == "runs" else len(got)
        shut = re.search(r"closed: '([^']+)'", m[4])
        out.append({"id": m[1], "name": m[2][1:-1].replace("\\'", "'"), "closed": shut and shut[1], "states": states, "home": m[3], "at": spots[0], **many})
    if len(out) != len(re.findall(r"\bid: '", text)):
        raise SystemExit("a ski map in js/map.js could not be read: look at ski_maps()")
    return sorted(out, key=lambda s: s["name"])


def backcountry_maps():
    """The backcountry maps in js/map.js: never among the ski areas."""
    with open(os.path.join(ROOT, "js", "map.js"), encoding="utf-8") as f:
        text = f.read()
    text = text[text.index("var BACKCOUNTRY = ["):]
    text = text[:text.index("}];") + 1]
    out = [{"id": m[1], "name": m[2], "states": {m[3]}, "at": (float(m[4]), float(m[5])),
            "warn": (re.search(r"warn: '([^']+)'", text[m.end():].split("{ id:")[0]) or [0, "Avalanche terrain. No ski patrol."])[1]}
           for m in re.finditer(r"\{ id: '([^']+)', name: '([^']+)', state: '(\w\w)', at: '[^']+', point: \[([-\d.]+), ([-\d.]+)\]", text)]
    if len(out) != len(re.findall(r"\bid: '", text)):
        raise SystemExit("a backcountry map in js/map.js could not be read: look at backcountry_maps()")
    return sorted(out, key=lambda s: s["name"])


def backcountry_part(maps):
    if not maps:
        return ""
    rows = "\n".join(f'    <a href="/ski/{s["id"]}">{esc(s["name"])} <span>Slope angle in 3D</span></a>' for s in maps)
    return f"""
  <h2>Backcountry</h2>
  <p><strong>{esc(" ".join(sorted({m["warn"] for m in maps})))}</strong> Read the avalanche forecast on the day you go. These maps show how steep the ground is. They know nothing about the snow and do not tell you where to go.</p>
  <p class="region-links">
{rows}
  </p>"""


def front_page(maps):
    """The front page is written by hand, all but its list of ski and backcountry maps."""
    with open(os.path.join(ROOT, "index.html"), encoding="utf-8") as f:
        text = f.read()
    def group(name, rows):
        return f'  <h4>{name}</h4>\n  <p class="start">\n' + "".join(f'    <a class="btn" href="ski/{m["id"]}/">{esc(m["name"])}{" (private: members and guests only)" if m["closed"] else ""}</a>\n' for m in rows) + "  </p>\n"
    rows = "".join(group(s["name"], [m for m in maps if m["home"] == c]) for c, s in sorted({**{c: {"name": n} for c, n in SKI_ONLY.items()}, **STATES}.items(), key=lambda x: x[1]["name"]) if any(m["home"] == c for m in maps))
    lost = [m["id"] for m in maps if m["home"] not in STATES and m["home"] not in SKI_ONLY]
    if lost:
        raise SystemExit("ski maps in a state without a page: " + ", ".join(lost))
    back = ('  <h3 id="backcountry">Backcountry</h3>\n  <p><strong>Avalanche terrain, not ski areas. Do not count on a ski patrol.</strong> Read the avalanche forecast on the day you go. These maps show how steep the ground is. '
            'They know nothing about the snow and do not tell you where to go.</p>\n  <div class="ski-directory">\n  <p class="start">\n'
            + "".join(f'    <a class="btn" href="ski/{m["id"]}/">{esc(m["name"])}, {" and ".join(STATES[c]["name"] for c in sorted(m["states"]))}</a>\n' for m in backcountry_maps()) + "  </p>\n  </div>\n")
    new, n = re.subn(r'(<h3 id="ski">.*?<div class="ski-directory">\n).*?(  </div>\n)(?:  <h3 id="backcountry">.*?  </div>\n)?', lambda m: m[1] + rows + m[2] + back, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("the list of ski maps in index.html was not found")
    return new


def ski_part(maps):
    if not maps:
        return ""
    rows = "\n".join(f'    <a href="/ski/{s["id"]}">{esc(s["name"])} <span>{s["closed"] + " " if s["closed"] else ""}{some(s["runs"], "named run")}, {some(s["lifts"], "lift")}</span></a>' for s in maps)
    return f"""
  <h2>3D ski maps</h2>
  <p>Runs, lifts, food and restrooms on a mountain you can turn. Unofficial, not made or checked by the resort: follow ski patrol, ropes and signs.</p>
  <p class="region-links">
{rows}
  </p>"""


# ---------- parts of a page ----------

def page(path, title, about, crumbs, body):
    """A whole page. crumbs: [(name, path)] from the front page down, the last one is this page."""
    url = f"{SITE}/{path}"
    if len(title) > 68 or len(about) > 175:
        print(f"  long for a search result: /{path} title {len(title)}, description {len(about)}")
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": f"{SITE}/{p}"} for i, (n, p) in enumerate(crumbs)]}
    trail = " ".join(f'<a href="/{p}">{esc(n)}</a>' for n, p in crumbs[:-1]) + f' <span aria-current="page">{esc(crumbs[-1][0])}</span>'
    return f"""<!DOCTYPE html>
<!-- Made by tools/build_state_pages.py. Do not edit: the next run writes over it. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(about)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Trailcheat">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(about)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/icons/icon-512.png">
<meta property="og:image:alt" content="Trailcheat mountain and trail logo">
<meta name="twitter:card" content="summary">
<meta name="theme-color" content="#123c33">
<link rel="icon" href="/icons/icon-192.png" sizes="192x192" type="image/png">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icons/icon-180.png">
<link rel="stylesheet" href="/css/site.css">
<link rel="stylesheet" href="/css/places.css">
<script type="application/ld+json">{json.dumps(data, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
</head>
<body class="site places">
<header class="bar">
  <a class="home" href="/"><img class="wordmark" src="/assets/brand/trailcheat.svg" width="190" height="40" alt="Trailcheat"></a>
  <a class="bar-link" href="/map">Open the map</a>
</header>
<main class="doc">
  <nav class="trail" aria-label="Where this page sits">{trail}</nav>
{body.strip(chr(10))}
</main>
</body>
</html>
"""


USE_WORDS = {"kind not given": "with no kind given", "all vehicles": "for all vehicles", "motorcycle single track": "of motorcycle single track"}
TRACK_WORDS = {"special rules": "under special rules", "class not given": "with no class given"}


def fact_list(t, state=None):
    """The counts at the top. Only what is there gets a line."""
    rows = []

    def row(n, words):
        rows.append(f"    <div><dt>{words}</dt><dd>{n}</dd></div>")
    if t["road"] >= 1:
        row(num(t["road"]) + " mi", "of roads on the Forest Service’s motor vehicle use maps" + (f", {num(t['road_dates'])} mi of them with dates" if t["road_dates"] >= 1 else "")
            + (f"; {num(t['road_street'])} mi are for highway-legal vehicles only" if t["road_street"] >= 0.1 * t["road"] else ""))
    if t["track"] >= 1:
        kinds = [(k, v) for k, v in sorted(t["track_kind"].items(), key=lambda x: -x[1]) if v >= 0.5]
        row(num(t["track"]) + " mi", "of Forest Service motor trails: " + ", ".join(f"{num(v)} mi {TRACK_WORDS.get(k, 'for ' + k)}" for k, v in kinds) + (f". {some(round(t['track_dates']), 'mile carries', 'miles carry')} dates" if t["track_dates"] >= 1 else ""))
    if t["motor"] >= 1:
        use = [(k.lower().replace("atv", "ATV").replace("utv", "UTV") if k else "kind not given", v) for k, v in sorted(t["motor_use"].items(), key=lambda x: -x[1]) if v >= 0.5]
        kinds = "" if [k for k, _ in use] in ([], ["kind not given"]) else ": " + ", ".join(f"{num(v)} mi on {k}s" if k.endswith("trail") else f"{num(v)} mi {USE_WORDS.get(k, k)}" for k, v in use)
        row(num(t["motor"]) + " mi", "of other motor trails, from BLM, state and volunteer records" + kinds)
    if t["hike"] >= 1:
        wild = sum(v[1] for v in t["wild"].values())
        row(num(t["hike"]) + " mi", "of other trails, with no motor use on record" + (f"; {num(wild)} mi of them inside wilderness" if wild >= 1 else ""))
    if t["wild"]:
        row(str(len(t["wild"])), "wilderness" + ("es" if len(t["wild"]) > 1 else "") + ", closed to motor vehicles and bicycles")
    if t["camp"] + t["camp_osm"]:
        row(f"{int(t['camp'] + t['camp_osm']):,}", "campgrounds, camp spots and RV parks" + (f": {int(t['camp']):,} from agency lists, {int(t['camp_osm']):,} from OpenStreetMap volunteers" if t["camp"] and t["camp_osm"] else
                                                                      " from agency lists" if t["camp"] else " from OpenStreetMap volunteers"))
    n = t["sites"].get("siteTrailhead", 0) + t["plain"].get("siteTrailhead", 0)
    ohv = t["sites"].get("siteOhv", 0) + t["plain"].get("siteOhv", 0)
    if n:
        row(f"{n:,}", "trailheads" + (f", and {some(ohv, 'OHV parking or staging area')}" if ohv else ""))
    boat = t["sites"].get("siteBoat", 0) + t["plain"].get("siteBoat", 0)
    if boat:
        row(f"{boat:,}", "boat ramps and launches")
    if t["snow"] >= 1:
        row(num(t["snow"]) + " mi", "of winter trails, mostly for snowmobiles (off until you switch them on)")
    if t["closed"] >= 20:
        row(num(t["closed"]) + " mi", "of roads the agencies list as closed, drawn as closed so you do not mistake them for a way through")
    return '  <dl class="facts">\n' + "\n".join(rows) + "\n  </dl>"


def forest_rows(t):
    """National forests with what the motor route data holds for each, and which of them are holes in it."""
    rows, holes = [], []
    for name, (size, road, track) in sorted(t["forest"].items(), key=lambda x: -(x[1][1] + x[1][2])):
        if size < 25:
            continue
        hole = size > 100 and (road + track) / size < 0.1
        if hole:
            holes.append(name)
        what = (f"almost none in the public data ({num(road + track)} mi for {num(size)} square miles of forest)" if hole and road + track >= 1 else "none in the public data" if hole or road + track < 1 else
                " and ".join([f"{num(road)} mi of roads"] * (road >= 1) + [f"{num(track)} mi of motor trails" if track >= 1 else "no motor trails listed"]))
        rows.append(f"    <li>{esc(name)}<small>{what}</small></li>")
    return rows, holes


# Where the map has lists of closures (js/closures.js, js/forest-orders.js). A state that is not here has none.
LISTS = {"AZ": "the national forests in Arizona", "NM": "the national forests in New Mexico", "OR": "fire and other emergency closures in Oregon’s national forests", "WA": "fire and other emergency closures in Washington’s national forests", "NV": "the Humboldt-Toiyabe National Forest in Nevada",
            "UT": "the national forests in Utah except the Ashley", "WY": "the Bridger-Teton and Caribou-Targhee national forests in western Wyoming",
            "ID": "the national forests of southern Idaho, and Idaho Parks and Recreation’s list for the state"}
# What js/county-closures.js holds. Not a list of the Forest Service's, so a sentence of its own.
PASSES = {"CO": "It also has the winter closures of a few passes in the San Juan Mountains near Silverton and Telluride."}
CLOSURES = {k: v for k, v in LISTS.items() if k in {s for r in forest_orders.SHOW for s in forest_orders.STATES[r]}}


@functools.cache
def shut_states():
    """The states where layers/permits.json names a closed road, trail or place (js/permits.js shows it at the spot)."""
    with open(os.path.join(ROOT, "layers", "permits.json"), encoding="utf-8") as f:
        rows = json.load(f)["hikes"]
    with open(os.path.join(ROOT, "data", "state_lines.geojson")) as f:
        lines = {x["properties"]["state"]: x["geometry"] for x in json.load(f)["features"]}
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        where = {a["id"]: a["states"] for a in json.load(f)}
    out = set()
    for h in rows:
        if h.get("shut") or any(r[0] in ("Closed", "Night") for r in h["rules"]):
            spots = [((h["box"][0] + h["box"][2]) / 2, (h["box"][1] + h["box"][3]) / 2)] + [(m[0], m[1]) for m in h.get("marks", [])] + [(k[1], k[2]) for k in h.get("aka", []) if len(k) > 2]
            out |= {s for s in where[h["area"]] if s in lines and any(inside(lines[s], x, y) for x, y in spots)}
    return out


def names(codes):
    """'Utah', 'Utah and Nevada', 'Utah, Nevada and Idaho'"""
    n = [STATES[c]["name"] for c in codes]
    return ", ".join(n[:-1]) + " and " + n[-1] if len(n) > 1 else n[0]


def closures(states):
    """What the map knows of closures there, from its own files: never a sentence written by hand for one state."""
    has, read = [CLOSURES[s] for s in states if s in CLOSURES], [s for s in states if s in shut_states()]
    say = ([f"The map names the closures in {names(read)} that we have read on official pages, not all there are."] if read else []) + \
        ([f"It has the Forest Service’s list of closure orders for {'; '.join(has)}. These lists do not hold every closure." if read else
          f"The map has the Forest Service’s list of closure orders for {'; '.join(has)}. These lists do not hold every closure."] if has else []) + [PASSES[s] for s in states if s in PASSES and read]
    return "<strong>Most closures, and road conditions, are not shown.</strong> " + " ".join(say) if say else "<strong>Closures and road conditions are not shown.</strong>"


@functools.cache
def hunting(code, layer="hunt"):
    """Has the map a hunting layer in this state? Its own squares say it; a state with none of its own is judged by those it shares."""
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        here = [a for a in json.load(f) if code in a["states"]]
    own = [a for a in here if a["states"] == [code]] or here
    return any(k.startswith(layer) for a in own for k in a["files"])


def hunt_words(states):
    decide = "The regulations decide: " + "; ".join(f"{esc(STATES[s]['hunt'])} in {STATES[s]['name']}" for s in states) + "."
    none = [s for s in states if not hunting(s)]
    if len(none) == len(states):
        return f"<strong>The map has no hunting layer for {names(none)}.</strong> {decide}"
    return f"<strong>Hunting layers are for reference only.</strong> {decide}" + (f" The map has none for {names(none)}." if none else "")


def away(code, index, share):
    """'The Catskills and the rest of the state are not on the map yet.', of what is still true."""
    def on(x, y):
        return any(a["box"][0] <= x < a["box"][2] and a["box"][1] <= y < a["box"][3] for a in index)
    left = [w for w, spots in STATES[code].get("away", []) if (sum(on(*p) for p in spots) * 2 <= len(spots) if spots else share <= 0.975)]
    if not left:
        return ""
    many = len(left) > 1 or re.search(r"(plains|squares|Catskills|Adirondacks)$", left[0])
    text = (", ".join(left[:-1]) + " and " + left[-1] if len(left) > 1 else left[0]) + (" are" if many else " is") + " not on the map yet."
    return text[0].upper() + text[1:]


def once(index, first=""):
    """Two entries can hold the same ground (cimadome for California, jean for Nevada): it counts once, by the one that names this state first."""
    keep = {}
    for a in index:
        k = tuple(a["box"])
        if k not in keep or first and a["states"][0] == first != keep[k]["states"][0]:
            keep[k] = a
    return [a for a in index if keep[tuple(a["box"])] is a]


def honest(code, lots, n):
    """Stops the build when a sentence written by hand says something the files deny."""
    s = STATES[code]
    text = " ".join([s["intro"], s["motor"], *s["gaps"], s["lots"]])
    wrong = [w for w, bad in (("not on the map yet", re.search(r"not on (it|the map)( yet)?\b", text)), ("no hunting layer", re.search(r"no hunting layer", text)),
                              ("hunting units missing", hunting(code, "hunt_units") and re.search(r"(hunting|game|deer) (units|zones) are missing|no (hunting units|deer zones)|hunting units or walk-in", text, re.I)),
                              ("closures", re.search(r"[Cc]losures[^.]{0,30}not shown|no other list of closures", text)), ("One square so far", "One square so far" in text and n != 1),
                              ("no property lines", lots and re.search(r"no property lines|^No |^There are none", s["lots"], re.I))) if bad]
    if wrong:
        raise SystemExit(f"state_pages_text.py, {code}: these words are not true, or belong to the tool: {', '.join(wrong)}")


def warnings(states, t, whitman=True):
    """The warnings the site must always show, in the words that fit these states."""
    li = ["<strong>A line on the map is not permission.</strong> Roads and trails can be gated, private, washed out or closed for the season. A missing route does not mean open or closed.",
          "<strong>Forest Service motor vehicle use maps are the legal authority</strong> on national forest land. On Bureau of Land Management (BLM), state, county or private land, ask that agency or the owner."
          + (' Whitman Ranger District: <a href="tel:+15415234476">541-523-4476</a>.' if "OR" in states and whitman else ""),
          "<strong>Wilderness is closed to motor vehicles and bicycles.</strong>",
          "<strong>Property lines are approximate.</strong> They are not a survey, and where none are drawn the land can still be private. Respect posted signs.",
          "<strong>Tribal land is not public land.</strong> Get the tribe’s permission first.",
          hunt_words(states),
          "<strong>Old mines are dangerous.</strong> Stay out of shafts, tunnels and old buildings.",
          closures(states) + " Check before you leave, tell someone your plan, and expect no cell signal. The maps can be wrong or out of date: you use them at your own risk."]
    return '  <div class="callout">\n    <strong>Please read before you go</strong>\n    <ul>\n' + "\n".join(f"      <li>{x}</li>" for x in li) + '\n    </ul>\n    <a href="/#map-notes">All map notes</a>\n  </div>'


def sources(states, squares):
    """squares: those the page counts. One can hold the edge of a state that has no page of its own (Ohio, Maryland): its records are named too."""
    own = [c for s in states for c in STATES[s]["credits"]] + [c for s in sorted({s for a in squares for s in a["states"]} & set(EDGE)) for c in EDGE[s]]
    common = ["US Forest Service (motor vehicle use maps, trails, recreation sites, snow trails)", "US Geological Survey (topo maps, trails, place names, mines, waters)", "Bureau of Land Management",
              "Wilderness Connect at the University of Montana (wilderness)", "USDA NAIP imagery", "US Census Bureau (state lines)"]
    links = ", ".join(f'<a href="/sources#{STATES[s]["slug"]}">{esc(STATES[s]["name"])}</a>' for s in states)
    return ('  <details class="fold sources">\n    <summary>Sources and how this page counts</summary>\n'
            "    <p>The numbers are counted from the map’s own files. Miles are miles of line as drawn: where two agencies draw the same trail side by side, both count, and lines are slightly simplified. "
            "Counts change when the map is updated. They say what the public records hold, not what is on the ground today.</p>\n"
            f"    <p>Sources: {esc('; '.join(common + own))}; © OpenStreetMap contributors, whose data is available under the Open Database License "
            '(<a href="https://www.openstreetmap.org/copyright" rel="noopener">openstreetmap.org/copyright</a>). Each source keeps its own terms. This site is a volunteer public service and is not connected with any of those agencies.</p>\n'
            f'    <p>All sources, with links, licenses and dates: <a href="/sources">the whole map</a>, {links}</p>\n'
            '    <p><a href="/#map-notes">Notes on the whole map</a></p>\n  </details>')


# ---------- the pages ----------

def state_page(code, index, facts, maps):
    s = STATES[code]
    ground = once(index, code)
    squares = [a for a in ground if code in a["states"] and a["id"] in facts and code in facts[a["id"]]["st"]]
    t = total(f["st"][code] for k, f in facts.items() if k in {a["id"] for a in ground} and code in f.get("st", {}))
    share = t["sq_mi"] / facts["states"][code]
    covers = "practically all of the state" if share > 0.975 else f"about {max(1, round(share * 100)) if share < 0.05 else round(share * 20) * 5} percent of the state"
    lots = sum(1 for a in squares if "tax_lots" in a["files"] and facts[a["id"]]["st"][code].get("lots"))
    cell = sum(1 for a in squares if "cell" in a["files"])
    ski = [m for m in maps if code in m["states"]]
    places = [p for p in PLACES if p["state"] == code]
    rows, holes = forest_rows(t)
    n = len(squares)
    honest(code, lots, n)
    gaps = [f"<strong>Motor routes.</strong> {g}" if i == 0 else g for i, g in enumerate(s["gaps"])]
    gaps.append(f"<strong>Property lines</strong> are on {lots} of the {n} map squares. {s['lots']}" if lots else f"<strong>There are no property lines.</strong> {s['lots']}")
    gaps.append(f"<strong>Cell coverage</strong>, as the carriers report it to the FCC, is on {'all' if cell == n else cell} {'' if cell == n else 'of the '}{n} map squares. Expect less in the canyons." if cell else
                "<strong>Cell coverage</strong> is not on the map for this state yet.")
    wild = sorted(t["wild"].items(), key=lambda x: (-x[1][1], x[0]))
    wild_rows = "\n".join(f"    <li>{esc(k)}<small>{num(v[1]) + ' mi of trail drawn inside' if v[1] >= 1 else 'less than a mile of trail drawn inside' if v[1] > 0 else 'no trail drawn inside'}</small></li>" for k, v in wild)

    def square(a):
        f = facts[a["id"]]["st"][code]
        bits = [f"{num(f['road'] + f['track'] + f['motor'])} mi motor routes"] * (f["road"] + f["track"] + f["motor"] >= 1) + [f"{num(f['hike'])} mi other trails"] * (f["hike"] >= 1)
        return f'      <a href="/map#go={a["id"]}"><b>{esc(a["name"])}</b> <span>{", ".join(bits) or "roads and land only"}</span></a>'
    near = "\n".join(f'    <a href="/{s["slug"]}/{p["slug"]}">{esc(p["name"])}</a>' for p in places)
    others = " ".join(f'<a class="btn" href="/map#go={p["areas"][0]}">{esc(p["name"])}</a>' for p in places if p["areas"][0] != s["go"])
    listed = f"""  <h2>Places in {s['name']}</h2>
  <p>Trails by name with their dates, campgrounds and what to know first:</p>
  <p class="region-links">
{near}
  </p>

""" if places else ""              # a new state may have no pages of its own places yet
    forests = f"""  <h2>Motor routes by national forest</h2>
  <p>Miles on the Forest Service’s motor vehicle use maps, as the public data holds them. “Almost none” means the public data is thin there. It is not a sign that a forest is open or closed.</p>
  <ul class="lines">
{chr(10).join(rows)}
  </ul>

""" if rows else ""        # Maine and New York have no national forest on the map
    body = f"""
  <h1>{s['name']} trail map</h1>
  <p>{re.sub(" +", " ", s['intro'].replace("{away}", away(code, index, share))).strip()} The map covers {covers}, free, with no account and no ads.</p>
  <p class="start"><a class="btn" href="/map#go={s['go']}">Open the map at {esc(s['at'])}</a></p>

  <h2>What the map shows in {s['name']}</h2>
{fact_list(t)}
  <p>{s['motor']}</p>

{check_first.section(check_first.STATE[code], esc)}

{listed}{forests}  <h2>What is missing in {s['name']}</h2>
  <ul>
{chr(10).join('    <li>' + g + '</li>' for g in gaps)}
  </ul>
"""
    if wild:
        body += f"""
  <details class="fold">
    <summary>{some(len(wild), 'wilderness', 'wildernesses')} on the {s['name']} map</summary>
    <ul class="lines">
{wild_rows}
    </ul>
  </details>
"""
    body += f"""
  <details class="fold">
    <summary>{f'All {n} map squares' if n > 1 else 'The one map square'} with land in {s['name']}</summary>
    <p>The map loads one square at a time, each about 40 miles across. Miles count only the {s['name']} side of a square on the state line, and the totals above also hold the few miles that reach in from squares of the states next door.</p>
    <p class="region-links">
{chr(10).join(square(a) for a in sorted(squares, key=lambda a: re.sub('^The ', '', a['name'])))}
    </p>
  </details>
{ski_part(ski)}{backcountry_part([m for m in backcountry_maps() if code in m["states"]])}

{warnings([code], t)}

{sources([code], squares)}
"""
    about = f"Free {s['name']} trail map: {num(t['road'] + t['track'] + t['motor'])} miles of motor routes, {num(t['hike'])} miles of other trails, campgrounds, public land and wilderness. See what is missing, too."
    return s["slug"], page(s["slug"], f"{s['name']} Trail Map: OHV Routes and Hiking | Trailcheat", about, [("Home", ""), ("Places", "places"), (s["name"], s["slug"])], body), t, holes, ski


def same(name):
    """Two spellings of one trail, such as 'Wilhite' and 'Wilhite Trail 3957', give one key."""
    return re.sub(r"\b(trail|loop|nst|nrt|national|recreation|scenic|the|\d+[a-z]?)\b|[^a-z]", " ", name.lower()).split().__str__()


def merge(facts, areas, kind):
    out = {}
    for a in areas:
        for name, v in facts[a]["more"][kind].items():
            if name not in out:
                out[name] = json.loads(json.dumps(v))
            else:
                out[name][0] += v[0]
                for x, y in zip(out[name][1:], v[1:]):
                    if isinstance(x, dict):
                        for d, m in y.items():
                            x[d] = x.get(d, 0) + m
    return sorted(out.items(), key=lambda x: (-x[1][0], x[0]))


def miles(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 69.09


def short(season):
    """A season of a few days is a slip in the record, or the leftover of a longer one: not worth a line."""
    m = re.fullmatch(r"(\d\d)/(\d\d) to (\d\d)/(\d\d)", season)
    return bool(m) and 0 <= (int(m[3]) - int(m[1])) * 30 + int(m[4]) - int(m[2]) < 14


def neat(name):
    """Short forms the agencies use, written out for a reader."""
    for a, b in ((r"\bCdnst( CDNST)?\b", "Continental Divide Trail"), (r"\bNst\b", "National Scenic Trail"), (r"\bNrt\b", "National Recreation Trail"), (r"\bAtv\b", "ATV"), (r" \((mt|id|or|wa|wy|ut|ca|co|nv)\)$", "")):
        name = re.sub(a, b, name)
    return name


def number_only(name):
    name = neat(name)
    return "Trail " + name if re.match(r"^[\d.]+[A-Z]?\d*$|^\d+[A-Z]\d+$", name) else name


def place_page(p, index, facts, maps, towns):
    s, areas = STATES[p["state"]], p["areas"]
    boxes = {a["id"]: a for a in index}
    if "box" in p:
        facts = facts["@" + p["slug"]]["in"]
    t = total(v for a in areas for v in facts[a]["st"].values())
    size = total([{"sq_mi": sum(v.get("sq_mi", 0) for v in facts[a]["st"].values())} for a in areas])["sq_mi"]
    states = [p["state"]] + sorted({c for a in areas for c, v in facts[a]["st"].items() if c != p["state"] and c in STATES and v.get("sq_mi", 0) > 0.03 * size})
    path = f"{s['slug']}/{p['slug']}"
    main = areas[0]
    spot = f"at={p['at'][0]:.4f},{p['at'][1]:.4f}" if "at" in p else "go=" + main
    buttons = f'<a class="btn" href="/map#{spot}">Open the map here</a>'
    more_buttons = "".join(f'\n    <a href="/map#go={a}">{esc(boxes[a]["name"])} <span>Open the map</span></a>' for a in areas) if len(areas) > 1 or "at" in p else ""

    # motor trails: Forest Service first, then BLM and state records
    lines = []
    for key, (mi, seasons) in merge(facts, areas, "track"):
        name, kind = key.split("|")
        lines.append((mi, f"{esc(number_only(name))}<small>{num(max(mi, 1))} mi, {esc(kind)}, {dates(seasons)}. Forest Service</small>"))
    for key, (mi,) in merge(facts, areas, "motor"):
        name, use, note = key.split("|", 2)
        limit = re.sub(r"^BLM: ", "", note or "")
        limit = "kinds of vehicle not listed" if "kinds not" in limit else limit[:1].lower() + limit[1:] if limit else ""
        what = ", ".join(x for x in ((use or "motor trail").replace("Motorcycle", "motorcycle"), limit) if x)
        lines.append((mi, f"{esc(number_only(name))}<small>{num(max(mi, 1))} mi, {esc(what)}. BLM or state record</small>"))
    lines = [x for x in sorted(lines, key=lambda x: -x[0]) if x[0] >= 1][:12]
    motor = ""
    if lines:
        motor = f"""
  <h2>Longer motor trails here</h2>
  <p>{"Tap a line on the map for what its record says." if 'alert' in p and not merge(facts, areas, "track") else "Class and dates as the agency lists them. Tap the line on the map for the dates of your own vehicle: they can differ."}{' ' + p['alert'] if 'alert' in p else ''}</p>
  <ul class="lines">
{chr(10).join('    <li>' + x + '</li>' for _, x in lines)}
  </ul>"""
    roads = [(k.split("|"), v) for k, v in merge(facts, areas, "road") if v[0] >= 3 and not any(short(d) for d in v[1]) and not re.fullmatch(r"[\d.A-Z-]+|RIF|Spur .*", k.split("|")[1])][:6]
    if roads and len(lines) < 9:
        motor += f"""
  <h2>Forest roads that carry dates</h2>
  <ul class="lines">
{chr(10).join(f'    <li>{esc(name)} ({esc(no)})<small>{num(v[0])} mi, {dates(v[1])}</small></li>' for (no, name), v in roads)}
  </ul>"""

    # other trails, one line for each name
    numbers = {n for x in areas for k in facts[x]["more"]["track"] for n in re.findall(r"\d{2,}[A-Z]?\d*", k.split("|")[0])}
    seen, hikes = set(), []
    for name, (mi,) in merge(facts, areas, "hike"):
        name = neat(name)
        k = same(name)
        if mi >= 2 and re.search("[A-Za-z]{3}", name) and k not in seen and len(name) < 60 and not numbers & set(re.findall(r"\d{2,}[A-Z]?\d*", name)):
            seen.add(k)
            hikes.append(f"    <li>{esc(name)}<small>{num(mi)} mi drawn here</small></li>")
    hike = f"""
  <h2>Longer trails with no motor use on record</h2>
  <p>{p.get("hike_note", "That does not say who may use them: some are for walking only, and bicycles may not go into wilderness.")} Only the part inside the counted area is given.</p>
  <ul class="lines">
{chr(10).join(hikes[:10])}
  </ul>""" if len(hikes) >= 3 else ""
    wild = sorted(((k, v) for k, v in t["wild"].items() if v[0] >= 2), key=lambda x: (-x[1][1], x[0]))
    if wild:
        hike += f"""
  <h2>Wilderness on this map</h2>
  <ul class="lines">
{chr(10).join(f"    <li>{esc(k)}<small>{num(v[1]) + ' mi of trail drawn inside' if v[1] >= 1 else 'less than a mile of trail drawn inside' if v[1] > 0 else 'no trail drawn inside'}</small></li>" for k, v in wild)}
  </ul>"""

    camps = sorted({n: v for a in areas for n, v in facts[a]["more"]["camp"].items()}.items())
    ohv = sorted({n.lower(): n for a in areas for n in map(neat, facts[a]["more"]["ohv"])}.values())
    stay = ""
    if ohv:
        stay += f"\n  <p><strong>OHV parking and staging:</strong> {esc(', '.join(re.sub(r'(?<=[-/( ])(?!of |the |and |on |at |in )[a-z]', lambda m: m[0].upper(), x) for x in ohv[:16]))}{f', and {len(ohv) - 16} more on the map' if len(ohv) > 16 else ''}.</p>"
    if camps:
        shown = sorted(camps, key=lambda c: (-c[1][1], c[0]))[:16]
        stay += f"\n  <p><strong>Campgrounds from agency lists:</strong> {esc(', '.join(sorted(neat(n) for n, _ in shown)))}{f', and {int(t['camp']) - len(shown)} more on the map' if t['camp'] > len(shown) else ''}. Tap one for fees, water and toilets where the agency gives them. Seasons change, so check before you count on one.</p>"
    if stay:
        stay = "\n  <h2>Parking and camping</h2>" + stay

    fuel = [f for a in areas for f in facts[a]["more"]["fuel"]]
    named = {}
    for a in areas:
        for x in towns.get(a, []):
            named.setdefault(x[0], x[2:4] if isinstance(x[1], str) else x[1:3])
    rows = []
    for town in p["towns"]:
        if town not in named:
            raise SystemExit(f"{path}: {town} is not a town in layers/towns.json for {', '.join(areas)}")
        n = sum(1 for f in fuel if miles(f, named[town]) < 3)
        rows.append(f"    <li>{esc(town.replace('Saint ', 'St. '))}<small>{some(n, 'fuel station') + ' on the map within 3 miles' if n else 'no fuel station on the map within 3 miles'}</small></li>")

    forests, holes = forest_rows(t)
    gaps = []
    if holes:
        gaps.append(f"<strong>Few or no motor routes for the {esc(' and the '.join(holes))}.</strong> The public data has almost none for a forest that size, so many are probably missing. That does not mean open or closed: get the forest’s own motor vehicle use map.")
    if not t["track"] and not t["motor"]:
        gaps.append("<strong>No motor trails are listed here.</strong> The records the map uses name none, which is not proof that there are none.")
    if t["other"] >= 200 or not (t["road"] + t["track"] + t["motor"]):
        gaps.append(f"<strong>{num(t['other'])} miles of other roads and streets</strong> have no record of who may drive them. They are drawn plain, and a tap says that the status is unknown.")
    lots = {c: any(facts[a]["st"].get(c, {}).get("lots") for a in areas) for c in states}
    for c in states:
        gaps.append(f"<strong>Property lines{' in ' + STATES[c]['name'] if len(states) > 1 else ''}:</strong> " + (f"drawn here, faintly and only when you zoom in, where a county’s parcels may be used. A blank is not public land. {STATES[c]['lots']}" if lots[c] else f"none here, or next to none. {STATES[c]['lots']}"))
    if not all("cell" in boxes[a]["files"] for a in areas):
        gaps.append("<strong>Cell coverage</strong> is not on the map here yet.")
    ski = [m for m in maps if any(b[0] <= m["at"][0] < b[2] and b[1] <= m["at"][1] < b[3] for b in (boxes[a]["box"] for a in areas)) and (not (b := p.get("box")) or b[0] <= m["at"][0] < b[2] and b[1] <= m["at"][1] < b[3])]
    siblings = [q for q in PLACES if q["state"] == p["state"] and q is not p]
    pdf = f'\n  <p>{p["zoom"]} <a href="/downloads#{p["pdf"]}">Download the PDFs</a></p>' if p.get("pdf") else ""
    many = f"a box about {num(miles((p['box'][0], p['box'][1]), (p['box'][2], p['box'][1])))} by {num(miles(p['box'][:2], (p['box'][0], p['box'][3])))} miles around the place" if "box" in p else "one map square" if len(areas) == 1 else f"{len(areas)} map squares"
    if "official" in p:
        pdf += '\n  <p class="region-links">' + "".join(f'\n    <a href="{u}" rel="noopener">{esc(n)} <span>Official page</span></a>' for n, u in p["official"]) + "\n  </p>"
    body = f"""
  <h1>{esc(p['name'])}{'' if p['name'].endswith('Trail') else ' trail'} map</h1>
  <p>{p['intro']}</p>
  <p class="start">{buttons}</p>

  <h2>What to know first</h2>
  <p>{p['know']}</p>{pdf}

{check_first.section(check_first.PLACE[p['slug']], esc, (s['name'], s['slug']))}

  <h2>What the map shows here</h2>
  <p class="small">Counted over {many}, about {num(size)} square miles{' in ' + ' and '.join(STATES[c]['name'] for c in states) if len(states) > 1 else ''}.</p>
{fact_list(t)}
{motor}
{hike}
{stay}

  <h2>Towns</h2>
  <p>Fuel stations come from OpenStreetMap. Call ahead: small-town pumps close early or for good.</p>
  <ul class="lines">
{chr(10).join(rows)}
  </ul>

  <h2>What is missing here</h2>
  <ul>
{chr(10).join('    <li>' + g + '</li>' for g in gaps)}
  </ul>
{ski_part(ski)}
"""
    if more_buttons:
        body += f"""
  <h2>Open a whole map square</h2>
  <p class="region-links">{more_buttons}
  </p>
"""
    body += f"""
  <h2>More of {s['name']}</h2>
  <p class="region-links">
    <a href="/{s['slug']}">{s['name']} <span>The whole state</span></a>
{chr(10).join(f'    <a href="/{s["slug"]}/{q["slug"]}">{esc(q["name"])}</a>' for q in siblings)}
  </p>

{warnings(states, t, p['slug'] == 'eagle-cap-wilderness')}

{sources(states, [boxes[a] for a in areas])}
"""
    bits = [f"{num(t['road'] + t['track'] + t['motor'])} miles of motor routes"] * (t["road"] + t["track"] + t["motor"] >= 1) + [f"{num(t['hike'])} miles of other trails"]
    about = f"Free map of {p['name']}, {s['name']}: {' and '.join(bits)}, campgrounds, fuel and what is missing."
    kind = "Map" if p["name"].endswith("Trail") else "Trail Map"
    title = next((x for x in (f"{p['name']} {kind}, {s['name']} | Trailcheat", f"{p['name']} {kind} | Trailcheat") if len(x) <= 66), f"{p['name']} | Trailcheat")
    return path, page(path, title, about, [("Home", ""), ("Places", "places"), (s["name"], s["slug"]), (p["name"], path)], body), t


def switzerland_page(index):
    """The first country outside the United States. No miles are counted: the counting tool knows American records only."""
    squares = sorted((a for a in index if a.get("country") == "Switzerland"), key=lambda a: a["name"])
    rows = "\n".join(f'    <a href="/map#go={a["id"]}">{esc(a["name"])} <span>{esc(", ".join(a.get("regions", [])))}</span></a>' for a in squares)
    body = f"""
  <h1>Switzerland trail map</h1>
  <p><strong>New, December 2026.</strong> The whole country and Liechtenstein, free, with no account and no ads. It is the first country on this map outside the United States, and parts are still missing. They are listed below.</p>
  <p class="start"><a class="btn" href="/map#go=zermatt">Open the map at Zermatt</a> <a class="btn" href="/map#go=interlaken">Interlaken and Grindelwald</a></p>

  <h2>What the map shows in Switzerland</h2>
  <ul>
    <li><strong>Hiking trails in the classes of the signs:</strong> yellow hiking trails, white-red-white mountain trails, white-blue-white alpine trails, and via ferratas.</li>
    <li><strong>Other paths, roads and tracks,</strong> with the roads that are closed to vehicles. Inside towns only signed trails are drawn.</li>
    <li><strong>Huts, campgrounds, lift stations and parking,</strong> lifts, streams, lakes, summits and passes.</li>
    <li><strong>Federal wildlife reserves and parks.</strong></li>
    <li><strong>The federal topo map and photo,</strong> the 3D view, search, and trip planning on foot, by bicycle and by car, in kilometers and meters.</li>
  </ul>

  <h2>What is missing in Switzerland</h2>
  <ul>
    <li><strong>Closures.</strong> Closed or rerouted trails, passes shut for the winter and road works are not shown. A pass that opens in summer can look like any other road.</li>
    <li><strong>Cantonal and local reserves and wildlife quiet zones.</strong> Many are closed in winter away from marked routes. A blank on the map does not mean you may go there.</li>
    <li><strong>Ski runs, ski routes and avalanche information.</strong> Only the lifts are drawn, and many stand still between seasons.</li>
    <li><strong>Saving map pictures for offline.</strong> Swiss topo and photo pictures cannot be saved on your device yet.</li>
    <li><strong>Property lines, hunting, fires, snow depth, radar and cell coverage.</strong> These layers cover the United States only.</li>
    <li><strong>Opening times, fees and timetables</strong> of huts, lifts and trains.</li>
  </ul>

  <h2 id="check">Check before you go</h2>
  <p>This page does not follow closures or the weather. Use the official pages on the day you go.</p>
  <p class="region-links">
    <a href="https://www.meteoswiss.admin.ch/" rel="noopener">MeteoSwiss <span>Weather and warnings</span></a>
    <a href="https://www.slf.ch/en/avalanche-bulletin-and-snow-situation/" rel="noopener">SLF <span>Avalanche bulletin</span></a>
  </p>

  <h2>All {len(squares)} map squares</h2>
  <p>The map loads one square at a time.</p>
  <p class="region-links">
{rows}
  </p>

  <h2>Please read before you go</h2>
  <ul>
    <li><strong>A line on the map is not permission,</strong> and it does not say a trail is open or safe today. Signs on the ground decide.</li>
    <li><strong>White-red-white trails can be steep, narrow and exposed.</strong> White-blue-white trails can cross snow, glaciers, scree and rock: they are for experienced mountaineers with the right gear.</li>
    <li><strong>Tell someone your plan,</strong> and do not count on a phone signal.</li>
  </ul>
  <p>Sources: © swisstopo; Federal Office for the Environment (FOEN); © OpenStreetMap contributors (trip planner). <a href="/sources#switzerland">Terms and dates</a></p>
"""
    return "switzerland", page("switzerland", "Switzerland Trail Map: Hiking Trails by Class | Trailcheat",
                               "New: a free trail map of Switzerland. Hiking, mountain and alpine trails by their signs, huts, lifts and roads, and what is still missing.",
                               [("Home", ""), ("Places", "places"), ("Switzerland", "switzerland")], body)


def ontario_page(index):
    """Ontario, Canada. No miles are counted: the counting tool knows American records only. The rules were read on the pages linked here on December 27 and 28, 2026."""
    squares = sorted((a for a in index if "ON" in a["states"]), key=lambda a: a["name"])
    rows = "\n".join(f'    <a href="/map#go={a["id"]}">{esc(a["name"])}</a>' for a in squares)
    body = f"""
  <h1>Ontario trail map</h1>
  <p><strong>New, December 2026.</strong> Niagara, Hamilton, Toronto, Kingston and Ottawa to Algonquin, Collingwood, the Bruce Peninsula, Killarney, Temagami, Sudbury, Sault Ste. Marie, Lake Superior with Pukaskwa, Thunder Bay and Quetico, free, with no account and no ads. More of the province comes later. What is missing is listed below.</p>
  <p class="start"><a class="btn" href="/map#go=algonquin">Open the map at Algonquin Park</a> <a class="btn" href="/map#go=tobermory">Bruce Peninsula</a> <a class="btn" href="/map#go=wawa">Lake Superior</a> <a class="btn" href="/map#go=sleepinggiant">Sleeping Giant</a> <a class="btn" href="/map#go=calabogie">Calabogie</a></p>

  <h2>What the map shows in Ontario</h2>
  <ul>
    <li><strong>Public land:</strong> Crown land, provincial parks, conservation reserves, national parks, conservation areas and local forests, by color. Tap the land for its rules.</li>
    <li><strong>First Nation land is not public land.</strong> It has its own color. Ask the First Nation before you enter.</li>
    <li><strong>Gray land:</strong> nature reserves and forests whose owner is not on record here. They may be private: ask before you go in.</li>
    <li><strong>Trails,</strong> from the Ontario Trail Network and OpenStreetMap. Tap one for the uses on record, who runs it, and the pass it asks for. Solid brown trails have motor use on record.</li>
    <li><strong>Roads,</strong> with the Ministry of Natural Resources’ resource roads and road barriers.</li>
    <li><strong>Campgrounds and backcountry campsites, boat launches, fishing access and trail parking.</strong></li>
    <li><strong>Wildlife Management Units</strong> (switch on Hunting), lakes and streams.</li>
    <li><strong>The province’s topo map and photo,</strong> the 3D view, search, trip planning, and the forecast and alerts of Environment and Climate Change Canada, in kilometers and meters.</li>
  </ul>

  <h2>What is missing in Ontario</h2>
  <ul>
    <li><strong>Closures and fire bans.</strong> This map does not know what is closed today.</li>
    <li><strong>Snowmobile trails and the maps of riding clubs.</strong> They belong to the clubs: look at their own maps.</li>
    <li><strong>The Bruce Trail’s own route data.</strong> The trail is drawn from public records, which can be older than its latest reroute. The <a href="https://brucetrail.org/" rel="noopener">Bruce Trail Conservancy</a> has the current one.</li>
    <li><strong>Property lines.</strong> Unshaded ground may be private: ask first.</li>
    <li><strong>Side-by-sides.</strong> The trail records speak of ATVs and motorcycles, not of side-by-sides or widths.</li>
    <li><strong>The rest of the province:</strong> most of the southwest around London and Windsor, the ground between Ottawa and Cornwall, the northeast around Timmins, and the far north and northwest.</li>
    <li><strong>Saving map pictures for offline, snow depth, radar, past fires and cell coverage.</strong></li>
  </ul>

  <h2 id="rules">Passes, permits and rules</h2>
  <p>Read on the official pages on December 27 and 28, 2026. They change: open the link before you go.</p>
  <ul>
    <li><strong>Camping on Crown land</strong> is free on most of it, for up to 21 days on one site in a calendar year. Then move at least 100 m. Signs can restrict it. Do not camp on roads, trails, parking lots or boat launches. <a href="https://www.ontario.ca/page/recreational-activities-on-crown-land" rel="noopener">Ontario’s rules</a></li>
    <li><strong>Visitors from outside Canada:</strong> north of the French and Mattawa Rivers most non-residents of Canada need a permit to camp on Crown land, $10.57 with tax for each person and night. There are exceptions, such as people under 18. In green zones non-residents may not camp. The same page has the details.</li>
    <li><strong>Provincial parks and conservation reserves</strong> have their own rules. An operating park asks for a daily vehicle permit. At many parks you book it up to five days ahead, and they can fill up. <a href="https://www.ontarioparks.ca/dayuse" rel="noopener">Ontario Parks</a></li>
    <li><strong>Bruce Peninsula National Park:</strong> the Grotto and Cyprus Lake need a parking reservation for a time slot from May 1 to October 31. <a href="https://parks.canada.ca/pn-np/on/bruce/activ/emplacements-locations/parking" rel="noopener">Parks Canada</a></li>
    <li><strong>ATVs on Crown land:</strong> outside parks and conservation reserves, where a plan or a sign does not restrict it. Do not drive closed roads. On roads the rules differ by municipality and are set in <a href="https://www.ontario.ca/laws/regulation/030316" rel="noopener">Ontario Regulation 316/03</a>: ask the municipality.</li>
    <li><strong>Ganaraska Forest:</strong> everybody needs a day pass or a membership. Motor vehicles need the motorized pass, may use the West and East Forest only, and are let in from May 1 to November 30. <a href="https://grca.on.ca/Forest-Trails" rel="noopener">Ganaraska Forest</a></li>
    <li><strong>Northumberland County Forest:</strong> no motor vehicles from November 1 to May 15, and riders need a membership of a partner club. <a href="https://www.northumberland.ca/en/discovering-and-exploring/county-forest-trails-and-recreation.aspx" rel="noopener">Northumberland County</a></li>
    <li><strong>Simcoe County Forests:</strong> ATVs, side-by-sides and dirt bikes on designated trails only, from May 1 to November 30, with a permit of the riding club named by the county. This map does not know which trails are designated. <a href="https://simcoe.ca/explore/forests/recreational-use/off-road-motorized-vehicles/" rel="noopener">Simcoe County</a></li>
    <li><strong>Larose Forest</strong> east of Ottawa: ATV riders need a membership of the Ontario Federation of ATV Clubs and stay on marked trails. The trails are closed from March 15 to May 15. <a href="https://en.prescott-russell.on.ca/discover/larose_forest" rel="noopener">Prescott and Russell</a></li>
    <li><strong>Marlborough Forest</strong> in Ottawa: ATVs and side-by-sides on the forest access roads shown in the city’s by-law only, from September to December. <a href="https://ottawa.ca/en/living-ottawa/laws-licences-and-permits/laws/laws-z/atv-orv-and-snowmobile-law-no-2019-421" rel="noopener">City of Ottawa</a></li>
    <li><strong>No motor vehicles</strong> in the Dufferin County Forest and the Halton Regional Forest, or on land of the Long Point Region Conservation Authority. Snowmobiles have their own rules. <a href="https://www.dufferincounty.ca/forest/recreational-use" rel="noopener">Dufferin</a>, <a href="https://www.halton.ca/Repository/By-Law-31-10" rel="noopener">Halton</a>, <a href="https://www.lprca.on.ca/outdoor-recreation/hunting/" rel="noopener">Long Point Region</a></li>
    <li><strong>Conservation areas around Hamilton and Milton</strong> charge at the gate or for parking. <a href="https://conservationhamilton.ca/admissions-fees/" rel="noopener">Hamilton</a>, <a href="https://www.conservationhalton.ca/park-fees-membership-rates/" rel="noopener">Conservation Halton</a></li>
    <li><strong>Quetico’s backcountry</strong> needs a permit, booked with your entry point. <a href="https://www.ontarioparks.ca/park/quetico/camping" rel="noopener">Ontario Parks</a></li>
    <li><strong>Haliburton Forest</strong> is private land. Adults need its day or season permit, for about April to mid-October, also to walk. That permit does not cover ATVs, side-by-sides or dirt bikes. <a href="https://www.haliburtonforest.com/book-online/book-property-day-pass/" rel="noopener">Haliburton Forest</a></li>
    <li><strong>Pukaskwa’s Coastal Trail</strong> needs a reserved backcountry permit and a safety talk with the park before you start. It is open from May 15 to October 14, weather permitting. <a href="https://parks.canada.ca/pn-np/on/pukaskwa/activ/experience/arriere-back" rel="noopener">Parks Canada</a></li>
    <li><strong>Club trails:</strong> many ATV clubs ask for a permit. <a href="https://ofatv.org/" rel="noopener">Ontario Federation of ATV Clubs</a>, <a href="https://www.thetrail.ca/" rel="noopener">Eastern Ontario Trails Alliance</a></li>
    <li><strong>Snowmobiles:</strong> club trails need a permit of the <a href="https://www.ofsc.on.ca/permits/" rel="noopener">Ontario Federation of Snowmobile Clubs</a>.</li>
  </ul>

  <h2 id="check">Check before you go</h2>
  <p class="region-links">
    <a href="https://www.ontario.ca/page/outdoor-fire-restrictions" rel="noopener">Outdoor fire restrictions <span>Restricted Fire Zones forbid open fires</span></a>
    <a href="https://511on.ca/" rel="noopener">Ontario 511 <span>Roads</span></a>
    <a href="https://weather.gc.ca/" rel="noopener">Environment Canada <span>Weather and alerts</span></a>
    <a href="https://www.lioapplications.lrc.gov.on.ca/CLUPA/index.html" rel="noopener">Crown Land Use Policy Atlas <span>What a piece of Crown land may be used for</span></a>
  </p>

  <h2>All {len(squares)} places on the map</h2>
  <p>Each link opens the map there.</p>
  <p class="region-links">
{rows}
  </p>

  <h2>Please read before you go</h2>
  <ul>
    <li><strong>A line on the map is not permission,</strong> and it does not say a trail is open or safe today. Signs on the ground decide.</li>
    <li><strong>Boundaries are approximate.</strong> Cottages and camps are homes: stay off private ground and docks.</li>
    <li><strong>Tell someone your plan,</strong> and do not count on a phone signal.</li>
  </ul>
  <p>Contains information licensed under the Open Government Licence – Ontario. © OpenStreetMap contributors. <a href="/sources#ontario-canada">Terms and dates</a></p>
"""
    return "ontario", page("ontario", "Ontario Trail Map: Crown Land, Hiking and ATV Trails | Trailcheat",
                           "New: a free trail map of Ontario, from Niagara and Ottawa to Lake Superior. Crown land, parks, hiking and ATV trails with their passes, campsites, boat launches, and what is still missing.",
                           [("Home", ""), ("Places", "places"), ("Ontario", "ontario")], body)


def places_page(done, ski):
    body = """
  <h1>States and places on the map</h1>
  <p>What the map holds for each state and for some of the riding, hiking and winter areas on it, counted from its own files, with what is missing said just as plainly.</p>
  <p class="start"><a class="btn" href="/map">Open the map</a></p>
"""
    for code, s in sorted(STATES.items(), key=lambda x: x[1]["name"]):
        t = done[code]
        body += f"""
  <h2>{s['name']}</h2>
  <p class="region-links">
    <a href="/{s['slug']}">All of {s['name']} <span>{num(t['road'] + t['track'] + t['motor'])} mi motor routes, {num(t['hike'])} mi other trails</span></a>
""" + "".join(f'    <a href="/{s["slug"]}/{p["slug"]}">{esc(p["name"])}</a>\n' for p in PLACES if p["state"] == code) + "  </p>\n"
    body += """
  <h2>Ontario, Canada (new)</h2>
  <p class="region-links">
    <a href="/ontario">All of Ontario <span>Crown land, trails, campsites and boat launches, and what is missing</span></a>
  </p>

  <h2>Switzerland (new)</h2>
  <p class="region-links">
    <a href="/switzerland">All of Switzerland <span>Hiking trails by class, and what is missing</span></a>
  </p>
"""
    body += f"""
  <p>A line on the map is not permission: read the map notes before you go.</p>
  <p class="region-links">
    <a href="/#ski">3D ski maps <span>{ski} mountains</span></a>
    <a href="/#backcountry">Backcountry <span>Avalanche terrain, not ski areas.</span></a>
    <a href="/downloads">PDF maps to download</a>
    <a href="/#map-notes">Map notes</a>
  </p>
"""
    return "places", page("places", "Trail Maps by State and Place | Trailcheat",
                          f"Free trail maps for {len(STATES)} states, Ontario, Switzerland and {len(PLACES)} riding, hiking and ski areas: miles of trail, motor routes with dates, wilderness, and what is missing.",
                          [("Home", ""), ("Places", "places")], body)


def paths():
    """Every address this tool makes, for tools/make_sitemap.py."""
    out = ["places", "switzerland", "ontario"]
    for code, s in sorted(STATES.items(), key=lambda x: x[1]["name"]):
        out += [s["slug"]] + [f"{s['slug']}/{p['slug']}" for p in PLACES if p["state"] == code]
    return out


def main():
    build_borders.main()
    index, facts = place_facts.update(wanted(), small())
    with open(os.path.join(ROOT, "layers", "towns.json")) as f:
        towns = json.load(f)
    ids = {a["id"] for a in index}
    for x in [p["areas"][0] for p in PLACES] + [a for p in PLACES for a in p["areas"]] + [s["go"] for s in STATES.values()]:
        if x not in ids:
            raise SystemExit(f"state_pages_text.py names the map square {x}, which layers/areas.json does not have")
    new = {c for a in index for c in a["states"] if not a.get("country")} - set(STATES) - NATIONAL_ONLY - LATER
    if new:
        print("The map has squares in states without a page: " + ", ".join(sorted(new)) + ". Add them to state_pages_text.py.")
    lost = sorted(set(STATES) - set(check_first.STATE)) + sorted({p["slug"] for p in PLACES} - set(check_first.PLACE))
    if lost:
        raise SystemExit("tools/check_first.py has nothing to check before you go for " + ", ".join(lost))
    maps, out, done = ski_maps(), {}, {}
    for code in STATES:
        path, text, t, holes, ski = state_page(code, index, facts, maps)
        out[path], done[code] = text, t
    for p in PLACES:
        path, text, t = place_page(p, index, facts, maps, towns)
        out[path] = text
    path, text = switzerland_page(index)
    out[path] = text
    path, text = ontario_page(index)
    out[path] = text
    path, text = places_page(done, len(maps))
    out[path] = text
    assert sorted(out) == sorted(paths())
    out[""] = front_page(maps)
    wrong = 0
    for path, text in out.items():
        file = os.path.join(ROOT, path, "index.html")
        old = open(file, encoding="utf-8").read() if os.path.exists(file) else None
        if old == text:
            continue
        wrong += 1
        if "--check" in sys.argv:
            print("out of date: /" + path)
            continue
        os.makedirs(os.path.dirname(file), exist_ok=True)
        with open(file, "w", encoding="utf-8") as f:
            f.write(text)
    print(f"{len(out)} pages, {wrong} " + ("out of date" if "--check" in sys.argv else "written"))
    return int(bool(wrong)) if "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
