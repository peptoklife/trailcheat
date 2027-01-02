"""Shared by the website layers and the PDF sheets, so both draw the same roads."""
import json
import math
import os

import areas
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Forest road numbers come from the Forest Service data; from OpenStreetMap only real street names.
STREET = re.compile(r"(Street|Avenue|Lane|Drive|Court|Way|Place|Loop)$")


# A trail whose own name says that it is no trail for the public: "(closed)", "Rob Brook Trail (Closed)", "Trail 1 (Proposed 2016)", "private", "Private Way".
# "Sawmill Road (private)", "Church Pond Loop Trail (Section Closed)", "Private Drive" too. Not "Private Hill Road", and not "(on Private Land)".
SHUT = re.compile(r"\((closed|abandoned|proposed|private)\b|\([^)]*\b(closed|abandoned|proposed)\b|^(closed|abandoned|proposed|temporarily closed)\b[\s()\d*.]*$|^abandoned\b(?! (rail\w*|beaver|mines?|mining|logging|tram\w*|town|homestead|quarry|canal)\b)|^closed *-"
                  r"|\bclosed( indefinitely| permanently| \d{4})?$|\b(decommissioned|discontinued|no trespass\w*|do not (use|enter)|keep off$)"
                  r"|^\W*private\b(?! (arch|idaho|hills?|lake|pond|reserve|ridges?|rows|stock|treaty|mccarron|fork|view|place|road to)\b)"      # "Private owned", "Private - X", "[private] X"
                  r"|\bprivate( (road|rd|drive|dr|driveway|way|lane|ln|trails?( \d+)?|open space))?$", re.I)
# "Slippery Brook Road (Closed in Winter)" and "(closed to ATVs)" are open to others or at other times: no reason to leave them out
PARTLY = re.compile(r"\bclosed (to (?!all\b|(the )?public|every)|(in |for |during )?(the )?(winter|season|mud|spring)|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d\d?[/-]))", re.I)
NO_NAME = re.compile(r"^(no name|unknown( trail( name)?| section)?|unnamed( trail)?|secondary|[■●♦ ]+)$", re.I)      # what a list writes where it has no name


def shut(name):
    name = (name or "").strip()
    return bool(SHUT.search(name)) and not (PARTLY.search(name) and not re.search(r"\bprivate\b|\babandoned\b", name, re.I))


# Where a ranger, a caretaker or the staff live. A home is never labelled (CLAUDE.md), whoever lists it. Not "Gila Cliff Dwellings" or "Conestoga Quarters RV Park".
HOME = re.compile(r"\bresidences?\b|\bstaff residen|(?<!cliff )\bdwellings?\b|\b(crew|ranger|staff|employee|living|officers?) quarters\b|\bquarters$|\bcaretaker('?s)?( (house|home|cabin|lodge|cottage))?$"
                  r"|\b(staff|employee|crew|seasonal) hous(e|ing)\b|\b(ranger|warden|caretaker|host|manager|superintendent|keeper)('?s)? (house|home|cabin|cottage)$"
                  r"|\bprivate (home|house|cabin)\b|\bmother.?s house\b|\bgroup home\b|\bshelter for\b|\bhalfway house$|['’]s (house|home|cabin)$"
                  r"|\bstaff tent|^(?!.*\bRV\b).*\b(mobile|manufactured) home\b", re.I)      # a mobile home park without places for campers is no campground


# Badges that go altogether (the owner's side decided it on 27 Dec 2026): care brought to people's homes, sober and group houses, and mobile home parks that do not say they take
# travellers. OpenStreetMap lists many of them as clinics or camps. "Mountain Home" is a town in Idaho. A hospital, a clinic, a park with "RV", "campground" or "travel" in its name stays.
LIVED_IN = re.compile(r"(?<!mountain )\bhome ?(health|care|hospice|infusion|dialysis)|\bin-home\b|\bhospice\b(?! du\b)|\b(davita|dialysis)\b.*\bat home$|\bsober (living|house|home)|\b(loyalty|arapahoe) house\b"
                      r"|\bprovidence (heritage|sunshine) house\b|\bmobile (homes?|estates|manor)\b|\bmanufactured homes?\b|\bapartments\b|\b\d ?bed \d ?bath", re.I)
TRAVELLERS = re.compile(r"\b(clinic|inpatient|hospital|trail|trailhead)\b|\br\.? ?v\b|\bcamp(ing|grounds?|sites?)?\b|\btravel\b|\bresort\b", re.I)
# Looked up one by one, 27 Dec 2026: a house, a trailer park whose record says no caravans and no tents, and Forest Service houses with no public use found
NO_BADGE = {"6th street house", "roadrunner trailer park", "tusayan ranger house", "saguache bunkhouse", "warm springs ranger cabin"}


