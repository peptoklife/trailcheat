"""Do the words of a place in layers/permits.json, its switches and what the trip planner does with it say the same? (28 Dec 2026, after the same faults were found in three outside reviews)

    python3 tools/check_rows.py                     this copy; stops (exit 1) when it finds something
    python3 tools/check_rows.py --file <permits.json> [--since <older permits.json>]      another list; only the places that are new or changed since the older one

tools/test_rows.py holds the made-up cases. tools/check_permits.py tests each place by itself (days, links, lines); this one reads the sentences. It looks for
  1 shut     the words say closed, nobody may or must not be used, and the planner has no working "shut" for it. A sentence in "shut" must give its reason in one of the ways of REASON
  2 people   the kinds of visitor that the words name do not fit the switches (road, ride, trails, foot, bike) or the "who" of the closure
  3 days     the map's last day or day to look again is not the planner's: the closure needs the same last day; "look": that day (from the next day on the road is used last, with "check first");
             or "hand": 1 (stays closed until somebody has read that it is open), which words that say that no day is known, and speak of no season, need not repeat
  4 clash    two places, or two closures of one place, that say different things about one road, or words that send people down a road that another place closes
A place that is right as it is gets its reason in FINE, or in the row itself: "fine": {"people": "..."}.
Whether a road is really there, tools/check_shut.js says; what a page says, only a reader.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAYS = re.compile(r"\b(?:is|are|stays?|remains?) (?:also )?closed\b|\bclosed (?:to|from|for|until|every|all)\b|\bcloses\b|\b(?:may|must|can) not be (?:used|entered|crossed)\b|\bnot to use\b|\b(?:no ?one|nobody) may\b|"
                  r"\b(?:forbids?|prohibits?) (?:going|entering|entry|motor|vehicles|all)\b|\bkeeps? \w+ out\b|\bno entry\b|\boff limits\b|\bno (?:motor )?vehicles\b|\bprohibited\b", re.I)
# Hours, weather and lots: no day of a trip decides these, or they are not the way
PASSING = re.compile(r"\bsunset|sundown|sunrise|\bnight|\d ?[ap]\.?m\b|\bwhen (?:they|it|the trails|the page|the park decides)\b|\bwet\b|\bweather\b|\bsnow|\braces?\b|parking|\blots?\b|\bcampgrounds?\b|\bcliffs?\b|"
                     r"\bcamping\b|\balcohol\b|\bat the moment\b|\bdoes not say\b|\bfires?\b|\bfireworks\b|\bdrones?\b|\bThanksgiving\b|\bpets?\b|\bdogs?\b", re.I)
# Asides that do not weaken "closes the trails to walkers": the closure counts even when they stand beside it
ASIDE = re.compile(r"\bcamping\b|\bparking\b|\bpets?\b|\bdogs?\b|\bfires?\b|\balcohol\b", re.I)
# Why a "shut" may be a sentence: the way is not in the planner, no day decides it, another place has it, it is not about the way, or the order closes ground and names no road
REASON = {
    "not in our roads": re.compile(r"\bnot in our roads\b|\bnot among the (?:roads|trip planner)|\b(?:does|do) not have (?:this|a|that|the)\b|\bha(?:s|ve) no (?:line|road|trail)\b"),
    "no day decides it": re.compile(r"\bno day decides it\b"),
    "the same closure is at": re.compile(r"\b[Tt]he same closure is at ([a-z0-9-]+)\."),
    "not about the way": re.compile(r"\bnot about the way\b"),
    "names no road": re.compile(r"\bnames? no roads?\b|\bwithout a sure outline\b|\bno outline of it\b|\boutline is approximate\b"),
    "horses only": re.compile(r"\bhorses only\b"),
}
EVERYBODY = re.compile(r"\bto (?:everyone|everybody|the public|all people|all traffic|all use|all entry)\b|\b(?:nobody|no ?one) may (?!walk)|\bon foot(?: and by bicycle)?,? too\b|\bcloses? everyone out\b", re.I)
WALKERS = re.compile(r"\b(?:closed|closes?(?: (?:it|them|the(?: [\w-]+){1,3}))?) to (?:[\w ]+(?:, | and | or ))*(?:people on foot|walkers|hikers|everybody without a motor|everyone without a motor)\b|\bno (?:walkers|hikers|walking)\b|\b(?:nobody|no ?one) may walk\b", re.I)
CYCLISTS = re.compile(r"\bno (?:mountain )?(?:bikes|bicycles)\b|\b(?:closed|closes?(?: (?:it|them|the(?: [\w-]+){1,3}))?) to (?:[\w ]+(?:, | and | or ))*(?:bicycles|cyclists|bikes)\b|\bwithout a motor\b", re.I)
DRIVERS = re.compile(r"\bno motor vehicles\b|\bclosed to (?:all )?(?:motor )?vehicles\b", re.I)
ROADWAY = re.compile(r"\b(?:[Rr]oads?|[Dd]rive|[Hh]ighway|[Ss]treet|access road)\b")
CAMPERS = re.compile(r"\b[Nn]o camping\b|\bcamping is (?:not allowed|prohibited|forbidden)\b")
UNKNOWN = re.compile(r"\bno (?:opening |sure |end |exact |other )?(?:day|date|end)\b|\bgives? no\b|\buntil further notice\b|\bno opening\b|\bdoes not say (?:when|until|how long)\b|\bindefinite|\buntil (?:it is|they are|the \w+ is|the \w+ are) (?:repaired|fixed|rebuilt|safe)\b", re.I)
SEASONAL = re.compile(r"\b(?:winter|snow|season|spring|summer|usually|every year)\b", re.I)
WAY = re.compile(r"\b(?:by|take|takes|use|over|along|follow|via) ((?:[A-Z][\w’']+ ){1,3}(?:Road|Drive|Street|Trail|Highway))\b")
KINDS = {"all": {"foot", "bicycle", "motor"}, "motor": {"motor"}, "wheels": {"motor", "bicycle"}}

# Looked at and right as they are: {place: {what: why}}
FINE = {
    "gunnison-sage-grouse": {"people": "only Chance Gulch and Sapinero Mesa close to people on foot too, and they have chance-gulch-everyone and sapinero-mesa-everyone"},
    "signal-peak": {"people": "only The Ridge (Ridgeline in the planner), Rasta Gulch and Chicken Wing close to people on foot, and the third entry in its shut closes them to everyone"},
    "acadia-falcons": {"days": "in 2026 it closed on March 1; the days of 2027 are not known, so the planner warns from that day on"},
    "big-trees-south-grove": {"people": "the fire roads around the trails have no names here, and the park gives no outline: the words say them"},
    "gold-mountain-fire-trails": {"people": "the roads of the same order have gold-mountain-fire-roads"},
    "blue-sky": {"shut": "the road itself is mount-blue-sky-road, with its closure"},
    "fossil-creek": {"people": "the roads there have fossil-creek-roads"},
    "west-fork": {"people": "only a hiking trail is closed: Forest Road 231 is where the closed ground ends"},
    "dunes-south": {"shut": "the court names an amount, not a place, and the words say that this map does not know which"},
    "dunes-north": {"shut": "the court names an amount, not a place, and the words say that this map does not know which"},
    "prospect-ohv": {"shut": "about 10 days in October that the agency does not name"},
    "pusch-ridge": {"shut": "closes the ground off the trails, and the planner stays on them"},
    "silver-lake-shore": {"shut": "the water\u2019s edge, where the planner has no road"},
    "west-mojave-county-roads": {"shut": "the closed tracks beside these open roads are told, and closed on BLM\u2019s own list"},
}


def sentences(text):
    return [s for s in re.split(r"(?<=[.;:]) (?=[A-Z0-9])", text) if s]


def clauses(t):
    """The parts of a sentence that each close something of their own: "forbids motor vehicles from sunset to sunrise, and closes the trails to walkers"."""
    out = []
    for c in re.split(r"(?:,|;)? (?:and|but) (?=(?:it |they |the [\w ]{1,30} |nobody |no one |also )?(?:closes?|closed|is closed|are closed|forbids?|may)\b)|; ", t):
        if out and not SAYS.search(out[-1]) and not WALKERS.search(out[-1]):          # "The water and the 50 feet above it are closed": one part
            out[-1] += " and " + c
        else:
            out.append(c)
    return out


def passing(c):
    return bool(PASSING.search(ASIDE.sub("", c) if WALKERS.search(c) or CYCLISTS.search(c) else c))


def told(h):
    """Who gets the words of a place: taps on hiking trails and on lines for motors, and trips (about() and goes() in js/permits.js)."""
    out = set()
    if not h.get("ride"):
        out |= {"trail", "foot", "bicycle"}
    else:
        out |= {"line", "motor"} | ({"trail", "foot", "bicycle"} if h.get("foot") else set()) | ({"trail", "bicycle"} if h.get("bike") else set()) | ({"trail"} if h.get("lines") else set())
    return out | ({"motor"} if h.get("road") else set()) | ({"trail", "line", "foot", "bicycle", "motor"} if h.get("ground") else set())


def kinds(s):
    who = s.get("who")
    return KINDS[who] if isinstance(who, str) else {("motor" if k not in ("foot", "bicycle") else k) for k in who or []}


def meet(a, b):
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def boxes(s, h):
    return s.get("in") or h.get("parts") or [h["box"]]


def words(h):
    return " ".join(r[1] for r in h["rules"])


def bare(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower().replace("’", "").replace("'", "")).strip().replace(" trl", " trail")


def beside(h, hikes):
    """Other places that tell the same closure to other visitors: "twin", the same id at the front, or the same words at the same spot."""
    first = lambda x: x.get("twin") or x["id"]
    return [x for x in hikes if x is not h and meet(x["box"], h["box"]) and (first(x) == first(h) or x["rules"] == h["rules"] or (x["id"].startswith(h["id"] + "-") or h["id"].startswith(x["id"] + "-")) and x["link"] == h["link"])]


def shut(h, ids):
    s, closed = h.get("shut"), [r for r in h["rules"] if r[0] == "Closed"]
    if isinstance(s, str):
        m = REASON["the same closure is at"].search(s)
        if m and not (m.group(1) in ids and isinstance(ids[m.group(1)].get("shut"), list)):
            yield f"its \"shut\" points to {m.group(1)}, which is no place with a closure for the planner"
        elif not any(p.search(s) for p in REASON.values()):
            yield f"something is closed, and \"shut\" is only a sentence without a reason that counts ({', '.join(REASON)}): {s}"
    elif s is None and not any(p.search(words(h)) for p in REASON.values()):
        for t in [t for r in h["rules"] if r[0] != "Night" for t in sentences(r[1]) if r in closed or SAYS.search(t)]:
            if any((SAYS.search(c) or WALKERS.search(c) or r_closed(h, t)) and not passing(c) for c in clauses(t)):
                yield f"the words close something and the planner knows nothing of it: {t}"
                break


def r_closed(h, t):
    return any(r[0] == "Closed" and t in r[1] for r in h["rules"])


def by_road(h):
    """The closures of a place, road by road: closures that share a name and ground are one road."""
    out = []
    for c in h["shut"]:
        for g in out:
            if any(set(c.get("on") or []) & set(d.get("on") or []) and any(meet(p, q) for p in boxes(c, h) for q in boxes(d, h)) or not c.get("on") and not d.get("on") and c["name"] == d["name"] for d in g):
                g.append(c)
                break
        else:
            out.append([c])
    return out


def speaks_of(t, group):
    """Does a sentence name this road? By a name the planner closes, or the closure's own name."""
    t = f" {bare(t)} "
    return any(f" {n} " in t for c in group for n in [bare(c["name"]), *map(bare, c.get("on") or [])] if n)


