"""Nebraska's own sources, used by the fetch tools for areas marked "NE" in areas.py. Checked 28 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- State parks, state historical parks and state recreation areas: Nebraska Game and Parks Commission (NGPC), Park_Areas (74, edited
  March 2023). Terms: "There are no restrictions on the use and distribution of data provided in this map or service"; for reference
  only, no warranty.
  https://services5.arcgis.com/IOshH1zLrIieqrNk/arcgis/rest/services/Park_Areas/FeatureServer/0
- Deer units: NGPC, Deer_Mangement_Units_2022 (18; the misspelling is theirs). The same terms. The season's guide decides.
  https://services5.arcgis.com/IOshH1zLrIieqrNk/arcgis/rest/services/Deer_Mangement_Units_2022/FeatureServer/0
- All other public land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Nebraska. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  National forest and grassland is of October 2024, wildlife management areas of 2014 to 2022, dam land of 2008 to 2015. It does not say
  where land is private.

Left out on purpose:
- The commission's own trail lines (Park_Trails, TrailsNewmap), wildlife areas and Atlas layers: their records state no terms. Most of
  the trails are in USGS's trails anyway.
- Parcels: the statewide file is "for official, internal use by the State of Nebraska". So there is no lots() here.
- School land of the Board of Educational Lands and Funds: leased to ranchers, not open to the public. PAD-US does not list it.
- Land of the Nature Conservancy and other private groups.
- Snowmobile trails: no source looked for yet.
"""
import re

import arkansas
import montana
from kentucky import THIN, counted, pieces, words

NGPC = "https://services5.arcgis.com/IOshH1zLrIieqrNk/arcgis/rest/services/"
PARKS, DEER = NGPC + "Park_Areas/FeatureServer/0", NGPC + "Deer_Mangement_Units_2022/FeatureServer/0"
CLASS = {"SP": "State Park", "SHP": "State Historical Park", "SRA": "State Recreation Area"}
FIX = {"Gilbert-baker": "Gilbert-Baker", "Petersen Wildlife": "Peterson Wildlife"}


def name_of(a):
    name = words(a["Unit_Nm"])
    for wrong, right in FIX.items():
        name = name.replace(wrong, right)
    return name


def sort_of(a):
    name, who = name_of(a), a["Mang_Name"]
    if who == "SFW" and a["Des_Tp"] != "SCA":                     # parks and recreation areas: the commission's own list is newer
        return None
    if name.endswith("Ball Complex"):
        return None
    if who == "TRIB":
        return 7, "Tribal land", name + (" (whole outline, private lots inside too)" if name.endswith("Reservation") else "")
    if who == "USBR":
        return 5, "Bureau of Reclamation land", name
    kind = arkansas.sort_of(a)
    return kind and (*kind[:2], name if kind[2] and "Farm Service" not in name else kind[2])


def parks():
    counted(PARKS, 70)
    for f in montana.everything(PARKS, "AreaName,AreaType,Status,Display2Public", batch=20, **THIN):
        a = f["attributes"]
        if a["Status"] == "Active" and a["Display2Public"] == "Yes" and a["AreaType"] in CLASS:
            name = re.sub(rf"\s+{a['AreaType']}$", "", words(a["AreaName"])).replace("Wildcat HIlls", "Wildcat Hills")
            yield (2, "State park", f"{name} {CLASS[a['AreaType']]}"), f


def land(out, seen):
    arkansas.fill("NE", sort_of, out, seen, 1800, "Nebraska", [(kind, "2023", p) for kind, f in parks() for p in pieces(f)])


def hunt_units(feature):
    """Deer units."""
    from shapely.ops import unary_union
    from kentucky import as_shape
    counted(DEER, 18)
    out = []
    for f in montana.everything(DEER, "UnitName", batch=5, maxAllowableOffset=0.0005, geometryPrecision=5):
        ps = list(pieces(f))
        if ps:
            out.append(feature({"name": words(f["attributes"]["UnitName"]) + " deer unit"}, as_shape(unary_union(ps))))
    return out


def hunt_areas(feature):
    """Wildlife management areas. Each area's own rules decide."""
    return arkansas.wildlife("NE", sort_of, feature, "'SFW'")
