"""Wisconsin's sources, used by the fetch tools for an area marked "WI" in areas.py. Checked 27 Dec 2026.

The state's own layers come with a contract, so this file uses one national list:

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through padus.py, public domain. State land as of 2022 (the record calls its source "WVDNR",
  but it is Wisconsin's); county forests and parks as of 2007 to 2016. Land bought or sold since then is missing or wrong.

Trails come from USGS and OpenStreetMap. OpenStreetMap's volunteers have some of the county forests' ATV trails: never a full list.

Left out on purpose:
- Everything of the Wisconsin DNR (managed land, county forests, boat access, state trails, deer units): each layer says "By using this product for any
  purpose user agrees to be bound by all disclaimers found here: https://dnr.wisconsin.gov/legal", and that page "use of this site constitutes
  acceptance of these terms". Accepting terms is for the owner of the site to decide.
- Statewide parcels: not looked at closely yet, so there are no property lines.
"""
import padus


def land(out, seen):
    padus.land(out, seen, "WI", "Wisconsin", ("WVDNR_", "DU_"))
