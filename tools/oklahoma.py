"""Oklahoma's own sources, used by the fetch tools for areas marked "OK" in areas.py. Checked 27 Dec 2026.
Its land() and hunt_areas() need the shapely library: run make_area.py with a Python that has it, as for washington.py.

- Wildlife management and public hunting areas: Oklahoma Department of Wildlife Conservation (ODWC), Public_WMA_Boundaries (104, edited
  22 Dec 2026). Terms: "only for informational purposes", not for property lines or ownership, no warranty. "There are actually probably a
  few more areas", the department says.
  https://services1.arcgis.com/jRf8jjFwxedITdFe/arcgis/rest/services/Public_WMA_Boundaries/FeatureServer/1
- All other public land: PAD-US 4.1, "Fee Managers", U.S. Geological Survey, only records of Oklahoma. Public domain, no warranty.
  https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Fee_Managers_PADUS/FeatureServer/0
  The state parks in it are old (2008). It does not say where land is private.

Left out on purpose:
- "CLO Lands" in PAD-US, 3.2 million acres: school trust land of the Commissioners of the Land Office, leased to farmers and others.
  Shading it as public would send people onto leased ground.
- The tribal areas in PAD-US are "Oklahoma Tribal Statistical Areas": whole counties, drawn for the census, private land and towns
  inside them. They do not show whose land it is, so nothing is shaded as tribal land here. Say so on the map's pages.
- Shading for wildlife areas on private land, or with no owner on record: hunters may enter, but the record does not make it public land. They
  are in the hunting layer.
- Parcels: no statewide layer was found. The counties sell theirs or do not say. So there is no lots() here.
- State park trails and boat ramps: no open state list found. OpenStreetMap has them.
- Deer zones: no open layer found; the state's hunting guide decides.
- Snowmobile trails: there are none.
"""
import arkansas
import montana
from kentucky import THIN, as_shape, counted, pieces, words

AREAS = "https://services1.arcgis.com/jRf8jjFwxedITdFe/arcgis/rest/services/Public_WMA_Boundaries/FeatureServer/1"
PUBLIC = ("ODWC", "COE", "USACE", "USACE COE", "CORP", "OWC")       # the state, the Army Corps, the state's water agency; forest and refuge land has better records


# The department's own page says private timber companies own these, though its file says "ODWC" (read 27 Dec 2026):
# https://www.wildlifedepartment.com/hunting/wma/southeast/honobia-creek-wma
TIMBER = ("Honobia Creek", "Three Rivers")


def name_of(a):
    name = words(a["WMANAME"]).replace(" - Leflore", " - LeFlore")
    return name + {"PFA": " Public Fishing Area", "PHA": " Public Hunting Area", "PFHA": " Public Fishing and Hunting Area"}.get(a["WMATYPE"], "") \
        if not name.endswith(("Area", "Unit")) and " Area " not in name else name


def sort_of(a):
    if a["Mang_Name"] in ("SFW", "SLB", "TRIB"):           # the state's newer list has the wildlife areas; the other two: see above
        return None
    if a["Unit_Nm"] == "Fort Sill National Cemetery":
        return None
    kind = arkansas.sort_of(a)
    return kind and (*kind[:2], kind[2].replace("Glass Mountains State Park", "Gloss Mountain State Park"))       # the state's own spelling


def records():
    counted(AREAS, 90)
    return montana.everything(AREAS, "WMANAME,WMATYPE,OWNERSHIP", batch=10, **THIN)


def land(out, seen):
    more = []
    for f in records():
        a = f["attributes"]
        if words(a["OWNERSHIP"]).upper() not in PUBLIC or words(a["WMANAME"]).startswith(TIMBER):
            seen["wildlife area on private land, or its owner not on record"] = seen.get("wildlife area on private land, or its owner not on record", 0) + 1
            continue
        more += [((4, "State wildlife area", name_of(a)), "2026", p) for p in pieces(f)]
    arkansas.fill("OK", sort_of, out, seen, 1400, "Oklahoma", more)


def hunt_areas(feature):
    """Every area on the state's list. Its own rules decide, area by area."""
    from shapely.ops import unary_union
    out = []
    for f in records():
        a, ps = f["attributes"], list(pieces(f))
        g = as_shape(unary_union(ps)) if ps else None
        if g and a["WMATYPE"] != "PFA":                     # fishing only
            timber = words(a["WMANAME"]).startswith(TIMBER)
            private = words(a["OWNERSHIP"]).startswith("Herron")
            out.append(feature({"kind": "access", "name": name_of(a) + (" (private timber land, permit needed)" if timber else " (private land, open to hunters under its own rules)" if private else "")}, g))
    return out
