"""Buildings a ski map lacks. OpenStreetMap leaves many out at ski areas; the national list has most of them.

    python3 tools/ski_buildings.py <slug> [--look]

Outlines: USA Structures (FEMA and Oak Ridge National Laboratory, CC BY 4.0: keep the credit on the page). A building OpenStreetMap already has stays as it is.
One that stands where a lift has its station is left out: tools/ski_cable.js draws that. The list was made from photos by a computer and is
sometimes wrong (a parked machine, a pile of gravel): run --look first, which draws every new outline in red on the page's own photo, and
put the wrong ones in WRONG. Heights are the list's own where it has them, else a guess from the size, as for the others.
After it: python3 tools/import_ski.py --towers, so the lifts and the page's worker know.
"""
import argparse
import json
import math
import os
import urllib.parse
import urllib.request
import warnings

import numpy as np
import storage
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import transform

warnings.filterwarnings("ignore", category=DeprecationWarning)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0/query"
CREDIT = "Some outlines: USA Structures (FEMA, ORNL), CC BY 4.0. "
ON_PAGE = ' Some buildings: USA Structures (FEMA, ORNL), <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.'
LOOK = os.path.expanduser("~/.cache/trailcheat/ski-buildings")
# Private ground: no houses, whatever a list of buildings has (the owner's rule for every map)
NO_HOUSES = {"wasatch-peaks-ranch"}
# Looked at on the photo and not a building, or not sure: a point inside each.
WRONG = {
    "angel-fire": [(-105.26403, 36.38828), (-105.26400, 36.38838), (-105.26348, 36.36961), (-105.27202, 36.38963)],
    "mt-shasta-ski-park": [(-122.20290, 41.32546), (-122.20968, 41.33081)],
    "saddleback": [(-70.53794, 44.94553), (-70.52767, 44.94415), (-70.53330, 44.94796), (-70.53375, 44.94713), (-70.50766, 44.93462)],
    "okemo": [(-72.71721, 43.42210), (-72.71666, 43.40457), (-72.72143, 43.42410), (-72.73214, 43.38945), (-72.72580, 43.41805), (-72.71799, 43.42279), (-72.73269, 43.39840)],
    "bogus-basin": [(-116.10507, 43.76517), (-116.10319, 43.76373), (-116.10892, 43.76661), (-116.10177, 43.76496)],
    "big-sky": [(-111.42587, 45.32182), (-111.41104, 45.27178), (-111.40619, 45.29293), (-111.41377, 45.29681), (-111.39706, 45.28654),
        (-111.41955, 45.26363), (-111.36875, 45.26075), (-111.40011, 45.26902), (-111.40267, 45.29169), (-111.37227, 45.26134),
        (-111.40713, 45.2907), (-111.42522, 45.32168), (-111.43543, 45.2553), (-111.42001, 45.29721), (-111.368, 45.25782), (-111.40714, 45.29378),
        (-111.42189, 45.29905), (-111.3644, 45.2628), (-111.43893, 45.30139), (-111.40775, 45.29961), (-111.37842, 45.26573), (-111.36912, 45.25633),
        (-111.40629, 45.29307), (-111.3662, 45.26302), (-111.45127, 45.30764), (-111.41655, 45.3102), (-111.40533, 45.28625), (-111.3616, 45.26521),
        (-111.40227, 45.28919), (-111.40729, 45.29377), (-111.41006, 45.28742), (-111.43933, 45.31476), (-111.42407, 45.30186),
        (-111.43401, 45.27858), (-111.36807, 45.26052), (-111.41242, 45.29515), (-111.41209, 45.2951), (-111.43645, 45.28829),
        (-111.42551, 45.32171), (-111.37809, 45.26556), (-111.36823, 45.26018), (-111.43907, 45.30138), (-111.39811, 45.28496),
        (-111.42833, 45.29673), (-111.41504, 45.29482), (-111.4432, 45.2725), (-111.39955, 45.28858), (-111.38907, 45.26095), (-111.43371, 45.27821),
        (-111.4289, 45.2642), (-111.41641, 45.26473), (-111.40792, 45.29217), (-111.39862, 45.28954), (-111.38001, 45.25277), (-111.42541, 45.32171),
        (-111.40949, 45.30148), (-111.39705, 45.28874), (-111.39917, 45.28887), (-111.43205, 45.32072), (-111.36148, 45.2649),
        (-111.42577, 45.32179), (-111.42195, 45.29665), (-111.38027, 45.25288), (-111.39722, 45.28908), (-111.39914, 45.29226),
        (-111.42892, 45.26739)],
    "brundage": [(-116.13434, 45.00801), (-116.15485, 45.00522), (-116.15596, 45.00449), (-116.15566, 45.00625)],
    "deer-valley": [(-111.48075, 40.6415), (-111.49195, 40.63138), (-111.47787, 40.63393), (-111.4522, 40.63632), (-111.49243, 40.63163),
        (-111.45396, 40.63056), (-111.45481, 40.60689), (-111.47964, 40.62439), (-111.43991, 40.61844), (-111.47962, 40.64229),
        (-111.44117, 40.61921), (-111.49906, 40.62481), (-111.44452, 40.63274), (-111.50284, 40.62742), (-111.49227, 40.62382),
        (-111.50423, 40.6211), (-111.44876, 40.62183), (-111.49996, 40.62269), (-111.45915, 40.63924), (-111.49978, 40.62263), (-111.4437, 40.62132),
        (-111.45909, 40.63931), (-111.51012, 40.61598), (-111.47526, 40.63767), (-111.45457, 40.60684), (-111.44623, 40.61361),
        (-111.49921, 40.62506), (-111.49142, 40.6255), (-111.43864, 40.61781), (-111.4449, 40.61697), (-111.51375, 40.62933), (-111.44416, 40.62152),
        (-111.44869, 40.62168), (-111.48025, 40.63085), (-111.44115, 40.61906), (-111.46618, 40.63768), (-111.47521, 40.63794),
        (-111.47676, 40.63519), (-111.49186, 40.63148), (-111.4384, 40.61922), (-111.44687, 40.61872), (-111.45809, 40.62348),
        (-111.44857, 40.62987), (-111.4919, 40.63132), (-111.43849, 40.61815)],
    "discovery": [(-113.24419, 46.25441), (-113.2659, 46.27519)],
    "ferguson-ridge": [(-117.12115, 45.27964), (-117.11328, 45.28247)],
    "heavenly": [(-119.93907, 38.94213), (-119.94208, 38.95239), (-119.94477, 38.95238), (-119.93935, 38.93941), (-119.91025, 38.93699),
        (-119.94402, 38.9591), (-119.93988, 38.94089), (-119.94356, 38.93173), (-119.93911, 38.94063), (-119.94062, 38.94139),
        (-119.94457, 38.95271), (-119.93894, 38.94034), (-119.94243, 38.93366), (-119.94448, 38.95198), (-119.94448, 38.95223), (-119.9409, 38.9347),
        (-119.94205, 38.95247), (-119.94349, 38.95056), (-119.93909, 38.94113), (-119.94473, 38.9531), (-119.88716, 38.96277),
        (-119.94371, 38.96121)],
    "little-ski-hill": [(-116.1567, 44.92561)],
    "montana-snowbowl": [(-113.99253, 47.03226), (-113.99297, 47.03228), (-114.03034, 47.00752)],
    "palisades-tahoe": [(-120.23234, 39.19529), (-120.22797, 39.20025), (-120.22471, 39.20035), (-120.22967, 39.20189), (-120.23493, 39.2016),
        (-120.23712, 39.20186), (-120.23312, 39.20105), (-120.22568, 39.20081), (-120.22895, 39.2002), (-120.22187, 39.14607),
        (-120.21875, 39.19927), (-120.22761, 39.14656), (-120.23194, 39.2014), (-120.25571, 39.1858), (-120.24266, 39.184), (-120.23535, 39.20197),
        (-120.22965, 39.20055)],
    "park-city": [(-111.55296, 40.64584), (-111.55078, 40.68436), (-111.56184, 40.62037), (-111.54828, 40.648), (-111.49767, 40.64457),
        (-111.52322, 40.66005), (-111.54284, 40.68545), (-111.5472, 40.65372), (-111.50028, 40.62396), (-111.57362, 40.65657),
        (-111.50824, 40.65127), (-111.51041, 40.65286), (-111.55039, 40.65251), (-111.53756, 40.62206), (-111.55696, 40.68426),
        (-111.5757, 40.68321), (-111.54051, 40.65169), (-111.55367, 40.68321), (-111.55715, 40.68608), (-111.50699, 40.65606),
        (-111.56281, 40.66087), (-111.55064, 40.68807), (-111.50248, 40.63782), (-111.54652, 40.6582), (-111.56147, 40.66674),
        (-111.54131, 40.65234), (-111.51082, 40.64713), (-111.54667, 40.65269), (-111.49906, 40.62481), (-111.49657, 40.63939),
        (-111.56029, 40.67563), (-111.51017, 40.66022), (-111.54914, 40.68295), (-111.55559, 40.6856), (-111.54714, 40.62393),
        (-111.54925, 40.68321), (-111.51171, 40.63094), (-111.50423, 40.6211), (-111.57672, 40.67909), (-111.55671, 40.68488),
        (-111.49996, 40.62269), (-111.54682, 40.686), (-111.49978, 40.62263), (-111.56164, 40.67451), (-111.50591, 40.65617), (-111.51012, 40.61598),
        (-111.57789, 40.65208), (-111.54807, 40.652), (-111.5501, 40.6362), (-111.50302, 40.65022), (-111.58024, 40.68509), (-111.5587, 40.68341),
        (-111.55955, 40.65465), (-111.55513, 40.68195), (-111.55399, 40.68278), (-111.57678, 40.64477), (-111.59062, 40.65938),
        (-111.58085, 40.67674), (-111.55308, 40.68451), (-111.55272, 40.67503), (-111.51375, 40.62933), (-111.54758, 40.64868),
        (-111.54141, 40.65323), (-111.52013, 40.66056), (-111.55855, 40.64402), (-111.54829, 40.64127), (-111.54736, 40.6489),
        (-111.55615, 40.68504), (-111.55397, 40.6791), (-111.57318, 40.66005), (-111.54646, 40.65803), (-111.51983, 40.66381),
        (-111.55449, 40.68269), (-111.57184, 40.66851), (-111.55411, 40.68256), (-111.55384, 40.68299)],
    "powder-mountain": [(-111.7595, 41.36891), (-111.76859, 41.37136), (-111.77403, 41.36824), (-111.78313, 41.37602), (-111.78062, 41.37935),
        (-111.76034, 41.36893), (-111.78533, 41.38003)],
    "rotarun": [(-114.36611, 43.49706)],
    "sun-valley-bald-mountain": [(-114.37541, 43.67577), (-114.40024, 43.68435), (-114.3662, 43.67564), (-114.36592, 43.67506),
        (-114.40472, 43.68439), (-114.37723, 43.6668), (-114.37013, 43.67623), (-114.40372, 43.68237), (-114.36995, 43.67422),
        (-114.39684, 43.66714), (-114.40098, 43.68465), (-114.40271, 43.68471), (-114.40352, 43.67253)],
    "sun-valley-dollar-mountain": [(-114.35367, 43.69166), (-114.33731, 43.6842), (-114.3373, 43.68451), (-114.35107, 43.69188),
        (-114.34976, 43.69054), (-114.3407, 43.68677), (-114.35269, 43.68988), (-114.34011, 43.68631)],
    "tamarack": [(-116.12472, 44.669), (-116.12481, 44.66882), (-116.12458, 44.66879), (-116.12282, 44.67166), (-116.12295, 44.67061),
        (-116.11938, 44.67946), (-116.12326, 44.67068), (-116.12308, 44.67038), (-116.12868, 44.69886), (-116.12355, 44.66823),
        (-116.15011, 44.68244), (-116.12807, 44.67717), (-116.11934, 44.67932), (-116.12291, 44.671), (-116.12219, 44.67168), (-116.12133, 44.67877),
        (-116.12872, 44.69909), (-116.12306, 44.67125)],
    "mt-bachelor": [(-121.66081, 43.99217), (-121.68180, 43.99433), (-121.67392, 44.00287), (-121.66615, 43.99580), (-121.67959, 43.99016)],
    "mammoth-mountain": [(-119.03874, 37.65097), (-119.03023, 37.64210), (-119.03501, 37.64077), (-118.99672, 37.64596), (-119.00049, 37.64334),
        (-119.04350, 37.64619), (-119.03283, 37.63486), (-118.99040, 37.64690), (-119.02717, 37.65186), (-119.01698, 37.64319),
        (-119.04273, 37.64709), (-119.03680, 37.64248), (-119.03534, 37.64032), (-119.04095, 37.65139), (-119.03971, 37.65088),
        (-118.99901, 37.64871), (-119.02456, 37.64999), (-119.02341, 37.64139), (-119.04382, 37.64615), (-118.98947, 37.63785),
        (-119.03162, 37.64120), (-119.04152, 37.65144), (-118.99576, 37.64934), (-119.02075, 37.64258), (-119.00492, 37.64737),
        (-119.03287, 37.63468)],
    "northstar": [(-120.11931, 39.26015), (-120.13973, 39.25460), (-120.12633, 39.27164), (-120.12788, 39.26669), (-120.12485, 39.27465),
        (-120.12653, 39.27159), (-120.12351, 39.26432), (-120.12386, 39.27451), (-120.12490, 39.27059), (-120.12796, 39.27148),
        (-120.12154, 39.26429), (-120.12649, 39.27176)],
    "whitefish-mountain": [(-114.36474, 48.48125), (-114.35557, 48.48376), (-114.35337, 48.48379), (-114.35347, 48.48392),
        (-114.34158, 48.50252), (-114.35201, 48.48052), (-114.36799, 48.48222), (-114.35407, 48.48226), (-114.34209, 48.49253),
        (-114.34806, 48.48256), (-114.34773, 48.48260), (-114.35599, 48.48439), (-114.34885, 48.48051), (-114.36727, 48.48132),
        (-114.35737, 48.48057), (-114.34332, 48.49930), (-114.34772, 48.48240)],
    "snowbasin": [(-111.86868, 41.20018), (-111.85216, 41.20994), (-111.85952, 41.21650), (-111.85947, 41.20776), (-111.85977, 41.19941),
        (-111.88197, 41.19981), (-111.85840, 41.19718), (-111.86395, 41.21693), (-111.85968, 41.21676), (-111.85435, 41.22162)],
    "schweitzer": [(-116.62481, 48.36672), (-116.61916, 48.36558), (-116.62053, 48.36819), (-116.61404, 48.38138), (-116.60677, 48.38263),
        (-116.64463, 48.36648), (-116.63518, 48.37976), (-116.63242, 48.36442), (-116.61593, 48.36399)],
    "vail": [(-106.38416, 39.63995), (-106.38415, 39.64009), (-106.32888, 39.56737), (-106.32896, 39.56716), (-106.37099, 39.60666),
        (-106.37966, 39.63617), (-106.37242, 39.62717), (-106.39763, 39.64095), (-106.38589, 39.63973), (-106.35609, 39.60444),
        (-106.38891, 39.64209), (-106.34800, 39.62310), (-106.38089, 39.63942), (-106.38410, 39.61857), (-106.36607, 39.61439),
        (-106.38003, 39.61764), (-106.40072, 39.63953), (-106.38327, 39.61876), (-106.37975, 39.63941), (-106.33110, 39.60297),
        (-106.32329, 39.60628), (-106.37072, 39.60521), (-106.38382, 39.61875), (-106.37231, 39.62962), (-106.37225, 39.62922),
        (-106.37207, 39.62919), (-106.36825, 39.62123), (-106.37015, 39.63844), (-106.35888, 39.60550), (-106.38267, 39.64047),
        (-106.39183, 39.62255), (-106.38345, 39.62020), (-106.38522, 39.61803)],
    "steamboat": [(-106.80291, 40.45735), (-106.80215, 40.45731), (-106.75871, 40.43889), (-106.77198, 40.45263), (-106.76685, 40.45625),
        (-106.79088, 40.46378)],
    "snowmass": [(-106.94928, 39.20614), (-106.94418, 39.20251), (-106.92590, 39.20550), (-106.95396, 39.20379), (-106.95972, 39.20390),
        (-106.95052, 39.20899), (-106.94979, 39.20538), (-106.94819, 39.20240), (-106.95493, 39.20305), (-106.94610, 39.20412),
        (-106.94729, 39.19781)],
    "keystone": [(-105.93982, 39.54792), (-105.94267, 39.60627), (-105.94310, 39.60633), (-105.94152, 39.60615), (-105.95086, 39.56436),
        (-105.93632, 39.56941), (-105.94195, 39.57975)],
    "winter-park": [(-105.76200, 39.88662), (-105.76228, 39.88650), (-105.77541, 39.87495), (-105.77610, 39.87456), (-105.76068, 39.87487),
        (-105.76018, 39.87197), (-105.76361, 39.88692), (-105.79671, 39.88750), (-105.77154, 39.88866), (-105.75827, 39.88286),
        (-105.75599, 39.88283)],
    "breckenridge": [(-106.06848, 39.47618), (-106.04835, 39.48004), (-106.10877, 39.49458), (-106.05164, 39.48038), (-106.04730, 39.47719),
        (-106.06552, 39.48031)],
    "copper-mountain": [(-106.16118, 39.49353), (-106.13969, 39.49573), (-106.15652, 39.48319), (-106.15663, 39.48318), (-106.14016, 39.49567),
        (-106.16310, 39.50012), (-106.15575, 39.50008), (-106.17541, 39.49796), (-106.15670, 39.49948), (-106.15553, 39.48428),
        (-106.15669, 39.49965), (-106.15725, 39.49953), (-106.14672, 39.49944)],
    "beaver-creek": [(-106.52462, 39.58377), (-106.50780, 39.56671), (-106.56221, 39.63407), (-106.50965, 39.57279), (-106.52389, 39.58411),
        (-106.52141, 39.60168), (-106.52954, 39.62301), (-106.52894, 39.62575), (-106.51424, 39.59948), (-106.51125, 39.60420),
        (-106.51136, 39.60479), (-106.51652, 39.60455), (-106.50970, 39.60507), (-106.52344, 39.63276), (-106.52909, 39.62874),
        (-106.51181, 39.60434), (-106.52475, 39.58356), (-106.52001, 39.60509), (-106.56039, 39.63477), (-106.52390, 39.56969),
        (-106.51808, 39.60449), (-106.56142, 39.63444), (-106.56240, 39.63278), (-106.52556, 39.58675), (-106.50971, 39.60532),
        (-106.53026, 39.62196), (-106.52458, 39.63258), (-106.52942, 39.63071)],
    "telluride": [(-107.84887, 37.93759), (-107.84852, 37.93750), (-107.85722, 37.92013), (-107.82679, 37.89299), (-107.83808, 37.93049),
        (-107.85367, 37.91979), (-107.84717, 37.93296), (-107.82143, 37.91313), (-107.82147, 37.91357), (-107.85067, 37.92996),
        (-107.85206, 37.93667), (-107.85211, 37.93658), (-107.84621, 37.92449), (-107.84105, 37.90258), (-107.85143, 37.93346),
        (-107.82589, 37.90454), (-107.84799, 37.91044)],
    "loveland": [(-105.88312, 39.68449), (-105.88245, 39.68569)],
    "purgatory": [(-107.81316, 37.62265), (-107.81083, 37.62557), (-107.81444, 37.62943), (-107.81160, 37.62335)],
    "red-lodge": [(-109.34374, 45.19361)],
    "wolf-creek": [(-106.79533, 37.47305), (-106.79213, 37.47572), (-106.80506, 37.45919), (-106.79205, 37.47200)],
    "powderhorn": [(-108.15899, 39.07080), (-108.14969, 39.06972)],
    "arapahoe-basin": [(-105.87147, 39.64253)],
    "crested-butte": [(-106.93398, 38.88817), (-106.96354, 38.90159), (-106.96648, 38.89772), (-106.93174, 38.89789), (-106.94702, 38.91367),
        (-106.96357, 38.90192), (-106.94428, 38.90514), (-106.96587, 38.89921)],
    "killington": [(-72.80379, 43.61849), (-72.80396, 43.61861), (-72.80285, 43.61713), (-72.77728, 43.60057), (-72.76715, 43.61551),
        (-72.79839, 43.62176), (-72.79789, 43.62547), (-72.82005, 43.60453), (-72.79401, 43.60142), (-72.77947, 43.63042)],
    "sugarloaf": [(-70.30678, 45.05564), (-70.31074, 45.06416), (-70.32454, 45.05995), (-70.31451, 45.04488), (-70.30119, 45.05422),
        (-70.31518, 45.03188), (-70.30658, 45.05612), (-70.32949, 45.06134)],
    "snowbird": [(-111.62999, 40.55034), (-111.65309, 40.58446), (-111.64324, 40.56552), (-111.65444, 40.58365), (-111.67422, 40.55777),
        (-111.64880, 40.55202)],
    "alta": [(-111.61384, 40.57685), (-111.63481, 40.57844), (-111.64753, 40.58777), (-111.59798, 40.56800), (-111.64706, 40.58752)],
    "jackson-hole": [(-110.82733, 43.58821), (-110.82831, 43.58675), (-110.86070, 43.59520), (-110.82567, 43.59784), (-110.82719, 43.60604), (-110.82867, 43.58706),
        (-110.83144, 43.58787), (-110.82516, 43.58778), (-110.86070, 43.57916), (-110.83136, 43.58752), (-110.83109, 43.58798), (-110.84160, 43.60821), (-110.82281, 43.59059), (-110.82796, 43.58914)],
    "grand-targhee": [(-110.96026, 43.78800), (-110.96032, 43.78981)],
    "crystal-mountain": [(-121.47408, 46.93577), (-121.47395, 46.94380), (-121.47441, 46.94395), (-121.47408, 46.94258), (-121.47472, 46.94308),
        (-121.47578, 46.94043), (-121.47435, 46.94437), (-121.47470, 46.94239), (-121.47406, 46.94329), (-121.47511, 46.94384), (-121.47446, 46.93830)],
    "ski-apache": [(-105.81189, 33.39189), (-105.81598, 33.39146), (-105.81546, 33.39762), (-105.78692, 33.39821), (-105.78989, 33.39739)],
    "pajarito": [(-106.39535, 35.89716)],
    "eldora": [(-105.58217, 39.93713), (-105.58304, 39.93581)],
    "ski-santa-fe": [(-105.80098, 35.79649), (-105.80114, 35.7968), (-105.80182, 35.79601), (-105.80164, 35.79703)],
    "brian-head": [(-112.84274, 37.686), (-112.84048, 37.69551), (-112.84964, 37.69358), (-112.8523, 37.68561), (-112.85612, 37.69877), (-112.84948, 37.69585)],
    "ski-cooper": [(-106.28388, 39.35076)],
    "mt-baldy": [(-117.61025, 34.28061)],
    "sunlight": [(-107.33892, 39.39997), (-107.3276, 39.39991)],
    "mt-hood-meadows": [(-121.67621, 45.33238), (-121.63478, 45.32272), (-121.66773, 45.34046), (-121.66067, 45.32531), (-121.63433, 45.32249), (-121.65154,
        45.32241)],
    "bridger-bowl": [(-110.8981, 45.81888), (-110.91181, 45.81645), (-110.91108, 45.8166), (-110.9116, 45.81652), (-110.91131, 45.81654), (-110.90366, 45.81899),
        (-110.92974, 45.81689), (-110.9125, 45.81915)],
    "sierra-at-tahoe": [(-120.09541, 38.80276), (-120.09909, 38.80372), (-120.08385, 38.79978), (-120.10026, 38.80364), (-120.09964, 38.80362), (-120.10155,
        38.80399), (-120.10146, 38.80404), (-120.05913, 38.79548)],
    "mission-ridge": [(-120.39065, 47.2844), (-120.42869, 47.27576)],
    "summit-at-snoqualmie": [(-121.41163, 47.42479), (-121.41131, 47.42461), (-121.4246, 47.44535), (-121.40009, 47.39507), (-121.39603, 47.39366), (-121.41402,
        47.42624), (-121.40427, 47.38406), (-121.40679, 47.40721), (-121.40518, 47.41022), (-121.4015, 47.39776), (-121.41028, 47.40141),
        (-121.41441, 47.42641), (-121.44731, 47.43107), (-121.4226, 47.44396), (-121.39508, 47.3905), (-121.41512, 47.42396), (-121.39945,
        47.39133), (-121.4269, 47.42143), (-121.43204, 47.44892), (-121.41142, 47.41323), (-121.41223, 47.41515), (-121.4241, 47.44437),
        (-121.39901, 47.39304), (-121.41038, 47.40303), (-121.41202, 47.41405)],
    "sugar-bowl": [(-120.34381, 39.29508), (-120.31783, 39.29758), (-120.34263, 39.30332), (-120.35116, 39.2941), (-120.31453, 39.30083), (-120.33343,
        39.29165), (-120.34109, 39.29858), (-120.338, 39.29486), (-120.31454, 39.30106), (-120.31531, 39.30038), (-120.33894, 39.294),
        (-120.3399, 39.30474), (-120.33781, 39.29071), (-120.34071, 39.29805), (-120.34071, 39.29274), (-120.33708, 39.30007), (-120.3333,
        39.30719), (-120.35269, 39.29356), (-120.31773, 39.29801), (-120.31753, 39.29767)],
    "lutsen": [(-90.71492, 47.66417), (-90.71376, 47.65963), (-90.73236, 47.66576), (-90.71225, 47.64794), (-90.71215, 47.66551), (-90.71447, 47.64619),
        (-90.71366, 47.65534), (-90.71478, 47.65734), (-90.70903, 47.66298)],
    "kirkwood": [(-120.06496, 38.68438), (-120.04744, 38.66335), (-120.04730, 38.68101)],
}

