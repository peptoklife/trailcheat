"""Test layers/permits.json, the hikes and riding places with permits, fees, timed entry and closures that js/permits.js shows. The file is written by hand.

    python3 tools/check_permits.py [--store <folder with layers/<id>/<version>/>]

Each hike: "area" (square id), "names" (how the trail's name starts, or the number of a Forest Service route without a name; "*": every hiking trail in the box, with "wild" only those in
wilderness), "not" (names that start the same and are not meant), "box" (west, south, east, north), "rules" ([what, plain sentence] in our own words), and, for a rule that knows its days, the first and the last: "2027-01-21", "2027-02-06" once ("" as first: already
on), "01-01", "05-15" every year ("04-sat1": the first Saturday of April, "04-sun1": the day after it; "09-mon1" and "09-tue1": the first Monday of September, which is Labor Day, and the day after it); js/permits.js starts and ends it). "look" behind the days: the last one is not the agency's end but our own day to
look again, for a date that is only usual, planned or guessed; "dry" or "longer": a yearly closure that can go on after its last day; a date: the last day of the order of a yearly closure, in the rule and in its alert (after it the words ask to check first). Then "by" and "link" (the official page),
"more" (other official pages), "read" (the day a person or tool read it there), "aka" ([name for Search, lng, lat]), "long" (long trails that Search knows by one point
only: said there too), "road" (also said to
trips by car), "land" (also said on a tap on land of these names or, where it has none, of this kind), "parts" (several boxes for a long place; "box" is the one around them),
"shape": the outline itself, polygons of rings, where boxes are too rough; "parts" then hold it (tools/west_mojave.py),
"way" (for a rule about certain roads or trails: their lines. A trip must run along them, not only cross them).
"from": whose words these are, where it was not simply an official page read by us (said instead of "Read on the official page"); "alert": one sentence
for hours or closed ground without an outline, and "marks" ([lng, lat, words] at a staging area, with the first and last day where it does not always hold): js/place-alerts.js puts them on the map and on the riding card; "along": its motor trails carry the words "No motor vehicles from sunset to sunrise"; "trails": said on its trails only, not on roads and streets between them;
"shut": what the trip planner leaves out for the "Closed" rules, or a sentence why nothing: every place with such a rule needs it (tools/shut_rules.py).
"ebike": only on trails with this number in their "ebike" (tools/ebikes.py: 1 on BLM's list, 2 BLM says no, 3 not on the list, 4 fits only in part).
"onground": one short line, said on a tap between the roads and trails of a place that is closed as a whole, while that holds; for a place with fees and riding rules of its own, which stay on the lines; 1 (with "land" and "shape"): all its words also where the land record leaves gaps inside the outline (js/permits.js).
"water": also said on a tap on a lake or creek in the box. "land" may name a wilderness too.
"ride": a riding place. It is said on motor trails, motor routes and roads and to trips with a motor; with "foot" also on hiking trails and to
walkers and cyclists, with "bike" to trips by bicycle, with "lines" only on a tap on a hiking trail. "foot" only where the order's own words include people on foot; "walk": the agency's own reason (damage, danger) for a road closed to vehicles whose page says nothing about walkers: a trip on foot is told to ask first. A rule for
two groups is two places, the second with "twin", the id of the first: names and ground stay the same.
"aside": route numbers that the words use only to say where a closure ends.
"ground": closed to everyone, on foot too: said at any tap and pin inside, with or without a land record and whatever is switched off, and as CLOSED GROUND at the start of the name of a track in a saved file.
"alertfor": ["foot", "bicycle"] where the closure told in "alert" is for walkers and cyclists too, ["bicycle"] for cyclists only: a trip of theirs then says it at the top. With a motor kind in it ("motorcycle") the alert is for the kinds named, and for no other. Without it an alert is for motor vehicles.
"whom": who a closure is for, in the heading, where the order excepts some vehicles or people ("vehicles 60 inches wide or more"). "wide": the order closes the ground this many metres to both sides of "way" too (its words say it in feet). "alertway": the trails an alert is about, where the boxes hold more than the closed ground; the alert comes only to a trip along them. "clear": lines of a road or trail the order leaves out; a trip on them
is not told of the closure beside it ("clearfor": only these kinds of trip).
"place": a place outside our squares where nothing is drawn (land of a tribe): said at its pin from Search only. "area" is a square nearby, for the list.
"states": what a state asks of an off-highway vehicle, one sentence each ("say", "by", "link", "more", "read"). A state that is not there gets
the words "could not be read" from js/permits.js. A rule that cannot be read on an official page is left out.
A square whose trails are not on this computer is named and not tested. Rules older than 120 days are listed: read them again.
"""
import datetime
import functools
import json
import math
import os
import re
import subprocess
import sys
import unicodedata

