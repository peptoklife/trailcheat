"""Nevada's own sources, used by the fetch tools for areas marked "NV" in areas.py. Checked 25 Dec 2026.

- Who manages the land: BLM Nevada surface management records. Terms: "Reference and acknowledge the Bureau of Land
  Management in products derived from this map." BLM says they were last matched to the survey lines in 2010 and have
  known alignment errors, so a boundary can be off by some hundreds of feet.
- Hunting units: Nevada Department of Wildlife, "public information ... available for download without restrictions";
  no warranty. The state regulations decide.
- Recreation sites: BLM's national recreation site points.
- Names for that land: BLM's conservation areas and monuments, national park units, refuges and reservations from the outlines in
  arizona.py and new_mexico.py; state parks from the USGS Protected Areas Database (california.PADUS, public domain).
- Parcels of 10 acres or more, from the four counties whose own service may be used (checked 27 Dec 2026). Only the shape is asked for.
  Douglas: open data, "a public service for informational purposes only", no warranty. Humboldt: "provided 'as is' ... do not represent a
  survey". Pershing: "There are no special use restrictions on this information." Lander: states no terms (data of 2023).

Left out on purpose:
- Parcels of the counties not in PARCELS below (checked 27 Dec 2026). The state's layer (Division of Water Resources, from the State
  Demographer) says it may not be copied or shared (Nevada Revised Statutes chapter 250). Copies others have posted are not used either.
  Churchill: "You are not given any rights to transfer the data obtained to any third parties" (on the county's own parcel map; its parcel
  service itself says nothing). Washoe: its Data License Agreement restricts "mass copying or reproduction for distribution"; the City of
  Reno passes on the same parcels. Clark: "User shall not disclose, lease, sell, distribute" without written consent. Nye: a signed agreement,
  a fee, "internal use". Carson City: reuse with credit, but the user must agree to "defend, indemnify and hold harmless" the city: the owner's
  decision. Lyon: its server refuses. White Pine: only on a private company's account. Eureka: its page could not be read. Elko: no
  public service, and its map sheets forbid other uses. Lake Tahoe's planning agency: not for commercial use (CC BY-NC).
  A tap there still says "Private land", from the land records above.
- BLM routes in the north: BLM's national route layer (BLM_Natl_GTLF_Public_Display) had none there on 25 Dec 2026, so nothing says which are
  open. The south has them (some 2,300 around Logandale and Valley of Fire, 27 Dec 2026): blm_public.py reads them, blm_words() here its words.
- State trust land has no layer of its own: the land records show "State land".
"""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

import areas

LAND = ("https://gis.blm.gov/nvarcgis/rest/services/BLM_Nevada_Surface_Management_Agency/"
        "BLM_Nevada_Surface_Management_Agency/MapServer/0/query")
LAND_KIND = {"BLM": "BLM land", "FS": "National forest", "PVT": "Private land", "NVST": "State land", "BIA": "Tribal land",
             "FWS": "National wildlife refuge", "NPS": "National Park Service land", "BR": "Bureau of Reclamation land",
             "DOD": "Military land", "DOE": "Department of Energy land"}      # "Water" is left to the lakes layer
ENERGY = "US Department of Energy (access restricted)"      # the Nevada National Security Site: badges only. The words make the planner warn, as in Idaho
FOREST = "Humboldt-Toiyabe National Forest"      # the only forest the Forest Service lists in northern Nevada
UNITS = "https://services.arcgis.com/RyxlXSfFi87rAosq/arcgis/rest/services/NDOW_Hunt_Units/FeatureServer/0"
SITES = "https://gis.blm.gov/arcgis/rest/services/recreation/BLM_Natl_Recs_pts/MapServer/23/query"      # 23: every kind
SITE_KIND = (("Campground", "siteCamp"), ("Campsite", "siteCamp"), ("Trail Head", "siteTrailhead"), ("Trailhead", "siteTrailhead"),
             ("OHV", "siteTrailhead"), ("Boat", "siteBoat"), ("Picnic", "sitePicnic"), ("Group Shelter", "sitePicnic"),
             ("Interpretive", "siteInfo"), ("Point of Interest", "siteInfo"), ("Scenic Overlook", "siteInfo"),
             ("Visitor Center", "siteInfo"))

