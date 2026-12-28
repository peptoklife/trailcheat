"""Missouri's own sources, used by the fetch tools for areas marked "MO" in areas.py. Checked 27 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Who manages the land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Missouri. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  National forest land is of October 2024, park service land of 2022, dam land of 2015. Conservation areas and state parks are of
  2011: outlines may have changed, and newer places (Echo Bluff State Park) are not in it. It does not say where land is private.

Left out on purpose:
- Conservation Area Boundaries of the Missouri Department of Conservation (MDC): its record says that reproduction, redistribution
  or use in other applications "is not authorized by the Department".
- MDC lands and trails as handed out by the Missouri Spatial Data Information Service (January 2026): their records only decline
  any warranty, but MDC's own words above speak against using them. Ask the department before that changes.
- Natural areas: some are private ground, and the record does not say which. Most lie inside a forest or conservation area.
- River and lake accesses, tower sites, offices, land trusts' land, and parks under 10 acres.
- Hunting units: not looked into. Conservation areas are drawn; the department's booklet and each area's own rules decide.
- Parcels: no statewide layer was found. So there is no lots() here.
- Snowmobile trails: there are none.
"""
import arkansas

FIX = {"Wildife": "Wildlife", " And ": " and ", " Of ": " of ", "Henning (Ruth and Paul)": "Ruth and Paul Henning", "Montauk Fish Hatchery/Trout Park": "Montauk State Park"}


def name_of(a):
    name = arkansas.name_of(a)
    for wrong, right in FIX.items():
        name = name.replace(wrong, right)
    return name


def sort_of(a):
    name = name_of(a)
    if a["Mang_Name"] in ("UNK", "OTHS", "SFW", "SDNR"):              # the state's land carries no manager in this record
        if a["Pub_Access"] not in ("OA", "RA") or (a["GIS_Acres"] or 0) < 10:
            return None
        if name.endswith("State Park"):
            return 2, "State park", name
        if name.endswith(("Conservation Area", "Wildlife Area", "State Forest")):
            return 4, "State wildlife area", name
        return None
    return arkansas.sort_of(a)


def land(out, seen):
    arkansas.fill("MO", sort_of, out, seen, 3500, "Missouri")


def hunt_areas(feature):
    """Conservation areas. Each area's own rules decide."""
    return arkansas.wildlife("MO", sort_of, feature, "'UNK','OTHS','SFW','SDNR'")
