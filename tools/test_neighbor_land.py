"""land_of() in trail_names.py: a neighbor's land file from the disk, from git, not there at all, and a git that fails (that must stop the build).

python3 tools/test_neighbor_land.py
"""
import json
import os
import subprocess
import tempfile

import areas
import trail_names

LAND = {"features": [{"properties": {"kind": "BLM land"}}]}


def stops(what):
    try:
        trail_names.land_of("two")
    except SystemExit as e:
        assert "git" in str(e), e
        return
    raise AssertionError(f"{what}: the build went on")


root, path = areas.ROOT, os.environ["PATH"]
with tempfile.TemporaryDirectory() as t:
    try:
        areas.ROOT = t
        for i in ("one", "two"):
            os.makedirs(f"{t}/data/{i}")
            with open(f"{t}/data/{i}/land.geojson", "w") as f:
                json.dump(LAND, f)
        run = lambda *w: subprocess.run(["git", "-C", t, "-c", "user.name=test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *w], check=True, capture_output=True)
        run("init", "-q")
        run("add", "data/two")
        run("commit", "-q", "-m", "test")
        os.remove(f"{t}/data/two/land.geojson")
        assert trail_names.land_of("one") == LAND["features"], "a file on disk that git does not know"
        assert trail_names.land_of("two") == LAND["features"], "a file that only git has"
        assert trail_names.land_of("three") == [], "a file that is nowhere"

        os.makedirs(f"{t}/bin")
        with open(f"{t}/bin/git", "w") as f:
            f.write("#!/bin/sh\necho 'You have not agreed to the license' >&2\nexit 69\n")
        os.chmod(f"{t}/bin/git", 0o755)
        os.environ["PATH"] = f"{t}/bin:{path}"
        stops("git gives an error")
        assert trail_names.land_of("one") == LAND["features"], "a file on disk needs no git"
        os.environ["PATH"] = f"{t}/nothing"
        stops("no git at all")
        os.environ["PATH"] = path
        os.rename(f"{t}/.git", f"{t}/gone")
        stops("not a repository")
    finally:
        areas.ROOT, os.environ["PATH"] = root, path
print("land of the neighbors: OK")
