"""python3 tools/test_check_built.py: does check_built.py find an older copy, and does storage.py refuse it?"""
import json
import os
import tempfile

import check_built
import mvum_classes
import storage


def lines(path, *rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": p, "geometry": None} for p in rows]}, f)


def text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


old = {"id": "603", "symbol": "2", "car": "01/01-12/31"}
new = {**old, "jeep": "05/16-03/14"}
with tempfile.TemporaryDirectory() as root:
    check_built.ROOT = storage.ROOT = root
    source, layer, kept = (os.path.join(root, p) for p in ("data/x/mvum_roads.geojson", "layers/x/mvum_roads.json", "stored/mvum_roads.json"))
    index = os.path.join(root, "layers", "areas.json")
    lines(source, old), lines(layer, old), lines(kept, old)
    assert check_built.problems("x") == ([], ["built before 28 Dec 2026: no list of the source files it was built from"])
    said, state = os.path.join(root, "layers", "x", "roads_added.json"), check_built.row        # the words of the West Mojave's court order: in California only
    with open(said, "w") as f:
        json.dump({"features": [{"properties": {"note": "BLM: Closed to off-highway riding; only designated county roads and highways are open"}}]}, f)
    for states, bad in ((["CA", "NV"], 0), (["NV"], 1), (["OR"], 1)):
        check_built.row = lambda area, states=states: {"id": "x", "states": states}
        assert len([w for w in check_built.problems("x")[0] if "outside California" in w]) == bad, states
    check_built.row = state
    os.remove(said)
    check_built.note("x", check_built.sums("x"))
    check_built.note("x", check_built.sums("x"), "routes")
    assert check_built.problems("x") == ([], [])

    was = check_built.sums("x")                                    # the source is mended, the layers are not: what happened on 27 Dec 2026
    lines(source, new)
    wrong, _ = check_built.problems("x")
    assert len(wrong) == 3 and "changed since its layers" in wrong[0] and "changed since its routes" in wrong[1] and "1 of 1 routes" in wrong[2], wrong
    with open(index, "w") as f:
        json.dump([{"id": "x", "files": ["mvum_roads"], "from": "layers/x/right/"}], f)
    before = text(index)
    storage.pack_layers.check_area = lambda *a: None
    try:
        storage.move_layers(["x"])
        raise SystemExit("an older copy was stored")
    except SystemExit as e:
        assert "nothing stored" in str(e), e
    assert text(index) == before

    row = {"id": "x", "files": ["mvum_roads"]}                     # mvum_classes.py mends the working copy too, when it is the stored one
    says = {"mvum_roads": text(layer).replace('"car"', '"jeep": "05/16-03/14", "car"')}
    mvum_classes.in_layers(row, os.path.dirname(kept), says, was, ["mvum_roads.geojson"])
    assert check_built.problems("x") == ([], []), check_built.problems("x")
    lines(layer, {**old, "name": "changed here"})                  # and leaves another one alone
    mvum_classes.in_layers(row, os.path.dirname(kept), says, was, ["mvum_roads.geojson"])
    assert "changed here" in text(layer) and check_built.problems("x")[0]

    lines(layer, {**old, "car": "", "state": "Road", "differ": "Idaho Parks lists less"})
    assert len(check_built.problems("x")[0]) == 0
    lines(source, old), lines(layer, old), lines(os.path.join(root, "stored/mvum_roads.json"), new)      # an older copy with its older source
    assert check_built.against_stored({"id": "x", "from": "y"}, os.path.dirname(kept)) and not check_built.against_stored({"id": "x"}, os.path.dirname(kept))
    lines(os.path.join(root, "data/x/trails.geojson"), {})
    assert "trails.geojson" in check_built.problems("x")[0][0]
    os.rename(os.path.join(root, "layers/x"), os.path.join(root, "gone"))         # no working copy: the stored version is looked at, or it is said
    assert check_built.problems("x") == ([], ["neither layers/x/ nor its stored version is on this computer: nothing compared"])
    lines(os.path.join(root, "workshop/storage-files/layers/x/right/mvum_roads.json"), new)
    assert any("1 of 1 routes" in w for w in check_built.problems("x")[0])
    lines(os.path.join(root, "workshop/storage-files/layers/x/right/mvum_roads.json"), old)
    assert not any("routes do not say" in w for w in check_built.problems("x")[0])
    os.rename(os.path.join(root, "gone"), os.path.join(root, "layers/x"))
    os.remove(source)
    assert any("not on this computer" in w for w in check_built.problems("x")[1])
print("check_built: right")
