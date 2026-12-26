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
    "moab": {"name": "Moab, Canyonlands and Dead Horse Point", "box": (-110.20, 38.105, -109.40, 38.685), "states": ("UT",)},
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
    "portangeles": {"name": "Port Angeles, Sequim and Hurricane Ridge", "box": (-123.80, 47.965, -123.00, 48.545), "states": ("WA",)},
    "forks": {"name": "Forks, La Push and Quinault", "box": (-124.75, 47.385, -123.80, 47.965), "states": ("WA",)},
    "neahbay": {"name": "Neah Bay, Clallam Bay and Ozette", "box": (-124.75, 47.965, -123.80, 48.545), "states": ("WA",)},
    "morton": {"name": "Morton, Chehalis and Castle Rock", "box": (-123.00, 46.225, -122.20, 46.805), "states": ("WA",)},
    "olympia": {"name": "Olympia, Tacoma and Eatonville", "box": (-123.00, 46.805, -122.20, 47.385), "states": ("WA",)},
    "mountvernon": {"name": "Mount Vernon, Port Townsend and Whidbey Island", "box": (-123.00, 47.965, -122.20, 48.545), "states": ("WA",)},
    "bellingham": {"name": "Bellingham, Lynden and Orcas Island", "box": (-123.25, 48.545, -122.20, 49.00), "states": ("WA",)},
    "raymond": {"name": "Raymond, Pe Ell and the Willapa Hills", "box": (-123.80, 46.225, -123.00, 46.805), "states": ("WA",)},
    "graysharbor": {"name": "Aberdeen, Westport and Ocean Shores", "box": (-124.60, 46.805, -123.80, 47.385), "states": ("WA",)},
    "longbeach": {"name": "Long Beach, Ilwaco and Willapa Bay", "box": (-124.60, 46.225, -123.80, 46.805), "states": ("WA",)},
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
          (-113.68, 37.03, -113.44, 37.18), (-113.12, 37.63, -113.02, 37.74), (-112.33, 40.50, -112.26, 40.56), (-112.05, 41.48, -111.99, 41.54), (-109.57, 40.43, -109.49, 40.48),   # Tooele; Brigham City; Vernal
          (-104.88, 41.09, -104.73, 41.20), (-106.42, 42.80, -106.22, 42.88), (-105.63, 41.28, -105.54, 41.35),   # Cheyenne; Casper; Laramie
          (-105.56, 44.25, -105.45, 44.32), (-109.28, 41.56, -109.17, 41.63), (-107.00, 44.76, -106.92, 44.83))   # Gillette; Rock Springs; Sheridan


def in_metro(p):
    return any(m[0] < p[0] < m[2] and m[1] < p[1] < m[3] for m in TOWNS)


BOX_TEXT = ",".join(str(v) for v in BOX)
DATA = os.path.join(ROOT, "data") if AREA == "granite" else os.path.join(ROOT, "data", AREA)
LAYERS = os.path.join(ROOT, "layers", AREA)
os.makedirs(DATA, exist_ok=True)