def people(h, hikes):
    here, said = told(h), words(h)
    for x in beside(h, hikes):
        here |= told(x)
    close = [t for r in h["rules"] for t in sentences(r[1]) if SAYS.search(t) or r[0] in ("Closed", "Night")]
    text = " ".join(close)
    everybody = any(EVERYBODY.search(t) for t in close)
    need = set()
    if everybody:
        need |= {"trail", "foot", "bicycle"} | ({"motor", "line"} if h.get("ride") or h.get("road") or ROADWAY.search(text) else set())
    need |= {"trail", "foot"} if WALKERS.search(said) else set()
    need |= {"trail", "bicycle"} if CYCLISTS.search(said) else set()
    need |= {"motor", "line"} if DRIVERS.search(said) else set()
    if CAMPERS.search(said) and h.get("ride"):
        need |= {"foot"}
    if h.get("road") and not h.get("ride") and (re.search(r"\bOff-[Rr]oad|\bATV|\bOHV|\briders?\b", said) or any(n == "*" or ROADWAY.search(n) for n in h["names"])):
        need |= {"line"}                       # a car trip is told, and a tap on the same road is not
    if not h.get("ride") and any(r[0] == "Road" for r in h["rules"]):
        need |= {"line", "motor"}
    names = {"trail": "a tap on a hiking trail", "line": "a tap on a road or motor trail (ride)", "foot": "a trip on foot", "bicycle": "a trip by bicycle", "motor": "a trip with a motor"}
    if need - here:
        yield "the words are for more visitors than get them; not told: " + ", ".join(names[k] for k in ("trail", "line", "foot", "bicycle", "motor") if k in need - here)
    if h.get("trails") and any(re.search(r"(?<!off-)\broads\b", t) and re.search(r"\b(closed|may not|must|needs?|only)\b", t) for t in sentences(said)) and h.get("ride") and not any(x for x in beside(h, hikes) if not x.get("trails")):
        yield "speaks of roads, and \"trails\" keeps it off every road"
    s = h.get("shut")
    if not isinstance(s, list):
        return
    groups = by_road(h)
    for t in [t for t in close if EVERYBODY.search(t)]:              # road by road: a firm closure of one road says nothing about the next
        named = [g for g in groups if speaks_of(t, g)]
        for g in named or [s]:
            firm = set().union(*(kinds(c) for c in g if not c.get("unsure")), set())
            weak = set().union(*(kinds(c) for c in g if c.get("unsure") and re.search(r"\b(walkers|bicycles|on foot|who)\b", c["unsure"])), set()) - firm
            gone = {"foot", "bicycle", "motor"} - firm - set().union(*(kinds(c) for c in g), set())
            if weak or gone:
                yield f"{g[0]['name']}: the words close it to everyone, and the planner " + ("is unsure about " + ", ".join(sorted(weak)) if weak else "lets through " + ", ".join(sorted(gone)))
    for t in [t for t in close if not EVERYBODY.search(t) and re.search(r"\bclose", t)]:          # here too road by road
        for g in [g for g in groups if speaks_of(t, g)] or [s]:
            out = set().union(*(kinds(c) for c in g), set())
            for kind, who, has in (("foot", "walkers", WALKERS), ("bicycle", "bicycles", CYCLISTS)):
                if has.search(t) and kind not in out:
                    yield f"{g[0]['name']}: the words close it to {who}, and the planner lets them through"
    if not everybody:
        firm = set().union(*(kinds(c) for c in s if not c.get("unsure")), set())
        if "foot" in firm and h.get("ride") and not h.get("foot") and "foot" not in here:
            yield "the planner closes it to walkers, and they are not told why (foot)"


