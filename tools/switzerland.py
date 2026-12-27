#!/usr/bin/env python3
"""Switzerland: trails, roads, lifts, waters, protected areas, badges and names for one square, from the federal open data.

    AREA=zermatt ~/.cache/trailcheat/venv/bin/python tools/switzerland.py      then build_layers.py

The files cover the whole country, so they are copied once (about 0.86 GB, to ~/.cache/trailcheat/switzerland) and every square is cut from
that copy. Nothing asks for an account. Terms (read 26 Dec 2026): swisstopo, https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices
("A reference to the source is mandatory."); Federal Office for the Environment, https://opendata.swiss/en/terms-of-use/#terms_by.
Its rules ask that data for offline use comes from these downloads, never from the map picture service.

Lines are cut at the edge of the square, so a line is in one square only. swissTLM3D's lines meet at their junctions: roads.py joins nothing here.
"""
import csv
import io
import json
import os
import re
import struct
import sys
import urllib.request
import zipfile
import zlib
from collections import defaultdict

import areas

HOME = os.path.expanduser("~/.cache/trailcheat/switzerland")
SERVER = "https://data.geo.admin.ch/"
EDITION = "swisstlm3d_2026-02"
TLM = f"ch.swisstopo.swisstlm3d/{EDITION}/{EDITION}_2056_5728.shp.zip"
NAMES = "ch.swisstopo.swissnames3d/swissnames3d_2026/swissnames3d_2026_2056.csv.zip"
BORDER = "ch.swisstopo.swissboundaries3d/swissboundaries3d_2027-01/swissboundaries3d_2027-01_2056_5728.shp.zip"
RESERVES = "ch.bafu.bundesinventare-jagdbanngebiete/bundesinventare-jagdbanngebiete/bundesinventare-jagdbanngebiete_2056.shp.zip"
PARKS = "ch.bafu.schutzgebiete-paerke_nationaler_bedeutung/schutzgebiete-paerke_nationaler_bedeutung/schutzgebiete-paerke_nationaler_bedeutung_2056.shp.zip"

SIGNED = {"Wanderweg": "Hiking trail", "Bergwanderweg": "Mountain hiking trail", "Alpinwanderweg": "Alpine hiking trail"}
PATHS = {"1m Weg", "2m Weg", "1m Wegfragment", "2m Wegfragment", "Markierte Spur", "Klettersteig"}
MAIN = {"Hochleistungsstrasse", "Durchgangsstrasse", "Verbindungsstrasse"}
LINKS = {"Platz", "Verbindung"}                       # a line over a square or a car park: kept only where a signed trail follows it
NEVER = {"Autozug", "Faehre", "Raststaette", "Dienstzufahrt"}
LIMIT = {"Allgemeine Verkehrsbeschraenkung": "Traffic is restricted here", "Allgemeines Fahrverbot": "No vehicles", "Zeitlich geregelt": "Open only at certain times",
         "Gesperrt": "Closed", "Militaerstrasse": "Military road", "Panzerpiste": "Tank track", "Rennstrecke": "Race track", "Teststrecke": "Test track", "Gesicherte Kletterpartie": "Secured climbing passage"}
PLACES = {"Ort": "Town or place", "Ortsteil": "Town or place", "Quartier": "Town or place", "Quartierteil": "Town or place", "Lokalname swisstopo": "Local name",
          "Hauptgipfel": "Summit", "Gipfel": "Summit", "Alpiner Gipfel": "Summit", "Haupthuegel": "Summit", "Huegel": "Summit", "Felskopf": "Summit",
          "Pass": "Pass", "Strassenpass": "Pass", "Aussichtspunkt": "Viewpoint", "Wasserfall": "Falls", "Haltestelle Bahn": "Train station",
          "Uebrige Bahnen": "Lift station", "Gletscher": "Glacier", "Grat": "Ridge", "Tal": "Valley", "Haupttal": "Valley", "Massiv": "Range",
          "Campingplatzareal": "Campground", "Landschaftsname": "Area", "Gebiet": "Area"}
