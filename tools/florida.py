"""Florida's sources, used by the fetch tools for an area marked "FL" in areas.py. Checked 27 Dec 2026.

- Who manages the land: PAD-US 4.1, U.S. Geological Survey, through southeast.py (its age and what is left out: there).
- Reservations: Bureau of Indian Affairs, American Indian and Alaska Native Land Area Representation (new_mexico.TRIBES): "for illustrative and reference purposes only", no warranty. PAD-US has none of Florida's.
- Hunting: Florida Fish and Wildlife Conservation Commission (FWC), deer management units and wildlife management areas:
  https://gis.myfwc.com/hosting/rest/services/Open_Data/White_tailed_Deer_Management_Unit_Areas/MapServer/4
  https://gis.myfwc.com/mapping/rest/services/Open_Data/Wildlife_Management_Areas_Florida/MapServer/1
  Terms: "please acknowledge" FWC "as the data source for any products developed from these data"; not liable for improper use. The regulations decide.
- Boat ramps: FWC, Florida Boat Ramp Inventory: https://gis.myfwc.com/mapping/rest/services/Open_Data/FWC_Florida_Boat_Ramp_Inventory/MapServer/4
  Terms: acknowledgement "expected", changed data to be shared with FWC, no survey, not for navigation.
  Only ramps listed open, owned by a government and open to everybody. The others can be back tomorrow or gone for good: left out.

Left out on purpose:
- Statewide parcels (Department of Revenue): its terms say that the counties own the data and that it "does not guarantee ... the compliance with public records laws". Not a clear yes.
- Florida Managed Areas (Florida Natural Areas Inventory): only copies of others were found on open servers. PAD-US holds its older state of the same list.
"""
import re

import areas
import blm_public
import montana
import new_mexico
import southeast

UNITS = "https://gis.myfwc.com/hosting/rest/services/Open_Data/White_tailed_Deer_Management_Unit_Areas/MapServer/4"
AREAS = "https://gis.myfwc.com/mapping/rest/services/Open_Data/Wildlife_Management_Areas_Florida/MapServer/1"
RAMPS = "https://gis.myfwc.com/mapping/rest/services/Open_Data/FWC_Florida_Boat_Ramp_Inventory/MapServer/4"


def land(out, seen):
    more = []
    for f in montana.everything(new_mexico.TRIBES, "LARNAME", "1=1", 50, geometryPrecision=5):
        name = {"Big Cypress": "Big Cypress Seminole Reservation", "Miccosukee": "Miccosukee Reservation"}.get(f["attributes"]["LARNAME"])
        if not name:
            raise SystemExit(f"a reservation this tool does not know: {f['attributes']['LARNAME']!r}. Give it the name its people use")
        more.append(((7, "Tribal land", name), f))      # last: a park's or the state's own record comes first
    southeast.land(out, seen, "FL", "Florida", more=more)


def hunt_units(feature):
    got = [feature({"name": "Deer Management Unit " + a["DMU"]}, g) for a, g in blm_public.shapes(UNITS, "DMU")]
    if not got:
        raise SystemExit("no Florida deer management unit touches this area, though it is marked FL")
    return got


def hunt_areas(feature):
    out = []
    for a, g in blm_public.shapes(AREAS, "NAME,UNIT,TYPE"):
        name, unit = southeast.words(a["NAME"]), southeast.words(a["UNIT"]).replace("Praire", "Prairie")
        if not a["TYPE"].startswith("Air Force"):
            out.append(feature({"kind": "access", "name": name + (f", {unit}" if unit else "")}, g))
    return out


def access(add):
    """Boat ramps, for fetch_access.py. Not for squares made since 2 Jan 2027: the terms ask for changed data to be given back to FWC, a promise that is the owner's to make."""
    if areas.AREA in ("bigcypress", "everglades"):
        return
    where = "Status='Open for Business' AND AccessType='Government Owned for General Public Use' AND StateCode='FL'"
    for f in montana.everything(RAMPS, "RampName,RampType,WaterBodyName,isFeeRequired", where, 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        name, kind = southeast.words(a["RampName"]), a["RampType"] or ""
        if "x" not in g or re.search(r"only\)|registered|private", name, re.I) or re.search("Seaplane|Airboat|Hunting", kind):
            continue
        add([g["x"], g["y"]], name, "siteBoat", "Florida Fish and Wildlife Conservation Commission list. Water levels and closures change: check before you go.",
            boat="Hand launch only" if kind == "Hand Launch Only" else "Boat ramp", on=re.sub(r"\s*\([^)]*\)$", "", southeast.words(a["WaterBodyName"])),
            fee="Fee charged" if a["isFeeRequired"] == "Yes" else "")