def days(h):
    s = h.get("shut")
    if not isinstance(s, list):
        return
    open_ = [c for c in s if not (list(c.get("days") or []) + ["", ""])[1]]
    for r in [r for r in h["rules"] if r[0] == "Closed"]:
        first, last, *more = (r[2:] + ["", ""])[:max(2, len(r) - 2)]
        if last and more == ["look"]:
            for c in open_:
                if c.get("look") != last and not c.get("hand") and not c.get("usual") and (SEASONAL.search(r[1]) or not UNKNOWN.search(r[1])):
                    yield f"{c['name']}: from the day after {last} the map asks to check first, and the planner keeps it closed. Give it \"look\": \"{last}\", or \"hand\": 1 when it stays closed until somebody has read that it is open"
                    break
        elif last and not any((c.get("days") or ["", ""])[1] == last for c in s):
            yield f"the map ends it on {last}, the planner does not"
        elif not last:
            begins = [c for c in s if (c.get("days") or [""])[0] and not (c["days"][0][4:5] == "-" and c["days"][0] <= h["read"])]      # begun before we read it: closed on any day from here
            if begins and len(begins) == len(s) and len([x for x in h["rules"] if x[0] == "Closed"]) == 1:
                yield f"the map says closed on any day, and the planner only from {begins[0]['days'][0]}"
    for c in s:
        if c.get("look") and not any(r[3:] == [c["look"], "look"] for r in h["rules"]):
            yield f"{c['name']}: its day to look ({c['look']}) is not one of the map's"


