#!/usr/bin/env python3
"""Fetch the Forest Service motor vehicle use map routes (roads and trails, with the dates each kind of
vehicle may use them) for an area: AREA=<id> python3 tools/fetch_mvum.py. Granite's were gathered earlier
and are left alone. An area the service has nothing for gets no file."""
import json
import os
import re
import urllib.parse

import areas
import fetch_roads

MVUM = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_MVUM_02/MapServer/"


def dates(text):
    """The Forest Service's opening dates as the site reads them: "06/01-10/11,10/22-11/30". Some forests write "6/01 - 9/30" or put a
    space between two seasons. Words we cannot read become "" (not listed): never a guess."""
    text = " ".join((text or "").split())
    found = re.findall(r"(\d{1,2})/(\d{1,2}) ?- ?(\d{1,2})/(\d{1,2})", text)
    rest = re.sub(r"\d{1,2}/\d{1,2} ?- ?\d{1,2}/\d{1,2}", "", text)
    if len(found) == 4 and found[0][:2] in (("01", "01"), ("1", "1")) and found[-1][2:] == ("12", "31"):       # one season over New Year, written as two (Wolf Pen Gap, Arkansas)
        found = found[1:-1] + [found[-1][:2] + found[0][2:]]
    if not 1 <= len(found) <= 3 or rest.strip(" ,;") or any(not (1 <= int(a) <= 12 and 1 <= int(b) <= 31) for f in found for a, b in (f[:2], f[2:])):
        return ""
    last = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)     # "09/31" in the data can only mean the end of September
    found = [tuple(map(int, f)) for f in found]
    if any(b > last[a - 1] for a, b, c, d in found):            # an opening day that does not exist: never open a road early
        return ""
    return ",".join("%02d/%02d-%02d/%02d" % (a, b, c, min(d, last[c - 1])) for a, b, c, d in found)


def classes(p):
    """The dates each kind of vehicle may use a route, from the service's own fields. What the classes mean is in the Forest Service's description
    of the data (data.fs.usda.gov/geodata/edw/edw_resources/meta/S_USA.Road_MVUM.xml and S_USA.Trail_MVUM.xml, read 27 Dec 2026):
    car       passenger vehicles: "sedans, and other typical low clearance vehicles"
    jeep      high clearance vehicles: "sport utility vehicles (SUV), light trucks ... designed for operation on rough terrain". Only written where
              it is not the same as car. This is the class of a jeep. ("Truck" is over 10,000 pounds, a log truck: it says nothing about a jeep.)
    wide      four wheel drive vehicles over 50 inches wide, only written where the record has no dates for car and jeep, or none for ATVs. For trails the class is an
              "off-highway vehicle": a side-by-side is in it too, and the record never says how wide is too wide. So it is no proof for either.
    undated   the classes the record does name as open, but with no dates, or dates we cannot read: unknown, not "not allowed".
              "high" in it: passenger cars have dates, and the high clearance class has none. So a jeep is not listed, though a sedan is."""
    def field(k):
        return dates(p.get(k + "_datesopen"))

    def named(k, flag=None):
        return (p.get(flag or k) or "").strip().lower() == "open" or bool(re.search(r"\d|open", p.get(k + "_datesopen") or "", re.I))

    out = {"car": field("passengervehicle"), "motorcycle": field("motorcycle"), "atv": field("atv")}
    high, wide = field("highclearancevehicle"), field("fourwd_gt50")
    if high and high != out["car"]:
        out["jeep"] = high
    if wide and not (out["atv"] and (high or out["car"])) and "62 inches" not in (rule(p) or ""):      # the Black Hills' limit keeps a jeep out
        out["wide"] = wide
    undated = [k for k, blank in (("high", out["car"] and not high), ("car", not high and not out["car"] and (named("passengervehicle") or named("highclearancevehicle"))),
                                  ("atv", not out["atv"] and named("atv")), ("motorcycle", not out["motorcycle"] and named("motorcycle"))) if blank]
    if undated:
        out["undated"] = " ".join(undated)
    return corrected(p, out)


