"""Old names that hold a slur (27 Dec 2026). The creek, summit, road or trail stays on the map and answers a tap; only the word goes.

- A name with a slur in it is not shown and has no row in Search: the tap says "Creek", "Spring" or "Road".
  A road or trail keeps its number: "Trail 137", "NF 642".
- "Squaw": where the federal list has a new name for a place of that name nearby, the new one is shown. Anything else keeps the name its source gives it.
- What only looks like one stays ("Cerro Negro" is Spanish for black hill): "stays" in data/old_names.json, each with its reason.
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


def lists():
    global _list
    if _list is None:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "old_names.json")) as f:
            d = json.load(f)
        new = {}
        for old, now, kind, x, y in d["replaced"]:
            new.setdefault(old.lower(), []).append((now, x, y))
        _list = [re.compile(p, re.I) for p, _ in d["stays"]], new
    return _list


NUMBER = re.compile(r"\(([^()]*\d[^()]*)\)\s*$|^(BLM \d{3,5}|\d{4,5}):|#\s*(\d+[a-z]?)\s*$|\s(\d{3,6}[a-z]?)$", re.I)


def number(name, kind):
    """What still tells a road or trail apart when its name goes: its number ("NF 642", "BLM 4532", "Trail 137"), or the part of the name without the slur."""
    m = NUMBER.search(name)
    n = m and (m[1] or m[2])
    if m and not n:
        n = f"{'Trail' if 'trail' in (kind + ' ' + name).lower() else 'Road'} {m[3] or m[4]}"
    if m and m[1] and re.fullmatch(r"\d+[a-z]?", m[1], re.I):
        n = f"{'Trail' if 'trail' in (kind + ' ' + name).lower() else 'Road'} {m[1]}"
    if not n and "," in name:
        n = next((t.strip() for t in name.split(",") if t.strip() and not SLUR.search(t)), None)
    return n if n and not SLUR.search(n) else None


ROADS = ("roads_added", "trails", "mvum_roads", "mvum_trails", "snow_trails", "routes")


def fair(name, kind="", at=None):
    """The name as the map may show it, None for none. kind: the layer, or the kind of a row in Search. at: [longitude, latitude] of the place."""
    if not name or not isinstance(name, str) or not (SLUR.search(name) or SQUAW.search(name)):
        return name
    stays, new = lists()
    if SQUAW.search(name) and at and kind not in ("mines", "burns", "Old mine or prospect", "Past wildfire"):      # a mine or a fire has its own name, not the creek's
        near = []
        for now, x, y in new.get(re.sub(r"\bsq_+", "Squaw", " ".join(name.split()), flags=re.I).lower(), ()):
            far = math.hypot((x - at[0]) * 111.3 * math.cos(math.radians(y)), (y - at[1]) * 111.1)
            if far <= NEAR:
                near.append((far, now))
        name = min(near)[1] if near else name
    left = name
    for s in stays:
        left = s.sub(" ", left)
    if not SLUR.search(left):
        return name
    aside = " ".join(re.sub(r"\s*\([^()]*\)", lambda m: "" if SLUR.search(m[0]) else m[0], name).split())      # "Yansing (Chinaman) Gulch Trail"
    if aside and not SLUR.search(aside):
        return aside
    return number(name, kind) if kind in ROADS or re.search(r"\b(road|trail|route)\b", kind, re.I) else None


def middle(g):
    """A point on the shape, for fair()."""
    c = g["coordinates"]
    while isinstance(c[0], (list, tuple)):
        c = c[len(c) // 2]
    return c[:2]
