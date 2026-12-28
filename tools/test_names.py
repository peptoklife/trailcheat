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
import json      # noqa: E402
import os      # noqa: E402
import old_names      # noqa: E402
HERE = [-116.0857, 34.0266]
OLD = [      # the name, its kind, where, what the map shows. Both ways: a slur goes, and what only looks like one stays
    ("Negro Hill", "Summit", HERE, None), ("North Fork Negro Creek", "creeks", HERE, None), ("Negrohead Butte", "Summit", HERE, None), ("Negro Tank", "lakes", HERE, None), ("Black Negro", "mines", HERE, None),
    ("NEGRO MT 1", "mvum_trails", HERE, None), ("Japs Valley Rd", "roads_added", HERE, None), ("Dead Injun Creek", "creeks", HERE, None), ("Half Breed Creek", "creeks", HERE, None), ("Nig Ridge Road", "Road or street", HERE, None),
    ("Negro Spring Number 1", "springs", HERE, None), ("Negro Creek 5454", "creeks", HERE, None),
    ("Chinaman Trail #137", "trails", HERE, "Trail 137"), ("Negro Creek Trail 612", "Hiking trail", HERE, "Trail 612"), ("Darkey Creek Trail (5251)", "routes", None, "Trail 5251"), ("Chinaman Hat Road (NF 642)", "routes", None, "NF 642"),
    ("BLM 4532: Negro Canyon Road", "trails", HERE, "BLM 4532"), ("Negro Creek Spur Road (BLM 32-4-12.1)", "routes", None, "BLM 32-4-12.1"), ("Backcountry Camp 32, Injun Creek Access", "trails", HERE, "Backcountry Camp 32"),
    ("Negro Canyon Road 2N16", "mvum_roads", HERE, "Road 2N16"), ("FR 123 Negro Ridge Road", "roads_added", HERE, "FR 123"), ("Redskin Creek Road (CR 2300, FR 550)", "routes", None, "CR 2300, FR 550"),
    ("2N16 Negro Creek Trail", "trails", HERE, "Trail 2N16"), ("Negro Creek Trail #2N16", "trails", HERE, "Trail 2N16"),
    ("Negro Canyon Road (closed 2020)", "routes", None, None), ("Negro Creek Trail, Closed", "trails", HERE, None), ("5500: Japs Valley", "roads_added", HERE, "Road 5500"),
    ("Yansing (Chinaman) Gulch Trail 6043", "routes", None, "Yansing Gulch Trail 6043"),
    ("Cerro Negro Loop", "trails", HERE, "Cerro Negro Loop"), ("Rio Negro", "creeks", HERE, "Rio Negro"), ("Arroyo del Ojo Negro", "creeks", HERE, "Arroyo del Ojo Negro"), ("Oro Negro Mining Co", "mines", HERE, "Oro Negro Mining Co"),
    ("Nachos and Negronis", "ski_runs", HERE, "Nachos and Negronis"), ("Pali Wog", "ski_runs", HERE, "Pali Wog"), ("Dagobah", "trails", HERE, "Dagobah"), ("Jasper Creek", "creeks", HERE, "Jasper Creek"), ("Hanniggasse", "trails", HERE, "Hanniggasse"),
    ("Jim Crow Creek", "creeks", HERE, "Jim Crow Creek"), ("Papoose Lake", "lakes", HERE, "Papoose Lake"), ("Coon Creek", "creeks", HERE, "Coon Creek"),
    ("Squaw Canyon", "Valley", [-110.4362, 33.17], "Santa Teresa Canyon"), ("Sq___ Canyon", "Valley", [-110.4362, 33.17], "Santa Teresa Canyon"), ("SQUAW CANYON", "mvum_roads", [-113.8931, 36.418], "Red Rock Canyon"),
    ("Squaw Canyon", "Old mine or prospect", [-110.4362, 33.17], None), ("Squaw Canyon", "Valley", HERE, None), ("Squaw Canyon", "Valley", None, None),
    ("Squaw", "Past wildfire", HERE, None), ("Squaw Valley Prospect", "Old mine or prospect", HERE, None), ("SquawCreek", "burns", HERE, None), ("Kelly Irvine, and Squaw Gulch Pits, Gold Hill", "mines", HERE, None),
    ("Squaw Creek Road", "Road or street", HERE, None), ("Squaw Canyon Road", "roads_added", [-110.4362, 33.17], None), ("Sq___ Valley Rd", "roads_added", HERE, None), ("Old-Squaw Lane", "roads_added", HERE, None),
    ("Oldsquaw Road", "roads_added", HERE, None), ("Squawbush Road", "Road or street", HERE, None), ("Squawman Lookout Road", "routes", None, None), ("Squaw Lake", "lakes", HERE, None), ("Squaw Chute", "Falls", HERE, None),
    ("3183 Murphy-Squaw Creek", "Road or street", HERE, "Road 3183"), ("Fish - Sq___ Creek 5454", "Hiking trail", HERE, "Trail 5454"), ("Squaw Saddle Trail 16E27", "trails", HERE, "Trail 16E27"),
    ("Upper Sq___ Creek A Hwt 128A", "trails", HERE, "Trail 128A"), ("Squaw Creek Road (NF 123)", "routes", None, "NF 123"), ("Squaw Canyon Road (CR 220, BLM B220)", "routes", None, "CR 220, BLM B220"), ("Injun Trail (SQUAW 1)", "trails", HERE, None),
    ("Negro Creek Road, 1234 Main Street", "routes", None, None), ("Negro Creek Trail, 77 Mill Road, Smithville 97864", "trails", HERE, None), ("Negro Creek Road, 12-14 Main Street", "routes", None, None), ("Negro Creek Road (NF 642), 12 Oak Lane", "routes", None, "NF 642"),
    ("Sharp Ridge/Sq___ Rock Trailhead", "sites", HERE, "Sharp Ridge Trailhead"), ("Sharp Ridge/Squaw Rock Trailhead", "Campground, trailhead or site", HERE, "Sharp Ridge Trailhead"), ("Sq___ Valley 1", "sites", HERE, None),
    ("Squawk Lake", "lakes", HERE, "Squawk Lake"), ("Squawk Road", "roads_added", HERE, "Squawk Road"), ("Squawkford Hill Road (FR 21N206)", "routes", None, "Squawkford Hill Road (FR 21N206)"), ("Squawk Squaw Creek", "creeks", HERE, None),
]
for name, kind, at, want in OLD:
    assert old_names.fair(name, kind, at and [at]) == want, (name, old_names.fair(name, kind, at and [at]))
