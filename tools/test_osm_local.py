"""A missing OpenStreetMap state file must stop the build (osm_local.state_files): python3 tools/test_osm_local.py
On 28 Dec 2026 California's file was away for a while, and a square on its border was built without California's routes, water and toilets, and nothing said so."""
import os
import tempfile

import areas
import osm_local

with tempfile.TemporaryDirectory() as home:
    osm_local.HOME, areas.AREA, areas.STATES = home, "lakemohave", ("AZ", "NV", "CA")

    def put(state, name="-latest.osm.pbf", text="x"):
        os.makedirs(os.path.join(home, "pbf", state), exist_ok=True)
        with open(os.path.join(home, "pbf", state, state + name), "w") as f:
            f.write(text)

    def stopped():
        try:
            osm_local.routes((-115, 35.2, -114.2, 35.8))
        except SystemExit as e:
            return str(e)
        except Exception:                      # osmium cannot read these: every state was found
            return ""
        return ""

    assert "arizona, nevada, california" in stopped()
    put("arizona"), put("nevada")
    assert "file for california in" in stopped(), stopped()
    put("california", "-latest.osm.pbf.part")
    assert "california" in stopped(), "a half download is no file"
    put("california", text="")
    assert "california" in stopped(), "an empty file is no file"
    put("california"), put("utah")
    assert [os.path.basename(p)[:-15] for p in osm_local.state_files()] == ["arizona", "nevada", "california"]
    assert not stopped()
print("PASS: a state without its file stops the build")
