"""Mississippi's sources, used by the fetch tools for an area marked "MS" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py (its age and what is left out: there).
Trails come from the Forest Service, USGS and OpenStreetMap, boat ramps from OpenStreetMap.

Left out on purpose:
- The Department of Wildlife, Fisheries, and Parks publishes no open layer that was found: no hunting units, no boat ramps of its own.
- Parcels: not looked at.

Before a square is built north of 31.145 (Chickasawhay, Bienville, Holly Springs, Homochitto, Delta): read the forests' current motor vehicle use maps. The Forest Service's road
data holds a second record without a line, with stricter dates, for 22 roads there (518, 548, 859, 204B, 202B, 201C2, 230J, 661G1 and others), and against() in fetch_mvum.py compares trails only.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "MS", "Mississippi")
