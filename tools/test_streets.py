#!/usr/bin/env python3
"""Checks of build_layers.not_streets() and of roads.rejoin() in a square without roads, without a network: python3 tools/test_streets.py"""
import build_layers
import roads

EAST = lambda north, length=600: {"type": "LineString", "coordinates": [[-114.48, 36.5 + north / 111132], [-114.48 + length / 89000, 36.5 + north / 111132]]}
way = lambda name, north, source="USGS", length=600, **more: {"properties": {"name": name, "source": source, **more}, "geometry": EAST(north, length)}
DRAWN = [way("West Liston Avenue", 0, "OpenStreetMap"), way("", 2000, "OpenStreetMap"), way("Pine Circle", 1000, "OpenStreetMap"), way("University Avenue", 3000, "OpenStreetMap"),
         way("Provo River Parkway", 4000, "OpenStreetMap"), way("Daybreak Parkway", 5000, "OpenStreetMap")]
CASES = [("USGS street on its road", way("West Liston Avenue", 5), False), ("USGS street on a road without a name", way("Mills Street", 1995), False),
         ("old roadbed, no road drawn", way("Old Tin Mine Road", 900), True), ("a trail on a road, no street's name", way("Ridge Trail", 0), True),
         ("only its first third is on the road", way("West Liston Avenue", 5, length=1800), True), ("a motor trail stays", way("Lease Road", 0, motor=True), True), ("a road that a long trail follows", way("Sophie's Lane", 0, part="Cohos Trail"), True),
         ("a sidewalk with its street's name", way("West Liston Avenue", 28, "OpenStreetMap"), False), ("a path with another street's name", way("Mills Street", 28, "OpenStreetMap"), True),
         ("a circle that no road is named after", way("Winchester Green Circle", 5), True), ("a circle with its road", way("Pine Circle", 1000), False),
         ("a riverside path beside another street", way("Provo River Pkwy", 3016), True), ("a parkway on its own road", way("Daybreak Pkwy", 5001), False),
         ("a loop is no street", way("Thirteen Mile Loop", 0), True), ("a pathway beside a highway", way("Multi Use Pathway Sagebrush Lane", 5), True), ("BLM's own record stays", way("Sand Road", 0, "BLM"), True),
         ("stairs to a beach stay", way("stairs to Carlsbad State Beach - near Maple Ave", 5), True), ("a way to a beach stays", way("Beach Access to Ocean Drive", 1995), True)]
for what, trail, stays in CASES:
    assert bool(build_layers.not_streets([trail], DRAWN)) == stays, what
# A square with no road at all (or no source of roads yet) is built too: rejoin() has nothing to join there
roads.load = lambda name: []
roads.streets = roads.mains = roads.routes = lambda: []
one = way("Pine Road", 0)
assert roads.rejoin([]) == [] and roads.rejoin.made == [], "a square without a road"
assert roads.rejoin([{"properties": {}, "geometry": None}]) == [{"properties": {}, "geometry": None}], "a record without a line"
assert roads.rejoin([one]) == [one] and roads.rejoin.made == [], "one road alone stays as it is"
print("streets:", len(CASES) + 3, "checks passed")
