"""South Dakota's own sources, used by the fetch tools for areas marked "SD" in areas.py. Checked 26 Dec 2026.
land() needs the shapely library: run make_area.py with a Python that has it, as for washington.py.

The state's words for all it publishes (gfp.sd.gov/disclaimer): "Anyone may view, copy or distribute information found on the State's
website for personal or informational use"; no warranty, use at your own risk. The three services of ert.gfp.sd.gov below state no terms
of their own and name "SDGFP" as their source. Credit: "South Dakota Game, Fish and Parks".

- Reservations, national parks, military and other federal land: BLM's national Surface Management Agency map, as montana.py uses it.
  https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale/MapServer (21, 23, 27, 28)
  Terms: "as is", neither a legal document nor a survey, cite BLM and say what was changed (here: thinned, cut at the state line).
  Its tribal layer draws whole reservations here, private lots included (16 of 25 random points in Pine Ridge, 25 of 25 in Rosebud lie on
  lots BLM's own records call private), so the name says so.
- State line, to cut those at: US Census Bureau, TIGERweb, public domain.
  https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0
- State parks, game production areas, school and public lands; national forests and grasslands, BLM land, dams, refuges and waterfowl areas:
  Game, Fish and Parks, which takes the federal ones from each agency "every April" (its words).
  https://ert.gfp.sd.gov/arcgis/rest/services/SD_Public/ReferenceLayers_LandStewardship/MapServer (0, 1, 2, 4)
  School land was drawn from county maps "of varying scales and accuracies" (the department's words). No date is given.
- State park trails: Game, Fish and Parks, 298 lines. Hiking, bicycle and horse trails; the record marks none of them for motors.
  https://ert.gfp.sd.gov/arcgis/rest/services/SD_Public/RecreationalTrails/MapServer/0
- Boat ramps: Game, Fish and Parks, 544 points. The copy stands still at about December 2025 (its remarks speak of docks taken out then), so its
  "Closed", "Cannot Launch" and "No Dock" are last winter's and are not passed on.
  https://ert.gfp.sd.gov/arcgis/rest/services/SD_Public/BoatRamps/MapServer/0
- Snowmobile parking lots in the Black Hills: Game, Fish and Parks, the list behind its snowmobile brochure, December 2025.
  https://services.arcgis.com/jWPBXspaQsJStWX8/arcgis/rest/services/Snowmobile_Businesses_and_Amenities_view/FeatureServer/1
  No terms on the item itself; the state's words above apply. Season December 15 to March 31: gfp.sd.gov/snowmobiling .

The national sources do the rest: the Forest Service's motor vehicle use map (Black Hills, Buffalo Gap, Fort Pierre, Grand River, Custer
Gallatin) and its snow trails. BLM lists no road or trail at all in South Dakota (0 records on 26 Dec 2026), so blm_public is not asked for routes.

Left out on purpose:
- Hunting units (deer, elk, antelope, turkey, waterfowl), walk-in areas, the Public Hunting Atlas and the live campground, dock and ramp lists: the
  department's own services are marked "Limit Usage in place" and refuse everyone but its own maps. Ask the department for a copy. The open layer
  Deer_Archery_Muzzle_Boundaries holds only three huge archery units (statewide, West River, East River), which would mislead.
- The state's snowmobile trails (SnowTrails_LimitedUse): the same limit. The snow layer holds the Forest Service's trails only.
- BLM's own South Dakota land file (BLM_SD_SMA_Surface_Ownership_Polygon, 1,266,794 pieces, last edited November 2024): about 243,700 pieces have
  no owner filled in, among them much of the Pine Ridge, Cheyenne River and Standing Rock reservations and of Buffalo Gap National Grassland. It
  looks complete and is not. Private land is therefore not named here either.
- Parcels, so there is no lots() here. No statewide layer was found. Pennington County's (Rapid City-Pennington County GIS, open data, CC BY 4.0,
  https://gis.rcgov.org/server/rest/services/OpenData/TaxParcels/FeatureServer/0) may be reused, but its server refuses Python's usual requests (403):
  ask the county, or have a person download it. It holds names and addresses: shape and record number only. Minnehaha County states no terms;
  Sioux Falls (CC BY 4.0) is nearly all town lots.
- The Nature Conservancy's lands (layer 3): private, and whether the public may enter is not said.
- The state's own off-highway vehicle areas (Oahe Downstream, Revheim Bay): no open service with their place or outline was found.
"""
import re

import areas
import blm_public
from montana import everything

NATIONAL = "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale/MapServer/"
STATE_LINE = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0"
GFP = "https://ert.gfp.sd.gov/arcgis/rest/services/SD_Public/"
STEWARD = GFP + "ReferenceLayers_LandStewardship/MapServer/"
GAME, PARKS, SCHOOL, FEDERAL = (STEWARD + n for n in "0124")
TRAILS = GFP + "RecreationalTrails/MapServer/0"
RAMPS = GFP + "BoatRamps/MapServer/0"
SNOW_LOTS = "https://services.arcgis.com/jWPBXspaQsJStWX8/arcgis/rest/services/Snowmobile_Businesses_and_Amenities_view/FeatureServer/1"
BY = "South Dakota Game, Fish and Parks"

