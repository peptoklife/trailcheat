"""Write layers/names.json: the landmarks of every area (towns, lakes, summits, campgrounds and so on), so Search knows them all
over the map without loading every area's full list of names, and layers/towns.json: only the towns, small, which Search reads
first. The small famous.json list pairs with towns.json. Run it after the areas are built.

    python3 tools/build_names.py
"""
import json
import math
import os
import re
from collections import Counter
from pathlib import Path

import areas
import build_first
import build_sizes
import old_names
import roads
import storage
from trail_names import KIND, lines, plain

KINDS = {"Town or place", "Wilderness", "Lake", "Reservoir", "Summit", "Gap", "Range", "Falls", "Campground, trailhead or site",
         "Arch", "Pillar", "Glacier", "Island", "Beach", "Park",
         "4x4 road or trail (jeep, UTV)", "Rough road (street-legal vehicles)", "Motorcycle trail", "ATV trail", "Bicycle trail", "Bicycle and motorcycle trail"}      # well-known trails, data/trail_names.json


# Public destinations not yet in the trail catalog. Only index actual place
# rows, never manufacture a point from the destination name.
DESTINATIONS = {
    "Rubicon Trail", "Abrams Falls", "Grotto Falls", "Trillium Gap Trail", "Laurel Falls",
    "Rainbow Falls", "Alum Cave Trail", "Chimney Tops", "Forney Ridge Trail", "Charlies Bunion",
    "Appalachian Trail", "Ramsey Cascades", "Roaring Fork Motor Nature Trail", "Bearwallow",
    "Big Coal River", "Braveheart", "Buffalo Mountain", "Cabwaylingo", "Devil Anse", "Indian Ridge",
    "Ivy Branch", "Pinnacle Creek", "Pocahontas", "Rockhouse", "Tornado", "Warrior", "Dickey Bell",
    "Dutch John", "Falls Dam", "Rocky Mountain Loop", "Slab Pile", "Wolf Den",
    "Uwharrie National Recreation Trail", "Angleworm", "Powwow", "Border Route", "Eagle Mountain",
    "Brule Lake", "Caribou Rock", "Kekekabic", "Sioux-Hustler", "Herriman Lake",
    "Superior Hiking Trail", "Cadillac North Ridge", "Cadillac South Ridge", "Jordan Pond Path",
    "Ocean Path", "Beehive Loop", "Gorham Mountain Loop", "Precipice", "Jordan Cliffs",
    "North Bubble", "South Bubble", "Bubble Rock", "Gorge Path", "Deep Creek Trail",
    "Natural Bridge Road", "Eagle Mountain Trail", "Hidden Valley", "Echo Canyon",
    "Mist Trail", "Alpine Loop", "Navajo Loop", "Queens Garden", "Black Bear Pass",
    "Engineer Pass", "Ophir Pass", "Imogene Pass", "The Narrows", "Angels Landing",
    "Laurel Falls Trail", "Rainbow Falls Trail", "Ramsey Cascades Trail", "Chimney Tops Trail", "Boogerman Trail", "Andrews Bald", "Gregory Bald", "Kuwohi", "Mount Le Conte",
    "Rich Mountain Loop Trail", "Looking Glass Rock Trail", "Art Loeb Trail", "Graveyard Fields Loop Trail", "Black Balsam Knob", "Moore Cove Trail", "Craggy Pinnacle Trail",
    "Mountains-to-Sea Trail", "Mount Mitchell", "Shining Rock", "Linville Gorge", "Table Rock Summit Trail", "Hawksbill Trail", "Shortoff Trail", "Roan High Knob",
    "Grandfather Mountain", "Windrock Park", "Royal Blue", "Frozen Head", "Max Patch Mountain", "Max Patch Short Loop", "Lovers Leap Ridge", "Old Rag Mountain", "Whiteoak Canyon Trail", "Dark Hollow Falls Trail",
    "Hawksbill", "Stony Man Trail", "Rose River Loop Trail", "Overall Run Trail", "Bearfence Mountain", "Crabtree Falls", "Humpback Rocks", "Strickler Knob", "Cumberland Trail",
    "Gray's Arch", "Gray's Arch Trail", "Auxier Ridge", "Auxier Ridge 204", "Rough Trail", "Courthouse Rock", "Chimney Top Rock", "Sky Bridge", "Double Arch Trail", "Sheltowee Trace",      # Kentucky
    "Golden Bar", "Franconia Ridge", "Tuckerman Ravine", "Tuckerman Ravine Trail", "Mount Washington", "Half Dome", "Clouds Rest",
    "Lighthouse Trail", "Lone Star Hiking Trail", "Lost Mine Trail", "South Rim Trail", "Window Trail", "Emory Peak Trail", "Santa Elena Canyon Trail", "Boquillas Canyon Trail",      # Texas
    "Closed Canyon Trail", "Guadalupe Peak Trail", "McKittrick Canyon Trail", "Devil's Hall Trail", "Turkey Pass Trail", "Aztec Caves Trail", "Ron Coleman Trail",
    "Lake Ouachita Vista Trail", "Caddo Bend Trail", "Ouachita National Recreation Trail", "Buffalo River Trail", "Lost Valley Trail", "Whitaker Point Trail", "Hemmed-In-Hollow Trail",      # Arkansas
    "Observation Point", "Mount Whitney", "John Muir Trail", "Pacific Crest Trail", "Tahoe Rim Trail",
}
# A name can also belong to a street, lake or other mountain elsewhere.
# Prefer these documented destinations for visitors searching from far away.
PREFERRED = {
    "animas": {"Alpine Loop", "Engineer Pass", "Imogene Pass", "Ophir Pass"},
    "zion": {"The Narrows", "Observation Point", "Angels Landing", "West Rim Trail"},
    "whitemountains": {"Mount Washington", "Franconia Ridge", "Franconia Ridge Trail", "Tuckerman Ravine", "Tuckerman Ravine Trail"},
    "panguitch": {"Queens Garden", "Queens Garden Trail", "Thors Hammer"},
    "maggievalley": {"Alum Cave Trail", "Laurel Falls Trail", "Rainbow Falls Trail", "Chimney Tops Trail", "Kuwohi", "Mount Le Conte", "Charlies Bunion"},
    "asheville": {"Looking Glass Rock Trail", "Art Loeb Trail", "Graveyard Fields Loop Trail", "Black Balsam Knob", "Mount Mitchell"},
    "bannerelk": {"Brown Mountain", "Linville Gorge", "Table Rock Summit Trail", "Hawksbill Trail"},
    "royalblue": {"Windrock Park", "Frozen Head", "Cumberland Trail"},
    "sundquist": {"Royal Blue"},
    "loganwv": {"Bearwallow, Hatfield-McCoy trails", "Devil Anse, Hatfield-McCoy trails", "Rockhouse, Hatfield-McCoy trails", "Pinnacle Creek, Hatfield-McCoy trails"},
    "welchwv": {"Warrior, Hatfield-McCoy trails"},
    "bramwell": {"Indian Ridge, Hatfield-McCoy trails", "Pocahontas, Hatfield-McCoy trails"},
    "cabwaylingo": {"Buffalo Mountain, Hatfield-McCoy trails", "Cabwaylingo State Forest"},
    "strasburg": {"Signal Knob", "Overall Run Trail"},
    "hotspringsnc": {"Max Patch Mountain", "Max Patch Short Loop"},
    "wintergreen": {"Humpback Rocks Trail"},
    "redrivergorge": {"Grays Arch", "Auxier Ridge", "Rough Trail", "Courthouse Rock", "Chimney Top Rock", "Sky Bridge", "Natural Bridge"},
    "mcafeeknob": {"McAfee Knob", "Dragons Tooth", "Tinker Cliffs", "Cascades Trail"},
    "graysonva": {"Grayson Highlands State Park", "Mount Rogers", "Virginia Creeper Trail", "Whitetop Mountain"},
    "canaanwv": {"Dolly Sods Wilderness", "Seneca Rocks", "Spruce Knob", "Blackwater Falls", "Bear Rocks"},
    "watergap": {"Mount Tammany", "Mount Tammany Trail", "Mount Minsi", "Sunfish Pond", "Dunnfield Creek Trail"},
    "dingmans": {"Dingmans Falls", "Raymondskill Falls", "Buttermilk Falls Trail", "High Point", "McDade Recreational Trail", "Van Campens Glen Trail"},
    "poconos": {"Bushkill Falls", "Bruce Lake Trail"},
    "potomac": {"Billy Goat Trail, Section A", "Billy Goat Trail, Section B", "Billy Goat Trail, Section C", "C&O Canal Towpath", "Capital Crescent Trail", "Great Falls Park", "Matildaville Trail", "Difficult Run Trail"},
    "bigsouthfork": {"Twin Arches", "Twin Arches Loop Trail", "Honey Creek Loop Trail", "Angel Falls Trail", "Hidden Passage Trail", "Hazard Cave Trail"},
    "cumberlandgap": {"The Pinnacle", "Pinnacle Overlook Trail", "Tri-State Peak", "White Rocks", "Hensley Settlement Trail", "Sand Cave Trail", "Ridge Trail"},
    "landbetweenlakes": {"Turkey Bay OHV Area", "North South Trail", "Golden Pond", "Fort Donelson National Battlefield"},
    "mammothcave": {"Mammoth Cave National Park", "Sal Hollow Trail", "Cedar Sink Trail", "Mammoth Cave Railroad Bike and Hike Trail", "Nolin Lake State Park"},
    "shawnee": {"Garden of the Gods", "Garden Of The Gods Recreation Area", "Garden of the Gods Wilderness", "Rim Rock Trail", "Bell Smith Springs", "River to River Trail", "Sahara Woods OHV Trails"},
    "cuyahoga": {"Cuyahoga Valley National Park", "Brandywine Falls", "Ledges Trail", "Towpath Trail", "Blue Hen Falls"},
    "indianadunes": {"Indiana Dunes National Park", "Indiana Dunes State Park", "Cowles Bog Trail", "Mount Baldy", "Dune Ridge Trail"},
    "littleriver": {"Little River Canyon National Preserve", "Little River Falls", "DeSoto State Park", "DeSoto Falls", "Buck's Pocket OHV Trail"},
    "bigcypress": {"Big Cypress National Preserve", "Bear Island ORV Trails, Big Cypress", "Gator Hook Trail", "Concho Billie Trail", "Fire Prairie Trail", "Shark Valley Loop Road", "Everglades City"},
    "everglades": {"Everglades National Park", "Flamingo", "Anhinga Trail", "Snake Bight Trail", "Rowdy Bend Trail", "Long Pine Key Campground", "Coastal Prairie Trail"},
    "tallulah": {"Tallulah Gorge State Park", "Chattooga River Trail", "Black Rock Mountain State Park", "Rabun Bald", "Whitewater Falls"},
    "southcumberland": {"Fiery Gizzard Trail", "Greeter Falls Trail", "Stone Door Trail", "Savage Gulf State Park"},
    "cloudland": {"Cloudland Canyon State Park", "Foster Falls", "West Rim Loop Trail", "Raccoon Mountain Trail"},
    "kinzua": {"Kinzua Bridge State Park", "Kinzua Sky Walk", "Allegany State Park", "Rimrock Overlook"},
    "warrenpa": {"Hearts Content Trail", "Minister Creek Trail", "Rocky Gap ATV Main Loop"},
    "marienville": {"Cook Forest State Park", "Marienville Bike"},
    "ridgway": {"Marienville ATV", "Timberline ATV Trailhead"},
    "pinecreek": {"Pine Creek Gorge", "Pine Creek Rail Trail", "Leonard Harrison State Park", "Colton Point State Park", "West Rim Trail"},
    "slaterun": {"Black Forest Trail", "Golden Eagle Trail", "Hyner View State Park"},
    "medora": {"Maah Daah Hey 7001", "Buffalo Gap 7010", "Wind Canyon Trail", "Petrified Forest Loop Trail", "Painted Canyon Trail"}, "thronorth": {"Caprock Coulee Trail", "Achenbach Trail", "Buckhorn Trail", "Long X 8002"},
    "catskills": {"Kaaterskill Falls", "Devil's Path", "Slide Mountain", "Escarpment Trail", "Overlook Mountain", "Hunter Mountain", "Giant Ledge", "Ashokan Rail Trail"},
    "bearmountain": {"Harriman State Park", "Bear Mountain", "Bear Mountain State Park", "Anthonys Nose", "Breakneck Ridge", "Storm King Mountain", "Ramapo-Dunderberg Trail"},
    "shawangunks": {"Lake Minnewaska", "Awosting Falls", "Gertrude's Nose Trail", "Bonticou Crag", "Lake Awosting"},
    "capecod": {"Cape Cod Rail Trail", "Great Island Trail", "Atlantic White Cedar Swamp", "Nauset Marsh", "Nickerson State Park", "Race Point"},
    "rickettsglen": {"Ricketts Glen State Park", "Falls Trail", "Ganoga Falls", "Worlds End State Park", "Loyalsock Trail"},
    "snowshoe": {"Snowshoe Mountain", "Greenbrier River Trail", "Cranberry Wilderness", "Cass Scenic Railroad State Park"},
    "crabtreefalls": {"Crabtree Falls Trail", "The Priest", "Natural Bridge", "Devils Marbleyard Trail"},
    "massanutten": {"Old Rag Mountain", "Hawksbill", "Stony Man Trail", "Dark Hollow Falls Trail", "Rose River Loop Trail"},
    "uwharrie": {"Dickey Bell OHV", "Dutch John OHV", "Falls Dam OHV", "Daniel OHV", "Wolf Den OHV", "Rocky Mt. Loop OHV", "Badin Lake"},
    "tahoe": {"Rubicon Trail", "Tahoe Rim Trail"},
    "yosemite": {"John Muir Trail", "Half Dome", "Clouds Rest", "Mist Trail"},
    "highuintas": {"Kings Peak"},
    "rubylake": {"Ruby Lake"},
    "deeth": {"Angel Lake"},
    "truckee": {"Mount Rose"},
    "glenwood": {"Hanging Lake"},
    "frisco": {"Grays Peak"},
    "fraser": {"Dream Lake", "Chasm Lake"},
    "roaringfork": {"Independence Pass"},
    "packwood": {"Spirit Lake"},
    "mountbaker": {"Mount Baker"},
    "northbend": {"Lake Serene", "Bridal Veil Falls"},
    "rosslake": {"Ross Lake"},
    "alvord": {"Steens Mountain"},
    "jackson": {"Jenny Lake", "Delta Lake", "Bradley Lake", "Lake Solitude", "Jackson Lake"},
    "glacier": {"Iceberg Lake", "Avalanche Lake"},
    # Ontario
    "wawa": {"Orphan Lake Trail", "Nokomis Trail", "Peat Mountain Trail", "Coastal Trail", "Old Woman Bay"},
    "agawa": {"Coastal Trail", "Agawa Rock Pictographs Trail", "Edmund Fitzgerald Trail", "Pancake Bay Provincial Park"},
    "searchmont": {"Towab Trail"},
    "sleepinggiant": {"Top of the Giant Trail", "Kabeyun Trail", "Sea Lion Trail", "The Sleeping Giant"},
    "kakabeka": {"Mountain Portage Trail", "Kakabeka Falls"},
    "ouimet": {"Ouimet Canyon Trail"},
    "sudbury": {"Lake Laurentian Loop"},
    "restoule": {"Fire Tower Trail"},
    "wawanorth": {"Wawa"},
    "marathon": {"Pic Island Overlook Trail", "Hattie Cove"},
    "pukaskwa": {"Coastal Hiking Trail"},
    "temagami": {"Maple Mountain Trail", "Lake Temagami"},
    "temagamieast": {"Temagami", "White Bear Forest Conservation Reserve", "Caribou Mountain"},
    "toronto": {"Rouge National Urban Park", "Mast Trail", "Vista Trail"},
    "york": {"Oak Ridges Trail", "Rouge National Urban Park"},
    "bancroftsouth": {"Petroglyphs Provincial Park", "Silent Lake Provincial Park", "Hastings Heritage Trail"},
    "bancroft": {"Hastings Heritage Trail", "Bancroft"},
    "bonecho": {"Cliff-Top Trail", "Mazinaw Rock", "Abes and Essens Lakes Trail", "K & P Trail"},
    "parrysound": {"Seguin Recreational Trail", "Muskiig Trail", "Rose Point Recreational Trail", "Park-To-Park Trail"},
    "kincardine": {"Bruce County Rail Trail"},
    "algonquin": {"Track and Tower Trail", "Mizzy Lake Trail", "Centennial Ridges Trail", "Lookout Trail", "Booth's Rock Trail", "Western Uplands Backpacking Trail", "Highland Backpacking Trail", "Algonquin Logging Museum Trail"},
    "barroncanyon": {"Barron Canyon Trail", "High Falls Trail"},
    "huntsvilleon": {"Stubb's Falls Trail", "Big Bend Lookout Trail", "Seguin Recreational Trail"},
    "haliburton": {"Haliburton County Rail Trail", "Victoria Rail Trail Corridor", "Somerville Tract"},
    "calabogie": {"K & P Trail", "Eagles Nest Lookout", "Ottawa Valley Recreational Trail - Algonquin Trail"},
    "tobermory": {"Bruce Trail", "The Grotto", "Georgian Bay Trail", "Marr Lake Trail", "Flowerpot Island"},
    "lionshead": {"Bruce Trail", "Lion's Head"},
    "killarney": {"La Cloche Silhouette Trail", "The Crack Trail", "Recollet Falls Trail"},
    "killarneywest": {"Cup and Saucer", "La Cloche Silhouette Trail"},
    "kingston": {"Rideau Trail", "Cataraqui Trail", "K & P Trail"},
    "perthon": {"Rideau Trail", "Cataraqui Trail", "Slide Lake Trail", "Ottawa Valley Recreational Trail"},
    "niagara": {"Bruce Trail", "Niagara Glen Nature Reserve"},
    "ganaraska": {"Ganaraska", "Ganaraska Forest"},
    "ottawa": {"Rideau Trail", "Mer Bleue Bog Trail", "Larose Forest", "Prescott-Russell Recreational Trail"},
    "ottawawest": {"Ottawa Valley Recreational Trail", "Rideau Trail", "Fitzroy Provincial Park"},
    "hamilton": {"Bruce Trail", "Crawford Lake", "Rattlesnake Point", "Dundas Valley", "Elora Gorge"},
    "collingwood": {"Bruce Trail", "Georgian Trail", "Awenda Provincial Park", "Wasaga Beach Provincial Park", "Beausoleil Island"},
    "monocliffs": {"Bruce Trail", "Mono Cliffs Provincial Park", "Grey County CP Rail Trail", "Hockley Valley"},
    "sandbanks": {"Millennium Trail", "Sandbanks Provincial Park"},
    "longpoint": {"Long Point Provincial Park", "Turkey Point Provincial Park", "Hamilton to Brantford Rail Trail", "Bruce Trail"},
    "pinery": {"Pinery Provincial Park", "Nipissing Trail"},
    "rossport": {"Casque Isles Hiking Trail", "Rainbow Falls Provincial Park", "Aguasabon Falls"},
    "quetico": {"Quetico Provincial Park", "French Falls", "Pines Hiking Trail"},
    "northumberland": {"Northumberland Forest Trails", "Hastings Heritage Trail"},
    "redrocknv": {"Calico Tanks Trail", "Calico Hills Trail", "Turtlehead Peak Trail", "Ice Box Canyon Trail", "Keystone Thrust Trail", "Pine Creek Canyon Trail", "La Madre Spring Trail",
                  "Cathedral Rock Trail", "Mary Jane Falls Trail", "Upper Bristlecone Trail", "Red Rock Scenic Drive", "Cottonwood Pass", "Red Rock Canyon National Conservation Area"},
    "valleyoffire": {"Logandale Trails", "Old Arrowhead Road", "Rainbow Vista Trail", "Elephant Rock Trail", "Valley of Fire State Park"},
    "showlow": {"Maverick OHV Trail", "Los Burros Trail", "Country Club Trail", "Panorama Trail"},
    "sunriseaz": {"West Baldy Trail #94", "East Baldy Trail #95", "Railroad Grade Trail", "Thompson Trail"},
    "alpineaz": {"Escudilla National Recreation Trail #308", "Bear Wallow Trail"},
    "grandcanyon": {"Bright Angel Trail", "South Kaibab Trail", "North Kaibab Trail", "Hermit Trail"},
    "lakepleasant": {"Toms Thumb Trail", "Camelback Mountain", "Piestewa Peak"}, "phoenix": {"South Mountain Park"}, "superstitions": {"Peralta Canyon Trail", "Siphon Draw Trail"}, "mountlemmon": {"Romero Trail"},
    "cedropeak": {"La Luz 05137"}, "robledo": {"Dripping Springs Trail", "Organ Needle Trail"}, "lakehavasu": {"Crack-In-The-Mountain-Trail (Yellow)"},
    "lakemead": {"Hoover Dam", "Arizona Hot Springs", "Gold Strike Hot Springs", "Goldstrike Canyon", "Historic Railroad Trail", "Liberty Bell Arch", "River Mountains Loop", "Nellis Dunes Recreation Area", "Lake Mead"},
    "page": {"Horseshoe Bend Trail", "Horseshoe Bend Overlook", "Cathedral Wash Trail", "Spencer Trail", "Lower Antelope Canyon Trail", "Upper Antelope Canyon"},
    "ironwood": {"Hunter Trail", "Sunset Vista Trail"}, "tucsonmountains": {"Hugh Norris Trail", "King Canyon Trail", "Sendero Esperanza Trail", "Valley View Trail", "Signal Hill Trail"},
    "cochise": {"Cochise 279", "Slavin Gulch 332"}, "petrifiedforest": {"Blue Mesa", "Crystal Forest Trail", "Giant Logs Trail"},
    "chaco": {"Pueblo Alto Loop Trail", "Penasco Blanco Trail", "Bisti Trail", "South Mesa Trail"}, "jean": {"Jean Dry Lake", "Roach Dry Lake", "Teutonia Peak Trail"},
    "goldbutte": {"Gold Butte National Monument"}, "safford": {"Hot Well Dunes Recreation Area"}, "sandmountain": {"Sand Mountain Recreation Area"},
    "williamsaz": {"Kendrick Mountain Trail", "Bill Williams Trail #21"}, "heberaz": {"General Crook Trail #140", "Military Sinkhole Trail 179"}, "kingman": {"Moss Wash OHV Trail", "Aspen Peak"},
    "organpipe": {"Ajo Mountain Drive", "Bull Pasture Trail", "Estes Canyon Trail", "Arch Canyon Trail"}, "kofa": {"Palm Canyon Trail T300", "Signal Peak Trail"},
    "globe": {"Sixshooter Canyon 197", "Icehouse Canyon Trail"}, "ruby": {"Atascosa Trail", "Sycamore Canyon 40", "Red Spring"}, "torc": {"Hillsboro Peak Bypass Trail #412"},
    "elmalpais": {"Zuni-Acoma Trail", "The Narrows Rim Trail", "El Calderon Loop Trail", "Headland Trail"}, "gallup": {"Pyramid Rock Trail", "Church Rock Loop", "Large loop of the High Desert Trail System"},
    "mescalerosands": {"Mescalero Sands North Dune OHV Area"},
    "clifton": {"Catwalk 207", "Catwalk"}, "ratonnm": {"Crater Rim Trail", "Lake Maloya Trail", "Opportunity Trail"}, "carrizozo": {"Lava Flow Nature Trail"}, "lakemohave": {"Grapevine Canyon Trail", "Christmas Tree Pass"},
    "fortcraig": {"Canyon National Recreation Trail T300", "Chupadera Wilderness National Recreation Trail T100"}, "deming": {"Aden Hills OHV Area", "Thunder Egg Trail"}, "haystacknm": {"Haystack Mountain OHV Area"},
    "moab": {"White Rim Road", "Hidden Valley", "Slickrock", "Elephant Hill", "Dead Horse Point",
             "Looking Glass Road", "Yellow Circle Road", "Big Indian Road",
             "Hatch Point Road", "Lockhart Road", "North Flats Road", "Rustlers Road",
             "Falls Missile", "Black Ridge To Kane Creek", "Buck Canyon Overlook Trail",
             "Elephant Canyon", "Gooseberry Canyon", "Moonflower Canyon", "Turret Arch",
             "North Window", "Windows Loop", "Upheaval Dome", "Grand View Rim",
             "Cave Trail", "Hamburger Rock Campsite Road", "White Knuckle Bypass Trail",
             "Black Canyon Overlook", "Bobbys Hole Overlook", "Browns Hole Road",
             "Behind The Rocks (loop 3)", "Eight Mile Rock", "Hatch Point Campground Road",
             "Trout Spring Road", "Tukuhnikivatz Arch Road", "Wind Whistle Overlook",
             "B1071", "B1151", "B164", "D0575", "D0658", "D1443", "D3246",
             "B121", "B138", "B145", "B158", "B168", "B170", "B174", "B175",
             "D0649", "D0650", "D1415", "D1452", "D1683", "D1822",
             "D0605", "D0625", "D1520", "D0672", "D0674", "D1416",
             "D1645", "D1813", "D1818", "D1825", "D1840", "D0684",
             "D0624", "D1506", "D0621", "D0614", "D1518", "D1453",
             "D1667", "D1675", "D1684", "D1700", "D2385", "D1182",
             "D0579", "D0610", "D1176", "D1762", "D1771", "D1841",
             "D0646", "D0651", "D1447", "D1449", "D1594", "D1669",
             "D1706", "D1710", "D1758", "D1761", "D2445", "D2447",
             "D0612", "D0615", "D0680", "D1346", "D1400", "D1509", "D1510", "D1515",
             "D1629", "D1649", "D1660", "D1670", "D1671", "D1672", "D1769", "D1797",
             "D1810", "D1811", "D1816", "D1817", "D1850", "D2499", "D2740",
             "D0605", "D0625", "D1520", "D0672", "D0674", "D1416",
             "D1645", "D1813", "D1818", "D1825", "D1840", "D0684",
             "D0624", "D1506", "D0621", "D0614", "D1518", "D1453",
             "D1667", "D1675", "D1684", "D1700", "D2385", "D1182",
             "D0579", "D0610", "D1176", "D1762", "D1771", "D1841",
             "Five Hole/Collonade Arch", "Trough Springs Canyon", "Mill Creek Canyon",
             "Grand View Viewpoint", "Red Lake Canyon",
                         "Dellenbaugh Tunnel Foot Trail", "Lower Gemini Bridges Trail",
                         "Anticline Overlook", "Jewel Tibbets Arch"},
    "lasal": {"Wilson Arch Road", "Island Mesa Road", "Wray Mesa Road",
              "Brumley Loop", "Pine Ridge East", "Pine Ridge West",
              "Lower Two Mile", "Upper Two Mile", "Two Mile Connector", "Slaughter Flats Connector",
              "Brumley Ridge", "Dory Canyon Connect"},
    "greenriverut": {"ATV Sovereign Loop Road", "Navajo Arch", "Partition Arch", "Pine Tree Arch",
                     "Dark Angel Trail", "Tunnel Arch Trail", "Fiery Furnace Viewpoint",
                     "Primitive Loop", "Broken Arch Connector", "Sand Dune and Broken Arch Access", "Windows Sand Loop", "Dinosaur Tracks", "Dinosaur Bone",
                     "Copper Ridge Dinosaur Tracks", "Dinosaur Stomping Ground Trail"},
}
TRAILS = {"Hiking trail", "Motor trail", "Motor trail, not confirmed", "Snowmobile trail", "Road or trail", "Route of several trails"}
ROUTES = TRAILS | {"Road or street", "Motor route", "Forest road", "BLM route"}
PRIVATE = re.compile(r"\b(?:private|driveway|house|home|residence|ranch[ -]+road)\b", re.I)


