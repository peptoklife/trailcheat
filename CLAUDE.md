# Trailcheat: rules for anyone (or any AI) working on this site

A free, public trail map website: "Off road. Offline. On track." It is not about one town (the owner, 26 Dec 2026): never describe
the site as maps of Granite, Oregon. Granite is one place on it. People open it on a phone, see where they are, switch between topo and
satellite, turn layers on and off, and download maps for offline use. Public service: no ads,
no charge. This repository is PUBLIC: everything committed here can be read by anyone.

## Privacy (hard rules)
- The map centers on the TOWN of Granite (the point in `js/map.js`). It opens there unless the visitor's browser gives their own position (asked for as the map opens, 25 Dec 2026, the owner's ask; links `#at=` and `#go=` win). Never publish the owner's
  name, any private address or private location, and never label any point as someone's home
  or cabin. Do not add such a point "just for testing".
- Never commit `private/`, `maps/` or `PLAN.md`. They exist only on the owner's computer and
  are in `.gitignore`. Run `git status` before every commit and check nothing from them is staged.
- Property data: lines only. No owner names, no lot numbers (the owner asked for lines only).
- A visitor's location stays on their device. No analytics, no tracking, no storing or sending
  of location. `localStorage` holds only the base map, the layer switches, the switches of their parts (`part:<key>`) and
  the carrier and own icon picked, the size the round map was dragged to (`round-size`), the visitor's own markers, way back spot and recorded track (added 24 and 25 Dec 2026 at the owner's request: on the device only, no login, never sent;
  a track is recorded only after the visitor taps "Record my track"), and the trips they plan with the one being followed (`trips`, `trip-now`: 25 Dec 2026, on the device only).
- Every downloadable sheet is laid out on a grid anchored to the town point. Before publishing
  any map, check where its center falls, not only its labels. Publish only maps that are
  linked from `downloads.html`; ask the owner before publishing any other existing file.
- Work-log entries here are public too: write "the owner", never a personal name.

