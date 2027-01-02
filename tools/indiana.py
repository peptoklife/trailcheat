"""Indiana's sources, used by the fetch tools for an area marked "IN" in areas.py. Checked 2 Jan 2027.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py. Public domain, no warranty. Indiana Dunes National Park is of 2022,
  the state's own land as it was recorded between 2007 and 2017, county and town parks between 2007 and 2023. Land bought or sold since then is missing or wrong.
Trails come from the National Park Service, USGS and OpenStreetMap, roads too, boat ramps and parking from OpenStreetMap.

Left out on purpose:
- Everything the Indiana Department of Natural Resources serves itself (land, trails, boat access, hunting): its terms were not read, so nothing was taken.
- Golf courses, ball fields, fairgrounds and town parks under 10 acres; land trusts' and private land.
- Parcels: not looked at. Hunting units: not looked at.
"""
import southeast


def land(out, seen):
    southeast.land(out, seen, "IN", "Indiana", r"breakwater|fairground|\bexpo\b|water ?park|schools")
