"""The state wildlife areas that are closed in winter, most of them to all people: their rows in layers/permits.json.

    python3 tools/wildlife_areas.py --nets <folder with <square>.json, each a routes.json> --land <folder with <square>.json, each a land.json> [--again] [-v] [id ...]
    then: tools/check_permits.py, tools/check_shut.js, tools/check_wildlife.js, tools/build_sizes.py

The words, the days and the roads are typed in by hand in AREAS below, from the page that each row links to, on the day in "read". Read the page again before a day is changed.
The outlines come from the agency's own public boundary file (SOURCES), kept in ~/.cache/trailcheat/wildlife (--again: fetched anew, checked against the server's own count).

What a row gets:
  shape, parts   the outline, for a tap and for the words of a trip
  shut           what the trip planner leaves out: the roads and trails without a name, and those named in "roads", inside small boxes that lie wholly in the outline
  through        roads of a county or a forest that run through, where the rule does not say whether they stay open: used last, and said
  ways           roads and trails that the closure is not about (it is for motor vehicles): looked at, nothing done
  open           roads the rule leaves open, and highways: "clear", so that they are not told the closure, and cut out of the boxes
A closure that ends in the morning ("6 am on May 1") keeps that day as its last one: the words give the hour. An outline that is not sure gets no boxes: words only ("unsure").
"""
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Polygon, box, shape
from shapely.ops import split, unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEEP = os.path.expanduser("~/.cache/trailcheat/wildlife")
KY = 111132.0
SOURCES = {
    "CO": ("https://services5.arcgis.com/ttNGmDvKQA7oeDQ3/ArcGIS/rest/services/CPWAdminData/FeatureServer/5", "PropName"),
    "ID": ("https://services.arcgis.com/FjJI5xHF2dUPVrgK/arcgis/rest/services/WildlifeManagementAreas/FeatureServer/0", "Name"),
    "MT": ("https://services3.arcgis.com/Cdxz8r11hT0MGzg1/arcgis/rest/services/FWPLND_WMA/FeatureServer/0", "NAME"),
    "UT": ("https://services.arcgis.com/ZzrwjTRez6FJiOq4/arcgis/rest/services/ULTRA_Properties_2_view/FeatureServer/0", "name"),
    "WY": ("https://services6.arcgis.com/cWzdqIyxbijuhPLw/arcgis/rest/services/WildlifeHabitatManagementAreaBoundaries/FeatureServer/0", "WHMA_Name"),
}
BY = {"WY": "Wyoming Game and Fish Department", "MT": "Montana Fish, Wildlife & Parks", "UT": "Utah Division of Wildlife Resources", "ID": "Idaho Department of Fish and Game", "CO": "Colorado Parks and Wildlife"}
WGFD = "https://wgfd.wyo.gov/Public-Access/WHMA/WHMA/"
WLIST = ["Wyoming: all closing days, November 12, 2026", "https://wgfd.wyo.gov/news-events/seasonal-closures-commission-owned-and-operated-lands-are-approaching"]
MWMA = "https://fwp.mt.gov/conservation/wildlife-management-areas"
MLIST = ["Montana: closing days of every area", "https://fwp.mt.gov/binaries/content/assets/fwp/conservation/wmas/wma-open-close/wma-open-close-chart-1.pdf"]
READ = "2026-12-28"
AGENCY = re.compile(r"\b(County|Forest (Service )?Road|FR|FS|FSR|FDR|NFR|USFS|CR|Bureau|BLM)\b", re.I)      # a road with the name or number of a county or an agency

SIX = " until 6 am on May 1"


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def month(d):
    return MONTHS[int(d[:2]) - 1] + " " + str(int(d[3:]))


def wy(id, name, square, page, title, first, last, until, extra="", who="all", **k):
    """One area of Wyoming. until: how the words end ("until 6 am on May 1")."""
    whom = "closed to all people, on foot too," if who == "all" else "closed to motor vehicles"
    words = f"{title}: {whom} from {month(first)}{until} each year, for wintering wildlife."
    alert = f"{title.split(',')[0]} is {whom} from {month(first)}{until}."
    return dict(id=id, st="WY", name=name, area=square, link=WGFD + page, more=[WLIST], words=words + (" " + extra if extra else "") + " The outline we go by is approximate: the signs decide.", first=first, last=last, alert=alert, who=who, **k)



def mt(id, name, where, last="05-15", first="12-02", extra="", **k):
    """One area of Montana: closed to everybody, also to walkers. last: the day on which it opens at noon."""
    title, when = k.pop("title", name) + " wildlife management area", f"from {month(first)} until noon on {month(last)}"
    return dict(id="wma-" + id, st="MT", name=name, area=None, link=MWMA, more=[MLIST], first=first, last=last, who="all", auto=1,
                words=f"{title}, {where}: closed to the public, on foot too, {when} each year, for wintering wildlife." + (" " + extra if extra else "") + " The outline we go by is approximate: the signs decide.",
                alert=f"{title} is closed to the public, on foot too, {when}.", **k)



def ut(id, name, where, first="12-01", last="04-30", who="all", extra="", what="", **k):
    """One area of Utah. last "04-13": it opens on the second Saturday of April, which is never later than April 14."""
    title = k.pop("title", name.replace(" WMA", " wildlife management area").replace("Conservation Easement", "conservation easement"))
    when = f"from {month(first)} to {month(last)}" if last != "04-13" else f"from {month(first)} until the second Saturday of April"
    whom = what or ("closed to the public, on foot too," if who == "all" else "closed to motor vehicles")
    tail = " This map keeps it closed to April 13, the last day it can be." if last == "04-13" else ""
    return dict(id="wma-" + id, st="UT", name=name, area=None, link="https://wildlife.utah.gov/wmas", more=[], first=first, last=last, who=who, auto=1,
                words=f"{title}, {where}: {whom} {when} each year, for wintering wildlife.{tail}" + (" " + extra if extra else "") + " The outline we go by is approximate: the signs decide.",
                alert=f"{title}: {whom} {when}.", **k)



def idaho(id, name, page, title, words, alert, first, last, who="all", **k):
    """One area of Idaho: the department words each of them in its own way, so the words are given whole."""
    return dict(id="wma-" + id, st="ID", name=name, area=None, link="https://idfg.idaho.gov/visit/wma/" + page, more=[], first=first, last=last, who=who, auto=1,
                words=f"{title}: {words} The outline we go by is approximate: the signs decide.", alert=alert, **k)



W9 = "https://cpw.state.co.us/sites/default/files/dam/hnbhqzkhjb/chapter-w-9--wildlife-properties.pdf#page="


def co(id, name, where, page, first, last, extra="", title="", what="closed to the public, on foot too,", **k):
    """One area of Colorado, from regulation W-9. page: the page of the file."""
    title = title or (name if isinstance(name, str) else name[0]).replace("SWA", "State Wildlife Area")
    when = f"from {month(first)} to {month(last)}"
    return dict(id="swa-" + id, st="CO", name=name, area=None, link=W9 + str(page), more=[], first=first, last=last, who="all", auto=1,
                words=f"{title}, {where}: {what} {when} each year." + (" " + extra if extra else "") + f" State regulation W-9 of July 16, 2026, page {page}. The outline we go by is approximate: the signs decide.",
                alert=f"{title}: {what} {when}.", **k)


