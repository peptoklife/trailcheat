"""Maine's own sources, used by the fetch tools for an area marked "ME" in areas.py. Checked 27 Dec 2026.
Its land() needs the shapely library: run make_area.py with ~/.cache/trailcheat/venv/bin/python.

All are public ArcGIS layers of the State of Maine (services1.arcgis.com/RbMX0mRVOFNTdLzd), no account, no key.

- Who manages the land: Maine Conserved Lands (Department of Agriculture, Conservation and Forestry; item ad59f27a21f24f19bb005868a04b65a3,
  changed 15 Dec 2026). Terms: "The ownership lines do not represent legal boundaries nor are the ownership lines a survey ... Access to
  these lands is not implied." Only land owned outright by the United States, the state, or a town (parks, forests and preserves of 10 acres and more).
- Hunting: Wildlife Management Districts (Department of Inland Fisheries and Wildlife; item 23d48d9e32294c8d9bf86d52a877b2f2). Terms: "may be used
  and redistributed without written permission ..., but may not be sold"; for reference only, the written descriptions decide.
- Boat launches: Maine Boat Launches GeoLibrary (Bureau of Parks and Lands; item cd972a435f8644eb94ad89e582f6a4f8, 2021). Terms: "Public use.
  Users assume any risks associated with use of this data."
- Parcels of 10 acres or more, shape and record number only. Unorganized townships: Maine Revenue Service (item 242962c7e6874cd3bad2d6de5c947252),
  "Public domain". Organized towns: Maine GeoLibrary (item 346131b710a645ffb624f448a9cba6d4), "free to use by private and commercial entities
  with appropriate attribution"; "not ... survey-grade"; some of it more than twenty years old, and not every town is in it.
  The layers have fields for addresses and for the two sides of a sale: never ask for those.

Trails come from USGS (which holds the National Park Service's own in Acadia) and OpenStreetMap: the state publishes no trail layer with terms.

Left out on purpose:
- Easements, land trusts' own land, water district and university land: private, or no word that people may enter. Counted, not drawn.
- A record that says "Do not promote/publish without permission".
- Snowmobile and ATV trails: no list published by the state was found, only the clubs' own maps (Maine Snowmobile Association, ATV Maine). Ask them first.
- ACAD_HikingTrails_2022 and Lake Access AGOL, on the state's server: no terms, and not said whose they are.
- Wildlife Management Area Access Points: "may not be distributed ... without the written permission of the Commissioner".
- Maine Trail Finder and Trailforks: their data may not be passed on.

Rules worth knowing (Baxter State Park rules of 2024, baxterstatepark.org; nps.gov/acad, read 27 Dec 2026): LAND_RULES in js/map.js.
"""
import re

import areas
import blm_public
import montana

GIS = "https://services1.arcgis.com/RbMX0mRVOFNTdLzd/arcgis/rest/services/"
LAND = GIS + "Maine_Conserved_Lands_All/FeatureServer/0"
DISTRICTS = GIS + "WMD/FeatureServer/0"
LAUNCHES = GIS + "Maine_GeoLibrary_Structure/FeatureServer/1"
ACRES10 = "Shape__Area>=40470"                # square metres on the ground (UTM 19), checked against the layer's own acres
PARCELS = (("maine", GIS + "Maine_Unorganized_Parcel_Layers_view/FeatureServer/0",
            f"{ACRES10} AND (WATERTYPE IS NULL OR WATERTYPE=0) AND (ROWTYPE IS NULL OR ROWTYPE=0)"),
           ("maine towns", GIS + "Maine_Parcels_Organized_Towns/FeatureServer/10",
            f"{ACRES10} AND (TYPE IS NULL OR (TYPE NOT LIKE '%ROW%' AND TYPE NOT IN ('ROAD','Railroad','RR','Water','Submerged','Tidal','Shore','Ledge',"
            "'Duplicate','Easement','PIER','DAM','Traffic Island','TRAFFIC ISLE')))"))


def words(v):
    return " ".join(str(v or "").split())


