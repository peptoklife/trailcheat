/* Idaho Parks' record against a line that the land's own agency lists (p.bars, js/vehicles.js):
     node tools/check_bars.js
   - bars() in tools/build_routes.py reads the words as barred() in js/vehicles.js: every line of every area on this computer, both ways.
   - The planner's files carry them, and the planner never calls such a line listed. */
'use strict';
const fs = require('fs'), path = require('path'), { execFileSync } = require('child_process'), ROOT = path.join(__dirname, '..');
const V = require(path.join(ROOT, 'js', 'vehicles.js')), W = require(path.join(ROOT, 'js', 'plan-worker.js'));
const F = JSON.parse(/var F = (\{[\s\S]*?\});/.exec(fs.readFileSync(path.join(ROOT, 'js', 'plan-worker.js'), 'utf8').replace(/\/\/.*$/gm, ''))[1].replace(/(\w+):/g, '"$1":'));
const areas = JSON.parse(fs.readFileSync(path.join(ROOT, 'layers', 'areas.json'))), lines = [], where = [];
let bad = 0, seen = 0, carried = 0, crossed = 0;
const say = (...a) => { if (bad++ < 12) console.log('BAD', ...a); };
const LAYERS = ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'], kinds = { car: 'c', motorcycle: 'm', atv: 'a', utv: 'u' };
areas.forEach(a => {
  const dir = a.from ? path.join(ROOT, 'workshop', 'storage-files', a.from) : path.join(ROOT, 'layers', a.id), want = new Set();
  LAYERS.filter(l => a.files.includes(l)).forEach(l => {
    const f = path.join(dir, l + '.json');
    if (!fs.existsSync(f)) { console.log('not on this computer:', a.id, l); return; }
    const text = fs.readFileSync(f, 'utf8');
    if (!/"(state|said)":/.test(text)) return;
    JSON.parse(text).features.forEach(x => { const p = x.properties; if (p.state || p.said) { lines.push(p); where.push([a.id, l]); if (V.barred({ ...p }).bars) want.add(l); } });
  });
  if (!a.files.includes('routes') || !fs.existsSync(path.join(dir, 'routes.json'))) return;
  const recs = JSON.parse(fs.readFileSync(path.join(dir, 'routes.json'))).recs;
  recs.forEach(r => {
    const bars = r[0] === 'B' ? r.slice(4).find(w => w !== 'land') : /^[RT]$/.test(r[0]) ? r[10] : '';
    if (r[0] === 'B' && r.includes('land', 4)) {              // state or private land, which BLM's list does not cover: never called listed
      crossed++;
      Object.keys(kinds).forEach(k => ['track', 'path', 'primary'].forEach(cls => { const j = W.judge([cls, {}], r, 1, k, 715); if (j && j.say & F.listed) say('listed though not on BLM land', a.id, k, cls, JSON.stringify(r)); }));
    }
    if (!bars) return;
    carried++;
    if (!/^c?m?a?u?$/.test(bars)) say('letters', a.id, JSON.stringify(r));
    Object.keys(kinds).forEach(k => [115, 520, 715, 1110].forEach(d => ['track', 'path', 'primary'].forEach(cls => {
      const j = W.judge([cls, {}], r, 1, k, d);
      if (bars.includes(kinds[k]) && j && j.say & F.listed) say('listed though Idaho Parks shuts it', a.id, k, d, cls, JSON.stringify(r));
      if (bars.includes(kinds[k]) && j && j.say & F.clear) say('called listed for high clearance', a.id, k, d, JSON.stringify(r));
      const free = r[0] === 'B' ? r.filter((w, i) => i < 4 || w === 'land') : r.map((w, i) => i === 10 ? '' : w), was = W.judge([cls, {}], free, 1, k, d);
      if (cls === 'track' && !(r[0] === 'B' && r.includes('land', 4)) && bars.includes(kinds[k]) && was && was.say & F.listed && !(j && j.say & F.doubt && !(j.say & F.wide) && j.cost > 3 * was.cost)) say('no doubt said', a.id, k, d, JSON.stringify(r));
      if (!bars.includes(kinds[k]) && JSON.stringify(j) !== JSON.stringify(was)) say('another vehicle touched', a.id, k, d, JSON.stringify(r));
    })));
  });
});
const py = JSON.parse(execFileSync('python3', ['-c', 'import sys,json; sys.path.insert(0,"tools"); import build_routes; print(json.dumps([build_routes.bars(p) for p in json.load(sys.stdin)]))'],
  { cwd: ROOT, input: JSON.stringify(lines), maxBuffer: 1 << 28 }));
