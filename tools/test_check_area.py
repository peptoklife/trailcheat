#!/usr/bin/env python3
"""python3 tools/test_check_area.py: does check_area.py notice a rebuilt area that lost the Forest Service's vehicle details? No network."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import check_area


def routes(n, **details):
    return [{"type": "Feature", "properties": {"id": str(i), **{k: "x" for k, m in details.items() if i < m}}, "geometry": None} for i in range(n)]


def main():
    bad = 0
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        layer = root / "layers" / "one" / "mvum_roads.json"
        layer.parent.mkdir(parents=True)

        def write(fs):
            layer.write_text(json.dumps({"type": "FeatureCollection", "features": fs}))

        def git(*w):
            subprocess.run(["git", "-C", t, "-c", "user.name=t", "-c", "user.email=t@example.com", *w], check=True, capture_output=True)
        write(routes(40, jeep=30, wide=2))
        row = {"id": "one", "files": ["layers/one/mvum_roads.json"]}
        (root / "layers" / "areas.json").write_text(json.dumps([row]))
        git("init", "-q")
        git("add", "-A")
        git("commit", "-qm", "live")
        live = check_area.live_index(root, "HEAD")
        for name, fs, want in (("nothing changed", routes(40, jeep=30, wide=2), 0), ("cut anew, details kept", routes(44, jeep=32, wide=2), 0), ("a few fewer", routes(38, jeep=28, wide=2), 0),
                               ("two of ten gone", routes(40, jeep=24, wide=2), 1), ("one of two gone", routes(40, jeep=30, wide=1), 1),
                               ("one kind gone", routes(40, jeep=30), 1), ("many fewer", routes(40, jeep=20, wide=2), 1), ("all gone", routes(40), 2)):
            write(fs)
            r = check_area.Report()
            check_area.check_details(r, root, "HEAD", "one", live)
            got = sum(k[0] == "FAIL" for k in r.problems)
            bad += got != want
            print("ok  " if got == want else "BAD ", name)
        r = check_area.Report()
        check_area.check_details(r, root, "HEAD", "new", live)
        row["from"] = "layers/one/abc/"
        check_area.check_details(r, root, "HEAD", "one", {"one": row})
        good = [k[0] for k in r.problems] == ["LOOK"]
        bad += not good
        print("ok  " if good else "BAD ", "a new area says nothing; a version that is not here is said")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
