"""Made-up places for tools/check_rows.py: the faults that outside reviews found and that it must name. python3 tools/test_rows.py"""
import check_rows

BOX = [0, 0, 1, 1]


def place(words, shut=None, kind="Closed", **more):
    h = {"id": "x", "names": ["A Road"], "box": BOX, "rules": [[kind, words]], "by": "x", "link": "x", "read": "2026-12-28", **more}
    return {**h, "shut": shut} if shut is not None else h


def one(who, on="a road", **more):
    return {"name": on, "who": who, "days": ["", ""], "on": [on], "in": [BOX], **more}


NIGHT = "From May 1 to November 30 the forest forbids motor vehicles on the White Sulphur OHV trails from sunset to sunrise, and closes the trails to walkers, bicycles and horses. No camping within 300 feet of them."
EVERY = ["foot", "bicycle"]
UNSURE = {"unsure": "It does not say whether walkers and bicycles are meant."}
TWO = "A Road is closed to everyone. B Road is closed to motor vehicles."
WALK = "A Road is closed to everyone. B Road is closed to walkers."
CASES = [
    ("White Sulphur as it was", place(NIGHT, None, "Season", ride=1, trails=1), {"shut", "people"}),
    ("White Sulphur, camping in the same sentence", place(NIGHT.replace(". No camping", ", with no camping"), None, "Season", ride=1, trails=1), {"shut", "people"}),
    ("White Sulphur, told and not closed", place(NIGHT, None, "Season", ride=1, trails=1, foot=1, bike=1), {"shut"}),
    ("White Sulphur, closed to bicycles only", place(NIGHT, [one(["bicycle"])], "Season", ride=1, trails=1, foot=1, bike=1), {"people"}),
    ("White Sulphur mended", place(NIGHT, [one(EVERY)], "Season", ride=1, trails=1, foot=1, bike=1), set()),
    ("hours alone", place("Closed to everyone from sunset to sunrise.", None, "Rule", ride=1, foot=1, bike=1), set()),
    ("two roads, each as told", place(TWO, [one("all"), one("motor", "b road")], ride=1, foot=1, bike=1), set()),
    ("the firm one is the other road", place(TWO, [one("motor"), one(EVERY, **UNSURE), one("all", "b road")], ride=1, foot=1, bike=1), {"people"}),
    ("the second road is closed to walkers and not to the planner", place(WALK, [one("all"), one("motor", "b road")], ride=1, foot=1, bike=1), {"people"}),
    ("the second road is closed to walkers in the planner too", place(WALK, [one("all"), one(["foot"], "b road")], ride=1, foot=1, bike=1), set()),
    ("the same road unsure for walkers", place("A Road is closed to everyone.", [one("motor"), one(EVERY, **UNSURE)], ride=1, foot=1, bike=1), {"people"}),
]
wrong = 0
for name, h, want in CASES:
    got = {f[1] for f in check_rows.look([h])}
    if got != want:
        wrong += 1
        print("WRONG", name, "got", check_rows.look([h]), "want", want)
print(f"rows: {len(CASES) - wrong} of {len(CASES)} cases right")
raise SystemExit(1 if wrong else 0)