lines.forEach((p, i) => { const js = V.barred({ ...p }).bars || ''; if (js) seen++; if (js !== py[i]) say('the two readings differ', where[i].join(' '), js, py[i], JSON.stringify(p)); });
const bits = Object.entries(F).filter(([n]) => n !== 'limit' && n !== 'ends').map(([, v]) => v);
if (new Set(bits).size !== bits.length) say('two flags share a bit');
console.log(lines.length + ' lines with words of Idaho Parks, ' + seen + ' shut a vehicle out; ' + carried + ' planner records carry it, ' + crossed + ' are on land that BLM does not list: ' + (bad ? bad + ' BAD' : 'OK'));
process.exitCode = bad ? 1 : 0;
// Kept because a review found them: a note with a season on a line Idaho Parks shuts, dates for high clearance only, passenger cars only
{
  const t = (n, ok) => { if (!ok) { console.log('BAD', n); process.exitCode = 1; } };
  let j = W.judge(['track', { motorcycle: 'yes' }], ['B', '', 'All vehicles', 'State record: Closed January 1 - July 31', 'cmau'], 1, 'motorcycle', 815);
  t('a season in the note hides the doubt', j && j.say & F.doubt && !(j.say & F.listed));
  j = W.judge(['track', {}], ['R', 'A', '1', '', '', '', '', '01/01-12/31', '', '', 'c'], 1, 'car', 715);
  t('high clearance called listed', j && j.say & F.doubt && !(j.say & F.clear));
  t('passenger cars without the warning', V.doubted('mvum_roads', V.settle(V.barred({ symbol: '1', car: '01/01-12/31', undated: 'high', state: 'Wide trail: UTVs, ATVs and motorcycles' }))) === 'c');
}
// BLM lists it, and Idaho Parks adds a season: every place says "not certain" on an open day, and out of season it is shut
{
  const t = (n, ok) => { if (!ok) { console.log('BAD', n); process.exitCode = 1; } }, note = 'State record: Closed January 1 - July 31', row = JSON.stringify;
  const lets = { 'Motorcycle single track': 'm', 'ATV trail': 'ma', 'UTV trail': 'mau', 'All vehicles': 'cmau' };
  const lines = Object.keys(lets).map(use => ['trails', { motor: true, use, note }, lets[use]]).concat([['trails', { motor: true, use: 'ATV trail', note: 'BLM: Motorcycles and ATVs. ' + note }, 'ma'], ['roads_added', { open: true, kind: 'open', note }, 'cmau']]);
  const free = [['trails', { motor: true, use: 'ATV trail', note: 'BLM: Closed January 1 - July 31' }], ['trails', { motor: true, use: 'ATV trail', by: 'x', note }], ['trails', { motor: true, note }], ['trails', { motor: true, use: 'ATV trail', note: 'State record: motor vehicles allowed, kinds not listed' }]];
  const py = JSON.parse(execFileSync('python3', ['-c', 'import sys,json; sys.path.insert(0,"tools"); import build_routes; print(json.dumps([build_routes.bars(p) for p in json.load(sys.stdin)]))'], { cwd: ROOT, input: row(lines.concat(free).map(l => l[1])) }));
  lines.forEach(([l, p, who], i) => {
    t('no bars: ' + row(p), V.barred({ ...p }).bars === 'cmau' && py[i] === 'cmau');                 // js/ride.js draws it dashed by these
    t('popup without the warning: ' + row(p), V.doubted(l, V.barred({ ...p })) === who.split('').sort((a, b) => 'cmau'.indexOf(a) - 'cmau'.indexOf(b)).join(''));
    if (/^BLM/.test(p.note)) return;
    const r = ['B', '', p.use || 'road', p.note, 'cmau'];
    Object.keys(kinds).filter(k => who.includes(kinds[k])).forEach(k => {
      const j = W.judge(['track', {}], r, 1, k, 815);
      t('planner, open day: ' + k + row(r), j && j.say & F.doubt && !(j.say & (F.listed | F.norec)));
      t('planner, closed day: ' + k + row(r), W.judge(['track', {}], r, 1, k, 515) === null);
    });
  });
  free.forEach(([, p], i) => t('bars without a reason: ' + row(p), !V.barred({ ...p }).bars && !py[lines.length + i]));
}
