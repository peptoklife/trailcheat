// The walker's rule in js/plan-worker.js: a trail may cross a road closed to walkers, up to 30 m of it, and never go along it. Made-up junctions.
//   node tools/test_crossings.js
const { crossings } = require('../js/plan-worker.js');
const T = ['path', {}], R = ['primary', { foot: 'no' }], ROWS = [T, R, ['primary', { foot: 'no', access: 'private' }], ['motorway', { foot: 'no' }], ['residential', {}], ['primary', { foot: 'no', 'foot:conditional': 'yes @ (Jul)' }]];
const net = list => ({ e: list.length, n: 20, rows: ROWS, row: list.map(l => l[0]), u: list.map(l => l[1]), v: list.map(l => l[2]), len: list.map(l => l[3]), shut: list.map(l => l[4]) });
const CASES = [      // [kind of way (ROWS), from, to, metres, closed that day], the pieces that may be crossed, what it is
  [[[0, 1, 2, 500], [1, 2, 3, 20], [0, 3, 4, 500]], [1], 'a trail on both sides'],
  [[[0, 1, 2, 500], [1, 2, 3, 20], [4, 3, 4, 500]], [1], 'a trail on one side, an open street on the other'],
  [[[4, 1, 2, 500], [1, 2, 3, 20], [4, 3, 4, 500]], [], 'no trail at all'],
  [[[0, 1, 2, 500], [1, 2, 3, 40], [0, 3, 4, 500]], [], 'more than 30 m'],
  [[[0, 1, 2, 500], [1, 2, 3, 25], [0, 3, 4, 500], [1, 3, 5, 25], [0, 5, 6, 500]], [], 'two short pieces in a row: 50 m along the road'],
  [[[0, 1, 2, 500], [1, 2, 3, 10], [0, 3, 4, 500], [1, 3, 5, 15], [0, 5, 6, 500]], [1, 3], 'two pieces of 25 m together'],
  [[[0, 1, 2, 500], [1, 2, 3, 20], [0, 3, 4, 500, true]], [], 'the trail beyond is closed that day'],
  [[[0, 1, 2, 500], [2, 2, 3, 20], [0, 3, 4, 500]], [], 'a private road'],
  [[[0, 1, 2, 500], [3, 2, 3, 20], [0, 3, 4, 500]], [], 'a motorway'],
  [[[0, 1, 2, 500], [5, 2, 3, 20], [0, 3, 4, 500]], [], 'a road with days of its own'],
];
let bad = 0;
for (const [list, want, what] of CASES) {
  const g = net(list), got = [...crossings(g, i => ROWS[g.row[i]][1].foot !== 'no' && !g.shut[i])].sort();
  if (JSON.stringify(got) !== JSON.stringify(want)) { bad++; console.log('WRONG', what, got, want); }
}
console.log(`crossings: ${CASES.length - bad} of ${CASES.length} cases right`);
process.exitCode = bad ? 1 : 0;
