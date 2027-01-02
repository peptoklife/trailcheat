"""The areas the site covers. Each has its own source files and its own layer files, so a phone loads only
the area being looked at. Pick one with the AREA environment variable:

    AREA=eaglecap python3 tools/fetch_roads.py        (no AREA means granite)

Granite keeps its source files directly in data/; every other area has data/<area>/.
The site reads layers/areas.json, which build_layers.py writes from this list.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AREAS = {     # west, south, east, north
    "granite": {"name": "Granite, Oregon", "box": (-118.8321, 44.5136, -118.0041, 45.1030)},
    "winom": {"name": "Winom-Frazier OHV trails (north of the Granite area)", "box": (-118.8321, 45.1030, -118.45, 45.20), "beside": "granite"},
    "eaglecap": {"name": "Eagle Cap Wilderness and the Wallowas", "box": (-117.90, 44.70, -116.45, 45.65), "shown_as": ("OR", "ID")},
    # Boise, Idaho, 60 miles each way, in nine squares of about 40 miles so a phone holds one or two at a time.
    # "states" picks the sources: Idaho agencies, and Oregon's as well where a square reaches over the line.
    "weiser": {"name": "Weiser, Ontario and Payette", "box": (-117.40, 43.905, -116.60, 44.485), "states": ("ID", "OR")},
    "cascade": {"name": "Cascade, Garden Valley and Emmett", "box": (-116.60, 43.905, -115.80, 44.485), "states": ("ID",)},
    "lowman": {"name": "Lowman, Deadwood and Bear Valley", "box": (-115.80, 43.905, -115.00, 44.485), "states": ("ID",)},
    "homedale": {"name": "Caldwell, Homedale and Succor Creek", "box": (-117.40, 43.325, -116.60, 43.905), "states": ("ID", "OR")},
    "boise": {"name": "Boise, the foothills and Idaho City", "box": (-116.60, 43.325, -115.80, 43.905), "states": ("ID",)},
    "atlanta": {"name": "Atlanta, Pine and Anderson Ranch", "box": (-115.80, 43.325, -115.00, 43.905), "states": ("ID",)},
    "silvercity": {"name": "Silver City, Jordan Valley and the Owyhee Mountains", "box": (-117.40, 42.745, -116.60, 43.325), "states": ("ID", "OR")},
    "murphy": {"name": "Murphy, Grand View and the Owyhee Front", "box": (-116.60, 42.745, -115.80, 43.325), "states": ("ID",)},
    "bruneau": {"name": "Mountain Home, Bruneau and Glenns Ferry", "box": (-115.80, 42.745, -115.00, 43.325), "states": ("ID",)},
    # On from there toward the Sawtooths, Salmon and Lost Trail Pass, on the same grid (squares 0.80 by 0.58 degrees).
    "mccall": {"name": "McCall, Brundage and New Meadows", "box": (-116.45, 44.485, -115.80, 45.065), "states": ("ID",)},      # beside eaglecap
    "yellowpine": {"name": "Yellow Pine, Warm Lake and Johnson Creek", "box": (-115.80, 44.485, -115.00, 45.065), "states": ("ID",)},
    "middlefork": {"name": "Middle Fork of the Salmon and Seafoam", "box": (-115.00, 44.485, -114.20, 45.065), "states": ("ID",)},
    "challis": {"name": "Challis, Pahsimeroi and the Lemhi Range", "box": (-114.20, 44.485, -113.40, 45.065), "states": ("ID", "MT"), "shown_as": ("ID",)},
    "stanley": {"name": "Stanley, the Sawtooths and White Clouds", "box": (-115.00, 43.905, -114.20, 44.485), "states": ("ID",)},
    "ketchum": {"name": "Ketchum, Fairfield and the Smoky Mountains", "box": (-115.00, 43.325, -114.20, 43.905), "states": ("ID",)},
    "salmon": {"name": "Salmon, Leesburg and Lemhi Pass", "box": (-114.20, 45.065, -113.40, 45.645), "states": ("ID", "MT")},
    "losttrail": {"name": "Lost Trail Pass, Gibbonsville and the upper Bitterroot", "box": (-114.20, 45.645, -113.40, 46.225), "states": ("ID", "MT")},
    # Northern Nevada, the same grid carried on south. The top row starts at 42.165, so it holds a strip of Idaho or Oregon.
    "santarosa": {"name": "McDermitt and the Santa Rosa Range", "box": (-118.20, 41.585, -117.40, 42.165), "states": ("NV", "OR")},
    "mountaincity": {"name": "Mountain City, Owyhee and the Bull Run Mountains", "box": (-116.60, 41.585, -115.80, 42.165), "states": ("NV", "ID")},
    "jarbidge": {"name": "Jarbidge, Charleston and the Jarbidge Mountains", "box": (-115.80, 41.585, -115.00, 42.165), "states": ("NV", "ID")},
    "paradise": {"name": "Paradise Valley and the south Santa Rosa Range", "box": (-118.20, 41.005, -117.40, 41.585), "states": ("NV",)},
    "tuscarora": {"name": "Tuscarora and the Independence Mountains", "box": (-116.60, 41.005, -115.80, 41.585), "states": ("NV",)},
    "elko": {"name": "Elko, Lamoille and the Ruby Mountains", "box": (-115.80, 40.425, -115.00, 41.005), "states": ("NV",)},
    # Western Montana, on the same grid. "MT" picks Montana's sources (tools/montana.py).
    "bitterroot": {"name": "Hamilton, Stevensville and the Sapphire Mountains", "box": (-114.20, 46.225, -113.40, 46.805), "states": ("MT",)},
    "missoula": {"name": "Missoula, the Rattlesnake and Seeley Lake", "box": (-114.20, 46.805, -113.40, 47.385), "states": ("MT",)},
    "philipsburg": {"name": "Philipsburg, Drummond and the Flint Creek Range", "box": (-113.40, 46.225, -112.60, 46.805), "states": ("MT",)},
    "anaconda": {"name": "Anaconda, Georgetown Lake and the Pintlers", "box": (-113.40, 45.645, -112.60, 46.225), "states": ("MT",)},
    "butte": {"name": "Butte, Whitehall and Pipestone", "box": (-112.60, 45.645, -111.80, 46.225), "states": ("MT",)},
    "pioneer": {"name": "Pioneer Mountains, Dillon and Wise River", "box": (-113.40, 45.065, -112.60, 45.645), "states": ("MT",)},
    # The rest of Idaho, same grid. The west edge stops at -117.05, near the Washington line, until Washington's sources are in.
    "coeurdalene": {"name": "Coeur d'Alene, Post Falls and Hayden Lake", "box": (-117.05, 47.385, -116.60, 47.965), "states": ("ID",)},
    "silvervalley": {"name": "Kellogg, Wallace and the Coeur d'Alene River", "box": (-116.60, 47.385, -115.80, 47.965), "states": ("ID", "MT"), "shown_as": ("ID",)},
    "thompsonfalls": {"name": "Thompson Falls, Trout Creek and Lookout Pass", "box": (-115.80, 47.385, -115.00, 47.965), "states": ("MT", "ID")},
    "priestriver": {"name": "Priest River, Spirit Lake and Priest Lake", "box": (-117.05, 47.965, -116.60, 48.545), "states": ("ID",)},
    "sandpoint": {"name": "Sandpoint, Clark Fork and Lake Pend Oreille", "box": (-116.60, 47.965, -115.80, 48.545), "states": ("ID", "MT")},
    "libby": {"name": "Libby, Noxon and the Cabinet Mountains", "box": (-115.80, 47.965, -115.00, 48.545), "states": ("MT",)},
    "upperpriest": {"name": "Upper Priest Lake and the Selkirk Crest", "box": (-117.05, 48.545, -116.60, 49.0), "states": ("ID",)},
    "bonnersferry": {"name": "Bonners Ferry, Moyie Springs and the Purcells", "box": (-116.60, 48.545, -115.80, 49.0), "states": ("ID", "MT")},
    "yaak": {"name": "Yaak, Eureka and Lake Koocanusa", "box": (-115.80, 48.545, -115.00, 49.0), "states": ("MT",)},
    "potlatch": {"name": "Potlatch, Plummer and the Palouse Range", "box": (-117.05, 46.805, -116.60, 47.385), "states": ("ID",)},
    "stmaries": {"name": "St. Maries, Clarkia and Bovill", "box": (-116.60, 46.805, -115.80, 47.385), "states": ("ID",)},
    "upperstjoe": {"name": "The upper St. Joe and the Bitterroot Divide", "box": (-115.80, 46.805, -115.00, 47.385), "states": ("ID", "MT")},
    "superior": {"name": "Superior, Alberton and the Ninemile", "box": (-115.00, 46.805, -114.20, 47.385), "states": ("MT", "ID")},
    "lewiston": {"name": "Lewiston, Moscow and Lapwai", "box": (-117.05, 46.225, -116.60, 46.805), "states": ("ID", "WA")},
    "orofino": {"name": "Orofino, Dworshak Reservoir and Weippe", "box": (-116.60, 46.225, -115.80, 46.805), "states": ("ID",)},
    "northfork": {"name": "The North Fork Clearwater and Weitas Creek", "box": (-115.80, 46.225, -115.00, 46.805), "states": ("ID",)},
    "lolopass": {"name": "Lolo Pass, Powell and the Great Burn", "box": (-115.00, 46.225, -114.20, 46.805), "states": ("ID", "MT")},
    "craigmountain": {"name": "Craig Mountain and the lower Salmon River", "box": (-117.05, 45.65, -116.60, 46.225), "states": ("ID", "OR", "WA")},
    "grangeville": {"name": "Grangeville, White Bird and Kooskia", "box": (-116.60, 45.65, -115.80, 46.225), "states": ("ID", "OR"), "shown_as": ("ID",)},
    "elkcity": {"name": "Elk City, Lowell and the Selway River", "box": (-115.80, 45.645, -115.00, 46.225), "states": ("ID",)},
    "selway": {"name": "The Selway-Bitterroot Wilderness", "box": (-115.00, 45.645, -114.20, 46.225), "states": ("ID", "MT")},
    "riggins": {"name": "Riggins, Burgdorf and Marshall Mountain", "box": (-116.45, 45.065, -115.80, 45.65), "states": ("ID",)},
    "warren": {"name": "Warren, Big Creek and the Salmon River", "box": (-115.80, 45.065, -115.00, 45.645), "states": ("ID",)},
    "frankchurch": {"name": "The Frank Church Wilderness and Shoup", "box": (-115.00, 45.065, -114.20, 45.645), "states": ("ID", "MT"), "shown_as": ("ID",)},
    "leadore": {"name": "Leadore, Gilmore and the Beaverhead Mountains", "box": (-113.40, 44.485, -112.60, 45.065), "states": ("ID", "MT")},
    "centennial": {"name": "Lima, Monida and the Centennial Valley", "box": (-112.60, 44.485, -111.80, 45.065), "states": ("MT", "ID")},
    "islandpark": {"name": "West Yellowstone, Henrys Lake and Island Park", "box": (-111.80, 44.485, -111.05, 45.065), "states": ("MT", "ID")},
    "mackay": {"name": "Mackay and the Lost River Range", "box": (-114.20, 43.905, -113.40, 44.485), "states": ("ID",)},
    "birchcreek": {"name": "Birch Creek and the southern Lemhi Range", "box": (-113.40, 43.905, -112.60, 44.485), "states": ("ID", "MT"), "shown_as": ("ID",)},
    "dubois": {"name": "Dubois, Spencer and Camas Meadows", "box": (-112.60, 43.905, -111.80, 44.485), "states": ("ID", "MT"), "shown_as": ("ID",)},
    "ashton": {"name": "Ashton, St. Anthony and Big Springs", "box": (-111.80, 43.905, -111.05, 44.485), "states": ("ID",)},
    "copperbasin": {"name": "Copper Basin, Craters of the Moon and the Pioneer Mountains", "box": (-114.20, 43.325, -113.40, 43.905), "states": ("ID",)},
    "arco": {"name": "Arco, Howe and the Big Desert", "box": (-113.40, 43.325, -112.60, 43.905), "states": ("ID",)},
    "idahofalls": {"name": "Idaho Falls, Rigby and Menan", "box": (-112.60, 43.325, -111.80, 43.905), "states": ("ID",)},
    "driggs": {"name": "Rexburg, Driggs and the Big Hole Mountains", "box": (-111.80, 43.325, -111.05, 43.905), "states": ("ID",)},
    "gooding": {"name": "Gooding, Shoshone and Hagerman", "box": (-115.00, 42.745, -114.20, 43.325), "states": ("ID",)},
    "carey": {"name": "Carey, Richfield and the Great Rift", "box": (-114.20, 42.745, -113.40, 43.325), "states": ("ID",)},
    "aberdeen": {"name": "Aberdeen, American Falls Reservoir and the lava desert", "box": (-113.40, 42.745, -112.60, 43.325), "states": ("ID",)},
    "pocatello": {"name": "Pocatello, Blackfoot and Fort Hall", "box": (-112.60, 42.745, -111.80, 43.325), "states": ("ID",)},
    "grayslake": {"name": "Grays Lake, Caribou Mountain and Blackfoot Reservoir", "box": (-111.80, 42.745, -111.05, 43.325), "states": ("ID",)},
    "owyheewest": {"name": "The Owyhee canyonlands and the Little Owyhee", "box": (-117.40, 42.165, -116.60, 42.745), "states": ("ID", "OR")},
    "grasmere": {"name": "Grasmere, Riddle and Battle Creek", "box": (-116.60, 42.165, -115.80, 42.745), "states": ("ID",)},
    "bruneaucanyon": {"name": "The Bruneau and Jarbidge canyons", "box": (-115.80, 42.165, -115.00, 42.745), "states": ("ID",)},
    "twinfalls": {"name": "Twin Falls, Buhl and Salmon Falls Creek", "box": (-115.00, 42.165, -114.20, 42.745), "states": ("ID",)},
    "burley": {"name": "Burley, Oakley and the Albion Mountains", "box": (-114.20, 42.165, -113.40, 42.745), "states": ("ID",)},
    "malta": {"name": "Malta, Rockland and the Sublett Range", "box": (-113.40, 42.165, -112.60, 42.745), "states": ("ID",)},
    "malad": {"name": "Malad, Lava Hot Springs and the Bannock Range", "box": (-112.60, 42.165, -111.80, 42.745), "states": ("ID",)},
    "sodasprings": {"name": "Soda Springs, Montpelier and the Bear River Range", "box": (-111.80, 42.165, -111.05, 42.745), "states": ("ID",)},
    # Utah and Wyoming, same grid (utah.py, wyoming.py), in the order to build them. Not built yet. The top row of Utah starts at
    # 42.165, so it holds a strip of Idaho. The state line sets the edges at -111.05 (Wyoming's west), 41.005 (its south, over Utah),
    # -109.05 (Utah's east) and -104.05 (Wyoming's east). The true line runs up to 700 m off those numbers, so a square on a line
    # names both states. First along the Idaho line: the Tetons, Star Valley, Bear Lake, Logan.
    "jackson": {"name": "Jackson, the Tetons and Moran", "box": (-111.05, 43.325, -110.20, 43.905), "states": ("WY", "ID")},
    "alpine": {"name": "Alpine, Thayne and Bondurant", "box": (-111.05, 42.745, -110.20, 43.325), "states": ("WY", "ID")},
    "starvalley": {"name": "Afton, Smoot and the Salt River Range", "box": (-111.05, 42.165, -110.20, 42.745), "states": ("WY", "ID")},
    "kemmerer": {"name": "Kemmerer, Cokeville and Fossil Butte", "box": (-111.05, 41.585, -110.20, 42.165), "states": ("WY", "ID", "UT")},
    "evanston": {"name": "Evanston, Fort Bridger and Lyman", "box": (-111.05, 41.005, -110.20, 41.585), "states": ("WY", "UT")},
    "bearlake": {"name": "Bear Lake, Garden City and Logan Canyon", "box": (-111.80, 41.585, -111.05, 42.165), "states": ("UT", "ID")},
    "logan": {"name": "Logan, Tremonton and the Wellsville Mountains", "box": (-112.60, 41.585, -111.80, 42.165), "states": ("UT", "ID")},
    "huntsville": {"name": "Huntsville, Morgan and Monte Cristo", "box": (-111.80, 41.005, -111.05, 41.585), "states": ("UT",)},
    "ogden": {"name": "Ogden, Brigham City and Willard Bay", "box": (-112.60, 41.005, -111.80, 41.585), "states": ("UT",)},
    "raftriver": {"name": "Park Valley, Snowville and the Raft River Mountains", "box": (-113.40, 41.585, -112.60, 42.165), "states": ("UT", "ID")},
    "grousecreek": {"name": "Grouse Creek, Lynn and the Goose Creek Mountains", "box": (-114.20, 41.585, -113.40, 42.165), "states": ("UT", "ID", "NV")},
    "lakeside": {"name": "Lakeside, the Hogup Mountains and the west Great Salt Lake", "box": (-113.40, 41.005, -112.60, 41.585), "states": ("UT",)},
    "lucin": {"name": "Lucin, the Pilot Range and the north Salt Desert", "box": (-114.20, 41.005, -113.40, 41.585), "states": ("UT", "NV")},
    # Down through Utah to Moab. Southern Utah follows below.
    "wendover": {"name": "Wendover, the Bonneville Salt Flats and the Silver Island Mountains", "box": (-114.20, 40.425, -113.40, 41.005), "states": ("UT", "NV")},
    "skullvalley": {"name": "Skull Valley, the Cedar Mountains and Deseret Peak", "box": (-113.40, 40.425, -112.60, 41.005), "states": ("UT",)},
    "saltlakecity": {"name": "Salt Lake City, Tooele and the Oquirrh Mountains", "box": (-112.60, 40.425, -111.80, 41.005), "states": ("UT",)},
    "parkcity": {"name": "Park City, Heber City and Kamas", "box": (-111.80, 40.425, -111.00, 41.005), "states": ("UT", "WY")},
    "highuintas": {"name": "Mirror Lake, Kings Peak and the High Uintas", "box": (-111.00, 40.425, -110.20, 41.005), "states": ("UT", "WY")},
    "flaminggorge": {"name": "Vernal, Manila and Flaming Gorge", "box": (-110.20, 40.425, -109.40, 41.005), "states": ("UT", "WY")},
    "brownspark": {"name": "Browns Park and Diamond Mountain", "box": (-109.40, 40.425, -109.05, 41.005), "states": ("UT", "WY")},
    "ibapah": {"name": "Ibapah, Gold Hill and the Deep Creek Range", "box": (-114.20, 39.845, -113.40, 40.425), "states": ("UT", "NV")},
    "dugway": {"name": "Dugway, Simpson Springs and the Dugway Range", "box": (-113.40, 39.845, -112.60, 40.425), "states": ("UT",)},
    "eureka": {"name": "Eureka, Vernon and Fivemile Pass", "box": (-112.60, 39.845, -111.80, 40.425), "states": ("UT",)},
    "provo": {"name": "Provo, Spanish Fork and Strawberry Reservoir", "box": (-111.80, 39.845, -111.00, 40.425), "states": ("UT",)},
    "duchesne": {"name": "Duchesne, Tabiona and Starvation Reservoir", "box": (-111.00, 39.845, -110.20, 40.425), "states": ("UT",)},
    "roosevelt": {"name": "Roosevelt, Ouray and the Uinta Basin", "box": (-110.20, 39.845, -109.40, 40.425), "states": ("UT",)},
    "jensen": {"name": "Jensen, Bonanza and Dinosaur National Monument", "box": (-109.40, 39.845, -109.05, 40.425), "states": ("UT",)},
    "partoun": {"name": "Partoun, Trout Creek and the Confusion Range", "box": (-114.20, 39.265, -113.40, 39.845), "states": ("UT", "NV")},
    "houserange": {"name": "The House Range, Swasey Peak and Topaz Mountain", "box": (-113.40, 39.265, -112.60, 39.845), "states": ("UT",)},
    "delta": {"name": "Delta, Nephi and Little Sahara", "box": (-112.60, 39.265, -111.80, 39.845), "states": ("UT",)},
    "ephraim": {"name": "Ephraim, Mount Pleasant and Scofield", "box": (-111.80, 39.265, -111.00, 39.845), "states": ("UT",)},
    "price": {"name": "Price, Helper and Nine Mile Canyon", "box": (-111.00, 39.265, -110.20, 39.845), "states": ("UT",)},
    "desolation": {"name": "Desolation Canyon and the East Tavaputs Plateau", "box": (-110.20, 39.265, -109.40, 39.845), "states": ("UT",)},
    "bookcliffs": {"name": "The Book Cliffs and PR Spring", "box": (-109.40, 39.265, -109.05, 39.845), "states": ("UT",)},
    "garrison": {"name": "Garrison, Notch Peak and the Burbank Hills", "box": (-114.20, 38.685, -113.40, 39.265), "states": ("UT", "NV")},
    "sevierlake": {"name": "Sevier Lake, the Cricket Mountains and Black Rock", "box": (-113.40, 38.685, -112.60, 39.265), "states": ("UT",)},
    "fillmore": {"name": "Fillmore, Richfield and Salina", "box": (-112.60, 38.685, -111.80, 39.265), "states": ("UT",)},
    "ferron": {"name": "Ferron, Emery and the Wasatch Plateau", "box": (-111.80, 38.685, -111.00, 39.265), "states": ("UT",)},
    "sanrafael": {"name": "The San Rafael Swell and Buckhorn Wash", "box": (-111.00, 38.685, -110.20, 39.265), "states": ("UT",)},
    "greenriverut": {"name": "Green River, Crescent Junction and Thompson Springs, Utah", "box": (-110.20, 38.685, -109.40, 39.265), "states": ("UT",)},
    "cisco": {"name": "Cisco, Dewey Bridge and Fisher Towers", "box": (-109.40, 38.685, -109.05, 39.265), "states": ("UT",)},
    "indianpeak": {"name": "Indian Peak, Hamlin Valley and the Wah Wah Mountains", "box": (-114.20, 38.105, -113.40, 38.685), "states": ("UT", "NV")},
    "milford": {"name": "Milford, Beaver and Frisco", "box": (-113.40, 38.105, -112.60, 38.685), "states": ("UT",)},
    "marysvale": {"name": "Marysvale, Junction and the Tushar Mountains", "box": (-112.60, 38.105, -111.80, 38.685), "states": ("UT",)},
    "capitolreef": {"name": "Loa, Fish Lake and Capitol Reef", "box": (-111.80, 38.105, -111.00, 38.685), "states": ("UT",)},
    "hanksville": {"name": "Hanksville, Goblin Valley and Factory Butte", "box": (-111.00, 38.105, -110.20, 38.685), "states": ("UT",)},
    "moab": {"name": "Moab, Canyonlands and Dead Horse Point", "box": (-110.20, 38.105, -109.40, 38.685), "open": (-109.70, 38.48, -109.42, 38.66), "states": ("UT",)},
    "lasal": {"name": "La Sal, Geyser Pass and the La Sal Mountains", "box": (-109.40, 38.105, -109.05, 38.685), "states": ("UT",)},
    # Southern Utah, down to the Arizona line (37.0; the squares end 500 m past it).
    "enterpriseut": {"name": "Enterprise, Beryl and the Escalante Desert", "box": (-114.20, 37.525, -113.40, 38.105), "states": ("UT", "NV")},
    "cedarcity": {"name": "Cedar City, Parowan and Brian Head", "box": (-113.40, 37.525, -112.60, 38.105), "states": ("UT",)},
    "panguitch": {"name": "Panguitch, Bryce Canyon and Tropic", "box": (-112.60, 37.525, -111.80, 38.105), "states": ("UT",)},
    "escalante": {"name": "Escalante, Boulder and the Burr Trail", "box": (-111.80, 37.525, -111.00, 38.105), "states": ("UT",)},
    "henrymountains": {"name": "The Henry Mountains, Ticaboo and Hite", "box": (-111.00, 37.525, -110.20, 38.105), "states": ("UT",)},
    "abajos": {"name": "Blanding, the Abajo Mountains and Natural Bridges", "box": (-110.20, 37.525, -109.40, 38.105), "states": ("UT",)},
    "monticello": {"name": "Monticello, Utah and Ucolo", "box": (-109.40, 37.525, -109.05, 38.105), "states": ("UT",)},
    "stgeorge": {"name": "St. George, Gunlock and the Beaver Dam Mountains", "box": (-114.20, 36.995, -113.40, 37.525), "states": ("UT", "NV")},
    "zion": {"name": "Zion, Hurricane and Springdale", "box": (-113.40, 36.995, -112.60, 37.525), "states": ("UT",)},
    "kanab": {"name": "Kanab, Alton and the Paria River", "box": (-112.60, 36.995, -111.80, 37.525), "states": ("UT",)},
    "bigwater": {"name": "Big Water, Smoky Mountain and the Kaiparowits Plateau", "box": (-111.80, 36.995, -111.00, 37.525), "states": ("UT",)},
    "lakepowell": {"name": "Lake Powell, Halls Crossing and Navajo Mountain", "box": (-111.00, 36.995, -110.20, 37.525), "states": ("UT",)},
    "bluff": {"name": "Bluff, Mexican Hat and Cedar Mesa", "box": (-110.20, 36.995, -109.40, 37.525), "states": ("UT",)},
    "hovenweep": {"name": "Hovenweep, Aneth and Montezuma Creek", "box": (-109.40, 36.995, -109.05, 37.525), "states": ("UT",)},
    # The rest of western Montana, from the Bitterroots to Great Falls, and northern Nevada (north of 39.845).
    "stryker": {"name": "Fortine, Stryker and Polebridge", "box": (-115.00, 48.545, -114.20, 49.0), "states": ("MT",)},
    "kalispell": {"name": "Kalispell, Whitefish and Marion", "box": (-115.00, 47.965, -114.20, 48.545), "states": ("MT",)},
    "hotsprings": {"name": "Hot Springs, Elmo and Big Arm", "box": (-115.00, 47.385, -114.20, 47.965), "states": ("MT",)},
    "glacier": {"name": "Glacier: Lake McDonald, Logan Pass and Many Glacier", "box": (-114.20, 48.545, -113.40, 49.0), "states": ("MT",)},
    "hungryhorse": {"name": "Hungry Horse, West Glacier and Essex", "box": (-114.20, 47.965, -113.40, 48.545), "states": ("MT",)},
    "polson": {"name": "Polson, Swan Lake and Condon", "box": (-114.20, 47.385, -113.40, 47.965), "states": ("MT",)},
    "browning": {"name": "Browning and the east side of Glacier", "box": (-113.40, 48.545, -112.60, 49.0), "states": ("MT",)},
    "eastglacier": {"name": "East Glacier, Heart Butte and the Great Bear Wilderness", "box": (-113.40, 47.965, -112.60, 48.545), "states": ("MT",)},
    "bobmarshall": {"name": "The Bob Marshall Wilderness and Benchmark", "box": (-113.40, 47.385, -112.60, 47.965), "states": ("MT",)},
    "lincoln": {"name": "Lincoln, Ovando and the Scapegoat Wilderness", "box": (-113.40, 46.805, -112.60, 47.385), "states": ("MT",)},
    "cutbank": {"name": "Cut Bank and Sunburst", "box": (-112.60, 48.545, -111.80, 49.0), "states": ("MT",)},
    "conrad": {"name": "Conrad, Valier and Shelby", "box": (-112.60, 47.965, -111.80, 48.545), "states": ("MT",)},
    "choteau": {"name": "Choteau, Augusta and Fairfield", "box": (-112.60, 47.385, -111.80, 47.965), "states": ("MT",)},
    "wolfcreek": {"name": "Wolf Creek, Craig and Holter Lake", "box": (-112.60, 46.805, -111.80, 47.385), "states": ("MT",)},
    "helena": {"name": "Helena, Elliston and Basin", "box": (-112.60, 46.225, -111.80, 46.805), "states": ("MT",)},
    "virginiacity": {"name": "Virginia City, Twin Bridges and the Ruby Valley", "box": (-112.60, 45.065, -111.80, 45.645), "states": ("MT",)},
    "sweetgrass": {"name": "The Sweet Grass Hills and Whitlash", "box": (-111.80, 48.545, -111.05, 49.0), "states": ("MT",)},
    "tiber": {"name": "Galata, Tiber Reservoir and the Marias River", "box": (-111.80, 47.965, -111.05, 48.545), "states": ("MT",)},
    "greatfalls": {"name": "Great Falls, Fort Shaw and Ulm", "box": (-111.80, 47.385, -111.05, 47.965), "states": ("MT",)},
    "cascademt": {"name": "Cascade, Montana and the north Big Belt Mountains", "box": (-111.80, 46.805, -111.05, 47.385), "states": ("MT",)},
    "townsend": {"name": "Townsend, Canyon Ferry and the Big Belt Mountains", "box": (-111.80, 46.225, -111.05, 46.805), "states": ("MT",)},
    "threeforks": {"name": "Three Forks, Belgrade and Manhattan", "box": (-111.80, 45.645, -111.05, 46.225), "states": ("MT",)},
    "bigsky": {"name": "Big Sky, Ennis and the Madison Range", "box": (-111.80, 45.065, -111.05, 45.645), "states": ("MT",)},
    "rudyard": {"name": "Joplin, Rudyard and Gildford", "box": (-111.05, 48.545, -110.20, 49.0), "states": ("MT",)},
    "chester": {"name": "Chester and the lower Marias River", "box": (-111.05, 47.965, -110.20, 48.545), "states": ("MT",)},
    "fortbenton": {"name": "Fort Benton, Belt and the Highwood Mountains", "box": (-111.05, 47.385, -110.20, 47.965), "states": ("MT",)},
    "littlebelts": {"name": "Neihart, Monarch and the Little Belt Mountains", "box": (-111.05, 46.805, -110.20, 47.385), "states": ("MT",)},
    "whitesulphur": {"name": "White Sulphur Springs and the Castle Mountains", "box": (-111.05, 46.225, -110.20, 46.805), "states": ("MT",)},
    "bozeman": {"name": "Bozeman, Livingston and the Bridger Range", "box": (-111.05, 45.645, -110.20, 46.225), "states": ("MT",)},
    "paradisevalley": {"name": "Paradise Valley, Emigrant and the Gallatin Range", "box": (-111.05, 45.065, -110.20, 45.645), "states": ("MT",)},
    "vya": {"name": "Vya, Long Valley and the Sheldon Refuge", "box": (-120.01, 41.585, -119.00, 42.165), "states": ("NV", "OR")},
    "denio": {"name": "Denio, Virgin Valley and the Pine Forest Range", "box": (-119.00, 41.585, -118.20, 42.165), "states": ("NV", "OR")},
    "owyheedesert": {"name": "The Owyhee Desert and the Little Owyhee River", "box": (-117.40, 41.585, -116.60, 42.165), "states": ("NV", "OR", "ID")},
    "jackpot": {"name": "Jackpot and Contact", "box": (-115.00, 41.585, -114.20, 42.165), "states": ("NV", "ID")},
    "highrock": {"name": "High Rock Canyon and the Calico Mountains", "box": (-120.01, 41.005, -119.00, 41.585), "states": ("NV",)},
    "blackrock": {"name": "The Black Rock Range and the Jackson Mountains", "box": (-119.00, 41.005, -118.20, 41.585), "states": ("NV",)},
    "midas": {"name": "Midas and the Snowstorm Mountains", "box": (-117.40, 41.005, -116.60, 41.585), "states": ("NV",)},
    "deeth": {"name": "Deeth, Charleston and the Marys River", "box": (-115.80, 41.005, -115.00, 41.585), "states": ("NV",)},
    "wells": {"name": "Wells and Montello", "box": (-115.00, 41.005, -114.20, 41.585), "states": ("NV",)},
    "gerlach": {"name": "Gerlach, the Black Rock Desert and the Smoke Creek Desert", "box": (-120.01, 40.425, -119.00, 41.005), "states": ("NV",)},
    "ryepatch": {"name": "Sulphur, Seven Troughs and Rye Patch Reservoir", "box": (-119.00, 40.425, -118.20, 41.005), "states": ("NV",)},
    "winnemucca": {"name": "Winnemucca, Mill City and Unionville", "box": (-118.20, 40.425, -117.40, 41.005), "states": ("NV",)},
    "battlemountain": {"name": "Battle Mountain and Valmy", "box": (-117.40, 40.425, -116.60, 41.005), "states": ("NV",)},
    "carlin": {"name": "Carlin and Beowawe", "box": (-116.60, 40.425, -115.80, 41.005), "states": ("NV",)},
    "pequop": {"name": "Clover Valley, Spruce Mountain and the Pequop Mountains", "box": (-115.00, 40.425, -114.20, 41.005), "states": ("NV",)},
    "pyramidlake": {"name": "Pyramid Lake and the Lake Range", "box": (-120.01, 39.845, -119.00, 40.425), "states": ("NV",)},
    "lovelock": {"name": "Lovelock and the Humboldt Sink", "box": (-119.00, 39.845, -118.20, 40.425), "states": ("NV",)},
    "dixievalley": {"name": "Dixie Valley and the Tobin Range", "box": (-118.20, 39.845, -117.40, 40.425), "states": ("NV",)},
    "cortez": {"name": "Mount Lewis, Cortez and the Reese River", "box": (-117.40, 39.845, -116.60, 40.425), "states": ("NV",)},
    "pinevalley": {"name": "Pine Valley and the Roberts Mountains", "box": (-116.60, 39.845, -115.80, 40.425), "states": ("NV",)},
    "rubylake": {"name": "Ruby Lake, Harrison Pass and Huntington Valley", "box": (-115.80, 39.845, -115.00, 40.425), "states": ("NV",)},
    "currie": {"name": "Currie and Cherry Creek", "box": (-115.00, 39.845, -114.20, 40.425), "states": ("NV",)},
    # Eastern Oregon, from the Cascades' foot to Idaho. Strips fit around granite, winom and eaglecap, which are off the grid.
    "maupin": {"name": "Maupin, Shaniko and the lower Deschutes", "box": (-121.4, 45.065, -120.6, 45.645), "states": ("OR",)},
    "condon": {"name": "Condon, Fossil and the lower John Day", "box": (-120.6, 45.065, -119.8, 45.645), "states": ("OR",)},
    "heppner": {"name": "Heppner, Hardman and the Blue Mountains", "box": (-119.8, 45.065, -119.0, 45.645), "states": ("OR",)},
    "madras": {"name": "Madras, Antelope and Lake Billy Chinook", "box": (-121.4, 44.485, -120.6, 45.065), "states": ("OR",)},
    "mitchell": {"name": "Mitchell, the Painted Hills and Clarno", "box": (-120.6, 44.485, -119.8, 45.065), "states": ("OR",)},
    "monument": {"name": "Monument, Spray and Kimberly", "box": (-119.8, 44.485, -119.0, 45.065), "states": ("OR",)},
    "ukiah": {"name": "Ukiah, Dale and the North Fork John Day", "box": (-119.0, 44.5136, -118.8321, 45.2), "states": ("OR",)},
    "pilotrock": {"name": "Pilot Rock, Lehman and Battle Mountain", "box": (-119.0, 45.2, -118.45, 45.645), "states": ("OR",)},
    "meacham": {"name": "Meacham, Starkey and the Grande Ronde River", "box": (-118.45, 45.103, -118.2, 45.645), "states": ("OR",)},
    "lagrande": {"name": "La Grande, Hilgard and Ladd Marsh", "box": (-118.2, 45.103, -117.9, 45.65), "states": ("OR",)},
    "northpowder": {"name": "North Powder, Haines and the Elkhorn foothills", "box": (-118.0041, 44.5136, -117.9, 45.103), "states": ("OR",)},
    "durkee": {"name": "Durkee, Pleasant Valley and Lookout Mountain", "box": (-117.9, 44.485, -117.4, 44.7), "states": ("OR",)},
    "prineville": {"name": "Bend, Redmond and Prineville", "box": (-121.4, 43.905, -120.6, 44.485), "states": ("OR",)},
    "paulina": {"name": "Paulina, Big Summit Prairie and the Ochoco Mountains", "box": (-120.6, 43.905, -119.8, 44.485), "states": ("OR",)},
    "izee": {"name": "Dayville, Izee and the Aldrich Mountains", "box": (-119.8, 43.905, -119.0, 44.485), "states": ("OR",)},
    "johnday": {"name": "John Day, Seneca and the Strawberry Mountains", "box": (-119.0, 43.905, -118.2, 44.5136), "states": ("OR",)},
    "unity": {"name": "Unity, Ironside and the upper Burnt River", "box": (-118.2, 43.905, -117.9, 44.5136), "states": ("OR",)},
    "brogan": {"name": "Brogan, Bridgeport and Malheur Reservoir", "box": (-117.9, 43.905, -117.4, 44.485), "states": ("OR",)},
    "newberry": {"name": "Newberry Crater, Millican and Fort Rock", "box": (-121.4, 43.325, -120.6, 43.905), "states": ("OR",)},
    "hampton": {"name": "Brothers, Hampton and Glass Buttes", "box": (-120.6, 43.325, -119.8, 43.905), "states": ("OR",)},
    "burns": {"name": "Burns, Hines and Riley", "box": (-119.8, 43.325, -119.0, 43.905), "states": ("OR",)},
    "crane": {"name": "Crane, Drewsey and the Harney Valley", "box": (-119.0, 43.325, -118.2, 43.905), "states": ("OR",)},
    "juntura": {"name": "Juntura, Harper and the Malheur River", "box": (-118.2, 43.325, -117.4, 43.905), "states": ("OR",)},
    "summerlake": {"name": "Christmas Valley, Silver Lake and Summer Lake", "box": (-121.4, 42.745, -120.6, 43.325), "states": ("OR",)},
    "abertrim": {"name": "Wagontire, Alkali Lake and Abert Rim", "box": (-120.6, 42.745, -119.8, 43.325), "states": ("OR",)},
    "harneylake": {"name": "Harney Lake, Malheur Lake and Double O", "box": (-119.8, 42.745, -119.0, 43.325), "states": ("OR",)},
    "frenchglen": {"name": "Frenchglen, Diamond and north Steens Mountain", "box": (-119.0, 42.745, -118.2, 43.325), "states": ("OR",)},
    "crowley": {"name": "Crowley, Burns Junction and the Owyhee uplands", "box": (-118.2, 42.745, -117.4, 43.325), "states": ("OR",)},
    "bly": {"name": "Bly, Gearhart Mountain and Drews Reservoir", "box": (-121.4, 41.995, -120.6, 42.745), "states": ("OR",)},
    "lakeview": {"name": "Lakeview, Paisley and the Warner Mountains", "box": (-120.6, 41.995, -120.01, 42.745), "states": ("OR",)},
    "hartmountain": {"name": "Hart Mountain, Plush and the Warner Valley", "box": (-120.01, 42.165, -119.0, 42.745), "states": ("OR",)},
    "alvord": {"name": "Steens Mountain, Fields and the Alvord Desert", "box": (-119.0, 42.165, -118.2, 42.745), "states": ("OR",)},
    "whitehorse": {"name": "Whitehorse, Rome and the Trout Creek Mountains", "box": (-118.2, 42.165, -117.4, 42.745), "states": ("OR",)},
    # Western Oregon, from the Cascades to the ocean.
    "astoria": {"name": "Astoria, Seaside and Cannon Beach", "box": (-124.6, 45.645, -123.8, 46.225), "open": (-124.01, 45.88, -123.92, 45.97), "states": ("OR",)},
    "vernonia": {"name": "Vernonia, Clatskanie and Saddle Mountain", "box": (-123.8, 45.645, -123.0, 46.225), "states": ("OR",)},
    "tillamook": {"name": "Tillamook, Pacific City and Nehalem Bay", "box": (-124.6, 45.065, -123.8, 45.645), "open": (-124.01, 45.30, -123.92, 45.38), "states": ("OR",)},
    "mcminnville": {"name": "McMinnville, Forest Grove and the Tillamook State Forest", "box": (-123.8, 45.065, -123.0, 45.645), "states": ("OR",)},
    "estacada": {"name": "Portland, Estacada and the Clackamas River", "box": (-123.0, 45.065, -122.2, 45.645), "states": ("OR",)},
    "mounthood": {"name": "Mount Hood, Government Camp and Lost Lake", "box": (-122.2, 45.065, -121.4, 45.645), "states": ("OR",)},
    "newport": {"name": "Newport, Lincoln City and Siletz", "box": (-124.6, 44.485, -123.8, 45.065), "open": (-124.10, 44.71, -124.01, 44.80), "states": ("OR",)},
    "corvallis": {"name": "Corvallis, Salem and Marys Peak", "box": (-123.8, 44.485, -123.0, 45.065), "states": ("OR",)},
    "santiam": {"name": "Stayton, Silver Falls and the Santiam Canyon", "box": (-123.0, 44.485, -122.2, 45.065), "states": ("OR",)},
    "mountjefferson": {"name": "Mount Jefferson, Detroit and Olallie Lake", "box": (-122.2, 44.485, -121.4, 45.065), "states": ("OR",)},
    "florenceor": {"name": "Florence, Yachats and Mapleton", "box": (-124.6, 43.905, -123.8, 44.485), "states": ("OR",)},
    "eugene": {"name": "Eugene, Triangle Lake and Alsea", "box": (-123.8, 43.905, -123.0, 44.485), "states": ("OR",)},
    "sweethome": {"name": "Sweet Home, Blue River and the lower McKenzie", "box": (-123.0, 43.905, -122.2, 44.485), "states": ("OR",)},
    "sisters": {"name": "Sisters, McKenzie Pass and the Three Sisters", "box": (-122.2, 43.905, -121.4, 44.485), "states": ("OR",)},
    "coosbay": {"name": "Coos Bay, Reedsport and the southern Oregon Dunes", "box": (-124.6, 43.325, -123.8, 43.905), "states": ("OR",)},
    "elkton": {"name": "Elkton, Drain and Cottage Grove", "box": (-123.8, 43.325, -123.0, 43.905), "states": ("OR",)},
    "oakridge": {"name": "Oakridge, Westfir and the Bohemia mines", "box": (-123.0, 43.325, -122.2, 43.905), "states": ("OR",)},
    "lapine": {"name": "La Pine, Waldo Lake and the Cascade Lakes", "box": (-122.2, 43.325, -121.4, 43.905), "states": ("OR",)},
    "bandon": {"name": "Bandon, Myrtle Point and Powers", "box": (-124.6, 42.745, -123.8, 43.325), "states": ("OR",)},
    "roseburg": {"name": "Roseburg, Myrtle Creek and Winston", "box": (-123.8, 42.745, -123.0, 43.325), "states": ("OR",)},
    "tiller": {"name": "Tiller, Toketee and the North Umpqua", "box": (-123.0, 42.745, -122.2, 43.325), "states": ("OR",)},
    "craterlake": {"name": "Crater Lake, Diamond Lake and Chemult", "box": (-122.2, 42.745, -121.4, 43.325), "states": ("OR",)},
    "brookings": {"name": "Brookings, Gold Beach and the lower Rogue", "box": (-124.6, 41.995, -123.8, 42.745), "states": ("OR",)},
    "grantspass": {"name": "Grants Pass, Cave Junction and the Kalmiopsis", "box": (-123.8, 41.995, -123.0, 42.745), "states": ("OR",)},
    "medford": {"name": "Medford, Ashland and Shady Cove", "box": (-123.0, 41.995, -122.2, 42.745), "states": ("OR",)},
    "klamathfalls": {"name": "Klamath Falls, Fort Klamath and Lake of the Woods", "box": (-122.2, 41.995, -121.4, 42.745), "states": ("OR",)},
    # The rest of Wyoming, west to east.
    "mammoth": {"name": "Yellowstone: Mammoth, Norris and Canyon", "box": (-111.05, 44.485, -110.20, 45.065), "states": ("WY", "MT")},
    "beartooth": {"name": "Cooke City, the Beartooth Highway and Sunlight Basin", "box": (-110.20, 44.485, -109.40, 45.065), "states": ("WY", "MT")},
    "cody": {"name": "Cody, Powell and Clark", "box": (-109.40, 44.485, -108.60, 45.065), "states": ("WY", "MT")},
    "oldfaithful": {"name": "Yellowstone: Old Faithful, Grant Village and Flagg Ranch", "box": (-111.05, 43.905, -110.20, 44.485), "states": ("WY", "ID")},
    "thorofare": {"name": "The Thorofare and the Absaroka Range", "box": (-110.20, 43.905, -109.40, 44.485), "states": ("WY",)},
    "meeteetse": {"name": "Meeteetse, Pitchfork and the Greybull River", "box": (-109.40, 43.905, -108.60, 44.485), "states": ("WY",)},
    "togwotee": {"name": "Dubois, Togwotee Pass and Union Pass", "box": (-110.20, 43.325, -109.40, 43.905), "states": ("WY",)},
    "kirwin": {"name": "Kirwin, Burris and the Owl Creek Mountains", "box": (-109.40, 43.325, -108.60, 43.905), "states": ("WY",)},
    "pinedale": {"name": "Pinedale, Green River Lakes and Gannett Peak", "box": (-110.20, 42.745, -109.40, 43.325), "states": ("WY",)},
    "lander": {"name": "Lander, Fort Washakie and the east Wind Rivers", "box": (-109.40, 42.745, -108.60, 43.325), "states": ("WY",)},
    "bigpiney": {"name": "Big Piney, Marbleton and La Barge", "box": (-110.20, 42.165, -109.40, 42.745), "states": ("WY",)},
    "southpass": {"name": "South Pass City, Atlantic City and the south Wind Rivers", "box": (-109.40, 42.165, -108.60, 42.745), "states": ("WY",)},
    "fontenelle": {"name": "Farson, Fontenelle Reservoir and Granger", "box": (-110.20, 41.585, -109.40, 42.165), "states": ("WY",)},
    "rocksprings": {"name": "Rock Springs, Superior and the Killpecker Dunes", "box": (-109.40, 41.585, -108.60, 42.165), "states": ("WY",)},
    "greenriverwy": {"name": "Green River, McKinnon and Flaming Gorge", "box": (-110.20, 41.005, -109.40, 41.585), "states": ("WY",)},
    "pinemountain": {"name": "Pine Mountain, Little Mountain and Quaking Asp Mountain", "box": (-109.40, 41.005, -108.60, 41.585), "states": ("WY",)},
    "lovell": {"name": "Lovell, Greybull and Bighorn Canyon", "box": (-108.60, 44.485, -107.80, 45.065), "states": ("WY", "MT")},
    "northbighorns": {"name": "Burgess Junction, Dayton and the north Bighorns", "box": (-107.80, 44.485, -107.00, 45.065), "states": ("WY", "MT")},
    "sheridan": {"name": "Sheridan, Story and Clearmont", "box": (-107.00, 44.485, -106.20, 45.065), "states": ("WY", "MT")},
    "recluse": {"name": "Arvada, Recluse and Spotted Horse", "box": (-106.20, 44.485, -105.40, 45.065), "states": ("WY", "MT")},
    "devilstower": {"name": "Devils Tower, Weston and Rocky Point", "box": (-105.40, 44.485, -104.60, 45.065), "states": ("WY", "MT")},
    "bearlodge": {"name": "Aladdin, Alva and the Bear Lodge Mountains", "box": (-104.60, 44.485, -104.05, 45.065), "states": ("WY", "MT")},
    "worland": {"name": "Worland, Basin and Manderson", "box": (-108.60, 43.905, -107.80, 44.485), "states": ("WY",)},
    "cloudpeak": {"name": "Ten Sleep, Hyattville and Cloud Peak", "box": (-107.80, 43.905, -107.00, 44.485), "states": ("WY",)},
    "buffalo": {"name": "Buffalo, Crazy Woman Canyon and Lake De Smet", "box": (-107.00, 43.905, -106.20, 44.485), "states": ("WY",)},
    "gillette": {"name": "Gillette and the Powder River Basin", "box": (-106.20, 43.905, -105.40, 44.485), "states": ("WY",)},
    "moorcroft": {"name": "Moorcroft, Rozet and Keyhole Reservoir", "box": (-105.40, 43.905, -104.60, 44.485), "states": ("WY",)},
    "sundance": {"name": "Sundance, Inyan Kara and the west Black Hills", "box": (-104.60, 43.905, -104.05, 44.485), "states": ("WY",)},
    "thermopolis": {"name": "Thermopolis, Wind River Canyon and Boysen Reservoir", "box": (-108.60, 43.325, -107.80, 43.905), "states": ("WY",)},
    "southbighorns": {"name": "Lysite Mountain and the south Bighorns", "box": (-107.80, 43.325, -107.00, 43.905), "states": ("WY",)},
    "kaycee": {"name": "Kaycee, Barnum and the Hole in the Wall", "box": (-107.00, 43.325, -106.20, 43.905), "states": ("WY",)},
    "wright": {"name": "Wright, Savageton and Pumpkin Buttes", "box": (-106.20, 43.325, -105.40, 43.905), "states": ("WY",)},
    "thunderbasin": {"name": "Teckla and the Thunder Basin National Grassland", "box": (-105.40, 43.325, -104.60, 43.905), "states": ("WY",)},
    "newcastle": {"name": "Newcastle and the south Black Hills of Wyoming", "box": (-104.60, 43.325, -104.05, 43.905), "states": ("WY",)},
    "riverton": {"name": "Riverton, Shoshoni and Hudson", "box": (-108.60, 42.745, -107.80, 43.325), "states": ("WY",)},
    "gashills": {"name": "Moneta, Lysite and the Gas Hills", "box": (-107.80, 42.745, -107.00, 43.325), "states": ("WY",)},
    "casper": {"name": "Casper, Powder River and Natrona", "box": (-107.00, 42.745, -106.20, 43.325), "states": ("WY",)},
    "glenrock": {"name": "Glenrock, Rolling Hills and Parkerton", "box": (-106.20, 42.745, -105.40, 43.325), "states": ("WY",)},
    "douglas": {"name": "Douglas, Bill and Lance Creek", "box": (-105.40, 42.745, -104.60, 43.325), "states": ("WY",)},
    "lusk": {"name": "Lusk, Redbird and the upper Niobrara River", "box": (-104.60, 42.745, -104.05, 43.325), "states": ("WY",)},
    "jeffreycity": {"name": "Jeffrey City, Sweetwater Station and Beaver Rim", "box": (-108.60, 42.165, -107.80, 42.745), "states": ("WY",)},
    "muddygap": {"name": "Muddy Gap, Split Rock and the Ferris Mountains", "box": (-107.80, 42.165, -107.00, 42.745), "states": ("WY",)},
    "alcova": {"name": "Alcova, Shirley Basin and Casper Mountain", "box": (-107.00, 42.165, -106.20, 42.745), "states": ("WY",)},
    "laramiepeak": {"name": "Laramie Peak and the north Laramie Mountains", "box": (-106.20, 42.165, -105.40, 42.745), "states": ("WY",)},
    "glendo": {"name": "Glendo, Guernsey and Esterbrook", "box": (-105.40, 42.165, -104.60, 42.745), "states": ("WY",)},
    "jayem": {"name": "Jay Em, Van Tassell and Fort Laramie", "box": (-104.60, 42.165, -104.05, 42.745), "states": ("WY",)},
    "reddesert": {"name": "Wamsutter, Table Rock and the Red Desert", "box": (-108.60, 41.585, -107.80, 42.165), "states": ("WY",)},
    "rawlins": {"name": "Rawlins, Sinclair and the Great Divide Basin", "box": (-107.80, 41.585, -107.00, 42.165), "states": ("WY",)},
    "hanna": {"name": "Hanna, Elk Mountain and Seminoe Reservoir", "box": (-107.00, 41.585, -106.20, 42.165), "states": ("WY",)},
    "rockriver": {"name": "Rock River, McFadden and Como Bluffs", "box": (-106.20, 41.585, -105.40, 42.165), "states": ("WY",)},
    "wheatland": {"name": "Wheatland, Chugwater and Slater", "box": (-105.40, 41.585, -104.60, 42.165), "states": ("WY",)},
    "torrington": {"name": "Torrington, Lingle and Hawk Springs", "box": (-104.60, 41.585, -104.05, 42.165), "states": ("WY",)},
    "adobetown": {"name": "Bitter Creek, Adobe Town and Kinney Rim", "box": (-108.60, 40.995, -107.80, 41.585), "states": ("WY",)},
    "baggs": {"name": "Baggs, Savery and the west Sierra Madre", "box": (-107.80, 40.995, -107.00, 41.585), "states": ("WY",)},
    "saratoga": {"name": "Saratoga, Encampment and the Snowy Range", "box": (-107.00, 40.995, -106.20, 41.585), "states": ("WY",)},
    "laramie": {"name": "Laramie, Centennial and Woods Landing", "box": (-106.20, 40.995, -105.40, 41.585), "states": ("WY",)},
    "cheyenne": {"name": "Cheyenne, Vedauwoo and Curt Gowdy State Park", "box": (-105.40, 40.995, -104.60, 41.585), "states": ("WY",)},
    "pinebluffs": {"name": "Pine Bluffs, Albin and Carpenter", "box": (-104.60, 40.995, -104.05, 41.585), "states": ("WY",)},
    # Colorado, same grid (colorado.py), the big ski areas first. The state line sets the edges at -109.05 (its west: the column beside
    # Utah is narrow, up to -108.60) and 36.995 (its south, 500 m past the line). The top row ends at 40.995, where Wyoming's
    # squares start, but at 41.005 west of -108.60. The rest of the mountains and the western slope come next.
    "minturn": {"name": "Vail, Beaver Creek and Eagle", "box": (-107.00, 39.265, -106.20, 39.845), "states": ("CO",)},
    "frisco": {"name": "Breckenridge, Keystone and Loveland Pass", "box": (-106.20, 39.265, -105.40, 39.845), "states": ("CO",)},
    "fraser": {"name": "Winter Park, Estes Park and Rocky Mountain National Park", "box": (-106.20, 39.845, -105.40, 40.425), "states": ("CO",)},
    "hahnspeak": {"name": "Steamboat Springs, Hahns Peak and Rabbit Ears Pass", "box": (-107.00, 40.425, -106.20, 40.995), "states": ("CO",)},
    "roaringfork": {"name": "Aspen, Snowmass and Crested Butte", "box": (-107.00, 38.685, -106.20, 39.265), "states": ("CO",)},
    "ophir": {"name": "Telluride, Rico and Purgatory", "box": (-108.60, 37.525, -107.80, 38.105), "states": ("CO",)},
    "gunnison": {"name": "Gunnison, Monarch Pass and Sargents", "box": (-107.00, 38.105, -106.20, 38.685), "states": ("CO",)},
    "platoro": {"name": "Wolf Creek Pass, Platoro and the South San Juans", "box": (-107.00, 36.995, -106.20, 37.525), "states": ("CO",)},
    "animas": {"name": "Silverton, Ouray and Lake City", "box": (-107.80, 37.525, -107.00, 38.105), "states": ("CO",)},
    "kremmling": {"name": "Kremmling, State Bridge and the Gore Range", "box": (-107.00, 39.845, -106.20, 40.425), "states": ("CO",)},
    "fairplay": {"name": "Fairplay, Buena Vista and Hartsel", "box": (-106.20, 38.685, -105.40, 39.265), "states": ("CO",)},
    "glenwood": {"name": "Glenwood Springs, Carbondale and Rifle", "box": (-107.80, 39.265, -107.00, 39.845), "states": ("CO",)},
    "paonia": {"name": "Paonia, Redstone and Marble", "box": (-107.80, 38.685, -107.00, 39.265), "states": ("CO",)},
    "durango": {"name": "Durango, Mancos and Mesa Verde", "box": (-108.60, 36.995, -107.80, 37.525), "states": ("CO",)},
    # Second batch: the Front Range, the southern ranges and the western slope to the Utah line.
    "lyons": {"name": "Boulder, Lyons and Loveland", "box": (-105.40, 39.845, -104.60, 40.425), "states": ("CO",)},
    "poudre": {"name": "Fort Collins, Poudre Canyon and Livermore", "box": (-105.40, 40.425, -104.60, 40.995), "states": ("CO",)},
    "northpark": {"name": "Cameron Pass, Red Feather Lakes and North Park", "box": (-106.20, 40.425, -105.40, 40.995), "states": ("CO",)},
    "evergreen": {"name": "Evergreen, Golden and the Rampart Range", "box": (-105.40, 39.265, -104.60, 39.845), "states": ("CO",)},
    "pikespeak": {"name": "Pikes Peak, Woodland Park and Colorado Springs", "box": (-105.40, 38.685, -104.60, 39.265), "states": ("CO",)},
    "salida": {"name": "Salida, Westcliffe and the northern Sangre de Cristo", "box": (-106.20, 38.105, -105.40, 38.685), "states": ("CO",)},
    "sanddunes": {"name": "Great Sand Dunes, Crestone and Blanca Peak", "box": (-106.20, 37.525, -105.40, 38.105), "states": ("CO",)},
    "wetmountains": {"name": "Cañon City, the Wet Mountains and Pueblo", "box": (-105.40, 38.105, -104.60, 38.685), "states": ("CO",)},
    "flattops": {"name": "The Flat Tops, Trappers Lake and Buford", "box": (-107.80, 39.845, -107.00, 40.425), "states": ("CO",)},
    "grandmesa": {"name": "Grand Mesa, Delta and Grand Junction", "box": (-108.60, 38.685, -107.80, 39.265), "states": ("CO",)},
    "bluemesa": {"name": "Blue Mesa, Cimarron and the Black Canyon", "box": (-107.80, 38.105, -107.00, 38.685), "states": ("CO",)},
    "uncompahgre": {"name": "Montrose, Norwood and the Uncompahgre Plateau", "box": (-108.60, 38.105, -107.80, 38.685), "states": ("CO",)},
    "fruita": {"name": "Fruita, Rabbit Valley and Glade Park", "box": (-109.05, 38.685, -108.60, 39.265), "states": ("CO",)},
    "gateway": {"name": "Gateway, Paradox Valley and Nucla", "box": (-109.05, 38.105, -108.60, 38.685), "states": ("CO",)},
    # Third batch: what was left of the mountains and the west. Only the plains east of -104.60 are not listed.
    "creede": {"name": "Creede, South Fork and the La Garita Mountains", "box": (-107.00, 37.525, -106.20, 38.105), "states": ("CO",)},
    "pagosa": {"name": "Pagosa Springs, Bayfield and Vallecito", "box": (-107.80, 36.995, -107.00, 37.525), "states": ("CO",)},
    "alamosa": {"name": "Alamosa, San Luis and Antonito", "box": (-106.20, 36.995, -105.40, 37.525), "states": ("CO",)},
    "spanishpeaks": {"name": "Cuchara, La Veta and the Spanish Peaks", "box": (-105.40, 36.995, -104.60, 37.525), "states": ("CO",)},
    "walsenburg": {"name": "Walsenburg, Rye and Greenhorn Mountain", "box": (-105.40, 37.525, -104.60, 38.105), "states": ("CO",)},
    "craig": {"name": "Craig, Hayden and the Elkhead Mountains", "box": (-107.80, 40.425, -107.00, 40.995), "states": ("CO",)},
    "meeker": {"name": "Meeker, the White River and Piceance Creek", "box": (-108.60, 39.845, -107.80, 40.425), "states": ("CO",)},
    "debeque": {"name": "De Beque, Parachute and the Roan Plateau", "box": (-108.60, 39.265, -107.80, 39.845), "states": ("CO",)},
    "maybell": {"name": "Maybell, Cross Mountain and Sand Wash Basin", "box": (-108.60, 40.425, -107.80, 40.995), "states": ("CO",)},
    "lodore": {"name": "The Gates of Lodore and Cold Spring Mountain", "box": (-109.05, 40.425, -108.60, 41.005), "states": ("CO",)},
    "rangely": {"name": "Rangely, Dinosaur and Blue Mountain", "box": (-109.05, 39.845, -108.60, 40.425), "states": ("CO",)},
    "douglaspass": {"name": "Douglas Pass, Baxter Pass and the Book Cliffs", "box": (-109.05, 39.265, -108.60, 39.845), "states": ("CO",)},
    "dovecreek": {"name": "Dove Creek, Egnar and Slick Rock", "box": (-109.05, 37.525, -108.60, 38.105), "states": ("CO",)},
    "utemountain": {"name": "Ute Mountain, Towaoc and Canyons of the Ancients", "box": (-109.05, 36.995, -108.60, 37.525), "states": ("CO",)},
    "cambridge": {"name": "Cambridge and Brownlee Reservoir", "box": (-117.40, 44.485, -116.45, 44.70), "states": ("ID", "OR")},      # the strip between weiser, eaglecap and mccall
    # Washington, on the same grid, best riding and hiking first, the east side first. "WA" picks its sources (tools/washington.py).
    # Idaho's western squares stop at -117.05, so the strip from there to the grid line at -117.40 is six narrow squares of its own.
    # South row: from 45.645, or 45.65 beside eaglecap and craigmountain; it holds a strip of Oregon. North row: to the border, 49.0.
    # Still Oregon's to cover, on the row below: the Columbia shore south of 45.645 (Vancouver, Camas, Washougal), and Cathlamet.
    # Clarkston, Asotin and the Snake's west bank lie inside lewiston and craigmountain: add "WA" to those two when they are next built.
    "chewelah": {"name": "Chewelah, Loon Lake and Calispell Peak", "box": (-118.20, 47.965, -117.40, 48.545), "states": ("WA",)},
    "colville": {"name": "Colville, Kettle Falls and Northport", "box": (-118.20, 48.545, -117.40, 49.00), "states": ("WA",)},
    "republic": {"name": "Republic, Curlew and Sherman Pass", "box": (-119.00, 48.545, -118.20, 49.00), "states": ("WA",)},
    "metaline": {"name": "Metaline Falls, Sullivan Lake and Salmo Mountain", "box": (-117.40, 48.545, -117.05, 49.00), "states": ("WA",)},
    "usk": {"name": "Usk, Cusick and the Pend Oreille River", "box": (-117.40, 47.965, -117.05, 48.545), "states": ("WA",)},
    "tonasket": {"name": "Tonasket, Oroville and Conconully", "box": (-119.80, 48.545, -119.00, 49.00), "states": ("WA",)},
    "winthrop": {"name": "Winthrop, Twisp and Pateros", "box": (-120.60, 47.965, -119.80, 48.545), "states": ("WA",)},
    "mazama": {"name": "Mazama and the Pasayten Wilderness", "box": (-120.60, 48.545, -119.80, 49.00), "states": ("WA",)},
    "cleelum": {"name": "Cle Elum, Liberty and Easton", "box": (-121.40, 46.805, -120.60, 47.385), "states": ("WA",)},
    "leavenworth": {"name": "Leavenworth, Lake Wenatchee and Stevens Pass", "box": (-121.40, 47.385, -120.60, 47.965), "states": ("WA",)},
    "wenatchee": {"name": "Wenatchee, Entiat and Chelan", "box": (-120.60, 47.385, -119.80, 47.965), "states": ("WA",)},
    "whitepass": {"name": "White Pass, Rimrock Lake and Naches", "box": (-121.40, 46.225, -120.60, 46.805), "states": ("WA",)},
    "ellensburg": {"name": "Ellensburg, Vantage and Quincy", "box": (-120.60, 46.805, -119.80, 47.385), "states": ("WA",)},
    "stehekin": {"name": "Stehekin, Holden and Rainy Pass", "box": (-121.40, 47.965, -120.60, 48.545), "states": ("WA",)},
    "rosslake": {"name": "Ross Lake, Diablo and Harts Pass", "box": (-121.40, 48.545, -120.60, 49.00), "states": ("WA",)},
    "dayton": {"name": "Dayton, Pomeroy and Starbuck", "box": (-118.20, 46.225, -117.40, 46.805), "states": ("WA",)},
    "wenaha": {"name": "Tollgate, Troy and Oregon Butte", "box": (-118.20, 45.65, -117.40, 46.225), "states": ("WA", "OR")},
    "mountspokane": {"name": "Mount Spokane, Spokane Valley and Liberty Lake", "box": (-117.40, 47.385, -117.05, 47.965), "states": ("WA",)},
    "okanogan": {"name": "Omak, Okanogan and Bridgeport", "box": (-119.80, 47.965, -119.00, 48.545), "states": ("WA",)},
    "spokane": {"name": "Spokane, Cheney and Deer Park", "box": (-118.20, 47.385, -117.40, 47.965), "states": ("WA",)},
    "goldendale": {"name": "Goldendale, Klickitat and Lyle", "box": (-121.40, 45.645, -120.60, 46.225), "states": ("WA", "OR")},
    "yakima": {"name": "Yakima, Toppenish and Sunnyside", "box": (-120.60, 46.225, -119.80, 46.805), "states": ("WA",)},
    "bankslake": {"name": "Coulee City, Banks Lake and Mansfield", "box": (-119.80, 47.385, -119.00, 47.965), "states": ("WA",)},
    "juniperdunes": {"name": "Kahlotus, Connell and Juniper Dunes", "box": (-119.00, 46.225, -118.20, 46.805), "states": ("WA",)},
    "moseslake": {"name": "Moses Lake, Othello and Ephrata", "box": (-119.80, 46.805, -119.00, 47.385), "states": ("WA",)},
    "anatone": {"name": "Anatone, Fields Spring and Flora", "box": (-117.40, 45.65, -117.05, 46.225), "states": ("WA", "OR")},
    "wallawalla": {"name": "Walla Walla, Milton-Freewater and Pendleton", "box": (-119.00, 45.645, -118.20, 46.225), "states": ("WA", "OR")},
    "nespelem": {"name": "Nespelem, Keller and the Sanpoil River", "box": (-119.00, 47.965, -118.20, 48.545), "states": ("WA",)},
    "wilbur": {"name": "Wilbur, Creston and Almira", "box": (-119.00, 47.385, -118.20, 47.965), "states": ("WA",)},
    "richland": {"name": "Richland, Pasco and the Hanford Reach", "box": (-119.80, 46.225, -119.00, 46.805), "states": ("WA",)},
    "kennewick": {"name": "Kennewick, Umatilla and Hermiston", "box": (-119.80, 45.645, -119.00, 46.225), "states": ("WA", "OR")},
    "bickleton": {"name": "Bickleton, Roosevelt and Arlington", "box": (-120.60, 45.645, -119.80, 46.225), "states": ("WA", "OR")},
    "rocklake": {"name": "Sprague, St. John and Rock Lake", "box": (-118.20, 46.805, -117.40, 47.385), "states": ("WA",)},
    "ritzville": {"name": "Ritzville, Odessa and Lind", "box": (-119.00, 46.805, -118.20, 47.385), "states": ("WA",)},
    "tekoa": {"name": "Tekoa, Colfax and Palouse", "box": (-117.40, 46.805, -117.05, 47.385), "states": ("WA",)},
    "pullman": {"name": "Pullman, Colton and Uniontown", "box": (-117.40, 46.225, -117.05, 46.805), "states": ("WA",)},
    "mountadams": {"name": "Mount Adams, Trout Lake and Mount St. Helens", "box": (-122.20, 45.645, -121.40, 46.225), "states": ("WA", "OR")},
    "packwood": {"name": "Packwood, Randle and the Goat Rocks", "box": (-122.20, 46.225, -121.40, 46.805), "states": ("WA",)},
    "rainier": {"name": "Mount Rainier, Greenwater and Enumclaw", "box": (-122.20, 46.805, -121.40, 47.385), "states": ("WA",)},
    "northbend": {"name": "North Bend, Index and Snoqualmie Pass", "box": (-122.20, 47.385, -121.40, 47.965), "states": ("WA",)},
    "darrington": {"name": "Darrington, Marblemount and Granite Falls", "box": (-122.20, 47.965, -121.40, 48.545), "states": ("WA",)},
    "mountbaker": {"name": "Mount Baker, Glacier and Baker Lake", "box": (-122.20, 48.545, -121.40, 49.00), "states": ("WA",)},
    "capitolforest": {"name": "Capitol Forest, Shelton and Montesano", "box": (-123.80, 46.805, -123.00, 47.385), "states": ("WA",)},
    "yacolt": {"name": "Yacolt, Battle Ground and Kalama", "box": (-123.00, 45.645, -122.20, 46.225), "states": ("WA", "OR")},
    "kitsap": {"name": "Seattle, Bremerton and Belfair", "box": (-123.00, 47.385, -122.20, 47.965), "states": ("WA",)},
    "hoodsport": {"name": "Hoodsport, Lake Cushman and Mount Olympus", "box": (-123.80, 47.385, -123.00, 47.965), "states": ("WA",)},
    "portangeles": {"name": "Port Angeles, Sequim and Hurricane Ridge", "box": (-123.80, 47.965, -123.00, 48.545), "open": (-123.58, 47.96, -123.40, 48.06), "states": ("WA",)},
    "forks": {"name": "Forks, La Push and Quinault", "box": (-124.75, 47.385, -123.80, 47.965), "states": ("WA",)},
    "neahbay": {"name": "Neah Bay, Clallam Bay and Ozette", "box": (-124.75, 47.965, -123.80, 48.545), "states": ("WA",)},
    "morton": {"name": "Morton, Chehalis and Castle Rock", "box": (-123.00, 46.225, -122.20, 46.805), "states": ("WA",)},
    "olympia": {"name": "Olympia, Tacoma and Eatonville", "box": (-123.00, 46.805, -122.20, 47.385), "states": ("WA",)},
    "mountvernon": {"name": "Mount Vernon, Port Townsend and Whidbey Island", "box": (-123.00, 47.965, -122.20, 48.545), "states": ("WA",)},
    "bellingham": {"name": "Bellingham, Lynden and Orcas Island", "box": (-123.25, 48.545, -122.20, 49.00), "states": ("WA",)},
    "raymond": {"name": "Raymond, Pe Ell and the Willapa Hills", "box": (-123.80, 46.225, -123.00, 46.805), "states": ("WA",)},
    "graysharbor": {"name": "Aberdeen, Westport and Ocean Shores", "box": (-124.60, 46.805, -123.80, 47.385), "states": ("WA",)},
    "longbeach": {"name": "Long Beach, Ilwaco and Willapa Bay", "box": (-124.60, 46.225, -123.80, 46.805), "open": (-124.11, 46.26, -124.01, 46.34), "states": ("WA",)},
    # California and the Nevada side of Lake Tahoe, on the same grid. California's own sources are in california.py.
    "tahoe": {"name": "Lake Tahoe, Palisades Tahoe and Kirkwood", "box": (-120.60, 38.685, -119.80, 39.265), "states": ("CA", "NV")},
    "truckee": {"name": "Truckee, Donner Summit and Mount Rose", "box": (-120.60, 39.265, -119.80, 39.845), "states": ("CA", "NV")},
    "carsoncity": {"name": "Carson City, Gardnerville and the Pine Nut Mountains", "box": (-119.80, 38.685, -119.00, 39.265), "states": ("NV", "CA")},
    "reno": {"name": "Reno, Virginia City and Fernley", "box": (-119.80, 39.265, -119.00, 39.845), "states": ("NV",)},
    "bearvalley": {"name": "Bear Valley, Sonora Pass and Dodge Ridge", "box": (-120.60, 38.105, -119.80, 38.685), "states": ("CA",)},
    "bridgeport": {"name": "Bridgeport, Walker and Topaz Lake", "box": (-119.80, 38.105, -119.00, 38.685), "states": ("CA", "NV")},
    "groveland": {"name": "Groveland, Hetch Hetchy and El Portal", "box": (-120.60, 37.525, -119.80, 38.105), "states": ("CA",)},
    "yosemite": {"name": "Yosemite, Tioga Pass and June Lake", "box": (-119.80, 37.525, -119.00, 38.105), "states": ("CA",)},
    "mammothlakes": {"name": "Mammoth Lakes, Mono Lake and Benton", "box": (-119.00, 37.525, -118.20, 38.105), "states": ("CA", "NV")},
    "auburn": {"name": "Auburn, Placerville and Foresthill", "box": (-121.40, 38.685, -120.60, 39.265), "states": ("CA",)},
    "downieville": {"name": "Downieville, Nevada City and Sierra City", "box": (-121.40, 39.265, -120.60, 39.845), "states": ("CA",)},
    "huntingtonlake": {"name": "Huntington Lake, Shaver Lake and China Peak", "box": (-119.80, 36.945, -119.00, 37.525), "states": ("CA",)},
    "bishop": {"name": "Bishop, Rock Creek and the Buttermilk", "box": (-119.00, 36.945, -118.20, 37.525), "states": ("CA",)},
    "amador": {"name": "Jackson, San Andreas and Pardee Reservoir", "box": (-121.40, 38.105, -120.60, 38.685), "states": ("CA",)},
    "quincy": {"name": "Quincy, Lake Almanor and Bucks Lake", "box": (-121.40, 39.845, -120.60, 40.425), "states": ("CA",)},
    "frenchmanlake": {"name": "Portola, Frenchman Lake and Honey Lake", "box": (-120.60, 39.845, -120.01, 40.425), "states": ("CA",)},
    "susanville": {"name": "Susanville, Eagle Lake and Westwood", "box": (-121.40, 40.425, -120.60, 41.005), "states": ("CA",)},
    "lassen": {"name": "Lassen Volcanic, Burney and Hat Creek", "box": (-122.20, 40.425, -121.40, 41.005), "states": ("CA",)},
    "buttemeadows": {"name": "Butte Meadows, Mineral and the Ishi Wilderness", "box": (-122.20, 39.845, -121.40, 40.425), "states": ("CA",)},
    "mccloud": {"name": "McCloud, Mount Shasta and Medicine Lake", "box": (-122.20, 41.005, -121.40, 41.585), "states": ("CA",)},
    "mountshasta": {"name": "Mount Shasta City, Weed and Trinity Lake", "box": (-123.00, 41.005, -122.20, 41.585), "states": ("CA",)},
    "redding": {"name": "Redding, Shasta Lake and Weaverville", "box": (-123.00, 40.425, -122.20, 41.005), "states": ("CA",)},
    "stonyford": {"name": "Stonyford, Fouts Springs and Lake Pillsbury", "box": (-123.00, 39.265, -122.20, 39.845), "states": ("CA",)},
    "trinityalps": {"name": "Willow Creek, Hayfork and the Trinity Alps", "box": (-123.80, 40.425, -123.00, 41.005), "states": ("CA",)},
    "alturas": {"name": "Alturas, Cedar Pass and the South Warner Mountains", "box": (-120.60, 41.005, -120.01, 41.585), "states": ("CA",)},
    "samoadunes": {"name": "Eureka, Samoa Dunes and Trinidad", "box": (-124.60, 40.425, -123.80, 41.005), "states": ("CA",)},
    "crescentcity": {"name": "Crescent City, Gasquet and the Smith River", "box": (-124.60, 41.585, -123.80, 41.995), "states": ("CA",)},
    "happycamp": {"name": "Happy Camp, Seiad Valley and the Marble Mountains", "box": (-123.80, 41.585, -123.00, 41.995), "states": ("CA",)},
    "yreka": {"name": "Yreka, Fort Jones and the Shasta Valley", "box": (-123.00, 41.585, -122.20, 41.995), "states": ("CA",)},
    "tulelake": {"name": "Tulelake, Lava Beds and Butte Valley", "box": (-122.20, 41.585, -121.40, 41.995), "states": ("CA",)},
    "orleans": {"name": "Orleans, Forks of Salmon and Somes Bar", "box": (-123.80, 41.005, -123.00, 41.585), "states": ("CA",)},
    "redbluff": {"name": "Red Bluff, Paskenta and the Yolla Bolly Mountains", "box": (-123.00, 39.845, -122.20, 40.425), "states": ("CA",)},
    "covelo": {"name": "Covelo, Willits and Fort Bragg", "box": (-123.90, 39.265, -123.00, 39.845), "states": ("CA",)},      # a little wider than the grid: the coast ends just past it
    "cowmountain": {"name": "Ukiah, Cow Mountain and Point Arena", "box": (-123.80, 38.685, -123.00, 39.265), "states": ("CA",)},
    "chico": {"name": "Chico, Oroville and Paradise", "box": (-122.20, 39.265, -121.40, 39.845), "states": ("CA",)},
    "kingscanyon": {"name": "Kings Canyon, Giant Forest and Mineral King", "box": (-119.00, 36.365, -118.20, 36.945), "states": ("CA",)},
    "lonepine": {"name": "Lone Pine, Mount Whitney Portal and Cerro Gordo", "box": (-118.20, 36.365, -117.40, 36.945), "states": ("CA",)},
    "sequoia": {"name": "Camp Nelson, Golden Trout and the Western Divide", "box": (-119.00, 35.785, -118.20, 36.365), "states": ("CA",)},
    "kennedymeadows": {"name": "Kennedy Meadows, Olancha and the South Sierra", "box": (-118.20, 35.785, -117.40, 36.365), "states": ("CA",)},
    "kernriver": {"name": "Kernville, Lake Isabella and the Kern River", "box": (-119.00, 35.205, -118.20, 35.785), "states": ("CA",)},
    "ridgecrest": {"name": "Ridgecrest, Jawbone Canyon and Spangler Hills", "box": (-118.20, 35.205, -117.40, 35.785), "states": ("CA",)},
    "elmirage": {"name": "Mojave, Boron and El Mirage", "box": (-118.20, 34.625, -117.40, 35.205), "states": ("CA",)},
    "stoddardvalley": {"name": "Barstow, Stoddard Valley and Calico", "box": (-117.40, 34.625, -116.60, 35.205), "states": ("CA",)},
    "dumontdunes": {"name": "Baker, Dumont Dunes and Tecopa", "box": (-116.60, 35.205, -115.80, 35.785), "states": ("CA",)},
    "bigbear": {"name": "Big Bear Lake, Lake Arrowhead and Lucerne Valley", "box": (-117.40, 34.045, -116.60, 34.625), "states": ("CA",)},
    "johnsonvalley": {"name": "Johnson Valley, Landers and Joshua Tree", "box": (-116.60, 34.045, -115.80, 34.625), "states": ("CA",)},
    "hungryvalley": {"name": "Hungry Valley, Gorman and Tehachapi", "box": (-119.00, 34.625, -118.20, 35.205), "states": ("CA",)},
    "sangabriels": {"name": "The San Gabriel Mountains, Wrightwood and Palmdale", "box": (-118.20, 34.045, -117.40, 34.625), "states": ("CA",)},
    "idyllwild": {"name": "Idyllwild, the San Jacinto Mountains and Temecula", "box": (-117.40, 33.465, -116.60, 34.045), "states": ("CA",)},
    "ocotillowells": {"name": "Ocotillo Wells, Borrego Springs and Salton City", "box": (-116.60, 32.885, -115.80, 33.465), "states": ("CA",)},
    "glamis": {"name": "Brawley, Glamis and the north Imperial Sand Dunes", "box": (-115.80, 32.885, -115.00, 33.465), "states": ("CA",)},
    "picacho": {"name": "Picacho, the Chocolate Mountains and Cibola", "box": (-115.00, 32.885, -114.20, 33.465), "states": ("CA", "AZ")},
    "jacumba": {"name": "Mount Laguna, Corral Canyon and Plaster City", "box": (-116.60, 32.500, -115.80, 32.885), "states": ("CA",)},
    "buttercup": {"name": "Buttercup, Winterhaven and the south Imperial Sand Dunes", "box": (-115.00, 32.500, -114.20, 32.885), "states": ("CA", "AZ")},
    "elcentro": {"name": "El Centro, Gordons Well and the south Imperial Sand Dunes", "box": (-115.80, 32.500, -115.00, 32.885), "open": (-115.20, 32.70, -115.00, 32.885), "states": ("CA",)},
    "oceanodunes": {"name": "Oceano Dunes, Pismo Beach and Lompoc", "box": (-121.40, 34.625, -120.60, 35.205), "open": (-120.72, 35.00, -120.56, 35.14), "states": ("CA",)},
    "pozo": {"name": "Pozo, La Panza and the northern Carrizo Plain", "box": (-120.60, 35.205, -119.80, 35.785), "states": ("CA",)},
    "ballinger": {"name": "Ballinger Canyon, Cuyama and Mount Pinos", "box": (-119.80, 34.625, -119.00, 35.205), "states": ("CA",)},
    "ojai": {"name": "Ojai, Ventura and the Sespe", "box": (-119.80, 34.045, -119.00, 34.625), "states": ("CA",)},
    "hollister": {"name": "Hollister Hills, Monterey and Salinas", "box": (-122.20, 36.365, -121.40, 36.945), "open": (-121.51, 36.71, -121.38, 36.82), "states": ("CA",)},
    "carnegie": {"name": "Carnegie, Mount Diablo and Livermore", "box": (-122.20, 37.525, -121.40, 38.105), "states": ("CA",)},
    "pointreyes": {"name": "Point Reyes, Mount Tamalpais and San Francisco", "box": (-123.00, 37.525, -122.20, 38.105), "states": ("CA",)},
    "clearlake": {"name": "Clear Lake, Knoxville and Lake Berryessa", "box": (-123.00, 38.685, -122.20, 39.265), "states": ("CA",)},
    "rasor": {"name": "Rasor, Afton Canyon and Ludlow", "box": (-116.60, 34.625, -115.80, 35.205), "states": ("CA",)},
    "palmsprings": {"name": "Palm Springs, Indio and southern Joshua Tree", "box": (-116.60, 33.465, -115.80, 34.045), "states": ("CA",)},
    "julian": {"name": "Julian, Palomar Mountain and Escondido", "box": (-117.40, 32.885, -116.60, 33.465), "states": ("CA",)},
    "panamint": {"name": "Trona, Ballarat and the Panamint Mountains", "box": (-117.40, 35.785, -116.60, 36.365), "states": ("CA",)},
    "deathvalley": {"name": "Death Valley, Stovepipe Wells and Beatty", "box": (-117.40, 36.365, -116.60, 36.945), "states": ("CA", "NV")},
    # the owner's list of the best known places first (27 Dec 2026): Death Valley, Joshua Tree, the coast by Oceano Dunes, Hollister Hills, Big Sur
    "ubehebe": {"name": "Ubehebe Crater, Eureka Dunes and Saline Valley", "box": (-118.20, 36.945, -117.40, 37.525), "states": ("CA", "NV")},
    "joshuatree": {"name": "Eastern Joshua Tree, Cottonwood and the Old Dale mines", "box": (-115.80, 33.465, -115.00, 34.045), "states": ("CA",)},
    "sanluisobispo": {"name": "San Luis Obispo, Montaña de Oro and Morro Bay", "box": (-121.40, 35.205, -120.60, 35.785), "states": ("CA",)},
    "pinnacles": {"name": "Pinnacles, eastern Hollister Hills and Fremont Peak", "box": (-121.40, 36.365, -120.60, 36.945), "states": ("CA",)},
    "bigsur": {"name": "Big Sur, the Ventana Wilderness and Silver Peak", "box": (-122.20, 35.785, -121.40, 36.365), "states": ("CA",)},
    # by visitors, the coast that was missing (28 Dec 2026)
    "santamonica": {"name": "The Santa Monica Mountains, Griffith Park and Simi Valley", "box": (-119.00, 34.045, -118.20, 34.625), "states": ("CA",)},
    "catalina": {"name": "Malibu, Palos Verdes and Catalina Island", "box": (-119.00, 33.280, -118.20, 34.045), "states": ("CA",)},      # a little taller than the grid: the whole island
    "santacruz": {"name": "Santa Cruz, Mission Peak and Henry Coe", "box": (-122.20, 36.945, -121.40, 37.525), "states": ("CA",)},
    "bigbasin": {"name": "Big Basin, Año Nuevo and Half Moon Bay", "box": (-123.00, 36.945, -122.20, 37.525), "states": ("CA",)},
    "redwoodca": {"name": "Redwood National Park, Orick and Klamath", "box": (-124.60, 41.005, -123.80, 41.585), "states": ("CA",)},
    "kingrange": {"name": "Humboldt Redwoods, Shelter Cove and the King Range", "box": (-124.60, 39.845, -123.80, 40.425), "states": ("CA",)},
    "sonomacoast": {"name": "The Sonoma Coast, Salt Point and Armstrong Redwoods", "box": (-123.80, 38.105, -123.00, 38.685), "states": ("CA",)},
    "sonomavalley": {"name": "Santa Rosa, Tomales Point and Sugarloaf Ridge", "box": (-123.00, 38.105, -122.20, 38.685), "states": ("CA",)},
    "santacruzisland": {"name": "Santa Cruz Island and Anacapa Island", "box": (-119.80, 33.465, -119.00, 34.045), "states": ("CA",)},
    "santarosaisland": {"name": "Santa Rosa Island, San Miguel Island and western Santa Cruz Island", "box": (-120.60, 33.465, -119.80, 34.045), "states": ("CA",)},
    "gaviota": {"name": "Santa Barbara, Gaviota and the San Rafael Mountains", "box": (-120.60, 34.045, -119.80, 34.625), "states": ("CA",)},
    "kelsodunes": {"name": "Kelso Dunes, Mitchell Caverns and the Mojave Road", "box": (-115.80, 34.625, -115.00, 35.205), "states": ("CA",)},
    "amboycrater": {"name": "Amboy Crater, Mojave Trails and the Sheephole Mountains", "box": (-115.80, 34.045, -115.00, 34.625), "states": ("CA",)},
    "tronapinnacles": {"name": "Trona Pinnacles, Searles Lake and Randsburg", "box": (-117.40, 35.205, -116.60, 35.785), "states": ("CA",)},
    "sandiego": {"name": "San Diego, Cowles Mountain and Otay Mountain", "box": (-117.40, 32.500, -116.60, 32.885), "states": ("CA",)},
    "orangecounty": {"name": "Crystal Cove, Chino Hills and the Santa Ana Mountains", "box": (-118.20, 33.465, -117.40, 34.045), "states": ("CA",)},
    "frankraines": {"name": "Frank Raines, San Luis Reservoir and eastern Henry Coe", "box": (-121.40, 36.945, -120.60, 37.525), "states": ("CA",)},
    "coldcanyon": {"name": "Stebbins Cold Canyon, Vacaville and the Suisun Marsh", "box": (-122.20, 38.105, -121.40, 38.685), "states": ("CA",)},
    "eelriver": {"name": "Leggett, Richardson Grove, Zenia and the west of the Yolla Bolly", "box": (-123.80, 39.845, -123.00, 40.425), "states": ("CA",)},
    "sanonofre": {"name": "San Onofre, San Clemente and Trestles", "box": (-118.20, 32.885, -117.40, 33.465), "states": ("CA",)},
    "figueroa": {"name": "Figueroa Mountain, San Rafael Wilderness and Santa Maria", "box": (-120.60, 34.625, -119.80, 35.205), "states": ("CA",)},
    "stanislaus": {"name": "Knights Ferry, Caswell and the San Joaquin River", "box": (-121.40, 37.525, -120.60, 38.105), "states": ("CA",)},
    "pineflat": {"name": "Pine Flat Lake, the lower Kings River and Fresno", "box": (-119.80, 36.365, -119.00, 36.945), "states": ("CA",)},
    "carrizo": {"name": "Eastern Carrizo Plain, the Temblor Range and Taft", "box": (-119.80, 35.205, -119.00, 35.785), "states": ("CA",)},
    "sanantonio": {"name": "Lake San Antonio, Lake Nacimiento and King City", "box": (-121.40, 35.785, -120.60, 36.365), "states": ("CA",)},
    "amargosa": {"name": "Shoshone, the Amargosa River and the Nopah Range", "box": (-116.60, 35.785, -115.80, 36.365), "states": ("CA", "NV")},
    "modoc": {"name": "Adin, Ash Creek and the Big Valley Mountains", "box": (-121.40, 41.005, -120.60, 41.585), "states": ("CA",)},
    "gooselake": {"name": "Goose Lake and the North Warner Mountains", "box": (-120.60, 41.585, -120.01, 41.995), "states": ("CA",)},
    # Arizona and New Mexico, on the same grid (26 Dec 2026): the first squares, the best riding and hiking country. Sources: arizona.py, new_mexico.py.
    "snowbowlaz": {"name": "Arizona Snowbowl, the San Francisco Peaks and Cinder Hills", "box": (-111.80, 35.205, -111.00, 35.785), "states": ("AZ",)},
    "sedona": {"name": "Sedona, Flagstaff, Munds Park and Mormon Lake", "box": (-111.80, 34.625, -111.00, 35.205), "states": ("AZ",)},
    "jerome": {"name": "Jerome, Cottonwood, Chino Valley and Sycamore Canyon", "box": (-112.60, 34.625, -111.80, 35.205), "states": ("AZ",)},
    "prescott": {"name": "Prescott, Crown King and the Bradshaw Mountains", "box": (-112.60, 34.045, -111.80, 34.625), "states": ("AZ",)},
    "lakepleasant": {"name": "Lake Pleasant, the Hieroglyphic Mountains and north Phoenix", "box": (-112.60, 33.465, -111.80, 34.045), "states": ("AZ",)},
    "mountlemmon": {"name": "Mount Lemmon, Oracle and San Manuel", "box": (-111.00, 32.305, -110.20, 32.885), "states": ("AZ",)},
    "taos": {"name": "Taos Ski Valley, Red River, Questa and Tres Piedras", "box": (-106.20, 36.365, -105.40, 36.995), "states": ("NM",)},
    "santafenm": {"name": "Ski Santa Fe, Sipapu, the Pecos Wilderness and Espanola", "box": (-106.20, 35.785, -105.40, 36.365), "states": ("NM",)},
    "jemez": {"name": "Los Alamos, Pajarito Mountain and the Jemez Mountains", "box": (-107.00, 35.785, -106.20, 36.365), "states": ("NM",)},
    "sandianm": {"name": "Sandia Peak, Bernalillo and San Ysidro", "box": (-107.00, 35.205, -106.20, 35.785), "states": ("NM",)},
    "cedropeak": {"name": "Albuquerque, Cedro Peak and the Manzano Mountains", "box": (-107.00, 34.625, -106.20, 35.205), "states": ("NM",)},
    "ruidoso": {"name": "Ruidoso, Ski Apache, Cloudcroft and Tularosa", "box": (-106.20, 32.885, -105.40, 33.465), "states": ("NM",)},
    "alamogordo": {"name": "Alamogordo, Red Sands and the Sacramento Mountains", "box": (-106.20, 32.305, -105.40, 32.885), "states": ("NM",)},
    "phoenix": {"name": "Phoenix, the Sierra Estrella and the Maricopa Mountains", "box": (-112.60, 32.885, -111.80, 33.465), "states": ("AZ",)},
    "superstitions": {"name": "The Superstition Mountains, Superior and Florence", "box": (-111.80, 32.885, -111.00, 33.465), "states": ("AZ",)},
    "fourpeaks": {"name": "Four Peaks, Roosevelt Lake and Bartlett Lake", "box": (-111.80, 33.465, -111.00, 34.045), "states": ("AZ",)},
    "payson": {"name": "Payson, Camp Verde and the Mogollon Rim", "box": (-111.80, 34.045, -111.00, 34.625), "states": ("AZ",)},
    "tucson": {"name": "Tucson, the Rincon Mountains and the Santa Rita Mountains", "box": (-111.00, 31.725, -110.20, 32.305), "states": ("AZ",)},
    "grandcanyon": {"name": "Grand Canyon, Tusayan and the North Rim", "box": (-112.60, 35.785, -111.80, 36.365), "states": ("AZ",)},
    "pecosnm": {"name": "Santa Fe, Glorieta and Pecos", "box": (-106.20, 35.205, -105.40, 35.785), "states": ("NM",)},
    "angelfire": {"name": "Angel Fire, Eagle Nest, Cimarron and Valle Vidal", "box": (-105.40, 36.365, -104.60, 36.995), "states": ("NM",)},
    "gila": {"name": "The Gila Wilderness and Lake Roberts", "box": (-108.60, 32.885, -107.80, 33.465), "states": ("NM",)},
    "silvercitynm": {"name": "Silver City, Pinos Altos and the Burro Mountains", "box": (-108.60, 32.305, -107.80, 32.885), "states": ("NM",)},
    "farmington": {"name": "Farmington, Glade Run, the Dunes and Aztec", "box": (-108.60, 36.365, -107.80, 36.995), "states": ("NM",)},
    "robledo": {"name": "The Robledo Mountains, Hatch and White Sands", "box": (-107.00, 32.305, -106.20, 32.885), "states": ("NM",)},
    # The third dozen. patagonia and lascruces end at the border with Mexico.
    "sunriseaz": {"name": "Sunrise Park, Greer and Mount Baldy", "box": (-110.20, 33.465, -109.40, 34.045), "states": ("AZ",)},
    "jacoblake": {"name": "Jacob Lake, Fredonia and the Kaibab Plateau", "box": (-112.60, 36.365, -111.80, 36.995), "states": ("AZ",)},
    "arizonastrip": {"name": "The Arizona Strip, Mount Bangs and the Virgin River Gorge", "box": (-114.20, 36.365, -113.40, 36.995), "states": ("AZ", "NV")},
    "lakehavasu": {"name": "Lake Havasu City, Parker and the Colorado River", "box": (-115.00, 34.045, -114.20, 34.625), "states": ("AZ", "CA")},
    "swansea": {"name": "Swansea, Alamo Lake and the Bill Williams River", "box": (-114.20, 34.045, -113.40, 34.625), "states": ("AZ",)},
    "quartzsite": {"name": "Quartzsite, Ehrenberg and the Dome Rock Mountains", "box": (-115.00, 33.465, -114.20, 34.045), "states": ("AZ", "CA")},
    "patagonia": {"name": "Patagonia, Nogales and the Huachuca Mountains", "box": (-111.00, 31.332, -110.20, 31.725), "states": ("AZ",)},
    "chiricahuas": {"name": "The Chiricahua Mountains and Portal", "box": (-109.40, 31.725, -108.60, 32.305), "states": ("AZ", "NM")},
    "lascruces": {"name": "Las Cruces, the Organ Mountains and the Franklin Mountains", "box": (-107.00, 31.784, -106.20, 32.305), "states": ("NM", "TX")},      # Overpass: see guadalupe
    "chama": {"name": "Chama, Tierra Amarilla and El Vado", "box": (-107.00, 36.365, -106.20, 36.995), "states": ("NM",)},
    "mounttaylor": {"name": "Grants, Mount Taylor and the Rio Puerco", "box": (-107.80, 35.205, -107.00, 35.785), "states": ("NM",)},
    "socorro": {"name": "Socorro, Gordy's Hill and Sevilleta", "box": (-107.00, 34.045, -106.20, 34.625), "states": ("NM",)},
    "carlsbad": {"name": "Carlsbad, Hackberry Lake and Artesia", "box": (-104.60, 32.305, -103.80, 32.885), "states": ("NM",)},
    # The White Mountains of Arizona, and Las Vegas: Red Rock Canyon, Mount Charleston, Valley of Fire and Logandale (27 Dec 2026).
    "alpineaz": {"name": "Alpine, Hannagan Meadow and the Blue Range", "box": (-109.40, 33.465, -108.60, 34.045), "states": ("AZ", "NM")},
    "showlow": {"name": "Pinetop, Show Low and Greens Peak", "box": (-110.20, 34.045, -109.40, 34.625), "states": ("AZ",)},
    "redrocknv": {"name": "Las Vegas, Red Rock Canyon and Mount Charleston", "box": (-115.80, 35.785, -115.00, 36.365), "states": ("NV",)},
    "valleyoffire": {"name": "Valley of Fire, Logandale Trails and Overton", "box": (-115.00, 36.365, -114.20, 36.995), "states": ("NV",)},
    # Arizona and New Mexico by popularity (27 Dec 2026): Lake Mead, Page, Saguaro, Wickenburg, Safford, Oatman, Petrified Forest, Chaco.
    "lakemead": {"name": "Lake Mead, Hoover Dam and Black Canyon", "box": (-115.00, 35.785, -114.20, 36.365), "states": ("NV", "AZ")},
    "page": {"name": "Page, Lees Ferry and the Vermilion Cliffs", "box": (-111.80, 36.365, -111.00, 36.995), "states": ("AZ",)},
    "ironwood": {"name": "Picacho Peak, Ironwood Forest and Saguaro West", "box": (-111.80, 32.305, -111.00, 32.885), "states": ("AZ",)},
    "tucsonmountains": {"name": "The Tucson Mountains, Kitt Peak and Green Valley", "box": (-111.80, 31.725, -111.00, 32.305), "states": ("AZ",)},
    "wickenburg": {"name": "Wickenburg, Vulture Peak and the Box Canyon trails", "box": (-113.40, 33.465, -112.60, 34.045), "states": ("AZ",)},
    "safford": {"name": "Safford, Mount Graham, Hot Well Dunes and Aravaipa", "box": (-110.20, 32.305, -109.40, 32.885), "states": ("AZ",)},
    "cochise": {"name": "Tombstone, Bisbee and Cochise Stronghold", "box": (-110.20, 31.332, -109.40, 32.305), "states": ("AZ",)},
    "oatman": {"name": "Oatman, Bullhead City and Laughlin", "box": (-115.00, 34.625, -114.20, 35.205), "states": ("AZ", "NV", "CA")},
    "petrifiedforest": {"name": "Petrified Forest and Holbrook", "box": (-110.20, 34.625, -109.40, 35.205), "states": ("AZ",)},
    "chaco": {"name": "Chaco Canyon, the Bisti Badlands and Cuba", "box": (-108.60, 35.785, -107.80, 36.365), "states": ("NM",)},
    # The rest of the riding country around Las Vegas, and Sand Mountain (27 Dec 2026; Nellis Dunes is in lakemead). sandmountain starts a little south of the grid, for the whole riding area.
    "jean": {"name": "Jean, Primm, Goodsprings, Cima Dome and Clark Mountain", "box": (-115.80, 35.205, -115.00, 35.785), "states": ("NV", "CA"), "was": ("cimadome",)},      # "was": ids of squares that held the same ground; #go= links to them still open
    "goldbutte": {"name": "Gold Butte, South Cove and Meadview", "box": (-114.20, 35.785, -113.40, 36.365), "states": ("AZ", "NV")},
    "sandmountain": {"name": "Sand Mountain and Fallon", "box": (-119.00, 39.205, -118.20, 39.845), "states": ("NV",)},
    # Arizona and New Mexico, the next twelve (28 Dec 2026), on the same grid. gallup reaches farther west, for the town and its trails. ruby ends at the border with Mexico; the corner of organpipe south of the border holds nothing of ours.
    "williamsaz": {"name": "Williams, Kendrick Peak and the Kaibab National Forest", "box": (-112.60, 35.205, -111.80, 35.785), "states": ("AZ",)},
    "heberaz": {"name": "The Rim Lakes, Heber and Young", "box": (-111.00, 34.045, -110.20, 34.625), "states": ("AZ",)},
    "kingman": {"name": "Kingman, the Hualapai Mountains and Wikieup", "box": (-114.20, 34.625, -113.40, 35.205), "states": ("AZ",)},
    "organpipe": {"name": "Organ Pipe Cactus and Why", "box": (-113.40, 31.725, -112.60, 32.305), "states": ("AZ",)},
    "kofa": {"name": "The Kofa Mountains, Palm Canyon and Castle Dome", "box": (-114.20, 32.885, -113.40, 33.465), "states": ("AZ",)},
    "bouse": {"name": "Bouse, Salome and the Harcuvar Mountains", "box": (-114.20, 33.465, -113.40, 34.045), "states": ("AZ",)},
    "globe": {"name": "Globe, the Pinal Mountains and Kearny", "box": (-111.00, 32.885, -110.20, 33.465), "states": ("AZ",)},
    "ruby": {"name": "Ruby, Arivaca and the Atascosa Mountains", "box": (-111.80, 31.332, -111.00, 31.725), "states": ("AZ",)},
    "elmalpais": {"name": "El Malpais, El Morro and Ramah", "box": (-108.60, 34.625, -107.80, 35.205), "states": ("NM",)},
    "gallup": {"name": "Gallup, the Zuni Mountains and Bluewater Lake", "box": (-108.95, 35.205, -107.80, 35.785), "states": ("NM",)},
    "torc": {"name": "Truth or Consequences, Elephant Butte and the Black Range", "box": (-107.80, 32.885, -107.00, 33.465), "states": ("NM",)},
    "mescalerosands": {"name": "Roswell, Mescalero Sands and Bottomless Lakes", "box": (-104.60, 32.885, -103.80, 33.465), "states": ("NM",)},
    # Ten more (28 Dec 2026), on the same grid.
    "clifton": {"name": "Clifton, Morenci and the Catwalk", "box": (-109.40, 32.885, -108.60, 33.465), "states": ("AZ", "NM")},
    "lakemohave": {"name": "Lake Mohave, Dolan Springs and the Black Mountains", "box": (-115.00, 35.205, -114.20, 35.785), "states": ("AZ", "NV", "CA")},
    "navajolake": {"name": "Navajo Lake, Dulce and the Jicarilla district", "box": (-107.80, 36.365, -107.00, 36.995), "states": ("NM",)},
    "carrizozo": {"name": "Carrizozo, Capitan and White Oaks", "box": (-106.20, 33.465, -105.40, 34.045), "states": ("NM",)},
    "deming": {"name": "Deming, Columbus and Aden Hills", "box": (-107.80, 31.725, -107.00, 32.305), "states": ("NM",)},
    "fortcraig": {"name": "San Antonio, the Quebradas and Bosque del Apache", "box": (-107.00, 33.465, -106.20, 34.045), "states": ("NM",)},
    "ratonnm": {"name": "Raton, Sugarite Canyon and Capulin", "box": (-104.60, 36.365, -103.80, 36.995), "states": ("NM",)},
    "villanueva": {"name": "Las Vegas, Storrie Lake and Villanueva", "box": (-105.40, 35.205, -104.60, 35.785), "states": ("NM",)},
    "magdalena": {"name": "Magdalena, the Very Large Array and the Bear Mountains", "box": (-107.80, 34.045, -107.00, 34.625), "states": ("NM",)},
    "haystacknm": {"name": "Haystack Mountain and the Pecos north of Roswell", "box": (-104.60, 33.465, -103.80, 34.045), "states": ("NM",)},
    # The third round (28 Dec 2026): the best known federal and state land still missing in Nevada, Arizona and New Mexico
    "greatbasin": {"name": "Great Basin National Park, Ely and Cave Lake", "box": (-115.00, 38.685, -114.20, 39.265), "states": ("NV",)},
    "gilanorth": {"name": "Aragon, Horse Springs and the Elk Mountains", "box": (-108.60, 33.465, -107.80, 34.045), "states": ("NM",)},
    "toroweap": {"name": "Toroweap and the western Grand Canyon", "box": (-113.40, 35.785, -112.90, 36.365), "states": ("AZ",)},
    "cathedralgorge": {"name": "Cathedral Gorge, Caliente and Chief Mountain", "box": (-115.00, 37.525, -114.20, 38.105), "states": ("NV",)},
    "mora": {"name": "Mora, Fort Union and Coyote Creek", "box": (-105.40, 35.785, -104.60, 36.365), "states": ("NM",)},
    "toiyabe": {"name": "Arc Dome, Mount Jefferson and Round Mountain", "box": (-117.40, 38.685, -116.60, 39.265), "states": ("NV",)},
    "austinnv": {"name": "Austin, the Toiyabe Range and Hickison", "box": (-117.40, 39.265, -116.60, 39.845), "states": ("NV",)},
    "ashmeadows": {"name": "Ash Meadows, Big Dune and Amargosa Valley", "box": (-116.60, 36.365, -115.80, 36.995), "states": ("NV", "CA")},
    "kanabcreek": {"name": "Kanab Creek, Pipe Spring and Mount Trumbull", "box": (-113.40, 36.365, -112.60, 36.995), "states": ("AZ",)},
    "winslow": {"name": "Winslow, Homolovi and Clear Creek", "box": (-111.00, 34.625, -110.20, 35.205), "states": ("AZ",)},
    "gilabend": {"name": "Gila Bend, Painted Rock and the Woolsey Peak country", "box": (-113.40, 32.885, -112.60, 33.465), "states": ("AZ",)},
    "quemado": {"name": "Quemado Lake, Datil and Pie Town", "box": (-108.60, 34.045, -107.80, 34.625), "states": ("NM",)},
    # Switzerland (26 Dec 2026): the first country outside the United States. Squares of the same size, on a grid of their own from 5.95 E, 45.81 N;
    # a few are longer or shorter at the border, so that no scrap of the country needs a square of its own. regions: the cantons, the one with the
    # most ground first (js/map.js lists a square under each of them).
    "geneva": {"name": "Geneva, Nyon and Carouge", "box": (5.95, 45.81, 6.75, 46.39), "open": (6.02, 46.13, 6.28, 46.28), "states": ("CH",), "country": "Switzerland", "regions": ("Geneva",)},
    "martigny": {"name": "Martigny, Sion, Verbier and Crans-Montana", "box": (6.75, 45.81, 7.55, 46.39), "states": ("CH",), "country": "Switzerland", "regions": ("Valais", "Vaud",)},
    "zermatt": {"name": "Zermatt, Saas-Fee, Visp and Brig", "box": (7.55, 45.81, 8.35, 46.39), "open": (7.62, 45.93, 7.87, 46.11), "states": ("CH",), "country": "Switzerland", "regions": ("Valais",)},
    "ticino": {"name": "Lugano, Locarno and Bellinzona", "box": (8.35, 45.81, 9.15, 46.39), "open": (8.83, 45.9, 9.08, 46.1), "states": ("CH",), "country": "Switzerland", "regions": ("Ticino",)},
    "bregaglia": {"name": "Val Bregaglia and the southern Mesolcina", "box": (9.15, 45.81, 9.95, 46.39), "open": (9.42, 46.27, 9.7, 46.39), "states": ("CH",), "country": "Switzerland", "regions": ("Graubünden",)},
    "poschiavo": {"name": "Val Poschiavo and the Bernina Pass", "box": (9.95, 45.81, 10.75, 46.39), "open": (9.98, 46.25, 10.18, 46.39), "states": ("CH",), "country": "Switzerland", "regions": ("Graubünden",)},
    "lausanne": {"name": "Lausanne, Yverdon and the Vallée de Joux", "box": (5.95, 46.39, 6.75, 46.97), "open": (6.5, 46.46, 6.75, 46.62), "states": ("CH",), "country": "Switzerland", "regions": ("Vaud", "Neuchâtel",)},
    "fribourg": {"name": "Bern, Fribourg, Bulle, Montreux and Gstaad", "box": (6.75, 46.39, 7.55, 46.97), "states": ("CH",), "country": "Switzerland", "regions": ("Fribourg", "Bern", "Vaud", "Neuchâtel",)},
    "interlaken": {"name": "Interlaken, Thun, Grindelwald and Sarnen", "box": (7.55, 46.39, 8.35, 46.97), "open": (7.75, 46.55, 8.08, 46.76), "states": ("CH",), "country": "Switzerland", "regions": ("Bern", "Obwalden", "Lucerne", "Valais",)},
    "gotthard": {"name": "Andermatt, Altdorf, Engelberg and the Gotthard", "box": (8.35, 46.39, 9.15, 46.97), "open": (8.45, 46.53, 8.75, 46.74), "states": ("CH",), "country": "Switzerland", "regions": ("Uri", "Ticino", "Graubünden", "Nidwalden", "Obwalden", "Glarus",)},
    "chur": {"name": "Chur, Davos, St. Moritz and the Hinterrhein", "box": (9.15, 46.39, 9.95, 46.97), "states": ("CH",), "country": "Switzerland", "regions": ("Graubünden",)},
    "engadin": {"name": "Scuol, Zernez, Samnaun and the Swiss National Park", "box": (9.95, 46.39, 10.75, 47.10), "open": (10.17, 46.7, 10.43, 46.9), "states": ("CH",), "country": "Switzerland", "regions": ("Graubünden",)},
    "biel": {"name": "Biel, Solothurn, Neuchâtel and Delémont", "box": (6.35, 46.97, 7.55, 47.55), "open": (7.1, 47.05, 7.4, 47.23), "states": ("CH",), "country": "Switzerland", "regions": ("Bern", "Jura", "Neuchâtel", "Solothurn", "Basel-Landschaft",)},
    "aarau": {"name": "Aarau, Olten, Liestal and Baden", "box": (7.55, 47.25, 8.35, 47.55), "states": ("CH",), "country": "Switzerland", "regions": ("Aargau", "Solothurn", "Basel-Landschaft",)},
    "lucerne": {"name": "Lucerne, Sursee, Burgdorf and Langenthal", "box": (7.55, 46.97, 8.35, 47.25), "states": ("CH",), "country": "Switzerland", "regions": ("Lucerne", "Bern", "Solothurn",)},
    "zurich": {"name": "Zurich, Winterthur, Uster and Wil", "box": (8.35, 47.25, 9.15, 47.55), "states": ("CH",), "country": "Switzerland", "regions": ("Zurich", "St. Gallen", "Thurgau",)},
    "zug": {"name": "Zug, Schwyz, Einsiedeln and Glarus", "box": (8.35, 46.97, 9.15, 47.25), "states": ("CH",), "country": "Switzerland", "regions": ("Schwyz", "Zug", "Glarus", "St. Gallen",)},
    "stgallen": {"name": "St. Gallen, Appenzell, Bad Ragaz and Liechtenstein", "box": (9.15, 46.97, 9.95, 47.55), "open": (9.28, 47.22, 9.53, 47.44), "states": ("CH",), "country": "Switzerland", "regions": ("St. Gallen", "Appenzell Ausserrhoden", "Appenzell Innerrhoden", "Thurgau",)},
    "basel": {"name": "Basel, Rheinfelden and Bad Zurzach", "box": (7.45, 47.55, 8.35, 47.90), "open": (7.5, 47.5, 7.7, 47.615), "states": ("CH",), "country": "Switzerland", "regions": ("Basel-Stadt", "Aargau",)},
    "schaffhausen": {"name": "Schaffhausen, Frauenfeld and Stein am Rhein", "box": (8.35, 47.55, 9.15, 47.90), "open": (8.52, 47.6, 8.76, 47.79), "states": ("CH",), "country": "Switzerland", "regions": ("Schaffhausen", "Thurgau", "Zurich",)},
    "kreuzlingen": {"name": "Kreuzlingen and Romanshorn", "box": (9.15, 47.55, 9.95, 47.90), "open": (9.05, 47.56, 9.32, 47.72), "states": ("CH",), "country": "Switzerland", "regions": ("Thurgau",)},
    # South Dakota, on the same grid (26 Dec 2026): the Black Hills and the Badlands first. Source: south_dakota.py. The first column is narrow: Wyoming's squares end at -104.05.
    "terrypeak": {"name": "Terry Peak, Spearfish Canyon and O'Neil Pass", "box": (-104.05, 43.905, -103.80, 44.485), "states": ("SD",)},
    "deadwood": {"name": "Deadwood, Sturgis, Rapid City and Pactola Lake", "box": (-103.80, 43.905, -103.00, 44.485), "states": ("SD",)},
    "jewelcave": {"name": "Jewel Cave, Elk Mountain and the Limestone Plateau", "box": (-104.05, 43.325, -103.80, 43.905), "states": ("SD",)},
    "custersd": {"name": "Custer, Hill City, Hot Springs and Custer State Park", "box": (-103.80, 43.325, -103.00, 43.905), "states": ("SD",)},
    "bellefourche": {"name": "Belle Fourche, Newell and Orman Dam", "box": (-104.05, 44.485, -103.00, 45.065), "states": ("SD",)},
    "wallsd": {"name": "Wall, New Underwood and Railroad Buttes", "box": (-103.00, 43.905, -102.20, 44.485), "states": ("SD",)},
    "sagecreek": {"name": "Scenic, Sage Creek and the west Badlands", "box": (-103.00, 43.325, -102.20, 43.905), "states": ("SD",)},
    "interiorsd": {"name": "Interior, Kadoka and the east Badlands", "box": (-102.20, 43.325, -101.40, 43.905), "states": ("SD",)},
    # New Hampshire and Vermont, same grid (new_hampshire.py, vermont.py). Five squares hold land of both. Massachusetts has no
    # sources of its own here yet; the corners in Maine and New York get theirs (maine.py, new_york.py) when a square is fetched again.
    "whitemountains": {"name": "White Mountains: Bretton Woods, Loon, Cannon and Attitash", "box": (-71.80, 43.905, -71.00, 44.485), "states": ("NH", "VT", "ME",)},
    "winnipesaukee": {"name": "Winnipesaukee, Gunstock and Ossipee", "box": (-71.80, 43.325, -71.00, 43.905), "states": ("NH",)},
    "cardigan": {"name": "Sunapee, Cardigan, Hanover, Woodstock and Ascutney", "box": (-72.60, 43.325, -71.80, 43.905), "states": ("NH", "VT",)},
    "berlinnh": {"name": "Berlin, Jericho, Umbagog and the Nulhegan Basin", "box": (-71.80, 44.485, -71.00, 45.065), "states": ("NH", "VT", "ME",)},
    "pittsburgnh": {"name": "Pittsburg and the Connecticut Lakes", "box": (-71.80, 45.065, -71.00, 45.645), "states": ("NH", "ME",)},
    "hopkintoneverett": {"name": "Hopkinton-Everett, Bear Brook and Pawtuckaway", "box": (-71.80, 42.745, -71.00, 43.325), "states": ("NH", "MA",)},
    "monadnock": {"name": "Monadnock, Pisgah, Brattleboro and Bellows Falls", "box": (-72.60, 42.745, -71.80, 43.325), "states": ("NH", "VT",)},
    "killington": {"name": "Killington, Rutland, Okemo and the Coolidge Range", "box": (-73.40, 43.325, -72.60, 43.905), "states": ("VT", "NY",)},
    "stratton": {"name": "Stratton, Mount Snow and the southern Green Mountains", "box": (-73.40, 42.745, -72.60, 43.325), "states": ("VT", "NY",)},
    "sugarbush": {"name": "Sugarbush, Mad River Glen, Camel's Hump and Middlebury", "box": (-73.40, 43.905, -72.60, 44.485), "states": ("VT", "NY",)},
    "stowe": {"name": "Stowe, Smugglers' Notch, Mount Mansfield and Burlington", "box": (-73.40, 44.485, -72.60, 45.065), "states": ("VT", "NY",)},
    "jaypeak": {"name": "Jay Peak, Burke, Newport and Willoughby", "box": (-72.60, 44.485, -71.80, 45.065), "states": ("VT",)},
    "grotonvt": {"name": "Groton State Forest, Barre and the upper Connecticut River", "box": (-72.60, 43.905, -71.80, 44.485), "states": ("VT", "NH",)},
    # Maine and New York, same grid (maine.py, new_york.py): only the squares around Acadia, Baxter State Park and the Adirondack High Peaks so far.
    "acadia": {"name": "Acadia: Mount Desert Island, Bar Harbor and Schoodic", "box": (-68.60, 43.905, -67.80, 44.485), "open": (-68.45, 44.21, -68.13, 44.45), "states": ("ME",)},
    "isleauhaut": {"name": "Isle au Haut, Camden Hills and Penobscot Bay", "box": (-69.40, 43.905, -68.60, 44.485), "open": (-69.12, 43.98, -68.60, 44.30), "states": ("ME",)},
    "baxter": {"name": "Baxter State Park, Katahdin and the 100-Mile Wilderness", "box": (-69.40, 45.645, -68.60, 46.225), "states": ("ME",)},
    "highpeaks": {"name": "Adirondack High Peaks, Lake Placid and Keene Valley", "box": (-74.20, 43.905, -73.40, 44.485), "states": ("NY", "VT",)},
    "saranac": {"name": "Saranac Lake, Tupper Lake and Long Lake", "box": (-75.00, 43.905, -74.20, 44.485), "states": ("NY",)},
    # Minnesota, same grid (minnesota.py): the Boundary Waters and the Superior Hiking Trail from Duluth to the Canadian border.
    "cranelake": {"name": "Crane Lake, Voyageurs and the western Boundary Waters", "box": (-92.60, 47.965, -91.80, 48.545), "open": (-92.60, 48.05, -92.10, 48.40), "states": ("MN",)},
    "elymn": {"name": "Ely and the Boundary Waters: Basswood, Snowbank and Kekekabic", "box": (-91.80, 47.965, -91.00, 48.545), "open": (-91.70, 47.97, -91.10, 48.20), "states": ("MN",)},
    "gunflint": {"name": "Gunflint Trail and the Boundary Waters: Saganaga to Brule Lake", "box": (-91.00, 47.965, -90.20, 48.545), "open": (-90.95, 47.97, -90.40, 48.20), "states": ("MN",)},
    "grandportage": {"name": "Grand Portage, Border Route and the end of the Superior Hiking Trail", "box": (-90.20, 47.965, -89.40, 48.125), "open": (-90.00, 47.97, -89.55, 48.12), "states": ("MN",)},
    "towermn": {"name": "Tower, Lake Vermilion, Virginia and the Giants Ridge country", "box": (-92.60, 47.385, -91.80, 47.965), "states": ("MN",)},
    "silverbay": {"name": "Isabella, Finland and the Sawtooth Mountains", "box": (-91.80, 47.385, -91.00, 47.965), "states": ("MN",)},
    "lutsen": {"name": "Lutsen, Tofte, Grand Marais and Eagle Mountain", "box": (-91.00, 47.385, -90.20, 47.965), "open": (-90.80, 47.60, -90.25, 47.90), "states": ("MN",)},
    "duluth": {"name": "The North Shore above Duluth and the Cloquet Valley", "box": (-92.60, 46.805, -91.80, 47.385), "states": ("MN",)},
    "hovland": {"name": "Hovland, Judge Magney and Grand Portage Bay", "box": (-90.20, 47.385, -89.40, 47.965), "open": (-90.19, 47.75, -89.65, 47.965), "states": ("MN",)},
    "jaycooke": {"name": "Duluth, Superior, Jay Cooke and the start of the Superior Hiking Trail", "box": (-92.60, 46.225, -91.80, 46.805), "open": (-92.45, 46.58, -91.95, 46.805), "states": ("MN", "WI",)},
    "twoharbors": {"name": "Two Harbors, Gooseberry Falls, Split Rock and Tettegouche", "box": (-91.80, 46.805, -91.00, 47.385), "open": (-91.75, 46.98, -91.20, 47.38), "states": ("MN",)},
    "cuyuna": {"name": "Cuyuna, Crosby, Aitkin and Mille Lacs Lake north", "box": (-94.20, 46.225, -93.40, 46.805), "states": ("MN",)},
    "itasca": {"name": "Itasca State Park, Park Rapids and Bagley", "box": (-95.80, 46.805, -95.00, 47.385), "states": ("MN",)},
    "walkermn": {"name": "Walker, Paul Bunyan State Forest and Leech Lake", "box": (-95.00, 46.805, -94.20, 47.385), "states": ("MN",)},
    "huntersville": {"name": "Huntersville, Foot Hills, Pequot Lakes and Pillsbury", "box": (-95.00, 46.225, -94.20, 46.805), "states": ("MN",)},
    "nemadji": {"name": "Nemadji State Forest, Danbury and the upper St. Croix", "box": (-92.60, 45.645, -91.80, 46.225), "states": ("MN", "WI",)},
    "taylorsfalls": {"name": "Taylors Falls, Interstate Park and Wild River", "box": (-93.40, 45.065, -92.60, 45.645), "states": ("MN", "WI",)},
    "whitewatermn": {"name": "Whitewater State Park, Winona and the river bluffs", "box": (-92.60, 43.905, -91.80, 44.485), "states": ("MN", "WI",)},
    # Wisconsin, same grid (wisconsin.py): the riding country around Black River Falls and north of it.
    "hayward": {"name": "Hayward, Cable and the Chequamegon trails", "box": (-91.80, 45.645, -91.00, 46.225), "states": ("WI",)},
    "clamlake": {"name": "Clam Lake, Park Falls and Mercer", "box": (-91.00, 45.645, -90.20, 46.225), "states": ("WI",)},
    "ashlandwi": {"name": "Ashland, Mellen, Copper Falls and Washburn", "box": (-91.00, 46.225, -90.20, 46.805), "states": ("WI", "MI",)},
    "apostle": {"name": "Apostle Islands, Bayfield and Red Cliff", "box": (-91.00, 46.805, -90.20, 47.385), "open": (-90.99, 46.806, -90.45, 47.08), "states": ("WI",)},
    "devilslake": {"name": "Devil's Lake, Baraboo and Wisconsin Dells", "box": (-90.20, 43.325, -89.40, 43.905), "states": ("WI",)},
    "doorcounty": {"name": "Door County south: Sturgeon Bay, Potawatomi and Whitefish Dunes", "box": (-87.80, 44.485, -87.00, 45.065), "open": (-87.65, 44.70, -87.01, 45.06), "states": ("WI",)},
    "peninsulawi": {"name": "Door County north: Peninsula State Park, Newport and Ellison Bay", "box": (-87.80, 45.065, -87.00, 45.645), "open": (-87.40, 45.066, -87.01, 45.32), "states": ("WI", "MI",)},
    "blackriver": {"name": "Black River Falls, Millston and Levis Mound", "box": (-91.00, 43.905, -90.20, 44.485), "states": ("WI",)},
    "neillsville": {"name": "Neillsville, the Clark County Forest and Marshfield", "box": (-91.00, 44.485, -90.20, 45.065), "states": ("WI",)},
    # Michigan, same grid (michigan.py): the famous parks first.
    "picturedrocks": {"name": "Pictured Rocks, Munising and Grand Island", "box": (-87.00, 46.225, -86.20, 46.805), "open": (-86.72, 46.36, -86.32, 46.60), "states": ("MI",)},
    "grandmarais": {"name": "Grand Marais, Grand Sable Dunes and Seney", "box": (-86.20, 46.225, -85.40, 46.805), "open": (-86.20, 46.40, -85.80, 46.70), "states": ("MI",)},
    "porcupine": {"name": "Porcupine Mountains south, Black River Harbor, Bessemer and Lake Gogebic", "box": (-90.20, 46.225, -89.40, 46.805), "states": ("MI", "WI",)},
    "porcupinenorth": {"name": "Porcupine Mountains, Lake of the Clouds and Ontonagon", "box": (-90.20, 46.805, -89.40, 47.385), "open": (-89.95, 46.80, -89.42, 46.95), "states": ("MI",)},
    "isleroyalesw": {"name": "Isle Royale: Windigo, Feldtmann Lake and Siskiwit Bay", "box": (-89.40, 47.385, -88.60, 47.965), "open": (-89.30, 47.80, -88.75, 47.965), "states": ("MI",)},
    "isleroyale": {"name": "Isle Royale: Greenstone Ridge, McCargoe Cove and Todd Harbor", "box": (-89.40, 47.965, -88.60, 48.240), "open": (-89.05, 47.965, -88.60, 48.15), "states": ("MI",)},
    "rockharbor": {"name": "Isle Royale: Rock Harbor, Mount Franklin and Scoville Point", "box": (-88.60, 47.965, -87.80, 48.545), "open": (-88.60, 48.03, -88.38, 48.20), "states": ("MI",)},
    "sleepingbear": {"name": "Sleeping Bear Dunes, Empire, Glen Arbor and Traverse City", "box": (-86.20, 44.485, -85.40, 45.065), "open": (-86.18, 44.65, -85.75, 45.06), "states": ("MI",)},
    "leelanau": {"name": "North Manitou Island, Leland and the Leelanau Peninsula", "box": (-86.20, 45.065, -85.40, 45.645), "open": (-86.10, 45.065, -85.50, 45.22), "states": ("MI",)},
    "silverlake": {"name": "Silver Lake Sand Dunes, Pentwater and the Manistee National Forest", "box": (-87.00, 43.325, -86.20, 43.905), "open": (-86.60, 43.55, -86.21, 43.90), "states": ("MI",)},
    # West Virginia, same grid (west_virginia.py). Seventeen of them reach into Virginia, Kentucky, Maryland, Ohio or Pennsylvania, whose own sources
    # are used for their side (virginia.py and so on): those states' other squares are still to come.
    "snowshoe": {"name": "Snowshoe, Cass and Seneca State Forest", "box": (-80.60, 38.105, -79.80, 38.685), "states": ("WV", "VA",)},
    "canaanwv": {"name": "Canaan Valley, Dolly Sods and Seneca Rocks", "box": (-79.80, 38.685, -79.00, 39.265), "states": ("WV", "VA", "MD",)},
    "beckley": {"name": "Beckley, New River Gorge and Winterplace", "box": (-81.40, 37.525, -80.60, 38.105), "states": ("WV",)},
    "loganwv": {"name": "Logan, Man and Gilbert", "box": (-82.20, 37.525, -81.40, 38.105), "states": ("WV", "KY",)},
    "bramwell": {"name": "Bramwell, Pocahontas and Bluestone Lake", "box": (-81.40, 36.945, -80.60, 37.525), "states": ("WV", "VA",)},
    "welchwv": {"name": "Welch, War and Panther", "box": (-82.20, 36.945, -81.40, 37.525), "states": ("WV", "VA", "KY",)},
    "cabwaylingo": {"name": "Cabwaylingo, Matewan and East Lynn Lake", "box": (-83.00, 37.525, -82.20, 38.105), "states": ("WV", "KY",)},
    "kanawha": {"name": "Kanawha State Forest and Coal River", "box": (-82.20, 38.105, -81.40, 38.685), "states": ("WV", "OH",)},
    "watoga": {"name": "Watoga, Marlinton and Lewisburg", "box": (-80.60, 37.525, -79.80, 38.105), "states": ("WV", "VA",)},
    "spruceknob": {"name": "Spruce Knob and Franklin", "box": (-79.80, 38.105, -79.00, 38.685), "states": ("WV", "VA",)},
    "elkinswv": {"name": "Elkins, Buckhannon and Stonewall Jackson Lake", "box": (-80.60, 38.685, -79.80, 39.265), "states": ("WV",)},
    "gauley": {"name": "Gauley River, Summersville and Fayetteville", "box": (-81.40, 38.105, -80.60, 38.685), "states": ("WV",)},
    "coopersrock": {"name": "Coopers Rock, Cheat Canyon and Cathedral", "box": (-79.80, 39.265, -79.00, 39.845), "states": ("WV", "MD", "PA",)},
    "sleepycreek": {"name": "Sleepy Creek, Berkeley Springs and Harpers Ferry", "box": (-78.20, 39.265, -77.40, 39.845), "states": ("WV", "MD", "PA", "VA",)},
    "cacapon": {"name": "Cacapon, Romney and Paw Paw", "box": (-79.00, 39.265, -78.20, 39.845), "states": ("WV", "MD", "PA", "VA",)},
    "tygart": {"name": "Morgantown, Tygart Lake and Deckers Creek", "box": (-80.60, 39.265, -79.80, 39.845), "states": ("WV", "PA",)},
    "northbendwv": {"name": "North Bend, Hughes River and Burnsville", "box": (-81.40, 38.685, -80.60, 39.265), "states": ("WV",)},
    "lewiswetzel": {"name": "Lewis Wetzel and Mountwood Park", "box": (-81.40, 39.265, -80.60, 39.845), "states": ("WV", "OH",)},
    "beechfork": {"name": "Hanging Rock, Huntington and Beech Fork Lake", "box": (-83.00, 38.105, -82.20, 38.685), "states": ("WV", "KY", "OH",)},
    "oglebay": {"name": "Wheeling and Oglebay", "box": (-81.40, 39.845, -80.60, 40.425), "states": ("WV", "OH",)},
    # Ohio: the Wayne National Forest's riding trails, same grid (ohio.py). Hanging Rock is in "beechfork"
    "mondaycreek": {"name": "Monday Creek, Hocking Hills and Nelsonville", "box": (-83.00, 39.265, -82.20, 39.845), "states": ("OH",)},
    "jacksonoh": {"name": "Jackson, Lake Hope and the north end of Hanging Rock", "box": (-83.00, 38.685, -82.20, 39.265), "states": ("OH",)},
    "athensoh": {"name": "Athens, Burr Oak and the Monday Creek east side", "box": (-82.20, 39.265, -81.40, 39.845), "states": ("OH", "WV",)},
    # The southeast: one square for each riding place, same grid (southeast.py and a file for each state)
    "houstonvalley": {"name": "Houston Valley, Dalton and Fort Mountain", "box": (-85.40, 34.625, -84.60, 35.205), "states": ("GA", "TN",)},
    "blueridgega": {"name": "Beasley Knob, Davenport Mountain, Blue Ridge and Blairsville", "box": (-84.60, 34.625, -83.80, 35.205), "states": ("GA", "NC", "TN",)},
    "dahlonega": {"name": "Whissenhunt, Dahlonega and Dawsonville", "box": (-84.60, 34.045, -83.80, 34.625), "states": ("GA",)},
    "towncreekga": {"name": "Town Creek, Greensboro and the Oconee National Forest", "box": (-83.80, 33.465, -83.00, 34.045), "states": ("GA",)},
    "kentuck": {"name": "Kentuck, Cheaha and Anniston", "box": (-86.20, 33.465, -85.40, 34.045), "states": ("AL",)},
    "enoree": {"name": "Enoree, Whitmire and Clinton", "box": (-82.20, 34.045, -81.40, 34.625), "states": ("SC",)},
    "ocalanorth": {"name": "Ocala National Forest, north: Delancy and Salt Springs", "box": (-82.20, 29.405, -81.40, 29.985), "states": ("FL",)},
    "ocala": {"name": "Ocala National Forest: Centennial Trail, Juniper Springs and Alexander Springs", "box": (-82.20, 28.825, -81.40, 29.405), "states": ("FL",)},
    "apalachicola": {"name": "Apalachicola National Forest and Tallahassee", "box": (-84.60, 29.985, -83.80, 30.565), "states": ("FL",)},
    "bethelms": {"name": "Bethel, Wiggins and the De Soto National Forest", "box": (-89.40, 30.565, -88.60, 31.145), "states": ("MS",)},
    "chickasawhay": {"name": "Rattlesnake Bay, Little Tiger and Laurel", "box": (-89.40, 31.145, -88.60, 31.725), "states": ("MS",)},
    # The Smokies, Asheville, Brown Mountain, Windrock and Royal Blue, same grid (north_carolina.py, tennessee.py, kentucky.py)
    "maggievalley": {"name": "Maggie Valley, Bryson City and the Great Smoky Mountains", "box": (-83.80, 35.205, -83.00, 35.785), "states": ("NC", "TN",)},
    "robbinsville": {"name": "Robbinsville, Joyce Kilmer and Tellico Plains", "box": (-84.60, 35.205, -83.80, 35.785), "states": ("NC", "TN",)},
    "asheville": {"name": "Asheville, Brevard and the Pisgah Ranger District", "box": (-83.00, 35.205, -82.20, 35.785), "states": ("NC",)},
    "hotspringsnc": {"name": "Max Patch, Hot Springs and Erwin", "box": (-83.00, 35.785, -82.20, 36.365), "states": ("NC", "TN",)},
    "bannerelk": {"name": "Brown Mountain, Linville Gorge, Boone and Roan Mountain", "box": (-82.20, 35.785, -81.40, 36.365), "states": ("NC", "TN",)},
    "royalblue": {"name": "Windrock, Frozen Head, Royal Blue and Oak Ridge", "box": (-84.60, 35.785, -83.80, 36.365), "states": ("TN",)},
    "sundquist": {"name": "North Cumberland, Royal Blue, Sundquist and La Follette", "box": (-84.60, 36.365, -83.80, 36.945), "states": ("TN", "KY",)},
    # Uwharrie and Shenandoah National Park, same grid (north_carolina.py, virginia.py)
    "uwharrie": {"name": "Uwharrie National Forest, Badin Lake and Albemarle", "box": (-80.60, 35.205, -79.80, 35.785), "states": ("NC",)},
    "massanutten": {"name": "Shenandoah National Park, Massanutten and Harrisonburg", "box": (-79.00, 38.105, -78.20, 38.685), "states": ("VA",)},
    "frontroyal": {"name": "Front Royal, Shenandoah National Park North and Sky Meadows", "box": (-78.20, 38.685, -77.40, 39.265), "states": ("VA", "WV", "MD",)},
    "strasburg": {"name": "Shenandoah National Park North, Luray, Strasburg and Signal Knob", "box": (-79.00, 38.685, -78.20, 39.265), "states": ("VA", "WV",)},
    "wintergreen": {"name": "Wintergreen, Charlottesville and Humpback Rocks", "box": (-79.00, 37.525, -78.20, 38.105), "states": ("VA",)},
    "mcafeeknob": {"name": "McAfee Knob, Dragons Tooth, Roanoke and Blacksburg", "box": (-80.60, 36.945, -79.80, 37.525), "states": ("VA", "WV",)},
    "graysonva": {"name": "Grayson Highlands, Mount Rogers, Damascus and Abingdon", "box": (-82.20, 36.365, -81.40, 36.945), "states": ("VA", "NC", "TN",)},
    "crabtreefalls": {"name": "Crabtree Falls, Lexington, Natural Bridge and Douthat", "box": (-79.80, 37.525, -79.00, 38.105), "states": ("VA",)},
    # Kentucky, on the same grid (27 Dec 2026): the Daniel Boone National Forest. Sources: kentucky.py.
    "redrivergorge": {"name": "Red River Gorge, Natural Bridge and Clifty Wilderness", "box": (-83.80, 37.525, -83.00, 38.105), "states": ("KY",)},
    # The next hiking places, same grid: Delaware Water Gap (pennsylvania.py, new_jersey.py), Big South Fork and Cumberland Gap (tennessee.py, kentucky.py, virginia.py).
    "watergap": {"name": "Delaware Water Gap: Mount Tammany, Mount Minsi and Stroudsburg", "box": (-75.80, 40.425, -75.00, 41.005), "states": ("PA", "NJ",)},
    "dingmans": {"name": "Delaware Water Gap: Dingmans Falls, Milford and Stokes State Forest", "box": (-75.00, 41.005, -74.20, 41.585), "states": ("PA", "NJ", "NY",)},
    "poconos": {"name": "Bushkill, Sunfish Pond, Promised Land and the Poconos", "box": (-75.80, 41.005, -75.00, 41.585), "states": ("PA", "NJ", "NY",)},
    "bigsouthfork": {"name": "Big South Fork, Twin Arches, Honey Creek and Pickett", "box": (-85.40, 36.365, -84.60, 36.945), "states": ("TN", "KY",)},
    "cumberlandgap": {"name": "Cumberland Gap, Pinnacle Overlook and White Rocks", "box": (-83.80, 36.365, -83.00, 36.945), "states": ("KY", "TN", "VA",)},
    "crowders": {"name": "Crowders Mountain, Gastonia and Charlotte", "box": (-81.40, 35.205, -80.60, 35.785), "states": ("NC",)},
    "potomac": {"name": "Great Falls, Billy Goat Trail, the C&O Canal and Washington", "box": (-77.40, 38.685, -76.60, 39.265), "states": ("MD", "VA", "DC",)},
    # Arkansas, on the same grid (27 Dec 2026): the Ouachita around Wolf Pen Gap and Hot Springs, and the Buffalo River. Source: arkansas.py.
    "mena": {"name": "Wolf Pen Gap, Caney Creek and the Little Missouri", "box": (-94.20, 34.045, -93.40, 34.625), "states": ("AR",)},
    "hotspringsar": {"name": "Hot Springs, Lake Hamilton and Caddo Gap", "box": (-93.40, 34.045, -92.60, 34.625), "states": ("AR",)},
    "upperbuffalo": {"name": "Upper Buffalo, Boxley Valley and Huntsville", "box": (-94.20, 35.785, -93.40, 36.365), "states": ("AR",)},
    "jasperar": {"name": "Ponca, Jasper and the middle Buffalo River", "box": (-93.40, 35.785, -92.60, 36.365), "states": ("AR",)},
    "lowerbuffalo": {"name": "Lower Buffalo River, Yellville and Mountain Home", "box": (-92.60, 35.785, -91.80, 36.365), "states": ("AR",)},
    # Oklahoma, on the same grid (27 Dec 2026). Source: oklahoma.py.
    "wichitaok": {"name": "Wichita Mountains, Lawton and Fort Cobb", "box": (-99.00, 34.625, -98.20, 35.205), "states": ("OK",)},
    "brokenbow": {"name": "Mena, Broken Bow Lake and the Kiamichi Mountains", "box": (-95.00, 34.045, -94.20, 34.625), "states": ("OK", "AR",)},
    "talimena": {"name": "Talimena Drive, Winding Stair and Queen Wilhelmina", "box": (-95.00, 34.625, -94.20, 35.205), "states": ("OK", "AR",)},
    "paloduro": {"name": "Palo Duro Canyon, Canyon and Amarillo", "box": (-102.20, 34.625, -101.40, 35.205), "states": ("TX",)},
    "samhouston": {"name": "Sam Houston National Forest, Huntsville and Lake Conroe", "box": (-95.80, 30.565, -95.00, 31.145), "states": ("TX",)},
    "newwaverly": {"name": "Sam Houston OHV trails, New Waverly and Conroe", "box": (-95.80, 29.985, -95.00, 30.565), "states": ("TX",)},
    "enchantedrock": {"name": "Enchanted Rock, Fredericksburg and Johnson City", "box": (-99.00, 29.985, -98.20, 30.565), "states": ("TX",)},
    "lakeouachita": {"name": "Lake Ouachita north, Flatside and the Ouachita Trail", "box": (-93.40, 34.625, -92.60, 35.205), "states": ("AR",)},
    "littlesaharaok": {"name": "Little Sahara, Waynoka and Alva", "box": (-99.00, 36.365, -98.20, 36.945), "states": ("OK",)},
    # Riding areas in the next states, on the same grid (27 Dec 2026). Sources: arkansas.py, texas.py, oklahoma.py, missouri.py, louisiana.py.
    "brockcreek": {"name": "Brock Creek, Dover, Russellville and Mount Nebo", "box": (-93.40, 35.205, -92.60, 35.785), "states": ("AR",)},
    "millcreekar": {"name": "Mill Creek, White Rock Mountain, Ozark and Cove Lake", "box": (-94.20, 35.205, -93.40, 35.785), "states": ("AR",)},
    "lakemeredith": {"name": "Lake Meredith, Blue Creek, Rosita Flats and Fritch", "box": (-102.20, 35.205, -101.40, 35.785), "states": ("TX",)},
    "chickasawok": {"name": "Chickasaw, Sulphur, Turner Falls and Lake of the Arbuckles", "box": (-97.40, 34.045, -96.60, 34.625), "states": ("OK",)},
    # The plains (28 Dec 2026): sources nebraska.py, kansas.py and colorado.py. The Pine Ridge squares end at Wyoming's (-104.05) and at South Dakota (43.00).
    "chadron": {"name": "Chadron, the Pine Ridge and Pine Ridge National Recreation Area", "box": (-103.25, 42.42, -102.45, 43.00), "states": ("NE",)},
    "fortrobinson": {"name": "Fort Robinson, Toadstool and Soldier Creek", "box": (-104.05, 42.42, -103.25, 43.00), "states": ("NE",)},
    "cimarron": {"name": "Cimarron National Grassland, Elkhart and the Santa Fe Trail", "box": (-102.04, 37.00, -101.24, 37.58), "states": ("KS",)},
    "picketwire": {"name": "Picket Wire and Vogel Canyon, Comanche National Grassland and La Junta", "box": (-103.80, 37.52, -103.00, 38.10), "states": ("CO",)},
    "trinidadco": {"name": "Trinidad, Fishers Peak and Trinidad Lake State Parks", "box": (-104.60, 36.995, -103.80, 37.52), "states": ("CO",)},
    "picturecanyon": {"name": "Picture Canyon, Carrizo Canyon and Springfield, Comanche National Grassland", "box": (-103.10, 36.995, -102.20, 37.52), "states": ("CO",)},      # wider than the grid: the grassland's roads stay whole
    "pawneebuttes": {"name": "Pawnee Buttes and Pawnee National Grassland", "box": (-104.60, 40.425, -103.60, 40.995), "states": ("CO",)},      # the same
    "valentine": {"name": "Valentine, the Niobrara River and McKelvie National Forest", "box": (-101.28, 42.42, -100.28, 43.00), "states": ("NE",)},      # the same: the forest, and the river to Smith Falls
    "halsey": {"name": "Halsey, Thedford and the Bessey Ranger District", "box": (-100.75, 41.55, -99.95, 42.13), "states": ("NE",)},
    "tallgrass": {"name": "Tallgrass Prairie National Preserve, Cottonwood Falls and the Flint Hills", "box": (-96.95, 38.10, -96.15, 38.68), "states": ("KS",)},
    "chadwick": {"name": "Chadwick, Hercules Glades and Table Rock Lake", "box": (-93.40, 36.365, -92.60, 36.945), "states": ("MO", "AR",)},
    "suttonbluff": {"name": "Sutton Bluff west, Eminence, Echo Bluff and the Current River", "box": (-91.80, 36.945, -91.00, 37.585), "states": ("MO",)},      # north edge off the grid: the riding trails and Taum Sauk stay whole
    "taumsauk": {"name": "Sutton Bluff, Johnson’s Shut-Ins, Taum Sauk and Lesterville", "box": (-91.00, 36.945, -90.20, 37.585), "states": ("MO",)},
    "alexandriala": {"name": "Kisatchie: Claiborne trails, Forest Hill, Chicot and Ville Platte", "box": (-92.60, 30.565, -91.80, 31.145), "states": ("LA",)},
    "fortpolk": {"name": "Kisatchie: Enduro and Fullerton Lake, Leesville", "box": (-93.40, 30.565, -92.60, 31.145), "states": ("LA",)},
    "kisatchie": {"name": "Kisatchie: Sandstone, Kisatchie Hills and Longleaf", "box": (-93.40, 31.145, -92.60, 31.725), "states": ("LA",)},
    # Texas and New Mexico, on the same grid: no OpenStreetMap file here holds both states, so these two ask Overpass, like lascruces.
    "guadalupe": {"name": "Guadalupe Mountains, McKittrick Canyon and Dog Canyon", "box": (-105.40, 31.725, -104.60, 32.305), "states": ("TX", "NM")},
    "caverns": {"name": "Carlsbad Caverns and White’s City", "box": (-104.60, 31.725, -103.80, 32.305), "states": ("NM", "TX")},
    # Texas, on the same grid (27 Dec 2026): Big Bend. Source: texas.py. South of the Rio Grande is Mexico, with nothing of ours on it.
    "chisos": {"name": "Big Bend: the Chisos, Santa Elena and Terlingua", "box": (-103.80, 28.825, -103.00, 29.405), "states": ("TX",)},
    "boquillas": {"name": "Big Bend: Boquillas and Rio Grande Village", "box": (-103.00, 28.825, -102.20, 29.405), "states": ("TX",)},
    "persimmongap": {"name": "Big Bend north: Persimmon Gap and the Rosillos Mountains", "box": (-103.80, 29.405, -103.00, 29.985), "states": ("TX",)},
    "bigbendranch": {"name": "Big Bend Ranch, Presidio and Sauceda", "box": (-104.60, 29.405, -103.80, 29.985), "states": ("TX",)},
    "riverroadtx": {"name": "Big Bend Ranch south and the River Road", "box": (-104.60, 28.825, -103.80, 29.405), "states": ("TX",)},
    # Ontario, Canada, on the same grid (27 Dec 2026). Every source is in ontario.py.
    "algonquin": {"name": "Algonquin Park: Highway 60, Canoe Lake and Opeongo", "box": (-79.00, 45.065, -78.20, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "barroncanyon": {"name": "Barron Canyon, Achray and Petawawa", "box": (-78.20, 45.645, -77.40, 46.225), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "algonquinnorth": {"name": "Algonquin Park north: Brent, Cedar Lake and Mattawa", "box": (-79.00, 45.645, -78.20, 46.225), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "tobermory": {"name": "Tobermory, Bruce Peninsula National Park and Fathom Five", "box": (-82.20, 45.065, -81.40, 45.645), "open": (-81.75, 45.14, -81.42, 45.30), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "lionshead": {"name": "Lion's Head, Wiarton, Sauble Beach and Owen Sound", "box": (-81.40, 44.485, -80.60, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "muskoka": {"name": "Muskoka: Gravenhurst, Bracebridge and Torrance Barrens", "box": (-79.80, 44.485, -79.00, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "huntsvilleon": {"name": "Huntsville, Arrowhead, Burk's Falls and Seguin", "box": (-79.80, 45.065, -79.00, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "haliburton": {"name": "Haliburton, Minden and Kawartha Highlands", "box": (-79.00, 44.485, -78.20, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "killarney": {"name": "Killarney Park, the French River and Georgian Bay", "box": (-81.40, 45.645, -80.60, 46.225), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "killarneywest": {"name": "Killarney west, La Cloche and Manitoulin Island", "box": (-82.20, 45.645, -81.40, 46.225), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "ganaraska": {"name": "Ganaraska Forest, Peterborough and Port Hope", "box": (-79.00, 43.905, -78.20, 44.485), "open": (-78.75, 44.00, -78.35, 44.25), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "northumberland": {"name": "Northumberland County Forest, Presqu'ile and Trent Hills", "box": (-78.20, 43.905, -77.40, 44.485), "open": (-78.15, 44.00, -77.65, 44.25), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "calabogie": {"name": "Calabogie, Renfrew and the Madawaska Highlands", "box": (-77.40, 45.065, -76.60, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "perthon": {"name": "Perth, Lanark, Smiths Falls and Frontenac Park", "box": (-76.60, 44.485, -75.80, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "kingston": {"name": "Kingston, Gananoque and the Thousand Islands", "box": (-76.60, 43.905, -75.80, 44.485), "open": (-76.58, 44.16, -76.05, 44.48), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "niagara": {"name": "Niagara Escarpment, Short Hills and Niagara Falls", "box": (-79.80, 42.745, -79.00, 43.325), "open": (-79.60, 43.00, -79.05, 43.28), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "elliotlake": {"name": "Elliot Lake, Mississagi and Blind River", "box": (-83.00, 46.225, -82.20, 46.805), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    # The second release. grandportage (Minnesota) ends at 48.125 because of kakabeka, isleroyale (Michigan) at 48.240 because of sleepinggiant.
    "agawa": {"name": "Lake Superior Park south: Agawa Bay and Pancake Bay", "box": (-85.40, 46.805, -84.60, 47.385), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "wawa": {"name": "Lake Superior Park north: Orphan Lake, Old Woman Bay and Michipicoten", "box": (-85.40, 47.385, -84.60, 47.965), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "saultstemarie": {"name": "Sault Ste. Marie, St. Joseph Island and Bruce Mines", "box": (-84.60, 46.225, -83.80, 46.805), "open": (-84.45, 46.380, -83.95, 46.750), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "searchmont": {"name": "Searchmont, Batchawana Bay and Ranger Lake", "box": (-84.60, 46.805, -83.80, 47.385), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "sleepinggiant": {"name": "Thunder Bay and the Sleeping Giant", "box": (-89.40, 48.240, -88.60, 48.545), "open": (-89.32, 48.280, -88.68, 48.540), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "kakabeka": {"name": "Kakabeka Falls and Thunder Bay west", "box": (-90.20, 48.125, -89.40, 48.545), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "ouimet": {"name": "Ouimet Canyon, Dorion and Red Rock", "box": (-89.40, 48.545, -88.60, 49.125), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "sudbury": {"name": "Greater Sudbury, Lake Laurentian and Windy Lake", "box": (-81.40, 46.225, -80.60, 46.805), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "restoule": {"name": "Restoule, Lake Nipissing and North Bay", "box": (-79.80, 45.645, -79.00, 46.225), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "bonecho": {"name": "Bon Echo, Mazinaw Lake and Kaladar", "box": (-77.40, 44.485, -76.60, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "parrysound": {"name": "Parry Sound, Killbear and the 30,000 Islands", "box": (-80.60, 45.065, -79.80, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "kincardine": {"name": "Kincardine, Port Elgin and the Bruce County shore", "box": (-82.20, 43.905, -81.40, 44.485), "open": (-81.80, 44.000, -81.40, 44.480), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "walkerton": {"name": "Walkerton, Hanover and inland Bruce County", "box": (-81.40, 43.905, -80.60, 44.485), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    # The third release
    "wawanorth": {"name": "Wawa, Obatanga and White River", "box": (-85.40, 47.965, -84.60, 48.545), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "marathon": {"name": "Pukaskwa’s Hattie Cove, Marathon and Neys", "box": (-87.00, 48.545, -86.20, 49.125), "open": (-86.80, 48.560, -86.22, 48.850), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "pukaskwa": {"name": "Pukaskwa National Park: the Coastal Trail", "box": (-86.20, 47.965, -85.40, 48.545), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "temagami": {"name": "Temagami, Lady Evelyn and Maple Mountain", "box": (-80.60, 46.805, -79.80, 47.385), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "temagamieast": {"name": "Temagami town and the White Bear Forest", "box": (-79.80, 46.805, -79.00, 47.385), "open": (-79.80, 46.900, -79.40, 47.250), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "toronto": {"name": "Toronto, Rouge National Urban Park and Mississauga", "box": (-79.80, 43.325, -79.00, 43.905), "open": (-79.30, 43.760, -79.05, 43.900), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "york": {"name": "York Regional Forest, Barrie and Lake Simcoe", "box": (-79.80, 43.905, -79.00, 44.485), "open": (-79.50, 43.950, -79.15, 44.250), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "collingwood": {"name": "Collingwood, Wasaga Beach, Awenda and the Simcoe County forests", "box": (-80.60, 44.485, -79.80, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "hamilton": {"name": "Hamilton, Dundas Valley, Halton’s escarpment and Elora Gorge", "box": (-80.60, 43.325, -79.80, 43.905), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "ottawa": {"name": "Ottawa, the Greenbelt and Larose Forest", "box": (-75.80, 45.065, -75.00, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "monocliffs": {"name": "Mono Cliffs, Dufferin County Forest and the Hockley Valley", "box": (-80.60, 43.905, -79.80, 44.485), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "sandbanks": {"name": "Sandbanks, Prince Edward County and Napanee", "box": (-77.40, 43.800, -76.60, 44.485), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "ottawawest": {"name": "Ottawa west, Almonte, Carp and Arnprior", "box": (-76.60, 45.065, -75.80, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "longpoint": {"name": "Long Point, Norfolk County’s forests, Turkey Point and Brantford", "box": (-80.60, 42.500, -79.80, 43.325), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "pinery": {"name": "Pinery, Grand Bend and the Lake Huron shore", "box": (-82.20, 42.745, -81.40, 43.325), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "rossport": {"name": "Rossport, Schreiber, Terrace Bay and the Casque Isles Trail", "box": (-87.80, 48.545, -87.00, 49.125), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "quetico": {"name": "Quetico’s Dawson Trail, French Lake and Atikokan", "box": (-91.80, 48.545, -91.00, 49.125), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "bancroftsouth": {"name": "Petroglyphs, Silent Lake and Coe Hill", "box": (-78.20, 44.485, -77.40, 45.065), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    "bancroft": {"name": "Bancroft, Barry’s Bay and Algonquin’s south end", "box": (-78.20, 45.065, -77.40, 45.645), "states": ("ON",), "country": "Canada", "regions": ("Ontario",)},
    # South Cumberland, Chattanooga's west side, northern Pennsylvania and western New York, same grid (1 Jan 2027)
    "southcumberland": {"name": "South Cumberland: Fiery Gizzard, Savage Gulf and Monteagle", "box": (-86.20, 35.205, -85.40, 35.785), "states": ("TN",)},
    "cloudland": {"name": "Cloudland Canyon, Prentice Cooper and South Pittsburg", "box": (-86.20, 34.625, -85.40, 35.205), "states": ("GA", "TN", "AL",)},
    "kinzua": {"name": "Allegany State Park, Willow Creek, Kinzua Bridge and Bradford", "box": (-79.00, 41.585, -78.20, 42.165), "states": ("PA", "NY",)},
    "warrenpa": {"name": "Allegheny National Forest: Hearts Content, Rocky Gap, Tidioute and Warren", "box": (-79.80, 41.585, -79.00, 42.165), "states": ("PA", "NY",)},
    "marienville": {"name": "Marienville, Cook Forest and Tionesta", "box": (-79.80, 41.005, -79.00, 41.585), "states": ("PA",)},
    "ridgway": {"name": "Timberline, Ridgway, Saint Marys and Benezette", "box": (-79.00, 41.005, -78.20, 41.585), "states": ("PA",)},
    "ellicottville": {"name": "Ellicottville, Holiday Valley, Springville and Gowanda", "box": (-79.00, 42.165, -78.20, 42.745), "states": ("NY",)},
    "pinecreek": {"name": "Pine Creek Gorge, Leonard Harrison and Cherry Springs", "box": (-78.20, 41.585, -77.40, 42.165), "states": ("PA", "NY",)},
    "slaterun": {"name": "Slate Run, the Black Forest Trail, Hyner View and Renovo", "box": (-78.20, 41.005, -77.40, 41.585), "states": ("PA",)},
    "rickettsglen": {"name": "Ricketts Glen, Worlds End and Wilkes-Barre", "box": (-76.60, 41.005, -75.80, 41.585), "states": ("PA",)},
    # Well-known places of the Ohio valley and the south (2 Jan 2027). Five of these are not on the grid, so that one square holds the whole place:
    # a later neighbor has to fit its edge. Indiana Dunes stops at the Michigan line.
    "landbetweenlakes": {"name": "Land Between the Lakes: Turkey Bay, Golden Pond and Dover", "box": (-88.60, 36.365, -87.80, 36.945), "states": ("KY", "TN")},
    "mammothcave": {"name": "Mammoth Cave National Park, Nolin Lake and Cave City", "box": (-86.60, 36.945, -85.80, 37.525), "states": ("KY",)},
    "shawnee": {"name": "Shawnee National Forest: Garden of the Gods, Rim Rock and Bell Smith Springs", "box": (-88.95, 37.25, -88.15, 37.83), "states": ("IL", "KY")},
    "cuyahoga": {"name": "Cuyahoga Valley National Park, Cleveland and Akron", "box": (-82.20, 41.005, -81.40, 41.585), "states": ("OH",)},
    "indianadunes": {"name": "Indiana Dunes National Park, Valparaiso and Michigan City", "box": (-87.42, 41.38, -86.62, 41.76), "states": ("IN",)},
    "littleriver": {"name": "Little River Canyon, DeSoto State Park and Fort Payne", "box": (-86.20, 34.045, -85.40, 34.625), "states": ("AL", "GA")},
    "tallulah": {"name": "Tallulah Gorge, Clayton and the Chattooga River", "box": (-83.80, 34.625, -83.00, 35.205), "states": ("GA", "SC", "NC")},
    "everglades": {"name": "Everglades National Park: Flamingo, Royal Palm and Long Pine Key", "box": (-81.20, 25.11, -80.40, 25.74), "states": ("FL",)},
    "bigcypress": {"name": "Big Cypress, the Loop Road and Everglades City", "box": (-81.45, 25.74, -80.65, 26.32), "states": ("FL",)},
    # Six well-known places (2 Jan 2027). North Dakota on the grid (north_dakota.py): two squares hold both units of the park and the trail between them.
    # The New York squares and Cape Cod are not on the grid: it cuts through the Devil's Path and Slide Mountain. The next one starts at their edges.
    "medora": {"name": "Medora, Theodore Roosevelt South Unit and the Maah Daah Hey Trail", "box": (-103.80, 46.805, -103.00, 47.385), "states": ("ND",)},
    "thronorth": {"name": "Theodore Roosevelt North Unit, Grassy Butte and the Long X", "box": (-103.80, 47.385, -103.00, 47.965), "states": ("ND",)},
    "catskills": {"name": "The Catskills: Kaaterskill Falls, the Devil's Path and Slide Mountain", "box": (-74.75, 41.875, -73.95, 42.355), "states": ("NY",)},
    "bearmountain": {"name": "Harriman, Bear Mountain and the Hudson Highlands", "box": (-74.20, 41.005, -73.74, 41.585), "states": ("NY", "NJ",)},
    "shawangunks": {"name": "The Shawangunks: Minnewaska, Mohonk and New Paltz", "box": (-74.75, 41.585, -73.95, 41.875), "states": ("NY",)},
    "capecod": {"name": "Cape Cod National Seashore and the outer Cape", "box": (-70.35, 41.54, -69.90, 42.10), "states": ("MA",)},
}
# Boise, Meridian, Nampa, Caldwell, Eagle, Kuna and Star: inside this box town streets are left to the base map
# (a quarter of a million of them would swamp a phone). Tracks, main roads and back roads are still drawn.
METRO = (-116.80, 43.42, -116.05, 43.78)
AREA = os.environ.get("AREA", "granite")
if AREA not in AREAS:
    raise SystemExit(f"unknown area {AREA!r}: one of {', '.join(AREAS)}")
BOX = AREAS[AREA]["box"]
STATES = AREAS[AREA].get("states", ("OR",))
IDAHO, OREGON = "ID" in STATES, "OR" in STATES
NEVADA = "NV" in STATES           # its sources are in nevada.py
MONTANA = "MT" in STATES
UTAH, WYOMING = "UT" in STATES, "WY" in STATES      # utah.py, wyoming.py, and blm_public.py for both
CALIFORNIA = "CA" in STATES       # california.py, and blm_public.py
COLORADO = "CO" in STATES        # colorado.py, and blm_public.py
ARIZONA, NEW_MEXICO = "AZ" in STATES, "NM" in STATES      # arizona.py, new_mexico.py, and blm_public.py for both
SOUTH_DAKOTA = "SD" in STATES     # south_dakota.py
NEW_HAMPSHIRE = "NH" in STATES    # new_hampshire.py
VERMONT = "VT" in STATES          # vermont.py
ARKANSAS = "AR" in STATES         # arkansas.py, through EAST below
PASDA = ("watergap", "dingmans", "poconos", "coopersrock", "sleepycreek", "cacapon", "tygart")      # live with Pennsylvania's own sets before their terms were read: pennsylvania_open.py says why no square is added here
EAST = [m for code, m in (("WV", "west_virginia"), ("VA", "virginia"), ("KY", "kentucky"), ("MD", "maryland"), ("OH", "ohio"), ("PA", "pennsylvania" if AREA in PASDA else "pennsylvania_open"), ("NJ", "new_jersey"), ("TN", "tennessee"),
                          ("NC", "north_carolina"), ("AR", "arkansas"), ("OK", "oklahoma"), ("TX", "texas"), ("MO", "missouri"), ("LA", "louisiana"), ("ME", "maine"), ("NY", "new_york"), ("MN", "minnesota"), ("WI", "wisconsin"), ("MI", "michigan"), ("GA", "georgia"), ("AL", "alabama"), ("SC", "south_carolina"), ("FL", "florida"), ("MS", "mississippi"), ("NE", "nebraska"), ("KS", "kansas"), ("IL", "illinois"), ("IN", "indiana"), ("ND", "north_dakota"), ("MA", "massachusetts")) if code in STATES]


# The land border of Arizona with Mexico, west to east (OpenStreetMap, within 10 ft): the state file reaches a little past it, into Sonoyta and Sasabe.
MEXICO = ((-114.76103, 32.47871), (-114.69108, 32.45763), (-114.57942, 32.42388), (-114.50377, 32.40094), (-114.34987, 32.35411), (-114.27745, 32.33199), (-114.18689, 32.30425), (-114.12970, 32.28669), (-114.04463, 32.26052), (-113.91432, 32.22027), (-113.79633, 32.18369), (-113.70675, 32.15582), (-113.58616, 32.11818), (-113.51357, 32.09546), (-113.43695, 32.07141), (-113.38031, 32.05359), (-113.25741, 32.01483), (-113.15534, 31.98251), (-113.07358, 31.95782), (-113.01605, 31.94040), (-112.93791, 31.91670), (-112.84326, 31.88790), (-112.74206, 31.85697), (-112.68162, 31.83845), (-112.61036, 31.81656), (-112.49766, 31.78183), (-112.37401, 31.74359), (-112.26814, 31.71073), (-112.16354, 31.67816), (-112.07595, 31.65079), (-112.03573, 31.63817), (-111.95122, 31.61159), (-111.81638, 31.56907), (-111.76180, 31.55182), (-111.66132, 31.52000), (-111.50627, 31.47073), (-111.39453, 31.43507), (-111.36643, 31.42632), (-111.33376, 31.41562), (-111.22630, 31.38114), (-111.16086, 31.36009), (-111.13430, 31.35153), (-111.07499, 31.33236))


# New Mexico's border on the 31.78th parallel, from the boot heel to El Paso (measured on OpenStreetMap at three places, within 20 ft): Palomas lies south of Columbus.
MEXICO_NM = ((-108.20850, 31.78370), (-107.80000, 31.78368), (-107.40000, 31.78362), (-107.00000, 31.78374), (-106.53000, 31.78374))


def in_mexico(points):
    """Is all of this south of the border? None of our sources describe the ground there."""
    borders = [line for state, line in (("AZ", MEXICO), ("NM", MEXICO_NM)) if state in STATES]
    def south(x, y):
        return any(a[0] <= x <= b[0] and y < a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]) for line in borders for a, b in zip(line, line[1:]))
    return bool(points) and all(south(x, y) for x, y in points)


def east(what):
    """The functions of that name (land, trails, lots ...) in the tools of the eastern states (and Arkansas) this area lies in. Not every state has every one."""
    import importlib
    return [getattr(m, what) for m in map(importlib.import_module, EAST) if hasattr(m, what)]


NO_HOMES = bool({"CO", "AR", "OK", "TX", "MO", "LA", "NE", "KS", "IL", "IN", "ND"} & set(STATES)) or AREA in (
    "landbetweenlakes", "mammothcave", "cuyahoga", "littleriver", "tallulah", "bigcypress", "everglades")        # names that lead to somebody's home are left out (colorado.public_name)
GRIDDED = "states" in AREAS[AREA]        # every area but the first three: town streets and sidewalks are left to the base map there
SWITZERLAND = "CH" in STATES      # every source is in switzerland.py; none of the fetch_* tools are run there
ONTARIO = "ON" in STATES          # every source is in ontario.py, with fetch_osm_extra.py for fuel, clinics and gates
WASHINGTON = "WA" in STATES       # its sources are in washington.py
MISSOULA = (-114.12, 46.80, -113.92, 46.93)          # town streets are left to the base map here too
TOWNS = (METRO, MISSOULA, (-117.05, 47.64, -116.72, 47.80), (-117.05, 46.37, -116.95, 46.44),       # Coeur d'Alene and Post Falls; Lewiston
         (-112.10, 43.43, -111.93, 43.56), (-112.52, 42.82, -112.38, 42.95),                        # Idaho Falls; Pocatello
         (-114.53, 42.52, -114.41, 42.61), (-111.83, 43.79, -111.75, 43.85),                        # Twin Falls; Rexburg
         (-122.45, 47.12, -122.08, 48.11), (-122.72, 47.50, -122.59, 47.68), (-122.97, 46.96, -122.74, 47.09),   # Seattle, Tacoma and Everett; Bremerton; Olympia
         (-117.53, 47.58, -117.10, 47.78), (-122.78, 45.57, -122.45, 45.74), (-119.37, 46.15, -119.02, 46.35),   # Spokane; Vancouver; Richland, Pasco and Kennewick
         (-120.62, 46.54, -120.42, 46.64), (-120.38, 47.37, -120.25, 47.49), (-122.54, 48.70, -122.41, 48.80),   # Yakima; Wenatchee; Bellingham
         (-122.37, 48.39, -122.28, 48.49), (-123.02, 46.09, -122.87, 46.18), (-118.42, 46.03, -118.28, 46.09))   # Mount Vernon; Longview; Walla Walla
TOWNS += ((-112.12, 41.05, -111.92, 41.33), (-112.10, 40.82, -111.86, 41.05), (-112.10, 40.48, -111.80, 40.82),   # Ogden; Layton to Bountiful; Salt Lake City
          (-111.92, 40.25, -111.68, 40.45), (-111.75, 40.08, -111.63, 40.25), (-111.90, 41.68, -111.79, 41.81),   # Lehi and Orem; Provo and Spanish Fork; Logan
          (-113.68, 37.03, -113.44, 37.18), (-113.12, 37.63, -113.02, 37.74), (-114.38, 48.15, -114.25, 48.26), (-112.10, 46.55, -111.93, 46.65), (-111.40, 47.46, -111.20, 47.55), (-111.12, 45.64, -110.98, 45.74),   # Kalispell; Helena; Great Falls; Bozeman
          (-121.38, 44.00, -121.23, 44.12), (-121.23, 44.24, -121.13, 44.31),   # Bend; Redmond
          (-123.15, 45.28, -122.35, 45.66), (-123.10, 44.86, -122.94, 45.02), (-123.22, 43.99, -122.88, 44.13), (-123.32, 44.53, -123.22, 44.60), (-123.15, 44.59, -123.03, 44.67),   # Portland; Salem; Eugene; Corvallis; Albany
          (-122.98, 42.28, -122.80, 42.42), (-122.74, 42.17, -122.66, 42.22), (-123.38, 42.40, -123.27, 42.47), (-123.42, 43.18, -123.31, 43.28), (-121.84, 42.17, -121.70, 42.27), (-124.26, 43.34, -124.16, 43.43),   # Medford; Ashland; Grants Pass; Roseburg; Klamath Falls; Coos Bay
          (-112.33, 40.50, -112.26, 40.56), (-112.05, 41.48, -111.99, 41.54), (-109.57, 40.43, -109.49, 40.48),   # Tooele; Brigham City; Vernal
          (-104.88, 41.09, -104.73, 41.20), (-106.42, 42.80, -106.22, 42.88), (-105.63, 41.28, -105.54, 41.35),   # Cheyenne; Casper; Laramie
          (-105.56, 44.25, -105.45, 44.32), (-109.28, 41.56, -109.17, 41.63), (-107.00, 44.76, -106.92, 44.83),   # Gillette; Rock Springs; Sheridan
          (-119.92, 39.43, -119.66, 39.62), (-119.80, 39.12, -119.71, 39.20), (-121.42, 38.66, -121.20, 38.84),   # Reno and Sparks; Carson City; Roseville and Rocklin
          (-121.42, 38.54, -121.04, 38.685), (-121.42, 38.36, -121.30, 38.46), (-121.32, 38.10, -121.24, 38.17),   # Rancho Cordova and Folsom; Elk Grove; Lodi
          (-122.44, 40.51, -122.29, 40.65), (-124.21, 40.73, -124.10, 40.81), (-121.90, 39.68, -121.76, 39.79), (-119.20, 35.25, -118.86, 35.46),   # Redding; Eureka; Chico; Bakersfield
          (-107.91, 37.22, -107.84, 37.32),   # Durango
          (-105.20, 39.54, -104.60, 39.98), (-105.11, 39.48, -104.60, 39.54), (-104.93, 39.33, -104.79, 39.48), (-105.24, 39.72, -105.20, 39.80), (-105.285, 39.98, -104.60, 40.13), (-105.13, 40.13, -104.60, 40.66),      # Denver's west side, Highlands Ranch, Castle Rock, Golden; Boulder; Longmont to Fort Collins
          (-104.88, 38.73, -104.60, 39.02), (-104.85, 38.20, -104.60, 38.36),      # Colorado Springs; Pueblo
          (-108.66, 39.045, -108.42, 39.12), (-108.75, 39.14, -108.71, 39.17),      # Grand Junction; Fruita
          (-93.10, 34.43, -93.00, 34.525), (-94.26, 35.99, -94.06, 36.40))      # Hot Springs; Fayetteville to Rogers, Arkansas
TOWNS += ((-95.80, 29.985, -95.25, 30.335), (-95.25, 29.985, -95.00, 30.30), (-95.60, 30.67, -95.51, 30.76))      # Texas: the north side of Houston to Conroe; Huntsville

TOWNS += ((-82.05, 41.40, -81.40, 41.585), (-82.00, 41.27, -81.68, 41.40), (-81.60, 41.005, -81.44, 41.115), (-81.49, 41.115, -81.40, 41.20),      # Ohio: Cleveland; its southwest side; Akron; Cuyahoga Falls and Stow
          (-87.42, 41.53, -87.285, 41.61), (-87.42, 41.42, -87.24, 41.53), (-87.24, 41.54, -87.14, 41.585), (-87.10, 41.44, -87.02, 41.50), (-86.93, 41.685, -86.85, 41.73))      # Indiana: Gary; Merrillville and Hobart; Portage; Valparaiso; Michigan City
TOWNS += ((-80.50, 25.425, -80.40, 25.74),)      # Florida: Homestead, Florida City and the edge of Miami
TOWNS += ((-92.35, 46.70, -91.98, 46.87), (-92.58, 47.49, -92.48, 47.55))      # Duluth; Virginia, Minnesota
TOWNS += ((-112.46, 33.12, -111.47, 33.89), (-112.61, 33.39, -112.19, 33.6), (-112.07, 33.03, -111.94, 33.09),
          (-111.79, 32.84, -111.67, 32.96), (-111.18, 32.06, -110.72, 32.55), (-111.04, 31.78, -110.93, 31.94),
          (-110.38, 31.42, -110.21, 31.58), (-114.69, 32.62, -114.38, 32.75), (-114.39, 34.44, -114.25, 34.59),
          (-114.65, 34.96, -114.5, 35.19), (-114.07, 35.18, -113.94, 35.28), (-112.53, 34.51, -112.27, 34.67),
          (-111.73, 35.12, -111.49, 35.29))   # Arizona: Phoenix, Mesa and Scottsdale; Goodyear and Avondale; Maricopa; Casa Grande; Tucson; Green Valley; Sierra Vista; Yuma; Lake Havasu City; Bullhead City; Kingman; Prescott and Prescott Valley; Flagstaff
TOWNS += ((-106.762, 34.947, -106.425, 35.359), (-106.667, 31.552, -106.52, 32.057), (-106.52, 31.552, -106.46, 31.85), (-106.46, 31.552, -106.167, 32.057), (-106.84, 32.24, -106.673, 32.408),
          (-106.123, 35.575, -105.893, 35.736), (-106.733, 34.738, -106.607, 34.875), (-108.288, 36.687, -108.064, 36.798),
          (-103.213, 32.682, -103.093, 32.784), (-104.577, 33.332, -104.496, 33.452), (-106.108, 35.963, -105.92, 36.056),
          (-104.268, 32.356, -104.199, 32.465), (-106.011, 32.85, -105.918, 32.948), (-108.853, 35.495, -108.655, 35.548),
          (-108.294, 32.739, -108.229, 32.842))   # New Mexico: Albuquerque; El Paso; Las Cruces; Santa Fe; Los Lunas; Farmington; Hobbs; Roswell; Espanola; Carlsbad; Alamogordo; Gallup; Silver City
TOWNS += ((-118.20, 34.045, -117.40, 34.20), (-117.40, 34.045, -117.12, 34.22), (-117.12, 34.045, -117.00, 34.08), (-117.47, 34.36, -117.18, 34.58),   # Los Angeles to Rancho Cucamonga; San Bernardino; Yucaipa; Victorville and Hesperia
          (-118.28, 34.53, -118.00, 34.74), (-117.40, 33.72, -117.10, 34.045), (-117.10, 33.70, -116.90, 33.78), (-117.30, 33.465, -117.05, 33.68),   # Palmdale and Lancaster; Riverside and Moreno Valley; Hemet; Temecula and Murrieta
          (-117.71, 35.59, -117.63, 35.66), (-117.08, 34.86, -116.96, 34.92))   # California: Ridgecrest; Barstow
TOWNS += ((-115.60, 32.66, -115.47, 32.86), (-120.48, 34.86, -120.38, 35.00), (-120.66, 35.09, -120.55, 35.15),   # El Centro and Calexico; Santa Maria; Arroyo Grande
          (-119.33, 34.13, -119.00, 34.32), (-119.90, 34.39, -119.62, 34.48), (-121.70, 36.62, -121.58, 36.74), (-121.96, 36.56, -121.80, 36.65),   # Ventura and Oxnard; Santa Barbara; Salinas; Monterey
          (-121.43, 36.82, -121.37, 36.88), (-121.82, 36.88, -121.72, 36.95), (-122.20, 37.525, -121.93, 37.74), (-122.10, 37.86, -121.94, 38.04),   # Hollister; Watsonville; Hayward and Fremont; Concord
          (-121.94, 37.92, -121.66, 38.03), (-121.99, 37.64, -121.70, 37.80), (-121.50, 37.69, -121.40, 37.79), (-122.52, 37.70, -122.35, 37.81),   # Pittsburg and Antioch; Livermore and Dublin; Tracy; San Francisco
          (-122.50, 37.525, -122.20, 37.70), (-122.56, 37.93, -122.48, 38.12), (-122.40, 37.74, -122.20, 38.03), (-122.28, 38.03, -122.18, 38.15),   # Daly City to San Mateo; San Rafael and Novato; Oakland to Richmond; Vallejo
          (-116.56, 33.77, -116.42, 33.87), (-116.42, 33.68, -116.17, 33.82), (-117.40, 32.99, -117.20, 33.25), (-117.20, 33.08, -117.04, 33.18),   # Palm Springs; Palm Desert to Indio; Oceanside to Encinitas; Escondido
          (-117.28, 32.70, -117.00, 33.05),   # San Diego and Poway
          (-120.675, 35.24, -120.62, 35.30), (-120.70, 35.455, -120.64, 35.51), (-120.71, 35.59, -120.64, 35.66))   # San Luis Obispo; Atascadero; Paso Robles
TOWNS += ((-118.67, 34.155, -118.33, 34.32), (-118.50, 33.80, -118.20, 34.09), (-118.30, 33.70, -118.20, 33.80), (-118.82, 34.255, -118.68, 34.30),   # San Fernando Valley; Los Angeles, Torrance and Compton; San Pedro and Long Beach; Simi Valley
          (-122.03, 37.24, -121.80, 37.47), (-122.20, 37.36, -122.03, 37.47), (-122.07, 36.955, -121.95, 37.00), (-121.60, 36.98, -121.54, 37.04),   # San Jose; Palo Alto to Sunnyvale; Santa Cruz; Gilroy
          (-122.77, 38.39, -122.67, 38.49), (-122.67, 38.21, -122.60, 38.26), (-122.32, 38.26, -122.25, 38.34))   # California: Santa Rosa; Petaluma; Napa
TOWNS += ((-117.14, 32.53, -116.94, 32.70), (-117.00, 32.75, -116.90, 32.86), (-118.20, 33.72, -117.74, 34.045), (-117.96, 33.62, -117.66, 33.72),   # Chula Vista; El Cajon; Long Beach to Anaheim; Huntington Beach to Irvine
          (-117.74, 33.95, -117.40, 34.045), (-117.62, 33.83, -117.40, 33.95), (-121.02, 37.45, -120.80, 37.525), (-120.87, 37.04, -120.82, 37.08),   # Chino and Ontario; Corona and Riverside; Turlock; Los Banos
          (-122.09, 38.21, -121.93, 38.29), (-122.01, 38.33, -121.93, 38.39), (-121.79, 38.53, -121.68, 38.57), (-121.80, 38.65, -121.73, 38.685), (-121.57, 38.40, -121.40, 38.685))   # Fairfield; Vacaville; Davis; Woodland; Sacramento
TOWNS += ((-118.65, 34.36, -118.40, 34.48), (-118.95, 34.385, -118.88, 34.42), (-118.93, 34.26, -118.84, 34.30), (-118.97, 34.165, -118.74, 34.25),   # Santa Clarita; Fillmore; Moorpark; Thousand Oaks
          (-118.87, 34.13, -118.73, 34.165), (-118.50, 34.045, -118.20, 34.098), (-118.33, 34.16, -118.20, 34.215), (-118.27, 34.098, -118.20, 34.16),   # Westlake and Agoura Hills; Hollywood and central Los Angeles; Burbank and Glendale; Eagle Rock
          (-118.32, 33.715, -118.28, 33.78), (-118.40, 33.785, -118.30, 33.80), (-121.80, 37.24, -121.74, 37.40), (-121.90, 37.215, -121.74, 37.24),   # San Pedro; Torrance; San Jose, east and south
          (-122.00, 37.215, -121.93, 37.24), (-122.10, 37.25, -122.03, 37.36), (-122.05, 37.47, -121.92, 37.525), (-121.92, 37.40, -121.88, 37.47),   # Los Gatos; Cupertino and Saratoga; Fremont; Milpitas
          (-122.30, 37.46, -122.12, 37.525), (-121.68, 37.10, -121.60, 37.16), (-121.62, 36.97, -121.54, 37.05), (-122.03, 37.03, -121.98, 37.08),   # Redwood City and Menlo Park; Morgan Hill; Gilroy; Scotts Valley
          (-121.98, 36.955, -121.86, 37.00), (-122.45, 37.45, -122.42, 37.475),
          (-117.74, 33.55, -117.62, 33.66), (-117.72, 33.49, -117.66, 33.55))   # California: Capitola to Aptos; Half Moon Bay; Mission Viejo and Lake Forest; Laguna Niguel

TOWNS += ((-103.337, 43.999, -103.111, 44.169), (-103.151, 44.093, -103.037, 44.166), (-103.395, 44.169, -103.32, 44.236),
          (-103.564, 44.385, -103.466, 44.425), (-103.93, 44.462, -103.79, 44.533), (-96.847, 43.464, -96.608, 43.624),
          (-96.625, 43.567, -96.534, 43.628), (-96.728, 43.417, -96.688, 43.446), (-96.846, 43.439, -96.798, 43.468),
          (-100.401, 44.345, -100.269, 44.411), (-98.557, 45.43, -98.392, 45.501), (-97.172, 44.874, -97.042, 44.934),
          (-96.829, 44.253, -96.746, 44.334), (-97.149, 43.989, -97.08, 44.022), (-97.434, 42.866, -97.323, 42.929),
          (-96.529, 42.37, -96.302, 42.562))   # South Dakota: Rapid City; Box Elder; Summerset; Sturgis; Spearfish; Sioux Falls; Brandon; Harrisburg; Tea; Pierre; Aberdeen; Watertown; Brookings; Madison; Yankton; Sioux City
TOWNS += ((-71.5, 42.89, -71.39, 43.04), (-71.53, 42.7, -71.44, 42.81), (-71.62, 43.18, -71.47, 43.27), (-70.79, 43.03, -70.74, 43.1),
          (-70.91, 43.16, -70.85, 43.22), (-71.0, 43.28, -70.94, 43.32), (-72.3, 42.92, -72.26, 42.96), (-71.5, 43.51, -71.45, 43.58),
          (-71.34, 42.86, -71.29, 42.91), (-71.25, 42.76, -71.19, 42.81), (-73.28, 44.41, -73.08, 44.54), (-73.01, 43.59, -72.95, 43.63),
          (-72.61, 44.23, -72.53, 44.31), (-72.54, 44.18, -72.48, 44.22), (-73.1, 44.79, -73.07, 44.83), (-72.59, 42.83, -72.53, 42.9),
          (-73.21, 42.85, -73.15, 42.89))   # New Hampshire: Manchester; Nashua; Concord; Portsmouth; Dover; Rochester; Keene; Laconia; Derry; Salem. Vermont: Burlington, South Burlington, Winooski and Essex Junction; Rutland; Montpelier; Barre; St. Albans; Brattleboro; Bennington
TOWNS += ((-81.86, 38.27, -81.56, 38.45), (-82.53, 38.38, -82.25, 38.44), (-80.04, 39.58, -79.9, 39.67), (-80.21, 39.43, -80.1, 39.51),
          (-80.4, 39.25, -80.2, 39.35), (-80.74, 40.02, -80.64, 40.15), (-81.22, 37.76, -81.14, 37.82), (-81.27, 37.23, -81.09, 37.29),
          (-81.12, 37.35, -81.07, 37.39), (-78.02, 39.44, -77.94, 39.49), (-79.11, 38.12, -79.01, 38.2), (-82.68, 38.43, -82.61, 38.5),
          (-77.478, 39.392, -77.345, 39.489), (-77.781, 39.6, -77.672, 39.674), (-78.812, 39.619, -78.711, 39.686), (-78.951, 39.635, -78.901, 39.676),
          (-80.69, 40.34, -80.61, 40.39), (-82.72, 38.5, -82.65, 38.56))   # West Virginia and beside it: Charleston, South Charleston, Dunbar, Nitro and St. Albans; Huntington and Barboursville; Morgantown, Westover and Star City; Fairmont; Clarksburg and Bridgeport; Wheeling; Beckley; Bluefield; Princeton; Martinsburg; Staunton; Ashland; Frederick; Hagerstown; Cumberland; Frostburg; Steubenville; Ironton
TOWNS += ((-82.67, 35.42, -82.46, 35.66), (-82.5, 35.29, -82.41, 35.36), (-81.71, 36.19, -81.63, 36.23), (-81.58, 35.86, -81.48, 35.97), (-84.16, 35.85, -83.77, 36.07), (-84.23, 35.84, -84.13, 35.91), (-84.02, 35.76, -83.94, 35.87), (-84.08, 35.7, -83.9, 35.78), (-84.35, 35.97, -84.17, 36.06), (-83.61, 35.77, -83.53, 35.83), (-82.3, 36.3, -82.17, 36.38))   # beside the Smokies: Asheville; Hendersonville; Boone; Lenoir; Knoxville; Farragut; Alcoa; Maryville; Oak Ridge; Pigeon Forge; Elizabethton
TOWNS += ((-80.56, 35.61, -80.44, 35.71), (-79.86, 35.66, -79.77, 35.79), (-80.76, 35.33, -80.52, 35.55), (-78.52, 38.01, -78.45, 38.07), (-78.92, 38.39, -78.82, 38.49), (-79.11, 38.12, -79.01, 38.2), (-78.95, 38.03, -78.86, 38.1), (-78.2, 39.13, -78.14, 39.2), (-79.27, 37.33, -79.08, 37.47), (-77.53, 38.71, -77.42, 38.79), (-77.6, 39.06, -77.51, 39.14))   # beside Uwharrie and Shenandoah: Salisbury; Asheboro; Kannapolis; Charlottesville; Harrisonburg; Staunton; Waynesboro; Winchester; Lynchburg; Manassas; Leesburg

TOWNS += ((-81.00, 35.205, -80.66, 35.36), (-81.23, 35.22, -81.10, 35.30), (-80.95, 35.36, -80.79, 35.53), (-81.40, 35.68, -81.23, 35.77))      # Charlotte; Gastonia; Huntersville to Mooresville; Hickory
TOWNS += ((-77.40, 38.685, -77.17, 38.96), (-77.40, 38.96, -77.30, 39.06), (-77.17, 38.685, -76.83, 38.985), (-77.20, 38.985, -77.10, 39.06), (-77.26, 39.06, -76.93, 39.265),
          (-77.10, 38.985, -76.85, 39.10), (-76.93, 39.10, -76.60, 39.265), (-76.85, 38.89, -76.60, 39.10))      # Washington and its suburbs in two states; Great Falls and the river above it stay out
TOWNS += ((-75.56, 40.56, -75.42, 40.66), (-75.42, 40.595, -75.30, 40.67), (-75.28, 40.66, -75.16, 40.73), (-75.22, 40.975, -75.16, 41.02), (-75.36, 40.43, -75.32, 40.455), (-75.72, 41.36, -75.59, 41.46), (-74.46, 41.42, -74.37, 41.48))   # Allentown; Bethlehem; Easton and Phillipsburg; Stroudsburg; Quakertown; Scranton; Middletown, New York
TOWNS += ((-115.36, 36.00, -114.93, 36.34),)   # Nevada: Las Vegas, North Las Vegas and Henderson

TOWNS += ((-76.66, 44.20, -76.42, 44.29), (-79.32, 43.12, -79.17, 43.22), (-79.15, 43.04, -79.055, 43.17), (-79.28, 42.95, -79.20, 43.03), (-79.27, 42.87, -79.22, 42.91),
          (-79.60, 43.18, -79.52, 43.22), (-78.39, 44.26, -78.27, 44.35), (-78.90, 43.905, -78.79, 43.96), (-78.72, 43.905, -78.65, 43.94), (-78.76, 44.33, -78.71, 44.37),
          (-78.20, 43.945, -78.14, 43.98), (-77.62, 44.08, -77.54, 44.13), (-77.43, 44.14, -77.40, 44.20), (-80.97, 44.54, -80.90, 44.59), (-79.45, 44.585, -79.38, 44.63),
          (-76.27, 44.89, -76.23, 44.92), (-76.04, 44.89, -76.00, 44.92),
          (-89.34, 48.34, -89.17, 48.50), (-84.42, 46.48, -84.24, 46.57), (-81.04, 46.46, -80.92, 46.55), (-79.50, 46.28, -79.40, 46.34),            # Thunder Bay; Sault Ste. Marie; Sudbury; North Bay
          (-79.80, 43.49, -79.22, 43.92), (-79.22, 43.68, -79.17, 43.79), (-79.52, 44.00, -79.40, 44.10), (-79.74, 44.33, -79.62, 44.42), (-79.10, 43.81, -79.00, 43.90))   # Toronto with Mississauga and Brampton (the Rouge stays whole); Newmarket; Barrie; Ajax. Before them: Kingston; St. Catharines and Thorold; Niagara Falls; Welland; Port Colborne; Grimsby; Peterborough; Oshawa; Bowmanville; Lindsay; Cobourg; Trenton; Belleville; Owen Sound; Orillia; Perth; Smiths Falls
# Ontario: Hamilton; Burlington; Kitchener; Cambridge; Guelph; Milton; Georgetown; Brantford; Kanata; Ottawa inside the Greenbelt; Orleans; Barrhaven. The Dundas Valley, Halton's
# parks, the South March Highlands and the Greenbelt stay outside: people come for their paths
TOWNS += ((-79.945, 43.17, -79.80, 43.28), (-79.90, 43.30, -79.80, 43.40), (-80.62, 43.38, -80.43, 43.53), (-80.40, 43.33, -80.26, 43.42), (-80.32, 43.49, -80.19, 43.58), (-79.90, 43.49, -79.80, 43.55),
          (-79.94, 43.625, -79.87, 43.67), (-80.32, 43.10, -80.19, 43.19), (-75.95, 45.26, -75.85, 45.33), (-75.80, 45.33, -75.60, 45.45), (-75.56, 45.44, -75.44, 45.49), (-75.79, 45.25, -75.68, 45.29))


def in_metro(p):
    return any(m[0] < p[0] < m[2] and m[1] < p[1] < m[3] for m in TOWNS)


BOX_TEXT = ",".join(str(v) for v in BOX)
DATA = os.path.join(ROOT, "data") if AREA == "granite" else os.path.join(ROOT, "data", AREA)
LAYERS = os.path.join(ROOT, "layers", AREA)
os.makedirs(DATA, exist_ok=True)


def fetched(what, osm=""):
    """A fetch tool calls this when its file is written: the day the agencies were asked, and the day of the OpenStreetMap copy it used.
    data/<area>/fetched.json; build_layers.py puts the days into layers/areas.json for the popup and the saved files."""
    import datetime
    import fcntl
    import json
    import tempfile
    path, days = os.path.join(DATA, "fetched.json"), {}
    with open(os.path.join(tempfile.gettempdir(), "trailcheat-fetched.lock"), "w") as lock:       # several fetch tools run at once
        fcntl.flock(lock, fcntl.LOCK_EX)
        if os.path.exists(path):
            with open(path) as f:
                days = json.load(f)
        days[what] = {"day": datetime.date.today().isoformat(), **({"osm": osm} if osm else {})}
        with open(path + ".new", "w") as f:
            json.dump(days, f, indent=1, sort_keys=True)
        os.replace(path + ".new", path)      # swapped in whole: a build may be reading it
