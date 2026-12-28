"""New Mexico's own sources, used by the fetch tools for an area marked "NM" in areas.py. Checked 26 Dec 2026.

- Who manages the land: BLM New Mexico, Surface Management Agency (LAND). Terms: "No warranty is made by the Bureau of Land
  Management as to the accuracy, reliability, or completeness of these data"; may change without notice. Credit BLM. Private land
  is in it, so a tap can say so. It has no names, so they come from the outlines below.
- Names for that land, by where a piece lies: state parks (PARKS), State Game Commission lands (WILDLIFE), reservations and pueblos
  (TRIBES, Bureau of Indian Affairs: "for illustrative and reference purposes only", not for legal, survey or navigation use),
  National Park Service units (NPS: a tool for GIS analysis, not for legal purposes, no liability), wildlife refuges (REFUGES, Fish and
  Wildlife Service: resource grade, not every area is open) and BLM's monuments and conservation areas (MONUMENTS, BLM terms).
- State park outlines, visitor centers and trails: Energy, Minerals and Natural Resources Department (EMNRD), State Parks. No terms
  stated on the services. The department's website disclaimer: "assumes no responsibility for any errors or omissions".
  An older copy of the park outlines says they do not define legal boundaries. Trails: 670 lines, most without a name.
- Hunting units: New Mexico Department of Wildlife (formerly Game and Fish), Game Management Units, updated 31 Aug 2026. Terms, the same on all
  its layers here: "a courtesy for general location purposes only", no warranty. Credit "New Mexico Department of Wildlife".
- Hunting access: its State Game Commission Lands (updated 7 Dec 2026) and Open Gate properties (updated 30 Oct 2026: private land
  leased for licensed hunters and anglers, each with an end date; one that has run out is left out). Get both again each April.
- Boat ramps: its NM Boat Ramps, updated 25 Nov 2026, 67 ramps.
- Riding areas: the state's list of designated OHV areas (ridenm.dgf.nm.gov/ride). The ten on BLM land are in OHV below; place and
  limits from each one's page on blm.gov, a federal work. The point is the middle of that page's map, not a gate or a parking lot.
- BLM routes and recreation sites: blm_public.py. BLM lists only some 1,070 routes for the whole state, so most roads on BLM land come
  from USGS and OpenStreetMap, and nothing says which are open. Its trails are nearly all "not assessed": see trails().

Rules a tap should carry (State Land Office, nmstatelands.org/outdoorrecreation, and rule 19.2.19 NMAC): recreation on state trust land
needs the office's permit (35 dollars a year), and off-road driving there is prohibited.

Left out on purpose:
- Parcels: the state engineer's parcel service asks for a login. Dona Ana County's states no license and carries owners. No statewide layer
  that may be reused was found. A tap still says "Private land", from the land records above.
- The State Land Office's own files (trust land, White Peak public roads): downloading them "indicates acceptance of the terms", which is
  for the owner to decide. Its hunting service is old too: the ranch agreements in it ran out in 2018.
- Official state snowmobile or OHV trail lines: no such data was found. Of the Forest Service's ten snow trails only two allow
  snowmobiles: see SNOW_WHERE.
- Four designated riding areas not on BLM land (Gallup OHV Park, Montessa Park, La Tierra, Manzanita Mountains): no agency record with their place found.
- Special hunting areas (NMDGF_Designated_Areas): they cite the 2024-25 rule book. Elk zones, private ranches in the elk and pronghorn
  programs, fishing points and officers' districts: not for this map.
- State park campsites (2,024 single points): OpenStreetMap has the campgrounds. Park trailheads, parking and boating: a few parks only.
"""
import datetime
import re

import areas
import blm_public
import montana

