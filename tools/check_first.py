#!/usr/bin/env python3
"""The words and links of "Check before you go" on the state and place pages (build_state_pages.py puts them there).

Rules: a link goes in only when a person or a tool has opened the page itself; a closure only when the agency's own page or order said it
on the day in READ, with its dates. Every line must still be true when it is old: say when it was read, never "now" or "today".
A page that refuses scripts is left out, and "unread" says whose orders are missing.

    python3 tools/check_first.py            closures whose day has come: read the agency's page again, then change or take out the line
                                           and closures that the trip planner keeps because no end is known (tools/shut_rules.py): read each before its road opens
    python3 tools/check_first.py --links    also opens every link once and lists the ones that do not answer
Both also test that every state source on the Sources page is named on the front page, under the map (map.html) and on its state's page,
and that a tap on land knows whose records it shows (LAND_FROM in js/map.js). A new source needs its words in NAMED.
"""

import datetime
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request

import shut_rules

READ = "December 26, 2026"

BLM_FIRE = "https://www.blm.gov/programs/fire/regional-info/"
BLM_ID = ("BLM Idaho: advisories and closures", "Closures", "https://www.blm.gov/idaho/advisories-and-closures")
BLM_OR = ("BLM Oregon and Washington: closures and fire rules", "Closures", BLM_FIRE + "oregon-washington/fire-restrictions")
BLM_CO = ("BLM Colorado: closures and fire rules", "Closures", BLM_FIRE + "colorado/fire-restrictions")
BLM_CA = ("BLM California: closures and fire rules", "Closures", BLM_FIRE + "california/fire-restrictions")
NH_TRAILS = ("New Hampshire State Parks: OHRV club and trail information", "Closures", "https://www.nhstateparks.org/find-parks-trails/find-trails-maps-clubs/trail-advisories-and-closures")
BLM_UT = ("BLM Utah: fire rules", "Fire", BLM_FIRE + "utah/fire-restrictions")