# The OHV trails at Badin Lake, Uwharrie National Forest. The forest's order 12-01-2005 closes all of them to motor vehicles, bicycles and horses from December 15
# through March 31 (www.fs.usda.gov/r08/northcarolina/alerts/seasonal-closure-badin-lake-ohv-trails-uwharrie-national-forest), and its list of seasonal closures
# names each, Slab Pile too (.../northcarolina/about-area/faqs/seasonal-closures; both read 27 Dec 2026). The data gives Slab Pile until December 31 for ATVs, and December 15
# for motorcycles and on the seven others: the first is a slip in the record, the second the day the closure begins. The order counts, so the last open day is December 14.
# Only these very dates are changed: if the service writes other ones, they stand as they are.
BADIN = {"TR79": "SLAB PILE", "TR89": "WOLF DEN", "TR90": "DUTCH JOHN", "TR91": "DICKEY BELL", "TR92": "ROCKY MT", "TR93": "SAWMILL", "TR96": "FALLS DAM", "TR390": "DANIEL"}


def badin(p):
    return p.get("forestname") == "National Forests in North Carolina" and p.get("id") in BADIN and (p.get("name") or "").upper().startswith(BADIN[p["id"]])


def badin_trail(name):
    """OHV trails of the same place that only the trail records have: Lakeview (on the forest's list, as is 91A), and the short links of Dickey Bell and Falls Dam."""
    return bool(re.search(r"\bOHV\b.*\bTRBL(69|91|96)[A-Z]?$", name or "", re.I))


BADIN_OFF = "12/15-03/31"          # the order names every OHV trail there, so the short links that the list leaves out (96A, 96B) are closed too


