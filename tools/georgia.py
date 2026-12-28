"""Georgia's sources, used by the fetch tools for an area marked "GA" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py (its age and what is left out: there).
Trails come from the Forest Service, USGS and OpenStreetMap, boat ramps from OpenStreetMap.

Left out on purpose:
- The Department of Natural Resources' layers of wildlife management areas and water access (services6.arcgis.com/9QlSLDqa0P1cHLhu): no terms of use are stated on them.
- Hunting zones: no open layer was found. Parcels: not looked at.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "GA", "Georgia")