# "rule": who needs a sticker or permit, in the agency's sense and without prices (they change). "links": (whose page, what it is for, address).
# "closures": (what, dates, whose page, the day to read that page again as YYYY-MM-DD: the last day,
# or for a season the earliest it may end, or "" when the order gives none). "again": the same for dated words that stand elsewhere. "unread": whose own orders could not be read. "read": the day, when it is not READ.
STATE = {
    "AL": {"read": "December 27, 2026", "rule": "The Kentuck trails are open from April 1 to December 31, and each operator pays $5 a day.",
           "links": [("Kentuck OHV Trailhead", "Permits", "https://www.fs.usda.gov/r08/alabama/recreation/kentuck-ohv-trailhead")], "unread": "the Alabama Department of Conservation and Natural Resources"},
    "AR": {"rule": "Arkansas has owners title and register an ATV with the state within 30 days of buying it. The pages we read do not say what visitors need, so ask before you haul a machine there.",
           "links": [("Arkansas Department of Finance and Administration: registering a vehicle", "Permits", "https://www.dfa.arkansas.gov/office/motor-vehicle/vehicle-tag-renewal/"),
                     ("Buffalo National River: hiking trails and camping rules", "Closures", "https://www.nps.gov/buff/planyourvisit/hiking-trails.htm"),
                     ("Hot Springs Off-Road Park (private)", "Permits", "https://hotspringsoffroadpark.com/")],
           "unread": "the Ouachita and the Ozark-St. Francis national forests"},
    "AZ": {"rule": "Arizona asks for an off-highway vehicle decal, bought new each year, on machines of 2,500 pounds or less built mainly for unimproved ground. Visitors from other states must buy a nonresident decal for each machine, online and before they ride. One owner must first pass the state’s free online course.",
           "links": [("Arizona State Parks and Trails: OHV decal", "Permits", "https://azstateparks.com/ohv-registration"), ("Arizona State Parks and Trails: OHV laws, nonresident decal", "Permits", "https://azstateparks.com/ohv-laws-regulations"), ("Arizona Game and Fish: decal and course", "Permits", "https://www.azgfd.com/off-highway-vehicle/"), ("Arizona 511", "Roads", "https://az511.gov/")]},
    "CA": {"rule": "A California machine without highway plates needs the state’s OHV sticker. A visitor with a valid registration from home generally needs no California permit, unless the home state makes Californians buy one. Off-road motorcycles and ATVs that do not meet California’s emission limits (its “red sticker” machines) have riding seasons, and these apply to visitors too.",
           "links": [("California State Parks: OHV stickers and visitors’ permits", "Permits", "https://ohv.parks.ca.gov/?page_id=26294"), ("Caltrans: road information", "Roads", "https://roads.dot.ca.gov/"), BLM_CA],
           "closures": [("BLM land burned in the Rock Fire and the Cinder Complex, Inyo County: no public access, except to pass through on county roads that are not closed.", "Since July 30, 2026. The order gives no end date.", BLM_CA[0], ""),
                        ("BLM land in California: a campfire or stove outside a developed campground needs a California campfire permit, a shovel and a cleared circle.", "All year. BLM says the order stays in place until 2030.", BLM_CA[0], "2030-01-01")]},
    "CO": {"rule": "Colorado asks every off-highway vehicle for its registration or its OHV permit, visitors included. A plated, street-legal vehicle needs the permit too on designated OHV trails.",
           "links": [("Colorado Parks and Wildlife: OHV registration and permits", "Permits", "https://cpw.state.co.us/register-off-highway-vehicle"), ("COtrip, Colorado Department of Transportation", "Roads", "https://www.cotrip.org/"),
                     ("Colorado Emergency Management: fire restrictions by county", "Fire", "https://www.coemergency.com/p/fire-bans-danger.html"), BLM_CO],
           "again": [("the closed passes of San Miguel and San Juan counties in tools/county_closures.py", "2027-05-15")]},
    "FL": {"read": "December 27, 2026", "rule": "Riders in the Ocala and Apalachicola forests need the forests’ pass, and those under 16 a safety course. Florida asks its residents to title an off-highway vehicle ridden on public land.",
           "links": [("National Forests in Florida: off-highway vehicles", "Permits", "https://www.fs.usda.gov/r08/florida/recreation/opportunities/highway-vehicles-ohv"), ("National Forests in Florida: alerts", "Closures", "https://www.fs.usda.gov/r08/florida/alerts"), ("Florida 511", "Roads", "https://fl511.com/")]},
    "GA": {"read": "December 27, 2026", "rule": "The riding trails close when the ground is wet, and Beasley Knob and Whissenhunt from January 1 to March 31. For Houston Valley call 706-695-6736, extension 2, before you go; there each operator needs a permit, $5 a day or $50 a year.",
           "links": [("Houston Valley OHV Trails", "Permits", "https://www.fs.usda.gov/r08/chattahoochee-oconee/recreation/houston-valley-ohv-trails"), ("511 Georgia", "Roads", "https://511ga.org/")], "unread": "the Georgia Department of Natural Resources"},
    "ID": {"rule": "Idaho asks for a sticker on every motorbike, ATV, UTV and specialty off-highway vehicle, on public and private land alike. Visitors need the nonresident certificate, which runs from January 1 to December 31.",
           "links": [("Idaho Parks and Recreation: ATVs, UTVs and motorbikes", "Permits", "https://parksandrecreation.idaho.gov/park-activity/atvs-utvs-motorbikes/"),
                     ("Idaho Code 67-7124: visitors’ certificate", "Permits", "https://legislature.idaho.gov/statutesrules/idstat/title67/t67ch71/sect67-7124/"), ("Idaho 511", "Roads", "https://511.idaho.gov/"),
                     ("Idaho Department of Lands: fire restrictions finder", "Fire", "https://www.idl.idaho.gov/fire-management/fire-restrictions-finder/"), BLM_ID],
           "closures": [("Stinking Springs, near the South Fork of the Snake River: closed to vehicles and to people on foot, for wintering deer.", "December 15, 2026 to sunrise on May 1, 2027. BLM says the last day can move with the weather.", BLM_ID[0], "2027-05-01"),
                        ("Challis area, no motor vehicles: Birch Creek, Carlson Hills, Donkey Hills, Old Stage Road and Second Spring, Willow Creek Summit.", "December 16 to April 30, every winter.", BLM_ID[0], "2027-04-30"),
                        ("Agency Creek, Salmon area: primitive roads closed to motor vehicles, snowmobiles too. The Lewis and Clark byway is not part of it.", "December 16 to April 30, every winter.", BLM_ID[0], "2027-04-30"),
                        ("Chinese Peak and Blackrock Canyon trails, Pocatello: closed to motor vehicles and bicycles.", "November 16 to April 14, every winter; longer in a wet spring.", BLM_ID[0], "2027-04-14"),
                        ("Big Southern Butte: the road to the top closed to vehicles, washed out.", "Since October 1, 2026, until it is repaired.", BLM_ID[0], "")],
           "more": "The BLM page lists more winter closures than these."},
    "MI": {"read": "December 27, 2026", "rule": "Michigan asks for an ORV license, also from visitors, unless Michigan has an agreement with their state. The state’s own ORV trails and scramble areas also need its ORV trail permit.",
           "links": [("Michigan law, section 324.81115: ORV licenses", "Permits", "https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-324-81115"), ("Michigan DNR: ORV license and trail permit", "Permits", "https://www.michigan.gov/dnr/things-to-do/orv-riding/permits-and-requirements"), ("Michigan DNR: ORV trails and maps", "Roads", "https://www.michigan.gov/orvtrails"),
                     ("MDOT Mi Drive", "Roads", "https://mdotjboss.state.mi.us/MiDrive/map")],
           "unread": "the Hiawatha National Forest"},
    "MN": {"read": "December 27, 2026", "rule": "An ATV registered in another state may be used for up to 30 days in a row without Minnesota registration, but a visitor needs Minnesota’s nonresident trail pass on state and grant-in-aid trails.",
           "links": [("Minnesota law, section 84.922: ATV registration", "Permits", "https://www.revisor.mn.gov/statutes/cite/84.922"), ("511 Minnesota", "Roads", "https://511mn.org/")],
           "unread": "the Superior National Forest and the Minnesota DNR"},
    "MO": {"rule": "Missouri law keeps ATVs off its highways, apart from a few exceptions such as a city or county permit, and out of streams except at usual fords. Riders under 18 need a helmet.",
           "links": [("Missouri law, section 304.013: ATVs", "Rules", "https://revisor.mo.gov/main/OneSection.aspx?section=304.013"), ("Mark Twain National Forest: riding permits", "Permits", "https://www.fs.usda.gov/r09/marktwain/passes/motorcycle-atv-utv-and-mountain-bike-permits")]},
    "LA": {"rule": "The Kisatchie National Forest asks for a Louisiana registration on off-highway vehicles, and for a driver’s license from riders of 18 and older. The state’s own page was not read here, so ask before you haul a machine there.",
           "links": [("Kisatchie National Forest: Enduro Trail and its riding rules", "Rules", "https://www.fs.usda.gov/r08/kisatchie/recreation/trails/enduro-trail")], "unread": "the state of Louisiana"},
    "MS": {"read": "December 27, 2026", "rule": "Bethel closes after wet weather, sometimes for seven to ten days: call 601-528-6180 before you go. The fee is $10 a rider for each day.",
           "links": [("Bethel OHV Trails", "Permits", "https://www.fs.usda.gov/r08/mississippi/recreation/trails/bethel-ohv-trails")], "unread": "the Mississippi Department of Wildlife, Fisheries, and Parks"},
    "MT": {"rule": "Montana asks visitors for its Nonresident Temporary Use Permit, good for the calendar year and for trails only: on public roads the machine must be street legal. Residents need registration and, for the trails the state names, a trail pass.",
           "links": [("Montana Fish, Wildlife & Parks: off-highway vehicles", "Permits", "https://fwp.mt.gov/activities/off-highway-vehicles"), ("Montana 511", "Roads", "https://www.511mt.net/"),
                     ("Montana fire restrictions", "Fire", "https://www.mtfireinfo.org/pages/restrictions"), ("Montana Fish, Wildlife & Parks: restrictions and closures", "Closures", "https://fwp.mt.gov/news/current-closures-restrictions")]},
    "ME": {"rule": "Maine asks for an ATV registration of its own, also from visitors, who can buy one for seven days or a year. It is not permission to ride on anybody’s land.",
           "links": [("Maine law, title 12, section 13155: ATV registration", "Permits", "https://legislature.maine.gov/statutes/12/title12sec13155.html"), ("New England 511", "Roads", "https://newengland511.org/")],
           "unread": "the Maine Forest Service and Maine Inland Fisheries and Wildlife"},
    "NH": {"rule": "New Hampshire calls ATVs, UTVs and trail bikes OHRVs, and riders need the state’s registration for them. Its trail page says which club and state trails are open, trail by trail.",
           "links": [NH_TRAILS, ("New England 511", "Roads", "https://newengland511.org/")],
           "closures": [("Most ATV club trails in the north of the state were listed as closed, among them those around Pittsburg, Colebrook, Millsfield, North Stratford and Milan, and the Success Trail.", "The state’s list as read on December 26, 2026. It gives no reopening dates.", NH_TRAILS[0], "2027-05-01"),
                        ("State highways that are open to OHRVs in the riding season: closed to them.", "From November 1.", NH_TRAILS[0], "2027-05-01")],
           "unread": "the White Mountain National Forest, and the registration rules of New Hampshire Fish and Game"},
    "ND": {"read": "January 2, 2027", "rule": "North Dakota registers its residents’ off-highway vehicles for public land. Owners of a machine registered in another state must buy the state’s nonresident permit for public trails and lands, each year. School trust land is closed to all vehicles of the public, except on trails marked by the Game and Fish Department. On the Little Missouri National Grassland every vehicle has to stay on the Forest Service’s roads, by an order that runs to July 22, 2028.",
           "links": [("North Dakota Parks and Recreation: OHV permits and registration", "Permits", "https://www.parkrec.nd.gov/business/recreation-programs/highway-vehicles-ohv/ohv-permits-registration"), ("North Dakota Trust Lands: public access", "Rules", "https://www.land.nd.gov/publicaccess"),
                     ("Theodore Roosevelt National Park: current conditions", "Closures", "https://www.nps.gov/thro/planyourvisit/conditions.htm"), ("Dakota Prairie Grasslands: alerts", "Closures", "https://www.fs.usda.gov/r01/dpg/alerts"), ("The grassland’s order on vehicles", "Rules", "https://www.fs.usda.gov/r01/dpg/alerts/area-closure-vehicles-road-little-missouri-national-grassland")]},
    "MA": {"read": "January 2, 2027", "rule": "Massachusetts wants an ATV or other recreation vehicle registered, with the number on both sides, and a helmet on every rider. Registration opens no trail: ride only where whoever runs the land allows it. Driving on the beach of the national seashore needs the seashore’s own permit, for street-legal vehicles only.",
           "links": [("Massachusetts law, chapter 90B, section 22: registration", "Permits", "https://malegislature.gov/Laws/GeneralLaws/PartI/TitleXIV/Chapter90B/Section22"), ("Cape Cod National Seashore: oversand permits", "Permits", "https://www.nps.gov/caco/planyourvisit/orv-permits.htm"),
                     ("Cape Cod National Seashore: current conditions", "Closures", "https://www.nps.gov/caco/planyourvisit/conditions.htm")],
           "unread": "the Massachusetts Environmental Police and state parks, whose pages do not open for programs"},
    "NE": {"read": "December 28, 2026", "rule": "Nebraska does not register ATVs and utility vehicles, and state law limits where they may use a road: ask the sheriff of the county. The page read does not say what visitors need.",
           "links": [("Nebraska Department of Motor Vehicles: ATVs and UTVs", "Permits", "https://dmv.nebraska.gov/dvr/title/atvs-minibikes-and-utvs"), ("Nebraska 511", "Roads", "https://511.nebraska.gov/"),
                     ("Agate Fossil Beds: current conditions", "Closures", "https://www.nps.gov/agfo/planyourvisit/conditions.htm")],
           "unread": "the Nebraska National Forests and Grasslands and Nebraska’s state parks, whose pages do not open for programs"},
    "KS": {"read": "December 28, 2026", "rule": "Kansas law keeps ATVs off interstate, federal and state highways, except to cross them, and out of cities that have not allowed them. After sunset they need lights on any public road.",
           "links": [("Kansas law, 8-15,100: where ATVs may go", "Rules", "https://ksrevisor.gov/statutes/chapters/ch08/008_015_0100.html"), ("KanDrive, Kansas Department of Transportation", "Roads", "https://www.kandrive.gov/")],
           "unread": "the Cimarron National Grassland, whose pages do not open for programs"},
    "NM": {"rule": "New Mexico residents register the machines they use on public land. Visitors need no New Mexico permit if they carry proof of a valid OHV registration; those from a state that has none must buy one.",
           "links": [("New Mexico Department of Wildlife: visitors", "Permits", "https://ridenm.dgf.nm.gov/non-residents/"), ("New Mexico Department of Wildlife: residents", "Permits", "https://ridenm.dgf.nm.gov/new-mexico-residents/"),
                     ("BLM New Mexico: fire rules", "Fire", BLM_FIRE + "new-mexico/fire-restrictions")]},
    "NV": {"rule": "Nevada asks for registration and a decal on most machines over 70 cc built in 1976 or later. One registered in another state needs neither if it stays no more than 15 days.",
           "links": [("Nevada DMV: off-highway vehicles", "Permits", "https://dmv.nv.gov/ohv.htm"), ("Off Road Nevada: questions and answers", "Permits", "https://ohv.nv.gov/faq"), ("Nevada 511", "Roads", "https://www.nvroads.com/"),
                     ("Nevada Fire Info: restrictions", "Fire", "https://www.nevadafireinfo.org/restrictions")]},
    "NY": {"rule": "New York asks for ATV registration and liability insurance, and honors a valid registration from another state. ATVs may use public land only where signs allow them.",
           "links": [("New York DMV: ATV registration", "Permits", "https://dmv.ny.gov/registration/register-atv"), ("511NY", "Roads", "https://511ny.org/"),
                     ("New York DEC: High Peaks Wilderness Complex", "Closures", "https://dec.ny.gov/places/high-peaks-wilderness-complex")]},
    "OH": {"read": "December 27, 2026", "rule": "Ohio asks for registration of every off-highway motorcycle and all-purpose vehicle on public land. Visitors who live in another state may ride on that state’s registration if it has a similar law; other visitors need Ohio’s temporary permit. A registration from another state does not count for people who live in Ohio.",
           "links": [("Ohio law, section 4519.02: registration", "Permits", "https://codes.ohio.gov/ohio-revised-code/section-4519.02"), ("Ohio law, section 4519.09: visitors’ permit", "Permits", "https://codes.ohio.gov/ohio-revised-code/section-4519.09"),
                     ("OHGO: road conditions", "Roads", "https://www.ohgo.com/")]},
    "OK": {"rule": "Oklahoma has owners title and register ATVs, utility vehicles and off-road motorcycles once, and gives a decal. The rule as we read it does not say what visitors need, so ask before you haul a machine there.",
           "links": [("Oklahoma Administrative Code 260:135-7-144: registering off-road vehicles (Cornell copy)", "Permits", "https://www.law.cornell.edu/regulations/oklahoma/OAC-260-135-7-144"),
                     ("Wichita Mountains Wildlife Refuge", "Closures", "https://www.fws.gov/refuge/wichita-mountains")],
           "unread": "the Ouachita National Forest and Fort Sill"},
    "OR": {"rule": "Oregon asks for its ATV permit on land where ATVs are allowed. It accepts the permits of some states, California, Nevada and New Mexico among them, but not those of Arizona, Colorado, Idaho, Montana, Utah, Washington or Wyoming: riders from there buy Oregon’s. Riders of quads and off-road motorcycles also need the state’s ATV safety card, or a card from a state whose card Oregon accepts.",
           "links": [("Oregon Parks and Recreation: ATV permits", "Permits", "https://www.oregon.gov/oprd/atv/pages/atv-permits.aspx"), ("Oregon Parks and Recreation: ATV safety card", "Permits", "https://www.oregon.gov/oprd/ATV/pages/atv-safety-card.aspx"), ("TripCheck, Oregon Department of Transportation", "Roads", "https://tripcheck.com/"),
                     ("Oregon Department of Forestry: restrictions and closures", "Fire", "https://www.oregon.gov/odf/fire/pages/restrictions.aspx"), BLM_OR],
           "closures": [("Spring Recreation Site near the Snake River: campground closed after the Fox Fire. The day use area and boat ramp are not part of it.", "Order of September 3, 2026, until repairs are done.", BLM_OR[0], ""),
                        ("John Day Crossing, Gilliam County: dispersed camping area closed after a wildfire.", "Order of October 16, 2026. It gives no end date.", BLM_OR[0], "")]},
    "IL": {"read": "January 2, 2027", "rule": "Illinois law keeps ATVs and off-highway vehicles off public streets and roads unless the town, the county or the state has allowed them there; a driver’s license is needed on those roads. Sahara Woods, the state’s riding area near Harrisburg, opens Friday to Monday in its season, with a permit bought first.",
           "links": [("Illinois law on these machines and roads", "Permits", "https://www.ilga.gov/legislation/ilcs/fulltext?DocName=062500050K11-1426.1"), ("Sahara Woods State Recreation Area: OHV riding", "Permits", "https://dnr.illinois.gov/parks/offroad/park.saharawoods.html"), ("Shawnee National Forest: alerts", "Closures", "https://www.fs.usda.gov/r09/shawnee/alerts")]},
    "IN": {"read": "January 2, 2027", "rule": "Indiana registers off-road vehicles bought after December 31, 2003. A visitor’s registration from home counts for up to 20 days a year if it meets the home state’s law.",
           "links": [("Indiana Department of Natural Resources: registration", "Permits", "https://www.in.gov/dnr/state-parks/recreation/trails/off-roading/orvsnowmobile-registration/"), ("Indiana Dunes National Park: conditions", "Closures", "https://www.nps.gov/indu/planyourvisit/conditions.htm")]},
    "KY": {"read": "December 27, 2026", "rule": "Kentucky says that every ATV must be titled and that it does not register them. Its page does not say what it asks of visitors.",
           "links": [("Kentucky Transportation Cabinet: ATVs", "Permits", "https://drive.ky.gov/Vehicles/Pages/All-Terrain-Vehicles.aspx"), ("Daniel Boone National Forest: alerts", "Closures", "https://www.fs.usda.gov/r08/danielboone/alerts")],
           "closures": [("Red River Gorge and Indian Creek: Forest Roads 9, 9A and 9B, 10 (Chimney Top), 24 (Rock Bridge) and 39 (Tunnel Ridge, past Grays Arch) closed to motor vehicles for the winter.", "From December 10, 2026, until conditions improve in spring. No day is given.", "Daniel Boone National Forest, alerts", "2027-05-01"),
                        ("Red River Gorge: the suspension footbridge of the Sheltowee Trace near KY 715 is damaged and must not be used.", "Since March 4, 2023. No end date.", "Daniel Boone National Forest, alerts", "")],
           "unread": "Kentucky’s state parks"},
    "MD": {"read": "December 28, 2026", "rule": "Off-road vehicles in Maryland’s state forests need a yearly registration and sticker from the Department of Natural Resources, unless they are licensed for the road.",
           "links": [("Maryland Department of Natural Resources: off-road vehicles", "Permits", "https://dnr.maryland.gov/forests/pages/orv/register.aspx"), ("C&O Canal: current conditions", "Closures", "https://www.nps.gov/choh/planyourvisit/conditions.htm")],
           "closures": [("C&O Canal towpath by Dam No. 5, miles 106 to 106.8: detour on Dam No. 5 Road.", "As read on December 28, 2026. No opening day is given.", "Chesapeake and Ohio Canal National Historical Park", "")],
           "unread": "Maryland’s state parks and forests"},
    "NJ": {"read": "December 28, 2026", "rule": "New Jersey keeps ATVs and dirt bikes out of all its state parks and forests. Elsewhere they have to be registered and insured.",
           "links": [("New Jersey Motor Vehicle Commission: ATVs and dirt bikes", "Permits", "https://www.nj.gov/mvc/vehicletopics/mopedatv.htm"), ("Delaware Water Gap: current conditions", "Closures", "https://www.nps.gov/dewa/planyourvisit/conditions.htm")],
           "closures": [("Old Mine Road between Jager Road and Route 206: closed to all traffic for road work.", "Since April 6, 2026. No opening day is given.", "Delaware Water Gap National Recreation Area", ""),
                        ("Route 615 between Flatbrookville and Pompey Ridge Road: closed, because the ground is sliding.", "As read on December 28, 2026. No opening day is given.", "Delaware Water Gap National Recreation Area", "")],
           "unread": "New Jersey’s state parks and forests"},
    "PA": {"read": "December 28, 2026", "rule": "Pennsylvania wants an ATV registered and insured, with the papers carried on the ride.",
           "links": [("Pennsylvania DCNR: ATV riding", "Rules", "https://www.pa.gov/agencies/dcnr/recreation/what-to-do/atv-riding"), ("Delaware Water Gap: current conditions", "Closures", "https://www.nps.gov/dewa/planyourvisit/conditions.htm")],
           "closures": [("Dingmans Falls: trail, access road, parking and visitor center closed to everybody.", "As read on December 28, 2026. No opening day is given.", "Delaware Water Gap National Recreation Area", ""),
                        ("McDade Recreational Trail between the Pittman Orchard and Conashaugh trailheads: closed for nesting eagles.", "December 15 through July 15, every year.", "Delaware Water Gap National Recreation Area", "2027-07-16")],
           "unread": "Pennsylvania’s state parks and forests"},
    "NC": {"rule": "Off-highway machines need a pass at the riding areas of the national forests, each machine its own. The state does not register ATVs and utility vehicles, and asks ATV operators born on or after January 1, 1990 for a safety course certificate.",
           "links": [("Recreation.gov: riding passes of the National Forests in North Carolina", "Permits", "https://www.recreation.gov/activitypass/cfb68f20-51fc-11eb-8747-f6e20943d721"), ("DriveNC", "Roads", "https://www.drivenc.gov/"),
                     ("Blue Ridge Parkway: closed sections", "Roads", "https://www.nps.gov/blri/planyourvisit/roadclosures.htm")],
           "unread": "the National Forests in North Carolina"},
    "SC": {"read": "December 27, 2026", "rule": "Riders under 16 need a safety certificate, a helmet and eye protection on an ATV. The Enoree trail can close for wet weather: call 803-561-4025 before you go.",
           "links": [("Enoree OHV Trail", "Permits", "https://www.fs.usda.gov/r08/francismarionsumter/recreation/trails/enoree-ohv-trail"), ("South Carolina law: ATVs", "Rules", "https://www.scstatehouse.gov/code/t50c026.php")], "unread": "the South Carolina Department of Natural Resources"},
    "SD": {"rule": "South Dakota residents need a title and a plate for an off-road vehicle. For visitors the state sells an off-road vehicle permit, good for a year, for its roads and highways. Neither covers the Forest Service’s motor trails: those need a permit of their own.",
           "links": [("South Dakota Department of Revenue: off-road vehicles", "Permits", "https://dor.sd.gov/individuals/motor-vehicle/off-road-vehicles/"),
                     ("Black Hills National Forest: permits and rules", "Permits", "https://www.fs.usda.gov/r02/blackhills/recreation/ohv-information"), ("SD511", "Roads", "https://www.sd511.org/")],
           "unread": "the Black Hills National Forest and the Buffalo Gap National Grassland"},
    "TN": {"rule": "Riding in the North Cumberland Wildlife Management Area needs the state’s own permit since July 1, 2026, for at least one adult in each vehicle.",
           "links": [("SmartWay, Tennessee Department of Transportation", "Roads", "https://smartway.tn.gov/")],
           "unread": "the Tennessee Wildlife Resources Agency, whose pages do not open for programs, and the Cherokee National Forest"},
    "TX": {"rule": "Texas asks for its OHV decal on public land that is open to off-highway vehicles, and at places the state helped pay for. The decal opens no land that is closed to them. The state’s page does not say what visitors need, so ask before you haul a machine there.",
           "links": [("Texas Parks and Wildlife: Off-Highway Vehicle Program", "Permits", "https://tpwd.texas.gov/state-parks/texas-off-highway-program"), ("DriveTexas, Texas Department of Transportation", "Roads", "https://drivetexas.org/")]},
    "UT": {"rule": "Utah asks visitors for a permit for each machine, since September 8, 2026 also for most street-legal ones. Everyone who drives an off-highway vehicle on public land, residents and visitors, first needs Utah’s education certificate.",
           "links": [("Utah Outdoor Recreation: registration and permits", "Permits", "https://recreation.utah.gov/off-highway-vehicles/ohv-registration-and-permits/"),
                     ("Utah Outdoor Recreation: visitors’ permits", "Permits", "https://recreation.utah.gov/off-highway-vehicles/ohv-registration-and-permits/non-resident-ohv-permits/"),
                     ("UDOT Traffic", "Roads", "https://www.udottraffic.utah.gov/"), ("Utah Forestry, Fire and State Lands", "Fire", "https://ffsl.utah.gov/wildland-fire/"), BLM_UT],
           "closures": [("BLM land in Utah: no fireworks, explosives or exploding targets (order UT914-25-001).", "Since June 18, 2025, until BLM withdraws it.", BLM_UT[0], "")]},
    "VT": {"rule": "On the VASA trail system, on state land opened to ATVs and on most highways, an ATV must be registered and carry a VASA Trail Access Decal. A registration from the owner’s home state counts, but visitors need the decal too. Neither one is permission to ride on anybody’s land.",
           "links": [("Vermont law, title 23, section 3502", "Permits", "https://legislature.vermont.gov/statutes/section/23/031/03502"), ("VASA, the ATV clubs of Vermont", "Permits", "https://www.vtvasa.org/"), ("New England 511", "Roads", "https://newengland511.org/")],
           "unread": "the Green Mountain National Forest"},
    "WA": {"rule": "Washington asks for ORV registration, renewed every year. A registration from Oregon does not count here, because Oregon has no sales tax. For visitors the state has a vehicle ORV permit that is good for 60 days.",
           "links": [("Washington Department of Licensing: ORV registration", "Permits", "https://dol.wa.gov/vehicles-and-boats/vehicles/vehicle-registration/register-road-vehicles/registering-road-vehicles-and-motorcycles"),
                     ("Washington: vehicle ORV permit for visitors", "Permits", "https://www.oria.wa.gov/site/alias__oria/mid__12357/403/handbook-entry?ItemID=2162"), ("Washington State Department of Transportation", "Roads", "https://wsdot.wa.gov/travel"),
                     ("Washington Department of Natural Resources: burn restrictions", "Fire", "https://dnr.wa.gov/wildfire-resources/outdoor-burning/burn-restrictions"),
                     ("Washington Department of Natural Resources: recreation sites by region", "Closures", "https://www.dnr.wa.gov/open"), BLM_OR]},
    "VA": {"rule": "Virginia wants a helmet on every ATV rider. Riders on the Spearhead Trails need its permit, children too.",
           "links": [("Spearhead Trails: closed parts", "Closures", "https://www.spearheadtrails.com/pages/trail-closures"), ("Virginia law, section 46.2-915.1: ATVs", "Rules", "https://law.lis.virginia.gov/vacode/title46.2/chapter8/section46.2-915.1/"), ("511 Virginia", "Roads", "https://511.vdot.virginia.gov/")], "unread": "the George Washington and Jefferson National Forests"},
    "WV": {"rule": "Every rider on the Hatfield-McCoy trails needs the trail authority’s permit, good until December 31 of the year it is bought.",
           "links": [("Hatfield-McCoy Trails: permits", "Permits", "https://trailsheaven.com/how-to-get-a-permit/"), ("Hatfield-McCoy Trails: maps", "Rules", "https://trailsheaven.com/trail-maps/")]},
    "WI": {"read": "December 27, 2026", "rule": "Wisconsin asks for a trail pass on ATVs and UTVs from other states on its public ATV trails and routes, and for registration on Wisconsin’s own.",
           "links": [("Wisconsin law, section 23.33: ATVs and UTVs", "Permits", "https://docs.legis.wisconsin.gov/statutes/statutes/23/33"), ("511 Wisconsin", "Roads", "https://511wi.gov/")],
           "unread": "the Black River State Forest and the Clark County Forest"},
    "WY": {"rule": "Wyoming asks $15 a year for a decal on every machine on its ORV trails, good until December 31. The state parks page did not answer when this was written, so ask there what visitors need.",
           "links": [("Wyoming 511", "Roads", "https://www.wyoroad.info/"), ("Wyoming State Forestry Division: fire restrictions by county", "Fire", "https://wsfd.wyo.gov/fire/fire-management/"),
                     ("BLM Wyoming: fire rules", "Fire", BLM_FIRE + "wyoming/fire-restrictions")]},
}