import shut_rules

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORBIDDEN = r"you may go|(is|are) let in|lets? (you|people|riders|hikers|walkers|bicycles)|no permit (is )?(needed|required)"
MONTH = r"(January|February|March|April|May|June|July|August|September|October|November|December)"
NUMBER = re.compile(r"\b\d{1,2}[NSEW]\d{2,3}[A-Z]?\b|\((\d{2,5}[A-Z]?)\)|\b(?:[Rr]oads?|[Tt]rails?|among them) (\d{2,5}[A-Z]?(?:(?:, | and |, and | or )\d{2,5}[A-Z]?)*)\b(?! (?:feet|miles|people))")
EXCEPTS = re.compile(r"\bexcepts (?!road)|Not part of it: vehicles|exception is people|to motorcycles", re.I)      # words of an order that leaves some vehicles or people out
PEOPLE = re.compile(r"on foot|playa|everyone|nobody|the public|recreation|camping|people|area|ground|park closes|whole park|park is closed|going into|part of the park|open to off-highway|Pacific Crest", re.I)
USUAL = re.compile(r"\b(usually|expects?|planned to|or earlier if|when it melts)\b", re.I)
DATED = re.compile(r"\b(?:[Uu]ntil|through|to|ends on) (?:late |the end of )?" + MONTH + r"(?: \d+,)? (20\d\d)")


def days(first, last):
    """What is wrong with the days of a rule, or ''."""
    if first is None and last is None:
        return ""
    once = last is not None and re.fullmatch(r"\d{4}-\d\d-\d\d", last)
    try:
        for d in (first, last):
            if not once and re.fullmatch(r"\d\d-(sat|sun|mon|tue)1", d or ""):
                d = d[:3] + "01"
            if d or not once:
                datetime.date.fromisoformat(d if once else "2028-" + d)
    except (TypeError, ValueError):
        return "days are two of 2027-01-21 (the first may be empty) or two of 01-21"
    return "ends before it begins" if once and first > last else ""


def off(q, way):
    """Metres from a point to a line, as off() in js/permits.js."""
    k, best = math.cos(math.radians(q[1])) * 111320, math.inf
    for a, b in zip(way, way[1:]):
        ax, ay, dx, dy = (a[0] - q[0]) * k, (a[1] - q[1]) * 111320, (b[0] - a[0]) * k, (b[1] - a[1]) * 111320
        n = dx * dx + dy * dy
        t = max(0, min(1, -(ax * dx + ay * dy) / n)) if n else 0
        best = min(best, math.hypot(ax + t * dx, ay + t * dy))
    return best


# Lines more than 5 km from the rest of their place. Each was looked at by its name and number, and belongs to the rule; any other is a road of the same name or number elsewhere.
FAR = {"hume-lake-winter-tracks": 2, "big-bear-closed-roads": 5, "san-jacinto-roads": 3, "sierra-closed-trails": 3, "death-valley-flood-roads": 3, "coyote-canyon": 2, "fishlake-richfield": 2, "fishlake-fillmore": 5, "fishlake-fremont": 3,
       "south-hills": 2, "lake-county-passes": 2, "ophir-last-dollar": 3, "pictured-rocks-roads": 4, "west-mojave-county-roads": 8, "mojave-road": 2, "gold-mountain-fire-roads": 2, "deep-creek-mountains": 2,
       "left-hand-collet": 2, "smoky-mountain-road": 3, "cimarron-tolby-maverick": 2}


def stray(h):
    """Pieces of the lines of a place that lie more than 5 km from all others: [sentence]."""
    out = []
    for key in ("way", "alertway"):
        lines = h.get(key) or []
        near = lambda a, b: any(off(q, b) < 5000 for q in a) or any(off(q, a) < 5000 for q in b)
        groups = []
        for l in lines:
            mine = [g for g in groups if any(near(l, m) for m in g)]
            groups = [g for g in groups if g not in mine] + [[l] + [m for g in mine for m in g]]
        if len(groups) > 1 and len(groups) != FAR.get(h["id"]):
            groups.sort(key=len)
            out.append(f"its lines ({key}) lie in {len(groups)} groups more than 5 km apart; one is at {groups[0][0][0]}: look whether it is the road that the rule means, then write the number into FAR")
    return out


