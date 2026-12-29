// Pieces of a cut road that the trip planner refuses to motors or bicycles only because the piece by itself seemed to lie in a wilderness, while the rest of the same road does not.
// Files built between 24f4a1f53 and the mend of in_wilderness() (tools/build_routes.py, 28 Dec 2026) can have them: build their planner file again.
//   node tools/check_cut_wild.js <routes.json> ...      prints the file, the metres lost to a car and to a bicycle, and the largest pieces
// Read from the finished file: pieces of one road share a point where nothing else meets, with the closure on one side.
// Two roads that really are mapped as two and meet so are listed too. So are pieces that rightly count, well inside a wilderness: look how far the edge is (the middle one over 60 m stays refused).
const fs = require('fs'), path = require('path'), W = require('../js/plan-worker.js');
const DAYS = [15, 115, 215, 315, 415, 515, 615, 715, 815, 915, 1015, 1115, 1215];
let files = 0;
for (const file of process.argv.slice(2)) {
  const g = W.join([W.unpack(JSON.parse(fs.readFileSync(file, 'utf8')))]), at = new Map(), up = [];
  const root = e => { while (up[e] !== e) e = up[e] = up[up[e]]; return e; };
  const key = k => g.pts[2 * k] + ',' + g.pts[2 * k + 1];
  for (let e = 0; e < g.e; e++) {
    up[e] = e;
    for (const k of [g.at[e], g.at[e + 1] - 1]) at.set(key(k), (at.get(key(k)) || []).concat(e));
  }
  const shut = e => /^\["X"|clos(ed|ure)/i.test(JSON.stringify(g.recs[g.rec[e]] || ''));
  for (const [a, b, more] of at.values())      // a cut has the closure on one side only
    if (b !== undefined && more === undefined && a !== b && g.name[a] === g.name[b] && g.row[a] === g.row[b] && g.rec[a] !== g.rec[b] && (shut(a) || shut(b))) up[root(a)] = root(b);
  const outside = new Set();
  for (let e = 0; e < g.e; e++) if (!(g.flag[e] & 4)) outside.add(root(e));
  const lost = { car: 0, bicycle: 0 }, list = [];
  for (let e = 0; e < g.e; e++) {
    if (!(g.flag[e] & 4) || !outside.has(root(e))) continue;
    const name = g.names[g.name[e]] || '', rec = g.recs[g.rec[e]], who = [];
    let m = 0;
    for (let k = g.at[e]; k < g.at[e + 1] - 1; k++) m += Math.hypot((g.pts[2 * k] - g.pts[2 * k + 2]) * Math.cos(g.pts[2 * k + 1] * Math.PI / 18e6), g.pts[2 * k + 1] - g.pts[2 * k + 3]) * 1.1132;
    for (const kind of Object.keys(lost)) {
      const may = flag => DAYS.some(d => W.judge(g.rows[g.row[e]], rec, flag, kind, d, rec ? W.sameRoad(name, rec) : undefined));
      if (may(g.flag[e] & ~4) && !may(g.flag[e])) { lost[kind] += m; who.push(kind); }
    }
    if (who.length) { const k = (g.at[e] + g.at[e + 1]) >> 1; list.push([Math.round(m), (g.pts[2 * k + 1] / 1e5).toFixed(5) + ',' + (g.pts[2 * k] / 1e5).toFixed(5), name, who.join('+')]); }
  }
  if (!list.length) continue;
  files++;
  console.log(`${path.dirname(file).split('/').slice(-2).join('/')}: car ${Math.round(lost.car)} m, bicycle ${Math.round(lost.bicycle)} m, ${list.length} pieces: ` + list.sort((a, b) => b[0] - a[0]).slice(0, 4).map(p => p.join(' ')).join('; '));
}
console.log(`${files} of ${process.argv.length - 2} planner files have such pieces`);