# A mapped outline at a lift's end with no such building there in the photo (or one drawn beside the lift's real station): a point inside each.
# It is taken off the map, and tools/ski_cable.js draws the station (tools/check_lift_ends.py --look shows them)
GONE = {
    # Sublette, Eagle's Rest and the Sweetwater Gondola (bottom, middle, top): outlines newer than the photo, which shows none of them
    "jackson-hole": [(-110.82990, 43.58996), (-110.85480, 43.58939), (-110.82807, 43.58927), (-110.83278, 43.59286), (-110.83909, 43.59766)],
    "heavenly": [(-119.90648, 38.93836)],                              # Big Easy, top
    "mt-bachelor": [(-121.66725, 44.00030)],                           # Skyliner Express, bottom
    "northstar": [(-120.12968, 39.26666)],                             # The Big Easy, top
    "palisades-tahoe": [(-120.23793, 39.18931)],                       # Exhibition, top
    "snowbasin": [(-111.85542, 41.21276)],                             # Becker, bottom
}
# A mapped building whose height is known to be wrong: a point inside it, and its measured height (metres)
TALL = {
    "killington": [((-72.75675, 43.61435), 7.0)],                      # Skyeship base: Vermont's 2023 lidar, surface minus ground
}

# How far from a lift or run (metres) a building may stand: 600, but less where a town of houses reaches the runs
NEAR = {"mammoth-mountain": 150, "northstar": 150, "whitefish-mountain": 150, "schweitzer": 150,
        "vail": 150, "steamboat": 150, "snowmass": 150, "keystone": 150, "winter-park": 150, "breckenridge": 150,
        "copper-mountain": 150, "beaver-creek": 150, "telluride": 150,
        "crested-butte": 150, "killington": 150, "sugarloaf": 150}