LAND = "https://gis.blm.gov/nmarcgis/rest/services/Lands/BLM_NM_Lands_Surface_Management_Agency/MapServer/0"
MONUMENTS = "https://gis.blm.gov/nmarcgis/rest/services/Lands/BLM_NM_National_Monuments_and_National_Conservation_Areas/MapServer/0"
EMNRD = "https://gis.emnrd.nm.gov/arcgis/rest/services/"
PARKS, CENTERS = EMNRD + "SPDView/NM_State_Parks/FeatureServer/9", EMNRD + "SPDView/NM_State_Parks/FeatureServer/0"
PARK_TRAILS = EMNRD + "SFDView/State_Parks_Trails/MapServer/0"
NMDOW = "https://services2.arcgis.com/CjbW1bVhK4dB3WOa/arcgis/rest/services/"
UNITS = NMDOW + "NMDGF_Game_Management_Units_I_E__v2_WFL1/FeatureServer/0"
WILDLIFE = NMDOW + "State_Game_Commission_Lands_view/FeatureServer/6"
OPEN_GATE = NMDOW + "NM_Open_Gate_Public_View/FeatureServer/0"
RAMPS = NMDOW + "Boat_Ramps/FeatureServer/1"
TRIBES = "https://biamaps.geoplatform.gov/server/rest/services/DivLTR/BIA_AIAN_National_LAR/MapServer/0"
NPS = ("https://services1.arcgis.com/fBc8EJBxQRMcHlei/arcgis/rest/services/"
       "NPS_Land_Resources_Division_Boundary_and_Tract_Data_Service/FeatureServer/2")
REFUGES = "https://services.arcgis.com/QVENGdaPbd4LUkLV/arcgis/rest/services/FWSInterest_Simplified_Authoritative/FeatureServer/0"

LAND_KIND = {"BLM": "BLM land", "USFS": "National forest", "PVT": "Private land", "ST": "State land", "STP": "State park",
             "STW": "State wildlife area", "BIA": "Tribal land", "NPS": "National Park Service land", "BOR": "Bureau of Reclamation land",
             "USFWS": "National wildlife refuge", "DOD": "Military land", "DOE": "Department of Energy land",
             "USDA": "Other federal land", "OTHFE": "Other federal land"}
STATE_LAND = "New Mexico State Trust land (permit needed)"      # js/map.js knows this name and says more on a tap
# The bureau's short names -> what the tribe is called. Older names are kept in brackets where maps still use them.
TRIBE = {"Navajo": "Navajo Nation", "Navajo (Alamo)": "Navajo Nation (Alamo)", "Navajo (Ramah)": "Navajo Nation (Ramah)",
         "Jicarilla Apache": "Jicarilla Apache Nation", "Mescalero Apache": "Mescalero Apache Tribe", "San Juan": "Ohkay Owingeh (San Juan Pueblo)",
         "Santo Domingo": "Kewa Pueblo (Santo Domingo)", "Zuni": "Zuni Pueblo", "Southern Ute": "Southern Ute Indian Tribe",
         "Ute Mountain Ute": "Ute Mountain Ute Tribe", "Ysleta Del Sur": "Ysleta del Sur Pueblo", "Acoma (Red Lake)": "Acoma Pueblo"}
PUEBLOS = ("Acoma", "Cochiti", "Isleta", "Jemez", "Laguna", "Nambe", "Picuris", "Pojoaque", "San Felipe", "San Ildefonso", "Sandia", "Santa Ana",
           "Santa Clara", "Taos", "Tesuque", "Zia")
# name, longitude, latitude, page on blm.gov/visit, what the page says about vehicles
OHV = (
    ("Dunes OHV Area", -108.246307, 36.701163, "dunes-ohv-area", ""),
    ("Glade Run Recreation Area", -108.188603, 36.829518, "glade-run", "Open riding on the south end only, marked trails elsewhere."),
    ("San Ysidro Trials Area", -106.806801, 35.554898, "san-ysidro-trials-area", "Trials motorcycles only."),
    ("Johnson (Gordy's) Hill OHV Area", -106.85, 34.118708, "johnson-gordys-hill-ohv-area", ""),
    ("Robledo Mountains OHV Trail System", -106.8566, 32.3735, "robledo-mountains-ohv-trail-system",
     "Existing roads and trails only; expert driving skills needed."),
    ("Aden Hills OHV Area", -107.058955, 32.193328, "aden-hills-ohv", ""),
    ("Red Sands OHV Area", -106.079053, 32.571491, "red-sands-ohv-area", ""),
    ("Haystack Mountain OHV Area", -104.243492, 33.629428, "haystack-mountain-ohv-area", "Nothing over 50 inches wide on the trails."),
    ("Mescalero Sands North Dune OHV Area", -103.861012, 33.402721, "mescalero-sands-north-dune-ohv-area", ""),
    ("Hackberry Lake OHV Area", -103.944278, 32.618786, "hackberry-lake-ohv-area", ""),
)
OHV_CHECKED = "26 Dec 2026"