HUTS = {"Schutzhuette", "Gasthof abgelegen"}
# "Gasthof abgelegen" is a serviced hut, but also a restaurant on the slopes: only the name tells them apart.
HUT = re.compile(r"h[üu]tt[ae]\b|\b(hutta|cabane|caban[ae]s?|capanna|rifugio|refuge|chamanna|camona|biwak|bivouac|bivacco|berghaus|SAC|CAS|CAI)\b", re.I)
INN = "Remote inn or restaurant: it may have no beds"
LIFTS = {"Luftseilbahn": "Cable car", "Gondelbahn": "Gondola", "Sesselbahn": "Chairlift", "Skilift": "Ski lift (drag lift, for skiers in winter)"}


class Remote(io.RawIOBase):
    """A file on the server, read in pieces: a zip's list of contents without the zip."""
    def __init__(self, url):
        self.url, self.at = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            self.size = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, to, how=0):
        self.at = (0, self.at, self.size)[how] + to
        return self.at

    def readinto(self, into):
        n = min(len(into), self.size - self.at)
        if n <= 0:
            return 0
        got = piece(self.url, self.at, n).read()
        into[:len(got)] = got
        self.at += len(got)
        return len(got)


def piece(url, start, n):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"Range": f"bytes={start}-{start + n - 1}"}), timeout=300)
    if r.status != 206:
        raise SystemExit(f"{url}: the server sent the whole file, not a part")
    return r


def keep(path, stream, size):
    with open(path + ".new", "wb") as f:
        while d := stream.read(1 << 20):
            f.write(d)
    if os.path.getsize(path + ".new") != size:
        raise SystemExit(f"{path}: {os.path.getsize(path + '.new')} bytes came, {size} were announced")
    os.replace(path + ".new", path)


def whole(name):
    """A small file, copied whole."""
    path = os.path.join(HOME, os.path.basename(name))
    if not os.path.exists(path):
        with urllib.request.urlopen(SERVER + name, timeout=300) as r:
            keep(path, r, int(r.headers["Content-Length"]))
    return path


def member(end):
    """One file out of the 3.6 GB swissTLM3D zip, still packed: only the few that are used are copied."""
    end = "swissTLM3D_TLM_" + end
    path = os.path.join(HOME, f"{EDITION}_{end}.deflate")
    if not os.path.exists(path):
        far = Remote(SERVER + TLM)
        with zipfile.ZipFile(io.BufferedReader(far, 1 << 20)) as z:
            i = next(i for i in z.infolist() if re.split(r"[\\/]", i.filename)[-1] == end)
        if i.compress_type != zipfile.ZIP_DEFLATED:
            raise SystemExit(f"{end}: packed in another way than before")
        a, b = struct.unpack("<HH", piece(far.url, i.header_offset, 30).read()[26:30])
        keep(path, piece(far.url, i.header_offset + 30 + a + b, i.compress_size), i.compress_size)
    return path


def packed(path):
    """read(n) for a packed member"""
    f, z, held, at = open(path, "rb"), zlib.decompressobj(-15), b"", 0

    def read(n):
        nonlocal held, at
        while len(held) - at < n:
            d = f.read(1 << 22)
            if not d:
                break
            held, at = held[at:] + z.decompress(d), 0
        out = held[at:at + n]
        at += len(out)
        return out
    return read


def records(shp, dbf, box, words="utf-8"):
    """(fields, parts) of every record that touches the box, both files read side by side."""
    head = dbf(32)
    count, start, wide = struct.unpack("<IHH", head[4:12])
    raw, fields = dbf(start - 32), []
    for i in range(0, len(raw) - 31, 32):
        if raw[i] == 13:
            break
        fields.append((raw[i:i + 11].split(b"\0")[0].decode(), raw[i + 16]))
    shp(100)
    seen = 0
    while len(h := shp(8)) == 8:
        s, row = shp(struct.unpack(">I", h[4:])[0] * 2), dbf(wide)
        seen += 1
        if struct.unpack("<i", s[:4])[0] == 0:
            continue
        w, so, e, n = struct.unpack("<4d", s[4:36])
        if w > box[2] or e < box[0] or so > box[3] or n < box[1]:
            continue
        p, at = {}, 1
        for name, size in fields:
            p[name] = row[at:at + size].decode(words).strip(" \0")
            at += size
        parts, points = struct.unpack("<2i", s[36:44])
        at = 44 + 4 * parts
        starts, xy = [*struct.unpack(f"<{parts}i", s[44:at]), points], struct.unpack(f"<{2 * points}d", s[at:at + 16 * points])
        yield p, [[(xy[2 * i], xy[2 * i + 1]) for i in range(a, b)] for a, b in zip(starts, starts[1:])]
    if seen != count:
        raise SystemExit(f"{seen} shapes, but {count} records")


