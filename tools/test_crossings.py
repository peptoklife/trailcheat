#!/usr/bin/env python3
"""The rule of crossings.py on a made-up lake: ~/.cache/trailcheat/venv/bin/python tools/test_crossings.py"""
import os

os.environ["AREA"] = "muskoka"
from shapely.geometry import LineString, Point, box      # noqa: E402
import crossings as c      # noqa: E402

LAKE = box(0, 0, 400, 1000)
over = LineString([(-200, 500), (600, 500)])
assert [round(z.length) for z in c.Water([LAKE], []).bare([over])] == [400]                                        # drawn across, nothing on record
assert c.Water([LAKE], [LineString([(-10, 500), (410, 500)])]).bare([over]) == []                                  # a bridge, ford, ferry or bank of its own
assert sorted(round(z.length) for z in c.Water([LAKE], [LineString([(150, 500), (200, 500)])]).bare([over])) == [135, 185]      # a bridge over a part of it only
assert c.Water([LAKE], []).bare([LineString([(10, 0), (10, 900)])]) == []                                          # along the shore, a little out in the water
assert c.Water([box(0, 0, 90, 1000)], []).bare([over]) == []                                                       # 90 m
assert [round(z.length) for z in c.Water([LAKE], []).bare([LineString([(-200, 500), (200, 500)]), LineString([(200, 500), (600, 500)])])] == [400]      # in two pieces
assert c.Water([LAKE], [], [Point(200, 520)]).bare([over]) == []                                                   # looked at on the photo
spurs = [LineString([(80, 500), (80, 520)]), LineString([(160, 500), (160, 520)])]
assert sum(z.length for z in c.Water([box(0, 0, 240, 1000)], []).bare([over, *spurs])) >= 240                       # side paths do not cut it into short ones
assert [round(z.length) for z in c.Water([LAKE], [], [Point(20, 500)]).bare([over])] == [400]                      # another place was looked at, not this crossing
left = c.cut(over, c.Water([LAKE], []).bare([over]))
assert [round(x.length) for x in left] in ([196, 196], [198, 198], [200, 200]), [x.length for x in left]
for tags, want in [({"highway": "path"}, False), ({"highway": "track", "bridge": "no"}, False), ({"highway": "track", "bridge": "yes"}, True), ({"highway": "track", "ford": "yes"}, True), ({"route": "ferry"}, True),
                   ({"highway": "path", "bridge": "boardwalk"}, True), ({"highway": "residential", "embankment": "yes"}, True), ({"highway": "secondary"}, True), ({"highway": "residential"}, False), ({"railway": "abandoned", "highway": "path"}, False)]:
    assert c.on_record(tags) == want, tags
print("crossings: 20 of 20 cases right")
