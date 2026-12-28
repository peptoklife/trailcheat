"""Louisiana's own sources, used by the fetch tools for areas marked "LA" in areas.py. Checked 27 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Louisiana. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  National forest and army land is of 2024, refuges of 2021. State records are old (2008): outlines may have changed. It does not say
  where land is private.

Left out on purpose:
- "Calcasieu River", "Six Mile Creek" and others that PAD-US files under the state's wildlife department: scenic rivers, a rule about
  the water. Their banks are largely private.
- "Division of State Lands", "State Lands" and the lake beds: scattered, of 2008, often leased.
- Wildlife management areas on private timber land (West Bay, Boise Vernon and others): leased by the state for hunting, from a list of
  2008. Whether a lease still runs is not on record there: ask the Department of Wildlife and Fisheries.
- Wildlife management areas of the Department of Wildlife and Fisheries (LDWF_WMA, 2024): its record declines any warranty and does not
  say that others may use it. Ask the department before that changes.
- Hunting units: not looked into. The state's booklet decides.
- Parcels: no statewide layer was found. So there is no lots() here.
- Snowmobile trails: there are none.
"""
import arkansas


def sort_of(a):
    if a["Mang_Name"] in ("SFW", "SDNR", "OTHS", "SLB", "UNK"):
        name = arkansas.name_of(a)
        return (4, "State wildlife area", name) if a["Mang_Name"] == "SFW" and name.endswith("Wildlife Management Area") else None
    return arkansas.sort_of(a)


def land(out, seen):
    arkansas.fill("LA", sort_of, out, seen, 1300, "Louisiana")


def hunt_areas(feature):
    """Wildlife management areas on the state's own land. Each area's own rules decide."""
    return arkansas.wildlife("LA", sort_of, feature)