# A big town makes the page heavy: its mapped houses farther than this from every lift and run (metres) are left out
TOWN = {"vail": 1500, "steamboat": 1500, "snowmass": 1500, "keystone": 1500, "winter-park": 1500, "breckenridge": 1500,
        "copper-mountain": 1500, "beaver-creek": 1500, "telluride": 1500, "crested-butte": 1500}


def close(features, metres, area, far):
    """Without the buildings farther than `far`. Each building is its walls, then its roof parts, in that order."""
    tree, out, keep = STRtree(area), [], True
    for f in features:
        if f["properties"]["k"] == "wall":
            keep = len(tree.query(metres(shape(f["geometry"])), predicate="dwithin", distance=far)) > 0
        if keep:
            out.append(f)
    return out


def mend(slug, features):
    """Without the buildings in GONE, and those in TALL at their measured height. Each building is its walls, then its roof parts, in that order."""
    gone, tall = [Point(p) for p in GONE.get(slug, [])], [(Point(p), h) for p, h in TALL.get(slug, [])]
    groups = []
    for f in features:
        if f["properties"]["k"] == "wall" or not groups:
            groups.append([])
        groups[-1].append(f)
    out, met = [], set()
    for one in groups:
        g = shape(one[0]["geometry"])
        hit = [p for p in gone if g.contains(p)]
        met.update(map(id, hit))
        if hit:
            continue
        for p, h in tall:
            if g.contains(p):
                met.add(id(p))
                full, top = max(f["properties"]["hi"] for f in one), 3          # as below: at most 3 m of roof on the walls
                foot = one[0]["properties"]["hi"]
                for f in one:
                    q = f["properties"]
                    q["lo"], q["hi"] = (round(v if v == 0 else h - top + (v - foot) / (full - foot) * top, 2) for v in (q["lo"], q["hi"]))
        out += one
    for p in gone + [p for p, _ in tall]:
        if id(p) not in met:
            print(f"{slug}: no mapped building at {p.x}, {p.y} (GONE, TALL): already taken off, or the point is wrong")
    return out