CANY = "Canyonlands National Park: road conditions"
YOSE = "Yosemite National Park: current conditions"
RAIN, RAIN_ROAD = "Mount Rainier National Park: alerts", "Mount Rainier National Park: road status"
NOCA, NOCA_FIRE = "North Cascades National Park: road conditions", "North Cascades National Park: fire closures"
RUBY = "Ruby Lake National Wildlife Refuge"
GMUG = "Grand Mesa, Uncompahgre and Gunnison"

PLACE = {
    "pine-creek-gorge": {"rule": "In the state forests ATVs may use only the trails designated for them. State parks and state game lands are closed to them. Ask the forest district which trails are open.",
                         "links": [("Pennsylvania DCNR: ATV riding", "Rules", "https://www.pa.gov/agencies/dcnr/recreation/what-to-do/atv-riding"), ("Leonard Harrison State Park: hiking", "Closures", "https://www.pa.gov/agencies/dcnr/recreation/where-to-go/state-parks/find-a-park/leonard-harrison-state-park/hiking"),
                                   ("Colton Point State Park: hiking", "Closures", "https://www.pa.gov/agencies/dcnr/recreation/where-to-go/state-parks/find-a-park/colton-point-state-park/hiking")],
                         "unread": "the state forest districts", "read": "January 1, 2027"},
    "allegheny-national-forest": {"rule": "The forest’s ATV trails need its own ATV permit, and they have seasons. Ask the forest office, 814-723-5150.",
                                  "links": [("Pennsylvania DCNR: ATV riding", "Permits", "https://www.pa.gov/agencies/dcnr/recreation/what-to-do/atv-riding"), ("Kinzua Bridge State Park", "Closures", "https://www.pa.gov/agencies/dcnr/recreation/where-to-go/state-parks/find-a-park/kinzua-bridge-state-park")],
                                  "closures": [("Kinzua Bridge: the skywalk and the Kinzua Creek Trail are closed for repair.", "As read on January 1, 2027. A project of several years; no end is given.", "Kinzua Bridge State Park", "")],
                                  "unread": "the Allegheny National Forest", "read": "January 1, 2027"},
    "allegany-state-park": {"rule": "Parts of the park are in hunting use in season. Read its hunting page, and ask the park which roads are open.",
                            "links": [("Allegany State Park: hunting rules and seasonal roads 2026-27", "Closures", "https://parks.ny.gov/sites/default/files/2026-08/Allegany%20State%20Park%20Hunting%20Regulations%202026-27.pdf")],
                            "closures": [("Allegany State Park: the seasonal roads are closed to vehicles, except snowmobiles.", "Since December 20, 2026. The page gives no opening day.", "Allegany State Park", "2027-04-30")],
                            "read": "January 1, 2027"},
    "land-between-the-lakes": {"rule": "Off-highway machines ride at Turkey Bay only, from dawn to dark, each with that area’s permit: $20 for one to three days, $100 a year. Its trails close when the ground is soaked: call 800-525-7077 first.",
                         "links": [("Land Between the Lakes: alerts", "Closures", "https://www.landbetweenthelakes.us/alerts/"), ("Turkey Bay OHV Area", "Permits", "https://www.landbetweenthelakes.us/visit/turkey-bay-off-highway-vehicle-ohv-area/")],
                         "closures": [("The Pickett Loop, and the Fort Henry trails between points 1 and 23, closed: a tornado damaged them.", "Since February 3, 2026. No end is given.", "Land Between the Lakes, alerts", "2027-06-30"),
                                      ("Wildlife refuges closed for the winter.", "Until March 15, 2027.", "Land Between the Lakes, alerts", "2027-03-15")],
                         "read": "January 2, 2027"},
    "mammoth-cave": {"rule": "Camping in the backcountry and along the rivers needs a permit, $10 a trip. Bicycles are for the railroad trail, the Big Hollow Trail and roads.",
                         "links": [("Mammoth Cave National Park: conditions", "Closures", "https://www.nps.gov/maca/planyourvisit/conditions.htm"), ("Mammoth Cave National Park: backcountry camping", "Permits", "https://www.nps.gov/maca/planyourvisit/backctrycamping.htm")],
                         "read": "January 2, 2027"},
    "garden-of-the-gods": {"rule": "Garden of the Gods, Bay Creek and Lusk Creek wildernesses are closed to horses from December 1 to March 31, and a group there is 10 people at most. Bicycles are for forest roads and a few trails on the forest’s own list. No climbing at the Garden of the Gods Observation Trail or Rim Rock.",
                         "links": [("Shawnee National Forest: wilderness and watershed order", "Rules", "https://www.fs.usda.gov/r09/shawnee/alerts/09-08-25-03-shawnee-wilderness-and-watersheds"), ("Shawnee National Forest: bicycles", "Rules", "https://www.fs.usda.gov/r09/shawnee/recreation/opportunities/biking"), ("Shawnee National Forest: alerts", "Closures", "https://www.fs.usda.gov/r09/shawnee/alerts")],
                         "read": "January 2, 2027"},
    "cuyahoga-valley": {"rule": "Bicycles are for roads, the Towpath Trail, the East Rim trails and a few short connectors. The East Rim trails close from 11 pm to 6 am, and whenever the park’s signs or website say so.",
                         "links": [("Cuyahoga Valley National Park: conditions", "Closures", "https://www.nps.gov/cuva/planyourvisit/conditions.htm")],
                         "closures": [("Towpath Trail closed between the Boston trailhead and Lock 29.", "Tentative dates of the park: August 24, 2026, to May 28, 2027.", "Cuyahoga Valley National Park, conditions", "2027-05-28"),
                                      ("Dickerson Run Trail closed.", "Until further notice.", "Cuyahoga Valley National Park, conditions", "2027-06-30")],
                         "read": "January 2, 2027"},
    "indiana-dunes": {"rule": "The national park asks for an entrance pass: $25 for a vehicle, $15 for a person on foot or by bicycle, good for 7 days. The state park has a fee of its own. Bicycles are not allowed on the dirt and sand trails.",
                         "links": [("Indiana Dunes National Park: conditions", "Closures", "https://www.nps.gov/indu/planyourvisit/conditions.htm"), ("Indiana Dunes National Park: fees", "Permits", "https://www.nps.gov/indu/planyourvisit/fees.htm")],
                         "read": "January 2, 2027"},
    "little-river-canyon": {"rule": "The preserve is open from sunrise to sunset and has no camping. Canyon Mouth Park has hours and a fee of its own, $15 for a vehicle.",
                         "links": [("Little River Canyon National Preserve: conditions", "Closures", "https://www.nps.gov/liri/planyourvisit/conditions.htm")],
                         "read": "January 2, 2027"},
    "tallulah-gorge": {"rule": "The gorge floor needs a free permit of the same day, 100 a day at most, after a safety talk at 8 am, 10 am or noon. None on days of water releases. Call 706-754-7981 first.",
                         "links": [("Tallulah Gorge State Park", "Permits", "https://gastateparks.org/TallulahGorge"), ("Chattahoochee-Oconee National Forests: road dates", "Roads", "https://www.fs.usda.gov/r08/chattahoochee-oconee/alerts/seasonal-forest-road-closures"), ("Chattahoochee-Oconee National Forests: call before you haul", "Closures", "https://www.fs.usda.gov/r08/chattahoochee-oconee/alerts/atv-and-ohv-call-you-haul")], "unread": "the Nantahala National Forest in North Carolina",
                         "closures": [("Forest Road 153A, Tuckaluge Spur, closed by a landslide.", "Until further notice.", "Chattahoochee-Oconee National Forests, alerts", "2027-06-30")],
                         "read": "January 2, 2027"},
    "south-cumberland": {"rule": "Savage Gulf and Fiery Gizzard: camping only at the parks’ own sites, booked ahead. Prentice Cooper State Forest closes to everyone but drawn hunters on hunt days.",
                         "links": [("Savage Gulf State Park", "Rules", "https://tnstateparks.com/parks/savage-gulf"), ("Fiery Gizzard State Park", "Rules", "https://tnstateparks.com/parks/fiery-gizzard")],
                         "read": "December 28, 2026"},
    "big-bend": {"rule": "Every vehicle in the national park needs a registration and a plate for public highways. ATVs, UTVs and the Texas off-highway plate are not allowed, and nobody may drive off the roads. For Big Bend Ranch State Park ask at Barton Warnock, 432-424-3327, or Fort Leaton, 432-229-3613.",
                 "links": [("Big Bend National Park: current conditions", "Roads", "https://www.nps.gov/bibe/planyourvisit/conditions.htm"), ("Big Bend National Park: the superintendent’s rules", "Rules", "https://www.nps.gov/bibe/learn/management/superintendents-compendium.htm"),
                           ("Big Bend Ranch State Park", "Permits", "https://tpwd.texas.gov/state-parks/big-bend-ranch")],
                 "closures": [("Black Gap Road: closed, unsafe since the flash floods of 2025.", "The park’s page of December 10, 2026. Until further notice.", "Big Bend National Park: current conditions", "")],
                 "read": "December 27, 2026"},
    "sam-houston-national-forest": {"rule": "Machines on the motor trails need the state’s OHV decal. Ask the ranger office in New Waverly, 936-344-6205, about the forest’s own trail pass and whether the trails are open: they close when the ground is wet.",
                                    "links": [("Texas Parks and Wildlife: Off-Highway Vehicle Program", "Permits", "https://tpwd.texas.gov/state-parks/texas-off-highway-program")],
                                    "unread": "the National Forests and Grasslands in Texas"},
    "hot-springs-lake-ouachita": {"rule": "Trail and road closures: Hot Springs National Park 501-620-6715, Lake Ouachita State Park 501-767-9366.",
                                  "links": [("Hot Springs National Park: current conditions", "Closures", "https://www.nps.gov/hosp/planyourvisit/conditions.htm")],
                                  "unread": "the Ouachita National Forest"},
    "lake-meredith": {"rule": "To ride at Blue Creek or Rosita Flats each machine needs the park’s own permit, which is free and ends on December 31, and the Texas OHV decal. Helmets and eye protection are asked of every rider, and a whip with a flag on ATVs.",
                      "links": [("Lake Meredith: off-highway vehicles", "Permits", "https://www.nps.gov/lamr/planyourvisit/ohv-off-highway-vehicles.htm")]},
    "chickasaw": {"rule": "In winter the Central and Rock Creek campgrounds and part of Buckhorn are closed. East of U.S. 177 no alcohol is allowed from May 1 through September 30.",
                  "links": [("Chickasaw National Recreation Area: current conditions", "Closures", "https://www.nps.gov/chic/planyourvisit/conditions.htm")]},
    "brock-creek-mill-creek": {"rule": "Mill Creek costs $3 a day for each ATV or other machine. Helmets, spark arresters and mufflers are asked for under state law. No camping at its trailhead, and no ATVs in the campgrounds.",
                               "links": [("Ozark National Forest: Mill Creek Trail", "Permits", "https://www.fs.usda.gov/r08/ozark-stfrancis/recreation/mill-creek-trail"), ("Ozark National Forest: alerts", "Closures", "https://www.fs.usda.gov/r08/ozark-stfrancis/alerts")]},
    "chadwick": {"rule": "Everyone on a machine or a mountain bike needs a sticker or day tag: $10 a day or $60 a year for off-highway vehicles, $3 or $20 for mountain bikes. They are not sold at the trailheads.",
                 "links": [("Mark Twain National Forest: riding permits", "Permits", "https://www.fs.usda.gov/r09/marktwain/passes/motorcycle-atv-utv-and-mountain-bike-permits"), ("Mark Twain National Forest: Chadwick trails", "Rules", "https://www.fs.usda.gov/r09/marktwain/recreation/trails/chadwick-motorized-trails-system")],
                 "closures": [("Trails 115, 115A and 115B: closed for a timber sale.", "Since December 15, 2026, for up to two years.", "Mark Twain National Forest: Chadwick trails", "2027-03-27")], "read": "December 27, 2026"},
    "sutton-bluff": {"rule": "Everyone on a machine or a mountain bike needs a sticker or day tag: $7 a day or $45 a year for off-highway vehicles, $3 or $20 for mountain bikes. Reynolds County asks for its own permit on the roads between the trails.",
                     "links": [("Mark Twain National Forest: riding permits", "Permits", "https://www.fs.usda.gov/r09/marktwain/passes/motorcycle-atv-utv-and-mountain-bike-permits"), ("Mark Twain National Forest: Sutton Bluff trails", "Closures", "https://www.fs.usda.gov/r09/marktwain/recreation/trails/sutton-bluff-atv-and-motorcycle-trail")],
                     "closures": [("Trails 4 and 5: closed after a flood. Trail 12: closed, its bridge is not safe.", "The forest’s page as read on December 27, 2026. No end date.", "Mark Twain National Forest: Sutton Bluff trails", "")], "read": "December 27, 2026"},
    "kisatchie": {"rule": "The motor trails cost $5 a day. Rain closes them: the forest’s trail line is 318-473-7069.",
                  "links": [("Kisatchie National Forest: trail status", "Closures", "https://www.fs.usda.gov/r08/kisatchie/recreation/highway-vehicle-trail-status"), ("Kisatchie National Forest: Enduro Trail and its riding rules", "Rules", "https://www.fs.usda.gov/r08/kisatchie/recreation/trails/enduro-trail")],
                  "closures": [("Enduro Trail: all loops closed after a hurricane. It has to be rebuilt.", "The forest’s status of December 8, 2026. No end date.", "Kisatchie National Forest: trail status", ""),
                               ("Sandstone Trail: closed to motor vehicles every year from January 1 until the first week of May.", "The forest’s pages differ by a day: January 1 or 2.", "Kisatchie National Forest: trail status", "")], "read": "December 27, 2026"},
    "franklin-mountains": {"rule": "The state park often fills up, and it advises booking a day pass ahead. The gate closes at 5 p.m. Park office 915-444-9100.",
                           "links": [("Franklin Mountains State Park", "Hours and passes", "https://tpwd.texas.gov/state-parks/franklin-mountains")]},
    "enchanted-rock": {"rule": "Book a day pass ahead. The Summit Trail may close in wet weather, and most trails close 30 minutes after sunset. Park office 830-685-3636.",
                       "links": [("Enchanted Rock State Natural Area", "Hours and passes", "https://tpwd.texas.gov/state-parks/enchanted-rock")]},
    "palo-duro-canyon": {"rule": "The park fills up, and it advises booking a day pass ahead. Trails close in wet weather and great heat: call 806-488-2227.",
                         "links": [("Palo Duro Canyon State Park", "Closures", "https://tpwd.texas.gov/state-parks/palo-duro-canyon")]},
    "guadalupe-mountains": {"rule": "Carlsbad Cavern lets people in by timed ticket. The park advises booking ahead. For closed trails call Guadalupe Mountains at 915-828-3251 and Carlsbad Caverns at 575-236-1309.",
                            "links": [("Guadalupe Mountains National Park: current conditions", "Closures", "https://www.nps.gov/gumo/planyourvisit/conditions.htm"), ("Carlsbad Caverns National Park: current conditions", "Closures", "https://www.nps.gov/cave/planyourvisit/conditions.htm")],
                            "closures": [("Carlsbad Caverns: Walnut Canyon Desert Drive, Rattlesnake Canyon, Juniper Ridge, and Guadalupe Ridge from the visitor center to the Slaughter Canyon Trail were closed after a flood.", "The park’s page of May 5, 2025. No end date.", "Carlsbad Caverns National Park: current conditions", "")],
                            "read": "December 27, 2026", "unread": "the Lincoln National Forest"},
    "little-sahara-oklahoma": {"rule": "Drivers and passengers pay by the day; children under 10 ride free. Each vehicle needs a whip that reaches 10 feet above the ground, with a solid orange flag of 6 by 12 inches near its tip. Riders under 18 need a helmet unless the vehicle has a roll cage. Walking in the riding area is not allowed. The park’s number is 580-824-1471.",
                               "links": [("Little Sahara State Park: fees and riding rules", "Rules", "https://www.travelok.com/state-parks/little-sahara-state-park")]},
    "wayne-national-forest": {"read": "December 27, 2026", "rule": "Every rider and passenger aged 16 or older needs the forest’s trail pass on the motor trails. Helmets and eye protection are required.",
                     "links": [("Wayne National Forest: season dates", "Closures", "https://www.fs.usda.gov/r09/wayne/recreation"), ("Wayne National Forest: trail passes", "Permits", "https://www.fs.usda.gov/r09/wayne/passes"),
                               ("Wayne National Forest: alerts", "Closures", "https://www.fs.usda.gov/r09/wayne/alerts")],
                     "closures": [("All motor trails of the Wayne National Forest, Monday Creek and Hanging Rock among them: closed for the winter.", "Since December 7, 2026. The forest opens them on the first Friday in April.", "Wayne National Forest: season dates", "2027-04-02"),
                                  ("Greendale Connector, Greendale, Kacklemacker Loop and Bobcat trails at Monday Creek: closed to everybody during a timber harvest.", "From May 6 to December 31, 2026.", "Wayne National Forest: alerts", "2026-12-31"),
                                  ("Perry State Forest, all-purpose vehicle area: closed for the winter.", "From December 7, 2026 to April 2, 2027.", "Perry State Forest", "2027-04-02")]},
    "big-cypress": {"rule": "Every off-road vehicle needs the preserve’s permit, $100 a year, and its driver the preserve’s course. The trails are closed to them from 10 pm to 5 am, and all secondary trails are closed. Ask at Oasis which primary trails are open today.",
                    "links": [("Big Cypress National Preserve: closures", "Closures", "https://www.nps.gov/bicy/planyourvisit/closures.htm"), ("Big Cypress National Preserve: off-road vehicles", "Permits", "https://www.nps.gov/bicy/planyourvisit/orv-use.htm")],
                    "closures": [("All secondary off-road vehicle trails, and the Addition Lands for off-road vehicles, closed.", "Until further notice.", "Big Cypress National Preserve, closures", "2027-06-30")],
                    "read": "January 2, 2027"},
    "everglades": {"rule": "An entrance pass is needed: $35 for a vehicle for 7 days, and $100 more for each visitor from 16 years who does not live in the United States and has no annual pass. Every night in the wilderness needs a permit.",
                   "links": [("Everglades National Park: conditions", "Closures", "https://www.nps.gov/ever/planyourvisit/conditions.htm"), ("Everglades National Park: fees", "Permits", "https://www.nps.gov/ever/planyourvisit/fees.htm")],
                   "closures": [("East Everglades day-use area closed: Southwest 168th Street west to Southwest 237th Avenue, and all of Southwest 237th Avenue.", "No end is given. The park’s page is of September 9, 2026.", "Everglades National Park, conditions", "2027-06-30"),
                                ("Johnson Key and Shark Point chickees and Little Rabbit Key closed for repairs.", "No end is given.", "Everglades National Park, conditions", "2027-06-30")],
                   "read": "January 2, 2027"},
    "ocala": {"read": "December 27, 2026", "rule": "Riders under 16 need a safety course, a helmet, goggles and boots. Everybody needs the forest’s pass.",
              "links": [("National Forests in Florida: alerts", "Closures", "https://www.fs.usda.gov/r08/florida/alerts"), ("Delancy Loops OHV Trail", "Closures", "https://www.fs.usda.gov/r08/florida/recreation/delancy-loops-ohv-trail")],
              "closures": [("Delancy Loops east of Forest Road 21: closed.", "December 5 to January 5, by a page last changed on December 10, 2025.", "Delancy Loops OHV Trail", "2027-01-05")]},
    "wolf-pen-gap": {"rule": "The trails have riding seasons, and the map shows the dates of the Forest Service’s motor vehicle use records. A trail can also close for wet ground or repairs, which the map does not know: call the Mena Ranger District at 479-394-2382 before you go.",
                     "unread": "the Ouachita National Forest"},
    "buffalo-river": {"rule": "For closed trails, high water and road conditions call the park at 870-439-2502.",
                      "links": [("Buffalo National River: hiking trails and camping rules", "Rules", "https://www.nps.gov/buff/planyourvisit/hiking-trails.htm"),
                                ("Buffalo National River: current conditions", "Closures", "https://www.nps.gov/buff/planyourvisit/conditions.htm")],
                      "unread": "the Ozark-St. Francis National Forests, which manage much of the land here"},
    "wichita-mountains": {"rule": "All camping in the refuge needs a reservation. Do not walk up to the bison or the longhorns. The refuge’s number is 580-429-3222.",
                          "links": [("Wichita Mountains Wildlife Refuge", "Rules", "https://www.fws.gov/refuge/wichita-mountains")],
                          "unread": "Fort Sill"},
    "black-hills": {"rule": "Every vehicle on a motor trail needs the Black Hills National Forest Motorized Trail Permit on the South Dakota side, and a Wyoming State ORV Permit on the Wyoming side.",
                    "links": [("Black Hills National Forest: permits and rules", "Permits", "https://www.fs.usda.gov/r02/blackhills/recreation/ohv-information")],
                    "unread": "the Black Hills National Forest"},
    "white-mountains": {"links": [NH_TRAILS], "unread": "the White Mountain National Forest"},
    "acadia": {"read": "December 27, 2026", "rule": "A car needs a reservation for the Cadillac Summit Road in the season (May 20 to October 25 in 2026), besides the park’s entrance pass.",
               "links": [("Acadia National Park: vehicle reservations", "Permits", "https://www.nps.gov/acad/planyourvisit/vehicle_reservations.htm"), ("Acadia National Park: current conditions", "Closures", "https://www.nps.gov/acad/planyourvisit/conditions.htm"),
                         ("Acadia National Park: winter", "Closures", "https://www.nps.gov/acad/planyourvisit/winter.htm")],
               "closures": [("Park Loop Road and the road up Cadillac Mountain: closed to cars, except two short parts at Jordan Pond and by Sand Beach.", "Each winter, December 1 to April 14.", "Acadia National Park: winter", "2027-04-14")]},
    "baxter-state-park": {"read": "December 27, 2026", "rule": "Only cars with a reservation are sure of a place at the Katahdin trailheads from June to mid-October, and only if they are in line at the Togue Pond Gate by 7 a.m.",
               "links": [("Baxter State Park: day use and passes", "Permits", "https://baxterstatepark.org/general-info/"), ("Baxter State Park: conditions report", "Closures", "https://baxterstatepark.org/conditions-report/")],
               "closures": [("All park roads: closed to vehicles.", "For the season, by the park’s notice of December 9, 2026. It gives no opening day.", "Baxter State Park", "2027-05-01")]},
    "theodore-roosevelt-maah-daah-hey": {"read": "January 2, 2027", "rule": "The Maah Daah Hey Trail is for feet, hooves and bicycles, and inside the national park not for bicycles, not even pushed or carried. A night in the park’s backcountry needs its free permit. On the grassland every vehicle has to stay on the Forest Service’s roads, by an order that runs to July 22, 2028, and firewood from other states, from quarantined counties or from sellers without a certificate stays out.",
                   "links": [("Theodore Roosevelt National Park: current conditions", "Closures", "https://www.nps.gov/thro/planyourvisit/conditions.htm"), ("Bicycles in the park", "Rules", "https://www.nps.gov/thro/planyourvisit/bicycling.htm"), ("Backcountry permits", "Permits", "https://www.nps.gov/thro/planyourvisit/backcountry-camping.htm"), ("Fees", "Permits", "https://www.nps.gov/thro/planyourvisit/fees.htm"), ("The park’s own rules", "Rules", "https://www.nps.gov/thro/learn/management/superintendent-s-compendium.htm"), ("Dakota Prairie Grasslands: alerts", "Closures", "https://www.fs.usda.gov/r01/dpg/alerts"), ("The grassland’s order on vehicles", "Rules", "https://www.fs.usda.gov/r01/dpg/alerts/area-closure-vehicles-road-little-missouri-national-grassland")]},
    "catskills": {"read": "January 2, 2027", "rule": "No camping above 3,500 feet between March 21 and December 21. In Peekamoose Valley a permit is needed from May 15 to September 15.",
                   "links": [("New York DEC: Catskill backcountry information", "Closures", "https://dec.ny.gov/things-to-do/hiking/catskill-backcountry-information"), ("Kaaterskill Falls and Clove", "Rules", "https://dec.ny.gov/places/kaaterskill-wild-forest"), ("Indian Head Wilderness and the Devil’s Path", "Rules", "https://dec.ny.gov/places/indian-head-wilderness"), ("Slide Mountain Wilderness", "Rules", "https://dec.ny.gov/places/slide-mountain-wilderness")]},
    "harriman-bear-mountain": {"read": "January 2, 2027", "rule": "Both parks close from dusk to dawn. Two connections of the Victory Trail at Lake Sebago and several trails near the Bear Mountain Inn are closed or moved by building work into 2027.",
                   "links": [("Harriman State Park", "Closures", "https://parks.ny.gov/visit/state-parks/harriman-state-park"), ("Bear Mountain State Park", "Closures", "https://parks.ny.gov/visit/state-parks/bear-mountain-state-park"), ("New York-New Jersey Trail Conference: trail alerts", "Closures", "https://www.nynjtc.org/trail-alerts")]},
    "shawangunks": {"read": "January 2, 2027", "rule": "Minnewaska asks for a fee at the gate and closes its carriage roads to bicycles in winter. Mohonk Preserve is private: everybody needs its day pass or a membership.",
                   "links": [("Minnewaska State Park Preserve", "Closures", "https://parks.ny.gov/visit/state-parks/minnewaska-state-park-preserve"), ("Mohonk Preserve: hours and fees", "Permits", "https://www.mohonkpreserve.org/visit/hours-and-fees/")]},
    "cape-cod": {"read": "January 2, 2027", "rule": "Driving on the sand needs the seashore’s oversand permit, and the route is open from April 15 to November 15 as far as the nesting birds and the tide allow. No bicycles on beaches or dunes.",
                   "links": [("Cape Cod National Seashore: current conditions", "Closures", "https://www.nps.gov/caco/planyourvisit/conditions.htm"), ("Oversand permits", "Permits", "https://www.nps.gov/caco/planyourvisit/orv-permits.htm"), ("Rules of the oversand route", "Rules", "https://www.nps.gov/caco/planyourvisit/orv-corridor-rules-and-regulations.htm"), ("The superintendent’s rules", "Rules", "https://home.nps.gov/caco/learn/management/compendium.htm"), ("Monomoy refuge", "Rules", "https://www.fws.gov/refuge/monomoy")]},
    "adirondack-high-peaks": {"rule": "The trails that start at the Adirondack Mountain Reserve (Ausable Club) need a reservation from May 1 to October 31, and no dogs are allowed there.",
               "links": [("New York DEC: High Peaks Wilderness Complex", "Closures", "https://dec.ny.gov/places/high-peaks-wilderness-complex")]},
    "boundary-waters": {"read": "December 27, 2026", "rule": "From May 1 to September 30 a quota permit is needed to stay overnight or to enter with a motor. Booking ahead is advised; what is left is given out on the day or the day before. For a day trip on foot or by paddle, and in the cold months, a self-issued permit is filled in on the spot.",
               "links": [("Recreation.gov: Boundary Waters permits", "Permits", "https://www.recreation.gov/permits/233396")],
               "unread": "the Superior National Forest. Some hiking trails were closed after the fires of July 2026"},
    "superior-hiking-trail": {"read": "December 27, 2026", "links": [("Superior Hiking Trail Association: trail conditions", "Closures", "https://superiorhiking.org/trail-conditions/")],
               "closures": [("Bridges out: West Branch Palisade Creek, and East Branch Baptism River between Lake County Road 7 and Sonju Lake Road, with a short detour. The other bridge over that river, near the Finland Community Center, takes one person at a time.", "On the association’s page of December 27, 2026. No end date.", "Superior Hiking Trail Association", "2027-05-01"),
                            ("Spirit Mountain Loop, the western spur at the bottom.", "Each winter, November 1 to May 1.", "Superior Hiking Trail Association", "2027-05-01")]},
    "black-river-falls": {"read": "December 27, 2026", "links": [("Jackson County Forestry and Parks: trail conditions", "Closures", "https://www.co.jackson.wi.us/forestry-parks")],
               "unread": "Jackson County, Clark County and the Black River State Forest"},
    "isle-royale": {"read": "December 27, 2026", "rule": "Everyone aged 16 or older pays an entrance fee for each day. Every night needs a camping permit, free on arrival for up to six people.",
               "links": [("Isle Royale: fees", "Permits", "https://www.nps.gov/isro/planyourvisit/fees.htm"), ("Isle Royale: seasons", "Closures", "https://www.nps.gov/isro/planyourvisit/hours.htm")],
               "closures": [("The whole island and the islands around it: closed to all visitors.", "Every winter, November 1 to April 15.", "Isle Royale National Park", "2027-04-15")]},
    "sleeping-bear-dunes": {"read": "December 27, 2026", "rule": "Everyone aged 16 or older needs an entrance pass; a vehicle’s pass covers the people in it.",
               "links": [("Sleeping Bear Dunes: fees and passes", "Permits", "https://www.nps.gov/slbe/planyourvisit/fees.htm"), ("Sleeping Bear Dunes: current conditions", "Closures", "https://www.nps.gov/slbe/planyourvisit/conditions.htm")],
               "closures": [("North and South Manitou islands: all facilities, docks and utilities closed.", "Until the work on the docks, buildings and utilities is complete, by the park’s page of December 17, 2026. No end date.", "Sleeping Bear Dunes National Lakeshore: current conditions", "2027-05-01"),
                            ("Pierce Stocking Scenic Drive: closed to vehicles.", "For the winter and spring, by the park’s page of December 17, 2026.", "Sleeping Bear Dunes National Lakeshore: current conditions", "2027-05-01")]},
    "porcupine-mountains": {"links": [("Michigan DNR: closures", "Closures", "https://www.michigan.gov/dnrclosures")], "unread": "the Michigan DNR and the Ottawa National Forest"},
    "silver-lake-dunes": {"links": [("Michigan DNR: Silver Lake ORV area", "Closures", "https://www.michigan.gov/dnr/things-to-do/orv-riding/silver-lake"), ("Michigan DNR: what you need to ride at Silver Lake", "Permits", "https://www.michigan.gov/dnr/things-to-do/orv-riding/silver-lake/what-i-need-to-ride")],
               "unread": "the Huron-Manistee National Forests"},
    "apostle-islands": {"read": "December 27, 2026", "rule": "No entrance pass is needed. Camping, docking and parking at some places cost a fee.",
               "links": [("Apostle Islands: conditions", "Closures", "https://www.nps.gov/apis/planyourvisit/conditions.htm"), ("Apostle Islands: fees", "Permits", "https://www.nps.gov/apis/planyourvisit/fees.htm")]},
    "hayward-cable": {"links": [("Wisconsin DNR: ATV and UTV riding", "Permits", "https://dnr.wisconsin.gov/topic/atv")], "unread": "the Chequamegon-Nicolet National Forest and the counties"},
    "devils-lake": {"links": [("Wisconsin DNR: vehicle admission passes", "Permits", "https://dnr.wisconsin.gov/topic/parks/stickers/index.html")], "unread": "the Wisconsin DNR"},
    "door-county": {"links": [("Wisconsin DNR: vehicle admission passes", "Permits", "https://dnr.wisconsin.gov/topic/parks/stickers/index.html")], "unread": "the Wisconsin DNR"},
    "cuyuna": {"links": [("Minnesota DNR: Cuyuna mountain bike trails", "Closures", "https://www.dnr.state.mn.us/state-parks/cuyuna/mtn-biking.html")], "unread": "the Minnesota DNR"},
    "itasca": {"links": [("Minnesota DNR: state park vehicle permit", "Permits", "https://www.dnr.state.mn.us/state-parks/permit.html")], "unread": "the Minnesota DNR"},
    "pictured-rocks": {"read": "December 27, 2026", "rule": "Everyone aged 16 or older needs an entrance pass. Camping in the backcountry needs a permit booked ahead, all year.",
               "links": [("Pictured Rocks: backcountry permits", "Permits", "https://www.nps.gov/piro/planyourvisit/backcountry.htm"), ("Pictured Rocks: current conditions", "Closures", "https://www.nps.gov/piro/planyourvisit/conditions.htm")],
               "closures": [("Munising Falls Trail: closed after storm damage.", "Until further notice, by the park’s notice of April 29, 2025, still on its page on December 27, 2026.", "Pictured Rocks National Lakeshore: hikes", "2027-05-01")]},
    "green-mountains": {"links": [("VASA, the ATV clubs of Vermont", "Permits", "https://www.vtvasa.org/")], "unread": "the Green Mountain National Forest"},
    "great-smoky-mountains": {"rule": "Every vehicle that parks in the park for more than 15 minutes needs a parking tag, on paper. Off-highway machines have no trails there.",
                              "links": [("Great Smoky Mountains National Park: closures", "Closures", "https://www.nps.gov/grsm/planyourvisit/temproadclose.htm"), ("Great Smoky Mountains National Park: seasonal roads", "Roads", "https://www.nps.gov/grsm/planyourvisit/seasonalroads.htm"),
                                        ("Great Smoky Mountains National Park: parking tags", "Permits", "https://www.nps.gov/grsm/planyourvisit/fees.htm")],
                              "closures": [("Laurel Falls Trail: closed for rehabilitation work.", "The park expects to open it again sometime in 2027.", "Great Smoky Mountains National Park", "2027-04-01"),
                                           ("Closed after Hurricane Helene: Gunter Fork, Swallow Fork and Spruce Mountain trails, Big Creek Trail past Mouse Creek Falls, and most of Caldwell Fork Trail.", "The park’s list of December 16, 2026. No end date.", "Great Smoky Mountains National Park", "2027-04-01"),
                                           ("Kuwohi Road, once Clingmans Dome Road: closed for the winter.", "Until April 1, 2027.", "Great Smoky Mountains National Park: seasonal roads", "2027-04-01")]},
    "royal-blue-windrock": {"rule": "Windrock Park needs its own permit for every person. North Cumberland needs the state’s.",
                            "links": [("Windrock Park: permits", "Permits", "https://windrockpark.com/permits/")], "unread": "the Tennessee Wildlife Resources Agency"},
    "hatfield-mccoy": {"links": [("Hatfield-McCoy Trails: permits", "Permits", "https://trailsheaven.com/how-to-get-a-permit/"), ("Hatfield-McCoy Trails: which trail is open to what", "Rules", "https://trailsheaven.com/plan-your-trip/choose-a-trail/")]},
    "mcafee-knob": {"links": [("Appalachian Trail Conservancy: camping rules", "Rules", "https://appalachiantrail.org/explore/hike-the-a-t/thru-hiking/camping-regulations/")],
                    "unread": "the George Washington and Jefferson National Forests"},
    "great-falls": {"read": "December 28, 2026", "links": [("C&O Canal: current conditions", "Closures", "https://www.nps.gov/choh/planyourvisit/conditions.htm"), ("Great Falls Park: current conditions", "Closures", "https://www.nps.gov/grfa/planyourvisit/conditions.htm")]},
    "delaware-water-gap": {"read": "December 28, 2026", "links": [("Delaware Water Gap: current conditions", "Closures", "https://www.nps.gov/dewa/planyourvisit/conditions.htm")],
                        "closures": [("Dingmans Falls: trail, access road, parking and visitor center closed to everybody.", "No opening day is given.", "Delaware Water Gap National Recreation Area", ""),
                                     ("McDade Recreational Trail between the Pittman Orchard and Conashaugh trailheads: closed for nesting eagles.", "December 15 through July 15, every year.", "Delaware Water Gap National Recreation Area", "2027-07-16"),
                                     ("Upper Raymondskill Falls parking and the George W. Childs Park parking: closed in winter.", "From January 2, or the first big snowfall, until April 15.", "Delaware Water Gap National Recreation Area", "2027-04-16")]},
    "big-south-fork": {"read": "December 28, 2026", "links": [("Big South Fork: alerts and conditions", "Closures", "https://www.nps.gov/biso/planyourvisit/conditions.htm")],
                        "closures": [("Blue Heron tipple bridge: closed, its deck leans.", "Since October 19, 2023. No opening day is given.", "Big South Fork National River and Recreation Area", "")]},
    "cumberland-gap": {"read": "December 28, 2026", "links": [("Cumberland Gap: alerts and conditions", "Closures", "https://www.nps.gov/cuga/planyourvisit/conditions.htm")]},
    "red-river-gorge": {"read": "December 27, 2026", "links": [("Daniel Boone National Forest: alerts", "Closures", "https://www.fs.usda.gov/r08/danielboone/alerts"), ("Natural Bridge State Resort Park", "Rules", "https://parks.ky.gov/explore/natural-bridge-state-resort-park-7796")],
                        "closures": [("Indian Creek, Chimney Top and Rock Bridge roads, and Tunnel Ridge Road past Grays Arch, closed to motor vehicles for the winter.", "From December 10, 2026, until conditions improve in spring. No day is given.", "Daniel Boone National Forest, alerts", "2027-05-01")]},
    "grayson-highlands": {"links": [("Grayson Highlands State Park", "Rules", "https://www.dcr.virginia.gov/state-parks/grayson-highlands")],
                          "closures": [("Virginia Creeper Trail: closed between Damascus and Whitetop since Hurricane Helene. Abingdon to Damascus is open.", "In July 2026 the Forest Service set March 31, 2027 for the opening.", "Cardinal News, July 22, 2026, and Virginia State Parks", "2027-03-31")],
                          "unread": "the George Washington and Jefferson National Forests"},
    "dolly-sods-seneca-rocks": {"rule": "Forest Roads 19 and 75 to Dolly Sods are closed in winter, as a rule from about January 1 until April.",
                                "links": [("Monongahela National Forest: alerts", "Closures", "https://www.fs.usda.gov/r09/monongahela/alerts")], "unread": "the Monongahela National Forest"},
    "uwharrie": {"unread": "the Uwharrie National Forest"},
    "shenandoah": {"rule": "Old Rag needs a day-use ticket besides the entrance fee, from March 1 to November 30.",
                   "links": [("Shenandoah National Park: alerts and conditions", "Closures", "https://www.nps.gov/shen/planyourvisit/conditions.htm"), ("Shenandoah National Park: Skyline Drive", "Roads", "https://www.nps.gov/shen/planyourvisit/driving-skyline-drive.htm")],
                   "closures": [("Old Rag: the main parking lot at the trailhead is closed to cars and to people on foot. The overflow lots serve the trail.", "Since May 4, 2026. The park expects to finish by early 2027.", "Shenandoah National Park: alerts and conditions", "2027-03-01")],
                   "unread": "the George Washington and Jefferson National Forests"},
    "pisgah-brown-mountain": {"links": [("Blue Ridge Parkway: closed sections", "Roads", "https://www.nps.gov/blri/planyourvisit/roadclosures.htm")], "unread": "the Pisgah National Forest"},
    "moab": {"rule": "Canyonlands does not allow ATVs, UTVs or other off-highway vehicles on its backcountry roads, and a motorcycle must be licensed for the highway. You need a permit by day for the White Rim, Elephant Hill, Lavender Canyon and Peekaboo and Horse Canyon roads, and for any night in the backcountry.",
             "links": [("BLM: Moab Field Office", "Rules", "https://www.blm.gov/office/moab-field-office"), (CANY, "Roads", "https://www.nps.gov/cany/planyourvisit/road-conditions.htm"),
                       ("Canyonlands National Park: day permits and vehicles", "Permits", "https://www.nps.gov/cany/planyourvisit/dayusepermits.htm"), ("Canyonlands National Park: overnight permits", "Permits", "https://www.nps.gov/cany/planyourvisit/backcountrypermits.htm")],
             "closures": [("Needles district: the Colorado River Overlook Road was closed to vehicles, and so was the way to the Confluence by Elephant Hill. Salt Creek, Horse Canyon, Peekaboo and Lavender Canyon could not be driven after rain.", "The park’s report of December 14, 2026. No end date.", CANY, "")],
             "unread": "the Manti-La Sal National Forest"},
    "sand-hollow": {"links": [("Sand Hollow State Park: current conditions", "Closures", "https://stateparks.utah.gov/parks/sand-hollow/current-conditions/"), ("BLM: St. George Field Office", "Rules", "https://www.blm.gov/office/st-george-field-office")],
                    "closures": [("The whole state park closes for a race: campgrounds, day use and boat ramp.", "March 4 to 7, 2027.", "Sand Hollow State Park", "2027-03-07")]},
    "little-sahara": {"links": [("BLM: Fillmore Field Office", "Rules", "https://www.blm.gov/office/fillmore-field-office"), BLM_UT],
                      "closures": [("Visitor center closed for the winter. Water fill stations, dump stations and flush toilets were closed too: bring your own water.", "Visitor center from November 8, 2026 until spring 2027. No date for the rest.", "BLM: Little Sahara Recreation Area", "2027-03-20")]},
    "paiute-atv-trail": {"links": [("BLM: Paiute Trail", "Rules", "https://www.blm.gov/visit/paiute-trail"), ("BLM: Richfield Field Office", "Rules", "https://www.blm.gov/office/richfield-field-office")],
                         "unread": "the Fishlake National Forest, which manages much of the trail"},
    "oregon-dunes": {"rule": "The closed areas and the night curfew are described at the top of this page, with their dates and the Forest Service’s own pages.",
                     "again": [("whether the Siuslaw National Forest has posted the sunset rule for the Oregon Dunes", "2026-12-29"),
                               ("the closed areas and the curfew in state_pages_text.py and layers/permits.json (dunes-...)", "2027-01-15"),
                               ("the wet-weather closures and Trail 34 of the Mendocino National Forest in layers/permits.json", "2027-01-31"),
                               ("the camping dates at Osborne Overlook and the closed eastern part of Hungry Valley in layers/permits.json", "2027-02-15"),
                               ("the race closure of Johnson Valley in layers/permits.json: take it out", "2027-02-06"),
                               ("the Grand Prix days of Prairie City in layers/permits.json: take them out", "2027-01-17"),
                               ("the Boundary Waters closure in layers/permits.json: look for a new order, or take it out", "2027-04-01"),
                               ("the winter closures of North Carolina forest roads in layers/permits.json: the list, and whether the map data has the same dates now", "2027-04-05"),
                               ("West Fork Trail 108 (Sedona) in layers/permits.json", "2027-02-28"),
                               ("the fire closures and the Fairfax Bridge at Mount Rainier in layers/permits.json", "2027-05-28"),
                               ("Death Canyon Trailhead in layers/permits.json", "2027-06-19"),
                               ("Taggart Lake in layers/permits.json", "2027-11-15"),
                               ("Rincon-Redbox Road and Williamson Rock (Angeles) in layers/permits.json: both orders end on December 31, 2026. Renewed, or take them out", "2026-12-30"),
                               ("San Gabriel Canyon OHV Area in layers/permits.json: closed after rain, look again", "2027-01-05"),
                               ("the closure of Mount Baldy in layers/permits.json", "2027-01-20"),
                               ("orders renewed? Rincon-Redbox and Williamson Rock (Angeles) in layers/permits.json", "2026-12-31"),
                               ("South Hills (Burley), Kemmerer and Pinedale winter ranges in layers/permits.json: BLM's dates for 2027", "2027-01-12"),
                               ("Eldorado dirt roads (eldorado-dirt-roads) in layers/permits.json: made longer?", "2027-03-31"),
                               ("the winter wildlife areas (whma-..., wma-...) in layers/permits.json: the new lists of Wyoming, Montana and Utah; tools/wildlife_areas.py holds them", "2027-11-01"),
                               ("winter roads in layers/permits.json that end by themselves (passes, Kings Canyon, North Rim, Lassen): what do the pages say?", "2027-05-10"),
                               ("the closure of the Eaton Fire area in layers/permits.json", "2027-12-31"),
                               ("the falcon closures of Acadia in layers/permits.json: this year's", "2027-03-01"),
                               ("Shenandoah's campgrounds and the Old Rag lot in layers/permits.json", "2027-03-01"),
                               ("Fossil Creek's closed roads in layers/permits.json: take them out or renew them", "2027-03-31"),
                               ("the 2027 seasons of Mount Blue Sky and Devils Postpile in layers/permits.json", "2027-05-25"),
                               ("Arizona's OHV course in layers/permits.json: the state names it until this day", "2027-06-01"),
                               ("the 2027 closure of the Black Rock playa in layers/permits.json", "2027-07-01"),
                               ("the night rule of Wolf Pen Gap in layers/permits.json", "2028-06-26"),
                               ("Cement Flats in layers/permits.json", "2028-02-01"),
                               ("Coyote Gulch at Prairie City in layers/permits.json", "2028-06-01"),
                               ("the order on Max Patch in layers/permits.json", "2029-06-01"),
                               ("the Redwood storm closures in layers/permits.json (redwood-storm): the park expected them to end on December 27", "2026-12-28"),
                               ("orders that end on December 31, 2026 in layers/permits.json: Reds Meadow Road, Trail of 100 Giants, Hot Creek, the Radford Fire area", "2026-12-31"),
                               ("the flood closures of Death Valley, the San Jacinto roads, Joshua Tree's Oasis of Mara and the River Mountains Loop in layers/permits.json: still on the pages?", "2027-01-10"),
                               ("Flux Canyon (Coronado) in layers/permits.json", "2027-01-15"),
                               ("Boca and Big Chief (Tahoe) in layers/permits.json", "2027-01-31"),
                               ("Chaco's hours and the Marshall Gulch closure in layers/permits.json", "2027-03-01"),
                               ("Carr Canyon (Coronado) in layers/permits.json", "2027-03-17"),
                               ("Skull Rock (Joshua Tree) and the closed trails of the Sierra National Forest in layers/permits.json", "2027-03-31"),
                               ("Swift Trail and the Big Lake highways in layers/permits.json: reopened?", "2027-04-15"),
                               ("the Joshua Tree trail work, the Big Bear winter roads, the White Sage and Dragon Bravo closure and the Kings Canyon road in layers/permits.json", "2027-04-30"),
                               ("the winter closures of Tioga, Sonora, Ebbetts, Glacier Point, Bodie, Lassen and the North Rim road in layers/permits.json: take each out as it reopens", "2027-05-10"),
                               ("the Mineral King and Crystal Cave roads, the Hume Lake winter roads and road 1N98 in layers/permits.json", "2027-05-26"),
                               ("Monache Meadows and Deep Creek in layers/permits.json", "2027-06-07"),
                               ("Grays Peak, Barrett Lake and the 13 closed roads of Big Bear in layers/permits.json", "2027-07-29"),
                               ("the Sitgreaves flood closures in layers/permits.json", "2027-12-31"),
                               ("Miracle Hot Springs, the Mammoth and Hanna mill sites and the Bristlecone groves in layers/permits.json", "2028-02-01"),
                               ("the 518 acres and 2.3 miles the court wants closed at the Oregon Dunes", "2027-02-20"), ("the 88 unofficial trails at the Oregon Dunes", "2027-03-22")]},
    "tillamook-state-forest": {"rule": "When fire danger is high, the state stops riding here from 1 p.m. to 8 p.m. When it is extreme, riding is restricted further. Look up the fire danger before a summer trip.",
                               "links": [("Oregon Department of Forestry: restrictions and closures", "Fire", "https://www.oregon.gov/odf/fire/pages/restrictions.aspx"),
                                         ("Tillamook State Forest: OHV trail status and maps", "Closures", "https://tillamookstateforest.blogspot.com/p/ohv-trails.html")]},
    "alpine-loop": {"links": [BLM_CO, ("BLM: closure order COS06-26-06 (PDF)", "Closures", "https://www.blm.gov/sites/default/files/docs/2026-08/GFO_Updated%20Closure%20Order%20COS06-26-06_Aug25.2026%201.pdf"),
                              ("BLM: Gunnison Field Office", "Rules", "https://www.blm.gov/office/gunnison-field-office")],
                    "closures": [("BLM land north of the Bear Creek Trail and the Ridge Stock Driveway, and some west of Highway 149, in Ouray and Hinsdale counties: no public entry after a wildfire (order COS06-26-06).",
                                  "August 25 to December 31, 2026, or sooner if BLM withdraws it.", BLM_CO[0], "2026-12-31")],
                    "unread": "San Juan and Hinsdale counties, which look after much of the loop, and the San Juan and " + GMUG + " national forests"},
    "pine-ridge": {"read": "December 28, 2026", "rule": "The trails of Agate Fossil Beds are open from dawn until dusk, and its visitor center from 8 a.m. to 4 p.m. until May 14.",
                   "links": [("Agate Fossil Beds: current conditions", "Closures", "https://www.nps.gov/agfo/planyourvisit/conditions.htm"), ("Nebraska National Forests and Grasslands", "Rules", "https://www.fs.usda.gov/r02/nebraska")],
                   "unread": "the Nebraska National Forests and Grasslands, Fort Robinson State Park and Chadron State Park"},
    "niobrara-valentine": {"read": "December 28, 2026", "rule": "The grounds of the Fort Niobrara refuge are open from sunrise to sunset. River users need a wristband there.",
                           "links": [("Niobrara National Scenic River: current conditions", "Closures", "https://www.nps.gov/niob/planyourvisit/conditions.htm"), ("Fort Niobrara National Wildlife Refuge", "Rules", "https://www.fws.gov/refuge/fort-niobrara")],
                           "unread": "the Samuel R. McKelvie National Forest, Smith Falls State Park and Merritt Reservoir"},
    "bessey-halsey": {"read": "December 28, 2026", "links": [("Nebraska National Forests and Grasslands", "Rules", "https://www.fs.usda.gov/r02/nebraska")], "unread": "the Nebraska National Forest"},
    "tallgrass-prairie": {"read": "December 28, 2026", "rule": "The trails of the preserve are open day and night. Dogs are allowed on some of them only. Burning and cattle or bison work can close a trail.",
                          "links": [("Tallgrass Prairie National Preserve: current conditions", "Closures", "https://www.nps.gov/tapr/planyourvisit/conditions.htm"), ("Tallgrass Prairie National Preserve: pets", "Rules", "https://www.nps.gov/tapr/planyourvisit/pets.htm")]},
    "pawnee-grassland": {"read": "December 28, 2026", "links": [BLM_CO], "unread": "the Pawnee National Grassland"},
    "picture-canyon": {"read": "December 28, 2026", "links": [("Pike-San Isabel National Forests, Cimarron and Comanche National Grasslands", "Rules", "https://www.fs.usda.gov/r02/psicc")], "unread": "the Comanche National Grassland"},
    "trinidad": {"read": "December 28, 2026", "rule": "Both state parks are open from 5 a.m. to 10 p.m., and every vehicle needs a pass. The Fishers Peak page says in one place that leashed dogs are allowed and in another that no pets are: ask the park.",
                 "links": [("Fishers Peak State Park", "Closures", "https://cpw.state.co.us/state-parks/fishers-peak-state-park"), ("Trinidad Lake State Park", "Closures", "https://cpw.state.co.us/state-parks/trinidad-lake-state-park")],
                 "closures": [("Fishers Peak State Park: the Stone Guard, Peak Approach and Summit Loop trails closed for nesting peregrine falcons.", "Every year from March 15 to July 31.", "Fishers Peak State Park", ""),
                              ("Trinidad Lake: closed to motorized and trailered boats for the winter. Boats moved by hand are allowed until the lake freezes.", "Until March 2027.", "Trinidad Lake State Park", "2027-03-01")]},
    "cimarron-grassland": {"links": [("Pike-San Isabel National Forests, Cimarron and Comanche National Grasslands", "Rules", "https://www.fs.usda.gov/r02/psicc")],
                           "unread": "the Cimarron National Grassland"},
    "picket-wire": {"links": [("Picket Wire Canyonlands", "Rules", "https://www.fs.usda.gov/r02/psicc/recreation/picket-wire-canyonlands")],
                    "unread": "the Comanche National Grassland"},
    "taylor-park": {"links": [BLM_CO], "unread": f"the {GMUG} National Forests, which manage most of the land here"},
    "rubicon-trail": {"rule": "Spider Lake is closed to off-highway vehicles. An open fire needs a California campfire permit.",
                      "links": [("El Dorado County: Rubicon Trail reports and contacts", "Rules", "https://www.eldoradocounty.ca.gov/Land-Use/Parks-Trails/Rubicon-Trail")],
                      "unread": "the Eldorado National Forest and the Lake Tahoe Basin Management Unit"},
    "st-anthony-sand-dunes": {"links": [("BLM: winter closures of December 8, 2026", "Closures", "https://www.blm.gov/press-release/stinking-springs-and-egin-areas-seasonal-winter-closure-provides-protection-and"), BLM_ID],
                              "closures": [("Egin-Hamer winter closure: closed to people on foot as well as vehicles, for wintering deer, elk and moose. The smaller dunes from Egin Lakes Campground east to Red Road are not part of it, as the top of this page says.",
                                            "From January 1, 2027: south of the Egin-Hamer Road until April 1, north of it until May 1.", "BLM: winter closures of December 8, 2026", "2027-05-01")]},
    "eagle-cap-wilderness": {"links": [BLM_OR, ("BLM: Baker Field Office", "Rules", "https://www.blm.gov/office/baker-field-office"), ("BLM: Virtue Flat OHV Area", "Rules", "https://www.blm.gov/visit/virtue-flat-ohv-area")],
                             "unread": "the Wallowa-Whitman and Payette national forests"},
    "frank-church-wilderness": {"links": [BLM_ID], "unread": "the Payette and Salmon-Challis national forests, which manage most of the land here"},
    "sawtooth-white-clouds": {"links": [BLM_ID, ("BLM: Challis Field Office", "Rules", "https://www.blm.gov/office/challis-field-office")], "unread": "the Sawtooth National Forest"},
    "high-uintas": {"links": [("UDOT Traffic", "Roads", "https://www.udottraffic.utah.gov/")], "unread": "the Uinta-Wasatch-Cache and Ashley national forests, which manage most of the land here"},
    "bob-marshall-wilderness": {"links": [("Glacier National Park: current conditions", "Roads", "https://www.nps.gov/glac/planyourvisit/conditions.htm"),
                                          ("Montana Fish, Wildlife & Parks: restrictions and closures", "Closures", "https://fwp.mt.gov/news/current-closures-restrictions")],
                                "unread": "the Flathead, Helena-Lewis and Clark, and Lolo national forests, which manage most of the land here"},
    "wind-river-range": {"links": [("Bureau of Indian Affairs: Wind River Agency, contacts", "Reservation", "https://www.bia.gov/regional-offices/rocky-mountain/wind-river-agency"),
                                   ("BLM: Pinedale Field Office", "Rules", "https://www.blm.gov/office/pinedale-field-office"), ("BLM: Lander Field Office", "Rules", "https://www.blm.gov/office/lander-field-office")],
                         "unread": "the Bridger-Teton and Shoshone national forests"},
    "ruby-mountains": {"rule": "In the Ruby Lake refuge, off-road vehicles are not allowed on any refuge road east of Ruby Valley Road. Harrison Pass is not kept clear all year: the refuge suggests Secret Pass in winter.",
                       "links": [(RUBY, "Rules", "https://www.fws.gov/refuge/ruby-lake"), ("BLM: Elko District", "Rules", "https://www.blm.gov/office/elko-district-office")],
                       "unread": "the Humboldt-Toiyabe National Forest"},
    "yosemite-mammoth-lakes": {"links": [(YOSE, "Roads", "https://www.nps.gov/yose/planyourvisit/conditions.htm"), ("Yosemite National Park: wilderness permits", "Permits", "https://www.nps.gov/yose/planyourvisit/wildpermits.htm"),
                                         ("Devils Postpile National Monument: conditions", "Roads", "https://www.nps.gov/depo/planyourvisit/conditions.htm"), ("BLM: Bishop Field Office", "Rules", "https://www.blm.gov/office/bishop-field-office")],
                               "closures": [("Tioga Road, and Glacier Point Road beyond Badger Pass: closed for the season because of snow.", "The park says they usually reopen in late May or June.", YOSE, "2027-05-01"),
                                            ("Reds Meadow Road, the only road to Devils Postpile: closed for the season.", "Since October 30, 2026. It reopened in June or July in most recent years.", "Devils Postpile National Monument: conditions", "2027-05-15")],
                               "unread": "the Inyo National Forest"},
    "mount-rainier-goat-rocks": {"rule": "Every night in the park’s backcountry needs a permit, all year. From November 1 to May 1 every vehicle in the park must carry tire chains.",
                                 "links": [(RAIN_ROAD, "Roads", "https://www.nps.gov/mora/planyourvisit/road-status.htm"), (RAIN, "Closures", "https://www.nps.gov/mora/planyourvisit/conditions.htm"),
                                           ("Mount Rainier National Park: wilderness permits", "Permits", "https://www.nps.gov/mora/planyourvisit/wilderness-permit.htm")],
                                 "closures": [("Carbon River and Mowich Lake: no public access from SR 165, on foot either. The bridge is closed and there is no other way in.", "No end date.", RAIN_ROAD, ""),
                                              ("Wonderland Trail from the Carbon River suspension bridge to White River Campground, the Northern Loop Trail and all trails around Grand Park: closed because of fires.", "Until further notice.", RAIN, ""),
                                              ("Cayuse Pass, Chinook Pass, Stevens Canyon Road and the Sunrise and White River roads: closed for the season.", "The park’s report of December 14, 2026.", RAIN_ROAD, "2027-04-15"),
                                              ("Summerland Trailhead: closed while the Fryingpan Creek bridge is rebuilt.", "Through 2029.", RAIN_ROAD, "2029-12-31"),
                                              ("Grove of the Patriarchs: closed since the flood of November 2021.", "Until the bridge is replaced; the park plans that for 2027 and 2028.", RAIN, "")],
                                 "unread": "the Gifford Pinchot, Mt. Baker-Snoqualmie and Okanogan-Wenatchee national forests"},
    "pasayten-north-cascades": {"rule": "Every overnight trip in the national park needs a backcountry permit, all year.",
                                "links": [(NOCA, "Roads", "https://www.nps.gov/noca/planyourvisit/road-conditions.htm"), (NOCA_FIRE, "Closures", "https://www.nps.gov/noca/planyourvisit/fire-closures.htm"),
                                          ("North Cascades National Park: trail conditions", "Trails", "https://www.nps.gov/noca/planyourvisit/trail-conditions.htm"), ("Washington State Department of Transportation", "Roads", "https://wsdot.wa.gov/travel")],
                                "closures": [("North Cascades Highway (State Route 20): closed for the winter at milepost 134, Ross Dam Trailhead.", "The park’s report of November 26, 2026. It usually reopens in April or early May.", NOCA, "2027-04-01"),
                                             ("Hozomeen at the north end of Ross Lake, with the Desolation Lookout, Willow Lake and Hozomeen Lake trails: closed after a fire.", "The park’s page of October 6, 2026. No end date.", NOCA_FIRE, ""),
                                             ("Big Beaver Trail from Big Beaver Stock Camp to Stillwell Camp: closed after a fire.", "The park’s page of October 6, 2026. No end date.", NOCA_FIRE, "")],
                                "unread": "the Okanogan-Wenatchee National Forest, which manages the Pasayten Wilderness"},
}


