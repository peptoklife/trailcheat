#!/usr/bin/env python3
"""The red medical cross in the builds (medical.py): the same cases as tools/test_medical.js, and OpenStreetMap's tags.
    python3 tools/test_medical.py [more names.json]     with a list, both languages must say the same of every name in it"""
import json
import os
import shutil
import subprocess
import sys

import medical

HERE = os.path.dirname(os.path.abspath(__file__))
bad = n = 0


def ok(what, good, x=""):
    global bad, n
    n += 1
    if not good:
        bad += 1
        print("WRONG", what, x)


with open(os.path.join(HERE, "medical_cases.json"), encoding="utf-8") as f:
    CASES = json.load(f)
for k, names in CASES["kinds"].items():
    for name in names:
        ok(f"{k}: {name}", medical.kind(name) == k, medical.kind(name))
for tags, want in (
        ({"amenity": "hospital", "name": "St. Charles Bend", "emergency": "yes"}, {"med": "hospital", "er": "yes"}),
        ({"amenity": "hospital", "name": "General Hospital", "emergency": "no"}, {"med": "hospital", "er": "no"}),
        ({"amenity": "hospital", "name": "General Hospital"}, {"med": "hospital"}),
        ({"amenity": "hospital", "name": "Animal Hospital", "emergency": "yes"}, None),
        ({"amenity": "clinic", "name": "Kalologie IV Therapy"}, None),
        ({"amenity": "clinic", "name": "Glow", "healthcare:speciality": "dermatology"}, {"med": "special"}),
        ({"amenity": "clinic", "name": "Radiance", "healthcare": "alternative"}, None),
        ({"amenity": "clinic", "name": "Teton", "healthcare:speciality": "general;dermatology"}, {"med": "clinic"}),
        ({"amenity": "clinic", "name": "Family Health Clinic", "healthcare": "dentist"}, None),
        ({"amenity": "clinic", "name": "Franktown Family Medicine", "healthcare": "alternative"}, {"med": "unsure"}),
        ({"amenity": "hospital", "name": "Montevista Hospital", "healthcare:speciality": "psychiatry", "emergency": "no"}, {"med": "special", "er": "no"}),
        ({"amenity": "clinic", "name": "Vision Emergency Room", "emergency": "yes"}, {"med": "unsure", "er": "yes"}),
        ({"amenity": "hospital", "name": "Psychiatric Emergency Treatment Center", "healthcare:speciality": "psychiatry"}, {"med": "unsure"}),
        ({"amenity": "hospital", "name": "Shady Grove Medical Center", "emergency": "no", "healthcare:speciality": "psychiatry"}, {"med": "unsure", "er": "no"}),
        ({"amenity": "clinic", "name": "Desert Eye Hospital"}, {"med": "unsure"}),
        ({"amenity": "hospital", "name": "Todd Cancer Center"}, {"med": "unsure"}),
        ({"amenity": "clinic", "name": "Hana Holistic Medical Center"}, None),
        ({"amenity": "hospital", "name": "Desert Eye Hospital"}, {"med": "hospital"}),
        ({"amenity": "hospital", "name": "Harris Pain Center", "emergency": "yes"}, {"med": "hospital", "er": "yes"}),
        ({"amenity": "hospital", "name": "Vets Hospital", "emergency": "yes"}, {"med": "hospital", "er": "yes"}),
        ({"amenity": "clinic", "name": "Children's Hospital Clinic and Surgery Center", "urgent_care": "Mo-Fr 17:00-22:30"}, {"med": "now"}),
        ({"amenity": "clinic", "healthcare": "clinic"}, {"med": "unsure"}),
        ({"amenity": "clinic", "name": "Winder", "healthcare:speciality": "optometry;radiology;active_duty_sick_call"}, {"med": "unsure"}),
        ({"amenity": "clinic", "name": "Teton", "healthcare:speciality": "urgent"}, {"med": "now"})):
    ok(str(tags), medical.tagged(tags) == want, medical.tagged(tags))


def site(name, lng, **more):
    return {"properties": {"name": name, "icon": "siteMedical", **more}, "geometry": {"coordinates": [lng, 36]}}


left = [f["properties"]["name"] for f in medical.sites([site("General Hospital", -115), site("Pinnacle Orthopedics", -115.05), site("Mesa Orthopedics", -116), site("Desert Eye Clinic", -116), site("Blue Mesa", -115)])]
ok("in town a special practice goes, far out it stays", left == ["General Hospital", "Mesa Orthopedics", "Blue Mesa"], left)
if len(sys.argv) > 1 and shutil.which("node"):
    with open(sys.argv[1], encoding="utf-8") as f:
        names = json.load(f)
    js = json.loads(subprocess.check_output(["node", os.path.join(HERE, "test_medical.js"), sys.argv[1]]))
    wrong = [(a, b, medical.kind(a)) for a, b in zip(names, js) if b != medical.kind(a)]
    ok(f"both languages agree on {len(names)} names", not wrong, wrong[:20])
print(f"medical: {n - bad} of {n} right")
sys.exit(1 if bad else 0)
