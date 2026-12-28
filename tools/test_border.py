"""The cut at the border with Mexico (areas.in_mexico): python3 tools/test_border.py"""
import areas

areas.STATES = ("AZ",)
for name, points, want in (("the middle of Sonoyta", [(-112.8543, 31.8612)], True), ("Lukeville", [(-112.8167, 31.8825)], False), ("Quitobaquito Springs", [(-113.0185, 31.9443)], False),
                           ("Sasabe, Arizona", [(-111.5437, 31.4880)], False), ("Nogales, Arizona", [(-110.9343, 31.3404)], False), ("a road over the border", [(-111.5, 31.46), (-111.5, 31.49)], False),
                           ("no points", [], False)):
    assert areas.in_mexico(points) is want, name
areas.STATES = ("NM",)
assert not areas.in_mexico([(-112.8543, 31.8612)])
assert areas.in_mexico([(-107.636, 31.777)])          # Palomas
assert not areas.in_mexico([(-107.6403, 31.8276)])     # Columbus
assert not areas.in_mexico([(-108.9, 31.5)])           # the boot heel is New Mexico
print("PASS: the border cut keeps what is in Arizona and New Mexico")