# The service has several records of one trail: only one has a line to draw, and a newer one without a line at times gives other dates. Neither is always right, so the
# forest's own motor vehicle use map or page decides. These trails were looked up in it by hand (27 Dec 2026). Each holds only for as long as the drawn record says what it said
# then: (forest, number, name): ({its route type, class: its dates that day}, {what counts instead}). Nothing instead: the map agrees with the drawn record, and the newer one is passed over.
#   Wayehutta OHV area: the forest's list of seasonal closures has the whole area under "December 15th- April 1st" (www.fs.usda.gov/r08/northcarolina/about-area/faqs/
#     seasonal-closures, updated December 18, 2026), and its page of the trails says "Seasons of Use April 1 - Dec 15" (.../northcarolina/recreation/trails/wayehutta-ohv-trail-system).
#     The newer records say April 1 to December 15 too, as on the 13 other trails there.
#   Helena-Lewis and Clark: the tables of the Rocky Mountain Ranger District (186 and 282) and Little Belt Mountains (714; 602 is drawn without a season on sheet 21) maps,
#     www.fs.usda.gov/r01/helena-lewisclark/maps-guides/motor-vehicle-use-maps
#   Fremont-Winema: the 2025 map, sheets 6 (table: high clearance vehicles and ATVs, all year) and 9 (drawn as open to all vehicles), www.fs.usda.gov/r06/fremont-winema/maps-guides
#   Klamath: the 2020 map, Goosenest South, and Lassen: the 2011 map, sheet 4b, both the latest the forest offers: both trails are drawn as open to all vehicles
#   Bitterroot: the 2026 map of the West Fork Ranger District draws 13808 without a season, www.fs.usda.gov/r01/bitterroot/maps-guides/motor-vehicle-use-maps
ALL, HLC, WINEMA = "01/01-12/31", "Helena-Lewis and Clark National Forest", "Fremont-Winema National Forest"
WAYEHUTTA = {"seasonal": "seasonal", "atv_datesopen": "04/01-12/15", "motorcycle": "open", "motorcycle_datesopen": "04/01-12/15"}
SETTLED = {
    ("National Forests in North Carolina", "TRW10", "BLANTON BRANCH"): ({"symbol": "17", "atv": ALL, "motorcycle": ""}, {"symbol": "17", **WAYEHUTTA}),
    ("National Forests in North Carolina", "TRW6A", "SUNSET RIDGE CONNECTOR"): ({"symbol": "11", "atv": ALL, "motorcycle": ""}, {"symbol": "12", **WAYEHUTTA}),
    (HLC, "186", "NORTH FORK WALDON TERRA"): ({"symbol": "16", "atv": ALL, "motorcycle": ALL}, {"symbol": "17", "seasonal": "seasonal", "atv_datesopen": "07/01-10/14", "motorcycle_datesopen": "07/01-10/14"}),
    (HLC, "282", "OLD BEAVER WILLOW"): ({"symbol": "17", "atv": "04/01-11/30", "motorcycle": "04/01-11/30"}, {"atv_datesopen": "12/01-10/14", "motorcycle_datesopen": "12/01-10/14"}),
    (HLC, "714", "MOOSE BOTTLE"): ({"symbol": "17", "atv": ALL, "motorcycle": ALL}, {"atv_datesopen": "12/01-08/31", "motorcycle_datesopen": "12/01-08/31"}),
    (HLC, "602", "HAYMAKER TRAIL"): ({"symbol": "16", "atv": ALL, "motorcycle": ALL}, {}),
    (WINEMA, "MTR3510135", "MTR3510135"): ({"symbol": "5", "passengervehicle": ALL, "atv": ALL, "motorcycle": ALL}, {}),
    (WINEMA, "MTR3610470", "MTR3610470"): ({"symbol": "11", "highclearancevehicle": ALL, "atv": ALL}, {}),
    ("Klamath National Forest", "5731", "WEST HAIGHT MTN"): ({"symbol": "5", "passengervehicle": ALL, "atv": ALL, "motorcycle": ALL}, {}),
    ("Lassen National Forest", "614", "GRASSY LAKE HIGH LAKES"): ({"symbol": "5", "passengervehicle": ALL, "atv": ALL, "motorcycle": ALL}, {}),
    ("Bitterroot National Forest", "TRD 13808", "LITTLE BOULDER"): ({"symbol": "16", "atv": ALL, "motorcycle": ALL}, {}),
}
# The Wayne, Ohio: every trail with a line says April 15 to December 15. The forest's page (www.fs.usda.gov/r09/wayne/recreation, read 27 Dec 2026) opens them on the first Friday in April
# and closes them on the first Monday morning in December (2026: April 3 to December 6). Shown: the days that are open in every year.
WAYNE, WAYNE_OLD, WAYNE_NEW = "Wayne National Forest", "04/15-12/15", "04/07-11/30"
WAYNE_SAYS = ("The Forest Service's map data says April 15 to December 15. The Wayne's own page says the first Friday in April until the first Monday in December, "
              "and that the dates can change. The days open in every year are shown: ask the forest for this year's.")


def settled(p):
    """What the forest's map or page decides for this record (SETTLED), or None."""
    was, now = SETTLED.get((p.get("forestname"), p.get("id"), (p.get("name") or "").upper()), (None, None))
    return now if was and all((str(p.get(k)) if k == "symbol" else dates(p.get(k + "_datesopen"))) == v for k, v in was.items()) else None


def later(p):
    """The record with what its forest's own map or page says instead, where that was looked up."""
    if p.get("forestname") == WAYNE:
        now = {k + "_datesopen": WAYNE_NEW for k in ("atv", "motorcycle") if dates(p.get(k + "_datesopen")) == WAYNE_OLD}
        return {**p, **now, "differ": WAYNE_SAYS} if now else p
    now = settled(p)
    if not now:
        return p
    out = seasonal({**p, **now})
    return {**out, "mvum_symbol_name": (out.get("mvum_symbol_name") or "").replace("Yearlong", "Seasonal")} if now.get("seasonal") else out


