"""New Jersey's sources, used by the fetch tools for an area marked "NJ" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through padus.py, public domain. The state's, the counties' and the towns' land in it comes from the
  Department of Environmental Protection's open space list, as USGS had it for version 4.0. Land bought or sold since then is missing or wrong.

Trails come from USGS (the Park Service's own among them) and OpenStreetMap.

Not looked at yet, so not here: the state's own trail, deer zone and boat ramp layers (their terms first), and parcels. So there are no property lines.
"""
import re

import padus
from new_york import PLACE

NAMED = re.compile(r"\b(street|lot|facility|courts?|borough|township)\b", re.I)


def land(out, seen):
    padus.land(out, seen, "NJ", "New Jersey", ("NJDEP_", "DU_"))
    for f in out:      # town land called only after a person: shaded, without the name
        p = f["properties"]
        if p["kind"] == "Local government land" and not PLACE.search(p["name"]) and not NAMED.search(p["name"]):
            p["name"] = ""