def steps(way):                                             # points along a line, about 40 m apart
    for a, b in zip(way, way[1:]):
        n = max(1, math.ceil(math.hypot((b[0] - a[0]) * math.cos(math.radians(a[1])), b[1] - a[1]) * 111320 / 40))
        for i in range(n):
            yield [a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n]


def outlined(q, shape):
    """Is this point in one of these polygons? As outlined() in js/permits.js, without the 30 m beside it."""
    for poly in shape:
        odd = False
        for ring in poly:
            for a, b in zip(ring, ring[1:]):
                if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]:
                    odd = not odd
        if odd:
            return True
    return False


def closing(h):
    """What the closures of a place for motor vehicles except: the sentences with the exception. None: it closes nothing."""
    words = [r[1] for r in h["rules"] if r[0] == "Closed"] if h.get("ride") else []
    return frozenset(s for w in words for s in re.split(r"(?<=\.) ", w) if re.search(r"\bexcept", s)) if words else None


def clashes(hikes):
    """Two closures of one agency that except different vehicles on the same ground: at one point only one of them can be right."""
    out, list_ = [], [(h, closing(h)) for h in hikes]
    list_ = [(h, c) for h, c in list_ if c is not None]
    for i, (a, ca) in enumerate(list_):
        for b, cb in list_[i + 1:]:
            if ca == cb or a["by"].split(",")[0] != b["by"].split(",")[0]:
                continue
            if a["box"][0] > b["box"][2] or b["box"][0] > a["box"][2] or a["box"][1] > b["box"][3] or b["box"][1] > a["box"][3]:
                continue
            if set(map(bare, a["names"])) & set(map(bare, b.get("not", []))) or set(map(bare, b["names"])) & set(map(bare, a.get("not", []))):
                continue
            if "way" in a and "way" in b:                   # side by side for more than a junction
                metres = sum(40 for w in a["way"] for q in steps(w) if min(off(q, v) for v in b["way"]) <= 6)
                if metres > 120:
                    out.append(f"{a['id']} and {b['id']}: except different vehicles on the same {metres} m")
            else:
                parts = lambda h: h.get("parts", [h["box"]]) if "way" not in h else [[*q, *q] for w in h["way"] for q in w]
                if any(x[0] <= y[2] and y[0] <= x[2] and x[1] <= y[3] and y[1] <= x[3] for x in parts(a) for y in parts(b)):
                    out.append(f"{a['id']} and {b['id']}: except different vehicles on the same ground")
    return out


MOTOR = ("trails", "mvum_trails", "mvum_roads", "roads_added")


@functools.cache
def same_name():
    """The rules of bare() in js/map.js, read from there: Search, the popup and this check always hold the same names for one."""
    with open(os.path.join(ROOT, "js", "map.js"), encoding="utf-8") as f:
        text = f.read()
    rules = json.loads(re.search(r"/\* same names: \*/ (\[.*?\]) /\* :same names \*/", text, re.S)[1])
    count = re.search(r"return \('([ a-z]+)'\.split\(' '\)\[\+n\]", text)[1].split(" ")
    return [(re.compile(a, re.ASCII), re.sub(r"\$(\d)", r"\\g<\1>", b), (*c, "")[0]) for a, b, *c in rules], count


def bare(s):
    """As bare() in js/map.js. tools/test_same_name.py compares the two over every name of the map."""
    rules, count = same_name()
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if not "\u0300" <= c <= "\u036f")
    s = re.sub("[\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]", " ", s)      # JavaScript's \\s has these too, re.ASCII has not
    for what, to, needs in rules:
        if needs in s:
            s = what.sub(to, s)
    return re.sub(r"^(\d\d?) (?=[a-z])", lambda m: (count[int(m[1])] if 0 < int(m[1]) < len(count) else m[1]) + " ", s, flags=re.ASCII)