def in_zip(name, which, box, words="utf-8"):
    with zipfile.ZipFile(whole(name)) as z:
        end = next(n for n in z.namelist() if re.search(which + r"\.shp$", n))
        with z.open(end) as a, z.open(end[:-3] + "dbf") as b:
            yield from records(a.read, b.read, box, words)


def tlm(what, box):
    return records(packed(member(what + ".shp")), packed(member(what + ".dbf")), box)


def said(name):
    """"Rotten | Le Rhône | Rodan | Rodano": one name in several languages. The label font has no œ."""
    return " / ".join(x.strip() for x in (name or "").replace("œ", "oe").replace("Œ", "Oe").split("|") if x.strip() not in ("", "k_W", "ub"))


TOWN = {"2'000 bis 9'999", "10'000 bis 49'999", "50'000 bis 100'000", "> 100'000"}


def local(name):
    """Only the first, the local one: four names of one lake would fill the map. Search has them all."""
    return said(name).split(" / ")[0]


def towns(square):
    """The built-up places of 2,000 people or more in a box of degrees, in degrees (tools/build_routes.py)."""
    from pyproj import Transformer
    from shapely import ops
    from shapely.geometry import Polygon, box
    there, back = Transformer.from_crs(4326, 2056, always_xy=True), Transformer.from_crs(2056, 4326, always_xy=True)
    frame = ops.transform(there.transform, box(*square).segmentize(0.02)).bounds
    return [ops.transform(back.transform, Polygon(r)) for p, parts in tlm("SIEDLUNGSNAME", frame) if p["EINWOHNERK"] in TOWN for r in parts if len(r) > 3]