def apart(a, b):
    """Two seasons of one road that never meet, or that follow each other."""
    (a1, a2), (b1, b2) = [((c.get("days") or ["", ""]) + ["", ""])[:2] for c in (a, b)]
    if not (a2 and b2) or len(a2) != len(b2) or not (a1 and b1):
        return False
    if len(a2) == 10:
        return a2 < b1 or b2 < a1
    on = lambda d, x, y: x <= d <= y if x <= y else d >= x or d <= y
    return not (on(a1, b1, b2) or on(b1, a1, a2))


def clash(h, hikes):
    mine = h.get("shut") if isinstance(h.get("shut"), list) else []
    for n, a in enumerate(mine):
        for x in hikes:
            if x["id"] < h["id"] or not isinstance(x.get("shut"), list) or not meet(h["box"], x["box"]):
                continue
            for m, b in enumerate(x["shut"]):
                if x is h and m <= n or not set(a.get("on") or []) & set(b.get("on") or []) or not kinds(a) & kinds(b):
                    continue
                if a.get("way") or b.get("way") or not any(p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3] for p in boxes(a, h) for q in boxes(b, x)):
                    continue                    # the lines of a place are its own stretch of the road
                if apart(a, b) or x is h and (a.get("days") or ["", ""]) != (b.get("days") or ["", ""]):
                    continue
                if (a.get("days") or ["", ""]) != (b.get("days") or ["", ""]) or bool(a.get("unsure")) != bool(b.get("unsure")):
                    yield f"{', '.join(sorted(set(a['on']) & set(b['on'])))}: closed in two ways, here {a.get('days')}{' unsure' if a.get('unsure') else ''} and at {x['id']} {b.get('days')}{' unsure' if b.get('unsure') else ''}"
    for t in sentences(words(h)):
        for road in WAY.findall(t):
            for x in hikes:
                near = [h["box"][0] - .1, h["box"][1] - .1, h["box"][2] + .1, h["box"][3] + .1]
                if x is not h and meet(near, x["box"]) and isinstance(x.get("shut"), list) and any(bare(road) in (c.get("on") or []) for c in x["shut"]) and not re.search(r"\bclosed\b", t):
                    yield f"sends people by {road}, which {x['id']} closes"


