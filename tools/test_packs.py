"""Run with the build_cell Python environment. All writes go to a temporary copy."""
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

import h3

import areas
import build_sizes
from build_cell import CARRIER, STATES

ROOT = Path(__file__).resolve().parents[1]


def fcc(root):
    """One covered hexagon in Granite, with empty tables for the other inputs."""
    folder = root / "private/fcc"
    folder.mkdir(parents=True)
    cell = h3.latlng_to_cell(44.8, -118.4, 8)
    for state in STATES:
        for provider in CARRIER:
            path = folder / "test.gpkg"
            db = sqlite3.connect(path)
            db.execute("create table gpkg_contents (table_name)")
            db.execute("insert into gpkg_contents values ('coverage')")
            db.execute("create table coverage (h3_res9_id, technology, providerid, environmnt)")
            if state == "41" and provider == "131425":
                db.executemany("insert into coverage values (?, 400, ?, 0)",
                               [(child, provider) for child in h3.cell_to_children(cell, 9)])
            db.commit()
            db.close()
            with zipfile.ZipFile(folder / f"bdc_{state}_{provider}_4GLTE_test.zip", "w") as z:
                z.write(path, path.name)
            path.unlink()


def repository(root):
    """The build reads the neighbors' land records from git, and stops when git fails. So the scratch copy is a repository of its own, with those records on disk
    and nothing committed: git then answers for the other neighbors that it has no such file."""
    def git(at, *words):
        return subprocess.run(["git", "-C", str(at), *words], check=True, capture_output=True).stdout
    for k in [k for k in os.environ if k.startswith("GIT_")]:      # a git hook sets GIT_DIR, and "init" and "commit" would then reach the real project
        del os.environ[k]
    w, s, e, n = areas.AREAS["moab"]["box"]
    for i, a in areas.AREAS.items():
        x, y, u, v = a["box"]
        path = f"data/{i}/land.geojson"
        if i in ("moab", "granite") or x > e or u < w or y > n or v < s or not (ROOT / path).is_file() and not git(ROOT, "ls-tree", "--name-only", "HEAD", "--", path).strip():
            continue
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes((ROOT / path).read_bytes() if (ROOT / path).is_file() else git(ROOT, "show", "HEAD:" + path))
    git(root, "init", "-q")
    git(root, "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "--no-verify", "-m", "scratch copy")


def test(root):
    def run(tool, *args, fail=False):
        result = subprocess.run([sys.executable, f"tools/{tool}.py", *args], cwd=root,
                                env=dict(os.environ, AREA="moab"), capture_output=True, text=True)
        if bool(result.returncode) != fail:
            raise AssertionError(result.stdout + result.stderr)
        if fail:
            assert "FAIL" in result.stderr, result.stderr

    def granite():
        rows = json.loads((root / "layers/areas.json").read_bytes())
        assert all(not n.endswith(".pack") for row in rows for n in row["files"])
        return next(row for row in rows if row["id"] == "granite")

    shutil.copytree(ROOT / "tools", root / "tools", ignore=shutil.ignore_patterns("__pycache__"))
    (root / "data").mkdir(exist_ok=True)
    shutil.copy(ROOT / "data/blm_disagree.geojson", root / "data")      # build_layers.py reads it for every area
    for name in ("granite", "moab"):
        shutil.copytree(ROOT / "layers" / name, root / "layers" / name)
    # Only the areas whose files are here.
    rows = json.loads((ROOT / "layers/areas.json").read_bytes())
    (root / "layers/areas.json").write_text(json.dumps([a for a in rows if a["id"] in ("granite", "moab")]))
    for path in (ROOT / "layers").glob("*.json"):              # every list that build_sizes.py counts, whatever is added to them
        if path.name not in ("areas.json", "area-cells.json"):
            shutil.copy(path, root / "layers")
    for name in (*build_sizes.PAGES, "favicon.svg", "manifest.webmanifest"):
        shutil.copy(ROOT / name, root)
    for name in ("js", "css", "icons", "assets", "vendor", "ski/app"):
        shutil.copytree(ROOT / name, root / name)
    sources = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/moab"
    if sources.is_dir():
        shutil.copytree(sources, root / "data/moab")
    else:
        (root / "data/moab").mkdir(parents=True)
        shutil.copy(root / "layers/moab/creeks.json", root / "data/moab/creeks.geojson")
        for name in ("places", "land"):                         # land: tools/ebikes.py reads it
            (root / f"data/moab/{name}.geojson").write_text('{"features":[]}')
    for path in (*(ROOT / "data").glob("*.json"), *(ROOT / "data").glob("ebikes_*.geojson")):      # the lists kept by hand: well-known trails, old names, BLM's e-bike list
        shutil.copy(path, root / "data")
    repository(root)
    fcc(root)
    before = granite()["packHashes"]
    folder = root / "layers/granite"
    source = folder / "cell.json"
    sidecar = folder / "cell.pack.json"
    original = source.read_bytes()
    source.write_bytes(original + b" ")
    run("pack_layers", "--check", fail=True)
    source.write_bytes(original)
    data = sidecar.read_bytes()
    sidecar.unlink()
    run("pack_layers", "--check", fail=True)
    sidecar.write_bytes(data[:-1])
    run("pack_layers", "--check", fail=True)
    sidecar.write_bytes(data)
    orphan = folder / "extra.pack.json"
    orphan.write_bytes(data)
    run("pack_layers", "--check", fail=True)
    orphan.unlink()
    run("build_layers")
    assert (root / "layers/moab/places.json").is_file()
    assert granite()["packHashes"] == before
    assert set(granite()["packed"]) == set(before)
    assert json.loads((root / "layers/moab/creeks.json").read_bytes())["features"]
    run("pack_layers", "--check")
    run("build_cell", "granite")
    assert source.read_bytes() != original and not sidecar.exists()
    assert "cell" not in granite()["packed"]
    assert granite()["packHashes"] == {k: v for k, v in before.items() if k != "cell"}
    run("pack_layers", "--check")
    run("build_sizes", "--check")
    print("PASS Moab rebuild, Granite cell rebuild, sizes and four negative checks")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