def section(own, esc, state=None):
    """The part of a page. state: (name, slug) of the state a place lies in, for the way to its permits."""
    out = ['  <h2 id="check">Check before you go</h2>',
           "  <p>Closures, permits and fire rules change, and this page does not follow them day by day. For the state of things on the day you go, use the agency’s own page.</p>"]
    if own.get("rule"):
        out.append(f"  <p>{own['rule']}</p>")
    links = [f'    <a href="{esc(url)}" rel="noopener">{esc(name)} <span>{kind}</span></a>' for name, kind, url in own.get("links", [])]
    if state:
        links.append(f'    <a href="/{state[1]}#check">{esc(state[0])}: vehicle permits, roads and fire rules <span>On this site</span></a>')
    out += ['  <p class="region-links">'] + links + ["  </p>"]
    if own.get("closures"):
        out += [f"  <p><strong>Read on {own.get('read', READ)}, and it may have changed since:</strong></p>", '  <ul class="lines">']
        out += [f"    <li>{esc(what)}<small>{esc(dates)} Source: {esc(source)}</small></li>" for what, dates, source, _ in own["closures"]]
        out.append("  </ul>")
        out.append(f"  <p class=\"small\">{own.get('more', 'This is not a full list.')} A place that is not named here can be closed too.</p>")
    if own.get("unread"):
        out.append(f"  <p><strong>Not read for this page:</strong> the closure orders of {esc(own['unread'])}. Ask there before you go.</p>")
    return "\n".join(out)


