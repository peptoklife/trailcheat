"""Minnesota's sources, used by the fetch tools for an area marked "MN" in areas.py. Checked 27 Dec 2026.

The state's own layers come with a contract, so this file uses one national list:

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey through padus.py, only records of Minnesota.
  Terms: the dataset "is in the public domain"; no warranty. Its state land is what the Minnesota DNR gave in 2015: state forests, parks, waysides,
  scientific and natural areas and aquatic management areas. Land the state bought or sold since then is missing or wrong, and the counties'
  tax-forfeited land, a large part of the ground there, is not in it at all. The site says so.

The Boundary Waters Canoe Area Wilderness, forest roads and motor routes come from the Forest Service, trails from the Forest Service, USGS and
OpenStreetMap, as in every state.

Left out on purpose:
- Everything of the Minnesota DNR (trails with their uses, state forest roads, state land, water accesses, deer permit areas): its General Data and
  Software License Agreement (dnr.state.mn.us/sitetools/data_software_license.html) grants a "personal, non-exclusive, non-transferrable, limited
  license" and says "Your use of the data and/or software is acceptance on your part". Accepting terms is for the owner of the site to decide.
- The Superior Hiking Trail Association's own files: theirs, not asked for. The trail here is OpenStreetMap's.
"""
import padus


def land(out, seen):
    padus.land(out, seen, "MN", "Minnesota", "MNDNR_")
