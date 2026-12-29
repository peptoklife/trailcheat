// Land beside the main one: a road mostly on public land with a stretch of a First Nation's, of restricted or of gray land. The trip must name each with its own length.
//   node tools/test_lands.js
const W = require('../js/plan-worker.js');
const X = -80, Y = 45, K = Math.cos(Y * Math.PI / 180) * 111320, at = (m, n) => [X + m / K, Y + (n || 0) / 111132];
const R = p => p.map(v => Math.round(v * 1e5));
function net(flag, spans, land) {          // one road of 3 km, west to east
  const pts = [at(0), at(1000), at(3000)].map(R);
  return W.join([{ n: 2, e: 1, nx: Int32Array.of(pts[0][0], pts[2][0]), ny: Int32Array.of(pts[0][1], pts[2][1]), u: Int32Array.of(0), v: Int32Array.of(1), row: Uint16Array.of(0), name: Uint16Array.of(0), rec: Uint16Array.of(0),
    flag: Uint8Array.of(flag), len: Float32Array.of(3000), at: Int32Array.of(0, 3), pts: Int32Array.from(pts.flat()), tags: [['track', {}]], names: ['Long Road'], recs: [], stops: [], box: [X - 1, Y - 1, X + 1, Y + 1], land, spans: spans && W.spread(spans) }]);
}
const go = (g, a, b, kind, day, list) => { const l = W.solve(g, kind || 'foot', 710, [at(a), at(b)], [false, false], day, list)[0]; return l.ok ? ['tribal', 'military', 'ground'].map(k => Math.round(l.sums[k] / 10) * 10) : 'no way'; };
let bad = 0, good = 0;
function is(what, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) good++; else { bad++; console.log('WRONG', what, JSON.stringify(got), 'want', JSON.stringify(want)); } }
const mixed = [[0, 2, 1200, 1400], [0, 0, 2000, 2500], [0, 3, 2600, 2700]];
is('a file from before: by most of it', go(net(1), 0, 3000), [0, 0, 0]);
is('each stretch by itself', go(net(1, mixed), 0, 3000), [200, 100, 500]);
is('the other way round', go(net(1, mixed), 3000, 0), [200, 100, 500]);
is('Ontario', go(net(1, mixed, 'ON'), 0, 3000), [200, 100, 500]);
is('a trip that uses only a part', go(net(1, mixed), 0, 1300), [100, 0, 0]);
is('a trip that stops before it', go(net(1, mixed), 0, 1100), [0, 0, 0]);
is('mostly tribal land, with public land in it', go(net(2, [[0, 1, 0, 1000]]), 0, 3000), [2000, 0, 0]);
is('mostly gray, with tribal land in it', go(net(0, [[0, 2, 1000, 1500]]), 0, 3000), [500, 0, 2500]);
const unmarked = net(1, [[0, 0, 1041, 1090]]);
unmarked.rows[0] = ['unclassified', {surface: 'dirt'}];
is('unlisted dirt road crossing ground outside the public record', go(unmarked, 0, 3000, 'atv'), [0, 0, 50]);
is('the same dirt road before the crossing', go(unmarked, 0, 900, 'atv'), [0, 0, 0]);
is('the same dirt road on foot', go(unmarked, 0, 3000, 'foot'), [0, 0, 0]);
unmarked.rows[0] = ['unclassified', {surface: 'paved'}];
is('a paved road', go(unmarked, 0, 3000, 'atv'), [0, 0, 0]);
const partial = net(0, [[0, 1, 700, 1150], [0, 1, 1230, 3000]]);
partial.rows[0] = ['track', {motor_vehicle: 'designated', surface: 'dirt'}];
partial.recs.push(['B', 'Long Road', 'open', '']);
partial.rec[0] = 1;
partial.flag[0] = 16;
is('a nearby BLM line and a designation still need land access', go(partial, 0, 3000, 'atv'), [0, 0, 780]);
is('the public part of the same road', go(partial, 1500, 3000, 'atv'), [0, 0, 0]);
is('on foot on the same road', go(partial, 0, 3000, 'foot'), [0, 0, 780]);
const crossing = net(1, [[0, 0, 1041, 1090]]);
crossing.rows[0] = ['unclassified', {surface: 'dirt'}];
crossing.recs.push(['B', 'Long Road', 'open', '']);
crossing.rec[0] = 1;
is('listed BLM road with a gap in the land record', go(crossing, 0, 3000, 'atv'), [0, 0, 50]);
is('the same road before the gap', go(crossing, 0, 900, 'atv'), [0, 0, 0]);
is('only part of the gap', go(crossing, 0, 1070, 'atv'), [0, 0, 30]);
is('the same road on foot', go(crossing, 0, 3000, 'foot'), [0, 0, 0]);
const g = net(1, mixed), list = [{ id: 'x', area: 'x', by: 'T', link: '', read: '2026-12-28', names: ['Long Road'], box: [X - 0.01, Y - 0.01, X + 0.05, Y + 0.01], rules: [], shut: [{ name: 'The far end', who: 'all', on: ['long road'], in: [[...at(1300, -100), ...at(4000, 100)]] }] }];
is('cut where a closure begins', go(g, 0, 1290, 'foot', '2027-07-10', list), [90, 0, 0]);
console.log(`land inside a road: ${good} right, ${bad} wrong`);
process.exitCode = bad ? 1 : 0;
