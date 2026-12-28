// A typed or pasted position never lands somewhere else in silence (js/coords.js).   node tools/test_coords.js
const fs = require('fs'), path = require('path'), src = fs.readFileSync(path.join(__dirname, '..', 'js', 'map.js'), 'utf8');
global.window = {};
require('../js/ontario.js');
const COORDS = require('../js/coords.js');
const take = name => src.match(new RegExp('\\n  function ' + name + '\\([^]*?\\n(?=  (function|var|//))'))[0];
const inside = new Function('window', src.match(/var AREA = [^;]+;/)[0] + src.slice(src.indexOf('var REGIONS'), src.indexOf('var region =')) + take('regionAt') + take('inArea') + 'return inArea;')(global.window);
const G = [44.809722, -118.4175], D = [44.8097, -118.4175], W = [44.2706, -71.3033], T = [45.2538, -81.6646], B = [46.951, 7.4386], O = [45.4215, -75.6972];
const right = [
  // as before
  ['44.8097, -118.4175', D], ['44.8097 -118.4175', D], ['44.8097,-118.4175', D], ['44.8097 N 118.4175 W', D], ['44 48.582 N 118 25.05 W', D], ['44°48\'35"N 118°25\'03"W', G], ['-118.4175, 44.8097', D], ['44.8097, 118.4175', D],
  // hyphens
  ['44-48-35 N 118-25-03 W', G], ['44-48-35N 118-25-03W', G], ['44-48-35N, 118-25-03W', G], ['N44-48-35 W118-25-03', G], ['N 44-48-35, W 118-25-03', G], ['44-48-35, 118-25-03', G], ['44-48.582N 118-25.05W', D], ['44-48-35.0N/118-25-03.0W', G],
  ['44°-48\'-35" N 118°-25\'-03" W', G], ['44.8097N-118.4175W', D], ['44.8097 - 118.4175', D], ['44.8097 N - 118.4175 W', D], ['44:48:35 N 118:25:03 W', G], ['44:48:35 -118:25:03', G], ['44.8097-118.4175', D], ['44.8097−118.4175', D],
  // halves of different length
  ['46° 08\' 07" N, 8° E', [46.135278, 8]], ['44° 48\' N, 118° 25\' 03" W', [44.8, -118.4175]], ['44° N, 118° 25\' 03" W', [44, -118.4175]], ['44.8097° N, 118° 25\' 03" W', D], ['N 44 48 W 118 25 03', [44.8, -118.4175]],
  // decimal commas
  ['46,5; 7,5', [46.5, 7.5]], ['46,951; 7,4386', B], ['46,951, 7,4386', B], ['46,951 7,4386', B], ['46,951 / 7,4386', B], ['46,951° N, 7,4386° E', B], ['44,8097; -118,4175', D], ['44,8097,-118,4175', D], ['N 46,951 E 7,4386', B],
  ['46° 57,06\' N, 7° 26,316\' E', B], ['46° 57\' 3,6" N, 7° 26\' 18,96" E', B], ['45,4215° N, 75,6972° O', O], ['45,4215 N 75,6972 O', O], ['46 8,5, 7 30,5', [46.141667, 7.508333]],
  // Swiss habits: Ost, Nord, the national grid old and new
  ['46.951 / 7.4386', B], ['46.951, 7.4386', B], ['7.4386, 46.951', B], ['46.951 N 7.4386 O', B], ['46° 57\' 3.6" Nord, 7° 26\' 18.96" Ost', B], ['7.4386 Est, 46.951 Nord', B], ['2 600 000 / 1 200 000', [46.95108, 7.43863]], ["2'600'000, 1'200'000", [46.95108, 7.43863]],
  ['2600000 1200000', [46.95108, 7.43863]], ['2600000,1200000', [46.95108, 7.43863]], ['600 000 / 200 000', [46.95108, 7.43863]], ['2’700’000 / 1’100’000', [46.044131, 8.730497]], ['E 2600000 N 1200000', [46.95108, 7.43863]],
  // Canadian habits: French words, ouest, a forgotten minus
  ['45.4215 N 75.6972 O', O], ['45° 25\' 17.4" N, 75° 41\' 49.92" O', O], ['45°25′17,4″ nord, 75°41′49,92″ ouest', O], ['45.4215, 75.6972', O], ['75.6972 O, 45.4215 N', O], ['-75.6972, 45.4215', O],
  // longitude first
  ['-71.3033, 44.2706', W], ['-81.6646, 45.2538', T], ['71.3033 W, 44.2706', W], ['W 71.3033, N 44.2706', W], ['71.3033 W 44.2706 N', W], ['[-71.3033, 44.2706]', W], ['W71 18.198 N44 16.236', W], ['118°25\'03"W 44°48\'35"N', G], ['44.2706, 71.3033 W', W], ['44.2706 N, -71.3033', W],
  // Unicode
  ['44.8097, −118.4175', D], ['44.8097, –118.4175', D], ['−71.3033, 44.2706', W], ['44°48’35”N 118°25’03”W', G], ['44°48′35″N 118°25′03″W', G], ['44º48\'35\'\'N 118º25\'03\'\'W', G], ['44° 48´ 35" N  118° 25´ 03" W', G], ['\u200e44.8097,\u00a0-118.4175\u202c', D], ['44 °48 \'35 " N 118 °25 \'3 " W', G],
  // words and wrappings
  ['(44.8097, -118.4175)', D], ['lat 44.8097, lon -118.4175', D], ['Latitude: 44.8097 Longitude: -118.4175', D], ['lng: -71.3033, lat: 44.2706', W], ['geo:44.8097,-118.4175', D], ['GPS: 44.8097 -118.4175', D], ['44 deg 48 min 35 sec N, 118 deg 25 min 3 sec W', G], ['44d48m35sN 118d25m03sW', G], ['44.8097 north, 118.4175 west', D],
  ['+44.8097 -118.4175', D], ['44.8097 N, -118.4175 W', D], ['44.8097, -118.4175.', D], ['44.8097;-118.4175', D], ['44, -118', [44, -118]], ['S'.replace('S', 'N') + ' 44.8097  W 118.4175', D],
];
// Looks like a position, and nobody can say which: go nowhere
const unclear = ['44.8097, -118.4175, 1400', '44.8097 E, -118.4175 N 3', '-44.8097 N 118.4175 W', '46.951 N -7.4386 E', '44° 70\' N 118° 25\' W', '44° 48\' 75" N 118° 25\' W', '44.5° 30\' N 118° 25\' W', '44 -48 -35 118 -25 -03', '44° 35" N 118° 25\' W', '44.8 N 45.2 N',
  '46,7', '44 48 35 118 25', '44.8097, , , -118.4175 7', '12S 600000 4200000', '4448.58N 11825.05W', '444835N 1182503W', '44.8097 -', '44.8097\' 118.4175\'', '44.8.097, -118.4175', '46,951', '46,7 7.5 E', '44 118 35 -', '44.8097, -118.41.75'];