def mend(id, first, last, **k):
    """A Colorado area whose row in layers/permits.json was written by hand: only its closed roads ("shut") come from here, worked out from the row's own outline."""
    return dict(id="swa-" + id, st="CO", mend=1, area=1, first=first, last=last, who="all", auto=1, words="", alert="", link="", more=[], **k)


AREAS = [
    # Jackson
    wy("whma-camp-creek", "Camp Creek", "alpine", "camp-creek", "Camp Creek habitat area, south of Jackson", "12-01", "05-01", SIX),
    wy("whma-horse-creek", "Horse Creek", "jackson", "horse-creek", "Horse Creek habitat area, south of Jackson", "12-01", "05-01", SIX, "The Horse Creek Trail is closed where it runs through it.", roads=["Horse Creek Trail"], through=["Horse Creek Road"]),
    wy("whma-south-park", "South Park", "jackson", "south-park", "South Park habitat area, south of Jackson", "01-01", "05-01", SIX, "From December 1 to December 31 it is for people who hunt waterfowl only, on foot, in the part with signs.",
       roads=["South Park Feedgrounds Road", "S. 89 Singletrack"], through=["JH Community Pathways", "Henrys Road", "Game Creek Access Trail", "Game Creek Road (FR 0455)"], open=["South Highway 89 (US 26, US 89, US 189, US)"], december=1),
    wy("whma-south-park-vehicles", "South Park", "jackson", "south-park", "South Park habitat area, south of Jackson", "12-01", "05-01", SIX, who="motor", twin="whma-south-park",
       roads=["South Park Feedgrounds Road"], ways=["JH Community Pathways", "S. 89 Singletrack", "Game Creek Access Trail"], through=["Henrys Road", "Game Creek Road (FR 0455)"], open=["South Highway 89 (US 26, US 89, US 189, US)"]),
    wy("whma-teton", "Teton", "jackson", "teton", "Teton habitat area, between the National Elk Refuge and the forest, east of Jackson", "12-01", "05-01", SIX, through=["Flat Creek Road (FR 30442)"]),
    wy("whma-patrol-cabin", "Patrol Cabin", "jackson", "patrol-cabin", "Patrol Cabin habitat area, on the upper Gros Ventre Road", "01-01", "05-01", SIX, through=["Breakneck Flat-Cottonwood Creek Road (FS 30410)", "Gros Ventre Road (FS 304)"]),
    wy("whma-woods-canyon", "Woods Canyon", "jackson", "woods-canyon", "Woods Canyon habitat area, off Cache Creek, east of Jackson", "12-01", "05-01", SIX,
       "The department’s page gives the area as closed on these days and does not add for whom; its other areas near Jackson are closed to all people. Ask its Jackson office, 307-733-2321.",
       roads=["Woods Canyon Trail", "Crystal Butte Trail"], doubt="The department’s page gives the area as closed on these days and does not say for whom."),
    wy("whma-greys-river", "Greys River", "alpine", "greys-river", "Greys River habitat area, at Alpine", "12-01", "05-01", SIX, through=["Sunset Drive", "Trail Drive Road"], open=["US 89"]),
    # Dubois
    wy("whma-inberg-roy", "Kirk Inberg/Kevin Roy", "togwotee", "kirk-inberg-kevin-roy", "Inberg/Roy habitat area, northeast of Dubois", "01-01", "05-16", " until 8 am on May 16", "Bear Creek Road is closed at its gate on the East Fork Road.",
       roads=["Bear Creek Road"], through=["North Mountain View Road", "Mountain View Drive"]),
    wy("whma-spence-moriarity", "Spence & Moriarity", "togwotee", "spence-moriarity", "Spence & Moriarity habitat area, northeast of Dubois", "01-01", "05-16", " until 8 am on May 16", "This is its part west of the East Fork Road. That road is not part of it, and neither is the ground east of the road.",
       roads=["Bear Creek Road", "Nat'l Elk Grnd Access Seaso"], through=["Mountain View Drive"], open=["East Fork Road"], west_of="East Fork Road"),
    wy("whma-whiskey-basin", "Whiskey Basin", "togwotee", "whiskey-basin", "Whiskey Basin habitat area, south of Dubois", "12-01", "05-16", " until 8 am on May 16", who="motor", auto=1),
    # Pinedale
    wy("whma-half-moon", "Half Moon", "pinedale", "half-moon", "Half Moon habitat area, northeast of Pinedale", "12-01", "05-01", SIX, through=["Little Half Moon Road"]),
    wy("whma-soda-lake", "Soda Lake", "pinedale", "soda-lake", "Soda Lake habitat area, north of Pinedale", "12-01", "05-01", SIX, "Its wetlands stay closed until July 1, for nesting birds.", through=["Willow Lake Road"]),
    wy("whma-fall-creek", "Fall Creek", "pinedale", "fall-creek", "Fall Creek habitat area, east of Pinedale", "12-01", "05-01", SIX, through=["Burnt Lake Road"]),
    wy("whma-luke-lynch", "Luke Lynch", "pinedale", "luke-lynch", "Luke Lynch habitat area, north of Pinedale", "12-01", "05-01", SIX, "Vehicles are kept out from November 1.", through=["Willow Lake Road"]),
    wy("whma-black-butte", "Black Butte", "pinedale", "black-butte", "Black Butte habitat area, northwest of Pinedale", "12-01", "05-01", SIX, "The CDK road is closed to the public all year.", ways=["C K D Road"]),
    # Cody and the Bighorns
    wy("whma-sunlight", "Sunlight Basin", "beartooth", "sunlight-basin", "Sunlight Basin habitat area, northwest of Cody", "12-16", "05-01", " until 8 am on May 1", "The rule excepts people on foot who fish along Sunlight Creek.",
       open=["Sunlight Road"], whom="everyone but people on foot who fish along Sunlight Creek"),
    wy("whma-sunshine", "Sunshine", "meeteetse", "sunshine", "Sunshine habitat area, southwest of Meeteetse", "01-01", "06-01", " until 8 am on June 1", "Vehicles are kept out all year.", through=["Forest Service Road 202", "Wood River Road"]),
    wy("whma-medicine-lodge", "Medicine Lodge", "cloudpeak", "medicine-lodge", "Medicine Lodge habitat area, northeast of Hyattville", "01-01", "06-01", " until 8 am on June 1", "In an earlier list the department said that the lower part with the campground stays open.",
       who="motor", ways=["Road 52 (CR R52)", "Cold Springs Road (CR CR)", "Dry Medicine Lodge Creek"], doubt="The department has said that the lower part with the campground stays open, and gives no line between the two."),
    wy("whma-renner", "Renner", "cloudpeak", "renner", "The upper part of Renner habitat area, southeast of Hyattville", "01-01", "06-01", " until 8 am on June 1",
       "The lower part stays open; the department gives no line between the two. Its list of closing days says all people, its page of the area says vehicles: ask its Cody office, 307-527-7125.",
       open=["Ten Sleep Hyattville Road", "Road 49 (CR R49)"], doubt="Only the upper part is closed, and the department gives no line between the two."),
    wy("whma-bud-love", "Bud Love", "buffalo", "bud-love", "Bud Love habitat area, northwest of Buffalo", "01-01", "05-15", " until 8 am on May 15", roads=["North Fork Sayles Creek"], through=["French Creek Road"]),
    wy("whma-ed-o-taylor", "Ed O. Taylor", "southbighorns", "ed-o-taylor", "Ed O. Taylor habitat area, west of Kaycee", "01-01", "05-15", " until 8 am on May 15", roads=["Bachus Pasture Road"]),
    wy("whma-ellis", "Ellis", "southbighorns", "ellis", "Ellis habitat area, west of Kaycee", "01-01", "06-01", " until 8 am on June 1", "Vehicles are kept out from September 1."),
    wy("whma-amsden-creek", "Amsden Creek", "northbighorns", "amsden-creek", "Amsden Creek habitat area, west of Dayton", "11-16", "05-15", " until 8 am on May 15", through=["Amsden Creek Road"]),
    wy("whma-amsden-creek-vehicles", "Amsden Creek", "northbighorns", "amsden-creek", "Amsden Creek habitat area, west of Dayton", "11-01", "05-15", " until 8 am on May 15", who="motor", twin="whma-amsden-creek", through=["Amsden Creek Road"]),
    wy("whma-kerns", "Kerns", "northbighorns", "kerns", "Kerns habitat area, west of Parkman", "11-16", "06-01", " until 8 am on June 1", through=["FSR 116", "FSR 114", "Forest Service Road 113"]),
    wy("whma-kerns-vehicles", "Kerns", "northbighorns", "kerns", "Kerns habitat area, west of Parkman", "11-01", "06-01", " until 8 am on June 1", who="motor", twin="whma-kerns", through=["FSR 116", "FSR 114", "Forest Service Road 113"]),
    # Lander, Laramie, Saratoga, Rawlins
    wy("whma-red-canyon", "Red Canyon", "southpass", "red-canyon", "Red Canyon habitat area, south of Lander", "12-01", "04-30", " to April 30", through=["Red Canyon Road"], open=["Highway 28 (WY 28)"]),
    wy("whma-forbes-sheep-mountain", "Forbes/Sheep Mountain", "laramie", "forbes-sheep-mountain", "Forbes/Sheep Mountain habitat area, west of Laramie", "01-01", "05-01", " until 8 am on May 1"),
    wy("whma-pilot-hill", "Pilot Hill", "laramie", "pilot-hill", "Pilot Hill habitat area, east of Laramie", "02-01", "05-01", " until 8 am on May 1", "It is the southern part of Pilot Hill; the recreation area with the bike and hiking trails is north of it.",
       roads=["Buck Sullivan Spring Road", "Laycock Springs Road"], through=["National Forest Road 703F (NFR 703F)", "Trail 13"]),
    wy("whma-wick-beumee", "Wick Brothers/Beumee", "hanna", "wick-brothers-beumee", "Wick/Beumee habitat area, west of Arlington", "12-01", "05-16", " until 8 am on May 16", "This is its land south of I-80; the land north of it stays open. The department leaves road FS-111 to the national forest open to vehicles.",
       through=["County Road 402 (CR 402)", "County Road 402", "Forest Service Road 101 (FS 101)", "East Fork Road (FS 107)", "Wagonhound Spur 1A Road (FS 110.1A)", "Elk Mountain Arlington Road", "East Fork Cabin Road (FS 104)", "Arlington Spur 1H Road (FS 111.1H)",
                "Stillwater Park Road (FS 105)", "Sink Hole Road (FR 117)", "Rock Creek Road"], open=["Dwight D. Eisenhower Highway (I 80)", "Forest Service Road 111 (FS 111)", "Arlington Road (FR 111)"], clearfor=["car", "atv", "utv", "motorcycle"], south_of="Dwight D. Eisenhower Highway (I 80)", aside=["111"]),
    wy("whma-pennock-mountain", "Pennock Mountain", "saratoga", "pennock-mountain", "Pennock Mountain habitat area, east of Saratoga", "11-15", "05-01", " until 8 am on May 1", who="motor", auto=1),
    wy("whma-morgan-creek", "Morgan Creek", "hanna", "morgan-creek", "Morgan Creek habitat area, north of Sinclair at Seminoe", "11-01", "04-30", " to April 30", "Seminoe Road is not part of it.", who="motor", auto=1, open=["Seminoe Road"]),
    # ---- Montana: one chart for all of them (April 2025), and one rule: while an area is closed nobody may go in or stay. Beckman and Silver Run lie in no square of the map
    mt("bad-rock-canyon", "Bad Rock Canyon", "east of Columbia Falls"),
    mt("bull-river", "Bull River", "north of Noxon"),
    mt("full-curl", "Full Curl", "southeast of Plains"),
    mt("kootenai-west", "Kootenai West", "northwest of Eureka"),
    mt("wood-ranch", "Kootenai Woods Ranch", "north of Eureka", title="Wood Ranch"),
    mt("mount-silcox", "Mount Silcox", "east of Thompson Falls", last="04-01"),
    mt("ray-kuhns", "Ray Kuhns", "northwest of Kalispell", last="04-14"),
    mt("roundhorn", "Roundhorn", "between Plains and Thompson Falls", last="05-01"),
    mt("blackfoot-clearwater", "Blackfoot-Clearwater", "west of Ovando"),
    mt("calf-creek", "Calf Creek", "east of Hamilton"),
    mt("garrity-mountain", "Garrity Mountain", "west of Anaconda", extra="The part north of Stumptown Road stays open.", south_of="Stumptown Road", open=["Stumptown Road"]),
    mt("lost-creek", "Lost Creek", "north of Anaconda"),
    mt("mount-jumbo", "Mount Jumbo", "northeast of Missoula", last="05-01"),
    mt("nevada-lake", "Nevada Lake", "southeast of Helmville"),
    mt("spotted-dog", "Spotted Dog", "northeast of Deer Lodge"),
    mt("stucky-ridge", "Stucky Ridge", "northwest of Anaconda"),
    mt("threemile", "Threemile", "northeast of Stevensville"),
    mt("canyon-creek", "Canyon Creek", "northwest of Helena"),
    mt("dome-mountain", "Dome Mountain", "north of Gardiner"),
    mt("fleecer-mountain", "Fleecer Mountain", "southwest of Butte"),
    mt("gallatin", "Gallatin", "near Big Sky"),
    mt("blacktail", "Blacktail", "southeast of Dillon"),
    mt("bear-creek", "Bear Creek", "east of Cameron"),
    mt("wall-creek", "Wall Creek", "south of Ennis"),
    mt("mount-haggin", "Mount Haggin", "south of Anaconda"),
    mt("robb-ledford", "Robb-Ledford", "south of Alder"),
    mt("beartooth", "Beartooth", "east of Wolf Creek"),
    mt("blackleaf", "Blackleaf", "west of Bynum"),
    mt("ear-mountain", "Ear Mountain", "west of Choteau"),
    mt("judith-river", "Judith River", "south of Stanford"),
    mt("smith-river", "Smith River", "northwest of White Sulphur Springs", extra="Its road to the fishing access stays open all year.", open=["Fishing Access Road"]),
    mt("sun-river", "Sun River", "northwest of Augusta"),
    mt("haymaker", "Haymaker", "east of White Sulphur Springs"),
    mt("marias-river", "Marias River", "southwest of Shelby", first="01-15", last="04-01"),
    # ---- Utah: the division's page and the closing days in its own list of properties. The second Saturday of April is kept as April 13, the latest day before it
    ut("timpanogos", "Timpanogos WMA", "on the mountain front between Orem and Pleasant Grove", last="04-15", what="partly closed to the public, on foot too,", extra="The division says that portions of it are closed on these days and gives no line around them.", doubt="The division says that portions of the area are closed and gives no line around them."),
    ut("brigham-face", "Brigham Face WMA", "between Brigham City and Willard", first="01-01", last="04-13"),
    ut("coldwater-canyon", "Coldwater Canyon WMA", "southwest of Mendon", first="01-01", last="04-13"),
    ut("east-canyon-ut", "East Canyon WMA", "southeast of Morgan", first="01-01", last="04-13"),
    ut("henefer-echo", "Henefer-Echo WMA", "east of Henefer", first="01-01", last="04-13"),
    ut("middle-fork", "Middle Fork WMA", "northeast of Huntsville", first="01-01", last="04-13"),
    ut("middle-fork-laub", "Middle Fork Laub Conservation Easement", "north of Huntsville", first="01-01", last="04-13"),
    ut("millville-providence", "Millville-Providence WMA", "southeast of Logan", first="01-01", last="04-13"),
    ut("dry-canyon", "Dry Canyon Conservation Easement", "north of Logan", first="01-01", last="04-13"),
    ut("richmond-ut", "Richmond WMA", "east of Richmond", first="01-01", last="04-13"),
    ut("kamas", "Kamas WMA", "east of Kamas", first="01-01", last="04-13", extra="From then on only walkers may go in until June 15, when vehicles may too."),
    ut("kamas-vehicles", "Kamas WMA", "east of Kamas", first="09-07", last="06-15", who="motor", twin="wma-kamas"),
    ut("kamas-sportsmen", "Kamas Sportsmen for Habitat Conservation Easement", "east of Kamas", first="01-01", last="04-13"),
    ut("swan-creek", "Swan Creek WMA", "northwest of Garden City", last="05-01"),
    ut("hobble-creek", "Hobble Creek WMA", "east of Mapleton"),
    ut("wallsburg", "Wallsburg WMA", "north of Wallsburg"),
    ut("loafer-mountain", "Loafer Mountain WMA", "east of Payson"),
    ut("santaquin", "Santaquin WMA", "south of Santaquin"),
    ut("west-hills", "West Hills WMA", "southeast of Goshen"),
    ut("mona-bench", "Mona Bench WMA", "northeast of Mona"),
    ut("nephi-canyon", "Nephi Canyon WMA", "east of Nephi"),
    ut("triangle-ranch", "Triangle Ranch WMA", "southeast of Nephi"),
    ut("levan", "Levan WMA", "northeast of Levan"),
    ut("deep-creek", "Deep Creek WMA", "south of Levan"),
    ut("birdseye", "Birdseye WMA", "at Birdseye, southeast of Payson"),
    ut("lake-fork", "Lake Fork WMA", "south of Thistle"),
    ut("dairy-fork", "Dairy Fork WMA", "east of Thistle"),
    ut("spencer-fork", "Spencer Fork WMA", "northwest of Indianola"),
    ut("lasson-draw", "Lasson Draw WMA", "north of Indianola"),
    ut("starvation", "Starvation WMA", "east of Indianola"),
    ut("apple-tree-springs", "Apple Tree Springs WMA", "northwest of Mount Pleasant"),
    ut("big-hollow", "Big Hollow WMA", "northeast of Fountain Green"),
    ut("christensen-springs", "Christensen Springs WMA", "east of Fountain Green"),
    ut("fountain-green", "Fountain Green WMA", "southeast of Fountain Green"),
    ut("cinnamon-creek", "Cinnamon Creek WMA", "southeast of Avon", first="11-15", last="08-09", who="motor", extra="Travel over snow is allowed on these days."),
    ut("tabby-mountain", "Tabby Mountain WMA", "southwest of Tabiona", who="motor"),
    ut("gordon-creek", "Gordon Creek WMA", "west of Helper", last="04-15", who="motor", extra="The county roads stay open.", doubt="Only the roads that are not county roads are closed, and the division does not list them."),
    ut("white-hill", "White Hill WMA", "southwest of Mount Pleasant", who="motor", extra="A road with a sign that says open stays open.", doubt="All roads are closed unless a sign says open."),
    ut("fillmore", "Fillmore WMA", "northeast of Fillmore", first="01-01", who="motor", what="some roads closed to motor vehicles", doubt="The division says that roads are closed on these days and does not say which."),
    ut("parowan-front", "Parowan Front WMA", "southwest of Parowan", first="01-01", who="motor", what="some roads closed to motor vehicles", doubt="The division says that roads are closed on these days and does not say which."),
    ut("indian-peaks", "Indian Peaks WMA", "west of Milford", first="01-01", who="motor", what="its road is closed to motor vehicles", doubt="The division says that the road is closed on these days and does not say which."),
    # ---- Idaho: closures of a part, or of roads, that the department words area by area
    idaho("boise-river", "BOISE RIVER WMA", "boise-river", "Boise River wildlife management area, southeast of Boise", "part of its Cornell Segment, north of Mayfield Road, is closed to the public, on foot too, from February 1 to April 14 each year, for wintering wildlife. "
          "The rest of the area is not in this closure.", "Part of the Cornell Segment of Boise River wildlife management area is closed to the public, on foot too, from February 1 to April 14.", "02-01", "04-14",
          within=[-115.92, 43.36, -115.81, 43.44], north_of="Mayfield Road", doubt="Only a part of this ground is closed, and the department’s page gives no line around it."),
    idaho("deer-parks", "DEER PARKS WMU", "deer-parks-wmu", "Deer Parks wildlife mitigation unit, near Menan and Rexburg", "a part of it is closed to people, on foot too, from February 1 to March 15 each year. The department shows the closed part on its map of the area.",
          "Part of Deer Parks wildlife mitigation unit is closed to people, on foot too, from February 1 to March 15.", "02-01", "03-15", doubt="Only a part is closed: the department’s map of the area shows which."),
    idaho("tex-creek", "TEX CREEK WMA", "tex-creek", "Tex Creek wildlife management area, east of Idaho Falls", "most of the county roads in it are closed to motor vehicles from December 1 to April 15 each year, for wintering wildlife. The department’s winter map shows which.",
          "Most county roads in Tex Creek wildlife management area are closed to motor vehicles from December 1 to April 15.", "12-01", "04-15", who="motor", doubt="Most of the county roads are closed, not all: the department’s winter map shows which."),
    idaho("portneuf", "PORTNEUF WMA", "portneuf", "Portneuf wildlife management area, southeast of Inkom", "its interior roads are closed to motor vehicles from November 15 to May 15 each year, for wintering wildlife.",
          "The interior roads of Portneuf wildlife management area are closed to motor vehicles from November 15 to May 15.", "11-15", "05-15", who="motor"),
    idaho("market-lake", "MARKET LAKE WMA", "market-lake", "Market Lake wildlife management area, north of Roberts", "its marshes and dikes are closed to people, on foot too, from April 1 to July 31 each year, for nesting birds.",
          "The marshes and dikes of Market Lake wildlife management area are closed to people, on foot too, from April 1 to July 31.", "04-01", "07-31", doubt="Only the marshes and the dikes are closed, and the department’s page gives no line around them."),
    idaho("market-lake-roads", "MARKET LAKE WMA", "market-lake", "Market Lake wildlife management area, north of Roberts", "some of its roads are closed to motor vehicles from December 15 to April 1 each year.",
          "Some roads of Market Lake wildlife management area are closed to motor vehicles from December 15 to April 1.", "12-15", "04-01", who="motor", twin="wma-market-lake", doubt="Only some of the roads are closed, and the department’s page does not name them."),
    # ---- Colorado: areas of regulation W-9 that had no row yet
    co("basalt", ["Basalt SWA", "Basalt SWA - Schuck Unit"], "at Basalt", 12, "12-01", "07-15", "The rule excepts Christine Lake, the shooting range, and people who hunt turkeys in spring.", whom="everyone, with a few exceptions",
       loose="Christine Lake and the shooting range stay open, and we have no line around them."),
    co("dutch-gulch", "Dutch Gulch SWA", "southeast of Gunnison", 29, "03-01", "06-30", "Going through on the county road and on the roads that lead to BLM’s roads stays allowed.", loose="The roads that lead to BLM’s roads stay open for going through, and the rule does not name them."),
    co("colorow-mountain", "Colorow Mountain SWA", "west of Meeker", 23, "02-01", "04-30"),
    co("dome-rock", "Dome Rock SWA", "beside Mueller State Park", 28, "12-01", "07-15", "The closed part lies south of the Dome Rock Trail and west of the Sand Creek Trail; the Dome Rock Trail itself is closed west of Jack Rabbit Lodge.", what="part of it is closed to the public, on foot too,",
       doubt="Only a part is closed: south of the Dome Rock Trail, west of the Sand Creek Trail, and that trail west of Jack Rabbit Lodge."),
    co("granby-ranch", "Granby Ranch (Conservation Easement)", "along the Fraser River south of Granby", 33, "11-15", "04-14", "The gazebo and its trail stay open.", title="Granby Ranch Conservation Easement", loose="The gazebo and its trail stay open, and we have no line for them."),
    co("miller-ranch", "Miller Ranch SWA", "northwest of Gunnison", 49, "03-01", "06-30"),
    co("pikes-peak", "Pikes Peak SWA", "southwest of Pikes Peak", 55, "04-01", "07-15"),
    co("ralston-creek", "Ralston Creek SWA", "northwest of Golden", 58, "02-01", "06-14"),
    co("upper-red-cliff", "Upper Red Cliff Ranch SWA", "in the Wet Mountains", 70, "12-01", "04-30", "The rule excepts licensed hunters with one companion.", whom="everyone but licensed hunters"),
    co("roaring-judy", "Roaring Judy SFU", "at Almont", 104, "12-01", "04-30", "Only the part east of Highway 135.", title="Roaring Judy State Fish Unit", what="its part east of Highway 135 is closed to the public, on foot too,", doubt="Only the part east of Highway 135 is closed."),
    co("rio-grande", "Rio Grande SWA", "east of Monte Vista", 59, "02-15", "07-15"),
    co("russell-lakes", "Russell Lakes SWA", "south of Saguache", 60, "02-15", "07-15"),
    co("sego-springs", "Sego Springs SWA", "east of La Jara", 63, "02-15", "07-15"),
    co("smith-reservoir", "Smith Reservoir SWA", "near Blanca", 65, "02-15", "07-15", what="its north and east shores are closed to the public, on foot too,", doubt="Only the north and east shores are closed, and the rule gives no line."),
    co("playa-blanca", "Playa Blanca SWA", "near Alamosa", 55, "02-15", "07-15"),
    co("tilman-bishop", "Tilman Bishop SWA", "on the Colorado River east of Grand Junction", 68, "03-15", "07-15"),
    co("orchard-mesa", "Orchard Mesa Wildlife Area", "at Grand Junction", 52, "03-15", "07-15"),
    co("horsethief-canyon", "Horsethief Canyon SWA", "on the Colorado River west of Fruita", 38, "03-15", "07-15", "The signs show where. The rule excepts people who hunt turkeys in spring.", doubt="It is closed where the signs say so, and the rule gives no line.", whom="everyone but spring turkey hunters"),
    co("elk-springs-ranch", "Elk Springs Ranch SWA", "near Elk Springs", 29, "03-01", "08-14"),
    co("escalante-east", ["Escalante SWA - Hamilton Tract", "Escalante SWA - Lower Roubideau Tract"], "west of Delta", 30, "03-15", "07-31", title="Escalante State Wildlife Area", what="its Hamilton and Lower Roubideau tracts are closed to the public, on foot too,"),
    co("wellington", ["Wellington SWA", "Wellington SWA - Schware Unit"], "near Wellington", 72, "03-15", "07-15", what="its Wellington and Schware units are closed to the public, on foot too,"),
    co("dan-noble", ["Dan Noble SWA - Greager Tract", "Dan Noble SWA - John Kane Tract"], "near Miramonte Reservoir", 26, "03-01", "05-15", title="Dan Noble State Wildlife Area", what="its Greager and John Kane tracts are closed to the public, on foot too,"),
    # ---- Colorado: rows written by hand before; only the closed roads are worked out here
    mend("adams", "12-01", "07-15"),
    mend("almont-triangle", "12-01", "04-30"),
    mend("beaver-creek", "08-15", "04-30", loose="The parking areas stay open for watching wildlife."),
    mend("billy-creek-bluemesa", "01-01", "04-30"),
    mend("billy-creek-uncompahgre", "01-01", "04-30"),
    mend("bodo", "12-01", "04-30", open=["Smelter Mountain Trail"]),
    mend("bosque-del-oso", "12-01", "04-30"),
    mend("centennial", "12-01", "06-30"),
    mend("cherokee-poudre", "09-01", "05-01"),
    mend("cherokee-northpark", "09-01", "05-01"),
    mend("cimarron", "01-01", "06-30"),
    mend("emerald-mountain", "12-01", "07-15"),
    mend("fish-creek", "12-01", "06-30"),
    mend("garfield-creek", "12-01", "07-15"),
    mend("georgetown", "12-01", "06-14", open=["Union Pass Trail"]),
    mend("gunnison", "12-01", "04-30", loose="The West Beaver Creek trail across its corner stays open, and our maps have no trail of that name."),
    mend("heckendorf-roaringfork", "08-15", "04-30", loose="The parking areas stay open for watching wildlife."),
    mend("heckendorf-fairplay", "08-15", "04-30", loose="The parking areas stay open for watching wildlife."),
    mend("higel", "02-15", "07-15"),
    mend("james-mark-jones", "01-01", "05-01"),
    mend("jensen-flattops", "01-01", "07-15"),
    mend("jensen-meeker", "01-01", "07-15"),
    mend("mount-evans", "01-01", "06-14"),
    mend("plateau-creek", "12-01", "04-30", loose="The shooting range stays open, and we have no line around it."),
    mend("red-mountain", "12-01", "04-14"),
]


