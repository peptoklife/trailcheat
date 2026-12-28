"""Closed seasons that no trail record holds, from the agency's own page: build_layers.py writes them on the motor trails they name, as a note that
js/ride.js and js/plan-worker.js read ("State record: closed November 1 - March 31"). Only rules read at the source, with the address and the day.
    {area: [(whole name of the trail, note)]}"""
import re

TRAILS = {
    # Open to ORVs April 1 to October 31: michigan.gov/dnr/things-to-do/orv-riding/silver-lake, read 27 Dec 2026
    "silverlake": [("Silver Lake ORV Area", "State record: closed November 1 - March 31")],
}


def put(feats, area):
    for name, note in TRAILS.get(area, ()):
        hit = [f["properties"] for f in feats if f["properties"].get("motor") and re.fullmatch(name, f["properties"].get("name") or "")]
        if not hit:
            raise SystemExit(f"{area}: no motor trail named {name}, but tools/seasons.py has a season for it")
        for p in hit:
            if note not in (p.get("note") or ""):
                p["note"] = (p["note"] + ". " if p.get("note") else "") + note
    return feats