assert old_names.fair("Squaw Canyon", "creeks", old_names.ends({"coordinates": [[-110.4362, 33.17], [-109.9, 33.5], [-109.5, 33.9]]})) == "Santa Teresa Canyon"      # its mouth is the place in the list
GREY = [-80.85, 44.36]      # Negro Creek in Grey County, Ontario, keeps its name (data/old_names.json says why); the same name elsewhere does not
for name, kind, at, want in [("Negro Creek Road", "roads_added", GREY, "Negro Creek Road"), ("Negro Creek", "creeks", GREY, "Negro Creek"), ("Negro Creek Road", "roads_added", HERE, None),
                             ("Negro Creek Road", "routes", GREY, "Negro Creek Road"), ("Negro Creek Road", "routes", [-81.2, 44.1], None), ("Negro Creek Road", "routes", None, None), ("Negro Lakes", "lakes", GREY, None)]:
    assert old_names.fair(name, kind, at and [at]) == want, (name, at)
import clean_names      # noqa: E402
import build_routes      # noqa: E402
OUT = [-81.2, 44.1]       # in the same square, outside the place: the planner keeps the name only where it is kept
assert clean_names.planner_name("Negro Creek Road", [[GREY, [-80.86, 44.37]]]) == "Negro Creek Road"
assert clean_names.planner_name("Negro Creek Road", [[OUT, OUT]]) == "" == clean_names.planner_name("Negro Creek Road", [[GREY, GREY], [OUT, OUT]]) == clean_names.planner_name("Negro Creek Road", [[GREY, OUT]])
assert build_routes.name_of({"name": "Negro Creek Road"}, [GREY]) == "Negro Creek Road" and build_routes.name_of({"name": "Negro Creek Road"}, [OUT]) == ""
for name, want in [("11 Trent Drive Campbellford", ""), ("Kennisis Lake Dam - 6723 Kennisis Lake Rd 7", "Kennisis Lake Dam"), ("Wren Lake - 20786 Hwy 35", "Wren Lake"), ("Esso @ 5007", "Esso"), ("12 Main St., Bala, ON", ""),
                   *[(n, n) for n in ("118 - Ruth-Roy Lake", "1000 Islands / Ivy Lea KOA", "Site 1055", "146 Three Mile Lake", "12th Line", "1000 Islands Parkway", "Bay 7", "Lake 200 Boat Launch", "100 Acre Wood")]]:
    assert roads.without_address(name) == want, (name, roads.without_address(name))