def every():
    return [("state " + k, v) for k, v in STATE.items()] + [("place " + k, v) for k, v in PLACE.items()]


# Source (tools/sources.py) -> the words that must stand in the credits of map.html, index.html and the state's page. A tuple: all of them.
PAD = "USGS Protected Areas Database (PAD-US) 4.1"
NAMED = {
    "odfw": ("ODFW|Oregon Department of Fish and Wildlife",), "oregon-boating": ("Oregon State Marine Board",), "oregon-lots": ("Grant, Baker and Wallowa counties",),
    "oregon-forestry": ("Oregon Department of Forestry",), "dunes-orders": ("Siuslaw National Forest", "US District Court"),
    "washington-dnr": ("Washington Department of Natural Resources",), "washington-trails": ("Washington State Recreation and Conservation Office",),
    "washington-wildlife": ("Washington Department of Fish and Wildlife",), "washington-parks": ("Washington State Parks",), "washington-parcels": ("Washington counties",),
    "idaho-wildlife": ("Idaho Fish and Game",), "idaho-parcels": ("State of Idaho public parcel layer",), "idaho-parks": ("Idaho Parks and Recreation", "trails.idaho.gov"),
    "montana-library": ("Montana State Library",), "montana-wildlife": ("Montana Fish, Wildlife & Parks",),
    "wyoming-wildlife": ("Wyoming Game and Fish Department",), "wyoming-snow": ("Wyoming State Trails",), "wyoming-habitat": ("Wyoming Game and Fish Department",), "idaho-wmas": ("Idaho Fish and Game",), "montana-wmas": ("Montana Fish, Wildlife & Parks",), "utah-wmas": ("Utah Division of Wildlife Resources",),
    "phoenix-parks": ("City of Phoenix park boundaries", "CC BY, changed"), "arizona-parks": (PAD,), "arizona-state": ("Arizona State Parks & Trails", "Arizona State Land Department", "Navajo County"),
    "nevada-wildlife": ("Nevada Department of Wildlife",), "douglas-nv": ("Douglas, Humboldt, Lander and Pershing counties",), "humboldt-nv": ("Douglas, Humboldt, Lander and Pershing counties",),
    "pershing-nv": ("Douglas, Humboldt, Lander and Pershing counties",), "lander-nv": ("Douglas, Humboldt, Lander and Pershing counties",),
    "utah-ugrc": ("Utah Geospatial Resource Center (UGRC), CC BY 4.0, changed",), "utah-land": ("Utah Trust Lands Administration",), "utah-wildlife": ("Utah Division of Wildlife Resources", "Utah State Parks"),
    "colorado-wildlife": ("Colorado Parks and Wildlife",), "colorado-wildlife-areas": ("Colorado Parks and Wildlife",), "blm-closures-colorado": ("BLM",), "county-passes": ("San Miguel County", "San Juan County"), "colorado-parcels": ("State of Colorado Public parcels (accessed on",),
    "california-riding-parks": ("California State Parks", "BLM California"), "california-land": (PAD,), "california-wildlife": ("California Department of Fish and Wildlife deer zones (ds342) and public access lands (ds3077), CC BY 4.0, changed",),
    "california-snow": ("California State Parks",), "fort-ord": ("U.S. Army Fort Ord Cleanup",), "west-mojave-closure": ("U.S. Fish and Wildlife Service", "San Bernardino County"), "nevada-county": ("Nevada County, California parcels, CC BY 4.0, changed",), "mono-county": ("processed from Mono County source data", "CC BY-SA 4.0"), "el-dorado": ("El Dorado County",),
    "new-mexico-state": ("New Mexico Department of Wildlife", "New Mexico State Parks"), "south-dakota-state": ("South Dakota Game, Fish and Parks",), "new-hampshire-state": ("NH Fish and Game Department, NH GRANIT and contributing agencies, changed",),
    "vermont-anr": ("Vermont Agency of Natural Resources",), "vermont-vcgi": ("Vermont Center for Geographic Information",), "vermont-snow": ("VAST trails on public land",),
    "virginia-dcr": ("Virginia Department of Conservation and Recreation",), "virginia-vgin": ("Virginia Geographic Information Network",), "virginia-forestry": ("Virginia Department of Forestry",),
    "new-york-land": (PAD,), "north-dakota-land": (PAD,), "north-dakota-private": ("BLM",), "massachusetts-land": (PAD,), "michigan-land": (PAD,), "minnesota-land": (PAD,), "wisconsin-land": (PAD,), "new-jersey-land": (PAD,), "pennsylvania-land": (PAD,), "pennsylvania-state": ("Pennsylvania Fish and Boat Commission", "Pennsylvania Game Commission", "WeConservePA", "PASDA, Penn State"),
    "maine-land": ("Maine Department of Agriculture, Conservation and Forestry",), "maine-hunting": ("Maine Department of Inland Fisheries and Wildlife",), "maine-boats": ("Maine Bureau of Parks and Lands",), "maine-parcels": ("Maine GeoLibrary", "Maine Revenue Services"),
    "west-virginia-trails": ("West Virginia Trail Inventory",), "maryland-imap": ("State of Maryland, MD iMAP", "Department of Assessments and Taxation"), "ohio-dnr": ("Ohio Department of Natural Resources",), "ohio-parcels": ("State of Ohio, OGRIP",),
    "kentucky-state": ("Kentucky Department of Fish and Wildlife Resources", "Kentucky State Parks", "Office of Kentucky Nature Preserves", "Webster County PVA"),
    "tennessee-state": ("Tennessee Wildlife Resources Agency", "Tennessee Division of Forestry"), "tennessee-parks": ("Tennessee State Parks",), "tennessee-trails": ("North Cumberland trails",), "smokies-trails": ("trails of Great Smoky Mountains National Park",),
    "north-carolina-wildlife": ("North Carolina Wildlife Resources Commission",), "north-carolina-trails": ("North Carolina Division of Parks and Recreation",), "north-carolina-parcels": ("NC OneMap",),
    "arkansas-state": ("Arkansas GIS Office", "Arkansas State Parks", "Arkansas Natural Heritage Commission", "county assessors"), "arkansas-land": (PAD,), "missouri-land": (PAD,), "nebraska-land": (PAD,), "kansas-land": (PAD,), "illinois-land": (PAD,), "indiana-land": (PAD,), "nebraska-parks": ("Nebraska Game and Parks Commission",), "kansas-deer": ("Kansas Department of Wildlife and Parks", "US Census Bureau"), "louisiana-land": (PAD,),
    "alabama-land": (PAD,), "georgia-land": (PAD,), "mississippi-land": (PAD,), "south-carolina-land": (PAD,), "florida-land": (PAD,),
    "florida-wildlife": ("Florida Fish and Wildlife Conservation Commission",),
    "oklahoma-wildlife": ("Oklahoma Department of Wildlife Conservation",), "texas-parks": ("Texas Parks and Wildlife Department",),
    "ontario-lio": ("ontains information licensed under the Open Government Licence – Ontario",), "ontario-maps": ("ontains information licensed under the Open Government Licence – Ontario",),
    "canada-basemap": ("ontains information licensed under the Open Government Licence – Canada",), "canada-weather": ("ontains information licenced under the Data Server End-use Licence of Environment and Climate Change Canada",),
    "swisstopo": ("© swisstopo",), "foen": ("Federal Office for the Environment (FOEN)",),
}


