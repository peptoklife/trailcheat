// Test the wildlife areas in layers/permits.json (tools/wildlife_areas.py) with real trips in the planner, for every closure of every area:
//   in      along the longest closed road inside, on a closed day: refused, or said to lie in the closure
//   maybe   along a road that may stay open: planned, and the doubt said
//   beside  along the nearest road that no closure of the place is about: planned, with no word of a closure
//   summer  the closed road again on a day outside the closure: as if there were no closure
//   node tools/check_wildlife.js --nets <folder with <id>.json, each a routes.json> [--store <folder>] [--worker <another plan-worker.js>] [--ids whma-,swa-] [-v]
const fs = require('fs'), path = require('path'), ROOT = path.join(__dirname, '..');
const arg = n => process.argv.includes(n) ? process.argv[process.argv.indexOf(n) + 1] : null, loud = process.argv.includes('-v');
const W = require(arg('--worker') ? path.resolve(arg('--worker')) : '../js/plan-worker.js'), read = f => JSON.parse(fs.readFileSync(f)), R = 1e5;
const ids = (arg('--ids') || 'whma-').split(','), rules = read(path.join(ROOT, 'layers/permits.json')).hikes.filter(h => ids.some(i => h.id.startsWith(i)) && Array.isArray(h.shut));
const areas = read(path.join(ROOT, 'layers/areas.json')).filter(a => a.files.includes('routes'));
const file = a => [arg('--nets') && path.join(arg('--nets'), a.id + '.json'), arg('--store') && a.from && path.join(arg('--store'), a.from, 'routes.json'), path.join(ROOT, 'layers', a.id, 'routes.json')].find(f => f && fs.existsSync(f));
const month = d => +d.slice(5, 7) * 100 + +d.slice(8), count = { right: 0, wrong: 0, none: 0 };
const say = (ok, ...w) => { count[ok ? 'right' : 'wrong']++; if (loud || !ok) console.log(ok ? 'right' : 'WRONG', ...w); };
const held = {};
function net(h) {
  const near = areas.filter(a => a.box[0] < h.box[2] + 0.03 && a.box[2] > h.box[0] - 0.03 && a.box[1] < h.box[3] + 0.03 && a.box[3] > h.box[1] - 0.03), gone = near.filter(a => !file(a)), have = near.filter(a => file(a)), key = have.map(a => a.id).join();
  if (gone.length) console.log(h.id, 'not here:', gone.map(a => a.id).join(', '));
  if (!held[key]) { Object.keys(held).forEach(k => delete held[k]); held[key] = have.length ? W.join(have.map(a => W.unpack(read(file(a))))) : null; }
  return held[key];
}
// Two spots on a road, a tenth of its points from each end
function spots(g, e) {
  const p = []; for (let i = g.at[e]; i < g.at[e + 1]; i++) p.push([g.pts[2 * i] / R, g.pts[2 * i + 1] / R]);
  const k = Math.cos(p[0][1] * Math.PI / 180), d = [0]; for (let i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot((p[i][0] - p[i - 1][0]) * k, p[i][1] - p[i - 1][1]));
  return [0.15, 0.85].map(f => { const t = f * d[d.length - 1], i = Math.max(1, d.findIndex(x => x >= t)), s = (t - d[i - 1]) / (d[i] - d[i - 1] || 1); return [0, 1].map(c => p[i - 1][c] + (p[i][c] - p[i - 1][c]) * s); });
}
const words = (g, e) => (g.names[g.name[e]] || 'a road without a name') + ' at ' + spots(g, e)[0].map(x => x.toFixed(4)).reverse().join(', ');
rules.forEach(h => {
  const raw = net(h); if (!raw) return;
  const g = W.cut(raw, [h]), found = W.closed(g, [h]), all = new Set(found.flatMap(c => [...c.edges]));
  // The day in the middle of the closure, and one half a year away
  h.shut.forEach((s, n) => {
    const key = h.id + '/' + n, on = found.find(c => c.key === key), kinds = s.who === 'all' ? ['foot', 'car'] : s.who === 'foot' ? ['foot'] : s.who === 'motor' || s.who === 'wheels' ? ['car', 'atv'] : s.who.includes('foot') ? ['foot'] : s.who.slice(0, 1);
    const days = []; for (let t = Date.UTC(2026, 11, 28); days.length < 366; t += 864e5) days.push(new Date(t).toISOString().slice(0, 10));
    const state = d => W.stands(s, d), shut = days.filter(d => /shut|unsure/.test(state(d))), free = days.filter(d => h.shut.every(x => !W.stands(x, d)));
    if (!shut.length) { say(false, key, 'is on no day of a year'); return; }
    const day = shut[Math.floor(shut.length / 2)], summer = free[Math.floor(free.length / 2)];
    const go = (kind, e, d, list) => { const l = W.solve(raw, kind, month(d), spots(g, e), [false, false], d, list)[0]; return { ok: l.ok, off: Math.max(...(l.off || [0])), km: (l.metres || 0) / 1000, why: l.why, said: [...new Set((l.around || []).concat((l.inside || []).flat()))], maybe: Object.keys(l.maybe || {}) }; };
    const along = (kind, e, d) => { const l = go(kind, e, d, []), k = l.km * 1000 / (0.7 * g.len[e]); return l.ok && l.off < 3 && k > 0.8 && k < 1.2; };      // this traveller goes along that very road when nothing is closed
    kinds.forEach(kind => {
      const inside = [...(on ? on.edges : [])].filter(e => g.len[e] > 60 && !h.shut.some((x, m) => m !== n && x.unsure && !s.unsure && (found.find(c => c.key === h.id + '/' + m) || { edges: new Set() }).edges.has && (found.find(c => c.key === h.id + '/' + m) || { edges: new Set() }).edges.has(e))).sort((a, b) => g.len[b] - g.len[a]).slice(0, 25);
      const e = inside.find(e => along(kind, e, day));      // the road itself is the way, when nothing is closed
      if (e === undefined) { count.none++; if (loud) console.log('none ', key, kind, 'no road there that this traveller may use anyway'); return; }
      const l = go(kind, e, day, [h]);
      if (s.unsure) say(l.ok && l.maybe.includes(key) || l.said.length > 0, key, kind, day, 'maybe:', words(g, e), JSON.stringify(l));
      else say(l.said.includes(key), key, kind, day, 'in:', words(g, e), l.ok ? 'held: begins or ends in it' : 'refused, ' + l.why, l.said.join());
      if (summer) { const m = go(kind, e, summer, [h]), o = go(kind, e, summer, []); say(m.ok === o.ok && !m.said.length && !m.maybe.length, key, kind, summer, 'summer:', words(g, e), JSON.stringify(m)); }
    });
    if (n) return;
    const mid = [(h.box[0] + h.box[2]) / 2, (h.box[1] + h.box[3]) / 2], rings = h.shape.flat(), k = Math.cos(mid[1] * Math.PI / 180);
    const far = p => Math.min(...rings.map(r => { let m = 9; for (let i = 1; i < r.length; i++) { const ax = (r[i - 1][0] - p[0]) * k, ay = r[i - 1][1] - p[1], bx = (r[i][0] - p[0]) * k, by = r[i][1] - p[1], vx = bx - ax, vy = by - ay, t = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / (vx * vx + vy * vy || 1))); m = Math.min(m, Math.hypot(ax + t * vx, ay + t * vy)); } return m; }));
    const beside = []; for (let e = 0; e < g.e; e++) { if (all.has(e) || g.len[e] < 200) continue; const x = g.pts[2 * g.at[e]] / R, y = g.pts[2 * g.at[e] + 1] / R; if (x < h.box[0] - 0.03 || x > h.box[2] + 0.03 || y < h.box[1] - 0.03 || y > h.box[3] + 0.03) continue; const p = spots(g, e); beside.push([Math.max(far(p[0]), far(p[1])), e]); }
    beside.sort((a, b) => a[0] - b[0]);
    kinds.forEach(kind => {
      const b = beside.slice(0, 40).find(b => !(kind === 'foot' && /^(motorway|trunk)/.test(g.rows[g.row[b[1]]][0])) && along(kind, b[1], day));
      if (!b) { count.none++; console.log('none ', key, kind, 'no open road beside it'); return; }
      const l = go(kind, b[1], day, [h]);
      say(l.ok && !l.said.length && !l.maybe.length, key, kind, day, 'beside:', words(g, b[1]), Math.round(b[0] * 111000) + ' m off', JSON.stringify(l));
    });
  });
});
console.log(`${rules.length} areas: ${count.right} trips right, ${count.wrong} wrong; ${count.none} times no road to try`);
process.exit(count.wrong ? 1 : 0);
