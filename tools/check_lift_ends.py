"""Does each lift end in a station? Every bottom and top must have a drawn station (tools/ski_cable.js) or a mapped building that is high and big enough (LOW and station() in tools/import_ski.py).

    python3 tools/check_lift_ends.py [slug ...] [--look]        (no slug: every ski map)

Fails when an end has neither. --look draws every end that stands in a mapped building on the page's own photo, lift in red and buildings in green:
look at each. Where the photo shows no building, put a point inside the outline in GONE in tools/ski_buildings.py and run that: the station is then drawn.
Moving carpets have no stations. A lift too short for any station fails too, unless buildings stand at its ends.
"""
import argparse
import concurrent.futures as cf
import json
import math
import os
from io import BytesIO

import import_ski as ski
import storage

OUT = os.path.expanduser("~/.cache/trailcheat/ski-lift-ends")
WHERE = ("bottom", "top")


def length(line):
    return sum(math.hypot((b[0] - a[0]) * 111320 * math.cos(math.radians(a[1])), (b[1] - a[1]) * 110950) for a, b in zip(line, line[1:]))


def one(slug):
    walls = ski.buildings(json.loads(storage.big(slug, "data/buildings.geojson"))["features"])
    with open(os.path.join(ski.ROOT, "ski", slug, "data", "lifts.geojson"), encoding="utf-8") as f:
        lifts = json.load(f)["features"]
    bad, inside, short, drawn = [], [], [], 0
    for l in lifts:
        p, line = l["properties"], l["geometry"]["coordinates"]
        if "arpet" in (p.get("type") or ""):
            continue
        full = ski.station(p)[0]                      # a shorter lift gets a smaller station, not under half size: too short for that one, none is drawn
        if length(line) < full * max(0.5, min(1, length(line) / (full * 3))) * 2.4:
            short.append((p["name"], p.get("type"), round(length(line))))
        for end in (0, 1):
            is_housed = bool(ski.housed(walls, line, end, p))
            if bool((p.get("housed") or [0, 0])[end]) != is_housed:
                bad.append(f"{p['name']} {WHERE[end]}: the page is out of step with its buildings (import_ski.py --towers)")
            if is_housed:
                inside.append((p["name"], WHERE[end], line, end))
            elif short and short[-1][0] == p["name"]:
                bad.append(f"{p['name']} {WHERE[end]}: the lift is too short for a drawn station, and no building stands there")
            else:
                drawn += 1
    return slug, walls, lifts, bad, inside, short, drawn


def picture(slug, walls, lifts, name, where, line, end):
    from PIL import Image, ImageDraw
    photo = next(p for p in (os.path.join(ski.ROOT, "ski", slug, "photo"), os.path.join(storage.STAGE, storage.far(slug) or "", "photo"), "") if not p or os.path.isdir(p))
    z = max(int(d) for d in os.listdir(photo) if d.isdigit()) if photo else 17
    n, half, size = 2 ** z, 80, 320
    def spot(x, y):
        return (x + 180) / 360 * n * 512, (1 - math.asinh(math.tan(math.radians(y))) / math.pi) / 2 * n * 512
    e = line[-1] if end else line[0]
    x0, y0 = (int(v) - half for v in spot(e[0], e[1]))
    im = Image.new("RGB", (2 * half, 2 * half), "#888")
    for x in range(x0 // 512, (x0 + 2 * half) // 512 + 1):
        for y in range(y0 // 512, (y0 + 2 * half) // 512 + 1):
            p = storage.big(slug, f"photo/{z}/{x}/{y}.webp")
            if p:
                im.paste(Image.open(BytesIO(p)).convert("RGB").resize((512, 512)), (x * 512 - x0, y * 512 - y0))
    im = im.resize((size, size), Image.LANCZOS)
    d, k = ImageDraw.Draw(im), size / 2 / half
    put = lambda c: [((spot(*q[:2])[0] - x0) * k, (spot(*q[:2])[1] - y0) * k) for q in c]
    for one in walls:
        for ring in one["rings"]:
            if abs(ring[0][0] - e[0]) < .002 and abs(ring[0][1] - e[1]) < .002:
                d.line(put(ring), fill="#00e05a", width=1)
    for l in lifts:
        d.line(put(l["geometry"]["coordinates"]), fill="#ff2020", width=1)
    d.ellipse([size / 2 - 3, size / 2 - 3, size / 2 + 3, size / 2 + 3], outline="#ffff00")
    d.text((4, 3), f"{slug}\n{name[:34]} {where}", fill="#000", stroke_width=2, stroke_fill="#fff")
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slugs", nargs="*")
    ap.add_argument("--look", action="store_true")
    a = ap.parse_args()
    with cf.ThreadPoolExecutor(6) as pool:
        got = list(pool.map(one, a.slugs or ski.published()))
    fails = 0
    for slug, walls, lifts, bad, inside, short, drawn in got:
        fails += len(bad)
        print(f"{slug}: {drawn} ends with a drawn station, {len(inside)} in a mapped building" + (f"; too short for a full station: {', '.join(f'{n} ({t}, {m} m)' for n, t, m in short)}" if short else ""))
        for b in bad:
            print("  FAIL", b)
    if a.look:
        from PIL import Image
        jobs = [(s, w, l, *i) for s, w, l, _, inside, _, _ in got for i in inside]
        with cf.ThreadPoolExecutor(8) as pool:
            shots = list(pool.map(lambda j: picture(*j), jobs))
        os.makedirs(OUT, exist_ok=True)
        for page in range(0, len(shots), 42):
            part = shots[page:page + 42]
            sheet = Image.new("RGB", (7 * 324, -(-len(part) // 7) * 324), "white")
            for i, im in enumerate(part):
                sheet.paste(im, (i % 7 * 324, i // 7 * 324))
            sheet.save(os.path.join(OUT, f"{page // 42}.png"))
            print(os.path.join(OUT, f"{page // 42}.png"))
    print(f"{fails} FAIL")
    raise SystemExit(1 if fails else 0)


if __name__ == "__main__":
    main()
