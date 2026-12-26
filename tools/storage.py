"""The storage for big files (a Cloudflare R2 bucket behind its own address): its address, and moving map areas to it.

    python3 tools/storage.py --at https://files.trailcheat.com/    say where the storage is: js/storage.js, vercel.json, ski workers
    python3 tools/storage.py --layers boise elko                   get these areas ready to move
    python3 tools/storage.py --check                               before publishing: is everything the site points at really there?

How files get there: import_ski.py --store and --layers put them in workshop/storage-files/ (never in the repository), then
tools/upload_files.py sends that folder. Each ski map and area sits under a version made from its contents, so a file never changes
under the same name and may be kept by browsers for a year. Old versions stay in the storage: older pages may still ask for them.

An area whose files moved has "from" in layers/areas.json. Building it again takes that away, and it comes from the site until it is
moved again. Its folder in layers/ stays on the owner's computer: the build tools read it. It may leave the repository
one publishing later, not at once, so that pages open at that moment keep working.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import os
import re
import subprocess
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STAGE = os.path.join(ROOT, "workshop", "storage-files")
SETTING = re.compile(r"(self\.STORAGE = ')([^']*)(';)")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def write(text, *p):
    with open(os.path.join(ROOT, *p), "w", encoding="utf-8") as f:
        f.write(text)


def address():
    return SETTING.search(read("js", "storage.js"))[2]


def files_in(folder):
    return sorted(os.path.relpath(os.path.join(d, n), folder).replace(os.sep, "/")
                  for d, _, names in os.walk(folder) for n in names if n != ".DS_Store")


def version(folder, names):
    h = hashlib.sha256()
    for n in names:
        with open(os.path.join(folder, n), "rb") as f:
            h.update(n.encode() + b"\0" + hashlib.sha256(f.read()).digest())
    return h.hexdigest()[:12]


def stage(folder, names, kind, name):
    """Copy files to the folder that gets uploaded. Gives back where they will be in the storage: <kind>/<name>/<version>/."""
    at = f"{kind}/{name}/{version(folder, names)}/"
    for n in names:
        to = os.path.join(STAGE, at, n)
        os.makedirs(os.path.dirname(to), exist_ok=True)
        # On a Mac disk a clone (-c) takes no room of its own
        if subprocess.run(["cp", "-c", os.path.join(folder, n), to], stderr=subprocess.DEVNULL).returncode:
            subprocess.run(["cp", os.path.join(folder, n), to], check=True)
    return at


def set_address(new):
    if not re.fullmatch(r"https://[a-z0-9.-]+/|http://(localhost|127\.0\.0\.1):\d+/", new):
        raise SystemExit("an address like https://files.trailcheat.com/ with the last slash")
    old = address()
    write(SETTING.sub(lambda m: m[1] + new + m[3], read("js", "storage.js")), "js", "storage.js")
    rules = read("vercel.json").replace(" " + old, "")
    for part in ("img-src", "connect-src"):
        rules, n = re.subn(part + r" 'self'", lambda m: f"{m[0]} {new}", rules)
        if n != 1:
            raise SystemExit(f"{part} not found once in vercel.json")
    json.loads(rules)
    write(rules, "vercel.json")
    import import_ski
    for d in import_ski.published():
        import_ski.renew(d)
    print(f"storage: {new}")


def move_layers(ids):
    index = json.loads(read("layers", "areas.json"))
    for i in ids:
        a = next((x for x in index if x["id"] == i), None)
        folder = os.path.join(ROOT, "layers", i)
        names = [n + ".json" for n in a["files"]] if a else []
        if not a or not all(os.path.exists(os.path.join(folder, n)) for n in names):
            raise SystemExit(f"{i}: not all of its files are in layers/{i}")
        a["from"] = stage(folder, names, "layers", i)
        print(f"{i}: {len(names)} files -> {a['from']}")
    write(json.dumps(index, separators=(",", ":")), "layers", "areas.json")
    print("next: tools/upload_files.py, then tools/storage.py --check, then publish layers/areas.json")


def stored():
    """Every file the site takes from the storage."""
    out = []
    ski = os.path.join(ROOT, "ski")
    for d in sorted(os.listdir(ski)):
        page = os.path.join(ski, d, "index.html")
        m = os.path.exists(page) and re.search(r'data-files="([^"]+)"', read(page))
        if m:
            out += [m[1] + f.split(f"/ski/{d}/", 1)[1] for f in json.loads(read("ski", d, "pack.json"))["files"]]
            if os.path.isdir(os.path.join(STAGE, m[1])):       # and the closest pictures, which are not saved on phones
                out += [m[1] + n for n in files_in(os.path.join(STAGE, m[1]))]
    for a in json.loads(read("layers", "areas.json")):
        if a.get("from"):
            out += [a["from"] + n + ".json" for n in a["files"]]
    return sorted(set(out))


def look(url):
    """What is wrong with one file as a browser would get it, or ''."""
    ask = urllib.request.Request(url, headers={"Origin": "https://trailcheat.com", "Accept-Encoding": "gzip", "User-Agent": "trailcheat-check"})
    try:
        with urllib.request.urlopen(ask, timeout=60) as r:
            body, h = r.read(), r.headers
    except (urllib.error.URLError, OSError) as e:
        return str(e)
    if h.get("Access-Control-Allow-Origin") not in ("*", "https://trailcheat.com"):
        return "no Access-Control-Allow-Origin: browsers will refuse it"
    if "immutable" not in (h.get("Cache-Control") or ""):
        return "no lasting Cache-Control"
    if url.endswith("json"):
        if h.get("Content-Encoding") != "gzip":
            return "not compressed"
        body = gzip.decompress(body)
    mine = os.path.join(STAGE, url[len(address()):])
    if os.path.exists(mine):
        with open(mine, "rb") as f:
            if f.read() != body:
                return "not the same as the file here"
    return ""


def check():
    at, rules = address(), read("vercel.json")
    for part in ("img-src", "connect-src"):
        if at not in re.search(part + r"([^;]*);", rules)[1].split():
            raise SystemExit(f"{part} in vercel.json does not allow {at}: run --at")
    names = stored()
    print(f"{len(names)} files expected at {at}")
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        for n, wrong in zip(names, pool.map(look, [at + n for n in names])):
            if wrong:
                bad += 1
                if bad <= 20:
                    print(f"  {n}: {wrong}")
    if bad:
        raise SystemExit(f"{bad} files are wrong: do not publish yet")
    print("all there, readable by the site, compressed where they should be")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--at")
    ap.add_argument("--layers", nargs="+", metavar="AREA")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if not (a.at or a.layers or a.check):
        ap.error("say what to do")
    if a.at:
        set_address(a.at)
    if a.layers:
        move_layers(a.layers)
    if a.check:
        check()