def ask(box):
    """Every outline in the box, checked against the server's own count: an empty answer can hide an error."""
    q = dict(where="1=1", geometry=",".join(map(str, box)), geometryType="esriGeometryEnvelope", inSR=4326, spatialRel="esriSpatialRelIntersects")
    def get(**more):
        with urllib.request.urlopen(LIST + "?" + urllib.parse.urlencode({**q, **more}), timeout=60) as r:
            d = json.load(r)
        if "error" in d:
            raise SystemExit(f"the building list answered with an error: {d['error']}")
        return d
    count, out = get(returnCountOnly="true", f="json")["count"], []
    while len(out) < count:
        got = get(outFields="OBJECTID,HEIGHT", outSR=4326, orderByFields="OBJECTID", resultOffset=len(out), resultRecordCount=1000, f="geojson")["features"]
        if not got:
            raise SystemExit(f"only {len(out)} of {count} buildings came")
        out += got
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--look", action="store_true", help="only draw what would be added on the photo, change nothing")
    a = ap.parse_args()
    if a.slug in NO_HOUSES:
        raise SystemExit(f"{a.slug} is private ground: no houses are added to it")
    data = os.path.join(ROOT, "ski", a.slug, "data")
    def load(name):
        with open(os.path.join(data, name), encoding="utf-8") as f:
            return json.load(f)
    built, lifts, runs = json.loads(storage.big(a.slug, "data/buildings.geojson")), load("lifts.geojson")["features"], load("runs.geojson")["features"]
    lon, lat = lifts[0]["geometry"]["coordinates"][0][:2]
    kx, ky = 111320 * math.cos(math.radians(lat)), 111000
    metres = lambda g: transform(lambda x, y, z=None: ((x - lon) * kx, (y - lat) * ky), g)
    back = lambda g: transform(lambda x, y: (np.round(x / kx + lon, 7), np.round(y / ky + lat, 7)), g)
    old = [f for f in built["features"] if "usa" not in f["properties"]]
    old = mend(a.slug, old)
    area = [metres(shape(f["geometry"])) for f in lifts + runs]
    if a.slug in TOWN:
        old = close(old, metres, area, TOWN[a.slug])
    have = [metres(shape(f["geometry"])) for f in old]
    stations = []
    for f in lifts:
        c, t = f["geometry"]["coordinates"], f["properties"].get("type", "")
        if "arpet" in t:
            continue
        n = f["properties"].get("seats")
        long = 26 if "ondola" in t or "ram" in t else 5.5 if not n else 21 if "igh-speed" in t or n >= 8 else 12      # as kind() in ski_cable.js
        for p, q in ((c[0], c[1]), (c[-1], c[-2])):
            line = metres(LineString([p[:2], q[:2]]))
            stations.append(LineString([line.interpolate(0), line.interpolate(min(long, line.length))]).buffer(4))
    ends = [p for g in area for p in (g.bounds,)]
    box = (min(p[0] for p in ends) / kx + lon - 0.002, min(p[1] for p in ends) / ky + lat - 0.002, max(p[2] for p in ends) / kx + lon + 0.002, max(p[3] for p in ends) / ky + lat + 0.002)
    wrong = [metres(shape({"type": "Point", "coordinates": p})) for p in WRONG.get(a.slug, []) + GONE.get(a.slug, [])]
    new, at_lift, away = [], 0, 0
    for f in ask(box):
        g = metres(shape(f["geometry"]))
        for g in getattr(g, "geoms", [g]):
            g = Polygon(g.exterior).buffer(0)
            if g.geom_type != "Polygon" or g.area < 20 or any(g.distance(h) < 4 for h in have) or any(g.distance(p) < 1 for p in wrong):
                continue
            if g.area < 400 and any(g.distance(s) < 1 for s in stations):
                at_lift += 1
                continue
            if min(g.distance(r) for r in area) > NEAR.get(a.slug, 600):          # the next town is not the ski area
                away += 1
                continue
            new.append((g, f["properties"].get("HEIGHT")))
    print(f"{a.slug}: {sum(f['properties']['k'] == 'wall' for f in old)} mapped, {len(new)} more in the national list, {at_lift} left to the lift stations, {away} too far away")
    if a.look:
        look(a.slug, new, have, back)
        return
    for g, h in new:
        # As the ski project draws its buildings: walls, then a roof of thin steps, each a bit smaller
        h = h if h and 2 < h < 60 else 4 if g.area < 60 else 6 if g.area < 250 else 7.5
        near = math.sqrt(g.area) / 2
        top = min(3, near * 0.45, h / 2)
        put = [(g, 0, h - top, "wall")]
        for i in range(6):
            put.append((g.buffer(0.5 if i == 0 else -near * 0.8 * i / 6, join_style=2), h - top + top * i / 6, h - top + top * (i + 1) / 6, "roof"))
        for q, lo, hi, k in put:
            for q in getattr(q, "geoms", [q]):
                if not q.is_empty and q.area > 0.5:
                    old.append({"type": "Feature", "properties": {"k": k, "lo": round(lo, 2), "hi": round(hi, 2), "usa": 1}, "geometry": mapping(back(q))})
    built["features"] = old
    built["attribution"] = built["attribution"].replace(CREDIT, "").replace("Heights", CREDIT + "Heights", 1) if new else built["attribution"].replace(CREDIT, "")
    page = os.path.join(ROOT, "ski", a.slug, "index.html")
    with open(page, encoding="utf-8") as f:
        html = f.read().replace(ON_PAGE, "")
    if new:
        if html.count("Elevation: USGS.") != 1:
            raise SystemExit("no place found for the credit: the ski page has changed")
        html = html.replace("Elevation: USGS.", "Elevation: USGS." + ON_PAGE)
    text = json.dumps(built, ensure_ascii=False, separators=(",", ":"))
    if storage.far(a.slug):
        storage.change(a.slug, "data/buildings.geojson", text, html)
        return
    with open(page, "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(data, "buildings.geojson"), "w", encoding="utf-8") as f:
        f.write(text)


def look(slug, new, have, back):
    from PIL import Image, ImageDraw
    from io import BytesIO
    photo = next((p for p in (os.path.join(ROOT, "ski", slug, "photo"), os.path.join(storage.STAGE, storage.far(slug), "photo")) if os.path.isdir(p)), "")
    z = max(int(d) for d in os.listdir(photo) if d.isdigit()) if photo else 17          # 17: the closest of every map so far
    n, size, shots = 2 ** z, 420, []
    def spot(x, y):
        return (x + 180) / 360 * n * 512, (1 - math.asinh(math.tan(math.radians(y))) / math.pi) / 2 * n * 512
    for g, _ in new:
        c = back(g).centroid
        x0, y0 = (int(v) - 105 for v in spot(c.x, c.y))
        im = Image.new("RGB", (210, 210), "#888")
        for x in range(x0 // 512, (x0 + 210) // 512 + 1):
            for y in range(y0 // 512, (y0 + 210) // 512 + 1):
                for ext in ("webp", "jpg", "png"):
                    p = storage.big(slug, f"photo/{z}/{x}/{y}.{ext}")
                    if p:
                        im.paste(Image.open(BytesIO(p)).convert("RGB").resize((512, 512)), (x * 512 - x0, y * 512 - y0))
        im = im.resize((size, size), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        for shapes, color in ((have, "#00e05a"), ([q for q, _ in new], "#ff2020")):
            for q in shapes:
                if q.distance(g) < 120 and q.geom_type == "Polygon":
                    pts = [spot(*p) for p in back(q).exterior.coords]
                    d.line([((x - x0) * 2, (y - y0) * 2) for x, y in pts], fill=color, width=2)
        d.text((6, 6), f"{len(shots)}: {c.x:.5f},{c.y:.5f}", fill="#000", stroke_width=2, stroke_fill="#fff")
        shots.append(im)
    os.makedirs(LOOK, exist_ok=True)
    for page in range(0, len(shots), 20):
        part = shots[page:page + 20]
        sheet = Image.new("RGB", (5 * (size + 6), -(-len(part) // 5) * (size + 6)), "white")
        for i, im in enumerate(part):
            sheet.paste(im, (i % 5 * (size + 6), i // 5 * (size + 6)))
        out = os.path.join(LOOK, f"{slug}-{page // 20}.png")
        sheet.save(out)
        print(out)


if __name__ == "__main__":
    main()
