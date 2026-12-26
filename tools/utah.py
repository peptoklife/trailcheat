"""Utah's own sources, used by the fetch tools for an area marked "UT" in areas.py. Checked 26 Dec 2026.

- Who manages the land: Trust Lands Administration, Land Ownership Agency (its new service; the old Land_Ownership one stopped
  being updated on 1 Dec 2026). Terms: "for REFERENCE USE ONLY and is not suitable for legal, engineering, or surveying
  purposes"; no liability. Private land is in it, so a tap can say so.
- Trails, trailheads, boat ramps and parcels: Utah Geospatial Resource Center (UGRC). Terms: Creative Commons Attribution 4.0,
  "as is", for information only. Credit: "Utah Geospatial Resource Center (UGRC), CC BY 4.0, changed" (thinned and sorted here).
  Parcels: the shape and record number of parcels of about 10 acres or more, nothing else. The layers have no owner names, but
  do have addresses: never ask for them.
- Hunting units: Division of Wildlife Resources, 2026 general season deer units. Terms: "For reference only", "as is".
  A new layer comes out every year: change DEER when it does.
- Wildlife and waterfowl management areas, walk-in, hunter and angler access: Division of Wildlife Resources, Public Access
  Properties. Terms: no warranty, no liability; its page calls it "for administrative and public use".
- Snowmobile trailheads: Utah state parks (2019). Terms: check with the land manager for what is there now.
- BLM routes and recreation sites: blm_public.py. BLM Utah lists some 39,000 road pieces, few of them with a season.

Left out on purpose:
- The state's groomed snowmobile trails (DPRSnowmobileRoutes): "not recommended the user utilize this information for exact
  route locations or navigation", and not drawn from GPS. The snow layer holds the Forest Service's trails only.
- The state's ATV day rides (DPR_ATV_Route_South, DPR_Day_Rides_North): for planning only, may not be the actual roads.
- UGRC trails that are roads, sidewalks, town paths or links, are not there yet or not official, are marked private, or were
  copied from OpenStreetMap (OpenStreetMap is asked directly).
- BLM's off-highway vehicle areas (BLM_UT_OHV): whole areas open, limited or closed, not routes; no layer for them yet.
"""
import re

import areas
import blm_public
import montana

LAND = "https://gis.trustlands.utah.gov/mapping/rest/services/Land_Ownership_Agency/FeatureServer/0"
UGRC = "https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/"
DWR = "https://services.arcgis.com/ZzrwjTRez6FJiOq4/arcgis/rest/services/"
TRAILS, TRAILHEADS, RAMPS = (UGRC + n + "/FeatureServer/0" for n in ("TrailsAndPathways", "UtahTrailheads", "BoatRamps"))
COUNTIES = UGRC + "UtahCountyBoundaries/FeatureServer/0"
DEER = DWR + "2026MuleDeerGeneralSeason2/FeatureServer/0"
ACCESS = DWR + "ULTRA_Properties_2_view/FeatureServer/0"
SNOW_HEADS = DWR + "DPR_Snowmobile_Trailheads/FeatureServer/0"

LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "PVT": "Private land", "STL": "State land", "ST": "State land",
             "STF": "State land", "STW": "State wildlife area", "STP": "State park", "BIA": "Tribal land",
             "NPS": "National Park Service land", "BOR": "Bureau of Reclamation land", "USFWS": "National wildlife refuge",
             "DOD": "Military land", "USA": "Military land", "USAF": "Military land", "DOE": "Department of Energy land"}
SPELLING = {"Tmpanogos": "Timpanogos", "Escalate": "Escalante", "Uinta-Wasatch-Cache-National": "Uinta-Wasatch-Cache National"}


def labels():
    """The records hold short codes ("BRMBR"); the service's own list says what they stand for."""
    import fetch_roads
    fields = {f["name"]: f for f in fetch_roads.get(LAND + "?f=json")["fields"]}
    out = {}
    for name in ("label_federal", "label_state"):
        out[name] = {c["code"]: c["name"] for c in fields[name]["domain"]["codedValues"]}
        for code, text in out[name].items():
            for wrong, right in SPELLING.items():
                text = text.replace(wrong, right)
            out[name][code] = text
    return out