def credits():
    """What the lists of sources leave out, one line each: they are written by hand in several files and drifted apart once."""
    import build_sources                                    # here, not above: build_state_pages.py, which it loads, loads this file
    from state_pages_text import EDGE, STATES
    root, out = build_sources.ROOT, []

    def read(*path):
        with open(os.path.join(root, *path), encoding="utf8") as f:
            return f.read()

    def plain(text):
        return html.unescape(re.sub(r"<[^>]+>", "", text))

    def has(text, words):
        return any(w in text for w in words.split("|"))

    lists = {"index.html": plain(re.search(r"<p>Every map here was compiled.*?</p>", read("index.html"), re.S)[0]),
             "map.html": plain(re.search(r'<p class="credits">.*?</p>', read("map.html"), re.S)[0])}
    pages = {code: "; ".join(own).replace("U.S. Geological Survey, Protected", "USGS Protected") for code, own in list(EDGE.items()) + [(c, s["credits"]) for c, s in STATES.items()]}
    names, here = dict(build_sources.GROUPS), build_sources.listed()
    pad = {"NV"} | here & {"KY", "MD", "NC", "OH", "OK", "TN", "TX", "WV"}        # it is one of several sources there, with no entry of its own
    for s in build_sources.shown():
        if s["group"] not in build_sources.STATES or s["credit"].startswith("None needed"):
            continue
        words = NAMED.get(s["id"])
        if not words:
            out.append(f"{s['id']} has no words in NAMED (tools/check_first.py)")
            continue
        if PAD in words:
            pad.add(s["group"])
        # Ontario and Switzerland have pages of their own making (build_state_pages.py)
        for where, text in list(lists.items()) + ([(f"the credits of {s['group']} in tools/state_pages_text.py", pages.get(s["group"], ""))] if s["group"] not in ("ON", "CH") else []):
            out += [f"{where} does not name {s['id']}: {w}" for w in words if not has(text, w)]
    for where, text in lists.items():
        found = re.search(re.escape(PAD) + r", changed \(([^)]*)\)", text)
        out += [f"{where}: {names[code]} is not named with the {PAD}" for code in sorted(pad) if not found or not re.search(r"(?<!West )\b" + names[code], found[1])]
    out += [f"the credits of {code} in tools/state_pages_text.py do not name the {PAD}" for code in sorted(pad) if PAD not in pages.get(code, "")]
    table = re.search(r"var LAND_FROM = \{(.*?)\};", read("js", "map.js"), re.S)
    out += [f"LAND_FROM in js/map.js has no line for {names.get(code, code)}" for code in sorted(here) if not table or not re.search(rf"\b{code}: '", table[1])]
    return out


