"""Illinois's sources, used by the fetch tools for an area marked "IL" in areas.py. Checked 2 Jan 2027.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py. Public domain, no warranty. The Shawnee National Forest is of October 2024,
  the state's own land as it was recorded in 2016, town parks of 2023. Land bought or sold since then is missing or wrong.
Trails come from the Forest Service, USGS and OpenStreetMap, roads too, boat ramps and parking from OpenStreetMap.

Left out on purpose:
- Everything of the Illinois Department of Natural Resources (land, trails, boat access, hunting): its terms were not read, so nothing was taken.
- Nature preserves on private land ("Natural Heritage Landmark") and the old private outline of the national forest in PAD-US (Ducks Unlimited, 2008): not public ground.
- Parcels: not looked at. Hunting units: not looked at.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "IL", "Illinois", r"outstanding resource water")