def destinations():
    with open(os.path.join(areas.ROOT, "data", "trail_names.json")) as f:
        catalog = json.load(f)
    names = set(DESTINATIONS)
    for region in catalog["regions"]:
        for trail in region["trails"]:
            names.update({trail["name"], trail.get("search", trail["name"])})
            names.update(trail.get("also", []))
    return {plain(name) for name in names}


RIDES = set(KIND.values()) - {KIND["hike"]}


def usual_names(box):
    """Every name of a well-known trail in data/trail_names.json near this box -> the names its lines may carry. Two trails far apart
    can share a name: one never lends the other its road names."""
    with open(os.path.join(areas.ROOT, "data", "trail_names.json")) as f:
        catalog = json.load(f)
    out = {}
    for region in catalog["regions"]:
        for t in region["trails"]:
            b = t.get("box") or region["box"]
            if b[0] >= box[2] or b[2] <= box[0] or b[1] >= box[3] or b[3] <= box[1]:
                continue
            for name in {t["name"], t.get("search", t["name"]), *t.get("also", [])}:
                out.setdefault(plain(name), set()).update(plain(n) for n in [t["name"], *t.get("also", []), *t.get("lines", []), *t.get("roads", [])])
    return out


class OnLine:
    """The spot of a well-known ride's own line that is nearest to the middle of its box: the middle alone can lie on another trail
    (Broken Arrow's lay 200 m off the jeep road, on the hiking trail of that name)."""

    def __init__(self, folder, usual):
        self.folder, self.usual, self.of, self.source, self.all, self.listed = folder, usual, None, None, [], {}
        data = Path(areas.ROOT) / "data"
        self.data = data if folder.name == "granite" else data / folder.name

    def load(self):
        self.of = {}
        self.motorcycle = {}
        self.blm_ids = {}
        self.blm_guided = {}
        self.blm_closed = {}
        for source in ("mvum_roads", "mvum_trails", "roads_added", "trails"):
            path = self.folder / (source + ".json")
            if not path.exists():
                continue
            with path.open() as f:
                for feature in json.load(f)["features"]:
                    p = feature["properties"]
                    here = (source != "trails" or bool(p.get("motor")), feature["geometry"])
                    self.all.append(here)
                    if source == "roads_added" and p.get("src") == "B" and p.get("kind") == "closed" and p.get("id"):
                        self.blm_closed.setdefault(plain(p["id"]), []).append(feature["geometry"])
                    if source == "roads_added" and p.get("src") == "B" and p.get("open") and p.get("id"):
                        self.blm_ids.setdefault(plain(p["id"]), []).append(feature["geometry"])
                        if p.get("about"):
                            self.blm_guided.setdefault(plain(p["id"]), []).append(feature["geometry"])
                    for name in {p.get("name"), p.get("part"), p.get("also")} - {None, ""}:
                        self.of.setdefault(plain(name), []).append(here)
                        if source == "trails" and p.get("motor") and p.get("use") == "Motorcycle single track":
                            self.motorcycle.setdefault(plain(name), []).append(feature["geometry"])
                        if source.startswith("mvum") or source == "roads_added" and p.get("open"):
                            self.listed.setdefault(plain(name), []).append(feature["geometry"])

    def spot(self, name, kind, box):
        """On a line we draw under one of the trail's names; else where a source has the name and we draw the line under another
        (the Slickrock Practice Loop is drawn as BLM's Slickrock Bike Trail). A jeep road never takes a hiking trail's line."""
        if kind not in RIDES and plain(name) not in self.usual or kind not in RIDES | {KIND["hike"]}:
            return None
        if self.of is None:
            self.load()
        names = self.usual.get(plain(name), {plain(name)})
        found = [line for key in names for line in self.of.get(key, [])]      # (for motors, its shape)
        foot = kind in (KIND["bike"], KIND["hike"])
        # A motorcycle trail can share a name with a road and an unclassified
        # path. Keep the short index pin on the classified trail when available.
        if kind == KIND["moto"]:
            at = self.nearest(self.motorcycle.get(plain(name), []), box)
            if at:
                return at
        if not foot:                   # a piece an agency lists first, and of those the one with this very name: its card tells the rider more
            for of in ([plain(name)], names):
                at = self.nearest([g for key in of for g in self.listed.get(key, [])], box)
                if at:
                    return at
        at = self.nearest([g for motor, g in found if motor or foot], box)
        if at:
            return at
        if kind in (KIND["moto"], KIND["both"]):                   # a single track OpenStreetMap draws without saying motorcycles may ride it
            at = self.nearest([g for _, g in found], box)
        return at or self.sourced(names, box, foot or kind in (KIND["moto"], KIND["both"]))

    def sourced(self, names, box, any_line):
        """The same spot from the sources' own lines, moved onto the line we draw there (30 m at most)."""
        if self.source is None:
            self.source = {}
            for file in ("named", "osm_names"):
                path = self.data / (file + ".geojson")
                if path.exists():
                    with path.open() as f:
                        for feature in json.load(f)["features"]:
                            for n in {feature["properties"].get("name"), feature["properties"].get("route")} - {None, ""}:
                                self.source.setdefault(plain(n), []).append(feature["geometry"])
        k = math.cos(math.radians((box[1] + box[3]) / 2))
        drawn = [(line, min(p[0] for p in line), max(p[0] for p in line), min(p[1] for p in line), max(p[1] for p in line))
                 for motor, g in self.all if motor or any_line for line in lines(g)]
        x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        metres = lambda a, b: math.hypot((a[0] - b[0]) * k, a[1] - b[1]) * 111000
        spots = []                    # (a point of the source, the points about 60 m on and back along it)
        for g in (g for n in names for g in self.source.get(n, [])):
            for line in lines(g):
                fine = [line[0]]
                for a, b in zip(line, line[1:]):
                    parts = max(1, math.ceil(metres(a, b) / 60))
                    fine += [[a[0] + (b[0] - a[0]) * i / parts, a[1] + (b[1] - a[1]) * i / parts] for i in range(1, parts + 1)]
                for i, p in enumerate(fine):
                    if box[0] <= p[0] <= box[2] and box[1] <= p[1] <= box[3]:
                        on = next((q for q in fine[i + 1:i + 200] if metres(p, q) >= 50), None)
                        back = next((q for q in reversed(fine[max(0, i - 200):i]) if metres(p, q) >= 50), None)
                        spots.append((math.hypot((p[0] - x) * k, p[1] - y), i, p, [q for q in (on, back) if q]))
        for _, _, p, beside in sorted(spots, key=lambda s: s[:2]):
            best = (31, None)
            for line, w, e, s, n in drawn:
                if not (w - .0005 <= p[0] <= e + .0005 and s - .0005 <= p[1] <= n + .0005):
                    continue
                one = [{"type": "LineString", "coordinates": line}]
                at = self.nearest(one, [*p, *p], .0005)
                if not at or metres(at, p) >= best[0]:
                    continue
                along = [self.nearest(one, [*q, *q], .0005) for q in beside]
                if beside and all(a and metres(a, q) <= 30 for a, q in zip(along, beside)):      # it runs along: a road that only crosses is not the trail
                    best = (metres(at, p), at)
            if best[1]:
                return best[1]
        return None

    @staticmethod
    def nearest(found, box, edge=.001):
        """The point of these lines nearest to the middle of the box, inside it."""
        x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        k, best = math.cos(math.radians(y)), (9e9, None)
        for g in found:
            for line in lines(g):
                for a, b in zip(line, line[1:]):
                    dx, dy, lo, hi = b[0] - a[0], b[1] - a[1], 0, 1
                    for d, o, low, high in ((dx, a[0], box[0] - edge, box[2] + edge), (dy, a[1], box[1] - edge, box[3] + edge)):      # the piece inside the box
                        if d:
                            lo, hi = max(lo, min((low - o) / d, (high - o) / d)), min(hi, max((low - o) / d, (high - o) / d))
                        elif not low <= o <= high:
                            hi = -1
                    if lo > hi:
                        continue
                    t = ((x - a[0]) * dx * k * k + (y - a[1]) * dy) / (dx * dx * k * k + dy * dy or 1)
                    t = max(lo, min(hi, t))
                    at = [a[0] + dx * t, a[1] + dy * t]
                    best = min(best, (math.hypot((at[0] - x) * k, at[1] - y), at))
        return best[1]


