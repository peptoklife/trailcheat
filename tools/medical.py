#!/usr/bin/env python3
"""Which places may carry the red medical cross: the rule of js/medical.js, read from there, so the builds and the map say the same.
Someone hurt follows that cross: it stands for hospitals, emergency rooms, urgent care and ordinary clinics, not for a spa with IV drips.

tagged() also reads OpenStreetMap's own tags, which the map does not have: they settle what a name leaves open.
Test: python3 tools/test_medical.py"""
import json
import math
import os
import re
import unicodedata

with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "js", "medical.js"), encoding="utf-8") as f:
    WORDS = json.loads(re.search(r"/\*WORDS\*/(.*?)/\*END\*/", f.read(), re.S).group(1))
RE = {k: re.compile(v, re.I | re.A) for k, v in WORDS.items()}      # re.A: \w and \b as in JavaScript
NEAR = 10       # miles, as in js/medical.js

# healthcare=* and healthcare:speciality=* that are no place for someone hurt. A tag speaks only where the name does not
NOT_CARE = {"alternative", "audiologist", "beauty", "blood_bank", "blood_donation", "chiropractic", "chiropractor", "cosmetic", "cosmetic_surgery", "counselling",
            "dentist", "dentistry", "dental", "diagnostic_radiology", "dialysis", "fertility", "hospice", "laboratory", "massage", "medical_imaging", "nutrition_counselling",
            "occupational_therapist", "optometrist", "optometry", "orthodontics", "osteopathy", "acupuncture", "naturopathy", "homeopathy", "physiotherapist", "physiotherapy",
            "plasma_donation", "plastic_surgery", "podiatrist", "psychiatry", "psychotherapist", "radiology", "rehabilitation", "sample_collection", "speech_therapist",
            "speech_therapy", "occupational_therapy", "massage_therapy", "natural_medicine", "physical_therapy", "child_psychiatry", "psychology", "addiction", "behavior", "physiatry", "abortion", "behavioral_health", "addiction_medicine", "vaccination", "vaccination_centre", "ophthalmology", "weight_loss", "medical_spa"}
NO_DOCTOR = {"acupuncture", "chiropractic", "chiropractor", "dentist", "dentistry", "massage", "naturopathy", "optometrist", "optometry"}
ONE_KIND = {"allergology", "cardiology", "dermatology", "endocrinology", "gastroenterology", "gynaecology", "hepatology", "nephrology", "neurology", "neurosurgery", "obstetrics",
            "oncology", "orthopaedics", "otolaryngology", "pain_medicine", "palliative", "podiatry", "proctology", "pulmonology", "rheumatology", "sleep_medicine", "surgery",
            "urology", "vascular_surgery", "wound_treatment", "midwife", "birthing_centre", "birthing_center"}
ORDINARY = {"general", "family_medicine", "general_practice", "internal", "internal_medicine", "community", "community_health", "paediatrics", "primary_care", "primary", "geriatrics"}
AT_ONCE = {"emergency", "emergency_medicine", "urgent", "urgent_care", "trauma", "accident_and_emergency"}


def plain(name):
    text = "".join(c for c in unicodedata.normalize("NFD", str(name or "")) if not 0x300 <= ord(c) <= 0x36F)
    return text.replace("\u2018", "'").replace("\u2019", "'")


def kind(name):
    """As kind() in js/medical.js, line by line: change them together."""
    n = plain(name)

    def has(k):
        return bool(RE[k].search(n))
    if not n or n == "Hospital or clinic":
        return "unsure"
    if has("animals"):
        return "never"
    if has("no_clinic") or has("never") and not has("rescue") and (has("teeth_eyes") or not has("rescue_now")):
        return "never"
    if has("now"):
        return "now"
    if has("rehab_hospital"):
        return "never"
    if has("hospital"):
        return "special" if has("part") else "clinic" if has("outpatient") else "hospital"
    if has("rehab"):
        return "never"
    if has("rescue"):
        return "clinic"
    if has("special"):
        return "special"
    if has("clinic"):
        return "clinic"
    return "never" if has("weak") else "unsure"


def tagged(t):
    """What a place is by its own OpenStreetMap tags and its name: {"med": kind, "er": "yes" or "no" where it is on record}. None: no red cross.
    "med" is always written: it tells the map that this file needs no js/medical-records.json."""
    k = kind(t.get("name"))
    er = t.get("emergency") if t.get("emergency") in ("yes", "no") else None
    says = {w.strip().lower() for key in ("healthcare", "healthcare:speciality") for w in re.split("[;,]", t.get(key) or "")} - {"", "clinic", "hospital", "doctor", "center", "centre", "yes"}
    if RE["animals"].search(plain(t.get("name"))):
        return None
    if t.get("amenity") == "hospital" and er == "yes":
        k = "hospital"                       # an emergency room on record counts for more than any word in a name
    elif k == "unsure":
        if says & AT_ONCE or t.get("urgent_care") == "yes" or t.get("walk-in") == "yes":
            k = "now"
        elif says & ORDINARY:
            k = "clinic"
        elif says and says <= NOT_CARE:      # every one of them: a place with many departments is not judged by one
            k = "never"
        elif says and says <= NOT_CARE | ONE_KIND:
            k = "special"
        elif t.get("amenity") == "hospital":
            k = "hospital"
    elif k == "hospital" and er == "no" and says and says <= NOT_CARE:
        k = "special"                        # a hospital for the mind or for rehabilitation only; without the "no" it stays a hospital: a tag can be careless
    elif k == "clinic" and says and says <= NOT_CARE:
        k = "never" if says <= NO_DOCTOR else "unsure"      # a "Family Health Clinic" that is a dentist; else name and tags disagree: it stays, and the tap says so
    if k == "never":
        return None
    return {"med": k, **({"er": er} if er else {})}


def miles(a, b):
    return math.hypot((a[0] - b[0]) * 69.17 * math.cos(math.radians((a[1] + b[1]) / 2)), (a[1] - b[1]) * 69.05)


def sites(features):
    """The badges of an area without those that have no business under a red cross. A practice for one kind of illness stays only where
    no hospital, urgent care or ordinary clinic is within NEAR miles: in the country it may be the only doctor for an hour."""
    ours = [(f, f["properties"].get("med") or kind(f["properties"].get("name"))) for f in features if f["properties"].get("icon") == "siteMedical"]
    sure = [f["geometry"]["coordinates"] for f, k in ours if k in ("now", "hospital", "clinic")]
    gone = {id(f) for f, k in ours if k == "never" or k == "special" and any(miles(f["geometry"]["coordinates"], c) <= NEAR for c in sure)}
    return [f for f in features if id(f) not in gone]