def ask(url, **q):
    for k in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
                d = json.load(r)
            if "error" not in d:
                return d
            why = d["error"]
        except (OSError, ValueError) as e:
            why = e
        time.sleep(4 * (k + 1))
    raise SystemExit(f"{url}: {why}")


def fetch(st):
    """Every outline of a state, checked against the server's own count."""
    path, url = os.path.join(KEEP, st.lower() + "-0.geojson"), SOURCES[st][0]
    if os.path.exists(path) and "--again" not in sys.argv:
        with open(path) as f:
            return json.load(f)["features"]
    count = ask(url + "/query", where="1=1", returnCountOnly="true", f="json")["count"]
    ids, out = ask(url + "/query", where="1=1", returnIdsOnly="true", f="json")["objectIds"], []
    for i in range(0, len(ids), 100):
        out += ask(url + "/query", objectIds=",".join(map(str, ids[i:i + 100])), outFields="*", outSR=4326, returnGeometry="true", f="geojson")["features"]
    if not count or len(out) != count or any(not f.get("geometry") for f in out):
        raise SystemExit(f"{st}: the server has {count}, {len(out)} came")
    os.makedirs(KEEP, exist_ok=True)
    with open(path, "w") as f:
        json.dump({"type": "FeatureCollection", "features": out}, f)
    return out