RIDING = "Riding place: read its rules first"      # js/permits.js knows the start of this
OURS = {RIDING, "National forest", "State forest", "Wildlife refuge"}      # kinds that only come from the two lists kept in data/


def riding_places():
    """Riding places by their official and usual names (data/riding_places.json, kept by hand): area -> rows for famous.json.
    A fourth value is another kind: a hike or a scenic road that people look for by a name our lines do not carry.
    100: before a town or street that only starts the same. js/permits.js adds the rules; Search does not need them."""
    with open(os.path.join(areas.ROOT, "data", "riding_places.json")) as f:
        return {a: [[r[0], r[3] if len(r) > 3 else RIDING, r[1], r[2], 100] for r in rows] for a, rows in json.load(f).items()}


# Not a public park, whatever a land record calls it. "Pipestem Resort State Park" is one: a state park always passes.
BUSINESS = re.compile(r"\b(golf|ski|skiing|bike|amusement|water ?park|waterworks|yacht|campgrounds?|camping|rv|marina|speedway|racetrack|private|club|zoo)\b", re.I)
# Ontario's records put conservation areas, land trusts' reserves and private grounds under one kind and name no owner
# ("Hardwood Ski and Bike", near Barrie): there only a name that says it is public counts.
SAYS_PUBLIC = re.compile(r"\b(national (marine )?park|provincial park|signature site park|conservation (area|reserve)|management area|community forest)", re.I)