# the state's word for the owner -> the kind on the map. Forests and grasslands carry their own name in it, the rest have it in ORGNAME.
FEDERAL_KIND = {"Corps of Engineers": "Army Corps of Engineers land", "Bureau of Reclamation": "Bureau of Reclamation land", "Bureau of Land Management": "BLM land",
                "USFWS Wildlife Refuge": "National wildlife refuge", "Waterfowl Production Area": "US Fish and Wildlife Service land"}
NATIONAL_KIND = (("23", "National Park Service land"), ("21", "Military land"), ("28", "Other federal land"), ("27", "Tribal land"))
# BLM's map leaves out the parks' names: boxes around them
NATIONAL_PARKS = {"Badlands National Park": (-102.95, 43.4, -101.8, 44.0), "Wind Cave National Park": (-103.6, 43.45, -103.3, 43.7),
                  "Mount Rushmore National Memorial": (-103.5, 43.85, -103.42, 43.92), "Jewel Cave National Monument": (-103.88, 43.7, -103.78, 43.77)}
ELLSWORTH = (-103.2, 44.08, -103.0, 44.2)      # BLM's map may give the air force base here to the Army Corps: closed ground, not a lake shore
PARK_CLASS = {"SP": "State Park", "RA": "Recreation Area", "NA": "Nature Area", "LUA": "Lakeside Use Area"}
SHORT = (("PWA", "Public Water Access"), ("WAA", "Water Access Area"), ("LUA", "Lakeside Use Area"), ("RA", "Recreation Area"), ("GPA", "Game Production Area"))


def words(v):
    return " ".join(str(v or "").split())


def off(v):
    """The records say yes and no in many ways: "Yes", "1", "No", "0", "False", or nothing."""
    return str(v).strip().lower() in ("no", "0", "false")


def spell(name):
    for short, full in SHORT:
        name = re.sub(rf"\b{short}\b", full, name)
    return name


def with_class(name, kind):
    return name if not kind or kind.lower() in name.lower() else f"{name} {kind}"


def land(out, seen):
    """Puts South Dakota's public land into out. The first list wins where two hold the same ground: state parks and game areas (often
    on federal land the state looks after), then the state's list of federal land, then parks and
    bases from BLM's national map, then school land, then the reservations."""
    try:
        from shapely import set_precision
        from shapely.geometry import Polygon, box
        from shapely.ops import unary_union
        from shapely.strtree import STRtree
    except ImportError:
        raise SystemExit("south_dakota.land needs shapely: run this with a Python that has it")
    import fetch_land

    def pieces(g, least=1e-8):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and p.area > least:
                yield p

    def polygons(f):
        return [Polygon(r[0], r[1:]).buffer(0) for r in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX)]

    def skip(why):
        seen[why] = seen.get(why, 0) + 1

    found, thin = [], dict(maxAllowableOffset=0.0002, geometryPrecision=5)       # (kind, name, shape), the list that wins first
    for f in everything(PARKS, "ParkName,Class", **thin):
        a = f["attributes"]
        name = words(a["ParkName"])
        if not name or "Snowmobile Trails" in name:                    # the trail program's yard, not a park
            skip("state: " + (name or "park without a name"))
            continue
        found += [("State park", with_class(name.replace(" LUA", ""), PARK_CLASS.get(a["Class"], "")), p) for p in polygons(f)]
    for f in everything(GAME, "AreaName,ClassName", **thin):
        a = f["attributes"]
        if a["ClassName"] not in ("G", "Z", "W"):
            skip(f"state: game area of class {a['ClassName']}")         # leased for a time
            continue
        kind, last = ("State land", "Water Access Area") if a["ClassName"] == "W" else ("State wildlife area", "Game Production Area")
        found += [(kind, with_class(spell(words(a["AreaName"])), last), p) for p in polygons(f)]
    for f in everything(FEDERAL, "OWNERSHIP,ORGNAME", batch=10, **thin):
        a = f["attributes"]
        owner, name = words(a["OWNERSHIP"]), re.sub(r"\bWPA\b", "Waterfowl Production Area", words(a["ORGNAME"]))
        kind = FEDERAL_KIND.get(owner) or ("National forest" if re.search("National (Forest|Grassland)$", owner) else "")
        if not kind:
            skip("state: federal land of " + owner)
            continue
        name = owner if kind == "National forest" else "" if name == owner else name.replace("Resevoir", "Reservoir").replace("Wetland Refuge", "Wildlife Refuge")
        found += [(kind, name, p) for p in polygons(f)]
    # BLM's map does not stop at the state line, and the neighbours have their own lists
    state = unary_union([p for f in everything(STATE_LINE, "NAME", "STATE='46'", geometryPrecision=6) for p in polygons(f)])
    if state.is_empty:
        raise SystemExit("South Dakota's outline did not come, or this area lies outside the state")
    for layer, kind in NATIONAL_KIND:
        if kind == "Tribal land":                                       # before the reservations, or their outlines would hide it
            for f in everything(SCHOOL, "OBJECTID", **thin):
                found += [("State land", "School and Public Lands", p) for p in polygons(f)]
        for f in everything(NATIONAL + layer, "ADMIN_UNIT_NAME,ADMIN_AGENCY_CODE", batch=5, **thin):
            a = f["attributes"]
            for p in polygons(f):
                name, at = words(a["ADMIN_UNIT_NAME"]), p.representative_point() if not p.is_empty else None
                if not at:
                    continue
                if layer == "21":
                    base = ELLSWORTH[0] < at.x < ELLSWORTH[2] and ELLSWORTH[1] < at.y < ELLSWORTH[3]
                    if a["ADMIN_AGENCY_CODE"] == "USACE" and not base:                  # lake shores: the state's list has them, with names
                        continue
                    name = "Ellsworth Air Force Base" if base else name
                if layer == "23" and not name:
                    name = next((nm for nm, (w, s, e, n) in NATIONAL_PARKS.items() if w < at.x < e and s < at.y < n), "")
                if name.endswith("Reservation"):
                    name += " (whole outline, private lots inside too)"
                found += [(kind, name, q) for q in pieces(p.intersection(state))]
    if not found:
        raise SystemExit("no public land at all in this area: ask again")

    here, cut = box(*areas.BOX), 0
    tree = STRtree([p for _, _, p in found])
    for i, (kind, name, p) in enumerate(found):
        over = [found[j][2] for j in tree.query(p, predicate="intersects") if j < i]
        rest = (p.difference(unary_union(over)) if over else p).intersection(here)
        cut += rest.area < p.area * 0.99
        for q in pieces(rest):
            if over and q.buffer(-0.00008).is_empty:                    # a sliver the cutting left, under about 15 m wide
                continue
            small = set_precision(q, 0.00001)                            # five decimals, and still a sound shape after the rounding
            for z in pieces(small):
                rings = [[[round(x, 5), round(y, 5)] for x, y in r.coords] for r in (z.exterior, *z.interiors)]
                out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": rings}})
    print(f"South Dakota: {len(found)} pieces, {cut} cut where another list already had the ground")


