"""What "shut" in layers/permits.json must be, and when each closure without an end must be read again.

The trip planner (js/plan-worker.js, "Closures") leaves a road out on the days a rule closes it. It cannot read the rule's sentence, so every place
with a "Closed" rule says by hand what the words mean: "shut" is a list of closures, or one sentence why the planner does nothing.
  name    what is closed, for people              who    "all", "motor", "wheels" (motors and bicycles) or a list of ways to travel
  on      exactly these names or numbers          way 1  only along the lines in "way" of the place     in  only inside these boxes     not  never these names
  days    [first, last] as in the rule; an empty or missing last one: no end is known, and it stays closed until somebody has read that it is open
  late 1  a yearly closure that can go on after its last day ("until the road is dry"; "dry" or "longer" in the rule): used last for 93 days after it
  usual   the day by which the agency itself says it usually opens or plans to ("late May or June": June 30): from then on used last, with "check first"
  unsure  a sentence: why the words do not settle who, where or when. Used last and said, never left out
A road is left out only by its name or number: an outline alone would close the open roads in it, so it is always "unsure".
tools/check_permits.py calls wrong(), tools/check_first.py calls due(); tools/check_shut.js tests the same against the planner's roads.
"""
import datetime
import re

KINDS = ("car", "utv", "atv", "motorcycle", "bicycle", "foot")
FIELDS = {"name", "who", "days", "late", "usual", "way", "on", "not", "in", "unsure"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
ONCE, YEARLY = r"\d{4}-\d\d-\d\d", r"\d\d-(\d\d|sat1|sun1)"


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
        return not day or day.endswith(("sat1", "sun1")) or bool(datetime.date.fromisoformat(day if len(day) > 5 else "2028-" + day))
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
        if not (s.get("on") or s.get("in") or s.get("way")):
            bad("says nowhere what is closed (on, in or way)")
        if s.get("way", 1) != 1 or s.get("way") and not h.get("way"):
            bad("way is 1, and the place needs its lines")
        if not (s.get("on") or s.get("unsure")):
            bad("an outline or a line alone never leaves a road out: name the roads (on), or say why it is unsure")
        for b in s.get("in", []):
            if not (len(b) == 4 and b[0] < b[2] and b[1] < b[3] and b[0] <= h["box"][2] and b[2] >= h["box"][0] and b[1] <= h["box"][3] and b[3] >= h["box"][1]):
                bad("a box that is empty or beside the place")
        if h.get("not") and not (s.get("on") or s.get("not")):
            bad("the place leaves some names out (not), and this outline does not")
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
