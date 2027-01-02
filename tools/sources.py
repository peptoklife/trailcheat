"""Every source this site uses, in one list: the page trailcheat.com/sources is made from it (tools/build_sources.py), and
tools/build_sources.py --check fails when a tool or script asks a host that no entry here names, or when the map has an area in a
state with no entry.

A new source: read its terms on its OWN page or record first, then add it with S(...):
  id       the anchor on the page (/sources#id)
  group    one of GROUPS
  name     whose data it is and what it is called
  link     its official page
  use      what this site takes from it
  terms    its licence or terms in plain words; one short quote at most
  at       where those terms stand (None: it states none)
  credit   the credit it asks for, or the one given where it asks for none
  copy     the date of our copy, or LIVE
  changed  what we changed (asked for by BLM, CC BY and CC BY-SA)
  hosts    the hosts, or "services*.arcgis.com/<organisation>[/<service>]", that the tools and scripts ask for it
  mark     "allowed", "conditions" (allowed with conditions, which this site has to meet) or "not stated"
  needs    a file: the entry is shown only once that file is there (a source that is on its way)
"""

import forest_orders

GROUPS = (("national", "Whole country"), ("imagery", "Photos, topo maps and heights"), ("OR", "Oregon"), ("WA", "Washington"), ("ID", "Idaho"),
          ("MT", "Montana"), ("WY", "Wyoming"), ("NV", "Nevada"), ("UT", "Utah"), ("CO", "Colorado"), ("CA", "California"), ("AZ", "Arizona"),
          ("NM", "New Mexico"), ("SD", "South Dakota"), ("ND", "North Dakota"), ("NE", "Nebraska"), ("KS", "Kansas"), ("NH", "New Hampshire"), ("VT", "Vermont"), ("ME", "Maine"), ("MA", "Massachusetts"), ("NY", "New York"), ("MI", "Michigan"), ("MN", "Minnesota"), ("WI", "Wisconsin"),
          ("PA", "Pennsylvania"), ("NJ", "New Jersey"), ("OH", "Ohio"), ("IN", "Indiana"), ("IL", "Illinois"), ("MD", "Maryland"), ("WV", "West Virginia"), ("VA", "Virginia"), ("KY", "Kentucky"), ("TN", "Tennessee"), ("NC", "North Carolina"), ("SC", "South Carolina"), ("GA", "Georgia"), ("FL", "Florida"), ("AL", "Alabama"), ("MS", "Mississippi"), ("AR", "Arkansas"), ("OK", "Oklahoma"), ("TX", "Texas"), ("MO", "Missouri"), ("LA", "Louisiana"), ("ON", "Ontario, Canada"), ("CH", "Switzerland"), ("ski", "3D ski maps"), ("software", "Software, lettering and drawings"))
STATES = {k for k, _ in GROUPS if len(k) == 2}
LIVE = "Live: it loads from their server when you look"
READ = "December 26, 27 and 28, 2026"                    # when the terms below were last read
THINNED = "Lines simplified slightly, only the fields the map shows are kept, and limits and dates are put into this site's own words."
AS_IS = "Provided “as is”, with no warranty."
NONE = "It states no licence or terms of use."

SOURCES = []


def S(id, group, name, link, use, terms, at, credit, copy, hosts=(), changed="", mark="allowed", needs=None):
    SOURCES.append(dict(id=id, group=group, name=name, link=link, use=use, terms=terms, at=at, credit=credit, copy=copy,
                        hosts=tuple(hosts), changed=changed, mark=mark, needs=needs))


def item(i):
    return "https://www.arcgis.com/home/item.html?id=" + i


# ---------- whole country ----------
S("natural-earth", "national", "Natural Earth: 1:110m land polygons", "https://www.naturalearthdata.com/downloads/110m-physical-vectors/",
  "Land and coastlines in the globe overview when you zoom out.", "Public domain.", "https://www.naturalearthdata.com/about/terms-of-use/",
  "Natural Earth", "December 28, 2026", ("www.naturalearthdata.com", "naturalearth.s3.amazonaws.com"),
  "Land outlines from version 4.0.0, rounded to three decimal places and drawn on a globe.", needs="assets/globe-land.json")

S("openstreetmap", "national", "OpenStreetMap", "https://www.openstreetmap.org/copyright",
  "Roads, paths, gates, fuel, clinics, lookouts, hot springs and names; the roads “Plan a trip” follows; runs and lifts on the ski maps; airport terminals, gates and what is in them; outlines of tall city buildings in the 3D view.",
  "Open Database License (ODbL) 1.0. Data made from it, such as the trip planner's road files, the airport files and the tall city buildings, stays under the same license.",
  "https://opendatacommons.org/licenses/odbl/1-0/", "© OpenStreetMap contributors", "December 24 to 28, 2026",
  ("overpass-api.de", "overpass.private.coffee", "maps.mail.ru", "download.geofabrik.de", "www.openstreetmap.org", "opendatacommons.org"),
  "Picked out by kind, simplified, joined with agency records and cut into map squares.", "conditions")
S("place-names-padus", "national", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview",
  "The full names of national forests, parks, monuments, refuges, recreation areas and state forests, so that Search finds them.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026",
  ("services.arcgis.com/v01gqwM5QqNysAAi/Manager_Name_PADUS", "services.arcgis.com/v01gqwM5QqNysAAi/Proclamation_and_Other_Planning_Boundaries_PADUS"), "Only the name and one point inside each place are kept.")
S("former-ranges", "national", "U.S. Army Corps of Engineers: Formerly Used Defense Sites (FUDS), all data FY25", item("3f8354667d5b4b1b8ad7a6e00c3cf3b1"),
  "Where old Army ranges and camps lie, for the warnings about old munitions in the Boise Foothills, at the Desert Training Center and near Imperial Dam.",
  "“There are no usage constraints”. No warranty: the outlines rest on preliminary findings, are not complete and are not for legal use.",
  item("3f8354667d5b4b1b8ad7a6e00c3cf3b1"), "US Army Corps of Engineers", "December 28, 2026", ("services7.arcgis.com/n1YM8pTrFmm7L4hs/fuds",),
  "Outlines turned into small boxes that lie inside them: only roughly right.")
S("airports", "national", "The airports' own public pages", "/map", "How many gates an airport has, to see whether enough of them are mapped to show. The card of each airport links to its page.",
  "Facts only: no terminal map, picture or text is copied. The names belong to the airports, which have not made, checked or approved this map.", None, "The airport named on each card", "December 27, 2026", (), mark="not stated")
S("forest-service", "national", "USDA Forest Service: motor vehicle use maps, roads, trails, recreation sites, forest boundaries, snow trails",
  "https://data.fs.usda.gov/geodata/", "Motor routes with their vehicles and dates, forest roads, trails, campgrounds and trailheads, forest names, snow trails.",
  "Public data with no warranty. The service records say that these data and maps “are not legal documents”.",
  "https://apps.fs.usda.gov/arcx/rest/services/EDW", "USDA Forest Service", "December 24 to 26, 2026", ("apps.fs.usda.gov", "www.fs.usda.gov", "www.recreation.gov"), THINNED)
ORDERS = "https://apps.fs.usda.gov/fsgisx02/rest/services/"
ORDERS_SAID = {"r4": ("It states no limit on use. It says the list is in development and may not hold every prohibition, and that the forests’ own pages have the current ones. So the signed order decides, and the map says so.",
                      "USDA Forest Service Intermountain Region, Information Management GIS"),
               "r3": ("No warranty. The data are not legal documents, may not be used to settle which restrictions are in place, and the user must verify them. So the signed order decides, and the map says so.",
                      "USDA Forest Service Southwestern Region"),
               "r6": ("No warranty. The data are not legal documents, may not be used to settle which restrictions are in place, and the user must verify them. So the signed order decides, and the map says so.",
                      "USFS Region 6 Data Resources Management")}
for r in forest_orders.SHOW:                    # the Southwestern Region (r3) is off until the owner decides: tools/forest_orders.py
    at = item(forest_orders.R6_ITEM) if r == "r6" else ORDERS + forest_orders.REGIONS[r][1]
    S("forest-orders" + ("" if r == "r4" else "-" + r), "national", f"USDA Forest Service: closure orders of the {forest_orders.REGIONS[r][0]}", at,
      f"Closures and motor vehicle bans on {forest_orders.WHERE[r]}. Camping, fire and other rules are left out.", ORDERS_SAID[r][0], at, ORDERS_SAID[r][1],
      "December 26, 2026, and live: today’s list loads when you tap a spot in one of those forests or plan a trip there", ("services1.arcgis.com/gGHDlz6USftL5Pau" if r == "r6" else "apps.fs.usda.gov/fsgisx02",),
      "Shapes simplified to about 65 feet, only the fields the map shows are kept, and each order was sorted by hand into closure, motor vehicle ban, snow machine ban or left out.", "conditions", "tools/forest_orders.py")
S("blm", "national", "Bureau of Land Management: land records, routes, recreation sites, wilderness, survey grid",
  "https://gbp-blm-egis.hub.arcgis.com/", "Who manages the land, BLM roads and trails with their limits, BLM camps and trailheads, outlines of BLM riding areas, BLM wilderness, townships and sections, tribal land.",
  "As is, not a legal record. BLM asks to be cited and to be told apart from any changes. Its Colorado land records are made for maps of 1:24,000 and smaller. Use here does not mean that BLM endorses this site.",
  "https://gis.blm.gov/arcgis/rest/services", "Bureau of Land Management", "December 24 to 26, 2026",
  ("gis.blm.gov", "www.blm.gov", "services1.arcgis.com/KbxwQRRfWyEYLgp4", "maps.publiclands.utah.gov"), THINNED, "conditions")
S("usgs", "national", "US Geological Survey: The National Map (trails, place names, waters)", "https://www.usgs.gov/programs/national-geospatial-program/national-map",
  "Trails, creeks, rivers, lakes, springs and the place names in Search.", "Public domain.",
  "https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map",
  "Map services and data available from U.S. Geological Survey, National Geospatial Program", "December 24 to 26, 2026",
  ("carto.nationalmap.gov", "hydro.nationalmap.gov"), THINNED)
S("mines", "national", "US Geological Survey: Mineral Resources Data System (MRDS)", "https://mrdata.usgs.gov/mrds/", "Old mines and prospects.", "Public domain.",
  "https://doi.org/10.3133/ds20",
  "Map services and data are available from the U.S. Geological Survey Mineral Resources Data System (MRDS), provided by the U.S. Geological Survey via https://doi.org/10.3133/ds20",
  "December 25 and 26, 2026", ("mrdata.usgs.gov", "services.arcgis.com/v01gqwM5QqNysAAi/Mineral_Resources_Data_System_MRDS_Compact_Version"), "Mineral occurrences without a mine or prospect, and gravel pits, are left out.")
S("wilderness", "national", "Wilderness Connect, University of Montana", "https://wilderness.net/", "Wilderness areas.",
  "Available for public use of any kind; a credit is requested.", item("52c7896cdfab4660a595e6f6a7ef0e4d"), "Wilderness Connect, University of Montana", "December 24 to 26, 2026",
  ("services1.arcgis.com/ERdCHt0sNM6dENSD",), "Lines simplified slightly.")
S("fires", "national", "National Interagency Fire Center: active fires and past wildfires", "https://data-nifc.opendata.arcgis.com/",
  "Active wildfires, and past burns of 100 acres or more since 1985.", "No warranty or liability. The past fire edges are meant for planning on a broad scale only.",
  item("e02b85c0ea784ce7bd8add7ae3d293d0"), "National Interagency Fire Center", "Active fires: live. Past fires: December 25 and 26, 2026",
  ("services3.arcgis.com/T4QMspbfLg3qTGWY", "data-nifc.opendata.arcgis.com", "inciweb.wildfire.gov"), "Past fires: lines simplified slightly, small fires left out.")
S("weather", "national", "National Weather Service and NOAA: forecasts, warnings, radar, snow depth", "https://www.weather.gov/",
  "“Weather and snow”, “Watch the weather” on the ski maps, the radar layer and “Snow depth” (National Operational Hydrologic Remote Sensing Center).",
  "Public domain. It may not be shown as anyone else's own work, or changed and then shown as official.", "https://www.weather.gov/disclaimer",
  "NOAA, National Weather Service; snow depth: NOAA NOHRSC", LIVE, ("www.weather.gov", "api.weather.gov", "forecast.weather.gov", "mapservices.weather.noaa.gov"))