def main():
    today, bad = datetime.date.today().isoformat(), 0
    for line in credits():
        bad += 1
        print(line)
    for where, own in every():
        for what, _, source, last in own.get("closures", []):
            if last and last < today:
                bad += 1
                print(f"{where}: due {last}, read {source} again: {what}")
        for what, last in own.get("again", []):
            if last < today:
                bad += 1
                print(f"{where}: due {last}, read the agency’s page again: {what}")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "layers", "permits.json"), encoding="utf-8") as f:
        waiting = shut_rules.due(json.load(f)["hikes"])
    for name, day, link in waiting:                          # the trip planner keeps these shut until somebody has read that they are open
        if day <= today:
            bad += 1
            print(f"trip planner: {name} stays closed until its page is read again (due {day}), then change its rule, \"shut\" and \"read\" in layers/permits.json: {link}")
    if waiting:
        print(f"{len(waiting)} closures without an end keep a road out of the trip planner; the next to read: {waiting[0][0]} on {waiting[0][1]}")
    if "--links" in sys.argv:
        urls = sorted({url for _, own in every() for _, _, url in own.get("links", [])})
        for url in urls:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; link-check)", "Accept": "text/html,*/*"}), timeout=20) as r:
                    r.read(2000)
            except (OSError, ValueError) as e:
                bad += 1
                print(f"no answer: {url} ({e})")
        print(f"{len(urls)} links opened")
    print(f"{bad} to look at")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