def land(out, seen):
    import fetch_land
    words, forest = labels(), None
    for f in montana.everything(LAND, "land_mngr,label_federal,label_state,label_tribe", maxAllowableOffset=0.0003, geometryPrecision=5):
        a, rings = f["attributes"], (f.get("geometry") or {}).get("rings") or []
        who, kind = a["land_mngr"], LAND_KIND.get(a["land_mngr"])
        name = words["label_federal"].get(a["label_federal"], "") or words["label_state"].get(a["label_state"], "")
        if not kind or not rings or name == "Utah Department of Transportation Lands":      # highway yards and roadsides
            seen[name or who] = seen.get(name or who, 0) + 1
            continue
        if who == "BIA":
            name = a["label_tribe"] or ""
            if "Uintah" in name and float(areas.BOX_TEXT.split(",")[3]) < 38.7:      # the state's slip near Hovenweep, 150 miles from that reservation: no name rather than a wrong one
                name = ""
        elif who == "PVT" or name.endswith("Lands") and who != "STL" or who == "BLM" and "Monument" not in name:
            name = ""                    # "Bureau of Land Management Lands" says nothing new; wilderness has a layer of its own
        elif who == "STW" and not re.search("Management Area|Access|Game Area", name):
            kind = "State land"          # hatcheries and offices
        if who == "USFS" and not forest:
            forest = blm_public.forest_namer()
        for poly in fetch_land.clip(rings, areas.BOX):
            out.append({"type": "Feature", "properties": {"kind": kind, "name": forest(poly[0]) if who == "USFS" else name},
                        "geometry": {"type": "Polygon", "coordinates": poly}})


def trails(add, parts, done):
    """BLM's routes first, then the state's: whatever an earlier source has is not added again."""
    blm_public.add_trails("UT", add, parts)
    done()
    known = [line for trail, p, g in blm_public.routes("UT") if trail or p["closed"] for line in parts(g)]
    where = ("Status='EXISTING' AND Class='Trail' AND (CartoCode LIKE '1%' OR CartoCode LIKE '2%' OR CartoCode LIKE '5%' OR CartoCode LIKE '6%') "
             "AND (DataSource IS NULL OR DataSource NOT LIKE '%OSM%') AND (OtherRestrictions IS NULL OR OtherRestrictions<>'Known Private Access')")
    for f in montana.everything(TRAILS, "PrimaryName,MotorizedAllowed,DataSource", where, 200, geometryPrecision=6):
        p, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
        name = " ".join((p["PrimaryName"] or "").split())
        name = "" if name.lower() in blm_public.NO_NAME else name
        # In a national forest the motor vehicle use map decides, not the state's copy of the forest's trails.
        fs = re.search("USFS|NFS|Forest Service", p["DataSource"] or "")
        motor = p["MotorizedAllowed"] == "Yes" and not fs
        for line in paths:                    # where BLM has a record of its own, BLM's vehicles and dates stand
            says = motor and any(True for _ in blm_public.new_lines([line], known))
            add([line], name, "Utah UGRC", says, note="State record: motor vehicles allowed, kinds not listed" if says else "")