S("snotel", "national", "USDA Natural Resources Conservation Service: SNOTEL snow stations", "https://www.nrcs.usda.gov/wps/portal/wcc/home/",
  "Snow depth and temperature at a station near a ski area.", "Public domain unless marked otherwise.", "https://www.usda.gov/policies-and-links",
  "U.S. Department of Agriculture", LIVE, ("wcc.sc.egov.usda.gov", "www.nrcs.usda.gov"))
S("compass", "national", "NOAA and the British Geological Survey: World Magnetic Model 2025", "https://www.ncei.noaa.gov/products/world-magnetic-model",
  "The compass: the difference between magnetic and true north.", "Public domain.", "https://doi.org/10.25921/aqfd-sd83",
  "NOAA NCEI Geomagnetic Modeling Team; British Geological Survey. 2024: World Magnetic Model 2025", "December 2026", (), "A simple curve fitted to the model for the area this map covers.")
S("cell", "national", "Federal Communications Commission: National Broadband Map", "https://broadbandmap.fcc.gov/", "Cell coverage, as AT&T, T-Mobile and Verizon report it (4G LTE).",
  "Its terms page opens only in a browser: see the site itself.", "https://broadbandmap.fcc.gov/", "FCC National Broadband Map", "Coverage as of June 30, 2026", ("broadbandmap.fcc.gov",),
  "Joined into larger blocks that are almost all covered.", "not stated")
S("census", "national", "US Census Bureau: TIGERweb", "https://tigerweb.geo.census.gov/", "State lines.", "Public domain. Use here does not mean that the Census Bureau endorses this site.",
  "https://www.census.gov/data/developers/about/terms-of-service.html", "US Census Bureau", "December 26, 2026", ("tigerweb.geo.census.gov",), "Lines simplified slightly.")
S("buildings", "national", "USA Structures: FEMA and Oak Ridge National Laboratory", "https://gis-fema.hub.arcgis.com/pages/usa-structures",
  "Building outlines in the 3D view of Granite, Oregon, some tall buildings in Albuquerque, Asheville, Boise, Colorado Springs, Denver, Knoxville, Las Vegas, Phoenix, Reno, Salt Lake City, Scottsdale, Spokane, Tempe and Tucson, and some buildings on the ski maps and in the main map's 3D view of the same ski areas.", "Creative Commons Attribution 4.0 (CC BY 4.0).", "https://creativecommons.org/licenses/by/4.0/",
  "Oak Ridge National Laboratory (ORNL); Federal Emergency Management Agency (FEMA) Geospatial Response Office", "December 25 to 28, 2026",
  ("services2.arcgis.com/FiaPA4ga0iQKduv3", "creativecommons.org"), "Heights, roof shapes and colors added; outlines with no roof in the height data left out.", "conditions")

# ---------- photos, topo maps and heights ----------
S("usgs-maps", "imagery", "US Geological Survey: The National Map (topo, imagery, elevation)", "https://www.usgs.gov/programs/national-geospatial-program/national-map",
  "The topo map, satellite pictures where nothing sharper is shown, and the steepness layer (3DEP).", "Public domain.",
  "https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map",
  "Map services and data available from U.S. Geological Survey, National Geospatial Program", LIVE,
  ("basemap.nationalmap.gov", "imagery.nationalmap.gov", "elevation.nationalmap.gov", "www.usgs.gov"))
S("usgs-lidar", "imagery", "US Geological Survey: 3D Elevation Program lidar", "https://www.usgs.gov/3d-elevation-program", "Heights and steps of the tall buildings in the 3D view of Knoxville (flown in 2016), Asheville and Reno (2017), Albuquerque and Colorado Springs (2018), Denver, Phoenix, Scottsdale and Tempe (2020), Tucson (2021), Las Vegas and Spokane (2022), Boise and Salt Lake City (2023). A few heights there come from OpenStreetMap or from a number of floors instead.",
  "Public domain.", "https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map",
  "Map services and data available from U.S. Geological Survey, National Geospatial Program", "December 27 and 28, 2026", ("tnmaccess.nationalmap.gov", "rockyweb.usgs.gov", "s3-us-west-2.amazonaws.com", "epqs.nationalmap.gov"),
  "Only the height of each roof above the ground is kept, for buildings of about 18 metres and more.")
S("naip", "imagery", "USDA National Agriculture Imagery Program (NAIP)", "https://planetarycomputer.microsoft.com/dataset/naip",
  "The sharp satellite photo outside Oregon, served by Microsoft Planetary Computer, with the US Geological Survey's copy (NAIP Plus) as backup.", "The photo is the work of a federal agency (USDA) and in the public domain. Microsoft's server has terms of its own.",
  "https://planetarycomputer.microsoft.com/terms", "USDA NAIP", LIVE, ("planetarycomputer.microsoft.com",))
S("osip", "imagery", "Oregon Statewide Imagery Program (OSIP) 2024", "https://imagery.oregonexplorer.info/", "The sharp satellite photo in Oregon.",
  NONE + " It says the service was made to give the public access.", None, "Oregon Statewide Imagery Program (OSIP), Oregon Imagery Framework Implementation Team", LIVE,
  ("imagery.oregonexplorer.info",), mark="not stated")
S("ada", "imagery", "Ada County imagery 2025, Ada County Highway District", item("61a1670545f0406ca0c0d813164f9c02"), "The closest photo around Boise.", NONE, None,
  "Ada County 2025, Ada County Highway District (ACHD), GeoTerra, Inc.", LIVE, ("gis.achdidaho.org",), mark="not stated")
S("terrain", "imagery", "Terrain Tiles by Mapzen, on AWS Open Data", "https://registry.opendata.aws/terrain-tiles/", "The heights in the 3D view, “Climb” and “Sun and shade”.",
  "Free to use with the credits of the elevation data in them.", "https://github.com/tilezen/joerd/blob/master/docs/attribution.md",
  "Mapzen. United States 3DEP (formerly NED) and global GMTED2010 and SRTM terrain data courtesy of the U.S. Geological Survey. "
  "Global ETOPO1 terrain data: U.S. National Oceanic and Atmospheric Administration. "
  "Canada terrain data contains information licensed under the Open Government Licence – Canada. "
  "Europe terrain data produced using Copernicus data and information funded by the European Union - EU-DEM layers.", LIVE, ("s3.amazonaws.com", "registry.opendata.aws"), mark="conditions")
S("dogami", "imagery", "Oregon Department of Geology and Mineral Industries: lidar", "https://www.oregon.gov/dogami/lidar/", "Heights and roof shapes of the buildings in Granite, Oregon.",
  NONE, None, "Oregon Department of Geology and Mineral Industries (DOGAMI)", "December 25, 2026 (flown in 2020)", ("gis.dogami.oregon.gov",), "Roof heights read from it.", "not stated")

# ---------- states ----------
S("odfw", "OR", "Oregon Department of Fish and Wildlife: hunting units, travel management areas, access areas", "https://myodfw.com/articles/maps",
  "The hunting layer in Oregon. For reference only: the regulations decide.", "The hunting unit boundaries may not be altered without its permission. The access areas have no limits on use.",
  "https://nrimp.dfw.state.or.us/arcgis/rest/services/ODFW_Admin/WildlifeManagementUnits/MapServer", "Oregon Department of Fish and Wildlife", "December 25 and 26, 2026", ("nrimp.dfw.state.or.us",),
  "Around Granite the hunting unit lines are the agency's own, point for point. Elsewhere in Oregon our copy still leaves out some points. Access and travel areas are simplified slightly.", "conditions")
S("oregon-boating", "OR", "Oregon State Marine Board: boating access sites", item("63176689a50541b8863b530b29f9ea36"), "Boat ramps and launches in Oregon.",
  "It asks to be cited, with any changes described. Use here does not mean that it endorses this site.", item("63176689a50541b8863b530b29f9ea36"), "Oregon State Marine Board (OSMB)", "December 25 and 26, 2026",
  ("services.arcgis.com/uUvqNMGPm7axC2dD/Boating_Access_Sites_OA",), "Only name, place and what is there are kept; joined with other lists of the same place.", "conditions")
S("oregon-lots", "OR", "Grant, Baker and Wallowa counties: tax lots", item("72293c1517c444e5930dcb9b77f03641"), "Property lines. The map gets their shape only, no owners and no lot numbers. Not a survey.", NONE, None,
  "Grant, Baker and Wallowa counties, Oregon", "December 24, 2026", ("services3.arcgis.com/e3KSI9Py4B7m3xu6", "services3.arcgis.com/QNL6ESLaMOiSE2DQ", "services8.arcgis.com/IMdJDKFYUN1k5T2P"),
  "Around Granite, lots were moved in blocks to fit the photo.", "not stated")
S("oregon-forestry", "OR", "Oregon Department of Forestry: State Forests recreation inventory", "https://www.oregon.gov/odf/recreation/pages/motorizedtrails.aspx", "Motor trails in the Tillamook State Forest.",
  AS_IS + " Closures are not in it: they are on the department's own page.", item("f2ebb90992334ea9b7f83cbde0b6942d"), "ODF State Forests GIS", "December 26, 2026", ("services.arcgis.com/uUvqNMGPm7axC2dD/Recreation_Inventory_Public_View",), THINNED, needs="tools/fetch_riding.py")
S("washington-dnr", "WA", "Washington Department of Natural Resources: public land, roads, recreation sites", "https://data-wadnr.opendata.arcgis.com/", "Land managers, state forest roads, camps and trailheads in Washington.",
  AS_IS, "https://gis.dnr.wa.gov/site3/rest/services", "Washington State Department of Natural Resources", "December 26, 2026", ("gis.dnr.wa.gov",), THINNED)
S("washington-trails", "WA", "Washington State Recreation and Conservation Office: trails database", item("a8e9bf1b77644e9bbff6996a27030f5a"), "Trails in Washington.",
  "Public information; not meant for finding your way.", item("a8e9bf1b77644e9bbff6996a27030f5a"), "Washington State Recreation and Conservation Office", "December 26, 2026", ("services2.arcgis.com/TGEC20q86HQAeMS6",), THINNED)
S("washington-wildlife", "WA", "Washington Department of Fish and Wildlife: game management units, water access", "https://wdfw.wa.gov/", "Hunting units and boat launches in Washington. The regulations decide.", NONE, None,
  "Washington Department of Fish and Wildlife", "December 26, 2026", ("geodataservices.wdfw.wa.gov",), "Lines simplified slightly.", "not stated")
S("washington-parks", "WA", "Washington State Parks: sno-parks and groomed snow trails", "https://parks.wa.gov/find-activity/activity-search/snowmobiling", "Sno-parks and groomed trails in Washington.", AS_IS,
  item("63cda07872cd4f5b9f18ddc89ede383e"), "Washington State Parks and Recreation Commission", "December 26, 2026", ("services5.arcgis.com/4LKAHwqnBooVDUlX",), "Lines simplified slightly.")
S("washington-parcels", "WA", "Washington counties, through the state's Current Parcels", item("2b603a599a0842a3b2284c04c8927f35"), "Property lines of about 10 acres or more, shape only. Not a survey.",
  "Open data, for any use.", item("2b603a599a0842a3b2284c04c8927f35"), "Washington State Geospatial Portal and the counties", "December 26, 2026", ("services.arcgis.com/jsIt88o09Q0r1j8h",), "Small parcels left out, lines simplified slightly.")
S("idaho-wildlife", "ID", "Idaho Fish and Game: game management units, motorized hunting rules, access sites", "https://data-idfggis.opendata.arcgis.com/", "The hunting layer and fishing and boating access in Idaho. The regulation booklet decides.",
  "For public use, for information only.", item("893e7c1df7c14e1c9744a6beadc3b3f8"), "Idaho Department of Fish and Game", "December 25 and 26, 2026", ("services.arcgis.com/FjJI5xHF2dUPVrgK", "gisportal-idfg.idaho.gov"), "Lines simplified slightly; dates taken from the 2026 booklet.")
