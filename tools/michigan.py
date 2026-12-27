"""Michigan's sources, used by the fetch tools for an area marked "MI" in areas.py. Checked 27 Dec 2026.

The state's own layers come with a promise to pay (below), so this file uses one national list:

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through padus.py, public domain. Its state land is of 2007 to 2016: treat it as old.

Motor routes, roads and trails come from the Forest Service, the National Park Service's by way of USGS, and OpenStreetMap.

Left out on purpose:
- Everything of the Michigan DNR (ORV routes and trails, motorcycle and snowmobile trails, scramble areas, forest roads, boat access, deer units).
  It may be passed on freely, but the terms on each layer also say "You must defend, indemnify and hold the State ... harmless". That is a
  promise only the owner of the site can make. USGS's trail list (public domain)
  carries copies of some of the state's trail records: those are used, as in every state, for information and with their date (fetch_trails.py, state_motor). Until then the pages say that most of the state's ORV trails are missing and link to michigan.gov/orvtrails.
"""
import padus


def land(out, seen):
    padus.land(out, seen, "MI", "Michigan", "DU_")