def lived_in(name):
    """No badge and no row in Search: people live there, or are cared for at home, and nobody on a trip has business there."""
    n = (name or "").strip()
    return n.lower() in NO_BADGE or bool(LIVED_IN.search(n)) and not TRAVELLERS.search(n)


# Places for children, treatment or care, juvenile facilities, and women's, pregnancy, fertility and family planning clinics: no badge and no row in Search, in every state
# (27 Dec 2026, one rule for the whole map). Hospitals and ordinary clinics stay, a women's or children's hospital too: people need them in an emergency. Rehabilitation
# hospitals, physical therapy and counselling stay as well.
CARE = re.compile(r"\bbehaviou?ral\b|\bmental health\b|\bpsychiatr(y|ic)\b|\baddictions?\b|\bdetox\b|\b(treatment|crisis) (center|walk-in)|(?<!soldier )\brecovery\b|\beating disorders?\b|\bcrisis\b|\bjuvenile\b|\bdetention\b|\bjail\b|\bprison\b"
                  r"|\bchildren['’]?s (assessment )?center\b|\bchildren services\b|\bschool\b(?!house)|\bday[ -]?care\b|\bchild ?care\b|\bpre-?school\b|\bautism\b|\bcollege student health\b"
                  r"|\bconvalescent\b|\bnursing (home|center|facility)\b|\bnursing (&|and) rehab|\bskilled nursing\b|\bhospice\b(?! du\b)|\bmemory care\b|\bassisted living\b"
                  r"|\bwom[ae]n['’]?s?\b|\bob.?/?gyn\b|\bmidwi(fe|ves|fery)\b|\breproductive\b|\bplanned parenthood\b|\bfamily planning\b|\babortion|\bpregnan(cy|t)\b|\bfertility\b|\bbirth(ing)? center\b"
                  r"|^totally kids rehabilitation|^los prietos boys camp$", re.I)      # children live in the first; the second was a county's juvenile camp, closed since
ORDINARY = re.compile(r"\bsame.day care\b|\bmedical and behavioral\b|\bmedical, dental\b|\bpain treatment\b|\blice removal\b|\bemergency\b|\burgent care\b", re.I)


def care(name, icon):
    """Is this badge such a place? A campground or trailhead named after an old school is not, and a hospital with "women" or "children" in its name is not."""
    name = (name or "").strip()
    if name.lower() == "los prietos boys camp":
        return True
    if icon not in ("siteMedical", "siteInfo", "siteFuel") or ORDINARY.search(name):
        return False
    if re.search(r"\bho(sp|ps)ital\b", name, re.I):      # "Hopsital": so in OpenStreetMap
        name = re.sub(r"\bwom[ae]n['’]?s?\b", "", name, flags=re.I)
    return bool(CARE.search(name)) and not (icon == "siteInfo" and re.search(r"\bwom[ae]n", name, re.I) and not re.search(r"\b(health|clinic|care|center|prison|jail|detention|crisis|recovery)\b", name, re.I))


PLAIN_SITE = {"sitePicnic": "Picnic site", "siteCamp": "Campground", "siteTrailhead": "Trailhead", "siteRanger": "Ranger station"}


def site_name(name, icon):
    """The name of a badge as the map may show it: a plain word for a building where people live or lived ("Pelican Residence Building" is a "Picnic site"). The badge stays."""
    return PLAIN_SITE.get(icon, "Public site") if home(name, icon) else re.sub(r"(?<=Center) FREE$| \d+\$$", "", name or "").replace("Pharoah", "Pharaoh").replace("Chickadee" if areas.AREA in ("bigcypress", "everglades") else "\0", "Chickee").replace("Chikee", "Chickee").replace("Bear island campground", "Bear Island Campground").replace("Burns lake campground", "Burns Lake Campground").replace("Miccosuki ", "Miccosukee ").replace("Archeaological", "Archaeological") or name      # "Golden Pond Visitor Center FREE", "west fork 10$"


STREETS = r"(road|rd|street|str?|avenue|ave|lane|ln|drive|dr|court|ct|crescent|cres|boulevard|blvd|way|highway|hwy|route|terrace|circle|place|pl|trail|parkway|pkwy|side ?road|concession|con|line)"
ADDRESS = re.compile(rf"(^|[-,(/:]\s*)\d+[a-z]?(-\d+)?\s+(?!(st|nd|rd|th|km|m|mile|miles|foot|acre|ha|islands?)\b)([^\W\d][^,()/]*?)?\b{STREETS}\b\.?(\s+\d+)?([\s,]+.*)?$|\s@\s*\d+$", re.I)