S("idaho-parcels", "ID", "State of Idaho: Public Idaho Parcels", item("65a3f7c6d4ca404ba6ab677913953b35"), "Property lines of about 10 acres or more in the counties that share them, shape only. Not a survey.",
  "No warranty, and not for mailing lists (Idaho Code 74-120).", item("65a3f7c6d4ca404ba6ab677913953b35"), "State of Idaho and the counties", "December 25 and 26, 2026", ("services1.arcgis.com/CNPdEkvnGl65jCX8/Public_Idaho_Parcels_",), "Small parcels left out, lines simplified slightly, no owner fields taken.", "conditions")
S("idaho-parks", "ID", "Idaho Parks and Recreation: Idaho Recreation Trails", "https://trails.idaho.gov/", "Who may use a route in Idaho and when, closures and trailheads.",
  "For public use, never for sale and never behind a paywall, with credit and a link. They may change or withdraw it. These records are free on this site for everybody, always.",
  item("5a08280a853b41b69115a3fc0abbd2bc"), "Idaho Department of Parks and Recreation, trails.idaho.gov", "December 26, 2026", ("services1.arcgis.com/CNPdEkvnGl65jCX8/Idaho_Recreation_Trails", "trails.idaho.gov"), THINNED, "conditions", "tools/idaho_parks.py")
S("montana-library", "MT", "Montana State Library: cadastral records and land managers", "https://msl.mt.gov/geoinfo/msdi/cadastral/", "Property lines of about 10 acres or more, shape only, and who manages the land. Not a survey.",
  "For information only, not a survey, and not for mailing lists.", item("f161a98b347b4cf29d371a6d7697912a"), "Montana State Library", "December 25 and 26, 2026", ("services.arcgis.com/qnjIrwR8z5Izc0ij",), "Small parcels left out, lines simplified slightly, no owner fields taken.", "conditions")
S("montana-wildlife", "MT", "Montana Fish, Wildlife & Parks: hunting districts", "https://gis-mtfwp.hub.arcgis.com/", "The hunting layer in Montana. The regulations decide.",
  "It asks for a credit and for the date of the data.", item("d148ae5ae2374132b53b438b6c03264f"), "Montana Fish, Wildlife & Parks, 2026 and 2027 hunting districts", "Retrieved December 25, 2026", ("services3.arcgis.com/Cdxz8r11hT0MGzg1",), "Lines simplified slightly.", "conditions")
S("wyoming-wildlife", "WY", "Wyoming Game and Fish Department: deer hunt areas, public access areas", "https://wgfd.wyo.gov/", "The hunting layer in Wyoming, hidden when you zoom in close.",
  "Not to be used at a scale larger than 1:100,000; the regulations decide.", item("0a8fd0553990444b8e07463ab511c062"), "Wyoming Game and Fish Department", "December 26, 2026 (hunt areas of 2026, access areas of 2024)", ("services6.arcgis.com/cWzdqIyxbijuhPLw",), "Lines simplified slightly.", "conditions")
S("wyoming-snow", "WY", "Wyoming State Trails, published by the Bridger-Teton avalanche center (US Forest Service)", item("f14c849c082a4c768fe089ed64d27339"), "Snowmobile trails in Wyoming.",
  "No warranty, not a legal document.", item("f14c849c082a4c768fe089ed64d27339"), "Wyoming State Trails", "December 26, 2026 (winter 2020-21)", ("services1.arcgis.com/gGHDlz6USftL5Pau",), "Lines simplified slightly.")
S("phoenix-parks", "AZ", "City of Phoenix: park boundaries", "https://www.phoenixopendata.com/", "The outlines and names of the city’s parks and preserves, such as Camelback Mountain, Piestewa Peak and South Mountain.",
  "Creative Commons Attribution.", "https://www.phoenixopendata.com/", "City of Phoenix, Parks Boundaries, CC BY, changed", "December 27, 2026", ("maps.phoenix.gov",), "Golf courses and parks under 10 acres left out, lines simplified slightly, cut out of the land records.")
S("arizona-parks", "AZ", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "The outlines and names of county and other city parks in Arizona.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly. Many outlines are from 2005: newer park land is missing.")
S("nevada-wildlife", "NV", "Nevada Department of Wildlife: hunt units", "https://www.ndow.org/", "The hunting layer in Nevada. The regulations decide.", "Public information, without restrictions.",
  item("63f5d9da297f4422a646cd8bdf8cd9a5"), "Nevada Department of Wildlife", "December 25, 2026", ("services.arcgis.com/RyxlXSfFi87rAosq",), "Lines simplified slightly.")
S("douglas-nv", "NV", "Douglas County, Nevada: parcels", item("9d41129c4d1e467291a1e3145fed296d"), "Property lines of about 10 acres or more outside towns, shape only. Not a survey.",
  "Open data, “a public service for informational purposes only”, no warranty.", item("9d41129c4d1e467291a1e3145fed296d"), "Douglas County, Nevada", "December 27, 2026", ("gisservices.douglasnv.us",), "Small parcels and those in towns left out, lines simplified slightly, no owner fields taken.", needs="tools/nevada.py")
S("humboldt-nv", "NV", "Humboldt County, Nevada: parcels", item("0240524ede3e4fd1a5fb46862dc5af68"), "Property lines of about 10 acres or more outside towns, shape only. Not a survey.",
  "“Provided 'as is' without warranty of accuracy, timeliness or completeness.”", item("0240524ede3e4fd1a5fb46862dc5af68"), "Humboldt County, Nevada", "December 27, 2026", ("services7.arcgis.com/cbx6hozJyAREK9DB",), "Small parcels and those in towns left out, lines simplified slightly, no owner fields taken.", needs="tools/nevada.py")
S("pershing-nv", "NV", "Pershing County, Nevada: parcels", item("ba70b3d86f5e4bbeb7582591f3dde16a"), "Property lines of about 10 acres or more outside towns, shape only. Not a survey.",
  "“There are no special use restrictions on this information.”", item("ba70b3d86f5e4bbeb7582591f3dde16a"), "Pershing County, NV Assessor's Office", "December 27, 2026", ("services9.arcgis.com/qOD0sKAJC4zVpWPR",), "Small parcels and those in towns left out, lines simplified slightly, no owner fields taken.", needs="tools/nevada.py")
S("lander-nv", "NV", "Lander County, Nevada: parcels (data of 2023)", item("5086c0444f4e4dd7bc5f4d02cd046055"), "Property lines of about 10 acres or more outside towns, as the county had them in 2023, shape only. Not a survey.",
  "The county states no terms.", None, "Lander County, Nevada", "December 27, 2026", ("services9.arcgis.com/pO52tJVU1A7DeQKH",), "Small parcels and those in towns left out, lines simplified slightly, no owner fields taken.", "not stated", "tools/nevada.py")
S("utah-ugrc", "UT", "Utah Geospatial Resource Center (UGRC): trails, trailheads, boat ramps, parcels", "https://gis.utah.gov/products/sgid/", "Trails, trailheads, boat ramps, and property lines of about 10 acres or more in Utah.",
  "Creative Commons Attribution 4.0 (CC BY 4.0).", "https://creativecommons.org/licenses/by/4.0/", "Utah Geospatial Resource Center (UGRC)", "December 26, 2026", ("services1.arcgis.com/99lidPhWCzftIe9K",), "Small parcels left out, no owner fields taken. " + THINNED, "conditions")
S("utah-land", "UT", "Utah Trust Lands Administration: land ownership", "https://trustlands.utah.gov/", "Who manages the land in Utah.", "For reference only.", "https://gis.trustlands.utah.gov/", "Utah Trust Lands Administration", "December 26, 2026", ("gis.trustlands.utah.gov",), "Lines simplified slightly.")
S("utah-wildlife", "UT", "Utah Division of Wildlife Resources and Utah State Parks: deer units, access areas, snowmobile trailheads", "https://wildlife.utah.gov/", "The hunting layer and the snowmobile trailheads in Utah. The guidebook decides.",
  "For reference only, as is.", item("e08bbe6e3a2d4144914bc59a15ac7d15"), "Utah Division of Wildlife Resources; Utah State Parks", "December 26, 2026", ("services.arcgis.com/ZzrwjTRez6FJiOq4", "stateparks.utah.gov"), "Lines simplified slightly.")
S("colorado-wildlife", "CO", "Colorado Parks and Wildlife: big game units, access areas, state park trails, boat ramps", item("168fccb0583f42f1afe57de6c9ce846d"), "The hunting layer, state park trails and boat ramps in Colorado. The brochure decides.",
  "Made for giving its data to the public, as is. The state's separate trail list, COTREX, is not used here: its terms do not allow it.", item("168fccb0583f42f1afe57de6c9ce846d"), "Colorado Parks and Wildlife", "Edition of November 5, 2026", ("services5.arcgis.com/ttNGmDvKQA7oeDQ3",), "Lines simplified slightly.")
S("dunes-orders", "OR", "Siuslaw National Forest and a federal court: riding hours and closed places at the Oregon Dunes", "https://www.fs.usda.gov/r06/siuslaw/alerts/oregon-dunes-middle-riding-area-curfew",
  "No motor vehicles from sunset to sunrise in the three riding areas, and two closed places in the Middle Riding Area, said in words: no outline was found.",
  "Facts from public orders. The Forest Service’s orders 06-12-04-26-13 and 06-12-04-26-14 were read on the forest’s own pages; the court’s interim order of December 22, 2026 (6:24-cv-00930-AA) was read in full in a copy put online by a party to the case.",
  "https://biologicaldiversity.org/programs/carnivore-conservation/pdfs/154.-Op-and-Order-on-Inj.-Relief.pdf", "Siuslaw National Forest; US District Court, District of Oregon", "December 27, 2026", ("www.fs.usda.gov/r06/siuslaw", "biologicaldiversity.org"), "Typed in by hand, in our own words.", "conditions", "layers/permits.json")
S("riding-seasons", "national", "Forest Service pages: riding seasons, hours and orders of single riding areas", "https://www.fs.usda.gov/r06/mthood/recreation/mccubbins-gulch-ohv",
  "Sand Lake, North and South Millican, McCubbins Gulch, Prospect, Little Rattlesnake, Indian Creek (Oregon and Washington); Interface, the Mendocino trails and the closures of the Angeles forest (California); Badin Lake, Max Patch and the winter closures of forest roads (North Carolina); West Fork Trail and Fossil Creek (Arizona); Wolf Pen Gap (Arkansas); Sam Houston (Texas); the Boundary Waters closure (Minnesota).",
  "Facts from public orders and pages, each read in full on the forest’s own page. The signed order and the signs decide.",
  None, "USDA Forest Service", "December 27, 2026", ("www.fs.usda.gov/r06", "www.fs.usda.gov/r05", "www.fs.usda.gov/r08", "www.fs.usda.gov/r03", "www.fs.usda.gov/r09", "www.fs.usda.gov/sites"), "Typed in by hand, in our own words; each entry links its page. The Boundary Waters edges are traced by hand from the order’s map.", "not stated", "layers/permits.json")
S("california-riding-parks", "CA", "California State Parks and BLM: hours and closures of riding areas", "https://ohv.parks.ca.gov/?page_id=1179",
  "Hollister Hills, Hungry Valley, Carnegie, Prairie City, Clay Pit, Heber Dunes; Cement Flats and Osborne Overlook at the Imperial Sand Dunes; Walters Camp Road; the race closure of Johnson Valley.",
  "Facts from public orders and pages, each read in full on the agency’s own page or in its signed order. The order and the signs decide.",
  None, "California State Parks; Bureau of Land Management", "December 27, 2026", ("ohv.parks.ca.gov", "www.blm.gov/sites"), "Typed in by hand, in our own words; each entry links its page. Lists that change from day to day are linked, not copied.", "not stated", "layers/permits.json")
S("great-lakes-seasons", "national", "Michigan and Minnesota DNR: seasons of off-road riding areas and trails", "https://www.dnr.state.mn.us/ohv/closures.html",
  "Silver Lake ORV Area (Michigan): season, hours and permits. Minnesota: that its trails close for part of the year, with a link to the state’s own list of closed trails.",
  "Facts from the states’ public pages, in our own words. The states’ pages and the signs decide.",
  None, "Michigan Department of Natural Resources; Minnesota Department of Natural Resources", "December 27, 2026", ("www.michigan.gov/dnr", "www.dnr.state.mn.us/ohv"), "Typed in by hand; each entry links its page. Minnesota’s list changes from day to day, so it is linked, not copied.", "not stated", "layers/permits.json")