def words(v):
    return " ".join(str(v or "").split())


def tidy(v):
    v = words(v)
    return v.title().replace("'S", "'s") if v.isupper() else v


def park_name(v):
    v = tidy(v).replace("Brantely", "Brantley").replace("Living Desert Zoo", "Living Desert Zoo and Gardens").replace("and Gardens and Gardens", "and Gardens")
    return v if re.search(r"state park|\bcenter$", v, re.I) else v + " State Park"


def wildlife_name(a):
    """State Game Commission land, named: the property, and its part where it has several."""
    name, part, kind = tidy(a["NAME"]).replace("/", "/ ").replace("/ LBar", " / LBar"), tidy(a["UNIT_NAME"]), a["PROPERTY_T"]
    name = name.replace("Mcallister", "McAllister").replace(" De Los ", " de los ")
    if name == "Prairie Chicken Areas":
        name, part = "Prairie Chicken Area", part.split(" - ")[0]          # the second half can be a family's ranch
    name = re.sub(r" (WMA|Access Easement|Easement)$", "", name)
    part = "" if "donation" in part.lower() else re.sub(r" WMA$", "", part)
    ending = {"WMA": " Wildlife Management Area", "FAR": " Fishing Area", "FE": " fishing easement", "AE": " access easement"}[kind]
    return name + (" (" + part + ")" if part else "") + ending


def outlines(url, field, where="1=1", clean=words):
    """[(name, rings)] as fetch_land.forest_name() wants them. None here is an answer: montana.everything() checks the count."""
    out = []
    for f in montana.everything(url, field, where, 20, maxAllowableOffset=0.0003, geometryPrecision=5):
        name, rings = clean(f["attributes"][field]), (f.get("geometry") or {}).get("rings") or []
        if name and rings:
            out.append((name, rings))
    return out


def names_for(who):
    """The outlines that name one manager's land. Asked for only when the area holds such land."""
    if who == "STP":
        return outlines(PARKS, "Name", clean=park_name)
    if who == "BIA":
        return outlines(TRIBES, "LARNAME", clean=lambda v: TRIBE.get(words(v), words(v) + " Pueblo" if words(v) in PUEBLOS else ""))
    if who == "NPS":
        return outlines(NPS, "UNIT_NAME")
    if who == "USFWS":
        return outlines(REFUGES, "ORGNAME", "RSL_TYPE='NWR'", lambda v: tidy(v).replace(" De ", " de "))
    if who == "BLM":
        return outlines(MONUMENTS, "NLCS_NAME", clean=lambda v: words(v).replace(" - ", "-"))
    if who == "STW":
        out = []
        for f in montana.everything(WILDLIFE, "NAME,UNIT_NAME,PROPERTY_T", "PROPERTY_T='WMA'", 20, maxAllowableOffset=0.0003, geometryPrecision=5):
            rings = (f.get("geometry") or {}).get("rings") or []
            if rings:
                out.append((wildlife_name(f["attributes"]), rings))
        return out
    return []


