/* Compares what the site says about the routes in a sample (tools/check_vehicles.py --ask) with the Forest Service's own records:
     node tools/check_vehicles.js sample.json [--before <folder with the site as it was before js/vehicles.js>]
   The record is read here once more, in its own words, on purpose: not with the code that is being tested.
   Always checked with it: the records of tools/check_vehicles_cases.json (kept because each was wrong once), and that popup, filter and planner
   say the same about every route of every area on this computer.
   For a jeep, a passenger car, an ATV and a motorcycle, on January 15, May 20, July 15 and November 10. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const before = process.argv.indexOf('--before'), ROOT = before > 0 ? process.argv[before + 1] : path.join(__dirname, '..');
const NOW = path.join(__dirname, '..'), sample = JSON.parse(fs.readFileSync(process.argv[2]));
const read = (...p) => fs.readFileSync(path.join(...p), 'utf8');

// ---- The site: its planner, and the filter expression of "What are you driving?"
const box = { atob: s => Buffer.from(s, 'base64').toString('latin1'), console };
box.self = box; vm.createContext(box);
box.importScripts = f => vm.runInContext(read(ROOT, 'js', f), box);
if (before < 0) box.importScripts('vehicles.js');
vm.runInContext(read(ROOT, 'js', 'plan-worker.js').replace(/^'use strict';/m, ''), box);
const ride = read(ROOT, 'js', 'ride.js'), expr = vm.runInContext('(' + /  function open\(field, d\) \{[\s\S]*?\n  \}\n/.exec(ride)[0] + ')', box);
const says = { all: a => a.every(Boolean), any: a => a.some(Boolean), '!': a => !a[0], '==': a => a[0] === a[1], '<=': a => a[0] <= a[1], '>=': a => a[0] >= a[1],
  '+': a => a.reduce((x, y) => x + y), '*': a => a[0] * a[1], length: a => a[0].length, slice: a => a[0].slice(a[1], a[2]), in: a => a[1].includes(a[0]) };
function run(e, p) {
  if (!Array.isArray(e)) return e;
  if (e[0] === 'literal') return e[1];
  if (e[0] === 'get') return p[e[1]] === undefined ? null : p[e[1]];
  if (e[0] === 'coalesce') return e.slice(1).map(x => run(x, p)).find(x => x !== null);
  if (e[0] === 'case') return run(e[1], p) ? run(e[2], p) : run(e[3], p);
  if (e[0] === 'to-number') { const n = Number(run(e[1], p)); return Number.isNaN(n) ? e[2] : n; }
  if (!says[e[0]]) throw new Error('operator ' + e[0]);
  return says[e[0]](e.slice(1).map(x => run(x, p)));
}
const LETTER = { jeep: 'c', sedan: 'c', motorcycle: 'm', atv: 'a', utv: 'u' };
const NARROW = ['7', '8', '16', '17'];
function filter(p, kind, d) {                   // as filters() in js/ride.js
  if ((p.bars || '').includes(LETTER[kind] || 'c') && filter({ ...p, bars: '' }, kind, d) === 'open') return 'unknown';      // doubt in filters(): dashed
  if (kind === 'utv') return !NARROW.includes(p.symbol) && run(expr('atv', d), p) ? 'open' : run(expr('ask_utv', d), p) ? 'unknown' : 'closed';
  const f = (kind === 'jeep' && before > 0) || kind === 'sedan' ? 'car' : kind;
  if (run(expr(f, d), p)) return 'open';
  return before < 0 && run(expr('ask_' + (kind === 'jeep' ? 'car' : kind), d), p) ? 'unknown' : 'closed';
}
const files = {};
function layer(area, name) {
  const key = area + '/' + name;
  if (!(key in files)) {
    const a = JSON.parse(read(ROOT, 'layers', 'areas.json')).find(x => x.id === area);
    const at = !a.from ? [path.join(ROOT, 'layers', area)] : [...['storage-files', 'storage-vehicle-classes'].map(s => path.join(NOW, 'workshop', s, a.from)), path.join(require('os').homedir(), '.cache/trailcheat/stored', a.from)];
    files[key] = JSON.parse(read(at.find(p => fs.existsSync(p)), name + '.json'));
  }
  return files[key];
}
function planner(rec, kind, d, cls) {           // on a plain track in the national forest
  const j = box.judge([cls || 'track', {}], rec, 1, kind === 'jeep' ? 'car' : kind, d), F = box.F;
  return !j ? 'closed' : j.say & F.listed ? 'open' : j.say & (F.norec | F.wide | (F.doubt || 0)) ? 'unknown' : 'said nothing';
}

// ---- The record itself
function on(text, d) {
  const all = [...String(text || '').matchAll(/(\d+)\/(\d+)\s*-\s*(\d+)\/(\d+)/g)].map(m => m.slice(1).map(Number));
  if (!all.length) return null;
  return all.some(([a, b, c, e]) => { const from = a * 100 + b, to = c * 100 + e; return from <= to ? d >= from && d <= to : d >= from || d <= to; });
}
function truth(r, kind, d) {
  const v = said(r, kind, d), year = k => on(r[k + '_datesopen'], 115) === null || /^\s*0?1\/0?1\s*-\s*12\/31\s*$/.test(r[k + '_datesopen']);
  // "Seasonal" in the rule and no season in any of its dates: open some of the year, and nobody can say when
  return v === 'open' && /Seasonal/i.test(r.mvum_symbol_name || '') && ['passengervehicle', 'highclearancevehicle', 'fourwd_gt50', 'atv', 'motorcycle'].every(year) ? 'unknown' : v;
}
function said(r, kind, d) {
  const rule = r.mvum_symbol_name || '', get = k => on(r[k + '_datesopen'], d), isOpen = k => /open/i.test(r[k] || '');
  const word = v => v ? 'open' : 'closed', every = /open to all vehicles/i.test(rule), highway = /highway legal/i.test(rule);
  const narrow = /50"/.test(rule), bikes = /open to motorcycles/i.test(rule);
  if (kind === 'jeep' || kind === 'sedan') {
    if (narrow || bikes) return 'closed';
    const car = get('passengervehicle'), high = get('highclearancevehicle'), wide = on(r.fourwd_gt50_datesopen, d);
    if (kind === 'sedan' && /Seasonal/.test(rule) && car && high !== null && on(r.passengervehicle_datesopen, 0) === false && DAYS.every(x => on(r.passengervehicle_datesopen, x))) return word(high);      // all year on a seasonal road
    if (kind === 'sedan') return car !== null ? word(car) : every || highway || isOpen('passengervehicle') ? 'unknown' : 'closed';
    if (high !== null) return word(high);
    if (car !== null) return car ? 'unknown' : 'closed';                       // sedans listed, the jeep's class not
    if (wide !== null) return /Black Hills/.test(r.forestname) && !every ? 'closed' : wide ? 'unknown' : 'closed';      // 62 inches
    return every || highway || isOpen('passengervehicle') || isOpen('highclearancevehicle') ? 'unknown' : 'closed';
  }
  if (highway || (kind === 'atv' && bikes)) return 'closed';
  const v = get(kind);
  return v !== null ? word(v) : every || narrow || isOpen(kind) || (kind === 'motorcycle' && bikes) ? 'unknown' : 'closed';
}
function popup(p, kind, d) {                    // its lines, and the warning that Idaho Parks' record shuts this vehicle out
  const v = lines(p, kind, d);
  return before < 0 && v === 'open' && box.VEHICLES.doubted('mvum_roads', p).includes(LETTER[kind]) ? 'unknown' : v;
}
function lines(p, kind, d) {
  if (before > 0) { const v = on(p[kind === 'jeep' || kind === 'sedan' ? 'car' : kind], d); return v ? 'open' : 'closed'; }
  const w = box.VEHICLES.words(p), one = n => (w.find(x => n.test(x[1])) || [])[2];
  const t = kind === 'jeep' ? one(/^Jeeps/) : kind === 'sedan' ? one(/^Passenger cars/) || one(/^Jeeps, cars/) : one(kind === 'utv' ? /^UTVs/ : kind === 'atv' ? /^ATVs/ : /^Motorcycles/);
  if (/only 50 inches/.test(t)) return 'closed';             // a UTV over 50 inches
  if (/^unknown|^part of the year/.test(t)) return /For others: (?!all year)/.test(t) && !on(t.replace(/ to /g, '-'), d) ? 'closed' : 'unknown';
  if (/^not /.test(t)) return 'closed';
  const now = /^all year/.test(t) || on(t.replace(/ to /g, '-'), d);
  return !now ? 'closed' : /4x4s over 50 inches/.test(t) ? 'unknown' : 'open';
}

const twice = new Set(), hidden = new Set(), DAYS = [115, 520, 715, 1110], wrong = {}, routes = {}, shown = [];
let asked = 0, none = 0, unlike = 0;
// The same route in the files of today: a square may have been built again since the sample was asked, so its place in the file can be another.
function now(s) {
  let list;
  try { list = layer(s.area, s.layer).features; } catch (e) { if (e instanceof SyntaxError) throw e; return null; }      // null: the square's files are not on this computer
  const same = f => f && ['id', 'symbol', 'name'].every(k => f.properties[k] === s.ours[k]);
  const near = f => { const g = f.geometry; return (g.type === 'LineString' ? [g.coordinates] : g.coordinates).some(l => l.some((q, i) => { const o = l[i - 1] || q; return s.at[0] >= Math.min(o[0], q[0]) - 1e-4 && s.at[0] <= Math.max(o[0], q[0]) + 1e-4 && s.at[1] >= Math.min(o[1], q[1]) - 1e-4 && s.at[1] <= Math.max(o[1], q[1]) + 1e-4; })); };
  const hit = same(list[s.n]) && near(list[s.n]) ? list[s.n] : list.find(f => same(f) && near(f));
  return hit ? hit.properties : null;
}
let gone = 0;
sample.forEach(s => {
  if (!s.records.length) { none++; return; }
  const raw = now(s);
  if (!raw) { gone++; return; }
  const p = { ...raw };
  if (before > 0) { const no = ['9', '10'].includes(p.symbol) ? ['car', 'atv'] : NARROW.includes(p.symbol) ? ['car'] : ['3', '4'].includes(p.symbol) ? ['atv', 'motorcycle'] : []; no.forEach(k => delete p[k]); }
  else box.VEHICLES.settle(box.VEHICLES.barred(p));
  const kinds = ['jeep', 'sedan', 'atv', 'motorcycle'], rows = layer(s.area, 'routes').recs;
  const six = [s.layer === 'mvum_roads' ? 'R' : 'T', null, null, raw.car || '', raw.motorcycle || '', raw.atv || '', raw.park || '', raw.jeep || '', raw.wide || '', raw.undated || ''];      // without bars: they are on Idaho's records only
  const rec = rows.find(r => r[0] === six[0] && (r[1] === (raw.name || '') || r[1] === raw.id) && r[2].split('/')[0] === raw.symbol && six.every((v, i) => i < 3 || (r[i] || '') === v));
  asked++;
  const bad = {};
  kinds.forEach(kind => DAYS.forEach(d => {
    const want = new Set(s.records.map(r => truth(r, kind, d)));
    if (want.size > 1) twice.add(s);            // two records on one line that differ: either may be shown
    const t = [...want].join(' or '), got = { popup: popup(p, kind, d) };
    if (kind !== 'sedan') { got.filter = filter(p, kind, d); if (rec) got.planner = planner(rec, kind, d); }
    // A blank class on a day that every class with dates is shut: hidden on purpose, stricter than "unknown". Counted, not wrong.
    const dated = s.records.flatMap(r => ['passengervehicle', 'highclearancevehicle', 'fourwd_gt50', 'atv', 'motorcycle'].map(k => on(r[k + '_datesopen'], d))).filter(v => v !== null);
    const off = want.has('unknown') && dated.length && !dated.includes(true);
    Object.keys(got).forEach(k => { if (off && got[k] === 'closed') hidden.add(s); else if (!want.has(got[k])) (bad[k] = bad[k] || new Set()).add(kind + ': says ' + got[k] + ', record ' + t); });
  }));
  if (!rec) unlike++;
  routes[s.why] = routes[s.why] || { asked: 0, wrong: 0 };
  routes[s.why].asked++;
  if (Object.keys(bad).length) {
    routes[s.why].wrong++;
    Object.entries(bad).forEach(([k, set]) => set.forEach(x => { const n = s.why + ' | ' + k + ' | ' + x; wrong[n] = (wrong[n] || 0) + 1; }));
    shown.push([s.state, s.area, s.layer, s.at.join(), raw.id, raw.symbol, JSON.stringify(raw), JSON.stringify(s.records[0])].join(' '));
  }
});
console.log(asked + ' routes compared, ' + none + ' with no record of that number at the service now, ' + unlike + ' that no road of the planner carries, ' + twice.size + ' on two records that differ (either is accepted), ' + hidden.size + ' hidden for a class without dates while all the others are shut');
console.log(routes); console.log(wrong);

// ---- The kept records, and the three against each other
const recOf = (l, p) => [l === 'mvum_roads' ? 'R' : 'T', p.name || p.id || '', p.symbol + (/62 inches/.test(p.rule || '') ? '/62' : ''), p.car || '', p.motorcycle || '', p.atv || '', p.park || '', p.jeep || '', p.wide || '', [p.undated, p.differ ? 'parks' : ''].filter(Boolean).join(' '), box.VEHICLES.barred({ ...p }).bars || ''];
let split = 0, cases = 0, seen = new Set();
function agree(l, raw, where) {
  const key = JSON.stringify([raw.symbol, raw.rule, raw.car, raw.motorcycle, raw.atv, raw.jeep, raw.wide, raw.undated, !!raw.differ, raw.state, raw.said, raw.note]);
  if (seen.has(key)) return;
  seen.add(key);
  const p = box.VEHICLES.settle(box.VEHICLES.barred({ ...raw })), rec = recOf(l, raw);
  ['jeep', 'utv', 'atv', 'motorcycle'].forEach(kind => DAYS.forEach(d => {
    const got = [popup(p, kind, d), filter(p, kind, d), planner(rec, kind, d)], path = planner(rec, kind, d, 'path');
    // A jeep on a path that no record settles stays refused; everything else on a path is as on a track
    if (new Set(got).size > 1 || (path !== got[2] && !(kind === 'jeep' && got[2] === 'unknown' && path === 'closed'))) { if (split++ < 8) console.log('NOT THE SAME', where, kind, d, got.join(', '), 'path ' + path, JSON.stringify(raw)); }
    if (got[2] === 'unknown') {
      const cost = r => box.judge(['track', {}], r, 1, kind === 'jeep' ? 'car' : kind, d).cost;
      if (cost(rec) < 5 * cost(['R', 'x', '1', '01/01-12/31', '01/01-12/31', '01/01-12/31'])) { split++; console.log('TOO CHEAP for a road nobody knows', where, kind, d); }
    }
  }));
}
if (before < 0) {
  JSON.parse(read(NOW, 'tools', 'check_vehicles_cases.json')).forEach(c => {
    const p = box.VEHICLES.settle({ ...c.ours }), dated = d => ['passengervehicle', 'highclearancevehicle', 'fourwd_gt50', 'atv', 'motorcycle'].map(k => on(c.record[k + '_datesopen'], d)).filter(v => v !== null);
    ['jeep', 'atv', 'motorcycle'].forEach(kind => DAYS.forEach(d => {
      const want = truth(c.record, kind, d), got = [popup(p, kind, d), filter(p, kind, d), planner(recOf(c.layer, c.ours), kind, d)];
      got.forEach(g => { if (g !== want && !(want === 'unknown' && g === 'closed' && !dated(d).includes(true))) { cases++; console.log('KEPT RECORD WRONG', c.record.id, c.record.name, kind, d, 'says', got.join(', '), 'record', want); } });
    }));
    agree(c.layer, c.ours, c.record.id);
  });
  JSON.parse(read(ROOT, 'layers', 'areas.json')).forEach(a => ['mvum_roads', 'mvum_trails'].filter(l => a.files.includes(l)).forEach(l => {
    let d; try { d = layer(a.id, l); } catch (e) { console.log('not on this computer:', a.id); return; }
    d.features.forEach(f => agree(l, f.properties, a.id + ' ' + f.properties.id));
  }));
  console.log(seen.size + ' different records: popup, filter and planner differ ' + split + ' times; the kept records are wrong ' + cases + ' times');
}
if (process.argv.includes('--show')) console.log(shown.slice(0, 25).join('\n'));
if (sample.length) console.log(sample.length + ' routes in the sample: ' + asked + ' compared, ' + none + ' without a record there, ' + gone + ' no longer in the files');
if (gone > sample.length / 4) console.log('TOO MANY are gone: ask for a new sample (tools/check_vehicles.py --ask)');
process.exitCode = shown.length || split || cases || gone > sample.length / 4 ? 1 : 0;