S("nevada-parks", "national", "Red Rock Canyon (BLM) and Valley of Fire (Nevada State Parks), Nevada: seasons, hours and timed entry", "https://parks.nv.gov/parks/valley-of-fire",
  "When the scenic drive needs a reservation, the yearly closures of Valley of Fire and its hot-weather trail closures.", "Facts from public pages, in our own words. The agencies’ pages and the signs decide.",
  None, "Bureau of Land Management; Nevada Division of State Parks", "December 27, 2026", ("parks.nv.gov",), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("caltrans", "national", "California Department of Transportation: highway conditions", "https://roads.dot.ca.gov/",
  "Which mountain highways are closed for the winter or for repairs (Tioga, Sonora and Ebbetts passes, Angeles Crest and others).", "Facts from the state’s public pages, in our own words. The state’s page and the signs decide.",
  None, "California Department of Transportation (Caltrans)", "December 27, 2026", ("roads.dot.ca.gov",), "Typed in by hand; each entry links its page. Roads close and reopen from day to day.", "not stated", "layers/permits.json")
S("adot", "national", "Arizona Department of Transportation: winter closures of highways", "https://azdot.gov/news/seasonal-closures-arizona-high-country-highways-begin-soon",
  "The winter closure dates of the road to the North Rim, the Swift Trail and the Big Lake highways.", "Facts from the state’s public notice, in our own words. The state’s page and the signs decide.",
  None, "Arizona Department of Transportation", "December 27, 2026", ("azdot.gov",), "Typed in by hand; each entry links the notice.", "not stated", "layers/permits.json")
S("wyoming-habitat", "WY", "Wyoming Game and Fish Department: seasonal closures of wildlife habitat management areas", "https://wgfd.wyo.gov/news-events/seasonal-closures-commission-owned-and-operated-lands-are-approaching",
  "Which wildlife habitat areas are closed in winter, for whom and on which days, and where they lie.", "Closing days: facts from the department’s list of November 12, 2026 and its page of each area, in our own words. Outlines: its layer WildlifeHabitatManagementAreaBoundaries, "
  "given as is, without any warranty, not a legal document and not to be used at a scale larger than 1:100,000. The department’s pages and the signs decide.",
  "https://www.arcgis.com/home/item.html?id=6e7cb62dfe31482d88a8dd92d9ee0cea", "Wyoming Game and Fish Department, State of Wyoming", "December 28, 2026", ("wgfd.wyo.gov/news-events", "wgfd.wyo.gov/Public-Access", "services6.arcgis.com/cWzdqIyxbijuhPLw"),
  "Closing days typed in by hand; each entry links the page of its area. Outlines simplified to about 10 m, two of them cut at the road that ends the closed part.", "conditions", "layers/permits.json")
S("idaho-wmas", "ID", "Idaho Fish and Game: wildlife management areas and their closing days", "https://idfg.idaho.gov/visit/wma",
  "Which wildlife management areas are closed in part, or closed to vehicles, on which days, and where they lie.", "Facts from the department’s page of each area, in our own words. Outlines: its layer Wildlife Management Areas, a best representation only, "
  "without warranty or liability. The department’s pages and the signs decide.",
  item("f76bc8bcfc9c4c81ae44b23a40c65650"), "Idaho Department of Fish and Game", "December 28, 2026", ("idfg.idaho.gov", "services.arcgis.com/FjJI5xHF2dUPVrgK/arcgis/rest/services/WildlifeManagementAreas"),
  "Closing days typed in by hand. Outlines simplified to about 10 m; one is cut at the road that ends the closed part.", "conditions", "tools/wildlife_areas.py")
S("montana-wmas", "MT", "Montana Fish, Wildlife & Parks: wildlife management areas and their closing days", "https://fwp.mt.gov/conservation/wildlife-management-areas",
  "Which wildlife management areas are closed in winter, on which days, and where they lie.", "Closing days: facts from the department’s chart and public use rules, in our own words. Outlines: its layer Wildlife Management Areas, "
  "for public use, as is and without warranty; it asks for a credit and for the date of the data. The department’s pages and the signs decide.",
  item("a832efc4e3de4f07a60442ad7327fd74"), "Montana Fish, Wildlife & Parks, data of December 8, 2026", "December 28, 2026", ("fwp.mt.gov/conservation", "fwp.mt.gov/binaries", "services3.arcgis.com/Cdxz8r11hT0MGzg1/arcgis/rest/services/FWPLND_WMA"),
  "Closing days typed in by hand. Outlines simplified to about 10 m, one of them cut at the road that ends the closed part.", "conditions", "tools/wildlife_areas.py")
S("utah-wmas", "UT", "Utah Division of Wildlife Resources: wildlife management areas and their closing days", "https://wildlife.utah.gov/wmas",
  "Which wildlife management areas are closed in winter, for whom and on which days, and where they lie.", "Facts from the division’s page and its list Public Access Properties, in our own words; outlines from the same list. The division gives no warranty and takes no liability for this data. "
  "Its pages and the signs decide.",
  item("534066d39f4e4cf9bf0d263a078a20d3"), "Utah Division of Wildlife Resources", "December 28, 2026 (list of November 12, 2026)", ("wildlife.utah.gov/wmas", "services.arcgis.com/ZzrwjTRez6FJiOq4"),
  "Closing days typed in by hand. Outlines simplified to about 10 m.", "conditions", "tools/wildlife_areas.py")
S("hatfield-mccoy-rules", "national", "Hatfield-McCoy Trails, West Virginia: trail rules", "https://trailsheaven.com/about-the-trails/trail-rules-regulations/",
  "Permit, hours, age and safety rules, and which systems take full-size vehicles.", "Facts from the trail authority’s public page, in our own words. Its page and the signs decide.",
  None, "Hatfield-McCoy Regional Recreation Authority", "December 27, 2026", ("trailsheaven.com",), "Typed in by hand; the entry links the page.", "not stated", "layers/permits.json")
S("state-ohv-law", "national", "Twelve states on off-highway vehicles: Alabama, Arkansas, the District of Columbia, Georgia, Maryland, Massachusetts, Mississippi, New Jersey, Tennessee, Virginia, West Virginia, Wyoming", "https://law.lis.virginia.gov/vacode/title46.2/chapter8/section46.2-915.1/",
  "One sentence each on what the state asks of an off-highway vehicle.", "Facts from the states’ laws and public pages, in our own words. The law and the state’s own page decide.",
  None, "The legislatures and motor vehicle, police and natural resources departments of these states, each named in the popup", "December 28, 2026",
  ("www.alea.gov", "www.outdooralabama.com", "www.dfa.arkansas.gov", "arkleg.state.ar.us", "code.dccouncil.gov", "dor.georgia.gov", "malegislature.gov", "dnr.maryland.gov", "billstatus.ls.state.ms.us", "www.nj.gov", "publications.tnsosfiles.com", "law.lis.virginia.gov", "dmv.wv.gov", "code.wvlegislature.gov", "wyoleg.gov"),
  "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("ontario-orv", "national", "Government of Ontario: driving an off-road vehicle", "https://www.ontario.ca/page/driving-road-vehicle-orv", "One sentence on what the province asks of an off-road vehicle.",
  "Facts from the public page, in our own words. The law and the page decide.", None, "Government of Ontario", "December 28, 2026", ("www.ontario.ca/page/driving-road-vehicle-orv",), "Typed in by hand; the popup links the page.", "not stated", "js/ontario.js")
S("south-dakota-parks", "national", "South Dakota Game, Fish and Parks: Custer State Park, the Mickelson Trail and Bear Butte", "https://gfp.sd.gov/parks/", "Entrance licenses, trail passes, rules, the winter closure of Needles Highway and the works on the Mickelson Trail.",
  "The state's website lets anyone view, copy or pass on its information for personal or informational use. No warranty.", "https://gfp.sd.gov/disclaimer/", "South Dakota Game, Fish and Parks", "December 28, 2026", ("gfp.sd.gov/parks/detail", "gfp.sd.gov/csp-scenic-drives"), "Typed in by hand; each entry links its page.", "conditions", "layers/permits.json")
S("riding-parks-east", "national", "Spearhead Trails and Breaks Interstate Park, Virginia; Windrock Park, Tennessee", "https://www.spearheadtrails.com/pages/trail-closures",
  "Permits, hours, rules and closed parts of these riding trails.", "Facts from their public pages, in our own words. Their pages and the signs decide.",
  None, "Southwest Regional Recreation Authority; Breaks Interstate Park; Windrock Park", "December 28, 2026", ("www.spearheadtrails.com", "www.breakspark.com"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("parks-east", "national", "Georgia State Parks; Roanoke County, Virginia; City of Boise", "https://gastateparks.org/parkpass",
  "Parking fees, the shuttle to McAfee Knob, and the winter closure of 8th Street above Boise.", "Facts from public pages, in our own words. Their pages and the signs decide.",
  None, "Georgia Department of Natural Resources; Roanoke County; City of Boise", "December 28, 2026", ("gastateparks.org", "www.roanokecountyva.gov", "www.cityofboise.org"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("burning-rock", "national", "Burning Rock Off-Road Park, West Virginia: its own page", "https://burningrockwv.com/",
  "That this private park paused operations. Whose the numbered trails there are is our reading: no record says it.", "A fact from the park’s public page, in our own words. Ask the park.",
  None, "Burning Rock Off-Road Park", "December 28, 2026", ("burningrockwv.com",), "Typed in by hand; the entry links the page.", "not stated", "layers/permits.json")
S("la-county-parks", "national", "Los Angeles County Parks, California: Eaton Canyon", "https://parks.lacounty.gov/eaton-canyon-natural-area-and-nature-center/",
  "That the natural area is closed after the Eaton Fire.", "A fact from the county’s public page, in our own words. Its page and the signs decide.",
  None, "Los Angeles County Department of Parks and Recreation", "December 27, 2026", ("parks.lacounty.gov",), "Typed in by hand; the entry links the page.", "not stated", "layers/permits.json")
S("hike-hours", "national", "Washington DNR and the City of Colorado Springs: parking passes and hours of well-known hikes", "https://dnr.wa.gov/natural-areas/natural-resources-conservation-areas/mount-si-natural-resources-conservation-area",
  "Rattlesnake Ledge, Mount Si, Mailbox Peak, Granite Creek Connector; Garden of the Gods.", "Facts from public pages, in our own words. The agencies’ pages and the signs decide.",
  None, "Washington State Department of Natural Resources; Garden of the Gods, Colorado Springs", "December 27, 2026", ("dnr.wa.gov/natural-areas", "gardenofgods.com"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("state-park-closures", "national", "State parks of Arizona, California, Colorado, New Mexico, North Carolina, Texas and Washington: closures", "https://parks.wa.gov/find-activities/winter-schedule",
  "Which trails, roads and whole parks were closed on the day the page was read, such as Red Rock (Arizona), Torrey Pines (California) and Snoqualmie Tunnel (Washington).",
  "Facts from the states’ public pages, in our own words: no text and no pictures were copied. Texas asks to be linked and named. The parks’ pages and the signs decide.",
  None, "Arizona State Parks and Trails; California State Parks; Colorado Parks and Wildlife; New Mexico State Parks; North Carolina State Parks; Texas Parks and Wildlife Department; Washington State Parks", "December 28, 2026",
  ("azstateparks.com", "www.parks.ca.gov", "cpw.state.co.us/state-parks", "wwwapps.emnrd.nm.gov", "www.ncparks.gov", "tpwd.texas.gov/state-parks", "parks.wa.gov"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("state-forest-closures", "national", "State forests of Washington and state endowment land in Idaho: closed trails", "https://dnr.wa.gov/forest-and-trust-lands/capitol-state-forest",
  "Trails and roads closed for logging or damage, and the winter season of motor trails: Capitol, Yacolt Burn and Tahuya state forests, Walker Valley, and the Steamboat trailhead near Idaho City.",
  "Facts from the states’ public pages, in our own words: no text and no pictures were copied. The states’ pages and the signs decide.",
  None, "Washington State Department of Natural Resources; Idaho Department of Lands", "December 28, 2026", ("dnr.wa.gov/forest-and-trust-lands", "www.idl.idaho.gov", "content.govdelivery.com/attachments/IDLANDS"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("state-closures-east", "national", "State forests and parks of Ohio, Pennsylvania, Vermont and Virginia: closures", "https://ohiodnr.gov/go-and-do/plan-a-visit/find-a-property/hocking-state-forest",
  "The winter closure of bridle trails in Ohio’s state forests, the season of the Maple Run ATV trails, the road through Smugglers’ Notch and the days Claytor Lake State Park is closed.",
  "Facts from the states’ public pages, in our own words: no text and no pictures were copied. The states’ pages and the signs decide.",
  None, "Ohio Department of Natural Resources; Pennsylvania Department of Conservation and Natural Resources; Vermont State Parks; Virginia Department of Conservation and Recreation", "December 28, 2026",
  ("ohiodnr.gov/go-and-do", "www.pa.gov/agencies/dcnr", "www.vtstateparks.com", "www.dcr.virginia.gov/state-parks"), "Typed in by hand; each entry links its page.", "not stated", "layers/permits.json")
S("baxter-roads", "national", "Baxter State Park: roads closed for the season", "https://baxterstatepark.org/2026/12/09/all-park-roads-are-closed-to-vehicular-traffic-for-the-season/",
  "That the roads of Baxter State Park are closed to vehicles for the season.", "Facts from the park’s public page, in our own words. The park’s page and the signs decide.",
  None, "Baxter State Park", "December 28, 2026", ("baxterstatepark.org/2026",), "Typed in by hand; the entry links its page.", "not stated", "layers/permits.json")
S("blm-closures-colorado", "CO", "BLM Colorado: seasonal closures", "https://www.blm.gov/programs/recreation/recreation-activities/colorado/closures",
  "The ground BLM closes in winter and spring, such as Grandview Ridge at Durango, Jumbo Mountain at Paonia and The Crown at Carbondale, with its days.",
  "As is, with no warranty. BLM asks to be cited and to be told apart from any changes. Use here does not mean that BLM endorses this site. BLM's own pages and signs decide.",
  "https://gis.blm.gov/coarcgis/rest/services/recreation/BLM_CO_Seasonal_Closures/MapServer", "Bureau of Land Management, Colorado", "December 28, 2026",
  ("gis.blm.gov/coarcgis/rest/services/recreation", "www.blm.gov/programs/recreation"), "Outlines made simpler (by about 40 m, in the Gunnison Basin about 150 m); the words are ours; days from the office pages where these differ.", "conditions", "layers/permits.json")
S("state-roads", "national", "State road departments and counties: winter closures of mountain roads", "https://wsdot.wa.gov/travel/roads-bridges/mountain-passes",
  "Which mountain highways are closed for the winter in Washington, Utah, Colorado, Montana and Wyoming, and some county roads there, in Oregon and in California.",
  "Facts from public pages, in our own words. The road department’s page and the signs decide.", None,
  "Washington State, Utah, Colorado, Montana and Wyoming Departments of Transportation; the counties named in each popup", "December 28, 2026",
  ("wsdot.wa.gov", "udottraffic.utah.gov", "connect.udot.utah.gov", "www.codot.gov", "www.mdt.mt.gov", "dot.state.wy.us", "www.inyocounty.us"),
  "Typed in by hand; each entry links its page. Roads close and reopen from day to day.", "not stated", "layers/permits.json")
S("colorado-wildlife-areas", "CO", "Colorado Parks and Wildlife: closures of state wildlife areas", "https://cpw.state.co.us/", "When state wildlife areas in Colorado are closed to the public, and which roads and trails in them the trip planner leaves out.",
  "Facts from the state’s regulation W-9, in our own words. Outlines: its layer of properties with public access, made for giving its data to the public, as is. The regulations and the signs decide.", None, "Colorado Parks and Wildlife", "December 28, 2026 (outlines of November 5, 2026)", ("cpw.state.co.us",),
  "Closing days typed in by hand; each entry links the page of the regulation. Outlines simplified to about 10 m.", "not stated", "layers/permits.json")
S("county-passes", "CO", "San Miguel, San Juan and Gunnison counties: mountain passes", "https://www.sanmiguelcountyco.gov/406/Pass-Conditions",
  "Winter closures of Imogene, Black Bear, Ophir, Engineer, Cinnamon and Corkscrew passes, Last Dollar Road, San Juan County’s backcountry roads, and Kebler and Cottonwood passes.",
  "Facts read on the counties’ pages; no terms for such use were found. San Juan County’s list (sanjuancounty.colorado.gov/road) was read on December 27, 2026, Gunnison County’s (www.gunnisoncounty.org) and Chaffee County’s (www.chaffeecounty.org) on December 28.",
  "https://www.sanmiguelcountyco.gov/406/Pass-Conditions", "San Miguel County, Colorado; San Juan County, Colorado; Gunnison County, Colorado; Chaffee County, Colorado", "December 27 and 28, 2026", ("www.sanmiguelcountyco.gov", "sanjuancounty.colorado.gov", "www.gunnisoncounty.org", "www.chaffeecounty.org"), "Typed in by hand and joined to the road lines of the Forest Service, BLM and OpenStreetMap; the county’s border is from the US Census Bureau.", "conditions", "tools/county_closures.py")
S("colorado-parcels", "CO", "State of Colorado: Public parcels", "https://gis.colorado.gov/public/rest/services/Address_and_Parcel", "Property lines of about 10 acres or more, shape only. Not a survey.",
  "“Resale of this data is strictly forbidden.” The credit has to carry the date and the address.", "https://gis.colorado.gov/public/rest/services/Address_and_Parcel",
  "State of Colorado Public parcels, accessed on December 26, 2026 from https://gis.colorado.gov/public/rest/services/Address_and_Parcel", "December 26, 2026", ("gis.colorado.gov",), "Small parcels left out, lines simplified slightly, no owner fields taken.", "conditions")
S("west-mojave-closure", "CA", "US Fish and Wildlife Service: critical habitat; San Bernardino County Public Works: its roads in the West Mojave", item("794de45b9d774d21aed3bf9b5313ee24"),
  "The outline of the ground in the West Mojave where a court order closes BLM's routes to off-highway recreation, and the county roads that stay open there. BLM's own maps decide.",
  "The habitat is a federal record, for general reference. The county's list of roads states no licence or terms of use.", item("6e6bee0850db49489f9bdb54384fe8e8"),
  "U.S. Fish and Wildlife Service; San Bernardino County", "December 28, 2026", ("services.arcgis.com/ZZ0KZXZVmgB1v555", "services.arcgis.com/QVENGdaPbd4LUkLV"),
  "Cut to BLM's land in its West Mojave plan, open riding areas left out, lines simplified by about 12 m.", "not stated", "tools/west_mojave.py")
S("california-land", "CA", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in California.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 26, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.")
S("california-wildlife", "CA", "California Department of Fish and Wildlife: deer zones (ds342), public access lands (ds3077)", "https://wildlife.ca.gov/Data/BIOS", "The hunting layer in California. The regulations decide.",
  "Creative Commons Attribution 4.0 (CC BY 4.0). The deer zones were drawn for a scale of 1:4,000,000: only roughly right.", "https://creativecommons.org/licenses/by/4.0/",
  "Deer Hunt Zones [ds342], Kristi Cripe, California Department of Fish and Wildlife, 2014; public access lands [ds3077], Alison Nevins, California Department of Fish and Wildlife, 2026. Both from the Biogeographic Information and Observation System (BIOS), retrieved December 26, 2026",
  "December 26, 2026", ("services2.arcgis.com/Uq9r85Potqm3MfRV",), "Lines simplified slightly.", "conditions")
S("fort-ord", "CA", "U.S. Army: Fort Ord Cleanup Open Data", "https://fort-ord-cleanup-open-data-cespk.hub.arcgis.com/",
  "Where the impact area, Unit A and the national monument at Fort Ord lie, for the notes about closed ground and old munitions. The Army's signs and fences decide.",
  "No terms stated. A work of the US government.", None, "U.S. Army, Fort Ord Cleanup", "December 28, 2026", ("maps.fodis.net", "fort-ord-cleanup-open-data-cespk.hub.arcgis.com"),
  "Outlines turned into small boxes that lie inside them: only roughly right, and the notes say so.", "not stated")
S("california-snow", "CA", "California State Parks: sno-parks", "https://ohv.parks.ca.gov/?page_id=1233", "Names and places of the 2025 sno-parks, typed from its list.", "The site is under copyright, all rights reserved. Only facts were taken: no text and no pictures.",
  "https://ohv.parks.ca.gov/?page_id=1233", "California State Parks, Off-Highway Motor Vehicle Recreation Division", "December 26, 2026 (2025 list)", ())
S("nevada-county", "CA", "Nevada County, California: parcels", item("8f06e50a475c417bb4b39a47c4811cae"), "Property lines of about 10 acres or more, shape only. Not a survey.", "Creative Commons Attribution 4.0 (CC BY 4.0).",
  "https://creativecommons.org/licenses/by/4.0/", "County of Nevada, California", "December 26, 2026", ("maps.nevadacountyca.gov",), "Small parcels left out, lines simplified slightly.", "conditions")
S("mono-county", "CA", "Mono County, California: parcels", item("d2af6617c12e4c769ddb1e1c4c3f3fe2"), "Property lines of about 10 acres or more, shape only. Not a survey.",
  "Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0). Our changed copy of these lines is offered under the same license.", "https://creativecommons.org/licenses/by-sa/4.0/",
  "GIS data derived, modified, reduced, and/or processed from Mono County source data, available at http://gis.mono.ca.gov. Copyright Mono County 2012.", "December 26, 2026", ("gis.mono.ca.gov",), "Small parcels left out, lines simplified slightly.", "conditions")
S("el-dorado", "CA", "El Dorado County, California: Rubicon Trail", "https://www.eldoradocounty.ca.gov/Land-Use/Parks-Trails/Rubicon-Trail/Information-to-the-Rubicon-Trail", "The line of the Rubicon Trail.", NONE, None,
  "El Dorado County, California", "December 26, 2026", ("services.arcgis.com/UHg8l1wC48WQyDSO",), THINNED, "not stated", "tools/fetch_riding.py")
S("arizona-state", "AZ", "Arizona: State Parks and Trails (Trails of Arizona), State Land Department, Navajo County", "https://azstateparks.com/", "Trails, who manages the land (through BLM), and property lines in Navajo County.",
  "Trails: as is, cite the agency. Navajo County parcels: CC BY 4.0.", item("93cfac76378f4e66b6a0616718a41e32"), "Arizona State Parks and Trails; Arizona State Land Department (ALRIS), BLM; Navajo County", "December 26, 2026",
  ("services2.arcgis.com/gdcQ6sUWKP8qwBmV", "services.arcgis.com/cghC2lEIpJ2TRrs5"), THINNED, "conditions", "tools/arizona.py")
S("new-mexico-state", "NM", "New Mexico: Department of Wildlife (units, access areas, ramps), State Parks", "https://wildlife.dgf.nm.gov/", "The hunting layer, boat ramps, state parks and their trails in New Mexico.",
  "Wildlife layers: for general location only. State Parks: it states no terms.", item("192f3a7b478f4cee83741d7f5b5c7379"), "New Mexico Department of Wildlife; New Mexico State Parks (EMNRD)", "December 26, 2026",
  ("services2.arcgis.com/CjbW1bVhK4dB3WOa", "gis.emnrd.nm.gov"), THINNED, "not stated", "tools/new_mexico.py")
S("tribal-parks-refuges", "national", "Bureau of Indian Affairs, National Park Service, US Fish and Wildlife Service: land boundaries", "https://biamaps.geoplatform.gov/server/rest/services/DivLTR/BIA_AIAN_National_LAR/MapServer",
  "Tribal land, national parks and wildlife refuges in New Mexico; tribal land in the south of Florida.", "For reference only, no liability (from the agency’s item page as read on December 26, 2026; that page is gone).", None, "Bureau of Indian Affairs; National Park Service; U.S. Fish and Wildlife Service", "December 26, 2026",
  ("biamaps.geoplatform.gov", "services.arcgis.com/QVENGdaPbd4LUkLV", "services1.arcgis.com/fBc8EJBxQRMcHlei"), "Lines simplified slightly.", "allowed", "tools/new_mexico.py")

# South Dakota and the East: shown once their tools are here.
S("south-dakota-state", "SD", "South Dakota Game, Fish and Parks: public land, park trails, boat ramps, snowmobile parking", "https://gfp.sd.gov/", "Who manages the land, state park trails, boat ramps and snowmobile parking in South Dakota.",
  "The state's website lets anyone view, copy or pass on its information for personal or informational use. No warranty.", "https://gfp.sd.gov/disclaimer/", "South Dakota Game, Fish and Parks", "December 26, 2026",
  ("ert.gfp.sd.gov", "services.arcgis.com/jWPBXspaQsJStWX8"), THINNED, "conditions", "tools/south_dakota.py")
S("new-hampshire-state", "NH", "New Hampshire Fish and Game Department and NH GRANIT: public land, trails, hunting units, water access", item("1de57c4fdac1464f940e543631140ab5"), "Land, trails, wildlife areas, hunting units and boat launches in New Hampshire. The words on the snowmobile season come from New Hampshire State Parks. The Hunting Digest decides.",
  "For information and general planning only, not for navigation or legal use.", item("1de57c4fdac1464f940e543631140ab5"), "NH Fish and Game Department, NH GRANIT and contributing agencies", "December 26, 2026", ("services8.arcgis.com/hg1B9Egwk1I5p300", "www.nhstateparks.org"), THINNED, needs="tools/new_hampshire.py")
S("vermont-anr", "VT", "Vermont Agency of Natural Resources: state land, hunting units, fishing access, recreation sites", "https://anr.vermont.gov/", "State land, wildlife management units, boat access and trailheads in Vermont. The rule book decides. For the snowmobile season the map links to VAST, the club that runs the trails.",
  "“This work is free of known copyright restrictions.”", item("5c9be3e39d9945a0bf1d58e1e812a554"), "Vermont Agency of Natural Resources", "December 26, 2026", ("anrmaps.vermont.gov", "vtvast.org"), THINNED, needs="tools/vermont.py")
S("vermont-vcgi", "VT", "Vermont Center for Geographic Information: protected lands, trails, parcels", "https://vcgi.vermont.gov/", "Other public land, trails, and property lines of about 10 acres or more, shape only. Not a survey.",
  "For planning only, not a legal survey, no warranty.", item("2b5aa3aeff6d479198c4bef7a87423fc"), "Vermont Center for Geographic Information; Vermont Enhanced 911 Board", "December 26, 2026", ("services1.arcgis.com/BkFxaEFNwHqX3tAw",), "Small parcels left out, no owner fields taken. " + THINNED, needs="tools/vermont.py")
S("vermont-snow", "VT", "Vermont Department of Forests, Parks and Recreation: Vermont Trails (snowmobile trails)", item("63b8e53ad79645d0b419ea77a8c1f92c"), "Some of the snowmobile trails in Vermont.", NONE, None,
  "Vermont Department of Forests, Parks and Recreation; Vermont Association of Snow Travelers", "December 26, 2026", ("services5.arcgis.com/Uzks6LSde6r23wwG",), "Snowmobile trails only. " + THINNED, "not stated", "tools/vermont.py")
S("virginia-dcr", "VA", "Virginia Department of Conservation and Recreation: conservation lands, state park trails and sites", item("aae5e3fc5e9848d8b551ce353f78e445"), "Who manages the land, state park trails and boat ramps in Virginia.",
  "Free for the public; it may not be passed on for profit. No warranty, not a legal document.", item("aae5e3fc5e9848d8b551ce353f78e445"), "Virginia Department of Conservation and Recreation: Division of Natural Heritage, Virginia State Parks", "December 26, 2026",
  ("services1.arcgis.com/PxUNqSbaWFvFgHnJ",), THINNED, "conditions", "tools/virginia.py")
S("virginia-vgin", "VA", "Virginia Geographic Information Network: parcels, landmarks", "https://vgin.vdem.virginia.gov/", "Property lines of about 10 acres or more, shape only, and boating access sites. Not a survey.", "Creative Commons CC0 1.0: public domain.",
  item("29627d7c051a47dc8ce71b4484531ab3"), "Virginia Geographic Information Network (VGIN) and the counties and cities", "December 26, 2026", ("vginmaps.vdem.virginia.gov",), "Small parcels left out, lines simplified slightly.", needs="tools/virginia.py")
S("virginia-forestry", "VA", "Virginia Department of Forestry: state forests", item("67c6925f95554cab91d05a851dfbff42"), "State forests in Virginia.", "No special restrictions on use, no warranty.", item("67c6925f95554cab91d05a851dfbff42"), "Virginia Department of Forestry", "December 26, 2026",
  ("services1.arcgis.com/zdPnl7ASQIo6PX54",), "Lines simplified slightly.", needs="tools/virginia.py")
S("new-york-land", "NY", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in New York, and the state’s wilderness areas, as recorded in 2021. New York’s own trail, land and hunting layers may not be passed on, so they are not here.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/new_york.py")
S("north-dakota-land", "ND", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in North Dakota: the national grassland (2024), the national park and BLM land (2022), and state land as recorded in 2008.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "January 2, 2027", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/north_dakota.py")
S("north-dakota-private", "ND", "BLM: Surface Management Agency map", "https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale/MapServer", "Which ground between the pieces of national grassland is private, and state land the other list lacks. Private land is never shaded: a tap says it.", "A work of the US government. No warranty.",
  None, "Bureau of Land Management", "January 2, 2027", ("gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_SMA_LimitedScale",), "Lines simplified slightly.", needs="tools/north_dakota.py")
S("massachusetts-land", "MA", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land on Cape Cod: the national seashore (2022), the Monomoy refuge (2021), state parks, wildlife areas and the towns’ conservation land as recorded between 2003 and 2023.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "January 2, 2027", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/massachusetts.py")
S("michigan-land", "MI", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Michigan. State land as recorded between 2007 and 2016. The state’s own ORV trail, land and hunting layers ask their user for a promise to cover the State’s costs, so they are not here.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/michigan.py")
S("minnesota-land", "MN", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Minnesota. State land as recorded in 2015, without the counties’ tax-forfeited land. Using the state’s own trail, land and hunting layers means accepting a contract, so they are not here.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/minnesota.py")
S("wisconsin-land", "WI", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Wisconsin. State land as recorded in 2022, county forests between 2007 and 2016. Using the state’s own trail, land and hunting layers means accepting a contract, so they are not here.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/wisconsin.py")
S("alabama-land", "AL", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Alabama. State land as recorded in 2013.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/alabama.py")
S("florida-land", "FL", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Florida. State and county land as recorded before 2016.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/florida.py")
S("georgia-land", "GA", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Georgia. State land as recorded in 2020.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/georgia.py")
S("mississippi-land", "MS", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Mississippi. State land as recorded before 2016, without the school land that is rented out.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/mississippi.py")
S("south-carolina-land", "SC", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in South Carolina. State land as recorded in 2014. The state’s own hunting and boat access layers ask their user for a promise to hold the state harmless, so they are not here.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/south_carolina.py")
S("florida-wildlife", "FL", "Florida Fish and Wildlife Conservation Commission: deer management units, wildlife management areas, boat ramps", item("15133ab182634401849e6d212749b92d"), "Hunting units and areas, and boat ramps in Florida. The regulations decide. Not for navigation.",
  "The commission has to be named on anything made from it. As is, not a survey.", item("15133ab182634401849e6d212749b92d"), "Florida Fish and Wildlife Conservation Commission (FWC)", "December 27, 2026", ("gis.myfwc.com",), "Only ramps listed open to everybody. " + THINNED, "conditions", "tools/florida.py")
S("pennsylvania-land", "PA", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in the north and northwest of Pennsylvania and around Ricketts Glen, and the state game lands there.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "January 1, 2027", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/pennsylvania_open.py")
S("new-jersey-land", "NJ", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in New Jersey. State, county and town land as the state had listed it when USGS made version 4.0.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", needs="tools/new_jersey.py")
S("maine-land", "ME", "Maine Conserved Lands: Department of Agriculture, Conservation and Forestry", item("ad59f27a21f24f19bb005868a04b65a3"), "Who manages the public land in Maine.",
  "Not legal boundaries and not a survey. “Access to these lands is not implied.”", item("ad59f27a21f24f19bb005868a04b65a3"), "Maine Department of Agriculture, Conservation and Forestry", "December 27, 2026", ("services1.arcgis.com/RbMX0mRVOFNTdLzd",), "Easements and private conservation land left out. " + THINNED, needs="tools/maine.py")
S("maine-hunting", "ME", "Maine Department of Inland Fisheries and Wildlife: wildlife management districts", item("23d48d9e32294c8d9bf86d52a877b2f2"), "Hunting districts in Maine. The written descriptions and the law book decide.",
  "May be used and passed on without written permission, but may not be sold. For reference only.", item("23d48d9e32294c8d9bf86d52a877b2f2"), "Maine Department of Inland Fisheries and Wildlife", "December 27, 2026", ("services1.arcgis.com/RbMX0mRVOFNTdLzd/WMD",), THINNED, "conditions", "tools/maine.py")
S("maine-boats", "ME", "Maine Boat Launches: Bureau of Parks and Lands, Maine GeoLibrary", item("cd972a435f8644eb94ad89e582f6a4f8"), "Public boat launches in Maine.",
  "“Public use. Users assume any risks associated with use of this data.”", item("cd972a435f8644eb94ad89e582f6a4f8"), "Maine Bureau of Parks and Lands, Maine Department of Inland Fisheries and Wildlife", "December 27, 2026 (list of 2021)", ("services1.arcgis.com/RbMX0mRVOFNTdLzd/Maine_GeoLibrary_Structure",), THINNED, needs="tools/maine.py")
S("maine-parcels", "ME", "Maine parcels: Maine GeoLibrary (towns) and Maine Revenue Services (unorganized townships)", item("346131b710a645ffb624f448a9cba6d4"), "Property lines of about 10 acres or more in Maine, shape only. Not a survey.",
  "Free to use with attribution; for assessing and planning only, and parts can be more than twenty years old. The unorganized townships: public domain.", item("346131b710a645ffb624f448a9cba6d4"), "Maine GeoLibrary, MaineIT GIS (Maine Office of GIS); Maine Revenue Services", "December 27, 2026", ("services1.arcgis.com/RbMX0mRVOFNTdLzd/Maine_Parcels_Organized_Towns", "services1.arcgis.com/RbMX0mRVOFNTdLzd/Maine_Unorganized_Parcel_Layers_view"), "Small parcels left out, no owner fields or addresses taken, lines simplified slightly.", needs="tools/maine.py")
S("west-virginia-trails", "WV", "West Virginia Trail Inventory: WV GIS Technical Center and WV Division of Highways", "https://wvgis.wvu.edu/data/dataset.php?ID=413", "Hatfield-McCoy trails and their parking, from an older record. The trail authority’s own page, with its current maps, is trailsheaven.com.",
  "The page carries “all rights reserved” and states no other terms.", "https://wvgis.wvu.edu/data/dataset.php?ID=413", "WVGISTC, WVDOT", "December 26, 2026 (record of October 2021)",
  ("services.wvgis.wvu.edu", "wvgis.wvu.edu"), THINNED, "not stated", "tools/west_virginia.py")
S("maryland-imap", "MD", "Maryland iMAP: state and local parks and forests, parcels", item("a5de633b6ebf450b94dcb08b519c3414"), "Public land, and property lines of about 10 acres or more, shape only. Not a survey.",
  "Free to pass on, as is; anything made from it has to name the State of Maryland.", item("a5de633b6ebf450b94dcb08b519c3414"), "State of Maryland: MD iMAP, Department of Natural Resources, Department of Planning, Department of Assessments and Taxation", "December 26, 2026",
  ("mdgeodata.md.gov",), "Small parcels left out, no owner fields taken. " + THINNED, "conditions", "tools/maryland.py")
S("ohio-dnr", "OH", "Ohio Department of Natural Resources: state land, boat and stream access", item("51a04c57b88b481180ea2214460ca21f"), "State land and boat access in Ohio.",
  "General information only, not for resale, and it has to be named on any map made with it.", item("51a04c57b88b481180ea2214460ca21f"), "Ohio Department of Natural Resources", "December 26, 2026", ("services5.arcgis.com/ajRlmtxbNBjZggOT", "gis.ohiodnr.gov"), THINNED, "conditions", "tools/ohio.py")
S("ohio-parcels", "OH", "State of Ohio (OGRIP): statewide parcels", item("26ab5fad8d5d4258a7492a14de83bc0e"), "Property lines of about 10 acres or more, shape only. Not a survey.", "For public use, for information only, as is.", item("26ab5fad8d5d4258a7492a14de83bc0e"), "State of Ohio, OGRIP", "December 26, 2026",
  ("services2.arcgis.com/MlJ0G8iWUyC7jAmu",), "Small parcels left out, lines simplified slightly, no owner fields taken.", needs="tools/ohio.py")
S("pennsylvania-state", "PA", "Pennsylvania Spatial Data Access (PASDA): WeConservePA land, Game Commission, Fish and Boat Commission, county parcels", "https://www.pasda.psu.edu/", "Who manages the land, trails and roads on state game lands, boat launches, and property lines in some counties, shape only. Used only around the Delaware Water Gap and the Poconos, and along the southern state line.",
  "As is. The Fish and Boat Commission asks for a credit and for a word on what was changed. Whoever uses PASDA's data carries the risk of that use.", "https://www.pasda.psu.edu/", "Pennsylvania Fish and Boat Commission; Pennsylvania Game Commission; WeConservePA; the counties; PASDA, Penn State", "December 26, 2026",
  ("mapservices.pasda.psu.edu", "www.pa.gov"), "Fishing-only spots and small parcels left out. " + THINNED, "conditions", "tools/pennsylvania.py")
S("kentucky-state", "KY", "Kentucky Division of Geographic Information: parks, forests, preserves, hunting areas, trails, boat ramps, parcels", item("92347af3843f4723a58d2326c225643d"), "Public land, hunting areas, trails, boat ramps, and property lines in Webster County, shape only.",
  "Creative Commons CC0 1.0 (public domain) for most of it, no warranty. Fish and Wildlife asks to be named.", item("92347af3843f4723a58d2326c225643d"),
  "Kentucky Department of Fish and Wildlife Resources (KDFWR), Kentucky State Parks, Division of Forestry, Office of Kentucky Nature Preserves, Webster County PVA, Division of Geographic Information", "December 26, 2026", ("services3.arcgis.com/ghsX9CKghMvyYjBU",), THINNED, "conditions", "tools/kentucky.py")
S("tennessee-state", "TN", "Tennessee Wildlife Resources Agency and Division of Forestry: boat ramps, state forests", item("b3ab0451494c4d2aaea1c656eed8d2a0"), "Boat ramps, paddling access and state forests in Tennessee.",
  "“A public resource of general information”; the forests are for public information too. No warranty, not a legal survey.", item("cbae4ca785114a1d99d99c46f0f7df91"), "Tennessee Wildlife Resources Agency (TWRA); Tennessee Department of Agriculture, Division of Forestry", "December 27, 2026",
  ("services3.arcgis.com/PWXNAH2YKmZY7lBq", "services.arcgis.com/lvPBAGXeSupVUvx2"), THINNED, needs="tools/tennessee.py")
S("tennessee-parks", "TN", "Tennessee State Parks: park boundaries", item("1b28885be2274ea885f32af5352094e1"), "The outlines of the state parks in some areas of Tennessee, with their names.",
  "Compiled by the parks' staff and may change. No claim that it is right or complete, not a survey, not legally binding.", item("1b28885be2274ea885f32af5352094e1"), "Tennessee State Parks, Tennessee Department of Environment and Conservation", "December 28, 2026",
  ("services5.arcgis.com/bPacKTm9cauMXVfn",), THINNED, needs="tools/tennessee.py")
S("smokies-trails", "TN", "National Park Service: Great Smoky Mountains National Park trails", "https://irma.nps.gov/DataStore/Reference/Profile/2202813", "The park's own trail lines, who may use them, and its list of closed trails on the day it was copied.",
  "Public domain. Not a legal document, no liability.", "https://irma.nps.gov/DataStore/Reference/Profile/2202813", "National Park Service, Great Smoky Mountains National Park", "December 27, 2026",
  ("services1.arcgis.com/fBc8EJBxQRMcHlei", "www.nps.gov"), THINNED, needs="tools/tennessee.py")
S("tennessee-trails", "TN", "Tennessee Wildlife Resources Agency: North Cumberland off-highway trails", "https://www.tn.gov/twra/gis-maps/north-cumberland-ohv-riding-area.html", "Riding trails of Royal Blue, Sundquist and New River. A riding permit is needed.",
  "No terms stated on the data. The state lets what it posts on tn.gov be copied when it is not misleading, suggests no endorsement, and names the agency.", "https://www.tn.gov/web-policies/linking-policy.html", "Tennessee Wildlife Resources Agency, tn.gov/twra", "December 27, 2026 (trails of November 14, 2024)",
  ("www.tn.gov", "tn.gov"), "Permit and vehicle words added. " + THINNED, "not stated", "tools/tennessee.py")
S("north-carolina-wildlife", "NC", "North Carolina Wildlife Resources Commission: game lands, boating access, public fishing areas", item("a70ac04c94f248b2beb261fd411019cc"), "Game lands and boat access in North Carolina, and the deer zone of each county. The regulations decide.",
  "“For free and unrestricted use”, no warranty. The boundaries may be approximate.", item("a70ac04c94f248b2beb261fd411019cc"), "North Carolina Wildlife Resources Commission", "December 27, 2026", ("services1.arcgis.com/YfqBAUM5nWR3yhGP", "www.ncwildlife.gov"), THINNED, needs="tools/north_carolina.py")
S("north-carolina-trails", "NC", "North Carolina Division of Parks and Recreation: state trails", item("842c50826fae498bbb5c73871cefcf9f"), "Parts of the Mountains-to-Sea Trail and other state trails.",
  "Whatever is made from it names the source. No liability for mistakes.", item("842c50826fae498bbb5c73871cefcf9f"), "NC Division of Parks and Recreation, DNCR", "December 27, 2026", ("services6.arcgis.com/nRIB86xC7kq6wavB",), THINNED, "conditions", "tools/north_carolina.py")
S("north-carolina-parcels", "NC", "NC OneMap: parcels", "https://www.nconemap.gov/", "Property lines of about 20 acres or more, shape only, outside the towns. Not a survey.",
  "Free and unrestricted use, no warranty.", "https://www.nconemap.gov/pages/terms", "NC OneMap, NC Center for Geographic Information and Analysis, and the counties", "December 27, 2026", ("services.nconemap.gov", "www.nconemap.gov"), "Small parcels left out, lines simplified slightly, no owner fields taken.", needs="tools/north_carolina.py")

S("arkansas-state", "AR", "Arkansas GIS Office: state park and natural area trails, parcels", "https://gis.arkansas.gov/", "Trails in state parks and natural areas, and property lines of 10 acres or more, shape only.",
  "Trails: a visual representation only, not for legal boundaries or ownership. Parcels: “may be downloaded and utilized in any manner”, as is, no warranty, not a survey.",
  "https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Planning_Cadastre/FeatureServer/6/metadata", "Arkansas GIS Office; Arkansas State Parks; Arkansas Natural Heritage Commission; the county assessors", "December 27, 2026",
  ("gis.arkansas.gov",), "Owners, addresses and parcel numbers are never asked for. " + THINNED, "allowed", "tools/arkansas.py")
S("arkansas-land", "AR", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Arkansas.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/arkansas.py")
S("louisiana-land", "LA", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Louisiana. State land in it is as of 2008: newer places are missing, and outlines may have changed.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/louisiana.py")
S("missouri-land", "MO", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Missouri. State parks and conservation areas in it are as of 2011: newer places, such as Echo Bluff State Park, are missing, and outlines may have changed.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 27, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/missouri.py")
S("nebraska-parks", "NE", "Nebraska Game and Parks Commission: state parks and deer units", "https://outdoornebraska.gov/", "State parks, historical parks and recreation areas (2023) and deer management units (2022).",
  "No restrictions on use and distribution. For reference only, no warranty.", "https://services5.arcgis.com/IOshH1zLrIieqrNk/arcgis/rest/services/Park_Areas/FeatureServer", "Nebraska Game and Parks Commission", "December 28, 2026",
  ("services5.arcgis.com/IOshH1zLrIieqrNk",), "Lines simplified slightly.", "allowed", "tools/nebraska.py")
S("nebraska-land", "NE", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Nebraska, apart from the state parks. Wildlife management areas in it are as of 2014 to 2022: newer places may be missing, and outlines may have changed.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 28, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/nebraska.py")
S("kansas-land", "KS", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Kansas.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "December 28, 2026", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/kansas.py")
S("illinois-land", "IL", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Illinois.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "January 2, 2027", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/illinois.py")
S("indiana-land", "IN", "US Geological Survey: Protected Areas Database (PAD-US) 4.1", "https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview", "Who manages the land in Indiana.", "Public domain.",
  "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits", "U.S. Geological Survey, Protected Areas Database of the United States (PAD-US) 4.1", "January 2, 2027", ("services.arcgis.com/v01gqwM5QqNysAAi/Fee_Managers_PADUS",), "Lines simplified slightly.", "allowed", "tools/indiana.py")
S("kansas-deer", "KS", "Kansas Department of Wildlife and Parks: deer units", "https://ksoutdoors.gov/", "Deer management units.", "Free to use, with credit to the U.S. Census Bureau, whose lines they are made of.",
  "https://services1.arcgis.com/q2CglofYX6ACNEeu/arcgis/rest/services/Kansas_Deer_Management_Units/FeatureServer", "Kansas Department of Wildlife and Parks; U.S. Census Bureau", "December 28, 2026", ("services1.arcgis.com/q2CglofYX6ACNEeu",), "Lines simplified slightly.", "conditions", "tools/kansas.py")
S("oklahoma-wildlife", "OK", "Oklahoma Department of Wildlife Conservation: wildlife management areas", "https://www.wildlifedepartment.com/", "Wildlife management areas and public hunting areas.",
  "For information only, not for property lines or ownership. No warranty.", "https://services1.arcgis.com/jRf8jjFwxedITdFe/arcgis/rest/services/Public_WMA_Boundaries/FeatureServer", "Oklahoma Department of Wildlife Conservation", "December 27, 2026",
  ("services1.arcgis.com/jRf8jjFwxedITdFe",), "Areas on private land, or with no owner on record, are in the hunting layer only. Lines simplified slightly.", "allowed", "tools/oklahoma.py")
S("texas-parks", "TX", "Texas Parks and Wildlife Department: state parks and wildlife management areas", "https://tpwd.texas.gov/", "State parks and wildlife management areas.",
  "General information, not a survey, no warranty, and “not intended to be used for profit”. This site is free and has no ads.", "https://services1.arcgis.com/1mtXwieMId59thmg/arcgis/rest/services/Texas_State_Parks_Boundaries/FeatureServer", "Texas Parks and Wildlife Department", "December 27, 2026",
  ("services1.arcgis.com/1mtXwieMId59thmg",), "Chinati Mountains, which is not open yet, is left out. Lines simplified slightly.", "conditions", "tools/texas.py")

S("hike-rules", "national", "Permits, fees, timed entry and closures of well-known hikes and riding places, and state rules for off-highway vehicles", "/map", "For about 100 hikes, 160 riding places and 20 states: what the official page asks for, in this site's own words, with a link to that page and the day it was read.",
  "Facts only, no text or picture is copied. Each popup links to its own page: national parks, BLM, Recreation.gov, state parks and state offices, counties, cities, the Havasupai Tribe and others.", None, "The office named in each popup", "December 27, 2026", (), "Rules change: the official page decides.", "not stated")

# ---------- ski maps ----------
S("ski-openstreetmap", "ski", "OpenStreetMap: runs, lifts and places", "https://www.openstreetmap.org/copyright", "Every run and lift line, most names, lift towers, food, restrooms and patrol spots; the lifts and most buildings in the main map's 3D view of the same ski areas.",
  "Open Database License (ODbL) 1.0. The run and lift files of the ski maps stay under it.", "https://opendatacommons.org/licenses/odbl/1-0/", "© OpenStreetMap contributors", "December 25 to 27, 2026",
  (), "Joined, simplified, and compared with the ski areas' own lists.", "conditions")
S("ski-areas", "ski", "The ski areas' own public pages", "/places", "Names and ratings of runs were compared with what each ski area publishes. Each ski map says what was used and links to the ski area.",
  "Facts only: no trail map, picture or text is copied. The names belong to the ski areas, which have not made, checked or approved these maps.", None, "The ski area named on each map", "December 25 to 27, 2026", (), mark="not stated")
S("ski-photo", "ski", "USGS and USDA NAIP: photo and heights", "https://www.usgs.gov/programs/national-geospatial-program/national-map", "The mountain itself: aerial photo and elevations.", "Public domain.",
  "https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map", "USGS, USDA NAIP", "December 25 to 27, 2026")
S("ski-backcountry", "ski", "Utah Department of Transportation: closure areas for avalanche work", "https://cottonwoodcanyons.udot.utah.gov/avalanche-information", "The closure areas on the Wasatch backcountry map, as UDOT publishes them for download. UDOT announces the closures; the map does not know them.",
  "No terms are stated with the file.", None, "UDOT", "December 27, 2026", ("cottonwoodcanyons.udot.utah.gov",), "Outlines simplified slightly. The same map draws ski area boundaries of the Utah Geospatial Resource Center (CC BY 4.0), wilderness and winter trails of the Forest Service, and private land of the Utah Trust Lands Administration.", "not stated")
S("trees", "ski", "High Resolution Canopy Height Maps by WRI and Meta", "https://registry.opendata.aws/dataforgood-fb-forests/", "Where the trees stand and how tall they are, on the ski maps and in the main map's 3D view of the same ski areas. Approximate.", "Creative Commons Attribution 4.0 (CC BY 4.0).",
  "https://creativecommons.org/licenses/by/4.0/", "High Resolution Canopy Height Maps by WRI and Meta was accessed in December 2026 from https://registry.opendata.aws/dataforgood-fb-forests", "December 25 to 27, 2026", (), "Simplified for drawing.", "conditions")

# ---------- software ----------
S("maplibre", "software", "MapLibre GL JS 4.7.1", "https://maplibre.org/", "Draws the maps.", "BSD 3-Clause license.", "/vendor/maplibre-gl/LICENSE.txt", "© MapLibre contributors", "Version 4.7.1")
S("noto", "software", "Noto Sans", "https://github.com/notofonts/latin-greek-cyrillic", "The lettering on the maps.", "SIL Open Font License 1.1.", "/vendor/fonts/OFL.txt", "© The Noto Project Authors", "December 2026",
  (), "Turned into the picture format the map needs; Latin letters only.")
S("drawings", "software", "Icons, badges and the logo", "/", "The pictures on buttons, badges and the map.", "Drawn for this site.", None, "Trailcheat", "December 2026")

# States that only the edge of a map square reaches, drawn from the national sources alone (no records of the state's own).
NATIONAL_ONLY = {"DC"}

# Hosts in the code that are not sources of the map: links people tap, our own, and formats' names.
NOT_SOURCES = {
    "trailcheat.com", "files.trailcheat.com", "github.com", "api.cloudflare.com",      # ours, and where its files are kept
    "schema.org", "www.w3.org", "www.sitemaps.org", "www.topografix.com", "www.opengis.net", "www.arcgis.com",      # names of formats; pages about records
    "maps.apple.com", "www.google.com",                                                # "Directions", only on a tap
    "www.nps.gov", "tpwd.texas.gov", "revisor.mo.gov", "hotspringsoffroadpark.com", "www.fws.gov", "www.agfc.com", "www.arkansas.com", "www.wildlifedepartment.com", "www.travelok.com", "drivetexas.org", "ohiodnr.gov",         # links to rules and hiking information of parks and refuges
    "www.oregon.gov", "www.eldoradocounty.ca.gov", "baxterstatepark.org", "dec.ny.gov", "parks.ny.gov", "tnstateparks.com", "www.landbetweenthelakes.us", "www.alapark.com", "dnr.illinois.gov", "www.ilga.gov", "www.in.gov",                                     # links to rules on the place pages
    "www.michigan.gov", "dnr.wisconsin.gov", "www.dnr.state.mn.us", "superiorhiking.org", "www.co.jackson.wi.us",      # links to the states', county's and club's own trail pages
    "appalachiantrail.org", "www.dcr.virginia.gov", "www.snowshoemtn.com", "trailsheaven.com", "windrockpark.com", "dwr.virginia.gov", "www.eregulations.com",      # links to trail systems and rules
    "home.nps.gov", "mdhta.com", "www.parkrec.nd.gov", "ndlegis.gov", "www.mohonkpreserve.org", "www.nynjtc.org", "www.breakneck.info",      # links to rules of parks, a preserve and trail clubs
    "www.29palms.marines.mil",                                                         # link to when Johnson Valley is closed for training
    "avalanche.org", "utahavalanchecenter.org", "www.sawtoothavalanche.com", "payetteavalanche.org", "www.idahopanhandleavalanche.org", "www.flatheadavalanche.org", "missoulaavalanche.org",
    "www.mtavalanche.com", "bridgertetonavalanchecenter.org", "www.mountwashingtonavalanchecenter.org", "www.outdoors.org", "avalanche.state.co.us", "www.sierraavalanchecenter.org", "www.esavalanche.org", "nwac.us", "www.coavalanche.org",
    "wallowaavalanchecenter.org", "kachinapeaks.org", "taosavalanchecenter.org",                                                     # links to the avalanche centers on the ski maps: nothing is taken from them
    "gis.rcgov.org",                                                                   # only named as not used (south_dakota.py)
    "www.nhstateparks.org",                                                             # link to New Hampshire's snowmobile page
    "vtvast.org",                                                                                 # link to a state page on snowmobile trails: nothing is taken from it
    "www.skihood.com",                                                                 # link to the Mt. Hood Meadows report on its ski map
    "awesome-ski-maps.vercel.app",                                                     # where the ski project puts its own pages
}

# ---------- Ontario ----------
OGL_ON = "Open Government Licence – Ontario: free to copy, change and share, also commercially, with its credit line; no warranty, and no hint that the province endorses this site."
S("ontario-lio", "ON", "Province of Ontario, Land Information Ontario: Ontario Trail Network, MNR roads and barriers, Crown land, parks, waters, names",
  "https://geohub.lio.gov.on.ca/", "Trails with their uses and who runs them, resource roads, road barriers, Crown land, provincial parks, conservation reserves, federal and First Nation land, fishing access and boat launches, Wildlife Management Units, lakes, streams and place names.",
  OGL_ON, "https://www.ontario.ca/page/open-government-licence-ontario", "Contains information licensed under the Open Government Licence – Ontario.", "December 28, 2026",
  ("ws.lioservices.lrc.gov.on.ca", "geohub.lio.gov.on.ca", "www.ontario.ca"),
  "Picked out by kind, simplified, cut into map squares and put into this site's own words. No property lines and no names of owners were taken.", "conditions")
S("ontario-maps", "ON", "Province of Ontario: topographic map and imagery", "https://geohub.lio.gov.on.ca/", "The topo map and the photo in Ontario. The photo is put together from several years, so some of it is old.",
  OGL_ON, "https://www.ontario.ca/page/open-government-licence-ontario", "Contains information licensed under the Open Government Licence – Ontario.", LIVE, ("ws.lioservices.lrc.gov.on.ca",), mark="conditions")
S("canada-basemap", "ON", "Natural Resources Canada: Canada Base Map (CBMT)", "https://maps-cartes.services.geo.ca/server2_serveur2/rest/services/BaseMaps/CBMT_CBCT_GEOM_3857/MapServer", "Backup when the province's topo map does not answer.",
  "Open Government Licence – Canada: free to use with its credit line; no warranty.", "https://open.canada.ca/en/open-government-licence-canada", "Contains information licensed under the Open Government Licence – Canada.", LIVE,
  ("maps-cartes.services.geo.ca", "open.canada.ca"), mark="conditions")
S("canada-weather", "ON", "Environment and Climate Change Canada: forecasts and alerts", "https://weather.gc.ca/", "“Weather and snow” in Ontario: the forecast of the nearest town, and the alerts that hold at the spot.",
  "Data Server End-use Licence: free to use with its credit line. Alerts must be passed on unaltered. Use here does not mean that the department endorses this site.", "https://eccc-msc.github.io/open-data/en/licence/",
  "Contains information licenced under the Data Server End-use Licence of Environment and Climate Change Canada.", LIVE, ("api.weather.gc.ca", "weather.gc.ca", "eccc-msc.github.io"), mark="conditions")
S("ontario-links", "ON", "Ontario Parks, Parks Canada, the forests, clubs and road information", "https://www.ontarioparks.ca/", "Links only: passes, permits, closures, fire bans and road conditions. No map data of the clubs or of the Bruce Trail Conservancy is on this map.",
  "Links only.", None, "None needed for a link", "None", ("www.ontarioparks.ca", "conservationhamilton.ca", "en.prescott-russell.on.ca", "files.ontario.ca", "grey.ca", "ottawa.ca", "simcoe.ca", "www.conservationhalton.ca", "www.dufferincounty.ca", "www.halton.ca", "www.lprca.on.ca", "www.tiny.ca", "rwlt.org", "www.heritagetrust.on.ca", "www.rbg.ca", "www.haliburtonforest.com", "parks.canada.ca", "grca.on.ca", "www.northumberland.ca", "www.thetrail.ca", "www.ottawavalleytrail.com", "www.kawarthalakes.ca", "ofatv.org", "www.countyofrenfrew.on.ca", "brucecounty.on.ca", "parktoparktrail.org", "www.haliburtonforest.com", "511on.ca", "www.lioapplications.lrc.gov.on.ca", "www.ofsc.on.ca", "brucetrail.org"))

# ---------- Switzerland ----------
S("swisstopo", "CH", "swisstopo, Federal Office of Topography: swissTLM3D, swissNAMES3D, swissBOUNDARIES3D, National Map, SWISSIMAGE",
  "https://www.swisstopo.admin.ch/en", "Hiking trails and their classes, paths, roads, lifts, huts, campgrounds, parking, streams, lakes, place names and the national border; the topo map and the photo behind them.",
  "Free to use, share and change, also commercially: “A reference to the source is mandatory.” Heavy use of the picture service can be restricted, and data for offline use should come from the downloads, so this map does not save Swiss pictures for offline.",
  "https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices", "© swisstopo", "Trails, roads, water, names: December 26, 2026. Topo map and photo: live",
  ("data.geo.admin.ch", "wmts.geo.admin.ch", "www.swisstopo.admin.ch", "www.geo.admin.ch"),
  "Picked out by kind, simplified, turned into longitude and latitude, cut into map squares, classes put into English. In the trip planner's files its trail classes are matched to OpenStreetMap's ways.", "conditions")
S("foen", "CH", "Federal Office for the Environment (FOEN): Federal Inventory of Hunting Ban Reserves, Parks of National Importance",
  "https://www.geocat.ch/geonetwork/srv/eng/catalog.search#/metadata/200a2d0e-afe1-45d8-aeaf-ea3621cc6afe", "Federal wildlife reserves and parks.",
  "Open use, also commercially; the source must be named with its author, title and link. The parks: https://www.geocat.ch/geonetwork/srv/eng/catalog.search#/metadata/b1fb8e29-8387-4081-9976-022ff925823b",
  "https://opendata.swiss/en/terms-of-use/#terms_by", "Federal Office for the Environment (FOEN)", "December 26, 2026",
  ("opendata.swiss", "www.geocat.ch", "www.bafu.admin.ch"), "Outlines simplified and cut into map squares, kinds put into English.", "conditions")
S("swiss-links", "CH", "MeteoSwiss, and the WSL Institute for Snow and Avalanche Research SLF", "https://www.meteoswiss.admin.ch/", "Links only: weather, warnings and the avalanche bulletin. No data of theirs is on this map.",
  "Links only.", None, "None needed for a link", "None", ("www.meteoswiss.admin.ch", "www.slf.ch"))