def land(out, seen):
    """Oklahoma, Texas and Kansas pieces are in the same service: only New Mexico's are asked for."""
    import colorado
    import fetch_land
    names, had = {}, set()
    for f in montana.everything(LAND, "LAND_MNGR,LAND_OWNER", "GEO_ST='NM'", maxAllowableOffset=0.0003, geometryPrecision=5):
        who, rings = f["attributes"]["LAND_MNGR"] or f["attributes"]["LAND_OWNER"], (f.get("geometry") or {}).get("rings") or []
        kind = LAND_KIND.get(who)
        if not kind or not rings:
            seen[who] = seen.get(who, 0) + 1
            continue
        if who != "USFS" and who not in names:
            names[who] = names_for(who)
        for poly in fetch_land.clip(rings, areas.BOX):
            if (kind, str(poly)) in had:
                continue
            had.add((kind, str(poly)))
            name = ("" if who == "USFS" else STATE_LAND if who == "ST" else "US Department of Agriculture" if who == "USDA" else
                    fetch_land.forest_name(poly, names[who]) if names[who] else "")
            for name, piece in (colorado.by_forest(poly) if who == "USFS" else [(name, poly)]):
                out.append({"type": "Feature", "properties": {"kind": kind, "name": name}, "geometry": {"type": "Polygon", "coordinates": piece}})
    if not had:
        raise SystemExit("BLM New Mexico sent no land records: they cover the state, so ask again")


NOT_A_NAME = re.compile(r"unknown|spur|usfs|phase \d|old road|fire road|entry trail", re.I)


NOT_A_TRAIL = re.compile(r"parking|park-camp-pit|\bNHT\b|tierra adentro", re.I)      # staging places, and the line of an old journey
NOT_SAID = "BLM: not assessed yet, whether motor vehicles are allowed is not recorded"
DISAGREE = ("Loop 1", "Loop 3", "Road Apple West")      # Glade Run: BLM's record says closed, and also "motorcycles only" or "motorcycles, ATVs and UTVs"


def trails(add, parts, done):
    """BLM's routes first, then the trails in state parks.
    BLM New Mexico calls nearly every trail "motorized, open": the ground it lies on is, but the trails themselves are "not assessed", and
    the Continental Divide Trail, bike trails and paths BLM has seen used on foot only are among them. So a BLM trail is a motor trail here
    only where the record names the machines (Hackberry Lake) or the trail is part of a riding area (Red Sands, Aden Hills). The park
    records say nothing of motors: none of theirs is called a motor trail."""
    for trail, p, g in blm_public.routes("NM"):
        if not trail or NOT_A_TRAIL.search(p["name"]):
            continue
        name = tidy(re.sub(r"^[A-Z]* ?\d+: *", "", p["name"]))
        motor = p["motor"] and bool(p["use"] or re.search(r"\bOHV\b", p["name"]))
        note = "BLM's own record disagrees with itself on motor vehicles here: go by the signs" if name in DISAGREE else \
            p["note"] if motor or p["closed"] else NOT_SAID + (". " + p["note"][5:] if p["note"] and not re.match("BLM: (whether|Limited, details)", p["note"]) else "")
        add(parts(g), name, "BLM", motor, use=p["use"] if motor else "", note=note)
    done()
    for f in montana.everything(PARK_TRAILS, "Park,Name", "1=1", 200, geometryPrecision=6):
        name = tidy(f["attributes"]["Name"])
        name = "" if NOT_A_NAME.fullmatch(name) else re.sub(r"\btrl\b", "Trail", name)
        add((f.get("geometry") or {}).get("paths") or [], name[:1].upper() + name[1:], "New Mexico State Parks")


# For fetch_extra.py, in place of its "trail_type='SNOW'": the map calls that layer snowmobile trails, and eight of the Forest Service's ten snow
# trails in New Mexico are for skis and snowshoes, with snowmobiles kept off by the record itself. Left: QUAD and UPPER SALAZAR SKI.
SNOW_WHERE = "trail_type='SNOW' AND snow_motorized='Y'"


def hunt_units(feature):
    """The label on the map reads "<name> unit <number>". New Mexico's units have numbers only."""
    got = [feature({"name": "Game management", "num": words(a["GMU"])}, g) for a, g in blm_public.shapes(UNITS, "GMU")]
    if not got:
        raise SystemExit("New Mexico sent no game management units: they cover the state, so ask again")
    return got


