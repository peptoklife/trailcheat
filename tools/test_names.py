#!/usr/bin/env python3
"""Checks of the name rules in roads.py, on names that are or were on the map: python3 tools/test_names.py"""
import roads

SITES = [("Halfway House", "siteCamp", False), ("Clackamas Lake Ranger House", "siteRanger", False), ("Warm Springs Ranger Cabin", "siteRanger", False),
         ("Orange Olsen Dwelling", "siteCabin", False), ("Foster Residence Campground", "siteCamp", False), ("Pelican Residence Building", "sitePicnic", True),
         ("Ranger's Residence", "siteRanger", True), ("9100 Laurel Glen Drive", "siteInfo", True)]
PLACES = [("Halfway House", True), ("Caretaker's House", True), ("House Rock", False), ("Ice House", False), ("Bear Creek Summer Home Area", False), ("Mountain Home", False)]
# name, as a road, as a trail (None: no name), in Search
LINES = [("697 Carr Ave Driveway", None, None, False), ("To Grandma's House", None, None, False), ("Barcellos Private Road", None, "Private trail", False),
         ("Private - Page and Miller", "Private Road", "Private trail", False), ("Private Road To Electric Lake 5371", "Private Road", "Private Road", False),
         ("Highlands Private", "Highlands Private", "Private trail", False), ("Old Lesamiz Trail (abandoned)",) + ("Old Lesamiz Trail (abandoned)",) * 2 + (False,),
         ("access from 3420 Toro Lane - approx location", None, None, False), ("■ Chert Road ■", "Chert Road", "Chert Road", True), ("♦", None, None, False),
         *[(n, n, n, True) for n in ("Road to 7000 Foot Camp Road", "Trail to Your Mom's House", "Private Idaho", "Private Hill Road", "Trout Creek Driveway 169", "4000 Foot Road", "20 Mule Team Drive",
                                     "700 East Circle", "House Rock Road", "Residence Club Drive", "La Garita Stock Driveway", "100 Acre Wood Lane")]]

for name, icon, want in SITES:
    assert roads.home(name, icon) == want, (name, icon)
assert roads.site_name("Pelican Residence Building", "sitePicnic") == "Picnic site" and roads.site_name("Halfway House", "siteCamp") == "Halfway House"
for name in ("Assured Home Health", "Comfort Keepers Home Care", "A Compassionate In-Home Care", "Pnrs Home Dialysis", "Phoenix Loyalty House", "Magic Valley Mobile Home Estates", "Four Winds Mobile Estates",
             "Missile Drive Manufactured Home Community", "W.O.W. cottage 3Bed 2Bath", "6th street house"):
    assert roads.lived_in(name), name
for name in ("Hines RV & Mobile Home Park", "Burton's Mobile Home & R.V. Park", "Alburgh Travel Trailer Park", "Mountain Home Health Clinic", "Mountain Home", "Homestead #2", "Halfway House", "Diamond Lake Trailer Court",
             "Clackamas Lake Ranger House", "Tamarisk Mobile Home Park & Campground (Cyclists Welcome)", "Ogden Rehabilitation Hospital", "Hospice of the Valley Inpatient Unit", "Hospice du Grand-Saint-Bernard", "Home Health Clinic", "Apartments Trailhead", "Sober Lake", None):
    assert not roads.lived_in(name), name
for name, want in [("Tin Can (Starker closed)", True), ("Plunger (abandoned?)", True), ("abandoned trail", True), ("Decommissioned NF-144", True), ("Abandoned Railroad Bed", False),
                   ("Abandoned Beaver Colony Boardwalk", False), ("abandoned road visible from air", False), ("Highlands Private", False), ("Bear Trail (closed to ATVs)", False)]:
    assert roads.closed_name(name) == want, name