KINDS = {"passengervehicle": "cars", "highclearancevehicle": "jeeps, SUVs and pickups", "fourwd_gt50": "4x4s over 50 inches", "motorcycle": "motorcycles", "atv": "ATVs"}
SEASONAL = {"1": "2", "3": "4", "5": "6", "7": "8", "9": "10", "11": "12", "16": "17"}          # a route type that is open all year, and the same with a season
NARROW = ("7", "8", "16", "17")                                                                 # vehicles 50 inches wide or less


def seasonal(p):
    """The route type of a record whose dates are now all seasons: never "Yearlong"."""
    left = [d for d in (dates(p.get(k + "_datesopen")) for k in KINDS) if d]
    if left and ALL not in left and str(p.get("symbol")) in SEASONAL:
        return {**p, "symbol": SEASONAL[str(p["symbol"])], "mvum_symbol_name": (p.get("mvum_symbol_name") or "").replace("Yearlong", "Seasonal")}
    return p


def exact(text):
    """days() takes "to 02/28" for the end of February. Here two records are compared: the 29th is open only where it is said."""
    from idaho_parks import days
    out = frozenset()
    for one in re.split(r"\s*[,;]\s*", text.strip()):
        d = days(one) or frozenset()
        out |= d - {59} if re.search(r"-\s*0?2/28$", one) else d
    return out


def newest(p, others):
    """The records without a line that speak for this stretch today: the same trail, newer than the drawn record, and each the newest for a tenth of the stretch or more.
    Records are numbered as they come in, and an older one was often taken back since. One without any date says nothing."""
    a, b = p.get("bmp") or 0, p.get("emp") or 0
    same = [q for q in others if all((q.get(k) or "") == (p.get(k) or "") for k in ("forestname", "id")) and (q.get("name") or "").upper() == (p.get("name") or "").upper()
            and q["objectid"] > p["objectid"] and any(dates(q.get(k + "_datesopen")) for k in KINDS)]
    left, out = [(a, b)], []
    for q in sorted(same, key=lambda q: -q["objectid"]):
        c, d = q.get("bmp") or 0, q.get("emp") or 0
        rest = [r for x, y in left for r in ((x, min(y, c)), (max(x, d), y)) if r[1] > r[0]]
        if b > a and sum(y - x for x, y in left) - sum(y - x for x, y in rest) >= (b - a) / 10:
            left = rest
            out.append(q)
    return out


def against(p, others):
    """The record that has the line, held against the newer ones without a line. Where they give fewer days or leave a vehicle out, only what all of them give is kept, for the whole
    line, and "differ" says so in the popup. What they give more is never added."""
    done = settled(p) is not None
    p = later(p)                                        # looked up by hand, or the Wayne. Before the comparison: afterwards it could open days that a newer record closes
    if done:
        return p
    qs = newest(p, others)
    if not qs:
        return p
    from idaho_parks import dated
    out, was, gone = dict(p), [], False
    for k, who in KINDS.items():
        mine = dates(p.get(k + "_datesopen"))
        if not mine:
            continue
        have = both = exact(mine)
        for q in qs:
            theirs = dates(q.get(k + "_datesopen"))
            if theirs:
                both &= exact(theirs)
            elif not ((q.get(k + "_datesopen") or "").strip() or (q.get(k) or q.get(k + "inches") or "").strip().lower() == "open"):      # named with no dates, or with words we cannot read: no other rule
                both = frozenset()
        if both == have:
            continue
        text = (dated(both) or "") if both else ""      # in more than three pieces: none of it is shown as open
        out[k + "_datesopen"] = text or None
        if not text:
            out[k] = out[k + "inches"] = None
            gone = True
        was.append(who + (" all year" if mine == ALL else " " + mine.replace("-", " to ").replace(",", " and ")))
    single, slim = ([q for q in qs if str(q.get("symbol")) in some] for some in (("9", "10"), NARROW))
    slim = single or slim
    if slim and str(p.get("symbol")) in ("5", "6", "11", "12") + (NARROW if single else ()):         # now only motorcycles, or only vehicles 50 inches wide or less
        out["symbol"], out["mvum_symbol_name"] = slim[0]["symbol"], slim[0].get("mvum_symbol_name")
        was = was or ["more kinds of vehicles"]
    if str(out.get("symbol")) in SEASONAL and any(str(q.get("symbol")) in SEASONAL.values() for q in qs):          # a season, but its dates still say all year: the popup says that they are missing
        out["symbol"], out["mvum_symbol_name"] = SEASONAL[str(out["symbol"])], (out.get("mvum_symbol_name") or "").replace("Yearlong", "Seasonal")
        was = was or ["it as open all year"]
    if not was:
        return p
    kind = [q for q in qs if str(q.get("symbol")) in ("11", "12")]
    if gone and not slim and str(p.get("symbol")) in ("5", "6") and kind:             # no longer "open to all vehicles"
        out["symbol"], out["mvum_symbol_name"] = kind[0]["symbol"], kind[0].get("mvum_symbol_name")
    out = seasonal(out)
    out["differ"] = (p["differ"] + " " if p.get("differ") else "") + "The Forest Service has more than one record of this trail. One lists " + ", ".join(was) + ". A newer one lists less. Only what both list is shown: ask the forest."
    return out


