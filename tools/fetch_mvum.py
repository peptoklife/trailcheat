#!/usr/bin/env python3
"""Fetch the Forest Service motor vehicle use map routes (roads and trails, with the dates each kind of
vehicle may use them) for an area: AREA=<id> python3 tools/fetch_mvum.py. Granite's were gathered earlier
and are left alone. An area the service has nothing for gets no file."""
import json
import os
import re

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


BADIN_OFF = "12/15-03/31"


def badin_listed(name):
    """Of those, the ones the forest's list of seasonal closures has by number: 69 with its lettered parts, 91, 91A, 91B and 96. The connectors 96A and 96B are not on it."""
    return bool(re.search(r"\bOHV\b.*\bTRBL(69[A-Z]?|91[AB]?|96)$", name or "", re.I))

# Two trails of the Wayehutta OHV area, Nantahala National Forest: the lines of the service say open all year. The forest's list of seasonal closures has the whole area under
# "December 15th- April 1st" (www.fs.usda.gov/r08/northcarolina/about-area/faqs/seasonal-closures, updated December 18, 2026) and its page of the trails says "Seasons of Use
# April 1 - Dec 15" (.../northcarolina/recreation/trails/wayehutta-ohv-trail-system; both read 27 Dec 2026). The service has a later record of each of the two as well, with no line
# to draw (objectid 7650729 and 7650677): April 1 to December 15, ATVs and motorcycles, as on the 13 other trails there. So the later one counts, for as long as the older says this.
WAYEHUTTA = {"TRW10": ("BLANTON BRANCH", "17", "17"), "TRW6A": ("SUNSET RIDGE CONNECTOR", "11", "12")}


def later(p):
    name, old, new = WAYEHUTTA.get(p.get("id"), ("", "", ""))
    if not name or p.get("forestname") != "National Forests in North Carolina" or (p.get("name") or "").upper() != name or str(p.get("symbol")) != old \
            or p.get("atv_datesopen") != "01/01-12/31" or p.get("motorcycle_datesopen"):
        return p
    return {**p, "symbol": new, "mvum_symbol_name": (p.get("mvum_symbol_name") or "").replace("Yearlong", "Seasonal"), "seasonal": "seasonal",
            "atv_datesopen": "04/01-12/15", "motorcycle": "open", "motorcycle_datesopen": "04/01-12/15"}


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


def main():
    if areas.AREA == "granite":
        raise SystemExit("Granite's MVUM files are kept as they are.")
    for layer, name in ((1, "mvum_roads"), (2, "mvum_trails")):
        out, seen, (w, south, e, n) = [], set(), areas.BOX
        for f in fetch_roads.arcgis(MVUM + str(layer), 0.25):
            p, g = later(f["properties"]), f.get("geometry")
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
                "id": p.get("id"), "name": p.get("name"), "symbol": str(p.get("symbol") or ""),
                "rule": rule(p), **classes(p), **permit(p, layer, g)}})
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
