/* Trailcheat map. Static site: no build step, no keys, no tracking.
   Privacy rules (see CLAUDE.md): the map centers on the TOWN of Granite, and the
   visitor's location never leaves the device. */
(function () {
  'use strict';
  // What tools/build_layers.py (named_motor) writes on a trail that no list has as a motor trail and only its name calls one: keep the two the same. Drawn dashed, never as listed.
  var BY_NAME = 'The name says motor vehicles use it. No record here says which ones, or when: ask the ranger district or land manager.';

  // The async starter may arrive after this script on a cached page.
  if (!window.mapStart) window.mapStart = {};

  // Inside the front page's window: links open in the whole tab, and the page shows the site name itself.
  var EMBED = window.self !== window.top && /[?&]embed=1/.test(window.location.search);
  if (EMBED) {
    document.documentElement.classList.add('embed', 'embed-idle');   // idle until the front page says it was tapped
    var baseTag = document.createElement('base');
    baseTag.target = '_top';
    document.head.appendChild(baseTag);
  }

  var TOWN = window.firstPaint ? window.firstPaint.center : [-118.4175, 44.8097];            // town of Granite (USGS place name point)
  var AREA = [[-125.2, 24.3], [-66.7, 49.25]]; // every area in layers/areas.json and every ski map (Vermont and Maine since 26 Dec 2026; to the south end of Florida since 2 Jan 2027), and a little beyond. js/radar.js has limits of its own
  // Countries. The map is held inside one of them at a time (hold: a little past its border); going to a place in another one switches (toRegion).
  // The first is where the map opens. A new country needs its own map pictures, words (abroad()) and js/abroad.js.
  var REGIONS = [{ id: 'US', box: AREA, hold: AREA },
    { id: 'CH', name: 'Switzerland', box: [[5.9, 45.8], [10.55, 47.85]], hold: [[5.15, 45.4], [11.47, 48.23]] },
    // Beside the United States: which side of the border a spot is on says the outline in js/ontario.js, and the map changes sides by itself (crossed())
    { id: 'ON', name: 'Ontario', box: [[-95.2, 41.6], [-74.3, 56.95]], hold: [[-97, 40.5], [-72.5, 57.5]], is: window.ONTARIO.inside }];
  var region = REGIONS[0], AMERICA = [-180, 15, -50, 75];      // US picture servers are not asked for ground on another continent
  // swisstopo, Switzerland's federal map office: free to use with its credit. Past the border it answers with white pieces when zoomed in.
  var SWISS = 'https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.{layer}/default/current/3857/{z}/{x}/{y}.jpeg';

  // Ontario's own pictures (Land Information Ontario, Open Government Licence - Ontario). Backup for the topo map: Natural Resources Canada.
  var LIO = 'https://ws.lioservices.lrc.gov.on.ca/', ON_BASE = { ontopo: [LIO + 'arcgis1/rest/services/LIO_Cartographic/LIO_Topographic/MapServer/tile/{z}/{y}/{x}', 17],
    onsat: [LIO + 'arcgis2/rest/services/LIO_Imagery/Ontario_Imagery_Web_Map_Service/MapServer/tile/{z}/{y}/{x}', 19] };
  var CBMT = 'https://maps-cartes.services.geo.ca/server2_serveur2/rest/services/BaseMaps/CBMT_CBCT_GEOM_3857/MapServer/tile/{z}/{y}/{x}';

  var TOPO = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}';
  // Oregon 2024, 1 ft. Asked for in small pieces: big requests come back partly black.
  // jpgpng: see-through where Oregon has no photo (Idaho), so the USGS photo under it shows instead of black.
  var OSIP = 'https://imagery.oregonexplorer.info/arcgis/rest/services/OSIP_2024/OSIP_2024_WM/ImageServer/exportImage' +
    '?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&format=jpgpng&f=image';
  // Idaho has no state photo on the Oregon server. USGS NAIP Plus, about 2 ft (0.6 m), fills it in when zoomed in.
  var NAIP = 'https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/exportImage' +
    '?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&format=jpgpng&f=image';
  // A plain box, not the state's outline: nothing is asked for west of Idaho's westmost point.
  var IDAHO = [-117.25, 31.2, -101.2, 49.01];      // and Nevada, Montana, Utah, Wyoming (2024, 2 ft), Colorado (2023, 1 ft), New Mexico (2024, 1 ft), Arizona (2025, 2 ft) and South Dakota, Nebraska and Kansas (2025, 1 ft) and western North Dakota beside it
  var NEVADA = [-124.6, 32.4, -117.25, 42.0];       // Nevada and California west of that box, south of the Oregon line (2024, 2 ft)
  var WASHINGTON = [-124.9, 45.5, -117.25, 49.01];  // 2023, 2 ft; Oregon's own photo lies over it south of the state line
  var NEWENGLAND = [-75.05, 42.69, -67.75, 46.27];  // New Hampshire and Vermont (2025, 1 to 2 ft), Maine (2023, 1 ft) and the Adirondacks (2024, 2 ft)
  var LAKES = [-95.85, 43.28, -85.35, 48.6];        // Minnesota (2025, 2 ft), Wisconsin and Michigan (2024, 2 ft)
  var EAST = [-84.65, 35.15, -77.35, 40.47];        // Tennessee and North Carolina, West Virginia (2022, 2 ft) and its neighbors beside it (2022 to 2025, 1 to 2 ft)
  var OREGON = [-124.8, 41.9, -116.35, 46.35];      // the state's photo stops there: nothing is asked of its server elsewhere
  var naipNumber = '', NAIPS = 'naip://{z}/{x}/{y}/{bbox-epsg-3857}', SHARP = 'https://planetarycomputer.microsoft.com/api/data/v1/mosaic/';
  // Ada County's 2025 photo, 3 inches a pixel, from the Ada County Highway District: only when zoomed far in. See-through outside the county.
  var ADA = 'https://gis.achdidaho.org/imagery/rest/services/Imagery/Ada_County_Imagery_2025/ImageServer/exportImage' +
    '?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&format=jpgpng&interpolation=RSP_BilinearInterpolation&f=image';
  // Some of these servers now and then drop a request and answer the next: "again://" asks up to three times, a little apart.
  function again(url, stop) {
    function gone() { var e = new Error('no longer wanted'); e.name = 'AbortError'; return e; }
    return (function ask(left) {
      // One try may take 20 seconds; a server that hangs must not keep the backup photo from showing.
      var one = new AbortController(), timer = setTimeout(function () { one.abort(); }, 20000), off = function () { one.abort(); };
      stop.signal.addEventListener('abort', off);
      function done() { clearTimeout(timer); stop.signal.removeEventListener('abort', off); }
      return fetch(url, { credentials: 'omit', signal: one.signal }).then(function (r) {
        if (r.ok) return r.arrayBuffer().then(function (b) { return { data: b, cacheControl: r.headers.get('Cache-Control'), expires: r.headers.get('Expires') }; });
        var e = new Error('picture ' + r.status); e.status = r.status; throw e;
      }).then(function (d) { done(); return d; }, function (e) {
        done();
        if (stop.signal.aborted) throw gone();
        if (e.name === 'AbortError') throw new Error('picture took too long');
        if (left < 2 || e.status === 404) throw e;
        return new Promise(function (ok) { setTimeout(ok, 700 * (4 - left)); }).then(function () { if (stop.signal.aborted) throw gone(); return ask(left - 1); });
      });
    })(3);
  }
  if (window.maplibregl) {
    maplibregl.addProtocol('again', function (q, stop) { return again(q.url.slice(8), stop); });
    // naip://z/x/y/box: which server is asked is decided piece by piece, see askNaip()
    maplibregl.addProtocol('naip', function (q, stop) {
      var a = q.url.slice(7).split('/');
      return again(naipNumber ? SHARP + naipNumber + '/tiles/WebMercatorQuad/' + a.slice(0, 3).join('/') + '@2x?collection=naip&assets=image&asset_bidx=image%7C1%2C2%2C3&format=jpg' : NAIP.replace('{bbox-epsg-3857}', a[3]), stop);
    });
  }
  var USGS_SAT = 'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}';

  // Snow on the ground, NOAA's daily analysis. A square is about half a mile, so nothing finer than zoom 10 is asked for.
  var SNOWDEPTH = 'https://mapservices.weather.noaa.gov/raster/rest/services/snow/NOHRSC_Snow_Analysis/MapServer/export' +
    '?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&layers=show:3&transparent=true&format=png32&f=image';

  // How steep the ground is, worked out by the USGS elevation server. Under 15 degrees it is see-through.
  // Checked 25 Dec 2026 against slopes computed from the elevations: 98.7% of the ground agrees, no ZFactor needed.
  var STEEP = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage' +
    '?bbox={bbox-epsg-3857}&bboxSR=3857&imageSR=3857&size=512,512&format=png32&f=image&renderingRule=' +
    encodeURIComponent(JSON.stringify({ rasterFunction: 'Colormap', rasterFunctionArguments: {
      Colormap: [[1, 255, 235, 59], [2, 255, 152, 0], [3, 229, 57, 53], [4, 106, 27, 154]],
      Raster: { rasterFunction: 'Remap', rasterFunctionArguments: {
        InputRanges: [15, 25, 25, 35, 35, 45, 45, 91], OutputValues: [1, 2, 3, 4], NoDataRanges: [0, 15],
        Raster: { rasterFunction: 'Slope', rasterFunctionArguments: { DEM: '$$', ZFactor: 1, SlopeType: 1 } } } } } }));

  var FONT = ['Noto Sans Regular'];
  var HALO = { 'text-color': '#1b1b1b', 'text-halo-color': 'rgba(255,255,255,0.92)', 'text-halo-width': 1.6 };

  // ---- Layer groups. Each one is a switch in the panel, and its samples are the legend.
  var LEGEND = window.LEGEND || {};
  var L = {};                                   // key -> color, from js/legend.js
  Object.keys(LEGEND).forEach(function (k) { L[k] = LEGEND[k].color; });
  var SWISS_KEY = { 'Hiking trail': 'trailHiking', 'Mountain hiking trail': 'trailMountain', 'Alpine hiking trail': 'trailAlpine', 'Via ferrata': 'trailFerrata' };
  function swissColor(field) {
    return ['match', ['get', field]].concat(Object.keys(SWISS_KEY).reduce(function (all, w) { return all.concat(w, L[SWISS_KEY[w]]); }, []), L.trailOther);
  }
  var SITES = Object.keys(LEGEND).filter(function (k) { return LEGEND[k].icon && k.indexOf('site') === 0; });
  // A site's badge: a colored disc with a white picture, from js/legend.js. The map, the panel and the PDFs draw the same one.
  function badge(key, px) {
    var e = LEGEND[key], c = document.createElement('canvas'), g = c.getContext('2d'), u = px / 14;
    c.width = c.height = px;
    g.beginPath(); g.arc(px / 2, px / 2, px / 2 - u * 0.4, 0, 7); g.fillStyle = '#fff'; g.fill();
    g.beginPath(); g.arc(px / 2, px / 2, px / 2 - u * 1.2, 0, 7); g.fillStyle = e.color; g.fill();
    g.fillStyle = '#fff';
    e.icon.forEach(function (poly) {
      g.beginPath();
      poly.forEach(function (p, i) { g[i ? 'lineTo' : 'moveTo']((p[0] * 0.92 + 2.4) * u, (p[1] * 0.92 + 2.4) * u); });
      g.closePath(); g.fill();
    });
    return c;
  }
  function S(key) {                             // legend sample for the panel
    var e = LEGEND[key];
    // edge: how the map backs the line. Roads and routes have thin dark edges, trails a white backing.
    return { c: e.color, dash: e.dash, w: e.width, fill: e.fill, t: e.label, key: key, icon: !!e.icon, only: e.only, mid: e.mid,
      edge: e.edge || (key === 'lift' || /^(trail|ski|shutLine|order)/.test(key) && key !== 'skiExpert' ? 'white' : 'dark') };
  }
  // A sample drawn the way the line is drawn on the map, on a patch the color of forest in the photo.
  function sampleLine(s) {
    var NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg');
    function put(tag, at) {
      var n = document.createElementNS(NS, tag);
      Object.keys(at).forEach(function (k) { n.setAttribute(k, at[k]); });
      svg.appendChild(n);
    }
    var w = s.key === 'roadMain' ? 7 : s.edge === 'white' ? (s.dash ? 2.6 : 3.6) : 4.5;
    put('rect', { width: 44, height: 18, rx: 3, fill: '#4f5f3c' });
    if (s.edge === 'white') {
      put('line', { x1: 3, x2: 41, y1: 9, y2: 9, stroke: '#fff', 'stroke-opacity': 0.8, 'stroke-width': w * 2, 'stroke-linecap': 'round' });
    } else {
      [-1, 1].forEach(function (side) {
        var y = 9 + side * (w / 2 + 0.4);
        put('line', { x1: 3, x2: 41, y1: y, y2: y, stroke: '#2b2118', 'stroke-opacity': 0.75, 'stroke-width': 0.9 });
      });
    }
    var line = { x1: 3, x2: 41, y1: 9, y2: 9, stroke: s.c, 'stroke-width': w, 'stroke-opacity': s.edge === 'white' ? 1 : 0.8 };
    if (s.dash) line['stroke-dasharray'] = (w * 2.6) + ' ' + (w * 1.5);
    put('line', line);
    if (s.mid) put('line', { x1: 5, x2: 41, y1: 9, y2: 9, stroke: s.mid, 'stroke-width': w * 0.36, 'stroke-dasharray': '6 4' });
    if (s.key === 'skiLift') {             // the chair on it, with its riders
      put('rect', { x: 11, y: 2, width: 22, height: 14, rx: 2.5, fill: '#fff', stroke: s.c, 'stroke-width': 1.6 });
      [16, 22, 28].forEach(function (x) { put('circle', { cx: x, cy: 6.5, r: 1.8, fill: '#18222b' }); put('rect', { x: x - 2, y: 9, width: 4, height: 4.5, rx: 1.2, fill: '#18222b' }); });
    }
    if (/^ski(Easy|More|Most|Expert)$/.test(s.key)) put('path', { d: 'M28 9 18 4l3 5-3 5z', fill: s.key === 'skiExpert' ? '#2b2118' : '#fff' });
    svg.setAttribute('viewBox', '0 0 44 18');
    svg.setAttribute('class', 'swatch-line');
    svg.setAttribute('aria-hidden', 'true');
    return svg;
  }
  var GROUPS = [
    { id: 'roads', label: 'Roads', on: true,
      samples: [S('roadMain'), S('roadOpen'), S('roadClosed'), S('roadUnclear'), S('roadOther')] },
    { id: 'mvum', label: 'Motor vehicle routes (MVUM)', on: true,
      note: 'A missing route may be open or closed. Check the official MVUM.',
      forests: [
        'No records here for Wallowa-Whitman or Malheur (Baker City, La Grande, John Day, Burns), or Angeles (the San Gabriel Mountains).',
        'Very few records for Beaverhead-Deerlodge (Butte, Anaconda, Philipsburg, Dillon, Lima, Ennis), Custer Gallatin (Bozeman, Big Sky, Livingston, West Yellowstone), Modoc (Alturas, Cedarville, Adin, Tulelake) and Six Rivers (Gasquet, Orleans, Willow Creek, Mad River).',
        'Very few roads for Okanogan-Wenatchee (Winthrop, Chelan, Leavenworth, Cle Elum, Naches). Very few records for Tonto (Payson, Cave Creek, Four Peaks, the Superstition Mountains, Globe) and Apache-Sitgreaves (the White Mountains and the Mogollon Rim east of Payson).',
        'In the Black Hills most trails in the “special” color are for vehicles 62 inches wide or less. Dashed means seasonal. Tap a route for dates.'
      ],
      samples: [S('mvumAll'), S('mvumHighway'), S('mvumTrail50'), S('mvumMoto'), S('mvumSpecial'), S('mvumSeasonal')] },
    { id: 'trails', label: 'Trails', on: true, samples: [S('trailHiking'), S('trailMountain'), S('trailAlpine'), S('trailFerrata'), S('trailUnsigned'), S('trailWilderness'), S('trailMotor'), S('trailMotorName'), S('trailOther'), S('trailShut')] },
    { id: 'closures', label: 'Closures', on: true,
      note: 'Not every closure is on these lists. They cover Idaho and most national forests in Utah, Nevada, southern Idaho and western Wyoming. Elsewhere closures are not known here, except a few passes in Colorado’s San Juan Mountains. Ask the land manager and follow signs.',
      samples: [S('shutLine'), S('shutArea'), S('orderShut'), S('orderMotor'), S('orderSnow')] },
    { id: 'land', label: 'Public land', on: true,
      note: 'Who manages the land, from BLM or state records: tap the land to see whose, the full list is on the Sources page. Boundaries are approximate. New York’s is as it was in 2021, Wisconsin’s 2022, Minnesota’s 2015 and Michigan’s 2007 to 2016. No shading means private or not recorded: tap to check. Tribal land: you may need the tribe’s permission to be there. In South Dakota and Nebraska it is the whole outline of a reservation, private lots included. In Colorado most state trust land is closed to the public; in Arizona and New Mexico it needs a permit; in North Dakota it is open on foot, without vehicles, unless a sign says closed. Tapped military land: access is limited, stay out unless the installation says it is open.',
      samples: [S('landForest'), S('landBLM'), S('landState'), S('landCrown'), S('landProvPark'), S('landLocal'), S('landTribal'), S('landUnknown'), S('landMilitary'), S('landOther')] },
    { id: 'wilderness', label: 'Wilderness', on: true, samples: [S('wilderness')] },
    { id: 'water', label: 'Rivers, creeks and lakes', on: true, samples: [S('creek'), S('lake')] },
    { id: 'sites', label: 'Camping, OHV parking, boats and services', on: true,
      note: 'Forest Service, BLM, Oregon State Marine Board and Idaho Fish and Game sites. Fuel, hospitals, urgent care, clinics, lookouts, hot springs and some camps, ramps and parking are from OpenStreetMap volunteers. A red cross can be a small clinic: tap it to see what is known. Check it is open before you go.',
      samples: SITES.map(S) },
    { id: 'ski', label: 'Ski areas', on: true,
      note: 'Only the ski areas that have a 3D map here. Unofficial. Runs and lifts open and close daily: follow ski patrol, ropes and signs. Tap the ski area to open its 3D map.',
      samples: [S('skiArea')].concat(LEGEND.backcountry ? [S('backcountry')] : [], [S('skiEasy'), S('skiMore'), S('skiMost'), S('skiExpert'), S('skiLift'), S('lift')]) },
    { id: 'airports', label: 'Airports', on: true,
      note: 'Airports with airline service inside this map. Zoom in for the terminal. From OpenStreetMap volunteers, so things are missing or out of date, and all floors are drawn together: tap a place for its level. Gates are shown only where the number mapped comes to at least 8 of 10 of the number the airport gives. Gates change: check your airline or the signs.',
      samples: [S('airport'), S('airTerminal'), S('airGate'), S('airSecurity'), S('airBags'), S('airToilet'), S('airFood'), S('airParking'), S('airRental'), S('airCurb')] },
    { id: 'lots', label: 'Property lines', on: true,
      note: 'Approximate, not a survey. Shown when zoomed in. In California, Colorado, Idaho, Maine, Montana, Nevada, North Carolina, Utah, Vermont, Virginia and Washington: only parcels of about 10 acres or more, in North Carolina 20 acres or more, there and in Vermont and Virginia not inside the towns, in California only Mono and Nevada counties, in the state of Nevada only Douglas, Humboldt, Lander (as of 2023) and Pershing counties and not inside towns, in Colorado not inside the larger towns, and in Idaho only Ada, Bear Lake, Boise, Camas, Gooding, Jerome, Lincoln, Minidoka, Nez Perce, Oneida, Teton, Valley and Washington counties. None for the rest of California, Idaho and Nevada, for the states of Illinois, Indiana, Kansas, Kentucky, Massachusetts, Michigan, Minnesota, Nebraska, New Hampshire, New Mexico, New York, North Dakota, South Dakota, Tennessee, West Virginia, Wisconsin and Wyoming, for Arizona so far, or for these Colorado counties: Alamosa, Bent, Chaffee, Conejos, Costilla, Delta, Fremont, Jackson, Las Animas, Mineral, Montrose and Otero: there a tap tells who manages the land in general, not where the boundary is.',
      samples: [S('lotPrivate'), S('lotPublic')] },
    { id: 'buildings', label: 'Buildings in 3D', on: true,
      note: 'Only in the 3D and standing views, and only in a few places so far: the town of Granite, the tall buildings (over about five floors) of Albuquerque, Asheville, Boise, Colorado Springs, Denver, Knoxville, Las Vegas, Phoenix, Reno, Salt Lake City, Scottsdale, Spokane, Tempe and Tucson, and the ski areas that have a 3D map here. Shapes and heights are approximate and some years old: most were measured from the air between 2016 and 2023, a few in the cities come from OpenStreetMap or from a number of floors. Private property unless a sign says otherwise: do not go in without permission.',
      samples: [S('building')] },
    { id: 'trees', label: 'Trees in 3D', on: true,
      note: 'Only in the 3D and standing views, and only at ski areas that have a 3D map here. Where the trees stand and how tall they are is approximate, worked out from pictures from the air. Not every tree is drawn: open ground here can have trees.',
      samples: [S('tree')] },
    // Reference layers: off until switched on, so the map stays uncluttered.
    { id: 'hunting', label: 'Hunting units and access areas', on: false,
      note: 'For reference only: the state regulations decide (California Department of Fish and Wildlife, Colorado Parks and Wildlife, Oregon Department of Fish and Wildlife, Idaho Fish and Game, Kansas Department of Wildlife and Parks, Maine Department of Inland Fisheries and Wildlife, Montana Fish, Wildlife & Parks, Nebraska Game and Parks Commission, Nevada Department of Wildlife, New Mexico Department of Wildlife, New Hampshire Fish and Game Department, North Carolina Wildlife Resources Commission, South Dakota Game, Fish and Parks, Vermont Fish and Wildlife Department, Virginia Department of Wildlife Resources, West Virginia Division of Natural Resources, Utah Division of Wildlife Resources, Washington Department of Fish and Wildlife, Wyoming Game and Fish Department). Arizona and New York have nothing here: they do not allow copies of their hunting maps. Nor have Michigan, Minnesota and Wisconsin: their Departments of Natural Resources ask for a contract. North Dakota and Massachusetts have nothing here yet. In Maine only the wildlife management districts are shown. In New Mexico the access areas are state wildlife lands and Open Gate properties, private land leased for licensed hunters and anglers. In Montana (deer and elk districts) and Nevada only the units are shown. In Colorado the units are the big game units, and the access areas are state wildlife areas and the state trust lands open to hunters part of the year. In California, Utah and Wyoming the units are for deer, and California’s lines are only approximate; Wyoming’s lines and access areas hide when you zoom in, because they are only good for a wide view. In South Dakota only the state’s game production areas are shown, no units. In Nebraska and Kansas the units are for deer; Nebraska’s are as of 2022. In North Carolina deer seasons go by county: the counties are drawn, each with its zone. In Virginia and West Virginia the seasons go by county, or part of one, too. Tennessee has no hunting layers here. Tap inside an area for its name.',
      samples: [S('huntUnit'), S('huntTravel'), S('huntAccess')] },
    { id: 'burns', label: 'Past wildfires', on: false,
      note: 'Tap a burn for its name and year. Burned forest has dead trees that fall: take care in wind.',
      samples: [S('burn')] },
    { id: 'fires', label: 'Active fires', on: false,
      note: 'Fires can be missing or out of date. Check with the local agency and follow closures. From the national list of current wildfires (NIFC); needs signal. Prescribed burns are left out. A fire stays on the list until it is declared out, so some are already contained. Not drawn while you look around from the ground.',
      samples: [S('fireSpot'), S('fireEdge')] },
    { id: 'mines', label: 'Old mines and prospects', on: false,
      note: 'Old mines are dangerous: stay out. From USGS records; a spot can be hundreds of feet off, and many are on private claims.',
      samples: [S('mine')] },
    { id: 'steep', label: 'Steep ground', on: false,
      note: 'Approximate, from USGS elevations; needs signal, shown when zoomed in. It can miss cliffs, banks and gullies: ground with no color is not always safe. Not an avalanche forecast.',
      samples: [S('steep15'), S('steep25'), S('steep35'), S('steep45')] },
    { id: 'snowdepth', label: 'Snow depth', on: false,
      note: 'The latest map NOAA has published, based on stations, satellites and a snow model, in squares of about half a mile; needs signal. Wind, sun and shade change it from slope to slope. Not an avalanche forecast, and it does not say a road is passable. Tap a spot and choose “Weather and snow” for its depth.',
      samples: [S('snow1'), S('snow2'), S('snow3'), S('snow4'), S('snow5'), S('snow6')] },
    { id: 'radar', label: 'Weather radar', on: false,
      note: 'Rain and snow falling now, from the National Weather Service; needs signal. Mountains block radar beams, and light snow often does not show: no color does not mean it is dry. The pictures run several minutes late.',
      samples: [S('radar1'), S('radar2'), S('radar3'), S('radar4')] },
    { id: 'cell', label: 'Cell coverage', on: false,
      note: 'What the carriers report to the FCC for 4G data (June 2026), in blocks of about half a mile that are almost all covered. It is not measured: canyons, trees and your phone can leave you with nothing where the map has color. No data yet for Arizona, California, Colorado, Illinois, Indiana, Kansas, Massachusetts, Nebraska, New Mexico, New Hampshire, New York, North Carolina, North Dakota, South Dakota, Tennessee, Utah, Vermont, Virginia, Washington, West Virginia and Wyoming: no color there means not known. Do not count on it for help.',
      pick: { key: 'cell-who', label: 'Carrier', of: [['any', 'Any'], ['v', 'Verizon'], ['a', 'AT&T'], ['t', 'T-Mobile']], run: function () { cellShow(); } },
      samples: [S('cell2'), S('cell1')] },
    { id: 'gates', label: 'Gates and cattle guards', on: false,
      note: 'Mapped by volunteers, so many are missing: no gate shown does not mean the road is open.',
      samples: [S('gate')] },
    { id: 'springs', label: 'Springs', on: false,
      note: 'From USGS records. A spring can be dry, and the water is not tested: treat it before drinking.',
      samples: [S('spring')] },
    { id: 'plss', label: 'Township and section grid', on: false,
      note: 'The survey grid used in land descriptions. Shown when zoomed in; tap a spot and open “Location details” for its section.',
      samples: [S('section')] },
    { id: 'snow', label: 'Snowmobile trails', on: false,
      note: 'Forest Service snow trails, and state lines in some states: in Washington, New Hampshire and Vermont tap one to see who made it, its season and where to check. In South Dakota most of the state’s snowmobile trails are missing. In Vermont only the parts of the VAST trails on public land are here: they need a VAST pass, open when VAST says so between December 16 and April 15, and are not public trails the rest of the year. New Hampshire’s club trails cross private land and are for the snow season only. Maine and New York have none here: their clubs and parks keep the maps. In Michigan, Minnesota and Wisconsin the states’ and clubs’ trails are missing too. Grooming, snow depth and closures are not shown.',
      samples: [S('trailSnow')] }
  ];

  var store = {
    get: function (k) { try { return window.localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { window.localStorage.setItem(k, v); } catch (e) { /* private mode */ } }
  };
  GROUPS.forEach(function (g) {
    var saved = store.get('layer:' + g.id);
    if (saved === '1') g.on = true;
    if (saved === '0') g.on = false;
  });
  // In the front page's window the map starts on topo, wider out: it loads fast and shows what the site covers.
  var base = !EMBED && store.get('base') === 'sat' ? 'sat' : 'topo';

  function $(id) { return document.getElementById(id); }

  if (!window.maplibregl) {
    showToast('The map could not load. Check your signal and reload the page.', true);
    return;
  }

  var map = new maplibregl.Map({
    container: 'map',
    // MapLibre keeps a separate cache for each source. Limit only the tiles
    // outside the view so a long pan does not retain several screens per layer.
    maxTileCacheSize: 8,
    center: TOWN,
    zoom: EMBED ? 11 : 13,
    minZoom: 8,
    maxZoom: 19,
    maxBounds: AREA,
    hash: false,   // a position in the address bar could give away the visitor's location in a shared link
    attributionControl: false,
    dragRotate: false,
    pitchWithRotate: false,
    style: {
      version: 8,
      glyphs: new URL('vendor/fonts/', window.location.href).href + '{fontstack}/{range}.pbf',
      sources: {
        topo: {
          type: 'raster', tiles: [TOPO], tileSize: 256, maxzoom: 16,
          attribution: 'Topo: <a href="https://www.usgs.gov/programs/national-geospatial-program/national-map">USGS The National Map</a>'
        },
        // The state's 1 ft photo takes several seconds a piece; this quick, softer one shows until it arrives.
        satquick: { type: 'raster', tiles: [USGS_SAT], tileSize: 256, maxzoom: 16, attribution: 'USGS The National Map' },
        naip: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: IDAHO,
          attribution: 'California, Idaho, Montana, Nevada, Utah, Wyoming, Colorado, Arizona, New Mexico, South Dakota, North Dakota, Nebraska and Kansas imagery: USDA NAIP' },
        naip2: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: NEVADA,
          attribution: 'California, Idaho, Montana, Nevada, Utah, Wyoming, Colorado, Arizona, New Mexico, South Dakota, North Dakota, Nebraska and Kansas imagery: USDA NAIP' },
        naip3: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: WASHINGTON,
          attribution: 'Washington imagery: USDA NAIP' },
        naip4: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: NEWENGLAND,
          attribution: 'Maine, New Hampshire, New York and Vermont imagery: USDA NAIP' },
        naip5: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: EAST,
          attribution: 'West Virginia, Virginia, Kentucky, Maryland, Ohio, Pennsylvania, Tennessee and North Carolina imagery: USDA NAIP' },
        naip6: { type: 'raster', tiles: [NAIPS], tileSize: 512, minzoom: 12, maxzoom: 18, bounds: LAKES,
          attribution: 'Michigan, Minnesota and Wisconsin imagery: USDA NAIP' },
        ada: { type: 'raster', tiles: ['again://' + ADA], tileSize: 512, minzoom: 17, maxzoom: 20, bounds: [-116.52, 42.99, -115.97, 43.82],
          attribution: 'Ada County 2025, ACHD, GeoTerra, Inc.' },
        sat: {
          type: 'raster', tiles: [OSIP], tileSize: 512, maxzoom: 18, bounds: OREGON,
          attribution: 'Imagery: <a href="https://imagery.oregonexplorer.info/">Oregon Statewide Imagery Program 2024</a>'
        }
      },
      layers: [
        { id: 'bg', type: 'background', paint: { 'background-color': '#dfe6da' } },
        { id: 'topo', type: 'raster', source: 'topo', layout: { visibility: base === 'topo' ? 'visible' : 'none' } },
        { id: 'satquick', type: 'raster', source: 'satquick', layout: { visibility: base === 'sat' ? 'visible' : 'none' } },
        { id: 'naip', type: 'raster', source: 'naip', minzoom: 12, layout: { visibility: 'none' } },          // shown by askNaip()
        { id: 'naip2', type: 'raster', source: 'naip2', minzoom: 12, layout: { visibility: 'none' } },
        { id: 'naip3', type: 'raster', source: 'naip3', minzoom: 12, layout: { visibility: 'none' } },
        { id: 'naip4', type: 'raster', source: 'naip4', minzoom: 12, layout: { visibility: 'none' } },
        { id: 'naip5', type: 'raster', source: 'naip5', minzoom: 12, layout: { visibility: 'none' } },
        { id: 'naip6', type: 'raster', source: 'naip6', minzoom: 12, layout: { visibility: 'none' } },
        { id: 'ada', type: 'raster', source: 'ada', minzoom: 17, layout: { visibility: base === 'sat' ? 'visible' : 'none' } },
        { id: 'sat', type: 'raster', source: 'sat', layout: { visibility: base === 'sat' ? 'visible' : 'none' } }
      ]
    }
  });
  if (window.firstPaint) window.firstPaint.attach(map);
  map.touchZoomRotate.disableRotation();
  map.addControl(new maplibregl.AttributionControl({
    compact: true,
    customAttribution: ['<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap contributors</a>', '<a href="/sources" target="_blank">All sources</a>',
      'USFS, BLM, ODFW, Idaho Fish and Game, <a href="https://trails.idaho.gov/" target="_blank" rel="noopener">Idaho Parks and Recreation (trails.idaho.gov)</a>, Montana Fish, Wildlife & Parks, Montana State Library, Nevada Department of Wildlife, Oregon and Idaho counties']
  }), 'bottom-right');
  // The complete credits remain available from the information button.
  if (EMBED) map.once('idle', function () { window.parent.postMessage('mapwin-ready', window.location.origin); });
  if (window.innerWidth < 800) {
    var credits = document.querySelector('.maplibregl-ctrl-attrib');
    var intro = document.createElement('a');
    intro.className = 'credit-intro';
    intro.href = 'https://www.openstreetmap.org/copyright';
    intro.target = '_blank';
    intro.rel = 'noopener';
    intro.textContent = '© OpenStreetMap contributors';
    credits.parentNode.insertBefore(intro, credits);
    function foldCredits() {
      credits.classList.remove('maplibregl-compact-show');
      credits.removeAttribute('open');
    }
    foldCredits();
    map.once('styledata', foldCredits);
    function removeIntro() { intro.remove(); }
    map.once('render', function () { setTimeout(removeIntro, 5000); });
    map.once('click', removeIntro);
    map.once('dragstart', removeIntro);
    credits.addEventListener('click', removeIntro);
  }
  map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
  var scale = new maplibregl.ScaleControl({ unit: 'imperial', maxWidth: 110 });
  map.addControl(scale, 'bottom-left');
  var unitChoice = $('tool-units');
  var units = {
    metric: false,
    distance: function (metres, digits) {
      if (this.metric) return metres < 1000 ? Math.round(metres) + ' m' : (metres / 1000).toFixed(digits) + ' km';
      return (metres / 1609.344).toFixed(digits) + ' mi';
    },
    area: function (acres) {
      var value = this.metric ? acres * 0.40468564224 : acres;
      var label = this.metric ? 'ha' : 'acre';
      if (value < 1) return 'less than 1 ' + label;
      return Math.round(value).toLocaleString('en-US') + ' ' + label + (!this.metric && Math.round(value) !== 1 ? 's' : '');
    },
    height: function (metres) {
      return Math.round(this.metric ? metres : metres / 0.3048).toLocaleString('en-US') + (this.metric ? ' m' : ' ft');
    }
  };
  function setUnits(metric) {
    units.metric = metric;
    scale.setUnit(metric ? 'metric' : 'imperial');
    if (unitChoice) {
      unitChoice.setAttribute('aria-pressed', String(metric));
      unitChoice.querySelector('span').textContent = metric ? 'On' : 'Off';
    }
    document.querySelectorAll('.pop p, .hike-climb').forEach(function (p) { if (p.updateUnits) p.updateUnits(); });
    document.dispatchEvent(new Event('bcm:units'));
  }
  if (unitChoice) unitChoice.addEventListener('click', function () {
    setUnits(!units.metric);
    unitChoice.dataset.chosen = 'yes';
  });

  // ---- Overlay layers --------------------------------------------------------
  var groupLayers = {};
  GROUPS.forEach(function (g) { groupLayers[g.id] = []; });   // one list per switch, so a new layer cannot be forgotten
  var loaded = {}, failed = {};
  var SOURCES = { roads: ['roads_added'], mvum: ['mvum_roads', 'mvum_trails'], trails: ['trails'],
    land: ['land'], wilderness: ['wilderness'], water: ['creeks', 'lakes'], sites: ['sites'], lots: ['tax_lots'],
    hunting: ['hunt_units', 'hunt_areas'], burns: ['burns'], fires: [], closures: [], mines: ['mines'], snow: ['snow_trails'], ski: ['ski_runs', 'ski_lifts'],
    gates: ['gates'], springs: ['springs'], plss: ['plss', 'plss_towns'], steep: [], snowdepth: [], radar: [], airports: [], cell: ['cell'], buildings: ['buildings'], trees: [] };
  function markFailed(id, on) {
    var n = $('failed-' + id);
    if (n) n.hidden = !on;
  }

  var insertBefore;
  function add(group, layer) {
    layer.layout = layer.layout || {};
    map.addLayer(layer, insertBefore);
    groupLayers[group].push(layer.id);
  }
  // ---- Areas. The site covers several areas; each has its own layer files (layers/<area>/, listed in
  // layers/areas.json). A phone loads an area's files only when that area is on screen.
  var AREAS = null, areaGrid, held = {}, got = {}, wanted = {};
  var cells = null, directoryRequest = null, cellRequest = null, cellFailed = false;
  var directoryRetryAfter = 0;
  function readDirectory() {
    if (window.mapStart.readDirectory) return window.mapStart.readDirectory();
    return readJSON('layers/areas.json');
  }
  // The full directory is still used by Search and offline saves. If it
  // replaces a partial list, keep the same area objects for active requests.
  function completeDirectory(retry) {
    if (!cells) return Promise.resolve(AREAS);
    if (directoryRequest) return directoryRequest;
    if (retry) directoryRetryAfter = 0;
    if (Date.now() < directoryRetryAfter) {
      cellFailed = !!cellRequest;
      tellDetails();
      return Promise.resolve(null);
    }
    cellFailed = false;
    directoryRequest = readDirectory().then(function (list) {
      if (!Array.isArray(list)) throw new Error('Bad directory');
      var previous = areaGrid.byId;
      AREAS = list.map(function (a) {
        var current = previous.get(a.id);
        return current && JSON.stringify(current) === JSON.stringify(a) ? current : a;
      });
      cells = window.mapStart.cells = null;
      cellRequest = null;
      areaGrid = indexAreas(AREAS);
      fill();
      document.dispatchEvent(new CustomEvent('bcm:areas'));
      if (!find.hidden && !knownCenter) search();
      return AREAS;
    }).catch(function () {
      directoryRequest = null;
      directoryRetryAfter = Date.now() + 30000;
      cellFailed = !!cellRequest;
      tellDetails();
      if (!find.hidden && !readCoords(findBox.value.trim())) findNote.textContent = 'The full list did not load. Check your signal and try again.';
      return null;
    });
    return directoryRequest;
  }
  function cellUnknown(at) {
    return cells && cells.missing([at.lng, at.lat, at.lng, at.lat]).length > 0;
  }
  function retryDue() {
    return cellFailed && Date.now() >= directoryRetryAfter;
  }
  function loadVisibleCells() {
    if (!cells) return;
    var b = map.getPitch() || map.getBearing() ? flatBounds() : map.getBounds();
    var box = [b.getWest() - 0.05, b.getSouth() - 0.05, b.getEast() + 0.05, b.getNorth() + 0.05];
    var keys = cells.missing(box);
    if (!keys.length) {
      if (cellRequest !== 'coverage') {
        cellFailed = false;
        cellRequest = null;
      }
      return;
    }
    if (cellRequest === keys.join(',') && !retryDue()) return;
    cellFailed = false;
    var request = cellRequest = keys.join(',');
    if (keys.length > 12) {
      completeDirectory();
      return;
    }
    cells.load(keys, function (list) {
      // A pan can finish before the response. Keep every cell in the index,
      // even if it has left the view, so returning to it works without a refetch.
      if (!cells) return;
      AREAS = list;
      areaGrid = indexAreas(list);
      fill();
      document.dispatchEvent(new CustomEvent('bcm:areas'));
    }).catch(function () {
      if (cells && cellRequest === request) completeDirectory();
    });
  }
  // Coarse cells narrow the candidates only. The existing exact tests still
  // decide boundaries, zoom rules, tilted views and companion squares.
  function indexAreas(list) {
    var cells = new Map(), byId = new Map(), companions = new Map();
    function visit(box, fn) {
      var left = Math.floor(box[0] / 2), right = Math.floor(box[2] / 2);
      var bottom = Math.floor(box[1] / 2), top = Math.floor(box[3] / 2);
      for (var x = left; x <= right; x++) {
        for (var y = bottom; y <= top; y++) fn(x * 1000 + y);
      }
    }
    list.forEach(function (a, i) {
      byId.set(a.id, a);
      if (a.beside) {
        if (!companions.has(a.beside)) companions.set(a.beside, []);
        companions.get(a.beside).push(a);
      }
      visit(a.box, function (key) {
        if (!cells.has(key)) cells.set(key, []);
        cells.get(key).push(i);
      });
    });
    function query(box) {
      var found = new Set();
      visit(box, function (key) {
        var cell = cells.get(key);
        if (cell) cell.forEach(function (i) { found.add(i); });
      });
      return Array.from(found).sort(function (a, b) { return a - b; }).map(function (i) { return list[i]; });
    }
    return { query: query, byId: byId, companions: companions };
  }
  function atPoint(c) {
    return areaGrid ? areaGrid.query([c.lng, c.lat, c.lng, c.lat]) : [];
  }
  function src(name, tolerance) {
    if (!map.getSource(name)) {
      held[name] = { type: 'FeatureCollection', features: [] };
      map.addSource(name, { type: 'geojson', data: held[name], tolerance: tolerance || 0.5 });
    }
    wanted[name] = true;
    fill();
  }
  function groupOf(name) {
    return GROUPS.filter(function (g) { return SOURCES[g.id].indexOf(name) >= 0; })[0];
  }
  // An area that leans on a neighbour ("beside") leaves out what the neighbour draws, so the two load together.
  function inView(a) {
    // Keep a loaded neighbor through a short pan, but never fetch it just
    // because it falls inside the wider retention margin.
    return onScreen(a, null, true) || (areaGrid.companions.get(a.id) || []).some(function (o) {
      return onScreen(o, null, true);
    });
  }
  function flatBounds() {
    // MapLibre already knows the viewport size. Reading clientWidth here
    // would force layout after a panel or status message changes on a pan.
    var c = map.getCenter(), viewport = map.transform, world = 512 * Math.pow(2, map.getZoom());
    var r = map.getBearing() * Math.PI / 180, cos = Math.abs(Math.cos(r)), sin = Math.abs(Math.sin(r)), w = viewport.width, h = viewport.height;
    var lng = (w * cos + h * sin) / 2 / world * 360, lat = (w * sin + h * cos) / 2 / world * 360 * Math.cos(c.lat * Math.PI / 180);
    return new maplibregl.LngLatBounds([c.lng - lng, c.lat - lat], [c.lng + lng, c.lat + lat]);
  }
  function onScreen(a, view, retaining) {
    var b = view ? view.bounds : map.getBounds(), c = view ? view.center : map.getCenter(), x = a.box;
    // Tilted (3D), the view reaches far toward the horizon: count only the ground a flat map would show here,
    // so 3D never loads more areas than the flat map does.
    if (!view && (map.getPitch() > 0 || map.getBearing())) b = flatBounds();
    // Keep a small buffer for a pan, measured in screen space. A fixed
    // 0.05 degrees at close zoom can fetch a whole neighboring area offscreen.
    // Keep a small gap even when the fetch margin reaches its cap.
    var pad = retaining ? 0.06 : Math.min(0.05, 0.005 * Math.pow(2, 13 - map.getZoom()));
    var hit = x[0] < b.getEast() + pad && x[2] > b.getWest() - pad && x[1] < b.getNorth() + pad && x[3] > b.getSouth() - pad;
    // zoomed far out, only the area under the middle of the screen loads
    return hit && ((view ? view.zoom : map.getZoom()) >= 8.5 || under(a, c));
  }
  // Each area owns its west and south edge, so a point on a line between areas, or on a corner, is in one of them.
  function under(a, c) { return c.lng >= a.box[0] && c.lng < a.box[2] && c.lat >= a.box[1] && c.lat < a.box[3]; }
  function away(a, c) {                      // how far an area is from a spot, in degrees of latitude; 0 inside it
    var k = Math.cos(c.lat * Math.PI / 180);
    return Math.hypot(Math.max(a.box[0] - c.lng, 0, c.lng - a.box[2]) * k, Math.max(a.box[1] - c.lat, 0, c.lat - a.box[3]));
  }
  // A big screen zoomed out can touch more areas than it can hold: the nearest ones win (and a "beside" pair stays together).
  var AT_MOST = 16, seen = [];
  // Switzerland draws every path: up to 18 MB a square. Zoomed out, a phone would have to hold eight of them.
  var DENSE = 11;
  function dense(a, name) { return a.country === 'Switzerland' && (name === 'trails' || name === 'roads_added'); }
  function inReach(c) {
    var view = { center: c, zoom: map.getZoom(), bounds: map.getPitch() || map.getBearing() ? flatBounds() : map.getBounds() };
    var visible = new Set(), b = view.bounds;
    var candidates = view.zoom < 8.5 ? atPoint(c) :
      areaGrid.query([b.getWest() - 0.05, b.getSouth() - 0.05, b.getEast() + 0.05, b.getNorth() + 0.05]);
    candidates.forEach(function (a) {
      if (!onScreen(a, view)) return;
      visible.add(a);
      if (a.beside && areaGrid.byId.has(a.beside)) visible.add(areaGrid.byId.get(a.beside));
    });
    var all = Array.from(visible).sort(function (a, b) { return away(a, c) - away(b, c); }), first = all.slice(0, AT_MOST);
    return all.filter(function (a, i) { return i < AT_MOST || first.some(function (o) { return o.beside === a.id || a.beside === o.id; }); });
  }
  var sketched = false;      // Granite's quick first roads are drawn, the full file is not here yet
  var requests = new Map();  // One cancellation signal for the area while it is on screen.
  var parts = {}, redraw = {};      // parts[name][area] = features; a source shows the areas now held
  // Each area's file holds the whole of a shape that crosses its edge, so neighbours bring the same wilderness, and see-through
  // shades would add up. This tells whether two are the same: same properties, same shape. Worked out once a feature.
  var twins = new WeakMap();
  function twin(f) {
    var k = twins.get(f), n = 0, x = 0, y = 0;
    if (k) return k;
    (function walk(c) {
      if (typeof c[0] === 'number') { n++; x += c[0]; y += c[1]; return; }
      for (var i = 0; i < c.length; i++) walk(c[i]);
    })(f.geometry.coordinates);
    var at = f.geometry.coordinates;
    while (typeof at[0] !== 'number') at = at[0];
    k = f.geometry.type + n + '/' + at[0] + ',' + at[1] + '/' + x.toFixed(5) + ',' + y.toFixed(5) + JSON.stringify(f.properties).replace(/,?"src":"\w+"/, '');      // one of two neighbors may be older and not say who drew it
    twins.set(f, k);
    return k;
  }
  function show(name) {
    if (redraw[name]) return;
    redraw[name] = setTimeout(function () {
      redraw[name] = 0;
      var all = [];
      var ids = Object.keys(parts[name] || {}), first = new Map();
      ids.forEach(function (id) {
        all = all.concat(ids.length < 2 ? parts[name][id] : parts[name][id].filter(function (f) {
          var k = twin(f);
          if (!first.has(k)) first.set(k, id);
          return first.get(k) === id;
        }));
      });
      held[name] = { type: 'FeatureCollection', features: all };
      if (/^(trails|roads_added|mvum_roads|mvum_trails)$/.test(name)) document.dispatchEvent(new Event('bcm:held'));      // js/ride.js
      if (map.getSource(name)) map.getSource(name).setData(held[name]);
      if (name === 'trails' && !find.hidden && !findBox.value.trim() && browseBack.hidden && !findList.querySelector('[data-group="nearby"]') && document.activeElement === findBox) search();      // the trails came after Search was opened
    }, 60);
  }
  // The front page's window: until it is tapped only the light layers load, over the real base map. The first tap loads the rest,
  // once: closing the window and opening it again changes nothing. A note says so while they load, and stays if they fail:
  // roads that are missing must never look like there are none.
  var LIGHT = ['wilderness', 'sites', 'ski_runs', 'ski_lifts'], asleep = EMBED, note = null, areasLost = false;
  function wake() {
    if (!asleep || document.documentElement.classList.contains('embed-idle')) return;
    asleep = false;
    note = document.createElement('div');
    note.className = 'details-note';
    note.setAttribute('role', 'status');
    document.querySelector('.map-page').appendChild(note);
    if (AREAS) fill(); else { tellDetails(); if (ready) loadAreas(); }      // before the style is in, its handler asks
  }
  if (EMBED) new MutationObserver(wake).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  // A brief delay keeps fast loads from flashing a message over the map.
  var roadTimer;
  function roadStatus() {
    var line = $('road-status');
    if (!line) return;
    var loading = [], missing = [];
    GROUPS.forEach(function (g) {
      var names = SOURCES[g.id].filter(function (name) { return wanted[name]; });
      if (!SOURCES[g.id].length) return;
      var pending = names.some(function (name) {
        return seen.some(function (a) { return got[a.id + '/' + name] === 'asked'; });
      });
      var failure = names.length && failed[g.id];
      if (pending) loading.push(g.id);
      if (failure) missing.push(g.id);
      if (g.id === 'mvum' && $('mvum-note')) {
        var empty = seen.length && !cellRequest && !areasLost && !cellFailed && !failure && !pending &&
          seen.every(function (a) {
            return SOURCES.mvum.every(function (name) {
              return a.files.indexOf(name) < 0 || got[a.id + '/' + name] === 'here' &&
                parts[name] && parts[name][a.id] && !parts[name][a.id].length;
            });
          });
        var warning = empty ? 'No MVUM routes in these areas. Check the official map for open or closed routes.' : g.note;
        if ($('mvum-note').textContent !== warning) $('mvum-note').textContent = warning;
      }
      var status = $('failed-' + g.id);
      if (!status) return;
      status.hidden = !pending && !failure;
      status.classList.toggle('layer-loading', !failure);
      var message = failure ? 'Did not load. Switch off and on to try again.' : 'Loading…';
      if (status.textContent !== message) status.textContent = message;
    });
    var roads = loading.indexOf('roads') >= 0, trails = loading.indexOf('trails') >= 0;
    var message = '';
    if (areasLost || cellFailed && cellRequest) message = 'Map details did not load. ';
    else if (missing.length) message = 'Some layers failed to load. Check Layers.';
    else if (roads && trails) message = 'Loading roads and trails…';
    else if (trails) message = 'Loading trails…';
    else if (roads) message = 'Loading roads…';
    else if (cellRequest || loading.length || (!AREAS && (!ready || areasAsked))) message = 'Loading map layers…';
    if (!message || missing.length || areasLost || cellFailed && cellRequest) {
      clearTimeout(roadTimer);
      roadTimer = null;
      line.hidden = !message;
    } else if (line.hidden && !roadTimer) {
      roadTimer = setTimeout(function () {
        line.hidden = false;
        roadTimer = null;
      }, 450);
    }
    if (areasLost || cellFailed && cellRequest) {
      if (!line.querySelector('button')) {
        line.textContent = message;
        var retry = document.createElement('button');
        retry.type = 'button';
        retry.textContent = 'Try again';
        retry.onclick = retryDirectory;
        line.appendChild(retry);
      }
    } else if (line.textContent !== message) line.textContent = message;
  }
  function retryDirectory() {
    cellFailed = false;
    directoryRetryAfter = 0;
    cellRequest = null;
    if (AREAS) fill();
    else loadAreas();
  }
  function tellDetails() {
    roadStatus();
    if (!note) return;
    var keys = Object.keys(got), box = note;
    if (!areasLost && !cellFailed && (cellRequest || !AREAS || keys.some(function (k) { return got[k] === 'asked'; }) && !keys.some(function (k) { return got[k] === 'failed'; }))) {
      box.className = 'details-note';
      if (box.textContent !== 'Loading roads and trails…') box.textContent = 'Loading roads and trails…';
      return;
    }
    var lost = {};
    keys.forEach(function (k) { var g = got[k] === 'failed' && groupOf(k.split('/')[1]); if (g) lost[g.id] = g.label; });
    var ids = Object.keys(lost);
    if (!areasLost && !cellFailed && !ids.length) {         // all here: the note goes once they are drawn
      note = null;
      setTimeout(function () {
        var gone = function () { box.remove(); };
        map.once('idle', gone);
        setTimeout(gone, 4000);              // slow map pictures must not keep it
      }, 100);
      return;
    }
    box.className = 'details-note warn';
    box.textContent = (cellFailed || areasLost || lost.roads || lost.mvum || lost.trails ? 'Some roads or trails' : '"' + lost[ids[0]] + '"') + ' did not load, so the map is missing them. ';
    var again = document.createElement('button');
    again.type = 'button';
    again.textContent = 'Try again';
    again.addEventListener('click', function () {
      areasLost = false;
      if (cellFailed) retryDirectory();
      ids.forEach(function (id) { failed[id] = false; markFailed(id, false); });
      keys.forEach(function (k) { if (got[k] === 'failed') delete got[k]; });
      if (AREAS) fill(); else { tellDetails(); loadAreas(); }
    });
    box.appendChild(again);
  }
  var outsideFix;
  function nearestArea(point) {
    return AREAS.reduce(function (best, area) {
      if (area.beside) return best;
      return !best || away(area, point) < away(best, point) ? area : best;
    }, null);
  }
  function coverage(point) {
    var notice = $('coverage');
    if (!notice || !AREAS) return;
    if (point && cells) {
      notice.hidden = true;
      if (!cellRequest || retryDue()) {
        cellRequest = 'coverage';
        completeDirectory();
      }
      return;
    }
    if (cellRequest === 'coverage') {
      cellRequest = null;
      cellFailed = false;
    }
    var nearest = point && nearestArea(point);
    notice.hidden = !nearest;
    if (!nearest) return;
    var message = outsideFix ? 'No Trailcheat map at your location yet.' : 'No Trailcheat map here yet.';
    var status = notice.querySelector('span');
    if (status.textContent !== message) status.textContent = message;
    var button = $('nearest-area');
    button.textContent = 'Nearest map · ' + nearest.name;
    button.onclick = function () { outsideFix = null; goArea(nearest); };
  }
  map.on('movestart', function () { outsideFix = null; });
  function fill() {
    if (!AREAS) return;
    var c = map.getCenter(), tag = document.querySelector('.bar .area');
    loadVisibleCells();
    var here = atPoint(c).find(function (a) { return under(a, c); });
    // Border squares can include more than one state. Keep all applicable links.
    if (here && unitChoice && !unitChoice.dataset.chosen) {
      unitsFor(c);
    }
    var states = here && here.states || [];
    document.querySelectorAll('.tool-links [data-states]').forEach(function (item) {
      item.hidden = !item.dataset.states.split(' ').some(function (code) { return states.indexOf(code) >= 0; });
    });
    var hill = !here && SKI.filter(function (s) { return c.lng >= s.box[0] - 0.05 && c.lng <= s.box[2] + 0.05 && c.lat >= s.box[1] - 0.05 && c.lat <= s.box[3] + 0.05; })[0];      // a little past its edge: an open popup moves the map
    coverage(outsideFix || (!here && !hill ? c : null));
    if (tag && !here) {                      // no map area here: a ski area with only its 3D map, or nothing yet. Never the name of the place just left
      tag.textContent = tag.parentElement.title = hill ? hill.name : 'Pick a place';
      tag.parentElement.setAttribute('aria-label', 'Go to a place.' + (hill ? ' Current area: ' + hill.name : ''));
    }
    if (tag && here) {
      // Use the lead destination in the phone header. The directory keeps the full name.
      var compact = here.name.split(/, | and | \(/)[0].replace(/^The /, '');
      if (here.id === 'winom') compact = 'Winom-Frazier';
      if (compact === 'upper St. Joe') compact = 'Upper St. Joe';
      if (compact === 'Selway-Bitterroot Wilderness') compact = 'Selway-Bitterroot';
      tag.textContent = window.matchMedia('(max-width: 699px)').matches ? compact : here.name;
      tag.parentElement.title = here.name;
      tag.parentElement.setAttribute('aria-label', 'Go to a place. Current area: ' + here.name);
    }
    seen = inReach(c);
    // Release only areas that were actually in use. A distant jump must not
    // leave their downloads competing with the new view on a slow connection.
    var retained = Array.from(requests.keys()).filter(function (a) {
      return seen.indexOf(a) < 0 && areaGrid.byId.get(a.id) === a && inView(a);
    }).sort(function (a, b) { return away(a, c) - away(b, c); });
    var keep = new Set(seen);
    retained.forEach(function (a) {
      if (keep.size < AT_MOST) keep.add(a);
    });
    requests.forEach(function (controller, a) {
      if (keep.has(a)) return;
      controller.abort();
      requests.delete(a);
      a.files.forEach(function (name) {
        delete got[a.id + '/' + name];
        if (!parts[name] || !parts[name][a.id]) {
          if (sketched && name === 'roads_added') { sketched = false; show(name); }      // the quick first roads go with their area
          return;
        }
        delete parts[name][a.id];
        show(name);
      });
    });
    // Let roads start before the two heaviest competing downloads. Recheck
    // the current view on success, failure or when roads are switched off.
    var first = seen[0];
    var roadsFirst = first && wanted.roads_added && first.files.indexOf('roads_added') >= 0 &&
      !asleep && (!got[first.id + '/roads_added'] || got[first.id + '/roads_added'] === 'asked');
    seen.forEach(function (a) {
      Object.keys(wanted).forEach(function (name) {
        if (roadsFirst && (name === 'tax_lots' || name === 'creeks')) return;
        var key = a.id + '/' + name;
        if (got[key] || a.files.indexOf(name) < 0) return;
        if (asleep && LIGHT.indexOf(name) < 0) return;
        if (name === 'tax_lots' && map.getZoom() < 11.5) return;   // the biggest file, and drawn only close in
        if (dense(a, name) && map.getZoom() < DENSE) return;       // js/abroad.js says so on the map
        if (name === 'buildings' && (!(window.BCM.view3d && window.BCM.view3d.on()) || map.getZoom() < 11.5)) return;   // not needed on the flat map or from far out
        got[key] = 'asked';
        if (!requests.has(a)) requests.set(a, new AbortController());
        var signal = requests.get(a).signal;
        var known = name === 'sites' && window.MEDICAL ? MEDICAL.ready(readJSON) : null;      // side by side, so the badges hardly wait
        readLayer(a, name, signal)
          .then(function (d) { return known ? known.then(function () { return d; }) : d; })
          .then(function (d) {
            if (signal.aborted) return;
            if (!wanted[name] || !inView(a)) { delete got[key]; return; }   // switched off or left while loading
            got[key] = 'here';
            if (/^(mvum_|trails$|roads_added$)/.test(name)) d.features.forEach(function (f) { VEHICLES.barred(f.properties); });      // both once, as the file arrives, and barred() before
            if (name.indexOf('mvum') === 0) d.features.forEach(function (f) { VEHICLES.settle(f.properties); });      // once, as the file arrives: colors, popup, filters and saved files agree (js/vehicles.js)
            if (name === 'sites' && window.MEDICAL) d.features = (MEDICAL.late(function () { if (got[key] === 'here') { delete got[key]; fill(); } }), MEDICAL.sites(d.features));      // no red cross for a spa, a dentist or a vet (js/medical.js)
            if (/^(mvum_|trails$|roads_added$)/.test(name)) d.features.forEach(function (f) { VEHICLES.stamp(name, f.properties); });      // last: the number of its record, for "What are you driving?"
            (parts[name] = parts[name] || {})[a.id] = d.features;
            show(name);
          })
          .catch(function () {
            if (signal.aborted) return;
            got[key] = 'failed';            // not asked for again until the switch is turned off and on
            var g = groupOf(name);
            if (!g || failed[g.id]) return;
            failed[g.id] = true;
            markFailed(g.id, true);
            if (!note && g.id !== 'roads') showToast('"' + g.label + '" did not load, so the map is missing it. Open Layers, switch it off and on to try again.', true);
          })
          .then(function () {
            if (signal.aborted) return;
            if (roadsFirst && name === 'roads_added') fill();
            else tellDetails();
          });
      });
    });
    tellDetails();
  }
  // Count a stalled body as a failed transfer, not an empty layer. A slow stream
  // can keep going. Retry once, unless the visitor has left the area.
  async function readJSON(url, signal) {
    for (var attempt = 0; attempt < 2; attempt++) {
      if (signal && signal.aborted) throw new Error('Area left view');
      var stop = new AbortController(), timer;
      function cancel() { stop.abort(); }
      function progress() {
        clearTimeout(timer);
        timer = setTimeout(cancel, 15000);
      }
      if (signal) signal.addEventListener('abort', cancel);
      progress();
      try {
        var response = await fetch(url, { cache: attempt ? 'force-cache' : 'no-cache', signal: stop.signal });
        if (!response.ok || response.headers.get('X-No-Signal')) throw new Error('List unavailable');
        if (!response.body || !response.body.getReader) return await response.json();
        var reader = response.body.getReader(), decoder = new TextDecoder(), text = '';
        for (;;) {
          var part = await reader.read();
          if (part.done) break;
          if (part.value.length) progress();
          text += decoder.decode(part.value, { stream: true });
        }
        return JSON.parse(text + decoder.decode());
      } catch (error) {
        if (attempt || signal && signal.aborted) throw error;
      } finally {
        clearTimeout(timer);
        if (signal) signal.removeEventListener('abort', cancel);
      }
    }
  }
  function readLayer(a, name, signal) {
    function original() {
      return readJSON(layerFile(a, name), signal).then(function (d) {
        if (!d || !Array.isArray(d.features)) throw new Error('Bad layer');
        return d;
      });
    }
    if (!window.unpackLayer || !a.packed || a.packed.indexOf(name) < 0 || !a.packHashes || !a.packHashes[name]) return original();
    var start = window.mapStart;
    var first = name === 'roads_added' && a.id === 'granite' && a.firstRoads === a.packHashes[name] &&
      start.roads && start.url === layerFile(a, name + '.first.pack');
    // Both requests spend the same first-byte budget. A stalled preview must
    // leave no second wait before the original GeoJSON can start.
    var early = start && start.roads && (first || start.url === layerFile(a, name + '.pack'));
    var deadline = (early && start.roadStarted || performance.now()) + 8000;
    var prepared = first && start.preview;
    if (prepared) {
      start.preview = null;
      start.roads = null;
    }
    var preview = first ? (prepared || packText(start.url, deadline, true, signal).then(function (text) {
      return window.unpackLayer(text, a.id + '/roads_added.first', a.firstRoads);
    })).then(function (data) {
      if (!data) return;
      // Draw only. The full source remains authoritative for taps, search and export.
      if (!(signal && signal.aborted) && wanted.roads_added && inView(a) && got[a.id + '/roads_added'] === 'asked') {
        var beside = Object.keys(parts.roads_added || {}).reduce(function (all, id) { return id === a.id ? all : all.concat(parts.roads_added[id]); }, []);
        map.getSource('roads_added').setData({ type: 'FeatureCollection', features: data.features.concat(beside) });
        sketched = true;
      }
    }).catch(function () { /* A missing preview must never block the full roads. */ }) : Promise.resolve();
    return preview.then(function () { return packText(layerFile(a, name + '.pack'), deadline, false, signal); }).then(function (text) {
      return window.unpackLayer(text, a.id + '/' + name, a.packHashes[name]);
    }).catch(function () { return original(); }).catch(function (e) { if (first && !(signal && signal.aborted)) show(name); throw e; });      // nothing came: the preview goes too
  }
  // Headers alone do not mean the body is moving. Once it starts, allow a slow download.
  async function packText(url, deadline, preview, signal) {
    if (signal && signal.aborted) throw new Error('Area left view');
    var remaining = deadline - performance.now();
    if (remaining <= 0) {
      if (window.mapStart && window.mapStart.url === url && window.mapStart.roads) {
        window.mapStart.stop();
        window.mapStart.roads = null;
      }
      throw new Error('Slow pack');
    }
    var controller = new AbortController();
    function cancel() { controller.abort(); }
    if (signal) signal.addEventListener('abort', cancel);
    var timer = setTimeout(cancel, remaining);
    var late = new Promise(function (_, no) { controller.signal.addEventListener('abort', function () { if (early) start.stop(); no(new Error('Slow pack')); }); });
    late.catch(function () {});
    var start = window.mapStart, early = start && start.url === url ? start.roads : null;     // js/map-start.js may have asked already
    if (early) start.roads = null;
    try {
      var response = (early && await Promise.race([early, late])) || await fetch(url, { cache: 'no-cache', signal: controller.signal });
      if (!response.ok || !response.body || response.headers.get('X-No-Signal')) throw new Error('No pack');
      var reader = response.body.getReader(), decoder = new TextDecoder(), text = '';
      for (;;) {
        var part = await (timer ? Promise.race([reader.read(), late]) : reader.read());
        if (part.done) return text + decoder.decode();
        if (!preview && timer && part.value.length) {
          clearTimeout(timer);
          timer = null;
        }
        text += decoder.decode(part.value, { stream: true });
      }
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', cancel);
    }
  }
  window.addEventListener('online', function () {
    Object.keys(got).forEach(function (k) { if (got[k] === 'failed') delete got[k]; });
    Object.keys(failed).forEach(function (id) { if (failed[id]) { failed[id] = false; markFailed(id, false); } });
    directoryRetryAfter = 0;
    if (cellFailed || areasLost) retryDirectory();
    else if (AREAS) fill();
  });
  var areasAsked = false;                    // the start of the map and Search can both ask: one answer only
  function loadAreas() {
    if (areasAsked) return;
    areasAsked = true;
    areasLost = false;
    roadStatus();
    var start = window.mapStart, areas = start.areas;
    start.claimed = true;
    start.areas = null;
    Promise.resolve(areas).then(function (list) {
      return areas ? list : readDirectory();
    })
      .then(function (d) {
        if (!Array.isArray(d)) throw new Error('Directory unavailable');
        AREAS = d;
        cells = start.cells || null;
        areaGrid = indexAreas(d);
        if (!find.hidden && !knownCenter) search();             // Search was opened first: its list of areas can show now
        GROUPS.forEach(function (g) {        // no area has this layer yet: no switch for it
          if (!SOURCES[g.id].length) return;
          var some = SOURCES[g.id].some(function (n) {
            return cells ? cells.files.indexOf(n) >= 0 : d.some(function (a) { return a.files.indexOf(n) >= 0; });
          });
          var sec = $('sec-' + g.id);
          if (sec) sec.hidden = !some;
        });
        // Resolve direct links before requesting the default town's layers.
        var go = /^#go=([a-z0-9-]+)$/.exec(window.location.hash);
        var destination = go && (d.find(function (a) { return a.id === go[1]; }) || d.find(function (a) { return a.was && a.was.indexOf(go[1]) >= 0; }));      // "was": the square that held the same ground (cimadome, now jean)
        var resort = go && SKI.find(function (s) { return s.id === go[1]; });
        if (resort) goSki(resort, true);
        else if (go && BACKCOUNTRY.some(function (b) { return b.id === go[1]; })) goBackcountry(BACKCOUNTRY.find(function (b) { return b.id === go[1]; }), true);
        else if (destination) goArea(destination, true);
        else if (go && window.BCM.airports) window.BCM.airports.link(go[1]);
        else if (go) window.BCM.airportLink = go[1];                   // js/airports.js is not here yet: it takes the link when it is
        fill();
        document.dispatchEvent(new CustomEvent('bcm:areas'));          // js/ski.js: now it is known which ski areas are drawn here
        if (go) {
          window.history.replaceState(null, '', window.location.pathname + window.location.search);
        }
      })
      .catch(function () {
        areasAsked = false;
        areasLost = true;
        tellDetails();
        if (note) return;
        showToast('The map layers did not load. Check your signal and reload the page.', true);
      });
  }
  function label(extra) {
    var out = { 'text-font': FONT, 'text-size': 11, 'symbol-placement': 'line', 'text-offset': [0, 0.9],
      'text-max-angle': 35, 'symbol-spacing': 320, 'text-letter-spacing': 0.02 };
    Object.keys(extra).forEach(function (k) { out[k] = extra[k]; });
    return out;
  }
  var ROUND = { 'line-cap': 'round', 'line-join': 'round' };

  // Roads turn see-through up close, so the road in the photo shows under the line.
  var SEE = ['interpolate', ['linear'], ['zoom'], 13, 1, 15, 0.45];
  var SEE_DASH = ['interpolate', ['linear'], ['zoom'], 13, 1, 15, 0.65];

  var builders = {
    lots: function () {
      src('tax_lots');
      add('lots', { id: 'lots-fill', type: 'fill', source: 'tax_lots', minzoom: 12,
        paint: { 'fill-color': '#ffc400', 'fill-opacity': ['case', ['==', ['get', 'private'], true], 0.07, 0] } });
      // a thin line on a pale edge, so it shows on dark forest and on pale ground alike
      add('lots', { id: 'lots-edge', type: 'line', source: 'tax_lots', minzoom: 13,
        paint: { 'line-color': '#fff', 'line-opacity': 0.7,
          'line-width': ['interpolate', ['linear'], ['zoom'], 13, 1, 15, 2.2, 18, 3.4] } });
      add('lots', { id: 'lots-line', type: 'line', source: 'tax_lots', minzoom: 12,
        paint: { 'line-color': L.lotPrivate,
          'line-width': ['interpolate', ['linear'], ['zoom'], 12, 0.4, 15, 0.9, 18, 1.6] } });
    },
    water: function () {
      src('creeks'); src('lakes');
      var blue = { 'text-color': '#0b4f7a', 'text-halo-color': 'rgba(255,255,255,0.92)', 'text-halo-width': 1.6 };
      add('water', { id: 'lakes-fill', type: 'fill', source: 'lakes',
        paint: { 'fill-color': L.creek, 'fill-opacity': 0.3, 'fill-outline-color': L.lake } });
      add('water', { id: 'creeks-line', type: 'line', source: 'creeks', layout: ROUND, minzoom: 10,
        paint: { 'line-color': L.creek, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 0.8, 14, 1.8, 18, 3] } });
      add('water', { id: 'creeks-label', type: 'symbol', source: 'creeks', minzoom: 12.5, filter: ['has', 'name'],
        layout: label({ 'text-field': ['get', 'name'], 'text-font': FONT, 'symbol-spacing': 420 }), paint: blue });
      add('water', { id: 'lakes-label', type: 'symbol', source: 'lakes', minzoom: 10.5, filter: ['has', 'name'],
        layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 12 }, paint: blue });
    },
    sites: function () {
      src('sites');
      SITES.forEach(function (k) {
        if (map.hasImage(k)) return;
        var c = badge(k, 52);
        map.addImage(k, c.getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
      });
      // Switzerland has thousands of huts, stations and parking areas: they come in one kind after the other, the closer the map is
      add('sites', { id: 'sites-icon', type: 'symbol', source: 'sites', minzoom: 8,
        filter: ['>=', ['zoom'], ['match', ['get', 'icon'], 'siteHut', ['case', ['==', ['get', 'what'], 'Mountain hut'], 10, 13], 'siteLift', 12, 'siteParking', 13, 0]],
        layout: { 'icon-image': ['get', 'icon'],
          'icon-allow-overlap': ['step', ['zoom'], false, 11.5, true],
          'icon-padding': ['interpolate', ['linear'], ['zoom'], 8, 9, 11.5, 2],
          'icon-size': ['interpolate', ['linear'], ['zoom'], 8, 0.6, 12, 1],
          'text-field': ['step', ['zoom'], '', 11.5, ['get', 'name']], 'text-font': FONT, 'text-size': 11.5,
          'text-offset': [0, 1.3], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 9 },
        paint: { 'text-color': '#1c1917', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    },
    land: function () {
      // forest, BLM, state, anything else federal: one color each, light enough for the photo to show
      var by = function (forest, blm, state, crown, park, local, unknown, tribal, military, other) {
        return ['match', ['get', 'kind'], 'National forest', forest, 'BLM land', blm,
          'State land', state, 'State park', state, 'State wildlife area', state, 'Local government land', state, 'Crown land', crown, 'Provincial park', park, 'Provincial park, no staff or services', park, 'Conservation reserve', park, 'Conservation area or local forest', local, 'Nature reserve or forest, owner not on record', unknown, 'Private reserve, open with a pass', unknown,
          'Tribal land', tribal, 'First Nation land', tribal, 'Military land', military, other];
      };
      // BLM Idaho's records also say where land is private: kept so a tap can say so, never shaded
      // 'No data': past the Swiss border, or Ontario's
      var shown = function (v) { return ['case', ['in', ['get', 'kind'], ['literal', ['Private land', 'No data']]], 0, v]; };
      add('land', { id: 'pub-fill', type: 'fill', source: 'land',
        paint: { 'fill-color': by(L.landForest, L.landBLM, L.landState, L.landCrown, L.landProvPark, L.landLocal, L.landUnknown, L.landTribal, L.landMilitary, L.landOther),
          'fill-opacity': shown(by(0.16, 0.24, 0.24, 0.2, 0.24, 0.24, 0.3, 0.3, 0.34, 0.24)),
          'fill-antialias': false } });      // the records come in square-mile pieces: no outlines, or they draw a grid
    },
    hunting: function () {
      src('hunt_units', 0.4); src('hunt_areas');      // under half a pixel: Oregon's unit lines may not be altered
      // far: Wyoming's units and access areas may not be used closer than 1:100,000, about zoom 11 (tools/wyoming.py)
      var wide = function (v) { return ['step', ['zoom'], v, 11, ['case', ['==', ['get', 'far'], true], 0, v]]; };
      var kind = function (travel, access) { return ['match', ['get', 'kind'], 'travel', travel, access]; };
      // not drawn: it tells a tap which unit the spot is in
      add('hunting', { id: 'hunt-fill', type: 'fill', source: 'hunt_units', paint: { 'fill-opacity': 0 } });
      add('hunting', { id: 'hunt-areas-fill', type: 'fill', source: 'hunt_areas',
        paint: { 'fill-color': kind(L.huntTravel, L.huntAccess), 'fill-opacity': wide(kind(0.2, 0.24)) } });
      add('hunting', { id: 'hunt-areas-line', type: 'line', source: 'hunt_areas', layout: ROUND,
        paint: { 'line-color': kind(L.huntTravel, L.huntAccess), 'line-opacity': wide(1), 'line-width': 1.5 } });
      add('hunting', { id: 'hunt-case', type: 'line', source: 'hunt_units', layout: ROUND,
        paint: { 'line-color': '#2b2118', 'line-opacity': wide(0.75), 'line-width': 5 } });
      add('hunting', { id: 'hunt-line', type: 'line', source: 'hunt_units', layout: ROUND,
        paint: { 'line-color': L.huntUnit, 'line-opacity': wide(1), 'line-width': 3, 'line-dasharray': [2.6, 1.5] } });
      add('hunting', { id: 'hunt-label', type: 'symbol', source: 'hunt_units', minzoom: 8,
        layout: label({ 'text-field': ['case', ['in', ' elk management unit', ['get', 'name']],      // Montana: hunting districts
          ['concat', ['slice', ['get', 'name'], 0, ['index-of', ' elk management unit', ['get', 'name']]], ' hunting district ', ['to-string', ['get', 'num']]],
          ['has', 'num'], ['concat', ['get', 'name'], ' unit ', ['to-string', ['get', 'num']]], ['get', 'name']],
          'text-size': 12.5, 'symbol-spacing': 520, 'text-offset': [0, 1.1] }),
        paint: { 'text-color': '#4a044e', 'text-opacity': wide(1), 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.8 } });
    },
    burns: function () {
      src('burns');
      add('burns', { id: 'burns-fill', type: 'fill', source: 'burns',
        paint: { 'fill-color': L.burn, 'fill-opacity': 0.3 } });
      add('burns', { id: 'burns-line', type: 'line', source: 'burns', layout: ROUND,
        paint: { 'line-color': L.burn, 'line-width': 1.5 } });
      add('burns', { id: 'burns-label', type: 'symbol', source: 'burns', minzoom: 9.5,
        layout: { 'text-field': ['concat', ['get', 'name'], ' fire ', ['to-string', ['get', 'year']]], 'text-font': FONT,
          'text-size': 11.5, 'text-max-width': 8 },
        paint: { 'text-color': '#431407', 'text-halo-color': 'rgba(255,255,255,0.92)', 'text-halo-width': 1.6 } });
    },
    mines: function () {
      src('mines');
      if (!map.hasImage('mine')) {
        var c = badge('mine', 52);
        map.addImage('mine', c.getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
      }
      add('mines', { id: 'mines-icon', type: 'symbol', source: 'mines', minzoom: 9.5,
        layout: { 'icon-image': 'mine', 'icon-allow-overlap': true,
          'icon-size': ['interpolate', ['linear'], ['zoom'], 9.5, 0.35, 13, 0.7],
          'text-field': ['step', ['zoom'], '', 13, ['coalesce', ['get', 'name'], '']], 'text-font': FONT, 'text-size': 10.5,
          'text-offset': [0, 1], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 8 },
        paint: { 'text-color': '#1c1917', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    },
    steep: function () {
      if (!map.getSource('steep')) {
        map.addSource('steep', { type: 'raster', tiles: [STEEP], tileSize: 512, minzoom: 11, maxzoom: 16, bounds: AMERICA, attribution: 'Steepness: USGS 3DEP' });
      }
      add('steep', { id: 'steep-pic', type: 'raster', source: 'steep', minzoom: 11, paint: { 'raster-opacity': 0.5 } });
    },
    snowdepth: function () {
      if (!map.getSource('snowdepth')) {
        map.addSource('snowdepth', { type: 'raster', tiles: ['again://' + SNOWDEPTH], tileSize: 512, maxzoom: 10, bounds: AMERICA, attribution: 'Snow depth: NOAA' });
      }
      add('snowdepth', { id: 'snowdepth-pic', type: 'raster', source: 'snowdepth', paint: { 'raster-opacity': 0.6 } });
    },
    // Only a place in the drawing order: js/radar.js puts the pictures, one layer for each moment, right under it.
    radar: function () { add('radar', { id: 'radar-anchor', type: 'background', paint: { 'background-opacity': 0 } }); },
    closures: function () { add('closures', { id: 'shut-anchor', type: 'background', paint: { 'background-opacity': 0 } }); },      // js/closures.js draws under it
    fires: function () { add('fires', { id: 'fires-anchor', type: 'background', paint: { 'background-opacity': 0 } }); },      // js/fires.js draws around it
    cell: function () {
      src('cell', 0.2);
      add('cell', { id: 'cell-fill', type: 'fill', source: 'cell', paint: { 'fill-antialias': false } });
      cellShow();
    },
    // Drawn only in 3D: js/map3d.js opens and shuts the zoom range (seen from straight above they would hide the photo).
    // The slabs of a roof must keep their common middle, so nothing may be simplified away: tolerance near zero.
    buildings: function () {
      src('buildings', 0.01);
      var on3d = !!(window.BCM.view3d && window.BCM.view3d.on());
      add('buildings', { id: 'buildings-3d', type: 'fill-extrusion', source: 'buildings', minzoom: on3d ? 13 : 24, paint: {
        'fill-extrusion-color': ['case', ['==', ['get', 'c'], 'wall'], L.building, ['get', 'c']],
        'fill-extrusion-base': ['get', 'b'], 'fill-extrusion-height': ['get', 'h'], 'fill-extrusion-vertical-gradient': false } });
      map.setLight({ anchor: 'map', position: [1.5, 200, 35], intensity: 0.14 });      // soft, or the steps of a pitched roof show as stripes
    },
    trees: function () {},                     // js/ski3d.js draws them
    airports: function () {                    // js/airports.js brings the data: every badge at once, a terminal only when it is on screen
      ['airports', 'airport_shapes', 'airport_spots'].forEach(function (s) {
        map.addSource(s, { type: 'geojson', data: { type: 'FeatureCollection', features: [] }, tolerance: 0.1 });
      });
      ['airport', 'airGate', 'airSecurity', 'airBags', 'airToilet', 'airFood', 'airParking', 'airRental', 'airCurb'].forEach(function (k) {
        map.addImage(k, badge(k, 52).getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
      });
      var dark = { 'text-color': '#1c1917', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 };
      var inside = ['in', ['get', 'icon'], ['literal', ['airToilet', 'airFood']]];
      function spots(id, from, filter, size, named, words) {
        add('airports', { id: id, type: 'symbol', source: 'airport_spots', minzoom: from, filter: filter,
          layout: { 'icon-image': ['get', 'icon'], 'icon-allow-overlap': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], from, size * 0.65, 18, size],
            'text-field': ['step', ['zoom'], '', named, words], 'text-font': FONT, 'text-size': 11.5,
            'text-variable-anchor': ['top', 'bottom', 'left', 'right'], 'text-radial-offset': 0.9, 'text-optional': true, 'text-max-width': 9 }, paint: dark });
      }
      // Floors lie on top of each other here: a floor that is on record stands in the label too.
      var words = ['concat', ['coalesce', ['get', 'name'], ''], ['case', ['has', 'level'], ['concat', ['case', ['has', 'name'], '\n', ''], 'level ', ['get', 'level']], '']];
      add('airports', { id: 'air-terminal', type: 'fill', source: 'airport_shapes', minzoom: 12, paint: { 'fill-color': '#608cc8', 'fill-opacity': 0.35 } });
      add('airports', { id: 'air-edge', type: 'line', source: 'airport_shapes', minzoom: 12, paint: { 'line-color': L.airTerminal, 'line-width': 2 } });
      spots('air-inside', 16, inside, 0.75, 17, words);        // names start at whole zooms: the map library lays letters out once a zoom
      spots('air-spots', 14.5, ['all', ['!', inside], ['!=', ['get', 'icon'], 'airGate']], 0.95, 16, words);
      spots('air-gates', 14.5, ['==', ['get', 'icon'], 'airGate'], 0.6, 15, ['get', 'name']);
      add('airports', { id: 'air-names', type: 'symbol', source: 'airport_shapes', minzoom: 14.5, filter: ['has', 'name'],
        layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 13, 'text-max-width': 9 },
        paint: { 'text-color': L.airTerminal, 'text-halo-color': 'rgba(255,255,255,0.97)', 'text-halo-width': 2 } });
      add('airports', { id: 'airport-icon', type: 'symbol', source: 'airports', maxzoom: 14.5,
        layout: { 'icon-image': 'airport', 'icon-allow-overlap': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], 8, 0.8, 12, 1.1],
          'text-field': ['step', ['zoom'], ['get', 'code'], 10, ['get', 'name']], 'text-font': FONT, 'text-size': 12, 'text-offset': [0, 1.3], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 10 },
        paint: { 'text-color': L.airport, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.8 } });
    },
    gates: function () { points('gates', 'gate', 11.5); },
    springs: function () { points('springs', 'spring', 11); },
    plss: function () {
      src('plss'); src('plss_towns');
      var ink = { 'text-color': '#4a2511', 'text-halo-color': 'rgba(255,255,255,0.9)', 'text-halo-width': 1.6 };
      add('plss', { id: 'plss-fill', type: 'fill', source: 'plss', minzoom: 10.5, paint: { 'fill-opacity': 0 } });   // answers taps
      add('plss', { id: 'plss-case', type: 'line', source: 'plss', minzoom: 10.5, paint: { 'line-color': '#4a2511', 'line-opacity': 0.7, 'line-width': 2.6 } });
      add('plss', { id: 'plss-line', type: 'line', source: 'plss', minzoom: 10.5, paint: { 'line-color': L.section, 'line-width': 1.2 } });
      add('plss', { id: 'town-case', type: 'line', source: 'plss_towns', paint: { 'line-color': '#4a2511', 'line-opacity': 0.8, 'line-width': 4 } });
      add('plss', { id: 'town-line', type: 'line', source: 'plss_towns', paint: { 'line-color': L.section, 'line-width': 2.2 } });
      add('plss', { id: 'plss-label', type: 'symbol', source: 'plss', minzoom: 11.5,
        layout: { 'text-field': ['step', ['zoom'], ['get', 'label'], 13, ['concat', ['get', 'label'], '\n', ['get', 'town']]],
          'text-font': FONT, 'text-size': 11.5 }, paint: ink });
      add('plss', { id: 'town-label', type: 'symbol', source: 'plss_towns', maxzoom: 11.5,
        layout: { 'text-field': ['get', 'label'], 'text-font': FONT, 'text-size': 12 }, paint: ink });
    },
    snow: function () {
      src('snow_trails');
      var w = ['interpolate', ['linear'], ['zoom'], 9, 1.4, 13, 2.8, 17, 4.4];
      add('snow', { id: 'snow-back', type: 'line', source: 'snow_trails', layout: ROUND,
        paint: { 'line-color': '#fff', 'line-opacity': 0.8, 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 3, 13, 5.6, 17, 8.8] } });
      add('snow', { id: 'snow-line', type: 'line', source: 'snow_trails', layout: ROUND,
        paint: { 'line-color': L.trailSnow, 'line-width': w, 'line-dasharray': [2.6, 1.5] } });
      add('snow', { id: 'snow-label', type: 'symbol', source: 'snow_trails', minzoom: 11.5, filter: ['has', 'name'],
        layout: label({ 'text-field': ['get', 'name'] }),
        paint: { 'text-color': '#1e3a8a', 'text-halo-color': 'rgba(255,255,255,0.92)', 'text-halo-width': 1.6 } });
    },
    ski: function () {
      src('ski_runs'); src('ski_lifts');
      var w = function (k) { return ['interpolate', ['linear'], ['zoom'], 10, 0.8 * k, 13, 2.2 * k, 17, 4.4 * k]; };
      add('ski', { id: 'ski-case', type: 'line', source: 'ski_runs', minzoom: 10, layout: ROUND,
        paint: { 'line-color': ['match', ['get', 'color'], 'expert', '#2b2118', '#ffffff'], 'line-opacity': 0.85, 'line-width': w(1.8) } });
      add('ski', { id: 'ski-runs', type: 'line', source: 'ski_runs', minzoom: 10, layout: ROUND,
        paint: { 'line-color': ['match', ['get', 'color'], 'green', L.skiEasy, 'blue', L.skiMore, 'expert', L.skiExpert, L.skiMost], 'line-width': w(1) } });
      add('ski', { id: 'ski-lift-case', type: 'line', source: 'ski_lifts', minzoom: 10, paint: { 'line-color': '#fff', 'line-opacity': 0.9, 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 3.5, 12, 7] } });
      add('ski', { id: 'ski-lifts', type: 'line', source: 'ski_lifts', minzoom: 10, paint: { 'line-color': ['match', ['get', 'src'], 'CH', L.lift, L.skiLift], 'line-width': ['interpolate', ['linear'], ['zoom'], 10, 2, 12, 4] } });          // a lift: a plain red line of one width, with chairs on it; a run has arrows that point downhill
      ['light', 'dark'].forEach(function (k) {
        if (map.hasImage('run-' + k)) return;
        var c = document.createElement('canvas'), g = c.getContext('2d');
        c.width = c.height = 40;
        g.beginPath(); g.moveTo(35, 20); g.lineTo(8, 6); g.lineTo(15, 20); g.lineTo(8, 34); g.closePath(); g.lineJoin = 'round';
        g.strokeStyle = k === 'light' ? '#1c1917' : '#fff'; g.lineWidth = 5; g.stroke();
        g.fillStyle = k === 'light' ? '#fff' : '#1c1917'; g.fill();
        map.addImage('run-' + k, g.getImageData(0, 0, 40, 40), { pixelRatio: 2 });
      });
      add('ski', { id: 'ski-arrows', type: 'symbol', source: 'ski_runs', minzoom: 12.5, filter: ['>=', ['coalesce', ['get', 'drop_ft'], 0], 20],
        layout: { 'symbol-placement': 'line', 'symbol-spacing': 220, 'icon-image': ['match', ['get', 'color'], 'expert', 'run-dark', 'run-light'],
          'icon-rotation-alignment': 'map', 'icon-allow-overlap': true, 'icon-ignore-placement': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], 12.5, 0.5, 15, 0.85, 17, 1.1] } });
      // along each chairlift: a chair with as many riders on it as it carries (tools/import_ski.py draws the same one for the 3D ski map)
      [1, 2, 3, 4, 6, 8].forEach(function (n) {
        if (map.hasImage('chair-' + n)) return;
        var c = document.createElement('canvas'), g = c.getContext('2d'), wide = 13 * n + 11, i;
        c.width = wide * 2; c.height = 80; g.scale(2, 2);
        g.beginPath(); g.roundRect(1.25, 1.25, wide - 2.5, 37.5, 6); g.fillStyle = '#fff'; g.fill(); g.strokeStyle = L.skiLift.color || L.skiLift; g.lineWidth = 2.5; g.stroke();
        g.lineWidth = 2.4; g.beginPath(); g.moveTo(wide / 2, 2); g.lineTo(wide / 2, 9); g.rect(5, 9, wide - 10, 23); g.stroke();
        g.fillStyle = '#18222b'; g.beginPath();
        for (i = 0; i < n; i++) { g.moveTo(15.9 + 13 * i, 16); g.arc(12 + 13 * i, 16, 3.9, 0, 7); g.roundRect(7.5 + 13 * i, 20.8, 9, 10, 3); }
        g.fill();
        map.addImage('chair-' + n, g.getImageData(0, 0, wide * 2, 80), { pixelRatio: 2 });
      });
      add('ski', { id: 'ski-chairs', type: 'symbol', source: 'ski_lifts', minzoom: 11.5, filter: ['in', '-person chair', ['get', 'type']],
        layout: { 'symbol-placement': 'line', 'symbol-spacing': 150, 'icon-allow-overlap': true, 'icon-padding': 0, 'icon-rotation-alignment': 'viewport',
          'icon-image': ['concat', 'chair-', ['slice', ['get', 'type'], ['-', ['index-of', '-person chair', ['get', 'type']], 1], ['index-of', '-person chair', ['get', 'type']]]],
          'icon-size': ['interpolate', ['linear'], ['zoom'], 11.5, 0.36, 13, 0.55, 15, 0.8, 17, 1] } });
      add('ski', { id: 'ski-lift-label', type: 'symbol', source: 'ski_lifts', minzoom: 12.8, filter: ['has', 'name'],
        layout: label({ 'text-field': ['concat', 'Lift: ', ['get', 'name']], 'text-size': 12, 'text-offset': [0, -1.1], 'symbol-spacing': 420 }),
        paint: { 'text-color': ['match', ['get', 'src'], 'CH', '#111111', '#a30d18'], 'text-halo-color': 'rgba(255,255,255,0.97)', 'text-halo-width': 2 } });
      add('ski', { id: 'ski-label', type: 'symbol', source: 'ski_runs', minzoom: 13.5, filter: ['has', 'name'],
        layout: label({ 'text-field': ['get', 'name'] }),
        paint: { 'text-color': '#111827', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
      if (!map.getSource('ski_areas')) {        // the badge shows from far out, before the area's files load
        map.addSource('ski_areas', { type: 'geojson', data: { type: 'FeatureCollection', features: SKI.map(function (s) {
          return { type: 'Feature', properties: { name: s.name + ' ski area', id: s.id },
            geometry: { type: 'Point', coordinates: [(s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2] } };
        }) } });
        var c = badge('skiArea', 52);
        map.addImage('skiArea', c.getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
      }
      add('ski', { id: 'ski-icon', type: 'symbol', source: 'ski_areas',
        layout: { 'icon-image': 'skiArea', 'icon-allow-overlap': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], 6, 0.8, 12, 1.2],
          'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 12.5, 'text-offset': [0, 1.4], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 9 },
        paint: { 'text-color': L.skiArea, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.8 } });
      if (!LEGEND.backcountry) return;          // an older saved js/legend.js
      if (!map.getSource('backcountry')) {
        map.addSource('backcountry', { type: 'geojson', data: { type: 'FeatureCollection', features: BACKCOUNTRY.map(function (b) {
          return { type: 'Feature', properties: { name: b.name, id: b.id }, geometry: { type: 'Point', coordinates: b.point } };
        }) } });
        map.addImage('backcountry', badge('backcountry', 52).getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
      }
      add('ski', { id: 'backcountry-icon', type: 'symbol', source: 'backcountry', minzoom: 8.5,
        layout: { 'icon-image': 'backcountry', 'icon-allow-overlap': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], 8.5, 0.8, 12, 1.2],
          'text-field': 'Backcountry: avalanche terrain', 'text-font': FONT, 'text-size': 12.5, 'text-offset': [0, 1.4], 'text-anchor': 'top', 'text-allow-overlap': true, 'text-max-width': 9 },
        paint: { 'text-color': L.backcountry, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.8 } });
    },
    wilderness: function () {
      src('wilderness');
      add('wilderness', { id: 'wild-fill', type: 'fill', source: 'wilderness',
        paint: { 'fill-color': L.wilderness, 'fill-opacity': 0.28 } });
      add('wilderness', { id: 'wild-line', type: 'line', source: 'wilderness', layout: ROUND,
        paint: { 'line-color': L.wilderness, 'line-width': 2.5, 'line-dasharray': [5, 2, 1, 2] } });
    },
    roads: function () {
      src('roads_added');
      var color = ['match', ['get', 'kind'], 'closed', L.roadClosed, 'unclear', L.roadUnclear, 'open', L.roadOpen, 'main', L.roadMain, L.roadOther];
      var width = ['interpolate', ['linear'], ['zoom'], 9, 0.5, 12, 1.2, 15, 2.6, 18, 5];
      var mainWidth = ['interpolate', ['linear'], ['zoom'], 8, 1.2, 12, 2.8, 15, 5, 18, 9];
      add('roads', { id: 'roads-case', type: 'line', source: 'roads_added', minzoom: 11, layout: ROUND,
        filter: ['!=', ['get', 'kind'], 'main'], paint: { 'line-color': '#2b2118',
          // Dark edges only: nothing dark lies under the road itself.
          'line-opacity': 0.7, 'line-gap-width': width, 'line-width': 0.8 } });
      add('roads', { id: 'roads-solid', type: 'line', source: 'roads_added', layout: ROUND,
        filter: ['in', ['get', 'kind'], ['literal', ['open', 'other']]],
        paint: { 'line-color': color, 'line-width': width, 'line-opacity': SEE } });
      add('roads', { id: 'roads-main-case', type: 'line', source: 'roads_added', layout: ROUND,
        filter: ['==', ['get', 'kind'], 'main'], paint: { 'line-color': '#2b2118',
          'line-opacity': 0.8, 'line-width': 1, 'line-gap-width': mainWidth } });
      add('roads', { id: 'roads-main', type: 'line', source: 'roads_added', layout: ROUND,
        filter: ['==', ['get', 'kind'], 'main'], paint: { 'line-color': L.roadMain,
          'line-opacity': SEE, 'line-width': mainWidth } });
      add('roads', { id: 'roads-dash', type: 'line', source: 'roads_added',
        filter: ['in', ['get', 'kind'], ['literal', ['closed', 'unclear']]],
        paint: { 'line-color': color, 'line-width': width, 'line-opacity': SEE_DASH, 'line-dasharray': [3, 1.5] } });
      // Switzerland: a signed hiking trail that follows a road shows as a line inside it (js/layers.js switches it with the trail classes)
      add('roads', { id: 'roads-hike', type: 'line', source: 'roads_added', minzoom: 11, filter: ['has', 'hike'], layout: ROUND,
        paint: { 'line-color': swissColor('hike'), 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 0.9, 15, 1.7, 18, 3] } });
      add('roads', { id: 'roads-label', type: 'symbol', source: 'roads_added', minzoom: 13.5,
        filter: ['has', 'id'], layout: label({ 'text-field': ['get', 'id'], 'text-size': 10 }), paint: HALO });
      add('roads', { id: 'streets-label', type: 'symbol', source: 'roads_added', minzoom: 14.5,
        filter: ['has', 'name'],
        layout: label({ 'text-field': ['get', 'name'], 'text-size': 10, 'text-offset': [0, 0] }), paint: HALO });
    },
    mvum: function () {
      src('mvum_roads'); src('mvum_trails');
      var rc = ['match', ['get', 'symbol'], ['3', '4'], L.mvumHighway, ['11', '12'], L.mvumSpecial, L.mvumAll];
      var tc = ['match', ['get', 'symbol'], ['5', '6'], L.mvumAll, ['7', '8', '16', '17'], L.mvumTrail50, ['9', '10'], L.mvumMoto, L.mvumSpecial];
      var w = ['interpolate', ['linear'], ['zoom'], 9, 1.2, 12, 2.4, 15, 4, 18, 7];
      var yes = ['==', ['get', 'seasonal'], true], no = ['!=', ['get', 'seasonal'], true];
      [['mvum_roads', rc, 'mvr'], ['mvum_trails', tc, 'mvt']].forEach(function (d) {
        add('mvum', { id: d[2] + '-case', type: 'line', source: d[0], layout: ROUND,
          paint: { 'line-color': '#241a10', 'line-opacity': 0.65, 'line-gap-width': w, 'line-width': 0.8 } });
        add('mvum', { id: d[2] + '-solid', type: 'line', source: d[0], layout: ROUND, filter: no,
          paint: { 'line-color': d[1], 'line-width': w, 'line-opacity': SEE } });
        add('mvum', { id: d[2] + '-dash', type: 'line', source: d[0], filter: yes,
          paint: { 'line-color': d[1], 'line-width': w, 'line-opacity': SEE_DASH, 'line-dasharray': [2.5, 1.5] } });
        add('mvum', { id: d[2] + '-label', type: 'symbol', source: d[0], minzoom: 12,
          layout: label({ 'text-field': ['case', ['has', 'season'],
            ['concat', ['coalesce', ['get', 'name'], ['get', 'id']], '  ', ['get', 'season']],
            ['coalesce', ['get', 'name'], ['get', 'id']]] }),
          paint: HALO });
      });
    },
    trails: function () {
      src('trails');
      var wild = ['==', ['get', 'wilderness'], true];
      var shut = ['==', ['get', 'shut'], true];                 // its own name says closed or abandoned (tools/roads.py): drawn as closed, whatever else it is
      var motor = ['all', ['==', ['get', 'motor'], true], ['!', wild], ['!', shut]], byName = ['any', ['==', ['get', 'unsure'], true], ['==', ['coalesce', ['get', 'about'], ''], BY_NAME]];
      // The Swiss classes (js/legend.js, "only": "CH"): yellow, red, and blue with white for the alpine ones, as they are marked on the ground
      var swissOne = ['in', ['get', 'use'], ['literal', Object.keys(SWISS_KEY)]], ferrata = ['==', ['get', 'use'], 'Via ferrata'], alpine = ['==', ['get', 'use'], 'Alpine hiking trail'];
      var close = ['any', ['!=', ['get', 'use'], 'Path'], ['>=', ['zoom'], 13]];      // paths without signs are so many that they hide the map from farther out
      add('trails', { id: 'trails-case', type: 'line', source: 'trails', filter: close, layout: ROUND,
        paint: { 'line-color': ['match', ['get', 'use'], ['Hiking trail', 'Alpine hiking trail'], '#2b2118', '#ffffff'], 'line-opacity': 0.8,
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.6, 13, 3.6, 17, 6.5] } });
      add('trails', { id: 'trails-swiss', type: 'line', source: 'trails', filter: ['all', swissOne, ['!', ferrata]], layout: ROUND,
        paint: { 'line-color': swissColor('use'), 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.9, 13, ['case', alpine, 3, 2.2], 17, ['case', alpine, 5.2, 4]] } });
      add('trails', { id: 'trails-swiss-mid', type: 'line', source: 'trails', minzoom: 11, filter: alpine,
        paint: { 'line-color': '#ffffff', 'line-dasharray': [5, 3.5], 'line-width': ['interpolate', ['linear'], ['zoom'], 11, 0.8, 13, 1.2, 17, 2] } });
      add('trails', { id: 'trails-ferrata', type: 'line', source: 'trails', filter: ferrata,
        paint: { 'line-color': L.trailFerrata, 'line-dasharray': [1, 0.8], 'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.2, 13, 3, 17, 5] } });
      add('trails', { id: 'trails-other', type: 'line', source: 'trails', filter: ['all', ['!', wild], ['!', motor], ['!', shut], ['!', swissOne], close],
        paint: { 'line-color': ['match', ['get', 'use'], 'Path', L.trailUnsigned, L.trailOther], 'line-dasharray': [3, 1.6],
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 13, 1.8, 17, 3.2] } });
      add('trails', { id: 'trails-motor', type: 'line', source: 'trails', filter: motor.concat([['!', byName]]), layout: ROUND,
        paint: { 'line-color': L.trailMotor,
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.1, 13, 2.4, 17, 4] } });
      add('trails', { id: 'trails-motor-name', type: 'line', source: 'trails', filter: motor.concat([byName]),      // no list has it, only its name says so: dashed
        paint: { 'line-color': L.trailMotorName, 'line-dasharray': [2.4, 1.2],
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.1, 13, 2.4, 17, 4] } });
      add('trails', { id: 'trails-shut', type: 'line', source: 'trails', filter: shut,
        paint: { 'line-color': L.trailShut, 'line-dasharray': [3, 1.6],
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 0.8, 13, 1.8, 17, 3.2] } });
      add('trails', { id: 'trails-wild', type: 'line', source: 'trails', filter: ['all', wild, ['!', shut]], layout: ROUND,
        paint: { 'line-color': L.trailWilderness,
          'line-width': ['interpolate', ['linear'], ['zoom'], 9, 1.3, 13, 2.8, 17, 4.6] } });
      add('trails', { id: 'trails-label', type: 'symbol', source: 'trails', minzoom: 12,
        filter: ['has', 'name'], layout: label({ 'text-field': ['get', 'name'] }),
        paint: { 'text-color': ['match', ['get', 'use'], Object.keys(SWISS_KEY).concat('Path'), '#333333', '#0b5c1c'], 'text-halo-color': 'rgba(255,255,255,0.92)', 'text-halo-width': 1.6 } });
    }
  };
  // Small badges from OpenStreetMap: gates and springs.
  function points(name, icon, from) {
    src(name);
    if (!map.hasImage(icon)) {
      var c = badge(icon, 52);
      map.addImage(icon, c.getContext('2d').getImageData(0, 0, 52, 52), { pixelRatio: 2 });
    }
    add(name, { id: name + '-icon', type: 'symbol', source: name, minzoom: from,
      layout: { 'icon-image': icon, 'icon-allow-overlap': true, 'icon-size': ['interpolate', ['linear'], ['zoom'], from, 0.4, 15, 0.75],
        'text-field': ['step', ['zoom'], '', 13, ['coalesce', ['get', 'name'], '']], 'text-font': FONT, 'text-size': 10.5,
        'text-offset': [0, 1], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 8 },
      paint: { 'text-color': '#1c1917', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
  }

  // Drawing order, bottom to top.
  var ORDER = ['snowdepth', 'steep', 'land', 'burns', 'cell', 'radar', 'plss', 'lots', 'wilderness', 'hunting', 'fires', 'water', 'roads', 'mvum', 'snow', 'ski', 'trails', 'closures', 'springs', 'gates', 'buildings', 'mines', 'sites', 'airports'];

  // Cell coverage: for each carrier 2 = also in a moving vehicle, 1 = outdoors only, absent = nothing reported (tools/build_cell.py).
  var CELL = { v: 'Verizon', a: 'AT&T', t: 'T-Mobile' };
  function cellLevel() {
    var who = store.get('cell-who'), of = function (c) { return ['coalesce', ['get', c], 0]; };
    return CELL[who] ? of(who) : ['max', of('v'), of('a'), of('t')];
  }
  function cellShow() {
    if (!map.getLayer('cell-fill')) return;
    var level = cellLevel();
    window.BCM.limit('cell', 'cell-fill', ['>', level, 0]);
    if (window.BCM.layers) { window.BCM.layers.apply(); window.BCM.layers.changed(); }
    map.setPaintProperty('cell-fill', 'fill-color', ['case', ['>=', level, 2], LEGEND.cell2.color, LEGEND.cell1.color]);
    map.setPaintProperty('cell-fill', 'fill-opacity', 0.38);
  }
  function inside(rings, x, y) {
    var is = false;
    rings.forEach(function (r) {
      for (var i = 0, j = r.length - 1; i < r.length; j = i++) {
        if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) is = !is;
      }
    });
    return is;
  }
  // States no coverage file was loaded for: there an empty map means "no data", never "no signal". Border areas count for both their states.
  function cellGap(list) {
    var have = {};
    if (cells) cells.cellStates.forEach(function (code) { have[code] = 1; });
    else AREAS.forEach(function (a) { if (a.files.indexOf('cell') >= 0) have[(a.states || [])[0]] = 1; });
    var out = {};
    list.forEach(function (a) { (a.states || []).forEach(function (c) { if (!have[c]) out[stateNames[c] || c] = 1; }); });
    return Object.keys(out).sort().join(', ');
  }
  function cellWords() {
    var el = $('cell-source');
    if (!el || !AREAS) return;
    var b = map.getBounds(), seen = areaGrid.query([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]).filter(function (a) { return b.getEast() > a.box[0] && b.getWest() < a.box[2] && b.getNorth() > a.box[1] && b.getSouth() < a.box[3]; });
    var pending = cells && cells.missing([b.getWest(), b.getSouth(), b.getEast(), b.getNorth()]).length;
    var gap = cellGap(seen), some = pending || seen.some(function (a) { return a.files.indexOf('cell') >= 0 && got[a.id + '/cell'] !== 'here'; });
    el.textContent = 'What carriers report · 4G data' + (gap ? ' · No data yet for ' + gap : '') + (some ? ' · Not all loaded: zoom in' : '');
  }
  map.on('moveend', cellWords);
  map.on('idle', cellWords);                    // files that came in since
  document.addEventListener('bcm:layers', cellWords);
  // What the carriers report at a spot, in words. "Not loaded" and "none reported" must never look the same.
  function cellAt(at) {
    var g = GROUPS.filter(function (x) { return x.id === 'cell'; })[0];
    if (!g.on) return '';
    if (!AREAS) return areasLost ? 'did not load, so unknown here' : 'loading\u2026';
    var here = atPoint(at).filter(function (a) { return a.files.indexOf('cell') >= 0 && at.lng >= a.box[0] && at.lng <= a.box[2] && at.lat >= a.box[1] && at.lat <= a.box[3]; });
    if (cellUnknown(at)) return cellFailed ? 'did not load, so unknown here' : 'loading\u2026';
    if (!here.length) return 'no data for this place yet, so unknown';
    if (!here.some(function (a) { return got[a.id + '/cell'] === 'here'; })) {
      return here.some(function (a) { return got[a.id + '/cell'] === 'asked'; }) ? 'loading\u2026' : here.some(function (a) { return got[a.id + '/cell'] === 'failed'; }) ? 'did not load, so unknown here' : 'not loaded here, so unknown';
    }
    var f = ((held.cell && held.cell.features) || []).filter(function (x) { return x.geometry.coordinates.some(function (p) { return inside(p, at.lng, at.lat); }); })[0];
    var p = f ? f.properties : {};
    var has = Object.keys(CELL).filter(function (c) { return p[c]; });
    var gap = cellGap(here);
    if (!has.length) return gap ? 'unknown here: no data yet for ' + gap : 'none reported';
    return has.map(function (c) { return CELL[c] + (p[c] === 2 ? '' : ' (outdoors only)'); }).join(', ') + '. Reported by the carriers, not measured.';
  }

  function setGroup(id, on) {
    if (on) {
      if (failed[id]) {
        failed[id] = false;
        markFailed(id, false);
        if (!AREAS) loadAreas();
      }
      Object.keys(got).forEach(function (k) {
        if ((got[k] === 'failed' || got[k] === 'no signal') && SOURCES[id].indexOf(k.split('/')[1]) >= 0) delete got[k];
      });
    }
    if (on && !loaded[id]) {
      // Keep the drawing order even when a layer is switched on late.
      var before;
      for (var i = ORDER.indexOf(id) + 1; i < ORDER.length && !before; i++) {
        if (loaded[ORDER[i]]) before = groupLayers[ORDER[i]][0];
      }
      insertBefore = before;
      builders[id]();
      insertBefore = undefined;
      loaded[id] = true;
      if (window.BCM && window.BCM.layers) window.BCM.layers.apply();      // js/layers.js: parts that are switched off
    }
    (groupLayers[id] || []).forEach(function (lid) {
      map.setLayoutProperty(lid, 'visibility', on ? 'visible' : 'none');
    });
    if (id === 'radar' && window.BCM && window.BCM.radar) window.BCM.radar.turn(on);
    if (id === 'fires' && window.BCM && window.BCM.fires) window.BCM.fires.turn(on);
    if (id === 'airports' && window.BCM && window.BCM.airports) window.BCM.airports.turn(on);
    if (id === 'closures' && window.BCM && window.BCM.closures) { window.BCM.closures.turn(on); if (window.BCM.county) window.BCM.county.turn(on); if (window.BCM.alerts) window.BCM.alerts.turn(on); }
    // A layer that is switched off stops loading for new areas; 'land' stays, because it answers taps.
    SOURCES[id].forEach(function (n) { if (on || n === 'land') wanted[n] = true; else delete wanted[n]; });
    if (on || id === 'roads') fill();
    else roadStatus();
  }

  var ready = false;   // true once the style is in; switches used before that are applied then
  roadStatus();
  map.once('style.load', function () {
    // style.load, not load: slow map pictures must not hold up the layers or switches.
    ready = true;
    applyBase();
    if (satErrors >= 6) useBackupImagery();
    // Who manages the public land. This copy is not drawn: it answers a tap even when the shading is off.
    loadAreas();
    map.on('moveend', fill);
    src('land', 2);
    map.addLayer({ id: 'land-fill', type: 'fill', source: 'land', paint: { 'fill-opacity': 0 } });
    ORDER.forEach(function (id) {
      var g = GROUPS.filter(function (x) { return x.id === id; })[0];
      if (g.on) setGroup(id, true);
    });
  });

  // ---- Base map switch -------------------------------------------------------
  var satErrors = 0, satFallback = false, backupErrors = 0;
  // The map library hides "not found" answers, so ask for one small picture of the town first.
  var satChecked = false;
  function checkImagery() {
    if (satChecked || satFallback) return;
    satChecked = true;
    probeImagery(1);
  }
  function probeImagery(triesLeft) {
    var probe = new Image(), settled = false;
    function done(ok) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (ok) return;
      if (navigator.onLine === false) { satChecked = false; return; }   // no signal says nothing about the server
      if (triesLeft > 0) probeImagery(triesLeft - 1); else useBackupImagery();
    }
    var timer = setTimeout(function () { done(false); }, 15000);
    probe.crossOrigin = 'anonymous';
    probe.onload = function () { done(true); };
    probe.onerror = function () { done(false); };
    probe.src = OSIP.replace('{bbox-epsg-3857}', '-13182000,5592600,-13181500,5593100').replace('512,512', '64,64');
  }
  // Each country has its own pictures. Those of the others are hidden, so nothing is asked of their servers and no credit is shown for them.
  var SWISS_BASE = { chtopo: ['pixelkarte-farbe', 17], chsat: ['swissimage', 18] };
  function applyBase() {
    var swiss = region.id === 'CH', ontario = region.id === 'ON', chosen = base;
    if (swiss) Object.keys(SWISS_BASE).forEach(function (id) {
      if (map.getSource(id)) return;
      map.addSource(id, { type: 'raster', tiles: [SWISS.replace('{layer}', SWISS_BASE[id][0])], tileSize: 256, maxzoom: SWISS_BASE[id][1], bounds: [5.15, 45.4, 11.47, 48.23],
        attribution: '<a href="https://www.swisstopo.admin.ch/en" target="_blank" rel="noopener">© swisstopo</a>, protected areas: FOEN' });
      map.addLayer({ id: id, type: 'raster', source: id }, 'topo');
    });
    Object.keys(SWISS_BASE).forEach(function (id) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', swiss && id === (chosen === 'topo' ? 'chtopo' : 'chsat') ? 'visible' : 'none');
    });
    if (ontario) Object.keys(ON_BASE).forEach(function (id) {
      if (map.getSource(id)) return;
      map.addSource(id, { type: 'raster', tiles: [ON_BASE[id][0]], tileSize: 256, maxzoom: ON_BASE[id][1], bounds: [-95.3, 41.5, -74.2, 57],
        attribution: 'Contains information licensed under the <a href="https://www.ontario.ca/page/open-government-licence-ontario" target="_blank" rel="noopener">Open Government Licence – Ontario</a>' });
      map.addLayer({ id: id, type: 'raster', source: id }, 'naip');
    });
    Object.keys(ON_BASE).forEach(function (id) {
      if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', ontario && id === (chosen === 'topo' ? 'ontopo' : 'onsat') ? 'visible' : 'none');
    });
    drawBase(swiss || ontario ? '' : base);
    map.setLayerZoomRange('satquick', 0, ontario && onErrors.onsat < 8 ? 12 : 24);          // farther north it has no close pictures
    if (ontario && chosen === 'sat') map.setLayoutProperty('satquick', 'visibility', 'visible');      // past the border, and until the sharper one is in
  }
  // The province's topo map does not answer: the federal one, which stops at zoom 15. The photo: the softer USGS one stays under it.
  var onErrors = { ontopo: 0, onsat: 0 };
  map.on('error', function (e) {
    var id = e && e.sourceId;
    if (!Object.prototype.hasOwnProperty.call(onErrors, id) || navigator.onLine === false || ++onErrors[id] !== 8) return;
    if (id === 'ontopo') {
      map.removeLayer(id); map.removeSource(id);
      map.addSource(id, { type: 'raster', tiles: [CBMT], tileSize: 256, maxzoom: 15, bounds: [-95.3, 41.5, -74.2, 57],
        attribution: 'Contains information licensed under the <a href="https://open.canada.ca/en/open-government-licence-canada" target="_blank" rel="noopener">Open Government Licence – Canada</a>' });
      map.addLayer({ id: id, type: 'raster', source: id, layout: { visibility: region.id === 'ON' && base === 'topo' ? 'visible' : 'none' } }, 'naip');
    }
    if (id === 'onsat') map.setLayerZoomRange('satquick', 0, 24);
    if (region.id === 'ON') showToast(id === 'ontopo' ? 'Ontario’s topo map is not answering. Showing Canada’s simpler one instead.' : 'Ontario’s photo is not answering. Showing a softer USGS one.');
  });
  // While the visitor stands and looks around (js/stand.js) the photos drawn on request stay off, whatever is chosen or answers meanwhile:
  // a view to the far hills would ask their servers for too much. Only the quick USGS one shows. Leaving calls applyBase() again.
  function drawBase(base) {
    var far = standing();
    if (base === 'sat' && !far) checkImagery();
    map.setLayoutProperty('topo', 'visibility', base === 'topo' ? 'visible' : 'none');
    ['satquick', 'naip', 'naip2', 'naip3', 'naip4', 'naip5', 'naip6', 'ada', 'sat'].forEach(function (id) {
      map.setLayoutProperty(id, 'visibility', base === 'sat' && (!far || id === 'satquick') && (!/^naip/.test(id) || /sharp|backup/.test(naipState)) ? 'visible' : 'none');
    });
    askNaip();
  }
  function setBase(which) {
    base = which;
    store.set('base', which);
    if (ready) applyBase();
    $('base-topo').setAttribute('aria-pressed', String(which === 'topo'));
    $('base-sat').setAttribute('aria-pressed', String(which === 'sat'));
  }
  $('base-topo').addEventListener('click', function () { setBase('topo'); });
  $('base-sat').addEventListener('click', function () { setBase('sat'); });
  $('base-topo').setAttribute('aria-pressed', String(base === 'topo'));
  $('base-sat').setAttribute('aria-pressed', String(base === 'sat'));

  function firstOverlay() {
    for (var i = 0; i < ORDER.length; i++) if (loaded[ORDER[i]]) return groupLayers[ORDER[i]][0];
  }
  function useBackupImagery() {
    if (satFallback) return;
    satFallback = true;
    map.removeLayer('sat');
    map.removeSource('sat');
    map.addSource('sat', { type: 'raster', tiles: [USGS_SAT], tileSize: 256, maxzoom: 16,
      attribution: 'Imagery: USGS The National Map' });
    map.addLayer({ id: 'sat', type: 'raster', source: 'sat',
      layout: { visibility: base === 'sat' && region.id === 'US' && !standing() ? 'visible' : 'none' } }, 'naip');   // under the Idaho photo
    if (region.id === 'US') showToast('Oregon 2024 imagery is not answering. Showing lower-detail USGS imagery instead.');
  }
  // Idaho's sharp photo: the 2025 federal one, 1 ft a pixel, from Microsoft's Planetary Computer (open, no key, no account).
  // Its server first hands out a number for "the newest photo everywhere"; the pieces are then asked for with that number.
  // Asked only when Idaho is on screen and zoomed in. No number, or pieces that keep failing: the USGS copy, about 2 ft.
  var naipState = '', naipAsked = 0, naipErrors = 0;
  function naipInView() {
    if (base !== 'sat' || region.id !== 'US' || map.getZoom() < 12 || standing()) return false;
    var b = map.getBounds();
    return [IDAHO, NEVADA, WASHINGTON, NEWENGLAND, LAKES, EAST].some(function (r) { return b.getEast() > r[0] && b.getWest() < r[2] && b.getNorth() > r[1] && b.getSouth() < r[3]; });
  }
  function showNaip(state, number) {
    var again = !!naipNumber || naipState === 'backup';
    naipState = state; naipNumber = number; naipErrors = 0;
    if (again) ['naip', 'naip2', 'naip3', 'naip4', 'naip5', 'naip6'].forEach(function (id) { map.getSource(id).setTiles([NAIPS]); });       // pieces asked for before are asked for again
    applyBase();
  }
  function askNaip() {
    if (!ready || naipState === 'asking' || naipState === 'sharp' || Date.now() - naipAsked < 60000 || !naipInView()) return;
    var had = naipState;
    naipState = 'asking'; naipAsked = Date.now();
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, 12000);
    fetch(SHARP + 'register', { method: 'POST', credentials: 'omit', signal: stop.signal, headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ collections: ['naip'], 'filter-lang': 'cql2-json', sortby: [{ field: 'datetime', direction: 'desc' }],
        filter: { op: '>=', args: [{ property: 'datetime' }, '2022-01-01T00:00:00Z'] } })
    }).then(function (r) { if (!r.ok) throw new Error('photo ' + r.status); return r.json(); }).then(function (d) {
      clearTimeout(timer);
      if (!/^[\w.-]+$/.test(d.searchid || '')) throw new Error('photo: no number');
      if (had === 'backup') naipState = had;
      showNaip('sharp', d.searchid);
    }).catch(function () {
      clearTimeout(timer);
      if (had === 'backup') naipState = had; else showNaip('backup', '');
    });
  }
  map.on('moveend', askNaip);
  var steepErrors = 0, snowErrors = 0;
  map.on('error', function (e) {
    var id = e && e.sourceId;
    if (/^naip/.test(id)) { if (++naipErrors === 3 && naipState === 'sharp') { naipAsked = Date.now(); showNaip('backup', ''); } return; }
    if (id === 'ada') return;                 // the 1 ft photo under it stays
    if (id === 'steep') { if (++steepErrors === 6) showToast('The steepness shading is not loading right now. Check your signal, or try again later.', true); return; }
    if (id === 'snowdepth') { if (++snowErrors === 1) showToast('The snow depth is not loading right now: no color does not mean no snow. Check your signal, or try again later.', true); return; }
    if (id === 'sat') {
      // If the Oregon imagery server keeps failing, fall back to USGS imagery.
      if (!satFallback) { if (++satErrors >= 6 && ready) useBackupImagery(); }
      else if (++backupErrors === 6) showToast('Satellite pictures are not loading. Try Topo, or check your signal.', true);
      return;
    }
    GROUPS.forEach(function (g) {
      if (SOURCES[g.id].indexOf(id) < 0) return;
      failed[g.id] = true;
      markFailed(g.id, true);
      showToast('"' + g.label + '" did not load, so the map is missing it. Open Layers, switch it off and on to try again.', true);
    });
    if (window.console && e && e.error) console.warn(e.error);
  });

  // ---- Show my location ------------------------------------------------------
  var geo = new maplibregl.GeolocateControl({
    positionOptions: { enableHighAccuracy: true, timeout: 20000, maximumAge: 5000 },
    trackUserLocation: true,
    showAccuracyCircle: true,
    fitBoundsOptions: { maxZoom: 15 }
  });
  map.addControl(geo, 'top-right');
  var locateBtn = $('locate'), locateText = $('locate-text'), locateTimer;
  var hasFix = false, following = false;
  var opening = false;                        // looking by ourselves as the map opens: a no, or no signal, is not worth a message
  function locateState(text, busy) {
    locateText.textContent = text;
    locateBtn.classList.toggle('busy', !!busy);
    locateBtn.setAttribute('aria-pressed', String(following));
  }
  // Panning away and stopping send the same event. Only the control's own state (MapLibre is pinned) tells them apart.
  function trackingOff() { return geo._watchState === 'OFF'; }
  function stopTracking() {
    for (var i = 0; i < 3 && !trackingOff(); i++) geo.trigger();
    locateOff();
  }
  function locateOff() {
    clearTimeout(locateTimer);
    hasFix = false; following = false;
    locateState('My location', false);
  }
  locateBtn.addEventListener('click', function () {
    if (opening && following && !hasFix) { opening = false; return; }      // already looking: now it was asked for, so say how it goes
    opening = false;
    if (!('geolocation' in navigator)) {
      showToast('This browser cannot share a location.', true);
      return;
    }
    // trigger() switches between off, following, and re-centering; the events below report which.
    if (!geo.trigger()) showToast('Location is not ready yet. Wait a moment and tap again.', true);
    else if (trackingOff()) locateOff();   // a full stop: the next start needs a fresh fix
  });
  geo.on('trackuserlocationstart', function () {
    following = true;
    if (hasFix) { locateState('Following me', false); return; }
    locateState('Finding you…', true);
    clearTimeout(locateTimer);
    locateTimer = setTimeout(function () {
      if (hasFix || !following) return;
      geo.trigger();   // stop waiting, so the next tap starts fresh
      locateOff();
      if (opening) { opening = false; return; }
      showToast('No location yet. Check that location is switched on for your browser, then try again.', true);
    }, 30000);
  });
  // The map's limits now hold wide country with no layers yet (between the Black Hills and the Adirondacks): say so once, or it looks broken.
  var saidBare = false;
  function sayBare(c, tries) {
    if (saidBare || EMBED || !c) return;
    if (!AREAS || !AREAS.length) { if (tries) setTimeout(function () { sayBare({ longitude: pinFix.lng, latitude: pinFix.lat }, tries - 1); }, 1000); return; }
    if (cellUnknown({ lng: c.longitude, lat: c.latitude })) {
      completeDirectory().then(function (all) { if (all) sayBare(c, tries); });
      return;
    }
    if (AREAS.some(function (a) { return c.longitude >= a.box[0] && c.longitude <= a.box[2] && c.latitude >= a.box[1] && c.latitude <= a.box[3]; })) return;
    saidBare = true;
    showToast('Only the base map here so far: no trails, land or motor routes yet. Tap the place name at the top to pick a place that has them.');
  }
  var pinFix;
  // (a page saved earlier may not have the button yet; a position older than 20 seconds is not "your location")
  if ($('phone-pin')) $('phone-pin').addEventListener('click', function () {
    var mine = following && hasFix && pinFix && Date.now() - pinFix.at < 20000 && pinFix;
    if (addMark(mine || map.getCenter())) showToast(mine ? 'Pin dropped at your location.' : 'Pin dropped at the middle of the map.');
  });
  geo.on('geolocate', function (event) {
    pinFix = { lng: event.coords.longitude, lat: event.coords.latitude, at: Math.min(Date.now(), event.timestamp || Date.now()) };
    if (!hasFix) sayBare(event.coords, 10);
    clearTimeout(locateTimer);
    hasFix = true;
    opening = false;
    if (following) locateState('Following me', false);
  });
  // Fires when the visitor pans away (still tracking) and when tracking is switched off.
  geo.on('trackuserlocationend', function () {
    clearTimeout(locateTimer);
    following = false;
    locateState('My location', false);
  });
  geo.on('outofmaxbounds', function (event) {
    var there = event.coords && { lat: event.coords.latitude, lng: event.coords.longitude };
    if (there && inArea(there) && !following) { setTimeout(stopTracking, 0); opening = false; return; }      // looking at another country by choice: stay there
    if (there && inArea(there)) {    // in another country of this map: go there, then look again, now inside the limits
      setTimeout(function () {
        stopTracking();
        opening = false;
        if (toRegion(there)) { map.jumpTo({ center: there, zoom: 14 }); geo.trigger(); }
      }, 0);
      return;
    }
    setTimeout(stopTracking, 0);   // after the control has finished handling this position
    if (event.coords) {
      outsideFix = { lat: event.coords.latitude, lng: event.coords.longitude };
      coverage(outsideFix);
    } else showToast('No Trailcheat map at your location yet.');
    opening = false;
  });
  geo.on('error', function (err) {
    if (opening && !hasFix) {
      if (following && !(err && err.code === 1)) geo.trigger();
      opening = false;
      locateOff();
      return;
    }
    if (err && err.code === 1) {
      locateOff();
      showToast('Location is blocked. Allow location for this site in your browser settings, then try again.', true);
    } else if (hasFix) {
      // Lost the signal for a moment: the phone keeps trying by itself.
      if (!document.getElementById('trip-bar') || document.getElementById('trip-bar').hidden) showToast('Lost your location for a moment. Still looking.', true);     // on a trip its card says how old the position is
    } else {
      if (following) geo.trigger();   // leave the error state, so the next tap starts fresh
      locateOff();
      showToast('Could not find your location. Try again where you have a clear view of the sky.', true);
    }
  });

  // ---- Tap for details -------------------------------------------------------
  // The part of Johnson Valley that the public shares with the Marines (tools/california.py gives it this name)
  var SHARED = 'Johnson Valley Shared Use Area';
  function sharedSays(el) {
    row(el, 'Warning', 'Shared with the Marines: closed to the public during military training (about two months a year, in BLM’s record). Check the Marine Corps’ dates before you go, obey the signs, and never touch anything that may be ammunition.');
    var a = document.createElement('a');
    a.href = 'https://www.29palms.marines.mil/johnsonvalley/'; a.textContent = 'Closure dates (Marine Corps)'; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
    el.appendChild(a);
  }
  // Trails from USGS's copy of a state's records (fetch_trails.py, state_motor): the state's own page is the authority.
  var DNR = { Michigan: 'https://www.michigan.gov/orvtrails', Minnesota: 'https://www.dnr.state.mn.us/ohv/index.html', Wisconsin: 'https://dnr.wisconsin.gov/topic/atv' };
  // The Rubicon Trail: El Dorado County's and OpenStreetMap's lines (tools/riding.py) and the Forest Service's own piece, 16E75. Read on the county's page on 27 Dec 2026.
  // The county has closed parts of it for the jeep events by a resolution of its own each time (Board of Supervisors, file 12-0652), so no dates are printed here.
  function isRubicon(s, p) { return s === 'trails' ? p.vehicle === '4x4 route' : s === 'mvum_trails' && p.id === '16E75' && p.name === 'Rubicon Trail'; }
  var RUBICON = 'The county has closed parts of it for organized jeep events in summer, on dates set each time. Ask the county before you go.';      // also in a planned trip and in GPX files
  function rubiconSays(el) {
    row(el, 'Know first', 'El Dorado County calls it a 4-wheel drive route and recommends a short wheelbase with all skid plates in place.');
    row(el, 'Closures', RUBICON);
    row(el, 'Note', 'Not a legal statement. Check county rules.');
    var a = document.createElement('a');
    a.href = 'https://www.eldoradocounty.ca.gov/Land-Use/Parks-Trails/Rubicon-Trail'; a.textContent = 'Rubicon Trail (El Dorado County)'; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
    el.appendChild(a);
  }
  function row(parent, k, v) {
    if (v === undefined || v === null || v === '') return;
    var p = document.createElement('p');
    var b = document.createElement('strong');
    b.textContent = k + ': ';
    // Only descriptive rows belong below the buttons. New rule labels stay above them.
    if (!['Name', 'Length', 'Distance', 'Elevation', 'Height', 'Drop', 'Steepness', 'Area', 'Source', 'Date', 'GPS', 'Land here'].includes(k)) p.classList.add('access-rule');
    p.appendChild(b);
    var text = document.createTextNode(String(typeof v === 'function' ? v() : v));
    p.appendChild(text);
    if (typeof v === 'function') p.updateUnits = function () { text.nodeValue = v(); };
    parent.appendChild(p);
    return text;
  }
  // Riding parks that sell a permit and publish their own maps, which we never copy. The files only say which park ("park": "hatfield", written
  // by the state's tool): the words and the addresses stand here, so nothing in a data file can become a link. A new park needs a line here.
  var PARKS = {
    hatfield: { say: 'Hatfield-McCoy trails. This map is partial, and lines may have moved since they were recorded. Every rider needs a permit. Daylight only.',
      links: [['Current Hatfield-McCoy maps', 'https://trailsheaven.com/trail-maps/'], ['How to get a permit', 'https://trailsheaven.com/how-to-get-a-permit/']] },
    windrock: { say: 'Windrock Park: private land, pay to ride. Its trails are not on this map. Every rider needs a permit.',
      links: [['Windrock Park: current map', 'https://windrockpark.com/'], ['Windrock permits', 'https://windrockpark.com/permits/']] },
    northcumberland: { say: 'Since July 1, 2026 at least one adult in every vehicle needs the state\u2019s North Cumberland riding permit, Jeeps and trucks too. Signs at the trailheads say which vehicles may ride.',
      links: [['North Cumberland riding area: state page and map', 'https://www.tn.gov/twra/gis-maps/north-cumberland-ohv-riding-area.html'], ['The permit, in the state\u2019s words', 'https://www.tn.gov/twra/news/2026/6/24/new-ohv-permit-requirements-to-take-effect-july-1--2026.html']] }
  };
  // The Black Hills National Forest's own words, read 26 Dec 2026: the permit differs by state, and the trail signs do not show the width.
  var HILLS = [['Black Hills permits and rules', 'https://www.fs.usda.gov/r02/blackhills/recreation/ohv-information'], ['Questions about the route map', 'https://www.fs.usda.gov/r02/blackhills/maps-guides/faqs-mvum']];
  PARKS.blackhills = { say: 'Black Hills National Forest Motorized Trail Permit on every vehicle. The trail signs do not show the width limit.', links: HILLS };
  PARKS.blackhillsroad = { say: 'None for a vehicle with a valid state plate. Any other vehicle needs the Black Hills National Forest Motorized Trail Permit.', links: HILLS };
  PARKS.blackhillswy = { say: 'An off-road vehicle needs a Wyoming State ORV Permit here. No Black Hills permit needed on the Wyoming side.', links: HILLS };
  PARKS.blackhillsboth = { say: 'This route crosses the state line. In South Dakota: the Black Hills National Forest Motorized Trail Permit (on a road, not for a vehicle with a valid state plate). In Wyoming: a Wyoming State ORV Permit for an off-road vehicle.', links: HILLS };
  // The word 'badin' on the OHV trails at Badin Lake (tools/fetch_mvum.py) has no line here: layers/permits.json tells the winter closure, also at the trailheads and in Search. The planner uses the word.
  // Read 27 Dec 2026 in the Forest Service's motor vehicle use data: ATVs and motorcycles have different dates on one and the same trail (tools/arkansas.py).
  PARKS.wolfpen = { row: 'Wolf Pen Gap', say: 'Where the Forest Service’s data gives ATVs and motorcycles different dates, the shorter season is shown for both. Ask the Mena Ranger District, 479-394-2382.', links: [] };
  function parkSays(parent, id) {
    if (!Object.prototype.hasOwnProperty.call(PARKS, id || '')) return;
    row(parent, PARKS[id].row || 'Permit', PARKS[id].say);
    PARKS[id].links.forEach(function (l) {
      var a = document.createElement('a');
      a.href = l[1]; a.textContent = l[0]; a.rel = 'noopener noreferrer'; a.target = '_blank'; a.className = 'site-link';
      parent.appendChild(a);
    });
  }
  // Whose records the land is drawn from, one line for every state in layers/areas.json (tools/check_first.py tests it): some of them ask to be named.
  // Empty: no land is drawn there, or its own popup names the source (Ontario, Switzerland). In a square that holds two states both are named. The full list: /sources.
  var LAND_FROM = { AL: 'the USGS Protected Areas Database, state land as it was in 2013', FL: 'the USGS Protected Areas Database, state land as it was before 2016', GA: 'the USGS Protected Areas Database, state land as it was in 2020', MS: 'the USGS Protected Areas Database, state land as it was before 2016', SC: 'the USGS Protected Areas Database, state land as it was in 2014',
    DC: 'the USGS Protected Areas Database', NJ: 'the USGS Protected Areas Database', PA: 'the USGS Protected Areas Database, and along the Delaware and the southern state line WeConservePA and the Pennsylvania Game Commission',
    AR: 'the USGS Protected Areas Database', AZ: 'BLM records; city and county parks around Phoenix from the City of Phoenix and the USGS Protected Areas Database', CA: 'the USGS Protected Areas Database', CH: '', CO: 'BLM records', ID: 'BLM records', IL: 'the USGS Protected Areas Database, state land as it was in 2016', IN: 'the USGS Protected Areas Database, state land as it was in 2007 to 2017',
    KS: 'the USGS Protected Areas Database', KY: 'the USGS Protected Areas Database, the Department of Fish and Wildlife Resources, State Parks, the Division of Forestry and the Office of Kentucky Nature Preserves', LA: 'the USGS Protected Areas Database, state land as it was in 2008', MA: 'the USGS Protected Areas Database',
    MD: 'the State of Maryland (MD iMAP: Department of Natural Resources, Department of Planning) and the USGS Protected Areas Database', ME: 'the Department of Agriculture, Conservation and Forestry',
    MI: 'the USGS Protected Areas Database, state land as it was in 2007 to 2016', MN: 'the USGS Protected Areas Database, state land as it was in 2015', MO: 'the USGS Protected Areas Database, state land as it was in 2011', MT: 'the State Library and BLM records', NC: 'the USGS Protected Areas Database and the Wildlife Resources Commission', ND: 'the USGS Protected Areas Database, state land as it was in 2008, and BLM records',
    NE: 'the Game and Parks Commission (state parks) and the USGS Protected Areas Database', NH: 'the Fish and Game Department and NH GRANIT', NM: 'BLM records', NV: 'BLM records', NY: 'the USGS Protected Areas Database, as it was in 2021', OH: 'the Ohio Department of Natural Resources and the USGS Protected Areas Database',
    OK: 'the USGS Protected Areas Database and the Department of Wildlife Conservation', ON: '', OR: 'BLM records', SD: 'BLM records and Game, Fish and Parks', TN: 'the USGS Protected Areas Database, Tennessee State Parks and the Division of Forestry',
    TX: 'Texas Parks and Wildlife and the USGS Protected Areas Database', UT: 'the Trust Lands Administration and BLM records', VA: 'the Department of Conservation and Recreation and the Department of Forestry',
    VT: 'the Agency of Natural Resources and the Center for Geographic Information', WA: 'the Department of Natural Resources', WI: 'the USGS Protected Areas Database, state land as it was in 2022', WV: 'the USGS Protected Areas Database', WY: 'BLM records' };
  function landFrom(at) {
    var states = {}, said;
    if (at) atPoint(at).forEach(function (a) { if (under(a, at)) (a.states || []).forEach(function (code) { states[code] = 1; }); });
    said = Object.keys(states).filter(function (code) { return LAND_FROM[code]; }).map(function (code) { return stateNames[code] + ': ' + LAND_FROM[code]; });
    if (!said.length) return 'From the records named on the Sources page';
    return 'From ' + said.join('; ');
  }
  // Snowmobile trails that come from a state and not from the Forest Service: who made the line, for which season, and where to ask. The layer files do
  // not say it line by line. A line with a number is the Forest Service's; without one it is the state's of that square, and Vermont's all begin with
  // "VAST snowmobile trail" (they also stand in New Hampshire's squares). Checked 28 Dec 2026: all 3,870 such lines of the three states lie on the state's
  // own (tools/check_snow.py: run it after a rebuild, and before a state is added). Seasons read that day on the pages linked.
  var SNOW_FROM = {
    WA: { by: 'Washington State Parks', season: 'State grooming contracts usually run from December 1 to March 31. Each sno-park has its own dates.', url: 'https://parks.wa.gov/find-sno-parks', page: 'Sno-parks and dates (Washington State Parks)' },
    NH: { by: 'New Hampshire Fish and Game Department and other state offices', season: 'Winter only. The state\u2019s record gives no dates. Clubs look after the trails, many on private land: a landowner can close one at any time.', url: 'https://www.nhstateparks.org/things-to-do/snowmobiling', page: 'Snowmobiling (New Hampshire State Parks)' },
    VT: { by: 'Vermont Department of Forests, Parks and Recreation, from the Vermont Association of Snow Travelers (VAST)', season: 'December 16 to April 15, and a VAST trail pass is needed.', url: 'https://vtvast.org/ride-in-vermont/', page: 'Season and trail pass (VAST)' }
  };
  var SNOW_CHECK = 'Groomed and open only with enough snow: check with the state or the club before you go.';
  function snowFrom(p, at) {
    var code = '';
    if (!at || p.id) return null;
    if (/^VAST snowmobile trail/.test(p.name || '')) code = 'VT';
    else atPoint(at).forEach(function (a) { if (under(a, at)) ['WA', 'NH'].forEach(function (c) { if ((a.states || []).indexOf(c) >= 0) code = c; }); });
    return SNOW_FROM[code] || null;
  }
  function snowSays(el, p, at) {
    var snow = snowFrom(p, at), day = snow && copied('snow_trails', '', at), a;
    if (!snow) { row(el, 'Note', 'Grooming, snow depth and closures are not shown. Ask the ranger district.'); return; }
    row(el, 'Line from', snow.by + (day ? ', copied ' + day : ''));
    row(el, 'Season', snow.season);
    row(el, 'Note', SNOW_CHECK + ' This map does not know what is groomed or closed today.');
    a = document.createElement('a');
    a.href = snow.url; a.textContent = snow.page; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
    el.appendChild(a);
  }
  // Rules of a park that hold on all of its ground, by the name of the land: said on a tap on the land, and on a road or trail there. Read
  // 27 Dec 2026 in the park's own rules (Baxter State Park rules of 2024, sections 3 to 5, and baxterstatepark.org/general-info; nps.gov/acad, bicycling).
  var LAND_RULES = {
    'Baxter State Park': 'No pets. No trail bikes, and no motorcycles past the gatehouses. ATVs only on the frozen surface of Matagamon, Nesowadnehunk and Webster Lakes and Lower Togue Pond. Bicycles only on maintained roads and the Dwelley Pond Trail, and from December 1 to April 1 on the Abol Stream Trail. No vehicle over 9 ft high, 7 ft wide or 22 ft long (44 ft with a trailer). From June to mid-October, book a Katahdin Trailhead Pass to be sure of parking at the Katahdin trailheads, unless you camped in the park the night before. The pass is lost if you are not in line at the Togue Pond Gate by 7 a.m. Check the park’s own rules: baxterstatepark.org.',
    'Acadia National Park': 'No bicycles on hiking trails or on the privately owned carriage roads. Check closures with the park: nps.gov/acad.'
  };
  LAND_RULES['North Dakota school trust land'] = 'No vehicles of the public on this land, two-track trails included, except on trails marked by the Game and Fish Department. Public roads and section lines are the legal way to it. On foot you may go in, unless a state sign closes it or asks you to tell the lessee first. No camping and no campfires. Read January 2, 2027: www.land.nd.gov/publicaccess.';      // North Dakota
  function landRule(parent, land) {
    var name = land && land.properties.name || '';
    if (Object.prototype.hasOwnProperty.call(LAND_RULES, name)) row(parent, name === 'North Dakota school trust land' ? 'Rules' : 'Park rules', LAND_RULES[name]);
  }
  function vehicleRows(s, p, at) {           // js/ride.js knows them. A tap can come before it on a slow phone: coords() writes the popup again when it is there
    if (window.BCM.vehicleRows) return window.BCM.vehicleRows(s, p, null, at);
    return [['', 'Rules for your vehicle', document.readyState === 'loading' ? 'loading\u2026' : 'could not be loaded. This way may be closed to you: check the signs and with the land manager.']];
  }
  function machine(parent, icon, k, v) {     // a line with the machine's picture, the same one as in "What are you driving?"
    row(parent, k, v);
    var p = parent.lastChild, words = document.createElement('span');
    while (p.firstChild) words.appendChild(p.firstChild);
    p.appendChild(words);
    p.className = /^(not|closed)\b|^only (\d+ inches|if street)/.test(v) ? 'machine machine-no' : 'machine';
    p.dataset.icon = icon;
  }
  function doubtWords(s, p) {
    var d = VEHICLES.doubted(s, p), names = { c: s.indexOf('mvum') === 0 && !p.jeep ? 'passenger cars' : 'jeeps, cars and trucks', m: 'motorcycles', a: 'ATVs', u: 'UTVs' };
    return d ? 'Not certain for ' + d.split('').map(function (k) { return names[k]; }).join(', ') + ': ' + (s.indexOf('mvum') === 0 ? 'the Forest Service' : 'BLM') + ' lists it, but by Idaho Parks’ record it may be closed to them, or closed part of the year. Ask the land manager before you go.' : '';
  }
  // What Idaho Parks and Recreation has on a road or trail (tools/idaho_parks.py). MVUM and BLM records come first; the stricter of two is shown.
  function parks(el, p, s) {
    if (!p.state && !p.said && !/^Idaho Parks/.test(p.by || p.source || '')) return row(el, 'Sources disagree', p.differ);      // a newer Forest Service record (against() in tools/fetch_mvum.py)
    row(el, 'Idaho Parks lists it as', p.state);
    row(el, 'Sources disagree', p.differ);
    row(el, 'Warning', doubtWords(s, p));
    row(el, 'Remark from Idaho Parks', p.said);
    var n = document.createElement('p'), a = document.createElement('a');
    a.href = 'https://trails.idaho.gov/'; a.textContent = 'trails.idaho.gov'; a.target = '_blank'; a.rel = 'noopener noreferrer';
    n.className = 'parks-credit';
    n.append('Idaho Parks and Recreation, ', a, ', copy of ' + PARKS_DATE + '. For information: it does not prove a route is open.');
    el.appendChild(n);
  }
  var PARKS_DATE = 'December 26, 2026';      // written by tools/idaho_parks.py --fetch
  var ROAD_KIND = { main: LEGEND.roadMain.label, open: LEGEND.roadOpen.label, closed: LEGEND.roadClosed.label,
    unclear: LEGEND.roadUnclear.label, other: LEGEND.roadOther.label };
  // A well-known route that BLM lists as open, where a piece has no record of its own (tools/trail_names.py, whole()). Never said to be open.
  var CROSS = ' BLM\u2019s list does not cover it. Stay on the route, obey the signs, and ask before you go.';
  var VIA = { S: 'This piece crosses state land.' + CROSS, P: 'This piece crosses private land.' + CROSS,
    B: 'BLM\u2019s record has a gap here or draws the route a little differently. Obey the signs.', O: 'This piece is on land BLM does not manage.' + CROSS };
  function named(el, p) {                     // what tools/trail_names.py found out about a line's name
    row(el, 'Also called', p.also);
    row(el, 'Part of', p.part);
    if (p.level) row(el, 'Difficulty', p.level + ' (Utah\u2019s trail list, from the agencies)');
    row(el, 'Know first', p.about);
    var host = /^https:\/\/(?:www\.)?(?:(blm|nps|recreation)\.gov|(grandcountyutah)\.net|(azstateparks)\.com|(parks)\.nv\.gov|(pa)\.gov)\//.exec(p.url || '');
    if (!host) return;
    var a = document.createElement('a');
    a.href = p.url; a.textContent = { blm: 'BLM page', nps: 'Park page', grandcountyutah: 'Grand County page', recreation: 'Permit page', azstateparks: 'Arizona State Parks page', parks: 'Nevada State Parks page', pa: 'Game Commission page' }[host[1] || host[2] || host[3] || host[4] || host[5]]; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
    el.appendChild(a);
  }
  // Who drew a road or trail ("src", from tools/build_layers.py: keep SRC_CODE there in step), and the day it was copied (areas.json).
  var WHO = { F: 'Forest Service', B: 'BLM', U: 'USGS', O: 'OpenStreetMap', H: 'drawn by hand for this map from the photo', T: 'Forest Service topographic map',
    WA: 'Washington State', UT: 'Utah UGRC', CO: 'Colorado Parks and Wildlife', AZ: 'Arizona State Parks', NM: 'New Mexico State Parks',
    SD: 'South Dakota Game, Fish and Parks', NH: 'New Hampshire', VT: 'Vermont E911', WV: 'West Virginia Trail Inventory', VA: 'Virginia State Parks', KY: 'State of Kentucky', TN: 'Tennessee Wildlife Resources Agency', PA: 'Pennsylvania Game Commission', NC: 'North Carolina State Parks', NP: 'National Park Service', OR: 'Oregon Department of Forestry', CH: 'swisstopo', CHO: 'OpenStreetMap', ONO: 'OpenStreetMap', ONT: 'Ontario Trail Network', ONM: 'Ontario Ministry of Natural Resources', ED: 'El Dorado County', ID: 'Idaho Parks and Recreation', UB: 'Utah UGRC / BLM', AR: 'Arkansas State Parks and Natural Heritage Commission' };
  var KIND = { roads_added: 'roads', trails: 'trails', mvum_roads: 'mvum', mvum_trails: 'mvum', snow_trails: 'snow' };
  function copied(source, src, at) {          // 'Dec 26, 2026', or '' where the area does not say
    var days = atPoint(at).filter(function (x) { return under(x, at) && x.files.indexOf(source) >= 0; }).map(function (a) {
      return src === 'H' || src === 'ID' ? '' : src === 'O' || src === 'CHO' || src === 'ONO' ? a.osm : typeof a.got === 'object' ? a.got[KIND[source]] : a.got;
    });
    var day = days.every(function (x) { return x === days[0]; }) ? days[0] : '';      // on a border it is not known which area's copy this is
    var d = /^(\d{4})-(\d\d)-(\d\d)$/.exec(day || '');
    return d ? new Date(+d[1], +d[2] - 1, +d[3]).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : '';
  }
  function drawnBy(el, source, src, at) {
    var day = at && copied(source, src, at), who = KIND[source] === 'mvum' ? 'Forest Service' : WHO[src];
    if (who) row(el, 'Line from', who + (day ? ', copied ' + day : ''));
  }
  // Swiss records have their own classes and none of the US words fit: the lines of the popup, also used by js/files.js.
  var SWISS_CLASS = { 'Hiking trail': 'Signed hiking trail (yellow signs)', 'Mountain hiking trail': 'Mountain hiking trail (white-red-white marks): can be steep, narrow and exposed. For sure-footed hikers',
    'Alpine hiking trail': 'Alpine hiking trail (white-blue-white marks): can cross snow, glaciers, scree and rock with climbing. Only for experienced mountaineers with the right gear',
    'Via ferrata': 'Via ferrata: a secured climbing route. Climbing gear and experience needed', Path: 'Path, not a signed hiking route' };
  function swiss(source, p) {
    var road = source === 'roads_added', signed = SWISS_CLASS[road ? p.hike : p.use];
    return [road ? ['Status', p.kind === 'closed' ? 'Closed to vehicles' : p.kind === 'main' ? 'Main road' : 'Road or track. Whether you may drive it is not on record'] : ['Class', signed || p.use],
      road && signed ? ['Follows this road', signed] : null, p.note ? ['Limit', p.note] : null,
      ['Note', 'This map does not know what is open today, and many tracks here are closed to private cars: obey the signs.']].filter(Boolean);
  }
  function hikeSummary(el, at, props) {
    var summary = window.BCM.line && window.BCM.line.summary(at, props);
    if (!summary) return;
    var button = document.createElement('button'), result;
    button.type = 'button';
    button.className = 'hike-climb';
    function update() {
      var distance = summary.length < 160.9344 ? units.height(summary.length) : units.distance(summary.length, 1);
      // The climb follows the mapped line. Agency notes can describe a longer hike.
      button.textContent = distance + ' section · ' + (result ?
        'Climb ' + units.height(result.up) + ' · Descent ' + units.height(result.down) : 'Check climb');
    }
    update();
    button.updateUnits = update;
    button.addEventListener('click', function () {
      if (result || button.disabled) return;
      button.disabled = true;
      button.textContent = 'Measuring climb…';
      summary.climb().then(function (profile) {
        result = profile;
        update();
      }, function () {
        button.disabled = false;
        button.textContent = 'Climb unavailable · Try again';
      });
    });
    el.appendChild(button);
  }
  function ontarioRows(el, rows) {            // [label, words, link, the link's words] from js/ontario.js
    rows.forEach(function (r) {
      row(el, r[0], r[1]);
      if (!r[2]) return;
      var a = document.createElement('a');
      a.href = r[2]; a.textContent = r[3]; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'site-link';
      el.appendChild(a);
    });
  }
  // A nearby line can be picked across a gap. Qualify the tap without changing the route.
  function tappedProperties(feature, privateGround, unknownGround) {
    var p = feature.properties;
    if (feature.layer.source === 'roads_added' && p.open && !p.via) {
      if (privateGround) return Object.assign({}, p, { via: 'P', privateSpot: true });
      if (unknownGround) return Object.assign({}, p, { via: '?', unknownSpot: true });
    }
    return p;
  }

  // A BLM route number can cover open and closed sections in the same area.
  function sectionNotice(p, at) {
    var id = p.id || p.name;
    if (!at || !p.open || p.src !== 'B' || !/^[BD]\d{3,4}$/.test(id)) return '';
    var closed = atPoint(at).some(function (a) {
      var roads = parts.roads_added && parts.roads_added[a.id];
      return roads && roads.some(function (f) {
        var other = f.properties;
        return other.src === 'B' && other.kind === 'closed' && (other.id || other.name) === id;
      });
    });
    return closed ? 'BLM marks other sections of ' + id + ' closed to motor vehicles. Check each section before riding.' : '';
  }

  function describe(f, land, at, props) {
    var p = props || f.properties || {}, el = document.createElement('div');
    el.className = 'pop';
    var h = document.createElement('h3');
    el.appendChild(h);
    var s = f.layer.source;
    if (s === 'mvum_roads' || s === 'mvum_trails') {
      h.textContent = (s === 'mvum_roads' ? 'MVUM road ' : 'MVUM trail ') + (p.name || p.id || '');
      row(el, 'Number', p.name ? p.id : '');
      if (p.name === 'Rubicon Trail' && p.id === '16E75') row(el, 'Source', 'Tahoe National Forest MVUM');
      row(el, 'Rule', p.rule);
      vehicleRows(s, p, at).forEach(function (w) { machine(el, w[0], w[1], w[2]); });
      row(el, 'Warning', VEHICLES.nameDiffers(p));
      named(el, p); if (p.unsure) row(el, 'Warning', 'This record contradicts itself: its dates name more vehicles or days than its rule allows. The stricter rule is shown. Check the printed map.');
      if (/^TRBM\d/.test(p.id || '')) row(el, 'Width', 'The width limit at Brown Mountain was not confirmed for this map. Ask the Grandfather Ranger District before you bring a UTV.');
      if (p.nodates) row(el, 'Warning', 'Open only part of the year by its rule, but the dates are not in the record. Ask the ranger district before you go.');
      else if (!p.state_ask && (!p.wide && p.ask_car || p.ask_atv || p.ask_motorcycle)) row(el, 'Warning', 'The record leaves out some dates. Check the printed map or ask the ranger district.');
      row(el, 'Sources disagree', VEHICLES.stateWords(p));
      parks(el, p, s);
      parkSays(el, p.park);
      drawnBy(el, s, '', at);
      row(el, 'Note', 'The printed Forest Service motor vehicle use map is the legal authority.');
      if (isRubicon(s, p)) rubiconSays(el);
    } else if ((s === 'trails' || s === 'roads_added') && /^CH/.test(p.src || '')) {
      h.textContent = p.name || (s === 'trails' ? p.use || 'Trail' : 'Road');
      swiss(s, p).forEach(function (r) { row(el, r[0], r[1]); });
      drawnBy(el, s, p.src, at);
    } else if ((s === 'trails' || s === 'roads_added') && /^ON/.test(p.src || '')) {
      h.textContent = p.name || (s === 'trails' ? 'Trail' : 'Road');
      if (s === 'trails' && !p.motor) hikeSummary(el, at, p);
      window.ONTARIO.lines(s, p).forEach(function (r) {
        var part = document.createElement('div');
        if (r[0] === 'Pass or permit') part.dataset.pass = p.park;      // js/permits.js takes it away where its own list says the same
        ontarioRows(part, [r]); el.appendChild(part);
      });
      drawnBy(el, s, p.src, at);
    } else if (s === 'trails') {
      h.textContent = p.name || 'Trail';
      if (!p.motor) hikeSummary(el, at, p);
      row(el, 'Status', p.shut ? VEHICLES.nameShut : VEHICLES.nameSays(p.name));
      if (p.shut && !p.vehicle) { /* no word about its use: it is not a trail to plan on */ } else if (p.vehicle) {
        row(el, 'Trail class', p.vehicle);
        row(el, 'Inventory status', p.status);
      } else if (p.by === 'OpenStreetMap / BLM Utah OHV area') {
        row(el, 'Use', land && /an open riding area$/.test(land.properties.name || '') ? 'Mapped track in an area BLM lists as open to motor vehicles, on and off the tracks' : 'Mapped track in a BLM OHV area. Vehicle access on this track is unconfirmed.');
      } else if (p.by === 'Utah UGRC / BLM' && p.motor) {
        row(el, 'Use', 'OHV route. Vehicle classes and width limits are unconfirmed.');
      } else row(el, 'Use', p.src === 'NP' ? 'National park trail: not for motor vehicles' : LEGEND[p.wilderness ? 'trailWilderness' : p.motor ? p.unsure || p.about === BY_NAME ? 'trailMotorName' : 'trailMotor' : 'trailOther'].label);
      if (p.rating) row(el, 'BLM rating', p.rating);
      var idaho = /^Idaho Parks/.test(p.by || ''), open = /no decision on record/.test(p.note || '') && !p.motor;
      if (!idaho) row(el, /^OpenStreetMap/.test(p.by || '') ? 'Mapped as' : p.unsure || /^Bureau of Land Management/.test(p.by || '') ? 'Recorded as' : p.by ? 'State lists it as' : /^State record/.test(p.note || '') ? 'Recorded as' : VIA[p.via] ? 'BLM lists the route as' : 'BLM lists it as', p.use);
      if ((p.motor || (idaho && open)) && p.use) {
        vehicleRows(s, p, at).forEach(function (r) { machine(el, r[0], r[1], r[2]); });
      }
      if (p.motor && VIA[p.via]) row(el, 'Why', VIA[p.via]);
      row(el, /no decision on record|^Motor use not confirmed/.test(p.note || '') ? 'Riding' : 'Limit', p.note && p.note.replace('Motorcycles only', 'Of motor vehicles, only motorcycles'));      // bicycles and walkers are not kept out
      if (!p.motor && !p.vehicle) row(el, 'Season', 'Check permits and local closures before you go.');
      parkSays(el, p.park);
      named(el, p);
      parks(el, p, s);
      if (p.by && !idaho) row(el, 'Source', p.by + '. For information only: it does not prove the trail is open.');
      else if (/^State record: motor/.test(p.note || '')) row(el, 'Source', 'Only the state’s record says that motor vehicles are allowed: it does not prove the trail is open.');
      var dnr = p.by && DNR[p.by.split(' state trail records')[0]];
      if (dnr) {
        var a = document.createElement('a'), says = document.createElement('p');
        a.href = dnr; a.target = '_blank'; a.rel = 'noopener'; a.textContent = 'The state DNR’s own trail maps decide';
        says.appendChild(a); el.appendChild(says);
      }
      if (p.vehicle || p.by === 'Utah UGRC / BLM' || p.by === 'OpenStreetMap / BLM Utah OHV area') row(el, 'Season', 'No dates listed. Check current closures.');
      if (isRubicon(s, p)) rubiconSays(el);
      else if (p.motor) row(el, 'Note', 'Ask the ' + (p.by ? 'land manager' : 'BLM office') + ' for current rules, seasons and vehicle width.');
      drawnBy(el, s, p.src, at);
    } else if (s === 'roads_added') {
      h.textContent = p.name || (p.id ? 'Road ' + p.id : 'Road');
      if (p.by) {
        row(el, 'Source', p.by);
        row(el, 'Access', 'Vehicle classes and season unconfirmed. Check county rules and closures.');
      }
      var called = VEHICLES.nameSays(p.name), limits = vehicleRows(s, p, at);
      var court = VEHICLES.court(p.note);
      if (court) called = 'Closed to off-highway recreation by court order.';
      if ((p.privateSpot || p.unknownSpot) && !called) called = 'Check access here. BLM lists the nearby road as open.';
      var status = row(el, 'Status', called || (p.open ? VEHICLES.openStatus(p, limits.length) : VIA[p.via] ? 'Part of a route BLM lists as open' + (p.via === 'B' ? ', but no record for this piece' : ', but not listed open here') : /^Park rule/.test(p.note || '') && p.kind === 'other' ? 'Road in a national park, status unknown' : p.kind === 'closed' && /closed to (public )?motor vehicles/.test(p.note || '') ? 'Closed to motor vehicles' : ROAD_KIND[p.kind] || ROAD_KIND.other));
      if (!called && !p.note && !p.by && !p.off && !p.differs && !p.via && !p.open && p.kind === 'other') el._roadStatus = status;
      row(el, 'Other sections', sectionNotice(p, at));
      limits.forEach(function (r) { machine(el, r[0], r[1], r[2]); });
      if (p.privateSpot) row(el, 'Why', 'The land record shows private property at this spot. Check signs and ask before crossing.');
      else if (p.unknownSpot) row(el, 'Why', 'No land record here. Check the signs and ask before crossing.');
      else if (VIA[p.via]) row(el, 'Why', VIA[p.via]);
      if (p.off) row(el, 'BLM', 'Here motor vehicles may use only the routes on BLM\u2019s list, and this one is not on it. Ask BLM before you drive it.');
      if (p.differs) row(el, 'Doubt', 'OpenStreetMap marks it closed or private. Check the signs and ask the land manager.');
      row(el, 'Limit', p.note);
      if (court) {
        var box = document.createElement('div');
        box.dataset.court = court.link;                // js/permits.js takes it away where its own notice says the same
        row(box, 'Why', court.why);
        var page = document.createElement('a'), line = document.createElement('p');
        page.href = court.link; page.target = '_blank'; page.rel = 'noopener noreferrer'; page.textContent = 'BLM\u2019s page on this closure';
        line.appendChild(page); box.appendChild(line); el.appendChild(box);
      }
      parks(el, p, s);
      if (!p.motor && !p.vehicle) row(el, 'Season', 'Check local closures before you go.');
      parkSays(el, p.park);
      named(el, p);
      drawnBy(el, s, p.src, at);
    } else if (s === 'tax_lots') {
      h.textContent = 'Private property';
      row(el, 'Note', 'Lines are approximate, not a survey.');
    } else if (s === 'wilderness') {
      h.textContent = p.name || 'Wilderness';
      row(el, 'Land', land && (land.properties.name || '').replace(/, an open riding area$/, ''));      // open to riding outside the wilderness only
      row(el, 'Rule', 'No motor vehicles or bicycles.');
    } else if (s === 'creeks' || s === 'lakes') {
      h.textContent = p.name || (s === 'lakes' ? 'Lake or pond' : 'Creek');
      row(el, 'Water', s === 'lakes' ? 'Lake, pond or reservoir' : 'Creek or river');
    } else if (s === 'sites' && p.icon === 'siteMedical' && window.MEDICAL) {
      h.textContent = p.name;
      MEDICAL.says(p, ((at && regionAt(at)) || region).id).forEach(function (r) { row(el, r[0], r[1]); });
      row(el, 'Note', p.note);
    } else if (s === 'sites' && p.src === 'CH') {
      h.textContent = p.name;
      row(el, 'What', p.what || LEGEND[p.icon].label);
      row(el, 'Source', 'swisstopo');
      row(el, 'Note', { siteHut: 'Opening times, beds and prices are not on record. Many huts are closed or have no staff outside the season: call ahead.', siteCamp: 'Season, fees and rules are not on record: ask before you go.',
        siteLift: 'Timetables are not on record. Many lifts stand still between seasons and in bad weather: ask the operator.' }[p.icon] || 'Fees, time limits and winter closures are not on record: read the signs.');
    } else if (s === 'sites' && p.src === 'ON') {
      h.textContent = p.name;
      row(el, 'What', p.what || LEGEND[p.icon].label);
      row(el, 'Fee', p.fee);
      if (window.ONTARIO.passes[p.park]) ontarioRows(el, window.ONTARIO.lines('site', p));
      row(el, 'Source', p.by === 'O' ? 'OpenStreetMap volunteers' : 'Province of Ontario (Land Information Ontario)');
      row(el, 'Note', 'It may be closed, full, or need a reservation or a fee: check before you go, and obey the signs.');
    } else if (s === 'sites') {
      h.textContent = p.name;
      var siteType = LEGEND[p.icon] && LEGEND[p.icon].label;
      if (p.icon === 'siteCamp' && p.url === 'https://www.blm.gov/visit/moonflower-canyon') siteType = 'Day use · Check before camping';
      if (p.icon === 'siteCamp' && /^(Hatch Point|Windwhistle) Campground$/.test(p.name) &&
          p.status && p.status.indexOf('No motorhomes or trailers') >= 0) siteType = 'Campground';
      row(el, 'What', siteType);
      row(el, 'Status', p.status);
      row(el, 'Boats', p.boat);
      row(el, 'On', p.on);
      row(el, 'Season', p.season);
      row(el, 'Nearest motor trail', p.motor && p.motor + '. That does not mean you may ride from here: ask first.');
      row(el, 'Fee', p.fee);
      row(el, 'Toilets', p.toilets);
      row(el, 'Water', p.water);
      parkSays(el, p.park);
      [['url', /^https:\/\/www\.blm\.gov\//.test(p.url || '') ? 'BLM page' : /^https:\/\/www\.nps\.gov\//.test(p.url || '') ? 'Park page' : /^https:\/\/www\.grandcountyutah\.net\//.test(p.url || '') ? 'Grand County page' : 'Forest Service page'], ['reserve', 'Reserve at recreation.gov']].forEach(function (d) {
        if (!p[d[0]] || !/^https:\/\/www\.((fs\.usda|recreation|blm|nps)\.gov|grandcountyutah\.net)\//.test(p[d[0]])) return;
        var a = document.createElement('a');
        a.href = p[d[0]]; a.textContent = d[1]; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
        el.appendChild(a);
      });
      row(el, 'Note', p.note || 'From Forest Service records. Seasons, fees and closures change: check before you go.');
    } else if (s === 'fires' || s === 'fire_points') {
      window.BCM.fires.describe(el, h, row, p);
    } else if (s.indexOf('airport') === 0) {
      window.BCM.airports.describe(el, h, row, p, s);
    } else if (s === 'burns') {
      h.textContent = (p.name || 'Unnamed') + ' fire, ' + p.year;
      row(el, 'Burned', p.acres ? function () { return units.area(p.acres) + ' in all'; } : '');
      row(el, 'Note', 'From the interagency fire history. Burned forest has dead trees that fall: take care in wind.');
    } else if (s === 'hunt_areas') {
      h.textContent = p.name || 'Hunting area';
      row(el, 'What', /motorized hunting rule/.test(p.name) ? 'In these dates big game hunters may use motor vehicles only on open, established roads fit for full-sized cars. There are exceptions. It is not a road closure.' : LEGEND[p.kind === 'travel' ? 'huntTravel' : 'huntAccess'].label);
      row(el, 'Area number', p.num);
      row(el, 'Note', 'For reference only. Dates and rules are in the state regulations: California Department of Fish and Wildlife, Colorado Parks and Wildlife, Oregon Department of Fish and Wildlife, Idaho Fish and Game, Kansas Department of Wildlife and Parks, Maine Department of Inland Fisheries and Wildlife, Montana Fish, Wildlife & Parks, Nebraska Game and Parks Commission, Nevada Department of Wildlife, New Mexico Department of Wildlife, New Hampshire Fish and Game Department, North Carolina Wildlife Resources Commission, South Dakota Game, Fish and Parks, Vermont Fish and Wildlife Department, Virginia Department of Wildlife Resources, West Virginia Division of Natural Resources, Utah Division of Wildlife Resources, Washington Department of Fish and Wildlife, or Wyoming Game and Fish Department.');
    } else if (s === 'buildings') {
      h.textContent = 'Building';
      row(el, 'Height', function () {
        return (p.s === 'floors' ? 'about ' : '') + units.height(p.t) + (p.s === 'floors' ? ', worked out from its ' + p.f + ' floors' : p.s === 'told' ? ', from OpenStreetMap volunteers' : ' to its highest roof, measured from the air in ' + p.s);
      });
    } else if (s === 'gates') {
      h.textContent = p.name || p.kind;
      row(el, 'What', p.name ? p.kind : '');
      row(el, 'Access', p.state);
      row(el, 'Note', (p.src === 'ON' ? 'From the province’s list of road barriers.' : 'From OpenStreetMap volunteers.') + ' It may be open, locked or gone: obey what is posted.');
    } else if (s === 'springs') {
      h.textContent = p.name || 'Spring';
      row(el, 'Note', 'From USGS records. It can be dry, and the water is not tested: treat it before drinking.');
    } else if (s === 'mines') {
      h.textContent = p.name || p.kind;
      row(el, 'What', p.name ? p.kind : '');
      row(el, 'Mined for', p.ore);
      if (p.url && /^https:\/\/mrdata\.usgs\.gov\//.test(p.url)) {
        var m = document.createElement('a');
        m.href = p.url; m.textContent = 'USGS record'; m.rel = 'noopener'; m.target = '_blank'; m.className = 'site-link';
        el.appendChild(m);
      }
      row(el, 'Warning', 'Old mines are dangerous: stay out of shafts, tunnels and buildings. The spot can be hundreds of feet off, and it may be a private claim.');
    } else if (s === 'ski_areas') {
      h.textContent = p.name;
      el.setAttribute('data-ski', p.id);
      closedFirst(el, SKI.find(function (x) { return x.id === p.id; }));
      row(el, 'Note', 'Unofficial. Runs and lifts open and close daily: follow ski patrol, ropes and signs.');
    } else if (s === 'backcountry') {
      return backcountrySays(BACKCOUNTRY.find(function (b) { return b.id === p.id; }));
    } else if (s === 'ski_lifts' && p.src === 'CH') {
      h.textContent = p.name || p.type;
      row(el, 'What', p.name ? p.type : '');
      row(el, 'Source', 'swisstopo');
      row(el, 'Note', 'Timetables are not on record. Many lifts stand still between seasons and in bad weather, and some take skiers only: ask the operator.');
    } else if (s === 'ski_runs' || s === 'ski_lifts') {
      h.textContent = p.name || (s === 'ski_runs' ? 'Ski run' : 'Ski lift');
      closedFirst(el, SKI.find(function (x) { return x.name === p.resort; }));
      row(el, 'What', s === 'ski_lifts' ? p.type : LEGEND[{ green: 'skiEasy', blue: 'skiMore', expert: 'skiExpert' }[p.color] || 'skiMost'].label);
      row(el, 'Drop', p.drop_ft ? function () { return units.height(p.drop_ft * 0.3048) + ' over ' + units.distance(p.length_ft * 0.3048, 1); } : '');
      row(el, 'Steepness', typeof p.steep === 'number' ? function () { return 'average ' + p.avg + '°, steepest ' + units.height(30.48) + ' about ' + p.steep + '°'; } : '');
      row(el, 'Note', p.resort + ', unofficial. Follow ski patrol, ropes and signs.');
    } else if (s === 'snow_trails') {
      h.textContent = p.name || 'Snowmobile trail';
      row(el, 'Number', p.id);
      row(el, 'Use', LEGEND.trailSnow.label);
      snowSays(el, p, at);
    } else if (s === 'land' && region.id === 'CH') {
      h.textContent = p.name || p.kind;
      if (p.kind === 'No data') row(el, 'Note', 'This map has no roads, trails or protected areas here, only the map pictures. Close in, the topo map is empty too: switch to Satellite.');
      else {
        row(el, 'Protected area', p.kind);
        if (/wildlife reserve/.test(p.kind)) row(el, 'Rules', 'Stay on the marked and permitted ways, and in winter on the marked routes only. Dogs and other uses can be limited: read the signs and ask the canton.');
        if (/national park/i.test(p.kind)) row(el, 'Rules', 'Leaving the marked paths is forbidden, dogs are not allowed even on a lead, and the park is closed in winter. From the park’s own rules (nationalpark.ch, read December 26, 2026).');
        row(el, 'Source', 'Federal Office for the Environment (FOEN). Boundaries are approximate. Cantonal and local reserves and wildlife quiet zones are not on this map.');
      }
    } else if (s === 'land' && (((at && regionAt(at)) || region).id === 'ON' || p.kind === 'No data')) {
      h.textContent = p.name || p.kind;
      ontarioRows(el, window.ONTARIO.land(p));
    } else if (s === 'land') {
      h.textContent = p.name || p.kind;
      if (p.name && String(p.name).toLowerCase().indexOf(String(p.kind).toLowerCase()) < 0) row(el, 'Land', p.kind);
      landRule(el, f);
      if (p.name === SHARED) {
        sharedSays(el);
      } else if (p.kind === 'Military land') row(el, 'Warning', 'Access is limited and can be dangerous (live firing). Stay out unless the installation says it is open, and obey what is posted.');
      if (p.kind === 'Tribal land') row(el, 'Access', 'The tribe’s rules apply here, and a state license may not be enough. Get the tribe’s permission before you enter, camp, hunt, fish or ride: ask the tribal office.');
      if (/an open riding area$/.test(p.name || '')) row(el, 'Riding', 'BLM lists the whole area as open to motor vehicles, not only its routes. Parts can be closed, and rules on permits and flags differ: ask BLM and follow the signs.');
      if (/State Trust Land$/.test(p.name || '')) row(el, 'Access', 'Closed to the public unless Colorado Parks and Wildlife leases it for hunting and fishing. Those pieces are usually open Sept 1 to the end of February, with a license: turn on the hunting layer to see them, and obey the signs.');
      if (/^Arizona state land/.test(p.name || '')) row(el, 'Access', 'State Trust land is not public land. You need the Arizona State Land Department’s recreation permit to hike, ride, camp or picnic there; licensed hunters and anglers in season do not. An off-highway vehicle decal covers only crossing it, on existing roads and trails. Leased and closed pieces are off limits: obey the signs. A few pieces belong to other state offices.');
      if (/^New Mexico State Trust land/.test(p.name || '')) row(el, 'Access', 'State Trust land is not public land. You need the New Mexico State Land Office’s recreational access permit, and driving off the roads is not allowed. Hunters and anglers have their own rules: ask the Land Office. Obey the signs.');
      var source = document.createElement('p');
      source.textContent = landFrom(at) + ' · Boundaries are approximate';
      el.appendChild(source);
    } else if (s === 'none') {
      h.textContent = 'Public land';
      row(el, 'Note', 'The county lists this lot as public. The records here do not say who manages it.');
    } else { return null; }
    return el;
  }
  var TAP = ['fires-icon', 'backcountry-icon', 'ski-icon', 'airport-icon', 'air-gates', 'air-spots', 'air-inside', 'sites-icon', 'mines-icon', 'gates-icon', 'springs-icon', 'ride-roads', 'ride-open', 'ride-trails', 'ride-blm', 'ride-unsure', 'ride-ask-roads', 'ride-ask-trails', 'ride-ask-open', 'mvr-solid', 'mvr-dash', 'mvt-solid', 'mvt-dash', 'trails-motor', 'trails-motor-name', 'trails-wild', 'trails-swiss', 'trails-ferrata', 'trails-other', 'trails-shut', 'snow-line', 'ski-lifts', 'ski-runs',
    'roads-main', 'roads-solid', 'roads-dash', 'air-terminal', 'creeks-line', 'lakes-fill', 'fires-fill', 'hunt-areas-fill', 'burns-fill', 'lots-fill', 'wild-fill', 'land-fill'];
  // Keyboard: with the map focused, Enter shows what is at the center of the map.
  map.getCanvas().setAttribute('aria-label', 'Trail map. Use arrow keys to pan, plus and minus to zoom, and Enter to inspect the center.');
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Enter' || ev.target !== map.getCanvas()) return;
    ev.preventDefault();
    var c = map.getCenter();
    inspect({ point: map.project(c), lngLat: c });
  }, true);
  map.on('click', function (e) {
    var t = e.originalEvent && e.originalEvent.target;
    if (t && t.closest && t.closest('.maplibregl-marker')) return;      // a marker opens its own popup
    if (e.originalEvent && e.originalEvent.detail > 1) return;          // the second click of a double click: that one zooms
    if (Date.now() - heldAt > 700) { tappedAt = Date.now(); inspect(e); }
  });
  // A double click or double tap zooms at that spot. Its first half has opened the card: away with it again. The card waits that long
  // before it moves the map to make room for itself (fitMenu), or its move would stop the zoom.
  var tappedAt = 0, TWICE = 320;
  map.on('zoomstart', function (e) {
    if (!e.originalEvent || Date.now() - tappedAt > 600 || !/^(dblclick|touchend)$/.test(e.originalEvent.type)) return;
    tappedAt = 0;
    if (spot) spot.remove();
  });
  // On tilted ground the library's own double click slides off the spot. So the view one step nearer is worked out first, on a copy:
  // zoom, see where the spot has gone, move the middle by that much, and again until it stays put. Then the map goes there.
  map.on('dblclick', function (e) {
    var land = map.terrain;
    if (!land || (window.BCM.stand && window.BCM.stand.on())) return;
    e.preventDefault();
    tappedAt = 0;
    if (spot) spot.remove();
    var t = map.transform.clone(), step = e.originalEvent.shiftKey ? -1 : 1;
    t.zoom = Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), t.zoom + step));
    for (var i = 0; i < 12; i++) {
      var now = t.locationPoint(e.lngLat, land), off = now.sub(e.point);
      if (off.mag() < 0.5) break;
      t.center = t.pointLocation(t.centerPoint.add(off));
      t.elevation = land.getElevationForLngLatZoom(t.center, t.tileZoom);
    }
    setTimeout(function () { map.easeTo({ center: t.center, zoom: t.zoom, duration: 300 }); }, 0);      // the library stops any move while it handles the click
  });

  // ---- Coordinates of any spot: right-click, or press and hold on a phone -----
  // Worked out on this device from the map itself. Nothing is sent anywhere.
  var spot = null, mine = null, hold = null, holdAt = null, heldAt = 0, spotSerial = 0;
  var sharedDismissed = false;
  // The maps on downloads.html and the area each one covers (west, south, east, north).
  // Keep in step with downloads.html when a sheet is published.
  var RELEASE = 'https://github.com/peptoklife/trailcheat/releases/download/';
  // Ski areas with their own 3D map (ski/<name>/, made by tools/import_ski.py), and the ground each one covers.
  // state: of its base area. acres: skiable, as the resort or the Forest Service gives it, or its state's ski association; left out where none does (all read again on 28 December 2026).
  var SKI = [{ id: 'bogus-basin', name: 'Bogus Basin', state: 'ID', acres: 2600, at: 'ski/bogus-basin/', box: [-116.12489, 43.74995, -116.05449, 43.78823],
    snotel: '978:ID:SNTL', zone: -8, report: 'https://bogusbasin.org/your-mountain/conditions-webcams/' },
    { id: 'brundage', name: 'Brundage Mountain', state: 'ID', acres: 1920, at: 'ski/brundage/', box: [-116.1735, 44.9829, -116.1185, 45.0199],
      snotel: '370:ID:SNTL', zone: -8, station: 'Brundage Reservoir, 3 miles north', report: 'https://brundage.com/' },
    // No acres: no page found that states them (28 December 2026)
    { id: 'anthony-lakes', name: 'Anthony Lakes', state: 'OR', at: 'ski/anthony-lakes/', box: [-118.24674, 44.95149, -118.23235, 44.96725], report: 'https://anthonylakes.com/berts-daily-report/' },
    { id: 'chipmunk-hill', name: 'Chipmunk Ski Hill', state: 'ID', at: 'ski/chipmunk-hill/', box: [-114.32457, 44.46617, -114.31848, 44.47255] },
    { id: 'discovery', name: 'Discovery Ski Area', state: 'MT', acres: 2200, at: 'ski/discovery/', box: [-113.28549, 46.2457, -113.21887, 46.28203],
      snotel: '850:MT:SNTL', zone: -8, station: 'Warm Springs, 4 miles away, near the height of the top', report: 'https://skidiscovery.com/trail-report/' },
    { id: 'ferguson-ridge', name: 'Ferguson Ridge', state: 'OR', at: 'ski/ferguson-ridge/', box: [-117.11819, 45.27343, -117.10614, 45.28344], report: 'https://www.skifergi.com/' },
    { id: 'little-ski-hill', name: 'Little Ski Hill', state: 'ID', at: 'ski/little-ski-hill/', box: [-116.16601, 44.92514, -116.15616, 44.93155],
      snotel: '319:ID:SNTL', zone: -8, station: 'Bear Basin, 2 miles away', report: 'https://payettelakesskiclub.org/pages/little-ski-hill' },
    { id: 'lost-trail', name: 'Lost Trail', state: 'MT', acres: 1800, at: 'ski/lost-trail/', box: [-113.97345, 45.67841, -113.94153, 45.71044],
      snotel: '727:MT:SNTL', zone: -8, station: 'Saddle Mountain, half a mile away', report: 'https://losttrail.com/' },
    { id: 'montana-snowbowl', name: 'Montana Snowbowl', state: 'MT', at: 'ski/montana-snowbowl/', box: [-114.03087, 47.0061, -113.9814, 47.03979],
      snotel: '901:MT:SNTL', zone: -8, station: 'Stuart Mountain, 4 miles away, near the height of the top', report: 'https://www.montanasnowbowl.com/trails-report/index.php' },
    { id: 'rotarun', name: 'Rotarun', state: 'ID', at: 'ski/rotarun/', box: [-114.36852, 43.49116, -114.36217, 43.4986], report: 'https://www.rotarun.org/' },
    { id: 'soldier-mountain', name: 'Soldier Mountain', state: 'ID', acres: 1150, at: 'ski/soldier-mountain/', box: [-114.85503, 43.48094, -114.8271, 43.49775],
      snotel: '769:ID:SNTL', zone: -8, station: 'Soldier Ranger Station, at the foot of the mountain', report: 'https://soldiermountain.com/' },
    { id: 'sun-valley-bald-mountain', name: 'Sun Valley, Bald Mountain', state: 'ID', acres: 2533, at: 'ski/sun-valley-bald-mountain/', box: [-114.41254, 43.64203, -114.36637, 43.68468], report: 'https://www.sunvalley.com/mountain-report' },
    { id: 'sun-valley-dollar-mountain', name: 'Sun Valley, Dollar Mountain', state: 'ID', at: 'ski/sun-valley-dollar-mountain/', box: [-114.35396, 43.67323, -114.33354, 43.69183], report: 'https://www.sunvalley.com/mountain-report' },
    { id: 'tamarack', name: 'Tamarack Resort', state: 'ID', acres: 1610, at: 'ski/tamarack/', box: [-116.16536, 44.6657, -116.11925, 44.70076], report: 'https://tamarackidaho.com/snow-report' },
    { id: 'powder-mountain', name: 'Powder Mountain', state: 'UT', acres: 5000, at: 'ski/powder-mountain/', box: [-111.80752, 41.35798, -111.73310, 41.40046],
      snotel: '1300:UT:SNTL', zone: -8, report: 'https://powdermountain.com/conditions' },
    { id: 'park-city', name: 'Park City Mountain', state: 'UT', acres: 7300, at: 'ski/park-city/', box: [-111.60055, 40.60813, -111.49692, 40.70054],
      snotel: '814:UT:SNTL', zone: -8, station: 'Thaynes Canyon, 9,260 ft', report: 'https://www.parkcitymountain.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'palisades-tahoe', name: 'Palisades Tahoe', state: 'CA', acres: 6000, at: 'ski/palisades-tahoe/', box: [-120.28437, 39.13356, -120.21656, 39.20638],
      snotel: '784:CA:SNTL', zone: -8, station: '8,010 ft', report: 'https://www.palisadestahoe.com/mountain-information/mountain-report' },
    { id: 'big-sky', name: 'Big Sky', state: 'MT', acres: 5850, at: 'ski/big-sky/', box: [-111.46054, 45.24602, -111.35684, 45.32213],
      snotel: '590:MT:SNTL', zone: -8, station: 'Lone Mountain, 8,820 ft', report: 'https://www.bigskyresort.com/current-conditions' },
    { id: 'heavenly', name: 'Heavenly', state: 'CA', acres: 4800, at: 'ski/heavenly/', box: [-119.94433, 38.91215, -119.87959, 38.96728],
      snotel: '518:CA:SNTL', zone: -8, station: 'Heavenly Valley, 8,540 ft', report: 'https://www.skiheavenly.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'deer-valley', name: 'Deer Valley', state: 'UT', acres: 4300, at: 'ski/deer-valley/', box: [-111.52903, 40.58702, -111.43730, 40.64300],
      snotel: '814:UT:SNTL', zone: -8, station: 'Thaynes Canyon, 9,260 ft, 3 miles west', report: 'https://www.deervalley.com/explore-the-mountain/mountain-report' },
    { id: 'mt-bachelor', name: 'Mt. Bachelor', state: 'OR', acres: 4323, at: 'ski/mt-bachelor/', box: [-121.71938, 43.96394, -121.64826, 44.00447], report: 'https://www.mtbachelor.com/the-mountain/lift-trail-report/' },
    { id: 'mammoth-mountain', name: 'Mammoth Mountain', state: 'CA', acres: 3500, at: 'ski/mammoth-mountain/', box: [-119.05719, 37.62320, -118.98378, 37.65503], report: 'https://www.mammothmountain.com/on-the-mountain/mountain-report' },
    { id: 'northstar', name: 'Northstar California', state: 'CA', acres: 3170, at: 'ski/northstar/', box: [-120.15835, 39.23604, -120.11594, 39.28156], report: 'https://www.northstarcalifornia.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'whitefish-mountain', name: 'Whitefish Mountain', state: 'MT', acres: 3000, at: 'ski/whitefish-mountain/', box: [-114.36979, 48.47747, -114.31882, 48.51990], report: 'https://skiwhitefish.com/snowreport/' },
    { id: 'snowbasin', name: 'Snowbasin', state: 'UT', acres: 3000, at: 'ski/snowbasin/', box: [-111.88619, 41.18147, -111.83946, 41.22209], report: 'https://www.snowbasin.com/the-mountain/mountain-report/' },
    { id: 'schweitzer', name: 'Schweitzer', state: 'ID', acres: 2900, at: 'ski/schweitzer/', box: [-116.64652, 48.35685, -116.59519, 48.39915],
      snotel: '738:ID:SNTL', zone: -8, station: 'Schweitzer Basin, 6,090 ft', report: 'https://www.schweitzer.com/mountain-info/mountain-report' },
    { id: 'vail', name: 'Vail', state: 'CO', acres: 5317, at: 'ski/vail/', box: [-106.40169, 39.56307, -106.29979, 39.64287],
      snotel: '842:CO:SNTL', zone: -8, station: 'Vail Mountain, 10,290 ft', report: 'https://www.vail.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'steamboat', name: 'Steamboat', state: 'CO', acres: 3741, at: 'ski/steamboat/', box: [-106.80395, 40.43382, -106.73788, 40.47706],
      snotel: '457:CO:SNTL', zone: -8, station: 'Dry Lake, 8,240 ft, 4 miles north', report: 'https://www.steamboat.com/the-mountain/mountain-report' },
    { id: 'snowmass', name: 'Snowmass', state: 'CO', acres: 3342, at: 'ski/snowmass/', box: [-106.9847, 39.16003, -106.91588, 39.21285], report: 'https://www.aspensnowmass.com/four-mountains/snowmass/snow-and-grooming-report' },
    { id: 'keystone', name: 'Keystone', state: 'CO', acres: 3149, at: 'ski/keystone/', box: [-105.96157, 39.53776, -105.90715, 39.60584], report: 'https://www.keystoneresort.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'winter-park', name: 'Winter Park', state: 'CO', acres: 3095, at: 'ski/winter-park/', box: [-105.80197, 39.83667, -105.75433, 39.89119],
      snotel: '335:CO:SNTL', zone: -8, station: 'Berthoud Summit, 11,300 ft, 3 miles south', report: 'https://www.winterparkresort.com/the-mountain/mountain-report' },
    { id: 'breckenridge', name: 'Breckenridge', state: 'CO', acres: 2908, at: 'ski/breckenridge/', box: [-106.11377, 39.45091, -106.04759, 39.49985],
      snotel: '415:CO:SNTL', zone: -8, station: 'Copper Mountain, 10,500 ft, 3 miles west', report: 'https://www.breckenridge.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'copper-mountain', name: 'Copper Mountain', state: 'CO', acres: 2538, at: 'ski/copper-mountain/', box: [-106.18412, 39.45562, -106.13642, 39.49972],
      snotel: '415:CO:SNTL', zone: -8, station: 'Copper Mountain, 10,500 ft', report: 'https://www.coppercolorado.com/the-mountain/trail-lift-info/winter-trail-report/' },
    { id: 'beaver-creek', name: 'Beaver Creek', state: 'CO', acres: 2082, at: 'ski/beaver-creek/', box: [-106.56423, 39.56608, -106.49339, 39.63359],
      snotel: '1040:CO:SNTL', zone: -8, station: 'McCoy Park, 9,500 ft', report: 'https://www.beavercreek.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'telluride', name: 'Telluride', state: 'CO', acres: 2000, at: 'ski/telluride/', box: [-107.86473, 37.8841, -107.81364, 37.93939],
      snotel: '1344:CO:SNTL', zone: -8, station: 'Alta Lakes, 11,290 ft', report: 'https://tellurideskiresort.com/snow-report/' },
    { id: 'loveland', name: 'Loveland', state: 'CO', acres: 1800, at: 'ski/loveland/', box: [-105.9262, 39.6641, -105.87375, 39.69367],
      snotel: '602:CO:SNTL', zone: -8, station: 'Loveland Basin, 11,410 ft', report: 'https://skiloveland.com/trail-lift-report/' },
    // No acres: its own page says only "over 1,600" (28 December 2026)
    { id: 'purgatory', name: 'Purgatory', state: 'CO', at: 'ski/purgatory/', box: [-107.86124, 37.6159, -107.81089, 37.63479], report: 'https://www.purgatory.ski/mountain/weather-conditions-webcams/' },
    { id: 'red-lodge', name: 'Red Lodge Mountain', state: 'MT', acres: 1635, at: 'ski/red-lodge/', box: [-109.37715, 45.17808, -109.33587, 45.20139],
      snotel: '407:MT:SNTL', zone: -8, station: 'Cole Creek, 7,910 ft', report: 'https://www.redlodgemountain.com/mountain/snow-report/' },
    { id: 'wolf-creek', name: 'Wolf Creek', state: 'CO', acres: 1600, at: 'ski/wolf-creek/', box: [-106.8065, 37.44982, -106.76964, 37.47861],
      snotel: '874:CO:SNTL', zone: -8, station: 'Wolf Creek Summit, 10,930 ft', report: 'https://wolfcreekski.com/wcs-snow-report/' },
    { id: 'powderhorn', name: 'Powderhorn', state: 'CO', acres: 1600, at: 'ski/powderhorn/', box: [-108.17001, 39.05276, -108.13806, 39.0696], report: 'https://www.powderhorn.com/conditions/' },
    { id: 'crested-butte', name: 'Crested Butte', state: 'CO', acres: 1547, at: 'ski/crested-butte/', box: [-106.9663, 38.8796, -106.92099, 38.91432],
      snotel: '380:CO:SNTL', zone: -8, station: 'Butte, 10,190 ft', report: 'https://www.skicb.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'killington', name: 'Killington', state: 'VT', acres: 1509, at: 'ski/killington/', box: [-72.82093, 43.5917, -72.7568, 43.63089], report: 'https://killington.com/lifts-and-trails-status' },
    { id: 'arapahoe-basin', name: 'Arapahoe Basin', state: 'CO', acres: 1428, at: 'ski/arapahoe-basin/', box: [-105.89108, 39.61097, -105.86014, 39.64237],
      snotel: '505:CO:SNTL', zone: -8, station: 'Grizzly Peak, 11,110 ft, 1 mile north', report: 'https://www.arapahoebasin.com/snow-report/' },
    { id: 'sugarloaf', name: 'Sugarloaf', state: 'ME', acres: 1360, at: 'ski/sugarloaf/', box: [-70.33549, 45.0301, -70.28218, 45.06694], report: 'https://www.sugarloaf.com/mountain-report' },
    { id: 'snowbird', name: 'Snowbird', state: 'UT', acres: 2500, at: 'ski/snowbird/', box: [-111.67594, 40.5498, -111.62868, 40.58453], snotel: '766:UT:SNTL', zone: -8, station: 'Snowbird, 9,170 ft', report: 'https://www.snowbird.com/the-mountain/mountain-report/lift-trail-report/' },
    { id: 'alta', name: 'Alta', state: 'UT', acres: 2614, at: 'ski/alta/', box: [-111.64884, 40.56696, -111.60005, 40.59312],
      snotel: '1308:UT:SNTL', zone: -8, station: 'Atwater, 8,750 ft, 1 mile north-west', report: 'https://www.alta.com/lift-terrain-status' },
    { id: 'jackson-hole', name: 'Jackson Hole', state: 'WY', acres: 2500, at: 'ski/jackson-hole/', box: [-110.87543, 43.57962, -110.82348, 43.61012], report: 'https://www.jacksonhole.com/mountain-report' },
    { id: 'grand-targhee', name: 'Grand Targhee', state: 'WY', acres: 2602, at: 'ski/grand-targhee/', box: [-110.95905, 43.76481, -110.92379, 43.80203],
      snotel: '1082:WY:SNTL', zone: -8, station: 'Grand Targhee, 9,260 ft', report: 'https://www.grandtarghee.com/mountain/reports-hours/lifts-trails-report' },
    { id: 'crystal-mountain', name: 'Crystal Mountain', state: 'WA', acres: 2600, at: 'ski/crystal-mountain/', box: [-121.50733, 46.90927, -121.46755, 46.95664],
      snotel: '642:WA:SNTL', zone: -8, station: 'Morse Lake, 5,400 ft, 2 miles south', report: 'https://www.crystalmountainresort.com/the-mountain/mountain-report-and-webcams' },
    { id: 'kirkwood', name: 'Kirkwood', state: 'CA', acres: 2300, at: 'ski/kirkwood/', box: [-120.08631, 38.6579, -120.04301, 38.68979],
      snotel: '1067:CA:SNTL', zone: -8, station: 'Carson Pass, 8,360 ft, 4 miles north-east', report: 'https://www.kirkwood.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'mt-hood-meadows', name: 'Mt. Hood Meadows', state: 'OR', acres: 2150, at: 'ski/mt-hood-meadows/', box: [-121.68383, 45.32439, -121.63489, 45.35735],
      snotel: '651:OR:SNTL', zone: -8, station: 'Mt Hood Test Site, 5,380 ft, 3 miles south-west', report: 'https://www.skihood.com/mountain-report' },
    { id: 'bridger-bowl', name: 'Bridger Bowl', state: 'MT', acres: 2000, at: 'ski/bridger-bowl/', box: [-110.93293, 45.80053, -110.89541, 45.83229],
      snotel: '929:MT:SNTL', zone: -8, station: 'Sacajawea, 6,610 ft, 4 miles north', report: 'https://bridgerbowl.com/weather' },
    { id: 'sierra-at-tahoe', name: 'Sierra-at-Tahoe', state: 'CA', acres: 2000, at: 'ski/sierra-at-tahoe/', box: [-120.10084, 38.78652, -120.05711, 38.80578],
      snotel: '463:CA:SNTL', zone: -8, station: 'Echo Peak, 7,650 ft, 4 miles north', report: 'https://sierraattahoe.com/lifts-trails-grooming/' },
    { id: 'mission-ridge', name: 'Mission Ridge', state: 'WA', acres: 2000, at: 'ski/mission-ridge/', box: [-120.43173, 47.27363, -120.39169, 47.29311],
      snotel: '507:WA:SNTL', zone: -8, station: 'Grouse Camp, 5,390 ft, 4 miles west', report: 'https://www.missionridge.com/mountain-report/' },
    { id: 'summit-at-snoqualmie', name: 'The Summit at Snoqualmie', state: 'WA', acres: 1994, at: 'ski/summit-at-snoqualmie/', box: [-121.4454, 47.38091, -121.39621, 47.44837],
      snotel: '672:WA:SNTL', zone: -8, station: 'Olallie Meadows, 4,010 ft, 3 miles south', report: 'https://www.summitatsnoqualmie.com/mountain-report' },
    { id: 'silverton', name: 'Silverton Mountain', state: 'CO', acres: 1819, at: 'ski/silverton/', box: [-107.67261, 37.85927, -107.6431, 37.88923],
      snotel: '713:CO:SNTL', zone: -8, station: 'Red Mountain Pass, 11,060 ft, 3 miles west', report: 'https://silvertonmountain.com/mountain/schedule/' },
    { id: 'sugar-bowl', name: 'Sugar Bowl', state: 'CA', acres: 1650, at: 'ski/sugar-bowl/', box: [-120.35396, 39.28785, -120.31601, 39.31352],
      snotel: '428:CA:SNTL', zone: -8, station: 'Css Lab, 6,890 ft, 2.5 miles north-west', report: 'https://www.sugarbowl.com/conditions' },
    { id: 'lutsen', name: 'Lutsen Mountains', state: 'MN', acres: 1100, at: 'ski/lutsen/', box: [-90.73491, 47.6459, -90.70649, 47.6688], report: 'https://www.lutsen.com/mountain-info/mountain-report' },
    { id: 'ski-apache', name: 'Ski Apache', state: 'NM', acres: 750, at: 'ski/ski-apache/', box: [-105.81485, 33.38491, -105.78458, 33.40026],
      snotel: '1034:NM:SNTL', zone: -8, station: 'Sierra Blanca, 10,250 ft, 1 mile north', report: 'https://www.skiapache.com/trail-status/' },
    { id: 'sunlight', name: 'Sunlight Mountain Resort', state: 'CO', acres: 749, at: 'ski/sunlight/', box: [-107.35108, 39.38217, -107.32769, 39.40107], report: 'https://sunlightmtn.com/explore/mountain-status/' },
    { id: 'eldora', name: 'Eldora Mountain', state: 'CO', acres: 680, at: 'ski/eldora/', box: [-105.60921, 39.93249, -105.58013, 39.94929],
      snotel: '564:CO:SNTL', zone: -8, station: 'Lake Eldora, 9,700 ft', report: 'https://www.eldora.com/the-mountain/current-conditions/trail-lift-status/' },
    // Acres: Ski Utah writes "650+"
    { id: 'brian-head', name: 'Brian Head Resort', state: 'UT', acres: 650, at: 'ski/brian-head/', box: [-112.86319, 37.67999, -112.8308, 37.70227],
      snotel: '1154:UT:SNTL', zone: -8, station: 'Brian Head, 10,040 ft, 1 mile south-west', report: 'https://www.brianhead.com/weather-conditions-webcams/lifts-and-trails/' },
    { id: 'ski-santa-fe', name: 'Ski Santa Fe', state: 'NM', acres: 660, at: 'ski/ski-santa-fe/', box: [-105.802, 35.78555, -105.7771, 35.79709],
      snotel: '922:NM:SNTL', zone: -8, station: 'Santa Fe, 11,480 ft, 1 mile south', report: 'https://skisantafe.com/conditions/lift-trail-report' },
    { id: 'mt-baldy', name: 'Mt. Baldy', state: 'CA', acres: 600, at: 'ski/mt-baldy/', box: [-117.62177, 34.26514, -117.6022, 34.28207], report: 'https://mtbaldyresort.com/mountain-report' },
    { id: 'pajarito', name: 'Pajarito Mountain', state: 'NM', acres: 550, at: 'ski/pajarito/', box: [-106.40565, 35.88461, -106.3752, 35.89978],
      snotel: '708:NM:SNTL', zone: -8, station: 'Quemazon, 9,500 ft, 2 miles north', report: 'https://www.pajarito.ski/weather-conditions-webcams/lifts-and-trails/' },
    { id: 'ski-cooper', name: 'Ski Cooper', state: 'CO', acres: 480, at: 'ski/ski-cooper/', box: [-106.30173, 39.34626, -106.27584, 39.36249], report: 'https://www.skicooper.com/snow-trail-report/' },
    { id: 'okemo', name: 'Okemo Mountain', state: 'VT', acres: 667, at: 'ski/okemo/', box: [-72.75168, 43.38788, -72.71488, 43.42666], report: 'https://www.okemo.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'mt-shasta-ski-park', name: 'Mt. Shasta Ski Park', state: 'CA', acres: 635, at: 'ski/mt-shasta-ski-park/', box: [-122.21002, 41.31995, -122.1846, 41.34587], report: 'https://www.skipark.com/winter/conditions' },
    { id: 'angel-fire', name: 'Angel Fire Resort', state: 'NM', acres: 627, at: 'ski/angel-fire/', box: [-105.27334, 36.37093, -105.22241, 36.38787], report: 'https://www.angelfireresort.com/trail-and-lift-status/' },
    { id: 'saddleback', name: 'Saddleback Mountain', state: 'ME', acres: 600, at: 'ski/saddleback/', box: [-70.53941, 44.93237, -70.50373, 44.95231], report: 'https://www.saddlebackmaine.com/mountain-report/' },
    { id: 'stowe', name: 'Stowe Mountain Resort', state: 'VT', acres: 485, at: 'ski/stowe/', box: [-72.81481, 44.50472, -72.76499, 44.55184], report: 'https://www.stowe.com/the-mountain/mountain-conditions/terrain-and-lift-status.aspx' },
    { id: 'gore-mountain', name: 'Gore Mountain', state: 'NY', acres: 453, at: 'ski/gore-mountain/', box: [-74.04892, 43.66575, -73.99116, 43.69846], report: 'https://goremountain.com/snow-report/' },
    { id: 'whiteface', name: 'Whiteface Mountain', state: 'NY', acres: 299, at: 'ski/whiteface/', box: [-73.9147, 44.3512, -73.8589, 44.3730], report: 'https://whiteface.com/mountain/snow-report/' },
    // Acres: Colorado Ski Country's page of the resort (coloradoski.com/resorts/buttermilk)
    { id: 'buttermilk', name: 'Buttermilk', state: 'CO', acres: 470, at: 'ski/buttermilk/', box: [-106.88599, 39.17878, -106.85398, 39.2059], report: 'https://www.aspensnowmass.com/four-mountains/buttermilk/snow-and-grooming-report' },
    { id: 'stratton', name: 'Stratton Mountain', state: 'VT', acres: 670, at: 'ski/stratton/', box: [-72.92608, 43.08853, -72.88918, 43.11397], report: 'https://www.stratton.com/the-mountain/mountain-report' },
    { id: 'loon-mountain', name: 'Loon Mountain', state: 'NH', acres: 403, at: 'ski/loon-mountain/', box: [-71.66401, 44.0329, -71.6153, 44.05852], report: 'https://www.loonmtn.com/mountain-report' },
    { id: 'bolton-valley', name: 'Bolton Valley', state: 'VT', acres: 300, at: 'ski/bolton-valley/', box: [-72.86622, 44.40577, -72.82818, 44.42732], report: 'https://www.boltonvalley.com/winter/trail-maps-snow-reports/snow-reports/' },
    // No acres: the resort's own pages disagree (400, then 1,200)
    { id: 'snowriver', name: 'Snowriver Mountain Resort', state: 'MI', at: 'ski/snowriver/', box: [-90.01316, 46.49883, -89.96314, 46.50941], report: 'https://www.snowriver.com/mountain-info/mountain-report' },
    { id: 'attitash', name: 'Attitash', state: 'NH', acres: 311, at: 'ski/attitash/', box: [-71.25394, 44.06453, -71.217, 44.0831], report: 'https://www.attitash.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'mount-snow', name: 'Mount Snow', state: 'VT', acres: 601, at: 'ski/mount-snow/', box: [-72.92489, 42.94935, -72.88899, 42.97076], report: 'https://www.mountsnow.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'cannon-mountain', name: 'Cannon Mountain', state: 'NH', acres: 287, at: 'ski/cannon-mountain/', box: [-71.71729, 44.15562, -71.68675, 44.18141], report: 'https://www.cannonmt.com/mountain-report' },
    // Acres: the club's own page calls it trail acreage (732 in all). It sells day tickets to the public too
    { id: 'windham-mountain', name: 'Windham Mountain Club', state: 'NY', acres: 285, at: 'ski/windham-mountain/', box: [-74.27451, 42.28278, -74.2387, 42.30323], report: 'https://www.windhammountainclub.com/mountain-report/' },
    { id: 'bretton-woods', name: 'Bretton Woods', state: 'NH', acres: 464, at: 'ski/bretton-woods/', box: [-71.48277, 44.24145, -71.45285, 44.26041], report: 'https://www.brettonwoods.com/snow-trail-report/' },
    { id: 'waterville-valley', name: 'Waterville Valley', state: 'NH', acres: 265, at: 'ski/waterville-valley/', box: [-71.55777, 43.95199, -71.52363, 43.9689], report: 'https://www.waterville.com/snow-report-maps' },
    // No acres: the resort's page with the number does not open (28 December 2026)
    { id: 'holiday-valley', name: 'Holiday Valley', state: 'NY', at: 'ski/holiday-valley/', box: [-78.69862, 42.2505, -78.65544, 42.26461], report: 'https://www.holidayvalley.com/snow-report/' },
    { id: 'titus', name: 'Titus Mountain', state: 'NY', at: 'ski/titus/', box: [-74.24711, 44.74025, -74.23289, 44.76789], report: 'https://www.titusmountain.com/conditions' },
    { id: 'mount-bohemia', name: 'Mount Bohemia', state: 'MI', acres: 585, at: 'ski/mount-bohemia/', box: [-88.02573, 47.3823, -87.99582, 47.3955], report: 'https://www.mtbohemia.com/current-conditions/' },
    { id: 'greek-peak', name: 'Greek Peak', state: 'NY', at: 'ski/greek-peak/', box: [-76.1543, 42.4945, -76.1228, 42.5087], report: 'https://www.greekpeak.net/ski-ride/current-conditions/' },
    { id: 'snowy-range', name: 'Snowy Range', state: 'WY', acres: 250, at: 'ski/snowy-range/', box: [-106.1922, 41.33176, -106.1639, 41.34346], snotel: '367:WY:SNTL', zone: -8, station: 'Brooklyn Lake, 10,250 ft, 3 miles northwest', report: 'https://snowyrangeski.com/lifts-and-trails-report/' },
    // No acres: sources disagree (60 and 92)
    { id: 'hogadon', name: 'Hogadon Basin', state: 'WY', at: 'ski/hogadon/', box: [-106.3479, 42.74199, -106.33407, 42.75186], snotel: '389:WY:SNTL', zone: -8, station: 'Casper Mountain, 7,940 ft, 1.4 miles away', report: 'https://www.casperwy.gov/explore/hogadon_basin_ski_area/index.php' },
    // No acres: the resort's own page gives none, others 363 and 370
    { id: 'white-pine', name: 'White Pine', state: 'WY', at: 'ski/white-pine/', box: [-109.76158, 42.96568, -109.74158, 42.97937], snotel: '468:WY:SNTL', zone: -8, station: 'Elkhart Park, 9,410 ft, 2 miles north', report: 'https://www.whitepineresort.com/play' },
    { id: 'sandia-peak', name: 'Sandia Peak', state: 'NM', at: 'ski/sandia-peak/', box: [-106.43618, 35.19267, -106.40986, 35.20977], report: 'https://sandia.ski/snow-report/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'antelope-butte', name: 'Antelope Butte', state: 'WY', at: 'ski/antelope-butte/', box: [-107.52281, 44.59966, -107.50995, 44.614], report: 'https://www.skiantelopebutte.com/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'meadowlark', name: 'Meadowlark', state: 'WY', at: 'ski/meadowlark/', box: [-107.22606, 44.15566, -107.21001, 44.1664], report: 'https://www.meadowlarkskilodge.com/' },
    { id: 'sipapu', name: 'Sipapu', state: 'NM', acres: 215, at: 'ski/sipapu/', box: [-105.5598, 36.14273, -105.54595, 36.15607], report: 'https://www.sipapu.ski/snow-report/' },
    { id: 'pine-creek', name: 'Pine Creek', state: 'WY', acres: 640, at: 'ski/pine-creek/', box: [-110.83204, 42.08604, -110.81435, 42.10561], report: 'https://www.pinecreekskiresort.com/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'mount-lemmon', name: 'Mount Lemmon Ski Valley', state: 'AZ', at: 'ski/mount-lemmon/', box: [-110.78978, 32.44001, -110.77623, 32.44985], report: 'https://www.skithelemmon.com/are-we-skiing-yet' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'red-river', name: 'Red River', state: 'NM', at: 'ski/red-river/', box: [-105.41647, 36.68656, -105.40112, 36.71075], report: 'https://www.redriverskiarea.com/winter/winter-mountain/snow-report/' },
    // Acres: the resort's own page of numbers (another page of it says 290). Two hills, West and East, with no ski way between them
    { id: 'mountain-high', name: 'Mountain High', state: 'CA', acres: 270, at: 'ski/mountain-high/', box: [-117.69898, 34.3566, -117.67367, 34.37721], report: 'https://www.mthigh.com/site/trails-and-conditions/conditions/alpine-grooming' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'snow-valley', name: 'Snow Valley', state: 'CA', at: 'ski/snow-valley/', box: [-117.04343, 34.19937, -117.03003, 34.22656], report: 'https://www.bigbearmountainresort.com/mountain-information' },
    { id: 'bear-mountain', name: 'Bear Mountain', state: 'CA', acres: 198, at: 'ski/bear-mountain/', box: [-116.86993, 34.20822, -116.84882, 34.23076], report: 'https://www.bigbearmountainresort.com/mountain-information' },
    { id: 'snow-summit', name: 'Snow Summit', state: 'CA', acres: 240, at: 'ski/snow-summit/', box: [-116.90179, 34.21852, -116.88153, 34.23867], report: 'https://www.bigbearmountainresort.com/mountain-information' },
    // Acres: the mountain's own page says over 500
    { id: 'snow-king', name: 'Snow King', state: 'WY', acres: 500, at: 'ski/snow-king/', box: [-110.77138, 43.45607, -110.74597, 43.47528], report: 'https://snowkingmountain.com/' },
    { id: 'terry-peak', name: 'Terry Peak', state: 'SD', acres: 600, at: 'ski/terry-peak/', box: [-103.84116, 44.3257, -103.82229, 44.34016], report: 'https://terrypeak.com/trails-lifts' },
    { id: 'swain', name: 'Swain', state: 'NY', at: 'ski/swain/', box: [-77.86444, 42.46916, -77.84853, 42.47671], report: 'https://swain.com/trail-report/' },
    { id: 'west-mountain', name: 'West Mountain', state: 'NY', at: 'ski/west-mountain/', box: [-73.74292, 43.28393, -73.72603, 43.2929], report: 'https://westmountain.com/trail-conditions/' },
    { id: 'sugar-mountain', name: 'Sugar Mountain', state: 'NC', at: 'ski/sugar-mountain/', box: [-81.87746, 36.12215, -81.85663, 36.13273], report: 'https://skisugar.com/' },
    { id: 'mad-river-glen', name: 'Mad River Glen', state: 'VT', at: 'ski/mad-river-glen/', box: [-72.93688, 44.1872, -72.91216, 44.20785], report: 'https://www.madriverglen.com/conditions/' },
    { id: 'catamount', name: 'Catamount', state: 'NY', at: 'ski/catamount/', box: [-73.48787, 42.15951, -73.46679, 42.1718], report: 'https://catamountski.com/winter/the-mountain/mountain-conditions' },
    { id: 'tenney-mountain', name: 'Tenney Mountain', state: 'NH', at: 'ski/tenney-mountain/', box: [-71.78628, 43.73683, -71.75762, 43.75083], report: 'https://skitenney.com/snow-report/' },
    { id: 'marquette-mountain', name: 'Marquette Mountain', state: 'MI', at: 'ski/marquette-mountain/', box: [-87.42761, 46.50022, -87.41058, 46.51043], report: 'https://www.marquettemountain.com/the-mountain/lift-terrain-status/' },
    { id: 'wachusett', name: 'Wachusett', state: 'MA', at: 'ski/wachusett/', box: [-71.89694, 42.48752, -71.88016, 42.50497], report: 'https://www.wachusett.com/the-mountain/your-visit/snow-report/' },
    { id: 'snow-ridge', name: 'Snow Ridge', state: 'NY', at: 'ski/snow-ridge/', box: [-75.43082, 43.6327, -75.41863, 43.64717], report: 'https://snowridge.com/trail-conditions/' },
    { id: 'ski-butternut', name: 'Ski Butternut', state: 'MA', at: 'ski/ski-butternut/', box: [-73.3275, 42.17048, -73.31083, 42.18657], report: 'https://skibutternut.com/the-mountain/trails-conditions/condition-report/' },
    { id: 'middlebury-snowbowl', name: 'Middlebury Snowbowl', state: 'VT', at: 'ski/middlebury-snowbowl/', box: [-72.96746, 43.92326, -72.94265, 43.94202], report: 'https://middleburysnowbowl.com/conditions/' },
    // No acres: no page of the ski area found that states them (49 Degrees North, Bear Valley, 1 January 2027)
    { id: '49-degrees-north', name: '49 Degrees North', state: 'WA', at: 'ski/49-degrees-north/', box: [-117.59402, 48.28234, -117.52912, 48.3023], report: 'https://www.ski49n.com/mountain-info/trail-status' },
    { id: 'bear-valley', name: 'Bear Valley', state: 'CA', at: 'ski/bear-valley/', box: [-120.06789, 38.46609, -120.03774, 38.50133], report: 'https://www.bearvalley.com/lift-and-trail-status' },
    { id: 'silver-mountain', name: 'Silver Mountain', state: 'ID', acres: 1600, at: 'ski/silver-mountain/', box: [-116.15014, 47.48539, -116.11535, 47.54077], report: 'https://silvermt.com/snow-report/' },
    { id: 'timberline', name: 'Timberline', state: 'OR', acres: 1685, at: 'ski/timberline/', box: [-121.74612, 45.30331, -121.70205, 45.35867],
      snotel: '651:OR:SNTL', zone: -8, station: 'Mt Hood Test Site, 5,380 ft, less than a mile south of the lodge', report: 'https://www.timberlinelodge.com/conditions' },
    { id: 'white-pass', name: 'White Pass', state: 'WA', acres: 1402, at: 'ski/white-pass/', box: [-121.41984, 46.6043, -121.37566, 46.63853],
      snotel: '692:WA:SNTL', zone: -8, station: 'Pigtail Peak, 5,800 ft', report: 'https://skiwhitepass.com/the-mountain/snow-report' },
    { id: 'taos', name: 'Taos Ski Valley', state: 'NM', acres: 1294, at: 'ski/taos/', box: [-105.4636, 36.56187, -105.43831, 36.59594],
      snotel: '1168:NM:SNTL', zone: -8, station: 'Taos Powderhorn, 11,020 ft', report: 'https://www.skitaos.com/weather' },
    // Acres, 1 January 2027: each ski area's own page. Monarch: 1,017 by lift and 129 on foot. Blacktail Mountain and China Peak: no page of theirs found that states them
    { id: 'mt-spokane', name: 'Mt. Spokane', state: 'WA', acres: 1704, at: 'ski/mt-spokane/', box: [-117.13079, 47.91417, -117.09426, 47.94156],
      snotel: '707:WA:SNTL', zone: -8, station: 'Quartz Peak, 4,710 ft, 3 miles south', report: 'https://www.mtspokane.com/trail-maps' },
    { id: 'great-divide', name: 'Great Divide', state: 'MT', acres: 1500, at: 'ski/great-divide/', box: [-112.34131, 46.73846, -112.31086, 46.76395],
      report: 'https://www.skigd.com/weather-and-conditions' },
    { id: 'june-mountain', name: 'June Mountain', state: 'CA', acres: 1500, at: 'ski/june-mountain/', box: [-119.09028, 37.74007, -119.05875, 37.76998],
      report: 'https://www.junemountain.com/mountain-information/mountain-report' },
    { id: 'monarch', name: 'Monarch', state: 'CO', acres: 1146, at: 'ski/monarch/', box: [-106.3565, 38.50101, -106.32885, 38.52349],
      snotel: '701:CO:SNTL', zone: -8, station: 'Porphyry Creek, 10,790 ft, 2 miles south', report: 'https://skimonarch.com/conditions/' },
    { id: 'pebble-creek', name: 'Pebble Creek', state: 'ID', acres: 1100, at: 'ski/pebble-creek/', box: [-112.16353, 42.7674, -112.142, 42.7816],
      snotel: '1299:ID:SNTL', zone: -8, station: 'Pebble Creek, 6,520 ft, 3 miles east', report: 'https://pebblecreekskiarea.com/snow-report/' },
    { id: 'lookout-pass', name: 'Lookout Pass', state: 'ID', acres: 1023, at: 'ski/lookout-pass/', box: [-115.74383, 47.44099, -115.69687, 47.46094],
      snotel: '594:ID:SNTL', zone: -8, station: 'Lookout, 5,180 ft', report: 'https://skilookout.com/snow-report/' },
    { id: 'blacktail-mountain', name: 'Blacktail Mountain', state: 'MT', at: 'ski/blacktail-mountain/', box: [-114.3871, 48.01288, -114.36105, 48.03286],
      snotel: '1144:MT:SNTL', zone: -8, station: 'Blacktail Mtn, 5,660 ft, 3 miles south', report: 'https://adventure.blacktailmountain.com/mountain-report/' },
    { id: 'mt-hood-skibowl', name: 'Mt. Hood Skibowl', state: 'OR', acres: 960, at: 'ski/mt-hood-skibowl/', box: [-121.79131, 45.28669, -121.75428, 45.30086],
      snotel: '655:OR:SNTL', zone: -8, station: 'Mud Ridge, 4,070 ft, 3 miles southeast', report: 'https://skibowl.com/winter-condition-and-lift-status/' },
    { id: 'dodge-ridge', name: 'Dodge Ridge', state: 'CA', acres: 862, at: 'ski/dodge-ridge/', box: [-119.95739, 38.17929, -119.92021, 38.20272],
      report: 'https://dodgeridge.com/lift-status/' },
    { id: 'beaver-mountain', name: 'Beaver Mountain', state: 'UT', acres: 828, at: 'ski/beaver-mountain/', box: [-111.56705, 41.96181, -111.53778, 41.98615],
      snotel: '1115:UT:SNTL', zone: -8, station: 'Klondike Narrows, 7,280 ft, 3 miles west', report: 'https://www.skithebeav.com/mountain/conditions/' },
    { id: 'hoodoo', name: 'Hoodoo', state: 'OR', acres: 800, at: 'ski/hoodoo/', box: [-121.89041, 44.39617, -121.87081, 44.4122],
      snotel: '526:OR:SNTL', zone: -8, station: 'Hogg Pass, 4,800 ft, a mile northeast', report: 'https://hoodoo.com/the-mountain/mountain-lift-status/' },
    { id: 'arizona-snowbowl', name: 'Arizona Snowbowl', state: 'AZ', acres: 777, at: 'ski/arizona-snowbowl/', box: [-111.71371, 35.3256, -111.68014, 35.33566],
      snotel: '927:AZ:SNTL', zone: -8, station: 'Snowslide Canyon, 9,720 ft, 3 miles east', report: 'https://www.snowbowl.ski/the-mountain/weather-conditions-webcams/lifts-and-trails/' },
    { id: 'diamond-peak', name: 'Diamond Peak', state: 'NV', acres: 655, at: 'ski/diamond-peak/', box: [-119.92656, 39.24759, -119.9017, 39.26085],
      report: 'https://www.diamondpeak.com/the-mountain/mountain-report/' },
    { id: 'sundance', name: 'Sundance', state: 'UT', acres: 608, at: 'ski/sundance/', box: [-111.59842, 40.36802, -111.57834, 40.39166],
      snotel: '820:UT:SNTL', zone: -8, station: 'Timpanogos Divide, 8,180 ft, 4 miles north', report: 'https://www.sundanceresort.com/mountain-report/' },
    { id: 'china-peak', name: 'China Peak', state: 'CA', at: 'ski/china-peak/', box: [-119.16696, 37.21762, -119.14752, 37.23582],
      report: 'https://www.skichinapeak.com/lifts-trails' },
    // Acres, 1 January 2027: each ski area's own page or trail map (Showdown). Lee Canyon: 235 by lift and 210 on foot. Donner, Granby and Bluewood say "more than". Turner Mountain, Boreal, Tahoe Donner and Soda Springs: no page of theirs found that states them
    { id: 'showdown', name: 'Showdown', state: 'MT', acres: 640, at: 'ski/showdown/', box: [-110.72098, 46.82705, -110.69597, 46.84465],
      snotel: '437:MT:SNTL', zone: -8, station: 'Deadman Creek, 6,440 ft, 3 miles south', report: 'https://www.showdownmontana.com/snow-report' },
    { id: 'willamette-pass', name: 'Willamette Pass', state: 'OR', acres: 555, at: 'ski/willamette-pass/', box: [-122.03862, 43.59883, -122.00824, 43.61602],
      report: 'https://www.willamettepass.ski/weather-conditions-webcams/lifts-trails/' },
    { id: 'donner-ski-ranch', name: 'Donner Ski Ranch', state: 'CA', acres: 500, at: 'ski/donner-ski-ranch/', box: [-120.34784, 39.31611, -120.32952, 39.33018],
      snotel: '428:CA:SNTL', zone: -8, station: 'CSS Lab, 6,890 ft, 2 miles west', report: 'https://www.donnerskiranch.com/liftstatus' },
    { id: 'pico', name: 'Pico Mountain', state: 'VT', acres: 468, at: 'ski/pico/', box: [-72.84926, 43.63918, -72.83288, 43.66219],
      report: 'https://picomountain.com/lifts-and-trails-status' },
    { id: 'lee-canyon', name: 'Lee Canyon', state: 'NV', acres: 445, at: 'ski/lee-canyon/', box: [-115.68514, 36.29615, -115.67499, 36.30511],
      snotel: '1112:NV:SNTL', zone: -8, station: 'Lee Canyon, 8,620 ft', report: 'https://www.leecanyonlv.com/lifts-and-trails/' },
    { id: 'teton-pass-montana', name: 'Teton Pass Ski Area', state: 'MT', resort: 'Teton Pass', acres: 400, at: 'ski/teton-pass-montana/', box: [-112.81853, 47.92549, -112.80567, 47.93598],
      snotel: '649:MT:SNTL', zone: -8, station: 'Mount Lockhart, 6,430 ft, a mile southwest', report: 'https://www.skitetonmt.com/conditions.html' },
    { id: 'granby-ranch', name: 'Granby Ranch', state: 'CO', acres: 400, at: 'ski/granby-ranch/', box: [-105.91727, 40.03614, -105.88819, 40.04829],
      report: 'https://granbyranch.com/mountain-info/' },
    { id: 'bluewood', name: 'Bluewood', state: 'WA', acres: 400, at: 'ski/bluewood/', box: [-117.86167, 46.06898, -117.84277, 46.0831],
      snotel: '824:WA:SNTL', zone: -8, station: 'Touchet, 5,520 ft, 3 miles north', report: 'https://bluewood.com/conditions' },
    { id: 'turner-mountain', name: 'Turner Mountain', state: 'MT', at: 'ski/turner-mountain/', box: [-115.6566, 48.60028, -115.63013, 48.61197],
      report: 'https://www.skiturner.com/' },
    { id: 'loup-loup', name: 'Loup Loup', state: 'WA', acres: 300, at: 'ski/loup-loup/', box: [-119.92688, 48.38767, -119.91065, 48.39603],
      report: 'https://skitheloup.org/mountain/conditions-weather/' },
    { id: 'boreal', name: 'Boreal Mountain', state: 'CA', at: 'ski/boreal/', box: [-120.35862, 39.32624, -120.33801, 39.33646],
      snotel: '428:CA:SNTL', zone: -8, station: 'CSS Lab, 6,890 ft, a mile southwest', report: 'https://www.rideboreal.com/explore/status-conditions/lift-trail-status/' },
    { id: 'mt-ashland', name: 'Mt. Ashland', state: 'OR', acres: 223, at: 'ski/mt-ashland/', box: [-122.72088, 42.07999, -122.70114, 42.08859],
      report: 'https://www.mtashland.com/mountain-report/' },
    { id: 'nordic-valley', name: 'Nordic Valley', state: 'UT', acres: 200, at: 'ski/nordic-valley/', box: [-111.87341, 41.29327, -111.86106, 41.31133],
      report: 'https://www.nordicvalley.ski/nordic-valley-weather-conditions-webcams/' },
    { id: 'tahoe-donner', name: 'Tahoe Donner', state: 'CA', at: 'ski/tahoe-donner/', box: [-120.26869, 39.34738, -120.25855, 39.35453],
      report: 'https://www.tahoedonner.com/amenities/amenities/downhill-ski/trails-conditions/conditions/' },
    { id: 'soda-springs', name: 'Soda Springs', state: 'CA', at: 'ski/soda-springs/', box: [-120.38879, 39.31621, -120.37956, 39.32232],
      snotel: '428:CA:SNTL', zone: -8, station: 'CSS Lab, 6,890 ft, a mile east', report: 'https://www.skisodasprings.com/the-mountain/trail-lift-info/full-trail-report/' },
    // Acres, 1 January 2027: each ski area's own page. Sugarbush: 484 on trails and 97 wooded. Sunrise Park and Stevens Pass: no page found that states them and can be read
    { id: 'homewood', name: 'Homewood', state: 'CA', acres: 1260, at: 'ski/homewood/', box: [-120.18795, 39.0669, -120.1588, 39.08792],
      snotel: '848:CA:SNTL', zone: -8, station: 'Ward Creek #3, 6,750 ft, 5 miles northwest', report: 'https://www.skihomewood.com/snowreport/' },
    { id: 'mt-rose', name: 'Mt. Rose', state: 'NV', acres: 1200, at: 'ski/mt-rose/', box: [-119.89669, 39.31013, -119.87087, 39.32862],
      snotel: '652:NV:SNTL', zone: -8, station: 'Mt Rose Ski Area, 8,810 ft', report: 'https://skirose.com/snow-report/' },
    { id: 'solitude', name: 'Solitude', state: 'UT', acres: 1200, at: 'ski/solitude/', box: [-111.61452, 40.59233, -111.59007, 40.62687],
      snotel: '366:UT:SNTL', zone: -8, station: 'Brighton, 8,790 ft, a mile southeast', report: 'https://www.solitudemountain.com/mountain-and-village/conditions-and-maps' },
    { id: 'sunrise-park', name: 'Sunrise Park', state: 'AZ', at: 'ski/sunrise-park/', box: [-109.57806, 33.93965, -109.55747, 33.97312],
      snotel: '310:AZ:SNTL', zone: -8, station: 'Baldy, 9,210 ft, 4 miles northeast', report: 'https://sunrise.ski/winter/snow-report/' },
    { id: 'stevens-pass', name: 'Stevens Pass', state: 'WA', at: 'ski/stevens-pass/', box: [-121.1084, 47.72543, -121.06896, 47.74439],
      snotel: '791:WA:SNTL', zone: -8, station: 'Stevens Pass, 3,940 ft', report: 'https://www.stevenspass.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'brighton', name: 'Brighton', state: 'UT', acres: 1050, at: 'ski/brighton/', box: [-111.59866, 40.58312, -111.56141, 40.60095],
      snotel: '366:UT:SNTL', zone: -8, station: 'Brighton, 8,790 ft', report: 'https://www.brightonresort.com/conditions' },
    { id: 'mt-baker', name: 'Mt. Baker', state: 'WA', acres: 1000, at: 'ski/mt-baker/', box: [-121.68438, 48.84828, -121.64858, 48.8622],
      report: 'https://www.mtbaker.us/snow-report/' },
    { id: 'sunday-river', name: 'Sunday River', state: 'ME', acres: 884, at: 'ski/sunday-river/', box: [-70.91051, 44.45683, -70.84522, 44.48506],
      report: 'https://www.sundayriver.com/mountain-report' },
    { id: 'aspen-highlands', name: 'Aspen Highlands', state: 'CO', acres: 1040, at: 'ski/aspen-highlands/', box: [-106.87787, 39.12841, -106.85058, 39.1812],
      report: 'https://www.aspensnowmass.com/four-mountains/aspen-highlands/snow-and-grooming-report' },
    { id: 'aspen-mountain', name: 'Aspen Mountain', state: 'CO', acres: 906, at: 'ski/aspen-mountain/', box: [-106.83005, 39.14428, -106.80822, 39.18641],
      report: 'https://www.aspensnowmass.com/four-mountains/aspen-mountain/snow-and-grooming-report' },
    { id: 'sugarbush', name: 'Sugarbush', state: 'VT', acres: 581, at: 'ski/sugarbush/', box: [-72.92969, 44.12586, -72.89284, 44.17888],
      report: 'https://www.sugarbush.com/mountain/conditions' },
    { id: 'jay-peak', name: 'Jay Peak', state: 'VT', acres: 385, at: 'ski/jay-peak/', box: [-72.53241, 44.9192, -72.5006, 44.93885],
      report: 'https://jaypeakresort.com/skiing-riding/snow-report-maps/snow-report' },
    { id: 'smugglers-notch', name: 'Smugglers\' Notch', state: 'VT', acres: 310, at: 'ski/smugglers-notch/', box: [-72.78628, 44.55721, -72.75384, 44.58931],
      report: 'https://www.smuggs.com/conditions/winter-report/' },
    // Acres: the ski area outline on OpenStreetMap (way 1274871384), measured. No snow station within 5 miles, no page with what is open
    { id: 'wasatch-peaks-ranch', name: 'Wasatch Peaks Ranch', state: 'UT', closed: 'Private: members and their guests only. No public access.', acres: 1550, at: 'ski/wasatch-peaks-ranch/', box: [-111.8529, 41.0829, -111.8061, 41.1082] },
    { id: 'boyne-mountain', name: 'Boyne Mountain', state: 'MI', acres: 415, at: 'ski/boyne-mountain/', box: [-84.95486, 45.15517, -84.92701, 45.17167], report: 'https://www.boynemountain.com/snow-report' },
    // Acres: the state's tourism office (iloveny.com); the resort's own pages give none
    { id: 'kissing-bridge', name: 'Kissing Bridge', state: 'NY', at: 'ski/kissing-bridge/', box: [-78.66663, 42.59008, -78.65035, 42.60946], report: 'https://www.kissingbridge.com/on-the-slopes/slope-conditions' },
    { id: 'black-mountain-of-maine', name: 'Black Mountain of Maine', state: 'ME', acres: 600, at: 'ski/black-mountain-of-maine/', box: [-70.63061, 44.57379, -70.61347, 44.58077], report: 'https://skiblackmountain.org/mountain-report' },
    { id: 'highlands-mi', name: 'The Highlands', state: 'MI', acres: 435, at: 'ski/highlands-mi/', box: [-84.9533, 45.46467, -84.93535, 45.48544], report: 'https://www.highlandsharborsprings.com/mountain-report' },
    { id: 'mt-abram', name: 'Mt. Abram', state: 'ME', acres: 450, at: 'ski/mt-abram/', box: [-70.72175, 44.36872, -70.70223, 44.38289], report: 'https://www.mtabram.com/winter/mountain-report/' },
    { id: 'afton-alps', name: 'Afton Alps', state: 'MN', acres: 300, at: 'ski/afton-alps/', box: [-92.79312, 44.84776, -92.7787, 44.85803], report: 'https://www.aftonalps.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'devils-head', name: "Devil's Head", state: 'WI', acres: 300, at: 'ski/devils-head/', box: [-89.63741, 43.41597, -89.62007, 43.42921], report: 'https://www.devilsheadresort.com/ski-resort-mountain-sauk-merrimac-wi-wisconsin/snow-report/' },
    { id: 'seven-springs', name: 'Seven Springs', state: 'PA', acres: 285, at: 'ski/seven-springs/', box: [-79.31723, 40.01074, -79.28873, 40.03478], report: 'https://www.7springs.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    { id: 'nubs-nob', name: "Nub's Nob", state: 'MI', acres: 248, at: 'ski/nubs-nob/', box: [-84.91226, 45.45562, -84.89469, 45.47511], report: 'https://www.nubsnob.com/conditions-tables/' },
    { id: 'ragged-mountain', name: 'Ragged Mountain', state: 'NH', acres: 250, at: 'ski/ragged-mountain/', box: [-71.85718, 43.46841, -71.83255, 43.48717], report: 'https://www.raggedmountainresort.com/mountain-report-cams/' },
    { id: 'labrador-mountain', name: 'Labrador Mountain', state: 'NY', at: 'ski/labrador-mountain/', box: [-76.04614, 42.7318, -76.02744, 42.74671], report: 'https://www.skicny.com/' },
    { id: 'pleasant-mountain', name: 'Pleasant Mountain', state: 'ME', at: 'ski/pleasant-mountain/', box: [-70.82706, 44.04413, -70.80398, 44.06098], report: 'https://www.pleasantmountain.com/mountain-report' },
    { id: 'mount-sunapee', name: 'Mount Sunapee', state: 'NH', acres: 233, at: 'ski/mount-sunapee/', box: [-72.0911, 43.3118, -72.06034, 43.33605], report: 'https://www.mountsunapee.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'gunstock', name: 'Gunstock', state: 'NH', at: 'ski/gunstock/', box: [-71.38087, 43.52333, -71.35769, 43.54539], report: 'https://www.gunstock.com/winter/snow-report/' },
    { id: 'wildcat-mountain', name: 'Wildcat Mountain', state: 'NH', acres: 225, at: 'ski/wildcat-mountain/', box: [-71.24552, 44.24685, -71.21908, 44.26745], report: 'https://www.skiwildcat.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'snowshoe', name: 'Snowshoe Mountain', state: 'WV', at: 'ski/snowshoe/', box: [-80.01824, 38.39938, -79.98194, 38.44955], report: 'https://www.snowshoemtn.com/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'granite-peak', name: 'Granite Peak', state: 'WI', at: 'ski/granite-peak/', box: [-89.69759, 44.91795, -89.67359, 44.93216], report: 'https://www.skigranitepeak.com/mountain-info/mountain-report' },
    { id: 'hunter-mountain', name: 'Hunter Mountain', state: 'NY', acres: 320, at: 'ski/hunter-mountain/', box: [-74.24579, 42.19347, -74.20421, 42.21279], report: 'https://www.huntermtn.com/the-mountain/mountain-conditions/lift-and-terrain-status.aspx' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'giants-ridge', name: 'Giants Ridge', state: 'MN', at: 'ski/giants-ridge/', box: [-92.31609, 47.56905, -92.29951, 47.58073], report: 'https://www.giantsridge.com/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'cranmore', name: 'Cranmore', state: 'NH', at: 'ski/cranmore/', box: [-71.11211, 44.04941, -71.08612, 44.06464], report: 'https://cranmore.com/snow-report' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'burke-mountain', name: 'Burke Mountain', state: 'VT', at: 'ski/burke-mountain/', box: [-71.9182, 44.56845, -71.88237, 44.59232], report: 'https://www.skiburke.com/the-mountain/weather-conditions' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'big-moose-mountain', name: 'Big Moose Mountain', state: 'ME', at: 'ski/big-moose-mountain/', box: [-69.71053, 45.49586, -69.69535, 45.5085], report: 'https://skibigmoose.com/trail-report-1' },
    // Acres: its own page: "48 trails cover 178 of Bromley's 300 acres" (bromley.com/about, read 28 December 2026)
    { id: 'bromley', name: 'Bromley Mountain', state: 'VT', acres: 178, at: 'ski/bromley/', box: [-72.94626, 43.21064, -72.93021, 43.23151], report: 'https://bromley.com/snow-report' },
    // Acres: "253 skiable acres" on bigpowderhorn.net (read 28 December 2026)
    { id: 'big-powderhorn', name: 'Big Powderhorn', state: 'MI', acres: 253, at: 'ski/big-powderhorn/', box: [-90.10412, 46.50027, -90.08199, 46.51191], report: 'https://bigpowderhorn.net/mountain-report/' },
    // No acres: no page of the resort that we could read states them (28 December 2026)
    { id: 'mountain-creek', name: 'Mountain Creek', state: 'NJ', at: 'ski/mountain-creek/', box: [-74.53612, 41.16236, -74.49739, 41.19342], report: 'https://mountaincreek.com/skiing-riding/mountain-report/snow-overview/' },
    // Acres: "180 skiable acres" on elkskier.com (read 28 December 2026)
    { id: 'elk-mountain', name: 'Elk Mountain', state: 'PA', acres: 180, at: 'ski/elk-mountain/', box: [-75.56794, 41.70964, -75.54959, 41.72695], report: 'https://www.elkskier.com/conditions/' },
    // No acres: the resort's site refuses reading (28 December 2026)
    { id: 'cascade-mountain', name: 'Cascade Mountain', state: 'WI', at: 'ski/cascade-mountain/', box: [-89.52540, 43.49371, -89.50618, 43.50627], report: 'https://www.cascademountain.com/' },
    // Acres: "Skiable Terrain: 180 acres" on berkshireeast.com (read 28 December 2026)
    { id: 'berkshire-east', name: 'Berkshire East', state: 'MA', acres: 180, at: 'ski/berkshire-east/', box: [-72.88353, 42.60887, -72.86307, 42.62604], report: 'https://berkshireeast.com/winter/mountain-conditions' },
    // No acres: its own site refuses to be read (28 December 2026)
    { id: 'great-bear', name: 'Great Bear', state: 'SD', at: 'ski/great-bear/', box: [-96.66839, 43.57343, -96.66082, 43.57981], report: 'https://www.greatbearpark.com/trail-status/' },
    { id: 'camelback', name: 'Camelback', state: 'PA', at: 'ski/camelback/', box: [-75.36285, 41.04368, -75.34339, 41.05198], report: 'https://www.camelbackresort.com/snow-report-conditions' },
    { id: 'bristol-mountain', name: 'Bristol Mountain', state: 'NY', at: 'ski/bristol-mountain/', box: [-77.42213, 42.73449, -77.40435, 42.74913], report: 'https://www.bristolmountain.com/conditions/' },
    { id: 'montage-mountain', name: 'Montage Mountain', state: 'PA', at: 'ski/montage-mountain/', box: [-75.66751, 41.3479, -75.65163, 41.35841], report: 'https://www.montagemountainresorts.com/trails/' },
    { id: 'welch-village', name: 'Welch Village', state: 'MN', at: 'ski/welch-village/', box: [-92.73678, 44.54801, -92.72378, 44.56175], report: 'https://www.welchvillage.com/snow-report/' },
    { id: 'chestnut-mountain', name: 'Chestnut Mountain', state: 'IL', at: 'ski/chestnut-mountain/', box: [-90.40192, 42.31439, -90.39397, 42.32026], report: 'https://www.chestnutmtn.com/slope-report/' }];
  // Backcountry maps (tools/import_backcountry.py): not ski areas, no patrol. beside: the ski areas whose card links to it. warnTo: the ground of the winter warning, where it is more than the map's box.
  // winterRoad: the only places in there that get Directions and Add to trip from November through May. Typed in by hand: the agency's or road department's own page speaks of winter visitors or winter parking there.
  // That is all it says: none of the three Forest Service pages says that the road or the lot is plowed, so the popup sends people to the ranger district.
  // Read the pages again each autumn. Not on it: Phillips Bench (its page names no winter use), Coal Creek (no page).
  // warn: the first words where "No ski patrol." would not be true. The badge stands beside the trailhead's own, never on it.
  var BACKCOUNTRY = [{ id: 'wasatch-backcountry', name: 'Wasatch backcountry', state: 'UT', at: 'ski/wasatch-backcountry/', point: [-111.643, 40.609], box: [-111.685, 40.5503, -111.5651, 40.6272], center: ['Utah Avalanche Center', 'https://utahavalanchecenter.org/forecast/salt-lake'], beside: ['snowbird', 'alta'], closures: true,
    winterRoad: [{ at: [-111.6817, 40.576], name: 'White Pine Trailhead', page: 'https://cottonwoodcanyons.udot.utah.gov/travel-resources/', read: '2026-12-28' }],
    trailhead: 'White Pine (Forest Service) has its own badge on this map, with directions. Its gate can close after storms.' },
    { id: 'loveland-pass', name: 'Loveland Pass backcountry', state: 'CO', at: 'ski/loveland-pass/', point: [-105.888, 39.667], box: [-105.9438, 39.6262, -105.8311, 39.7069], center: ['Colorado Avalanche Information Center', 'https://avalanche.state.co.us/?lat=39.6636&lng=-105.8789'], beside: ['loveland', 'arapahoe-basin'],
      winterRoad: [{ at: [-105.8792, 39.6636], name: 'Loveland Pass Trailhead', page: 'https://www.fs.usda.gov/r02/arp/recreation/loveland-pass-trailhead', read: '2026-12-28' }],
      trailhead: 'Loveland Pass Trailhead (Forest Service) has its own badge on this map, with directions. US 6 can close for avalanche work. We do not know if the lot is plowed: ask the ranger district.' },
    { id: 'berthoud-pass', name: 'Berthoud Pass backcountry', state: 'CO', at: 'ski/berthoud-pass/', point: [-105.768, 39.805], box: [-105.8487, 39.7562, -105.7264, 39.8419], center: ['Colorado Avalanche Information Center', 'https://avalanche.state.co.us/?lat=39.7981&lng=-105.7778'], beside: ['winter-park'],
      winterRoad: [{ at: [-105.7803, 39.7961], name: 'Berthoud Pass Trailhead', page: 'https://www.fs.usda.gov/r02/arp/recreation/berthoud-pass-trailhead-cdt-access', read: '2026-12-28' }],
      trailhead: 'Berthoud Pass Trailhead (Forest Service) has its own badge on this map, with directions. US 40 can close for avalanche work. We do not know if the lot is plowed: ask the ranger district.' },
    { id: 'teton-pass', name: 'Teton Pass backcountry', state: 'WY', at: 'ski/teton-pass/', point: [-110.966, 43.503], box: [-111.0347, 43.4523, -110.8856, 43.5446], center: ['Bridger-Teton Avalanche Center', 'https://bridgertetonavalanchecenter.org/forecasts/#/tetons'], beside: [],
      winterRoad: [{ at: [-110.9547, 43.4969], name: 'Teton Pass Trailhead', page: 'https://www.fs.usda.gov/r04/bridger-teton/recreation/teton-pass-trailhead', read: '2026-12-28' }],
      trailhead: 'Teton Pass Trailhead (Forest Service) has its own badge on this map, with directions. The road and the lot can close for avalanche work. We do not know if the lot is plowed: ask the ranger district.' },
    { id: 'tuckerman-ravine', name: 'Tuckerman Ravine backcountry', state: 'NH', at: 'ski/tuckerman-ravine/', point: [-71.2985, 44.2615], box: [-71.3515, 44.2304, -71.2387, 44.3096], center: ['Mount Washington Avalanche Center', 'https://www.mountwashingtonavalanchecenter.org/forecasts/#/presidential-range'], beside: [], warn: 'Avalanche terrain. Not a ski area.', warnTo: [-71.3515, 44.2304, -71.222, 44.3096],          // to the foot of the Auto Road
      winterRoad: [{ at: [-71.2533, 44.2572], name: 'Pinkham Notch', page: 'https://www.outdoors.org/lodging-camping/lodges/pinkham', read: '2026-12-28' }],
      trailhead: 'Pinkham Notch Visitor Center has its own badge on this map, with directions. Read the avalanche notices there.' }];
  // A private ski area (closed in SKI: the words to say): they come first in every popup of it, and nobody is led there
  function closedFirst(el, s) {
    if (!s || !s.closed || el.querySelector('.first-word')) return;
    var p = document.createElement('p'), h = el.querySelector('h3');
    p.className = 'first-word';
    p.textContent = s.closed;
    el.insertBefore(p, h ? h.nextSibling : el.firstChild);
  }
  // Inside the box of a backcountry map, November through May: the popup, a trip and its file say it once (28 Dec 2026). day: '2027-01-15', none for today. lines: [[lng, lat], ...]
  // day 'any': for a file, which can be used on another day
  function winter(lines, day) {
    var month = day === 'any' ? 1 : day ? +String(day).split('-')[1] : new Date().getMonth() + 1;
    if (month > 5 && month < 11) return [];
    return BACKCOUNTRY.filter(function (b) {
      var box = b.warnTo || b.box;
      return lines.some(function (l) { return l.some(function (p, i) {
        var q = l[i + 1] || p, t0 = 0, t1 = 1, x = q[0] - p[0], y = q[1] - p[1];
        [[-x, p[0] - box[0]], [x, box[2] - p[0]], [-y, p[1] - box[1]], [y, box[3] - p[1]]].forEach(function (e) {
          if (!e[0]) { if (e[1] < 0) t1 = -1; } else if (e[0] < 0) t0 = Math.max(t0, e[1] / e[0]); else t1 = Math.min(t1, e[1] / e[0]);
        });
        return t0 <= t1;
      }); });
    });
  }
  function winterSays(found, later) {          // later: for a day still ahead
    var p = document.createElement('p');
    p.setAttribute('data-winter', '');
    p.appendChild(document.createTextNode('Avalanche terrain in winter: check ' + (later ? 'the forecast of the day you go. ' : 'today\u2019s forecast. ')));
    found.forEach(function (b, i) {
      [[b.center[0], b.center[1]], [b.name + ' 3D map', b.at]].forEach(function (l, n) {
        var a = document.createElement('a'); a.textContent = l[0]; a.href = l[1];
        if (n) a.target = '_top'; else { a.target = '_blank'; a.rel = 'noopener'; }
        if (i || n) p.appendChild(document.createTextNode(' \u00b7 '));
        p.appendChild(a);
      });
    });
    return p;
  }
  // The same in words, for files and messages, which have no links. '' where it does not apply
  // later: for a file without a day of its own, which can be used at any time of the year
  function winterText(found, later) {
    return !found.length ? '' : 'Avalanche terrain in winter: ' + (later ? 'check the forecast of the day you go. ' : 'check today\u2019s forecast. ') + found.map(function (b) { return b.center[0] + ': ' + b.center[1] + ' . ' + b.name + ' 3D map: https://trailcheat.com/' + b.at.replace(/\/$/, '') + ' .'; }).join(' ');
  }
  // First in a bar that leads somewhere (js/trip.js, js/plan.js), as long as the way or its end touches such ground today
  function winterBar(bar, lines, known, later) {          // known: already looked up, also for another day
    var found = known || (lines ? winter(lines) : []), key = found.map(function (b) { return b.id; }).join() + (later && found.length ? ' later' : ''), old = bar.querySelector('[data-winter]');
    if (old && old.getAttribute('data-winter') === key && bar.firstElementChild === old) return;
    if (old) old.remove();
    if (!key) return;
    var p = winterSays(found, later); p.setAttribute('data-winter', key); p.className = 'plan-warn'; p.setAttribute('role', 'status'); bar.insertBefore(p, bar.firstChild);
  }
  function winterHere(el, at) {          // looked at anew at every opening: a marker can be opened months after the page was. A backcountry badge has more words of its own
    if (el._winter) { el._winter.watch.disconnect(); if (el._winter.own) el._winter.p.remove(); el._winter = null; }
    var found = el._source === 'backcountry' ? [] : winter([[[at.lng, at.lat]]]), own = el._source !== 'backcountry';
    if (own && !found.length) return;
    var p = own ? winterSays(found) : el.querySelector('[data-danger]'); if (!p) return;
    if (own) p.className = 'first-word';
    function first() {                   // rules and closures that load later go in below it
      var h = el.querySelector('h3'), next = h && h.parentNode === el ? h.nextSibling : el.firstChild;
      if (next !== p) el.insertBefore(p, next);
    }
    first();
    el._winter = { p: p, own: own, watch: new MutationObserver(first) };
    el._winter.watch.observe(el, { childList: true });
  }
  // The one place that makes the popup of a spot (a tap, a marker, a Search pin, a link): in winter the avalanche words come first in all of them
  function popupAt(at, el, options) {
    winterHere(el, at);
    return new maplibregl.Popup(options).on('open', function () { winterHere(el, at); });      // a marker can be opened months after the page was
  }
  // In winter, on the ground of a backcountry map, nobody is led to a spot but to the places of the list by hand (winterRoad): a spot within 60 m of one leads to that place itself.
  // Gives where to lead to, or false
  function leads(at) {
    var found = winter([[[at.lng, at.lat]]]), to = found.length ? false : at;
    found.forEach(function (b) { b.winterRoad.forEach(function (w) {
      if (!to && Math.hypot((at.lng - w.at[0]) * Math.cos(at.lat * Math.PI / 180), at.lat - w.at[1]) * 111320 <= 60) { to = new maplibregl.LngLat(w.at[0], w.at[1]); to.called = w.name; }
    }); });
    return to;
  }
  function backcountrySays(b) {
    var el = document.createElement('div'), h = document.createElement('h3'), a = document.createElement('a');
    el.className = 'pop';
    el._source = 'backcountry';
    el.setAttribute('data-backcountry', b.id);      // css/site.css: on a phone the ski area's card makes room for this warning
    h.textContent = b.name;
    a.className = 'copy ski'; a.href = b.at; a.target = '_top'; a.textContent = 'Open the backcountry 3D map';
    el.appendChild(h);
    row(el, 'Warning', (b.warn || 'Avalanche terrain. No ski patrol.') + ' Read the avalanche forecast on the day you go.');
    el.lastChild.className += ' first-word'; el.lastChild.setAttribute('data-danger', '');
    el.appendChild(a);
    row(el, 'Shows', 'Slope angle, passes and trailheads' + (b.closures ? ', and where closures are announced. ' : '. Closures are not shown there. ') + 'It does not tell you where to go.');
    row(el, 'Trailhead', b.trailhead);
    return el;
  }
  var SHEETS = [
    { name: 'Granite 3 x 3 miles, satellite (1 ft detail)', file: 'Granite_3x3_Satellite.pdf', mb: 94, set: 'maps-v4', box: [-118.4475, 44.7876, -118.3875, 44.8318] },
    { name: 'Granite 6 x 6 miles, satellite (2 ft detail)', file: 'Granite_6x6_Satellite.pdf', mb: 115, set: 'maps-v4', box: [-118.4774, 44.7655, -118.3575, 44.8539] },
    { name: 'Granite 6 x 6 miles, topo', file: 'Granite_6x6_Topo.pdf', mb: 10, set: 'maps-v4', box: [-118.4774, 44.7655, -118.3575, 44.8539] },
    { name: 'Granite 12 x 12 miles, satellite (4 ft detail)', file: 'Granite_12x12_Satellite.pdf', mb: 127, set: 'maps-v4', box: [-118.5373, 44.7212, -118.2974, 44.8981] },
    { name: 'Granite 12 x 12 miles, topo', file: 'Granite_12x12_Topo.pdf', mb: 19, set: 'maps-v4', box: [-118.5373, 44.7212, -118.2974, 44.8981] },
    { name: 'Danskin Mountains 6 x 6 miles, satellite (2 ft detail)', file: 'Danskin_6x6_Satellite.pdf', mb: 70, set: 'maps-v4', box: [-115.8605, 43.4551, -115.7394, 43.5408] },
    { name: 'Danskin Mountains 6 x 6 miles, topo', file: 'Danskin_6x6_Topo.pdf', mb: 10, set: 'maps-v4', box: [-115.8605, 43.4551, -115.7394, 43.5408] },
    { name: 'Danskin Mountains 12 x 12 miles, satellite (4 ft detail)', file: 'Danskin_12x12_Satellite.pdf', mb: 69, set: 'maps-v4', box: [-115.9310, 43.4142, -115.6887, 43.5856] },
    { name: 'Danskin Mountains 12 x 12 miles, topo', file: 'Danskin_12x12_Topo.pdf', mb: 13, set: 'maps-v4', box: [-115.9310, 43.4142, -115.6887, 43.5856] },
    { name: 'Idaho City 6 x 6 miles, satellite (2 ft detail)', file: 'Idaho_City_6x6_Satellite.pdf', mb: 92, set: 'maps-v4', box: [-115.7939, 43.7582, -115.6720, 43.8438] },
    { name: 'Idaho City 6 x 6 miles, topo', file: 'Idaho_City_6x6_Topo.pdf', mb: 10, set: 'maps-v4', box: [-115.7939, 43.7582, -115.6720, 43.8438] },
    { name: 'Idaho City 12 x 12 miles, satellite (4 ft detail)', file: 'Idaho_City_12x12_Satellite.pdf', mb: 104, set: 'maps-v4', box: [-115.8617, 43.7243, -115.6180, 43.8955] },
    { name: 'Idaho City 12 x 12 miles, topo', file: 'Idaho_City_12x12_Topo.pdf', mb: 14, set: 'maps-v4', box: [-115.8617, 43.7243, -115.6180, 43.8955] },
    { name: 'Silver Creek and Middle Fork Payette 6 x 6 miles, satellite (2 ft detail)', file: 'Silver_Creek_6x6_Satellite.pdf', mb: 93, set: 'maps-v4', box: [-115.9453, 44.2811, -115.8226, 44.3668] },
    { name: 'Silver Creek and Middle Fork Payette 6 x 6 miles, topo', file: 'Silver_Creek_6x6_Topo.pdf', mb: 10, set: 'maps-v4', box: [-115.9453, 44.2811, -115.8226, 44.3668] },
    { name: 'Silver Creek and Middle Fork Payette 12 x 12 miles, satellite (4 ft detail)', file: 'Silver_Creek_12x12_Satellite.pdf', mb: 106, set: 'maps-v4', box: [-115.9826, 44.2642, -115.7370, 44.4356] },
    { name: 'Silver Creek and Middle Fork Payette 12 x 12 miles, topo', file: 'Silver_Creek_12x12_Topo.pdf', mb: 14, set: 'maps-v4', box: [-115.9826, 44.2642, -115.7370, 44.4356] },
    { name: 'Featherville 6 x 6 miles, satellite (2 ft detail)', file: 'Featherville_6x6_Satellite.pdf', mb: 87, set: 'maps-v4', box: [-115.2810, 43.5575, -115.1589, 43.6425] },
    { name: 'Featherville 6 x 6 miles, topo', file: 'Featherville_6x6_Topo.pdf', mb: 10, set: 'maps-v4', box: [-115.2810, 43.5575, -115.1589, 43.6425] },
    { name: 'Featherville 12 x 12 miles, satellite (4 ft detail)', file: 'Featherville_12x12_Satellite.pdf', mb: 95, set: 'maps-v4', box: [-115.3420, 43.5149, -115.0977, 43.6850] },
    { name: 'Featherville 12 x 12 miles, topo', file: 'Featherville_12x12_Topo.pdf', mb: 14, set: 'maps-v4', box: [-115.3420, 43.5149, -115.0977, 43.6850] },
    { name: 'Silver City 6 x 6 miles, satellite (2 ft detail)', file: 'Silver_City_6x6_Satellite.pdf', mb: 87, set: 'maps-v4', box: [-116.7894, 42.9766, -116.6705, 43.0633] },
    { name: 'Silver City 6 x 6 miles, topo', file: 'Silver_City_6x6_Topo.pdf', mb: 9, set: 'maps-v4', box: [-116.7894, 42.9766, -116.6705, 43.0633] },
    { name: 'Silver City 12 x 12 miles, satellite (4 ft detail)', file: 'Silver_City_12x12_Satellite.pdf', mb: 86, set: 'maps-v4', box: [-116.8487, 42.9333, -116.6109, 43.1066] },
    { name: 'Silver City 12 x 12 miles, topo', file: 'Silver_City_12x12_Topo.pdf', mb: 12, set: 'maps-v4', box: [-116.8487, 42.9333, -116.6109, 43.1066] },
    { name: 'Owyhee Front 6 x 6 miles, satellite (2 ft detail)', file: 'Owyhee_Front_6x6_Satellite.pdf', mb: 63, set: 'maps-v4', box: [-116.6567, 43.2017, -116.5372, 43.2882] },
    { name: 'Owyhee Front 6 x 6 miles, topo', file: 'Owyhee_Front_6x6_Topo.pdf', mb: 7, set: 'maps-v4', box: [-116.6567, 43.2017, -116.5372, 43.2882] },
    { name: 'Owyhee Front 12 x 12 miles, satellite (4 ft detail)', file: 'Owyhee_Front_12x12_Satellite.pdf', mb: 55, set: 'maps-v4', box: [-116.7194, 43.1834, -116.4803, 43.3565] },
    { name: 'Owyhee Front 12 x 12 miles, topo', file: 'Owyhee_Front_12x12_Topo.pdf', mb: 10, set: 'maps-v4', box: [-116.7194, 43.1834, -116.4803, 43.3565] },
    { name: 'Southwest of Grand View 6 x 6 miles, satellite (2 ft detail)', file: 'Southwest_of_Grand_View_6x6_Satellite.pdf', mb: 75, set: 'maps-v4', box: [-116.3046, 42.8499, -116.1853, 42.9361] },
    { name: 'Southwest of Grand View 6 x 6 miles, topo', file: 'Southwest_of_Grand_View_6x6_Topo.pdf', mb: 5, set: 'maps-v4', box: [-116.3046, 42.8499, -116.1853, 42.9361] },
    { name: 'Southwest of Grand View 12 x 12 miles, satellite (4 ft detail)', file: 'Southwest_of_Grand_View_12x12_Satellite.pdf', mb: 60, set: 'maps-v4', box: [-116.3642, 42.8208, -116.1255, 42.9931] },
    { name: 'Southwest of Grand View 12 x 12 miles, topo', file: 'Southwest_of_Grand_View_12x12_Topo.pdf', mb: 8, set: 'maps-v4', box: [-116.3642, 42.8208, -116.1255, 42.9931] },
    { name: 'Weiser Sand Dunes 3 x 3 miles, satellite (1 ft detail)', file: 'Weiser_Sand_Dunes_3x3_Satellite.pdf', mb: 55, set: 'maps-v4', box: [-117.2382, 44.2762, -117.1778, 44.3198] },
    { name: 'Weiser Sand Dunes 6 x 6 miles, satellite (2 ft detail)', file: 'Weiser_Sand_Dunes_6x6_Satellite.pdf', mb: 50, set: 'maps-v4', box: [-117.2683, 44.2544, -117.1476, 44.3416] },
    { name: 'Weiser Sand Dunes 6 x 6 miles, topo', file: 'Weiser_Sand_Dunes_6x6_Topo.pdf', mb: 8, set: 'maps-v4', box: [-117.2683, 44.2544, -117.1476, 44.3416] },
    { name: 'Hemingway Butte 3 x 3 miles, satellite (1 ft detail)', file: 'Hemingway_Butte_3x3_Satellite.pdf', mb: 57, set: 'maps-v4', box: [-116.6729, 43.3034, -116.6131, 43.3466] },
    { name: 'Little Gem Cycle Park 3 x 3 miles, satellite (1 ft detail)', file: 'Little_Gem_3x3_Satellite.pdf', mb: 67, set: 'maps-v4', box: [-116.4662, 43.8294, -116.4058, 43.8726] },
    { name: 'Clay Peak Motorcycle Park 3 x 3 miles, satellite (1 ft detail)', file: 'Clay_Peak_3x3_Satellite.pdf', mb: 55, set: 'maps-v4', box: [-116.9192, 44.0303, -116.8588, 44.0737] },
    { name: 'Granite to Sumpter, topo', file: 'Granite_to_Sumpter_Topo.pdf', mb: 76, box: [-118.4631, 44.6683, -118.1532, 44.889] },
    { name: 'Granite to Sumpter, satellite', file: 'Granite_to_Sumpter_Satellite.pdf', mb: 180, box: [-118.4631, 44.6683, -118.1532, 44.889] },
    { name: 'Granite to Olive Lake, topo', file: 'Granite_to_Olive_Lake_Topo.pdf', mb: 60, box: [-118.6306, 44.7066, -118.382, 44.8837] },
    { name: 'Granite to Olive Lake, satellite', file: 'Granite_to_Olive_Lake_Satellite.pdf', mb: 190, box: [-118.6306, 44.7066, -118.382, 44.8837] },
    { name: 'Bogus Basin ski map', file: 'Bogus_Basin_Map.pdf', mb: 19, set: 'ski-v1', box: [-116.12489, 43.74995, -116.05449, 43.78823] },
    { name: 'Brundage Mountain ski map', file: 'Brundage_Mountain_Map.pdf', mb: 23, set: 'ski-v1', box: [-116.1735, 44.9829, -116.1185, 45.0199] }
  ];
  function copyButton(text, shown) {
    var b = document.createElement('button');
    b.type = 'button';
    b.className = 'copy';
    b.textContent = 'Copy';
    b.addEventListener('click', function () {
      var done = function (ok) { b.textContent = ok ? 'Copied' : 'Select the numbers to copy'; };
      var oldWay = function () {            // for browsers that refuse the newer way
        var range = document.createRange(), sel = window.getSelection(), ok = false;
        range.selectNodeContents(shown);
        sel.removeAllRanges(); sel.addRange(range);
        try { ok = document.execCommand('copy'); } catch (err) { ok = false; }
        done(ok);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(function () { done(true); }, oldWay);
      } else { oldWay(); }
    });
    return b;
  }

  // ---- A visitor's own markers: kept on this device only, never sent anywhere -----
  var marks = [];
  try { marks = JSON.parse(store.get('markers') || '[]').filter(function (m) { return isFinite(m.lat) && isFinite(m.lng); }); } catch (e) { marks = []; }
  function saveMarks() {
    store.set('markers', JSON.stringify(marks.map(function (m) { return { lat: m.lat, lng: m.lng, name: m.name }; })));
  }
  // Buttons that other scripts add to every popup (js/trip.js, js/sun.js)
  function actionButtons(box, about, close) {
    var here = about();
    here.lead = leads(here.lngLat);
    (window.BCM ? window.BCM.actions : []).forEach(function (a) {
      if (a.show && !a.show(here)) return;
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'copy';
      b.textContent = a.label;
      b.dataset.icon = a.icon;
      b.addEventListener('click', function () {          // a popup can stand open into the winter: looked at again now
        var c = about(); c.lead = leads(c.lngLat); close();
        if (a.show && !a.show(c)) showToast('Not from here in winter: avalanche terrain, and we have no page that names this spot for winter visitors.', true); else a.run(c);
      });
      box.appendChild(b);
    });
  }
  function coordinateStrip(text) {
    var gps = document.createElement('div'), p = document.createElement('p');
    gps.className = 'spot-gps';
    p.className = 'coords';
    p.textContent = text;
    var b = copyButton(text, p);
    b.dataset.icon = 'copy';
    gps.appendChild(p); gps.appendChild(b);
    return gps;
  }
  function drawMark(m, open) {
    var text = m.lat.toFixed(6) + ', ' + m.lng.toFixed(6);
    var el = document.createElement('div'), pop = popupAt(m, el, { maxWidth: 'min(304px, 94vw)', className: 'marker-menu', offset: 30 }).setDOMContent(el);
    el.className = 'pop';
    function fill() {                         // anew at each opening: the other scripts load after the markers are drawn, and winter words must not stay into the summer
      if (el._winter) { el._winter.watch.disconnect(); el._winter = null; }
      el.textContent = '';
      var name = document.createElement('input');
      name.type = 'text';
      name.className = 'mark-name';
      name.maxLength = 60;
      name.value = m.name || '';
      name.placeholder = 'Name this marker';
      name.setAttribute('aria-label', 'Marker name');
      name.addEventListener('input', function () { m.name = name.value; saveMarks(); });
      var gone = document.createElement('button');
      gone.type = 'button';
      gone.className = 'copy plain';
      gone.dataset.icon = 'remove';
      gone.textContent = 'Remove marker';
      gone.addEventListener('click', function () {
        m.pin.remove();
        marks.splice(marks.indexOf(m), 1);
        saveMarks();
      });
      el.appendChild(name); el.appendChild(coordinateStrip(text));
      var acts = document.createElement('div');
      acts.className = 'acts';
      el.appendChild(acts);
      actionButtons(acts, function () { return { lngLat: new maplibregl.LngLat(m.lng, m.lat), name: m.name }; }, function () { pop.remove(); });
      acts.appendChild(gone);
      winterHere(el, m);
    }
    fill(); pop.on('open', fill);
    m.pin = new maplibregl.Marker({ color: '#c85019' }).setLngLat([m.lng, m.lat]).setPopup(pop).addTo(map);
    m.pin.getElement().setAttribute('aria-label', 'Your marker');
    if (open) m.pin.togglePopup();
  }
  marks.forEach(function (m) { drawMark(m, false); });
  function addMark(lngLat, name, quiet) {
    if (marks.length >= 200) { showToast('200 markers is the most this map keeps. Remove one first.', true); return null; }
    var m = { lat: +lngLat.lat.toFixed(6), lng: +lngLat.lng.toFixed(6), name: name || '' };
    marks.push(m);
    saveMarks();
    drawMark(m, !quiet);
    return m;
  }

  // One popup for a tap, a right-click or a press and hold: what is here, its GPS coordinates
  // with Copy, a marker button, and the maps to download that cover the spot.
  // UTM (WGS84), the grid search and rescue and paper maps use. Good to about a foot.
  function utm(lat, lng) {
    var zone = Math.floor((lng + 180) / 6) + 1, r = Math.PI / 180, a = 6378137, e2 = 0.00669437999014, k = 0.9996;
    var f = lat * r, d = (lng - (zone * 6 - 183)) * r, ep = e2 / (1 - e2), s = Math.sin(f), c = Math.cos(f), t = Math.tan(f);
    var N = a / Math.sqrt(1 - e2 * s * s), T = t * t, C = ep * c * c, A = d * c, e4 = e2 * e2, e6 = e4 * e2;
    var M = a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * f - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * Math.sin(2 * f) +
      (15 * e4 / 256 + 45 * e6 / 1024) * Math.sin(4 * f) - (35 * e6 / 3072) * Math.sin(6 * f));
    var x = k * N * (A + (1 - T + C) * Math.pow(A, 3) / 6 + (5 - 18 * T + T * T + 72 * C - 58 * ep) * Math.pow(A, 5) / 120) + 500000;
    var y = k * (M + N * t * (A * A / 2 + (5 - T + 9 * C + 4 * C * C) * Math.pow(A, 4) / 24 + (61 - 58 * T + T * T + 600 * C - 330 * ep) * Math.pow(A, 6) / 720));
    return zone + ' N  ' + Math.round(x) + ' E  ' + Math.round(y) + ' N';
  }
  // Canyon country around Moab: one line on a road or trail, and BLM's camping rule on BLM ground (BLM Moab visitor guide, republished December 2025)
  var CANYONS = [-111, 37.5, -109, 39.27], MOAB = [-110.2, 38.1, -109.05, 39.27];
  function careHere(el, at) {
    function within(b) { return at.lng > b[0] && at.lng < b[2] && at.lat > b[1] && at.lat < b[3]; }
    if (/^(roads_added|trails|mvum_roads|mvum_trails)$/.test(el._source) && within(CANYONS)) {
      row(el, 'Take care', 'Flash floods, quicksand and heat: a gallon of water a person a day. Phones often have no signal. Stay on the route: the dark crust on the soil is alive.');
    }
    if (within(MOAB) && el._land === 'BLM land') {
      row(el, 'Camping', 'Near Moab only in campgrounds, or at sites marked with a tent on a brown post. Farther out only where people camped before. Bring a portable toilet. 14 days at most.');
    }
  }
  function moreHere(lngLat, point) {
    var d = document.createElement('details'), t = document.createElement('summary');
    t.dataset.icon = 'info';
    t.textContent = 'Location details';
    d.appendChild(t);
    row(d, 'UTM (WGS84)', utm(lngLat.lat, lngLat.lng));
    if (map.getLayer('plss-fill') && map.getLayoutProperty('plss-fill', 'visibility') !== 'none') {
      var sec = map.queryRenderedFeatures(point, { layers: ['plss-fill'] })[0];
      if (sec) row(d, 'Survey grid', 'Section ' + sec.properties.label + ', ' + sec.properties.town);
    }
    // After the #, so the spot is never sent to this site's server when the link is opened.
    var link = window.location.origin + window.location.pathname + '#at=' + lngLat.lat.toFixed(5) + ',' + lngLat.lng.toFixed(5);
    var p = document.createElement('p');
    p.className = 'share-link';
    p.textContent = link;
    var b = copyButton(link, p);
    b.textContent = 'Copy a link to this spot';
    d.appendChild(p); d.appendChild(b);
    return d;
  }
  function standing() { return !!(window.BCM && window.BCM.stand && window.BCM.stand.on()); }     // js/stand.js
  function noRules(el, early) {                   // js/permits.js is not here (yet)
    var rules = document.createElement('div'), h = el.querySelector('h3');
    rules.className = 'permit';
    rules.setAttribute('role', 'status');
    row(rules, 'Closures and rules', early ? 'loading\u2026' : 'could not be loaded. This place may need a permit or be closed: check with the land manager.');
    if (h) h.after(rules); else el.prepend(rules);
    return rules;
  }
  // Does an area of this layer hold the spot, by the files as they came? "held" is filled a moment later, and the drawing after that
  function holds(name, at) {
    return Object.keys(parts[name] || {}).some(function (id) { return parts[name][id].some(inside); });
    function inside(f) {
      var g = f.geometry;
      return (g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []).some(function (rings) {
        return rings.reduce(function (odd, ring) {
          for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) {
            var a = ring[i], b = ring[j];
            if (a[1] > at.lat !== b[1] > at.lat && at.lng < (b[0] - a[0]) * (at.lat - a[1]) / (b[1] - a[1]) + a[0]) odd = !odd;
          }
          return odd;
        }, false);
      });
    }
  }
  // How far is this layer's file for the area at a spot? 'coming', 'here', 'lost' (it did not come), 'off' (not asked for: switched off, or too far out), 'none' (there is no such file).
  // Only 'lost' is a reason to say that something did not load.
  function arrival(name, at) {
    if (!AREAS) return areasLost ? 'lost' : 'coming';
    if (cellUnknown(at)) return cellFailed ? 'lost' : 'coming';
    var its = atPoint(at).filter(function (a) { return under(a, at) && a.files.indexOf(name) >= 0; }).map(function (a) {
      var g = got[a.id + '/' + name];
      return g === 'here' ? (redraw[name] ? 'coming' : 'here') : g === 'asked' || !ready ? 'coming' : g === 'failed' ? 'lost' : 'off';
    });
    return ['lost', 'coming', 'off', 'here'].filter(function (s) { return its.indexOf(s) >= 0; })[0] || 'none';
  }
  // What a popup still waits for at a spot: { details: the list of the area's files itself, land: ..., ways: ... }, each 'coming', 'lost' or ''
  var WAITS = { land: ['land', 'wilderness'], ways: ['roads_added', 'trails', 'mvum_roads', 'mvum_trails'], hunt: ['hunt_units'] };
  function waits(at) {
    if (!AREAS || cellUnknown(at)) return { details: arrival('', at), land: '', ways: '', hunt: '' };
    var out = { details: '' };
    Object.keys(WAITS).forEach(function (k) {
      var its = WAITS[k].map(function (name) {
        var s = arrival(name, at);
        return s === 'here' && map.getSource(name) && !map.isSourceLoaded(name) ? 'coming' : s;      // here, but not drawn yet: a tap cannot find it
      });
      out[k] = its.indexOf('coming') >= 0 ? 'coming' : its.indexOf('lost') >= 0 ? 'lost' : '';
    });
    return out;
  }
  // Ground of the United States where a national forest can be, as far as the outlines here tell: Ontario's own, the 49th parallel, the 45th from there to the sea (Quebec, New Brunswick; the most northern bit of New Hampshire and all of Maine have no national forest, so they are left out with them),
  // and the border with Mexico, straight in the west. Along the Rio Grande the line runs a little north of the river: no national forest lies near it, and js/forest-orders.js is what asks
  var SOUTH = [[-117.13, 32.53], [-114.73, 32.715], [-114.72, 32.5], [-111.075, 31.33], [-108.209, 31.33], [-108.208, 31.78], [-106.53, 31.79], [-106.2, 31.7], [-105, 30.8], [-104.4, 29.8], [-103.2, 29.2], [-102.7, 29.85], [-101.4, 29.95],
    [-100.3, 28.6], [-99.5, 27.8], [-99.1, 26.7], [-97.6, 26.1], [-97.1, 26]];
  function american(at) {
    var r = regionAt(at);
    if (!r || r.id !== 'US' || at.lng > -70.4 || at.lat > (at.lng < -95.15 ? 49.002 : at.lng > -79.8 ? 45.018 : 90)) return false;
    return !SOUTH.some(function (b, i) {
      var a = SOUTH[i - 1];
      return a && at.lng >= a[0] && at.lng < b[0] && at.lat < a[1] + (b[1] - a[1]) * (at.lng - a[0]) / (b[0] - a[0]) - 0.005;
    });
  }
  // Is a spot with no record ground out in the country? Not a lake, not the sea (roads lie on one side of it only), not a town's streets.
  // Roads or lakes not loaded (switched off): nobody can say, so false.
  function openGround(at) {
    if (!window.BCM.loaded('roads_added', at) || !window.BCM.loaded('lakes', at)) return false;
    var k = Math.cos(at.lat * Math.PI / 180), sides = {}, streets = 0;
    function off(p) { return [(p[0] - at.lng) * 111 * k, (p[1] - at.lat) * 111]; }      // kilometers
    // By the records, not by what is drawn
    if (holds('land', at) || holds('lakes', at)) return false;
    (held.roads_added && held.roads_added.features || []).forEach(function (f) {
      var g = f.geometry;
      (g.type === 'LineString' ? [g.coordinates] : g.coordinates).forEach(function (line) {
        for (var i = 1, a = off(line[0]), b; i < line.length; i++, a = b) {
          b = off(line[i]);
          if (Math.min(a[0], b[0]) > 3 || Math.max(a[0], b[0]) < -3 || Math.min(a[1], b[1]) > 3 || Math.max(a[1], b[1]) < -3) continue;
          var long = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(long / 0.05));
          for (var m = 0; m < n; m++) {
            var x = a[0] + (b[0] - a[0]) * (m + 0.5) / n, y = a[1] + (b[1] - a[1]) * (m + 0.5) / n;
            if (Math.abs(x) > 3 || Math.abs(y) > 3) continue;
            sides[(x < 0 ? 'w' : 'e') + (y < 0 ? 's' : 'n')] = 1;
            if (x * x + y * y < 0.0625) streets += long / n;      // within 250 m
          }
        }
      });
    });
    return streets < 2.3 && Object.keys(sides).length === 4;      // kilometers of road: a golf course beside a village has 2, a town 2.6 to 4
  }
  function coords(lngLat, point, given) {          // given: makes what to say, instead of what is drawn there
    if (window.BCM && (window.BCM.measuring || window.BCM.busy)) return;      // the measuring line, or sun and shade, has the taps
    var tower = !given && point && towerAt(point);
    if (tower) { lngLat = tower.middle; point = map.project(lngLat); }
    if (standing() && !tower && window.BCM.stand.skyAt(point || map.project(lngLat))) return;
    if (pin && pin.getPopup().isOpen()) pin.getPopup().remove();  // a newer tap supersedes a pending Search card
    spotSerial++;
    var text = lngLat.lat.toFixed(6) + ', ' + lngLat.lng.toFixed(6);
    var el = given ? given() : whatIs({ lngLat: lngLat, point: point || map.project(lngLat), tower: tower && tower.f });
    window.BCM.tapped = { lngLat: lngLat, source: el && el._source, props: el && el._props };      // js/offline.js: "Save this area" starts here
    var h = document.createElement(el ? 'h4' : 'h3');
    h.textContent = el ? 'GPS coordinates' : 'Selected location';
    if (el) h.className = 'sr-only';
    if (!el) { el = document.createElement('div'); el.className = 'pop'; }
    // A file that is still on its way is said to be loading, never to be missing: watchFiles() below writes the popup again when it is here, or says that it did not come
    var was = waits(lngLat), slow = {};
    function landLost() { return arrival('land', lngLat) === 'lost' ? 'did not load, so this map cannot tell whose land this is.' : 'the wilderness record did not load, so one here can be missing.'; }
    function slowRow(k, name, coming, lost) {
      var text = was[k] === 'coming' ? coming : was[k] === 'lost' ? lost : '';
      if (!text) return;
      row(el, name, text);
      slow[k] = el.lastElementChild;
      slow[k].setAttribute('role', 'status');
    }
    slowRow('details', 'Map details', 'loading\u2026', 'did not load for this spot. Check your signal and try again.');
    if (AREAS && !cellUnknown(lngLat) && !atPoint(lngLat).some(function (a) { return under(a, lngLat); })) {
      row(el, 'Coverage', 'No Trailcheat map at this spot yet.');
    } else if (!was.details) {
      slowRow('land', 'Land records', 'loading\u2026', given ? '' : landLost());
      if (!given) slowRow('ways', 'Roads and trails', 'loading\u2026', 'some did not load, so a way or its rule can be missing here.');
      if (!given) slowRow('hunt', 'Hunting unit', 'loading\u2026', 'did not load.');
      if (!was.land && el._source === undefined && !given && region.id === 'US') {
        row(el, 'Land', !window.BCM.loaded('land', lngLat) ? 'Not known here: the land records are not loaded.'
          : openGround(lngLat) ? 'The map shows no public land here: this ground may be private.' : '');
      }
    }
    var acts = document.createElement('div');
    acts.className = 'acts';
    row(el, 'Hidden', hiddenHere(lngLat, el._source));
    // A popup can be up before the scripts that know the rules and closures have run: it says so at once, and is written again when they have
    // (the map may have moved to make room for the popup: the spot decides, not the place on the screen that was tapped)
    var early = document.readyState === 'loading', redo = function () { if (spot !== selected) return; var same = mine === spot; coords(lngLat, map.project(lngLat), given); if (same) mine = spot; };
    if (window.BCM.permits) window.BCM.permits.show(el, lngLat, el._search || el._props, el._search ? 'search' : el._source, function () { if (spot && spot.getElement().contains(el)) fitMenu(); });
    else noRules(el, early);
    if (early) document.addEventListener('DOMContentLoaded', redo, { once: true });
    if (window.BCM.loadTools && !window.BCM.toolsReady) {
      window.BCM.loadTools().then(function (whole) {
        if (spot !== selected) return;
        // Written anew only when all of them came. With one missing, the new popup would ask again and get the same answer at once, for ever: the page froze.
        if (whole && !el.querySelector('details[open]')) { redo(); return; }
        // Preserve open details while the remaining actions arrive.
        var late = document.createElement('div');
        actionButtons(late, aboutSpot, closeSpot);
        Array.from(late.children).forEach(function (button) {
          var icon = button.dataset.icon;
          if (el.querySelector('[data-icon="' + icon + '"]')) return;
          (icon === 'trip' ? acts : extras).appendChild(button);
        });
        if (extras.children.length && !more.parentNode) el.appendChild(more);
        fitMenu();
      });
    }
    // Written as the answer comes in
    var fresh = [['Cell coverage', function () { return cellAt(lngLat); }], ['Active fires', function () { return window.BCM.fires ? window.BCM.fires.at(lngLat, el._props) : ''; }]];
    row(el, fresh[0][0], cellAt(lngLat));
    if (el.lastElementChild && /^Cell coverage/.test(el.lastElementChild.textContent)) fresh[0].p = el.lastElementChild;
    careHere(el, lngLat);
    row(el, fresh[1][0], fresh[1][1]());
    if (el.lastElementChild && /^Active fires/.test(el.lastElementChild.textContent)) fresh[1].p = el.lastElementChild;
    var shut = window.BCM.closures && window.BCM.closures.box(lngLat);      // js/closures.js: with the layer off too
    var orders = window.BCM.orders && window.BCM.orders.box(lngLat);        // js/forest-orders.js: the same
    var county = window.BCM.county && window.BCM.county.box(lngLat);        // js/county-closures.js: the same
    [orders, shut, county].forEach(function (b) { if (b) el.insertBefore(b, el.querySelector('h3') ? el.querySelector('h3').nextSibling : el.firstChild); });
    // A tap on the ground or a road gets the same private-area warning
    // as a ski badge, before directions and trip actions are decided.
    var resorts = SKI.filter(function (s) {
      return el.getAttribute('data-ski') === s.id || lngLat.lng >= s.box[0] && lngLat.lng <= s.box[2] && lngLat.lat >= s.box[1] && lngLat.lat <= s.box[3];
    });
    resorts.forEach(function (s) { closedFirst(el, s); });
    var first = el.querySelector('.first-word');
    if (first && el.querySelector('h3')) el.insertBefore(first, el.querySelector('h3').nextSibling);      // before any list of closures: the first thing to read
    winterHere(el, lngLat);          // before the buttons
    el.appendChild(h); el.appendChild(coordinateStrip(text)); el.appendChild(acts);
    var drop = document.createElement('button');
    drop.type = 'button';
    drop.dataset.icon = 'pin';
    drop.className = 'copy';
    drop.textContent = 'Drop a marker';
    drop.addEventListener('click', function () { if (spot) spot.remove(); addMark(lngLat); });
    acts.appendChild(drop);
    if (window.BCM && (window.BCM.stand || window.BCM.loadTools)) {
      var look = document.createElement('button');
      look.type = 'button';
      look.dataset.icon = 'eye';
      look.className = 'copy';
      look.textContent = 'Look around';
      look.addEventListener('click', function () {
        function start() {
          if (!window.BCM.stand || !window.BCM.heights || !spot) return;
          // The card can be redrawn while the tools arrive. Keep the tap
          // if the new card still belongs to the place the visitor chose.
          var at = spot.getLngLat();
          if (at.lng !== lngLat.lng || at.lat !== lngLat.lat) return;
          spot.remove();
          window.BCM.stand.here(lngLat);
        }
        if (window.BCM.stand && window.BCM.heights) start();
        else if (window.BCM.loadTools) {
          look.textContent = 'Loading…';
          window.BCM.loadTools().then(start);
        }
      });
      acts.appendChild(look);
    }
    function aboutSpot() { return { lngLat: lngLat, name: '', source: el._source, props: el._props || {}, closed: !!first }; }
    function closeSpot() { if (spot) spot.remove(); }
    actionButtons(acts, aboutSpot, closeSpot);
    var more = document.createElement('details'), title = document.createElement('summary');
    title.textContent = 'More';
    var extras = document.createElement('div');
    extras.className = 'acts';
    while (acts.firstChild) extras.appendChild(acts.firstChild);
    ['directions', 'trip', 'eye', 'save'].forEach(function (icon) {
      var button = extras.querySelector('[data-icon="' + icon + '"]');
      if (button) acts.appendChild(button);
    });
    if (el._nearbyTrail) {
      var nearby = el._nearbyTrail;
      var trail = document.createElement('button');
      trail.type = 'button';
      trail.className = 'copy';
      trail.dataset.icon = nearby.use ? { 'ATV trail': 'atv', 'UTV trail': 'utv', 'Motorcycle single track': 'moto', 'All vehicles': 'jeep' }[nearby.use] : 'hiker';
      trail.textContent = 'Nearby trail · ' + nearby.name;
      trail.addEventListener('click', function () {
        var at = onLine(lngLat, nearby.name, nearby.use);
        if (!at || map.project(at).dist(map.project(lngLat)) > 9) {
          showToast('Tap the trail again to see its details.', true);
          return;
        }
        coords(at, null, function () {
          return whatIs({ lngLat: at, point: map.project(at), preferredLine: nearby.name, preferredUse: nearby.use });
        });
      });
      if (nearby.use) {
        var link = document.createElement('div');
        link.className = 'acts';
        link.appendChild(trail);
        nearby.row.after(link);
      } else acts.appendChild(trail);
    }
    // Keep the main actions just after the rules and closure notices.
    var notices = el.querySelectorAll(':scope > :is(.permit, .first-word, .shut-box, [role="status"], .machine, .access-rule, .site-link)');
    var last = notices.length ? notices[notices.length - 1] : el.querySelector('h3');
    if (last && last.parentNode === el) last.after(acts);
    more.append(title, extras);
    if (extras.children.length) el.appendChild(more);
    resorts.forEach(function (s, i, all) {
      var a = document.createElement('a');
      a.className = 'copy ski';
      a.href = s.at;
      a.target = '_top';                  // out of the front page's window
      a.textContent = all.length > 1 ? '3D ski map: ' + s.name : 'Open the 3D ski map';      // neighbours can overlap (Park City and Deer Valley)
      el.insertBefore(a, h);
    });
    var here = SHEETS.filter(function (s) {
      return lngLat.lng >= s.box[0] && lngLat.lng <= s.box[2] && lngLat.lat >= s.box[1] && lngLat.lat <= s.box[3];
    });
    var box = document.createElement('details'), t = document.createElement('summary');
    t.dataset.icon = 'map';
    t.textContent = here.length ? 'Offline PDF maps here (' + here.length + ')' : 'No offline PDF maps here yet';
    box.appendChild(t);
    el.appendChild(box);
    el.insertBefore(moreHere(lngLat, point || map.project(lngLat)), box);
    Array.prototype.forEach.call(el.querySelectorAll('details'), function (d) {   // make room on a small screen
      d.addEventListener('toggle', function () {
        if (!d.open) return;
        el.scrollTop += d.getBoundingClientRect().top - el.getBoundingClientRect().top;
        fitMenu();
      });
    });
    here.forEach(function (s) {
      var a = document.createElement('a');
      a.className = 'sheet';
      a.href = RELEASE + (s.set || 'maps-v1') + '/' + s.file;
      a.setAttribute('download', '');
      a.textContent = s.name + ' (' + s.mb + ' MB)';
      box.appendChild(a);
    });
    var all = document.createElement('a');
    all.className = 'sheet';
    all.href = 'downloads.html';
    all.textContent = 'All maps';
    box.appendChild(all);
    if (spot) spot.remove();
    var room = map.getContainer();
    var side = map.project(lngLat).x > room.clientWidth / 2 + 1 ? 'right' : 'left';
    var dot = document.createElement('div');
    dot.className = 'spot-pin';
    dot.setAttribute('aria-hidden', 'true');
    var marker = new maplibregl.Marker({ element: dot, anchor: 'bottom' }).setLngLat(lngLat).addTo(map);
    var sheet = document.createElement('div');
    sheet.className = 'spot-sheet';
    var heading = el.querySelector('h3');
    if (heading) sheet.appendChild(heading);
    sheet.appendChild(el);
    spot = popupAt(lngLat, el, {
      className: 'spot-menu', maxWidth: '326px', anchor: side, offset: 34, focusAfterOpen: false
    }).setLngLat(lngLat).setDOMContent(sheet).addTo(map);
    var selected = spot, menu = spot.getElement();
    menu.setAttribute('role', 'dialog');
    if (heading) {
      heading.id = 'spot-title';
      menu.setAttribute('aria-labelledby', heading.id);
    } else menu.setAttribute('aria-label', 'Selected location');
    var closeButton = menu.querySelector('.maplibregl-popup-close-button');
    closeButton.setAttribute('aria-label', 'Close ' + (heading ? heading.textContent : 'selected location'));
    closeButton.focus({ preventScroll: true });
    function menuTop(left, width) {
      var frame = room.getBoundingClientRect();
      var header = $('fresh') || document.querySelector('.bar');
      var bottom = header.getBoundingClientRect().bottom;
      // The base switch sits below the header and can cover a left-hand card.
      var switcher = $('base');
      if (switcher && getComputedStyle(switcher).visibility !== 'hidden') {
        var bounds = switcher.getBoundingClientRect();
        if (left < bounds.right - frame.left && left + width > bounds.left - frame.left) {
          bottom = Math.max(bottom, bounds.bottom);
        }
      }
      var bars = $('top-bars'), cards = bars.getBoundingClientRect();
      if (bars.offsetHeight && getComputedStyle(bars).visibility !== 'hidden' &&
          left < cards.right - frame.left && left + width > cards.left - frame.left) {
        bottom = Math.max(bottom, cards.bottom);
      }
      return Math.max(10, bottom - frame.top + 8);
    }
    function checkMenu() {
      if (!menu.isConnected || standing() || window.matchMedia('(max-width: 700px)').matches) return;
      // A tilted camera can move the pin farther than the requested pan.
      // Use the actual card position after the camera has stopped.
      var box = menu.getBoundingClientRect(), frame = room.getBoundingClientRect();
      var top = box.top - frame.top, limit = room.clientHeight - box.height - 12;
      var corrected = Math.max(menuTop(box.left - frame.left, box.width), Math.min(top, limit));
      if (Math.abs(corrected - top) > 1) menu.style.marginTop = corrected - top + 'px';
    }
    var soon = 0;
    function fitMenu() {
      if (!menu.isConnected) return;
      if (standing()) { menu.classList.add('in-view'); return; }
      var pt = map.project(lngLat), w = room.clientWidth, h = room.clientHeight;
      var dx = 0, dy = 0;
      menu.style.marginTop = '';
      map.off('moveend', checkMenu);
      if (window.matchMedia('(max-width: 700px)').matches) {
        menu.style.maxWidth = '326px';
        sheet.style.maxHeight = '';
        dx = pt.x - w / 2;
        dy = pt.y - (h - menu.offsetHeight) / 2 - 12;
      } else {
        var bars = $('top-bars'), frame = room.getBoundingClientRect();
        var beside = bars.offsetHeight && getComputedStyle(bars).visibility !== 'hidden';
        var start = beside ? bars.getBoundingClientRect().right - frame.left + 8 : 12;
        var end = w - 54;      // keep the zoom and view buttons clear
        if (end - start < 260) start = 12;
        menu.style.maxWidth = Math.min(326, end - start) + 'px';
        var left = pt.x + (side === 'left' ? 34 : -34 - menu.offsetWidth);
        var target = Math.max(start, Math.min(left, end - menu.offsetWidth));
        var minimum = menuTop(target, menu.offsetWidth);
        sheet.style.maxHeight = Math.max(200, Math.min(580, h - minimum - 12)) + 'px';
        var top = pt.y - menu.offsetHeight / 2;
        dx = left - target;
        dy = top - Math.max(minimum, Math.min(top, h - menu.offsetHeight - 12));
      }
      clearTimeout(soon);
      var wait = tappedAt + TWICE - Date.now();
      menu.classList.toggle('card-wait', wait > 0);      // a second tap is for the map below
      if (wait > 0) { soon = setTimeout(fitMenu, wait + 5); return; }
      if (Math.abs(dx) + Math.abs(dy) > 1) {
        map.panBy([dx, dy], { duration: 200 }, { spotPan: true });
        if (map.isMoving()) map.once('moveend', checkMenu);
        else checkMenu();
      } else checkMenu();
    }
    function dismiss(e) {
      if (e.key !== 'Escape' || !(menu.contains(e.target) || e.target === document.body || e.target === map.getCanvas())) return;      // also after the map was dragged
      e.preventDefault();
      e.stopImmediatePropagation();
      selected.remove();
      map.getCanvas().focus({ preventScroll: true });
    }
    var creditBox = room.querySelector('.maplibregl-ctrl-attrib');
    if (creditBox && window.matchMedia('(min-width: 701px)').matches && creditBox.classList.contains('maplibregl-compact-show')) {
      creditBox.querySelector('.maplibregl-ctrl-attrib-button')?.click();
    }
    var creditSize = creditBox && new ResizeObserver(fitMenu);
    if (creditSize) creditSize.observe(creditBox);
    map.on('resize', fitMenu);
    document.addEventListener('keydown', dismiss, true);
    spot.on('close', function () {
      marker.remove();
      if (creditSize) creditSize.disconnect();
      map.off('resize', fitMenu);
      map.off('moveend', checkMenu);
      document.removeEventListener('keydown', dismiss, true);
      if (spot === selected) spot = null;                 // closed is closed: goSki and a shared link ask whether one is open
    });
    fitMenu();
    watchFiles();
    // Files still on their way: when one is here the popup is written again, unless the visitor is already busy in it or has moved the map; then only the row changes.
    function watchFiles() {
      var zoom = map.getZoom(), timer = setInterval(function () {
        if (spot !== selected) { clearInterval(timer); return; }
        fresh.forEach(function (f) {
          var text = f.p && f[1]();
          if (!f.p || f.p.lastChild.nodeValue === text) return;
          f.p.lastChild.nodeValue = text;
          f.p.hidden = !text;
        });
        var now = waits(lngLat), come = Object.keys(now).filter(function (k) { return was[k] && now[k] !== was[k]; });
        if (!come.length || map.isMoving()) return;      // the popup's own pan to make room, too: looked at again in a moment
        var at = map.project(lngLat), busy = el.querySelector('details[open]') || el.scrollTop > 0 || menu.contains(document.activeElement) && document.activeElement !== closeButton && document.activeElement !== menu;
        if (!given && !busy && !standing() && Math.abs(map.getZoom() - zoom) < 0.3 && at.x > 0 && at.y > 0 && at.x < room.clientWidth && at.y < room.clientHeight &&
            come.some(function (k) { return was[k] === 'coming'; }) && !(window.BCM.measuring || window.BCM.busy)) {
          clearInterval(timer);
          redo();
          return;
        }
        come.forEach(function (k) {
          var p = slow[k], text = now[k] === 'coming' ? 'loading\u2026' : given && k !== 'details' ? '' : now[k] === 'lost' ? (k === 'land' ? landLost() : 'did not load, so not known here.')
            : k === 'details' && !atPoint(lngLat).some(function (a) { return under(a, lngLat); }) ? 'there is no Trailcheat map at this spot yet.' : 'here now. Tap the spot again to see them.';
          if (k === 'details' && !now[k]) {            // the area is known now: from here on its own files are waited for
            ['land', 'ways', 'hunt'].forEach(function (x) {
              was[x] = now[x];
              if (!now[x] || given && x !== 'land') return;
              slowRow(x, { land: 'Land records', ways: 'Roads and trails', hunt: 'Hunting unit' }[x], 'loading\u2026', given ? '' : x === 'land' ? landLost() : 'did not load, so not known here.');
              if (slow[x] && p) p.after(slow[x]);
            });
          }
          was[k] = now[k];
          if (!p) return;
          p.lastChild.nodeValue = text;
          p.hidden = !text;
        });
        fitMenu();
      }, 400);
    }
  }
  map.on('contextmenu', function (e) {
    e.preventDefault();
    heldAt = Date.now();
    coords(e.lngLat, e.point);
  });
  function letGo() { clearTimeout(hold); hold = null; }
  // The popup opens under the finger: lifting it must not press the button that is there now
  var lifted = false;
  document.addEventListener('touchstart', function () { lifted = false; }, { capture: true, passive: true });
  document.addEventListener('touchend', function (e) { if (lifted && e.cancelable) e.preventDefault(); lifted = false; }, { capture: true, passive: false });
  map.on('touchstart', function (e) {
    letGo();
    if (e.points.length !== 1) return;
    var where = e.lngLat;
    holdAt = e.point;
    hold = setTimeout(function () { hold = null; lifted = true; heldAt = Date.now(); coords(where, holdAt); }, 600);
  });
  map.on('touchmove', function (e) {
    if (hold && (e.points.length !== 1 || Math.abs(e.point.x - holdAt.x) + Math.abs(e.point.y - holdAt.y) > 10)) letGo();
  });
  ['touchend', 'touchcancel', 'movestart'].forEach(function (n) { map.on(n, letGo); });

  // MapLibre 4.7.1 can lose track of a source when two areas arrive close together, and then throws for its layers ("feature index
  // out of bounds"). One such layer must not leave a tap without any answer: then each is asked by itself.
  function ask(where, ids) {
    try { return map.queryRenderedFeatures(where, { layers: ids }); }
    catch (err) {
      return [].concat.apply([], ids.map(function (id) {
        try { return map.queryRenderedFeatures(where, { layers: [id] }); } catch (e) { return []; }
      }));
    }
  }
  // A road, route or trail whose part is switched off (js/layers.js) is not drawn, but a tap must still say it is there: a closed road
  // must not look like open ground, and another record must not stand in for a motor route's rule and dates.
  function hiddenHere(at, source) {
    var off = window.BCM.layers ? window.BCM.layers.hiddenAt(at) : [];
    function any(test) { return off.some(function (x) { return test(x.source, x.properties); }); }
    var closed = any(function (s, p) { return s === 'roads_added' && p.kind === 'closed'; });
    var said = [];
    if ((source || '').indexOf('mvum') < 0 && any(function (s) { return s.indexOf('mvum') === 0; })) said.push('A motor vehicle route (MVUM) here is switched off in Layers. Its rule and dates decide, not any other record shown here.');
    if (closed) said.push('A road listed as closed here is switched off in Layers.');
    if (!said.length && any(function (s) { return /^(roads_added|trails|mvum_)/.test(s); })) said.push('A road or trail here is switched off in Layers.');
    return said.join(' ');
  }
  // In 3D: the tall building under the finger (tools/build_city_buildings.py), or nothing. Granite's houses carry no height and do not answer.
  // A badge drawn over it comes first. The spot is the building's own middle: the ground seen behind a tower is somewhere else.
  function towerAt(point) {
    if (!map.getLayer('buildings-3d') || !(window.BCM.view3d && window.BCM.view3d.on())) return null;
    var badges = TAP.filter(function (id) { return map.getLayer(id) && map.getLayer(id).type === 'symbol'; });
    if (badges.length && ask(point, badges).length) return null;
    var f = ask(point, ['buildings-3d']).filter(function (x) { return x.properties.t; })[0];
    if (!f) return null;
    return { f: f, middle: new maplibregl.LngLat(f.properties.x, f.properties.y) };
  }
  // Dots on the screen from a spot to a line
  function dotsTo(point, f) {
    var g = f.geometry, best = Infinity;
    (g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : []).forEach(function (line) {
      var a = null;
      line.forEach(function (c) {
        var b = map.project(c);
        if (a) {
          var x = b.x - a.x, y = b.y - a.y, k = x || y ? Math.max(0, Math.min(1, ((point.x - a.x) * x + (point.y - a.y) * y) / (x * x + y * y))) : 0;
          best = Math.min(best, Math.hypot(a.x + x * k - point.x, a.y + y * k - point.y));
        }
        a = b;
      });
    });
    return best;
  }
  // A state line with no vehicle classes can cover a separately mapped trail at phone scale.
  // Keep the state warning and identify the other line without applying its rules to this one.
  function nearbyClass(node, point, top, hits) {
    var p = top.properties;
    if (top.layer.source !== 'trails' || p.use || !/^State record: motor/.test(p.note || '')) return;
    var nearest = null, best = 9;
    hits.forEach(function (f) {
      var t = f.properties;
      if (f.layer.source !== 'trails' || !t.name || !t.motor || t.shut || t.unsure || t.by || t.via) return;
      if (!['ATV trail', 'UTV trail', 'Motorcycle single track', 'All vehicles'].includes(t.use)) return;
      var distance = dotsTo(point, f);
      if (distance < best) { nearest = t; best = distance; }
    });
    if (!nearest) return;
    row(node, 'Nearby trail', nearest.name + ' · ' + nearest.use + '. Check which line you are on. This class applies only to the named trail.');
    if (nearest.note) row(node, 'Nearby limit', nearest.note);
    row(node, 'Nearby line from', WHO[nearest.src]);
    node._nearbyTrail = { name: nearest.name, use: nearest.use, row: node.lastElementChild };
  }
  function whatIs(e) {
    var pad = standing() ? 0 : 9;       // from the ground, a few dots can be a mile
    var box = [[e.point.x - pad, e.point.y - pad], [e.point.x + pad, e.point.y + pad]];
    var ids = TAP.filter(function (id) { return map.getLayer(id); });
    if (!ids.length) return null;
    var close = function (f) { return !(f.properties.far && map.getZoom() >= 11); };      // Wyoming's hunting areas: not drawn close in
    var hits = ask(box, ids).filter(close);
    if (e.tower) hits.unshift(e.tower);
    if (!hits.length) return null;
    if (!e.tower) hits.sort(function (a, b) { return TAP.indexOf(a.layer.id) - TAP.indexOf(b.layer.id); });
    // Badges in a terminal stand close together: the one under the finger comes before a gate or airport beside it
    if (/^air/.test(hits[0].layer.id)) {
      var under = ask(e.point, ids).filter(function (f) { return f.layer.type === 'symbol'; }).sort(function (a, b) { return TAP.indexOf(a.layer.id) - TAP.indexOf(b.layer.id); })[0];
      if (under) hits.unshift(under);
    }
    // Land is judged at the very spot tapped, not in the wider box used for thin lines.
    var spotHits = ask(e.point, ids).filter(close);
    // Ski runs and lifts lie side by side: the one under the finger, or else the nearest. Badges, roads and trails still come first.
    if (/^ski-(runs|lifts)$/.test(hits[0].layer.id)) {
      var skiLine = function (f) { return /^ski-(runs|lifts)$/.test(f.layer.id); }, on = spotHits.filter(skiLine);
      hits.unshift((on.length ? on : hits.filter(skiLine)).map(function (f) { return { f: f, d: dotsTo(e.point, f) }; }).sort(function (a, b) { return a.d - b.d; })[0].f);
    }
    var has = function (id) { return spotHits.filter(function (f) { return f.layer.id === id; })[0]; };
    var lot = has('lots-fill'), land = has('land-fill'), top = hits[0];
    // A nearby service can overlap a trailhead or campsite. For a direct
    // tap on two visible badges, use the one nearest the tap.
    if (top.layer.id === 'sites-icon' && !e.preferredSite && !e.preferredLine && !standing()) {
      var nearestSite = Infinity;
      hits.forEach(function (f) {
        if (f.layer.id !== 'sites-icon' || f.geometry.type !== 'Point') return;
        var center = map.project(f.geometry.coordinates);
        var distance = Math.hypot(center.x - e.point.x, center.y - e.point.y);
        if (distance < nearestSite) { top = f; nearestSite = distance; }
      });
    }
    // Overlapping icons can hide a campsite. Only use its own record from
    // the search area, and only at the pin, never another site of that name.
    if (e.preferredSite && ids.includes('sites-icon')) {
      var siteName = bare(e.preferredSite);
      var sites = parts.sites && parts.sites[e.siteArea];
      var site = sites && sites.find(function (f) {
        if (!f.properties.name || bare(f.properties.name) !== siteName || f.geometry.type !== 'Point') return false;
        var point = f.geometry.coordinates;
        return Math.hypot(point[0] - e.lngLat.lng, point[1] - e.lngLat.lat) < 0.0001;
      });
      if (site) top = { layer: { id: 'sites-icon', source: 'sites' }, properties: site.properties, geometry: site.geometry };
    }
    if (e.preferredLine) {
      var preferred = bare(e.preferredLine);
      var named = hits.filter(function (f) { return f.layer.type === 'line' && f.properties.name; });
      var numbered = (e.roadResult === 'id' || e.roadResult === 'mvum') && hits.find(function (f) {
        var matching = e.roadResult === 'mvum' ? f.layer.source === 'mvum_trails' :
          f.layer.source === 'roads_added' && f.properties.src === 'B';
        return matching && bare(String(e.roadResult === 'id' ? roadId(f.properties) : f.properties.id || '')) === preferred;
      });
      // Search may name a motorcycle trail and a road with the same name.
      if (e.preferredUse) {
        var matching = named.filter(function (f) {
          return f.layer.source === 'trails' && fitsTrailUse(f.properties, e.preferredUse);
        });
        if (matching.length) named = matching;
      }
      top = numbered || e.roadResult === 'name' && named.find(function (f) {
        return f.layer.source === 'roads_added' && f.properties.src === 'B' &&
          f.properties.open && f.properties.about && bare(f.properties.name) === preferred;
      }) || named.find(function (f) { return f.layer.source === 'trails' && numberedTrail(f.properties, e.preferredLine); }) ||
        named.find(function (f) { return bare(f.properties.name) === preferred; }) ||
        named.find(function (f) { return f.properties.also && bare(f.properties.also) === preferred; }) ||
        // A route may be drawn as a named stretch of a larger road. Prefer that
        // stretch over a nearby badge when the visitor asked for the route.
        named.find(function (f) {
          return e.preferredRoad && f.layer.source === 'roads_added' &&
            f.properties.part && bare(f.properties.part) === preferred;
        }) || top;
    }
    // A nearby unnamed path can be first in the tile even when the tap is on a named hike.
    // Only break that tie for an ordinary path with no access information of its own.
    if (!e.preferredLine && !standing() && top.layer.id === 'trails-other' && !top.properties.name &&
        !top.properties.note && !top.properties.use && !top.properties.status && !top.properties.state &&
        !top.properties.vehicle && !top.properties.park && !top.properties.by && !top.properties.wilderness) {
      var best = Math.min(2, dotsTo(e.point, top) - 1);
      spotHits.forEach(function (f) {
        if (f.layer.id !== 'trails-other' || !f.properties.name) return;
        var distance = dotsTo(e.point, f);
        if (distance < best) { top = f; best = distance; }
      });
    }
    // A lot counts as private when its middle lies outside the public land on record: at this very spot the land record itself knows better.
    var ours = land && land.properties.kind !== 'Private land', split = !!(lot && lot.properties.private && ours);
    var isPrivate = !!(lot && lot.properties.private && !ours);        // private, and no public land on record at the spot
    if (top.layer.id === 'lots-fill' || top.layer.id === 'wild-fill' || top.layer.id === 'land-fill') {
      // private lot first, then wilderness, then whoever manages the land
      top = (isPrivate && lot) || has('wild-fill') || land ||
        (lot && { layer: { source: 'none' }, properties: {} });
      if (!top) return null;
    }
    var props = tappedProperties(top, isPrivate || land && land.properties.kind === 'Private land',
      !land || land.properties.kind === 'No data');
    var node = describe(top, land, e.lngLat, props);
    var src = top.layer.source;
    if (node && !standing() && !e.preferredLine) {
      nearbyClass(node, e.point, top, hits);
      // A trailhead or a second trail can cover a named hike. Keep the first
      // card and offer the other trail's own details, including its access rules.
      if (!node._nearbyTrail && (src === 'sites' || src === 'trails')) {
        var nearest = 6;
        hits.forEach(function (f) {
          var t = f.properties;
          if (f.layer.source !== 'trails' || !t.name || !t.about || t.motor ||
              t.name === props.name || t.name === props.also || (props.name && t.also === props.name)) return;
          var distance = dotsTo(e.point, f);
          if (distance < nearest) { nearest = distance; node._nearbyTrail = { name: t.name }; }
        });
      }
    }
    if (node) { node._source = src; node._props = props; node._lines = !top.geometry ? null : top.geometry.type === 'LineString' ? [top.geometry.coordinates] : top.geometry.type === 'MultiLineString' ? top.geometry.coordinates : null; node._land = isPrivate ? '' : land ? land.properties.kind : ''; }
    if (node && split && src !== 'none' && src.indexOf('airport') !== 0) row(node, 'Property', 'A lot that is mostly private reaches this spot, and the land record says public. Check the signs.');
    if (node && src !== 'tax_lots' && src !== 'wilderness' && src !== 'land' && src !== 'none' && src.indexOf('airport') !== 0) {
      // a road, trail or creek: also say whose land it crosses at this spot
      var wild = has('wild-fill');
      row(node, 'Land here', isPrivate ? 'Private property'
        : wild ? (wild.properties.name || 'Wilderness') : land ? (land.properties.name || land.properties.kind) : '');
      if (isPrivate || wild || land && LAND_RULES[land.properties.name]) node.lastElementChild.classList.add('access-rule');
      if (!isPrivate) landRule(node, land);
      if (src === 'trails' && land && !isPrivate) {
        var official = node.querySelector('.site-link');
        if (!official && land.properties.name === 'Canyonlands National Park') {
          official = document.createElement('a');
          official.className = 'site-link';
          official.href = 'https://www.nps.gov/cany/planyourvisit/hiking.htm';
          official.textContent = 'Canyonlands hiking information';
          official.target = '_blank';
          official.rel = 'noopener noreferrer';
        }
        if (official) node.appendChild(official);
      }
      if (land && land.properties.kind === 'Tribal land') row(node, 'Access', 'Tribal land: the tribe’s rules apply. Ask the tribal office before you enter.');
      if (land && land.properties.name === SHARED) sharedSays(node);
      else if (land && land.properties.kind === 'Military land') row(node, 'Warning', 'Military land: stay out unless the installation says it is open.');
    }
    // Most snowmobile trails run on a road or trail that the map draws too, and that one answers the tap: its dates are for wheels or feet, so the winter's are said below them.
    var sled = node && /^(mvum_roads|mvum_trails|roads_added|trails)$/.test(src) && hits.filter(function (f) { return f.layer.source === 'snow_trails'; })[0];
    if (sled) {
      row(node, 'Also here in winter', (/snowmobile trail/i.test(sled.properties.name || '') ? sled.properties.name : sled.properties.name ? sled.properties.name + ', a snowmobile trail' : 'Snowmobile trail') + ', over snow only');
      snowSays(node, sled.properties, e.lngLat);
    }
    if (node && map.getLayer('hunt-fill') && map.getLayoutProperty('hunt-fill', 'visibility') !== 'none') {
      var unit = ask(e.point, ['hunt-fill'])[0];
      if (unit) {
        var emu = / elk management unit$/.test(unit.properties.name);
        if (unit.properties.far && map.getZoom() >= 11) row(node, 'Hunting unit', 'Wyoming’s map is only good for a wide view: zoom out to see it');
        else row(node, emu ? 'Hunting district' : 'Hunting unit', unit.properties.name + (unit.properties.num ? (emu ? ' (district ' : ' (unit ') + unit.properties.num + ')' : ''));
      }
    }
    return node;
  }
  function inspect(e) { coords(e.lngLat, e.point); }

  // ---- Layers and legend panel -----------------------------------------------
  var list = $('layer-list');
  GROUPS.forEach(function (g) {
    var sec = document.createElement('section');
    sec.className = 'layer';
    var lab = document.createElement('label');
    lab.className = 'switch';
    var cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.id = 'sw-' + g.id;
    cb.checked = g.on;
    cb.addEventListener('change', function () {
      window.BCM.setGroup(g.id, cb.checked);
    });
    var name = document.createElement('span');
    name.textContent = g.label;
    lab.appendChild(cb); lab.appendChild(name);
    sec.appendChild(lab);
    var bad = document.createElement('p');
    bad.id = 'failed-' + g.id;
    bad.className = 'layer-note layer-failed';
    bad.textContent = 'Did not load. Switch off and on to try again.';
    bad.setAttribute('role', 'status');
    bad.hidden = true;
    sec.appendChild(bad);
    if (g.note) {
      var n = document.createElement('p');
      n.className = 'layer-note';
      n.textContent = g.note;
      sec.appendChild(n);
      if (g.forests) {
        n.id = 'mvum-note';
        var details = document.createElement('details'), summary = document.createElement('summary');
        details.className = 'layer-note forest-list';
        summary.textContent = 'Which forests?';
        details.appendChild(summary);
        g.forests.forEach(function (text) {
          var line = document.createElement('p');
          line.textContent = text;
          details.appendChild(line);
        });
        sec.appendChild(details);
      }
    }
    if (g.pick) {
      var picks = document.createElement('div');
      picks.className = 'ski-show layer-pick';
      picks.setAttribute('role', 'group');
      picks.setAttribute('aria-label', g.pick.label);
      g.pick.of.forEach(function (o) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = o[1];
        b.setAttribute('aria-pressed', String(o[0] === (store.get(g.pick.key) || g.pick.of[0][0])));
        b.addEventListener('click', function () {
          store.set(g.pick.key, o[0]);
          Array.prototype.forEach.call(picks.children, function (x) { x.setAttribute('aria-pressed', String(x === b)); });
          g.pick.run();
          if (!g.on) cb.click();             // picking a carrier means wanting to see it
        });
        picks.appendChild(b);
      });
      sec.appendChild(picks);
    }
    var ul = document.createElement('ul');
    ul.className = 'samples';
    g.samples.forEach(function (s) {
      var li = document.createElement('li');
      li.dataset.key = s.key;
      if (s.only) li.dataset.only = s.only;      // of one country: hidden in the others (css/site.css)
      var sw;
      if (s.icon) {
        sw = badge(s.key, 44);
        sw.className = 'swatch-icon';
        sw.setAttribute('aria-hidden', 'true');
      } else if (s.fill) {
        sw = document.createElement('span');
        sw.className = 'swatch box';
        sw.style.background = s.fill;
        sw.style.border = (s.w || 2) + 'px ' + (s.dash ? 'dashed ' : 'solid ') + s.c;
      } else {
        sw = sampleLine(s);
      }
      var t = document.createElement('span');
      t.textContent = s.t;
      if (/^snow[1-6]$/.test(s.key)) {
        var labels = ['Up to 10 cm', '10 to 25 cm', '25 to 51 cm', '51 to 99 cm', '99 to 150 cm', 'Over 152 cm'];
        var update = function () { t.textContent = units.metric ? labels[Number(s.key.slice(-1)) - 1] : s.t; };
        update();
        document.addEventListener('bcm:units', update);
      }
      li.appendChild(sw); li.appendChild(t);
      ul.appendChild(li);
    });
    sec.appendChild(ul);
    sec.id = 'sec-' + g.id;
    list.appendChild(sec);
  });

  var panel = $('panel'), opener = $('panel-open');
  function showPanel(on) {
    if (on && spot) spot.remove();
    panel.hidden = !on;
    opener.setAttribute('aria-expanded', String(on));
    document.body.classList.toggle('panel-on', on);
    if (on) $('panel-close').focus(); else opener.focus();
  }
  opener.addEventListener('click', function () { showPanel(panel.hidden); });
  $('panel-close').addEventListener('click', function () { showPanel(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !panel.hidden) showPanel(false);
  });

  // ---- Search: names already on the map, and GPS coordinates -------------------
  // Everything is looked up on the visitor's device. Nothing typed is sent anywhere, and it never picks which file is asked for:
  // the same lists come in the same order for everyone, a little later while a town's whole name stands in the box.
  // Search opens with towns and famous destinations. layers/names.json has the lakes, summits and other landmarks of
  // every area too; and layers/<area>/places.json with every name, only for the areas nearest the middle of the map ("Look
  // farther out" fetches the next ones). Browsing the list of places and pasted coordinates need none of them.
  var find = $('find'), findBox = $('find-box'), findList = $('find-list'), findNote = $('find-note'), findOpen = $('find-open');
  var pin = null, towns = null, highlights = null, landmarks = null, tried = {}, lists = {}, waiting = 0, missed = '';
  var NEAREST = 9, FARTHER = 12;
  var RANK = { 'Town or place': 0, 'Motor trail': 0, 'Motor trail, not confirmed': 0, 'Road or trail': 1, '4x4 road or trail (jeep, UTV)': 0, 'Rough road (street-legal vehicles)': 0, 'Bicycle trail': 0, 'Bicycle and motorcycle trail': 0, 'Motorcycle trail': 0, 'ATV trail': 0, 'UTV trail': 0, 'Hiking trail': 2, 'Route of several trails': 2, 'Wilderness': 1, 'Park': 1, 'Lake': 2, 'Summit': 2, 'Road or street': 3, 'Creek or river': 3 };
  var HELP = 'Search by name, road number or GPS.', NOT_READ = 'These coordinates were not understood. Write them like 44.8097, -118.4175: latitude first, with points.';

  // js/coords.js: a position, { unclear: true } when it looks like one and cannot be read for sure, or null for a name
  function readCoords(text) { return window.COORDS ? window.COORDS.read(text, inArea) : null; }
  function regionAt(c) {
    var own = REGIONS.filter(function (r) { return r.is && r.is(c); })[0];
    return own || REGIONS.filter(function (r) { return !r.is && c.lng >= r.box[0][0] && c.lng <= r.box[1][0] && c.lat >= r.box[0][1] && c.lat <= r.box[1][1]; })[0];
  }
  function inArea(c) { return !!regionAt(c); }
  function abroadAt(c) { var r = regionAt(c); return !!r && r.id !== 'US'; }
  // Kilometers from the first moment of a trip in another country, before the map has moved there and its list of squares is in.
  function unitsFor(c) {
    var metric = abroadAt(c);
    if (unitChoice && !unitChoice.dataset.chosen && units.metric !== metric) setUnits(metric);
  }
  var radarWas = false;
  function radarOn() { return GROUPS.some(function (g) { return g.id === 'radar' && g.on; }); }
  // Before going to a spot: in another country the map's limits and pictures change first. True when they did: then jump, do not fly.
  function toRegion(c, id) {
    var r = id ? REGIONS.filter(function (x) { return x.id === id; })[0] : regionAt(c);
    if (!r || r === region) return false;
    var B = window.BCM;
    if (B && B.view3d && B.view3d.on()) B.view3d.flat();      // also ends the standing view. Its credit and heights belong to the other country
    if (geo._watchState !== 'OFF') stopTracking();            // the visitor is not there: their position would pull the map back
    // The radar covers the US only, and it gives back the limits it found: off first, and on again after the way back.
    if (B && radarOn()) { B.setGroup('radar', false); store.set('layer:radar', '1'); radarWas = true; }
    if (spot) spot.remove();
    map.stop();                 // before the change: the end of a flight still belongs to the country it was in (crossed())
    region = r;
    unitsFor(c);
    map.setMaxBounds(r.hold);
    if (ready) applyBase();
    if (B && r.id === 'US' && radarWas) { radarWas = false; B.setGroup('radar', true); }
    document.dispatchEvent(new CustomEvent('bcm:region'));
    return true;
  }

  // Over the border between Ontario and the United States by moving the map: its pictures, units and words follow, and nothing else stops.
  function crossed() {
    var r = regionAt(map.getCenter());
    if (!r || r === region || !(r.is || region.is) || !ready || map.isMoving()) return;
    var B = window.BCM;
    if (B && radarOn()) { B.setGroup('radar', false); store.set('layer:radar', '1'); radarWas = true; }
    region = r;
    unitsFor(map.getCenter());
    map.setMaxBounds(r.hold);
    applyBase();
    if (B && r.id === 'US' && radarWas) { radarWas = false; B.setGroup('radar', true); }
    document.dispatchEvent(new CustomEvent('bcm:region'));
  }
  map.on('moveend', crossed);

  // The lists of this opening of Search. 0: none asked for yet, 1: the towns are on their way, 2: a short wait for the typing to
  // stop, 3: the rest is on its way, 4: all here (or did not come). eager: the rest is very slow, so show what is here meanwhile.
  var step = 0, restTimer = 0, eager = false, farOut = false;
  function busy() { return quickPending || waiting > 0 || step > 0 && step < 4; }
  var quickRequest, quickPending = false, quickFailed = false, destinationWeight = new WeakMap();
  var firstSki = null, knownIndex = null;
  // Other names people use for well-known hikes ("Half Dome cables"), from layers/permits.json (js/permits.js): area -> rows like the other lists
  var hikeNames = {}, hikesLost = false;
  function permitNames() {
    window.BCM.permits.load({ boxes: [] }).then(function (all) {
      hikeNames = {};
      all.forEach(function (h) {
        if (h.ride) return;                  // riding places are in famous.json (data/riding_places.json): found without this list too
        (h.aka || []).forEach(function (a) {
          var row = [a[0], 'Hike: read its rules first', a[1], a[2]];
          destinationWeight.set(row, 90);
          (hikeNames[h.area] = hikeNames[h.area] || []).push(row);
        });
      });
      if (knownCenter) showKnown();
      else if (!find.hidden && findBox.value.trim()) search(true);
    }).catch(function () { hikesLost = true; });
  }
  document.addEventListener('bcm:permit-aliases', permitNames);
  document.addEventListener('bcm:permits', function () {
    if (!window.PermitCells) permitNames();
    else if (knownCenter) showKnown();
    else if (!find.hidden && findBox.value.trim()) search(true);
  });
  function quickNames() {
    if (quickRequest) return quickRequest;
    function read(name) {
      return readJSON('layers/' + name + '.json').then(function (data) {
        if (!data || Array.isArray(data) || !Object.keys(data).length ||
            Object.keys(data).some(function (id) { return !Array.isArray(data[id]); }) ||
            AREAS && AREAS.some(function (area) { return !Array.isArray(data[area.id]); })) throw new Error('Incomplete names');
        return data;
      }).catch(function () { quickFailed = true; return null; });
    }
    quickFailed = false;
    quickPending = true;
    // The preview is enough to start a search, but it is never a complete list.
    var stop = new AbortController(), timer;
    var timeout = new Promise(function (resolve) {
      timer = setTimeout(function () { stop.abort(); resolve(); }, 1500);
    });
    var first = highlights ? Promise.resolve() : readJSON('js/search-first.json', stop.signal).then(function (data) {
      if (stop.signal.aborted) return;
      var preview = {};
      Object.keys(data.areas).forEach(function (id) {
        preview[id] = data.areas[id][1];
        preview[id].forEach(function (row) {
          if (row[1] !== 'Town or place' && row.length === 4) destinationWeight.set(row, 100);
        });
      });
      firstSki = new Map(data.ski.map(function (row) { return [row[0], row]; }));
      highlights = preview;
      if (knownCenter) showKnown();
      else if (!find.hidden && findBox.value.trim()) search(true);
    }).catch(function () { /* The full lists work without the preview. */ });
    quickRequest = Promise.race([first, timeout]).then(function () {
      clearTimeout(timer);
      var landmarksReady = read('famous').then(function (data) {
        if (!data) return null;
        Object.keys(data).forEach(function (id) {
          data[id].forEach(function (row) {
            if (row.length === 5) destinationWeight.set(row, row.pop());
          });
        });
        // The nearby list needs only coordinates. Keep the typed results
        // stable until both full indexes are ready.
        knownIndex = data;
        if (knownCenter) showKnown();
        return bareAll(data).then(function () { return data; });
      });
      var townsReady = read('towns').then(function (data) {
        return bareAll(data).then(function () { return data; });
      });
      return Promise.all([landmarksReady, townsReady]);
    }).then(function (data) {
      highlights = data[0] || highlights;
      towns = data[1] || towns;
      firstSki = null;
      if (AREAS && highlights && towns) setTimeout(known, 0, 'moab');
    }).catch(function () { quickFailed = true; }).then(function () {
      quickPending = false;
      if (knownCenter) showKnown();
      else if (step > 1 && !find.hidden && findBox.value.trim()) search(true);
    });
    return quickRequest;
  }
  // A list that did not arrive is asked for again when Search opens again or the signal is back.
  function quickAgain() {
    if (!quickFailed || quickPending || find.hidden) return;
    quickRequest = null;
    quickNames();
  }
  window.addEventListener('online', quickAgain);
  function wantNames() {
    if (!AREAS || find.hidden) return;
    if (window.MEDICAL) MEDICAL.ready(readJSON);
    if (!step) {
      if (landmarks && !waiting && nearest().every(function (a) { return Array.isArray(lists[a.id]); })) { step = 4; return; }
      step = towns || landmarks ? 2 : 1;
      if (step === 1) {
        restTimer = setTimeout(theRest, 4000);    // the towns are slow: do not wait for them
        quickNames().then(function () {
          if (step === 1) step = 2;
          if (!find.hidden && findBox.value.trim()) search(true);
        });
      }
    }
    if (step === 4 && !legacyNames) {
      var query = placeQuery(findBox.value.trim());
      if (query.ends && AREAS.some(function (area) {
        return area.namesIndex && !requestedRegions.has(area.namesIndex) && !lost.has(area.namesIndex) && (area.states || []).some(function (code) {
          return query.states.indexOf(code) >= 0;
        });
      })) loadNames();
    }
    if (step !== 2) return;
    clearTimeout(restTimer);
    restTimer = setTimeout(theRest, towns ? 500 : 0);
  }
  function theRest() {
    if (find.hidden || step > 2) return;
    step = 3;
    eager = false;
    loadNames();
    if (!waiting) { step = 4; search(true); return; }
    if (!towns) search(true);
    setTimeout(function () { if (step === 3 && !find.hidden) { eager = true; search(true); } }, 10000);
  }
  // Keep only the best few entries. Equal entries retain manifest order.
  function keepBest(rows, item, limit, compare) {
    var index = rows.length;
    if (index === limit && compare(item, rows[index - 1]) >= 0) return;
    while (index && compare(item, rows[index - 1]) < 0) index--;
    rows.splice(index, 0, item);
    if (rows.length > limit) rows.pop();
  }
  function byDistance(a, b) { return a.distance - b.distance; }
  function nearest() {
    var c = map.getCenter(), best = [];
    AREAS.forEach(function (area) {
      if (area.files.indexOf('places') < 0) return;
      keepBest(best, { area: area, distance: away(area, c) }, NEAREST, byDistance);
    });
    return best.map(function (item) { return item.area; });
  }
  // A regional index uses the same rows as the legacy offline index.
  // The whole list (layers/names.json) is asked for when the regions near the map have nothing by that name, or with "Look farther out":
  // a lake or a summit must be found from anywhere without its state.
  var requestedRegions = new Set(), legacyNames = false, askedAll = '';
  var lost = new Set();                     // files that did not come: asked for again when Search is opened again, not before
  function loadLandmarks(get, everywhere) {
    function fallback() {
      if (legacyNames || lost.has('all')) return;
      legacyNames = true;
      get('layers/names.json', function (data) {
        if (data && !data.features) return bareAll(data).then(function () { landmarks = Object.assign({}, data, landmarks); });      // a saved copy may be older than what is here
        legacyNames = false;
        lost.add('all');
      });
    }
    if (legacyNames) return;
    if (!landmarks) landmarks = {};
    if (everywhere) return fallback();
    var query = placeQuery(findBox.value.trim());
    var states = query.ends ? query.states : [];
    var candidates = states.length ? AREAS.filter(function (area) {
      return (area.states || []).some(function (code) { return states.indexOf(code) >= 0; });
    }) : nearest();
    var regions = new Map();
    candidates.forEach(function (area) {
      var path = area.namesIndex;
      if (!path || !/^layers\/names\/[a-z0-9_-]+\.json$/i.test(path)) return fallback();
      if (requestedRegions.has(path) || lost.has(path)) return;
      if (!regions.has(path)) regions.set(path, []);
      regions.get(path).push(area.id);
    });
    if (legacyNames) return;
    regions.forEach(function (ids, path) {
      requestedRegions.add(path);
      get(path, function (data) {
        if (!data || !ids.every(function (id) { return Array.isArray(data[id]); })) {
          requestedRegions.delete(path);
          lost.add(path);
          fallback();
          return;
        }
        ids.forEach(function (id) { bareNames(data[id]); });
        Object.assign(landmarks, data);
      });
    });
  }
  function loadNames(farther, everywhere) {
    if (!AREAS) return;
    var c = map.getCenter(), all = farther ? AREAS.filter(function (a) { return a.files.indexOf('places') >= 0; })
      .sort(function (a, b) { return away(a, c) - away(b, c); }) : nearest();
    all = all.filter(function (a) { return !lists[a.id]; });
    if (farther) all = all.filter(function (a) { return !tried[a.id]; }).concat(all.filter(function (a) { return tried[a.id]; })).slice(0, FARTHER);
    missed = '';
    function get(url, keep) {
      waiting++;
      readJSON(url).then(keep).then(done, function () { keep(null); done(); });
    }
    function done() {
      if (--waiting) { if (step === 3 && eager && !find.hidden) search(true); return; }
      if (step === 3) step = 4;
      var late = !farOut;                    // "Look farther out" was pressed for better rows: those may come first
      farOut = false;
      if (find.hidden || knownCenter) return;
      if (findBox.value.trim()) search(late);
      else if (missed) findNote.textContent = missed;          // the list of places stays as the visitor left it
    }
    loadLandmarks(get, farther || everywhere);
    all.forEach(function (a) {
      lists[a.id] = 'asked';
      get(layerFile(a, 'places'), function (d) {
        if (Array.isArray(d)) { lists[a.id] = d; bareNames(d); return; }
        delete lists[a.id];                  // asked for again when Search is opened again
        tried[a.id] = true;                  // but "Look farther out" goes past it first: with no signal, saved areas may lie beyond
        missed = d ? 'No signal: Search knows every name only in the areas you saved.'       // sw.js hands out an empty layer
          : 'Some lists of names did not load. Coordinates still work. Close and reopen to try again.';
      });
    });
  }
  // "Granite, Oregon", "Granite OR" or "Granite Oregon": the name, and the state it ends with. ends: whole words of a state, not the start of one
  function placeQuery(text) {
    var words = text.toLowerCase().split(/[,\s]+/).filter(Boolean), out = { name: words.join(' '), place: '', states: [], ends: false };
    Object.keys(stateNames).forEach(function (code) {
      [code, stateNames[code]].forEach(function (full, i) {
        if (full === 'CH') return;                       // not a code people type, and the start of many names
        var end = full.toLowerCase().split(' '), n = end.length;
        if (words.length <= n) return;
        var typed = words.slice(-n).join(' '), whole = typed === end.join(' ');
        if (!whole && !(i && n === 1 && typed.length >= 3 && end[0].indexOf(typed) === 0)) return;
        if (whole && n > 1) out.states = [];
        out.states.push(code);
        out.ends = out.ends || whole;
        out.place = words.slice(0, -n).join(' ');
      });
    });
    return out;
  }
  // sure: only the rows at the top that no list still on its way can come before: towns by their whole name, or else by its start
  function placesFor(text, sure, results) {
    var q = placeQuery(text);
    // "Iron Ore" is a name before it is the start of Oregon
    var stateFirst = q.states.length && (q.ends || text.indexOf(',') >= 0), there = null, any = null;
    // "Mount Washington" is a whole name, not a place called "Mount" in Washington; "Moab Utah" is Moab
    if (stateFirst && text.indexOf(',') < 0) {
      there = matches(q.place, q.states);
      any = matches(q.name);
      var inState = there[0], named = any[0];
      if (named && named.s < 10 && bare(named.p[0]) === bare(q.name) && !(inState && bare(inState.p[0]) === bare(q.place))) stateFirst = false;
    }
    if (sure) {
      var top = results || (stateFirst ? there || matches(q.place, q.states) : any || matches(q.name || text)), best = top.length ? top[0].s : -1;
      return best === 0 || best === 10 ? top.filter(function (o) { return o.s === best; }) : [];
    }
    if (!q.states.length) return matches(q.name || text);
    there = there || matches(q.place, q.states);
    any = any || matches(q.name);
    var seen = {};
    return (stateFirst ? there.concat(any) : any.concat(there)).filter(function (o) {
      var k = o.a.id + '/' + o.p.join('/');
      return seen[k] ? false : seen[k] = true;
    }).slice(0, 40);
  }
  // "sedona hikes", "best jeep trails near moab": what people type is a place and what they want to do there. Only when nothing has the whole name
  var WANTED = /^(?:(?:the|hik(?:es?|ing)|trails?|jeep(?:ing)?|4x4|4wd|atvs?|utvs?|ohv|orv|sxs|dirt|bikes?|biking|mtb|mountain|off|road|offroad(?:ing)?|riding|camping|campgrounds?|loop|maps?|near|in|around|at|best)(?: |$))+$/;
  // A sentence is no place, and each try looks through every list: so only this many words and tries (tools/test_search.js holds the time)
  var LONG = 10, TRIES = 6, SMALL = /^(?:(?:the|this|that|to|go|does|is|are|can|i|my|a|an|of|on|for|with|and|or|how|what|where|when)(?: |$))*(?:(?:the|to|lakes?|rivers?|creeks?|mountains?|hills?|ridge|top|roads?|trails?|springs?|falls|beach|town|city|winter|summer)(?: |$)){0,1}$/;      // "the lake" is no place either
  var titles = new WeakMap();
  function bareTitle(a) { if (!titles.has(a)) titles.set(a, bare(a.name)); return titles.get(a); }
  function isPlace(name) {
    var q = placeQuery(name);
    function whole(o) { return o.s < 10; }
    return matches(name, null, null, true).some(whole) || !!q.states.length && matches(q.place, q.states, null, true).some(whole);
  }
  function placeIn(text) {
    var words = bare(text).split(' '), tries = 0;
    if (words.length > LONG) return '';
    for (var n = words.length - 1; n > 0; n--) {
      for (var from = words.length - n; from >= 0; from--) {      // the longest name first, and of those the one at the end
        var before = words.slice(0, from).join(' '), after = words.slice(from + n).join(' '), name = words.slice(from, from + n).join(' ');
        if (before && !WANTED.test(before) || after && !WANTED.test(after) || WANTED.test(name)) continue;
        if (name.length < 3) continue;
        if (tries++ === TRIES) return '';
        if (isPlace(name)) return name;
      }
    }
    return '';
  }
  // "zion angels landing", "cathedral rock sedona", "Carrizo Impact Area Ocotillo Wells CA": a place and a name there. Only squares with the
  // place in their title, or that hold it. Of all ways to part the words the first with a whole name wins, the place itself stays in the list,
  // and closed ground comes before its neighbors.
  function namedAt(text) {
    var q = placeQuery(text), found = q.ends ? parted(q.place, q.states) : [];
    return found.length ? found : parted(text, null);      // "zion angels la" is not in Louisiana
  }
  // Is this a town, a well-known place or part of a square's title? A look into one set, so every way to part the words can be asked
  var places = null;
  function known(name) {
    if (!places || places.towns !== towns || places.famous !== highlights) {
      places = { towns: towns, famous: highlights, names: new Set(), ride: [], titles: '' };
      [towns, highlights].forEach(function (all) {
        Object.keys(all || {}).forEach(function (id) {
          var index = bareNames(all[id]);
          index.names.forEach(function (n, i) { places.names.add(n); if (index.kinds[i].ride) places.ride.push(' ' + n + ' '); });
        });
      });
      AREAS.forEach(function (a) { places.titles += ' ' + bareTitle(a) + ' \n'; });
    }
    var words = name.split(' ');
    return places.names.has(name) || places.names.has(name + ' trail') || places.names.has(name + ' national park') || places.titles.indexOf(' ' + name + ' ') >= 0 ||
      places.ride.some(function (n) { return n.lastIndexOf(' ' + words[0] + ' ', 0) === 0 && words.every(function (w) { return n.indexOf(' ' + w + ' ') >= 0; }); });
  }
  function parted(text, states) {
    var words = bare(text).split(' '), best = null, tries = 0;
    if (words.length > LONG) return [];
    for (var n = 1; n < words.length && n <= 6; n++) {
      for (var end = 0; end < 2; end++) {
        var place = (end ? words.slice(-n) : words.slice(0, n)).join(' ');
        var name = (end ? words.slice(0, -n) : words.slice(n)).join(' ').replace(end ? / (?:near|in|at)$/ : /^(?:near|in|at) /, '');
        if (place.length < 3 || SMALL.test(place) || WANTED.test(place) || REST.test(place) || name.length < 3 || !known(place)) continue;
        if (tries++ === TRIES) return ordered(best);
        var spots = matches(place, states, null, true).filter(function (o) { return o.s < 10; }), ids = spots.filter(function (o) { return o.s === 0; }).slice(0, 3).map(function (o) { return o.a.id; });
        // A park's outline is cut at the edge of its square: the park goes on in the squares it touches (Cades Cove, west of the list that has the Smokies)
        var ground = spots.filter(function (o) { return o.same && o.p.length > 4; }).slice(0, 3).map(function (o) { return o.p; });
        var there = matches(name, states, function (a) {
          return (' ' + bareTitle(a) + ' ').indexOf(' ' + place + ' ') >= 0 || ids.indexOf(a.id) >= 0 ||
            ground.some(function (g) { return a.box[0] <= g[4] + 0.001 && a.box[2] >= g[2] - 0.001 && a.box[1] <= g[5] + 0.001 && a.box[3] >= g[3] - 0.001; });
        }).filter(function (o) { return o.s < 30; });
        if (there.length && there[0].s < 10) return ordered({ there: there, spots: spots });
        if (there.length && !best) best = { there: there, spots: spots };
        else if (best) best.spots = best.spots.concat(spots);      // the other half may be the place that was meant
      }
    }
    return ordered(best);
  }
  function ordered(best) {
    if (!best) return [];
    var rows = best.there.concat(best.spots.slice(0, 5)).filter(function (o, i, all) { return all.findIndex(function (x) { return x.p === o.p; }) === i; });
    function shut(o) { return /^Closed\b/.test(o.p[1]); }
    return rows.filter(shut).concat(rows.filter(function (o) { return !shut(o); })).slice(0, 40);
  }
  // Short and older names that no list has. Only the whole text
  var OTHER = {
    rmnp: 'rocky mountain national park', gsmnp: 'great smoky mountains national park', smokies: 'great smoky mountains national park', 'great smokies': 'great smoky mountains national park',
    'smoky mountain': 'great smoky mountains national park', 'smoky mountains': 'great smoky mountains national park', tetons: 'grand teton national park', 'grand tetons': 'grand teton national park',
    'clingmans dome': 'kuwohi', bwca: 'boundary waters canoe area wilderness', bwcaw: 'boundary waters canoe area wilderness', jmt: 'john muir trail', pct: 'pacific crest trail',
    koh: 'king of the hammers', isdra: 'imperial sand dunes recreation area',
    'devils garden primitive trail': 'primitive loop', 'arches primitive trail': 'primitive loop',
    'mill canyon dinosaur tracks': 'dinosaur tracks', 'mill canyon bone trail': 'dinosaur bone',
    'mill canyon dinosaur bone trail': 'dinosaur bone', 'dinosaur bone hiking trail': 'dinosaur bone',
    'copper ridge dinosaur tracksite': 'copper ridge dinosaur tracks',
    'copper ridge dinosaur tracks interpretive site': 'copper ridge dinosaur tracks',
    'dinosaur stomping grounds trail': 'dinosaur stomping ground trail',
    'colorado river overlook road': 'd3246', 'colorado river overlook': 'd3246',
    'white knuckle hill': 'behind the rocks trail white knuckle route',
    'behind the rocks white knuckle': 'behind the rocks trail white knuckle route',
    'behind the rocks hunter canyon': 'behind the rocks trail hunter canyon route',
    'shafer basin road': 'shafer basin rd', 'lavender davis canyon road': 'lavender davis canyon rd',
    'fins and things south': 'fins and things daylight only section',
    'fins and things daylight only': 'fins and things daylight only section',
    'porcupine 4x4': 'porcupine 4x4 trail', 'metal masher alternate exit': 'metal masher alt exit',
    'tusher mill canyon link': 'tusher mill cnyn link', 'monitor merrimac trail': 'buttes and towers monitor merrimac trail',
    'hidden canyon bottom': 'hidden cnyn bottom', 'hidden canyon rim': 'hidden canyon rim',
    'hidden canyon 4x4': 'hidden canyon', 'hidden canyon jeep trail': 'hidden canyon',
    'pickle trail': 'pickle', 'pickle': 'pickle',
    'bartlett wash road': 'bartlett wash', 'tusher tunnel road': 'tusher tunnel',
    'determination towers road': 'determination towers', 'thornburg road': 'thornburg',
    'ten mile wash': 'tenmile wash trail', 'tenmile wash': 'tenmile wash trail',
    'ten mile canyon': 'tenmile wash trail', 'tenmile canyon': 'tenmile wash trail',
    'ten mile wash trail': 'tenmile wash trail', 'tenmile wash trail': 'tenmile wash trail',
    'north fork ten mile wash': 'n fork ten mile wash', 'north fork tenmile wash': 'n fork ten mile wash',
    'north fork 10 mile wash': 'n fork ten mile wash', 'n fork ten mile wash': 'n fork ten mile wash',
    'north fork ten mile wash trail': 'n fork ten mile wash',
    'duma mine cutoff motorcycle trail': 'duma mine cutoff', 'rim of rim hillclimb': 'rim of the rim hillclimb',
    'petrified forest sigletrack': 'petrified forest singletrack',
    'five hole arch': 'five hole collonade arch', 'dellenbaugh tunnel': 'dellenbaugh tunnel foot trail',
    'dellenbaugh tunnel trail': 'dellenbaugh tunnel foot trail',
    'lower gemini bridges': 'lower gemini bridges trail',
    'jewell tibbets arch trail': 'jewel tibbets arch', 'jewel tibbetts arch trail': 'jewel tibbets arch',
    'jewell tibbets arch': 'jewel tibbets arch', 'jewel tibbetts arch': 'jewel tibbets arch',
    'anticline overlook trail': 'anticline overlook',
    sw1: 'salt wash', ttip1: 'tri tip', rs1: 'red slot', bfs1: 'bartlett flat singletrack',
    dw1: 'dubinky wash', rf1: 'ruby fenceline', swh1: 'south wipeout hill',
    dc1: 'dead cow atv trail', dc3a: 'dead cow road', d2763b: 'dead cow',
    swl1: 'salt wash oil well wash link atv trail',
    'dead cow atv trail': 'dead cow atv trail', 'dead cow road': 'dead cow road',
    'salt wash oil well wash link atv trail': 'salt wash oil well wash link atv trail',
    'tenmile wash midpoint access road': 'tenmile wash midpoint access road',
    'ten mile wash midpoint access road': 'tenmile wash midpoint access road',
    dc2: 'dead cow motorcycle trail', dc3: 'dead cow cutoff',
    'stone figure': 'stone figure', 'stone figures': 'stone figure',
    'brians trail': 'brians trail', 'bryans trail': 'brians trail',
    'brian trail': 'brians trail', 'bryan trail': 'brians trail', 'oil well wash road': 'oil well wash', 'oil well wash': 'oil well wash',
    kle1: 'kids east', klw1: 'kids west', rwl1: 'red wash no name link',
    'kids loop east': 'kids east', 'kids loop west': 'kids west', 'kids loop': 'kids'
  };
  // BLM IDs with both open and closed sections in the Moab road inventory.
  var mixedMoabRoads = new Set(['D0585', 'D0605', 'D0608', 'D0618', 'D0622', 'D0624', 'D0625',
    'D0661', 'D1497', 'D1506', 'D1509', 'D1520', 'D1525', 'D1528']);
  // Named pins on documented BLM sections, not the entire road.
  var MOAB_SECTIONS = {
    'Dripping Spring': 'D1841', 'Box Car Bridge Trail': 'D1520', 'Canyons Overlook': 'D0625',
    'Trout Springs Trail': 'D1506', 'Muleshoe Canyon': 'D1649', 'Mail Station Spur': 'D1400',
    'Meader Ranch Road': 'D0684', 'Sand Slide': 'D1447', 'Canyonlands Overlook': 'D0605',
    'Yellow Circle': 'D0672', 'Kane Canyon Rim': 'D0663', 'Harts Draw': 'D1453',
    'Strike Ravine': 'D0674', 'Strike Ravine Jeep Trail': 'D0671',
    'Behind The Rocks Trail (Hunter Canyon Route)': 'D1818', 'Kane Creek Canyon Trail Entrance': 'D1645',
    'Hamburger Rock': 'D1176', 'Old Highway Road': 'D1700', 'Falls Loop': 'D1762',
    'Benchland Trail': 'D0646', 'Kamikaze Jeep Trail': 'D1506', 'Wind Whistle Rock': 'D1416',
    'Fire Station Road': 'D0680', 'Catacomb Spur': 'D1840', 'Tukuhnikivatz Arch': 'D1683',
    'Davis Canyon': 'D1443', 'Hunter Canyon Rim': 'D1825', 'Hunter Rim Trail': 'D1825',
    'Lake Loop': 'D1761', 'Hart Point Road': 'B121', 'Mail Station Road': 'B138', 'Mail Station Spur Road': 'B158',
    'Rustlers Cutoff': 'B168', 'Rustlers Spur Road': 'B170', 'Pole Canyon Road': 'B173',
    'Black Ridge Road': 'B174', 'Jail Rock Road': 'B1151', 'Kens Lake Road': 'B175',
    'Kane Springs Road': 'B145', 'Kane Creek Road': 'B145'
  };
  // BLM route numbers on the Moab and La Sal road cards.
  var UTAH_ROADS = {
    b106: 'big indian road', b122: 'lockhart road', b129: 'yellow circle road', b131: 'looking glass road',
    b130: 'browns hole road', b132: 'hatch point road', b137: 'north flats road', b163: 'wray mesa road', b169: 'rustlers road',
    b179: 'wilson arch road', b301: 'island mesa road'
  };
  // Keep each named section on the corresponding BLM line.
  var UTAH_TRAILS = {
    'jewl tibbetts arch loop': ['moab', 'Hiking trail'],
    'slickrock alternate': ['moab', 'Bicycle and motorcycle trail'],
    'slickrock mountain bike trail': ['moab', 'Bicycle and motorcycle trail'],
    'rusty nail': ['moab', 'Motor trail, not confirmed'],
    'sovereign alt': ['greenriverut', 'Motor trail, not confirmed'],
    'portal viewpoint': ['moab', 'Motor trail, not confirmed'],
    'panorama viewpoint': ['moab', 'Motor trail, not confirmed'],
    'copper ridge dinosaur tracks': ['greenriverut', 'Hiking trail'],
    'dinosaur stomping ground trail': ['greenriverut', 'Hiking trail'],
    'dinosaur tracks': ['greenriverut', 'Hiking trail'], 'dinosaur bone': ['greenriverut', 'Hiking trail'],
    'dubinky wash': ['moab', 'UTV trail'], 'ruby fenceline': ['greenriverut', 'UTV trail'],
    'south wipeout hill': ['moab', 'Motorcycle trail'], 'red slot': ['greenriverut', 'Motorcycle trail'],
    'stone figure': ['greenriverut', 'Motorcycle trail', 'stone figures', 'UTV trail'],
    'brians trail': ['greenriverut', 'UTV trail', 'stone figure', 'Motorcycle trail'],
    'dellenbaugh tunnel foot trail': ['moab', 'Hiking trail'],
    'lower gemini bridges trail': ['moab', 'Hiking trail'],
    'anticline overlook': ['moab', 'Hiking trail'], 'jewel tibbets arch': ['moab', 'Hiking trail'],
    'above abyss': ['moab', 'Motorcycle trail'], 'updraft point': ['moab', 'Motorcycle trail'],
    'big drop': ['greenriverut', 'Motorcycle trail'], 'big drop bail road': ['greenriverut', 'Motorcycle trail'],
    'duma mine cutoff': ['greenriverut', 'Motorcycle trail'], 'enduro loop viewpoint': ['greenriverut', 'Motorcycle trail'],
    'petrified forest singletrack': ['greenriverut', 'Motorcycle trail'],
    'rim of the rim hillclimb': ['greenriverut', 'Motorcycle trail'],
    'oil well wash': ['greenriverut', 'ATV trail', 'oil well wash road'],
    'salt wash': ['greenriverut', 'ATV trail', 'upper salt wash'],
    'tri tip': ['greenriverut', 'Motorcycle trail', 'tritip atv trail'],
    'bartlett flat singletrack': ['moab', 'Motorcycle trail']
  };
  // These numbers cover more than one named road in the Moab records.
  var UTAH_BRANCHES = { b106: 'eight mile rock', b132: 'hatch point campground road' };
  // Forest Service trail numbers in the La Sal motor vehicle use map.
  var LASAL_TRAILS = {
    5966: 'brumley loop', 5967: 'brumley ridge', 5969: 'dory canyon', 5970: 'dory canyon connect',
    5977: 'pine ridge west', 5978: 'pine ridge east', 5979: 'lower two mile',
    5980: 'two mile connector', 5981: 'upper two mile', 5982: 'slaughter flats connector'
  };
  function roadNumber(text) {
    var road = /^(?:blm )?b *(\d+)(?: (?:ut|utah))?$/.exec(bare(text));
    return road ? 'b' + road[1] : '';
  }
  function otherName(text) {
    var q = bare(text).replace(/^the (?=.)/, '');
    if (/^kens lake (?:campground|camping)(?: (?:ut|utah))?$/.test(q)) return 'kens lake recreation site';
    var camp = /^sand flats (?:recreation area )?(?:campground|camp|cg) ([a-g])(?: (?:ut|utah))?$/.exec(q);
    if (camp) return 'sand flats recreation area cg ' + camp[1];
    var road = roadNumber(q);
    if (road) return UTAH_ROADS[road] || '';
    var number = /^(\d+)(?: (?:ut|utah))?$/.exec(q);
    if (number) return LASAL_TRAILS[number[1]] || '';
    q = q.replace(/^(north fork (?:ten ?|10 )mile wash(?: trail)?)(?: (?:ut|utah))$/, '$1');
    q = q.replace(/^(?:blm )?(dw|rf|swh|sw|ttip|rs|bfs) ?(1)(?: (?:ut|utah))?$/, '$1$2');
    q = q.replace(/^(?:blm )?d ?c ?([23])(?: (?:ut|utah))?$/, 'dc$1')
      .replace(/^(stone figures?|br[yi]ans? trail|oil well wash(?: road)?)(?: (?:ut|utah))$/, '$1');
    q = q.replace(/^(?:blm )?(k ?l ?[ew]|r ?w ?l) *1(?: (?:ut|utah))?$/, function (_, code) {
      return code.replace(/ /g, '') + '1';
    }).replace(/^(kids loop(?: east| west)?)(?: (?:ut|utah))$/, '$1');
    q = q.replace(/^(ten ?mile (?:wash(?: trail)?|canyon)) (?:ut|utah)$/, '$1');
    q = q.replace(/^(?:blm )?(dc ?1|dc ?3 ?a|d ?2763 ?b|swl ?1)(?: (?:ut|utah))?$/, function (_, code) {
      return code.replace(/ /g, '');
    });
    var named = q.replace(/ (?:ut|utah)$/, '');
    if (/^behind the reef(?: road| trail| atv trail| 4x4 trail(?: blm 851)?)?$/.test(named)) return 'behind the reef san rafael swell';
    if (Object.prototype.hasOwnProperty.call(UTAH_TRAILS, named) &&
        /^(Motorcycle trail|Hiking trail|Motor trail, not confirmed|Bicycle and motorcycle trail)$/.test(UTAH_TRAILS[named][1])) return named;
    if (Object.prototype.hasOwnProperty.call(OTHER, named) && UTAH_TRAILS[OTHER[named]] && UTAH_TRAILS[OTHER[named]][1] === 'Hiking trail') return OTHER[named];
    return Object.prototype.hasOwnProperty.call(OTHER, q) ? OTHER[q] : '';
  }
  function withOther(text, own) {
    var full = otherName(text);
    var road = roadNumber(text);
    if (full === 'behind the reef san rafael swell') {
      var reef = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'hanksville' && o.name === full && o.p[1] === '4x4 road or trail (jeep, UTV)';
      });
      if (reef.length) return reef.concat(own.filter(function (o) { return o.name !== full; }));
    }
    var restricted = /^(?:blm )?d ?(2761b|2763a|2384|2385|2387a?)(?: (?:ut|utah))?$/.exec(bare(text));
    if (restricted) {
      var id = 'd' + restricted[1];
      var canyon = id.indexOf('d238') === 0;
      var pins = matches(canyon ? 'hidden canyon' : id, ['UT']).filter(function (o) {
        return o.a.id === 'greenriverut' && (canyon ? o.name === 'hidden canyon' && o.p[1] === 'Road or street' :
          o.name === id && o.p[1] === 'BLM route');
      });
      if (pins.length) return pins.concat(own.filter(function (o) { return o.a.id !== 'greenriverut' && o.name === id; }));
    }
    if (/^(hidden canyon|hidden cnyn bottom|hidden canyon rim|pickle|bartlett wash|tusher tunnel|determination towers|thornburg|tusher mill cnyn link|buttes and towers monitor merrimac trail)$/.test(full)) {
      var roads = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'greenriverut' && o.name === full && o.p[1] === 'Road or street';
      });
      if (roads.length) return roads.concat(own.filter(function (o) { return o.a.id !== 'greenriverut'; }));
    }
    if (!full && road) {
      // A BLM number can have its own pin without a separate road-name alias.
      var sections = matches(road, ['UT']).filter(function (o) {
        return o.p[1] === 'BLM route' && o.name === road;
      });
      if (sections.length) return sections;
    }
    if (!full) return own;
    if (/^(tenmile wash trail|tenmile wash midpoint access road|dead cow|dead cow road|dead cow atv trail|salt wash oil well wash link atv trail)$/.test(full)) {
      var closed = matches(full, ['UT']).filter(function (o) {
        return /^(moab|greenriverut)$/.test(o.a.id) && o.name === full && o.p[1] === 'Road or street';
      });
      if (closed.length) return closed;
    }
    if (/^(fins and things daylight only section|porcupine 4x4 trail|metal masher alt exit)$/.test(full)) {
      var namedRoad = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'moab' && o.name === full && o.p[1] === 'Road or street';
      });
      if (namedRoad.length) return namedRoad;
    }
    if (full === 'kens lake recreation site' || /^sand flats recreation area cg [a-g]$/.test(full)) {
      var camp = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'moab' && o.name === full && o.p[1] === 'Campground, trailhead or site';
      });
      if (camp.length) return camp.concat(own.filter(function (o) { return o.p[1] !== 'Campground, trailhead or site' || o.a.id !== 'moab'; }));
    }
    if (/^(behind the rocks trail (?:white knuckle|hunter canyon) route|shafer basin rd|lavender davis canyon rd)$/.test(full)) {
      var approach = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'moab' && o.name === full && o.p[1] === 'Road or street';
      });
      if (approach.length) return approach;
    }
    if (full === 'd3246') {
      var overlook = matches(full, ['UT']).filter(function (o) {
        return o.a.id === 'moab' && o.name === full && o.p[1] === 'BLM route';
      });
      if (overlook.length) return overlook;
    }
    var numbered = road ? 'Road or street' : /^\d/.test(text) ? 'Motor trail' : '';
    var loop = /^kids(?: east| west)?$/.test(full) || full === 'red wash no name link';
    var greenRiver = /^(?:dead cow motorcycle trail|dead cow cutoff|n fork ten mile wash)$/.test(full);
    var section = UTAH_TRAILS[full];
    var theirs = matches(full, numbered || loop || greenRiver || section ? ['UT'] : null).filter(function (o) {
      if (section) return o.a.id === section[0] && o.name === full && o.p[1] === section[1];
      if (greenRiver) return o.a.id === 'greenriverut' && o.name === full && /^(Motorcycle|ATV) trail$/.test(o.p[1]);
      if (loop) return o.a.id === 'greenriverut' && (o.name === full || full === 'kids' && /^kids (east|west)$/.test(o.name));
      return o.s < 10 && (!numbered || o.p[1] === numbered);
    }).slice(0, 5);
    if (section && section[2]) {
      theirs = theirs.concat(matches(section[2], ['UT']).filter(function (o) {
        return o.a.id === section[0] && o.name === section[2] && o.p[1] === (section[3] || section[1]);
      }));
    }
    var branch = road && UTAH_BRANCHES[road];
    if (branch) {
      var extra = matches(branch, ['UT']).filter(function (o) {
        return o.a.id === 'moab' && o.p[1] === 'Road or street' && o.name === branch;
      });
      theirs = theirs.concat(extra);
    }
    if ((full === 'jewel tibbets arch' || full === 'dellenbaugh tunnel foot trail') && theirs.length) {
      own = own.filter(function (o) { return o.a.id !== 'moab' || o.p[1] !== 'Hiking trail'; });
    }
    if (section && section[1] === 'Motor trail, not confirmed' && theirs.length)
      own = own.filter(function (o) { return o.a.id !== section[0] || o.name !== full || o.p[1] !== 'Motor trail'; });
    if (section && section[1] === 'Motorcycle trail' && !section[2] && theirs.length) return theirs;
    if ((full === 'n fork ten mile wash' || full === 'oil well wash' || full === 'stone figure' || full === 'brians trail') && theirs.length === 2) return theirs;
    if (road && theirs.length) own = own.filter(function (o) {
      return o.p[1] === 'BLM route' && o.name === road;
    });
    // A nearby numbered fragment can lack the road card's access guidance.
    // Keep its separate result, but put the documented road first.
    var here = numbered || (greenRiver || section) && theirs.length ? [] : own.filter(function (o) { return o.s < 10 && o.same && o.near; });      // a summit of that name beside the visitor stays first
    return here.concat(theirs, own.filter(function (o) { return here.indexOf(o) < 0 && !theirs.some(function (t) { return t.p === o.p; }); })).slice(0, 40);
  }
  // How many letters are wrong, left out, too many or swapped. most: farther than that is all the same
  function slips(a, b, most) {
    if (Math.abs(a.length - b.length) > most) return most + 1;
    var before = [], last = [], i, j;
    for (j = 0; j <= b.length; j++) last[j] = j;
    for (i = 1; i <= a.length; i++) {
      var row = [i], least = i;
      for (j = 1; j <= b.length; j++) {
        row[j] = Math.min(last[j] + 1, row[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
        if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) row[j] = Math.min(row[j], before[j - 2] + 1);
        least = Math.min(least, row[j]);
      }
      if (least > most) return most + 1;
      before = last; last = row;
    }
    return last[b.length];
  }
  // "Yosemeti", "Sedonna", "Ocotilo Wells": the town or well-known place spelled nearly so. Only when no list has it
  function meant(text) {
    var q = bare(text).replace(/^the (?=.)/, ''), n = q.split(' ').length, most = q.length >= 8 ? 2 : 1, best = null;
    if (q.length < 5 || n > 5 || /\d/.test(q)) return '';
    [highlights, towns].forEach(function (all) {
      Object.keys(all || {}).forEach(function (id) {
        bareNames(all[id]).names.forEach(function (name, i) {
          if (name[0] !== q[0]) return;
          var start = name.split(' ').slice(0, n).join(' '), off = slips(q, start, best ? best.off : most), weight = destinationWeight.get(all[id][i]) || 0;
          if (off <= most && (!best || off < best.off || off === best.off && weight > best.weight)) best = { off: off, name: start, weight: weight };
        });
      });
    });
    return best ? best.name : '';
  }
  // Nothing has the whole text: a place in it, a name at a place, and another spelling only when every list was asked
  // (everything): a small creek's right name must not turn into a park
  function instead(text, everything) {
    var place = placeIn(text), found = place ? placesFor(place, false).filter(function (o) { return o.s < 10; }) : namedAt(text), told = '';
    if (!found.length && everything) {
      var nearly = meant(text);
      if (nearly) found = placesFor(nearly, false).filter(function (o) { return o.s < 20; });
      if (found.length) told = found[0].p[0];
    }
    return { found: found, told: told };
  }
  // "Hells Revenge" finds Hell's Revenge, "fins & things" Fins and Things, "steelbender" Steel Bender, "3d" 3-D, "mount manuel" Mt. Manuel
  // Also "Montana de Oro" Montaña de Oro, "5 Miles of Hell" Five Miles of Hell, "saint mary" St. Mary, "mnt whitney" and "mtwhitney" Mount Whitney
  // One name however it is written. The list is read by tools/check_permits.py too (same_name() there): plain JSON, one rule a line,
  // [what, with, only when this is in the text]. A change here holds for both; tools/test_same_name.py compares them.
  function bare(s) {
    var rules = bare.rules || (bare.rules = /* same names: */ [
      ["\\b(ste?)\\.(?=[a-z])", "$1 ", "st"],
      ["\\b(\\d+(?:st|nd|rd|th)|main|state|center) st\\b\\.?", "$1 street", "st"],
      ["\\bste\\b\\.?", "saint", "ste"],
      ["\\bsainte\\b", "saint", "sainte"],
      ["['\u2018\u2019\u02bb`.\\\\]", ""],
      ["\\s*&\\s*", " and ", "&"],
      ["[-\u2013\\/,()]+", " "],
      ["\\s+", " "],
      ["^ | $", ""],
      ["\\bmn?t\\b", "mount", "m"],
      ["^mt(?=[a-z]{4})", "mount ", "mt"],
      ["\\bst (?=[a-z])", "saint ", "st "],
      ["\\btrl\\b", "trail", "trl"]
    ] /* :same names */.map(function (r) { return [new RegExp(r[0], 'g'), r[1], r[2] || '']; }));
    s = s.toLowerCase();
    if (/[^\x00-\x7f]/.test(s)) s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    for (var i = 0; i < rules.length; i++) if (!rules[i][2] || s.indexOf(rules[i][2]) >= 0) s = s.replace(rules[i][0], rules[i][1]);
    return s.replace(/^(\d\d?) (?=[a-z])/, function (all, n) { return (' one two three four five six seven eight nine ten eleven twelve'.split(' ')[+n] || n) + ' '; });
  }
  function hasAll(text, words, code) {        // "Mount Shasta" finds "Mt. Shasta", and "big sky mt" still finds Montana
    var hay = bare(words) + ' ' + code.toLowerCase();
    return text.toLowerCase().split(/[,\s]+/).every(function (t) { return hay.indexOf(/^st\.?$/i.test(t) ? 'saint' : bare(t)) >= 0 || hay.indexOf(t) >= 0; });
  }
  var kinds = new Map();
  var BARE = new WeakMap();                       // a list of names -> its names in bare letters, worked out once
  function bareNames(rows) {
    if (BARE.has(rows)) return BARE.get(rows);
    if (typeof MEDICAL !== 'undefined') MEDICAL.search(rows);      // no spa or dentist among the hospitals: out of the list itself, or the numbers of the rows would not fit
    var index = { names: [], joined: [], kinds: [], the: [], types: [] };
    rows.forEach(function (p) {
      var name = bare(p[0]), the = /^the ./.test(name);      // "Narrows" is The Narrows, "The Rubicon" the Rubicon Trail
      if (the) name = name.slice(4);
      index.the.push(the);
      var kind = p[1];
      if (!kinds.has(kind)) kinds.set(kind, {
        id: kinds.size, ride: /^Riding place/.test(kind), plain: !/^(?:Riding place|Park$)/.test(kind), text: kind.toLowerCase(), rank: RANK[kind] === undefined ? 5 : RANK[kind],
        route: /^(?:4x4 road or trail|Bicycle trail|Bicycle and motorcycle trail|Motorcycle trail|ATV trail|UTV trail|Motor trail)/.test(kind) ? 1 : 0
      });
      index.names.push(name);
      index.joined.push(name.indexOf(' ') < 0 ? name : name.replace(/ /g, ''));
      index.kinds.push(kinds.get(kind));
      if (index.types.indexOf(kinds.get(kind)) < 0) index.types.push(kinds.get(kind));
    });
    index.rides = index.types.some(function (type) { return type.ride; });
    index.head = Uint16Array.from(index.names, function (name, i) { return index.kinds[i].plain && name.lastIndexOf('mount ', 0) ? name.charCodeAt(0) : 0; });      // 0: look at this row always
    index.text = '\n' + index.names.join('\n');      // one look says that a square has no such word
    index.run = '\n' + index.joined.join('\n');
    BARE.set(rows, index);
    return index;
  }
  // All squares' names at once would hold the page for a third of a second, on a phone for longer: a little at a time
  function bareAll(all) {
    var ids = Object.keys(all || {}), i = 0;
    return new Promise(function (done, fail) {
      (function some() {
        try {
          for (var since = performance.now(); i < ids.length && performance.now() - since < 12; i++) if (Array.isArray(all[ids[i]])) bareNames(all[ids[i]]);
        } catch (e) { fail(e); return; }
        if (i < ids.length) setTimeout(some, 0); else done();
      })();
    });
  }
  function byMatch(a, b) {
    return b.first - a.first || a.s - b.s || b.near - a.near || b.weight - a.weight || b.same - a.same || a.size - b.size ||
      b.town - a.town || b.route - a.route || a.d - b.d;
  }
  // What may follow the name people use for a riding place or a park: "Jawbone" is Jawbone Canyon OHV Area, "Mesa" is not Mesa Verde
  var OWN = /^(?:ohv|orv|atv|svra|state vehicular|off highway)\b/;
  var REST = /^(?:(?:(?:canyon|dunes?|sand|wells|trails?|system|state|national|vehicular|recreation|riding|open|off|highway|vehicle|ohv|orv|atv|svra|areas?|parks?)(?: |$))+|of the .* national park)$/;
  // A national park, monument or shore comes before a village of its name. A state or provincial park has no such fame, and the lists do not say how big
  // a town is: it stands right behind the town beside it or one that names its square, and before hamlets elsewhere.
  var NATIONAL = /^national (?:park(?: and preserve| and reserve| reserve)?(?: of canada)?|monument|volcanic monument|recreation area|lakeshore|seashore|preserve)$/, STATE = /^(?:state|provincial) park$/;
  // inside: only the squares it says yes to. whole: only rows whose name is this text, not those that merely have its words
  function matches(text, states, inside, whole) {
    var said = bare(text), the = /^the ./.test(said);
    var words = (the ? said.slice(4) : said).split(' ').filter(Boolean), out = [], q = words.join(' '), run = q.replace(/ /g, ''), c = map.getCenter(), k = Math.cos(c.lat * Math.PI / 180);
    var saint = /^st[a-z]{4}/.test(run) ? 'saint' + run.slice(2) : '';      // "stgeorge"
    if (!AREAS || !words.length) return out;
    // About 30 miles, measured in latitude degrees after longitude is scaled.
    var localLimit = 30 / 69;
    var first0 = ' ' + words[0], trail = q + ' trail', mount = 'mount ' + q, inside0 = ' the ' + q;
    var typed = words.map(function () { return []; }), short = / trail$/.test(q) ? q.slice(0, -6) : '';      // typed[word][kind]: does the kind's own text have the word?
    var order = words.map(function (word, i) { return i; }).sort(function (x, y) { return words[y].length - words[x].length; });      // a long word rules out most names
    function inKind(w, type) {
      var row = typed[w];
      if (row[type.id] === undefined) row[type.id] = type.text.indexOf(words[w]) >= 0;
      return row[type.id];
    }
    function mayHave(index) {
      if (whole && index.run.indexOf('\n' + run) < 0 && !(short && index.text.indexOf('\n' + short) >= 0) && !(saint && index.run.indexOf('\n' + saint) >= 0) &&
        !index.rides) return false;
      return words.every(function (word, w) { return index.text.indexOf(word) >= 0 || index.types.some(function (type) { return inKind(w, type); }); }) ||
        run.length > 1 && (index.run.indexOf('\n' + run) >= 0 || !!saint && index.run.indexOf('\n' + saint) >= 0);
    }
    var single = words.length === 1 && !the && !saint, q0 = q.charCodeAt(0);
    AREAS.forEach(function (a) {
      if (states && !(a.states || []).some(function (code) { return states.indexOf(code) >= 0; }) || inside && !inside(a)) return;
      var rows = Array.isArray(lists[a.id]) ? lists[a.id] : (landmarks || {})[a.id] || (towns || {})[a.id] || [];
      var featured = (highlights || {})[a.id];
      if (featured && featured.length) matchRows(featured);
      if (typeof hikeNames !== 'undefined' && hikeNames[a.id]) matchRows(hikeNames[a.id]);
      matchRows(rows);
      function matchRows(rows) {
        var index = bareNames(rows), names = index.names, joined = index.joined, types = index.kinds;
        if (!mayHave(index)) return;
        // One word, and the list is full of names that start with it: a name that only holds it cannot come before them
        var head = index.head, few = single && rows !== featured && out.length === 40 && out[39].s < 20;
        for (var i = 0; i < rows.length; i++) {
          if (few && head[i] && head[i] !== q0) continue;
          var name = names[i], ok = true;
          if (whole && name.lastIndexOf(q, 0) && name !== short && joined[i].lastIndexOf(run, 0) && !(saint && !joined[i].lastIndexOf(saint, 0)) && !types[i].ride) continue;
          for (var w = 0; w < words.length && ok; w++) ok = name.indexOf(words[order[w]]) >= 0 || inKind(order[w], types[i]);
          var close = !ok && run.length > 1 && (joined[i].lastIndexOf(run, 0) === 0 || saint && joined[i].lastIndexOf(saint, 0) === 0);       // written as one word, or as two
          if (!ok && !close) continue;
          if (ok && name !== q && !joined[i].lastIndexOf(run, 0) && words.length > 1 && name.lastIndexOf(q, 0)) { ok = false; close = true; }      // "coeur d alene" is Coeur d'Alene
          var score = close ? (name.length - (saint || run).length < 3 ? 0 : 1) : name === q ? 0 : name.indexOf(q) === 0 ? 1 : name.indexOf(words[0]) === 0 || name.indexOf(first0) >= 0 ? 2 : 3;
          var p = rows[i], rank = types[i].rank;
          if (the) {                           // "The Needles" is the summit before the town of Needles, "The Rim" also Under the Rim
            if (index.the[i] && !score) rank = 0;
            else if (name.indexOf(inside0) >= 0) score = 1;
            else if (score === 1 && !index.the[i]) score = 2;
          }
          // The list is full of better rows, and nothing below can lift this one: most rows of a short text end here
          if (score && out.length === 40 && types[i].plain && rows !== featured && score * 10 + rank > out[39].s && name !== short && name !== trail && name !== mount) continue;
          if (rows !== featured && featured && featured.some(function (r) {   // a trail has one row; two valleys may share a name
            // South Wipeout Hill is one BLM single track. Keep its classified result.
            if (a.id === 'moab' && p[0] === 'South Wipeout Hill' && p[1] === 'Motor trail')
              return r[0] === p[0] && r[1] === 'Motorcycle trail';
            if (r[0] === p[0] && /^Riding place/.test(r[1])) return Math.hypot((r[2] - (p.length > 4 ? (p[2] + p[4]) / 2 : p[2])) * k, r[3] - (p.length > 4 ? (p[3] + p[5]) / 2 : p[3])) < 0.12;      // the riding place, not one of its signs or ramps
            return r[0] === p[0] && r[1] === p[1] && (/trail|road/i.test(p[1]) && !/trailhead/i.test(p[1]) || Math.hypot((r[2] - (p.length > 4 ? (p[2] + p[4]) / 2 : p[2])) * k, r[3] - (p.length > 4 ? (p[3] + p[5]) / 2 : p[3])) < 0.01);
          })) continue;
          // Common trail names often omit the final word. Keep exact towns first for town lookups.
          if ((name === q + ' trail' || q === name + ' trail') && /trail/i.test(p[1])) score = 0;
          if (name === q && / pass$/.test(q) && p[1] === 'Gap') rank = 0;
          var weight = destinationWeight.get(p) || 0;
          // "Paiute Trail" is the Paiute ATV Trail System, before two streets of that name: a riding place that starts so and has every word
          var rest = name.indexOf(q + ' ') === 0 ? name.slice(q.length + 1) : '', long = false;      // "Sand Hollow", "Black Canyon"
          if (/^Riding place/.test(p[1]) && (rest && REST.test(rest) || words.length > 1 && name.indexOf(words[0] + ' ') === 0 && words.every(function (w) { return (' ' + name + ' ').indexOf(' ' + w + ' ') >= 0; }))) { score = 0; long = !!rest && !OWN.test(rest); }
          if (p[1] === 'Park' && / national park$/.test(rest) && REST.test(rest)) { score = 0; weight = 100; long = true; }
          if (p[1] === 'Park' && NATIONAL.test(rest) && q.lastIndexOf('mount ', 0)) { score = 0; weight = 100; }
          else if (p[1] === 'Park' && STATE.test(rest)) { score = 0; weight = Math.max(weight, 49); }
          var town = p[1] !== 'Town or place' ? 0 : bare(a.name.split(/,| and | \(/)[0]) === name ? 2 : (' ' + bare(a.name) + ' ').indexOf(' ' + name + ' ') >= 0 ? 1 : 0;
          if (town && name === q) weight = Math.max(weight, 50);
          var first = 0;      // 1 for every town of exactly that name put hamlets before the Rubicon Trail and Moab's Hidden Valley: a town wins by its rank already
          if (p[1] === 'Park') {
            if (/^national park/.test(rest) && NATIONAL.test(rest)) { score = rank = 0; weight = 100; first = q.lastIndexOf('mount ', 0) ? 2 : 0; }      // but "Zion" is the park, before the villages of that name
            // A park over several squares is one row, and opens as a whole
            var box = function (r) { return r.length === 6 ? r.slice(2) : [r[2], r[3], r[2], r[3]]; }, mine = box(p), parts = out.filter(function (o) {
              if (o.p[1] !== 'Park' || o.name !== name) return false;
              var b = box(o.p);
              return b[0] < mine[2] + 0.02 && mine[0] < b[2] + 0.02 && b[1] < mine[3] + 0.02 && mine[1] < b[3] + 0.02;
            });
            if (parts.length) {                // this piece may join two that did not touch
              var all = parts.reduce(function (q, o) { var b = box(o.p); return [Math.min(q[0], b[0]), Math.min(q[1], b[1]), Math.max(q[2], b[2]), Math.max(q[3], b[3])]; }, mine);
              if (all[2] > all[0]) parts[0].p = [p[0], p[1]].concat(all);
              parts[0].weight = Math.max(parts[0].weight, weight);
              parts[0].s = Math.min(parts[0].s, score * 10 + (weight === 100 ? 0 : rank));
              parts.slice(1).forEach(function (o) { out.splice(out.indexOf(o), 1); });
              continue;
            }
          }
          var kind = trailKind(a.id, p[0], p[1]);
          if (kind !== p[1]) {
            p = p.slice();
            p[1] = kind;
            rank = RANK[kind];
          }
          var distance = Math.hypot((p[2] - c.lng) * k, p[3] - c.lat), near = distance < 0.25;
          if (near && !score && name === q && rank <= 2) rank = 0;      // the Pikes Peak beside the visitor, before the famous one
          // A named trail can end in a route number. Only promote genuine
          // destinations, never a street that merely starts with the same words.
          var numbered = rest && /^\d[A-Z0-9]*$/i.test(rest) && /trail/i.test(p[1]);
          var destination = weight > 0 || types[i].ride || types[i].route ||
            /^(?:Arch|Campground, trailhead or site|Hiking trail|Summit|Park|Route of several trails|Hike: read its rules first)$/.test(p[1]);
          // A hiking destination can be farther than 30 miles across the same map area.
          // Keep the normal limit for towns, roads, and places outside the current area.
          var localHike = p[1] === 'Hiking trail' && name === q && distance <= 50 / 69 &&
            a.box && a.box[0] <= c.lng && c.lng <= a.box[2] && a.box[1] <= c.lat && c.lat <= a.box[3];
          if (!first && (distance <= localLimit || localHike) && destination && (name === q || name === trail || numbered)) first = 1;
          var value = score * 10 + (weight === 100 || p[1] === 'Park' && !score && STATE.test(rest) ? 0 : rank);
          if (p[1] === 'Summit' && name === mount) value = 5;      // "Katahdin", but "Washington" is a town first
          if (out.length === 40 && first <= out[39].first && value > out[39].s) continue;
          keepBest(out, {
            p: p, a: a, name: name, s: value, first: first,
            route: kind === 'Bicycle trail' ? 1 : types[i].route,
            town: town,
            d: distance, near: near ? 1 : 0, weight: weight, size: name.length, same: (name === q || joined[i] === run) && index.the[i] === the ? 1 : 0, long: long
          }, 40, byMatch);
        }
      }
    });
    // Hollister Hills lies by the town of Hollister, and "Hollister" is the town. Sand Hollow, Idaho, is far from Sand Hollow State Park.
    var named = out.filter(function (o) { return o.p[1] === 'Town or place' && o.same; });
    if (named.length) out.forEach(function (o) {
      if (!short && o.route && !o.same && !o.first && o.weight < 50) o.s = Math.max(o.s, 1);      // the town of Baxter, before the Baxter Trail far away
      if (STATE.test(o.name.slice(q.length + 1)) && !o.name.lastIndexOf(q + ' ', 0)) named.forEach(function (t) { if (Math.hypot(((o.p.length > 4 ? (o.p[2] + o.p[4]) / 2 : o.p[2]) - t.p[2]) * k, (o.p.length > 4 ? (o.p[3] + o.p[5]) / 2 : o.p[3]) - t.p[3]) <= 0.45) t.weight = Math.max(t.weight, 50); });
      if (o.first && !o.near && named.some(function (t) { return t.near && Math.abs(t.d - o.d) > 0.45; })) o.first = 0;      // in Zion, Ontario, the village
      if (!o.long) return;
      var x = o.p.length > 4 ? (o.p[2] + o.p[4]) / 2 : o.p[2], y = o.p.length > 4 ? (o.p[3] + o.p[5]) / 2 : o.p[3];
      named.forEach(function (t) {
        if (Math.hypot((x - t.p[2]) * k, y - t.p[3]) > 0.45) return;
        o.s = Math.max(o.s, 1);
        t.weight = Math.max(t.weight, 50);      // and it is the Hollister people know, before others of that name
      });
    });
    // Many creeks share a name: the one nearest the middle of the map comes first
    out.sort(byMatch);
    // A spaced route number can also match dozens of unrelated roads by digits alone.
    // Keep every section of the exact BLM number, including a dropped leading zero.
    var route = /^(?:blm )?d ?(\d{3,4})$/.exec(q);
    if (route) {
      var id = 'd' + route[1].padStart(4, '0');
      var exact = out.filter(function (o) { return o.p[1] === 'BLM route' && (o.name === run || o.name === id); });
      if (exact.length) return exact;
    }
    return uniqueHikes(out);
  }

  function trailKind(area, name, kind) {
    // The Utah inventory lists these as intermediate and advanced by bicycle.
    // The general path index calls every nonmotorized line a hiking trail.
    if (kind === 'Hiking trail' && (area === 'moab' && name === 'Falcon Flow Trail' ||
        area === 'greenriverut' && name === 'Ekg')) return 'Bicycle trail';
    return kind;
  }

  // The same hiking trail can have a search point in both squares at a border.
  // Keep the first ranked copy, with its original area and point for the trail card.
  function uniqueHikes(rows) {
    var seen = new Map();
    var route839 = false;
    return rows.filter(function (o) {
      var p = o.p;
      // These two names identify the same BLM route at the same point.
      if (o.a.id === 'sanrafael' && p[1] === 'Motor trail' &&
          (p[0] === 'Five Miles of Hell (BLM 839)' || p[0] === 'Five Miles Of Hell: Route 839')) {
        if (route839) return false;
        route839 = true;
      }
      if (p[1] !== 'Hiking trail') return true;
      var earlier = seen.get(p[0]) || [];
      if (earlier.some(function (q) {
        if (q.a.id === o.a.id || String(q.a.states) !== String(o.a.states)) return false;
        var x = q.a.box, y = o.a.box;
        if (!x || !y || x[0] > y[2] || y[0] > x[2] || x[1] > y[3] || y[1] > x[3]) return false;
        return Math.hypot(q.p[2] - p[2], q.p[3] - p[3]) < 0.003;
      })) return false;
      earlier.push(o);
      seen.set(p[0], earlier);
      return true;
    });
  }

  // The index describes the type of route. It cannot grant access to a vehicle.
  // Use the same wording on the search row, the nearby list and the first pin.
  function searchLabel(area, name, kind) {
    if (kind === 'Hiking trail' && area === 'greenriverut') {
      if (name === 'Dinosaur Tracks') return 'Mill Canyon · Accessible boardwalk, no water';
      if (name === 'Dinosaur Bone') return 'Mill Canyon · Uneven rock, no water or toilets';
      if (name === 'Copper Ridge Dinosaur Tracks') return 'Hike · 0.3 mi round trip, no shade or water';
      if (name === 'Dinosaur Stomping Ground Trail') return 'Hike · 3 mi round trip, 433 ft climb';
      if (name === 'Navajo Arch' || name === 'Partition Arch') return 'Both spurs add 0.8 mi to Double O Arch hike';
      if (name === 'Pine Tree Arch' || name === 'Tunnel Arch Trail') return 'Both spurs add 0.5 mi to Landscape Arch hike';
      if (name === 'Fiery Furnace Viewpoint') return 'Viewpoint · Reserve ahead to enter the maze';
      if (name === 'Primitive Loop') return 'Primitive Trail · Avoid wet or icy rock';
      if (name === 'Double O Arch') return 'Hike · 4.1 mi round trip, narrow ledges';
      if (name === 'Dark Angel Trail') return 'Hike · 4.9 mi round trip via main trail';
      if (name === 'Balanced Rock') return 'Hike · 0.3 mi round trip, no climbing';
      if (name === 'Broken Arch') return 'Hike · 1.2 mi round trip from Sand Dune Arch';
      if (name === 'Sand Dune Arch') return 'Hike · 0.4 mi round trip, deep sand';
      if (name === 'Skyline Arch') return 'Hike · 0.4 mi round trip, rocky steps';
      if (name === 'Tower Arch') return 'Hike · 2.6 mi round trip, steep sand';
      if (name === 'Windows Sand Loop') return 'Hike · 1 mi on main loop, no water at trailhead';
      if (name === 'Delicate Arch') return 'Hike · 3 mi round trip, 480 ft climb';
      if (name === 'Upper Delicate Arch Viewpoint') return 'Viewpoint · 0.5 mi with stairs';
      if (name === 'Lower Delicate Arch Viewpoint') return 'Viewpoint · 100 yd, level ground';
      if (name === 'Fiery Furnace') return 'Hike · Ranger or permit, book ahead';
      if (name === 'Devils Garden') return 'Hike · Steep drops beyond Landscape Arch';
      if (name === 'Landscape Arch') return 'Hike · 1.8 mi round trip';
      if (name === 'Double Arch') return 'Hike · 0.6 mi round trip';
    }
    if (kind === 'Hiking trail' && area === 'moab') {
      if (name === 'Horseshoe Canyon') return 'Great Gallery · 7 mi round trip from west rim';
      if (name === 'Lathrop Canyon') return 'Hike · 5 mi to rim or 11.8 mi to road, round trip';
      if (name === 'Gooseneck Overlook Trail') return 'Hike · 0.6 mi round trip, permit to drive in';
      if (name === 'Grand View Rim' || name === 'Grand View Viewpoint') return 'Rim hike · 1.8 mi round trip to second overlook';
      if (name === 'Wilhite' || name === 'Wilhite Trail') return 'Hike · 11.4 mi round trip, 6–8 hr';
      if (name === 'Lost Canyon') return 'Big Spring loop · 8.7 mi, 4–6 hr';
      if (name === 'Peekaboo') return 'Hike · 10.8 mi round trip, two ladders';
      if (name === 'Cave Spring') return 'Hike · 0.6 mi loop, two ladders';
      if (name === 'Elephant Canyon') return 'Druid Arch via Elephant Canyon · 10.8 mi round trip';
      if (name === 'Alcove Spring') return 'Hike · 11.2 mi round trip, 6–7 hr';
      if (name === 'Aztec Butte') return 'Hike · 1.4 mi round trip, stay off ruins';
      if (name === 'Confluence Overlook') return 'Hike · 11 mi round trip, 5–6 hr';
      if (name === 'Courthouse Wash Panel') return 'Hike · 0.8 mi round trip, service animals only';
      if (name === 'Fort Bottom') return 'Hike · 3.4 mi round trip, permit to drive in';
      if (name === 'Gooseberry Canyon') return 'Hike · 4.6 mi round trip, 1,400 ft descent';
      if (name === 'Syncline Loop') return 'Hike · 8.1 mi loop, 5–7 hr';
      if (name === 'White Rim Overlook') return 'Hike · 1.8 mi round trip, limited parking';
      if (name === 'Corona Arch') return 'Hike · BLM estimates 3 mi round trip';
      if (/^(Grandstaff Canyon|Morning Glory Bridge Trail|Morning Glory Natural Bridge)$/.test(name))
        return 'Foot only · BLM estimates 4 mi round trip';
      if (name === 'Mesa Arch') return 'Hike · 0.6 mi loop';
      if (name === 'Whale Rock') return 'Hike · 0.8 mi round trip';
      if (name === 'Park Avenue') return 'Hike · 1 mi each way';
      if (name === 'Chesler Park') return 'Hike · 5.8 mi round trip to viewpoint';
      if (name === 'Joint Trail') return 'Chesler Park loop · 10.7 mi, 5–7 hr';
    }
    if (kind === 'Motor trail' && area === 'moab') {
      if (name === 'Falls Missile') return 'Motorcycles and ATVs · Check state land access';
      if (name === 'Black Ridge To Kane Creek') return 'Motorcycles and ATVs · Check junction signs';
    }
    if (kind === 'Motor trail' && area === 'greenriverut' && name === 'Thompson Single Track')
      return 'Motorcycles · ATVs on two short sections only';
    if (kind === 'Motor trail' && area === 'sanrafael' &&
        /^(Five Miles of Hell \(BLM 839\)|Five Miles Of Hell: Route 839|Blue\/Orange Trail|Miners Run|Uranus|Waterfall Trail|Flow)$/.test(name))
      return 'Motorcycles only · No ATVs or UTVs';
    if (area === 'greenriverut' && kind === 'ATV trail' && /^Kid's (East|West)$/.test(name))
      return 'ATV and UTV · Under 60 in';
    if (area === 'greenriverut' && kind === 'Motor trail' && name === 'Red Wash-No Name Link')
      return 'Motorcycles and ATVs · Under 60 in';
    if (area === 'greenriverut' && kind === 'ATV trail' && /^(Upper )?Salt Wash$/.test(name))
      return 'ATV trail · Under 60 in';
    if (kind === 'UTV trail' && (area === 'greenriverut' && name === 'Ruby Fenceline' ||
        area === 'moab' && name === 'Dubinky Wash')) return 'UTV trail · Under 60 in';
    if (area === 'greenriverut' && kind === 'UTV trail' && /^SD(?:1270|1289|1303|1304|1305|1318|1327|1338|1339)$/.test(name))
      return 'UTV trail · Up to 64 in';
    if (area === 'greenriverut' && kind === 'ATV trail' && name === 'SD1342')
      return 'ATV trail · Up to 50 in';
    if (area === 'moab' && kind === 'Motor trail, not confirmed' && name === 'Rusty Nail')
      return 'Difficult 4WD · Check signs and vehicle rules';
    if (area === 'greenriverut' && kind === 'Motor trail, not confirmed' && name === 'Sovereign Alt')
      return 'Trail · Vehicle types unknown, check signs';
    if (area === 'moab' && kind === 'Bicycle and motorcycle trail' && /^Slickrock/.test(name))
      return 'Bike, motorcycle or foot · No four-wheelers';
    if (area === 'moab' && kind === 'Motor trail, not confirmed' && /^(Portal|Panorama) Viewpoint$/.test(name))
      return 'Slickrock spur · Check signs before riding';
    if (kind === 'Campground, trailhead or site' && area === 'moab') {
      if (name === 'Canyonlands Overlook') return 'Overlook · Final road requires 4WD';
      if (name === 'Needles Overlook') return 'Overlook · Paved access';
      if (name === 'Kens Lake Recreation Site') return 'Campground · Reserve Loop A, Loop B first come';
      if (name === 'Hatch Point Campground' || name === 'Windwhistle Campground') return 'Campground · No trailers or motorhomes';
      if (name === 'Moonflower Canyon Camping Area') return 'Day use · Check before camping';
      if (name === 'Juniper Campground' || /^Sand Flats Recreation Area CG [A-G]$/.test(name)) return 'Campground · Bring water';
      if (name === 'Coyote Canyon Rock Crawling Area') return 'Permit only · No ATVs or UTVs · Closed Dec 1–Feb 15';
      if (name === 'Elephant Hill Trailhead') return 'Trailhead · Permit to drive past, no OHVs';
      if (/^White Rim (?:\(Horse Thief\) )?Trailhead$/.test(name)) return 'Trailhead · White Rim Road requires permit, no OHVs';
    }
    if (kind === 'Campground, trailhead or site' && /\btrailhead$/i.test(name)) return 'Trailhead';
    if (kind !== '4x4 road or trail (jeep, UTV)') return kind;
    if (area === 'moab') {
      if (/^(White Rim Road|Elephant Hill|Horse Canyon|Lavender Canyon Road|Salt Creek \/ Horse Canyon Road)$/.test(name)) return '4x4 · Permit required, no OHVs';
      if (name === 'Colorado River Overlook Road') return '4x4 · No OHVs, check washout closure';
      if (name === 'Coyote Canyon') return '4x4 · Permit only, no ATVs or UTVs · Closed Dec 1–Feb 15';
      if (/^(Shafer Trail|Shafer Canyon Road|Potash Road|Lockhart Basin)$/.test(name)) return '4x4 · No OHVs in Canyonlands';
      if (/^(Hey Joe|Hey Joe Canyon|Day Canyon Point)$/.test(name)) return '4x4 · BLM closures, check before riding';
    }
    if (area === 'hanksville' && name === 'Behind the Reef (San Rafael Swell)')
      return '4x4 · Ask BLM if over 52 in';
    if (area === 'greenriverut' && name === 'Hidden Canyon') return '4x4 · Some sections closed';
    return '4x4 road or trail';
  }

  function mark(lngLat, name, kind, box, area) {
    if (pin) pin.remove();
    if (spot) spot.remove();
    window.BCM.tapped = { lngLat: lngLat, box: box };
    var el = document.createElement('div');
    el.className = 'pop';
    var h = document.createElement('h3');
    h.textContent = name;
    el.appendChild(h);
    if (kind) row(el, 'What', searchLabel(area, name, kind));
    // A pasted coordinate has no kind: only ground closed to everyone is said there
    var told = function () { if (kind) window.BCM.permits.show(el, lngLat, { name: name, kind: kind, box: box, area: area }, 'search'); else window.BCM.permits.show(el, lngLat); };
    if (window.BCM.permits) told();
    else {
      var wait = document.readyState === 'loading', rules = noRules(el, wait);
      if (wait) document.addEventListener('DOMContentLoaded', function () { rules.remove(); if (window.BCM.permits) told(); else noRules(el); }, { once: true });
    }
    row(el, 'GPS', lngLat.lat.toFixed(6) + ', ' + lngLat.lng.toFixed(6));
    // The pin stands on the trail that was looked for, so a tap there meets the pin: this is the way to the full popup
    var more = document.createElement('button');
    more.type = 'button';
    more.className = 'copy find-more';
    var label = /\btrail\b|^Hike:|^Riding place/i.test(kind) ? 'Trail details' : 'Place details';
    more.textContent = label;
    more.addEventListener('click', function () {
      if (window.BCM.measuring || window.BCM.busy) return;      // the taps belong to the measuring line, or to sun and shade
      var since = Date.now(), serial = spotSerial, moved = false;
      var trailUse = /^Motorcycle trail\b/.test(kind) ? 'Motorcycle single track' : /^ATV trail\b/.test(kind) ? 'ATV trail' : /^UTV trail\b/.test(kind) ? 'UTV trail' : '';
      more.disabled = true;
      (function open() {                       // the map may still be on its way there, and the trail or badge not drawn yet
        if (serial !== spotSerial || pin !== marker || !marker.getPopup().isOpen() || window.BCM.measuring || window.BCM.busy) { more.disabled = false; more.textContent = label; return; }
        // Let a search flight finish before returning to a pin outside the view.
        // Interrupting it here can leave the map at the flight's lowest zoom.
        if (!map.isMoving() && !map.getBounds().contains(lngLat) && Date.now() - since < 8000) {
          map.easeTo({ center: lngLat });
        }
        // A viewpoint can share its name with a trail. Keep the site pin
        // on its own coordinates instead of snapping it to that trail.
        var siteResult = /^Campground, trailhead or site\b/.test(kind);
        var roadResult = /^BLM route\b/.test(kind) ? 'id' : /^Road or street\b/.test(kind) ? 'name' : null;
        if (/^Motor trail\b/.test(kind) && /^\d+$/.test(name)) roadResult = 'mvum';
        // A road search may cover a long stretch with several access rules.
        // For a boxed result, locate the road in the selected area's data
        // first. A nearby trail or a different area's line can share its name.
        var at = map.isMoving() || siteResult || (roadResult && box && !moved) ? null :
          onLine(lngLat, name, trailUse, null, null, roadResult);
        var waits = map.isMoving() || !at && (Date.now() - since < 1000 || !map.loaded() || layersComing());
        // A slow trail file can outlast the usual wait for the map. Keep the pin
        // until the line can be picked, so the route's restrictions aren't lost.
        var pendingWay = !at && label === 'Trail details' && waitsForWay(lngLat);
        // A road can draw before the land beneath it. Wait for the land record
        // at the selected point before deciding whether to qualify the access.
        var pendingLand = roadResult && at && landPending(at);
        if ((waits || pendingWay || pendingLand) && Date.now() - since < (pendingWay || pendingLand ? 30000 : 8000)) {
          more.textContent = 'Loading\u2026';
          setTimeout(open, 250);
          return;
        }

        // A site search box can enclose several same-name badges. Its
        // midpoint may be on a trail instead of any of those sites.
        if (siteResult && box && !moved && parts.sites && parts.sites[area]) {
          var site = closestSiteInBox(parts.sites[area], name, box, lngLat);
          if (site && lngLat.distanceTo(site) > 5) {
            moved = true;
            lngLat = site;
            marker.setLngLat(site);
            map.jumpTo({ center: site, zoom: Math.max(14, map.getZoom()) });
            more.textContent = 'Loading…';
            setTimeout(open, 250);
            return;
          }
        }
        var motorResult = /^Motor trail\b/.test(kind);
        if (!at && !pendingWay && (roadResult || motorResult || trailUse || /^Hiking trail\b/.test(kind))) {
          // The middle of a winding trail's search box may be on a different road.
          // The short search index only has a point. Keep that fallback within a kilometre.
          var source = roadResult === 'mvum' ? parts.mvum_trails : roadResult ? parts.roads_added : parts.trails;
          var lines = source && source[area];
          if (motorResult && !roadResult && lines && !moved) {
            // A generic motor result can be a classified trail or a state line
            // with no class. Use its own record, even beside a same-name road.
            lines = lines.filter(function (f) { return f.properties.motor; });
          }
          // When a named road includes both agency records and an
          // unclassified street, prefer the recorded section with guidance.
          var knownRoads = roadResult && box && lines && lines.filter(function (f) {
            return f.properties.src === 'B' && f.properties.open && f.properties.about &&
              f.properties[roadResult] && bare(String(f.properties[roadResult])) === bare(name);
          });
          var target = !moved && knownRoads && knownRoads.length &&
            onLine(lngLat, name, trailUse, knownRoads, box, roadResult);
          if (!target && !moved && lines) target = onLine(lngLat, name, trailUse, lines, box, roadResult);
          if (target) {
            moved = true;
            lngLat = target;
            marker.setLngLat(target);
            map.jumpTo({ center: target, zoom: roadResult ? Math.max(14, map.getZoom()) : map.getZoom() });
            more.textContent = 'Loading\u2026';
            setTimeout(open, 250);
            return;
          }
        }
        if (trailUse && !at && !pendingWay) {
          // A name alone may have no recorded vehicle class. Keep the source's
          // own trail card and warnings, without borrowing a same-name road.
          at = onLine(lngLat, name, 'unclassified');
          if (!at) {
            more.disabled = false;
            more.textContent = 'Trail not in view · Retry';
            return;
          }
          trailUse = 'unclassified';
        }
        if (pendingWay) {
          more.disabled = false;
          more.textContent = 'Retry trail details';
          return;
        }
        more.disabled = false; more.textContent = label;
        marker.getPopup().remove();
        var point = at || lngLat;
        coords(point, null, function () {
          var card = whatIs({ lngLat: point, point: map.project(point), preferredLine: at && name, preferredUse: trailUse,
            preferredSite: siteResult && name, siteArea: area, roadResult: roadResult,
            preferredRoad: /^4x4 road or trail\b/.test(kind) });
          var title = card && card.querySelector('h3');
          // A nearby badge can be under the pin. Keep the result as the title and the badge as a detail.
          if (kind && (!title || bare(title.textContent) !== bare(name))) {
            if (!card) { card = document.createElement('div'); card.className = 'pop'; }
            if (title) {
              var detail = document.createElement('h4');
              detail.textContent = 'At this pin: ' + title.textContent;
              title.replaceWith(detail);
            }
            var heading = document.createElement('h3');
            heading.textContent = name;
            card.prepend(heading);
          }
          if (kind) card._search = { name: name, kind: kind, box: box, area: area };
          return card;
        });
      })();
    });
    el.insertBefore(more, h.nextSibling);         // above a long card of rules, where it is seen
    var marker = new maplibregl.Marker({ color: '#e96929' }).setLngLat(lngLat)
      .setPopup(popupAt(lngLat, el, { maxWidth: '260px', offset: 30, className: 'find-pin', anchor: 'top', focusAfterOpen: false }).setDOMContent(el)).addTo(map);
    marker.togglePopup();
    var shut = marker.getPopup().getElement().querySelector('.maplibregl-popup-close-button');
    if (shut) shut.focus({ preventScroll: true });      // not a link further down
    pin = marker;
  }
  function closestSiteInBox(sites, name, box, center) {
    var wanted = bare(name), best = null, distance = Infinity;
    sites.forEach(function (f) {
      if (f.geometry.type !== 'Point' || !f.properties.name || bare(f.properties.name) !== wanted) return;
      var point = f.geometry.coordinates;
      // Search coordinates are rounded to five decimal places.
      if (box && (point[0] < box[0] - 0.00001 || point[0] > box[2] + 0.00001 ||
          point[1] < box[1] - 0.00001 || point[1] > box[3] + 0.00001)) return;
      var at = new maplibregl.LngLat(point[0], point[1]);
      var d = center.distanceTo(at);
      if (!box && d > 1000) return;
      if (d < distance) { best = at; distance = d; }
    });
    return best;
  }
  function landPending(at) { return waits(at).land === 'coming'; }
  function waitsForWay(at) {
    var pending = waits(at);
    return pending.details === 'coming' || pending.ways === 'coming';
  }
  function layersComing() { return Object.keys(got).some(function (k) { return got[k] === 'asked'; }); }
  function roadId(props) {
    if (props.id) return props.id;
    if (props.src === 'B' && props.kind === 'closed') {
      var closed = /^The 2023 BLM plan closes (D2761B|D2763A) to motor vehicles/.exec(props.about || '');
      return closed ? closed[1] : '';
    }
    // Some BLM roads carry the number only in the opening words of the access note.
    var match = props.src === 'B' && props.open && /^BLM lists (?:road |this section, )?([BD]\d{3,4})\b/.exec(props.about || '');
    return match ? match[1] : '';
  }
  function numberedTrail(props, name) {
    return props.src === 'B' && props.motor && /^SD\d{4}$/.test(name) &&
      (props.about || '').indexOf('BLM route ' + name + ' ') === 0;
  }
  function fitsTrailUse(props, use) {
    if (use === 'unclassified') return !props.use;
    return props.use === use || use === 'ATV trail' && props.use === 'UTV trail';
  }
  // Prefer a rendered line. A second pass can use the search area's loaded trails.
  function onLine(at, name, trailUse, features, box, roadResult) {
    var ids = TAP.filter(function (id) { return map.getLayer(id) && map.getLayer(id).type === 'line'; }), from = map.project(at), best = null, w = map.getContainer().clientWidth, h = map.getContainer().clientHeight;
    if (!features && !ids.length) return null;
    (features || ask([[0, 0], [w, h]], ids)).forEach(function (f) {
      if (!roadResult && !numberedTrail(f.properties, name) && ![f.properties.name, f.properties.also, f.properties.part].some(function (n) { return n && bare(n) === bare(name); })) return;      // Gemini Bridges is BLM's "Area 1788" there
      if (roadResult && !features && f.layer.source !== (roadResult === 'mvum' ? 'mvum_trails' : 'roads_added')) return;
      var field = roadResult === 'mvum' ? 'id' : roadResult;
      if (field && (f.properties.off || bare(String(roadResult === 'id' ? roadId(f.properties) : f.properties[field] || '')) !== bare(name))) return;
      if (roadResult === 'id' && f.properties.src !== 'B') return;
      if (trailUse && (!features && f.layer.source !== 'trails' || !fitsTrailUse(f.properties, trailUse))) return;
      var g = f.geometry, lines = g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : [];
      lines.forEach(function (line) {
        for (var i = 1; i < line.length; i++) {
          var a = map.project(line[i - 1]), b = map.project(line[i]), dx = b.x - a.x, dy = b.y - a.y, n = dx * dx + dy * dy;
          var t = n ? Math.max(0, Math.min(1, ((from.x - a.x) * dx + (from.y - a.y) * dy) / n)) : 0, x = a.x + t * dx, y = a.y + t * dy, d = Math.hypot(x - from.x, y - from.y);
          // A junction may be a different road. Use an interior point on
          // an agency segment when the search result covers a whole road.
          if (features && box && roadResult && f.properties.open) {
            x = (a.x + b.x) / 2;
            y = (a.y + b.y) / 2;
            d = Math.hypot(x - from.x, y - from.y);
          }
          if (best && d >= best.d) continue;
          if (features) {
            var point = map.unproject([x, y]);
            if (box && (point.lng < box[0] || point.lat < box[1] || point.lng > box[2] || point.lat > box[3])) continue;
            if (!box && at.distanceTo(point) > 1000) continue;
          } else if (x < 0 || y < 0 || x > w || y > h || d >= 150) continue;
          best = { d: d, x: x, y: y };
        }
      });
    });
    return best ? map.unproject([best.x, best.y]) : null;
  }
  // How close to look at a place that has only a point: an island or a riding area is not one patch of ground. area: its square's id
  function closeUp(p, area) {
    var kind = p[1], square = (AREAS || []).filter(function (a) { return a.id === area; })[0];
    if (/^(National forest|State forest)$/.test(kind)) return 9.5;
    if (kind === 'Range') return 10;
    if (kind === 'Wildlife refuge') return 11.5;
    if (/^Riding place/.test(kind)) return 11.5;
    if (/^(Island|Park|Wilderness)$/.test(kind)) return square && square.name.split(/[:,]| \(/)[0].toLowerCase() === p[0].toLowerCase() ? 10 : kind === 'Island' ? 13 : 12;
    return 0;
  }
  var placeLookup = null;
  function cancelPlaceLookup() {
    if (!placeLookup) return;
    placeLookup.abort();
    placeLookup = null;
  }
  function go(p, area) {
    cancelPlaceLookup();
    var grouped = p.length === 6 && (p[2] !== p[4] || p[3] !== p[5]);
    // The quick state index has a single rounded point for a trailhead or campground.
    var site = p[1] === 'Campground, trailhead or site' && (grouped || p.length === 4 &&
      (/trailhead|campground/i.test(p[0]) || area === 'moab' && /^(Canyonlands Overlook|Needles Overlook|Coyote Canyon Rock Crawling Area|Kens Lake Recreation Site|Moonflower Canyon Camping Area|Sand Flats Recreation Area CG [A-G])$/.test(p[0])));
    var road = p[1] === 'BLM route' && grouped;
    var trail = p[1] === 'Motor trail' && grouped && /^\d+$/.test(p[0]);
    if (!site && !road && !trail) return goResult(p, area);
    var source = site ? 'sites' : road ? 'roads_added' : 'mvum_trails';
    var features = parts[source] && parts[source][area];
    if (features) return goFeature(p, area, features, source);
    // A remote search can reach the planner before this area's layers load.
    var a = AREAS && AREAS.find(function (item) { return item.id === area; });
    if (!a || a.files.indexOf(source) < 0) return goResult(p, area);
    var lookup = placeLookup = new AbortController();
    findNote.textContent = site ? 'Finding the site…' : trail ? 'Finding the trail…' : 'Finding the road…';
    readLayer(a, source, lookup.signal).then(function (d) {
      if (placeLookup !== lookup) return;
      placeLookup = null;
      goFeature(p, area, d.features, source);
    }, function () {
      if (placeLookup !== lookup) return;
      placeLookup = null;
      findNote.textContent = 'Could not locate this place. Check your signal and try again.';
    });
  }
  function goFeature(p, area, features, source) {
    var box = p.length === 6 ? p.slice(2, 6) : null;
    var center = new maplibregl.LngLat(box ? (p[2] + p[4]) / 2 : p[2], box ? (p[3] + p[5]) / 2 : p[3]);
    var point = source === 'sites' ? closestSiteInBox(features, p[0], box, center) :
      onLine(center, p[0], null, features, box, source === 'mvum_trails' ? 'mvum' : 'id');
    if (!point) {
      findNote.textContent = 'No matching place in this area. Try a different result.';
      return;
    }
    goResult([p[0], p[1], point.lng, point.lat], area);
  }
  function goResult(p, area) {
    // The early search list uses the short names. The mapped BLM lines include "Loop".
    if (area === 'greenriverut' && p[1] === 'ATV trail' && /^Kid's (East|West)$/.test(p[0])) {
      p = p.slice();
      p[0] = p[0].replace("Kid's ", "Kid's Loop ");
    }
    var pick = window.BCM.pick;
    if (pick) { window.BCM.pick = null; showFind(false); pick(p.length === 4 ? { lng: p[2], lat: p[3] } : { lng: (p[2] + p[4]) / 2, lat: (p[3] + p[5]) / 2 }, p[0]); return; }      // js/plan.js
    showFind(false);
    var far = toRegion(p.length === 4 ? { lng: p[2], lat: p[3] } : { lng: (p[2] + p[4]) / 2, lat: (p[3] + p[5]) / 2 });
    if (p.length === 4) {
      map[far ? 'jumpTo' : 'flyTo']({ center: [p[2], p[3]], zoom: closeUp(p, area) || Math.max(map.getZoom(), 14) });
      mark(new maplibregl.LngLat(p[2], p[3]), p[0], p[1], null, area);
    } else {
      map.fitBounds([[p[2], p[3]], [p[4], p[5]]], { padding: 70, maxZoom: 16, animate: !far });
      mark(new maplibregl.LngLat((p[2] + p[4]) / 2, (p[3] + p[5]) / 2), p[0], p[1] + ' (the pin is near its middle)', p.slice(2, 6), area);
    }
  }
  function goCoords(c) {
    var pick = window.BCM.pick;
    if (pick) { window.BCM.pick = null; showFind(false); pick(c, ''); return; }
    showFind(false);
    map[toRegion(c) ? 'jumpTo' : 'flyTo']({ center: [c.lng, c.lat], zoom: Math.max(map.getZoom(), 15) });
    mark(new maplibregl.LngLat(c.lng, c.lat), 'Coordinates', '');
  }
  function entry(title, sub, act) {
    var li = document.createElement('li'), b = document.createElement('button'), s = document.createElement('small');
    b.type = 'button';
    b.textContent = title;
    if (sub) { s.textContent = sub; b.appendChild(s); }
    b.addEventListener('click', act);
    li.appendChild(b);
    findList.appendChild(li);
    return b;
  }
  function goArea(a, direct) {
    showFind(false);
    if (toRegion({ lng: (a.box[0] + a.box[2]) / 2, lat: (a.box[1] + a.box[3]) / 2 })) direct = true;
    var b = a.open || a.box;                         // open: where to look when the middle of the square is sea
    map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 10, maxZoom: 11, animate: !direct });
  }
  function goSki(s, direct) {                         // to the ski area on this map, with the way into its 3D map open
    showFind(false);
    if (spot) spot.remove();
    var mid = new maplibregl.LngLat((s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2);
    var told = false, tell = function () { if (!told && !spot && $('ski-bar').hidden && map.getBounds().contains(mid)) coords(mid); told = true; };
    if (toRegion(mid)) direct = true;
    map.stop();                               // a move still going on would end first, and be taken for this one
    // Only after the move has ended: before that the card is not up yet, and a popup would push the map off the resort and hide the card
    map.once('moveend', function () { map.once('idle', tell); setTimeout(tell, 6000); });
    map.fitBounds([[s.box[0], s.box[1]], [s.box[2], s.box[3]]], { padding: 10, animate: !direct });
  }
  function goBackcountry(b, direct) {
    showFind(false);
    if (spot) spot.remove();
    var at = new maplibregl.LngLat(b.point[0], b.point[1]), told = false, tell = function () { if (!told && !spot && map.getBounds().contains(at)) coords(at, null, function () { return backcountrySays(b); }); told = true; };
    if (toRegion(at)) direct = true;
    map.stop();
    map.once('moveend', function () { map.once('idle', tell); setTimeout(tell, 6000); });
    map[direct ? 'jumpTo' : 'flyTo']({ center: b.point, zoom: 12.5 });
  }
  // To an airport's terminal, with its popup open (js/airports.js). card: makes what the popup says.
  function goAirport(a, card, direct) {
    showFind(false);
    if (spot) spot.remove();
    var mid = new maplibregl.LngLat(a.at[0], a.at[1]), told = false;
    if (toRegion(mid)) direct = true;
    var off = function () { told = true; };      // the visitor is on to something else: no card over it
    var tell = function () {
      ['pointerdown', 'keydown', 'wheel'].forEach(function (n) { document.removeEventListener(n, off, true); });
      if (!told && !spot && map.getBounds().contains(mid)) coords(mid, null, card);
      told = true;
    };
    ['pointerdown', 'keydown', 'wheel'].forEach(function (n) { document.addEventListener(n, off, { capture: true, passive: true }); });
    map.stop();
    map.once('moveend', function () { map.once('idle', tell); setTimeout(tell, 6000); });
    // Close enough to read the gates (their names start at zoom 15), also where the whole terminal does not fit.
    // On a phone the card would push the terminal under the menu: where gates are drawn they come first, and a tap opens the card.
    var phone = window.innerWidth < 700, h = a.hall || [a.at[0], a.at[1], a.at[0], a.at[1]];
    if (phone && a.gates) off();
    var room = phone ? { top: 190, bottom: 130, left: 20, right: 70 } : { top: 60, bottom: 60, left: 60, right: 60 };
    var fit = map.cameraForBounds([[h[0], h[1]], [h[2], h[3]]], { padding: room, maxZoom: 16.5 }), z = Math.max(15.1, fit ? fit.zoom : 0);
    var to = { center: [(h[0] + h[2]) / 2, (h[1] + h[3]) / 2], zoom: z, offset: phone ? [-25, 30] : [0, 0] };
    if (direct) to.duration = 0;                // never an empty "duration": the map would then fly to nowhere
    map[direct ? 'easeTo' : 'flyTo'](to);
  }
  function skiWords(s) { return s.closed ? s.closed + ' 3D map' : window.BCM.skiDrawn(s) ? 'Ski runs, lifts and 3D map' : 'Its own 3D map, with runs and lifts'; }
  function skiEntry(s) { entry(s.name + ' ski area', skiWords(s), function () { goSki(s); }); }
  // The manifest puts the primary state first for areas crossing a border.
  var stateNames = {
    AL: 'Alabama', AK: 'Alaska', AZ: 'Arizona', AR: 'Arkansas', CA: 'California', CO: 'Colorado',
    CT: 'Connecticut', DE: 'Delaware', DC: 'District of Columbia', FL: 'Florida', GA: 'Georgia',
    HI: 'Hawaii', ID: 'Idaho', IL: 'Illinois', IN: 'Indiana', IA: 'Iowa', KS: 'Kansas', KY: 'Kentucky',
    LA: 'Louisiana', ME: 'Maine', MD: 'Maryland', MA: 'Massachusetts', MI: 'Michigan', MN: 'Minnesota',
    MS: 'Mississippi', MO: 'Missouri', MT: 'Montana', NE: 'Nebraska', NV: 'Nevada', NH: 'New Hampshire',
    NJ: 'New Jersey', NM: 'New Mexico', NY: 'New York', NC: 'North Carolina', ND: 'North Dakota',
    OH: 'Ohio', OK: 'Oklahoma', OR: 'Oregon', PA: 'Pennsylvania', RI: 'Rhode Island', SC: 'South Carolina',
    SD: 'South Dakota', TN: 'Tennessee', TX: 'Texas', UT: 'Utah', VT: 'Vermont', VA: 'Virginia',
    WA: 'Washington', WV: 'West Virginia', WI: 'Wisconsin', WY: 'Wyoming',
    CH: 'Switzerland', ON: 'Ontario'
  };
  var browseHead = $('browse-head'), browseBack = $('browse-back'), jumps = $('browse-jumps');
  var browseCountry = '', directory = null;
  function placeDirectory() {
    if (directory && directory.source === AREAS) return directory;
    var countries = new Map(), byCountry = new Map(), byName = new Map();
    (AREAS || []).forEach(function (a) {
      if (a.beside) return;
      var country = a.country || 'United States';
      [a.name, a.name.split(/, | and | \(/)[0]].forEach(function (name) {
        var key = bare(name);
        if (!byName.has(key)) byName.set(key, new Set());
        byName.get(key).add(a);
      });
      countries.set(country, (countries.get(country) || 0) + 1);
      if (!byCountry.has(country)) byCountry.set(country, {});
      var groups = byCountry.get(country);
      var codes = a.region ? (a.regions || [a.region]).map(function (r) { return 'region-' + r; })
        : [a.states && Object.prototype.hasOwnProperty.call(stateNames, a.states[0]) ? a.states[0] : 'other'];
      codes.forEach(function (code) { (groups[code] || (groups[code] = [])).push(a); });
    });
    directory = { source: AREAS, countries: countries, groups: byCountry, byName: byName };
    return directory;
  }
  // Check the entire section, including crossings between vertices. Use loaded
  // polygons so the result does not depend on zoom or a visible parcel switch.
  function privateGround() {
    var polygons = [];
    ['land', 'tax_lots'].forEach(function (source) {
      (held[source] && held[source].features || []).forEach(function (f) {
        if (!f.properties.private && f.properties.kind !== 'Private land') return;
        var g = f.geometry;
        (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).forEach(function (rings) {
          var box = [Infinity, Infinity, -Infinity, -Infinity];
          rings[0].forEach(function (p) {
            box[0] = Math.min(box[0], p[0]);
            box[1] = Math.min(box[1], p[1]);
            box[2] = Math.max(box[2], p[0]);
            box[3] = Math.max(box[3], p[1]);
          });
          polygons.push({ rings: rings, box: box });
        });
      });
    });
    return polygons;
  }
  function crossesPrivate(line, polygons) {
    function side(a, b, p) {
      return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]);
    }
    function outside(a, b, box) {
      return Math.max(a[0], b[0]) < box[0] || Math.min(a[0], b[0]) > box[2] ||
        Math.max(a[1], b[1]) < box[1] || Math.min(a[1], b[1]) > box[3];
    }
    return polygons.some(function (poly) {
      if (inside(poly.rings, line[0][0], line[0][1])) return true;
      for (var i = 1; i < line.length; i++) {
        var a = line[i - 1], b = line[i];
        if (outside(a, b, poly.box)) continue;
        for (var r = 0; r < poly.rings.length; r++) {
          var ring = poly.rings[r];
          for (var j = 1; j < ring.length; j++) {
            var c = ring[j - 1], d = ring[j];
            if (side(a, b, c) * side(a, b, d) <= 0 && side(c, d, a) * side(c, d, b) <= 0 &&
                !outside(a, b, [Math.min(c[0], d[0]), Math.min(c[1], d[1]), Math.max(c[0], d[0]), Math.max(c[1], d[1])])) return true;
          }
        }
      }
      return false;
    });
  }
  function nearbyTrails() {
    var center = map.getCenter(), choices = new Map(), polygons = privateGround();
    (held.trails && held.trails.features || []).forEach(function (feature) {
      var props = feature.properties, geometry = feature.geometry;
      if (props.private || /\b(?:private|driveway|house|home|residence|ranch[ -]+road)\b/i.test(props.name)) return;
      if (props.shut || !props.name || geometry.type !== 'LineString' || !window.BCM.layers.shows('trails', props)) return;
      var line = geometry.coordinates, length = 0, nearest = Infinity, point;
      for (var i = 0; i < line.length; i++) {
        if (i) length += window.BCM.math.metres(line[i - 1], line[i]);
        var distance = window.BCM.math.metres([center.lng, center.lat], line[i]);
        if (distance < nearest) { nearest = distance; point = line[i]; }
      }
      var old = choices.get(props.name);
      if (length && (!old || nearest < old.distance)) {
        choices.set(props.name, { name: props.name, point: point, distance: nearest, length: length, line: line,
          use: props.motor && !props.unsure && props.about !== BY_NAME ? props.use : '',
          kind: props.motor ? props.unsure || props.about === BY_NAME ? 'Motor trail, not confirmed' : 'Motor trail' : props.wilderness ? 'Wilderness trail' : 'Trail' });
      }
    });
    var sorted = Array.from(choices.values()).sort(function (a, b) { return a.distance - b.distance; });
    var nearby = [];
    for (var i = 0; i < sorted.length && nearby.length < 3; i++) {
      if (!crossesPrivate(sorted[i].line, polygons)) nearby.push(sorted[i]);
    }
    return nearby;
  }
  // Search has two kinds of weights: 100 means a hand-picked destination;
  // 1–99 can be rounded trail miles. A long trail need not be well known.
  var knownCenter = null;
  function knownPlaces(center) {
    var nearby = [], nearest, radius = 50 * 1609.344;
    function collect(rows, area, fromRules) {
      if (!rows) return;
      rows.forEach(function (p) {
        var kind = trailKind(area, p[0], p[1]), weight = destinationWeight.get(p) || 0;
        if (kind !== p[1]) {
          p = p.slice();
          p[1] = kind;
        }
        if (!/^(Hike|Riding place|Hiking trail|Motor trail|Bicycle|ATV trail|UTV trail|Motorcycle trail|4x4|BLM route|Motor route|Forest road|Road or trail|Route of several trails)/.test(kind) &&
            !(weight === 100 && /^(Summit|Gap|Ridge|Road or street|Pass)$/.test(kind))) return;
        var distance = window.BCM.math.metres([center.lng, center.lat], [p[2], p[3]]);
        var row = { p: p, area: area, distance: distance, rank: fromRules ? 2 : weight === 100 ? 3 : weight ? 0 : 1,
          length: !fromRules && weight > 0 && weight < 99 && /^(Hiking trail|Motor trail|Road or trail|Route of several trails)$/.test(kind) ? weight : 0 };
        if (distance <= radius) nearby.push(row);
        if (row.rank && (!nearest || distance < nearest.distance)) nearest = row;
      });
    }
    var destinations = knownIndex || highlights || {};
    Object.keys(destinations).forEach(function (area) { collect(destinations[area], area, false); });
    Object.keys(hikeNames).forEach(function (area) { collect(hikeNames[area], area, true); });
    nearby.sort(function (a, b) { return b.rank - a.rank || a.distance - b.distance; });
    return nearby.length ? nearby : nearest ? [nearest] : [];
  }
  function trailIcon(type) {
    if (/^(Hike|Hiking trail|Wilderness trail|Trail$)/.test(type)) return 'hiker';
    if (/^4x4/.test(type)) return 'jeep';
    if (/^Bicycle/.test(type)) return 'bike';
    if (/^Motorcycle/.test(type)) return 'moto';
    if (/^ATV trail/.test(type)) return 'atv';
    if (/^UTV trail/.test(type)) return 'utv';
    // A generic motor trail does not tell us which vehicles are allowed.
    return 'pin';
  }
  function showKnown() {
    if (find.hidden || !knownCenter) return;
    browseHead.hidden = true;
    findList.textContent = '';
    findList.inert = false;
    findList.scrollTop = 0;
    var rows = knownPlaces(knownCenter), seen = new Set();
    var note = 'From the map center · within ' + units.distance(50 * 1609.344, 0);
    if (!rows.length) note = 'No well-known trails in the lists on this device.';
    else if (rows[0].distance > 50 * 1609.344) note = 'None within ' + units.distance(50 * 1609.344, 0) + '. Nearest in the list:';
    if (quickPending && !knownIndex) note = 'Loading names…';
    else if (quickFailed) note += ' Some names did not load.';
    findNote.textContent = note;
    var names = new Set(rows.map(function (row) { return row.area + ':' + bare(row.p[0]); }));
    rows.some(function (row) {
      var p = row.p, kind = p[1], name = bare(p[0]);
      var info = window.BCM.permits && window.BCM.permits.summary(p, row.area);
      var alias = /^(Hike:|Riding place|Summit|Gap|Ridge|Pass)/.test(kind);
      if (alias && info && info.canonical && name !== info.canonical && names.has(row.area + ':' + info.canonical)) return false;
      var key = info && alias ? info.id : name;
      if (seen.has(key) || seen.has(name)) return false;
      seen.add(key);
      if (info) seen.add(info.id);
      seen.add(name);
      var type = searchLabel(row.area, p[0], kind).replace(/^Riding place:.*/, 'Riding area').replace(/^Hike:.*/, 'Hike');
      if (/^(Summit|Gap|Ridge|Pass)$/.test(type)) type = 'Hike · ' + type.toLowerCase();
      var sub = type + ' · ' + units.distance(row.distance, 1) + ' away';
      if (row.length) sub += ' · about ' + units.distance(row.length * 1609.344, 0) + ' long';
      var b = entry(p[0], sub, function () { go(p, row.area); });
      b.dataset.icon = trailIcon(type);
      var rule = document.createElement('small');
      rule.className = 'known-rule';
      rule.textContent = info && info.text || 'Check local rules';
      b.appendChild(rule);
      return findList.children.length >= 20;
    });
  }
  function showNearby() {
    browseBack.hidden = false;
    browseBack.textContent = 'Places';
    browseBack.dataset.group = 'nearby';
    delete browseBack.dataset.page;
    $('browse-title').textContent = 'Trails near here';
    jumps.textContent = '';
    findList.textContent = '';
    findList.scrollTop = 0;
    nearbyTrails().forEach(function (trail) {
      var land = ask(map.project(trail.point), ['land-fill'])[0];
      var manager = land && (land.properties.name || land.properties.kind) || 'Manager unknown';
      var button = entry(trail.name, units.distance(trail.length, 1) + ' section · ' + trail.kind + ' · ' + manager, function () {
        go([trail.name, trail.kind, trail.point[0], trail.point[1]]);
      });
      button.dataset.icon = trailIcon(trail.use || trail.kind);
    });
  }
  function browse(group, page) {
    var catalog = placeDirectory(), countries = catalog.countries;
    var international = countries.size > 1 || !countries.has('United States') && countries.size > 0;
    if (!group) browseCountry = '';
    if (group && group.indexOf('country-') === 0) {
      browseCountry = group.slice(8);
      group = undefined;
    }
    var countryList = international && !browseCountry && !group;
    var lists = {}, names = Object.assign({}, stateNames, { other: 'Other areas', ski: 'Ski areas' });
    if (!countryList) {
      var groups = catalog.groups.get(browseCountry || 'United States') || {};
      Object.keys(groups).forEach(function (code) {
        lists[code] = groups[code];
        if (code.indexOf('region-') === 0) names[code] = code.slice(7);
      });
    }
    if (countryList) {
      names = { ski: 'Ski areas' };
      Array.from(countries.keys()).sort().forEach(function (country) {
        var key = 'country-' + country;
        names[key] = country;
        lists[key] = { length: countries.get(country) };
      });
    }
    lists.ski = browseCountry && !group ? [] : SKI.slice();
    var skiState = group && group.indexOf('ski-') === 0;
    if (group === 'ski' || skiState) {
      // Ski-only states do not belong in the general map directory.
      names = {};
      var skiNames = Object.assign({ other: 'Other areas' }, stateNames);
      SKI.forEach(function (s) {
        var code = s.state || 'other', key = 'ski-' + code;
        names[key] = skiNames[code] || code;
        (lists[key] || (lists[key] = [])).push(s);
      });
      names.ski = 'Ski areas';
    }
    browseBack.textContent = skiState ? 'Ski areas' : browseCountry && group ? browseCountry : international ? 'Countries' : 'States';
    browseHead.hidden = false;
    browseBack.hidden = !group && !browseCountry;
    browseBack.dataset.group = group || '';
    delete browseBack.dataset.page;
    $('browse-title').textContent = names[group] || browseCountry || (countryList ? 'Browse by country' : 'Browse by state');
    jumps.textContent = '';
    findList.textContent = '';
    findList.scrollTop = 0;
    // Saved maps from before state tags still get one alphabetical list.
    if (!international && !group && lists.other && Object.keys(lists).length === 2) {
      browseHead.hidden = true;
      lists.other.sort(function (a, b) { return a.name.localeCompare(b.name, 'en'); });
      lists.other.forEach(function (a) { entry(a.name, '', function () { goArea(a); }); });
      lists.ski.forEach(skiEntry);
      return;
    }
    var lastRange;
    function addJump(name, row) {
      var first = name[0].toUpperCase();
      var range = first < 'G' ? 'A–F' : first < 'M' ? 'G–L' : first < 'S' ? 'M–R' : 'S–Z';
      if (range === lastRange) return;
      lastRange = range;
      var jump = document.createElement('button');
      jump.type = 'button';
      jump.textContent = range;
      jump.addEventListener('click', function () {
        row.focus({ preventScroll: true });
        findList.scrollTop += row.getBoundingClientRect().top - findList.getBoundingClientRect().top;
      });
      jumps.appendChild(jump);
    }
    if (!group || group === 'ski') {
      if (!group && !browseCountry && held.trails && window.BCM.layers.get('trails') && nearbyTrails().length) {
        var area = atPoint(map.getCenter()).find(function (a) { return under(a, map.getCenter()); });
        if (area) {
          var nearby = entry('Trails near here', area.name, showNearby);
          nearby.dataset.group = 'nearby';
        }
      }
      var keys = Object.keys(names);
      if (group === 'ski') {
        keys = keys.filter(function (key) { return key !== 'ski'; });
        keys.sort(function (a, b) { return names[a].localeCompare(names[b], 'en'); });
      }
      keys = keys.filter(function (code) { return lists[code] && lists[code].length; });
      if (browseCountry && keys.some(function (key) { return key.indexOf('region-') === 0; })) keys.sort(function (a, b) { return names[a].localeCompare(names[b], 'en'); });
      if (!group && keys.indexOf('ski') >= 0) keys.unshift(keys.splice(keys.indexOf('ski'), 1)[0]);
      keys.forEach(function (code) {
        var row = entry(names[code], (code === 'country-Switzerland' ? 'New · ' : '') + lists[code].length, function () {
          browse(code);
          browseBack.focus();
        });
        row.className = 'browse-group';
        row.dataset.group = code;
        if (keys.length > 12 && code !== 'ski' && code !== 'other') addJump(names[code], row);
      });
      return;
    }
    var items = lists[group];
    items.sort(function (a, b) { return a.name.localeCompare(b.name, 'en'); });
    if (items.length > 100 && page === undefined) {
      // Large states open in alphabetical ranges, so the phone never has to
      // lay out hundreds of rows. Search still uses the complete directory.
      for (var i = 0; i < items.length; i += 60) {
        (function (offset) {
          var first = items[offset].name, last = items[Math.min(offset + 59, items.length - 1)].name;
          var range = entry(first, 'Through ' + last, function () { browse(group, offset); browseBack.focus(); });
          range.dataset.offset = String(offset);
        })(i);
      }
      return;
    }
    if (page !== undefined) {
      browseBack.dataset.page = String(page);
      browseBack.textContent = names[group];
      items = items.slice(page, page + 60);
    } else delete browseBack.dataset.page;
    items.forEach(function (item) {
      var row = skiState ? entry(item.name, skiWords(item), function () { goSki(item); })
        : entry(item.name, '', function () { goArea(item); });
      if (items.length <= 16) return;
      addJump(item.name, row);
    });
  }
  browseBack.addEventListener('click', function () {
    var code = browseBack.dataset.group;
    if (browseBack.dataset.page !== undefined) {
      var offset = browseBack.dataset.page;
      browse(code);
      var range = findList.querySelector('[data-offset="' + offset + '"]');
      if (range) range.focus();
      return;
    }
    var parent = browseCountry && code ? 'country-' + browseCountry : undefined;
    if (!code && browseCountry) code = 'country-' + browseCountry;
    browse(code.indexOf('ski-') === 0 ? 'ski' : parent);
    var row = Array.from(findList.querySelectorAll('[data-group]')).find(function (item) {
      return item.dataset.group === code;
    });
    if (row) row.focus();
  });
  // late: lists came in for the same text. Rows already on the screen stay where they are, and the new ones go under them.
  var drawn = { text: '', rows: [] };
  function onScreenRows() {
    var end = findList.getBoundingClientRect().bottom, n = 0;
    while (n < drawn.rows.length && findList.children[n] && findList.children[n].getBoundingClientRect().top < end) n++;
    return drawn.rows.slice(0, n);
  }
  // "Open map area" rows that are on the screen stay on their line when more names arrive: a finger may be on its way to one
  function putBack(rows, stay) {
    stay.sort(function (a, b) { return a[0] - b[0]; }).forEach(function (s) { rows.splice(Math.min(s[0], rows.length), 0, s[1]); });
  }
  // Where the ski areas of that name go: 0 is before the places. "Telluride" is the town and "Mount Hood" the mountain, then the ski area by them;
  // a village of the name somewhere else stays behind the ski area. The town by the ski area comes before its namesakes, unless one is near the visitor.
  function skiPlace(s, found, says, late) {
    if (late) {                                // rows on the screen do not move
      var places = 0, at = -1;
      drawn.rows.forEach(function (r) { if (r.ski && at < 0) at = places; if (r.o) places++; });
      if (at >= 0) return Math.min(at, found.length);
    }
    if (says) return 0;
    var x = (s.box[0] + s.box[2]) / 2, y = (s.box[1] + s.box[3]) / 2, k = Math.cos(y * Math.PI / 180);
    for (var i = 0; i < found.length; i++) {
      var o = found[i], p = o.p;
      if (!o.same || !/^(?:Town or place|Summit)$/.test(p[1]) || Math.hypot((p[2] - x) * k, p[3] - y) > 0.5) continue;
      if (i && !found[0].near && !found[0].weight && !late) found.unshift(found.splice(i, 1)[0]);
      else if (i) return found[0].near || found[0].weight ? i + 1 : 0;
      return 1;
    }
    return found.length && found[0].same && found[0].near ? 1 : 0;
  }
  // Does this ski area begin with what was typed? Words about skiing and the state's own name count on neither side: "snowshoe ski wv" is Snowshoe Mountain, "ski cooper" Ski Cooper
  function besideSki(s, text, saysSki) {
    function core(t) { return bare(bare(t).replace(/\b(?:ski|skiing|resort|lifts?|area|map)\b/g, ' ')); }
    var want = saysSki && core(text);
    if (!want) return bare(s.name).indexOf(bare(placeQuery(text).place || text)) === 0;
    [bare(stateNames[s.state] || ''), s.state.toLowerCase()].forEach(function (w) { if (w && want.slice(-w.length - 1) === ' ' + w) want = want.slice(0, -w.length - 1); });
    return core(s.name).indexOf(want) === 0;
  }
  var typingTimer, pauseTimer, paused = '';
  function search(late) {
    if (late !== true) cancelPlaceLookup();
    if (typingTimer) return;
    findList.inert = false;
    var text = findBox.value.trim();
    if (cells && !readCoords(text)) {
      if (late !== true) completeDirectory();
      if (!text) {
        findNote.textContent = directoryRequest ? 'Loading places…' : 'The full list did not load. Check your signal and try again.';
        findList.textContent = '';
        browseHead.hidden = true;
        return;
      }
    }
    if (!text) {
      if (late === true) return;
      clearTimeout(restTimer);
      if (step < 3) step = 0;
      drawn = { text: '', rows: [] };
      findList.textContent = '';
      findNote.textContent = AREAS && AREAS.length ? 'Search by name, road number or GPS.' : HELP;
      browse();
      return;
    }
    browseHead.hidden = true;
    if (window.BCM.permits && !late) window.BCM.permits.load({ boxes: [] }).then(function () { hikesLost = false; }, function () { hikesLost = true; if (!find.hidden && findBox.value.trim()) search(true); });      // the next letters ask again
    late = late === true && drawn.text === text;
    var c = readCoords(text), rows = [], skiLater = [], unclear = c && c.unclear, gps = c && (unclear || inArea(c));      // a position that cannot be read goes nowhere, and no name is guessed from it
    if (gps && !unclear) {
      var bareSpot = AREAS && !cellUnknown(c) && !atPoint(c).some(function (a) { return under(a, c); });
      rows.push({ title: c.lat.toFixed(6) + ', ' + c.lng.toFixed(6),
        sub: bareSpot ? 'No Trailcheat map here yet. Open the base map at these coordinates.' : 'GPS coordinates' + (c.how ? ' (read as ' + c.how + ')' : '') + ': go there',
        act: function () { goCoords(c); } });
    }
    var ski = [], saysSki = /\b(?:ski|skiing|resort|lifts?)\b/i.test(text), told = '';
    SKI.forEach(function (s) {
      var short = firstSki && firstSki.get(s.id);
      if (short) s = Object.assign({}, s, { name: short[1], state: short[2] });
      if (hasAll(text, s.name + ' ski area resort lift skiing ' + (stateNames[s.state] || ''), s.state)) (besideSki(s, text, saysSki) ? ski : skiLater).push({ ski: s, title: s.name + ' ski area', sub: skiWords(s), act: function () { goSki(s); } });      // "Mount Washington" is not Crystal Mountain, Washington
    });
    BACKCOUNTRY.forEach(function (b) {
      if (hasAll(text, b.name + ' ski touring avalanche slope angle ' + stateNames[b.state], b.state)) rows.push({ title: b.name, sub: (b.warn || 'Avalanche terrain. No ski patrol.') + ' 3D map with slope angle', act: function () { goBackcountry(b); } });
    });
    var flights = !gps && window.BCM.airports ? window.BCM.airports.match(text) : [];
    function flight(a) {
      rows.push({ title: a.name + ' (' + a.code + ')', sub: 'Airport, ' + a.town + ', ' + (stateNames[a.state] || a.state), act: function () {
        if (window.BCM.pick) go([a.name, 'Airport', a.at[0], a.at[1]]); else window.BCM.airports.go(a);
      } });
    }
    flights.filter(function (a) { return a.sure; }).forEach(function (a) { flight(a.airport); });
    var found = [];      // the list of areas may still be loading: ski areas and airports are shown already
    if (!gps && !cells) {
      found = withOther(text, placesFor(text, false));
      var alias = found.length && otherName(text);
      if (alias && alias !== 'kids' && !(UTAH_TRAILS[alias] && UTAH_TRAILS[alias][2]) && !UTAH_BRANCHES[roadNumber(text)] && found[0].s < 10 && !(found[0].same && found[0].near)) told = found[0].p[0];
      wantNames();
    }
    var pausing = !gps && !cells && !found.length && !busy() && paused !== text;
    if (pausing) {                             // the other ways to read the words come when the visitor has stopped typing
      clearTimeout(pauseTimer);
      pauseTimer = setTimeout(function () { paused = text; if (!find.hidden && findBox.value.trim() === text) search(true); }, 350);
    } else if (!gps && !cells && !found.length && !busy()) {
      var other = instead(text, !ski.length && !skiLater.length && (legacyNames || lost.has('all')));
      found = other.found;
      told = other.told;
    }
    var loading = !gps && (busy() || !AREAS);
    if (gps || cells) found = [];
    else if (loading && !eager && step < 4) found = otherName(text) ? [] : placesFor(text, true, found);      // a real Smoky Mountain near the visitor may be on its way
    if (late) {
      var first = onScreenRows().filter(function (r) { return r.o && r.o.s < 30; }).map(function (r) {
        for (var i = 0; i < found.length; i++) {
          var o = found[i];
          if (o.a === r.o.a && o.p[0] === r.o.p[0] && o.p[1] === r.o.p[1] && Math.abs(o.p[2] - r.o.p[2]) + Math.abs(o.p[3] - r.o.p[3]) < 2e-4) return found.splice(i, 1)[0];
        }
        return r.o;
      });
      found = uniqueHikes(first.concat(found)).slice(0, Math.max(40, first.length + 20));      // room for better ones that came later
    }
    if (loading && AREAS && !cells && !towns && !saysSki) ski = [];      // the town of that name may be on its way, and it comes first
    var skiAt = !gps && ski.length ? skiPlace(ski[0].ski, found, saysSki, late) : 0;
    if (!skiAt) rows = rows.concat(ski);
    found.forEach(function (o, i) {              // which side of a border a name is on is not in the lists: then both states are given
      var area = o.a.name.split(/,| \(/)[0], codes = o.a.states || [];
      // The search list can arrive before the roads needed for sectionNotice.
      var mixed = o.a.id === 'moab' && mixedMoabRoads.has(o.p[0]);
      var fork = o.a.id === 'greenriverut' && o.p[0] === 'N Fork Ten Mile Wash';
      var label = searchLabel(o.a.id, o.p[0], o.p[1]);
      var detail = mixed ? ' · Some sections closed' : '';
      if (o.a.id === 'greenriverut' && o.p[1] === 'ATV trail') {
        if (o.p[0] === 'Oil Well Wash') detail = ' · North, under 50 in';
        if (o.p[0] === 'Oil Well Wash Road') detail = ' · South, under 60 in, check signs';
      }
      if (o.a.id === 'greenriverut' && o.p[1] === 'UTV trail' && /^(Brian's Trail|Stone Figures)$/.test(o.p[0])) detail = ' · Under 60 in';
      if (o.a.id === 'greenriverut' && o.p[0] === 'Stone Figure' && o.p[1] === 'Motorcycle trail') detail = ' · Motorcycles only';
      if (/^(moab|greenriverut)$/.test(o.a.id) && o.p[1] === 'Road or street') {
        var closures = { 'Dead Cow': 'D2763B', 'Dead Cow Road': 'DC3A', 'Dead Cow ATV Trail': 'DC1',
          'Salt Wash-Oil Well Wash Link ATV Trail': 'SWL1', 'Tenmile Wash Trail': '', 'Tenmile Wash Midpoint Access Road': '' };
        if (Object.prototype.hasOwnProperty.call(closures, o.p[0])) {
          detail = ' · ' + (closures[o.p[0]] ? closures[o.p[0]] + ' ' : '') + 'Closed to motors here (BLM 2023)';
        }
      }
      if (o.a.id === 'greenriverut' && o.p[1] === 'BLM route' && /^(D2761B|D2763A)$/.test(o.p[0])) detail = ' · Dead Cow, closed to motors';
      if (o.a.id === 'greenriverut' && o.p[1] === 'Road or street' && destinationWeight.get(o.p) === 99) {
        if (o.p[0] === 'Copper Mine Ridge') detail = ' · Some sections closed';
        if (o.p[0] === 'Rim of the Rim') detail = ' · Hidden Canyon closures';
        if (o.p[0] === 'Cooper Mine Ridge') detail = ' · BLM D3913 section';
        if (o.p[0] === 'Rock Corral') detail = ' · BLM B143 section';
        if (o.p[0] === 'Baby Steps Loop') detail = ' · D3820 section, no ATVs or UTVs in park';
        if (o.p[0] === 'Sovereign ATV') detail = ' · D3569 and D3571, check connector';
        if (o.p[0] === 'East Pipeline Road') detail = ' · BLM D3569 section';
        if (o.p[0] === 'Buttes and Towers / Monitor-Merrimac Trail') detail = ' · BLM D2393 section';
      }
      if (o.a.id === 'greenriverut' && o.p[1] === 'Road or street' && /^(Hidden Canyon Rim|Hidden Cnyn Bottom)$/.test(o.p[0])) detail = ' · Some sections closed';
      if (o.a.id === 'greenriverut' && o.p[0] === 'The Pickle' && o.p[1] === 'Road or street') detail = ' · Club advises two lockers and tow points';
      if (o.a.id === 'greenriverut' && o.p[0] === 'Hidden Canyon' && o.p[1] === 'Road or street') detail = ' · Closed to motors here (BLM 2023)';
      if (o.a.id === 'moab' && o.p[1] === 'Road or street' && destinationWeight.get(o.p) === 99 && Object.prototype.hasOwnProperty.call(MOAB_SECTIONS, o.p[0])) {
        detail = ' · BLM ' + MOAB_SECTIONS[o.p[0]] + ' section';
        if (mixedMoabRoads.has(MOAB_SECTIONS[o.p[0]])) detail += ' · Some sections closed';
        if (o.p[0] === 'Harts Draw' || o.p[0] === 'Hamburger Rock' || o.p[0] === 'Davis Canyon') detail += ' · No OHVs in Canyonlands';
        if (o.p[0] === 'Canyonlands Overlook') detail += ' · Final road requires 4WD';
        if (o.p[0] === 'Sand Slide') detail += ' · No OHVs in Canyonlands';
        if (o.p[0] === 'Yellow Circle') detail += ' · Designated camping only';
        if (o.p[0] === 'Kane Creek Canyon Trail Entrance') detail += ' · Creek crossings';
        if (MOAB_SECTIONS[o.p[0]] === 'B145') detail += ' · 4WD beyond Ledges';
      }
      if (o.a.id === 'moab' && o.p[1] === 'Road or street') {
        if (o.p[0] === 'Shafer Basin Rd') detail = ' · No OHVs in Canyonlands';
        if (o.p[0] === 'Lavender/Davis Canyon Rd') detail = ' · Permit required, no OHVs';
        if (o.p[0] === 'Gemini Bridges Area 1788') detail = ' · B361, stay off bike trails';
        if (o.p[0] === 'Upper Sevenmile Rim') detail = ' · Closed spur, check signs';
        if (o.p[0] === 'Behind The Rocks Trail (White Knuckle Route)') detail = ' · Steep rock steps';
      }
      if (o.a.id === 'moab' && /^Fins and Things/.test(o.p[0])) {
        detail = o.p[0] === 'Fins and Things (Daylight Only Section)' ? ' · Daylight only' : ' · South section daylight only';
      }
      if (o.a.id === 'moab' && o.p[0] === "Hell's Alternate Route") detail = ' · BLM advises against ATVs';
      if (o.a.id === 'moab' && o.p[0] === 'B142' && o.p[1] === 'BLM route') detail = ' · No OHVs in Canyonlands';
      if (o.a.id === 'moab' && o.p[0] === 'D3246' && o.p[1] === 'BLM route') detail = ' · Colorado River Overlook, no OHVs, check washout closure';
      if (fork && o.p[1] === 'ATV trail') detail = ' · North, under 50 in';
      if (fork && o.p[1] === 'Motorcycle trail') detail = ' · South, motorcycles only';
      rows.push({ o: o, at: o.p.join(), title: o.p[0] + (codes.length === 1 ? ', ' + (stateNames[codes[0]] || codes[0]) : ''),
        sub: label + detail + (area === o.p[0] ? '' : ', ' + area + ' area') + (codes.length > 1 ? ' (' + codes.join(' or ') + ')' : ''), act: function () { go(o.p, o.a.id); } });
      if (i + 1 === skiAt) rows = rows.concat(ski);
    });
    // An area title can be absent from the town and landmark lists. Keep a
    // direct directory result available even when those files cannot load.
    if (!gps && AREAS && !cells && !window.BCM.pick) {
      var query = placeQuery(text), directoryNames = placeDirectory().byName;
      var matchesArea = directoryNames.get(bare(text)) || directoryNames.get(bare(query.place));
      var shown = late ? onScreenRows() : [], stay = [];
      if (matchesArea) matchesArea.forEach(function (a) {
        var at = shown.findIndex(function (r) { return r.area === a; }), row = { area: a, title: a.name, sub: 'Open map area', act: function () { goArea(a); } };
        if (at >= 0) { stay.push([at, row]); return; }
        if (!towns && step < 3 && loading) return;      // the town of that name is on its way, and comes first. After 4 seconds: theRest()
        if (query.ends && query.states.length && !(a.states || []).some(function (s) { return query.states.indexOf(s) >= 0; })) return;
        if (found.some(function (o) { return o.a === a && bare(o.p[0]) === bare(query.place || text); })) return;
        rows.push(row);
      });
      putBack(rows, stay);
    }
    skiLater.forEach(function (r) { rows.push(r); });
    flights.filter(function (a) { return !a.sure; }).forEach(function (a) { flight(a.airport); });
    // Separate stretches of a road can have the same name and area.
    // Show their search centers so the choices are distinguishable.
    var roads = new Map();
    rows.forEach(function (row) {
      if (!row.o || !/^(Road or street|BLM route|Forest road|Motor route)$/.test(row.o.p[1])) return;
      var key = row.title + '\n' + row.sub;
      if (!roads.has(key)) roads.set(key, []);
      roads.get(key).push(row);
    });
    roads.forEach(function (group) {
      if (group.length < 2) return;
      group.forEach(function (row) {
        var p = row.o.p;
        var lat = p.length === 4 ? p[3] : (p[3] + p[5]) / 2;
        var lng = p.length === 4 ? p[2] : (p[2] + p[4]) / 2;
        row.sub += ' · ' + lat.toFixed(4) + ', ' + lng.toFixed(4);
      });
    });
    // Rows that stay are not made again: a finger already down on one still opens it.
    var same = 0, n = rows.length;
    while (late && same < n && drawn.rows[same] && drawn.rows[same].title === rows[same].title && drawn.rows[same].sub === rows[same].sub && drawn.rows[same].at === rows[same].at) same++;
    while (findList.children.length > same) findList.lastChild.remove();
    rows.slice(same).forEach(function (r) {
      var button = entry(r.title, r.sub, r.act);
      if (r.o) button.dataset.icon = trailIcon(r.o.p[1]);
    });
    if (!late) findList.scrollTop = 0;
    drawn = { text: text, rows: rows };
    var known = AREAS ? AREAS.filter(function (a) { return Array.isArray(lists[a.id]); }).length : 0, rest = AREAS && known < AREAS.length;
    if (!cells && !pausing && (!n || found.length === n && found.every(function (o) { return o.s >= 30; })) && !loading && !c && !legacyNames && step === 4 && text.length > 2 && askedAll !== text) {
      askedAll = text;                       // also when only the middle of a word fits ("Bryan Mountain" for "Ryan Mountain"); once for a text: with no signal it must not ask for ever
      loadNames(false, true);
      loading = busy();
    }
    var outside = !cells && !c && !n && query && query.ends && query.states.length &&
      !AREAS.some(function (a) { return (a.states || []).some(function (code) { return query.states.indexOf(code) >= 0; }); });
    if (!cells && !c && rest && !loading && !outside && !pausing) {
      var farther = entry('Look farther out', 'Search more mapped areas for roads, trails and creeks. ' + known + ' of ' + AREAS.length + ' areas loaded.', function () {
        farOut = true;
        loadNames(true);
        search();
        $('find-close').focus();            // the button just pressed is gone; not the box, or a phone's keyboard comes up
      });
      farther.className = 'find-farther';
      farther.dataset.icon = 'search';
    }
    findNote.textContent = cells && !c ? (directoryRequest ? 'Loading places…' : 'The full list did not load. Check your signal and try again.')
      : outside ? 'There is no Trailcheat map there yet.'
      : n && loading ? n + ' so far. Loading more names…'
      : n ? n + (n === 1 ? ' result' : n >= 40 ? ' results or more: keep typing to narrow it' : ' results')
      : loading ? 'Loading the lists of names…'
      : pausing ? 'Looking for other ways to read this…'
      : unclear ? NOT_READ
      : c ? 'Those coordinates are outside this map.'
      : lost.has('all') ? 'The full name index did not load. Reopen Search to try again.'
      : missed ? missed
      : rest ? 'Nothing by that name in the areas looked through so far. Try part of the name, or look farther out.'
      : 'No match in the mapped areas. There may be no Trailcheat map there yet.';
    if (!cells && !loading && !c && n && lost.has('all')) findNote.textContent += '. Some names did not load. Reopen Search to try again.';
    if (!cells && !loading && !c && quickFailed) findNote.textContent = findNote.textContent.replace(/\.?$/, '. Some names did not load. Reopen Search to try again.');
    if (told && n && !loading) findNote.textContent = 'Showing ' + told + ' for \u201c' + text + '\u201d. ' + findNote.textContent;
    if (!cells && !loading && !c && hikesLost) findNote.textContent = findNote.textContent.replace(/\.$/, '') + '. The list of hikes and riding places with permits did not load.';
  }
  function leaveKnown() {
    knownCenter = null;
    $('find-known').setAttribute('aria-pressed', 'false');
  }
  function showFind(on, listFirst) {
    cancelPlaceLookup();
    leaveKnown();
    if (on && spot) spot.remove();
    find.hidden = !on;
    $('area-open').setAttribute('aria-expanded', String(on));
    findOpen.setAttribute('aria-expanded', String(on));
    clearTimeout(typingTimer);
    typingTimer = null;
    clearTimeout(restTimer);
    step = 0;                                 // each opening asks again for what did not come, and for the areas now nearest
    if (!on) return;
    directoryRetryAfter = 0;
    askedAll = '';
    lost.clear();
    if (!AREAS && ready) loadAreas();
    quickAgain();
    quickNames();
    search();
    if (listFirst) {                          // the list, not a phone's keyboard over it
      var first = findList.querySelector('button');
      (first || $('find-close')).focus();
      return;
    }
    findBox.focus();
    findBox.select();
  }
  document.addEventListener('bcm:airports', function () { if (!find.hidden && findBox.value.trim()) search(true); });
  function openKnown() {
    if (knownCenter) {
      leaveKnown();
      search();
      return;
    }
    clearTimeout(typingTimer);
    clearTimeout(restTimer);
    typingTimer = null;
    step = 0;
    findBox.value = '';
    knownCenter = map.getCenter();
    $('find-known').setAttribute('aria-pressed', 'true');
    $('find-known').focus();
    showKnown();
    var scope = { boxes: [[knownCenter.lng - 1.2, knownCenter.lat - 0.8, knownCenter.lng + 1.2, knownCenter.lat + 0.8]] };
    if (window.BCM.permits && !window.BCM.permits.ready(scope)) window.BCM.permits.load(scope).catch(function () {
      if (knownCenter) findNote.textContent += ' Rules did not load. Check before you go.';
    });
  }
  $('find-known').addEventListener('click', openKnown);
  $('tool-known').addEventListener('click', function () {
    window.BCM.tools(false);
    showFind(true, true);
    openKnown();
  });
  findOpen.addEventListener('click', function () { showFind(find.hidden); });
  $('area-open').addEventListener('click', function () { findBox.value = ''; showFind(find.hidden, true); });
  $('find-close').addEventListener('click', function () { showFind(false); findOpen.focus(); });
  findBox.addEventListener('input', function () {
    leaveKnown();
    clearTimeout(typingTimer);
    typingTimer = null;
    if (!findBox.value.trim()) return search();
    findList.inert = true;                      // the rows still belong to the letters before: no tap on them
    typingTimer = setTimeout(function () {
      typingTimer = null;
      search();
    }, 120);
  });
  findBox.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' || e.isComposing || !findBox.value.trim()) return;
    e.preventDefault();                       // the same press must not go on to the button of the popup it opens
    if (typingTimer || !drawn.rows.length && paused !== findBox.value.trim()) { clearTimeout(typingTimer); typingTimer = null; paused = findBox.value.trim(); search(); }
    var first = findList.querySelector('button:not(.find-farther)');
    if (first) first.click();
  });
  find.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { showFind(false); findOpen.focus(); }
  });

  // ---- For js/tools.js (measure, GPX, presets) -------------------------------
  var limits = {};
  window.BCM = {
    BY_NAME: BY_NAME, units: units, bare: bare, indexAreas: indexAreas, completeDirectory: completeDirectory, readJSON: readJSON,
    ski: SKI.map(function (s) {
      var p = SHEETS.filter(function (x) { return x.set === 'ski-v1' && x.name.indexOf(s.name) === 0; })[0];
      return { id: s.id, name: s.name, resort: s.resort, at: s.at, box: s.box, closed: s.closed, snotel: s.snotel, zone: s.zone, station: s.station, report: s.report, pdf: p && RELEASE + p.set + '/' + p.file, mb: p && p.mb };
    }),
    backcountry: BACKCOUNTRY, winter: winter, winterSays: winterSays, winterText: winterText, winterBar: winterBar,
    // Are this ski area's runs drawn on this map? Not where the site has no map area yet: there only its badge and its 3D map are.
    skiDrawn: function (s) {
      var mid = { lng: (s.box[0] + s.box[2]) / 2, lat: (s.box[1] + s.box[3]) / 2 };
      return !!AREAS && atPoint(mid).some(function (a) { return under(a, mid) && a.files.indexOf('ski_runs') >= 0; });
    },
    width50: VEHICLES.width50, drawn: groupLayers, cellLevel: cellLevel, ask: ask, sample: function (key) { return sampleLine(S(key)); },
    applyBase: function () { if (ready) applyBase(); },      // js/stand.js: as it starts and ends
    embed: EMBED, busy: false, actions: [], bars: {}, lines: {}, addMark: addMark, flatBounds: flatBounds, firstOverlay: firstOverlay,
    src: src, held: function (name) { return held[name] && held[name].features; },
    sectionNotice: sectionNotice,
    who: WHO, copied: copied, snowFrom: snowFrom, SNOW_CHECK: SNOW_CHECK, VIA: VIA, doubted: VEHICLES.doubted, doubtWords: doubtWords, RUBICON: RUBICON, isRubicon: isRubicon,        // js/files.js
    directoryPending: function () { return !AREAS || !!cells; },
    // The American states a spot lies in, or that these lines come through (js/permits.js). In a square on a border the line between the states decides
    // (layers/borders.json, tools/build_borders.py); within about 400 m of it, or while that file is not here, each state counts.
    statesAt: function (at) { return this.statesAlong([[at]]); },
    statesAlong: function (lines) {
      var near = 0.0036, seen = {}, borders = window.BCM.borders || {};
      function around(line) {
        var b = [Infinity, Infinity, -Infinity, -Infinity];
        line.forEach(function (q) { b = [Math.min(b[0], q[0]), Math.min(b[1], q[1]), Math.max(b[2], q[0]), Math.max(b[3], q[1])]; });
        return b;
      }
      function clip(a, b, box) {                 // the part of a piece that lies in a square, or null
        var from = 0, to = 1, dx = b[0] - a[0], dy = b[1] - a[1];
        var all = [[-dx, a[0] - box[0]], [dx, box[2] - a[0]], [-dy, a[1] - box[1]], [dy, box[3] - a[1]]].every(function (e) {
          if (!e[0]) return e[1] >= 0;
          if (e[0] < 0) from = Math.max(from, e[1] / e[0]); else to = Math.min(to, e[1] / e[0]);
          return from <= to;
        });
        return all ? [[a[0] + from * dx, a[1] + from * dy], [a[0] + to * dx, a[1] + to * dy], to === 1] : null;      // third: does it end in the square?
      }
      function inside(rings, q) {
        var odd = false;
        rings.forEach(function (r) {
          for (var i = 2; i < r.length; i += 2) if ((r[i - 1] > q[1]) !== (r[i + 1] > q[1]) && r[i - 2] + (q[1] - r[i - 1]) * (r[i] - r[i - 2]) / (r[i + 1] - r[i - 1]) > q[0]) odd = !odd;
        });
        return odd;
      }
      function off(q, a, b, k) {                 // how far a point is from a piece, in degrees of latitude
        var ax = (a[0] - q[0]) * k, ay = a[1] - q[1], dx = (b[0] - a[0]) * k, dy = b[1] - a[1], t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy || 1)));
        return Math.hypot(ax + t * dx, ay + t * dy);
      }
      function side(a, b, q) { return (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]); }
      function close(edges, piece, k) {          // does a piece come near one of these edges, or cross it?
        var p = [piece[0], piece[1]], w = near / k, b = around(p);
        return edges.some(function (e) {
          var c = e[0], d = e[1];
          if (Math.max(c[0], d[0]) < b[0] - w || Math.min(c[0], d[0]) > b[2] + w || Math.max(c[1], d[1]) < b[1] - near || Math.min(c[1], d[1]) > b[3] + near) return false;
          return Math.min(off(c, p[0], p[1], k), off(d, p[0], p[1], k), off(p[0], c, d, k), off(p[1], c, d, k)) < near ||
            side(p[0], p[1], c) * side(p[0], p[1], d) < 0 && side(c, d, p[0]) * side(c, d, p[1]) < 0;
        });
      }
      lines.forEach(function (line) {
        if (!line.length) return;
        var b = around(line), k = Math.cos((b[1] + b[3]) / 2 * Math.PI / 180), w = near / k;
        (AREAS || []).forEach(function (a) {
          if (a.country && a.country !== 'United States' || a.box[0] > b[2] || a.box[2] <= b[0] || a.box[1] > b[3] || a.box[3] <= b[1]) return;
          var all = a.states || [], left = all.filter(function (c) { return !seen[c]; }), rings = borders[a.id], edges = {}, was = false, came = false;
          for (var i = 0; left.length && i < Math.max(1, line.length - 1); i++) {
            var p = clip(line[i], line[i + 1] || line[i], a.box);
            if (p) {
              came = true;
              left = left.filter(function (c) {
                if (rings && rings[c]) {
                  // In or out is asked once, where the line comes into the square: it changes only at the border, and that is near.
                  if (!edges[c]) edges[c] = [].concat.apply([], rings[c].map(function (r) {
                    var out = [];
                    for (var n = 2; n < r.length; n += 2) if (Math.max(r[n - 2], r[n]) >= b[0] - w && Math.min(r[n - 2], r[n]) <= b[2] + w && Math.max(r[n - 1], r[n + 1]) >= b[1] - near && Math.min(r[n - 1], r[n + 1]) <= b[3] + near) out.push([[r[n - 2], r[n - 1]], [r[n], r[n + 1]]]);
                    return out;
                  }));
                  if (!(!was && inside(rings[c], p[0])) && !close(edges[c], p, k)) return true;
                }
                seen[c] = 1;
                return false;
              });
            }
            was = !!p && p[2];                     // out again: the next piece comes in anew
          }
          if (came && !all.some(function (c) { return seen[c]; })) all.forEach(function (c) { seen[c] = 1; });
        });
      });
      return Object.keys(seen).map(function (c) { return { code: c, name: stateNames[c] || c }; });
    },
    // Is this layer's file here for the area at a spot? false: nobody can say what is there. An area without such a file, or outside the United States, has none to wait for.
    loaded: function (name, at) {
      if (cellUnknown(at)) return false;
      return !!AREAS && atPoint(at).every(function (a) { return !under(a, at) || (a.country && a.country !== 'United States') || a.files.indexOf(name) < 0 || got[a.id + '/' + name] === 'here'; });
    },
    arrival: arrival, american: american,
    // js/files.js: may a line of this layer go on past this end? 'waiting': into an area whose file is not here; 'off': past the last area.
    edge: function (name, at) {
      var off = false, waiting = false, d = 0.004;      // about a quarter mile
      [[0, 0], [d, 0], [-d, 0], [0, d], [0, -d]].forEach(function (s) {
        var point = { lng: at[0] + s[0], lat: at[1] + s[1] };
        if (cellUnknown(point)) waiting = true;
        var on = atPoint(point).filter(function (a) { return under(a, point); });
        if (!on.length) off = true;
        if (on.some(function (a) { return a.files.indexOf(name) >= 0 && got[a.id + '/' + name] !== 'here'; })) waiting = true;
      });
      return waiting ? 'waiting' : off ? 'off' : '';
    },
    letGo: function (name) { var g = groupOf(name); if (g && !g.on) delete wanted[name]; },
    // Several tools may thin out the same layer (the ski card, "What are you driving?"): each keeps its own condition, and all of them hold.
    limit: function (who, id, extra) {
      if (!map.getLayer(id)) return;
      var l = limits[id] || (limits[id] = { base: map.getFilter(id) || null, by: {} });
      l.by[who] = extra;
      var parts = [l.base].concat(Object.keys(l.by).map(function (k) { return l.by[k]; })).filter(Boolean);
      var want = parts.length > 1 ? ['all'].concat(parts) : parts[0] || null;
      if (JSON.stringify(want) !== JSON.stringify(map.getFilter(id) || null)) map.setFilter(id, want);
    },
    find: showFind, pick: null,               // js/plan.js: a place found by Search goes to the trip
    // One bar at the bottom at a time. The way back and a trip being planned are only put aside, and come back when the other bar closes.
    only: function (id) {
      var bars = this.bars;
      Object.keys(bars).forEach(function (k) { if (k !== id) bars[k].hide(); });
      if (!id) Object.keys(bars).forEach(function (k) { if (bars[k].back) bars[k].back(); });
    },
    map: map, geo: geo, fix: function () { return hasFix && pinFix || null; }, groups: GROUPS, badge: badge, font: FONT, toast: showToast, measuring: false,
    marks: function () { return marks.slice(); },
    fill: fill, inArea: inArea, regionAt: regionAt, goAirport: goAirport, toRegion: toRegion, unitsFor: unitsFor, region: function () { return region; }, swiss: swiss,
    topoTile: function () { return region.id === 'CH' ? SWISS.replace('{layer}', SWISS_BASE.chtopo[0]) : region.id === 'ON' ? ON_BASE.ontopo[0] : map.getStyle().sources.topo.tiles[0]; },
    // Opening the planner can beat the shared link's first idle event.
    closeSpot: function () { sharedDismissed = true; if (spot) spot.remove(); },
    spotAt: function () { return spot && spot.isOpen() ? spot.getLngLat() : null; },
    setGroup: function (id, on) {
      var g = GROUPS.filter(function (x) { return x.id === id; })[0];
      if (!g) return;
      g.on = on;
      store.set('layer:' + id, on ? '1' : '0');
      $('sw-' + id).checked = on;
      if (ready) setGroup(id, on);         // otherwise the load handler applies it
    }
  };

  // A link someone shared: open the map at that spot and say what is there.
  var at = /^#at=(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)$/.exec(window.location.hash);
  if (at && inArea({ lat: +at[1], lng: +at[2] })) {
    var shared = new maplibregl.LngLat(+at[2], +at[1]);
    toRegion(shared);
    map.jumpTo({ center: shared, zoom: 14 });
    var told = false;
    var first = '', tell = function () { if (!told && !spot && !sharedDismissed) { first = words(); coords(shared); mine = spot; } told = true; };
    map.once('idle', tell);
    setTimeout(tell, 6000);                    // slow map pictures must not hold it up
    // The land, wilderness and trails can arrive after that, one by one: while the visitor leaves the map and the popup alone, the
    // popup is written again when there is more to say (a warning such as "Military land" or "No motor vehicles" must not be missing).
    var tries = 0, words = function () { var w = whatIs({ lngLat: shared, point: map.project(shared) }); return w ? w.textContent : ''; };
    var stopFill = function () { mine = null; map.off('idle', fillIn); map.off('movestart', moved); };
    var moved = function (e) { if (e.originalEvent) stopFill(); };
    var fillIn = function () {
      if (!told) return;
      var box = mine && mine.getElement && mine.getElement();
      if (!box || spot !== mine || tries++ > 40 || box.querySelector('details[open]')) { stopFill(); return; }
      var now = words();
      if (!now || now === first) return;
      first = now;
      coords(shared);
      mine = spot;
    };
    map.on('idle', fillIn);
    map.on('movestart', moved);
  }

  // The map opens where the visitor is (the owner's ask, 25 Dec 2026): the browser asks them first, and the position stays on
  // the device. A link to a spot or a place wins. Without a position it stays on Granite, and it never pulls the map away
  // from someone who has started to look around.
  if (!/^#(at|go|trip)=/.test(window.location.hash) && 'geolocation' in navigator) {
    var from = map.getCenter(), tries = 0;
    var zoomed = map.getZoom();
    map.on('moveend', function (e) {
      if (e.geolocateSource || !opening || hasFix) return;
      if (map.getCenter().distanceTo(from) > 1 || Math.abs(map.getZoom() - zoomed) > 0.05) { opening = false; stopTracking(); }
    });
    (function start() {
      if (map.getCenter().distanceTo(from) > 1 || following) return;       // moved already, or asked for by hand
      if (!geo._setup) { if (tries++ < 50) setTimeout(start, 200); return; }      // the control asks the browser first (MapLibre is pinned)
      opening = true;
      geo.trigger();
    })();
  }

  // ---- Small messages --------------------------------------------------------
  var toastTimer;
  function showToast(text, warn) {
    var t = document.getElementById('toast');
    if (!t) return;
    t.textContent = text;
    t.classList.toggle('warn', !!warn);
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { t.hidden = true; }, 8000);
  }
})();