def look(hikes, only=None):
    """[(place, what, sentence)]"""
    ids, out = {h["id"]: h for h in hikes}, []
    for h in hikes:
        if only is not None and h["id"] not in only:
            continue
        fine = {**FINE.get(h["id"], {}), **(h.get("fine") or {})}
        for what, found in (("shut", shut(h, ids)), ("people", people(h, hikes)), ("days", days(h)), ("clash", clash(h, hikes))):
            if len(fine.get(what, "")) < 10:
                out += [(h["id"], what, s) for s in dict.fromkeys(found)]
    return out


def main():
    arg = lambda n: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None
    read = lambda f: json.load(open(f, encoding="utf-8"))["hikes"]
    hikes = read(arg("--file") or os.path.join(ROOT, "layers", "permits.json"))
    old = {h["id"]: h for h in read(arg("--since"))} if arg("--since") else None
    found = look(hikes, None if old is None else {h["id"] for h in hikes if h != old.get(h["id"])})
    for where, what, s in found:
        print(f"{where} [{what}]: {s}")
    gone = sorted(set(FINE) - {h["id"] for h in hikes})
    if gone and not arg("--file"):
        print("In FINE and not in the list:", ", ".join(gone))
    print(f"{len(hikes)} places, {len({f[0] for f in found})} to look at" if found else f"{len(hikes)} places: words, switches and planner say the same")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
