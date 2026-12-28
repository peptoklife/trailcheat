#!/usr/bin/env python3
"""Fetch the small things riders, hikers and hunters ask for that no agency layer holds, from OpenStreetMap:
fuel, hospitals and clinics, ranger stations, fire lookouts, hot springs (-> sites_osm.geojson, drawn as site badges),
and gates and cattle guards (-> gates.geojson). Springs come from USGS: fetch_springs.py.

    AREA=<id> python3 tools/fetch_osm_extra.py     then build_layers.py

OpenStreetMap is made by volunteers: every popup says so, and a missing gate does not mean an open road."""
import json
import os
import re
import time
import urllib.parse
import urllib.request

import areas
import fetch_roads
import medical
import roads

NOTE = "From OpenStreetMap volunteers, not an agency record: it may be out of date. Check before you rely on it."
KINDS = (   # tag test, icon, what to call one with no name
    ('["amenity"="fuel"]', "siteFuel", "Fuel"),
    ('["amenity"~"^(hospital|clinic)$"]', "siteMedical", "Hospital or clinic"),
    ('["amenity"="ranger_station"]', "siteRanger", "Ranger station"),
    ('["man_made"="tower"]["tower:type"="observation"]', "siteLookout", "Lookout tower"),
    ('["natural"="hot_spring"]', "siteHotSpring", "Hot spring"),
)


# The main public server is often full; the second is a public copy, current to the hour when checked on 25 Dec 2026.
HOSTS = ("https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter")


def ask(body):
    w, s, e, n = areas.BOX
    q = f"[out:json][timeout:180][bbox:{s},{w},{n},{e}];{body}"
    import osm_local
    if osm_local.ready():
        return osm_local.answer(q)
    for n in range(8):                       # a busy public server: wait and ask again
        try:
            host = HOSTS[n % len(HOSTS)]
            req = urllib.request.Request(host, urllib.parse.urlencode({"data": q}).encode(),
                                         {"User-Agent": "backroad-country-maps/1.0"})
            with fetch_roads.one_at_a_time(), urllib.request.urlopen(req, timeout=200) as r:
                d = json.load(r)
            if "error" in d.get("remark", ""):
                raise RuntimeError(d["remark"])
            return d["elements"]
        except Exception as e:
            err = e
            time.sleep(10 + 10 * n)
    raise SystemExit(f"OpenStreetMap did not answer: {err}")


def spot(el):
    c = el.get("center") or el
    if "lon" not in c:
        return None
    return [round(c["lon"], 6), round(c["lat"], 6)]


def save(name, feats):
    path = os.path.join(areas.DATA, name + ".geojson")
    if feats:
        with open(path, "w") as fh:
            json.dump({"type": "FeatureCollection", "features": feats}, fh)
    elif os.path.exists(path):
        os.remove(path)
    print(f"{name}: {len(feats)}")


def main():
    sites, seen = [], set()
    for test, icon, plain in KINDS:
        for el in ask(f"(node{test};way{test};);out center;"):
            t = el.get("tags", {})
            if t.get("access") in ("private", "no") or t.get("disused") == "yes" or t.get("abandoned") == "yes":
                continue
            if icon == "siteMedical" and re.search(r"\bcabins?\b|health lodge|\bcamp\b.*infirmary", t.get("name") or "", re.I):
                continue                                  # the sick room of a children's camp, not a clinic
            if icon == "siteLookout" and "ookout" not in (t.get("name") or ""):
                continue                                  # only towers named as lookouts: other towers are radio masts
            if icon == "siteMedical" and re.search(r"\bDr\.? ", t.get("name") or ""):
                continue                                  # one doctor's own practice: a person's name, and no place for an emergency
            if roads.lived_in(t.get("name")):
                continue                                  # a mobile home park, or care brought to homes
            if roads.care(t.get("name"), icon) or roads.home(t.get("name"), icon) or t.get("building") in ("house", "residential", "detached"):
                continue                                  # where a ranger or the staff live: a home is never marked
            more = medical.tagged(t) if icon == "siteMedical" else {}
            if more is None:
                continue                                  # a spa, a dentist, a vet: no red cross (medical.py)
            p = spot(el)
            if not p:
                continue
            key = (icon, round(p[0], 3), round(p[1], 3))
            if key in seen:
                continue
            seen.add(key)
            if (t.get("name") or "").strip().lower() in ("home", "the home"):
                t = {**t, "name": ""}                     # a fuel station called "Home" must not read like somebody's house
            sites.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": p},
                          "properties": {"name": (roads.without_address(t.get("name")) if areas.ONTARIO else t.get("name")) or plain, "icon": icon, "note": NOTE, **more}})
    save("sites_osm", sites)
    gates = []
    for el in ask('node["barrier"~"^(gate|lift_gate|swing_gate|cattle_grid)$"];out;'):
        t = el.get("tags", {})
        kind = "Cattle guard" if t.get("barrier") == "cattle_grid" else "Gate"
        locked = {"yes": "Locked when mapped", "no": "Not locked when mapped"}.get(t.get("locked"), "")
        access = {"private": "Marked private", "no": "Marked no access", "permissive": "Open by the owner's leave",
                  "yes": "Marked open to the public"}.get(t.get("access"), "")
        if not spot(el):
            continue
        gates.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": spot(el)},
                      "properties": {"kind": kind, **({"name": t["name"]} if t.get("name") else {}),
                                     **({"state": ". ".join(x for x in (access, locked) if x)} if access or locked else {})}})
    if areas.ONTARIO or areas.IDAHO or areas.NEVADA or areas.MONTANA or areas.WASHINGTON or areas.UTAH or areas.WYOMING or areas.CALIFORNIA or areas.COLORADO or areas.ARIZONA or areas.NEW_MEXICO or areas.SOUTH_DAKOTA or areas.NEW_HAMPSHIRE or areas.VERMONT or areas.EAST:         # city gates, like city driveways, are left to the base map
        gates = [g for g in gates if not areas.in_metro(g["geometry"]["coordinates"])]
    save("gates", gates)


if __name__ == "__main__":
    main()