def main():
    from pyproj import Transformer
    from shapely import make_valid, ops, set_precision
    from shapely.geometry import LineString, MultiLineString, Point, Polygon, box, mapping
    from shapely.strtree import STRtree

    os.makedirs(HOME, exist_ok=True)
    there, back = Transformer.from_crs(4326, 2056, always_xy=True), Transformer.from_crs(2056, 4326, always_xy=True)
    square = ops.transform(there.transform, box(*areas.BOX).segmentize(0.02))      # its edges are slightly bent in Swiss metres
    frame = square.bounds

    def deg(g):
        return set_precision(ops.transform(back.transform, g), 1e-6)

    def short(c):                      # to 6 decimals, about 4 inches
        return round(c, 6) if isinstance(c, float) else [short(x) for x in c]

    def write(name, feats):
        with open(os.path.join(areas.DATA, name + ".geojson"), "w") as f:
            json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": p, "geometry": {"type": g.geom_type, "coordinates": short(mapping(g)["coordinates"])}} for p, g in feats]}, f,
                      separators=(",", ":"), ensure_ascii=False)
        print(f"{name}: {len(feats)}", flush=True)

    def joined(groups):
        """Lines with the same words, joined end to end where just two of them meet, and cut at the edge of the square."""
        out = []
        for key, some in groups.items():
            g = ops.linemerge(MultiLineString(some)) if len(some) > 1 else some[0]
            g = g.intersection(square)
            for one in getattr(g, "geoms", [g]):
                if one.geom_type == "LineString" and one.length > 1:
                    out.append(({k: v for k, v in key if v}, deg(one)))
        return [(p, g) for p, g in out if not g.is_empty and g.geom_type == "LineString"]

    def ground(parts):
        """Outer rings run clockwise in a shapefile, holes the other way."""
        outer, holes = [], []
        for r in parts:
            if len(r) > 3:
                (holes if Polygon(r).exterior.is_ccw else outer).append(Polygon(r))
        g = ops.unary_union([make_valid(x) for x in outer])
        return g.difference(ops.unary_union([make_valid(x) for x in holes])) if holes else g

    def flat(g):
        return [x for x in getattr(g, "geoms", [g]) if x.geom_type == "Polygon" and not x.is_empty]

    # ---- trails and roads: one record is one or the other, never both
    # Inside places of 2,000 people or more, small streets and paths without signs are left to the base map, as in the US towns (areas.TOWNS)
    towns = STRtree([ground(parts) for p, parts in tlm("SIEDLUNGSNAME", frame) if p["EINWOHNERK"] in TOWN])
    trails, roads = defaultdict(list), defaultdict(list)
    for p, parts in tlm("STRASSE", frame):
        kind, sign, limit = p["OBJEKTART"], SIGNED.get(p["WANDERWEGE"], ""), LIMIT.get(p["VERKEHRSBE"], "")
        if p["WANDERWEGE"] and not sign or p["VERKEHRSBE"] not in LIMIT and p["VERKEHRSBE"] not in ("Keine", "k_W", ""):
            raise SystemExit(f"new words in swissTLM3D: {p['WANDERWEGE']!r}, {p['VERKEHRSBE']!r}")
        if kind in NEVER or kind in LINKS and not sign or p["EROEFFNUNG"][:4] > "2026":      # not built yet
            continue
        name = said(p["STRNAME"]) or said(p["NAME"])
        lines = [LineString(c) for c in parts if len(c) > 1]
        shut = p["VERKEHRSBE"] in ("Gesperrt", "Allgemeines Fahrverbot", "Panzerpiste", "Rennstrecke", "Teststrecke")
        if not sign and not shut and kind != "Klettersteig" and p["VERKEHRSBD"] not in MAIN:
            lines = [x for x in lines if not len(towns.query(x.interpolate(0.5, normalized=True), predicate="within"))]
            if not lines:
                continue
        if kind in PATHS or kind in LINKS:
            note = ". ".join(x for x in (limit, "Marked route: there may be no path on the ground" if kind == "Markierte Spur" else "") if x)
            use = "Via ferrata" if kind == "Klettersteig" else sign or "Path"
            trails[(("name", name), ("use", use), ("note", note), ("source", "swisstopo"))] += lines
        else:
            note = ". ".join(x for x in (limit, "In a tunnel" if p["KUNSTBAUTE"] == "Tunnel" else "") if x)
            roads[(("kind", "closed" if shut else "main" if p["VERKEHRSBD"] in MAIN else "other"), ("name", name), ("note", note), ("hike", sign),
                   ("source", "swisstopo"))] += lines
    if not trails or not roads:
        raise SystemExit("no trails or no roads: is this square in Switzerland?")
    climbs, osm = climbing(), []
    if climbs:
        cut = defaultdict(list)
        for key, some in trails.items():
            for line in some:
                for _, _, way in climbs:                          # swisstopo's path on the same ground: OpenStreetMap knows that it is a climb
                    if line.distance(way) < 15:
                        on = line.intersection(way.buffer(15, cap_style="flat"))
                        for piece in getattr(on, "geoms", [on]):
                            if piece.geom_type == "LineString" and piece.length > min(35, 0.6 * way.length) and \
                                    abs(way.project(Point(piece.coords[0])) - way.project(Point(piece.coords[-1]))) > 0.6 * piece.length:      # along it, not across
                                line = line.difference(piece.buffer(0.01))
                cut[key] += [x for x in getattr(line, "geoms", [line]) if x.geom_type == "LineString" and x.length > 1]
        trails = {k: v for k, v in cut.items() if v}
        for name, full, way in climbs:
            for x in getattr(way.intersection(square), "geoms", [way.intersection(square)]):
                if x.geom_type == "LineString" and x.length > 1:
                    osm.append(({**({"name": name} if name else {}), "use": "Via ferrata" if full else "Alpine hiking trail",
                                 **({} if full else {"note": "Fixed ladders on the way, by OpenStreetMap's record"}), "source": "OpenStreetMap, Switzerland"}, deg(x)))
        print(f"  climbs from OpenStreetMap: {len(osm)}")
    write("trails", joined(trails) + osm)
    write("roads_added", joined(roads))

    # ---- waters: named rivers, creeks and the old irrigation channels (Suonen, bisses), where they run above ground
    creeks = defaultdict(list)
    for p, parts in tlm("FLIESSGEWAESSER", frame):
        if said(p["NAME"]) and p["OBJEKTART"] in ("Fliessgewaesser", "Bisse Suone") and not p["VERLAUF"].startswith("Unterirdisch"):
            creeks[(("name", local(p["NAME"])),)] += [LineString(c) for c in parts if len(c) > 1]
    write("creeks", joined(creeks))
    shapes, named = [], []
    for p, parts in tlm("STEHENDES_GEWAESSER", frame):
        if p["OBJEKTART"] == "See":
            g = ground(parts)
            shapes.append(g)
            if said(p["NAME"]):
                named.append((g, local(p["NAME"])))
    tree, lakes = STRtree([g for g, _ in named]), []
    for g in flat(ops.unary_union(shapes)):                           # one lake comes in several pieces
        names = defaultdict(float)
        for i in tree.query(g):
            names[named[i][1]] += named[i][0].intersection(g).area
        name = max(names, key=names.get) if names and max(names.values()) > 1 else ""
        if name or g.area >= 1000:
            lakes += [({"name": name} if name else {}, deg(x)) for x in flat(g.intersection(square))]
    write("lakes", lakes)

    # ---- protected areas, and the ground outside Switzerland, which is never shaded: a tap there says that nothing is known
    land = []
    for p, parts in in_zip(RESERVES, "jagdbann", frame, "latin-1"):
        if p["Typ"] == "30":                                          # "Wildlife damage perimeter": ground around a reserve where damage by game is paid for, no reserve itself
            continue
        kind = {"10": "Federal wildlife reserve", "20": "Federal wildlife reserve, partly protected"}[p["Typ"]]
        land += [({"kind": kind, "name": said(p["Name"])}, deg(x)) for x in flat(ground(parts).intersection(square)) if x.area > 100]
    parks = defaultdict(list)                                         # a park comes in zones
    for p, parts in in_zip(PARKS, r"Revision_Park_\d+", frame, "latin-1"):
        parks[p["Kategor_en"], said(p["Name"].replace("d?E", "d'E")), p["Status_en"]].append(ground(parts))
    for (kind, name, status), some in parks.items():
        kind = kind if status == "Park" else f"{kind}, planned"
        land += [({"kind": kind, "name": name}, deg(x)) for x in flat(ops.unary_union(some).intersection(square)) if x.area > 100]
    home = ops.unary_union([ground(parts) for p, parts in in_zip(BORDER, "LANDESGEBIET", frame) if p["ICC"] in ("CH", "LI")])      # swissTLM3D covers both
    land += [({"kind": "No data", "name": "Outside Switzerland"}, deg(x)) for x in flat(square.difference(home)) if x.area > 100]
    write("land", land)
    write("wilderness", [])                                           # no Swiss counterpart

    # ---- names for Search
    places, seen, sites = [], set(), []
    with zipfile.ZipFile(whole(NAMES)) as z:
        for which in ("PKT", "PLY"):
            with z.open(f"swissNAMES3D_{which}.csv") as f:
                for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"), delimiter=";"):
                    hut = r.get("GEBAEUDENUTZUNG") in HUTS
                    kind = "Mountain hut or inn" if hut else PLACES.get(r["OBJEKTART"])
                    x, y = float(r["E"]), float(r["N"])
                    if not kind or not (frame[0] < x < frame[2] and frame[1] < y < frame[3]) or not square.contains(Point(x, y)):
                        continue
                    name = said(r["NAME"])
                    if name and (name, kind, round(x, -3), round(y, -3)) not in seen:            # a place is in both files, as a point and as an area
                        seen.add((name, kind, round(x, -3), round(y, -3)))
                        places.append(({"name": name, "kind": kind}, deg(Point(x, y))))
                        if hut:
                            what = "Shelter or bivouac, often without staff" if r["GEBAEUDENUTZUNG"] == "Schutzhuette" else "Mountain hut" if HUT.search(name) and not re.search("restaurant|alph[üu]tt", name, re.I) else INN
                            sites.append(({"name": name, "icon": "siteHut", "what": what, "src": "CH"}, places[-1][1]))
                        elif kind == "Lift station":
                            sites.append(({"name": name, "icon": "siteLift", "src": "CH"}, places[-1][1]))
    write("places", places)

    # ---- badges: huts and lift stations (above), campgrounds and public parking. And the lifts themselves, as lines.
    # Left out: lifts for goods or staff only, those out of service, conveyor belts, elevators.
    for what, kind, icon, plain in (("FREIZEITAREAL", "Campingplatzareal", "siteCamp", "Campground"), ("VERKEHRSAREAL", "Oeffentliches Parkplatzareal", "siteParking", "Public parking")):
        n = len(sites)
        for p, parts in tlm(what, frame):
            at = ground(parts).representative_point() if p["OBJEKTART"] == kind else None
            if at and square.contains(at):
                sites.append(({"name": said(p["NAME"]) or plain, "icon": icon, "src": "CH"}, deg(at)))
        print(f"  {plain}: {len(sites) - n}")
    write("sites", sites)
    lifts = []
    for p, parts in tlm("UEBRIGE_BAHN", frame):
        if p["OBJEKTART"] in LIFTS and p["BETRIEBSBA"] != "Wahr" and p["AUSSER_BET"] != "Wahr" and p["EROEFFNUNG"][:4] <= "2026":
            for c in parts:
                if len(c) < 2:
                    continue
                g = LineString(c).intersection(square)
                lifts += [({**({"name": said(p["NAME"])} if said(p["NAME"]) else {}), "type": LIFTS[p["OBJEKTART"]], "src": "CH"}, deg(x))
                          for x in getattr(g, "geoms", [g]) if x.geom_type == "LineString" and x.length > 1]
    write("ski_lifts", lifts)
    areas.fetched("roads")
    areas.fetched("trails")