# ---- Land
def cut_up(found, out, state):
    """Writes found, [((rank, kind, name), shape)], to out so that no ground is shaded twice: the lower rank wins. new_york.py uses it too."""
    from shapely import set_precision
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    if not found:
        raise SystemExit(f"no public land at all in this part of {state}: ask again")
    found.sort(key=lambda t: t[0][0])
    tree, cut = STRtree([p for _, p in found]), 0
    for i, ((_, kind, name), p) in enumerate(found):
        over = [found[j][1] for j in tree.query(p, predicate="intersects") if j < i]
        rest = p.difference(unary_union(over)) if over else p
        cut += rest.area < p.area * 0.99
        for q in getattr(rest, "geoms", [rest]):              # slivers left by the cutting, less than about 15 m wide, are dropped
            if q.geom_type != "Polygon" or q.area < 1e-8 or over and q.buffer(-0.00008).is_empty:
                continue
            q = set_precision(q, 0.00001)
            for r in getattr(q, "geoms", [q]):
                if r.geom_type == "Polygon" and not r.is_empty:
                    out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {
                        "type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in e.coords] for e in (r.exterior, *r.interiors)]}})
    print(f"{state}: {len(found)} pieces, {cut} cut where a better record already had the ground")


def pieces(f):
    """The parts of one record that lie in this area, as shapely shapes."""
    from shapely.geometry import Polygon
    import fetch_land
    for poly in fetch_land.clip((f.get("geometry") or {}).get("rings") or [], areas.BOX):
        p = Polygon(poly[0], poly[1:]).buffer(0)
        yield from (q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and q.area > 1e-8)


def tidy(v):
    """"MOUNT CHASE STATE FOREST" -> "Mount Chase State Forest"; "Seboeis Plt" -> "Seboeis Plantation"."""
    v = re.sub(r"\s+Phase I+$", "", words(v))
    v = v.title() if v.isupper() else v
    v = re.sub(r"Millinockett", "Millinocket", re.sub(r"\bWels\b", "WELS", re.sub(r"\bPlt\b", "Plantation", v)))
    return re.sub(r"\bNWR\b", "National Wildlife Refuge", re.sub(r"\bWMA\b", "Wildlife Management Area", v))


def sort_of(a):
    """One record -> (rank, kind on the map, name); None: left out."""
    who, use, name = words(a["HOLD1_NAME"]).lower(), words(a["DESIGNATION"]), tidy(a["PROJECT"])
    if not words(a["CONS1_TYPE"]).startswith("Fee") or "do not promote" in words(a["PUB_ACCESS"]).lower() or use.startswith(("Private", "Wetlands")) or "easement" in name.lower():
        return None
    if a["HOLD1_TYPE"] == "Federal":
        if "Appalachian" in name:
            return 1, "National Park Service land", "Appalachian Trail land"
        if "fish and wildlife" in who:
            return 1, "National wildlife refuge" if "Refuge" in name else "US Fish and Wildlife Service land", name
        return (1, "National Park Service land", name) if re.search(r"national (park|monument)", name + use, re.I) else (1, "Other federal land", name)
    if a["HOLD1_TYPE"] == "State":
        if "baxter" in who:
            return (2, "State land", name) if "Forest" in name else (2, "State park", "Baxter State Park")
        if "university" in who or "Nursery" in name:
            return None
        if use == "State Wildlife Management Area":
            return 3, "State wildlife area", name if "Management Area" in name else f"{name} Wildlife Management Area".strip()
        if use == "State Park":
            return 3, "State park", name if re.search("Park|Waterway", name) else f"{name} State Park"
        if use in ("Public Land", "State Ecological Reserve"):
            return 4, "State land", name if re.search(r"\b(Unit|T\d+)\b", name, re.I) or not name else f"{name} Public Land"
        return 5, "State land", "" if name in ("Island", "Unnamed Island", "None") else name
    if a["HOLD1_TYPE"] == "Municipal" and re.search("Park|Forest|Preserve|Public Land", use) and (a["CALC_AC"] or 0) >= 10 and "National Park" not in name:       # one record of the town names the park as its owner
        return 6, "Local government land", name
    return None


def land(out, seen):
    found = []
    for f in montana.everything(LAND, "PROJECT,DESIGNATION,CONS1_TYPE,HOLD1_NAME,HOLD1_TYPE,PUB_ACCESS,CALC_AC", batch=40, maxAllowableOffset=0.0001, geometryPrecision=5):
        a, sort = f["attributes"], sort_of(f["attributes"])
        if not sort:
            key = f"{words(a['CONS1_TYPE'])}, {words(a['HOLD1_TYPE'])}"
            seen[key] = seen.get(key, 0) + 1
            continue
        found += [(sort, p) for p in pieces(f)]
    cut_up(found, out, "Maine")


# ---- Hunting
def hunt_units(feature):
    got = [feature({"name": f"Maine wildlife management district {a['IDENTIFIER']}"}, g) for a, g in blm_public.shapes(DISTRICTS, "IDENTIFIER")]
    if not got:
        raise SystemExit("Maine's wildlife management districts did not come: they cover the state, so ask again")
    return got


# ---- Parcels
def lots(have, on_public, added):
    """Shape and record number only."""
    import california
    for county, url, where in PARCELS:
        count = 0
        for ft in montana.everything(url, "OBJECTID", where, 200, geometryPrecision=6):
            count += 1
            key = (county, "", str(ft["attributes"]["OBJECTID"]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if rings and key not in have:
                big = max(rings, key=len)
                added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": county, "private": not california.mostly_public(big, on_public)},
                              "geometry": {"type": "Polygon", "coordinates": rings}}
        print(f"{county}: {count} parcels of 10 acres or more in the area")


# ---- Boat launches, for fetch_access.py
def access(add):
    for f in montana.everything(LAUNCHES, "WATER_BODY,MCD,TYPE,TYPERAMP,TIDE_COMBO,FLOATS,TOILETS,RIGPARK", "TYPE IN ('TR','CI')", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry") or {}
        water, town, surface = words(a["WATER_BODY"]), words(a["MCD"]), words(a["TYPERAMP"]).lower()
        if not isinstance(g.get("x"), (int, float)) or not water:
            continue
        boat = "Hand carry only" if a["TYPE"] == "CI" else "Boat ramp" + (f" ({surface})" if surface in ("hard", "gravel") else "")
        if a["TIDE_COMBO"] == "Part-Tide Ramp":
            boat += ", not at low tide"
        if a["FLOATS"] == "Yes":
            boat += ", floats in season"
        add([g["x"], g["y"]], f"{water} boat launch, {town}" if town else f"{water} boat launch", "siteBoat",
            "Maine list of public boat launches (2021). Fees, floats and closures change: check before you go.", boat=boat, on=water,
            toilets={"Yes": "yes", "Seasonal": "in season"}.get(a["TOILETS"], ""))
