#!/usr/bin/env python3
"""What fetch_mvum.py makes of a trail when the Forest Service has a newer record of it that has no line: made-up records, no network.

    python3 tools/test_later.py
"""
import json
import os
import sys
import urllib.parse

os.environ.setdefault("AREA", "paonia")
import fetch_mvum as m      # noqa: E402
import fetch_roads          # noqa: E402

ALL = "01/01-12/31"
FIELD = {"car": "passengervehicle", "jeep": "highclearancevehicle", "wide": "fourwd_gt50", "moto": "motorcycle", "atv": "atv"}


def rec(n, symbol="17", bmp=0, emp=2, id="1", name="TEST", forest="Test National Forest", **days):
    p = {"objectid": n, "id": id, "name": name, "forestname": forest, "bmp": bmp, "emp": emp, "symbol": symbol, "mvum_symbol_name": "Rule, " + ("Yearlong" if symbol in m.SEASONAL else "Seasonal")}
    for k, v in days.items():
        p[FIELD[k] + "_datesopen"] = v
        p[FIELD[k] + ("inches" if k == "wide" else "")] = "open"
    return p


HLC, NC, KIRBY = m.HLC, "National Forests in North Carolina", "05/01-10/31"
# what it shows, the drawn record, the records without a line, what must come out: symbol, dates of cars, motorcycles, ATVs, and whether the popup says that records differ
CASES = [
    ("no other record", rec(5, moto=KIRBY, atv=KIRBY), [], ("17", "", KIRBY, KIRBY, False)),
    ("a newer one says the same", rec(5, moto=KIRBY), [rec(9, moto=KIRBY)], ("17", "", KIRBY, "", False)),
    ("the same days written in two pieces", rec(5, moto="12/01-10/14"), [rec(9, moto="01/01-10/14,12/01-12/31")], ("17", "", "12/01-10/14", "", False)),
    ("fewer days for one vehicle", rec(5, moto=KIRBY, atv=KIRBY), [rec(9, moto=KIRBY, atv="06/01-08/31")], ("17", "", KIRBY, "06/01-08/31", True)),
    ("more days: never added", rec(5, moto=KIRBY), [rec(9, moto=ALL)], ("17", "", KIRBY, "", False)),
    ("a vehicle more: never added", rec(5, moto=KIRBY), [rec(9, moto=KIRBY, atv=KIRBY)], ("17", "", KIRBY, "", False)),
    ("seasons that cross: the days of both", rec(5, atv="04/01-11/30"), [rec(9, atv="12/01-10/14")], ("17", "", "", "04/01-10/14", True)),
    ("seasons that never meet", rec(5, atv="04/01-05/31"), [rec(9, atv="07/01-08/31")], ("17", "", "", "", True)),
    ("over New Year", rec(5, atv="10/01-04/30"), [rec(9, atv="12/01-08/31")], ("17", "", "", "12/01-04/30", True)),
    ("a vehicle left out", rec(5, "5", car=ALL, jeep=ALL, moto=ALL, atv=ALL), [rec(9, "11", jeep=ALL, atv=ALL)], ("11", "", "", ALL, True)),
    ("all year becomes a season, and the route type with it", rec(5, "16", moto=ALL, atv=ALL), [rec(9, moto=KIRBY, atv=KIRBY)], ("17", "", KIRBY, KIRBY, True)),
    ("named as open, without dates: no other rule", rec(5, moto=KIRBY, atv=KIRBY), [rec(9, moto=KIRBY, atv="")], ("17", "", KIRBY, KIRBY, False)),
    ("no dates at all", rec(5, moto=KIRBY), [rec(9)], ("17", "", KIRBY, "", False)),
    ("words nobody can read", rec(5, moto=KIRBY), [rec(9, moto="when dry")], ("17", "", KIRBY, "", False)),
    ("an older one", rec(5, moto=KIRBY), [rec(3, moto="06/01-06/30")], ("17", "", KIRBY, "", False)),
    ("taken back by the newest", rec(5, moto=KIRBY), [rec(8, moto="06/01-06/30"), rec(9, moto=KIRBY)], ("17", "", KIRBY, "", False)),
    ("the newest counts, in any order", rec(5, moto=KIRBY), [rec(9, moto="06/01-06/30"), rec(8, moto=KIRBY)], ("17", "", "06/01-06/30", "", True)),
    ("another stretch", rec(5, moto=KIRBY), [rec(9, bmp=2, emp=5, moto="06/01-06/30")], ("17", "", KIRBY, "", False)),
    ("a sliver of it", rec(5, moto=KIRBY), [rec(9, bmp=1.9, emp=5, moto="06/01-06/30")], ("17", "", KIRBY, "", False)),
    ("less than half of it: the stricter, for all", rec(5, moto=KIRBY), [rec(9, bmp=1.2, emp=5, moto="06/01-06/30")], ("17", "", "06/01-06/30", "", True)),
    ("two newer ones, each for its half", rec(5, "16", moto=ALL), [rec(8, bmp=1.1, moto="06/01-06/30"), rec(9, emp=1.1, moto=ALL)], ("17", "", "06/01-06/30", "", True)),
    ("the end of February", rec(5, atv=ALL), [rec(9, atv="01/01-02/28")], ("17", "", "", "01/01-02/28", True)),
    ("a vehicle of 50 inches or less left out: the width stays", rec(5, moto=KIRBY, atv=KIRBY), [rec(9, "12", atv=KIRBY)], ("17", "", "", KIRBY, True)),
    ("the 29th of February, taken away", rec(5, atv="01/01-02/29"), [rec(9, atv="01/01-02/28")], ("17", "", "", "01/01-02/28", True)),
    ("the same dates, but only 50 inches wide", rec(5, "11", moto=ALL, atv=ALL), [rec(9, "16", moto=ALL, atv=ALL)], ("16", "", ALL, ALL, True)),
    ("only for motorcycles now", rec(5, "16", moto=ALL, atv=ALL), [rec(9, "9", moto=ALL, atv=ALL)], ("9", "", ALL, ALL, True)),
    ("a season without its dates", rec(5, "16", moto=ALL, atv=ALL), [rec(9, "17", moto=ALL, atv=ALL)], ("17", "", ALL, ALL, True)),
    ("the 29th of February in its own piece", rec(5, atv="01/01-02/28,02/29-03/31"), [rec(9, atv="01/01-02/28,03/01-03/31")], ("17", "", "", "01/01-02/28,03/01-03/31", True)),
    ("looked up, but the route type has changed since", rec(5, "9", id="186", name="NORTH FORK WALDON TERRA", forest=HLC, moto=ALL, atv=ALL), [], ("9", "", ALL, ALL, False)),
    ("wider than the line's record: never added", rec(5, "16", moto=ALL, atv=ALL), [rec(9, "11", moto=ALL, atv=ALL)], ("16", "", ALL, ALL, False)),
    ("dates that become those of the looked-up record only after the comparison", rec(5, id="282", name="OLD BEAVER WILLOW", forest=HLC, atv="03/01-11/30", moto="03/01-11/30"),
     [rec(9, id="282", name="OLD BEAVER WILLOW", forest=HLC, atv="04/01-11/30", moto="04/01-11/30")], ("17", "", "04/01-11/30", "04/01-11/30", True)),
    ("looked up: the map gives a season", rec(5, "17", id="714", name="MOOSE BOTTLE", forest=HLC, moto=ALL, atv=ALL), [], ("17", "", "12/01-08/31", "12/01-08/31", False)),
    ("another forest", rec(5, moto=KIRBY), [rec(9, forest="Other", moto="06/01-06/30")], ("17", "", KIRBY, "", False)),
    ("another name", rec(5, moto=KIRBY), [rec(9, name="OTHER", moto="06/01-06/30")], ("17", "", KIRBY, "", False)),
    ("looked up: the map's dates", rec(5, "16", id="186", name="NORTH FORK WALDON TERRA", forest=HLC, moto=ALL, atv=ALL), [rec(9, "12", id="186", name="NORTH FORK WALDON TERRA", forest=HLC, moto=ALL, atv="07/01-10/14")],
     ("17", "", "07/01-10/14", "07/01-10/14", False)),
    ("looked up: the map agrees with the line", rec(5, "11", id="MTR3610470", name="MTR3610470", forest=m.WINEMA, jeep=ALL, atv=ALL), [rec(9, "12", id="MTR3610470", name="MTR3610470", forest=m.WINEMA, jeep=ALL, atv="06/01-10/31")],
     ("11", "", "", ALL, False)),
    ("looked up, but the drawn record has changed since: the rule for all others", rec(5, id="282", name="OLD BEAVER WILLOW", forest=HLC, atv="05/01-11/30"), [rec(9, id="282", name="OLD BEAVER WILLOW", forest=HLC, atv="12/01-10/14")],
     ("17", "", "", "05/01-10/14", True)),
    ("Wayehutta", rec(5, id="TRW10", name="Blanton Branch", forest=NC, atv=ALL), [], ("17", "", "04/01-12/15", "04/01-12/15", False)),
    ("the Wayne", rec(5, forest=m.WAYNE, moto="04/15-12/15", atv="04/15-12/15"), [rec(9, "12", forest=m.WAYNE, moto="04/04-12/07", atv="04/04-12/07")], ("17", "", "04/07-11/30", "04/07-11/30", True)),
    ("the Wayne, and a newer record that is stricter", rec(5, forest=m.WAYNE, moto="04/15-12/15"), [rec(9, forest=m.WAYNE, moto="06/01-09/30")], ("17", "", "06/01-09/30", "", True)),
    ("the Wayne, with other dates in the data", rec(5, forest=m.WAYNE, moto="04/02-12/01"), [], ("17", "", "04/02-12/01", "", False)),
]