def trails(add, parts, done):
    """State park trails. Whatever USGS already has is not added again. None is a motor trail."""
    done()
    left = 0
    for f in everything(TRAILS, "TrailName,Division,Motorized,Visible", "1=1", 100, geometryPrecision=6):
        a, paths = f["attributes"], [p for p in (f.get("geometry") or {}).get("paths") or [] if len(p) > 1]
        name = words(a["TrailName"])
        if not paths or off(a["Visible"]) or a["Division"] == "Non-State" or "archery range" in name.lower() or words(a["Motorized"]).lower() in ("yes", "1", "true"):
            left += 1                            # other agencies' trails come from those agencies; a motor record would need a look first
            continue
        add(paths, "" if name.lower() in blm_public.NO_NAME else name, BY)
    if left:
        print(f"South Dakota: {left} trail records left out (not for show, or another agency's)")


def hunt_units(feature):
    print("South Dakota: no hunting units, the state's service is closed to other maps")
    return []


def hunt_areas(feature):
    """Game production areas: state land kept for wildlife and hunting."""
    return [feature({"kind": "access", "name": with_class(spell(words(a["AreaName"])), "Game Production Area")}, g)
            for a, g in blm_public.shapes(GAME, "AreaName", "ClassName IN ('G','Z')", 0.00005)]


FEE = (("no fee", "No fee"), ("none", "No fee"), ("state park", "State park entrance license needed"), ("tribal", "Tribal permit or fee"),
       ("federal", "Federal day use pass needed"), ("fee", "Fee charged"))


def access(add):
    """Boat ramps and snowmobile parking, for fetch_access.py. Ramps on private ground, and those the state does not show, are left out."""
    for f in everything(RAMPS, "Name,Ownership,NumLanes,Fee,Display", "1=1", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry")
        owner, name, n = words(a["Ownership"]), spell(words(a["Name"])), a["NumLanes"] or 0
        if not g or not name or off(a["Display"]) or owner == "Private":
            continue
        small = re.search("canoe|kayak", name, re.I)
        fee = "Tribal permit or fee" if owner == "Tribal" else next((say for word, say in FEE if word in words(a["Fee"]).lower()), "")
        add([g["x"], g["y"]], name, "siteBoat", "South Dakota state list of boat ramps, about December 2025. Water levels, ice, fees and closures change: check before you go.",
            boat="For canoes and kayaks" if small else "Boat ramp" + (f", {n} lanes" if 1 < n < 10 else ""), fee=fee)
    for f in everything(SNOW_LOTS, "Label,Facilities", "Feat_Name='0'", 100, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry")
        name = re.sub(r" Lot$", "", words(a["Label"]))
        if g and name:
            add([g["x"], g["y"]], name + " snowmobile parking", "siteSno", "South Dakota Game, Fish and Parks list of snowmobile parking, December 2025. Ask the state what is open now.",
                season="December 15 to March 31", toilets="yes" if "Restroom" in words(a["Facilities"]) else "")