def without_line(records):
    """The service's records of the same trails that have no line, which a question by place never finds. Counted against the service's own number."""
    names, url, out = {}, MVUM + "2/query?", []
    for p in records:
        if p.get("id") and p.get("forestname"):
            names.setdefault(p["forestname"], set()).add(p["id"])
    quote = lambda t: "'" + t.replace("'", "''") + "'"
    for forest, ids in sorted(names.items()):
        ids = sorted(ids)
        for i in range(0, len(ids), 40):
            q = {"where": f"forestname={quote(forest)} AND id IN ({','.join(map(quote, ids[i:i + 40]))})", "f": "json"}
            count, got, at = fetch_roads.get(url + urllib.parse.urlencode({**q, "returnCountOnly": "true"}))["count"], {}, 0
            while at < count:
                more = fetch_roads.get(url + urllib.parse.urlencode({**q, "f": "geojson", "outFields": "*", "orderByFields": "objectid", "resultOffset": at,
                                                                     "geometryPrecision": 2, "maxAllowableOffset": 1, "outSR": 4326}))["features"]
                if not more:
                    break
                at += len(more)
                got.update((f["properties"]["objectid"], f) for f in more)
            if len(got) != count:
                raise SystemExit(f"{forest}: {len(got)} trail records came, but the service counts {count}")
            out += [f["properties"] for f in got.values() if not f.get("geometry")]
    return out


def corrected(p, out):
    if badin(p):
        for k, v in out.items():
            if v == "04/01-12/15" or v == "04/01-12/31" and p["id"] == "TR79" and k == "atv":
                out[k] = "04/01-12/14"
    return out


def rule(p):
    """The Black Hills National Forest's own page of questions (https://www.fs.usda.gov/r02/blackhills/maps-guides/faqs-mvum, read 26 Dec 2026, no date
    on the page), under "What do you mean by vehicle class?": "Special Designation (Trails open to vehicles 62 inches or less in width (UTV, ATV,
    motorcycle, etc.)". The record does not say so. Only in this forest: elsewhere "Special Designation" means something else."""
    text = p.get("mvum_symbol_name")
    if (p.get("forestname") or "") == "Black Hills National Forest" and str(p.get("symbol")) in ("11", "12"):
        return (text or "Special Designation").replace("Special Designation", "Special Designation: 62 inches wide or less")
    return text


# Where Wyoming meets South Dakota, every 0.2 degree from 43 N up (US Census Bureau, TIGERweb)
STATE_LINE = (-104.05303, -104.05378, -104.05464, -104.05491, -104.05528, -104.05469, -104.05472, -104.05565, -104.05584, -104.05621, -104.05757)


