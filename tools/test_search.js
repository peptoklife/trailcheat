// Ski areas in Search: "Mount" and "Mt." are one word, and a state's letters still work.   node tools/test_search.js
const fs = require('fs'), path = require('path'), src = fs.readFileSync(path.join(__dirname, '..', 'js', 'map.js'), 'utf8');
const take = name => src.match(new RegExp('\\n  function ' + name + '\\([^]*?\\n(?=  (function|var|//))'))[0];
const searchLabel = new Function(take('searchLabel') + 'return searchLabel;')();
const fourByFour = '4x4 road or trail (jeep, UTV)';
for (const [area, name, expected] of [
  ['moab', 'Elephant Hill', 'Permit required, no OHVs'],
  ['moab', 'White Rim Road', 'Permit required, no OHVs'],
  ['moab', 'Colorado River Overlook Road', 'No OHVs, check washout closure'],
  ['moab', 'Coyote Canyon', 'Permit only, no ATVs or UTVs'],
  ['moab', 'Potash Road', 'No OHVs in Canyonlands'],
  ['moab', 'Hey Joe Canyon', 'BLM closures'],
  ['hanksville', 'Behind the Reef (San Rafael Swell)', 'Ask BLM if over 52 in'],
  ['greenriverut', 'Hidden Canyon', 'Some sections closed'],
  ['moab', 'Wipe-Out Hill', '4x4 road or trail']
]) {
  const label = searchLabel(area, name, fourByFour);
  if (!label.includes(expected) || label.includes('jeep, UTV')) throw new Error('Wrong vehicle label for ' + name);
}
if (searchLabel('moab', 'Coyote Canyon', 'Hiking trail') !== 'Hiking trail' ||
    searchLabel('moab', 'White Rim Road', 'BLM route') !== 'BLM route') throw new Error('Changed unrelated result');