def stations(folder, before, rows):
    """Ranger stations without a name that the list had: build_layers.py no longer names them for Search, and nothing is taken off while its badge is on the map."""
    try:
        with open(folder / "sites.json") as f:
            at = [x["geometry"]["coordinates"] for x in json.load(f)["features"] if x["properties"].get("icon") == "siteRanger"]
    except OSError:
        return []
    return [r for r in before if r[0] == "Ranger station" and r not in rows and any(abs(q[0] - r[2]) < 0.002 and abs(q[1] - r[3]) < 0.002 for q in at)]


def public_park(name, ontario):
    if re.match(r"(California )?Department of ", name):      # who owns the ground, not a place somebody looks for
        return False
    if re.search(r"\b(state|national|provincial)\b", name, re.I):
        return True
    return not BUSINESS.search(name) and (not ontario or bool(SAYS_PUBLIC.search(name)))


# A park that only reaches into a square: Search would open that corner. The square that holds the park has the name
SLIVER = {"everglades": {"Big Cypress National Preserve"}, "bigcypress": {"Everglades National Park", "Everglades National Park Expansion"}}


def unit_names(parks):
    """National forests, parks, monuments, refuges, state forests by their full name (tools/fetch_units.py): area -> rows for famous.json,
    which Search always has (names.json comes for the states nearby only). A park that a square's own list has keeps that row, with its box."""
    rows = {}
    with open(os.path.join(areas.ROOT, "data", "unit_names.json")) as f:
        for a, units in json.load(f).items():
            for n, k, x, y in units:
                own = next((r for r in parks.get((a, plain(n)), []) if len(r) == 6 and r[2] <= x <= r[4] and r[3] <= y <= r[5]), None) if k == "Park" else None
                rows.setdefault(a, []).append(own or [n, k, x, y, 100])
    return rows