// On no map of ours: said so, not moved on to it
const outside = ['46.951−7.4386', '46.951-7.4386', '35.6762, 139.6503', '48.8566 N 2.3522 E', '-33.8688, 151.2093', '44.8097 S 118.4175 W', '44.8097 N 118.4175 E', '44.8097, +118.4175', '0, 0'];
// Roads and streets, not positions
const names = ['46N10', '46N07', '13N08', '140/141', '33-2', '300 E 400 S', '100 N 100 W', '7', '395', '4x4', 'Moab', '10N33Y', 'FR 502', '5 Miles of Hell', '2N17X', 'US 20', '3-D', 'Trail 12', '1200', 'N 40', 'West 7th 45'];
let n = 0, bad = 0;
const say = (ok, text, got) => { n++; if (!ok) { bad++; console.error('WRONG', JSON.stringify(text), JSON.stringify(got)); } };
for (const [text, [lat, lng]] of right) { const c = COORDS.read(text, inside); say(c && !c.unclear && Math.abs(c.lat - lat) < 2e-5 && Math.abs(c.lng - lng) < 2e-5, text, c); }
for (const text of unclear) { const c = COORDS.read(text, inside); say(!c || c.unclear, text, c); }
for (const text of outside) { const c = COORDS.read(text, inside); say(c && !c.unclear && !inside(c), text, c); }
for (const text of ["'1'".repeat(12000) + ' 2:', '1 '.repeat(70) + ':', '1,1'.repeat(50) + 'x']) { const t = performance.now(); COORDS.read(text, inside); say(performance.now() - t < 50, 'slow: ' + text.slice(0, 9), performance.now() - t); }
for (const text of names) say(COORDS.read(text, inside) === null, text, COORDS.read(text, inside));
// Every start of every text, as it is typed: nothing may be thrown
for (const [text] of right) for (let i = 1; i < text.length; i++) COORDS.read(text.slice(0, i), inside);
// 24 ways to write each of 300 places, made here: right, or not understood
const places = [], R = (a, b, k) => a + (b - a) * ((k * 7919 + 13) % 1000) / 1000;
for (let k = 0; k < 100; k++) places.push([R(33, 48, k), R(-122, -100, k * 3 + 1)], [R(46.2, 47.4, k), R(6.8, 9, k * 3 + 1)], [R(44.5, 47, k), R(-80.5, -77, k * 3 + 1)]);
let missed = 0, tried = 0;
for (const [lat, lng] of places) {
  const dms = v => { let s = Math.round(Math.abs(v) * 36000); return [Math.floor(s / 36000), Math.floor(s / 600) % 60, ((s % 600) / 10).toFixed(1)]; }, dm = v => { const m = Math.round(Math.abs(v) * 6e5); return [Math.floor(m / 6e5), ((m % 6e5) / 1e4).toFixed(4)]; };
  const a = dms(lat), b = dms(lng), c = dm(lat), d = dm(lng), E = lng < 0 ? 'W' : 'E', O = lng < 0 ? 'ouest' : 'Ost', x = lng.toFixed(6), y = lat.toFixed(6), k = s => String(s).replace('.', ',');
  for (const text of [`${y},${x}`, `${y} ${x}`, `${x}, ${y}`, `${k(y)}; ${k(x)}`, `${k(y)}, ${k(x)}`, `${k(y)} ${k(x)}`, `${k(x)}; ${k(y)}`, `${a.join('-')}N ${b.join('-')}${E}`, `${b.join('-')}${E} ${a.join('-')}N`, `${a[0]}°${a[1]}'${a[2]}"N ${b[0]}°${b[1]}'${b[2]}"${E}`,
    `${a[0]}°${a[1]}’${k(a[2])}” N, ${b[0]}°${b[1]}’${k(b[2])}” ${O}`, `N${c.join(' ')} ${E}${d.join(' ')}`, `${c.join(' ')} ${E === 'W' ? '-' : ''}${d.join(' ')}`, `${c[0]}° ${k(c[1])}' N ${d[0]}° ${k(d[1])}' ${E}`, `${a.join(' ')}, ${b.join(' ')}`, `${a.join(' ')} ${b.join(' ')}`, `${a.join(':')}N, ${b.join(':')}${E}`,
    `${y}N ${x.replace('-', '')}${E}`, `${x.replace('-', '')} ${E}, ${y} N`, `${x.replace('-', '')} ${E}, ${y}`, `${y}, ${x.replace('-', '')}`, `${E} ${x.replace('-', '')} N ${y}`, `${y.replace('.', '.')} N ${k(x)}`, `${c.map(k).join(' ')}; ${d.map(k).join(' ')}`]) {
    const got = COORDS.read(text, inside); tried++;
    if (!got || got.unclear) { missed++; continue; }
    say(Math.abs(got.lat - lat) < 3e-5 && Math.abs(got.lng - lng) < 3e-5, text + ' is ' + [lat, lng], got);
  }
}
console.log(`coordinates: ${n - bad} of ${n} right (${right.length} forms by hand, ${tried} made ones, ${missed} of these not understood)`);
process.exit(bad ? 1 : 0);