PARCELS = {     # county -> (service, its record number, a first cut by size in the service's own units; lots() then measures each shape)
    "douglas": ("https://gisservices.douglasnv.us/server/rest/services/OpenData/Parcels_Open_Data/FeatureServer/0", "OBJECTID", "PACRES>=9"),
    "humboldt": ("https://services7.arcgis.com/cbx6hozJyAREK9DB/arcgis/rest/services/SidwellParcels/FeatureServer/0", "FID", "Shape__Area>=400000"),
    "pershing": ("https://services9.arcgis.com/qOD0sKAJC4zVpWPR/arcgis/rest/services/Landbase_view/FeatureServer/5", "OBJECTID", "1=1"),
    "lander": ("https://services9.arcgis.com/pO52tJVU1A7DeQKH/arcgis/rest/services/Parcels/FeatureServer/0", "OBJECTID_1", "Shape__Area>=60000"),
}
IN_TOWN = ((-119.80, 38.90, -119.70, 38.975), (-119.96, 38.945, -119.915, 38.985), (-117.78, 40.935, -117.69, 41.00), (-116.98, 40.61, -116.90, 40.66),
           (-118.50, 40.165, -118.45, 40.20))      # Minden and Gardnerville; Stateline; Winnemucca; Battle Mountain; Lovelock: no lots in towns (the owner, 27 Dec 2026)
TEN_ACRES = 40000      # square metres: a little under 10 acres, as in Idaho


def post(url, **q):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(dict(q, f="json")).encode())
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.load(r)
    if "features" not in d and "count" not in d:
        raise SystemExit(f"{url} did not answer: {str(d)[:200]}")
    return d


def counted(url, got, **q):
    """A busy server at times sends nothing, or too little, without an error: compare with its own count."""
    want = post(url, geometry=areas.BOX_TEXT, geometryType="esriGeometryEnvelope", inSR=4326, returnCountOnly="true", **q)["count"]
    if want != len(got):
        raise SystemExit(f"{url} holds {want} for this area but sent {len(got)}: run this again")
    return got


def statewide():
    """The land records hold one shape per agency for the whole state, so they are fetched once a week at most and kept
    outside the repository; each area then cuts out its own piece."""
    path = os.path.expanduser("~/.cache/trailcheat/nevada_land.json")
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > 7 * 86400:
        got = {}
        for abbr in [f["attributes"]["ABBR"] for f in post(LAND, where="1=1", outFields="ABBR", returnGeometry="false")["features"]]:
            d = post(LAND, where=f"ABBR='{abbr}'", outFields="ABBR", outSR=4326, maxAllowableOffset=0.0003, geometryPrecision=5)
            if d.get("exceededTransferLimit") or not d["features"]:
                raise SystemExit(f"BLM Nevada did not send all of {abbr}")
            got[abbr] = [r for f in d["features"] for r in f["geometry"]["rings"]]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + f".{os.getpid()}", "w") as f:
            json.dump(got, f)
        os.replace(path + f".{os.getpid()}", path)
    with open(path) as f:
        return json.load(f)


LINE = 41.9975      # Nevada's north edge, as its own land records draw it


def north(out):
    """Idaho's and Oregon's records also hold some land in Nevada. Two copies would shade darker: keep theirs north of the line."""
    def cut(ring):
        got = []
        for a, b in zip(ring, ring[1:]):
            if a[1] >= LINE:
                got.append(a[:2])
            if (a[1] >= LINE) != (b[1] >= LINE):
                got.append([round(a[0] + (b[0] - a[0]) * (LINE - a[1]) / (b[1] - a[1]), 5), LINE])
        return got + got[:1] if len(got) >= 3 else None

    for f in out[:]:
        f["properties"]["name"] = f["properties"]["name"].replace("Mcdermitt", "McDermitt")
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        polys = [[r for r in map(cut, poly) if r] for poly in polys if cut(poly[0])]
        if polys:
            f["geometry"] = {"type": "MultiPolygon", "coordinates": polys} if len(polys) > 1 else {"type": "Polygon", "coordinates": polys[0]}
        else:
            out.remove(f)