def climbing():
    """Paths that OpenStreetMap records as a via ferrata or as fixed ladders: (name, a climb?, line in Swiss metres). build_routes.climbs() decides, for the trip planner too."""
    import build_routes
    import pyproj
    from shapely.geometry import LineString
    got, there = build_routes.fetch(), pyproj.Transformer.from_crs(4326, 2056, always_xy=True)
    out = []
    for w in got["ways"].values():
        kind, t = build_routes.climbs(w["tags"]), w["tags"]
        pts = [there.transform(*got["nodes"][str(n)][:2]) for n in w["nodes"] if str(n) in got["nodes"]] if kind else []
        if len(pts) > 1:
            out.append((t.get("name", ""), kind == 1, LineString(pts)))
    return out


VILLAGE = TOWN | {"1'000 bis 1'999", "100 bis 999", "50 bis 99"}


def villages():
    """data/switzerland_towns.json: places of 50 people and more. Only they go into the lists of the whole map (build_names.py): with every
    farm and city quarter (58,000) each visitor's search would load 3 MB more. A square's own list has them all."""
    import pyproj
    back, got = pyproj.Transformer.from_crs(2056, 4326, always_xy=True), {}
    with zipfile.ZipFile(whole(NAMES)) as z:
        for which in ("PKT", "PLY"):
            with z.open(f"swissNAMES3D_{which}.csv") as f:
                for r in csv.DictReader(io.TextIOWrapper(f, "utf-8-sig"), delimiter=";"):
                    if r["OBJEKTART"] == "Ort" and r["EINWOHNERKATEGORIE"] in VILLAGE and said(r["NAME"]):
                        got.setdefault(said(r["NAME"]), set()).add(tuple(round(v, 4) for v in back.transform(float(r["E"]), float(r["N"]))))
    with open(os.path.join(areas.ROOT, "data", "switzerland_towns.json"), "w") as f:
        json.dump({k: sorted(v) for k, v in sorted(got.items())}, f, ensure_ascii=False, separators=(",", ":"))
    print(len(got), "towns and villages")


if __name__ == "__main__":
    if "--towns" in sys.argv:
        villages()
        raise SystemExit
    if not areas.SWITZERLAND:
        raise SystemExit("AREA is not a square in Switzerland")
    main()
