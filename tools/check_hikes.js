// The trip planner against the official lengths of famous day hikes, worst first. data/known_hikes.json: [name, official miles (one way, or the whole loop), [lat, lon], ...].
// The lengths are facts from the pages of the agencies that keep the trails (National Park Service, Forest Service, BLM, Fish and Wildlife Service, state parks) and the Superior Hiking
// Trail Association (27 and 28 Dec 2026); points between make a loop go round. The first point is the trailhead.
//   node tools/check_hikes.js [text in the name]
// Each hike is planned there and back again (the two must agree), and its trailhead must be tied to a road a car may use: Cathedral Rock hung loose at its parking lot.
// Exit code 1 when a hike is more than 25 percent off, differs by direction, or its trailhead hangs loose. More than 15 percent off is marked with a star.
// Reads each square as the site serves it: layers/ (or git), workshop/storage-files/, or the storage itself.
const fs = require('fs'), cp = require('child_process'), path = require('path'), R = path.join(__dirname, '..'), W = require('../js/plan-worker.js');
const areas = JSON.parse(fs.readFileSync(R + '/layers/areas.json')), only = process.argv[2] || '', kept = new Map();
const MILE = 1609.34, DAY = 715, DATE = '2027-07-15', TIED = 400;          // metres a walk to the road may be longer than the straight line
async function roads(a) {
  const near = [a.from ? `/workshop/storage-files/${a.from}routes.json` : `/layers/${a.id}/routes.json`].map(f => R + f).find(f => fs.existsSync(f));
  if (near) return JSON.parse(fs.readFileSync(near));
  if (!a.from) return JSON.parse(cp.execFileSync('git', ['show', `HEAD:layers/${a.id}/routes.json`], { cwd: R, maxBuffer: 1e9 }));       // not laid out in this copy
  const got = await fetch('https://files.trailcheat.com/' + a.from + 'routes.json');
  if (!got.ok) throw new Error(a.id + ': ' + got.status);
  return got.json();
}
function walk(g, at) {          // metres, or why there is no way
  const legs = W.solve(g, 'foot', DAY, at, at.map(() => false), DATE), bad = legs.find(l => !l.ok);
  return bad ? bad.why : legs.reduce((s, l) => s + l.metres, 0);
}
function loose(g, [lon, lat]) { // the walk from the trailhead to the nearest road for cars, when it is far longer than it should be
  let best = [1e9], kx = 111320 * Math.cos(lat * Math.PI / 180);
  for (let e = 0; e < g.e; e++) {
    const [kind, tags] = g.rows[g.row[e]];
    if (/path|footway|bridleway|cycleway|steps/.test(kind) || /^(no|private)$/.test(tags.motorcar || tags.motor_vehicle || tags.vehicle || tags.access || '')) continue;
    for (let i = g.at[e]; i < g.at[e + 1] - 1; i++) {
      const [ax, ay, bx, by] = [0, 1, 2, 3].map(k => (g.pts[2 * i + k] / 1e5 - (k % 2 ? lat : lon)) * (k % 2 ? 111320 : kx)), dx = bx - ax, dy = by - ay;
      const t = Math.max(0, Math.min(1, -(ax * dx + ay * dy) / (dx * dx + dy * dy || 1))), x = ax + t * dx, y = ay + t * dy, d = Math.hypot(x, y);
      if (d < best[0]) best = [d, [lon + x / kx, lat + y / 111320]];
    }
  }
  if (best[0] > 150) return '';          // no road at the trailhead itself: it starts from another trail, or the road is across a river
  const m = walk(g, [[lon, lat], best[1]]);
  return typeof m === 'string' ? `no way to the road ${best[0].toFixed(0)} m away` : m > best[0] + TIED ? `the road is ${best[0].toFixed(0)} m away, the walk to it ${(m / MILE).toFixed(1)} miles` : '';
}
(async () => {
  const out = [];
  for (const [name, miles, ...pts] of JSON.parse(fs.readFileSync(R + '/data/known_hikes.json'))) {
    if (!name.includes(only)) continue;
    const at = pts.map(p => [p[1], p[0]]);
    try {
      const nets = [], near = W.areasFor(areas, at, 0.12);
      for (const a of near) { if (!kept.has(a.id)) kept.set(a.id, W.unpack(await roads(a))); nets.push(kept.get(a.id)); }
      const g = W.join(nets), there = walk(g, at), back = walk(g, at.slice().reverse()), no = [there, back].find(m => typeof m === 'string');
      const off = no ? 99 : there / MILE / miles - 1, turned = !no && Math.abs(there - back) > 0.02 * there, hangs = loose(g, at[0]);
      out.push({ off, bad: !!no || Math.abs(off) > 0.25 || turned || !!hangs, text: `${no ? 'no route: ' + no : (there / MILE).toFixed(2) + ' miles'}, official ${miles}   ${name} (${near.map(a => a.id).join(', ')})` +
        (turned ? `   THE OTHER WAY ${(back / MILE).toFixed(2)}` : '') + (hangs ? `   LOOSE TRAILHEAD: ${hangs}` : '') });
    } catch (e) { out.push({ off: 0, missed: true, text: `not checked   ${name}: ${e.message}` }); }
  }
  out.sort((a, b) => Math.abs(b.off) - Math.abs(a.off));
  out.forEach(o => console.log((o.missed ? '' : (Math.abs(o.off) > 0.15 ? '* ' : '') + (o.off * 100).toFixed(0) + '%').padStart(8) + '  ' + o.text));
  const n = f => out.filter(f).length, missed = n(o => o.missed);
  console.log(`${out.length - missed} hikes checked both ways: ${n(o => Math.abs(o.off) > 0.15)} more than 15 percent off, ${n(o => Math.abs(o.off) > 0.25)} more than 25; ` +
    `${n(o => /LOOSE/.test(o.text))} trailheads hang loose, ${n(o => /OTHER WAY/.test(o.text))} differ by direction, ${missed} not checked`);
  process.exitCode = missed || n(o => o.bad) ? 1 : 0;
})();
