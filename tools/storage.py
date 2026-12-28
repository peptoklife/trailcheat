"""The storage for big files (a Cloudflare R2 bucket behind its own address): its address, and moving map areas to it.

    python3 tools/storage.py --at https://files.trailcheat.com/    say where the storage is: js/storage.js, vercel.json, ski workers
    python3 tools/storage.py --layers boise elko                   get these areas ready to move
    python3 tools/storage.py --check                               before publishing: is everything the site points at really there?
    python3 tools/storage.py --stage-packs moab --source PATH       prepare new versions without changing the manifest
    python3 tools/storage.py --activate-packs                      verify every uploaded object, then switch the manifest

How files get there: import_ski.py --store and --layers put them in workshop/storage-files/ (never in the repository), then
tools/upload_files.py sends that folder. Each ski map and area sits under a version made from its contents, so a file never changes
under the same name and may be kept by browsers for a year. Old versions stay in the storage: older pages may still ask for them.

An area whose files moved has "from" in layers/areas.json. Building it again takes that away, and it comes from the site until it is
moved again. Its folder in layers/ stays on the owner's computer: the build tools read it (home() says which copy is the one served). It may leave the repository
one publishing later, not at once, so that pages open at that moment keep working.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import http.client
import json
import os
import re
import shutil
import socket
import ssl
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import check_built
import pack_layers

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


def home(area, root=ROOT):
    """The folder on this computer with an area's files as the site serves them, or None when they are not here. For the tools that
    read areas (names, sizes, page numbers): layers/<id> may hold an older copy than the storage, the Idaho areas in git do."""
    plain = os.path.join(root, "layers", area["id"])
    if not area.get("from"):
        return plain
    at = area["from"].split(".com/", 1)[-1]
    ready = os.path.join(root, "workshop", "storage-files", at)
    names = [n + ".json" for n in area["files"]]
    if all(os.path.exists(os.path.join(ready, n)) for n in names):
        return ready
    same = all(os.path.exists(os.path.join(plain, n)) for n in names) and at.rstrip("/").endswith("/" + version(plain, names))
    return plain if same else None


def far(slug):
    """Where the big files of a ski map are in the storage (ski/<slug>/<version>/), or '' when they are in the repository."""
    page = os.path.join(ROOT, "ski", slug, "index.html")
    m = os.path.exists(page) and re.search(r'data-files="([^"]+)"', read(page))
    return m[1] if m else ""


def big(slug, name):
    """One big file of a ski map, wherever it is: in ski/, waiting to be uploaded, or in the storage. None when the map has no such file."""
    path = os.path.join(STAGE, far(slug), name) if far(slug) else os.path.join(ROOT, "ski", slug, name)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    if not far(slug):
        return None
    try:
        with urllib.request.urlopen(urllib.request.Request(address() + far(slug) + name, headers={"User-Agent": "trailcheat-tools"}), timeout=60) as r:
            body = r.read()
            return gzip.decompress(body) if r.headers.get("Content-Encoding") == "gzip" else body
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def change(slug, name, text, html=None):
    """Change one big file of a stored ski map (html: the page, when it changes too). That makes a new version of all of them, which must be uploaded before the page is published."""
    old = os.path.join(STAGE, far(slug))
    if not os.path.isdir(old):
        raise SystemExit(f"the files of {slug} are not on this computer: bring the map in again with import_ski.py --store")
    with tempfile.TemporaryDirectory(dir=STAGE) as tmp:
        new = os.path.join(tmp, "files")
        if subprocess.run(["cp", "-cR", old.rstrip("/"), new], stderr=subprocess.DEVNULL).returncode:
            shutil.copytree(old, new, dirs_exist_ok=True)
        with open(os.path.join(new, name), "w", encoding="utf-8") as f:
            f.write(text)
        at = stage(new, files_in(new), "ski", slug)
    html, pack = html or read("ski", slug, "index.html"), json.loads(read("ski", slug, "pack.json"))
    pack["v"] = at.split("/")[2]
    pack["bytes"] = sum(os.path.getsize(os.path.join(STAGE, at, f.split(f"/ski/{slug}/", 1)[1])) for f in pack["files"])      # stops here when a file is missing, before anything is written
    write(html.replace(f'data-files="{far(slug)}"', f'data-files="{at}"'), "ski", slug, "index.html")
    write(json.dumps(pack, separators=(",", ":")), "ski", slug, "pack.json")
    print(f"{slug}: new version {at}, to be uploaded (tools/upload_files.py)")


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
    for d in import_ski.pages():
        import_ski.renew(d)
    print(f"storage: {new}")


def layer_names(area):
    names = [n + ".json" for n in area["files"]]
    names.extend(n + ".pack.json" for n in area.get("packed", []))
    if area.get("firstRoads"):
        names.append(pack_layers.FIRST)
    return names


def stage_packs(ids, source, pending):
    """Stage immutable versions, keeping the published manifest untouched."""
    raw = read("layers", "areas.json")
    index = {a["id"]: a for a in json.loads(raw)}
    changes = []
    for name in dict.fromkeys(ids):
        if name not in index:
            raise SystemExit(f"Unknown area {name}")
        area = index[name]
        folder = Path(source) / area["from"] if area.get("from") else Path(ROOT) / "layers" / name
        if not area.get("from") and check_built.main([name]):
            raise SystemExit(f"{name}: nothing staged")
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            for n in area["files"]:
                filename = n + ".json"
                shutil.copyfile(folder / filename, work / filename)
            pack_layers.update(area, folder=work)
            pack_layers.check_area(area, work)
            names = layer_names(area)
            area["from"] = stage(work, names, "layers", name)
            changes.append(area)
            print(f"{name}: {len(area.get('packed', []))} packs -> {area['from']}", flush=True)
    manifest = {"base": hashlib.sha256(raw.encode()).hexdigest(), "areas": changes}
    pack_layers.write(Path(pending), json.dumps(manifest, separators=(",", ":")).encode())


def activate_packs(pending):
    """Only update the manifest after every staged object is verified remotely."""
    manifest = json.loads(Path(pending).read_bytes())
    raw = read("layers", "areas.json")
    if hashlib.sha256(raw.encode()).hexdigest() != manifest["base"]:
        raise SystemExit("Manifest changed since staging. Stage again.")
    updated = {a["id"]: a for a in manifest["areas"]}
    for area in updated.values():
        folder = Path(STAGE) / area["from"]
        pack_layers.check_area(area, folder)
        names = layer_names(area)
        if area["from"] != f"layers/{area['id']}/{version(folder, names)}/":
            raise SystemExit("Staged version changed")
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            for name, problem in zip(names, pool.map(look, [address() + area["from"] + n for n in names])):
                if problem:
                    raise SystemExit(f"{area['id']}/{name}: {problem}")
    if read("layers", "areas.json") != raw:
        raise SystemExit("Manifest changed during verification")
    rows = [updated.get(a["id"], a) for a in json.loads(raw)]
    pack_layers.write(Path(ROOT) / "layers/areas.json", json.dumps(rows, separators=(",", ":"), ensure_ascii=False).encode())


def move_layers(ids):
    index = json.loads(read("layers", "areas.json"))
    for i in ids:
        a = next((x for x in index if x["id"] == i), None)
        folder = os.path.join(ROOT, "layers", i)
        if a and a.get("packed"):
            raise SystemExit(f"{i}: use --stage-packs, then --activate-packs after upload")
        names = layer_names(a) if a else []
        if not a or not all(os.path.exists(os.path.join(folder, n)) for n in names):
            raise SystemExit(f"{i}: not all of its files are in layers/{i}")
        pack_layers.check_area(a, Path(folder))
        if check_built.main([i]):                # an older copy must not take the place of the right one
            raise SystemExit(f"{i}: nothing stored, layers/areas.json is as it was")
        places = [Path(ROOT, "workshop", w) for w in ("storage-files", "storage-vehicle-classes")] + [Path.home() / ".cache/trailcheat/stored"]
        stored = next((str(p / a["from"]) for p in places if (p / a["from"]).is_dir()), None) if a.get("from") else None
        if a.get("from") and not stored:
            print(f"{i}: its stored version is not on this computer, so not compared with it")
        if lost := check_built.against_stored(a, stored):
            raise SystemExit(f"{i}: nothing stored, layers/{i}/ is an older copy than the storage's. " + ". ".join(lost))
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
            out += [a["from"] + n for n in layer_names(a)]
    return sorted(set(out))


# A time-out or a connection that broke off says nothing about the file, so it is asked for again. An answer never is, right or wrong
DROPPED = (TimeoutError, socket.timeout, ConnectionError, ssl.SSLEOFError, http.client.IncompleteRead)
AGAIN = 3


def answer(ask):
    """The body and the headers of an answer; asked again up to AGAIN times after a time-out or a dropped connection."""
    for n in range(AGAIN + 1):
        try:
            with urllib.request.urlopen(ask, timeout=60) as r:
                return r.read(), r.headers
        except (OSError, http.client.IncompleteRead) as e:
            if n == AGAIN or not isinstance(e, DROPPED) and not isinstance(getattr(e, "reason", None), DROPPED):
                raise
            time.sleep(2 * 2 ** n)


def look(url):
    """What is wrong with one file as a browser would get it, or ''."""
    ask = urllib.request.Request(url, headers={"Origin": "https://trailcheat.com", "Accept-Encoding": "gzip", "User-Agent": "trailcheat-check"})
    try:
        body, h = answer(ask)
    except (OSError, http.client.IncompleteRead) as e:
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
    ap.add_argument("--stage-packs", nargs="+", metavar="AREA")
    ap.add_argument("--activate-packs", action="store_true")
    ap.add_argument("--source", default=STAGE)
    ap.add_argument("--pending", default=os.path.join(ROOT, "workshop", "pending-packs.json"))
    a = ap.parse_args()
    if a.stage_packs:
        stage_packs(a.stage_packs, a.source, a.pending)
    if a.activate_packs:
        activate_packs(a.pending)
    if not (a.at or a.layers or a.check or a.stage_packs or a.activate_packs):
        ap.error("say what to do")
    if a.at:
        set_address(a.at)
    if a.layers:
        move_layers(a.layers)
    if a.check:
        check()