def lots(have, on_public, added):
    import fetch_lots
    w, s, e, n = areas.BOX
    # The layer measures in web Mercator, which stretches land here: 10 acres is about 40,470 square metres on the ground.
    import math
    least = round(40470 / math.cos(math.radians((s + n) / 2)) ** 2)
    counties, total = [f["attributes"]["NAME"] for f in montana.everything(COUNTIES, "NAME")], 0
    if not counties:
        raise SystemExit("no Utah county touches this area, though it is marked UT")
    for county in sorted(counties):
        service, count, twins = UGRC + "Parcels_" + county.title().replace(" ", "") + "/FeatureServer/0", 0, set()
        for ft in montana.everything(service, "OBJECTID", f"Shape__Area>={least}", 200, geometryPrecision=6):
            count += 1
            key = ("utah " + county.lower(), "", str(ft["attributes"]["OBJECTID"]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if not rings or str(rings) in twins:  # one shape is at times listed under several numbers
                continue
            twins.add(str(rings))
            if key in have:
                continue
            big = max(rings, key=len)
            added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                            "private": not on_public(fetch_lots.middle([tuple(p) for p in big]))},
                          "geometry": {"type": "Polygon", "coordinates": rings}}
        total += count
        print(f"utah, {county.title()} County: {count} parcels of about 10 acres or more in the area")
    if not total:
        raise SystemExit("Utah's counties sent no parcels at all: ask again")


def hunt_units(feature):
    """The label on the map reads "<name> unit <number>". Utah's units have names only."""
    got = [feature({"name": a["boundary_name"].strip() + " deer"}, g) for a, g in blm_public.shapes(DEER, "boundary_name")]
    if not got:                   # the Book Cliffs are drawn for limited hunts only and lie in none of these units: right, if the list itself is whole
        if (montana.ask(DEER, where="1=1", returnCountOnly="true").get("count") or 0) < 25:
            raise SystemExit("Utah's deer units did not come: ask again")
        print("Utah: no general season deer unit covers this area")
    return got


def hunt_areas(feature):
    out = []
    for a, g in blm_public.shapes(ACCESS, "name,type_,closureDates", "type_ IN ('Wildlife Management Area','Waterfowl Management Area',"
                                  "'Walk-In Access','Walk In Access','Angler Access','Hunter Access')", 0.00005):
        name, shut = " ".join((a["name"] or a["type_"]).split()), " ".join((a["closureDates"] or "").split()).strip(" .")
        name = name.replace("WMA", a["type_"]) if a["type_"].endswith("Management Area") else re.sub(r"\bWIA\b", "walk-in access", name)
        if a["type_"].startswith("Walk") and "walk" not in name.lower():
            name += " walk-in access"
        if shut and not re.match("no seasonal|none|null", shut, re.I):
            shut = "closed " + shut[0].upper() + shut[1:] if re.match("jan|feb|mar|nov|dec", shut, re.I) else shut[0].lower() + shut[1:]
            name += f" ({shut})"
        out.append(feature({"kind": "access", "name": name}, g))
    return out


def access(add):
    """Boat ramps, trailheads and snowmobile trailheads, for fetch_access.py. Private ramps are left out: who may use them is not said."""
    boat = {"any": "Boat ramp", "small motorized": "Ramp for small motorboats", "float": "For rafts, canoes and kayaks",
            "airboat": "Airboat ramp"}
    for f in montana.everything(RAMPS, "Name,Water_body,Vessels,AGENCY", "AGENCY<>'Private'", 200, geometryPrecision=6):
        a, g = f["attributes"], f["geometry"]
        add([g["x"], g["y"]], a["Name"], "siteBoat", "Utah state list of boat ramps. Water levels, fees and closures change: check before you go.",
            boat=boat.get(a["Vessels"], ""), on=a["Water_body"])
    for f in montana.everything(TRAILHEADS, "PrimaryName", "PrimaryName IS NOT NULL", 200, geometryPrecision=6):
        name, g = f["attributes"]["PrimaryName"].strip(), f["geometry"]
        add([g["x"], g["y"]], name if re.search(r"trail ?head", name, re.I) else name + " Trailhead", "siteTrailhead",
            "Utah state list of trailheads, gathered in 2014: it may have moved or closed.")
    for f in montana.everything(SNOW_HEADS, "Name", "Name IS NOT NULL", 200, geometryPrecision=6):
        g, name = f["geometry"], f["attributes"]["Name"].strip()
        add([g["x"], g["y"]], "Snowmobile trailhead" if name.lower() == "site" else name, "siteSno", "Utah state parks list of snowmobile trailheads, 2019. Ask the land manager what is there now.")