def service(url, *a):
    """A service that sends two records at a time, and may hold some back."""
    q = {k: v[0] for k, v in urllib.parse.parse_qs(url.split("?", 1)[1]).items()}
    if q.get("returnCountOnly"):
        return {"count": len(ROWS)}
    i = int(q["resultOffset"])
    return {"features": ROWS[:HELD][0 if TWICE and i == 2 else i:][:2]}


bad = 0
for what, p, others, want in CASES:
    before = json.dumps([p, others])
    q = m.against(p, others)
    c = m.classes(q)
    got = (str(q["symbol"]), c["car"], c["motorcycle"], c["atv"], bool(q.get("differ")))
    rule = "Seasonal" in q["mvum_symbol_name"]
    if got != want or rule == (got[0] in m.SEASONAL) or json.dumps([p, others]) != before:
        bad += 1
        print("WRONG", what, "\n   got ", got, q["mvum_symbol_name"], "\n   want", want)

fetch_roads.get = service
ROWS = [{"properties": {"objectid": n}, "geometry": g} for n, g in ((1, None), (2, {"type": "LineString"}), (3, None), (4, None), (5, None))]
HELD, TWICE = 9, False
if [p["objectid"] for p in m.without_line([rec(1)])] != [1, 3, 4, 5]:
    bad += 1
    print("WRONG the records without a line, over several pages")
for HELD, TWICE, what in ((3, False, "is too short"), (9, True, "brings one page twice")):
    try:
        m.without_line([rec(1)])
        bad += 1
        print("WRONG an answer that", what, "must stop the tool")
    except SystemExit:
        pass
print(f"{len(CASES) + 3} cases, {bad} wrong")
sys.exit(bool(bad))
