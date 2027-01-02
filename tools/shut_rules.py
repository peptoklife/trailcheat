"""What "shut" in layers/permits.json must be, and when each closure without an end must be read again.

The trip planner (js/plan-worker.js, "Closures") leaves a road out on the days a rule closes it. It cannot read the rule's sentence, so every place
with a "Closed" rule says by hand what the words mean: "shut" is a list of closures, or one sentence why the planner does nothing.
  name    what is closed, for people              who    "all", "motor", "wheels" (motors and bicycles) or a list of ways to travel
  on      exactly these names or numbers          way 1  only along the lines in "way" of the place     in  only inside these boxes     not  never these names
  line 1  with "way": every road that keeps to the line, whatever its name (only where no other road runs along it)
  shape 1 every road inside the outline of the place ("shape"), but not the highways through it: only where the words close all of them to "who"
  bare 1  with shape: only tracks and paths that no agency has a record of, and not along the lines in "clear"
  out     with shape: not inside these boxes, other people's land within a rough outline
  every 1 with shape: the highways in the outline too, whatever their class
  spare 1 with shape: you have looked at the highways inside, and they stay open. The planner does the same without it; tools/check_shut.js fails where an outline holds a highway
          and the row has neither every nor spare, nor its name in not (which frees the small roads of that name too)
  days    [first, last] as in the rule; an empty or missing last one: no end is known, and it stays closed until somebody has read that it is open
  late 1  a yearly closure that can go on after its last day ("until the road is dry"; "dry" or "longer" in the rule): used last for 93 days after it
  usual   the day by which the agency itself says it usually opens or plans to ("late May or June": June 30): from then on used last, with "check first"
  look    our own day to look again, the same as in the rule ("look" there): closed through that day, then used last with "check first"
  hand 1  no end is known: closed until somebody has read that it is open, also after the map's day to look again (tools/check_rows.py asks for one of the two)
  opens   {"week": [5, 6, 0], "also": ["2027-01-18"]}: the days of the week (0 is Sunday) and single days on which it may open when the weather allows.
          Needs "unsure", which is said on those days; on every other day it is closed
  only    {"week": [6, 0], "also": ["2027-05-31"]}: closed on these days of the week and single days only, within its days
  winter 1  with look: a closure of the winter, shut again from October 1 of the year of "look" until somebody has read the page anew
  unsure  a sentence: why the words do not settle who, where or when. Used last and said, never left out
"no name" among the names in on: the roads there without a name too, only along the lines in "way" in the boxes of "in" or in the outline ("shape"): these must lie wholly in the closed ground.
A road is left out only by its name or number, or along a line: an outline alone would close the open roads in it, so it is always "unsure" ("shape" is for words that close them all).
tools/check_permits.py calls wrong(), tools/check_first.py calls due(); tools/check_shut.js tests the same against the planner's roads.
"""
import datetime
import re