def ended(term, today=None):
    """True when an Open Gate lease has run out: "Annual - Expires March 31, 2027", "Long Term - Expires 2030", "No Expiration"."""
    today = today or datetime.date.today()
    if re.search("no expiration", term, re.I):
        return False
    m = re.search(r"Expires (?:([A-Z][a-z]+) (\d+), )?(\d{4})", term)
    if not m:
        return True                       # a term that cannot be read is not shown as open
    month, day, year = m.groups()
    if month and month not in montana.MONTHS:
        return True
    return datetime.date(int(year), montana.MONTHS.index(month) + 1 if month else 12, int(day) if day else 31) < today


def hunt_areas(feature):
    out, old = [], 0
    for a, g in blm_public.shapes(WILDLIFE, "NAME,UNIT_NAME,PROPERTY_T", "PROPERTY_T IN ('WMA','FAR','FE','AE')", 0.00005):
        out.append(feature({"kind": "access", "name": wildlife_name(a)}, g))
    for a, g in blm_public.shapes(OPEN_GATE, "PropertyID,Activities,Term", "OG_status='Active'", 0.00005):
        term = words(a["Term"])
        if ended(term):
            old += 1
            continue
        until = re.search(r"Expires (.+)", term)        # the ranch's name is left out: the number is the state's own
        out.append(feature({"kind": "access", "name": "Open Gate %s: private land, licensed hunters and anglers only (%s)%s" % (
            words(a["PropertyID"]), words(a["Activities"]).lower().replace("federal", "Federal").replace("state trust", "State Trust") or "see the state's page",
            ", until " + until.group(1) if until else "")}, g))
    if old:
        print(f"New Mexico: {old} Open Gate lease(s) that have run out, left out")
    return out


def access(add):
    """Boat ramps, riding areas and state parks, for fetch_access.py."""
    for f in montana.everything(RAMPS, "Water_name,Ramp_type,Notes_info", "1=1", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry")
        if not g:
            continue
        said = words(a["Notes_info"])
        boat = "For rafts, canoes and kayaks" if re.match("non-motori", said, re.I) else \
            "Boat ramp, oars and electric motors only" if "electric" in said or "eletctric" in said else \
            "Boat ramp" + (", trolling speed only" if re.search("trolling speed only", said) else "")
        dirt = " A dirt ramp." if "dirt" in words(a["Ramp_type"]) else ""
        low = " Often out of water when the lake is low." if "out of water" in said else ""
        permit = " Floating here needs a BLM permit." if "BLM permit" in said else ""
        add([g["x"], g["y"]], tidy(a["Water_name"]), "siteBoat", "New Mexico Department of Wildlife list of boat ramps." + dirt + low + permit +
            " Boats from out of state must be inspected for invasive species. Water levels, fees and closures change: check before you go.", boat=boat)
    for name, x, y, page, limit in OHV:
        add([x, y], name, "siteOhv", "On the state's list of designated OHV areas. " + (limit + " " if limit else "") +
            f"The point is the middle of the area, not its entrance. Checked {OHV_CHECKED}: read BLM's page before you go.",
            url="https://www.blm.gov/visit/" + page)
    add([-105.2047, 36.7703], "Valle Vidal: closed part of the year for elk", "siteInfo", "Carson National Forest. The west side is closed May 1 to June 30, the east side "
        f"January 1 to March 31. Forest Service roads 1900, 1910 and 1950 stay open. The east closure takes in Cimarron Campground, McCrystal Campground and Shuree Ponds. The order runs to July 1, 2030. The point is near Cimarron Campground, not a gate. Checked {OHV_CHECKED}: read the forest's closure notice before you go.",
        url="https://www.fs.usda.gov/r03/carson/alerts/valle-vidal-annual-closures")
    for f in montana.everything(CENTERS, "Name", "Name IS NOT NULL", 200, geometryPrecision=6):
        g = f.get("geometry")
        if g and words(f["attributes"]["Name"]):
            add([g["x"], g["y"]], park_name(f["attributes"]["Name"]), "siteInfo", "New Mexico state park: no off-highway vehicles in the state parks. Hours, fees and closures change: check before you go.")