def arg(n):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None


def unpack(d):
    """The roads of a square's routes.json, as unpack() in js/plan-worker.js: (name, class, line in degrees)."""
    import base64

    def numbers(text):
        v, k, out = 0, 1, []
        for b in base64.b64decode(text):
            v += (b & 127) * k
            k *= 128
            if b < 128:
                out.append(v)
                v, k = 0, 1
        return out
    sign = lambda v: -((v + 1) // 2) if v % 2 else v // 2
    raw, x, y, nodes = numbers(d["nodes"]), round(d["box"][0] * 1e5), round(d["box"][1] * 1e5), []
    for i in range(d["count"][0]):
        x, y = x + sign(raw[2 * i]), y + sign(raw[2 * i + 1])
        nodes.append((x, y))
    data, p, out, last = base64.b64decode(d["edges"]), 0, [], 0

    def number():
        nonlocal p
        v, k = 0, 1
        while True:
            b = data[p]
            p += 1
            v += (b & 127) * k
            k *= 128
            if b < 128:
                return v
    for _ in range(d["count"][1]):
        last += number()
        other, row, name = last + sign(number()), number(), number()
        number()                                            # the record
        p += 1                                              # the flags
        number()                                            # the length
        a, b = nodes[last], nodes[other]
        line = [a]
        for _ in range(number()):
            line.append((line[-1][0] + sign(number()), line[-1][1] + sign(number())))
        line.append(b)
        if len(set(line)) > 1:
            out.append((d["names"][name] or "", d["tags"][row][0], LineString([(u / 1e5, v / 1e5) for u, v in line])))
    return out


held = {}


def square(folder, id):
    key = folder, id
    if key not in held:
        path = os.path.join(folder, id + ".json")
        with open(path) as f:
            d = json.load(f)
        held[key] = unpack(d) if "edges" in d else [(f["properties"].get("name") or f["properties"].get("kind"), shape(f["geometry"]).buffer(0)) for f in d["features"]]
    return held[key]


def polygons(g):
    return [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and p.area]


def lines(g):
    return [l for l in getattr(g, "geoms", [g]) if l.geom_type == "LineString" and l.length]


def side(g, road, keep):
    """The part of g on one side of a road that runs through it. keep: a test for a piece."""
    kx = KY * math.cos(math.radians(g.centroid.y))
    cut = unary_union([l.buffer(6 / kx) for l in road])     # 6 m of road divide it; a gap in the line would leave one piece, which main() refuses
    return [p for p in polygons(g.difference(cut)) if keep(p)]


def strips(g, most, small):
    """Boxes [west, south, east, north] that lie wholly inside g, in rows: as high as possible while they still hold most of it."""
    w, s, e, n = g.bounds
    best = None
    for rows in (6, 9, 13, 18, 25, 34, 46, 60):
        h, out, got = (n - s) / rows, [], 0
        for i in range(rows):
            a, b = s + i * h, s + (i + 1) * h
            free = box(w, a, e, b).difference(g)
            blocked = sorted((q.bounds[0], q.bounds[2]) for q in getattr(free, "geoms", [free]) if not q.is_empty)
            x = w
            for lo, hi in blocked + [(e, e)]:
                if lo - x > small:
                    out.append([math.ceil(x * 1e4) / 1e4, math.ceil(a * 1e5) / 1e5, math.floor(lo * 1e4) / 1e4, math.floor(b * 1e5) / 1e5])      # rows of an even metre: gaps between them would leave out half of a road
                    got += (lo - x) * h
                x = max(x, hi)
        if best is None or got > best[0] * 1.02 and len(out) <= most:
            best = (got, out)
        if best[0] > 0.93 * g.area:
            break
    return [b for b in best[1] if b[0] < b[2] and b[1] < b[3]], best[0] / g.area if g.area else 0


def around(g):
    """Boxes that hold all of g: rows, a little higher than they must be."""
    w, s, e, n = g.bounds
    rows = max(1, min(9, round((n - s) / 0.012)))
    h, out = (n - s) / rows, []
    for i in range(rows):
        q = g.intersection(box(w, s + i * h, e, s + (i + 1) * h))
        spans = sorted((p.bounds[0], p.bounds[2]) for p in getattr(q, "geoms", [q]) if not p.is_empty)
        join = []
        for a, b in spans:
            if join and a - join[-1][1] < 0.004:
                join[-1][1] = max(join[-1][1], b)
            else:
                join.append([a, b])
        out += [[a, s + i * h, b, s + (i + 1) * h] for a, b in join]
    return [[math.floor(b[0] * 1e4 - 1) / 1e4, math.floor(b[1] * 1e4 - 1) / 1e4, math.ceil(b[2] * 1e4 + 1) / 1e4, math.ceil(b[3] * 1e4 + 1) / 1e4] for b in out]


def ring(r):
    out = []
    for x, y in r.coords:
        q = [round(x, 4), round(y, 4)]
        if not out or q != out[-1]:
            out.append(q)
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def PLACES():
    with open(os.path.join(ROOT, "layers", "permits.json")) as f:
        return json.load(f)["hikes"]


def holds(l, boxes):
    """Does the planner find this road in these boxes? It wants half of it in them, or a good stretch."""
    m = l.intersection(unary_union([box(*b) for b in boxes if box(*b).intersects(l)])).length
    return m > 0.55 * l.length and m * 95000 > 20 or m * 95000 > 250


def build(a, areas):
    if a.get("mend"):
        old = next(h for h in PLACES() if h["id"] == a["id"])
        a = {**a, "words": old["rules"][0][1], "name": a["id"]}
        found = [Polygon(p[0], p[1:]).buffer(0) for p in old["shape"]]
    else:
        url, key = SOURCES[a["st"]]
        found = [shape(f["geometry"]).buffer(0) for f in fetch(a["st"]) if f["properties"][key] in ([a["name"]] if isinstance(a["name"], str) else a["name"])]
    if not found:
        raise SystemExit(f"{a['id']}: no outline by the name {a['name']}")
    g = unary_union(found)
    if a.get("within"):                                     # only the ground in this box
        g = unary_union([p for p in polygons(g) if box(*a["within"]).contains(p)])
    kx = KY * math.cos(math.radians(g.centroid.y))
    near = [x["id"] for x in areas if "routes" in x["files"] and box(*x["box"]).intersects(g.buffer(0.002))]
    roads = [r for i in near for r in square(arg("--nets"), i) if r[2].intersects(g.buffer(0.0006))]
    if a.get("west_of") or a.get("south_of") or a.get("north_of"):
        name = a.get("west_of") or a.get("south_of") or a["north_of"]
        road = [l for n, _, l in roads if n == name]
        every = unary_union(road)

        def keep(p):                                        # the closed side: seen from a point of the piece, the road lies east (or north) of it
            q = p.representative_point()
            r = every.interpolate(every.project(q))
            return r.x > q.x if a.get("west_of") else r.y > q.y if a.get("south_of") else r.y < q.y
        pieces = side(g, road, keep)
        rest = [p for p in polygons(g) if not p.intersects(every)]
        if len(pieces) + len(rest) < 1 or sum(p.area for p in pieces) > 0.999 * g.area:
            raise SystemExit(f"{a['id']}: {name} does not divide it")
        g = unary_union(pieces)
    g = unary_union([p for p in polygons(g) if p.area * kx * KY > 4000])
    # The outline as it is told: about 10 m rough
    soft = unary_union(polygons(g.simplify(0.0001)))
    shape_ = [[ring(p.exterior)] + [ring(h) for h in p.interiors if Polygon(h).area * kx * KY > 20000] for p in polygons(soft)]
    shape_ = [p for p in shape_ if len(p[0]) > 3]
    told = unary_union([Polygon(p[0], [h for h in p[1:] if len(h) > 3]).buffer(0) for p in shape_])
    shape_ = [[r for r in p if len(r) > 3] for p in shape_]
    parts = around(unary_union([told] + [LineString(q) for p in shape_ for q in p]))
    whole = [f(b[i] for b in parts) for i, f in enumerate((min, min, max, max))]
    names = Counter()
    inside = {}
    for n, c, l in roads:
        m = l.intersection(g).length / l.length
        if m > 0.02:
            names[n] += m * l.length * 95000
            inside[n] = c
    a = dict(a)
    if a.get("mend") and old.get("clear"):                  # the roads that the row already leaves out stay open
        free = unary_union([LineString(l).buffer(20 / kx) for l in old["clear"]])
        a["open"] = a.get("open", []) + [n for n in names if n and n not in a.get("open", []) and sum(l.intersection(free).length for m, _, l in roads if m == n) > 0.6 * sum(l.length for m, _, l in roads if m == n)]
    listed = set(a.get("roads", [])) | set(a.get("through", [])) | set(a.get("open", [])) | set(a.get("ways", []))
    if a.get("auto") and a["who"] == "all":                 # a closure for everybody: highways go on through, a road with a name may, a track or trail of the place does not
        a["open"] = a.get("open", []) + [n for n in names if n and n not in listed and inside[n] in ("motorway", "trunk", "primary", "secondary")]
        a["through"] = a.get("through", []) + [n for n in names if n and n not in listed and n not in a["open"] and (inside[n] not in ("track", "path", "footway", "cycleway", "bridleway", "steps", "service") or inside[n] == "track" and AGENCY.search(n))]
        a["roads"] = a.get("roads", []) + [n for n in names if n and n not in listed and n not in a["open"] and n not in a["through"]]
        listed = set(names)
        print(f"  {a['id']}: closed {a['roads']}; may stay open {a['through']}; open {a['open']}")
    elif a.get("auto"):                                     # a closure for motor vehicles alone: every named road in it that is not one of a county or forest
        a["roads"] = [n for n in names if n and n not in listed and inside[n] == "track" and not AGENCY.search(n)]
        a["through"] = a.get("through", []) + [n for n in names if n and n not in listed and (inside[n] not in ("track", "path", "footway", "cycleway", "bridleway", "steps") or inside[n] == "track" and AGENCY.search(n))]
        listed = set(names)
    for n, m in names.items():
        if n and n not in listed and m > 60:
            print(f"  {a['id']}: {n} [{inside[n]}] {m / 1000:.1f} km runs in it and is in none of the lists")
    for n in listed:
        if n not in names and n not in a.get("open", []) and not a.get("auto"):
            print(f"  {a['id']}: {n} does not run in it")
    # What the planner leaves out: 50 m inside the outline (Wyoming calls its lines good to 1:100,000, about 50 m on the ground), 25 m from the roads that stay or may stay open, also those without a name that are no track or path
    big = ("motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "motorway_link", "trunk_link", "living_street")
    # A road without a name: one that comes in and goes out again (or on to other ground inside) may stay open; one that ends in the area is a road of the area
    loose, lasting = [l for n, c, l in roads if not n and c in big], []
    for net in polygons(unary_union([l.buffer(0.00002) for l in loose])) if loose else []:
        crossings = net.intersection(g.boundary)
        if len(getattr(crossings, "geoms", [crossings])) > 1:
            lasting += [l for l in loose if l.intersects(net) and l.intersects(g)]
    beside = [l for n, c, l in roads if n in a.get("through", []) or n in a.get("open", [])] + lasting
    flat = lambda q, back=False: affinity.scale(q, 1 / kx if back else kx, 1 / KY if back else KY, origin=(0, 0))
    inner = flat(flat(g).buffer(-50).difference(unary_union([flat(l).buffer(25) for l in beside]) if beside else Polygon()), True)
    exact = a["st"] != "WY" and not lasting                 # the other states' outlines are drawn from land records: the planner may go by them as they are
    boxes, share = strips(inner, 90, 0.0004) if not a.get("doubt") and not inner.is_empty else ([], 0)
    days, wheels = [a["first"], a["last"]], a["who"]
    title = a["words"].split(":")[0].split(",")[0].replace("The upper part of ", "")
    shut = []
    if a.get("doubt") and any(n not in a.get("open", []) and l.intersection(told).length > 0.55 * l.length for n, c, l in roads):
        shut.append({"name": title, "who": wheels, "days": days, "shape": 1, "unsure": a["doubt"], **({"not": a["open"]} if a.get("open") else {})})
    elif boxes and any((not n and l not in lasting or n in a.get("roads", [])) and (l.intersection(told).length > 0.55 * l.length if exact else holds(l, boxes)) for n, c, l in roads):
        where = {"shape": 1} if exact else {"in": boxes}
        shut.append({"name": title, "who": wheels, "days": days, **where, "on": ([] if a.get("loose") else ["no name"]) + a.get("roads", [])})
        if a.get("loose"):
            shut[-1:] = ([shut[-1]] if a.get("roads") else []) + [{"name": title, "who": wheels, "days": days, **where, "on": ["no name"], "unsure": a["loose"]}]
    may = "The rule closes the area and does not say whether this road through it stays open."
    if a.get("through"):
        shut.append({"name": title, "who": wheels, "days": days, "shape": 1, "on": a["through"], "unsure": may})
    if lasting and not a.get("doubt"):                      # boxes along these roads, inside the outline
        along = flat(unary_union([flat(l).buffer(24) for l in lasting]).intersection(flat(g).buffer(-10)), True)
        bits = [b for b in strips(flat(flat(g).buffer(-20), True), 60, 0.0004)[0] if box(*b).intersects(along)]
        if bits and any(holds(l, bits) for l in lasting):
            shut.append({"name": title, "who": wheels, "days": days, "in": bits, "on": ["no name"], "unsure": may})
    if a.get("december"):
        shut.append({"name": title + ", in December", "who": ["foot", "bicycle"], "days": ["12-01", "12-31"], "in": boxes, "on": ["no name"] + a.get("roads", []), "unsure": "In December the part with signs is for people who hunt waterfowl, on foot."})
    # for tools/check_rows.py: why two closures of one name here are right
    noname = {bool(s.get("unsure")) for s in shut if "no name" in s.get("on", [])}
    pair = a.get("twin") or any(x.get("twin") == a["id"] for x in AREAS)
    fine = {"fine": {"clash": "people and vehicles have their own days here"}} if pair else {"fine": {"clash": "unnamed roads that end here are closed, those that go through only warn"}} if len(noname) > 1 else {}
    if a.get("mend"):
        print(f"{a['id']}: {near}, {len(boxes)} boxes hold {share:.0%}, {len(shut)} closures")
        return {**{k: v for k, v in old.items() if k != "fine"}, "water": 1, "shut": shut or old["shut"], **fine}
    kinds = Counter()
    for i in [x["id"] for x in areas if "land" in x["files"] and box(*x["box"]).intersects(g)]:
        for n, q in square(arg("--land"), i):
            if q.intersects(g):
                kinds[n] += q.intersection(g).area / g.area
    land = [n for n, m in kinds.most_common() if n and m >= 0.02]
    if not a["area"]:                                       # the square that holds most of it
        a["area"] = max((x for x in areas if "routes" in x["files"]), key=lambda x: box(*x["box"]).intersection(g).area)["id"]
    row = {"id": a["id"], "area": a["area"], "names": ["*"], "box": whole, "parts": parts, "shape": shape_}
    clear = [l for n, _, l in roads if n in a.get("open", [])]
    if clear:
        room = box(*whole).buffer(0.0015)
        row["clear"] = [[[round(x, 5), round(y, 5)] for x, y in q.simplify(0.00003).coords] for l in clear for q in lines(l.intersection(room))]
        row["clear"] = [l for l in row["clear"] if len(l) > 1 and l[0] != l[-1]]
        if a.get("clearfor"):
            row["clearfor"] = a["clearfor"]
    row["rules"] = [["Closed", a["words"], *days]]
    row.update(by=BY[a["st"]], link=a["link"], **({"more": a["more"]} if a["more"] else {}), read=a.get("read", READ), ride=1)
    if wheels == "all":
        row["foot"] = row["water"] = 1          # a tap on a creek or lake in it is told too
    else:
        row["lines"] = 1
        if a.get("twin"):                       # the same ground as the other one
            row["water"] = 1
    if a.get("whom"):
        row["whom"] = a["whom"]
    if land:
        row["land"] = land
    if a.get("twin"):
        row["twin"] = a["twin"]
    if a.get("aside"):
        row["aside"] = a["aside"]
    row["alert"] = [[a["alert"], *days]]
    if wheels == "all":
        row["alertfor"] = ["foot", "bicycle"]
    row["shut"] = shut or "Not in our roads: the planner has no road or trail in the closed ground but those that stay open. The trip says the words where it comes near."
    row.update(fine)
    size = len(json.dumps(row, ensure_ascii=False))
    print(f"{a['id']}: {near}, {len(boxes)} boxes hold {share:.0%}, {len(parts)} parts, {size / 1000:.1f} KB, land {land}")
    if "-v" in sys.argv:
        print("   ", "; ".join(f"{n or '(no name)'} [{inside[n]}] {m / 1000:.1f}" for n, m in names.most_common()))
    return row


def main():
    want = {x for x in sys.argv[1:] if any(x == a["id"] for a in AREAS)}
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        areas = json.load(f)
    rows = {a["id"]: build(a, areas) for a in AREAS if not want or a["id"] in want}
    path = os.path.join(ROOT, "layers", "permits.json")
    with open(path) as f:
        text = f.read().split("\n")
    line = lambda r: json.dumps(r, ensure_ascii=False)
    start = next(i for i, l in enumerate(text) if '"hikes": [' in l)
    left, last = dict(rows), None
    for i in range(start, len(text)):
        m = re.match(r'\{"id": "([a-z0-9-]+)"', text[i])
        if m and m.group(1) in left:
            text[i] = line(left.pop(m.group(1))) + ("," if text[i].rstrip().endswith("},") else "")
        if m:
            last = i
    if left:                                                # new ones behind the last row
        text[last] = text[last].rstrip(",") + ","
        text[last + 1:last + 1] = [line(r) + "," for r in left.values()]
        text[last + len(left)] = text[last + len(left)].rstrip(",")
    d = json.loads("\n".join(text))
    text[0] = re.sub(r'"count": \d+', f'"count": {len(d["hikes"])}', text[0])
    if json.loads("\n".join(text))["count"] != len(d["hikes"]):
        raise SystemExit("the count did not go in")
    with open(path, "w") as f:
        f.write("\n".join(text))
    print(f"{len(rows)} rows written, {len(left)} of them new; {len(d['hikes'])} places in all")


if __name__ == "__main__":
    main()