def without_address(name):
    """The name of a public place without a street address: "Kennisis Lake Dam - 6723 Kennisis Lake Rd 7" is "Kennisis Lake Dam", and "11 Trent Drive Campbellford" is nothing.
    For a badge or a place, not for a road ("12 Mile Road") or a trail ("80 Beach Blvd Pathway")."""
    m = ADDRESS.search(name or "")
    return name if not m else name[:m.start()].rstrip(" -,(/:")


def home(name, icon=None):
    """Is this a place where people live? A plain place name is judged by all of HOME. A badge (it has an icon) is a public site: a camp, trailhead, lookout, ranger station,
    rental. It stays, whatever it is called ("Halfway House" is a backcountry camp near Hoodsport), unless its name is an exact address or says "residence"."""
    name = (name or "").strip()
    if re.search(r"\b(camp|campgrounds?|campsites?|trailhead|picnic area|day use( area)?)$", name, re.I):      # "Foster Residence Campground"
        return False
    if icon:
        return icon != "siteCabin" and bool(re.search(r"\bresidences?\b", name, re.I) or re.match(r"\d", name) and door(name))
    return bool(HOME.search(name))


# A road's name that leads to one door: "697 Carr Ave Driveway", "31595 Luring Pines Drive", "Donahue Driveway", "HIRZ RESIDENCE", "Barcellos Private Road". The line stays on
# the map, the name does not. Not "4000 Foot Road", "176 Avenue Road", "16001 Canebrake Road" (a road number) or "Residence Club Drive".
DOOR = re.compile(r"(?<!stock )(?<!sheep )(?<!cattle )(?<!snowslide )(?<!boardman )(?<!circular )(?<!stockmans )(?<!creek )(?<!fork )(?<!ridge )(?<!springs )(?<!spring )(?<!ashley )(?<!\(fremont\) )\bdriveway( entrance| for\b.*)?$|^driveway \d\d?$|^\d+\w? .+ (road|rd|street|st|avenue|ave|lane|ln|drive|dr|way) driveway\b|^driveway (to|for|no)\b|\bresidences?( (road|rd))?( \([^)]*\)|-[a-z])?$|\w.* private (road|rd|drive|dr|lane|ln|way)$"
                  r"|\w['’]s (house|home)$|^\d[\d/-]*\d\d (?!foot\b|mile\b|acre\b|(north|south|east|west|n|s|e|w) \d)(?!(avenue|street|st|th|rd|nd)\b)(?!(north|south)?(east|west)? ?(avenue|lane|court|circle|drive)$)(?!.*\btrail\b)[a-z].*\b(drive|dr|ave|avenue|lane|ln|court|ct|way|circle|cir|terrace|place|pl|access path)$", re.I)
# In the West a stock driveway is where herds were driven, and often a trail today: "Trout Creek Driveway 169", "Ashley Driveway" stay.


# A house number before the street's name, for a driveway in OpenStreetMap ("12 Elm Road"). Only where no road is called by a number: in the West it is ("25 Mesa Road").
HOUSE_NO = re.compile(r"^\d{1,4} (?!mile\b|level\b|nd\b)[a-z]+ (road|rd|street|st)$|^driveway \w.* \d+ \w+", re.I)
NO_NUMBERED = ("catskills", "bearmountain", "shawangunks", "capecod")


def door(name):
    n = (name or "").strip()
    return bool(DOOR.search(n)) or areas.AREA in NO_NUMBERED and bool(HOUSE_NO.search(n))


# Names the rules above would take out, and why they stay
ALLOW = {
    "trail to your mom's house": "a joke, and the name of a public bike trail at Idyllwild",
}


def private(name):
    """Does a road's or trail's own name say it is private, and nothing worse (closed, abandoned)? "Private owned", "Highlands Private", "Gold Creek Park Private Trails"."""
    n = (name or "").strip()
    return bool(re.search(r"\bprivate\b", n, re.I)) and shut(n) and not re.search(r"\b(closed|abandoned|proposed|decommissioned|discontinued)\b", n, re.I)


MARKS = re.compile(r"^[■●♦ ]+|[■●♦ ]+$")      # "■ Chert Road ■": the sign for how hard it is, drawn into the name. The map's font has no such letters
FLAT = re.compile(r"\b(apt|bldg)\b\.? ?#?\w*\d", re.I)      # a whole postal address as a path's name, down to the flat (near Miami, in OpenStreetMap)
AT_HOUSE = re.compile(r"\b(from|to|at|near|behind) \d{3,5} (?!foot\b|mile\b)\w.*\b(lane|ln|road|rd|street|st|drive|dr|avenue|ave|court|ct|way|place|circle|terrace|boulevard|blvd)\b|^((?!cliff)\S+ )?dwelling( (road|rd|spur|drive|loop))?$", re.I)      # "access from 3420 Toro Lane"; "Dwelling" is a ranger's house at Halsey


