#!/usr/bin/env python3
"""Idaho Parks and Recreation's "Idaho Recreation Trails": who may use a route and when, closures, routes and trailheads the map lacks.

    python3 tools/idaho_parks.py --fetch            take a new copy of the whole list (about 40 requests, one at a time), write js/idaho-closures.json
    AREA=murphy ~/.cache/trailcheat/venv/bin/python tools/idaho_parks.py       write that area's files from the copy

The copy stays in ~/.cache/trailcheat/idaho-parks, never in the repository. Its date is shown on the map: they change the list every day.
Terms (ArcGIS item 5a08280a853b41b69115a3fc0abbd2bc, read 26 Dec 2026): public geodata, available for public uses; not for commercial
use; never behind a paywall; credit and a link to trails.idaho.gov in the product and on its pages; no liability; they may change or
withdraw it without notice. --fetch stops when the terms are no longer the ones read that day: read them, then set TERMS.
"""
import datetime
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import blm_public
import roads

ITEM = "https://www.arcgis.com/sharing/rest/content/items/5a08280a853b41b69115a3fc0abbd2bc?f=json"
SERVICE = "https://services1.arcgis.com/CNPdEkvnGl65jCX8/arcgis/rest/services/Idaho_Recreation_Trails/FeatureServer"
RAW = os.path.expanduser("~/.cache/trailcheat/idaho-parks")
LAYERS = {"routes": 128, "closures": 127, "areas": 123, "points": 130}
TERMS = "b5efc75dfcb4b6d8"                      # fingerprint of the license and of the paragraph on public use, as read on 26 Dec 2026
PAGE = 2000


def get(url, **q):
    err = None
    if q:
        url += "?" + urllib.parse.urlencode(q)
    for n in range(6):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "trailcheat-map-build/1.0"})
            d = json.load(urllib.request.urlopen(req, timeout=120))
            if "error" not in d:
                return d
            err = d["error"]
        except Exception as e:
            err = e
        time.sleep(5 + 10 * n)
    raise SystemExit(f"Idaho Parks did not answer: {err}")


def terms():
    """(fingerprint, words): the license, and the paragraph of the description that says what the public may do with the data."""
    d = get(ITEM)
    plain = lambda s: " ".join(re.sub(r"<[^>]+>|&nbsp;", " ", s or "").split())
    about = plain(d.get("description"))
    a, b = about.find("The Idaho Trails service is public geodata"), about.find("About the Hosted Feature Service")
    words = plain(d.get("licenseInfo")) + " | " + (about[a:b] if 0 <= a < b else about)
    return hashlib.sha256(words.encode()).hexdigest()[:16], words


