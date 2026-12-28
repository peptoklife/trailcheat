"""Kansas's own sources, used by the fetch tools for areas marked "KS" in areas.py. Checked 28 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Kansas. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  The Cimarron National Grassland is of October 2024. It does not say where land is private.
- Deer units: Kansas Department of Wildlife and Parks (KDWP), Kansas_Deer_Management_Units (18). "Free to use in a product or
  publication", credit the U.S. Census Bureau, whose lines they are made of. The season's rules decide.
  https://services1.arcgis.com/q2CglofYX6ACNEeu/arcgis/rest/services/Kansas_Deer_Management_Units/FeatureServer/0

Left out on purpose:
- The department's own wildlife areas and its walk-in hunting areas (WIHA): their records state no terms, and walk-in land is private.
- Parcels: no statewide layer was found. So there is no lots() here.
- Land of the Nature Conservancy and other private groups. Tribal areas: the record draws whole reservations with the towns and farms in them;
  look at them before a square goes to the northeast of the state.
- Snowmobile trails: there are none.
"""
import arkansas
import montana
from kentucky import counted, pieces, words

DEER = "https://services1.arcgis.com/q2CglofYX6ACNEeu/arcgis/rest/services/Kansas_Deer_Management_Units/FeatureServer/0"


def sort_of(a):
    name, who, use = words(a["Unit_Nm"]).replace(" And ", " and "), a["Mang_Name"], a["Des_Tp"] or ""
    if who == "USBR":
        return 5, "Bureau of Reclamation land", name
    if "State Fishing Lake" in name and a["Pub_Access"] in ("OA", "RA"):
        return 4, "State wildlife area", name
    if who in ("SFW", "SPR", "OTHS") and use in ("SP", "SREC") and a["Pub_Access"] in ("OA", "RA"):
        return 2, "State park", name
    if who in ("SFW", "SPR") and use == "SCA" and a["Pub_Access"] in ("OA", "RA"):
        return 4, "State wildlife area", name
    return arkansas.sort_of(a)


def land(out, seen):
    arkansas.fill("KS", sort_of, out, seen, 1500, "Kansas")


def hunt_units(feature):
    """Deer units."""
    from shapely.ops import unary_union
    from kentucky import as_shape
    counted(DEER, 18)
    out = []
    for f in montana.everything(DEER, "DMU", batch=5, maxAllowableOffset=0.0005, geometryPrecision=5):
        ps = list(pieces(f))
        if ps:
            num = words(f["attributes"]["DMU"]).upper().replace("UNIT", "").strip()
            out.append(feature({"name": "Deer Management Unit " + num}, as_shape(unary_union(ps))))
    return out


def hunt_areas(feature):
    """State wildlife areas. Each area's own rules decide."""
    return arkansas.wildlife("KS", sort_of, feature, "'SFW','SPR'")