def permit(p, layer, g):
    """Which permit words the popup shows (PARKS in js/map.js), for the Black Hills only: https://www.fs.usda.gov/r02/blackhills/recreation/ohv-information,
    read 26 Dec 2026; and the winter closure at Badin Lake. Every motorized trail, and the roads open to all vehicles (an unlicensed one needs it there); the rule changes at the state line."""
    if layer == 2 and badin(p):
        return {"park": "badin"}
    if p.get("forestname") != "Black Hills National Forest" or (layer == 1 and str(p.get("symbol")) not in ("1", "2")):
        return {}
    def past(q):                                          # degrees east of the state line
        k = min(max(int((q[1] - 43) / 0.2), 0), len(STATE_LINE) - 2)
        a, b = STATE_LINE[k:k + 2]
        return q[0] - a - (b - a) * ((q[1] - 43) / 0.2 - k)

    west = [past(q) for line in (g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]) for q in line]
    if min(west) < -0.0004 and max(west) > 0.0004:        # it crosses
        return {"park": "blackhillsboth"}
    return {"park": "blackhillswy" if sum(west) < 0 else "blackhillsroad" if layer == 1 else "blackhills"}


TURKEY_BAY, CODE = "Turkey Bay OHV trail", re.compile(r"[BOY]Q\w+\d{2,4}(-[A-Z])?")


def plainly(code):
    m = re.search(r"\d{4}$", code or "")
    return m[0] if m else None


def coded(p):
    """Land Between the Lakes numbers each piece of Turkey Bay with a code ("BQ3B3334"): the trail's number is its end (3334, as OpenStreetMap has it too), and the piece gets the area's name."""
    return areas.AREA == "landbetweenlakes" and not p.get("name") and bool(CODE.fullmatch(p.get("id") or ""))


def main():
    if areas.AREA == "granite":
        raise SystemExit("Granite's MVUM files are kept as they are.")
    for layer, name in ((1, "mvum_roads"), (2, "mvum_trails")):
        out, seen, (w, south, e, n) = [], set(), areas.BOX
        feats = fetch_roads.arcgis(MVUM + str(layer), 0.25)
        others = without_line([f["properties"] for f in feats]) if layer == 2 else []
        for f in feats:
            p, g = against(f["properties"], others) if layer == 2 else f["properties"], f.get("geometry")
            key = (p.get("id"), p.get("bmp"), p.get("emp"))
            if not g or key in seen:
                continue
            if g["type"] == "MultiLineString":           # two districts' roads with one number come as one record: keep the pieces near this area
                near = [line for line in g["coordinates"] if min(q[0] for q in line) < e + .05 and max(q[0] for q in line) > w - .05
                        and min(q[1] for q in line) < n + .05 and max(q[1] for q in line) > south - .05]
                if not near:
                    continue
                g = {"type": "MultiLineString", "coordinates": near}
            seen.add(key)
            out.append({"type": "Feature", "geometry": g, "properties": {
                "id": plainly(p.get("id")) if coded(p) else p.get("id"), "name": TURKEY_BAY if coded(p) else p.get("name"), "symbol": str(p.get("symbol") or ""),
                "rule": rule(p), **classes(p), **permit(p, layer, g), **({"differ": p["differ"]} if p.get("differ") else {})}})
            if areas.ARKANSAS and layer == 2:
                import arkansas
                out[-1]["properties"] = arkansas.wolf_pen(out[-1]["properties"])
        path = os.path.join(areas.DATA, name + ".geojson")
        if out:
            with open(path, "w") as fh:
                json.dump({"type": "FeatureCollection", "features": out}, fh)
        elif os.path.exists(path):
            os.remove(path)
        print(name, len(out))
    areas.fetched("mvum")


if __name__ == "__main__":
    main()
