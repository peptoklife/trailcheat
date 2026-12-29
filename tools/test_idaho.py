#!/usr/bin/env python3
"""Idaho Parks' dates against the Forest Service's, on made-up lines and on real ones that a review asked for: python3 tools/test_idaho.py
Each machine is held against its own dates. Fewer days: the stricter. No day in common: "Sources disagree", dashed, never shut and never green."""
import sys

import idaho_parks as I

LINE = {"type": "LineString", "coordinates": [[-115, 45], [-115, 45.01]]}
YEAR = "01/01-12/31"
# what, class of this list, its dates, the Forest Service's record, and what comes out (None: gone or blank)
CASES = [
    ("8230 PALOUSE - OHV - KLAWA CR: the ATVs' dates are turned round", 8, {"motorcycle": "05/15-10/01", "atv": "11/05-05/01"}, {"symbol": "12", "motorcycle": "05/15-10/01", "atv": "05/15-10/01"},
     {"motorcycle": "05/15-10/01", "atv": "05/15-10/01", "doubt": "au"}),
    ("8230, the piece where both have the same dates", 8, {"motorcycle": "05/15-10/01", "atv": "11/05-05/01"}, {"symbol": "12", "motorcycle": "05/15-10/01", "atv": "11/05-05/01"},
     {"motorcycle": "05/15-10/01", "atv": "11/05-05/01", "doubt": None}),
    ("105 TEEPEE GULCH: exactly the rest of the year", 10, {"motorcycle": "11/05-09/18"}, {"symbol": "10", "motorcycle": "09/19-11/04"}, {"motorcycle": "09/19-11/04", "doubt": "m"}),
    ("7641 STANLEY LAKE INLET: no motor vehicles, a real no", 0, {}, {"symbol": "10", "motorcycle": "05/01-11/30"}, {"motorcycle": None, "doubt": None}),
    ("one machine's shorter season does not shorten the other's", 8, {"motorcycle": "06/01-09/30", "atv": "07/01-09/30"}, {"symbol": "8", "motorcycle": "05/01-11/30", "atv": "05/01-11/30"},
     {"motorcycle": "06/01-09/30", "atv": "07/01-09/30", "doubt": None}),
    ("a machine without dates of its own takes those of the others", 6, {"jeep": "06/01-09/30"}, {"symbol": "2", "car": YEAR, "atv": YEAR}, {"car": "06/01-09/30", "atv": "06/01-09/30", "doubt": None}),
    ("a class that shuts ATVs out stays a no", 10, {"motorcycle": "05/01-11/30"}, {"symbol": "12", "motorcycle": "05/01-11/30", "atv": "05/01-11/30"}, {"motorcycle": "05/01-11/30", "atv": None, "doubt": None}),
    ("UTVs have fewer days than ATVs", 19, {"utv": "07/01-08/31", "atv": "05/01-11/30", "motorcycle": "05/01-11/30"}, {"symbol": "12", "atv": "05/01-11/30", "motorcycle": "05/01-11/30"},
     {"atv": "05/01-11/30", "motorcycle": "05/01-11/30", "doubt": "u"}),
    ("words for the wide ones only", 2, {"auto": "05/01-11/30", "jeep": "05/01-11/30", "utv": 'OHVs over 50" prohibited', "atv": "05/01-11/30", "motorcycle": "05/01-11/30"},
     {"symbol": "2", "car": "05/01-11/30", "atv": "05/01-11/30", "motorcycle": "05/01-11/30"}, {"car": "05/01-11/30", "atv": "05/01-11/30", "doubt": "u"}),
    ("the same dates", 8, {"motorcycle": "05/01-11/30", "atv": "05/01-11/30"}, {"symbol": "8", "motorcycle": "05/01-11/30", "atv": "05/01-11/30"}, {"atv": "05/01-11/30", "doubt": None, "differ": None}),
]


def run(kind, dates, record):
    j = I.Join("/nonexistent", (-115.1, 44.9, -114.9, 45.1))
    j.rows = [{"properties": {"kind": kind, "who": "Forest Service", "id": "331", **dates}, "geometry": LINE}]
    j.lay(j.grid, LINE["coordinates"], 0)
    f = {"properties": {"id": "331", "name": "Test", **record}, "geometry": LINE}
    j.mvum(f)
    return f["properties"]


wrong = 0
for what, kind, dates, record, want in CASES:
    got = run(kind, dates, record)
    if any((got.get(k) or None) != v for k, v in want.items()) or got.get("doubt") and "Ask the ranger district" not in got.get("differ", ""):
        wrong += 1
        print("WRONG:", what, "\n  want", want, "\n  got ", got)
WORDS = [("#102 Rim (Bike Only)", "Non-motorized Bike-only route, parallel to the Pedestrian-only Rim Trail.", True), ("#46 Sideshow (Bike Only)", "Seasonal, downhill-only", True), ("Loop (Foot only)", None, True), ("Loop", "Shared non-motorized use", True),
         ("Deer Creek", "Becomes non-motorized before lake.", False), ("Wagonbox Springs", "Trail open to all vehicles, become restricted to non-motorized uses at ~MM 0.5.", False), ("Jimmy Smith OHV", "Original trail retained as non-motorized.", False),
         ("8th St Motorcycle", "Connects to # 42 (Non-Motorized), #6 (Motorized)", False), (None, "Motorized limited to UTV [max width not stated] or smaller and non-motorized use", False)]
for name, said, want in WORDS:
    if I.no_motors(name, said) != want:
        wrong += 1
        print("WRONG: no motors by its own words", name, said)
print("Idaho Parks' dates:", len(CASES) - wrong, "of", len(CASES), "cases right")
sys.exit(1 if wrong else 0)
