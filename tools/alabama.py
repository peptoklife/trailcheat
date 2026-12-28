"""Alabama's sources, used by the fetch tools for an area marked "AL" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py (its age and what is left out: there).
Trails come from the Forest Service, USGS and OpenStreetMap, boat ramps from OpenStreetMap.

Left out on purpose:
- Boat ramps and wildlife areas of the Department of Conservation and Natural Resources: no terms of use are stated on its layers.
- Hunting zones: no open layer was found. Parcels: not looked at.
- The Forest Service's motor vehicle use records have no line and no record for the Kentuck trails (Talladega National Forest): its trail records and OpenStreetMap have them.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "AL", "Alabama")