TRIBE = {"Moapa": "Moapa Band of Paiute Indians", "Moapa River": "Moapa Band of Paiute Indians", "Las Vegas": "Las Vegas Paiute Tribe"}


def named(abbr):
    """[(name, shape)] that give one agency's land its names. Asked for only when the area holds such land."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    import arizona
    import california
    import montana
    import new_mexico

    def shape_of(rings):                       # outer rings run clockwise, holes the other way
        turn = [sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:])) for r in rings]
        return unary_union([Polygon(r).buffer(0) for r, t in zip(rings, turn) if t <= 0]).difference(
            unary_union([Polygon(r).buffer(0) for r, t in zip(rings, turn) if t > 0]))

    if abbr == "NVST":
        got = [(" ".join(f["attributes"]["Unit_Nm"].split()), (f.get("geometry") or {}).get("rings") or [])
               for f in montana.everything(california.PADUS, "Unit_Nm,Mang_Name,State_Nm", "State_Nm='NV' AND Mang_Name='SPR'", 10, maxAllowableOffset=0.0002, geometryPrecision=5)]
        got = [g for g in got if re.search(r"State (Park|Recreation Area|Historic)", g[0])]
    elif abbr == "BIA":
        got = new_mexico.outlines(new_mexico.TRIBES, "LARNAME", clean=lambda v: TRIBE.get(new_mexico.words(v), ""))
    else:
        got = arizona.names_for({"BLM": "BLM", "NPS": "NPS", "FWS": "USFWS"}.get(abbr, ""))
    return [(name, shape_of(rings)) for name, rings in got if rings]


def by_name(poly, names):
    """One piece of land, cut where a named place begins: Red Rock Canyon is a corner of one great piece of BLM land."""
    from shapely.geometry import shape
    import california
    rest = shape({"type": "Polygon", "coordinates": poly}).buffer(0)
    for name, g in names:
        if rest.intersects(g):
            yield from ((name, q) for q in california.pieces(rest.intersection(g), True))
            rest = rest.difference(g)
    yield from (("", q) for q in california.pieces(rest, True))


def blm_words(p):
    """BLM Nevada's words for a limit, in the form blm_public.limits() reads. "Limited to designated routes" is said of the ground:
    this line is one of those routes, and where the plan allows all motor vehicles on it, what BLM once saw there is no limit."""
    text = " ".join((p.get("OHV_DSGNTN_LIM_EXPLAIN") or "").split())
    if re.fullmatch(r"limited to designated (routes|roads|roads and trails)\.?", text, re.I):
        p = dict(p, OHV_DSGNTN_LIM_EXPLAIN="", OHV_ROUTE_DSGNTN_LIM="")
    if p.get("PLAN_ALLOW_MODE_TRNSPRT") == "ALL_MOTO_VEH":
        p = dict(p, OBSRVE_ROUTE_USE_CLASS="")
    return p


def land(out, seen):
    import fetch_land
    from shapely.geometry import mapping
    north(out)
    w, s, e, n = areas.BOX
    for abbr, rings in statewide().items():
        near = [r for r in rings if min(p[0] for p in r) < e and max(p[0] for p in r) > w
                and min(p[1] for p in r) < n and max(p[1] for p in r) > s]
        if not near:
            continue
        if abbr not in LAND_KIND:
            seen[abbr] = seen.get(abbr, 0) + len(near)
            continue
        names = named(abbr) if abbr in ("BLM", "NPS", "FWS", "BIA", "NVST") else []
        for poly in fetch_land.clip(near, areas.BOX):
            if not names:
                out.append({"type": "Feature", "properties": {"kind": LAND_KIND[abbr], "name": FOREST if abbr == "FS" else ENERGY if abbr == "DOE" else ""},
                            "geometry": {"type": "Polygon", "coordinates": poly}})
                continue
            for name, q in by_name(poly, names):
                out.append({"type": "Feature", "properties": {"kind": "State park" if abbr == "NVST" and name else LAND_KIND[abbr], "name": name},
                            "geometry": {"type": "Polygon", "coordinates": [[[round(x, 5), round(y, 5)] for x, y in r] for r in mapping(q)["coordinates"]]}})


def hunt_units(ask, feature):
    """The label on the map reads "<name> unit <number>", so these read "Nevada unit 061"."""
    where = "is_active='true' AND is_open='true'"
    return [feature({"name": "Nevada", "num": f["properties"].get("display_name")}, f["geometry"])
            for f in counted(UNITS + "/query", ask(UNITS, where=where, fields="display_name", offset_deg=0.0002), where=where)
            if f.get("geometry") and f["properties"].get("display_name")]


def sites(out, seen, skipped):
    where = "WEB_DISPLAY='YES' AND ADMIN_ST IN ('NV','OR')"
    d = post(SITES, where=where, geometry=areas.BOX_TEXT, geometryType="esriGeometryEnvelope",
             inSR=4326, outSR=4326, outFields="FET_SUBTYPE,FET_NAME,WEB_LINK", geometryPrecision=6)
    if d.get("exceededTransferLimit"):
        raise SystemExit("BLM did not send every site")
    for f in counted(SITES, d["features"], where=where):
        a, g = f["attributes"], f.get("geometry")
        sub, name = a.get("FET_SUBTYPE") or "", " ".join((a.get("FET_NAME") or "").split())
        icon = next((i for word, i in SITE_KIND if word.lower() in sub.lower()), None)
        name = name.title() if name.isupper() else name
        if not icon or not g or not name or (name.lower(), icon) in seen:
            skipped[sub] = skipped.get(sub, 0) + 1
            continue
        seen.add((name.lower(), icon))
        url = a.get("WEB_LINK") or ""
        props = {"name": name, "icon": icon, "url": url if url.startswith("https://www.blm.gov/") else "",
                 "note": "BLM site (%s). From BLM records. Seasons, fees and closures change: check before you go." % sub.lower()}
        out.append({"type": "Feature", "properties": {k: v for k, v in props.items() if v},
                    "geometry": {"type": "Point", "coordinates": [g["x"], g["y"]]}})


def size(rings):
    """Square metres, near enough for a parcel: holes count against it."""
    total = 0
    for r in rings:
        k = 111320 * 110950 * math.cos(math.radians(r[0][1]))
        total += sum((a[0] - r[0][0]) * (b[1] - r[0][1]) - (b[0] - r[0][0]) * (a[1] - r[0][1]) for a, b in zip(r, r[1:])) / 2 * k
    return abs(total)


def lots(have, on_public, added):
    """The four counties' parcels of 10 acres or more: shape and record number only."""
    import california
    import fetch_lots
    import montana
    for county, (service, oid, where) in PARCELS.items():
        count, twins = 0, set()
        for ft in montana.everything(service, oid, where, 100, geometryPrecision=6):
            key = ("nevada " + county, "", str(ft["attributes"][oid]))
            rings = [[[round(x, 6), round(y, 6)] for x, y in r] for r in (ft.get("geometry") or {}).get("rings") or [] if len(r) > 3]
            if not rings or size(rings) < TEN_ACRES or str(rings) in twins:      # a parcel with several owners is listed once for each
                continue
            twins.add(str(rings))
            big = max(rings, key=len)
            x, y = fetch_lots.middle(big)
            if any(w < x < e and s < y < n for w, s, e, n in IN_TOWN):
                continue
            count += 1
            if key not in have:
                added[key] = {"type": "Feature", "properties": {"lot": key[2], "map": "", "county": key[0],
                                                                "private": not california.mostly_public(big, on_public)},
                              "geometry": {"type": "Polygon", "coordinates": rings}}
        print(f"nevada, {county}: {count} parcels of 10 acres or more in the area, towns left out")
