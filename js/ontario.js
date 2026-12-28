/* Trailcheat: Ontario, Canada. Loaded before js/map.js. Where the province is (its border with the United States runs through the middle of map squares, so a
   plain box will not do), and the words for its records (tools/ontario.py): who recorded a trail, which uses are on record, which pass is asked for.
   Nothing here says that a way is open or that a use is allowed: it says what the record says. The rules were read on the pages linked beside them. */
window.ONTARIO = (function () {
  'use strict';
  var READ = 'December 27, 2026';
  // The province's own outline (Land Information Ontario), thinned to about 400 m along the United States, 800 m along the Ottawa River and coarser elsewhere
  var EDGE = [
    [-95.153,49.384],[-95.129,49.37],[-95.058,49.353],[-95.014,49.356],[-94.989,49.369],[-94.957,49.37],[-94.854,49.324],[-94.816,49.321],[-94.826,49.294],[-94.797,49.214],[-94.798,49.198],
    [-94.773,49.121],[-94.75,49.099],[-94.683,48.884],[-94.684,48.872],[-94.692,48.869],[-94.693,48.853],[-94.686,48.84],[-94.702,48.832],[-94.704,48.824],[-94.695,48.809],[-94.691,48.778],
    [-94.652,48.756],[-94.641,48.741],[-94.619,48.737],[-94.588,48.718],[-94.549,48.715],[-94.533,48.701],[-94.452,48.692],[-94.416,48.711],[-94.384,48.712],[-94.343,48.703],[-94.309,48.71],
    [-94.261,48.697],[-94.251,48.684],[-94.255,48.661],[-94.224,48.649],[-94.007,48.643],[-93.953,48.634],[-93.844,48.63],[-93.833,48.626],[-93.806,48.58],[-93.811,48.541],[-93.819,48.531],
    [-93.788,48.516],[-93.659,48.516],[-93.643,48.519],[-93.628,48.532],[-93.612,48.522],[-93.59,48.53],[-93.543,48.53],[-93.467,48.546],[-93.458,48.56],[-93.465,48.592],[-93.44,48.594],
    [-93.406,48.61],[-93.395,48.604],[-93.371,48.606],[-93.362,48.614],[-93.353,48.613],[-93.349,48.626],[-93.255,48.643],[-93.208,48.643],[-93.178,48.623],[-93.09,48.628],[-92.985,48.624],
    [-92.955,48.632],[-92.95,48.63],[-92.95,48.608],[-92.93,48.607],[-92.728,48.539],[-92.658,48.546],[-92.635,48.543],[-92.626,48.518],[-92.632,48.507],[-92.627,48.503],[-92.699,48.495],
    [-92.713,48.463],[-92.688,48.444],[-92.656,48.436],[-92.507,48.448],[-92.475,48.419],[-92.456,48.414],[-92.456,48.401],[-92.477,48.372],[-92.47,48.352],[-92.437,48.309],[-92.416,48.295],
    [-92.37,48.22],[-92.337,48.236],[-92.27,48.248],[-92.295,48.271],[-92.301,48.288],[-92.295,48.306],[-92.306,48.316],[-92.304,48.323],[-92.295,48.324],[-92.289,48.343],[-92.263,48.355],
    [-92.217,48.345],[-92.207,48.346],[-92.204,48.352],[-92.179,48.352],[-92.177,48.357],[-92.145,48.366],[-92.144,48.356],[-92.084,48.354],[-92.055,48.359],[-92.045,48.346],
    [-92.047,48.335],[-92.031,48.326],[-92,48.321],[-92.013,48.297],[-92.007,48.265],[-91.989,48.26],[-91.976,48.244],[-91.97,48.254],[-91.954,48.252],[-91.948,48.246],[-91.958,48.244],
    [-91.958,48.233],[-91.893,48.238],[-91.868,48.219],[-91.864,48.207],[-91.815,48.212],[-91.791,48.203],[-91.789,48.196],[-91.756,48.206],[-91.748,48.199],[-91.742,48.199],
    [-91.742,48.205],[-91.715,48.2],[-91.71,48.193],[-91.724,48.171],[-91.705,48.171],[-91.708,48.153],[-91.698,48.142],[-91.712,48.115],[-91.682,48.123],[-91.688,48.112],[-91.665,48.107],
    [-91.652,48.114],[-91.64,48.097],[-91.559,48.109],[-91.553,48.103],[-91.569,48.094],[-91.575,48.067],[-91.575,48.049],[-91.568,48.044],[-91.488,48.068],[-91.45,48.069],[-91.439,48.05],
    [-91.43,48.049],[-91.391,48.057],[-91.371,48.07],[-91.267,48.079],[-91.137,48.149],[-91.143,48.155],[-91.082,48.181],[-91.024,48.19],[-90.977,48.22],[-90.915,48.231],[-90.886,48.246],
    [-90.875,48.238],[-90.848,48.245],[-90.839,48.24],[-90.836,48.177],[-90.825,48.177],[-90.821,48.185],[-90.804,48.178],[-90.796,48.159],[-90.778,48.164],[-90.778,48.148],[-90.798,48.137],
    [-90.782,48.136],[-90.79,48.13],[-90.769,48.117],[-90.761,48.098],[-90.752,48.091],[-90.642,48.104],[-90.58,48.124],[-90.559,48.122],[-90.556,48.117],[-90.57,48.107],[-90.557,48.096],
    [-90.487,48.099],[-90.467,48.109],[-90.438,48.099],[-90.403,48.105],[-90.374,48.091],[-90.31,48.106],[-90.289,48.099],[-90.136,48.112],[-90.023,48.085],[-90.015,48.067],[-90.009,48.069],
    [-89.998,48.058],[-89.994,48.028],[-89.953,48.011],[-89.951,48.016],[-89.935,48.016],[-89.922,47.997],[-89.897,47.988],[-89.873,47.986],[-89.847,47.993],[-89.845,48.003],[-89.831,48],
    [-89.82,48.016],[-89.75,48.024],[-89.721,48.02],[-89.724,48.014],[-89.717,48.017],[-89.717,48.01],[-89.702,48.006],[-89.673,48.012],[-89.658,48.01],[-89.651,48.004],[-89.637,48.004],
    [-89.638,48.009],[-89.618,48.011],[-89.611,48.018],[-89.608,48.007],[-89.581,47.996],[-89.489,48.015],[-89.337,47.974],[-88.679,48.244],[-88.369,48.306],[-87.481,47.965],
    [-86.607,47.617],[-85.733,47.259],[-84.86,46.889],[-84.763,46.634],[-84.557,46.461],[-84.476,46.453],[-84.445,46.489],[-84.421,46.501],[-84.396,46.499],[-84.374,46.509],[-84.342,46.508],
    [-84.276,46.493],[-84.255,46.501],[-84.226,46.534],[-84.194,46.54],[-84.178,46.527],[-84.129,46.531],[-84.111,46.504],[-84.146,46.419],[-84.139,46.372],[-84.106,46.322],[-84.119,46.315],
    [-84.115,46.268],[-84.098,46.256],[-84.108,46.241],[-84.077,46.187],[-84.006,46.149],[-84.006,46.118],[-83.976,46.102],[-83.955,46.057],[-83.904,46.06],[-83.826,46.119],[-83.76,46.103],
    [-83.655,46.122],[-83.572,46.106],[-83.434,45.998],[-83.597,45.821],[-82.519,45.339],[-82.123,43.591],[-82.424,42.998],[-82.413,42.977],[-82.417,42.967],[-82.455,42.927],[-82.47,42.887],
    [-82.468,42.856],[-82.482,42.808],[-82.467,42.762],[-82.511,42.665],[-82.51,42.638],[-82.519,42.614],[-82.591,42.55],[-82.633,42.557],[-82.662,42.541],[-82.828,42.373],[-83.019,42.329],
    [-83.08,42.309],[-83.128,42.239],[-83.134,42.175],[-83.122,42.125],[-83.15,42.041],[-83.069,41.864],[-82.68,41.677],[-82.397,41.677],[-81.246,42.208],[-80.08,42.394],[-78.935,42.828],
    [-78.906,42.9],[-78.91,42.934],[-78.933,42.956],[-78.962,42.958],[-79.02,42.995],[-79.023,43.016],[-79,43.056],[-79.007,43.066],[-79.074,43.078],[-79.058,43.107],[-79.07,43.12],
    [-79.042,43.144],[-79.053,43.174],[-79.049,43.2],[-79.057,43.21],[-79.056,43.255],[-79.07,43.262],[-79.201,43.45],[-78.69,43.631],[-76.797,43.631],[-76.439,44.094],[-76.353,44.134],
    [-76.313,44.199],[-76.245,44.204],[-76.207,44.215],[-76.164,44.24],[-76.162,44.281],[-76.131,44.296],[-76.097,44.3],[-76.046,44.332],[-76.001,44.348],[-75.97,44.343],[-75.93,44.359],
    [-75.922,44.369],[-75.913,44.368],[-75.821,44.432],[-75.808,44.472],[-75.767,44.515],[-75.505,44.705],[-75.424,44.756],[-75.414,44.772],[-75.37,44.783],[-75.344,44.809],[-75.334,44.806],
    [-75.302,44.826],[-75.307,44.837],[-75.285,44.848],[-75.228,44.868],[-75.218,44.878],[-75.14,44.897],[-75.135,44.915],[-75.105,44.92],[-75.096,44.927],[-75.065,44.93],[-75.027,44.947],
    [-75.005,44.958],[-74.993,44.978],[-74.973,44.983],[-74.908,44.984],[-74.888,45],[-74.866,45],[-74.827,45.016],[-74.801,45.015],[-74.793,45.004],[-74.763,45.006],[-74.76,44.995],
    [-74.731,44.99],[-74.702,45.003],[-74.673,45.001],[-74.654,45.019],[-74.596,45.042],[-74.566,45.047],[-74.566,45.041],[-74.531,45.052],[-74.531,45.063],[-74.509,45.078],[-74.493,45.067],
    [-74.442,45.13],[-74.377,45.154],[-74.32,45.189],[-74.472,45.303],[-74.381,45.565],[-74.439,45.575],[-74.478,45.595],[-74.529,45.592],[-74.633,45.637],[-74.725,45.628],[-74.935,45.645],
    [-75.011,45.601],[-75.117,45.578],[-75.241,45.586],[-75.343,45.537],[-75.479,45.513],[-75.578,45.474],[-75.684,45.459],[-75.71,45.423],[-75.757,45.412],[-75.815,45.373],[-75.869,45.384],
    [-75.974,45.476],[-76.092,45.517],[-76.21,45.517],[-76.233,45.508],[-76.243,45.469],[-76.364,45.458],[-76.499,45.517],[-76.607,45.532],[-76.659,45.559],[-76.675,45.585],[-76.67,45.625],
    [-76.713,45.664],[-76.689,45.681],[-76.692,45.71],[-76.769,45.734],[-76.781,45.784],[-76.766,45.808],[-76.764,45.85],[-76.783,45.874],[-76.85,45.894],[-76.927,45.894],[-76.923,45.871],
    [-76.901,45.851],[-76.929,45.848],[-76.912,45.805],[-76.939,45.788],[-76.988,45.787],[-77.018,45.807],[-77.052,45.81],[-77.072,45.831],[-77.193,45.866],[-77.237,45.922],[-77.277,45.949],
    [-77.28,46.016],[-77.573,46.162],[-77.665,46.195],[-77.68,46.198],[-77.696,46.183],[-77.795,46.197],[-77.994,46.249],[-78.066,46.247],[-78.144,46.276],[-78.255,46.276],[-78.313,46.253],
    [-78.39,46.292],[-78.501,46.294],[-78.598,46.319],[-78.71,46.324],[-78.727,46.344],[-78.73,46.385],[-78.888,46.459],[-78.987,46.545],[-79.016,46.632],[-79.093,46.688],[-79.165,46.82],
    [-79.229,46.846],[-79.317,46.935],[-79.349,47.009],[-79.436,47.087],[-79.446,47.124],[-79.426,47.25],[-79.57,47.397],[-79.586,47.432],[-79.553,47.512],[-79.511,47.539],[-79.518,47.601],
    [-79.516,51.46],[-79.735,51.371],[-79.687,51.28],[-79.801,51.157],[-80.385,51.339],[-80.689,51.846],[-81.08,52.058],[-81.385,52.116],[-81.546,52.443],[-82.262,52.945],[-82.281,53.117],
    [-82.113,53.268],[-82.216,53.588],[-82.126,53.82],[-82.437,54.255],[-82.198,54.804],[-82.253,55.109],[-82.352,55.157],[-82.311,55.054],[-82.68,55.18],[-82.803,55.128],[-82.959,55.222],
    [-83.697,55.264],[-83.631,55.212],[-83.886,55.295],[-85.043,55.274],[-85.903,55.655],[-87.431,55.999],[-87.63,56.096],[-87.973,56.462],[-88.647,56.689],[-88.883,56.859],[-90.512,55.905],
    [-93.656,53.738],[-95.154,52.842]];
  function inside(c) {
    var x = c.lng, y = c.lat, odd = false;
    for (var i = 0, j = EDGE.length - 1; i < EDGE.length; j = i++) {
      var a = EDGE[i], b = EDGE[j];
      if ((a[1] > y) !== (b[1] > y) && x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]) odd = !odd;
    }
    return odd;
  }
  var FIRE = 'https://www.ontario.ca/page/outdoor-fire-restrictions', CROWN = 'https://www.ontario.ca/page/recreational-activities-on-crown-land', ROAD = 'https://www.ontario.ca/laws/regulation/030316';
  // "park" of a trail (permit() in tools/ontario.py): [words, link, what the link says]
  var PASSES = {
    ganaraska: ['Everybody needs a day pass or a membership of the Ganaraska Forest. Motor vehicles need the motorized pass and may use the West and East Forest only, never the Central Forest. They are let in from May 1 to November 30.', 'https://grca.on.ca/Forest-Trails', 'Ganaraska Forest'],
    northumberland: ['Motor vehicles are kept out from November 1 to May 15. Riders need a membership of one of the county\u2019s partner clubs.', 'https://www.northumberland.ca/en/discovering-and-exploring/county-forest-trails-and-recreation.aspx', 'Northumberland County Forest'],
    eota: ['The Eastern Ontario Trails Alliance runs this trail and sells its own passes for ATVs and dirt bikes, horses, bicycles, skiing and dog sleds. It does not list one for side-by-sides: ask first.', 'https://www.thetrail.ca/passes/', 'Eastern Ontario Trails Alliance'],
    ovrt: ['Every ATV and side-by-side rider needs a permit of the Ontario Federation of ATV Clubs, with the Renfrew County or the Ottawa Valley ATV club. In Renfrew County ATVs are let on from May 1 to November 30.', 'https://www.ottawavalleytrail.com/faq-s', 'Ottawa Valley Recreational Trail'],
    ovrtlanark: ['Riders need a permit on all sections. Lanark County sets its own opening day each spring: look at its site.', 'https://www.ottawavalleytrail.com/faq-s', 'Ottawa Valley Recreational Trail'],
    vrt: ['Only licensed and insured ATVs with a trail permit (Kawartha ATV Association and others), never between Logie Street and Thunderbridge Road in Lindsay, and not in winter or early spring. The city gives no first and last day: this map counts December 1 to April 30. Side-by-sides only north of Northline Road.', 'https://www.kawarthalakes.ca/explore-play/trails-and-forest-tracts/trails/victoria-rail-trail-vrt/', 'City of Kawartha Lakes'],
    bruce: ['ATVs need a permit of the Huron Shores or the South Bruce Peninsula ATV Club, and off-road motorcycles one of the Ontario Federation of Trail Riders. The county\u2019s page gives no season and no word on side-by-sides: ask first.', 'https://brucecounty.on.ca/services/transportation-and-environmental-services/bruce-county-trails', 'Bruce County'],
    seguin: ['ATVs must have a plate and insurance. On the Seguin Trail they are not let on from December 1 to March 31. The trail association\u2019s page does not say whether side-by-sides may use it: ask first.', 'https://parktoparktrail.org/trail-faq', 'Park to Park Trail Association'],
    renfrew: ['The county asks a permit for every ATV and off-road vehicle on this trail (By-law 139-24), sold by the Ontario Federation of ATV Clubs. Its page gives no season.', 'https://www.countyofrenfrew.on.ca/living-here/outdoors/trails/', 'County of Renfrew'],
    haliburton: ['Haliburton Forest is private land. Adults need its day or season permit, also to walk; bicycles and cars need the dearer Full Access permit. On foot and by bicycle about April to mid-October, cars from the Victoria Day weekend in May to mid-October, with a deposit for the gate key. These permits do not cover ATVs, side-by-sides or dirt bikes.', 'https://www.haliburtonforest.com/book-online/book-property-day-pass/', 'Haliburton Forest'],
    pukaskwa: ['Pukaskwa National Park charges a daily entry fee. The Coastal Trail also needs a reserved backcountry permit and a safety talk with the park before you start. It is open from May 15 to October 14, weather permitting.', 'https://parks.canada.ca/pn-np/on/pukaskwa/activ/experience/arriere-back', 'Parks Canada'],
    grey: ['ATVs are let on part of this rail trail only. For 2024 the county gave May 1 to November 30, or until snow covers it, and this map counts those days every year. Its pages do not agree on side-by-sides. Ask the Dufferin Grey ATV Club about the section and the permit first.', 'https://grey.ca/node/3991', 'Grey County', 'December 28, 2026'],
    stwilliams: ['The management plan of 2005 lets motor vehicles under 300 kg on authorized trails only, and none that are heavier. Many side-by-sides weigh more. No camping and no open fires.', 'https://files.ontario.ca/environment-and-energy/parks-and-protected-areas/mnr00_bcr0234.pdf', 'St. Williams Conservation Reserve plan', 'December 28, 2026'],
    halton: ['Conservation Halton charges entry at its parks and asks visitors to book online ahead.', 'https://www.conservationhalton.ca/park-fees-membership-rates/', 'Conservation Halton', 'December 28, 2026'],
    hamilton: ['The Hamilton Conservation Authority charges at the gate or for parking at many of its areas, such as Dundas Valley, Spencer Gorge and Christie Lake.', 'https://conservationhamilton.ca/admissions-fees/', 'Hamilton Conservation Authority', 'December 28, 2026'],
    gbislands: ['The park is on islands: you can only get there by boat. Parks Canada charges a daily entry fee.', 'https://parks.canada.ca/pn-np/on/georg/visit', 'Georgian Bay Islands National Park', 'December 28, 2026'],
    ask: ['The record does not say which pass or season holds here. Ask who runs the trail before you ride.', 'https://ofatv.org/', 'Ontario Federation of ATV Clubs'],
    club: ['A riding club runs this trail. Clubs usually ask for a membership or a permit: ask the club before you ride. Many clubs belong to the Ontario Federation of ATV Clubs.', 'https://ofatv.org/', 'Ontario Federation of ATV Clubs'],
    provpark: ['A provincial park trail. An operating park asks for a daily vehicle permit. At many parks you book it up to five days ahead, and they can fill up.', 'https://www.ontarioparks.ca/dayuse', 'Ontario Parks']
  };
  // What a park's own page says of one trail: [name, label, words, link]
  var STAY = 'To stay the night you reserve a campsite on the trail for each night. The reservation letter is the camping permit.', BACK = 'https://www.ontarioparks.ca/park/algonquin/backcountry/camping';
  var TIPS = [[/^Highland Backpacking Trail/, 'Detour', 'The bridge at Provoking Falls is closed and has been removed. A posted re-route adds about 2.5 km. The line here may still show the old way.', 'https://www.ontarioparks.ca/park/algonquin/alerts'],
    [/^(Highland|Western Uplands) Backpacking Trail/, 'Overnight', STAY, BACK]];
  // The lines of a popup, also for js/files.js: [label, words, link, link's words]
  var ORV = ['What riders need', 'An off-road vehicle has to be registered, plated and insured, except in areas that Ontario exempts, such as the far north. Drivers and passengers wear an approved motorcycle helmet, on the road and off it. Off the road a driver is at least 12, unless an adult watches over them or they are on the owner’s land. On a road: at least 16, with a license. Read December 28, 2026.', 'https://www.ontario.ca/page/driving-road-vehicle-orv', 'Ontario’s rules for off-road vehicles'];
  function lines(source, p) {
    var out = [], pass = PASSES[/Pukaskwa/.test(p.also || '') ? 'pukaskwa' : p.park], uses = (p.uses || '').split(', ').filter(Boolean);
    if (source === 'site') return [['Pass or permit', pass[0] + ' Read ' + (pass[3] || READ) + '.', pass[1], pass[2]]];
    if (source === 'roads_added') {
      out.push(['Status', p.mnr === 'private' ? 'The ministry lists this road as private' : p.kind === 'closed' ? (p.src === 'ONM' ? 'The ministry lists this road as closed' : 'Marked closed to motor vehicles in OpenStreetMap') : p.kind === 'unclear' && !/restricted/.test(p.mnr || '') ? 'On the ministry\u2019s list, but recorded as cut off' : p.kind === 'unclear' ? 'The ministry lists limits on this road: it does not say here which. Read the signs' : p.kind === 'main' ? 'Main road' :
        p.src === 'ONM' ? 'On the ministry\u2019s list of resource roads, with no closure in our copy' : 'Road or track. Whether you may drive it is not on record']);
      var also = /; (.*)$/.exec(p.mnr || '');
      if (also || /^(a crossing|not passable)/.test(p.mnr || '')) out.push(['Condition', 'The record says: ' + (also ? also[1] : p.mnr)]);
      if (p.kind !== 'main') out.push(['Riding', 'Ontario Regulation 316/03 says which provincial highways ATVs and side-by-sides may use, and what driver and vehicle need. On a municipality\u2019s roads it takes a by-law, or a place on the list of Regulation 8/03, and a by-law can still limit it. Ask the municipality.', ROAD, 'Regulation 316/03']);
    } else {
      if (p.src === 'ONT') out.push(['Uses on record', uses.join(', ').replace(' (ATV)', '') || 'none']);
      else out.push(['Use', p.motor ? 'OpenStreetMap marks it for ' + (p.use === 'ATV trail' ? 'ATVs' : 'motorcycles') + ': no agency record here confirms it' : 'Path in OpenStreetMap. No agency record of its use here']);
      if (p.motor && p.use === 'ATV trail') out.push(['UTVs', 'not listed for a UTV over 50 inches: ask. The record does not name side-by-sides.']);      // the words of js/vehicles.js
      else if (p.motor && p.src === 'ONT') out.push(['Side-by-sides', 'Not named in the record: ask about width and rules first.']);
      else if (!p.motor && p.src === 'ONT') out.push(['Motor vehicles', 'None on record for this trail.']);
      if (p.onroad) out.push(['Roads', 'Part of this trail runs along roads: traffic rules hold there.']);
      if (/Closed/.test(p.note || '')) out.push(['Motor season', p.note.replace(/^.*?(Closed .*)$/, '$1').replace('Closed', 'Closed to motor vehicles') + ', every year']);
      if (p.org) out.push(['Run by', p.org + (p.web ? ' (' + p.web + ')' : '')]);
    }
    if (source === 'roads_added' ? p.kind !== 'main' : p.motor) out.push(ORV);
    if (p.also) out.push(['Also called', p.also]);
    if (p.line === 'osm') out.push(['Drawn along', 'the OpenStreetMap line of this trail: the agency\u2019s own line runs up to 250 m beside it']);
    if (source === 'trails') TIPS.forEach(function (t) { if (t[0].test(p.name || '')) out.push([t[1], t[2] + ' Read ' + READ + '.', t[3], 'Algonquin Park']); });
    if (pass) out.push(['Pass or permit', pass[0] + (p.park === 'ask' ? '' : ' Read ' + (pass[3] || READ) + '.'), pass[1], pass[2]]);
    out.push(['Note', 'This map does not know what is closed today. Signs decide.']);
    return out;
  }
  // Ground whose owner the records leave out, read on the owner's own page: [name, owner, words, link], December 28, 2026
  var KNOWN = [[/^Cheltenham Badlands/, 'Ontario Heritage Trust', 'Only with a reservation, for 90 minutes. The site was open from May 9 to November 8 in 2026 and opens again in May 2027. Stay on the boardwalk and the trails: nobody may walk on the red ground itself.', 'https://www.heritagetrust.on.ca/properties/cheltenham-badlands'],
    [/^Royal Botanical Gardens/, 'Royal Botanical Gardens', 'The trails are free, parking is not. Open daily from 8 a.m. to dusk. No bicycles. Dogs on a leash.', 'https://www.rbg.ca/gardens-trails/by-attraction/trails/']];
  function land(p) {
    var k = p.kind, out = [];
    if (k === 'No data') return [['Note', 'This map has no Ontario records here: it is in another country or province, or on its waters.']];
    var known = /^Nature reserve or forest/.test(k) && KNOWN.filter(function (x) { return x[0].test(p.name || ''); })[0];
    out.push(['Land', known ? 'Land of the ' + known[1] : k === 'Crown land' ? 'Crown land: public land of the province' : k]);
    if (k === 'Crown land') {
      out.push(['Camping', 'Free on most Crown land for up to 21 days on one site in a calendar year, then move at least 100 m. Signs can restrict it. Not on roads, trails, parking lots or boat launches.', CROWN, 'Ontario\u2019s rules']);
      out.push(['From outside Canada', 'North of the French and Mattawa Rivers most non-residents of Canada need a permit to camp, $10.57 with tax for each person and night. In green zones they may not camp.']);
      out.push(['Riding', 'Where the land is not restricted by a plan or a sign. Do not drive closed roads. Look the land up in the Crown Land Use Policy Atlas.', 'https://www.lioapplications.lrc.gov.on.ca/CLUPA/index.html', 'Policy Atlas']);
    } else if (/^Provincial park/.test(k)) out.push(['Rules', 'The rules for Crown land do not hold here. An operating park asks for a daily vehicle permit. At many parks you book it up to five days ahead, and they can fill up.', 'https://www.ontarioparks.ca/dayuse', 'Ontario Parks']);
    else if (k === 'Conservation reserve') out.push(['Rules', 'The rules for Crown land camping and riding do not hold here. Look this reserve up in the Crown Land Use Policy Atlas, or ask Ontario Parks.', 'https://www.ontario.ca/page/crown-land-use-policy-atlas', 'Policy Atlas']);
    else if (/Bruce Peninsula/.test(p.name || '')) out.push(['Parking', 'The Grotto and Cyprus Lake need a parking reservation for a time slot from May 1 to October 31, Halfway Log Dump from June 19 to September 7, and Little Cove from May 15 to September 15.', 'https://parks.canada.ca/pn-np/on/bruce/activ/emplacements-locations/parking', 'Parks Canada']);
    else if (k === 'National park') out.push(['Rules', 'Parks Canada\u2019s rules and fees: look before you go.', 'https://parks.canada.ca/', 'Parks Canada']);
    else if (k === 'First Nation land') out.push(['Access', 'The First Nation\u2019s rules apply here. Ask it before you enter, camp, hunt, fish or ride.']);
    else if (k === 'Military land') out.push(['Warning', 'Stay out unless the base says it is open, and obey what is posted.']);
    else if (known) out.push(['Rules', known[2] + ' Read December 28, 2026.', known[3], known[1]]);
    else if (/^Nature reserve or forest/.test(k)) out.push(['Rules', 'This map does not know who owns this land or whether visitors may go in. It may belong to a land trust, a nature club or a school. Read the signs and ask first.']);
    else if (/^Private reserve/.test(k)) out.push(['Pass', 'Private land of the Rideau Waterway Land Trust. Everybody needs its day or season pass. Open from May 15 to November 15, sunrise to sunset, on foot only: no motor vehicles and no bicycles. Read December 28, 2026.', 'https://rwlt.org/rock-dunder/', 'Rideau Waterway Land Trust']);
    else if (/^Conservation area/.test(k)) out.push(['Rules', 'Each has its own hours, fees and rules, and some are not open to the public: ask its owner and read the signs.']);
    if (k !== 'Military land') out.push(['Fires', 'A Restricted Fire Zone forbids open fires for a time.', FIRE, 'Fire bans now']);
    out.push(['Source', (/^(Conservation area|Nature reserve|Private reserve)/.test(k) ? 'OpenStreetMap or the province' : 'Province of Ontario') + '. Boundaries are approximate. Unshaded ground may be private.']);
    return out;
  }
  return { inside: inside, lines: lines, land: land, passes: PASSES, read: READ, crown: CROWN, fire: FIRE, road: ROAD };
})();