for name, icon, want in [("Jeannette Prandi Children's Center", "siteMedical", True), ("West Oakland Middle School Health Center", "siteMedical", True), ("Berkeley Mental Health", "siteMedical", True),
                         ("UCSF Benioff Children's Hospital San Francisco", "siteMedical", False), ("Schoolhouse Campground", "siteCamp", False), ("Children's Forest Trailhead", "siteTrailhead", False),
                         ("National Children's Forest", "siteInfo", False), ("Terry Reilly Medical and Behavioral Health", "siteMedical", False), ("Banner Same-Day Care", "siteMedical", False),
                         ("Purgatory Jail", "siteFuel", True), ("Arizona Pain Treatment Centers", "siteMedical", False), ("CVCH Chelan Medical, Dental, & Behavioral", "siteMedical", False),
                         ('Sunrise Recovery', 'siteMedical', True), ('Center for Eating Disorders', 'siteMedical', True), ('Little Steps Child Care', 'siteInfo', True), ('Bright Start Preschool', 'siteInfo', True), ('Desert Autism Clinic', 'siteMedical', True), ('Mesa Nursing Home', 'siteMedical', True), ("East Valley Children's Center", 'siteMedical', True), ("Women's Health Clinic", 'siteMedical', True), ('Valley OB/GYN', 'siteMedical', True), ('Pregnancy Care Center', 'siteMedical', True), ('Arizona Fertility', 'siteMedical', True), ('Family Planning Clinic', 'siteMedical', True), ("Banner Women's Hospital", 'siteMedical', False), ('Encompass Health Rehabilitation Hospital', 'siteMedical', False), ('Summit Physical Therapy', 'siteMedical', False), ('Student Medical & Counseling Clinic', 'siteMedical', False), ('Radiation Therapy', 'siteMedical', False), ('One Medical Seniors', 'siteMedical', False), ('Seattle Cancer Treatment and Wellness Center', 'siteMedical', False), ('Snohomish County Radiation Treatment', 'siteMedical', False), ('Soldier Recovery Unit Health Clinic', 'siteMedical', False), ("Women's Emergency Center", 'siteMedical', False), ('Pioneer Women Monument', 'siteInfo', False), ("Women's Prison", 'siteInfo', True)]:
    assert roads.care(name, icon) == want, name
for name, want in PLACES:
    assert roads.home(name) == want, name
for name, road, trail, search in LINES:
    assert roads.public(name) == road, (name, roads.public(name))
    assert roads.public(name, True) == trail, (name, roads.public(name, True))
    assert roads.hidden(name) != search, name
import old_names      # noqa: E402
HERE = [-116.0857, 34.0266]
OLD = [      # the name, where, what the map shows. Both ways: a slur goes, and what only looks like one stays
    ("Negro Hill", HERE, None), ("North Fork Negro Creek", HERE, None), ("Negrohead Butte", HERE, None), ("NEGRO MT 1", HERE, None), ("Negro Tank", HERE, None), ("Black Negro", HERE, None),
    ("Chinaman Trail #137", HERE, None), ("Japs Valley Rd", HERE, None), ("Dead Injun Creek", HERE, None), ("Half Breed Creek", HERE, None), ("Nig Ridge Road", HERE, None),
    ("Yansing (Chinaman) Gulch Trail 6043", HERE, "Yansing Gulch Trail 6043"),
    ("Cerro Negro Loop", HERE, "Cerro Negro Loop"), ("Rio Negro", HERE, "Rio Negro"), ("Arroyo del Ojo Negro", HERE, "Arroyo del Ojo Negro"), ("Oro Negro Mining Co", HERE, "Oro Negro Mining Co"),
    ("Nachos and Negronis", HERE, "Nachos and Negronis"), ("Pali Wog", HERE, "Pali Wog"), ("Dagobah", HERE, "Dagobah"), ("Jasper Creek", HERE, "Jasper Creek"), ("Hanniggasse", HERE, "Hanniggasse"),
    ("Squaw Canyon", [-110.4362, 33.17], "Santa Teresa Canyon"), ("Sq___ Canyon", [-110.4362, 33.17], "Santa Teresa Canyon"), ("SQUAW CANYON", [-113.8931, 36.418], "Red Rock Canyon"),
    ("Squaw Canyon", HERE, "Squaw Canyon"), ("Squaw Canyon", None, "Squaw Canyon"), ("Squawk Lake", HERE, "Squawk Lake"),
]
for name, at, want in OLD:
    assert old_names.fair(name, at) == want, (name, old_names.fair(name, at))
print(f"names: {len(SITES) + len(PLACES) + len(LINES) + len(OLD) + 42} checks passed")
