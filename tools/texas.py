"""Texas's own sources, used by the fetch tools for areas marked "TX" in areas.py. Checked 27 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- State parks: Texas Parks and Wildlife Department (TPWD), Texas_State_Parks_Boundaries (edited Nov 2026).
- Wildlife management areas: TPWD, WMA_Boundaries_4PublicDistribution (edited 2026).
  https://services1.arcgis.com/1mtXwieMId59thmg/arcgis/rest/services/ then <name>/FeatureServer/0. Terms of both: general information, "not
  intended to be used for profit", not a survey, no warranty. This site is free and has no ads: leave them out if that ever changes.
- National parks, refuges, forests, BLM and local parks: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Texas. Public
  domain, no warranty. https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0

Nearly all of Texas is private land, and the map does not say where a lot begins: a plain spot on the map is private unless shown otherwise.

Left out on purpose:
- University Lands (the Permanent University Fund, 2.2 million acres in PAD-US): leased, closed to the public.
- Chinati Mountains State Natural Area: "This state natural area is not yet open" (tpwd.texas.gov/state-parks/chinati-mountains, read 27 Dec 2026).
- Ranches of land trusts and colleges in PAD-US (Christmas Mountains, Pietila Ranch, Dalquest station): no open access on record.
- Mule deer management units of 2019: made for counting deer, not the counties the season dates go by. So there are no hunting units.
- Parcels: the counties' lots were not looked into; most of the country here is large private ranches. There is no lots() here.
- State park trails: no open list with terms found. USGS and OpenStreetMap have them.
- Snowmobile trails: there are none.
"""
import arkansas
import montana
from kentucky import THIN, as_shape, counted, pieces, words

TPWD = "https://services1.arcgis.com/1mtXwieMId59thmg/arcgis/rest/services/"
PARKS, WILDLIFE = TPWD + "Texas_State_Parks_Boundaries/FeatureServer/0", TPWD + "WMA_Boundaries_4PublicDistribution/FeatureServer/0"
NOT_OPEN = ("Chinati Mountains",)              # look again now and then
CLASS = {"SP": "State Park", "SNA": "State Natural Area", "SHS": "State Historic Site", "SP/SHS": "State Park and Historic Site"}


def park_name(a):
    name, last = words(a["ParkName"]), CLASS.get(words(a["PropType"]), "")
    return name if not last or last in name or name.endswith(("Center", "Lodge")) else f"{name} {last}"


def sort_of(a):
    who, use = a["Mang_Name"], a["Des_Tp"] or ""
    if who in ("SPR", "SFW", "SDNR", "SLB", "OTHS") or who == "UNK" and use != "MIL":      # the state's own newer lists, and leased land
        return None
    return arkansas.sort_of(a)


def wildlife():
    counted(WILDLIFE, 45)
    for f in montana.everything(WILDLIFE, "LoName", batch=10, **THIN):
        name = words(f["attributes"]["LoName"])
        if "National " in name:      # on a national forest the Forest Service's own outline counts: this one spills onto private land beside it
            continue
        yield name[:-3] + "Wildlife Management Area" if name.endswith("WMA") else name, list(pieces(f))


def land(out, seen):
    counted(PARKS, 80)
    more = [((2, "State park", park_name(f["attributes"])), "2026", p)
            for f in montana.everything(PARKS, "ParkName,PropType", batch=10, **THIN)
            if not words(f["attributes"]["ParkName"]).startswith(NOT_OPEN) for p in pieces(f)]
    more += [((4, "State wildlife area", name), "2026", p) for name, ps in wildlife() for p in ps]
    arkansas.fill("TX", sort_of, out, seen, 10000, "Texas", more)


def hunt_areas(feature):
    """Wildlife management areas. A Texas permit and each area's own rules decide."""
    from shapely.ops import unary_union
    got = ((name, as_shape(unary_union(ps))) for name, ps in wildlife() if ps)
    return [feature({"kind": "access", "name": name}, g) for name, g in got if g]
