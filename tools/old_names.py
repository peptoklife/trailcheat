"""Old names that hold a slur (27 Dec 2026). The creek, summit, road or trail stays on the map and answers a tap; only the word goes.

- A name with a slur in it is not shown and has no row in Search: the tap says "Creek", "Spring" or "Road".
  A road or trail keeps its number: "Trail 137", "NF 642".
- "Squaw" is such a slur too, also as "Sq___" and inside a word ("Squawbush"), on roads, mines and fires as well (28 Dec 2026; before, it stayed where no new name was known).
  Where the federal list has a new name for a place of exactly that name nearby, the new one is shown. No new name is made up: "Squaw Creek Road" is a road with no name, not
  the creek's new name with "Road" behind it. A few public sites keep the rest of their name ("Sharp Ridge Trailhead"): "by_hand" in data/old_names.json.
- What only looks like one stays ("Cerro Negro" is Spanish for black hill, a squawk is a bird's call): "stays" in data/old_names.json, each with its reason.
Every build uses fair(); tools/clean_names.py does the same to squares already built. Test: tools/test_names.py.
"""
import json
import math
import os
import re

SLUR = re.compile(r"\b(nig|nigg(?:er|a)\w*|negros?|negroheads?|dark(?:ey|y|ie)s?|sambos?|japs?|china(?:man|men)s?|dagos?|wops?|polacks?|greasers?|injuns?|redskins?|half[ -]?breeds?|"
                  r"coolies?|wogs?|wetbacks?|pickaninn(?:y|ies)|chinks?|gooks?|kikes?)\b", re.I)
SQUAW = re.compile(r"squaw|\bsq_+", re.I)
NEAR = 30           # km: a creek's place in the list is its mouth
_list = None


def slur(text):
    return SLUR.search(text) or SQUAW.search(text)


def spelled(name):
    """One spelling for the lists: the agencies also write "Sq___"."""
    return re.sub(r"\bsq_+", "Squaw", " ".join(name.split()), flags=re.I).lower()


def lists():
    global _list
    if _list is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "old_names.json")) as f:
            d = json.load(f)
        new = {}
        for old, now, kind, x, y in d["replaced"]:
            new.setdefault(spelled(old), []).append((now, x, y))
        _list = [(re.compile(s[0], re.I), s[2] if len(s) > 2 else None) for s in d["stays"]], new, {spelled(old): now for old, now, _ in d["by_hand"]}
    return _list


REF = r"(?:[A-Z]{1,5}[ -]?)?[A-Z]?#?\d[\dA-Z]*(?:[.-]\d+[A-Z]?)*"      # "NF 642", "BLM 32-4-12.1", "2N16", "5251", "BLM B220"
ASIDE = re.compile(rf"\(({REF}(?:, {REF})*)\)\s*$")
FIRST = re.compile(r"^((?:BLM|FS|FR|NF|NFSR|NFD|CR) ?#?\d[\dA-Z.-]*|\d{1,2}[NSEW]\d{2,3}[A-Z]?|\d{4,5})(?=:|\s)")
LAST = re.compile(r"(?:#\s*(\d{1,2}[NSEW]\d{2,3}[A-Z]?|\d+[A-Za-z]?)|\s((?:FS|FR|NF|BLM|CR) \d[\dA-Z.-]*|\d{1,2}[NSEW]\d{2,3}[A-Z]?|\d{3,6}[A-Za-z]?))\s*$")


def number(name, kind):
    """What still tells a road or trail apart when its name goes: its number ("NF 642", "2N16", "Trail 137"), or a numbered part of the name without the slur.
    Never an address behind a comma ("..., 1234 Main Street, Smithville"), nor what follows it."""
    name = re.split(r",\s*(?=\d[\d/-]*[A-Za-z]?\s+[^\W\d])", name)[0]
    m = ASIDE.search(name) or FIRST.search(name) or LAST.search(name)
    n = m and next(g for g in m.groups() if g)
    if n and not slur(n):
        return n if re.match(r"[A-Z]", n) else f"{'Trail' if 'trail' in (kind + ' ' + name).lower() else 'Road'} {n}"
    return next((t.strip(" ()") for t in name.split(",") if re.search(r"\d", t) and not slur(t)), None)


ROADS = ("roads_added", "trails", "mvum_roads", "mvum_trails", "snow_trails", "routes")


def fair(name, kind="", at=None):
    """The name as the map may show it, None for none. kind: the layer, or the kind of a row in Search. at: points [longitude, latitude] on the place.
    A name that is kept in one place only is not kept when nobody says where it is."""
    if not name or not isinstance(name, str) or not slur(name):
        return name
    stays, new, by_hand = lists()
    if spelled(name) in by_hand:
        return by_hand[spelled(name)]
    if SQUAW.search(name) and at and kind not in ("mines", "burns", "Old mine or prospect", "Past wildfire"):      # a mine or a fire has its own name, not the creek's
        near = []
        for now, x, y in new.get(spelled(name), ()):
            far = min(math.hypot((x - a[0]) * 111.3 * math.cos(math.radians(y)), (y - a[1]) * 111.1) for a in at)
            if far <= NEAR:
                near.append((far, now))
        name = min(near)[1] if near else name
    left = name
    for s, box in stays:
        if box is None or any(box[0] <= a[0] <= box[2] and box[1] <= a[1] <= box[3] for a in at or ()):
            left = s.sub(" ", left)
    if not slur(left):
        return name
    aside = " ".join(re.sub(r"\s*\([^()]*\)", lambda m: "" if slur(m[0]) else m[0], name).split())      # "Yansing (Chinaman) Gulch Trail"
    if aside and not slur(aside):
        return aside
    return number(name, kind) if kind in ROADS or re.search(r"\b(road|trail|route)\b", kind, re.I) else None


def fair_road(name, at):
    """For the planner: a name kept in one place only stays where the whole piece of road lies in it."""
    all_ = {fair(name, "routes", [p]) for p in at}
    return (all_.pop() if len(all_) == 1 else fair(name, "routes")) or ""


def ends(g):
    """The first, middle and last point of the shape, for fair(): the federal list has a creek at its mouth."""
    out = []
    for part in (0, None, -1):
        c = g["coordinates"]
        while isinstance(c[0], (list, tuple)):
            c = c[len(c) // 2 if part is None else part]
        out.append(c[:2])
    return out


def corners(row):
    """The same for a row of Search: [name, kind, west, south, east, north], or one point; with the middle of the box."""
    out = [row[i:i + 2] for i in (2, 4) if len(row) >= i + 2 and all(isinstance(v, (int, float)) for v in row[i:i + 2])]
    return out + [[(out[0][0] + out[1][0]) / 2, (out[0][1] + out[1][1]) / 2]] if len(out) == 2 else out
