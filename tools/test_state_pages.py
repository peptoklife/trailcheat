"""The sentences on the state pages that come from the map's files, not from a hand.   python3 tools/test_state_pages.py"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_state_pages as B
import place_facts

n = bad = 0


def ok(what, right, got=""):
    global n, bad
    n += 1
    if not right:
        bad += 1
        print("WRONG", what, got)


def text_of(slug):
    with open(os.path.join(B.ROOT, slug, "index.html"), encoding="utf-8") as f:
        return f.read()


with open(os.path.join(B.ROOT, "layers", "areas.json")) as f:
    index = json.load(f)
everywhere = [{"id": "x", "box": [-180, -90, 180, 90], "states": ["CA"], "files": []}]
for code, s in B.STATES.items():
    ok(code + ": {away} and its list go together", ("{away}" in s["intro"]) == bool(s.get("away")))
    if s.get("away"):
        ok(code + ": nothing is away when all is covered", B.away(code, everywhere, 1) == "", B.away(code, everywhere, 1))
        ok(code + ": all is away on an empty map", all(w[1:] in B.away(code, [], 0) for w, _ in s["away"]), B.away(code, [], 0))
    says = B.closures([code])
    ok(code + ": closures", ("Closures and road conditions are not shown" in says) == (code not in B.shut_states() and code not in B.CLOSURES), says)
    ok(code + ": closures in the page", says in text_of(s["slug"]))
    ok(code + ": hunting", ("no hunting layer" in B.hunt_words([code])) != B.hunting(code))
ok("closures are found by where they are", {"AZ", "OR", "CO", "CA", "UT"} <= B.shut_states(), B.shut_states())
twins = [{"id": "a", "box": [0, 0, 1, 1], "states": ["CA", "NV"]}, {"id": "b", "box": [0, 0, 1, 1], "states": ["NV", "CA"]}, {"id": "c", "box": [1, 0, 2, 1], "states": ["NV"]}]
ok("one ground counts once", [[a["id"] for a in B.once(twins, c)] for c in ("CA", "NV", "")] == [["a", "c"], ["b", "c"], ["a", "c"]])
ok("wilderness names", [place_facts.wild_name(x) for x in ("Petrified Forest National Wilderness Area", "Beaver Dam", "Mt. Hood", "Zion Wilderness")] ==
   ["Petrified Forest National Wilderness", "Beaver Dam Mountains Wilderness", "Mount Hood Wilderness", "Zion Wilderness"])
was = B.STATES["UT"]
for words, lots in (("The south is not on the map yet.", 0), ("Closures are not shown.", 0), ("There is no hunting layer here.", 0)):
    B.STATES["UT"] = {**was, "gaps": [words]}
    try:
        B.honest("UT", lots, 5)
        ok("a hand-written sentence stops the build: " + words, False)
    except SystemExit:
        ok("", True)
B.STATES["UT"] = was
for code, lots, change in (("UT", 3, {"lots": "No parcel layer was found."}), ("CO", 0, {"gaps": ["The state’s hunting units are missing."]})):
    was = B.STATES[code]
    B.STATES[code] = {**was, **change}
    try:
        B.honest(code, lots, 5)
        ok("the build stops: " + str(change), False)
    except SystemExit:
        ok("", True)
    B.STATES[code] = was
# The pages themselves
for code, s in B.STATES.items():
    text = text_of(s["slug"])
    ok(s["slug"] + ": a word left open", "{away}" not in text and "Wilderness Wilderness" not in text and "Wilderness Area Wilderness" not in text)
    count = int((re.search(r"<summary>All (\d+) map squares", text) or [0, 1])[1])
    ok(s["slug"] + ": the number of squares is the number of rows", count == len(re.findall(r'<a href="/map#go=[a-z0-9]+"><b>', text)), count)
print(f"state pages: {n - bad} of {n} right")
sys.exit(bool(bad))
