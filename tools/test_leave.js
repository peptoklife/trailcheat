#!/usr/bin/env node
// Ontario: "permissive" on private ground is no leave for a machine, Haliburton Forest takes no off-highway machines, Rock Dunder is a trust's private ground with a season.
//   node tools/test_leave.js        (the trips need layers/algonquin and layers/perthon here; without them they are named as not tested)
const fs = require('fs'), path = require('path'), W = require('../js/plan-worker.js'), ROOT = path.join(__dirname, '..');
let bad = 0, n = 0;
const is = (what, got, want) => { n++; if (JSON.stringify(got) !== JSON.stringify(want)) { bad++; console.log('WRONG', what, 'got', got, 'want', want); } };
const goes = (cls, tags, kind, rec, flag, where) => W.judge([cls, tags, where || 'ON'], rec || null, flag || 0, kind, 715) !== null;
const LET = { access: 'permissive', motor_vehicle: 'permissive' };
for (const kind of ['atv', 'utv', 'motorcycle']) {
  for (const cls of ['track', 'unclassified', 'service', 'path']) is(cls + ' "permissive", ' + kind, goes(cls, LET, kind), false);
  is('its own word "permissive", ' + kind, goes('track', { atv: 'permissive', ohv: 'permissive', motorcycle: 'permissive' }, kind), false);
  is('a public road without a word, ' + kind, goes('unclassified', {}, kind), true);
  is('the same words in the United States, ' + kind, goes('track', LET, kind, null, 0, 'MI'), true);
  is('"permissive" on public land, ' + kind, goes('track', LET, kind, null, 1), true);
}
is('a car on a forest road: may go, with "access for your vehicle is unknown"', ((g, h) => [!!g, (g.say & ~h.say) !== 0])(W.judge(['unclassified', LET, 'ON'], null, 0, 'car', 715), W.judge(['unclassified', { surface: 'paved' }, 'ON'], null, 0, 'car', 715)), [true, true]);
is('"permissive;private" is no more', goes('track', { access: 'permissive;private' }, 'utv'), false);
for (const land of [0, 1]) is('"official" is no leave, ground ' + land, goes('track', { motor_vehicle: 'official' }, 'atv', null, land), false);
is('"official" in the United States stays as it was', goes('track', { motor_vehicle: 'official' }, 'atv', null, 0, 'MI'), true);
is('a main road that is only "permissive"', goes('primary', { access: 'permissive' }, 'atv'), false);
is('a main road without a word', goes('primary', {}, 'atv'), true);
is('a car on a path', goes('path', LET, 'car'), false);
is('on foot', goes('track', LET, 'foot'), true);
is('by bicycle', goes('track', LET, 'bicycle'), true);

const read = f => JSON.parse(fs.readFileSync(path.join(ROOT, f))), rules = W.readRules(read('layers/permits.json')).list, nets = {};
const net = id => nets[id] || (nets[id] = W.join([W.unpack(read('layers/' + id + '/routes.json'))]));
// Does a route get there? One that stops on the nearest public road, far from the pin, does not (the planner says how far off it ends)
const trip = (id, kind, date, a, b) => { const l = W.solve(net(id), kind, +date.slice(5, 7) * 100 + +date.slice(8), [a, b], [false, false], date, rules)[0]; return l.ok === true && Math.max(...l.off) < 120; };
const has = id => fs.existsSync(path.join(ROOT, 'layers', id, 'routes.json'));
if (has('algonquin')) for (const [a, b, what] of [[[-78.5884, 45.2254], [-78.5463, 45.2917], 'base camp to Depot Lake'], [[-78.5884, 45.2254], [-78.6207, 45.2572], 'base camp to Kelly Lake'], [[-78.5463, 45.2917], [-78.4745, 45.3252], 'Depot Lake to the east side']]) {
  for (const kind of ['atv', 'utv', 'motorcycle']) is('Haliburton Forest, ' + what + ', ' + kind, trip('algonquin', kind, '2027-07-15', a, b), false);
  for (const kind of ['foot', 'bicycle', 'car']) is('Haliburton Forest, ' + what + ', ' + kind, trip('algonquin', kind, '2027-07-15', a, b), true);
} else console.log('Not tested, not here: algonquin');
if (has('perthon')) {
  const a = [-76.2032, 44.5322], b = [-76.2199, 44.5263];      // the parking lot, the summit
  is('Rock Dunder on foot in July', trip('perthon', 'foot', '2027-07-15', a, b), true);
  is('Rock Dunder on foot on May 15', trip('perthon', 'foot', '2027-05-15', a, b), true);
  is('Rock Dunder on foot on November 15', trip('perthon', 'foot', '2027-11-15', a, b), true);
  is('Rock Dunder on foot on November 16', trip('perthon', 'foot', '2027-11-16', a, b), false);
  is('Rock Dunder on foot on May 14', trip('perthon', 'foot', '2027-05-14', a, b), false);
  for (const kind of ['bicycle', 'atv', 'utv', 'motorcycle', 'car']) is('Rock Dunder, ' + kind, trip('perthon', kind, '2027-07-15', a, b), false);
  const land = read('layers/perthon/land.json').features.filter(f => /Rock Dunder/.test(f.properties.name || '')).map(f => f.properties.kind);
  is('Rock Dunder is not public land', land, ['Private reserve, open with a pass']);
} else console.log('Not tested, not here: perthon');
console.log(n - bad, 'of', n, 'right');
process.exit(bad ? 1 : 0);