SLIPS = (("Snake Bight Tram Trail", "Snake Bight Trail"), ("Rowdy Bend Tram Trail", "Rowdy Bend Trail"), ("Fire Prairie East Trail", "Fire Prairie Trail"), ("Biu 4", "Bear Island Unit 4"), ("Maderia ", "Madeira "), ("Pouratis Pond", "Paurotis Pond"), ("Sincletary Circle", "Singletary Circle"), ("Cvra ", "Crow Valley "), ("Aubry Cutoff - Sfnht", "Aubry Cutoff, Santa Fe Trail"), ("Pugatoire", "Purgatoire"), ("Mahogony", "Mahogany"),
         ("Sal Hallow", "Sal Hollow"), ("CM Canyon Mouth", "Canyon Mouth"), ("River To River Trail (New 2025?)", "River To River Trail"), ("Linkange Trail", "Linkage Trail"), ("Pharoah Trail", "Pharaoh Trail"), ("Desoto Scout", "DeSoto Scout"), ("Raymer Hallow", "Raymer Hollow"), ("Campsitetrail", "Campsite Trail"), ("Her. Con ", "Heritage Connector "), ("Her Con ", "Heritage Connector "), ("B.S. ", "Brandon Spring "))
# The parks' own codes around a name, in USGS's list: "BTRL-First Creek Backcountry Surface Trail" (Mammoth Cave), "Pickett Loop FTH-PL" (Land Between the Lakes)
CODED = ((re.compile(r"^Z4 Need Name \d+$"), ""), (re.compile(r"^FR#(\d+)/Hiking Trail$"), r"Long Pine Key Fire Road \1"), (re.compile(r"^FR#6/Pinelands Trail$"), "Pinelands Trail"), (re.compile(r"^FLCG Eco Pond Trail.*$"), "Eco Pond Trail"),
         (re.compile(r"^NWST SV Tower Spur Trail$"), "Shark Valley Tower Spur Trail"), (re.compile(r"^(?:NWST|PILP|FLMR|FLCG|FLWL|FLBL) (?:RTE \d+ )?(?=[A-Z])"), ""), (re.compile(r"^((?:Leslie M\. Duncan Memorial|Panther) Trail) T\d00$"), r"\1"),      # Everglades, Big Cypress, the Panther refuge
         (re.compile(r"^[BOY]Q\w+\d{2,4}(-[A-Z])?$"), "Turkey Bay OHV trail"),      # fetch_mvum.coded()
         (re.compile(r" [BOY]Q\w+\d{2,4}(-[A-Z])?$"), ""),
         (re.compile(r"^[BF]TRL-(.+) (?:Backcountry Surface|Front Country) Trail$"), r"\1 Trail"), (re.compile(r"^CTRL Cave Trails$"), ""),
         (re.compile(r"(?<=\w) (?:(?:FTH|NST|HF|PC|BS|CHST|N/S)[-/][A-Z0-9/_-]+|N/S|WC\d+|EL\d|YQMYM\d+)$"), ""))


def capitals(name):
    """USGS's list writes "Flambeau Atv 121", and has slips and short forms nobody can read."""
    for wrong, right in SLIPS:
        name = (name or "").replace(wrong, right)
    for code, plainly in CODED:
        name = code.sub(plainly, name)
    if "IN" in (getattr(areas, "STATES", None) or ()):      # the numbers of Indiana's trail inventory: "Oak Savannah Trail 4509", "Trail 10 6414"
        name = re.sub(r"(?<=\w) [46]\d{3}$", "", name)
    return re.sub(r"\b(Orv|Atv|Ohv|Utv|Mccct)(s?)\b(?!['’])", lambda m: m[1].upper() + m[2], name or "").replace("Hart-montague", "Hart-Montague")


def public(name, trail=False):
    """The name of a road or trail as the map may show it: none when it leads to one door. A road that starts by saying it is private ("Private - Moon Ranch",
    "Private Road To Electric Lake 5371") is only "Private Road", and a hiking trail that says so anywhere is only "Private trail". The line always stays.
    Every area's build uses it; tools/clean_names.py does the same to squares already built."""
    n = (name or "").strip()
    if MARKS.search(n):
        name = n = MARKS.sub("", n) or None
        if not n:
            return None
    better = capitals(n)
    if better != n:
        name = n = better
    if not re.search(r"\w", n):                   # "???"
        return None
    if "\r\n" in n:                              # one record holds its name twice, on two lines
        name = n = n.split("\r\n")[0]
    number = re.match(r"(?:95\d{3}|\d{4}-LV|4104): +(\D.*)", n, re.I | re.S)          # BLM Nevada: "95006: Turtlehead Peak". Elsewhere the number is the one on the sign.
    if number:
        name = n = number[1].strip()
    if re.fullmatch(r"LV\d{4,}[A-Z]?", n, re.I):                          # and "LV0001070P", a record's own code
        return None
    if n.lower().replace("’", "'") in ALLOW:
        return name
    if re.match("private road( to |$)", n, re.I):               # the first: an agency's trail
        return "Private Road"
    if trail and private(n):
        return "Private trail"
    if re.match(r"\W*private\b", n, re.I) and private(n):
        return "Private Road"
    return None if door(n) or AT_HOUSE.search(n) or FLAT.search(n) else name