def lines_of(area, store, name):
    """The lines of one layer of a square: [] when it has no such layer, None when its file is not here."""
    if name not in area["files"]:
        return []
    tries = [os.path.join(ROOT, "layers", area["id"], name + ".json")]
    if area.get("from") and store:
        folder = os.path.join(store, "layers", area["id"])
        tries += [os.path.join(folder, v, name + ".json") for v in sorted(os.listdir(folder)) if v in area["from"]] if os.path.isdir(folder) else []
    for path in tries:
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)["features"]
    out = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:layers/{area['id']}/{name}.json"], capture_output=True)
    return json.loads(out.stdout)["features"] if out.returncode == 0 else None


def main():
    store = sys.argv[sys.argv.index("--store") + 1] if "--store" in sys.argv else None
    with open(os.path.join(ROOT, "layers", "permits.json")) as f:
        data = json.load(f)
    hikes = data["hikes"]
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    with open(os.path.join(ROOT, "data", "riding_places.json")) as f:
        riding = json.load(f)
    areas = {a["id"]: a for a in (areas["areas"] if isinstance(areas, dict) else areas)}
    with open(os.path.join(ROOT, "js", "permits.js")) as f:
        hosts = set(re.findall(r"'([a-z0-9.-]+\.[a-z]+)'", f.read().split("HOSTS = [")[1].split("]")[0]))
    bad, old, over, untested, seen, kept = [], [], [], [], set(), {}
    known = {c for a in areas.values() if a.get("country", "United States") == "United States" for c in a.get("states", [])}
    if data.get("count") != len(data["hikes"]):
        sys.exit(f"count must be {len(data['hikes'])}, the number of places: a list that lost one is not taken for whole")
    for code, s in data["states"].items():
        if code not in known:
            bad.append(f"{code}: no square of this state")
        for url in [s["link"]] + [m[1] for m in s.get("more", [])]:
            if url.split("/")[2] not in hosts:
                bad.append(f"{code}: {url} is not on a host js/permits.js allows")
        if s["say"].count(". ") or re.search(FORBIDDEN, s["say"], re.I):
            bad.append(f"{code}: one sentence, and never that people may go")
        day = datetime.date.fromisoformat(s["read"])
        if day > datetime.date.today():
            bad.append(f"{code}: was read in the future")
        if (datetime.date.today() - day).days > 120:
            old.append(code)
    # Rules of states that the map has no square of yet: ready, on no page. When a state's first square comes, its rule moves to "states" in layers/permits.json,
    # its hosts into HOSTS (js/permits.js) and tools/sources.py.
    with open(os.path.join(ROOT, "data", "state_rules_next.json")) as f:
        for code, s in json.load(f).items():
            if code in known or code in data["states"]:
                bad.append(f"{code}: has a square now: move its rule from data/state_rules_next.json to layers/permits.json")
            if not {"say", "by", "link", "read"} <= set(s) or s["say"].count(". ") or re.search(FORBIDDEN, s["say"], re.I) or not all(u.startswith("https://") for u in [s["link"]] + [m[1] for m in s.get("more", [])]):
                bad.append(f"{code} in data/state_rules_next.json: one sentence, never that people may go, with its links")
    print("No state rule, so the map says it could not be read:", ", ".join(sorted(known - set(data["states"]))))
    nameless = [f"{n}: {h.get('area')}, {h.get('names')}" for n, h in enumerate(hikes) if not (isinstance(h.get("id"), str) and h["id"])]
    if nameless:
        sys.exit("Without an id the planner takes two closures for one. Give these places an id: " + "; ".join(nameless))
    for h in hikes:
        def wrong(what):
            bad.append(f"{h['id']}: {what}")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", h["id"]):
            wrong("an id is small letters and numbers with - between them")
        if h["id"] in seen:
            wrong("this id is used twice")
        seen.add(h["id"])
        w, s, e, n = h["box"]
        if not (w < e and s < n):
            wrong("the box is empty")
        way = h.get("way")
        if way is not None and ("parts" in h or not way or any(len(l) < 2 or not (w <= c[0] <= e and s <= c[1] <= n) for l in way for c in l)):
            wrong("its way is empty, leaves its box or stands beside parts")
        parts = h.get("parts", [h["box"]])
        if any(not (b[0] < b[2] and b[1] < b[3]) for b in parts) or [f(b[i] for b in parts) for i, f in enumerate((min, min, max, max))] != h["box"]:
            wrong("its parts do not fit its box")
        if len(h.get("roads", h.get("way", []))) != len(h.get("way", [])) or h.get("highways", 0) > len(h.get("clear", [])):
            wrong("its road names or highways do not fit its lines")
        for ring in [q for p in h.get("shape", []) for q in p]:
            if len(ring) < 4 or ring[0] != ring[-1] or not all(any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in parts) for x, y in ring):
                wrong("a ring of its shape is not closed or leaves its parts")
        if any(h.get(k, 1) != 1 for k in ("ride", "foot", "bike", "road", "wild", "along", "trails", "water", "ground", "lines", "tight", "place")):
            wrong("a switch is 1 or not there")
        if "onground" in h and (not (h["onground"] == 1 and h.get("land") and h.get("shape") and all(r[0] in ("Closed", "Night", "Season") for r in h["rules"]) or isinstance(h["onground"], str) and 15 <= len(h["onground"]) <= 140 and not h.get("land")) or h.get("ground") or way or not any(r[0] in ("Closed", "Night") for r in h["rules"])):
            wrong("its line for the ground is too long or empty, stands beside land, ground or a way, or the place has no closure")
        if "twin" in h:                                     # split off from another place: the same ground and the same names
            other = next((x for x in hikes if x["id"] == h["twin"]), None)
            for k in ("area", "names", "not", "aka", "long", "land", "box", "parts", "way", "trails", "water", "wild"):
                if not other or h.get(k) != other.get(k):
                    wrong(f"its {k} is not that of {h['twin']}, which it was split off from")
        if "whom" in h and (not re.fullmatch(r"[a-z][^.:]{5,70}", h["whom"]) or not any(r[0].startswith("Closed") for r in h["rules"])):
            wrong("whom says in a few words who a closure is for")
        if "whom" not in h and h.get("ride") and any(r[0] == "Closed" and EXCEPTS.search(r[1]) for r in h["rules"]):
            wrong("its order excepts some vehicles or people: say in whom who it is for, or an ATV that may go there reads that it is closed")
        for line in h.get("clear", []) + h.get("alertway", []):
            if len(line) < 2 or any(not (w - .002 <= c[0] <= e + .002 and s - .002 <= c[1] <= n + .002) for c in line):
                wrong("clear and alertway are lines in its box")
        if h.get("ground") and any(b[0] < x < b[2] and b[1] < y < b[3] for line in h.get("clear", []) for x, y in line for b in h.get("parts", [h["box"]])):
            wrong("closed ground: its boxes must leave out the lines in clear")
        if "wide" in h and not (h.get("way") and any(abs(int(m) * .3048 - h["wide"]) < 1 for r in h["rules"] for m in re.findall(r"within (\d+) feet", r[1]))):
            wrong("wide is the strip beside its lines that the order closes too, in metres, as its words say it in feet")
        if "clear" not in h and any(r[0] == "Closed" and re.search(r"(trail|roads?) (is|are) not part of", r[1]) for r in h["rules"]):
            wrong("its order leaves out a road or trail: give its lines in clear")
        if "clearfor" in h and not ("clear" in h and set(h["clearfor"]) <= {"car", "atv", "utv", "motorcycle", "bicycle", "foot"}):
            wrong("clearfor names the kinds of trip that clear is for")
        if "walk" in h and (not re.fullmatch(r"[^.]{5,80}", h["walk"]) or h.get("foot") or not h.get("ride") or not any(r[0] == "Closed" for r in h["rules"])):
            wrong("walk is the agency's reason for a road closed to vehicles, in a few words, and not beside foot")
        if (h.get("foot") or h.get("bike")) and not h.get("ride"):
            wrong("foot and bike are for riding places")
        if "alertfor" in h and not (h.get("alert") and h["alertfor"] in (["foot", "bicycle"], ["bicycle"], ["motorcycle"])):
            wrong("alertfor names foot and bicycle, bicycle or motorcycle, and needs an alert")
        if h.get("ground") and not (h.get("ride") and h.get("foot") and h.get("bike") and h.get("alert") and h.get("alertfor") == ["foot", "bicycle"] and h["names"] == ["*"] and h["rules"][0][0] == "Closed"):
            wrong("ground is for a place closed to everyone: ride, foot, bike, an alert for everyone, every name, and Closed as its first rule")
        for url in [h["link"]] + [m[1] for m in h.get("more", [])]:
            if not re.match(r"https://[a-z0-9.-]+/", url) or url.split("/")[2] not in hosts:
                wrong(f"{url} is not on a host js/permits.js allows")
        if h.get("ride") and not h.get("foot") and any(re.search(r"\b(to everyone|nobody|no one|all people)\b", r[1]) for r in h["rules"]):
            wrong("closes ground to everyone, but walkers and cyclists do not get it (foot)")
        for what in shut_rules.wrong(h) + shut_rules.silent(h, datetime.date.today()) + stray(h):
            wrong(what)
        orders = {x[-1] for x in h["rules"] + (h["alert"] if isinstance(h.get("alert"), list) else []) if len(x) > 3 and re.fullmatch(shut_rules.YEARLY, x[-2] or "") and re.fullmatch(shut_rules.ONCE, x[-1] or "")}
        if len(orders) > 1 or orders and isinstance(h.get("alert"), list) and not all(a[-1] in orders for a in h["alert"]):
            wrong("the rule and its alert must have the same last day of the order")
        for kind, words, *when in h["rules"] + ([["Alert", *a] for a in h["alert"]] if isinstance(h.get("alert"), list) else []):
            yearly = len(when) > 1 and re.fullmatch(shut_rules.YEARLY, when[1] or "")
            order = when[2] if len(when) == 3 and re.fullmatch(shut_rules.ONCE, when[2] or "") else None
            if len(when) > 2 and when[2:] != ["look"] and not (yearly and (when[2:] in (["dry"], ["longer"]) or order)):
                wrong("behind the two days only: look, or dry, longer or the last day of the order behind a yearly closure")
            if order:
                shut_rules.datetime.date.fromisoformat(order)
                if kind != "Alert" and not shut_rules.spoken(order, words):
                    wrong(f"its order ends on {order}, and its words do not say so")
                if order < datetime.date.today().isoformat():
                    over.append(f"{h['id']} (the order ended on {order})")
            if yearly and not order and re.search(r"\border\b[^.]*\b(runs|ends|lasts|holds)\b[^.]* 20\d\d", words):
                wrong("its words say when the order ends: put that day behind the two days, in the rule and in the alert")
            if re.search(r"Labor Day|first Monday of September", words) and not any(re.fullmatch(r"09-(mon|tue)1", x or "") for x in when[:2]) and yearly:
                wrong("speaks of Labor Day and has a fixed day: use 09-mon1, or 09-tue1 for the day after")
            if kind == "Closed" and re.search(r"until the (road is|roads are) dry|closed longer", words) and when[2:] not in (["dry"], ["longer"]):
                wrong("it can go on after its last day: it needs dry or longer")
            if kind == "Closed" and h.get("foot") and not PEOPLE.search(words):
                wrong("is told to people on foot, but its words do not name them")
            if kind == "Closed" and USUAL.search(words) and len(when) > 1 and when[1] and re.match(r"\d{4}", when[1]) and when[2:] != ["look"]:
                wrong("its end is only usual or expected: it needs look")
            if kind == "Closed" and re.search(r"\bfor the (winter|season)\b(?! of 20)", words) and not (len(when) > 1 and when[1]):
                wrong("closed for a winter that it does not name or date")
            when = (when + [None, None])[:2]
            if days(*when):
                wrong(days(*when))
            elif when[1] and re.match(r"\d{4}", when[1]) and when[1] < datetime.date.today().isoformat():
                over.append(f"{h['id']} ({when[1]})")
            for m in NUMBER.finditer(words):                # a Search pin or a line that goes by a number the words name must find the rule
                for n in re.findall(r"\d+[A-Z]*\d*[A-Z]?", m.group(1) or m.group(2) or m.group(0)):
                    if not any(re.search(r"(^|[^1-9])0*" + n.lstrip("0") + r"$|^\d0*" + n.lstrip("0") + "$", x.upper()) for x in h["names"] + h.get("aside", [])):
                        wrong(f"its words name {n}, its names do not (a number that is only a landmark goes into aside)")
            said = DATED.search(words)
            if said and not when[1]:
                wrong(f"says '{said.group(0)}' and has no days: it would stay on the map after its end")
            if re.search(FORBIDDEN, words, re.I):
                wrong("says that people may go: say what the official page asks for")
        read = datetime.date.fromisoformat(h["read"])
        if read > datetime.date.today():
            wrong("was read in the future")
        if (datetime.date.today() - read).days > 120:
            old.append(h["id"])
        for name, x, y in h.get("aka", []):
            if h.get("ride") and [name, x, y] not in [r[:3] for r in riding.get(h["area"], [])]:
                wrong(f"{name} is not in data/riding_places.json: Search would not find it")
            if not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in parts):
                wrong(f"{name} is outside the box")
        if h["area"] not in areas:
            wrong(f"no square {h['area']}")
            continue
        if h.get("place"):                                   # said at its pin from Search only: it needs the row there
            if not all(any(r[0] == n and w <= r[1] <= e and s <= r[2] <= h["box"][3] for r in riding.get(h["area"], [])) for n in h["names"]):
                wrong("is a place without its row in data/riding_places.json inside the box")
            continue
        found = []
        for name in ([m for m in MOTOR if not h.get("trails") or m.endswith("trails")] if h.get("ride") else ("trails",)):
            key = h["area"], name
            if key not in kept:
                kept[key] = lines_of(areas[h["area"]], store, name)
            if kept[key] is None:
                untested.append("/".join(key))
            found += [(t, name != "trails" or bool(t["properties"].get("motor") or t["properties"].get("vehicle"))) for t in kept[key] or []]
        if not found:
            continue
        hit = {}
        for t, motor in found:
            p, g = t["properties"], t["geometry"]
            if h.get("ebike") and p.get("ebike") != h["ebike"]:
                continue
            if motor != bool(h.get("ride")) and not ((h.get("foot") or h.get("bike") or h.get("lines")) and not motor):
                continue
            mine = [bare(str(p[k])) for k in ("name", "part", "also", "id") if p.get(k)]          # a route goes by its number too
            if any((m + " ").startswith(bare(name) + " ") for m in mine for name in h.get("not", [])):
                continue
            fits = [name for name in h["names"] if name == "*" and (not h.get("wild") or p.get("wilderness")) and not (h.get("ride") and p.get("kind") == "main") or any((m + " ").startswith(bare(name) + " ") for m in mine)]
            if not fits:
                continue
            lines = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
            if way and not any(h["box"][0] <= c[0] <= h["box"][2] and h["box"][1] <= c[1] <= h["box"][3] and min(off(c, l) for l in way) <= 60 for line in lines for c in line):
                continue
            if not any(b[0] <= c[0] <= b[2] and b[1] <= c[1] <= b[3] for b in parts for line in lines for c in line):
                continue
            if "shape" in h and not any(outlined(c, h["shape"]) for line in lines for c in line):
                continue
            for name in fits:
                hit.setdefault(name, set()).add(p.get("name"))
        about = " ".join(r[1] for r in h["rules"])
        if not hit and h.get("ride") and re.search(r"\b(roads?|trails?|routes?)\b", about) and "land" in h:
            wrong("speaks of roads or trails, and a tap on one does not find it: only the land does")
        if not hit:                                         # a rule for a badge or for a piece of land has no line of its own
            for f in [f for name in ("sites", "land") for f in lines_of(areas[h["area"]], store, name) or []]:
                mine = [bare(f["properties"][k]) for k in ("name", "kind") if f["properties"].get(k)]
                for name in h["names"] + h.get("land", []):
                    if any((m + " ").startswith(bare(name) + " ") for m in mine):
                        hit.setdefault(name, set()).add(f["properties"].get("name"))
        if not hit and not h.get("ground"):                # closed ground answers by its place: it may hold no road or trail
            wrong(f"no {'road or trail' if h.get('ride') else 'trail'} in {h['area']} by these names in the box")
        elif "-v" in sys.argv:
            print(h["id"], {k: sorted(str(x) for x in v)[:6] for k, v in hit.items()}, "| no trail:", [x for x in h["names"] if x not in hit])
    bad += clashes(hikes)
    if untested:
        print("Not tested, their trails are not here:", ", ".join(sorted(set(untested))))
    if over:
        print("Over, no longer said: take them out, or read whether they go on:", ", ".join(over))
    if old:
        print("Read these again, over 120 days old:", ", ".join(old))
    undecided = [h["id"] for h in hikes if h.get("foot") and h.get("alert") and "alertfor" not in h]
    if undecided:
        print("Said to people on foot in the notes, but the alert at the top is for riders only. Meant so? Else give it alertfor:", ", ".join(undecided))
    print("\n".join(bad) if bad else f"{sum(not h.get('ride') for h in hikes)} hikes, {sum(bool(h.get('ride')) for h in hikes)} riding places, {len(data['states'])} states: right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