def long_trails(folder):
    """Measure actual lines, not their bounding boxes. Join named pieces within an area."""
    lengths, longest = Counter(), {}
    for source in ("trails", "mvum_trails", "snow_trails"):
        path = folder / (source + ".json")
        if not path.exists():
            continue
        with path.open() as f:
            features = json.load(f)["features"]
        for feature in features:
            props = feature["properties"]
            if not props.get("name"):
                continue
            for line in lines(feature["geometry"]):
                scale = math.cos(math.radians(line[0][1]))
                distance = sum(math.hypot((a[0] - b[0]) * scale, a[1] - b[1])
                                for a, b in zip(line, line[1:])) * 111195
                for name in {props["name"], props.get("also"), props.get("part")} - {None}:
                    key = plain(name)
                    lengths[key] += distance
                    if distance > longest.get(key, (0,))[0]:
                        longest[key] = (distance, line[len(line) // 2])
    return {key: (longest[key][1], round(total / 1609.344)) for key, total in lengths.items() if total > 5 * 1609.344}


LANDMARKS = {"Arch", "Pillar", "Falls", "Summit", "Cliff", "Glacier", "Gap", "Pass", "Ridge", "Range", "Island", "Beach", "Cape", "Viewpoint"}
FAINT = {"Lake": 5, "Reservoir": 5, "Creek or river": 4, "Spring": 3, "Old mine or prospect": 2, "Local name": 1, "Hunting unit": 1, "Hunting area": 1, "Past wildfire": 0}
NOUN = {"Lake": r"lakes?|lac|ponds?", "Reservoir": r"reservoir|lake", "Falls": r"falls|chutes?", "Creek or river": r"creek|river|fork|brook|branch|run|bayou", "Spring": r"springs?",
        "Valley": r"canyon|valley|gulch|hollow|gorge|draw", "Bay": r"bay|cove|harbou?r", "Road or street": r"road|rd|street|drive|highway|byway|parkway"}


def label_order(name, kind):
    """Which kind names a place that goes by several: Seneca Rocks is the cliff, not the wildfire of that name, and Kakabeka Falls the
    falls, not the pool a map calls a lake. Rides and trails first (people look for those), a wildfire last."""
    if kind in RIDES:
        return 20
    if kind in TRAILS:
        if kind != "Road or trail" or re.search(r"\btrail\b", name, re.I):
            return 19 if kind != "Road or trail" else 18.5
        if re.search(r"\broad\b", name, re.I):       # the first of them in the square's list, as it always was
            return 19
    if kind in NOUN and re.search(rf"\b({NOUN[kind]})\b", name, re.I):      # Hanging Lake is the lake, not its picnic spot
        return 18
    if kind in LANDMARKS:
        return 17.5 if kind in ("Summit", "Gap", "Ridge") else 17
    if kind == "Park":                             # after the summit in it: main() gives every public park its own row anyway
        return 16.5
    if kind in ROUTES - {"Road or trail", "Road or street"}:
        return 16
    if kind == "Campground, trailhead or site":
        return 15
    if kind == "Town or place":
        return 14
    return 13 if kind in ROUTES else FAINT.get(kind, 6)


def fair(rows):
    """Rows of Search without old names that hold a slur (old_names.py): a stored square, or last time's list, may be older than a rule."""
    return [[now, *r[1:]] for r in rows if (now := old_names.fair(r[0], r[1], old_names.corners(r)))]


def index_preferred(rows, highlights, preferred):
    # A new preference can also use a landmark already in the shipped index.
    # Keep the original point for long trails and other featured records.
    indexed = {plain(r[0]) for r in highlights}
    for name, kind, *at in rows:
        key = plain(name)
        if key not in preferred or key in indexed or PRIVATE.search(name) or roads.home(name):
            continue
        point = at if len(at) == 2 else [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
        highlights.append([name, kind, *[round(v, 4) for v in point], 100])
        indexed.add(key)


def green_river_roads(folder):
    """Index the Green River roads by their BLM numbers or documented names."""
    named = {"Hidden Canyon Rim", "Hidden Cnyn Bottom", "The Pickle", "Tusher Tunnel",
             "Bartlett Wash", "Determination Towers", "Thornburg", "Tusher Canyon South",
             "Copper Mine Ridge", "Rock Corral", "Cooper Mine Ridge", "Baby Steps Loop",
             "Sovereign ATV", "East Pipeline Road", "Buttes and Towers / Monitor-Merrimac Trail",
             "Tusher- Mill Cnyn Link", "Courthouse Pasture", "East Courthouse Pasture Road", "Rim of the Rim"}
    roads = {}
    for feature in json.loads((folder / "roads_added.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("src") != "B":
            continue
        if p.get("kind") == "closed":
            match = re.match(r"The 2023 BLM plan closes (D2761B|D2763A) to motor vehicles", p.get("about", ""))
            if match:
                roads.setdefault(match[1], []).extend(lines(feature["geometry"]))
            if p.get("name") == "Hidden Canyon" and p.get("about", "").startswith("BLM’s 2023 plan closes D2384"):
                roads.setdefault("Hidden Canyon", []).extend(lines(feature["geometry"]))
            continue
        if not p.get("open"):
            continue
        if p.get("name") in named and p.get("about") and not p["about"].startswith("BLM’s 2023 plan closes"):
            roads.setdefault(p["name"], []).extend(lines(feature["geometry"]))
        match = re.match(r"BLM lists (?:road |this section, )?([BD]\d{3,4})\b", p.get("about", ""))
        if match:
            roads.setdefault(match[1], []).extend(lines(feature["geometry"]))
    for number, paths in sorted(roads.items()):
        start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        kind = "Road or street" if number == "Hidden Canyon" or number in named else "BLM route"
        yield [number, kind, *[round((a + b) / 2, 5) for a, b in zip(start, end)], 99]


def moab_overlooks(folder):
    """Keep the viewpoint separate from the road that reaches it."""
    for feature in json.loads((folder / "sites.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("name") in ("Needles Overlook", "Canyonlands Overlook") and p.get("icon") == "siteInfo" and p.get("url", "").startswith("https://www.blm.gov/visit/"):
            point = feature["geometry"]["coordinates"]
            yield [p["name"], "Campground, trailhead or site", *[round(v, 5) for v in point], 99]


def moab_campgrounds(folder):
    """Use the actual BLM campground, not the approach road or the boat ramp."""
    for feature in json.loads((folder / "sites.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("icon") == "siteCamp" and p.get("url", "").startswith("https://www.blm.gov/visit/"):
            point = feature["geometry"]["coordinates"]
            yield [p["name"], "Campground, trailhead or site", *[round(v, 5) for v in point], 99]


def moab_trailheads(folder):
    """Keep the parking and approach information at the trailhead, separate from the hike."""
    names = {"Amasa Back Trailhead", "Coyote Canyon Rock Crawling Area", "Elephant Hill Trailhead",
             "Grandstaff Canyon Camping Area-Trailhead", "Mill Creek-Power Dam Trailhead",
             "Moab Brand Trails Trailhead", "Moab Paved Path Trailhead", "Navajo Rocks Trailhead",
             "Porcupine Rim Trailhead", "Slickrock Bike Trail Trailhead",
             "White Rim (Horse Thief) Trailhead", "White Rim Trailhead",
             "Chicken Corners Trailhead", "Corona Arch Trailhead", "Fins & Things Trailhead",
             "Flat Pass Trailhead", "Hell's Revenge Trailhead", "Hidden Valley Trailhead",
             "Hunter Canyon Trailhead", "Metal Masher Trailhead", "Moab Rim Trailhead",
             "Poison Spider Mesa Trailhead", "Pritchett Canyon Trailhead",
             "Big Spring Canyon Overlook Trailhead", "Cave Spring Trailhead", "Chimney Rock Trailhead",
             "Courthouse Wash Trailhead", "Fort Bottom Ruins Trailhead", "Murphy Point Trailhead",
             "Neck Springs Trailhead", "Park Ave Trailhead", "Pothole Point Trailhead"}
    for feature in json.loads((folder / "sites.json").read_text())["features"]:
        p = feature["properties"]
        agency = p.get("url", "").startswith(("https://www.nps.gov/", "https://www.blm.gov/"))
        if p.get("name") in names and p.get("icon") == "siteTrailhead" and agency:
            point = feature["geometry"]["coordinates"]
            yield [p["name"], "Campground, trailhead or site", *[round(v, 5) for v in point], 99]


def utah_state_trails(folder, area):
    """The state shows a motor trail but does not specify the permitted vehicles."""
    name = {"moab": "Rusty Nail", "greenriverut": "Sovereign Alt"}[area]
    paths = []
    for feature in json.loads((folder / "trails.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("name") == name and p.get("src") == "UT" and p.get("motor") and p.get("about") and not p.get("use"):
            paths.extend(lines(feature["geometry"]))
    if paths:
        start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        yield [name, "Motor trail, not confirmed", *[round((a + b) / 2, 5) for a, b in zip(start, end)], 99]


def moab_trail_pins(folder):
    """Keep the Slickrock spurs separate from the main trail and its access rules."""
    kinds = {"Jewl Tibbetts Arch Loop": "Hiking trail",
             "Slickrock Alternate": "Bicycle and motorcycle trail",
             "Slickrock Mountain Bike Trail": "Bicycle and motorcycle trail",
             "Portal Viewpoint": "Motor trail, not confirmed", "Panorama Viewpoint": "Motor trail, not confirmed"}
    segments = {}
    for feature in json.loads((folder / "trails.json").read_text())["features"]:
        p = feature["properties"]
        name = p.get("name")
        if name not in kinds or not p.get("about") or not p.get("url"):
            continue
        if kinds[name] == "Bicycle and motorcycle trail" and p.get("use") != "Motorcycle single track":
            continue
        if kinds[name] == "Hiking trail" and p.get("motor"):
            continue
        for line in lines(feature["geometry"]):
            segments.setdefault(name, []).extend(zip(line, line[1:]))
    for name, pairs in sorted(segments.items()):
        start, end = max(pairs, key=lambda pair: math.dist(*pair))
        yield [name, kinds[name], *[round((a + b) / 2, 5) for a, b in zip(start, end)], 99]


def canyonlands_hikes(folder):
    """Use a point on a documented hiking segment, away from similarly named valleys."""
    names = {"Big Spring Canyon", "Wooden Shoe Canyon", "Lower Red Lake", "Chimney Rock to Plug Route"}
    paths = {}
    for feature in json.loads((folder / "trails.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("name") in names and not p.get("motor") and p.get("about") and p.get("url", "").startswith("https://www.nps.gov/"):
            paths.setdefault(p["name"], []).extend(lines(feature["geometry"]))
    for name, segments in sorted(paths.items()):
        start, end = max((pair for line in segments for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        yield [name, "Hiking trail", *[round((a + b) / 2, 5) for a, b in zip(start, end)], 99]


def moab_branches(folder):
    """These numbers cover several named roads. Keep a documented pin and the separate local results."""
    names = {"B142": "Shafer Trail", "B173": "Black Ridge Road", "D0663": "Kane Canyon Rim",
             "D0664": "Behind the Rocks", "D0671": "Strike Ravine Jeep Trail"}
    # Only the listed BLM section has the stated access. The adjoining road can differ.
    signed = {"Dripping Spring": "D1841", "Box Car Bridge Trail": "D1520", "Canyons Overlook": "D0625",
              "Trout Springs Trail": "D1506", "Muleshoe Canyon": "D1649", "Mail Station Spur": "D1400",
              "Meader Ranch Road": "D0684", "Sand Slide": "D1447", "Canyonlands Overlook": "D0605",
              "Yellow Circle": "D0672", "Kane Canyon Rim": "D0663", "Harts Draw": "D1453",
              "Hamburger Rock": "D1176", "Old Highway Road": "D1700", "Falls Loop": "D1762",
              "Benchland Trail": "D0646", "Kamikaze Jeep Trail": "D1506", "Wind Whistle Rock": "D1416",
              "Fire Station Road": "D0680", "Catacomb Spur": "D1840", "Tukuhnikivatz Arch": "D1683",
              "Davis Canyon": "D1443", "Hunter Canyon Rim": "D1825", "Hunter Rim Trail": "D1825",
              "Lake Loop": "D1761", "Hart Point Road": "B121", "Mail Station Road": "B138", "Mail Station Spur Road": "B158",
              "Rustlers Cutoff": "B168", "Rustlers Spur Road": "B170", "Pole Canyon Road": "B173",
              "Black Ridge Road": "B174", "Jail Rock Road": "B1151", "Kens Lake Road": "B175",
              "Kane Springs Road": "B145", "Kane Creek Road": "B145"}
    guided = {"Strike Ravine": "D0674", "Strike Ravine Jeep Trail": "D0671",
              "Behind The Rocks Trail (Hunter Canyon Route)": "D1818", "Kane Creek Canyon Trail Entrance": "D1645"}
    named = {"Behind The Rocks Trail (White Knuckle Route)", "Upper Sevenmile Rim",
             "Gemini Bridges Area 1788", "Shafer Basin Rd", "Lavender/Davis Canyon Rd",
             "Fins and Things (Daylight Only Section)", "Fins and Things (North)", "Flat Pass Trail",
             "Porcupine 4x4 Trail", "Hell's Alternate Route", "Poison Spider Overlook", "Metal Masher Alt Exit"}
    roads = {}
    for feature in json.loads((folder / "roads_added.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("src") != "B" or not p.get("open") or not p.get("about"):
            continue
        if p.get("name") in signed and p.get("id") == signed[p["name"]] and signed[p["name"]] in p["about"]:
            roads.setdefault(p["name"], []).extend(lines(feature["geometry"]))
        if p.get("name") in guided and p.get("id") == guided[p["name"]] and "Red Rock 4-Wheelers" in p["about"]:
            roads.setdefault(p["name"], []).extend(lines(feature["geometry"]))
        if p.get("name") in named and not p.get("id"):
            roads.setdefault(p["name"], []).extend(lines(feature["geometry"]))
        number = p.get("id")
        if number in names and p.get("name") == names[number]:
            roads.setdefault(number, []).extend(lines(feature["geometry"]))
    rows = []
    for number, paths in sorted(roads.items()):
        start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        kind = "Road or street" if number in named or number in signed or number in guided else "BLM route"
        rows.append([number, kind, *[round((a + b) / 2, 5) for a, b in zip(start, end)], 99])
    return rows


def closure_pins(folder):
    """Use a BLM closed segment, away from other roads with similar names."""
    names = {"Tenmile Wash Trail": "", "Tenmile Wash Midpoint Access Road": "",
             "Dead Cow": "D2763B", "Dead Cow Road": "DC3A", "Dead Cow ATV Trail": "DC1",
             "Salt Wash-Oil Well Wash Link ATV Trail": "SWL1"}
    roads = {}
    for feature in json.loads((folder / "roads_added.json").read_text())["features"]:
        p = feature["properties"]
        name = p.get("name")
        if p.get("src") == "B" and p.get("kind") == "closed" and name in names and names[name] in p.get("about", ""):
            roads.setdefault(name, []).extend(lines(feature["geometry"]))
    for name, paths in roads.items():
        start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        yield [name, "Road or street", *[round((a + b) / 2, 5) for a, b in zip(start, end)], 100]


def blm_trail_numbers(folder, area):
    """Index the documented BLM sections rather than nearby, unclassified lines."""
    sections = {
        "moab": {"South Wipeout Hill": "Motorcycle trail", "Dubinky Wash": "UTV trail",
                 "Above Abyss": "Motorcycle trail", "Updraft Point": "Motorcycle trail"},
        "greenriverut": {"Dead Cow Motorcycle Trail": "Motorcycle trail", "Dead Cow Cutoff": "Motorcycle trail",
                         "Ruby Fenceline": "UTV trail", "Salt Wash": "ATV trail", "Upper Salt Wash": "ATV trail",
                         "Tri Tip": "Motorcycle trail", "TriTip ATV Trail": "Motorcycle trail",
                         "Red Slot": "Motorcycle trail", "Oil Well Wash": "ATV trail",
                         "Oil Well Wash Road": "ATV trail",
                         "Big Drop": "Motorcycle trail", "Big Drop Bail Road": "Motorcycle trail",
                         "Duma Mine Cutoff": "Motorcycle trail", "Enduro Loop Viewpoint": "Motorcycle trail",
                         "Petrified Forest Singletrack": "Motorcycle trail", "Rim of the Rim Hillclimb": "Motorcycle trail"},
    }[area]
    routes = {}
    for feature in json.loads((folder / "trails.json").read_text())["features"]:
        p = feature["properties"]
        if p.get("src") != "B" or not p.get("motor"):
            continue
        if area == "greenriverut" and p.get("name") in ("Brian's Trail", "Stone Figures"):
            # The southern motorcycle line also carries the singular name Stone Figure.
            name = "Stone Figure" if p.get("also") == "Stone Figure" else p["name"]
            kind = {"UTV trail": "UTV trail", "Motorcycle single track": "Motorcycle trail"}.get(p.get("use"))
            if kind:
                routes.setdefault((name, kind), []).extend(lines(feature["geometry"]))
            continue
        if area == "greenriverut" and p.get("name") == "N Fork Ten Mile Wash":
            kind = {"ATV trail": "ATV trail", "Motorcycle single track": "Motorcycle trail"}.get(p.get("use"))
            if kind:
                routes.setdefault((p["name"], kind), []).extend(lines(feature["geometry"]))
            continue
        kind = sections.get(p.get("name"))
        if kind and p.get("use") == ("Motorcycle single track" if kind == "Motorcycle trail" else kind):
            routes.setdefault((p["name"], kind), []).extend(lines(feature["geometry"]))
            continue
        if p.get("use") not in ("ATV trail", "UTV trail"):
            continue
        match = re.match(r"BLM route (SD\d{4})\b", p.get("about", ""))
        if not match:
            continue
        key = match[1], p["use"]
        routes.setdefault(key, []).extend(lines(feature["geometry"]))
    for (number, kind), paths in sorted(routes.items()):
        # Pick the middle of the longest segment, clear of any junction.
        start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                         key=lambda pair: math.dist(*pair))
        row = [number, kind, *[round((a + b) / 2, 5) for a, b in zip(start, end)]]
        if number not in sections and number not in ("N Fork Ten Mile Wash", "Brian's Trail", "Stone Figure", "Stone Figures"):
            row.append(100)
        yield row


def main():
    famous = destinations()
    out, towns, highlights, seen, old = {}, {}, {}, set(), {}
    with open(os.path.join(areas.ROOT, "layers", "areas.json")) as f:
        listing_now = json.load(f)
    known = {x["id"]: x for x in listing_now}
    ontario = {x["id"] for x in listing_now if "ON" in x.get("states", [])}
    for name in ("names", "towns", "famous"):
        path = os.path.join(areas.ROOT, "layers", name + ".json")
        if os.path.exists(path):
            with open(path) as f:
                old[name] = json.load(f)
    with open(os.path.join(areas.ROOT, "data", "switzerland_towns.json")) as f:
        villages = json.load(f)                         # tools/switzerland.py --towns
    for a in areas.AREAS:
        preferred = {plain(name) for name in PREFERRED.get(a, ())}
        abroad = areas.AREAS[a].get("country") == "Switzerland"
        folder = storage.home(known.get(a) or {"id": a}, areas.ROOT)      # never an older copy than the one in the storage
        path = os.path.join(folder or "", "places.json")
        if not folder or not os.path.exists(path):
            if a in known:                              # not on this computer (in the storage, or a copy with only some areas): keep what the list had
                if a not in old.get("names", {}):
                    raise SystemExit(f"{a}: its places.json is not here and layers/names.json has nothing of it")
                out[a] = [r for r in fair(old["names"].get(a) or []) if tuple(r) not in seen]
                towns[a] = fair(old["towns"].get(a) or [])
                highlights[a] = fair(old.get("famous", {}).get(a, []))
                index_preferred(out[a], highlights[a], preferred)
                seen.update(map(tuple, out[a]))
            continue
        measured, drawn = long_trails(Path(path).parent), OnLine(Path(path).parent, usual_names(areas.AREAS[a]["box"]))
        rows, towns[a], featured = [], [], {}
        with open(path) as f:
            for name, kind, *at in fair(json.load(f)):
                if abroad and kind == "Town or place" and not any(abs(x - at[0]) < 0.001 and abs(y - at[1]) < 0.001 for x, y in villages.get(name, ())):
                    continue                            # a farm or a city quarter: only in the square's own list
                if kind == "Town or place" and [name, kind, *at] not in towns[a]:
                    towns[a].append([name, kind, *at])      # not rounded: the same spot as in the area's own list
                key = plain(name)
                if (key in famous or key in preferred or kind in TRAILS and key in measured) and not PRIVATE.search(name) and not roads.home(name):
                    point, miles = measured.get(key, (None, 0)) if kind in TRAILS else (None, 0)
                    if len(at) == 4 and kind in RIDES | TRAILS:
                        point = drawn.spot(name, kind, at) or point
                    priority = label_order(name, kind)
                    if kind == "BLM route" and key in preferred and len(at) == 4:
                        if drawn.of is None:
                            drawn.load()
                        # Prefer a section with access guidance inside this search box.
                        point = drawn.nearest(drawn.blm_guided.get(key, []), at) or drawn.nearest(drawn.blm_ids.get(key, []), at)
                        if name == "D3246":
                            point = drawn.nearest(drawn.blm_closed.get(key, []), at)
                        if name == "D1700" and drawn.blm_guided.get(key):
                            # Its box midpoint falls on the gap between the two guided segments.
                            paths = [line for g in drawn.blm_guided[key] for line in lines(g)]
                            start, end = max((pair for line in paths for pair in zip(line, line[1:])),
                                             key=lambda pair: math.dist(*pair))
                            point = [(a + b) / 2 for a, b in zip(start, end)]
                        if point:
                            priority = 22
                    if kind == "Road or street" and key in preferred and len(at) == 4:
                        # Keep a remote search pin on the documented road, even on a winding stretch.
                        if drawn.of is None:
                            drawn.load()
                        point = drawn.nearest(drawn.listed.get(key, []), at)
                        # A short footpath can share the name of a documented road.
                        if point:
                            priority = 21
                    if kind == "Motor trail" and key in preferred and len(at) == 4:
                        if drawn.of is None:
                            drawn.load()
                        motor = [g for is_motor, g in drawn.of.get(key, ()) if is_motor]
                        point = drawn.nearest(motor, at) or point
                    if kind == "Hiking trail" and key in preferred and len(at) == 4 and not point:
                        if drawn.of is None:
                            drawn.load()
                        foot = [g for is_motor, g in drawn.of.get(key, ()) if not is_motor]
                        point = drawn.nearest(foot, at)
                    if not point:
                        point = at if len(at) == 2 else [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
                    # One point per trail, even when the places file has many fragments.
                    weight = 100 if key in preferred else min(miles, 99)
                    if key not in featured or priority > featured[key][0]:
                        row = [name, kind, *[round(v, 5 if kind in RIDES | TRAILS else 4) for v in point]]
                        if weight:
                            row.append(weight)
                        featured[key] = (priority, row)
                if kind not in KINDS:
                    continue
                if kind not in ("Wilderness", "Lake", "Reservoir", "Park") and len(at) == 4:
                    at = drawn.spot(name, kind, at) or [(at[0] + at[2]) / 2, (at[1] + at[3]) / 2]
                row = [name, kind] + [round(v, 5 if kind in RIDES else 4) for v in at]
                if tuple(row) not in seen:              # on a border both areas have it
                    seen.add(tuple(row))
                    rows.append(row)
        rows += stations(Path(path).parent, old.get("names", {}).get(a, []), rows)
        out[a] = rows
        highlights[a] = [row for _, row in featured.values()]
        if a in ("greenriverut", "moab"):
            sections = list(blm_trail_numbers(Path(path).parent, a)) + list(closure_pins(Path(path).parent))
            sections.extend(utah_state_trails(Path(path).parent, a))
            if a == "moab":
                sections.extend(moab_overlooks(Path(path).parent))
                sections.extend(moab_campgrounds(Path(path).parent))
                sections.extend(moab_trailheads(Path(path).parent))
                sections.extend(moab_trail_pins(Path(path).parent))
                sections.extend(canyonlands_hikes(Path(path).parent))
                sections.extend(moab_branches(Path(path).parent))
            else:
                sections.extend(green_river_roads(Path(path).parent))
            section_names = {r[0] for r in sections if r[1] != "Road or street"}
            highlights[a] = [r for r in highlights[a] if r[0] not in section_names] + sections
    # A part of a wilderness past the edge of its square is for the next square's list (build_layers.py). Where no square is there yet, it stays with the old one.
    parts = {}
    for r in (r for rows in out.values() for r in rows if r[1] == "Wilderness"):
        parts.setdefault(r[0], []).append(r)
    for a in out:
        for r in old.get("names", {}).get(a) or []:
            if r[1] == "Wilderness" and len(r) == 6 and not any(q[2] < r[4] + 0.01 and q[4] > r[2] - 0.01 and q[3] < r[5] + 0.01 and q[5] > r[3] - 0.01 for q in parts.get(r[0], []) if len(q) == 6):
                out[a].append(r)
                parts.setdefault(r[0], []).append(r)
    # A short unnamed-kind piece ("Road or trail") of a trail that runs through many squares must not come before those:
    # Search ranks that kind above hiking trails. It stays in its square's own list. (Pacific Crest Trail, 27 Dec 2026)
    # Five squares or more: a shorter trail elsewhere with the same name (South Rim Trail in Big Bend) is another trail and keeps its row.
    squares = Counter(plain(r[0]) for rows in highlights.values() for r in rows if r[1] in TRAILS and len(r) == 5)
    long = {name for name, n in squares.items() if n >= 5}
    for a, rows in highlights.items():
        highlights[a] = [r for r in rows if not (r[1] == "Road or trail" and len(r) == 4 and plain(r[0]) in long)]
    by_hand = {}
    for a, rows in riding_places().items():
        if a not in highlights:
            raise SystemExit(f"data/riding_places.json: {a} is not on the map")
        by_hand[a] = rows
    for a, gone in SLIVER.items():
        for rows in (out, highlights):
            if a in rows:
                rows[a] = [r for r in rows[a] if not (r[1] == "Park" and r[0] in gone)]
    parks = {}
    for a, rows in out.items():
        for r in rows:
            if r[1] == "Park":
                parks.setdefault((a, plain(r[0])), []).append(r)
    for a, rows in unit_names(parks).items():
        if a in highlights:
            by_hand[a] = by_hand.get(a, []) + [r for r in rows if r[0] not in {x[0] for x in by_hand.get(a, [])}]
        else:
            print(f"{a} is not on the map yet: {', '.join(r[0] for r in rows)} left out")
    for a in highlights:                                # a square that is not on this computer has them from last time
        names = {(r[0], r[1]) for r in by_hand.get(a, [])}
        by_name = {r[0] for r in by_hand.get(a, []) if r[1] == "Woods"}      # Ganaraska Forest is a forest, not the street called after it
        highlights[a] = [r for r in highlights[a] if r[1] not in OURS and (r[0], r[1]) not in names and not (r[0] in by_name and r[1] == "Road or street")] + by_hand.get(a, [])
        # every other public park a square has ("Palo Duro Canyon"): what people type first must not wait for the long lists
        highlights[a] = [r for r in highlights[a] if r[1] != "Park" or public_park(r[0], a in ontario)]
        have = {plain(r[0]) for r in highlights[a] if r[1] == "Park"}
        highlights[a] += [r for r in out.get(a, []) if r[1] == "Park" and plain(r[0]) not in have and public_park(r[0], a in ontario)]
    # the same landmarks once more, a file for each state (an area's first one), so that Search loads only what is near:
    # js/map.js finds the file by "namesIndex" in areas.json, and takes names.json when there is none or nothing near fits
    folder, listing = os.path.join(areas.ROOT, "layers", "names"), os.path.join(areas.ROOT, "layers", "areas.json")
    with open(listing) as f:
        listed = json.load(f)
    regions = {}
    for x in listed:
        if x["id"] in out:
            code = (x.get("states") or ["OR"])[0]
            regions.setdefault(code, {})[x["id"]] = out[x["id"]]
            x["namesIndex"] = f"layers/names/{code}.json"
    os.makedirs(folder, exist_ok=True)
    for code, d in regions.items():
        with open(os.path.join(folder, code + ".json.new"), "w") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(os.path.join(folder, code + ".json.new"), os.path.join(folder, code + ".json"))
    print(f"names/: {len(regions)} states, the largest {max(os.path.getsize(os.path.join(folder, c + '.json')) for c in regions) / 1e6:.2f} MB")
    with open(listing + ".new", "w") as f:
        json.dump(listed, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(listing + ".new", listing)
    for name, d in (("names", out), ("towns", towns), ("famous", highlights)):
        path = os.path.join(areas.ROOT, "layers", name + ".json")
        with open(path + ".new", "w") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(path + ".new", path)
        print(f"{name}.json: {sum(map(len, d.values()))} names in {len(d)} areas, {os.path.getsize(path) / 1e6:.2f} MB")
    build_first.write(listed, towns, highlights)
    build_sizes.write()


if __name__ == "__main__":
    main()