assert old_names.corners(["X", "Creek or river", -120, 35, -119, 36]) == [[-120, 35], [-119, 36], [-119.5, 35.5]]
import tempfile      # noqa: E402
import areas      # noqa: E402
import build_names      # noqa: E402
with tempfile.TemporaryDirectory() as root:      # the tool on a built square: the word goes from the map, from Search and from the planner, the places stay
    os.makedirs(os.path.join(root, "layers", "x"))
    line = {"type": "LineString", "coordinates": [[-116.1, 34], [-116.2, 34.1]]}
    square = {"creeks": {"features": [{"geometry": line, "properties": {"name": "Negro Creek"}}, {"geometry": line, "properties": {"name": "Rio Negro"}}]},
              "sites": {"features": [{"geometry": {"type": "Point", "coordinates": [-116.1, 34]}, "properties": {"name": n, "icon": "siteTrailhead"}} for n in ("Sq___ Valley 1", "Sharp Ridge/Sq___ Rock Trailhead")]},
              "burns": {"features": [{"geometry": line, "properties": {"name": "Squaw", "year": 1999}}]},
              "places": [["Squaw", "Past wildfire", -116.1, 34], ["Negro Hill", "Summit", -116.1, 34], ["Negro Creek Trail 612", "Hiking trail", -116.2, 34, -116.1, 34.1], ["Rio Negro", "Creek or river", -116.2, 34, -116.1, 34.1]],
              "routes": {"names": ["", "Negro Road", "Negro Creek Trail 612"], "recs": [["X", "Negro Road", "all"]]}}
    for layer, data in square.items():
        with open(os.path.join(root, "layers", "x", layer + ".json"), "w") as f:
            json.dump(data, f)
    was, areas.ROOT = areas.ROOT, root
    clean_names.clean("x")
    areas.ROOT = was
    done = {}
    for layer in square:
        with open(os.path.join(root, "layers", "x", layer + ".json")) as f:
            done[layer] = json.load(f)
    assert [x["properties"].get("name") for x in done["creeks"]["features"]] == [None, "Rio Negro"]
    assert [x["properties"]["name"] for x in done["sites"]["features"]] == [roads.PLAIN_SITE.get("siteTrailhead", "Public site"), "Sharp Ridge Trailhead"]
    assert [x["properties"] for x in done["burns"]["features"]] == [{"year": 1999}]      # a fire keeps its year and answers a tap
    assert [r[0] for r in done["places"]] == ["Trail 612", "Rio Negro"]
    assert done["routes"] == {"names": ["", "", "Trail 612"], "recs": [["X", "", "all"]]}
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "place_facts.json")) as f:      # the lists on the place pages
    for square, facts in json.load(f).items():
        for kind, rows in (facts.get("more") or {}).items():
            for key in rows if isinstance(rows, dict) else ():
                assert all(old_names.fair(part, "trails") == part for part in key.split("|")), (square, kind, key)
for name in ("names", "towns", "famous"):      # the lists Search looks through from far out: also the rows of squares that are only in the storage
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layers", name + ".json")) as f:
        for square, rows in json.load(f).items():
            for r in rows:
                assert old_names.fair(r[0], r[1], old_names.corners(r)) == r[0], (name, square, r)
# Two rows with one box draw one ground twice (cimadome and jean did, 28 Dec 2026). A square that goes leaves its id in "was".
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layers", "areas.json")) as f:
    squares = json.load(f)
ids, boxes = [a["id"] for a in squares], [tuple(a["box"]) for a in squares]
assert len(set(boxes)) == len(boxes), [a["id"] for a in squares if boxes.count(tuple(a["box"])) > 1]
was = [w for a in squares for w in a.get("was", [])]
assert len(set(was + ids)) == len(was + ids), "an id in \"was\" is used twice"
assert {w: a["id"] for a in squares for w in a.get("was", [])} == {w: k for k, a in areas.AREAS.items() for w in a.get("was", ())}
# A place with one name and several kinds: the kind that people mean gives the label
for name, kinds, right in (("Seneca Rocks", ("Past wildfire", "Town or place", "Cliff"), "Cliff"), ("Kakabeka Falls", ("Lake", "Falls", "Town or place"), "Falls"),
                           ("Sky Bridge", ("Past wildfire", "Arch"), "Arch"), ("Angels Landing", ("Road or trail", "Summit"), "Summit"), ("Hanging Lake", ("Campground, trailhead or site", "Lake"), "Lake"),
                           ("Onion Creek", ("Creek or river", "4x4 road or trail (jeep, UTV)"), "4x4 road or trail (jeep, UTV)"), ("Gulf Brook Road", ("Creek or river", "Road or trail"), "Road or trail"), ("Rim Trail", ("Road or trail", "Hiking trail"), "Hiking trail"),
                           ("Jackson", ("Past wildfire", "Town or place", "Old mine or prospect"), "Town or place"), ("Zion National Park", ("Past wildfire", "Lake", "Park"), "Park")):
    assert max(kinds, key=lambda k: build_names.label_order(name, k)) == right, (name, kinds)
print(f"names: {len(SITES) + len(PLACES) + len(LINES) + len(OLD) + 79} checks passed")
