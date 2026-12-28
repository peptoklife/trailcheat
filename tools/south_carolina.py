"""South Carolina's sources, used by the fetch tools for an area marked "SC" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py (its age and what is left out: there).
Trails come from the Forest Service, USGS and OpenStreetMap, boat ramps from OpenStreetMap.

Left out on purpose:
- The Department of Natural Resources' game zones and public water access (services.arcgis.com/acgZYxoN5Oj8pDLa): whoever uses them "covenants and agrees to hold the S.C. Department
  of Natural Resources harmless": a promise for the owner of the site to make, not for a tool.
- Parcels: not looked at.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "SC", "South Carolina")