def fetch():
    os.makedirs(RAW, exist_ok=True)
    mark, words = terms()
    if mark != TERMS:
        raise SystemExit(f"The terms are not the ones that were read. Read them, then set TERMS to {mark}:\n{words}")
    meta = {"date": datetime.date.today().isoformat(), "terms": words, "layers": {}}
    for name, i in LAYERS.items():
        url, feats, last = f"{SERVICE}/{i}", [], -1
        before = get(url, f="json")["editingInfo"]["dataLastEditDate"]
        while True:
            d = get(url + "/query", where=f"OBJECTID>{last}", orderByFields="OBJECTID", outFields="*", outSR=4326, geometryPrecision=6,
                    resultRecordCount=PAGE, f="geojson")
            if not d["features"]:
                break
            feats += d["features"]
            last = d["features"][-1]["properties"]["OBJECTID"]
            print(name, len(feats), flush=True)
            time.sleep(0.5)
        count = get(url + "/query", where="1=1", returnCountOnly="true", f="json")["count"]
        after = get(url, f="json")["editingInfo"]["dataLastEditDate"]
        if len(feats) != count or len({f["properties"]["OBJECTID"] for f in feats}) != count or before != after:
            raise SystemExit(f"{name}: {len(feats)} came, the server counts {count}; changed meanwhile: {before != after}. Run it again")
        meta["layers"][name] = {"count": count, "changed": datetime.datetime.fromtimestamp(after / 1000, datetime.timezone.utc).date().isoformat()}
        with open(os.path.join(RAW, name + ".part"), "w") as f:
            json.dump({"type": "FeatureCollection", "features": feats}, f, separators=(",", ":"))
    for name in LAYERS:                     # all four of one day, or none
        os.replace(os.path.join(RAW, name + ".part"), os.path.join(RAW, name + ".geojson"))
    with open(os.path.join(RAW, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(meta["date"], meta["layers"])



# ---- What the classes mean. For each: the words a tap shows, and which machines the class is for ("" = it does not say)
SINGLE, NARROW, WIDE, ALL = "Motorcycle single track", "ATV trail", "UTV trail", "All vehicles"
CLASS = {0: ("Not for motor vehicles", None), 51: ("Foot and horse only: no motor vehicles, no bicycles", None),
         52: ("Not for motor vehicles, except e-bikes", None),
         1: ("Road, all vehicles", ALL), 2: ("Road, all vehicles, part of the year", ALL),
         3: ("Highway-legal vehicles only: no OHVs", "legal"), 4: ("Highway-legal vehicles only, part of the year: no OHVs", "legal"),
         5: ("High-clearance route, all vehicles", ALL), 6: ("High-clearance route, all vehicles, part of the year", ALL),
         18: ("Wide trail: UTVs, ATVs and motorcycles", WIDE), 19: ("Wide trail: UTVs, ATVs and motorcycles, part of the year", WIDE),      # says nothing about cars: some are open to them
         7: ("Vehicles 50 inches wide or less", NARROW), 8: ("Vehicles 50 inches wide or less, part of the year", NARROW),
         9: ("Motorcycles only", SINGLE), 10: ("Motorcycles only, part of the year", SINGLE),
         15: ("Other road, use not stated", ""), 16: ("Other road, part of the year, use not stated", ""),
         90: ("No designation: who may use it is not known", ""), 30: ("Long-distance route: see each road on it", "")}
NOT_MOTOR = "Not for motor vehicles"
def no_motors(name, said):
    """Do the name or the first words of a record say that the whole trail is without motors? "Becomes non-motorized before the lake" does not."""
    return bool(re.search(r"\((bikes?|foot|pedestrians?|hik(ers?|ing)|non)[ -](only|motorized)\)", name or "", re.I) or re.match(r"\s*(shared )?non-?motorized\b", said or "", re.I))


RANK = {None: 0, SINGLE: 1, NARROW: 2, WIDE: 3, ALL: 4}
# Ranger districts whose motor routes the Forest Service's national data does not hold at all (counted 26 Dec 2026: Salmon River,
# Red River, Moose Creek and Hells Canyon 0 to 7 percent, every other one nearly all). Only there may this list say which machines a
# forest route is for; elsewhere the motor vehicle use map decides, and a route it does not show stays unconfirmed.
NO_MVUM = ("Salmon River Ranger District", "Red River Ranger District", "Moose Creek Ranger District", "Hells Canyon National Recreation Area")
WHO = "Idaho Parks and Recreation"
MONTHS = "January February March April May June July August September October November December".split()
LENGTHS = (31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
START = [sum(LENGTHS[:m]) for m in range(12)]
YEAR = frozenset(range(366))
UNREAD = "Closed part of the year, dates not listed"          # js/ride.js cannot read it, so it leaves the route out


def days(text):
    """"05/01-12/31", or up to three seasons, as a set of days. None: words that cannot be read."""
    out = set()
    for one in re.split(r"\s*[,;]\s*", text.strip()):
        m = re.fullmatch(r"(\d\d?)/(\d\d?)\s*-\s*(\d\d?)/(\d\d?)", one)
        if not m:
            return None
        a, b, c, d = map(int, m.groups())
        if not (1 <= a <= 12 and 1 <= c <= 12 and 1 <= b <= LENGTHS[a - 1] and 1 <= d <= LENGTHS[c - 1]):
            return None
        if (c, d) == (2, 28):
            d = 29                               # "to the end of February"
        i, j = START[a - 1] + b - 1, START[c - 1] + d - 1
        out |= set(range(i, j + 1)) if i <= j else set(range(i, 366)) | set(range(j + 1))
    return frozenset(out)


def spans(some):
    """A set of days as [(first, last)], one that runs over New Year in one piece."""
    out = []
    for d in sorted(some):
        if out and out[-1][1] == d - 1:
            out[-1][1] = d
        else:
            out.append([d, d])
    if len(out) > 1 and out[0][0] == 0 and out[-1][1] == 365:
        out[0][0] = out.pop()[0]
    return out


def day(n):
    m = max(i for i in range(12) if START[i] <= n)
    return m + 1, n - START[m] + 1


def dated(some):
    """The set in the form of the MVUM data: 05/01-12/31,... None when it takes more than three seasons."""
    s = spans(some)
    return ",".join("%02d/%02d-%02d/%02d" % (*day(a), *day(b)) for a, b in s) if len(s) <= 3 else None


def shut_words(some):
    """The days a route is closed, in the words js/ride.js reads."""
    f = lambda n: "%s %d" % (MONTHS[day(n)[0] - 1], day(n)[1])
    return ". ".join(f"Closed {f(a)} - {f(b)}" for a, b in spans(YEAR - some))


OWN = {"car": "auto", "jeep": "jeep", "wide": "jeep", "utv": "utv", "atv": "atv", "motorcycle": "motorcycle"}      # whose column of this list holds a machine's dates
LETTERS = {"car": "c", "jeep": "c", "wide": "c", "atv": "au", "utv": "u", "motorcycle": "m"}                         # as p.bars in js/vehicles.js


def clean(v):
    v = " ".join(re.sub(r"[<>\x00-\x1f\x7f-\x9f]", " ", re.sub(r"<null>", "", str(v or ""), flags=re.I)).split())
    return v.translate(str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u00a0": " "}))


def parts(g):
    return [] if not g else [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]


def read(name):
    with open(os.path.join(RAW, name + ".geojson")) as f:
        return json.load(f)["features"]


# ---- One area's slice of the list -> data/<area>/idaho_parks.geojson, the source file build_layers.py joins to the map's own lines
def slice_():
    import areas
    from build_layers import line
    w, s, e, n = areas.BOX
    out, pad = [], 0.01
    for f in read("routes"):
        p, keep = f["properties"], []
        for c in parts(f["geometry"]):
            if max(q[0] for q in c) < w - pad or min(q[0] for q in c) > e + pad or max(q[1] for q in c) < s - pad or min(q[1] for q in c) > n + pad:
                continue
            c = line(c)
            if len(c) > 1:
                keep.append(c)
        kind = int(p["SYMBOL"]) if p.get("SYMBOL") is not None else -1
        if not keep or kind == 30 or kind not in CLASS:
            continue                    # 30: a long-distance route drawn over the roads it follows
        if CLASS[kind][1] is not None and no_motors(p["NAME"], p["Narrative"]):
            kind = 0                    # the class says motors, its own words say none: the stricter of the two (#102 Rim in Boise, 28 Dec 2026)
        row = {"kind": kind, "id": clean(p["ID"]), "name": clean(p["NAME"]), "who": clean(p["JURISDICTION"]), "office": clean(p["OFFICE"]),
               "said": clean(p["Narrative"])}
        for k in ("Season_NonMotor", "Season_Auto", "Season_Jeep", "Season_UTV", "Season_ATV", "Season_Motorcycle"):
            row[k[7:].lower()] = clean(p[k])
        out.append({"type": "Feature", "properties": {k: v for k, v in row.items() if v not in ("", None)},
                    "geometry": {"type": "LineString", "coordinates": keep[0]} if len(keep) == 1 else {"type": "MultiLineString", "coordinates": keep}})
    path = os.path.join(areas.DATA, "idaho_parks.geojson")
    if not out:
        if os.path.exists(path):
            os.remove(path)
        print(areas.AREA, "nothing of this list here")
        return
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f, separators=(",", ":"))
    print(areas.AREA, len(out), "routes,", f"{os.path.getsize(path) / 1e6:.2f} MB")


# ---- The join
CLOSE, TURN, STEP, SURE, SOME = 22, 30, 15, 0.8, 0.15          # metres, degrees, metres, shares of a line


WRONG = {"Boise River Greenbelt"}      # drawn through buildings in this list; the map has OpenStreetMap's line of it (photo, 27 Dec 2026)


def same_number(a, b):
    """A forest road has a long and a short number: 50084 and 084 are one road, 268M and 268 are not."""
    a, b = (re.sub(r"[^0-9A-Z]", "", str(x or "").upper()).lstrip("0") for x in (a, b))
    return bool(a and b) and (a == b or min(len(a), len(b)) >= 1 and (a.endswith(b.zfill(3)) or b.endswith(a.zfill(3))))


def same_name(a, b):
    """"Bear Creek Trail", "Bear Cr" and "Bear Creek 93.0" (its number) are one trail; "Bear Lake" is another."""
    a, b = ({"creek" if w in ("cr", "ck", "crk") else w for w in re.findall(r"[a-z0-9]+", re.sub(r"\(fdr\)|\W+#?\d+(\.\d+)?\W*$", " ", str(x or "").lower()))} - {"trail", "tr", "the", "of", "and"} for x in (a, b))
    return bool(a - {"creek"} and b - {"creek"}) and a ^ b <= {"creek"}


class Join:
    def __init__(self, area_dir, box):
        self.rows, self.grid = [], {}
        path = os.path.join(area_dir, "idaho_parks.geojson")
        if os.path.exists(path):
            with open(path) as f:
                self.rows = json.load(f)["features"]
        self.kx, self.ky = 111320 * math.cos(math.radians((box[1] + box[3]) / 2)), 111132
        self.box, self.count = box, {}
        for i, f in enumerate(self.rows):
            for c in parts(f["geometry"]):
                self.lay(self.grid, c, i)

    def lay(self, grid, c, i):
        for a, b in zip(c, c[1:]):
            ax, ay, bx, by = a[0] * self.kx, a[1] * self.ky, b[0] * self.kx, b[1] * self.ky
            n = max(1, int(math.hypot(bx - ax, by - ay) / 40))
            for k in {(int((ax + (bx - ax) * t / n) // 80), int((ay + (by - ay) * t / n) // 80)) for t in range(n + 1)}:
                grid.setdefault(k, []).append((ax, ay, bx, by, i))

    def walk(self, c):
        """(x, y, heading, metres it stands for) every 15 metres or so."""
        for a, b in zip(c, c[1:]):
            ax, ay, bx, by = a[0] * self.kx, a[1] * self.ky, b[0] * self.kx, b[1] * self.ky
            d = math.hypot(bx - ax, by - ay)
            n = max(1, round(d / STEP))
            for t in range(n):
                yield ax + (bx - ax) * (t + .5) / n, ay + (by - ay) * (t + .5) / n, math.atan2(by - ay, bx - ax), d / n

    def nearest(self, grid, x, y, h, close=CLOSE, turn=TURN, skip=None):
        best, who = close, None              # self.off: how far away it was
        reach = range(-math.ceil(close / 80), math.ceil(close / 80) + 1)
        for i in reach:
            for j in reach:
                for ax, ay, bx, by, r in grid.get((int(x // 80) + i, int(y // 80) + j), ()):
                    vx, vy = bx - ax, by - ay
                    u = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / (vx * vx + vy * vy or 1)))
                    off = math.hypot(ax + u * vx - x, ay + u * vy - y)
                    if off < best and not (skip and skip(r)):
                        t = abs(math.degrees(math.atan2(vy, vx) - h)) % 180
                        if min(t, 180 - t) <= turn:
                            best, who = off, r
        self.off = best
        return who

    def on(self, g, number=None, road=None):
        """The list's routes that run along this line: [properties], the longest first, or [] when less than 80 percent of it is covered.
        number: only routes with this forest number, for the Forest Service's own lines.
        road: is our line a road? A path beside a road is not the road, nor the other way round: those two must lie on each other."""
        hits, far, all_ = {}, {}, 0
        skip = (lambda r: not same_number(number, self.rows[r]["properties"].get("id"))) if number else None
        for c in parts(g):
            for x, y, h, m in self.walk(c):
                all_ += m
                r = self.nearest(self.grid, x, y, h, skip=skip)
                if r is not None:
                    hits[r] = hits.get(r, 0) + m
                    far[r] = far.get(r, 0) + m * self.off
        if road is not None:
            path = lambda r: CLASS[self.rows[r]["properties"]["kind"]][1] in (None, SINGLE, NARROW)
            hits = {r: m for r, m in hits.items() if m and (path(r) != road or far[r] / m <= 8)}
        if not all_ or sum(hits.values()) < SURE * all_:
            return []
        kinds, order = {}, sorted(hits, key=hits.get, reverse=True)
        for r in order:
            k = self.rows[r]["properties"]["kind"]
            kinds[k] = kinds.get(k, 0) + hits[r]
        return [self.rows[r]["properties"] for r in order if kinds[self.rows[r]["properties"]["kind"]] >= SOME * all_ and hits[r] >= min(60, 0.1 * all_)]

    def tally(self, k):
        self.count[k] = self.count.get(k, 0) + 1

    # -- what the matching routes say together
    def verdict(self, rows):
        """The strictest of the classes along the line, and the days all of them are open: {kind, use, open, unread, state, said, who, office}"""
        known = [p for p in rows if CLASS[p["kind"]][1] != ""]
        out = {"state": " / ".join(dict.fromkeys(CLASS[p["kind"]][0] for p in rows))[:150], "said": next((p["said"] for p in rows if p.get("said")), "")[:260],
               "use": "", "open": YEAR, "days": dict.fromkeys(OWN, YEAR), "wide_no": False, "unread": False, "who": rows[0].get("who", ""), "office": rows[0].get("office", "")}
        if not known:
            return out
        legal = any(CLASS[p["kind"]][1] == "legal" for p in known)
        uses = [CLASS[p["kind"]][1] for p in known if CLASS[p["kind"]][1] != "legal"]
        out["use"] = "legal" if legal and all(RANK[u] == 4 for u in uses) else None if legal else min(uses, key=RANK.get)
        for p in known:
            use = CLASS[p["kind"]][1]
            if use is None:
                continue
            mine = {"legal": ("auto", "jeep"), ALL: ("auto", "jeep", "utv", "atv", "motorcycle"), WIDE: ("utv", "atv", "motorcycle"),
                    NARROW: ("atv", "motorcycle"), SINGLE: ("motorcycle",)}[use]
            texts = [p[k] for k in mine if p.get(k)]
            if not texts and p["kind"] in (2, 4, 6, 8, 10, 19):
                out["unread"] = True                  # "seasonal", and no dates
            both = YEAR                               # the days on which every machine of this row may go
            for t in texts:
                d = days(t)
                if d is None:
                    out["unread"] = True
                    out["words"] = t                  # such as 'OHVs over 50" prohibited' where the dates stand
                else:
                    both = both & d
            out["open"] = out["open"] & both
            for k, column in OWN.items():             # each machine by its own dates; where it has none, the days all the others have
                own = days(p[column]) if column in mine and p.get(column) else None
                out["days"][k] = out["days"][k] & (both if own is None else own)
            if "utv" in mine and p.get("utv") and days(p["utv"]) is None:
                out["wide_no"] = True                 # words instead of dates, for the wide ones only
        # A closure for some hours is only in the words. The same form as in BLM's own notes.
        if re.search(r"3/25\s*-\s*5/15", out["said"]) and re.search(r"5\s*am to 9\s*am", out["said"]):
            out["hours"] = "Closed March 25 - May 15 5:00AM - 9:00AM"
        return out

    def limit(self, v):
        """The dates as a note, or ''."""
        if v["unread"]:
            return UNREAD
        out = [] if v["open"] == YEAR else [shut_words(v["open"])] if v["open"] else [UNREAD]
        return ". ".join(out + ([v["hours"]] if v.get("hours") else []))

    def told(self, props, v):
        props["state"] = v["state"]
        if v["said"]:
            props["said"] = v["said"]

    # -- the map's own lines
    def mvum(self, f):
        """The Forest Service's rule stays. Where this list, for the same route number, has fewer machines or fewer days, the stricter is used."""
        p = f["properties"]
        rows = self.on(f["geometry"], p.get("id"))
        if not rows:
            return
        self.tally("mvum matched")
        v, was, apart, before = self.verdict(rows), {}, [], p.get("differ")                      # before: fetch_mvum.against() found a newer record
        if v["use"] == "":
            return
        lets = {None: (), "legal": ("car", "motorcycle"), SINGLE: ("motorcycle",), NARROW: ("motorcycle", "atv"), WIDE: ("car", "motorcycle", "atv"), ALL: ("car", "motorcycle", "atv")}[v["use"]]
        for k in ("car", "jeep", "wide", "motorcycle", "atv"):         # jeep, wide: fetch_mvum.classes(), only where the record says something of its own
            old = (p.get(k) or "").strip()
            have = days(old) if old else frozenset()
            if have is None:
                continue
            mine = v["days"][k] if ("car" if k in ("jeep", "wide") else k) in lets else frozenset()
            if have and mine and len(have & mine) <= 3:      # not one day in common: one of the two has its dates turned round. Nobody here knows which, so neither "open" nor "closed"
                apart.append((k, old, dated(mine) or "other days"))
                continue
            new = have & mine
            # one day more or less at the end of a season is a way of writing, not another rule
            if len(have - new) > 3:
                text = dated(new) if new else ""
                if text is None:
                    continue
                was[k] = old
                p[k] = text
                if not text and k in ("jeep", "wide"):
                    del p[k]
                    if k == "jeep" and p.get("car"):           # or settle() in js/vehicles.js would take the sedans' dates for a jeep
                        p["undated"] = " ".join(dict.fromkeys((p.get("undated", "") + " high").split()))
        # 50 inches here, no width there: the route type says it, and js/ride.js, the planner and the popup read it from there (WIDTH50 in js/map.js)
        if v["use"] == NARROW and p.get("atv") and str(p.get("symbol")) not in ("7", "8", "16", "17"):
            p["symbol"] = "7" if p["atv"] == "01/01-12/31" else "8"
            self.tally("mvum: now 50 inches")
            self.told(p, v)
            p["differ"] = "The Forest Service's data gives no width limit. Idaho Parks lists 50 inches. The stricter is shown."
        if was:
            self.tally("mvum stricter")
            self.told(p, v)
            when = {t for t in was.values()}
            p["differ"] = "The Forest Service's data lists " + ", ".join(
                {"car": "cars", "jeep": "jeeps, SUVs and pickups", "wide": "4x4s over 50 inches", "motorcycle": "motorcycles", "atv": "ATVs"}[k] + (" all year" if t == "01/01-12/31" else " " + t.replace("-", " to ").replace(",", " and ")) for k, t in was.items()
            ) + ". Idaho Parks lists less. The stricter is shown."
        doubt = {c for k, *_ in apart for c in LETTERS[k]}
        if p.get("atv") and v["use"] in (WIDE, ALL) and (v["wide_no"] or len((days(p["atv"]) or frozenset()) - v["days"]["utv"]) > 3):
            if "u" not in doubt:
                utvs = "only up to a width, or not at all" if v["wide_no"] or not dated(v["days"]["utv"]) else "only " + dated(v["days"]["utv"]).replace("-", " to ").replace(",", " and ")
                p["differ"] = ((p["differ"] + " ") if p.get("differ", before) != before else "") + f"UTVs go by the days for ATVs here, but Idaho Parks lets them in {utvs}. Ask the ranger district before you go."
            doubt.add("u")                           # the Forest Service has no word for UTVs (they go where ATVs go), this list has: fewer days, or none
        if apart:
            self.tally("mvum: dates that share no day")
            self.told(p, v)
            named = {"car": "cars", "jeep": "jeeps, SUVs and pickups", "wide": "4x4s over 50 inches", "motorcycle": "motorcycles", "atv": "ATVs"}
            say = lambda t: t.replace("-", " to ").replace(",", " and ")
            p["differ"] = ((p["differ"] + " ") if was or p.get("differ", before) != before else "") + "The dates for " + ", ".join(
                f"{named[k]} share no day: the Forest Service's data has {say(a)}, Idaho Parks {say(b)}" for k, a, b in apart) + ". One of the two may be turned round. Ask the ranger district before you go."
        if doubt:
            self.told(p, v)
            p["doubt"] = "".join(c for c in "cmau" if c in doubt)      # barred() in js/vehicles.js, bars() in build_routes.py: dashed, "not certain"
        if before and p.get("differ") != before:
            p["differ"] = before + " " + p["differ"]
        if v["unread"] and p.get("atv", "") + p.get("motorcycle", "") + p.get("car", ""):      # a season nobody can read must not pass in silence
            self.tally("mvum: a limit of this list that has no readable dates")
            self.told(p, v)
            p["differ"] = (p.get("differ", "") + " Idaho Parks lists a limit " + (f"in words: {v['words']}." if v.get("words") else "for part of the year and gives no dates.")
                           + " Ask the ranger district before you go.").strip()

    def trail(self, f):
        p = f["properties"]
        rows = self.on(f["geometry"], road=False)
        if not rows:
            return
        self.tally("trails matched")
        v = self.verdict(rows)
        use = ALL if v["use"] == "legal" else v["use"]
        note = p.get("note") or ""
        # BLM saw riders and has decided nothing (most of these: the Grand View plan, which BLM cancelled in April 2024), or limits
        # the trail to some vehicles and does not say which. This list's class is then its own listing, never a BLM decision.
        undecided, unsaid = note.endswith(blm_public.NO_DECISION), note.endswith(blm_public.NOT_SAID)
        guess = (p.get("about") or "").startswith("The name says motor vehicles")      # build_layers.named_motor(): only its name says so, no record
        if p.get("by") and not guess:
            return                                   # another state's record, on the border: Idaho's list says nothing there
        if use == "" and not v["said"]:
            return
        self.told(p, v)
        if use == "":
            return
        if p.get("wilderness"):
            if use:
                p.pop("state"), p.pop("said", None)       # no motor vehicles in wilderness, whatever a line beside it says
            return
        forest = v["who"] == "Forest Service" and v["office"] not in NO_MVUM
        if guess and (use is None or not forest):     # this list is a record: it comes before the name
            p["motor"] = False
            p.pop("by"), p.pop("about")
            self.tally("trails: motor by name only, this list decides")
        limit = self.limit(v) if use else ""
        if v["use"] == "legal":                       # no kind of trail says this: the note does (js/ride.js and the planner read it)
            limit = "Street-legal vehicles only" + (". " + limit if limit else "")
        if undecided:                                # stays "motor use not confirmed": js/ride.js shows it dashed to these machines only
            p.update(use=use or NOT_MOTOR, by=WHO, differ="This is Idaho Parks' listing, not a BLM decision.")
            if limit and not re.search(r"closed", note, re.I):
                p["note"] = "State record: " + limit + ". " + note
            self.tally("trails: BLM undecided, listed here " + ("for motors" if use else "as not for motors"))
        elif p.get("motor") and p.get("use"):         # BLM's own record names the machines
            if RANK[use] < RANK[p["use"]]:
                p["differ"] = f"BLM lists it as: {p['use']}. Idaho Parks lists less. The stricter is shown."
                self.tally("trails: BLM's record narrowed")
                if use is None:
                    p["motor"] = False
                    p.pop("use")
                else:
                    p["use"] = use
                    # Also in words: the planner goes by the note, or its own road records could still let a wider machine through
                    p["note"] = note + (". " if note else "") + "State record: " + {SINGLE: "Motorcycles only", NARROW: "Only vehicles 50 inches wide or less"}[use]
            elif RANK[use] > RANK[p["use"]]:
                p["differ"] = "Idaho Parks lists it for more vehicles than BLM does. BLM's record, the stricter, is shown."
                self.tally("trails: wider here than BLM, BLM's kept")
            self.dates(p, v)
        elif p.get("motor") and not unsaid and use is None and not guess:
            p["motor"] = False
            p["differ"] = "BLM lists it for motor vehicles and does not say which. Idaho Parks lists it as not for motor vehicles. The stricter is shown."
            self.tally("trails: a motor trail of BLM without a kind, not for motors here")
        elif p.get("motor") and not unsaid:           # BLM gives no kind, or a limit of its own: its words stay, the list only adds dates
            self.dates(p, v)
        elif not p.get("motor") and "closed to" in note:
            if use:
                p["differ"] = "Idaho Parks lists it for motor vehicles, BLM as closed to them. The stricter is shown."
                self.tally("trails: closed by BLM, open here")
        elif use is None:
            if p.get("motor"):                       # limited by BLM, which has not said to whom
                p["motor"] = False
                p.pop("note", None)
                p["differ"] = "BLM limits it to some vehicles and has not said which. Idaho Parks lists it as not for motor vehicles. The stricter is shown."
            elif note.startswith("Motor use not confirmed"):      # fetch_trails.BESIDE: this list settles it
                p.pop("note")
            self.tally("trails: now known as not for motors")
        elif forest:
            p["differ"] = "The Forest Service's motor route data does not show it as a motor route. The printed motor vehicle use map decides."
            self.tally("trails: forest route not on the MVUM")
        else:
            self.tally("trails: now with a class")
            p.update(motor=True, use=use, by=WHO)
            if unsaid:
                p["differ"] = "BLM limits it to some vehicles and has not said which."
            p.pop("note", None)
            if limit:
                p["note"] = "State record: " + limit

    def dates(self, p, v):
        """Dates this list has and BLM's words do not."""
        limit = self.limit(v)
        note = p.get("note") or ""
        if re.search(r"closed|open (?!to)", note, re.I):
            limit = ""                               # BLM gives dates itself: they stay
        if v["use"] == "legal" and "street-legal" not in note.lower():
            limit = "Street-legal vehicles only" + (". " + limit if limit else "")
        if not limit or v["use"] is None:
            return
        p["note"] = note + (". " if note else "") + "State record: " + limit
        self.tally("dates added to a BLM route")

    def road(self, f):
        p = f["properties"]
        if p.get("kind") == "main" and not p.get("name"):
            return
        rows = self.on(f["geometry"], road=True)
        if not rows:
            return
        self.tally("roads matched")
        v = self.verdict(rows)
        if v["use"] == "" and not v["said"]:
            return                                   # "other road": nothing the map does not say
        self.told(p, v)
        if p.get("kind") == "closed":
            if v["use"] not in ("", None):
                p["differ"] = "Listed as closed by the Forest Service or BLM, but not by Idaho Parks. The stricter is shown."
                self.tally("roads: closed on ours, open here")
            return
        words = {"legal": "Street-legal vehicles only", None: NOT_MOTOR, SINGLE: "Motorcycles only", NARROW: "Only vehicles 50 inches wide or less"}.get(v["use"], "")
        if p.get("kind") == "main" and v["use"] != "legal":
            words = ""                               # a street is not a trail because one runs beside it
            v["open"] = YEAR
            p.pop("state", None), p.pop("said", None)
        note = p.get("note") or ""
        if words:
            note += (". " if note else "") + "State record: " + words
            self.tally("roads: now with a limit")
        if v["use"] is not None and v["use"] != "" and (limit := self.limit(v)) and not re.search(r"closed|open (?!to)", note, re.I):
            note += (". " if words else ". State record: " if note else "State record: ") + limit
            self.tally("roads: now with dates")
        if note:
            p["note"] = note
            p.pop("open", None)                      # with a limit it is not "open to all" any more
        elif v["use"]:
            self.tally("roads: now with a class")

    # -- routes the map lacks
    def missing(self, drawn, trails, in_wild):
        """Pieces of 150 m and more with nothing of ours within 25 m. drawn: every line the map has. trails: True for trails, False for roads."""
        if not self.rows:
            return []
        grid, out, miles, names = {}, [], 0, []
        for i, f in enumerate(drawn):
            names.append((f.get("properties") or {}).get("name"))
            for c in parts(f.get("geometry")):
                self.lay(grid, c, i)
        w, s, e, n = self.box
        for f in self.rows:
            p = f["properties"]
            k, use = p["kind"], CLASS[p["kind"]][1]
            trail = use in (None, SINGLE, NARROW, WIDE) or k == 90
            if trail != trails or p.get("name") in WRONG or k in (3, 4) or p.get("who") in ("Private", "Local", "Unknown", "DOD", None) or (k in (15, 16) and p["who"] != "County"):
                continue
            if roads.shut(p.get("name")):
                continue                             # its own name says that it is closed, private or only proposed
            if re.search(r"private (land|ground|propert)|not validated|authorized[- ]use[- ]only", p.get("said", ""), re.I):
                continue                             # nobody knows if the public may cross there: not a line to draw for the first time
            for c in parts(f["geometry"]):
                run, runs, pts = [], [], [(x / self.kx, y / self.ky, x, y, h) for x, y, h, _ in self.walk(c)]
                for q in pts + [None]:
                    if q and w <= q[0] < e and s <= q[1] < n and self.nearest(grid, q[2], q[3], q[4], 25, 90) is None:
                        run.append([round(q[0], 6), round(q[1], 6)])
                    elif run:
                        runs.append(run)
                        run = []
                if len(runs) == 1 and len(runs[0]) == len(pts):
                    runs = [[list(q[:2]) for q in c]]            # the whole of it: as drawn in the list
                for r in runs:
                    long = sum(math.hypot((b[0] - a[0]) * self.kx, (b[1] - a[1]) * self.ky) for a, b in zip(r, r[1:]))
                    if long < 150:
                        continue
                    beside = sum(m for x, y, h, m in self.walk(r) if self.nearest(grid, x, y, h, 50, 25) is not None)
                    if beside > long / 2:
                        self.tally("left out: beside a line of ours, likely the same one")
                        continue
                    # Foot trails in this list lie up to 120 m off (seen on photos, 27 Dec 2026): the same name beside it is the same trail.
                    if use is None and p.get("name"):
                        other = lambda i: not same_name(p["name"], names[i])
                        if sum(m for x, y, h, m in self.walk(r) if self.nearest(grid, x, y, h, 120, 60, other) is not None) > long / 2:
                            self.tally("left out: a trail of ours with this name lies beside it")
                            continue
                    v = self.verdict([p])
                    name = "" if roads.home(p.get("name")) else p.get("name", "")
                    q = {"name": name, "source": WHO, "new": True}
                    self.told(q, v)
                    limit = self.limit(v) if use else ""
                    if trails:
                        wild = in_wild(r[len(r) // 2])
                        forest = p["who"] == "Forest Service" and p.get("office") not in NO_MVUM
                        q.update(wilderness=wild, motor=bool(use) and not wild and not forest)
                        if use and wild:
                            continue
                        if q["motor"]:
                            q.update(use=use, by=WHO)
                        elif use:
                            q["differ"] = "The Forest Service's motor route data does not show it as a motor route. The printed motor vehicle use map decides."
                        if limit and q["motor"]:
                            q["note"] = "State record: " + limit
                    else:
                        q.update(kind="other", id=p.get("id", "") if p["who"] == "Forest Service" else "")
                        if limit:
                            q["note"] = "State record: " + limit
                    miles += long / 1609.34
                    self.tally("new trails" if trails else "new roads")
                    out.append({"type": "Feature", "properties": q, "geometry": {"type": "LineString", "coordinates": r}})
        self.count["miles of new " + ("trails" if trails else "roads")] = round(miles, 1)
        return out


# ---- Trailheads, OHV areas and access notes -> data/<area>/sites_idaho.geojson
def points():
    """The list's fire lookouts are left out: they are the Forest Fire Lookout Association's, most of them gone. So are its links to maps and plans."""
    import areas
    w, s, e, n = areas.BOX
    out = []
    for f in read("points"):
        p, (x, y) = f["properties"], f["geometry"]["coordinates"][:2]
        name, said, kind = clean(p["SITE_NAME"]), clean(p["Narrative"]), p["SITE_TYPE"]
        icon = {"Trailhead": "siteTrailhead", "OHV Area": "siteOhv"}.get(kind)
        if kind == "Information" and re.search(r"access restriction|inholding|permit required", name, re.I):
            icon = "siteInfo"
        if not icon or not (w <= x < e and s <= y < n):
            continue
        name, said = (re.sub(r"\s*\bcabins?\b", "", t, flags=re.I).strip() for t in (name, said))      # the word is never printed (CLAUDE.md)
        if icon == "siteTrailhead" and not re.search(r"trail ?head|\bTH\b|area", name, re.I):
            name += " Trailhead"
        q = {"name": name, "icon": icon, "note": (said[:300].rstrip(". ") + ". " if said else "") + f"From {WHO} (trails.idaho.gov): check before you go."}
        if re.match(r"https://www\.(blm|fs\.usda)\.gov/", p["URL_1"] or "") and "web.archive" not in p["URL_1"]:
            q["url"] = p["URL_1"]
        out.append({"type": "Feature", "properties": q, "geometry": {"type": "Point", "coordinates": [round(x, 6), round(y, 6)]}})
    path = os.path.join(areas.DATA, "sites_idaho.geojson")
    if out:
        with open(path, "w") as f:
            json.dump({"type": "FeatureCollection", "features": out}, f, separators=(",", ":"))
    elif os.path.exists(path):
        os.remove(path)
    print(areas.AREA, len(out), "places")


def new_points(folder, sites):
    """Those the map does not have: no trailhead, parking area or camp of the same name within 800 m, nor any trailhead within 200 m."""
    path = os.path.join(folder, "sites_idaho.geojson")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        mine = [x for x in json.load(f)["features"] if not roads.home(x["properties"].get("name"))]
    words = lambda t: set(re.findall(r"[a-z]{4,}", t.lower())) - {"trailhead", "trail", "head", "area", "campground", "creek", "lake", "upper", "lower", "north", "south", "east", "west", "recreation"}
    def far(a, b):
        return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111320
    out = []
    for f in mine:
        p, at, twin = f["properties"], f["geometry"]["coordinates"], False
        for g in sites + out:
            q = g["properties"]
            if g["geometry"]["type"] != "Point" or q.get("icon") not in ("siteTrailhead", "siteOhv", "siteCamp", "siteInfo", "siteSno"):
                continue
            d = far(at, g["geometry"]["coordinates"])
            if (d < 800 and words(p["name"]) & words(q.get("name") or "")) or (d < 200 and p["icon"] != "siteInfo" and q.get("icon") in ("siteTrailhead", "siteOhv")):
                twin = True
                break
        if not twin:
            out.append(f)
    return out


# ---- Closures and restricted areas: one dated copy for the whole state, js/idaho-closures.json. js/closures.js draws it and, when
# somebody taps a spot in Idaho, asks the service for today's list. Field names stay as they are there, so both read alike.
FIELDS = {"closures": "ID,NAME,OFFICE,PHONE,Date_Order_Signed,Date_Order_Expires,DateStart,DateEnd,Narrative,URL_1,EditDate",
          "areas": "Restricted_Area_Name,Restricted_Area_Type,OFFICE,OFFICE_PHONE,Date_Order_Signed,Date_Order_Expires,Date_Start,Date_End,Narrative,URL_1,EditDate"}


def stamp(iso):
    """The date of the copy, in the words of the site."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    words = datetime.date.fromisoformat(iso).strftime("%B %-d, %Y")
    for name, before in (("js/map.js", "PARKS_DATE = '"), ("map.html", "trails.idaho.gov</a>, copy of "), ("index.html", "trails.idaho.gov</a>, copy of ")):
        with open(os.path.join(root, name), encoding="utf-8") as f:
            text = f.read()
        new, n = re.subn(re.escape(before) + r"[A-Z][a-z]+ \d+, \d{4}", before + words, text)
        if not n:
            raise SystemExit(f"{name}: no place for the date of the copy")
        with open(os.path.join(root, name), "w", encoding="utf-8") as f:
            f.write(new)


def closures():
    from build_layers import line
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(RAW, "meta.json")) as f:
        meta = json.load(f)
    out = {"date": meta["date"], "changed": {k: v["changed"] for k, v in meta["layers"].items()}}
    for name, fields in FIELDS.items():
        out[name] = []
        for f in read(name):
            p, g = f["properties"], f["geometry"]
            if name == "closures":
                c = [c for c in (line(c, 4.0) for c in parts(g)) if len(c) > 1]
                g = {"type": "MultiLineString", "coordinates": c}
            else:
                polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
                g = {"type": "MultiPolygon", "coordinates": [[r for r in (line(r, 6.0) for r in poly) if len(r) > 3] for poly in polys]}
                g["coordinates"] = [poly for poly in g["coordinates"] if poly]
            out[name].append({"type": "Feature", "properties": {k: p[k] for k in fields.split(",") if p.get(k) not in (None, "", " ")}, "geometry": g})
        if len(out[name]) != meta["layers"][name]["count"]:
            raise SystemExit(f"{name}: some are missing")
    # Where the list speaks at all: Idaho's outline (US Census), to about a mile, so that a tap in Montana does not say "no closure"
    with open(os.path.join(root, "data", "state_lines.geojson")) as f:
        idaho = [x for x in json.load(f)["features"] if "Idaho" in x["properties"].values() or "ID" in x["properties"].values()][0]["geometry"]
    polys = [idaho["coordinates"]] if idaho["type"] == "Polygon" else idaho["coordinates"]
    out["idaho"] = line(max((p[0] for p in polys), key=len), 700.0, 3)
    path = os.path.join(root, "js", "idaho-closures.json")
    with open(path, "w") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    stamp(meta["date"])
    print("closures", len(out["closures"]), "areas", len(out["areas"]), "outline", len(out["idaho"]), f"{os.path.getsize(path) / 1e3:.0f} kB")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
        closures()
    elif "--closures" in sys.argv:
        closures()
    else:
        slice_()
        points()