def hidden(name):
    """No row in Search for such a road or trail."""
    n = (name or "").strip()
    return n.lower().replace("’", "'") not in ALLOW and (door(n) or bool(AT_HOUSE.search(n)) or bool(FLAT.search(n)) or shut(n) or public(n, True) in ("Private Road", "Private trail") or bool(NO_NAME.match(n)))


def closed_name(name):
    """A trail whose own name says it is closed or abandoned ("Tin Can (Starker closed)", "Plunger (abandoned?)"). It stays on the map, drawn as closed (27 Dec 2026)."""
    return shut(name) and not private(name) and not not_there(name)


# Only planned, taken out, or only seen on a photo from the air: not drawn by a new build
NOT_THERE = re.compile(r"\bproposed\b|\bobliterated\b|\bvisible from (the )?air\b|\bpotential\b.*\bspines\b|\bpriority loo?[pk] & spines\b|^NIPSCO/St\. John Corridor$", re.I)      # the last three: Valparaiso's plan, among USGS's trails
STAYS = {("ocotillowells", "abandoned road visible from air")}      # on the published map before that rule: nothing goes, it is drawn as closed


def not_there(name):
    return bool(NOT_THERE.search(name)) and (areas.AREA, name) not in STAYS


def open_trails(features):
    """The trails without those that are not there (NOT_THERE), with "shut" on those whose own name says closed, and without words that only stand in for a name."""
    out = []
    for f in features:
        name = f["properties"].get("name") or ""
        if not_there(name):
            continue
        if closed_name(name):
            f = {**f, "properties": {**f["properties"], "shut": True}}
        out.append({**f, "properties": {**f["properties"], "name": None}} if NO_NAME.match(name.strip()) else f)
    return out


def load(name):
    path = os.path.join(areas.DATA, name + ".geojson")
    if not os.path.exists(path) and areas.AREA != "granite":
        return []                       # a newer area may not have this source (no MVUM data, for one)
    with open(path) as f:
        return json.load(f)["features"]


def land_around():
    """Land records of this area and of the ones that touch it. Each is cut at its own edge, but a road runs on past the edge:
    judged by this area's land alone, its last piece would lose the rule of the park it is in."""
    out, (w, s, e, n) = load("land"), areas.BOX
    for a, d in areas.AREAS.items():
        b = d["box"]
        if a == areas.AREA or a == "granite" or b[0] > e + 0.01 or b[2] < w - 0.01 or b[1] > n + 0.01 or b[3] < s - 0.01:
            continue
        path = os.path.join(areas.ROOT, "data", a, "land.geojson")
        if os.path.exists(path):
            with open(path) as f:
                out += json.load(f)["features"]
        else:
            print(f"land of {a} is not on this computer: roads that run past the edge into it are judged without it")
    return out


def line_id(f):
    return coords_id(f["geometry"]["coordinates"])


def coords_id(c):
    return "%.6f,%.6f,%.6f,%.6f,%d" % (*c[0][:2], *c[-1][:2], len(c))


def names(fitted=True):
    """Named lines from OpenStreetMap, moved onto the photo: streets by fit_streets.py, then ends and
    main roads by fit_roads.py. fitted="streets" stops after the first."""
    feats = load("osm_names")
    if fitted and os.path.exists(os.path.join(areas.DATA, "streets_fitted.geojson")):
        new = {f["properties"]["of"]: f["geometry"] for f in load("streets_fitted")}
        if fitted != "streets" and os.path.exists(os.path.join(areas.DATA, "roads_fitted.geojson")):
            new.update({f["properties"]["of"]: f["geometry"] for f in load("roads_fitted")})
        feats = [{**f, "geometry": new.get(line_id(f), f["geometry"]), "moved": line_id(f) in new} for f in feats]
    return feats


