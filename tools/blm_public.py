"""What Utah, Wyoming, California, Colorado, Arizona and New Mexico (utah.py, wyoming.py, california.py, colorado.py, arizona.py, new_mexico.py) share: BLM's national routes and recreation points, and small helpers.

- Routes: BLM's national Ground Transportation layers, the ones montana.py reads. Terms: "as is", not a legal record, cite
  BLM and say what was changed (here: lines thinned, limits put into the site's own words). They hold the routes BLM lists
  for the public: a road that is missing may be closed, not yet reviewed, or just not listed.
- Recreation sites: BLM's national recreation points, those BLM marks for display on the web. Terms: "as is".

Every fetch goes through montana.everything(), which checks what came against the server's own count.
"""
import re

import areas
import montana

WORLD = (-180, -90, 180, 90)
MONTHS = montana.MONTHS
DAYS = (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
SINGLE = "Motorcycle single track"
ALLOWED = {"MTC_ONLY": SINGLE, "TECH_MTC_ONLY": SINGLE, "MTC_SHARED": SINGLE, "MTC_ATV_ONLY": "ATV trail",
           "MTC_ATV_SHARED": "ATV trail", "MTC_ATV_UTV_ONLY": "UTV trail", "MTC_ATV_UTV_SHARED": "UTV trail"}
SEEN = {"ATV": "ATV trail", "UTV": "UTV trail", "MOTORIZED SINGLE-TRACK": SINGLE, "MOTORIZED SINGLE TRACK": SINGLE}
NOT_SAID = "Limited to some vehicles, but BLM has not said which"
NO_DECISION = "People ride here, but BLM has no decision on record yet. Check with the field office"      # js/ride.js knows these words
NOT_PUBLIC = re.compile(r"authorized use only|\buser(admin|ranch|mine|other)|aircraft|transhorse|transhike|e-?bike|"
                        r"non-motorized bike", re.I)
NARROW = re.compile(r"single ?track|sgl trk|motorcycle route|2 wheeled", re.I)
NO_NAME = ("unknown", "unnamed", "unamed", "none", "n/a", "<null>", "")


def closed_from(a, b, c, d):
    """The words js/ride.js reads."""
    return f"Closed {MONTHS[a - 1]} {b} - {MONTHS[c - 1]} {d}"


def closed_outside(a, b, c, d):
    """BLM gives the days a route is open; the map says the days it is closed."""
    c, d = (c, d + 1) if d < DAYS[c - 1] else (c % 12 + 1, 1)
    a, b = (a, b - 1) if b > 1 else ((a - 2) % 12 + 1, DAYS[(a - 2) % 12])
    return closed_from(c, d, a, b)


def only_seen(p):
    """BLM limits the route and does not say to whom. What it saw there is not what it allows (Cow Mountain has hundreds of
    these): such a route names no vehicle, or js/ride.js would show it as listed open."""
    return ((p.get("PLAN_OHV_ROUTE_DSGNTN") or "").upper() == "LIMITED" and (p.get("PLAN_ALLOW_MODE_TRNSPRT") or "UNK").upper() == "UNK"
            and bool(re.match("ATV|UTV|MOTORIZED|4WD", p.get("OBSRVE_ROUTE_USE_CLASS") or "", re.I)))


def narrower(a, b):
    """The kind of trail with room for fewer machines."""
    return min(a, b, key=(SINGLE, "ATV trail", "UTV trail").index)


def limits(p):
    """BLM's record of one route -> (closed to the public's motor vehicles, kind of motor trail, note)."""
    text = " ".join((p.get("OHV_DSGNTN_LIM_EXPLAIN") or "").split())
    if p.get("ADMIN_ST") == "CO":
        import colorado
        text = colorado.words(text)
    kind, allow = p.get("OHV_ROUTE_DSGNTN_LIM") or "", p.get("PLAN_ALLOW_MODE_TRNSPRT") or ""
    if (p.get("PLAN_OHV_ROUTE_DSGNTN") or "").upper() == "CLOSED" or NOT_PUBLIC.search(text) or \
            re.match("authorized|admin", p.get("PLAN_ACCESS_RSTRCT") or "", re.I):
        return True, "", "BLM: closed to public motor vehicles"
    use, notes, read = ALLOWED.get(allow) or SEEN.get((p.get("OBSRVE_ROUTE_USE_CLASS") or "").upper(), ""), [], False
    if only_seen(p):
        use = ""
    width = re.search(r"(\d\d) ?(?:inch|\")", text) or re.search(r"TransUnder(\d\d)", text)
    if NARROW.search(text):
        use, read = SINGLE, True
    elif width:
        read, inches = True, int(width.group(1))
        use = use if use in (SINGLE, "ATV trail") else "ATV trail" if inches <= 50 else "UTV trail"      # the narrower of the two
        strict = re.search(r"\bless than\s+" + str(inches) + r"\b", text, re.I)
        if use == "UTV trail" or inches < 50 or strict:
            if strict:
                notes.append(f"Only vehicles under {inches} inches wide")
            else:
                notes.append(f"Only vehicles {inches} inches wide or less")
    if use == SINGLE:
        notes.append("Motorcycles only")
    if allow == "STRT_LGL_VEH":
        notes.append("Street-legal vehicles only")
    if allow.startswith("TECH_") and "MTC" not in allow and p.get("ADMIN_ST") in ("AZ", "NM"):
        notes.append("High-clearance vehicles only" if "HI_CLEAR" in allow else "Listed for technical vehicles")
    find = re.fullmatch if p.get("ADMIN_ST") in ("AZ", "NM") else re.search      # there a date with more words around it is shown as written
    opened = find(r"limited to (\d+)/(\d+) *- *(\d+)/(\d+)", text, re.I)
    shut = find(r"closed from (\w+) (\d+) *- *(\w+) (\d+)", text, re.I)
    if opened:
        notes.append(closed_outside(*map(int, opened.groups())))
        read = True
    elif shut and shut.group(1).title() in MONTHS and shut.group(3).title() in MONTHS:
        notes.append(closed_from(MONTHS.index(shut.group(1).title()) + 1, int(shut.group(2)),
                                 MONTHS.index(shut.group(3).title()) + 1, int(shut.group(4))))
        read = True
    elif "eason" in kind + text or (p.get("PLAN_SEASON_RSTRCT_CODE") or "").upper() == "YES":
        notes.append("Closed part of the year, dates not listed")
        read = read or bool(re.search("seasonal", text, re.I))
    if text and not read:
        notes.append(text[:100])
    elif not text and p.get("PLAN_OHV_ROUTE_DSGNTN") == "Limited" and not notes and not use and (allow != "ALL_MOTO_VEH" or re.search("type of vehicle|other", kind, re.I)):      # "limited" to this route, open to all
        notes.append(NOT_SAID if only_seen(p) else "Limited to some vehicles, not listed" if "ype of Vehicle" in kind else "Limited, details not listed")
    if (p.get("OBSRVE_ROUTE_USE_CLASS") or "") == "Impassable":
        notes.append("Listed as impassable")
    return False, use, "BLM: " + ". ".join(notes) if notes else ""


_routes = {}


def routes(state):
    """The same three things montana.routes() gives, for one state: (is a trail, properties, geometry) for each line.
    A route in BLM's road layers that is only for motorcycles, ATVs or UTVs is given as a trail, or a jeep would be shown it."""
    if state in _routes:
        return _routes[state]
    out, left = [], {}
    for trail, layers in ((False, montana.ROADS), (True, montana.TRAILS)):
        for layer in layers:
            for f in montana.everything(montana.GTLF + layer, "ADMIN_ST,OHV_DSGNTN_LIM_EXPLAIN,PLAN_OHV_ROUTE_DSGNTN,"
                                        "OHV_ROUTE_DSGNTN_LIM,PLAN_ALLOW_MODE_TRNSPRT,PLAN_MODE_TRNSPRT,PLAN_ACCESS_RSTRCT,"
                                        "PLAN_SEASON_RSTRCT_CODE,OBSRVE_ROUTE_USE_CLASS,ROUTE_PRMRY_NM",
                                        f"ADMIN_ST='{state}'", 200, geometryPrecision=6):
                p, paths = f["attributes"], (f.get("geometry") or {}).get("paths") or []
                if not paths or (p.get("PLAN_ALLOW_MODE_TRNSPRT") or "").startswith("SNOW"):
                    left["over snow only" if paths else "no line"] = left.get("over snow only" if paths else "no line", 0) + 1
                    continue
                name = " ".join((p.get("ROUTE_PRMRY_NM") or "").split())
                name = re.sub(r"<null>|\bsquaw\b", " ", name, flags=re.I).strip()       # an empty field, and a slur taken off federal maps in 2022
                name = "" if name.lower() in NO_NAME or len(name) < 2 else name.title().replace("'S", "'s") if name.isupper() and " " in name else name
                if state == "CA":
                    import california
                    p = california.blm_words(p)
                if state == "NV":
                    import nevada
                    p = nevada.blm_words(p)
                    name = re.sub(r"^\d+(-LV)?: *", "", name, flags=re.I)          # "4049-LV: Cottonwood Pass"
                if state in ("AZ", "NM"):
                    import arizona
                    p = arizona.blm_words(p)
                shut, use, note = limits(p)
                plan, mode = p.get("PLAN_OHV_ROUTE_DSGNTN") or "", (p.get("PLAN_MODE_TRNSPRT") or "").upper()
                motor = not shut and mode == "MOTORIZED" and plan in ("Open", "Limited")
                is_trail = trail or (motor and bool(use or SEEN.get((p.get("OBSRVE_ROUTE_USE_CLASS") or "").upper())))
                # open: BLM's plan designates it open to every motor vehicle, with no limit of any kind
                free = motor and plan == "Open" and not is_trail and not note and p.get("PLAN_ALLOW_MODE_TRNSPRT") == "ALL_MOTO_VEH"
                if is_trail and not motor:
                    use = ""
                    note = "BLM: closed to motor vehicles" if shut or plan == "Closed" else \
                        "BLM: whether motor vehicles are allowed is not recorded"
                out.append((is_trail, {"name": name, "use": use, "motor": motor and is_trail, "closed": shut, "open": free, "note": note[:160]},
                            {"type": "LineString", "coordinates": paths[0]} if len(paths) == 1 else
                            {"type": "MultiLineString", "coordinates": paths}))
    if state == "UT":
        import utah
        out = utah.decided(out)
    print(f"BLM routes for {state}: {len(out)}, {sum(p['open'] for _, p, _ in out)} open to every motor vehicle, "
          f"{sum(p['closed'] for _, p, _ in out)} closed; left out: {left or 'none'}")
    _routes[state] = out
    return out


def add_trails(state, add, parts):
    for trail, p, g in routes(state):
        if trail:
            add(parts(g), p["name"], "BLM", p["motor"], use=p["use"], note=p["note"])


def road_items(state):
    """Closed ones first: fetch_roads.py draws the first line it gets for a stretch, and a closed route must never look open."""
    return sorted([("closed" if p["closed"] else "open" if p["open"] else "other", "", g, {k: p[k] for k in ("name", "note", "open") if p.get(k)})
                   for trail, p, g in routes(state) if not trail], key=lambda r: r[0] != "closed")


SITE_KIND = (("Campground", "siteCamp"), ("Campsite", "siteCamp"), ("Trail Head", "siteTrailhead"), ("Access Point", "siteTrailhead"),
             ("Parking Area", "siteTrailhead"), ("Staging Area", "siteTrailhead"), ("OHV", "siteTrailhead"), ("Boat", "siteBoat"),
             ("Picnic", "sitePicnic"), ("Group Shelter", "sitePicnic"), ("Interpretive", "siteInfo"), ("Point of Interest", "siteInfo"),
             ("Scenic Overlook", "siteInfo"), ("Visitor Center", "siteInfo"))


def site_name(name, sub):
    """BLM lists each numbered campsite, and the parking of every site, as a point of its own: one badge a place is enough."""
    name = " ".join(name.split())
    if re.fullmatch(r"(.*\b(camp)?site )?#?\d+", name, re.I) and "Campsite" in sub:
        return ""
    if sub in ("Parking Area", "Access Point", "Staging Area") and not re.search(r"trail ?head|\bTH\b|\b(OHV|ATV|UTV)\b", name, re.I):
        return ""
    if re.search(r"parking$|\bhost\b.*\bcampsite", name, re.I) or re.search(r"\bboat\b", name, re.I) and "Boat" not in sub:
        return ""
    name = re.sub(r"\bsquaw\b\s*", "", name, flags=re.I)          # a slur, taken off federal maps in 2022
    name = re.sub(r"\s*\bcabins?\b", "", name, flags=re.I).strip()      # the sheets never print that word (CLAUDE.md, privacy)
    name = name.title().replace("'S", "'s") if name.isupper() else name
    return re.sub(r"\bOhv\b", "OHV", name)


def sites(state, out, seen, skipped):
    for f in montana.everything(montana.SITES[:-len("/query")], "FET_SUBTYPE,FET_NAME,WEB_LINK",
                                f"WEB_DISPLAY='YES' AND ADMIN_ST='{state}'", 200, geometryPrecision=6):
        a, g = f["attributes"], f.get("geometry")
        sub = a.get("FET_SUBTYPE") or ""
        name = site_name(a.get("FET_NAME") or "", sub)
        icon = next((i for word, i in SITE_KIND if word.lower() in sub.lower()), None)
        if not icon or not g or not name or (name.lower(), icon) in seen:
            skipped[sub] = skipped.get(sub, 0) + 1
            continue
        seen.add((name.lower(), icon))
        url = a.get("WEB_LINK") or ""
        props = {"name": name, "icon": icon, "fee": "No fee" if "No Fee" in sub else "Fee charged" if sub.endswith("- Fee") else "",
                 "url": url if url.startswith("https://www.blm.gov/") else "",
                 "note": "BLM site (%s). From BLM records. Seasons, fees and closures change: check before you go." % sub.split(" - ")[0].lower()}
        out.append({"type": "Feature", "properties": {k: v for k, v in props.items() if v},
                    "geometry": {"type": "Point", "coordinates": [g["x"], g["y"]]}})


def shape(rings):
    """An Esri shape, whole, as GeoJSON."""
    import fetch_land
    polys = fetch_land.clip(rings, WORLD)
    return {"type": "Polygon", "coordinates": polys[0]} if len(polys) == 1 else {"type": "MultiPolygon", "coordinates": polys} if polys else None


def shapes(url, fields, where="1=1", thin=0.0002):
    """(attributes, GeoJSON shape) for every area the service holds here."""
    for f in montana.everything(url, fields, where, 40, maxAllowableOffset=thin, geometryPrecision=5):
        g = shape((f.get("geometry") or {}).get("rings") or [])
        if g:
            yield f["attributes"], g


def forest_namer():
    """A function that names the national forest a ring lies in. Named only when half the corners or more lie in a forest, and
    nearly all of those in the same one (the pieces follow the forest's own edge, so some corners fall just outside, or next door)."""
    import fetch_land
    forests = [(a["forestname"], g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]])
               for a, g in shapes(fetch_land.FORESTS[:-len("/query?")], "forestname", thin=0.0005)]

    def name(ring):
        some = ring[::max(1, len(ring) // 40)]
        got = [next((nm for nm, polys in forests if any(sum(fetch_land.inside(p, r) for r in poly) % 2 for poly in polys)), "") for p in some]
        named = [g for g in got if g]
        best = max(set(named), key=named.count, default="")
        return best if 2 * len(named) >= len(got) and named.count(best) >= 0.85 * len(named) else ""
    return name


def new_lines(lines, have, cell=0.0007):
    """The lines that do not lie, for most of their length, on lines already there (within about 60 to 100 m)."""
    def squares(line):
        out = []
        for a, b in zip(line, line[1:]):
            n = max(1, int(max(abs(b[0] - a[0]), abs(b[1] - a[1])) / cell * 2))
            out += [(int((a[0] + (b[0] - a[0]) * i / n) // cell), int((a[1] + (b[1] - a[1]) * i / n) // cell)) for i in range(n + 1)]
        return out

    there = {s for line in have for s in squares(line)}
    for line in lines:
        s = squares(line)
        if s and sum(any((x + i, y + j) in there for i in (-1, 0, 1) for j in (-1, 0, 1)) for x, y in s) < 0.6 * len(s):
            yield line