## Making a map sheet
Sizes (the owner's plan, 25 Dec 2026): 24x24 mile sheets for everywhere on the map (topo: it stays sharp at that size; not built yet), 12x12 for OHV and
other good riding areas, 3x3 only for places the owner picks. No sheets over cities like Boise.
Use the skill for its size: `map-3x3`, `map-6x6` or `map-12x12` (in `.claude/skills/`). They share
the locked rules in `.claude/map-rules.md`; `tools/check_sheet.py` tests a finished sheet.
`tools/fetch_roads.py` fills in roads from the Forest Service, USGS and OpenStreetMap.
`tools/check_roads.py` lists orphaned roads and trails (groups joined to nothing, ends that stop short):
run it after `build_layers.py` and look at what it lists against the photo. `roads.meet()` carries a road end straight on to a road it points at within 30 m.
`data/road_joins.json` holds short joins checked one by one against the photo (7 on 25 Dec 2026; `roads.by_hand()` adds them).
Inside the Granite 12x12, 23 cut-off groups remain (9 over 1 km): trees or a creek hide how they join, so they are left as the agencies drew them.
Still open: about 330 road groups over 1 km are cut off where two agencies draw a junction 10 to 50 m apart;
they need fitting to the photo area by area, as was done for the Granite 3x3.

## How the site is built
- Static files only: no build step, no database, no keys, no server code.
- The front page shows the live map first, in a window (`map.html?embed=1` in a frame, `js/front.js`): tap to use it,
  "Full screen" to open it over the page. The CSP therefore says `frame-ancestors 'self'`. Until tapped, the page scrolls over it.
  Until that first tap it loads only the light layers (`LIGHT` in `js/map.js`) over the real base map; `wake()` then loads the rest once, with a note
  ("Loading roads and trails…") that stays, with "Try again", if they fail. `/map` itself always loads everything at once.
- `index.html`: the front page (what the site is, apps that open the PDFs, where the data comes from, every
  disclaimer). `map.html` + `js/map.js` + `css/site.css`: the map. `downloads.html`: the offline maps.
- Pages by state and place (26 Dec 2026): `/places`, `/<state>`, `/<state>/<place>`, made by `~/.cache/trailcheat/venv/bin/python tools/build_state_pages.py` (`--check` tells if they are out of date).
  Never edit those `index.html` files by hand. The words are in `tools/state_pages_text.py` (`STATES`, `PLACES`; read its first lines before adding one), the extra styles in `css/places.css`.
  - Run it after areas, ski maps or towns change, then `make_sitemap.py`. It names a state on the map that has no page yet; a new state needs its outline in `data/state_lines.geojson` (US Census) and an entry in `STATES`. A state without places of its own (Arizona, New Mexico) shows no list of places.
    An edit that keeps a file's size (one letter for another) is not counted again: take that square's line out of `data/place_facts.json` first.
  - Every number is counted from the layer files by `tools/place_facts.py` and kept in `data/place_facts.json`, so a stored area ("from") keeps its last count. A line counts once, in the square and state of its middle.
    It counts an area again when its file sizes in `layers/sizes.json` change: run `build_sizes.py` first, or `place_facts.py --all` (5 minutes) after an edit that keeps the size. Raise `RULES` when the way of counting changes.
  - Granite uses optional `.pack.json` sidecars online. Keep only GeoJSON names in `files` for offline saves. After a rebuild, run `python3 tools/pack_layers.py granite --list` to restore eligible packs, then `python3 tools/build_sizes.py`. Gate releases with `python3 tools/pack_layers.py --check`.

  - A place smaller than its squares has a `box` (counted only inside) and `at` (where its button opens). Say what is not on our map: Sand Hollow, Little Sahara and Tillamook have no motor trail records at all, the Rubicon is there under a number.
    Oregon Dunes: courts limit riding there. Never say what is open; send people to the Siuslaw National Forest page.
  - "No motor use on record" is the wording for every trail without a motor record, never "hiking trail".
- `js/legend.js` is the ONE legend: colors and wording for the site and every PDF sheet.
  `tools/make_sheet.py` makes the sheets from it. The owner approved the Granite 3x3 mile
  satellite sheet as the template on 24 Dec 2026. Other sizes and areas may be made once the remaining
  layers (Next steps, 1) are loaded; ask before the merge that puts them on the live site.
- The satellite photo is the guide. `tools/fit_streets.py` moves town streets onto the road in the
  photo; `tools/fit_roads.py` does the same for main and forest roads and joins their ends (done for the 3x3
  and one junction on Red Boy Road; the rest of the site still has the agencies' lines);
  `tools/fit_lots.py` then moves the county lots, one stiff block at a time (never stretched), to fit buildings, streets and fences, and writes `data/tax_lots_fitted.geojson`, which the
  site and sheets use. `data/tax_lots.geojson` stays as the county made it. Street names sit
  centered on their streets.
- MapLibre GL JS is vendored at a pinned version (4.7.1) in `vendor/maplibre-gl/`. Label font
  glyphs are vendored in `vendor/fonts/` (Latin range only).
- The site covers several areas, listed in `tools/areas.py`. Pick one with `AREA=<id>` before any fetch or
  build tool (no AREA means granite). Granite's sources sit in `data/`, every other area's in `data/<id>/`;
  layer files go to `layers/<id>/` and `layers/areas.json` lists them. The map loads an area's files only
  while that area is on screen, lets them go when it leaves, and loads property lines only when zoomed in.
  An area may be marked `"beside": "<other>"` (the `winom` strip north of Granite, added 25 Dec 2026 for the rest of the
  Winom-Frazier OHV trails): its build leaves out what the other area's files already draw, and the map loads the two together.
  `tools/fetch_mvum.py` fetches Forest Service motor routes for a new area; `tools/rate_trails.py` copies BLM's difficulty
  ratings onto trails (Virtue Flat OHV area, inside `eaglecap`); `data/<id>/sites_more.geojson` holds sites added by hand
  from an agency's own map (the Virtue Flat staging area).
  A new area: add it to `areas.py`, run `fetch_trails`, `fetch_land`, `fetch_lakes`, `fetch_sites`,
  `fetch_places`, `fetch_osm_names`, `fetch_names`, `fetch_creeks`, `fetch_roads`, `fetch_lots`, then `build_layers`, and
  widen `AREA` (the map's limits) in `js/map.js`. The fit tools (`fit_*.py`) are for Granite only so far.
- Boise, Idaho, 60 miles each way (added 25 Dec 2026): nine areas of about 40 x 40 miles in `areas.py`
  (`weiser`, `cascade`, `lowman`, `homedale`, `boise`, `atlanta`, `silvercity`, `murphy`, `bruneau`), each marked
  `"states": ("ID",)` or `("ID", "OR")`. `areas.IDAHO` / `areas.OREGON` make the fetch tools pick Idaho sources, Oregon sources
  or both; an area with no `states` is Oregon and is fetched exactly as before. Inside `areas.METRO` (Boise to Caldwell)
  town streets, driveways and unnamed paths are left to the base map; main roads, back roads, tracks and named trails stay.
  For an Idaho area run the same tools as any new area plus `fetch_mvum` and `fetch_extra`; the fit tools are not used there.
  Sizes on 25 Dec 2026: 5.7 to 9.9 MB an area, `boise` 12.5 MB (7.8 MB loads at once; parcels and reference layers load when wanted).
  OpenStreetMap's Overpass server is often full: `fetch_roads.overpass()` waits and asks again for about 20 minutes, then fails loudly.
  In Idaho: `fetch_land.py` keeps BLM's "Private land" so a tap can say so (never shaded; `fetch_lots.py` and anything that
  draws `land` must skip that kind) and "Military land"; `fetch_lots.py` takes only parcels of about 10 acres or more, shape only;
  BLM routes carry `use` (single track, ATV, UTV) and `note` (BLM's own limit, such as "Closed January 15 - July 31").
- More Idaho, western Montana and northern Nevada (25 Dec 2026): 20 more areas on the same grid, squares of 0.80 x 0.58 degrees (column edges from -117.40, row edges
  42.165, 42.745, 43.325 and so on), never overlapping `eaglecap`. Idaho: `mccall`, `yellowpine`, `middlefork`, `challis`, `stanley`, `ketchum`, `salmon`, `losttrail` (the last two
  are `("ID", "MT")`). Montana: `bitterroot`, `missoula`, `philipsburg`, `anaconda`, `butte`, `pioneer` (`tools/montana.py`). Nevada: `santarosa`, `mountaincity`, `jarbidge`,
  `paradise`, `tuscarora`, `elko` (`tools/nevada.py`).
  - A server can send an empty answer without an error: every fetch must check it against the server's own count.
  - The MVUM service has almost no routes for the Beaverhead-Deerlodge National Forest (`philipsburg`, `anaconda`, `butte`, `pioneer`): keep the warning.
  - Nevada has property lines only in Douglas, Humboldt, Lander and Pershing counties (27 Dec 2026: 10 acres or more, none in towns, shape only). The state's layer and the other counties forbid it, ask for more than the owner has agreed to, or have no service: each with its words in `tools/nevada.py`. No BLM route records in the north.
  - "Tribal land" has its own color and tells people to ask the tribe. It is not in the printed legend yet: add it there before the first sheet that touches a reservation.
  - USGS lists routes over snow among its trails (`trailtype` "Snow Trail"): `fetch_trails.py` leaves them out, or they would show as hiking trails.
  - A route can have two seasons (`01/01-10/14,12/02-12/31`): `js/ride.js` reads one or two. Checked for all 366 days.
  - Names with marks the map font lacks (many Indigenous creek names) are drawn without the mark; `vendor/fonts/.../768-1023.pbf` and `8192-8447.pbf` are empty on purpose, so the request does not fail.
- The rest of Idaho and the Montana beside it (26 Dec 2026): 49 more areas, 81 in all, on the same grid (`cambridge` fills the strip between `weiser`, `eaglecap` and `mccall`). Still missing in Idaho: the strip south of 42.165.
  - Build an area with `python3 tools/make_area.py <ids>` (`--at-once 4`; it goes on where it stopped; marks in `~/.cache/trailcheat/steps/<area>/`: delete a mark to run that tool again, and then `build_layers` and `build_routes` too).
    `--only build_layers build_routes` builds again without fetching. Then `build_names.py`, `build_cell.py`, `make_sitemap.py` if a page was added, and `check_area.py <ids>`: a FAIL must be fixed, a LOOK read.
  - OpenStreetMap is read from state files on the computer (`tools/osm_local.py`, Geofabrik, all of one day), not from the crowded Overpass servers: same answers, checked on one area. `OSM=overpass` asks the server.
  - Python with shapely and the rest: `~/.cache/trailcheat/venv/bin/python`.
  - `"states"` picks an area's sources; `"shown_as"` says under which states the list of places shows it when that differs.
  - Idaho land held in trust (most of Fort Hall) is marked "OTHER / BIA" in BLM Idaho's records; Montana's land source has no tribal entry, so BLM's national map fills it in. Idaho National Laboratory is "access restricted": the planner warns there as on military land.
  - Motor route records are missing, not closed, for the Nez Perce side (`grangeville`, `craigmountain`, `elkcity`, `riggins`, `warren`, `selway`) and for Beaverhead-Deerlodge roads. 27 Idaho counties have no public parcels here.
- Washington (26 Dec 2026): 56 areas, 137 in all; `lewiston` and `craigmountain` also use Washington's sources (Clarkston, Asotin). Sources, terms and what was left out: top of `tools/washington.py` (needs shapely: use the venv Python).
  - It cuts the land records at the state line, because BLM Oregon's list holds Washington's too. `priestriver` still holds Newport.
  - The state's trail list is "not intended to be used for route-finding": its records carry `by`. "What are you driving?" shows them dashed (never green) and `build_routes.py` never takes them as proof of access.
    On national forest land the MVUM decides. It has almost no roads for the Okanogan-Wenatchee National Forest: keep the warning.
  - USGS lists water trails (boat routes) and the line of the Lewis and Clark journey among its trails: `fetch_trails.py` leaves them out.
  - "Tribal land" is the reservation's outer line, so towns inside one are shaded too (part of Tacoma).
  - Parcels of 10 acres or more, to about 3 feet (`"big"` in `geom()`): finer lines made one area 19 MB. Photo: NAIP 2023, 2 ft (`naip3`).
  - No cell coverage yet: the FCC's three Washington files are not here.
  - A route can have three seasons (`01/01-03/31,07/01-08/14,12/01-12/31`): `js/ride.js` and `check_area.py` read up to three.
- The rest of western Montana (30 squares, east to -110.20) and northern Nevada (22 squares, south to 39.845), 26 Dec 2026: same sources as the first ones, 309 areas then.
  - The motor route service lists 1,718 trail records for the Custer Gallatin National Forest without a line, and almost no roads: nothing to draw, so keep the warning (Bozeman, Big Sky, Livingston, West Yellowstone). Look again now and then.
  - `browning` has no hunting districts: it is all reservation and national park, where the state does not manage hunting.
  - `build_cell.py` writes only squares whose states all have FCC files: an empty file elsewhere would look like "no signal". Name squares to build only those.
- Eastern Oregon (33 areas, from -121.40 to Idaho), 26 Dec 2026: 342 areas in all. Strips fit around `granite`, `winom` and `eaglecap`, which are off the grid; `WIDER` is empty now, because
  no gap is left. The first Oregon areas keep their lot numbers in `data/` for the fit tools; new ones store the shape alone. Property lines: Grant, Baker and Wallowa counties only.
  The Ochoco, Deschutes and Fremont-Winema forests publish motor routes; the Malheur and the Wallowa-Whitman do not.
- Western Oregon (26 areas, from the Cascades to the ocean), 26 Dec 2026: 368 areas in all. `areas.TOWNS` holds the Oregon towns whose streets are left to the base map. No property lines there: no county service found that may be used.
- California (26 Dec 2026): 73 squares, the coast's riding and hiking country (Oceano Dunes, Pozo, Ballinger Canyon, Ojai, Hollister Hills, Carnegie, Mount Diablo, Point Reyes), Clear Lake and Knoxville, Death Valley and the Panamints, Ubehebe Crater with Eureka Dunes (`ubehebe`), Joshua Tree with its east side (`joshuatree`), San Luis Obispo and Morro Bay (`sanluisobispo`), Pinnacles (`pinnacles`), Big Sur (`bigsur`), Palm Springs, Julian, El Centro, the deserts and south coast mountains (Ridgecrest, Johnson Valley, Big Bear, the San Gabriels, Ocotillo Wells, the Imperial Sand Dunes), the Sierra from the Kern River north, then Chico, Red Bluff, Lassen, Mount Shasta, Redding, the Trinity Alps, Alturas, Stonyford, Ukiah, Covelo, Eureka and the row along the Oregon line; two are mostly or wholly in Nevada (`reno`, `carsoncity`). Sources and terms: top of `tools/california.py`.
  BLM's open riding areas there give the BLM land in them their name ("Johnson Valley, an open riding area"), and the popup says the whole area is listed as open, with the advice to ask BLM.
  Next: Big Sur, Henry Coe and the Santa Cruz Mountains, San Diego, the Santa Ana Mountains, Santa Barbara, Clear Creek, the Mojave Preserve, Joshua Tree's east side and the Colorado River; `picacho` and `buttercup` hold California's sources only and need `("CA", "AZ")`; a few squares of the north are still open (Goose Lake, Clear Lake reservoir, Adin, Orick, Garberville). The compass curve holds down to 31 N, the map's limits (`AREA` in `js/map.js`) go to 31.6 N.
- Moab (26 Dec 2026, the owner's priority): what was changed for it helps every Utah area once its tools are run again.
  - Names: `tools/fetch_names.py` -> `data/<id>/named.geojson` (named routes of OpenStreetMap, the state's trail names) and `sites_services.geojson` (drinking water, toilets).
    `tools/trail_names.py` puts them on lines that have none, by place and heading. `data/trail_names.json` holds the well-known trails: names, permits, fees, and the public pages
    where each name was seen on two pages. Facts only: never a line, rating or description from a guidebook, app or club. `box` where a name is used twice.
    `also`, `part`, `about`, `url`, `level` on a line come from there. `nameby: "O"` means the name is OpenStreetMap's on another source's line: keep the credit. `source` must pass through.
  - Closures: `utah.decided()` lays BLM's travel plans (`utah.PLANS`: Labyrinth Rims / Gemini Bridges 2023, San Rafael Swell 2024) over BLM's national list. What a plan closes is closed, whatever
    the list says. BLM was looking at the 2023 plan again in 2026: check for a new decision before each refetch. `tools/build_pack.py` uses `blm_public.routes("UT")` and `utah.decided`: keep the names.
  - On `roads_added`: `open` = BLM lists it as open to every motor vehicle (green in "What are you driving?"; never with a note), `off` = BLM ground where only listed routes may be driven and this one
    is not listed, `differs` = BLM and OpenStreetMap disagree. `check_area.py` fails a road that is open and also has a limit.
  - Arches and Canyonlands roads carry "Park rule: street-legal vehicles only, no ATVs or UTVs". `closedNote` in `js/ride.js` and `js/plan-worker.js` must read notes the same way.
  - In `data/trail_names.json`: `road_rule` puts a rule on a trail's road lines (Coyote Canyon: closed, permit only), `box` in a site rule keeps it to one place. A well-known ride's pin in Search (`OnLine` in `tools/build_names.py`)
    `system` names the trail system a trail is part of (Navajo Rocks: its Search row then opens on a real trail, not on a connector); `at` puts a Search row or a site's badge on the agency's own spot. A square's `open` in `tools/areas.py` is where `map#go=<id>` opens when the whole square is too wide (Moab: the town).
    goes on a piece an agency lists first, then on any line of its name, then where a source has the name; the popup's button finds the line by `name`, `also` or `part` (`onLine()` in `js/map.js`).
  - No jeep or bicycle rating list that may be reused was found (BLM has none): `level` is only the state's words where an agency gave them.
  - An area whose `osm_names` is fetched again needs `fetch_roads` again too: tracks are now in it.
- Utah and Wyoming (26 Dec 2026): 120 areas (309 in all with the ones below). Sources, terms and what was left out: top of `tools/utah.py`, `tools/wyoming.py` and `tools/blm_public.py`.
  - Wyoming has no parcels (no layer that may be reused was found). BLM lists routes for only part of Wyoming, mostly the Bighorn Basin: keep the warning.
  - Wyoming's hunting units may not be used closer than 1:100,000: they carry `far`, and `js/map.js` hides their lines and names from zoom 11.
- The plains (28 Dec 2026): `chadron`, `fortrobinson`, `valentine`, `halsey` (Nebraska), `cimarron`, `tallgrass` (Kansas), `picketwire`, `trinidadco`, `picturecanyon`, `pawneebuttes` (Colorado, on its grid). Sources and terms: `tools/nebraska.py`, `tools/kansas.py`. The Nebraska squares end at Wyoming's (-104.05) and at the South Dakota line (43.00).
  - Nebraska: no school land (leased to ranchers), no property lines (the state's parcel file is for official use). The numbers "TRA-0000" of its state park trails are left out. Kansas: no state wildlife or walk-in areas (no terms stated).
  - Colorado's parcel service holds nothing for Bent, Otero and Las Animas counties: `colorado.lots()` takes an empty square only when the service itself counts none there.
  - Not read: the pages of the Nebraska forests, the Cimarron and Comanche grasslands and Nebraska's state parks refuse programs. OpenStreetMap file for `osm_local.py`: `states-plains`.
- Arkansas and Oklahoma (27 Dec 2026): `mena`, `brokenbow` (holds the town of Mena; OK and AR), `hotspringsar`, `upperbuffalo`, `jasperar`, `lowerbuffalo`, `talimena` (OK and AR), `wichitaok`. Sources and terms: `tools/arkansas.py`, `tools/oklahoma.py`
  (land from USGS PAD-US). Both are in `areas.NO_HOMES`, like Colorado: names that lead to a home are left out.
  - Wildlife areas that are leased timber land (`LEASED`, `TIMBER`) are never shaded as public, whatever the data says: the agencies' own pages say private. They are in the hunting layer with "private timber land".
  - Oklahoma: no school land (leased to farmers), no tribal shading (the public outlines are census areas), no property lines.
  - Wolf Pen Gap: the record gives ATVs and motorcycles different dates on one trail; the shorter season stands for both (`arkansas.wolf_pen()`). `fetch_mvum.dates()` joins a season over New Year that is written as four periods.
  - Hot Springs Off-Road Park is private: a badge by hand, its trails are not on the map.
- Texas and more (27 Dec 2026): `chisos`, `boquillas`, `persimmongap`, `bigbendranch`, `riverroadtx` (Big Bend), `guadalupe`, `caverns` (TX and NM: no OpenStreetMap file here holds both, so these two ask Overpass), `littlesaharaok`. Sources and terms: `tools/texas.py`.
  - Texas Parks and Wildlife's outlines may not be used for profit: take them out if the site ever charges or carries ads. Not shaded: University Lands, land-trust ranches, Chinati Mountains (not open yet). No property lines, no hunting units.
  - The map's south limit (`AREA` in `js/map.js`) is 28.5 for Big Bend.
  - Also `paloduro`, `enchantedrock`, `newwaverly` and `samhouston` (Sam Houston National Forest: 8 motor trails on record, up to 50 inches wide), and `lakeouachita` (Arkansas). `lascruces` now holds the Texas side with the Franklin Mountains.
    On a national forest only the Forest Service's outline is used: the state's wildlife area outline spills onto private land. Davy Crockett National Forest is left out: roads only, no motor trails on record.
- Colorado (26 Dec 2026): the first 14 squares, those with the big ski areas and their neighbors; then 14 more: `lyons`, `poudre`, `northpark`, `evergreen`, `pikespeak`, `salida`, `sanddunes`, `wetmountains`, `flattops`, `grandmesa`, `bluemesa`, `uncompahgre`, `fruita`, `gateway`; then the last 14 west of the plains: `creede`, `pagosa`, `alamosa`, `spanishpeaks`, `walsenburg`, `craig`, `meeker`, `debeque`, `maybell`, `lodore`, `rangely`, `douglaspass`, `dovecreek`, `utemountain` (the files of the last 28 are not in git). Only the plains east of -104.60 are not on the map: last or not at all.
  - BLM's Colorado land records list some leases and easements (hunting, fishing, conservation) as public land: `colorado.manager()` leaves them out, because the ground is private.
  - A name that leads to somebody's home (a residence, summer homes, a person's driveway, a house number) is not shown or searched: `colorado.public_name()`, used by `build_layers.py` and `build_routes.py`.
    The road stays, with its number. Cattle trails called "Stock Driveway", street names and rental buildings keep their names.
  - Check a square's name against `places.geojson` before building: Estes Park and Rocky Mountain National Park are in `fraser`. Sources, terms and what was left out: top of `tools/colorado.py`.
  - COTREX (the state's trail list) is NOT used: its terms forbid copying it or adding it to another data set. Ask Colorado Parks and Wildlife before using it, also the copy inside their public GIS service.
  - Most state trust land is closed to the public there. A name ending in "State Trust Land" makes the tap say so (`js/map.js`): keep that ending.
  - The MVUM service has almost no motor trails for the White River National Forest (Vail, Breckenridge, Aspen): keep the warning. Parcels are missing for ten mountain and western counties (`MISSING` in `colorado.py`).
  - `build_layers.py` and `build_routes.py` keep an area's line in `layers/areas.json` when its folder is not on disk (a partial copy of the repository). To take an area off the site, take it out of `areas.py`.
  - Photo: NAIP 2024, 2 ft, in the box called `IDAHO` in `js/map.js`. No cell coverage yet: the FCC's files are not here.
  - An empty or uneven answer can be right (no hunting in Yellowstone, no forest near Recluse, a shape half a metre outside the box): the tools check the server's own count before they accept it.
- Arizona and New Mexico (26 and 27 Dec 2026): 50 squares: `snowbowlaz`, `sedona`, `jerome`, `prescott`, `lakepleasant`, `mountlemmon`; `taos`, `santafenm`, `jemez`, `sandianm`, `cedropeak`, `ruidoso`, `alamogordo`; and the second dozen `phoenix`, `superstitions`, `fourpeaks`, `payson`, `tucson`, `grandcanyon`, `pecosnm`, `angelfire`, `gila`, `silvercitynm`, `farmington`, `robledo`; and the third `sunriseaz`, `jacoblake`, `arizonastrip`, `lakehavasu`, `quartzsite`, `patagonia`, `chiricahuas`, `lascruces`, `chama`, `mounttaylor`, `socorro`, `carlsbad`; then `showlow`, `alpineaz` (the White Mountains) and `swansea` (Highway 95 between Lake Havasu and Parker); then `lakemead`, `page`, `ironwood`, `tucsonmountains`, `wickenburg`, `safford`, `cochise`, `oatman`, `petrifiedforest`, `chaco`.
  Yuma lies in California's `picacho` and `buttercup`, which hold both states since that day. `patagonia` and `lascruces` end at the Mexican border.
  Sources, terms and what was left out: top of `tools/arizona.py` and `tools/new_mexico.py` (both need shapely). About 50 more squares are worked out in `workshop/state-prep/arizona` and `.../new-mexico` (`squares.json`, `notes.md`).
  - Southern Nevada (27 Dec 2026): `redrocknv` (Las Vegas, Red Rock Canyon, the Spring Mountains) and `valleyoffire` (with Logandale Trails); then `lakemead` (holds Nellis Dunes), `jean`, `goldbutte` (its north, Whitney Pocket, is in `arizonastrip`) and `sandmountain` near Fallon. BLM's route layer has records around Logandale only, most without a vehicle class: keep the warning.
  - Twelve more (January 1, 2027): `greatbasin`, `cathedralgorge`, `toiyabe`, `austinnv`, `ashmeadows` in Nevada; `kanabcreek`, `toroweap`, `winslow`, `gilabend` in Arizona; `gilanorth` (Aragon and Horse Springs: the Gila Wilderness, Snow Lake and Reserve lie outside it), `mora`, `quemado` in New Mexico.
    `gilabend`, `kanabcreek` and `winslow` have no Arizona State Parks trail records (`NO_STATE_TRAILS` in `tools/arizona.py`): the terms ask the user to hold the agency harmless, the owner's decision. The older Arizona squares still use them.
    `toroweap` ends at 112.90 W because Havasupai land begins at 112.876 W: never make it wider. Its south is the Hualapai Reservation. Department of Energy land in Nevada is named "access restricted" (`ENERGY` in `tools/nevada.py`), so the planner warns there.
    None of the twelve is in `js/search-first.json`: `build_first.py` would have pushed 79 older rows out. Search finds them once `famous.json` is in. Their rows were added to the search lists without running `build_names.py` over the whole map, which moves pins when the stored squares are not all here.
  - Sedona's official OHV routes are in `data/trail_names.json` by Forest Service road number (`mvum`, `near`), from the State Parks list; `trail_names.numbered()` puts the name on the route. Soldier Pass needs a permit: the popup says so and links to it.
  - Clinics that are a school, day-care, shelter, children's home, treatment, rehabilitation, nursing or women's clinic get no badge and no row in Search: `roads.care()`; `clean_names.py` takes them out of a built square.
  - Their `data/<id>/` and `layers/<id>/` are NOT in this repository: only in the storage (`from` in `layers/areas.json`) and on the owner's computer. `build_sizes.py` keeps the last sizes of a stored area that is not on this computer.
  - OpenStreetMap: `~/.cache/trailcheat/southwest.osm.pbf` holds these two states together with California and Nevada (`tools/osm_local.py --make southwest arizona new-mexico california nevada`). A square that also touches another state needs that state in the same file; `lascruces` has a corner of Texas (`osm_states` in `areas.py`), so it asks Overpass.
  - State Trust land needs a permit in both states. The names `Arizona state land, ...` and `New Mexico State Trust land ...` make the tap say so (`js/map.js`): keep those beginnings. BLM Arizona does not tell trust land from the little other state land.
  - Tribal land carries the tribe's name (Bureau of Indian Affairs outlines, for reference only). A piece where two reservations meet has no name; the tap still says to ask the tribe.
  - The MVUM service has almost no routes for the Tonto and Apache-Sitgreaves national forests: keep the warning. Name the Apache-Sitgreaves too when its squares are added.
  - BLM New Mexico calls nearly every trail "motorized", the Continental Divide Trail too: only trails whose record names machines, or that belong to a riding area, are motor trails here.
  - No hunting layer in Arizona: Game and Fish forbids copies without a written agreement. No property lines yet in either state: only Navajo County's may be used, and none of its land is in these squares.
  - A snow trail is drawn only when the Forest Service's record opens it to snowmobiles: most there are ski trails.
  - `AREA` in `js/map.js` reaches 31.2 N and 103.2 W; the photo box ends at 102.9 W.
- Ontario, Canada (27 Dec 2026, a visitor's request): 39 squares, `"states": ("ON",)`, `"country": "Canada"`. `AREA=<id>` with `tools/ontario.py` (Land Information Ontario under the Open Government Licence - Ontario, and OpenStreetMap through
  `osm_local.py`; the whole province once in `~/.cache/trailcheat/ontario`, writes all of `data/<id>/`), then `fetch_osm_extra.py`, `build_layers.py`, `build_routes.py`. Not `make_area.py`.
  - `js/ontario.js` holds the province's outline (the border runs through squares, so `regionAt()` asks it, and moving the map over the border changes sides: `crossed()` in `js/map.js`), the words of every popup, and the passes, each with its link and the day it was read. Read those pages again each spring.
  - Never "open" or "legal": the Ontario Trail Network says which uses are on record, and who runs a trail. ATVs, never side-by-sides: the record does not name them. The road rules (Ontario Regulation 316/03) were not read: say only that they differ by municipality.
  - Left out on purpose: property lines, the maps of snowmobile and ATV clubs and of the Bruce Trail Conservancy, the province's AerialImagery service, inspectors' names in the barrier list.
  - Topo and photo: the province's own tiles (`ON_BASE`), backup Natural Resources Canada. Not saved for offline yet. Weather: Environment and Climate Change Canada, the nearest town (`canada()` in `js/weather.js`), its alerts word for word.
  - Trip planner: `"land": "ON"`, the American `judge()` with a few of its own rules. In parks and conservation reserves an off-highway vehicle gets a trail only where its use is on record.
  - Page `/ontario` (`ontario_page()`): when something missing is added, change it, `WORDS.ON.fresh` in `js/abroad.js` and this. One trail drawn twice (the network's line up to 250 m beside the volunteers'): `ontario.py` puts the record on the volunteers' line (`line` = "osm") and says so; with another name (`also`) only within 60 m and at about the same length. What a park's page says of one trail is in `TIPS` in `js/ontario.js`. `grandportage` (Minnesota) ends at 48.125 because `kakabeka` begins there, `isleroyale` at 48.24 because of `sleepinggiant`. Next: Terrace Bay and Nipigon, Hamilton and Halton's conservation areas, Awenda, Ottawa, Sandbanks.
  - "Permissive" in OpenStreetMap on ground that no record calls public is no leave for a machine by itself (`judge()` in `js/plan-worker.js`, Ontario only, 28 Dec 2026): no ATV, side-by-side or dirt bike without an
    agency's record, and a car is told that there is none. Haliburton Forest and Rock Dunder are places in `layers/permits.json` with an outline of their own (the Forest's was drawn around its own roads, public roads cut out).
    "Conservation Area" in a name does not make ground public: compare a new square's names with the authorities' own directory (ontarioconservationareas.ca). A land trust's ground goes in `TRUST` in `ontario.py`
    ("Private reserve, open with a pass", its words in `js/ontario.js`), one with no owner found in `UNSURE`. Test: `node tools/test_leave.js`.
  - Water (`tools/crossings.py`, 28 Dec 2026, after an outside review): a road or motor trail crosses more than 100 m of water only where OpenStreetMap has a bridge, ford, ferry, bank, pier or dam, or a main road, never because a line is drawn there. `data/ontario_crossings.json` lists the ones looked at on the province's photo, with the photo's year at that spot: `solid` (104) stay, `doubt` (4) are left out. A new square: `AREA=<id> python3 tools/crossings.py` lists what is cut, look at each on the photo and write the sure ones there. Winter roads (`on_ice()` in `build_routes.py`: also `surface=ice`, the way over Lake Simcoe had only that) are on no route and no map layer.
  - No street address in the name of a badge or in Search (`without_address()` in `roads.py`; `check_area.py` fails on one). A name kept in one place only (Negro Creek) counts by where the road lies, in the planner too.
  - Local land (`local()` in `ontario.py`): "Conservation area or local forest" only when its name or an official page says it is public; else "Nature reserve or forest, owner not on record": gray, its own part (`landUnknown`), never called a park or public land, and in the planner it counts as land that may be private. First Nation land is not public land either: own color, own words. Inside a city only the towns' trails of 2 km or more, no bicycle lanes. The province's map server was down for three hours that night: raw data stays in the cache.
  - Water: the network has canoe routes whole, lakes and all. Only their carries on land are drawn (`carries()`; carries under about 60 m get lost). `ashore()` takes out any other trail's run over open water: more than 500 m, 100 m for a motor trail. What has a crossing on record stays (next point), and so does a beach walk drawn a little out in a wide lake. What it took out: `over-water.json` in the square's cache folder; look at the longest on the photo.
- Switzerland (26 Dec 2026, the first country outside the US): 21 squares for the whole country and Liechtenstein, `"states": ("CH",)`, `"country"`, `"regions"` (cantons; the list of places shows a square under each). Sources and terms: top of `tools/switzerland.py` and `/sources`. `AREA=<id>` with the venv Python: `tools/switzerland.py` (reads whole-country files kept in
  `~/.cache/trailcheat/switzerland`, about 0.85 GB; writes all of `data/<id>/`), then `build_layers.py`, then `build_routes.py`. Not `make_area.py`. Two squares at once at most, but `build_layers.py` and `build_routes.py` one after the other (both write `areas.json`).
  Squares of 0.80 x 0.58 degrees from 5.95 E, 45.81 N, the crowded ones cut in two. Their files are not in the repository. Inside places of 2,000 people or more, small streets and paths without signs are left to the base map.
  - Trail classes have their own legend keys (`"only": "CH"` in `js/legend.js`: never in the US legend, never on a sheet): hiking yellow, mountain red, alpine blue with white dashes, via ferrata black dashes, a path without signs gray (never the US green: the way up the Matterhorn is one).
    A signed trail on a road is a thin line inside the road (`hike` in `roads_added`). A new key needs `KINDS` in `js/layers.js`, `show` in `js/abroad.js` and `js/around.js` too.
  - Huts, inns, campgrounds, parking, lift stations and lifts come from swisstopo (`src: "CH"`). No opening times, fees or timetables are on record: the popup says so.
  - Live since the end of December 2026, marked as new: `/switzerland` (made by `switzerland_page()` in `tools/build_state_pages.py`: what is there and what is missing), a line at the top of the layers and one message on the map (`fresh` in `js/abroad.js`). When something missing is added, change all three.
    `data/switzerland_towns.json` (`tools/switzerland.py --towns`): places of 50 people and more; only these go into the search lists of the whole map. Kilometers come with the country: `B.unitsFor(spot)`, called by the map and by a trip link before the map moves.
  - Climbs: `climbs()` in `tools/build_routes.py` reads OpenStreetMap's `via_ferrata_scale` and names (via ferrata, Klettersteig; not "Zustieg", which is only the way there). A climb is never on a route and is drawn as a via ferrata from OpenStreetMap (`src: "CHO"`), cut out of swisstopo's path; fixed ladders (scale 0) count as alpine.
  - Trip planner: `osm_local.py --make switzerland switzerland liechtenstein` (Geofabrik, both of one day), `"land": "CH"` in `routes.json`, rules in `judgeSwiss()` in `js/plan-worker.js`. Cars, bicycles and walkers only: the American vehicle classes mean nothing there.
    No tracks for cars unless a record says yes (Forest Act, article 15). Via ferratas and routes of grade T5 and T6 are never used, alpine trails only when nothing else gets there, and always said. A trip stays in one country.
  - The map is held in one country at a time (`REGIONS`, `toRegion()` in `js/map.js`; `B.region()`, event `bcm:region`): its limits, base maps and words change together. A new way to move the map to a far spot must call `B.toRegion` first. `js/abroad.js` says which layers have
    nothing there and swaps the legend's words. An American service must never seem to answer for another country ("no fires", "no warning"): radar, forecast, "What are you driving?" and offline saving refuse there and say so.
  - swisstopo's pictures are not saved for offline: its terms send offline use to the downloads. "No data" in `land` is the ground past the border: never shaded, a tap says so. Zoomed in, the topo map is white there.
  - The popup, the saved files and the planner say the class in words: an alpine trail (white-blue-white) is for experienced mountaineers only. Heights are the EU's 30 m model: less exact in 3D, standing and climb.
- South Dakota (26 Dec 2026): the first 8 squares, the Black Hills and the Badlands. Sources, terms and what was left out: top of `tools/south_dakota.py`.
  - The Black Hills National Forest's "Special Designation" trails (MVUM symbols 11 and 12) are for vehicles 62 inches wide or less: `fetch_mvum.py` writes that into `rule`, the trip roads carry the symbol as `11/62` and `12/62`.
    "What are you driving?" shows them green for UTVs with the limit in words. The forest's own page says so (quoted in `fetch_mvum.rule()`), only for this forest. `park` ("blackhills", "blackhillsroad", "blackhillswy", "blackhillsboth") gives the popup the permit for that side of the state line.
  - Tribal land there is the whole outline of a reservation, private lots included: the name says so. No parcels, no hunting units, few snowmobile trails: the state keeps those to its own maps.
  - `edgemont` (Angostura, the southern Buffalo Gap) waits for Nebraska: 44 percent of its box is there.
- New Hampshire and Vermont (26 Dec 2026): 13 squares, five of them with land of both. Sources, terms and what was left out: top of `tools/new_hampshire.py` and `tools/vermont.py`.
  - Their corners in Maine, New York and Massachusetts have no state records yet. No property lines in New Hampshire; Vermont's are 10 acres and up.
  - State trail records carry `by`: drawn dashed in "What are you driving?", never "listed open". Vermont's ATV club trails are nearly all missing.
  - The photo there is the `naip4` source (`NEWENGLAND` in `js/map.js`). `sayBare()` tells a visitor who opens the map where there are no layers yet.
- Tennessee and North Carolina (27 Dec 2026): Great Smoky Mountains, Royal Blue, Pisgah and Brown Mountain. Sources, terms and what was left out: top of `tools/tennessee.py` and `tools/north_carolina.py`.
  The park's own trail lines (`GRSM_TRAILS`) come before USGS's copies and say what the park has closed: fetch them again now and then; the trip planner leaves the closed ones out (`PARK_CLOSED` in `build_routes.py`).
  North Cumberland's trails are drawn from the state's published list, with its permit words (`PARKS` in `js/map.js`). Windrock is a private park: a badge and a link, its map is never copied.
- Maine and New York (27 Dec 2026): five squares only, around Acadia (`acadia`, `isleauhaut`), Baxter State Park (`baxter`) and the Adirondack High Peaks (`highpeaks`, `saranac`). Sources, terms and what was left out:
  top of `tools/maine.py` and `tools/new_york.py`, both called through `areas.east()`.
- Ten eastern squares (1 Jan 2027): `warrenpa`, `marienville`, `ridgway`, `kinzua`, `pinecreek`, `slaterun`, `rickettsglen` (Pennsylvania), `ellicottville` (New York), `cloudland`, `southcumberland` (Tennessee, Georgia, Alabama).
  Every PASDA set we read (land, game lands, launches, parcels) asks its user to indemnify the state or the makers. So these seven Pennsylvania squares use `tools/pennsylvania_open.py` (PAD-US, public domain) and nothing from PASDA;
  a new Pennsylvania square does the same. Only the squares in `areas.PASDA`, made before, still use `tools/pennsylvania.py`: the owner decides about them.
  - New York's agencies do not let their trail, land and hunting layers be passed on, so its land and its state wilderness come from PAD-US (as of 2021), and there are no hunting units and no parcels. data.ny.gov and State Parks'
- Well-known eastern places (2 Jan 2027): `landbetweenlakes` (Turkey Bay), `mammothcave`, `shawnee` (Illinois), `cuyahoga` (Ohio), `indianadunes` (Indiana), `littleriver` (Alabama), `tallulah` (Georgia). Illinois and Indiana: `tools/illinois.py`, `tools/indiana.py`,
  land from PAD-US only, no parcels, no hunting units. `shawnee` takes its OpenStreetMap roads from the file `ohio-valley` (Illinois, Indiana and Kentucky of one day, `osm_local.py --make`).
- South Florida (2 Jan 2027): `bigcypress` and `everglades`. The map's south limit is 24.3 (`AREA` in `js/map.js`); the limits in `js/radar.js` must hold all of it, or switching the radar on pushes the map away.
  - Reservations come from the Bureau of Indian Affairs (`new_mexico.TRIBES`, used by `tools/florida.py`): PAD-US has none in Florida.
  - Every record calls Big Cypress's trails walking trails, the swamp buggy and ATV trails too. They stay "motor use not confirmed", and `big-cypress-orv` in `layers/permits.json` says why: never mark one as open without the preserve's own list.
  - Florida's boat ramps (FWC) are left out of these two. `roads.FLAT` drops a postal address used as a path's name; look at `places.json` for such names in every square near a city.
- Six well-known places (2 Jan 2027): `medora` and `thronorth` (North Dakota: both units of Theodore Roosevelt National Park and the Maah Daah Hey Trail between them), `catskills`, `bearmountain`, `shawangunks` (New York), `capecod` (Massachusetts).
  Boxes of their own, on no grid. Sources, terms and what was left out: top of `tools/north_dakota.py` and `tools/massachusetts.py`. The south end of the Maah Daah Hey Trail (below 46.805 N) lies outside.
  - The grassland is a checkerboard: over half of both squares is private. "Private land" is never shaded there, a tap says it. A Forest Service order keeps every vehicle on the Forest Service roads until July 22, 2028 (`little-missouri-grassland-*` in `layers/permits.json`). North Dakota's state layers were not read for terms: no hunting units, no property lines.
  - The Forest Service's motor vehicle use service has nothing for the Dakota Prairie Grasslands. Keep the warning.
  - Nameless OpenStreetMap campsites stay only on the grassland, park and BLM land in North Dakota (`fetch_access.py`): most of the others are lots for oil field crews, and school trust land allows no camping.
  - Massachusetts' trail list of 2020, in USGS's records, calls foot paths around ponds fit for wide OHVs: its motor marks are not believed (`state_motor()` in `fetch_trails.py`). Town land named after who sold or gave it stays without a name.
  - Cape Cod's oversand route: a yearly rule in `layers/permits.json` (`cape-cod-oversand`), open April 15 to November 15. Read the seashore's pages again each spring.
  - House numbers before a street's name ("12 Elm Road", a driveway in OpenStreetMap) are dropped in the New York and Massachusetts squares only (`roads.HOUSE_NO`, `NO_NUMBERED`): in the West roads are called by numbers. Add a new eastern square to that list.
- Minnesota, Wisconsin, Michigan (27 Dec 2026): 15 squares (Boundary Waters and the whole Superior Hiking Trail; Black River Falls; Pictured Rocks). Land is PAD-US through `tools/padus.py`, one tool for states whose own layers bind their user.
  - Nothing is taken from the three state DNRs' own services: using Minnesota's and Wisconsin's data counts as accepting their terms, and Michigan's asks for a promise to pay the State's costs. Only the owner can accept those. The pages say what is missing.
  - USGS's trail list (public domain) carries dated copies of the states' trail records: `state_motor()` in `tools/fetch_trails.py` reads the machines from them. Always "for information", with the date, never listed open; the popup links to the state's own maps (`DNR` in `js/map.js`).
  - Which copy of a trail is a motor trail (`tools/fetch_trails.py`, 27 Dec 2026, every state): being near an agency's motor trail proves nothing. On its ground (95 percent within 15 m, same heading) a copy without a name, or with a name in common, is the same trail and
    takes the agency's record and source. Other name: both lines stay. Only nearby: "Motor use not confirmed", never "closed". A record that says no to all machines is never a motor trail; no to two and a blank only counts as the same trail with the same name or none.
    BLM's list speaks for BLM land only: `across()` in `tools/trail_names.py` cuts a listed route at the border of state, private, tribal, military, local, forest, park, refuge and Reclamation land, and the piece there is dashed (`via`).
    In Oregon, Washington and Montana our land files hold no private land, so ground missing from them is treated as not BLM's (BLM's own layer agreed at 203 of 209 places). Never say that such a piece is private. Check: `tools/test_land.py`.
    Every agency motor trail must be on the map in the end: a line left out as a copy of a trail without motor use is drawn after all. After a change: `~/.cache/trailcheat/venv/bin/python tools/test_motor.py`. Squares built before that day get it with their next build.
  - `fetch_lakes.py` cuts a lake that reaches far past the square (Lake Superior) at the square's edge.
    layers bind whoever uses them to a contract: the owner decides, not a tool. `new_york.wilderness()` puts the state's wilderness in the wilderness layer, because bicycles are not allowed there (6 NYCRR 196.7).
  - Trails are USGS's and OpenStreetMap's in both states; no snowmobile or ATV trails were found that may be used. `LAND_RULES` in `js/map.js` says the rules of Baxter and Acadia on every tap there: read the parks' pages again each spring.
  - The Maine and New York corners of the New Hampshire and Vermont squares get these records when those squares are fetched again.
- West Virginia and Virginia (27 Dec 2026): the Hatfield-McCoy counties and Shenandoah first. Sources, terms and what was left out: top of `tools/west_virginia.py`, `tools/virginia.py` and of the module of each neighbor. The state's trail inventory is used for Hatfield-McCoy only.
- Ohio (27 Dec 2026): the Wayne National Forest's riding first: `mondaycreek`, `athensoh`, Hanging Rock in `beechfork` and its north end in `jacksonoh`. Sources, terms and what was left out: top of `tools/ohio.py`. The Wayne opens its motor trails on the first Friday in April and
  closes them on the first Monday in December: `fetch_mvum.py` shows the days that are open in every year (April 7 to November 30). Read www.fs.usda.gov/r09/wayne/recreation each spring, and the Greendale closure in `layers/permits.json` after December 31, 2026.
- Kentucky (27 Dec 2026): the Red River Gorge first; sources in `tools/kentucky.py`. Some of its roads close in winter by an alert, not in the motor vehicle use data: a rule in `layers/permits.json` (`red-river-winter-roads`) says it.
  Read the Daniel Boone National Forest's alerts again in spring and take it out when the roads open.
- A trail closed on fixed days with no motor record of its own carries `closed_on` ("12/15-03/31"; Badin Lake, `tools/fetch_mvum.py`): `js/ride.js` hides it on those days and the planner leaves it out (`"C"` records). A new property of a
  layer must be added to `KEEP` in `build_layers.py`, or it is dropped without a word.
  The District of Columbia has no page of its own (`LATER` in `tools/build_state_pages.py`): only corners of squares reach into it.
- Riding parks that sell permits (Hatfield-McCoy, Windrock; the owner's decision, 26 Dec 2026): never their own maps, only public records and OpenStreetMap. The feature carries `park` ("hatfield"), `PARKS` in `js/map.js`
  holds the words and the fixed links to the park's own maps. A trail, a road and a site can carry it.
- OpenStreetMap files: `osm_local.py --make states-east <states>` makes a file of its own for some states; the first file that holds every state of an area is read.
- `tools/check_built.py <id>` (28 Dec 2026): do an area's layers still say what its sources say? `make_area.py` runs it at its end, and `storage.py --layers` refuses an older copy. `data/<id>/built.json` lists the sources a build read.
- `data/` holds source GeoJSON (WGS84). `python3 tools/build_layers.py` writes the trimmed
  files the site loads from `layers/`. Edit `data/`, rerun the tool, commit both.
- Visitors' phones must not query agency servers for vector layers. Fetch once, simplify,
  save as static files (GeoJSON, or PMTiles when a layer gets big).
- Base maps are loaded straight from public servers: USGS National Map topo tiles and Oregon
  OSIP 2024 one-foot imagery (`exportImage`, small requests only: large ones come back partly
  black). If OSIP fails, the map falls back to USGS imagery.
  OSIP is asked for `format=jpgpng` so it is see-through past the Oregon line (plain jpg comes back black there).
  Idaho (east of -117.25), zoomed in, since 25 Dec 2026: USDA NAIP 2025 at 1 ft from Microsoft Planetary Computer (`askNaip()` in `js/map.js` first asks for a mosaic number, no key), and in Ada County from zoom 17 the 2025 3-inch photo of the Ada County Highway District (its service states no terms). The State of Idaho copy (ISU) and insideidaho.org were too slow or older. Backup when Microsoft does not answer: USGS NAIP Plus (about 2 ft, `imagery.nationalmap.gov`, added 25 Dec 2026)
  fills in; it refuses pieces in bursts, so `js/map.js` retries gently.
- `vercel.json` sets a strict Content-Security-Policy. A new outside host (tiles, fonts) must
  be added there or the browser will block it.
- Offline PDFs are assets on the GitHub releases `maps-v1` (the four route maps) and `maps-v3` (Granite 3x3, 6x6
  and 12x12 satellite, 6x6 and 12x12 topo, published 25 Dec 2026 with the owner's yes; `maps-v2` holds the older satellite three), never committed (GitHub
  blocks files over 100 MB). New sheets go on a new release tag and get linked from
  `downloads.html` with file size, area covered and type. Every download must be a geotagged
  PDF or TIFF.
- Release `maps-v4` (25 Dec 2026) holds the live sheets: 34 for the Boise riding areas and the five Granite sheets, rebuilt because
  the old ones shaded private inholdings as national forest. Places, centers, sizes and phone numbers are in `tools/sheet_places.py`:
  `make_sheet.py --place <id>`, then `check_sheet.py --place <id>`. Idaho photos come from `tools/naip.py` (USDA NAIP 2025, 1 ft, public
  domain, Microsoft Planetary Computer, no account). Idaho sheets carry a table of routes open part of the year. Gates were filled in for every area on 25 Dec 2026 (inside `areas.METRO` they are left out).
- Hosting: Vercel, linked to this repo. Both are named `trailcheat` since 26 Dec 2026 (before: `granite-maps`; the old GitHub links and granite-maps.vercel.app still work). The folder on the owner's computer is `trailcheat` too; a link stays at the old folder name. `workshop/` (never committed) holds the ski map projects, the finished ski maps (`workshop/ski-maps-overnight/finished/<slug>`) and the side copies of this repo. Never make a new repository with the old name: that breaks its redirects. Every merge to `main` goes live. The address is trailcheat.com (bought by the owner 25 Dec 2026 at Namecheap, connected in Vercel; `www` redirects to it).

## Design rules
- The map draws a shape once when neighbouring areas hold the identical one, and holds at most 16 areas (`AT_MOST` in `js/map.js`).
- Phone first. Test at 375 px wide before merging. Touch targets at least 44 px.
- Uncluttered: icons for food, toilets, campgrounds and so on. Small names set off to the side
  of a line, never boxes over roads.
- Hiking-only trails in green, stronger inside wilderness. BLM motor trails solid brown.
- The owner said on 24 Dec 2026: finish the Granite area first; other areas wait.
- Property shading very light.
- Every layer has a switch, and its samples in the panel are the legend. Keep them in step: a sample
  is drawn the way the line is drawn on the map, and no line may appear that has no sample.
- Names (27 Dec 2026): the rules are in `tools/roads.py`, checked by `tools/test_names.py`; `tools/clean_names.py <area>` applies them to a built square. A name that leads to one house goes, the line stays.
  A trail that calls itself private is "Private trail", not in Search. A trail whose own name says closed or abandoned stays, in dashed red (`shut`, `trailShut`); only planned or taken-out ones are left out of a new build.
  Badges of public sites always stay, but for places of care for children or patients and juvenile facilities (`roads.care`). A name kept against the rules goes in `ALLOW` with the reason.
- A route is drawn once. A trail that the MVUM shows as a motor route is left out of the hiking trails
  (`tools/build_layers.py`), or the green line hides the motor color.
- A trail that only its name calls a motor trail ("OHV Trail 99": `named_motor()` in `tools/build_layers.py`) is dashed brown, "not confirmed", with its own sample and switch. The map knows it by
  the words of `BY_NAME`, which stand in `build_layers.py` and `js/map.js`: keep the two the same. Drawn the same way, by the mark `unsure`: a trail that only the USGS copy of a BLM record, together with its name or a riding area's own page,
  calls one (`recorded_yes()`). Such a "Yes" alone is only said at a tap. The states' own records of Michigan, Minnesota and Wisconsin are lists: solid, "State lists it as". A new map layer that answers a tap must be added to `TAP` in `js/map.js`.
- Public land is shaded by who manages it (national forest, BLM, state, other federal), with its own switch.
- Campgrounds, trailheads, rental cabins, picnic and boating sites and sno-parks are badges (a colored disc with a
  white picture). The pictures live in `js/legend.js` as plain shapes so the site, the panel and the PDFs draw the
  same badge (`tools/fetch_sites.py`, Forest Service recreation sites; private recreation residences are left out).
  Forest Service rentals are named "... Rental": the word "cabin" is never printed, and `check_sheet.py` fails a sheet that has it.
- The red medical cross (28 Dec 2026): someone hurt follows it, so only hospitals, emergency rooms, urgent care and ordinary clinics carry it, never a spa with IV drips, a dentist, a vet, imaging or a billing office.
  The words stand ONCE, in `js/medical.js`; `tools/medical.py` reads them from there. The map applies them as an area's file arrives and to Search, so old squares are right without a rebuild; builds and sheets use them too.
  A hospital or emergency room never goes because of another word in its name; only a department under a hospital's name, or a hospital its own record calls psychiatric or for rehabilitation, counts as one kind of illness.
  In the popup the number to call (911, 112) always stands right under the word on the emergency room, and what is not on record is "not known here", never "no".
  A practice for one kind of illness keeps it only where nothing surer is within 10 miles; a name that does not say stays, and the tap says so. Search removes only names no campground or lake has (`in_search`). Test: `tools/test_medical.js`, `tools/test_medical.py`.
  `fetch_osm_extra.py` writes `med` (which kind) and `er` (emergency room yes or no) from OpenStreetMap's tags. Squares built before that have neither: `js/medical-records.json` (28 Dec 2026) says it for them, by place; a square fetched again needs it no more.
- OHV parking, boats and camping (the owner's ask, 25 Dec 2026): `tools/fetch_access.py` -> `data/<id>/sites_access.geojson` (Oregon State Marine Board, Idaho Fish and Game,
  Forest Service OHV trailheads, OpenStreetMap), joined by `parking_and_boats()` in `build_layers.py`: one badge where two sources know a place, `siteOhv` for OHV parking,
  and the distance from a camp to the nearest motor trail (a distance, never "you may ride from camp"). Run it for every new area. Closed ramps carry the date they were checked: refetch now and then.
- Parts of a layer (`js/layers.js`, 26 Dec 2026, asked for by the owner): every sample in the legend with company in its layer has its own switch. Buttons and menus call only `BCM.layers`
  (`get`, `set`, `parts`, `part`, `only`, `all`, `hidden`; the event `bcm:layers` after any change): the list is at the top of the file. `B.setGroup` is the one way to switch a layer; `B.drawn` holds the map layers of each.
  - `KINDS` there sorts each line into a part, by the same rules as the colors in `js/map.js` and `js/around.js`: change them together. A new source needs an entry, or its parts get no switches.
  - The condition goes on every map layer of a source (casing, line, name, the green ride lines) through `B.limit('parts', ...)`. So never call `map.setFilter` on such a layer: use `B.limit` with a name of your own.
  - Seasonal (dashed) crosses the colors: a dashed route needs both its color and "seasonal" on. `only('mvumSeasonal')` hides the routes open all year.
  - Land and lots still answer a tap when their shading or lines are off. A road tapped where a hidden MVUM route runs says so: its own record must not stand in for the rule.
  - Parts off must be shown as off ("3 of 5"), never look like "nothing here". A layer set makes the layers it names whole again. Search, routes and offline saving never look at the parts.
- "Directions" (`js/trip.js`): opens Apple Maps on iPhones, Google Maps elsewhere, only on a tap. No routing of our own: the roads still have gaps where two agencies' lines do not meet.
- Vehicle classes on Forest Service routes (`js/vehicles.js`, 27 Dec 2026): the ONE place that says which vehicles a record lists, for the popup, saved files, "What are you driving?" and the planner. A jeep follows
  the record's high clearance class (`jeep`; `car` is sedans; "truck" is over 10,000 lb and says nothing about jeeps). A class the rule allows but the record gives no dates for (`undated`), and a route listed only for
  "4WD over 50 inches" (`wide`), are unsettled: dashed, said in words, never "not allowed" and never green. `fetch_mvum.classes()` writes the fields; `tools/mvum_classes.py` adds them to finished areas (run it again after a
  merge that brings older layer files; it changes nothing twice). The planner takes an unsettled route only where
  nothing else gets there (six times the cost). Test: `tools/check_vehicles.py --ask sample.json`, then `node tools/check_vehicles.js sample.json`: it also checks that popup, filter and planner agree on every record, and the
  kept records in `tools/check_vehicles_cases.json` (add one whenever a record turns out wrong).
  - Newer records without a line (27 Dec 2026): the Forest Service has some trails several times, and only one record has a line. `fetch_mvum.py` asks for the others by number (`without_line()`): where the newest one for a stretch gives fewer
    days or leaves a vehicle out, only what all give is shown and the popup says "Sources disagree" (`against()`, the property `differ`). Neither record is always right: of fourteen trails looked up in the
    forests' own maps, the line's record was right on eleven. So look the trail up and put it into `SETTLED` with its source; it then counts without a notice, until the drawn record changes.
    The Wayne (Ohio) is shown April 7 to November 30, the days open in every year. After a change: `~/.cache/trailcheat/venv/bin/python tools/test_later.py`. Roads (map layer 1) are not checked this way.
- Reference layers, added 25 Dec 2026 and OFF until switched on: hunting units with travel management and access
  areas (ODFW), past wildfires (100 acres or more since 1985), old mines and prospects (USGS MRDS; bare mineral
  "occurrences" and gravel pits left out), snowmobile trails (Forest Service snow trails). `tools/fetch_extra.py`
  fetches all four; an area with none of one kind gets no file. With hunting on, a tap also names the hunting unit.
  The sheets draw them too (steep ground excepted).
- Tools sheet (`js/tools.js`, 25 Dec 2026): layer sets (riding, hiking, hunting, snow, everything), measure, record my track,
  GPX out and in. All on the device. The popup's "More about this spot" adds UTM, section, a link to the spot (after the `#`,
  so it never reaches the server) and the National Weather Service forecast link.
- Also off until switched on: gates (`tools/fetch_osm_extra.py`, OpenStreetMap, with fuel, clinics, ranger stations, lookouts and hot
  springs as site badges), springs (`tools/fetch_springs.py`, USGS), township and section grid (`tools/fetch_plss.py`, BLM). A switch
  whose layer no area has stays hidden.
- 3D view (`js/map3d.js`, 25 Dec 2026): the "3D" button under the zoom buttons, off on every visit; nothing is asked of the
  elevation server until it is tapped. Heights come from Terrain Tiles on AWS Open Data (Mapzen, `encoding: terrarium`, no key),
  made from USGS 3DEP here. Chosen over the USGS elevation server, which is sharper only past zoom 14 and took 2 to 10 seconds
  a piece when asked for new ground (AWS about half a second). Zoom 13 tiles are the finest used: the data is about 10 m apart.
  `EXAGGERATION` is 1.5 (the owner chose it after seeing 2.5), the tilt stops at 60 degrees; if the number changes, change it in the note in `map.html` too.
  Turning and tilting are locked in flat mode. The scale bar hides in 3D (near and far differ). `flatBounds()` in `js/map.js` makes a tilted
  view load only the areas a flat map would. No heights within 20 seconds, or graphics memory lost: back to flat with a message.
  The CSP allows only the `elevation-tiles-prod/` bucket on `s3.amazonaws.com`.
- Buildings in 3D (`tools/fetch_buildings.py` -> `layers/granite/buildings.json`, 25 Dec 2026, asked for by the owner): the town of Granite only,
  drawn only in the 3D and standing views, on by default, loaded with the first look at 3D. Outlines: USA Structures (FEMA, CC BY 4.0, keep the credit).
  Heights and roof shapes: state lidar (DOGAMI, 2020). Roof colors: the 2024 photo; the wall color is one made-up tan. An outline with no roof in the lidar is left out (9 of 114).
  A pitched roof is a stack of slabs that share one middle, because the map seats each block on the ground under its middle: keep it so, and keep the
  source's tolerance near zero. The light is soft on purpose (`setLight`), or the slabs show as stripes. Buildings are at real height, also when hills are at 1.5.
  Never name a building or say whose it is. Not on the sheets.
- Tall buildings of a city in 3D (`AREA=<id> python3 tools/build_city_buildings.py --fetch`, then without `--fetch` -> `layers/<id>/buildings.json`, 27 Dec 2026, asked for by the owner): over about five floors
  (18 m to a real roof), Boise first, then Colorado Springs (`pikespeak`), Albuquerque (`cedropeak`), Reno (`truckee`, `reno`), Denver (`evergreen`), Salt Lake City (`saltlakecity`), Las Vegas (`redrocknv`), Phoenix with Tempe and Scottsdale (`phoenix`, `lakepleasant`), Tucson (`tucson`), Spokane (`spokane`), Asheville (`asheville`) and Knoxville (`royalblue`); a new city is one entry in `CITIES` (lidar from the fast public store, `"store"`, unless The National Map has a newer flight, `"lidar"`), and its name in the texts that list the cities (`js/map.js`, `map.html`, `tools/sources.py`). An area in the storage gets a new version folder: upload it first. A city over two areas: each building belongs to the area that holds its middle. Same source, layer, switch and light as Granite's, but one calm color, no roof slabs. Outlines: OpenStreetMap (ODbL), USA Structures where it has none.
  Heights and steps: USGS 3DEP lidar (public domain). Newer than the flight: the height in OpenStreetMap (`s` "told") or floors times the middling floor height there (`s` "floors": the tap says "about"). Homes and other buildings have their own floor height; a kind not on record takes the lower one, and over ten floors it is left out. Neither: left out and listed, never guessed.
  Some flights call every roof over 50 m noise, or have no points at all on dark roofs: `solid()` and `gap` take care of that. Read the tool's DIFFERS and GAP lists and look at each of them.
  A tap in 3D (`towerAt()` in `js/map.js`) gives the height and where it comes from, never a name or an owner: the tool stops and `check_area.py` fails if one slips in. `--look <folder>` draws every building over its lidar: look before publishing.
- Ski areas in 3D and in "Look around" on the MAIN map (`js/ski3d.js`, 27 Dec 2026, asked for by the owner): lifts, buildings and trees of every resort in `SKI`. `resort()` in `js/map3d.js` loads the file with the first 3D look within about a mile of one,
  never before; all of it is given back when the resort is left or 3D ends. Nothing to do for a new resort: its page (`ski/<slug>/index.html`, `data-files`) says where its big files are.
  - Ground: this map's own heights (zoom 13, 1.5x in 3D, 1x while standing), never those in `trees.bin`. They are read from the corner of a spot, as MapLibre draws the ground (`heightAt`): `B.heights.smooth` is half a spot off. Trees, towers and buildings at real height.
  - In 3D the lifts are drawn by the ski maps' own `ski/app/js/cable.js` (its layers renamed, what it makes on the graphics card noted and freed; `lower()` brings its 1.5x towers to real height). A change to `tools/ski_cable.js` changes this too: look at both.
    While standing, `ironwork()` draws posts, ropes (straight from tower to tower, the owner's rule: no sag), chairs and cabins in real size, never thinner than a pixel or two. The flat red line is see-through while its cable is up, so a tap still finds it.
  - Memory: one resort on a phone, two elsewhere; at most 52,000 trees on a phone, 110,000 elsewhere, in 300 m squares, plainer and fewer far away; buildings read as a stream, only those near a lift (`NEAR`, `BUILT`): Park City's file is 21 MB.
  - Standing: no trees within `CLEAR` metres of the eye, and the bar says so. Lift names there are our own labels and give way to the summits' names.
  - Switches: "Trees in 3D" (`trees`), "Buildings in 3D", "Ski areas" (part `skiLift`); the ski card's "Trails & roads" hides the lifts. A file that does not come is said in the 3D note and the standing bar. Saved with an area: `SKI_FILES` in `js/offline.js`.
  - Near a resort is measured in ONE place, `B.skiAway` / `B.skiReach` / `B.skiKeep` (and `B.skiTouches` for a saved square) in `js/map3d.js`: loading, drawing and saving for offline all use it.
  - Flat lift lines are hidden only by the cables that hang now, and only for their own resorts (`cable.names`); cables that fail bring them back (`fail()`). After 3D is left the stand-in for `gl` passes nothing on: `cable.js` gets its pictures late.
  - `B.heights.block(..., signal)`: a height piece stops downloading when everyone who asked for it has left. Give the signal wherever the asker can leave.
- Ski maps (`ski/`, 25 Dec 2026, asked for by the owner): Bogus Basin at `/ski/bogus-basin`, a 3D page with runs, lifts, directions and its own offline saving.
  It is made in a separate project on the owner's computer and brought in by `tools/import_ski.py`: never edit `ski/` by hand. `ski/app/` is the code all ski maps share.
  One map leads to everything (the owner's rule, 25 Dec 2026): the main map draws the runs on the resort's own map and the lifts (`ski_runs`, `ski_lifts`, group `ski`, on by default,
  written by the import tool, then `build_layers.py`), a badge shows from far out, and its popup opens the 3D map, whose header leads back (`map#go=<id>`). The place name in the map's
  header opens the list of places (`#area-open`), and `map#go=<area or resort id>` links straight to one. A new kind of map must be reachable this way too.
  Each new resort goes in `SKI` in `js/map.js`; then run `tools/build_state_pages.py`, which also writes the front page's list of ski and backcountry maps. A private ski area gets `closed: '...'` right after `state`: the words come first in its popups, card, search and lists, and nobody is led there. 150 are in (1 Jan 2027); the pictures of Mt. Bachelor, Mammoth Mountain, Northstar, Whitefish, Snowbasin, Schweitzer, Vail, Steamboat, Snowmass, Keystone, Winter Park, Breckenridge, Copper Mountain, Beaver Creek, Telluride, Loveland, Purgatory, Red Lodge, Wolf Creek, Powderhorn, Crested Butte, Killington, Arapahoe Basin, Sugarloaf, Snowbird, Alta, Jackson Hole, Grand Targhee, Crystal Mountain, Kirkwood and the sixteen added on the evening of 27 December (Mt. Hood Meadows to Ski Cooper in `SKI`), Okemo, Mt. Shasta, Angel Fire, Saddleback and every one added since 28 December are in the storage (`--store`), those of the others in this repository; only Bogus Basin and Brundage have a PDF. `state` there is the state of the base area, `acres` only a sourced number. Sugarloaf and Saddleback (Maine), Gore Mountain, Titus, Greek Peak, Windham Mountain and Holiday Valley (New York), Mount Bohemia (Michigan) and Red Lodge have no map area yet: badge, card and 3D map only; `AREA` in `js/map.js` must reach every ski map. A summit OpenStreetMap has at a wrong height goes in `PEAKS` in `tools/import_ski.py`; restrooms no source marks go in `NO_RESTROOMS` there.
  Words read on a resort's own page are kept by hand, each with its link and day: `data/ski_patrol.json` (patrol numbers, or without `number` what the resort says to do; `tools/check_ski_patrol.py` after every change) and
  `data/ski_new_lifts.json` (lifts new this winter; one that OpenStreetMap lacks is named as not drawn, never drawn by guess). `import_ski.corrections()` puts both on the pages. Read them again each autumn. "Open today" on a page is the `report` in `SKI`.
  Before `build_names.py` in a partial copy of the repository: bring back the layer files of every area whose folder is here (`git checkout HEAD -- layers/<id>`), or its snowmobile trails drop out of Search.
  The shared code (`route.js`, `explore.js`, `extras.js`, `map.js`) is read from the ski project's own `site/js/`, never from a finished map, which keeps the code of the day it was made. An outline of the national list that is no building in the photo goes in `WRONG` in `tools/ski_buildings.py`.
  Heights (28 Dec 2026): a file that sends nothing for 20 seconds is asked for once more, then the page says so; a piece that fails later is said too, because the ground looks flatter there (`HEIGHT_WAIT`, `HEIGHT_LOST`).
  A map with no lifts to link (Silverton) hides Directions: `ways()` in `extras.js` then promises none.
  What Directions cannot do from a start (runs that end short of the next one in the map data, lifts no run leads to, parts that are not joined) is worked out from the route code itself by `tools/ski_ways.js` and written on the page by `no_way()` at every import; `node tools/ski_ways.js --pairs <slug>` lists every pair. A longer join than 30 m at run ends was tried on 28 Dec 2026 (60 and 90 m): it mends little, so the page says it instead. The words: this map has no marked way, never that there is none on the mountain.
  Joins by hand (28 Dec 2026): `data/ski_joins.json`, one line for each: map, `from` and `to` (names of runs; `from_lift` / `to_lift` for a lift), length, drop, what the photo shows, the photo's year, the line itself. Only where the photo clearly shows open or cleared ground
  or a road the whole way, downhill, never through trees, rock or water; doubtful ones stay out. `joins()` in `tools/import_ski.py` puts them into the map's runs at every import and stops when an end no longer meets its run. Directions word them "not a marked run: look for the way across"; they never count for the longest run or the biggest drop.
  A resort where the site has no map area yet still gets its page, badge, popup, place in the list and card: the card then says its runs are on the 3D map only (`BCM.skiDrawn`, worked out from `layers/areas.json`). When its area exists: `import_ski.py --lines <slug>`, then `build_layers.py` for that area (importing again would lose the buildings added by `ski_buildings.py`).
  An area that is only in the storage and whose sources are not here: `tools/ski_layers.py <area ids>` puts the runs, the lifts and their rows for Search into it, touches nothing else, and makes a new version to upload.
  The rest are finished in the ski project: that much data should not go into this repository (import them with `--store`, see Storage). A snow station goes in `SNOTEL` only when it is near and about as high as the hill. Its worker (`ski/<slug>-sw.js`) reaches only its own page;
  like `sw.js`, never delete one that has been published. It needs the same MapLibre as the site (4.7.1). Each resort needs the owner's yes, and so does any PDF. The owner made the Bogus Basin PDF free (release `ski-v1`, never in the repository): import with `--pdf <its address>` or its buttons vanish. `.vercelignore` must keep the slash in `/data`: without it the ski data is not published.
  Keep: unofficial, follow ski patrol, ropes and signs; credits to OpenStreetMap (run and lift data stays under the ODbL), USGS / USDA NAIP, Meta / World Resources Institute.
- Storage for big files (26 Dec 2026): a Cloudflare R2 bucket, `trailcheat-files`, meant to be served from files.trailcheat.com. Until that address answers, publish nothing that needs it: `python3 tools/storage.py --check` must pass first.
  - `js/storage.js` is the one place with the address. Change it only with `tools/storage.py --at <address>` (it also changes the CSP and renews the ski workers).
  - New ski maps: `import_ski.py <folder> --store`. The page, its small lists and its worker go into `ski/`; photo, topo, heights, trees, buildings and ground go to `workshop/storage-files/` (never committed) under a version made from their contents.
    `tools/upload_files.py workshop/storage-files` sends what is new (the owner signs in with `npx wrangler login`; no keys), checks size and MD5, deletes nothing.
  - A changed file of a stored ski map (new buildings from `tools/ski_buildings.py`) makes a new version folder with every file of that map (`storage.change`): upload it before the page goes live. The old version stays, for pages still open.
  - Map areas: `tools/storage.py --layers <id>` writes `"from"` for that area into `layers/areas.json`; an area without it comes from the site. Rebuilding an area removes it: move it again. Keep its folder in `layers/` on the owner's computer.
    Layers stay plain JSON, stored gzipped, not PMTiles: the tools need whole features, and tiles measured bigger (Ketchum 2.4 against 1.4 MB, Eagle Cap 8.1 against 6.0 MB).
  - Files kept on a phone are named by their address on this site, wherever they came from, so older saved maps keep working. Never change that in `sw.js`, `js/offline.js` or the ski workers. Saving asks with `no-store`: that is how a worker knows to stay out of the way.
  - A live ski map that moves needs a rewrite in `vercel.json` from its old photo addresses to the storage: a visitor's old worker shows the old page once more, and it asks this site.
  - The bucket needs the CORS rule in `tools/storage-cors.json`, a cache rule (JSON is not cached by default) and a rule that always sets `Access-Control-Allow-Origin: *`, or an answer cached without it would block the site.
- First view of a 3D ski map, also the home button (27 Dec 2026, after a ridge hid Snowbird's base): from below the mountain at 58 degrees; if ground hides a lift's end, or it is off the picture
  or under a button, less tilt and other directions are tried on the device (`HOME_3D` in `tools/import_ski.py`). Test every new ski map at a phone, a tablet and a desktop size with `tools/check_ski_view.js`: nothing may be hidden.
- Directions on the 3D ski maps never go up a run that climbs more than 50 ft (`climbs()` in `route.js`, 27 Dec 2026). Runs that nothing else reaches are named on the page: `UPHILL` in `tools/import_ski.py`; `HARDER`, `BOTH_WAYS` and `REACHED` beside it hold other corrections of finished pages.
- Backcountry map (`tools/import_backcountry.py`, 27 Dec 2026, asked for by the owner): `ski/wasatch-backcountry`, slope angle between Snowbird, Alta, Solitude and Brighton. The maps where a mistake can kill. It is not a ski area: it is
  in `BACKCOUNTRY` in `js/map.js`, not in `SKI`, and `import_ski.published()` leaves it out (`pages()` has both). It has its own code in its own folder and never gets runs, chairs, stations, a snow station, "Open today" or a patrol phone.
  Keep: the red avalanche line; the danger sheet first at every visit; no copied or guessed forecast ("No signal: forecast not known"); no line that looks like a route we recommend; no "safe", "easy" or "open" as our own word (the tool stops on them);
  the words that the height grid smooths small cliffs and rolls. A missing slope picture looks like gentle ground, so the tool stops when one is missing. Its rules (Alta, Snowbird, Solitude, Brighton, UDOT) carry a date: read them again each autumn.
  Slope bands: 25 to 29, 30 to 34, 35 to 39, 40 to 44, 45 and over; the pictures change at exactly 30, 35, 40, 45 and the popup cuts to whole degrees. No Directions, Way back or Add to trip on these badges: name an official trailhead that has its own badge instead (`trailhead` in `BACKCOUNTRY`).
  Four more since the evening of 27 Dec 2026: Loveland Pass, Berthoud Pass (Colorado), Teton Pass (Wyoming), Tuckerman Ravine (New Hampshire), all with their big files in the storage. Their finished pages are newer than Wasatch's: `CODE_NEWER` and `WORDS_NEWER`.
  They draw no closure areas; every map says whom to ask, on the map and in every popup (`NOT_SHOWN`). `FIXES`, `PLACE_FIXES` and `GONE` hold what an outside review and the agencies' own pages corrected: read those pages again each autumn too. `warn` in `BACKCOUNTRY` is for a place where "No ski patrol" is not true.
  Little Headwall gets no line: it looks like the way out, and people have fallen through its snow into the water. A slope picture that arrives broken counts as missing (`whole()`).
  Trail lines on the five maps (the owner's decision, 27 Dec 2026: on, "but with clear danger warnings on the lines"): on at opening, black and yellow, with the sign "AVALANCHE TERRAIN / Not a safe route" on every line at every zoom
  (`everyLine()` in `tools/backcountry_lines.js`). The page draws the signs itself, so no font or picture has to load; if they cannot be drawn, the lines stay hidden and the page says so (`noLines()`). A tap on or beside a line or its sign begins with the danger; every other popup inside the terrain begins with it too (`here()`). Never show a line without its sign.
  A sign counts only when its whole box is in sight, 6 px clear of every button, panel and popup (`whole()` there).
  On the main map every popup of a spot is made by `popupAt()` in `js/map.js`: in winter the avalanche words come first in all of them, and they are looked up anew at each opening. Never make a spot popup another way. In those boxes "Directions" and "Add to trip" are offered only at the places in `winterRoad` (28 Dec 2026):
  a short list by hand of trailheads whose own agency page names winter use, each with its page and the day it was read (read them again each autumn). Being near a main road proves nothing. The button looks again when it is tapped. "Way back to here" stays. The words also come first in the bar while following a trip or going back to a spot (today's day counts), in saved files, links and shared messages.
  Every visible stretch counts for itself (28 Dec 2026, after an outside review): between two buttons, a popup and the edge, or two ridges. Its sign goes on it, smaller on it, beside it, or on the nearest free place with a thin black and white line that leads to it; the line itself is never cut or left out. At rest none may lack its sign; while the map moves a new stretch gets one within half a second.
  Slope colors are all or nothing: one picture in view that fails or takes over 3 seconds turns them off for the whole map, with words, until all are there (`whole_view()`): the library would fill the gap with a coarser picture whose averaged colors look gentler.
  Rescue words (`RESCUE`) begin with the danger of a second avalanche, on all five. Dates of the Bridger-Teton's winter wildlife areas are in `FIXES`: read the order again each autumn.
  The view at opening shows a line with its sign in the clear above the info card, also on a phone of 375 px (`TURN` in `tools/import_backcountry.py`): someone who sees no line thinks there is none. Check it with a picture for every new map.
  On the main map, inside `box` of `BACKCOUNTRY`, November through May by the day of the trip: "Avalanche terrain in winter: check today's forecast", once in the popup, under a planned trip and in its file, with the center's page (`winter()` in `js/map.js`).
  A new version reaches an open page (`FRESH_PAGE` and `fresh_worker()` in `tools/import_ski.py`): the worker asks the page which code it runs; old code is reloaded once, or the page says that it could not be. While `<html data-busy>` is set (saving) the reload waits. Backcountry maps only so far.
  The signs lie on a canvas of the page's own over the map (`#signs`), planned afresh when the map stops or a box, the key or a popup opens or closes, and moved with every picture. Test by the pixels of a screenshot, with pictures that never answer and with the signs switched off (that run must fail): what the code says it has placed is no proof.
  Wasatch's slope pictures, closures and words follow the same rules as the four (`SHARED`).
  Summit heights are the highest ground in USGS 3DEP and must be the same on the Snowbird, Alta and backcountry maps (`PEAKS` in `import_ski.py`).
- Lift towers on the 3D ski maps (25 Dec 2026, asked for by the owner): `tools/import_ski.py` gives each lift its real towers from the resort's OpenStreetMap file (`towers` in `data/lifts.geojson`; nodes marked
  `aerialway=pylon`), and `tools/ski_cable.js` hangs the cable from them and draws the posts. Their places are real, their heights are not mapped: a usual height is drawn. A lift with no mapped towers gets the older guess and no posts.
  After a change to `ski_cable.js`: `python3 tools/import_ski.py --towers` (refreshes every ski page and its worker's version).
- Lift stations and missing buildings on the 3D ski maps (26 Dec 2026, asked for by the owner): `tools/ski_cable.js` draws a station at both ends of every lift, except where a mapped building already stands
  (`housed` in `data/lifts.geojson`, set by `import_ski.py --towers`). Place and direction are real, the shape is a usual one for that kind of lift. `tools/ski_buildings.py <slug>` adds buildings OpenStreetMap lacks from
  USA Structures (CC BY 4.0, keep the credit on the page): run it with `--look` first and check every new outline on the photo. `NEAR` and `TOWN` there leave out a big town's houses far from the runs. The checks for every ski mountain are in the skill `ski-map`.
  - Every lift end (carpets aside) stands in a drawn station or in a mapped building of 3.2 m and 56 square metres or more (`LOW` and `station()` in `tools/import_ski.py`; 27 Dec 2026, asked for by the owner): `python3 tools/check_lift_ends.py [slug]`
    after every import must end with 0 FAIL. `--look` shows each end that uses a mapped building on the photo: an outline with no such building there goes in `GONE` in `tools/ski_buildings.py`, a wrong height (with its measured one) in `TALL`; then run that tool, `import_ski.py --towers` and upload.
- Arrows on the 3D ski maps (26 Dec 2026, the owner's find: one pointed uphill at Chipmunk Hill): `ARROW_LINES` in `tools/import_ski.py` gives each its own short line that never touches the edge of a map tile. MapLibre 4.7.1 takes
  the ground's height as 0 on an edge and past it, and turned the arrow straight up. Never go back to `symbol-placement: line` for arrows in 3D. The main map's arrows lie on the ground and do not have the fault.
- A tap on a ski run (26 Dec 2026, asked for by the owner): a bubble with how steep it is and its slope, on the 3D ski maps (`BUBBLE` and `FACTS` in `tools/import_ski.py`); "More about this run" opens the run's own page. On the main map
  the popup has a "Steepness" line (`avg` and `steep` in `ski_runs`, written by `slopes()` on every import and by `--towers`). Never let the page take the place of the bubble again.
- "Watch the weather" on the 3D ski maps (`tools/ski_weather.js` and `.css`, 27 Dec 2026, asked for by the owner): the forecast of a day falling on the mountain. Edit it there, then
  `python3 tools/import_ski.py --weather` (copies it to `ski/app/`, puts the button on every US page, renews the workers). Nothing is asked before the tap. National Weather Service grid at the highest and lowest lift end.
  - Hours that are over show only what the snow station measured. A missing amount is "not known" or "no amount", never zero or "dry". Several-hour amounts are spread evenly and said so.
  - Never say that a lift runs: the chairs, lights, clouds and white ground are decoration, and "About this" says it. The map stands still; everything that moves is on one flat canvas, 30 pictures a second.
  - `AVALANCHE` in the import tool names the avalanche center for a resort; elsewhere the link goes to avalanche.org. A new resort: add it there when its center is known.
- Weather radar (`js/radar.js`, 25 Dec 2026, asked for by the owner): layer `radar`, off until switched on, also under Tools. National Weather Service pictures (`radar_base_reflectivity_time`), the last
  hour to play, each picture locked to one moment by its number. The time stays on screen; a failure must never look like dry weather. While it is on, the map zooms out to the whole Northwest.
- Cell coverage (`tools/build_cell.py` -> `layers/<id>/cell.json`, 25 Dec 2026, asked for by the owner): layer `cell`, off until switched on, with a carrier picker. From the FCC National Broadband Map: 4G LTE hexagon files
  for each carrier and state, no account, but the site refuses scripts, so they are downloaded in a browser into `private/fcc/`. New every six months. It is what carriers report: always say so. Esri's copy of it is under Esri's license: do not use it.
  A new area: get its state's three files, add the state to `STATES`, run the tool. Run it again after `build_layers.py` only if an area's `cell.json` is gone.
- The visitor's own icon (`js/me.js`, 25 Dec 2026, the owner's idea): the location dot as a jeep, UTV, ATV, dirt bike, bicycle, walker or snowmobile; picking a machine in "What are you driving?" sets it too. Only the icon's name is kept, on the device.
- Tablets (25 Dec 2026, asked for by the owner): touch screens 700 px and wider get menus docked at the right edge and bigger buttons (last rules in `css/site.css`). Test 820x1180 and 1180x820 as well as 375 px.
- Card over a ski area (`js/ski.js`, 25 Dec 2026, asked for by the owner): shows when the middle of the map is inside a resort's box, with "3D ski map", the PDF when the
  resort has a free one, and Ski / Trails & roads / Both. Ski is chosen November to April, otherwise trails and roads. It only filters lines wholly inside the resort (`within`); main roads always stay.
  Lifts are plain red lines of one width with "Lift:" names and, along the line, a chair with as many riders on it as it carries (never run-style arrows, the owner's ask; the 3D ski map gets the same from `tools/import_ski.py`, where `tools/ski_cable.js` hangs them in the air as straight cables); runs have downhill arrows (checked against elevations; none under 20 ft of drop). The choice is not stored.
- Compass (`js/compass.js`, 25 Dec 2026): one button. In 3D a tap turns north up and a double tap looks straight down (again: tilts back),
  as the owner asked. On the flat map, touch devices only, a tap shows the way the device faces (iPhones ask permission first). North is always up on the flat map: it never turns with the phone. An arrow on the location dot shows the way the visitor faces. Readings are
  corrected from magnetic to true north on the device, from a curve fitted to NOAA's World Magnetic Model 2025 (24 to 50 N, 125.5 to 66 W, within 0.1 degree, 26 Dec 2026); 
  fit it again if the site grows past that box or when the 2030 model is out.
- Saving an area for offline (`js/offline.js`, `sw.js`, 25 Dec 2026): Tools, "Save this area for offline", 3, 6 or 12 miles square, on the device only.
  Saved: USGS topo and imagery to zoom 16, 3D heights, wider views out to 50 miles (`REACH`, so the standing view has its far hills), the areas' layer files and the site's own files. Not saved: OSIP (its service states no
  license and has tile export off; the state's terms were not found: ask the Oregon GEO office before changing this) and NAIP Plus (its server refuses bursts). Limits: 6,500 pictures an area, 5 areas,
  4 requests at a time, 25 a second. The worker is registered only when someone saves and goes when the last area is deleted. Site files come
  from the network first; the saved copy is the fallback, renewed at each visit with signal. The copy takes the files named in the HTML
  (`script`, `link`, `img`): a file that only a script loads must be added to `copySite()`. NEVER delete `sw.js` from the site (browsers would keep
  the old worker): to switch it off everywhere set `KILL` in it and publish. A new map picture server must be added to `kindOf()` in `sw.js`.
  - The size on the card (26 Dec 2026): `tools/build_sizes.py` -> `layers/sizes.json`, the unpacked bytes of every layer file and of the site's own files, asked for only when the card opens.
    `make_area.py`, `build_names.py` and `build_cell.py` write it at their end; after any other change to `layers/` (a merge too) run it by hand: `check_area.py` fails while it is out of date.
    Layer files and the site copy already on the device count as nothing extra; pictures always count (each area keeps its own). Pictures are averages by kind and zoom (`KB`), within 4 percent on
    four saves. Without the list the card gives a guess on the high side and says so. Never use Content-Length: it is the packed size.
  - The box starts on the trail or place last tapped or found while that spot is on the screen (`B.tapped`, `aim()`), round the whole trail if 12 miles hold it; otherwise in the middle of the map as it is, never where the box was before.
- "Stand here and look around" (`js/stand.js`, 25 Dec 2026, asked for by the owner): a button in the popup, and a switch at the top right with 3D and the compass
  (the owner wants all the view choices together; the switch is the only way back besides Escape and 3D off). The camera stands on the spot and
  only turns, so the hills can be matched with the real ones. Heights at 1x while standing (1.5 again after). Eye height `EYE` is 5 m (16 ft):
  1.7 m draws without holes too, but the heights are 10 m apart and a bump in them then blocks the view; say the height on screen if it changes.
  MapLibre 4.7.1 stops at 85 degrees of tilt, so looking level or up slides the picture (padding), and the near and far limits and the ground
  under a tap are worked out in our file. It leans on MapLibre's inner names: test it again before changing the version.
  Compass on: the view turns with the phone, and a drag to the side is kept as a correction. Up and down is always by hand.
  To spare the servers, the OSIP, NAIP, Ada County and steepness pictures, hill shading, names and property lines are off while standing (USGS photo instead).
  `drawBase()` in `js/map.js` keeps the photos off while `B.stand.on()`, whatever is tapped or answers meanwhile, and `B.applyBase()` brings them back on leaving: a new photo source drawn on request goes in its list.
  Zoom (up to 8 times) never takes MapLibre past the map's own `maxZoom`: it would cut the number and the camera would slide off the spot.
  Near ground (2 km) more than about 20 degrees up straight ahead: the view opens the most open way with summits in it (`findView()`, from zoom 9 heights), the skyline a little above the middle.
  Never when the map was turned first, the spot is moved while standing, or the compass is on. Everywhere else it opens as before.
  About 65 pictures (1.5 MB) to start and 550 to 650 (about 13 MB with the photo) for a full turn. Summits come from `places.json`, up to 35 miles, only when no ground hides them; no heights are printed.
  Zoom while standing (27 Dec 2026, asked for by the owner): wheel, pinch, the + and - buttons and the + and - keys, up to 8 times (`NEARER`), by a longer lens: the eye never moves. Topo / Satellite works there too.
  MapLibre finds no ground in such a narrow view by itself: `limits()` picks the pieces with a view that reaches lower, and `finer()` swaps the far ones for sharper ones, only inside the view. Test it on a computer AND a phone.
- Dial and small map while standing (`js/around.js`, 25 Dec 2026, asked for by the owner): a dial at the top right (up is the way you look, true north) and a round map in the
  standing card that turns with the view, with the real width of the view as a wedge. `js/stand.js` calls `B.around(view)` at every change and `B.around(null)` at the end; `B.stand.turn(degrees, done)` turns
  the view (a tap on the small map uses it, not while the phone turns the view); a finger spins the round map and the view with it, also while the phone turns the view (kept as a correction), two fingers zoom and turn (the owner, 27 Dec 2026). It is a plain canvas turned by CSS, not a second MapLibre: no second graphics context to lose. Made when standing starts, removed when it ends.
  On a phone held upright (`stand-big`, 27 Dec 2026, the owner's ask) the hills end where the card starts and the round map fills the lower half; the first look is set in `arrive()` in `js/stand.js`, level ground two thirds of the way down that view (the middle was too high for the owner).
  USGS topo only, at most nine pictures a zoom, zoom 8 to 16, same addresses as the map, so it works in a saved area. Own roads and trails from zoom 11.5, in the legend's colors and only where their
  switches are on; left out while "What are you driving?" or the ski card thins the lines. Keep "USGS topo" on it: with the satellite base, the credits do not name the topo map. Its zoom and whether it is folded are not stored.
  Summit names (`names()`): the three nearest first, then the ones ahead. A name keeps its side of its mark as the view turns (`way`, kept on the summit), and stays off the dot, the + and - and the marks of nearer summits; lesser marks give way.
- Five tools, added 25 Dec 2026 (the owner picked them): under Tools, and as buttons in every popup (`B.actions` in `js/map.js`: a script adds one with `B.actions.push`).
  They run off the layer files every area has, so a new area gets them by itself. One bar at the bottom at a time (`B.only(id)`, `B.bars`); the way back, the track and the chosen ride sit in
  `#top-bars` so the map's own buttons stay free.
  - On a day a note's own dates close a trail, the vehicle rows of the popup and the saved file say "closed today, listed <dates>", never "listed" (`B.closedWords` in `js/ride.js`). Width limits in notes: a UTV over 50 inches is hidden and never routed at 50 inches or less, dashed and routed with a warning above that. `tools/check_vehicles.js` holds ride view, planner and rows together.
  - `js/ride.js`, "What are you driving?" (the owner's ask, 25 Dec 2026; also a button in Layers): Jeep, UTV over 50 in, ATV, dirt bike, bicycle. Listed open turns green, listed closed is hidden, no record keeps its own color and says so. Bicycle only hides wilderness trails (no agency record on bicycles). It stays on while other tools are used. Layers shared with the ski card are thinned only through `B.limit(who, layer, condition)`. MVUM dates by vehicle and day; UTVs (the owner's rule): a 50 inch route type (`WIDTH50` in `js/map.js`) is closed to a UTV over 50 in, any other route follows the ATV dates; a BLM "ATV trail" shows as not listed for UTVs, because BLM has its own UTV class. The popup and the filter must agree, and share the machine icons (`data-icon`); BLM trails by `use`; a BLM limit it cannot read is left out, a BLM motor trail with
    no `use` is dashed. Green is "listed open", never "legal": keep the warnings. A new date or note format in the data must be handled there.
  - `js/trip.js`: way back (straight line, own GPS watch, kept in `localStorage` as `wayback` and `truck`), share (the visitor's own share sheet or text message, spot after the `#`), climb (whole road or trail
    joined by name, a measured line, the track, a GPX file; heights averaged over about 300 ft, checked against ski runs with known drops: 2 to 5 percent low).
  - `js/sun.js`: sun position (matches the astral library within 0.01 degree on four dates), sun times at the pin (hills to 30 km), shade map (hills to 20 km). No trees.
  - `js/heights.js` reads the 3D view's height tiles on the device, only when climb or sun is opened. Works offline inside a saved area.
- Files for other apps and GPS units (`js/files.js`, 26 Dec 2026, the owner's idea): "Save this road / trail" in every road or trail popup (`B.actions`), and GPX or KML for a trip, the track and the markers. One question
  (`B.saveAs(doc)`), one writer for each format, all on the device; iPhones and iPads get the share sheet, the rest a download. Checked against the GPX 1.1 and KML 2.2 schemas: run that check again after a change to a writer.
  - The whole road or trail of that name, joined only where pieces share a point (`B.line` in `js/trip.js`, also used by climb); a gap stays a gap. The name may go on after up to a mile, another number only where it touches.
    `B.edge()` in `js/map.js` tells when it runs into an area that is not loaded, and the visitor and the file are told.
  - Each piece with another record is its own track, with its dates, limits, source and "not the legal authority" in the description. Closed on the day, or not for the machine picked, goes in the NAME: many units show nothing else.
    Closed roads, MVUM routes that list no vehicle, and unnamed roads on private ground are refused. The words follow `describe()` in `js/map.js` and the filter in `js/ride.js` (`B.closedNote`): change them together.
  - Who drew a line and when it was copied (26 Dec 2026): `build_layers.py` keeps `src`, a short code, on every line of `roads_added` and `trails` (`SRC_CODE` there, the words in `WHO` in `js/map.js`: keep in step; an unknown
    source stops the build). The fetch tools write the day to `data/<area>/fetched.json` (`areas.fetched()`), and `areas.json` carries it as `got` and `osm`. The popup says "Line from", saved files say "Source"; the ODbL credit goes only on lines that need it.
    Only Granite is built this way so far: an area without `src` or a day gets the older words ("this map does not keep which of them drew this line", `COPIED`). It adds about 2 percent to a file, 0.1 to 0.4 percent as sent.
    A line's vehicles and limits can come from another source than the line (BLM's limit on a USGS line): the file names both. A name put on an agency's line from OpenStreetMap must be marked `nameby: "O"`, or the credit is missing.
- Trail packs (`tools/build_pack.py`, 26 Dec 2026): one GPX and one KML of the motor routes BLM and the Forest Service list as open around a place (`PACKS`; Moab is the first), under 4 MB and 1,000 tracks, limits and dates in each name.
  Written to `~/.cache/trailcheat/packs`, never into the site: publishing or linking one is the owner's decision. It stops when the state's module does not lay BLM's travel plans over BLM's national list (`decided()`), because that list still shows closed routes as open.
  - Tracks only, never routes (Garmin cuts a route to 200 points), 10,000 points a track at most (`MOST`), no tags outside the schema (CalTopo may refuse them), a note over 4 MB (onX). Do not promise Polaris Ride Command: its makers do not say it takes other files.
  - Shown files (`js/tools.js`): GPX or KML up to 20 MB, lines and points only. Links and pictures in a KML are never opened; a file with a DOCTYPE and a KMZ are refused.
- Airports (`js/airports.js`, `tools/fetch_airports.py` -> `layers/airports/index.json` and one file an airport, 27 Dec 2026, asked for by the owner): layer `airports`, on by default. Every airport with
  airline service inside the covered areas: a badge, a line in Search, `map#go=<code>`, and close in the terminal, gates, security, baggage claim, restrooms, food, parking, rental cars and curbs, from OpenStreetMap (ODbL).
  - `tools/airports.json` is the list, written by hand: the airport's own page and how many gates it says it has, with where that was read. The airports' terminal maps are their own work: link to them, never copy or trace one.
  - Gates are drawn only where at least 80 percent of the airport's own number are mapped; the popup gives both numbers and names what is not mapped. Keep "Gates change: check your airline or the signs".
  - All floors are drawn on top of each other, so a level on record is said in the label and the popup; none on record is said too.
  - A new area: add its airports to `airports.json`, run the tool (OpenStreetMap is asked once for twelve airports; `--cached` uses the kept answers), then `build_sizes.py`. Look at the gate numbers again now and then.
- Plan a trip (`js/plan.js`, `js/plan-worker.js`, `tools/build_routes.py` -> `layers/<id>/routes.json`, 25 Dec 2026, the owner's ask): start, end and points between, one route along
  real roads and trails, saved trips, GPX, a link (`#trip=`, after the `#`; it carries the day when that is later than today), and following it with distances. Tools, "Plan a trip"; "Add to trip" in every popup.
  - No route before the visitor has said how they travel (`cur.choose`, saved with the trip): never fall back to a car.
  - Built for all 32 areas on 25 Dec 2026: 0.04 to 1.1 MB an area, `boise` 1.5 MB (0.8 MB sent).
  - The roads are OpenStreetMap's, because they share points at junctions (the agencies' lines do not). The file is a derived database under the ODbL: keep the license line in it and in the credits.
    Forest Service (MVUM, level 1 closed) and BLM records are matched onto it by position, heading and road number; a match under 80 percent, or with another number, only warns. Run it LAST for an area (it reads
    that area's `mvum_*`, `trails`, `roads_added`, `land` and `wilderness`), then `--list` puts `routes` back in `areas.json` (`build_layers.py` also finds it by itself).
  - `OSM_CACHE` keeps the Overpass answers; delete an area's file there to fetch it again. Areas join at shared points one step past the border. `WIDER` (in the tool and in `js/plan.js`: keep them the same)
    carries Granite's and Eagle Cap's roads over the gaps to the next area. A new area not on the grid may need the same.
  - A road piece carries the land of most of it. Stretches of 30 m or more on other land (First Nation or tribal, restricted, not on record as public) are in `spans` of `routes.json` and are said with
    their own length. A file from before 28 Dec 2026 has none: `AREA=<id> python3 tools/build_routes.py --land` adds them, with nothing fetched. Test: `node tools/test_lands.js`.
  - Never say a route is open or legal. No record, private-looking ground, highways for off-highway vehicles, gates and fords are said; a road marked private, closed or not for the vehicle is left out.
    No route: say so and offer a straight line, never invent a road. The warning words under the route, in the GPX and while following must stay.
  - Closures told in words (28 Dec 2026): a place in `layers/permits.json` with a "Closed" rule carries `shut`: what the planner leaves out and on which days, written by hand from the rule's own words, or one
    sentence why nothing. The fields are explained in `tools/shut_rules.py`. The planner leaves a road out only by its exact name or number, along the place's `way` or in its boxes; an outline alone only warns (`unsure`), so an open side road
    is never closed. Where a closure begins on a road, the network is cut there (`cut()` in `js/plan-worker.js`). A closure without an end stays until somebody has read that the road is open: age opens nothing. `usual` only from the
    agency's own words: from then on the road is used last, "usually open by now, check first". `tools/check_first.py` says when to read each of them again. A trip that begins, ends or passes there says what is closed, when we read it, and links the page; Follow is off
    when a point lies in a closure, and a followed trip is held against the closures of the day. After any change: `node tools/check_shut.js` (`--store <folder>` for squares kept in storage).
  - Safety rules of the planner (28 Dec 2026, after an outside review): a day that has passed or does not exist is never judged by (`picked()`, `oldDay()`): today counts, and the trip asks for a new date.
    A dated "no" on a broader OpenStreetMap word (`access:conditional`) beats a plain "yes" on a narrower one, unless that has dates of its own. A closure to February 28 holds on the 29th.
    In a dated rule a restricting word ("no", "private" ...) whose days cannot be read refuses, and a "yes" with such days opens nothing (`dated()`); hours, weekdays, widths and "snow" are only said.
    A straight line through ground or a place closed to everyone locks "Follow"; one across a road closed to motors is said. "Follow" and "Save to file" wait for the list of rules.
    A followed trip keeps the planner's warnings (`trip-notes`) and is judged again each day and half hour, also by the seasons in the roads' own records (`seasons()` in the worker).
    Without signal the planner goes by the saved list (`X-No-Signal`, with its day in `X-BCM-Saved`) and says "Closures as saved on <day>, no signal now: newer ones may exist."
    What the map or the planner leaves out for a limit is never called "listed" in a popup or a file (`B.closedWords`). Tests: `node tools/check_shut.js`, `node tools/test_newyear.cjs`.
  - Driving time is a range for cars only: OSRM's published speeds by class, surface and grade, and one and a half times that. No time for other machines or on foot: nothing to base it on.
    Posted limits (`kmh` on main roads, 27 Dec 2026) come with the next build of an area's `routes.json`; an older file keeps the typical speeds.
  - A state trail with closed days (`tools/seasons.py`, a note on the trail) is record `N`: on a closed day a path that is the trail is left out for motors, a road or track it follows is said and used last. A sure Forest Service or
    BLM record of the same road goes before it. For a Forest Service route `tools/shared_seasons.py` therefore writes the state's days on the route itself (`state_trail`, `state_off`, cut where the state's trail
    joins and leaves it): days the two disagree on are "not certain" in the popup, dashed in the ride view, and used last and said by the planner (`state()` in `js/vehicles.js`). Not done for BLM records: none shares such a trail (27 Dec 2026). Build `routes.json` after `build_layers.py`, or the season is missing.
  - The list of the agency that runs a trail beats OpenStreetMap's plain "no" (`OFFICIAL` in `tools/build_routes.py`, record `A`, 27 Dec 2026): Hatfield-McCoy so far, only for the vehicles the list names, always with
    "permit needed, daylight only" (`LISTS` in `js/plan.js`). Dates, gates, private ground and a word for that one machine still win. `OWNERS` there holds a private road's own rules (Mount Washington Auto Road).
  - The worker is loaded by a script, so it is named in `copySite()`; `routes.json` is saved with an area's other layers. `B.pick` hands a Search result to the trip, `B.busy` keeps taps for adding points.
  - Walkers go up a climb ("Mount Whitney Mountaineer's Route", or `sac_scale` 5 and 6) only where nothing else gets there, and are told (`climbing()` in `js/plan-worker.js`). Crossings are kept since 27 Dec 2026: without them a trail ends a few
    steps short of the road (Angels Landing, 4.4 miles instead of about 2.4). A square gets that and `sac` when its roads are fetched again (`OSM_CACHE`).
- Radar and Cell buttons on the map, "Only" and "Show all" beside the kinds in Layers (`js/layer-controls.js`, Codex, 26 Dec 2026): they only call `BCM.layers` (`js/layers.js`). What is switched off must never look like
  "nothing here": the count of hidden kinds stays on the map, in the front page's window and on the standing card, and a tap says when a closed road, a motor route or a trail there is switched off (`hiddenHere()` in `js/map.js`).
- Motor route colors by MVUM code: roads 1, 2 all vehicles; 3, 4 highway-legal; 11, 12 special. Trails 5, 6 all vehicles; 7, 8, 16, 17 50 inches or less; 9, 10 motorcycles; 11, 12 special. The same in `js/map.js`, `js/layers.js`, `js/around.js` and `tools/make_sheet.py`.
- Steep ground (25 Dec 2026, off until switched on): pictures from the USGS elevation server, like the base maps. Not on the sheets:
  it would hide the photo.
- Wilderness is shaded, not only outlined. Rivers, creeks and lakes have their own switch
  (`tools/fetch_creeks.py`, `tools/fetch_lakes.py`, both USGS hydrography).
- One popup for a tap, a right-click or a press and hold: what is there, the land it is on, GPS
  coordinates with Copy, "Drop a marker here", and the maps to download. Never one without the others.
- A tap names the land: private property, wilderness, national forest, BLM or state land
  (`tools/fetch_land.py` -> `data/land.geojson`, not drawn). Never "public lot".
- Right-click, or press and hold on a phone, gives the spot's coordinates with a Copy button and the
  maps to download that cover it (the `SHEETS` list in `js/map.js`: keep it in step with `downloads.html`).
- Search works on the visitor's device: `layers/towns.json` (every town, read first), `layers/names.json` (landmarks of every area; `tools/build_names.py` writes both, always together) and `layers/<id>/places.json` (every name drawn on the map plus USGS
  place names, `tools/fetch_places.py`) of the 9 areas nearest the middle of the map; "Look farther out" loads 12 more. Pasted GPS coordinates work too. Nothing typed is sent anywhere, and it never picks which file is asked for:
  the lists load after the first letters, always the same ones in the same order (a town's whole name only delays the big ones by 3 seconds). Lists that arrive late never move the rows on the screen.
  - Found by walking ten places as a first visitor (27 Dec 2026): every park is in `famous.json`, or "Palo Duro Canyon" offers no park until the long lists are in; one park over several squares is one row (`matches()`), and a national park
    comes before villages of its name. "sedona hikes" and "moab jeep trails" fall back to the place (`placeIn`). Big places that have only a point open wide (`closeUp`: add a new kind there). The card at the search pin has a button to the
    full popup, because the pin covers the very line people would tap; it waits until the line is drawn and opens on it (`onLine`).
  - Ten more, half riding places (the same day): "<name> National Park" goes before the town of that name. Never put every town of exactly the typed name first: hamlets then hide the Rubicon Trail and Moab's Hidden Valley. Only public parks go into `famous.json` (`public_park` in `tools/build_names.py`: Ontario's land records call ski
    centers and land trusts' reserves parks too). A place people type that the lists miss goes into `data/riding_places.json` (a fourth value is its kind).
  - What comes first (28 Dec 2026, 60 searches people really type, all in `tools/test_search.js`: run it after any change to `js/map.js` Search or to the lists): riding places and national parks by the start of their name ("Sand Hollow", "Black Canyon": `OWN`, `REST`),
    unless a town of exactly that name lies beside it (Hollister, Carlsbad); "the" and "trail" count on neither side; the place beside the visitor stays before the famous one. Ski areas go after the town or mountain of their name, unless the words say ski (`skiPlace()`).
    `OTHER` holds short and older names (JMT, BWCA, Clingmans Dome). Nothing found: a place in the words ("hikes near moab", `placeIn()`), a name at a place ("zion angels landing", `namedAt()`: the place stays in the list too, and closed ground comes before its neighbors), and last a near spelling (`meant()`), only after every list was asked; the note then says what is shown. These other readings wait until the visitor stops typing and try only a few ways to part the words: no text may hold the page for 50 ms with all 290,000 names loaded (`tools/test_search.js` measures it).
    Famous summits, lakes and trails that must win over namesakes are rows in `data/riding_places.json`, with their kind and the point from our own lists.
  - One name however it is written: the rules stand once, in `bare()` in `js/map.js` (plain JSON between two marks); `tools/check_permits.py` reads them there. After a change: `tools/test_same_name.py`.
  - A place with one name and several kinds gets its label from `label_order()` in `tools/build_names.py`: rides and trails first, a wildfire last (Seneca Rocks is the cliff, Kakabeka Falls the falls).
  - Two squares must never have one box: phones then load the ground twice. The id that goes stands in `"was"` of the row that stays (`areas.py` and `layers/areas.json`; `cimadome`, now `jean`), so old `#go=` links open it;
    its folder stays in the storage for open pages and saved areas. `tools/test_names.py` stops both faults. Keep the id that went live first: every saved area then has its files.
- "Check before you go" on the state and place pages (`tools/check_first.py`, 26 Dec 2026): permits, roads, fire rules and closures, with the agencies' own pages. A closure goes in only when the agency's own page said it on the
  day in `READ`, with its dates; words must stay true when they are old. Pages that refuse scripts (all of `www.fs.usda.gov`) are not used, and the page says whose orders were not read. Run the tool now and then: it names the lines
  whose day has come, `--links` opens every link. Then `build_state_pages.py`.
- Idaho Parks and Recreation's trail list (`tools/idaho_parks.py`, 26 Dec 2026): `--fetch` takes the whole list (counts checked, terms compared with the ones read: it stops when they change), writes `js/idaho-closures.json` and
  the date of the copy on the pages. Then, for each Idaho area: `AREA=<id> tools/idaho_parks.py` (writes `data/<id>/idaho_parks.geojson` and `sites_idaho.geojson`), `build_layers.py`, `check_area.py`, `build_routes.py` last.
  - `idaho_parks.Join` matches by position, heading and (for MVUM) number, never by name alone. MVUM and BLM stay first: the list can only add a limit, or a class where we had none, and then `by` keeps it dashed, never green.
    Two sources disagree: the stricter is shown and `differ` says so in the popup. A trail BLM has not decided on stays undecided. New lines are drawn only where nothing of ours lies beside them.
  - All 77 Idaho areas were rebuilt with it and come from the storage since 27 Dec 2026. The copies of `layers/<id>/` in git are OLDER: never read them for names, sizes, page numbers or a sheet. `storage.home(area)` gives
    the folder as the site serves it (`workshop/storage-files/...`), or nothing when it is not here. `data/<id>/idaho_parks.geojson` and `sites_idaho.geojson` stay out of git (72 MB): make them again with the tool above.
  - The words in `note` ("State record: ...") are read by `closedNote()` in `js/ride.js` AND `js/plan-worker.js`: change both, and `readable()` in `tools/check_area.py`.
  - Closures (`js/closures.js`, layer `closures`, on by default): drawn from the dated copy; a tap in Idaho or a planned trip there reads today's whole list (never the place), at most every 30 minutes. A list that could not be read says "not known", never "none".
- Forest Service closure orders (`js/forest-orders.js`, `tools/forest_orders.py` -> `js/forest-orders.json`, 26 Dec 2026): the Intermountain Region (R4). The Southwestern (R3) is ready but OFF: its terms say the data may not settle which restrictions are in place, and the owner decides. `SHOW` in the tool is the one setting (its comment lists what to run after); same layer `closures`,
  same rules as the Idaho list. Elsewhere on a national forest the popup says "not known here": never drop that. Run the tool now and then: it stops when the terms change and marks orders nobody sorted yet with NEW.
  - The service's own order types cannot be trusted ("Safety Closure" holds a nudity rule for a whole forest), so `RULES` sorts by hand into closed, no motor vehicles, no snow machines, or left out (camping, fire, food, dogs, boats, weight).
    `kind()` in the tool and `kindOf()` in the script are the same rule: change both. An order in no rule goes by its type, and in doubt it is shown.
  - Only what is drawn is asked for on a tap (`skip` in the copy; the names under those numbers are read too, and a new one is asked for in full), always for the whole region, never for the place. An order Idaho Parks lists too (same number) is said once.
  - The copy (0.75 MB) loads only when an order can be on the screen (zoom 7 and closer), or for a tap or a trip in a listed forest: `cells`, small squares the tool writes into the script. Between its markers the tool also writes the regions and the sentences
    that name them (`js/map.js`, `map.html`, `index.html`): never edit those by hand. It is saved with every offline area; without signal the popup says "not known since <date>". A reading is shown with its day and clock time, only after an answer has come; never "just now".
  - A closure wins over a record (27 Dec 2026, after an outside review): in "What are you driving?" the pieces of green or dashed lines under a closure on our copies are covered in red (`ride-shut` in `js/ride.js`,
    from `closing(day)` in both files), also with the closures layer off, and the closures are always drawn above the ride lines. Lists that did not load are said there. Order 04-12-328 (abandoned mines, drawn over
    the whole Payette forest) closes no road and is left out of the red. Orders "except on designated routes" do count: we do not know which routes those are.
  - Days go by the forest's own time zone (`zones()`, `kit.holds()`), never the visitor's clock; the last day counts whole; dates that do not fit mean closed. Idaho Parks' list: begins by Mountain, ends by Pacific time.
  - Trips: "Follow" and "Save to file" wait for the lists, at most 15 seconds, then "not known"; the bar while following shows closures too, also when the answer comes late (`check()` in `js/plan.js`).
  - `B.loaded('land', spot)` false = the land file is not here: say "not known", never leave the line out.
  - Planner and records on main roads (`judge()` in `js/plan-worker.js`): a closed or out-of-season record about that very road (`sameRoad()`: name or number) leaves it out; one about another road beside it only warns, or a
    picnic loop would close US 160. A record "O" (`off` in `roads_added`: not on BLM's list where only listed routes may be used) warns and is used last. A state's record alone is never "listed".
  - Test: `private/test-tools/site/closures.js <url>/` (hosts blocked, 503, hanging, answering and then gone, no copy at all), which also runs `closures-safe.js` and `closed-roads.js` (all of the above).
  - A planned trip asks every list for today AND the trip's day (`along(line, day)`), says the day in its words, and keeps the answer per line and day. One that starts only after the day is told apart. Test: `private/test-tools/site/trip-day.js <url>/`.
  - Idaho Parks' own words that shut out a vehicle beat a line its agency lists: `barred()` in `js/vehicles.js` and `bars()` in `tools/build_routes.py` read them alike (change both, run `tools/mvum_classes.py --write`, which brings them into the finished routes files as the last field of a record, and `node tools/check_bars.js`): dashed, never green, and the popup, the planner and the saved file say so. The same where Idaho Parks adds a season or limit of its own to a route BLM lists ("State record: ..." in its note): not certain for every vehicle on every day it is not shut.
  - The offline copy takes a closure list only when a saved area lies in its region; the renewal at each visit keeps the saved list on a metered or slow connection, where the browser says so.
  - What a state page says of closures, hunting layers, property lines and "not on the map yet" comes from the files (`closures()`, `hunt_words()`, `away()`, `honest()` in `tools/build_state_pages.py`):
    never write such a sentence by hand; the build stops at one. "Closures are not shown" stands only where neither `CLOSURES` nor `layers/permits.json` has any. Two squares with one box count once. Test: `tools/test_state_pages.py`.
- Riding hours and closed ground without an outline (`js/place-alerts.js`, 27 Dec 2026): `alert` and `marks` in `layers/permits.json`. First the Oregon Dunes: the Forest Service's Northwest region (R6) publishes a layer of its emergency (mostly fire) closures
  (`R06_FireClosureOrders_PublicView`, built in and switched off: next point), but nothing from the Siuslaw in 2026, so these orders exist only on the forest's pages, which refuse scripts. A court ordered no riding from sunset to sunrise in all three riding areas (December 22, 2026; interim, until a wildlife review due June 30, 2029; not on the forest's own pages on December 27: look again December 29) and more closed ground by February 20 and March 22, 2027: read again then.
  Hours are not a closure: words on the map, the riding card, the popup, files and trips, never red, and never an outline of our own. `from` says whose words they are when we could not read the page. Test: `private/test-tools/site/dunes-hours.js <url>/`.
- Pacific Northwest closure orders (R6: Oregon, Washington; 27 Dec 2026): ready in `tools/forest_orders.py` (`north()`) and `js/forest-orders.js` (`north()`, change both), OFF (`SHOW`). Its terms hold the same sentence as the Southwestern
  Region's (not to be used to settle which restrictions are in place), so it waits for the owner's same answer. The list lags: 7 of its 20 current active orders were lifted or replaced on the forests' own pages. `GONE` and `NEWER` hold those, by hand: read the
  forests' alerts pages again (in a browser, they refuse scripts) before each new copy. To turn it on: `SHOW`, the organisation `services1.arcgis.com/gGHDlz6USftL5Pau/` in `vercel.json`, run `forest_orders.py`, `build_state_pages.py`, `build_sources.py`,
  `build_sizes.py`, then `orders-r6.js` of the site tests. Its points (single closed campgrounds) are not drawn.
- A closed season that no trail record holds, read on the agency's own page: `tools/seasons.py` (`TRAILS`), and `build_layers.py` puts it on the trails as a note (Silver Lake in Michigan, 27 trails in Minnesota, Flambeau in Wisconsin). The real dates move with the thaw.
- Riding seasons and standing orders in words (`layers/permits.json`, 27 Dec 2026): Sand Lake, North and South Millican, McCubbins Gulch, Prospect, Little Rattlesnake, Indian Creek, Interface, Mendocino. `along`: closed from sunset to sunrise, said along the motor trails
  (the dunes only). `trails`: said on the place's trails, not on roads and streets between them. A rule that depends on the weather carries the day it was read.
- Colorado passes closed for the winter (`tools/county_closures.py` -> `js/county-closures.js`, 27 Dec 2026): typed in by hand from San Miguel County's page, because the MVUM says "all year" there. San Juan County's site refuses
  scripts: its passes are drawn, but said to be "not confirmed" until a person has read https://sanjuancounty.colorado.gov/road (then `"seen": True`). They stay closed until somebody reads that they are open: `check_first.py` reminds on 15 May 2027.
  - A typed or pasted position (`js/coords.js`, 28 Dec 2026) never lands somewhere else in silence: every way to read it is tried, only one inside the map counts, else Search says it was not understood
    and goes nowhere. A guess ("west", "longitude first", "Ost, east") stands in the row. A new form goes into `tools/test_coords.js` first. "46N10" and "140/141" are road numbers.
  - National parks, monuments and shores come before a village of their name; a state or provincial park stands right behind the towns of its name. The lists hold no populations.
- Live data (the owner asked for snow and weather on 25 Dec 2026 and for active fires on 26 Dec 2026; closures since 26 Dec 2026, see above; still no live road feeds). It loads only when used, shows its source and time, and a failure never looks like "no snow" or "no warning".
  - `js/weather.js`: "Weather and snow" in every popup and under Tools. National Weather Service forecast and active warnings (`api.weather.gov`), snow depth at the spot (NOAA NOHRSC `identify`, metres). The spot goes out rounded to 3 decimals.
  - Layer `snowdepth` ("Snow depth today", off; on in the Snow set): NOAA's daily analysis, 1 km squares, colors as in its own legend (inches).
  - Layer `fires` ("Active fires", `js/fires.js`, 26 Dec 2026; off, and in no layer set): the NIFC's current wildfires, badges (`WFIGS_Incident_Locations_Current`) and mapped edges (`WFIGS_Interagency_Perimeters_Current`).
    Always the whole country in one question, never the view: keep it so. Both lists are checked against the server's own count; errors come with "200 OK". Failed, cut short, empty or old: said in the panel, on the map (`#fires-chip`) and in every popup.
    Never "no fires", only "No fires in this source for this view". Use the point's geometry, not `InitialLatitude`: that one can be hundreds of miles off. Prescribed burns and fires declared out are left out; fully contained ones stay and say so.
    Terms (read 26 Dec 2026): no warranty, not a legal document, no limit on use stated. Not saved for offline, not in the standing view, not on the sheets.
  - `js/snow.js`: hourly depth and temperature at the USDA SNOTEL station at a ski area (`snotel` and `zone` in `SKI`, and `SNOTEL` in `tools/import_ski.py`). Shown on the ski card and the 3D ski page. Bogus Basin publishes no feed: open lifts and runs are a link to its own page.

- State lines (27 Dec 2026): a border square names only the rule of the state tapped in. `layers/borders.json` comes from `data/state_lines.geojson` through `tools/build_borders.py`
  (run by `build_state_pages.py`); within 400 m of a line, without the file, or where a state has no outline, every state of the square is named. A new state needs its outline.
- A trail only a state's list or OpenStreetMap has (`by`) is dashed in "What are you driving?", and its machines say "unconfirmed" (`B.listedWords` in `js/ride.js`), never "listed".
  Except a line that itself comes from the list of the agency that runs the trails: `listed` in the layer file, set only where `tools/west_virginia.py` reads the Hatfield-McCoy lines, is solid and "listed".
  `park` is no such proof (OpenStreetMap names and copies carry it), and no other line may take `listed` over: `tools/test_listed.py`. The planner (`official()` in `tools/build_routes.py`) asks for it too.
  A ban of OpenStreetMap on a path (`motor_vehicle`, `atv`, `motorcycle` and so on = no or private) gives way to that list only where the path has the trail's name or number and lies on its line (`settle_all()`); a neighbor keeps its ban.
  OpenStreetMap writes most of these trails as "BW-#28-Med" (Bearwallow 28) or "RH-Easy" (Rockhouse, no number): `SYSTEMS` reads that. An explicit number in name, ref or alt_name decides, and the line of that number goes before a nearer one. Without a number 95 percent must lie on that system's listed lines, no other way nearer, and the name may say nothing else. Under 50 m only as the straight continuation of a way that matched, and without a number only as the piece that closes a gap between two (`settle_all()`). A way left banned is the small fault: add no exemptions.
  `utv=no` and `side_by_side=no` shut out side-by-sides only and say nothing about ATVs (`no_utv()`, written as `noatv: "utv"`); the list wins by the same rule where it names them. A `utv=yes` is not read.
- Hikes with a permit, timed entry, a season or a closure (27 Dec 2026, asked for by the owner): `layers/permits.json`, written by hand, and `js/permits.js`. Asked for only when a trail is tapped,
  saved or planned, or Search is used. Shown at the top of the popup and on Search's pin, and said in the GPX and KML files and under a planned trip. `aka` holds names people search for ("Half Dome cables").
  Every rule is read on its official page first, put in our own words, and carries the link and the day (`read`); a page that refuses scripts (fs.usda.gov) is left out. Never "you may go", never "no permit needed";
  a list that did not load says so. A new host goes in `HOSTS` in `js/permits.js`. After a change: `tools/check_permits.py`, then `tools/build_sizes.py`. Over 120 days old the popup says it may be out of date:
  read the pages again before that, first those with "on the day this was read" and the dates of 2026. Havasupai is tribal land: draw nothing new there.
  - Class 1 e-bikes around Moab (28 Dec 2026): `tools/ebikes.py` keeps BLM's own lines (`data/ebikes_moab.geojson`, public domain) and marks each hiking or bicycle trail by its place with `ebike`: 1 on BLM's list, 2 named by BLM's page as staying
    without e-bikes (the page goes before BLM's map), 3 not on the list (say only that, never "forbidden"), 4 the lines fit only in part. A rule with `ebike` in `layers/permits.json` has the words for its number. `build_layers.py` calls it; `--write` does it without a build.
    Two proposals on e-bikes are NOT in force, so nothing says them: BLM's (Federal Register, December 28, 2026, document 2026-26242) and the Forest Service's (August 2026). Look again by April 1, 2027.
  - What changes by the day (road conditions, campfire restrictions, road works) is never copied: the rule says "Look before you go" and links the agency's page. Pages to read again: Mud Springs' winter closure (BLM and the county give different dates), Sand Island (closed in part until March 31, 2027).
  - Riding places (27 Dec 2026): the same file, marked `ride` (Sand Flats, Glamis, Oceano Dunes, Little Sahara and others). Said on motor trails, MVUM routes and roads, on the ground named in `land`, and to trips with a motor; `foot`: also to
    walkers and cyclists, `bike`: also to cyclists. Hiking rules never show on a motor route. `states` holds one sentence a state on its OHV sticker, registration or visitors' permit, said on motor routes, in their files and
    under ATV, UTV and dirt bike trips. A state whose page refused or did not answer (Wyoming, New Hampshire, Tennessee, Massachusetts), or says nothing on ATVs that we found (Arkansas, North Carolina), is not in it: the map then says that its rule could not be read. Never fill it from another site.
  - West Mojave (28 Dec 2026): since March 24, 2026 a court order closes BLM's routes in desert tortoise and Lane Mountain milk-vetch habitat to off-highway recreation, street-legal vehicles included, until further notice.
    `tools/west_mojave.py` makes its rows (never edit them by hand) and explains the outline: `shape`, polygons in `layers/permits.json` where boxes are too rough; `clear` holds the highways and county roads. BLM gives no outline, only maps:
    ours is made from the agencies' records and agrees with its six maps. The words say the edge is approximate; 30 m beside it count as closed. Dumont and Rasor stay open. The page says nothing about walkers: no closure is said to them. For a trip the planner's worker hands over its way by the names of its roads (`runs`): only `tight` rules and this closure's county roads look at them, every other closure goes by its place, because a road's name differs from map to map. Two agencies' lines of one road lie up to 30 m apart, so a nameless track beside a county road is told "If this is <the road>: ... tracks beside it are closed"; one that BLM lists as closed is told the closure.
    Read BLM's page again before January 27, 2027 (`LOOK` in the tool): if the order is lifted, take the rows out AND run `tools/california.py` again, because BLM's route notes say closed too.
  - Search finds the riding places by `data/riding_places.json` (official and usual names, square, point), which `tools/build_names.py` puts into `layers/famous.json`: so it finds them without the permits list too. The `aka` of a riding place there must be
    in that file as well (`check_permits.py` says so); run `build_names.py` after a change.
  - Rules that know their days (28 Dec 2026): first and last day behind the words, once or every year. `look`: the last day is only our own day to read the page again. `foot` only where the order's own words include people on foot;
    a rule for two groups is two places (`twin`). A yearly closure "until the road is dry" (`dry`, `longer`) asks to check for about three months after its last day, then goes quiet until the next winter: a sensible end, not one the order gives.
    A fourth value in a row is another kind (a hike or a scenic road people look for by a name our lines do not carry). `tools/fetch_units.py` -> `data/unit_names.json`: national forests, parks,
    monuments, refuges, SVRAs and state forests by their full name (USGS PAD-US and the Forest Service, public domain). Run it again after adding squares, then `build_names.py`.

## Warnings the site must always show
- MVUM records with dates missing (27 Dec 2026; `nodates` and the `ask_` fields of `settle()` in `js/vehicles.js`, for the map, saved files and the planner alike). About 500 records in 50 areas say "Seasonal" and give no season: drawn dashed,
  "dates not in the record: ask the ranger district", never "all year"; the planner warns. About 700 (most in the Prescott National Forest) say "open to all vehicles" and leave the dates of some vehicles blank: a blank is not "not allowed": judged vehicle by vehicle, dashed, never green (on a seasonal route: "part of the year, dates not in the record"). Where the other vehicles' dates agree, the blank one is closed when they are.
- Property lines are approximate, not a survey.
- Forest Service motor vehicle use maps are the legal authority. The MVUM data has NO routes
  for the Whitman or Malheur sides, so a missing route there does not mean open or closed.
  Whitman Ranger District: 541-523-4476.
- Hunting layers are for reference; ODFW regulations decide. (When those layers are added.)
- Old mines are dangerous: stay out. (When that layer is added.)
- A new source: `tools/sources.py`, the credits in `map.html` and `index.html`, its state in `tools/state_pages_text.py`, `LAND_FROM` in `js/map.js` when it draws land, its words in `NAMED` in `tools/check_first.py`, which tests them all.
- Credits: USFS, USGS, BLM, ODFW, Oregon Explorer / OSIP 2024, Grant and Baker counties,
  © OpenStreetMap contributors.

## What is done (version 1)
Topo and satellite base maps, town-centered view, "Show my location", layers and legend panel,
tap for details, coordinates on right-click or long press, hunting, burns, mines and snow trails (off by default), and these layers: roads, MVUM routes with
seasons, hiking trails, wilderness, rivers and lakes, property lines. Downloads page with four route maps (Sumpter and Olive Lake). The current layers reach roughly 20 miles
from town (property lines less).

## Next steps
1. Remaining layers, one at a time, for the 50 mile box (west -119.42, south 44.08,
   east -117.42, north 45.54): cell coverage (no source found yet). Done for the layer area: hunting units
   and access areas, campgrounds, trailheads, rentals, snowmobile trails, sno-parks, past burns, old mines, BLM land. Also extend roads, trails, MVUM and wilderness to the full box.
2. New offline sheets, agreed with the owner on 24 Dec 2026. Every area gets both a topo and
   a satellite version:
   - Satellite: 3x3 mile sheets at 1 ft detail, 6x6 mile at 2 ft, 12x12 mile at 4 ft.
   - Topo: 6x6 and 12x12 mile sheets only (topo is line work and stays sharp).
   - About 95 MB per satellite sheet (an estimate scaled from the first maps, not measured).
   - Then a tap-a-square download grid on the map.
   `tools/make_sheet.py --base topo` makes topo sheets on the USGS topo (6x6 at `--ft 4`, 12x12 at `--ft 8`; published for Granite
   on 25 Dec 2026).
3. Field-test the PDFs in Avenza and NomadTracks: not done yet.
4. The site is named "Trailcheat", one word everywhere (the owner's choice, 25 Dec 2026; it was "Trail Cheat" for a day and "Backroad Country Maps" before), because it may grow beyond
   Granite, possibly to Idaho BLM land. "Granite, Oregon" is the first area. OSIP imagery
   stops at the Oregon line, so an Idaho area needs another imagery source.

5. More areas, asked for by the owner on 24 Dec 2026, in this order. Each gets the same layers, legend and sheets:
   Eagle Cap Wilderness with the towns around it (Joseph, Enterprise, Lostine, Wallowa, Halfway) east to the Snake
   River; Malheur National Forest; east of the current map; BLM land in the region; Silver City, Idaho, north to
   Lost Trail Pass; ATV and UTV riding areas within 50 miles of Boise.
   - Done 24 Dec 2026: per-area loading, and Eagle Cap's layers (area id `eaglecap`, 23 MB: split it into
     smaller areas or PMTiles if phones struggle). Still to do there: Union County lots (no public source
     found), offline sheets, road fitting, a check of the OpenStreetMap trails against the photo.
   - Checked 24 Dec 2026 for Eagle Cap: OSIP imagery covers it; the Forest Service trail service returns
     nothing there (its MVUM service does have the Payette side: a silent empty answer hid it until 25 Dec 2026, so `fetch_roads.arcgis()` now checks empty answers against the server's own count), so trails come from USGS (carto.nationalmap.gov transportation layer 37, 949 segments) and
     OpenStreetMap; Wallowa County publishes tax lots as geometry only
     (services8.arcgis.com/IMdJDKFYUN1k5T2P, Taxlots_Public, no terms stated).
   - Idaho has no OSIP: check for state imagery, else NAIP (about 2 ft).
   - Done 25 Dec 2026: the Boise region in nine areas (see "How the site is built"). Still to do there: the
     parcels of the counties left out, a check of roads against the photo (nothing is fitted or checked with `check_roads.py`),
     offline sheets, Silver City north to Lost Trail Pass.
6. Roads: fitting to the photo (9 x 9 miles around town, 24 Dec 2026) moves lines onto the road but does not join
   the cut-off groups; those come from two agencies drawing one junction apart and need a junction rule.

## Sources, terms and credits (26 Dec 2026, asked for by the owner)
- `tools/sources.py` is the one list of sources: link, use, terms, credit, date of our copy, what we changed. `tools/build_sources.py` makes `/sources` from it; never edit that page by hand.
- A new source or a fresh copy: read the terms on the source's own page, add or date its entry, run `build_sources.py`, then `build_sources.py --check` before every merge. It fails when a tool or script asks a host no entry
  names, or when the map has an area in a state with no entry. An entry with `needs` appears once that tool is here (Idaho Parks, Arizona, New Mexico).
- Oregon's hunting unit lines may not be altered without the agency's permission: `fetch_extra.py` takes them whole (`"whole": true`) and `build_layers.py` leaves them alone. Never thin, round or cut them.
- The map's own credits start open; on phones they fold after 6 seconds or a touch (OpenStreetMap asks for at least 5). Its credit stays on the map, with its link.

## Data sources (checked 24 Dec 2026 unless noted)
- Satellite: https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2024/OSIP_2024_WM/ImageServer
- Topo: USGS National Map, https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer
- Forest Service: https://apps.fs.usda.gov/arcx/rest/services/EDW/ then
  EDW_InfraRecreationSites_01/MapServer/0, EDW_RecreationOpportunities_01/MapServer/0,
  EDW_FireOccurrenceAndPerimeter_01/MapServer/10, EDW_TrailNFSPublish_01 (hiking and snow
  trails), and the MVUM service.
- Burns: https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/InterAgencyFirePerimeterHistory_All_Years_View/FeatureServer/0
- BLM land: https://gis.blm.gov/orarcgis/rest/services/Land_Status/BLM_OR_Ownership/MapServer/0 (filter to BLM)
- Old mines: https://services.arcgis.com/v01gqwM5QqNysAAi/arcgis/rest/services/Mineral_Resources_Data_System_MRDS_Compact_Version/FeatureServer
- Hunting (ODFW): https://nrimp.dfw.state.or.us/arcgis/rest/services/ then
  ODFW_Admin/WildlifeManagementUnits, ORHAM/ODFW_Eastern_Oregon_Deer_Hunt_Areas,
  ORHAM/Travel_Management_Areas, ORHAM/Access_and_Habitat_Areas. Granite is in the Desolation
  unit (#50), deer area EH-01.
- BLM Oregon road and trail inventory (added 24 Dec 2026, used by `fetch_roads.py` and `fetch_trails.py`):
  https://gis.blm.gov/orarcgis/rest/services/Facility/ then BLM_OR_GTRN_PUB_Roads/MapServer (3 roads, 4 closed)
  and BLM_OR_GTRN_PUB_Trails/MapServer/0. It also holds county roads and Forest Service trails the other
  services leave out. Granite was refetched with it on 24 Dec 2026. A trail BLM lists for ATV or OHV use is a
  "motor trail" (solid brown, its own sample). `fetch_trails.py` adds USGS, BLM and OpenStreetMap trails that
  an area lacks; for Granite it never changes the trails already there.
- After `fetch_roads.py` the lines change, so the photo fit must be run again: `fit_roads.py --miles 3`, then
  `--at` for each of the eight squares around it (east,north in steps of 4828.03 m), then `build_layers.py`.
  The fit now covers 15 x 15 miles (25 squares, steps -2 to 2). `roads.rejoin()` then joins a cut-off road group
  to the nearest line within 60 m (never across a creek or lake; over 40 m only along the road's heading).
- Tax lots: `tools/fetch_lots.py` adds every lot the two counties publish for the layer area (3,154 on
  24 Dec 2026) without touching lots already in the file. The state ORMAP map service refuses direct
  requests (it answers only its own website), so the county services are the source; ORMAP's plat-map
  PDFs are the reference to check a lot against.
- Tax lots: Grant and Baker county public services. Neither states use terms on its service
  page (checked 24 Dec 2026); recheck before adding more counties. Never publish owner names.
- Idaho sources (checked 25 Dec 2026):
  - BLM Idaho, https://gis.blm.gov/idarcgis/rest/services/ : transportation/BLM_ID_Ground_Transportation_Linear_Features_GTLF
    (roads and trails in one layer), lands/BLM_ID_Surface_Management_Agency (who manages the land, private included),
    recreation/BLM_ID_Recreation_Site_Point. Terms: provided "as is", not a legal record. BLM's own wilderness (Owyhee canyons):
    https://gis.blm.gov/arcgis/rest/services/lands/BLM_Natl_NLCS_WLD_WSA/MapServer/0.
  - Forest names: Forest Service EDW_ForestSystemBoundaries_01. MVUM, roads, sites, snow trails: the same national services as Oregon
    (the MVUM service does have Boise, Payette and Sawtooth routes).
  - Idaho Fish and Game, https://services.arcgis.com/FjJI5xHF2dUPVrgK/arcgis/rest/services/ : GameManagementUnits and
    GMUsWithMotorizedHuntingRules. Terms: best representation only, the regulation booklet decides.
    The motorized rule layer lags behind the booklet: units and dates are set in `fetch_extra.py` from the 2026 booklet (Aug 30 to Nov 14). Recheck yearly.
  - Parcels: State of Idaho "Public Idaho Parcels", https://services1.arcgis.com/CNPdEkvnGl65jCX8/arcgis/rest/services/Public_Idaho_Parcels_/FeatureServer/7
    (counties that share with the state; in the Boise box Ada, Boise, Washington, Valley, Camas, Gooding). Terms: no warranty, not for
    mailing lists (Idaho Code 74-120). The layer has owner fields: never ask for them.
  - Left out: Gem, Elmore, Owyhee, Payette and Adams county parcels (their services are locked, "for reference only"); Canyon County
    (no public service found); Malheur County, Oregon (not checked); an Idaho Transportation Department copy of several counties'
    parcels (no terms, not the counties' own). 
  - Idaho Parks and Recreation, "Idaho Recreation Trails" (item 5a08280a853b41b69115a3fc0abbd2bc, https://services1.arcgis.com/CNPdEkvnGl65jCX8/arcgis/rest/services/Idaho_Recreation_Trails/FeatureServer):
    used since 26 Dec 2026, the owner's decision (`tools/idaho_parks.py`). Terms as read that day: public geodata, "available for public uses"; not for commercial use; never behind a paywall; credit and a link back to
    trails.idaho.gov in the product and on its pages; no liability; they may change or withdraw it without notice, so the date of our copy is kept and shown. The item also asks organizations that build it into
    their own maps to inquire first: the owner decided to use it without that. Read the terms again before each new copy.
    The Forest Service's MVUM and BLM's own record stay the first authority: this list never loosens them. BLM Idaho recreation areas (management-area outlines) are not drawn.
- Colorado sources (checked 26 Dec 2026, addresses and terms in `tools/colorado.py`): BLM Colorado (land), Colorado Parks and Wildlife (big game units, access areas, state park trails, boat ramps; new units every February,
  new properties every August), State of Colorado Public Parcels (shape only; the layer has owner fields: never ask for them; keep the credit sentence with its date and address).
- Montana sources (checked 25 Dec 2026, addresses in `tools/montana.py`): State Library cadastral (parcels of 10 acres or more, shape only, never ask for the owner fields; land managers;
  "not a survey", not for mailing lists); Fish, Wildlife & Parks hunting districts (credit them, with the date); BLM's national roads, trails and recreation sites.
- Nevada sources (checked 25 Dec 2026, addresses in `tools/nevada.py`): BLM Nevada land records (asks to be credited; known to be off in places); Department of Wildlife hunt units.
- Utah and Wyoming sources (checked 26 Dec 2026, addresses, terms and what was left out in `tools/utah.py`, `tools/wyoming.py`, `tools/blm_public.py`): 106 squares are listed in `areas.py`, none built yet.
  - Utah: Trust Lands Administration (land), UGRC (trails, trailheads, boat ramps, parcels of 10 acres or more by county: CC BY 4.0, credit "Utah Geospatial Resource Center (UGRC), CC BY 4.0, changed"; the parcel layers hold
    addresses: never ask for them), Division of Wildlife Resources (deer units, access areas, new every year), BLM routes. BLM's record of a route wins over the state's.
  - Wyoming: BLM Wyoming (land), Game and Fish (deer areas, public access areas; credit them; their terms say not to use the lines at a scale larger than 1:100,000), State Trails (snowmobile trails of 2020-21). No parcels, no state
    off-road trail data, and few BLM routes: most Wyoming squares cannot say what is open to motor vehicles.
  - The true state lines run up to 700 m off the squares' edges, so a square on a line names both states, or a strip has no land manager.
  - Montana's land layer does not tell the Crow Reservation: add it before `lovell`, `northbighorns` or `sheridan` goes live.
- California sources (checked 26 Dec 2026, addresses, terms and what was left out and why in `tools/california.py`, which needs shapely): land managers from USGS PAD-US 4.1 (public domain), cut at the
  Census Bureau's state line; Fish and Wildlife deer zones and access areas (CC BY 4.0, lines only approximate, 2014); 18 sno-parks typed from the State Parks brochure (look for a new one each winter);
  parcels of 10 acres or more, shape only, of Mono County (CC BY-SA 4.0) and Nevada County (CC BY 4.0) only: both services hold addresses, never ask for them. State Parks' own layers may not be altered; no other
  county near the Sierra was found with terms that allow reuse. No FCC coverage files yet: `build_cell.py` needs California's.
  The MVUM has no routes for the Angeles National Forest and almost none for the Modoc and Six Rivers national forests, and BLM lists almost none in the north of the state: keep the warnings.
- A copy of the repository may hold only some areas' files (sparse checkout): `build_layers.py` and `build_routes.py --list` leave the entries of the others in `layers/areas.json` as they are.
- Trailheads and the planner (27 Dec 2026): a trail often begins at a crossing, a sidewalk or an aisle of a parking lot. `joined()` in `tools/build_routes.py` ties a loose trail end to the next road or trail over those (250 m at most) and keeps only that piece.
  Never filter them out of the question to OpenStreetMap: Angels Landing then read 4.4 miles instead of 2.3, Cathedral Rock 3.7 instead of 0.5. A saved copy without them ("links") is fetched again by itself.
  A trail that goes on past the aisle it touches has no loose end (Calico Tanks): `joined()` also starts from every point where a trail touches an aisle and no road is within 250 m on foot (28 Dec 2026).
  `node tools/check_hikes.js` compares the planner with the official lengths of 77 famous hikes (`data/known_hikes.json`), both ways, and asks whether each trailhead is tied to its road: run it after a change to the planner or its files.
  A star is more than 15 percent off; more than 25 or a loose trailhead is a fault on the map or a wrong point. A loose trailhead: build that square's `routes.json` again with this tool.
- Trip planner roads: OpenStreetMap through Overpass, ODbL 1.0, asked one area at a time (`tools/build_routes.py`). Speeds: OSRM's `profiles/car.lua` (read 25 Dec 2026).
- Not found yet: a sno-park list (try ODOT) and cell coverage (try the FCC broadband map).
  Leave a layer out rather than guess.

## Working here
- Ask the owner one short question at a time, and only for decisions they alone can make.
- Before going live with a real change, get an outside code review (GPT and Grok via the
  Second Opinion connector when it is available) and fix what matters.
- Log each work session. On the owner's own computers follow the global work-log rule. In a
  cloud session, append one entry to `AI-WORKLOG.md` in this repo, using the format at the top
  of that file. Remember that file is public.
- Idaho Parks and Recreation trail data (the owner's decision, 26 Dec 2026): free for everybody, always. Never behind a payment, a paid plan or a login; credit and a link to trails.idaho.gov stay on the map and on the pages that use it.
  PDFs of Idaho that hold this data are offered free too, always, with the credit, trails.idaho.gov and the date of the data printed on the sheet. (No new PDFs until the online maps are done.)