def on_photo(feats):
    """Forest roads and routes with their lines moved onto the photo (fit_roads.py), where that has been done."""
    if not os.path.exists(os.path.join(areas.DATA, "roads_fitted.geojson")):
        return feats
    new = {f["properties"]["of"]: f["geometry"]["coordinates"] for f in load("roads_fitted")}
    out = []
    for f in feats:
        g, moved = f.get("geometry"), False
        if g and g["type"] == "LineString":
            moved = coords_id(g["coordinates"]) in new
            g = {"type": g["type"], "coordinates": new.get(coords_id(g["coordinates"]), g["coordinates"])}
        elif g and g["type"] == "MultiLineString":
            moved = any(coords_id(c) in new for c in g["coordinates"])
            g = {"type": g["type"], "coordinates": [new.get(coords_id(c), c) for c in g["coordinates"]]}
        out.append({**f, "geometry": g, "moved": moved})
    return out


def is_street(p):
    return p["kind"] == "street" and not p.get("track") and bool(STREET.search(p.get("name") or ""))


def streets(fitted=True):
    return [f for f in names(fitted) if is_street(f["properties"])]


def mains(fitted=True):
    return [f for f in names(fitted) if f["properties"]["kind"] == "main"]


def roads(more=True, fitted=True):
    """The road layer, plus roads found by fetch_roads.py, without the unnumbered scraps that only repeat a street or main road."""
    k = 111320 * math.cos(math.radians(44.8))
    cell, index = 25.0, set()
    for f in load("osm_names"):
        p = f["properties"]
        if p["kind"] != "main" and not is_street(p):
            continue
        c = f["geometry"]["coordinates"]
        for a, b in zip(c, c[1:]):
            n = max(1, int(math.hypot((b[0] - a[0]) * k, (b[1] - a[1]) * 111132) / 8))
            for i in range(n + 1):
                x, y = (a[0] + (b[0] - a[0]) * i / n) * k, (a[1] + (b[1] - a[1]) * i / n) * 111132
                index.add((int(x // cell), int(y // cell)))

    def near(q):
        x, y = int(q[0] * k // cell), int(q[1] * 111132 // cell)
        return any((x + i, y + j) in index for i in (-1, 0, 1) for j in (-1, 0, 1))

    out = []
    for f in load("roads_added"):
        if f["properties"].get("kind") == "other" and not f["properties"].get("id"):
            c = f["geometry"]["coordinates"]
            pts = []
            for a, b in zip(c, c[1:]):
                pts += [(a[0] + (b[0] - a[0]) * i / 5, a[1] + (b[1] - a[1]) * i / 5) for i in range(6)]
            if sum(map(near, pts)) >= 0.6 * len(pts):
                continue
        out.append(f)
    out += load("roads_more") if more else []
    if areas.SWITZERLAND or areas.ONTARIO:                  # one source, whose lines meet at their junctions: a gap there is real
        return out
    if not fitted:
        return out
    drawn = on_photo(out)
    return by_hand(separate_open_joins(drawn, rejoin(meet(drawn))))


def separate_open_joins(original, joined):
    """A geometric join does not extend a BLM motor vehicle listing."""
    result = []
    for before, after in zip(original, joined, strict=True):
        p = before["properties"]
        g = before.get("geometry")
        if not p.get("open") or p.get("source") != "BLM" or not g or g["type"] != "LineString":
            result.append(after)
            continue
        line, extended = g["coordinates"], after["geometry"]["coordinates"]
        if line == extended:
            result.append(after)
            continue
        # meet and rejoin only prepend or append vertices. Keep each added
        # stretch attached to the original endpoint but outside the listing.
        start = extended.index(line[0])
        stop = start + len(line)
        if extended[start:stop] != line:
            raise ValueError("A joined BLM road no longer contains its source line")
        result.append(before)
        for piece in (extended[:start + 1], extended[stop - 1:]):
            if len(piece) < 2:
                continue
            props = {**p, "kind": "other", "via": "B"}
            props.pop("open")
            props.pop("beside", None)
            result.append({**before, "properties": props, "geometry": {"type": "LineString", "coordinates": piece}})
    return result


def by_hand(feats):
    """Add the short joins listed in road_joins.json: places where a cut-off road plainly meets another in the photo
    but the agencies' lines stop too far apart, or too far off line, for rejoin() to close."""
    path = os.path.join(areas.DATA, "road_joins.json")
    if not os.path.exists(path):
        return feats
    with open(path) as fh:
        joins = json.load(fh)["joins"]
    return feats + [{"type": "Feature", "properties": {"kind": j["kind"], "source": "by hand"},
                     "geometry": {"type": "LineString", "coordinates": j["line"]}} for j in joins]


REACH, AHEAD, TOUCH = 30.0, 0.82, 6.0     # metres; cosine of 35 degrees; metres
GAP, FAR, GRID = 60.0, 40.0, 4.0          # metres: the widest gap rejoin() closes; where it starts to ask for a heading; its search squares


def routes():
    """Motor routes and trails as drawn: a road may end on one of these as well as on another road."""
    return on_photo(load("mvum_roads")) + on_photo(load("mvum_trails")) + on_photo(load("trails"))


def rejoin(feats):
    """A group of roads joined to nothing else is nearly always cut off by two agencies drawing one junction
    10 to 60 m apart, not a real island. For each such group, the end that comes closest to a line outside the
    group (no more than GAP away) is carried straight to it: each cut-off group makes one join, the shortest there is.
    No join crosses a creek or a lake, and one longer than FAR must run the way the road was heading.
    A group with no such end is left alone. rejoin.made lists the joins for checking against the photo."""
    kx, ky = 111320 * math.cos(math.radians(44.8)), 111132

    def parts(f):
        g = f.get("geometry") or {}
        return [c for c in ([g["coordinates"]] if g.get("type") == "LineString" else
                            g["coordinates"] if g.get("type") == "MultiLineString" else []) if len(c) > 1]

    lines, own = [], []                    # every line as metres; own = (feature, part) for lines we may extend
    for k, f in enumerate(feats):
        g = f.get("geometry") or {}
        for j, c in enumerate([g["coordinates"]] if g.get("type") == "LineString" else
                              g["coordinates"] if g.get("type") == "MultiLineString" else []):
            if len(c) > 1:
                lines.append([(q[0] * kx, q[1] * ky) for q in c])
                own.append((k, j))
    for f in streets() + mains() + routes():
        lines += [[(q[0] * kx, q[1] * ky) for q in c] for c in parts(f)]
    water = {}                             # creek and shore segments, by 60 m square
    wet = load("creeks") + load("lakes")
    for f in wet:
        g = f.get("geometry") or {}
        rings = parts(f) + ([r for r in g["coordinates"]] if g.get("type") == "Polygon" else
                            [r for poly in g["coordinates"] for r in poly] if g.get("type") == "MultiPolygon" else [])
        for c in rings:
            for a, b in zip(c, c[1:]):
                seg = (a[0] * kx, a[1] * ky, b[0] * kx, b[1] * ky)
                for i in range(int(min(seg[0], seg[2]) // GAP), int(max(seg[0], seg[2]) // GAP) + 1):
                    for j in range(int(min(seg[1], seg[3]) // GAP), int(max(seg[1], seg[3]) // GAP) + 1):
                        water.setdefault((i, j), []).append(seg)

    def crosses_water(px, py, x, y):
        def side(ax, ay, bx, by, cx, cy):
            return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        for i in range(int(min(px, x) // GAP), int(max(px, x) // GAP) + 1):
            for j in range(int(min(py, y) // GAP), int(max(py, y) // GAP) + 1):
                for ax, ay, bx, by in water.get((i, j), ()):
                    if side(px, py, x, y, ax, ay) * side(px, py, x, y, bx, by) < 0 and \
                       side(ax, ay, bx, by, px, py) * side(ax, ay, bx, by, x, y) < 0:
                        return True
        return False

    cells = {}

    def index(n, c):
        for (ax, ay), (bx, by) in zip(c, c[1:]):
            steps = max(1, math.ceil(math.hypot(bx - ax, by - ay) / GRID))
            for i in range(steps + 1):
                x, y = ax + (bx - ax) * i / steps, ay + (by - ay) * i / steps
                cells.setdefault((int(x // GRID), int(y // GRID)), {}).setdefault(n, []).append((x, y))

    for n, c in enumerate(lines):
        index(n, c)
    group = list(range(len(lines)))

    def top(n):
        while group[n] != n:
            group[n] = group[group[n]]
            n = group[n]
        return n

    reach = int(TOUCH // GRID) + 1
    for (cx, cy), here in cells.items():   # lines whose points come within TOUCH of each other are one group
        for n, pts in here.items():
            for i in range(0, reach + 1):
                for j in range(-reach, reach + 1):
                    for m, more in cells.get((cx + i, cy + j), {}).items():
                        if top(m) != top(n) and any(math.hypot(x - u, y - v) <= TOUCH for x, y in pts for u, v in more):
                            group[top(n)] = top(m)
    size = {}
    for n, c in enumerate(lines):
        size[top(n)] = size.get(top(n), 0) + sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(c, c[1:]))
    if not size:
        rejoin.made = []
        return feats                       # a square without a road or trail
    made, reach = [], int(GAP // GRID) + 1
    for _ in range(4):                     # a joined group may bring its neighbour within reach
        best, biggest = {}, max(size.values())
        for n in range(len(own)):
            g = top(n)
            if size[g] >= biggest:
                continue                   # the main network: nothing to rejoin
            for end in (0, -1):
                px, py = lines[n][end]
                hx = hy = 0.0              # heading: from about 15 m back along the line to its end
                for q in (lines[n][1:] if end == 0 else lines[n][-2::-1]):
                    hx, hy = px - q[0], py - q[1]
                    if math.hypot(hx, hy) >= 15:
                        break
                h = math.hypot(hx, hy) or 1.0
                cx, cy = int(px // GRID), int(py // GRID)
                for i in range(-reach, reach + 1):
                    for j in range(-reach, reach + 1):
                        for m, pts in cells.get((cx + i, cy + j), {}).items():
                            if top(m) == g:
                                continue
                            for x, y in pts:
                                d = math.hypot(x - px, y - py)
                                if d > GAP or (g in best and d >= best[g][0]):
                                    continue
                                if d > FAR and ((x - px) * hx + (y - py) * hy) / (d * h) < AHEAD:
                                    continue          # a long join must run the way the road was heading
                                if crosses_water(px, py, x, y):
                                    continue
                                best[g] = (d, n, end, x, y, m)
        if not best:
            break
        for g, (d, n, end, x, y, m) in sorted(best.items(), key=lambda kv: kv[1][0]):
            a, b = top(n), top(m)
            if a == b:
                continue                   # an earlier join in this pass already brought them together
            index(n, [lines[n][end], (x, y)])
            lines[n] = [(x, y)] + lines[n] if end == 0 else lines[n] + [(x, y)]
            group[a] = b
            size[b] += size.pop(a) + d
            made.append((round(d), round(y / ky, 6), round(x / kx, 6), own[n], end))
    out = [dict(f) for f in feats]
    for d, lat, lon, (k, j), end in made:
        g = out[k]["geometry"]
        c = list(g["coordinates"] if g["type"] == "LineString" else g["coordinates"][j])
        c = [[lon, lat]] + c if end == 0 else c + [[lon, lat]]
        out[k]["geometry"] = {"type": g["type"], "coordinates": c if g["type"] == "LineString" else
                              [c if i == j else p for i, p in enumerate(g["coordinates"])]}
    rejoin.made = [(d, lat, lon) for d, lat, lon, _, _ in made]
    return out


def meet(feats):
    """Two agencies seldom draw the same junction in the same place, so a road often stops 10 to 30 m
    short of the road it runs into. Where a road's end points at another line no more than REACH away,
    carry it straight on to that line. An end that points nowhere is left alone: it may be a real dead end."""
    kx, ky = 111320 * math.cos(math.radians(44.8)), 111132
    cells, lines = {}, []
    for f in feats + streets() + mains() + routes():
        g = f.get("geometry")
        if not g:
            continue
        for c in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
            n = len(lines)
            lines.append(c)
            for a, b in zip(c, c[1:]):
                ax, ay, bx, by = a[0] * kx, a[1] * ky, b[0] * kx, b[1] * ky
                steps = max(1, int(math.hypot(bx - ax, by - ay) / 6))
                for i in range(steps + 1):
                    x, y = ax + (bx - ax) * i / steps, ay + (by - ay) * i / steps
                    cells.setdefault((int(x // REACH), int(y // REACH)), []).append((x, y, n))
    out, n, joined = [], 0, 0
    for f in feats:
        g = f.get("geometry")
        if not g:
            out.append(f)
            continue
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        new = []
        for c in parts:
            c = list(c)
            for end in (0, -1):
                if len(c) < 2:
                    break
                px, py = c[end][0] * kx, c[end][1] * ky
                # heading: from a point about 15 m back along the line to the end
                back = c[1:] if end == 0 else c[-2::-1]
                hx = hy = 0.0
                for q in back:
                    hx, hy = px - q[0] * kx, py - q[1] * ky
                    if math.hypot(hx, hy) >= 15:
                        break
                h = math.hypot(hx, hy)
                if not h:
                    continue
                near = [(x, y, m) for i in (-1, 0, 1) for j in (-1, 0, 1)
                        for x, y, m in cells.get((int(px // REACH) + i, int(py // REACH) + j), ()) if m != n]
                if any(math.hypot(x - px, y - py) < TOUCH for x, y, _ in near):
                    continue          # already meets something
                best = None
                for x, y, _ in near:
                    d = math.hypot(x - px, y - py)
                    if d <= REACH and ((x - px) * hx + (y - py) * hy) / (d * h) >= AHEAD and (not best or d < best[0]):
                        best = (d, x, y)
                if best:
                    q = [round(best[1] / kx, 6), round(best[2] / ky, 6)]
                    c = [q] + c if end == 0 else c + [q]
                    joined += 1
            new.append(c)
            n += 1
        out.append({**f, "geometry": {"type": g["type"], "coordinates": new[0] if g["type"] == "LineString" else new}})
    meet.count = joined
    return out