const hasAll = new Function(take('bare') + take('hasAll') + 'return hasAll;')();
const cases = [['Mount Shasta Ski Park', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['Mt Shasta', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['mt. shasta ski', 'Mt. Shasta Ski Park', 'California', 'CA', true],
  ['big sky mt', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, MT', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, Montana', 'Big Sky', 'Montana', 'MT', true], ['mount', 'Big Sky', 'Montana', 'MT', false], ['Mount Shasta', 'Mt. Baldy', 'California', 'CA', false]];
cases.forEach(([text, name, state, code, want]) => { if (hasAll(text, name + ' ski area resort lift skiing ' + state, code) !== want) throw new Error(text + ' / ' + name); });
if (!src.includes("hasAll(text, s.name + ' ski area")) throw new Error('the search for ski areas does not use it');
// words about skiing beside a name: the ski area goes first, not behind "Skinners, Colorado"
const beside = new Function('stateNames', 'placeQuery', take('bare') + take('besideSki') + 'return besideSki;')({ WV: 'West Virginia', UT: 'Utah', CO: 'Colorado', WA: 'Washington', NY: 'New York', VT: 'Vermont', CA: 'California' }, () => ({}));
[['snowshoe ski', 'Snowshoe Mountain', 'WV', true], ['ski hunter mountain', 'Hunter Mountain', 'NY', true], ['stratton ski resort', 'Stratton Mountain', 'VT', true], ['snowshoe', 'Snowshoe Mountain', 'WV', true], ['alta ski area', 'Alta', 'UT', true],
  ['ski cooper', 'Ski Cooper', 'CO', true], ['cooper ski', 'Ski Cooper', 'CO', true], ['snowshoe ski wv', 'Snowshoe Mountain', 'WV', true], ['snowshoe ski west virginia', 'Snowshoe Mountain', 'WV', true], ['mt. shasta ski park', 'Mt. Shasta Ski Park', 'CA', true],
  ['ski utah', 'Alta', 'UT', false], ['ski', 'Alta', 'UT', false], ['ski!', 'Alta', 'UT', false], ['mount washington', 'Crystal Mountain', 'WA', false], ['cooper', 'Ski Cooper', 'CO', false]].forEach(([text, name, state, want]) => {
  const says = beside({ name, state }, text, /\b(?:ski|skiing|resort|lifts?)\b/i.test(text));
  if (says !== want) throw new Error('ski words: ' + text + ' / ' + name);
});
console.log(`search: ${cases.length} of ${cases.length} cases right`);

// The places themselves, as Search finds them from the middle of the first map and from beside them. Lists: towns, famous places
// and every landmark (what Search has once all of it is in), and the same with the first two alone, as Search opens.
const root = path.join(__dirname, '..'), read = n => JSON.parse(fs.readFileSync(path.join(root, 'layers', n + '.json')));
const cut = (from, to) => src.slice(src.indexOf(from), src.indexOf(to));
const AREAS = read('areas'), towns = read('towns'), highlights = read('famous'), landmarks = read('names'), weights = new WeakMap(), middle = { lng: -118.4175, lat: 44.8097 };
for (const rows of Object.values(highlights)) for (const row of rows) if (row.length === 5) weights.set(row, row.pop());
// A warning in the short list has to agree with the mapped BLM sections.
const open = new Set(), closed = new Set();
for (const {properties: p} of read('moab/roads_added').features) {
  const id = p.id || p.name;
  if (p.src !== 'B' || !/^[BD][0-9]{3,4}$/.test(id)) continue;
  if (p.open) open.add(id);
  if (p.kind === 'closed') closed.add(id);
}
const mixed = src.match(/var mixedMoabRoads = new Set[(]([^]*?)[)];/)[1].match(/[BD][0-9]{3,4}/g);
if (mixed.sort().join() !== [...closed].filter(id => open.has(id)).sort().join()) throw new Error('Mixed Moab roads changed');
const S = new Function('AREAS', 'towns', 'highlights', 'landmarks', 'lists', 'map', 'destinationWeight', 'drawn',
  src.match(/var RANK = \{[^\n]+/)[0] + cut('var stateNames = {', 'var browseHead') + cut('function keepBest(', 'function byDistance(') + cut('function placeQuery(', 'function mark(') + take('skiPlace') +
  'return { placesFor, withOther, otherName, instead, skiPlace };')(AREAS, towns, highlights, landmarks, {}, { getCenter: () => middle }, weights, { rows: [] });
function look(text, at) {
  [middle.lng, middle.lat] = at || [-118.4175, 44.8097];
  let found = S.withOther(text, S.placesFor(text, false));
  if (!found.length) found = S.instead(text, true).found;
  return found;
}
// the text, what the first row says (start of the name / area), and where the visitor is when not at the first map
const places = [
  ['Sand Hollow', 'Sand Hollow/zion'], ['Black Canyon', 'Black Canyon of the Gunnison/'], ['Jawbone', 'Jawbone Canyon OHV/ridgecrest'], ['Ocotillo', 'Ocotillo Wells/ocotillowells'], ['Narrows', 'The Narrows/zion'],
  ['Cathedral Rock', 'Cathedral Rock/sedona'], ['Mount Hood', 'Mount Hood/mounthood'], ['Mount Shasta', 'Mount Shasta/mccloud'], ['Silverton', 'Silverton/animas'], ['Telluride', 'Telluride/ophir'],
  ['Hatfield McCoy', 'Hatfield-McCoy Trails/loganwv'], ['Highline Trail', 'Highline/glacier'], ['Precipice Trail', 'The Precipice Trail/acadia'], ['Uwharrie', 'Uwharrie/uwharrie'], ['Pikes Peak', 'Pikes Peak/pikespeak'],
  ['Smokies', 'Great Smoky Mountains National Park/'], ['Smoky Mountain', 'Great Smoky Mountains National Park/'], ['Clingmans Dome', 'Kuwohi/maggievalley'], ['BWCA', 'Boundary Waters/cranelake'], ['RMNP', 'Rocky Mountain National Park/'],
  ['JMT', 'John Muir Trail/'], ['KOH', 'King of the Hammers/johnsonvalley'], ['ISDRA', 'Imperial Sand Dunes/glamis'], ['5 Miles of Hell', 'Five Miles of Hell/sanrafael'], ['Bisti Badlands', 'Bisti Badlands/chaco'],
  ['Glamis Sand Dunes', 'Imperial Sand Dunes/glamis'], ['Pismo Beach Dunes', 'Pismo Dunes/oceanodunes'], ['Montana de Oro', 'Montaña de Oro State Park/'], ['Saint Mary Lake', 'Saint Mary Lake/glacier'], ['Mnt Whitney', 'Mount Whitney/kingscanyon'],
  ['MtWhitney', 'Mount Whitney/kingscanyon'], ['Grand Tetons', 'Grand Teton National Park/'], ['The Rubicon', 'Rubicon Trail/tahoe'], ['Yosemeti', 'Yosemite National Park/'], ['Sedonna', 'Sedona/sedona'], ['Ocotilo Wells', 'Ocotillo Wells/ocotillowells'],
  ['Kathadin', 'Mount Katahdin/baxter'], ['hikes near moab', 'Moab/'], ['trails near sedona', 'Sedona/sedona'], ['offroad near boise', 'Boise/boise'], ['4x4 trails near ouray', 'Ouray/animas'], ['camping near zion', 'Zion National Park/'],
  ['best hikes in yosemite', 'Yosemite National Park/'], ['dunes near glamis', 'Glamis Dunes/glamis'], ['uwharrie ohv', 'Uwharrie OHV/uwharrie'], ['hatfield mccoy ohv', 'Hatfield-McCoy Trails/loganwv'], ['franconia ridge loop', 'Franconia Ridge/whitemountains'],
  ['Carrizo Impact Area Ocotillo Wells CA', 'Carrizo Impact Area/ocotillowells', null, 'Closed ground: do not enter'], ['Ocotillo Wells Carrizo Impact Area', 'Carrizo Impact Area/ocotillowells'], ['Carrizo Impact Area', 'Carrizo Impact Area/ocotillowells'], ['zion angels la', 'Angels Landing/zion'], ['trails near winter', 'Winter/'], ['hikes near lake city', 'Lake City/'], ['rocky mountain national park lake haiyaha', 'Lake Haiyaha/'], ['great smoky mountains national park cades cove', 'Cades Cove/'], ['grand teton national park jenny lake loop trail', 'Jenny Lake/'], ['rocky mountain national park emerald lake hiking trail', 'Emerald Lake/'],
  ['Mount Tammany', 'Mount Tammany/watergap'], ['Billy Goat Trail', 'Billy Goat Trail, Section A/potomac'], ['Raymondskill Falls', 'Raymondskill Falls/dingmans'], ['Pinnacle Overlook', 'Pinnacle Overlook Trail/cumberlandgap'], ['Honey Creek Loop', 'Honey Creek Loop Trail/bigsouthfork'],
  ['zion angels landing', 'Angels Landing/zion'], ['Zion', 'Zion National Park/zion'], ['Glamis', 'Glamis/glamis'], ['Dumont Dunes', 'Dumont Dunes/dumontdunes'], ['The Hammers', 'The Hammers/johnsonvalley'], ['Pismo Dunes', 'Pismo Dunes/oceanodunes'],
  ['5 Mile Pass', '5 Mile Pass/eureka'], ['steelbender', 'Steel Bender/'], ['hells revenge', "Hell's Revenge/moab"], ['Mt Whitney', 'Mount Whitney/kingscanyon'], ['fins & things', 'Fins and Things/moab'], ['sedona hikes', 'Sedona/sedona'], ['moab jeep trails', 'Moab/'],
  // parks before hamlets, towns before small trails, and one name however it is written
  ['Algonquin', 'Algonquin Provincial Park/algonquin'], ['New River Gorge', 'New River Gorge National Park/beckley'], ['Devils Tower', 'Devils Tower National Monument/'], ['Pictured Rocks', 'Pictured Rocks National Lakeshore/'], ['Killbear', 'Killbear Provincial Park/'],
  ['Valley of Fire', 'Valley of Fire State Park/'], ['Hells Canyon', 'Hells Canyon National Recreation Area/'], ['Baxter', 'Baxter State Park/'], ['Jackson', 'Jackson/jackson', null, 'Town or place'], ['8th St Boise', '8th Street, Boise/boise'],
  ['Sault Sainte Marie', 'Sault Ste. Marie/', null, 'Town or place'], ['Sault St. Marie', 'Sault Ste. Marie/', null, 'Town or place'], ['St.Joe', 'Saint Joe/', null, 'Town or place'], ['Mount St.Helens', 'Mount S/'], ['Coeur d Alene', "Coeur d'Alene/coeurdalene", null, 'Town or place'],
  ["Coeur d\u2019Alene", "Coeur d'Alene/coeurdalene", null, 'Town or place'], ['Killarney', 'Killarney/', null, 'Town or place'],
  ['D-649', 'D0649/moab', null, 'BLM route'], ['D 1822, Utah', 'D1822/moab', null, 'BLM route'],
  ['BLM D1452', 'D1452/moab', null, 'BLM route'],
  ['SD1342', 'SD1342/greenriverut', null, 'ATV trail'], ['SD1289', 'SD1289/greenriverut', null, 'UTV trail'],
  ['KLE1', "Kid's East/greenriverut", null, 'ATV trail'], ['BLM KLW-1, Utah', "Kid's West/greenriverut", null, 'ATV trail'],
  ['RWL1', 'Red Wash-No Name Link/greenriverut', null, 'Motor trail'], ["Kid’s Loop East", "Kid's East/greenriverut", null, 'ATV trail'],
  ['B-130, Utah', 'Browns Hole Road/moab', null, 'Road or street'],
  ['B 106', 'Big Indian Road/moab', null, 'Road or street'], ['BLM B132', 'Hatch Point Road/moab', null, 'Road or street'],
  // the place beside the visitor stays first, and a town by its park or riding place stays the town
  ['Cave Spring', 'Cave Spring/moab', [-109.55, 38.57], 'Hiking trail'],
  ['Lost Canyon', 'Lost Canyon/moab', [-109.55, 38.57], 'Hiking trail'],
  ['Lost Canyon, California', 'Lost Canyon/kingscanyon', [-109.55, 38.57], 'Hiking trail'],
  ['Sand Hollow', 'Sand Hollow/homedale', [-116.75, 43.82]], ['Black Canyon', 'Black Canyon/cascade', [-116.1, 43.9]], ['Narrows', 'Narrows/bramwell', [-80.81, 37.33]], ['Smoky Mountain', 'Smoky Mountain/royalblue', [-84.2, 36.2]],
  ['Cathedral Rock', 'Cathedral Rock/redrocknv', [-115.65, 36.25]], ['Telluride', 'Telluride/sodasprings', [-111.78, 42.54]], ['Pikes Peak', 'Pikes Peak/grantspass', [-123.1, 42.4]],
  ['Hollister', 'Hollister/hollister', null, 'Town or place'], ['Carlsbad', 'Carlsbad/', null, 'Town or place'], ['Oceano', 'Oceano/oceanodunes', null, 'Town or place'], ['Mesa', 'Mesa/', null, 'Town or place'], ['St. Anthony', 'Saint Anthony/', null, 'Town or place'],
  ['Boise', 'Boise/boise', null, 'Town or place'], ['Washington', 'Washington/', null, 'Town or place'], ['stgeorge', 'Saint George/stgeorge', null, 'Town or place'], ['St. George', 'Saint George/stgeorge', null, 'Town or place'], ['Hollister', 'Hollister/hollister'], ['Zion', 'Zion/kincardine', [-81.55349, 43.94831], 'Town or place'], ['Angels Landing', 'Angels Landing/zion'], ['The Rubicon', 'Rubicon Trail/tahoe'], ['The Needles California', 'The Needles/sequoia'], ['The Grotto Utah', 'The Grotto Trailhead/zion'], ['angels landing in zion', 'Angels Landing/zion'], ['cathedral rock sedona', 'Cathedral Rock/sedona']
];
// ski areas: [text, the ski area's box, its place in the list, the row before it]
const skis = [['Telluride', [-107.86, 37.9, -107.8, 37.95], 1, 'ophir'], ['Silverton', [-107.68, 37.87, -107.64, 37.9], 1, 'animas'], ['Mount Hood', [-121.7, 45.31, -121.63, 45.36], 1, 'mounthood'], ['Mount Shasta', [-122.24, 41.3, -122.18, 41.35], 1, 'mccloud'],
  ['Alta', [-111.65, 40.55, -111.6, 40.6], 1, 'parkcity'], ['Telluride ski', [-107.86, 37.9, -107.8, 37.95], 0]];
let wrong = 0;
// The place that the words name stays in the list, not only what was found there
for (const [text, name] of [['Carrizo Impact Area Ocotillo Wells CA', 'Ocotillo Wells'], ['zion angels landing', 'Zion National Park'], ['cathedral rock sedona', 'Sedona']])
  if (!look(text).some(o => o.p[0].startsWith(name))) { wrong++; console.error(text, '| the list lacks', name); }
// One park is one row, whatever its accents and apostrophes, and a state park stands right behind the towns of its name
for (const [text, name] of [['Rio Grande del Norte', /^R.o Grande Del Norte National Monument$/i], ["Presqu'ile", /^Presqu'ile Provincial Park$/i], ['MacGregor Point', /^MacGregor Point Provincial Park$/i], ["St. John's Conservation Area", /^St. John'?s Conservation Area$/], ['Killarney', /^Killarney Provincial Park$/]]) {
  const rows = look(text).slice(0, 4).filter(o => name.test(o.p[0]));
  if (rows.length !== 1) { wrong++; console.error(text, '| wanted once near the top', String(name), '| got', rows.length); }
}
// Time: no text may hold the page for 50 ms, with every name loaded, not while its letters come and not when nothing has it. Other work on this
// computer slows everything, so a fixed piece of work is timed beside each try: it takes about REF ms at best on the owner's idle Mac (28 Dec 2026)
const senseless = ['does this trail go to the lake', 'where can i ride my new side by side with the kids this weekend', 'is the road to the hot springs open in winter for a truck', 'bear lake trail to the top of the mountain ut', 'xqzv plim',
  'lake trail creek road canyon ridge mountain park', 'how far is it from the town to the river', 'trail near trail near trail near trail near trail', 'road to nowhere special with a nice view', 'best jeep trails near the big red rocks out west', 'canyon creek north fork south fork trail camp', 'lake trail creek road canyon ridge mountain', 'canyon creek north fork south fork trail', 'big red rocks view point west loop', 'a', 'm', 'sa', 'trail'];
const REF = 4, hay = Array.from({ length: 60000 }, (_, i) => 'name ' + (i * 7919 % 60000) + ' of a place');
const refer = () => { const t = performance.now(); let n = 0; for (let k = 0; k < 6; k++) for (const h of hay) if (h.indexOf('9' + k) >= 0) n++; return performance.now() - t; };
for (let i = 0; i < 20; i++) refer();
let slowest = [0, ''];
for (const text of places.map(p => p[0]).concat(senseless)) {
  look(text);
  const tries = [];
  for (let i = 0; i < 7; i++) { const before = refer(), t = performance.now(); look(text); const took = performance.now() - t; tries.push(took / Math.max(1, (before + refer()) / 2 / REF)); }
  const usual = tries.sort((a, b) => a - b)[3];      // the middle one, not the luckiest
  if (usual > slowest[0]) slowest = [usual, text];
  if (usual >= 50) { wrong++; console.error('too slow:', text, Math.round(usual), 'ms'); }
}
if (process.argv.includes('--time')) { let least = 99; for (let i = 0; i < 300; i++) least = Math.min(least, refer()); console.log('fixed work now takes, at best,', least.toFixed(1), 'ms'); }
for (const quick of [false, true]) {
  if (quick) for (const id of Object.keys(landmarks)) delete landmarks[id];
  for (const [text, want, at, kind] of places) {
    if (quick && /royalblue|grantspass|sequoia|Grotto|Haiyaha|Cades/.test(want)) continue;      // summits: they come with the lists of the squares nearby
    const results = look(text, at), o = results[0], [name, area] = want.split('/');
    if (kind === 'BLM route' && results.some(r => r.p[0] !== name || r.p[1] !== kind)) throw new Error('Unrelated route for ' + text);
    const branch = { 'B 106': 'Eight Mile Rock', 'BLM B132': 'Hatch Point Campground Road' }[text];
    if (branch && !results.some(r => r.p[0] === branch && r.a.id === 'moab')) throw new Error('Missing road for ' + text);
    if (o && o.p[0].startsWith(name) && (!area || o.a.id === area) && (!kind || o.p[1] === kind)) continue;
    wrong++;
    console.error(quick ? 'first lists:' : 'all lists:', text, '| wanted', want, '| got', look(text, at).slice(0, 4).map(x => `${x.p[0]} (${x.p[1]}, ${x.a.id}, ${x.s})`).join('; ') || 'nothing');
  }
  if (!quick) for (const [text, area] of [['EKG', 'greenriverut'], ['Falcon Flow Trail', 'moab']]) {
    const row = look(text).find(o => o.a.id === area && o.p[0].toLowerCase() === text.toLowerCase());
    if (!row || row.p[1] !== 'Bicycle trail') throw new Error('Wrong trail type for ' + text);
  }
  for (const [text, name, kind] of [
    ['DW1', 'Dubinky Wash', 'UTV trail'], ['BLM RF-1, Utah', 'Ruby Fenceline', 'UTV trail'],
    ['SWH1', 'South Wipeout Hill', 'Motorcycle trail'], ['Wipe-Out Hill', 'Wipe-Out Hill', '4x4 road or trail (jeep, UTV)'],
    ['DC2', 'Dead Cow Motorcycle Trail', 'Motorcycle trail'], ['BLM DC-3, Utah', 'Dead Cow Cutoff', 'Motorcycle trail'],
    ['Stone Figures', 'Stone Figure', 'Motorcycle trail'], ['Oil Well Wash Road', 'Oil Well Wash', 'ATV trail']
  ]) {
    const row = look(text, [-110.075, 38.735])[0];
    const area = ['Dubinky Wash', 'South Wipeout Hill', 'Wipe-Out Hill'].includes(name) ? 'moab' : 'greenriverut';
    if (!row || row.a.id !== area || row.p[0] !== name || row.p[1] !== kind) throw new Error('Wrong route for ' + text);
  }
  for (const text of ['Above Abyss', 'Updraft Point', 'Big Drop', 'Big Drop Bail Road', 'Duma Mine Cutoff',
                      'Enduro Loop Viewpoint', 'Petrified Forest Singletrack', 'Rim of the Rim Hillclimb']) {
    const rows = look(text + ', Utah');
    if (rows.length !== 1 || rows[0].p[0] !== text || rows[0].p[1] !== 'Motorcycle trail')
      throw new Error('Wrong motorcycle route for ' + text);
  }
  for (const text of ['Stone Figure', 'Stone Figures', "Brian's Trail", "Bryan's Trail, Utah"]) {
    const rows = look(text);
    if (rows.some(o => o.a.id !== 'greenriverut') || rows.map(o => o.p[1]).sort().join() !== 'Motorcycle trail,UTV trail')
      throw new Error('Wrong sections for ' + text);
  }
  for (const text of ['Oil Well Wash', 'Oil Well Wash Road', 'Oil Well Wash Road, Utah']) {
    const rows = look(text);
    if (rows.some(o => o.a.id !== 'greenriverut' || o.p[1] !== 'ATV trail') ||
        rows.map(o => o.p[0]).join() !== 'Oil Well Wash,Oil Well Wash Road') throw new Error('Wrong sections for ' + text);
  }
  for (const [text, name] of [['DC1', 'Dead Cow ATV Trail'], ['BLM DC-3A, Utah', 'Dead Cow Road'],
                             ['D2763B', 'Dead Cow'], ['SWL1', 'Salt Wash-Oil Well Wash Link ATV Trail'],
                             ['Ten Mile Wash Midpoint Access Road', 'Tenmile Wash Midpoint Access Road']]) {
    const rows = look(text);
    if (rows.length !== 1 || rows[0].p[0] !== name || rows[0].p[1] !== 'Road or street')
      throw new Error('Wrong closure pin for ' + text);
  }
  for (const text of ['Ten Mile Wash', 'Tenmile Wash Trail', 'Ten Mile Canyon, Utah']) {
    const rows = look(text);
    if (rows.length !== 2 || rows.some(o => o.p[0] !== 'Tenmile Wash Trail' || o.p[1] !== 'Road or street'))
      throw new Error('Wrong closure pins for ' + text);
  }
  for (const text of ['North Fork Ten Mile Wash', 'North Fork 10 Mile Wash', 'North Fork Tenmile Wash, Utah']) {
    const rows = look(text);
    if (rows.some(o => o.a.id !== 'greenriverut' || o.p[0] !== 'N Fork Ten Mile Wash') ||
        rows.map(o => o.p[1]).sort().join() !== 'ATV trail,Motorcycle trail') throw new Error('Wrong sections for ' + text);
  }
  for (const [text, name] of [['Fins and Things South', 'Fins and Things (Daylight Only Section)'],
                             ['Porcupine 4x4', 'Porcupine 4x4 Trail'], ['Metal Masher Alternate Exit', 'Metal Masher Alt Exit']]) {
    const row = look(text)[0];
    if (!row || row.p[0] !== name || row.p[1] !== 'Road or street' || row.a.id !== 'moab')
      throw new Error('Wrong Moab road for ' + text);
  }
  for (const [text, name, area] of [
    ['Dellenbaugh Tunnel Trail', 'Dellenbaugh Tunnel Foot Trail', 'moab'],
    ['Lower Gemini Bridges', 'Lower Gemini Bridges Trail', 'moab'],
    ['Anticline Overlook Trail', 'Anticline Overlook', 'moab'],
    ['Jewell Tibbets Arch Trail', 'Jewel Tibbets Arch', 'moab'],
    ['Mill Canyon Dinosaur Tracks', 'Dinosaur Tracks', 'greenriverut'],
    ['Mill Canyon Bone Trail', 'Dinosaur Bone', 'greenriverut'],
    ['Dinosaur Bone Hiking Trail', 'Dinosaur Bone', 'greenriverut'],
    ['Copper Ridge Dinosaur Tracksite', 'Copper Ridge Dinosaur Tracks', 'greenriverut'],
    ['Dinosaur Stomping Grounds Trail', 'Dinosaur Stomping Ground Trail', 'greenriverut'],
    ['Devils Garden Primitive Trail', 'Primitive Loop', 'greenriverut'],
    ['Broken Arch Connector', 'Broken Arch Connector', 'greenriverut'],
    ['Sand Dune and Broken Arch Access', 'Sand Dune and Broken Arch Access', 'greenriverut'],
    ['Windows Sand Loop', 'Windows Sand Loop', 'greenriverut'],
    ['Big Spring Canyon', 'Big Spring Canyon', 'moab'], ['Wooden Shoe Canyon', 'Wooden Shoe Canyon', 'moab'],
    ['Lower Red Lake', 'Lower Red Lake', 'moab'], ['Chimney Rock to Plug Route', 'Chimney Rock to Plug Route', 'moab'],
    ['Grand View Viewpoint', 'Grand View Viewpoint', 'moab'], ['Red Lake Canyon', 'Red Lake Canyon', 'moab']
  ]) {
    const row = look(text)[0];
    if (!row || row.a.id !== area || row.p[0] !== name || row.p[1] !== 'Hiking trail') throw new Error('Wrong hike for ' + text);
  }
  for (const [text, name] of [["Ken's Lake Campground", 'Kens Lake Recreation Site'],
                              ['Hatch Point Campground', 'Hatch Point Campground'],
                              ['Windwhistle Campground', 'Windwhistle Campground'],
                              ['Moonflower Canyon Camping Area', 'Moonflower Canyon Camping Area'],
                              ['Juniper Campground, Utah', 'Juniper Campground'],
                              ...Array.from('ABCDEFG', letter => ['Sand Flats Campground ' + letter, 'Sand Flats Recreation Area CG ' + letter])]) {
    const row = look(text)[0];
    if (!row || row.a.id !== 'moab' || row.p[0] !== name || row.p[1] !== 'Campground, trailhead or site')
      throw new Error('Missing Moab site for ' + text);
  }
  for (const name of ['Amasa Back Trailhead', 'Coyote Canyon Rock Crawling Area', 'Elephant Hill Trailhead',
                      'Grandstaff Canyon Camping Area-Trailhead', 'Mill Creek-Power Dam Trailhead',
                      'Moab Brand Trails Trailhead', 'Moab Paved Path Trailhead', 'Navajo Rocks Trailhead',
                      'Porcupine Rim Trailhead', 'Slickrock Bike Trail Trailhead',
                      'White Rim (Horse Thief) Trailhead', 'White Rim Trailhead',
                      'Chicken Corners Trailhead', 'Corona Arch Trailhead', 'Fins & Things Trailhead',
                      'Flat Pass Trailhead', "Hell's Revenge Trailhead", 'Hidden Valley Trailhead',
                      'Hunter Canyon Trailhead', 'Metal Masher Trailhead', 'Moab Rim Trailhead',
                      'Poison Spider Mesa Trailhead', 'Pritchett Canyon Trailhead',
                      'Big Spring Canyon Overlook Trailhead', 'Cave Spring Trailhead', 'Chimney Rock Trailhead',
                      'Courthouse Wash Trailhead', 'Fort Bottom Ruins Trailhead', 'Murphy Point Trailhead',
                      'Neck Springs Trailhead', 'Park Ave Trailhead', 'Pothole Point Trailhead']) {
    const row = look(name)[0];
    if (!row || row.a.id !== 'moab' || row.p[0] !== name || row.p[1] !== 'Campground, trailhead or site')
      throw new Error('Missing trailhead for ' + name);
  }
  for (const [text, area, kind, expected] of [
    ['SW1', 'greenriverut', 'ATV trail', ['Salt Wash', 'Upper Salt Wash']],
    ['TTIP1', 'greenriverut', 'Motorcycle trail', ['Tri Tip', 'TriTip ATV Trail']],
    ['BLM RS-1, Utah', 'greenriverut', 'Motorcycle trail', ['Red Slot']],
    ['BFS1', 'moab', 'Motorcycle trail', ['Bartlett Flat Singletrack']]
  ]) {
    const rows = look(text);
    if (rows.length !== expected.length || rows.some((o, i) => o.a.id !== area || o.p[1] !== kind || o.p[0] !== expected[i]))
      throw new Error('Wrong BLM sections for ' + text);
  }
  for (const id of ['D0605', 'D0625', 'D1520', 'D0672', 'D0674', 'D1416', 'D1645', 'D1813', 'D1818', 'D1825', 'D1840', 'D0684',
    'D0663', 'D0664', 'D0671', 'D0575', 'D0658', 'D1443', 'D3246',
    'D0624', 'D1506', 'D0621', 'D0614', 'D1518', 'D1453',
    'D1667', 'D1675', 'D1684', 'D1700', 'D1182',
    'D0579', 'D0610', 'D1176', 'D1762', 'D1771', 'D1841',
    'D0646', 'D0651', 'D1447', 'D1449', 'D1594', 'D1669', 'D1706', 'D1710', 'D1758', 'D1761', 'D2445', 'D2447',
    'D0612', 'D0615', 'D0680', 'D1346', 'D1400', 'D1509', 'D1510', 'D1515', 'D1629', 'D1649',
    'D1660', 'D1670', 'D1671', 'D1672', 'D1769', 'D1797', 'D1810', 'D1811', 'D1816', 'D1817',
    'D1850', 'D2499', 'D2740']) {
    const rows = look(id);
    if (!rows.length || rows.some(o => o.a.id !== 'moab' || o.p[0] !== id || o.p[1] !== 'BLM route'))
      throw new Error('Wrong BLM road for ' + id);
  }
  for (const [text, name] of [['Hidden Canyon Rim', 'Hidden Canyon Rim'], ['Hidden Canyon Bottom', 'Hidden Cnyn Bottom'],
                             ['The Pickle', 'The Pickle'], ['Tusher Tunnel Road', 'Tusher Tunnel'],
                             ['Bartlett Wash Road', 'Bartlett Wash'], ['Determination Towers Road', 'Determination Towers'],
                             ['Thornburg Road', 'Thornburg'], ['Tusher Canyon South', 'Tusher Canyon South']]) {
    const row = look(text)[0];
    if (!row || row.a.id !== 'greenriverut' || row.p[0] !== name || row.p[1] !== 'Road or street')
      throw new Error('Missing mapped road for ' + text);
  }
  for (const name of ['Copper Mine Ridge', 'Rock Corral', 'Cooper Mine Ridge', 'Baby Steps Loop',
                      'Sovereign ATV', 'East Pipeline Road', 'Buttes and Towers / Monitor-Merrimac Trail',
                      'Tusher- Mill Cnyn Link', 'Courthouse Pasture', 'East Courthouse Pasture Road', 'Rim of the Rim']) {
    const row = look(name).find(o => o.a.id === 'greenriverut' && o.p[0] === name && o.p[1] === 'Road or street');
    if (!row) throw new Error('Missing named Green River road for ' + name);
  }
  for (const id of ['D2761B', 'D2763A', 'D2384', 'D2385', 'D2387', 'D2387A']) {
    const rows = look(id);
    if (!rows.length || rows[0].a.id !== 'greenriverut' || rows[0].p[0] !== (id.startsWith('D238') ? 'Hidden Canyon' : id))
      throw new Error('Missing Green River closure ' + id);
    if (id === 'D2385' && !rows.some(o => o.a.id === 'moab' && o.p[0] === 'D2385')) throw new Error('Missing Harts Draw');
  }
  for (const id of ['B143', 'D2393', 'D2725', 'D2747', 'D2750', 'D2752', 'D2761', 'D2766', 'D3012', 'D3018',
                    'D3066', 'D3178', 'D3569', 'D3571', 'D3820', 'D3906', 'D3913', 'D3916', 'D3918', 'D3931']) {
    const row = look(id).find(o => o.a.id === 'greenriverut' && o.p[0] === id && o.p[1] === 'BLM route');
    if (!row) throw new Error('Missing Green River road ' + id);
  }
  for (const [text, name] of [['White Knuckle Hill', 'Behind The Rocks Trail (White Knuckle Route)'],
                              ['Behind the Rocks Hunter Canyon', 'Behind The Rocks Trail (Hunter Canyon Route)'],
                              ['Shafer Basin Road', 'Shafer Basin Rd'], ['Lavender Davis Canyon Road', 'Lavender/Davis Canyon Rd']]) {
    const row = look(text)[0];
    if (!row || row.a.id !== 'moab' || row.p[0] !== name || row.p[1] !== 'Road or street')
      throw new Error('Wrong Moab approach for ' + text);
  }
  const hell = look('Five Miles of Hell').filter(o => o.a.id === 'sanrafael' && o.p[1] === 'Motor trail');
  if (hell.length !== 1) throw new Error('Duplicate Route 839');
  for (const [name, area, warning] of [
    ['Dinosaur Tracks', 'greenriverut', 'Accessible boardwalk'], ['Dinosaur Bone', 'greenriverut', 'Uneven rock'],
    ['Copper Ridge Dinosaur Tracks', 'greenriverut', '0.3 mi'], ['Dinosaur Stomping Ground Trail', 'greenriverut', '433 ft'],
    ['Pine Tree Arch', 'greenriverut', '0.5 mi'], ['Tunnel Arch Trail', 'greenriverut', '0.5 mi'],
    ['Navajo Arch', 'greenriverut', '0.8 mi'], ['Partition Arch', 'greenriverut', '0.8 mi'],
    ['Horseshoe Canyon', 'moab', '7 mi'], ['Lathrop Canyon', 'moab', '11.8 mi'],
    ['Gooseneck Overlook Trail', 'moab', 'permit to drive in'], ['Grand View Rim', 'moab', '1.8 mi'],
    ['Grand View Viewpoint', 'moab', '1.8 mi'], ['Wilhite Trail', 'moab', '11.4 mi'],
    ['Lost Canyon', 'moab', '8.7 mi'], ['Peekaboo', 'moab', 'two ladders'],
    ['Fiery Furnace Viewpoint', 'greenriverut', 'Reserve ahead'], ['Primitive Loop', 'greenriverut', 'wet or icy'],
    ['Double O Arch', 'greenriverut', '4.1 mi'], ['Dark Angel Trail', 'greenriverut', '4.9 mi'],
    ['Balanced Rock', 'greenriverut', 'no climbing'], ['Broken Arch', 'greenriverut', '1.2 mi'],
    ['Sand Dune Arch', 'greenriverut', 'deep sand'], ['Skyline Arch', 'greenriverut', 'rocky steps'],
    ['Tower Arch', 'greenriverut', '2.6 mi'], ['Windows Sand Loop', 'greenriverut', 'no water'],
    ['Cave Spring', 'moab', 'two ladders'], ['Elephant Canyon', 'moab', '10.8 mi'],
    ['Alcove Spring', 'moab', '11.2 mi'], ['Aztec Butte', 'moab', 'stay off ruins'],
    ['Confluence Overlook', 'moab', '11 mi'], ['Courthouse Wash Panel', 'moab', 'service animals only'],
    ['Fort Bottom', 'moab', 'permit to drive in'], ['Gooseberry Canyon', 'moab', '1,400 ft'],
    ['Syncline Loop', 'moab', '8.1 mi'], ['White Rim Overlook', 'moab', 'limited parking'],
    ['Delicate Arch', 'greenriverut', '480 ft climb'], ['Upper Delicate Arch Viewpoint', 'greenriverut', 'stairs'],
    ['Lower Delicate Arch Viewpoint', 'greenriverut', 'level ground'], ['Fiery Furnace', 'greenriverut', 'permit'],
    ['Devils Garden', 'greenriverut', 'Steep drops'], ['Landscape Arch', 'greenriverut', '1.8 mi'],
    ['Double Arch', 'greenriverut', '0.6 mi'], ['Corona Arch', 'moab', 'BLM estimates 3 mi'],
    ['Grandstaff Canyon', 'moab', 'Foot only'], ['Mesa Arch', 'moab', '0.6 mi loop'],
    ['Whale Rock', 'moab', '0.8 mi'], ['Park Avenue', 'moab', '1 mi each way'],
    ['Chesler Park', 'moab', '5.8 mi'], ['Joint Trail', 'moab', '10.7 mi']
  ]) {
    const row = look(name).find(o => o.a.id === area && o.p[0] === name && o.p[1] === 'Hiking trail');
    if (!row || !searchLabel(row.a.id, row.p[0], row.p[1]).includes(warning))
      throw new Error('Missing hike guidance for ' + name);
  }
  for (const [name, area, label] of [
    ['Falls Missile', 'moab', 'Check state land access'], ['Black Ridge To Kane Creek', 'moab', 'Check junction signs'],
    ['Thompson Single Track', 'greenriverut', 'two short sections only'],
    ['Five Miles of Hell (BLM 839)', 'sanrafael', 'Motorcycles only'],
    ['Five Miles Of Hell: Route 839', 'sanrafael', 'Motorcycles only'],
    ['Blue/Orange Trail', 'sanrafael', 'Motorcycles only'], ['Miners Run', 'sanrafael', 'Motorcycles only'],
    ['Uranus', 'sanrafael', 'Motorcycles only'], ['Waterfall Trail', 'sanrafael', 'Motorcycles only'],
    ['Flow', 'sanrafael', 'Motorcycles only']
  ]) {
    const row = look(name).find(o => o.a.id === area && o.p[0] === name);
    if (!row || !searchLabel(row.a.id, row.p[0], row.p[1]).includes(label))
      throw new Error('Wrong motor access for ' + name);
  }
  for (const name of ["Kid's East", "Kid's West", 'Red Wash-No Name Link', 'Salt Wash', 'Upper Salt Wash',
                      'Ruby Fenceline', 'Dubinky Wash']) {
    const row = look(name).find(o => o.p[0] === name && o.a.id === (name === 'Dubinky Wash' ? 'moab' : 'greenriverut'));
    if (!row || !searchLabel(row.a.id, row.p[0], row.p[1]).includes('Under 60 in'))
      throw new Error('Missing width for ' + name);
  }
  for (const text of ['Behind the Reef', 'Behind the Reef Road', 'Behind the Reef Trail, Utah', 'Behind the Reef ATV Trail']) {
    const row = look(text)[0];
    if (!row || row.a.id !== 'hanksville' || row.p[0] !== 'Behind the Reef (San Rafael Swell)' || row.p[1] !== fourByFour)
      throw new Error('Wrong San Rafael Swell route for ' + text);
  }
  for (const [name, area] of [['Rusty Nail', 'moab'], ['Sovereign Alt', 'greenriverut']]) {
    const row = look(name + ', Utah')[0];
    if (!row || row.a.id !== area || row.p[0] !== name || row.p[1] !== 'Motor trail, not confirmed')
      throw new Error('Wrong state trail for ' + name);
  }
  for (const id of ['SD1270', 'SD1289', 'SD1303', 'SD1304', 'SD1305', 'SD1318', 'SD1327', 'SD1338', 'SD1339', 'SD1342']) {
    const row = look(id)[0];
    const width = id === 'SD1342' ? 50 : 64;
    if (!row || row.a.id !== 'greenriverut' || !searchLabel(row.a.id, row.p[0], row.p[1]).includes('Up to ' + width + ' in'))
      throw new Error('Missing width for ' + id);
  }
  for (const [name, kind] of [['Jewl Tibbetts Arch Loop', 'Hiking trail'],
                              ['Slickrock Alternate', 'Bicycle and motorcycle trail'],
                              ['Slickrock Mountain Bike Trail', 'Bicycle and motorcycle trail'],
                              ['Portal Viewpoint', 'Motor trail, not confirmed'],
                              ['Panorama Viewpoint', 'Motor trail, not confirmed']]) {
    const row = look(name + ', Utah')[0];
    if (!row || row.a.id !== 'moab' || row.p[0] !== name || row.p[1] !== kind)
      throw new Error('Wrong Moab trail for ' + name);
  }
  for (const name of ['Needles Overlook', 'Canyonlands Overlook']) {
    if (!look(name).some(o => o.a.id === 'moab' && o.p[0] === name && o.p[1] === 'Campground, trailhead or site'))
      throw new Error('Missing viewpoint for ' + name);
  }
  for (const name of ['Dripping Spring', 'Box Car Bridge Trail', 'Canyons Overlook', 'Trout Springs Trail',
                      'Muleshoe Canyon', 'Mail Station Spur', 'Meader Ranch Road', 'Sand Slide',
                      'Canyonlands Overlook', 'Strike Ravine', 'Strike Ravine Jeep Trail', 'Kane Creek Canyon Trail Entrance',
                      'Upper Sevenmile Rim', 'Gemini Bridges Area 1788', 'Yellow Circle', 'Kane Canyon Rim',
                      'Harts Draw', 'Hamburger Rock', 'Old Highway Road', 'Falls Loop', 'Benchland Trail',
                      'Kamikaze Jeep Trail', 'Wind Whistle Rock', 'Fire Station Road', 'Catacomb Spur',
                      'Tukuhnikivatz Arch', 'Davis Canyon', 'Hunter Canyon Rim', 'Hunter Rim Trail',
                      'Lake Loop', 'Hart Point Road', 'Mail Station Road', 'Mail Station Spur Road',
                      'Rustlers Cutoff', 'Rustlers Spur Road', 'Pole Canyon Road', 'Black Ridge Road',
                      'Jail Rock Road', 'Kens Lake Road', 'Kane Springs Road', 'Kane Creek Road']) {
    const row = look(name).find(o => o.a.id === 'moab' && o.p[0] === name && o.p[1] === 'Road or street');
    if (!row) throw new Error('Missing named Moab road for ' + name);
  }
  for (const id of ['B142', 'B173', 'B1071', 'B1151', 'B164', 'B121', 'B138', 'B145', 'B158', 'B168', 'B170', 'B174', 'B175']) {
    for (const text of [id, 'BLM ' + id[0] + '-' + id.slice(1) + ', Utah']) {
      const rows = look(text);
      if (!rows.length || rows[0].a.id !== 'moab' || rows.some(o => o.p[0] !== id || o.p[1] !== 'BLM route'))
        throw new Error('Wrong BLM road for ' + text);
    }
  }
  const loop = look("Kids Loop").slice(0, 2).map(o => o.p[0]).sort();
  if (loop.join('|') !== "Kid's East|Kid's West") throw new Error('Missing Kid’s Loop sections');
  for (const [text, box, want, area] of skis) {
    const found = look(text), at = S.skiPlace({ box }, found, /\bski\b/.test(text), false);
    if (at === want && (!area || found[0].a.id === area)) continue;
    wrong++;
    console.error('ski', text, at, found.slice(0, 3).map(x => `${x.p[0]} (${x.p[1]}, ${x.a.id})`).join('; '));
  }
}
// "Open map area" rows on the screen keep their line when more names come above, between and below them
const putBack = new Function(take('putBack') + 'return putBack;')();
for (const [rows, stay, want] of [[['p1', 'p2', 'p3'], [[0, 'A']], 'A p1 p2 p3'], [['p1', 'p2', 'p3', 'p4'], [[3, 'B'], [1, 'A']], 'p1 A p2 B p3 p4'], [['p1'], [[8, 'A']], 'p1 A'], [[], [[0, 'A'], [1, 'B']], 'A B'], [['p1'], [], 'p1']]) {
  putBack(rows, stay);
  if (rows.join(' ') !== want) { wrong++; console.error('area rows:', rows.join(' '), '| wanted', want); }
}
if (wrong) throw new Error(wrong + ' searches wrong');
console.log(`search: the slowest text took ${Math.round(slowest[0])} ms, counted for an idle computer ("${slowest[1]}")`);
console.log(`search: ${places.length} places and ${skis.length} ski areas right, with all lists and with the first ones`);
