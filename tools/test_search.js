// Ski areas in Search: "Mount" and "Mt." are one word, and a state's letters still work.   node tools/test_search.js
const fs = require('fs'), path = require('path'), src = fs.readFileSync(path.join(__dirname, '..', 'js', 'map.js'), 'utf8');
const take = name => src.match(new RegExp('\\n  function ' + name + '\\([^]*?\\n(?=  (function|var|//))'))[0];
const hasAll = new Function(take('bare') + take('hasAll') + 'return hasAll;')();
const cases = [['Mount Shasta Ski Park', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['Mt Shasta', 'Mt. Shasta Ski Park', 'California', 'CA', true], ['mt. shasta ski', 'Mt. Shasta Ski Park', 'California', 'CA', true],
  ['big sky mt', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, MT', 'Big Sky', 'Montana', 'MT', true], ['Big Sky, Montana', 'Big Sky', 'Montana', 'MT', true], ['mount', 'Big Sky', 'Montana', 'MT', false], ['Mount Shasta', 'Mt. Baldy', 'California', 'CA', false]];
cases.forEach(([text, name, state, code, want]) => { if (hasAll(text, name + ' ski area resort lift skiing ' + state, code) !== want) throw new Error(text + ' / ' + name); });
if (!src.includes("hasAll(text, s.name + ' ski area")) throw new Error('the search for ski areas does not use it');
console.log(`search: ${cases.length} of ${cases.length} cases right`);

// The places themselves, as Search finds them from the middle of the first map and from beside them. Lists: towns, famous places
// and every landmark (what Search has once all of it is in), and the same with the first two alone, as Search opens.
const root = path.join(__dirname, '..'), read = n => JSON.parse(fs.readFileSync(path.join(root, 'layers', n + '.json')));
const cut = (from, to) => src.slice(src.indexOf(from), src.indexOf(to));
const AREAS = read('areas'), towns = read('towns'), highlights = read('famous'), landmarks = read('names'), weights = new WeakMap(), middle = { lng: -118.4175, lat: 44.8097 };
for (const rows of Object.values(highlights)) for (const row of rows) if (row.length === 5) weights.set(row, row.pop());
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
  ['zion angels landing', 'Angels Landing/zion'], ['Zion', 'Zion National Park/zion'], ['Glamis', 'Glamis/glamis'], ['Dumont Dunes', 'Dumont Dunes/dumontdunes'], ['The Hammers', 'The Hammers/johnsonvalley'], ['Pismo Dunes', 'Pismo Dunes/oceanodunes'],
  ['5 Mile Pass', '5 Mile Pass/eureka'], ['steelbender', 'Steel Bender/'], ['hells revenge', "Hell's Revenge/moab"], ['Mt Whitney', 'Mount Whitney/kingscanyon'], ['fins & things', 'Fins and Things/moab'], ['sedona hikes', 'Sedona/sedona'], ['moab jeep trails', 'Moab/'],
  // the place beside the visitor stays first, and a town by its park or riding place stays the town
  ['Sand Hollow', 'Sand Hollow/homedale', [-116.75, 43.82]], ['Black Canyon', 'Black Canyon/cascade', [-116.1, 43.9]], ['Narrows', 'Narrows/bramwell', [-80.81, 37.33]], ['Smoky Mountain', 'Smoky Mountain/royalblue', [-84.2, 36.2]],
  ['Cathedral Rock', 'Cathedral Rock/redrocknv', [-115.65, 36.25]], ['Telluride', 'Telluride/sodasprings', [-111.78, 42.54]], ['Pikes Peak', 'Pikes Peak/grantspass', [-123.1, 42.4]],
  ['Hollister', 'Hollister/hollister', null, 'Town or place'], ['Carlsbad', 'Carlsbad/', null, 'Town or place'], ['Oceano', 'Oceano/oceanodunes', null, 'Town or place'], ['Mesa', 'Mesa/', null, 'Town or place'], ['St. Anthony', 'Saint Anthony/', null, 'Town or place'],
  ['Boise', 'Boise/boise', null, 'Town or place'], ['Washington', 'Washington/', null, 'Town or place'], ['stgeorge', 'Saint George/stgeorge', null, 'Town or place'], ['St. George', 'Saint George/stgeorge', null, 'Town or place'], ['Hollister', 'Hollister/hollister'], ['Zion', 'Zion/kincardine', [-81.55349, 43.94831], 'Town or place'], ['Angels Landing', 'Angels Landing/zion'], ['The Rubicon', 'Rubicon Trail/tahoe'], ['The Needles California', 'The Needles/sequoia'], ['The Grotto Utah', 'The Grotto Trailhead/zion'], ['angels landing in zion', 'Angels Landing/zion'], ['cathedral rock sedona', 'Cathedral Rock/sedona']
];
// ski areas: [text, the ski area's box, its place in the list, the row before it]
const skis = [['Telluride', [-107.86, 37.9, -107.8, 37.95], 1, 'ophir'], ['Silverton', [-107.68, 37.87, -107.64, 37.9], 1, 'animas'], ['Mount Hood', [-121.7, 45.31, -121.63, 45.36], 1, 'mounthood'], ['Mount Shasta', [-122.24, 41.3, -122.18, 41.35], 1, 'mccloud'],
  ['Alta', [-111.65, 40.55, -111.6, 40.6], 1, 'parkcity'], ['Telluride ski', [-107.86, 37.9, -107.8, 37.95], 0]];
let wrong = 0;
for (const quick of [false, true]) {
  if (quick) for (const id of Object.keys(landmarks)) delete landmarks[id];
  for (const [text, want, at, kind] of places) {
    if (quick && /royalblue|grantspass|sequoia|Grotto/.test(want)) continue;      // summits: they come with the lists of the squares nearby
    const o = look(text, at)[0], [name, area] = want.split('/');
    if (o && o.p[0].startsWith(name) && (!area || o.a.id === area) && (!kind || o.p[1] === kind)) continue;
    wrong++;
    console.error(quick ? 'first lists:' : 'all lists:', text, '| wanted', want, '| got', look(text, at).slice(0, 4).map(x => `${x.p[0]} (${x.p[1]}, ${x.a.id}, ${x.s})`).join('; ') || 'nothing');
  }
  for (const [text, box, want, area] of skis) {
    const found = look(text), at = S.skiPlace({ box }, found, /\bski\b/.test(text), false);
    if (at === want && (!area || found[0].a.id === area)) continue;
    wrong++;
    console.error('ski', text, at, found.slice(0, 3).map(x => `${x.p[0]} (${x.p[1]}, ${x.a.id})`).join('; '));
  }
}
if (wrong) throw new Error(wrong + ' searches wrong');
console.log(`search: ${places.length} places and ${skis.length} ski areas right, with all lists and with the first ones`);