KINDS = ("car", "utv", "atv", "motorcycle", "bicycle", "foot")
FIELDS = {"name", "who", "days", "late", "usual", "way", "on", "not", "in", "unsure", "shape", "bare", "out", "look", "hand", "opens", "every", "spare", "line", "only", "winter"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
ONCE, YEARLY = r"\d{4}-\d\d-\d\d", r"\d\d-(\d\d|sat1|sun1|mon1|tue1)"


def fixed(day, year):
    """"09-mon1" (the first Monday of September) in this year: "09-06". sun1 is the day after the first Saturday, tue1 the day after the first Monday."""
    if not re.fullmatch(r"\d\d-[smt]\w+1", day):
        return day
    first, word = datetime.date(year, int(day[:2]), 1), day[3:]
    n = (5 if word[0] == "s" else 0) - first.weekday()
    return (first + datetime.timedelta(days=n % 7 + (word in ("sun1", "tue1")))).isoformat()[5:]


def holds(first, last, day, order=None):
    """Is this date inside two days of a rule, one time or every year? order: the last day of the order itself. No last day: always."""
    first, last = first or "", last or ""
    if not last or len(last) == 10:
        return first <= day and (not last or day <= last)
    if order and day > order:
        return False
    a, b, d = fixed(first, int(day[:4])), fixed(last, int(day[:4])), day[5:]
    return a <= d <= b if a <= b else d >= a or d <= b


SHUTS = re.compile(r"\b(is|are|stays?) closed\b|\bcloses?\b|^Closed\b|: closed\b|\bkeeps? \w+ out\b|\bprohibited\b|\b[Nn]o (motor )?vehicles\b")
SPAN = re.compile(rf"\b[Ff]rom ({'|'.join(MONTHS)}) (\d{{1,2}}) (?:to|through|until) ({'|'.join(MONTHS)}) (\d{{1,2}})\b(?!, \d{{4}}| \d)")


def silent(h, start):
    """The days on which a rule of the place shuts something and neither its alert nor what the planner goes by says so: a list of sentences.
    A rule shuts something when it is a "Closed" rule or its words close or keep somebody out. Also: days that the words name and the rule does not have."""
    out, rules, alert, shut = [], h["rules"], h.get("alert"), h.get("shut")
    shuts = [r for r in rules if len(r) > 3 and (r[0] == "Closed" or SHUTS.search(r[1]))]
    said = [a[1:] for a in alert] if isinstance(alert, list) else [[]] if alert else []
    said += [s.get("days") or [] for s in shut] if isinstance(shut, list) else []
    every = [(start + datetime.timedelta(days=n)).isoformat() for n in range(3 * 366)]
    order = lambda x: x[2] if len(x) > 2 and re.fullmatch(ONCE, x[2] or "") else None
    on = lambda x, d: holds(*(list(x) + ["", ""])[:2], d, order(x))
    for r in shuts:
        gap = [d for d in every if on(r[2:], d) and not any(on(x, d) for x in said)] if said else []
        if gap:
            out.append(f"on {gap[0]} and {len(gap) - 1} more days a rule shuts something ({r[1][:60]}...), and neither the alert nor \"shut\" says so")
    days = said + [r[2:] for r in shuts]
    for sentence in {x for r in rules for x in re.split(r"(?<=[.:;]) ", r[1])}:      # days that the words name and no rule, alert or closure has
        for m in SPAN.finditer(sentence):
            a, b = (datetime.date(2028, MONTHS.index(m.group(i)) + 1, int(m.group(i + 1))) for i in (1, 3))
            if re.search(r"\b(to|until) ", m.group(0)):
                b -= datetime.timedelta(days=1)              # "from January 1 to April 1": it may open on that day
            a, b = a.isoformat()[5:], b.isoformat()[5:]
            if SHUTS.search(sentence) and not re.search(r"rest of the year", sentence) and not all(any(on(x, d) for x in days) for d in every if holds(a, b, d)):
                out.append(f"its words say {m.group(0)}, and no rule, alert or \"shut\" has all of these days")
    return out


def spoken(day, words):
    """Do the words name this day ("2027-05-15" or "05-15"), or the one beside it ("open to October 31": closed from November 1)?"""
    if not re.fullmatch(r"(\d{4}-)?\d\d-\d\d", day or ""):
        return False
    d = datetime.date.fromisoformat(day if len(day) > 5 else "2027-" + day)
    near = [d + datetime.timedelta(days=n) for n in (-1, 0, 1)]
    return any(re.search(rf"\b{MONTHS[x.month - 1]} {x.day}\b", words) for x in near)


def real(day):
    """Is it a day of the calendar (or none)?"""
    try:
        return not day or day.endswith(("sat1", "sun1", "mon1", "tue1")) or bool(datetime.date.fromisoformat(day if len(day) > 5 else "2028-" + day))
    except ValueError:
        return False


def follows(b, a):
    """Does another closure of the same place begin on the day after this one ends?"""
    try:
        return datetime.date.fromisoformat("2027-" + b) + datetime.timedelta(days=1) == datetime.date.fromisoformat("2027-" + a)
    except ValueError:
        return False


def wrong(h):
    """What is wrong with the "shut" of a place: a list of sentences."""
    rules, shut, out = [r for r in h["rules"] if r[0] == "Closed"], h.get("shut"), []
    if shut is None:
        return ["has a closure, and no \"shut\": say what the trip planner must leave out, or in one sentence why nothing"] if rules else []
    if isinstance(shut, str):
        return [] if len(shut) > 20 and shut.endswith(".") else ["its \"shut\" is a sentence with the reason, or a list"]
    if not isinstance(shut, list) or not shut:
        return ["its \"shut\" is empty"]
    words = " ".join(r[1] for r in h["rules"])
    mine = [tuple((s.get("days") or ["", ""]) + [""])[:2] for s in shut]
    theirs = []
    for r in rules:                                         # what has no outline and no name cannot be left out: the trip says the words
        if re.search(r"\bfound no outline\b", r[1]):
            continue
        if len(r) > 4 and re.fullmatch(ONCE, r[4] or ""):
            out.append("a rule with the last day of its order: the planner does not know that day yet, so \"shut\" can only be a sentence")
        # days of the rule: one that is only our day to look again is no end
        if len(r) > 2:
            theirs.append((r[2], "" if r[4:] == ["look"] else r[3]))
            if theirs[-1] not in mine:
                out.append(f"the rule has the days {theirs[-1]}, and nothing in \"shut\" has them")
            elif r[4:] in (["dry"], ["longer"]) and not all(s.get("late") == 1 for s, m in zip(shut, mine) if m == theirs[-1]):
                out.append("the rule can go on after its last day, and \"shut\" does not say so (late)")
    for n, s in enumerate(shut):
        def bad(what):
            out.append(f"shut {n + 1}: {what}")
        if not isinstance(s, dict) or set(s) - FIELDS:
            bad("a field that the planner does not know")
            continue
        if not isinstance(s.get("name"), str) or not s["name"] or s["name"][-1] in ".,;":
            bad("a name for people, without a full stop")
        who = s.get("who")
        if not (who in ("all", "motor", "wheels") or isinstance(who, list) and who and set(who) <= set(KINDS)):
            bad("who: all, motor, wheels or a list of " + ", ".join(KINDS))
        if s.get("shape", 1) != 1 or s.get("shape") and not h.get("shape"):
            bad("shape is 1, and the place needs its outline")
        if s.get("bare", 1) != 1 or "bare" in s and (not s.get("shape") or s.get("every")):
            bad("bare is 1, goes with shape, and not with every")
        if s.get("every", 1) != 1 or s.get("every") and not s.get("shape"):
            bad("every is 1, and goes with shape")
        if s.get("spare", 1) != 1 or s.get("spare") and (not s.get("shape") or s.get("every")):
            bad("spare is 1, goes with shape, and not with every")
        if not (s.get("on") or s.get("in") or s.get("way") or s.get("shape")):
            bad("says nowhere what is closed (on, in or way)")
        if s.get("way", 1) != 1 or s.get("way") and not h.get("way"):
            bad("way is 1, and the place needs its lines")
        if s.get("line", 1) != 1 or s.get("line") and not s.get("way"):
            bad("line is 1, and goes with way")
        if not (s.get("on") or s.get("unsure") or s.get("shape") or s.get("line")):
            bad("an outline or a line alone never leaves a road out: name the roads (on), or say why it is unsure")
        if "out" in s and not (s.get("shape") and s["out"]):
            bad("out goes with shape, and holds boxes")
        for b in s.get("in", []) + s.get("out", []):
            if not (len(b) == 4 and b[0] < b[2] and b[1] < b[3] and b[0] <= h["box"][2] and b[2] >= h["box"][0] and b[1] <= h["box"][3] and b[3] >= h["box"][1]):
                bad("a box that is empty or beside the place")
        if h.get("not") and not (s.get("on") or s.get("not")):
            bad("the place leaves some names out (not), and this outline does not")
        if "no name" in (s.get("on") or []) and not (s.get("way") or s.get("in") or s.get("shape")):
            bad("roads without a name only along the lines of the place (way), in boxes (in) or in its outline (shape)")
        o = s.get("opens")
        if o is not None and not (isinstance(o, dict) and set(o) <= {"week", "also"} and s.get("unsure") and o.get("week") and all(n in range(7) for n in o["week"])
                                  and all(re.fullmatch(ONCE, x) and real(x) for x in o.get("also", []))):
            bad("opens is {\"week\": [0 to 6], \"also\": [days]}, with \"unsure\"")
        o = s.get("only")
        if o is not None and not (isinstance(o, dict) and set(o) <= {"week", "also"} and o.get("week") and all(n in range(7) for n in o["week"]) and all(re.fullmatch(ONCE, x) and real(x) for x in o.get("also", []))):
            bad("only is {\"week\": [0 to 6], \"also\": [days]}")
        if "winter" in s and not (s["winter"] == 1 and s.get("look")):
            bad("winter is 1, and goes with look")
        if s.get("look") and "winter" not in s and re.search(r"\bfor the winter\b|\bin (the )?winter\b|\bwinter season\b|\bfor the season\b", words):
            bad("a closure of the winter with a day to look: winter 1, or it stays open the next winter")
        if "unsure" in s and not (isinstance(s["unsure"], str) and s["unsure"].endswith(".")):
            bad("unsure is a sentence")
        a, b = mine[n]
        if len(s.get("days") or []) > 2 or not (re.fullmatch(f"({ONCE})?", a) and re.fullmatch(f"({ONCE})?", b) or re.fullmatch(YEARLY, a) and re.fullmatch(YEARLY, b)):
            bad("days are two of 2027-01-21 (either may be empty) or two of 01-21")
        elif not all(real(x) for x in (a, b, s.get("usual", ""))) or a[4:5] == "-" and b and b < a:
            bad("a day that is not in the calendar, or an end before the beginning")
        elif (a or b) and (a, b) not in theirs and not (spoken(b, words) if b else spoken(a, words)) and not any(follows(b, x) for x, _ in mine):
            bad(f"the words of the place do not name {b or a}")
        if "late" in s and not (s["late"] == 1 and re.fullmatch(YEARLY, b)):
            bad("late is 1, for a closure with a last day every year")
        if "hand" in s and (s["hand"] != 1 or b or s.get("look")):
            bad("hand is 1, for a closure without an end or a day to look")
        if "look" in s and (b or not any(r[3:] == [s["look"], "look"] for r in h["rules"])):
            bad("look is the day to look again of the rule, for a closure without an end")
        if "usual" in s:
            if b or not re.fullmatch(ONCE, s["usual"]) or not h["read"] < s["usual"]:
                bad("usual is a day after the one we read it, for a closure without an end")
            elif (datetime.date.fromisoformat(s["usual"]) - datetime.date.fromisoformat(h["read"])).days > 330:
                bad("usual is more than a year away")
            elif not re.search(r"\b(usual|usually|typically|generally|normally|expects?|planned|plans|aims|on average|to (early|mid|late))\b", words, re.I):
                bad("usual needs the agency's own word on when it opens, and the place has none")
            elif not re.search(MONTHS[int(s["usual"][5:7]) - 1] + (r"|Memorial Day" if s["usual"][5:7] == "05" else ""), " ".join(r[1] for r in rules)):
                bad("usual is in a month that the rule does not name")
    return out


def due(hikes):
    """The closures that stay until somebody has read that the road is open: [(id, day to read the page again, link)], the first ones first.
    The day is two weeks before the usual opening or our own day to look, and never more than 90 days after the last reading."""
    out = []
    for h in hikes:
        if not isinstance(h.get("shut"), list):
            continue
        ends = [s for s in h["shut"] if not (list(s.get("days") or []) + ["", ""])[1]]
        if not ends:
            continue
        early = lambda day: (datetime.date.fromisoformat(day) - datetime.timedelta(days=14)).isoformat()
        days = [(datetime.date.fromisoformat(h["read"]) + datetime.timedelta(days=90)).isoformat()]
        days += [early(s["usual"]) for s in ends if s.get("usual")]
        days += [early(r[3]) for r in h["rules"] if r[0] == "Closed" and r[4:] == ["look"] and re.fullmatch(ONCE, r[3] or "")]
        week = (datetime.date.fromisoformat(h["read"]) + datetime.timedelta(days=7)).isoformat()
        out.append((h["id"], max(min(days), week), h["link"]))
    return sorted(out, key=lambda x: x[1])
