/* Compares what the site says about the routes in a sample (tools/check_vehicles.py --ask) with the Forest Service's own records:
     node tools/check_vehicles.js sample.json [--before <folder with the site as it was before js/vehicles.js>] [--only square,square]
   The record is read here once more, in its own words, on purpose: not with the code that is being tested.
   Always checked with it: the records of tools/check_vehicles_cases.json (kept because each was wrong once), and that popup, filter and planner
   say the same about every route of every area on this computer.
   For a jeep, a passenger car, an ATV and a motorcycle, on January 15, May 20, July 15 and November 10. */
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const before = process.argv.indexOf('--before'), ROOT = before > 0 ? process.argv[before + 1] : path.join(__dirname, '..');
const only = process.argv.indexOf('--only') > 0 ? process.argv[process.argv.indexOf('--only') + 1].split(',') : null;      // some squares, for a quick look
const NOW = path.join(__dirname, '..'), sample = JSON.parse(fs.readFileSync(process.argv[2]));
const read = (...p) => fs.readFileSync(path.join(...p), 'utf8');

// ---- The site: its planner, and the filter expression of "What are you driving?"
const box = { atob: s => Buffer.from(s, 'base64').toString('latin1'), console };
box.self = box; vm.createContext(box);
box.importScripts = f => vm.runInContext(read(ROOT, 'js', f), box);
if (before < 0) box.importScripts('vehicles.js');
vm.runInContext(read(ROOT, 'js', 'plan-worker.js').replace(/^'use strict';/m, ''), box);
const ride = read(ROOT, 'js', 'ride.js'), expr = before > 0 ? vm.runInContext('(' + /  function open(?:On)?\(field, d\) \{[\s\S]*?\n  \}\n/.exec(ride)[0] + ')', box) : null;
// The ride view: its own filters() out of js/ride.js, run on one line. 'green', 'dashed', 'plain' or 'hidden'
const has = (e, p) => !Array.isArray(e) ? e : ['literal', 'get', 'coalesce'].includes(e[0]) ? run(e, p) : ({ '!': a => !a[0], in: a => a[1].includes(a[0]) })[e[0]](e.slice(1).map(x => has(x, p)));
const view = before > 0 ? null : (() => {
  const part = (from, to) => { const i = ride.indexOf(from), j = ride.indexOf(to, i); if (i < 0 || j < 0) throw new Error('js/ride.js has no ' + from); return ride.slice(i, j); };
  return vm.runInContext('(function (B, VEHICLES) { var kind, dayIs, notes;\nfunction dayNumbers() { return [].concat(dayIs); }\n' + part("  var SOURCES = ['mvum_roads'", '  function narrow') + part('  // Which lines are green', '  // ---- A closure wins over a record') +
    'return function (k, d) { kind = k; dayIs = d; return filters(); }; })', box);
})();
function drawn(l, raw, kind, d) {
  const p = box.VEHICLES.stamp(l, { ...raw }), f = view({ held: n => n === l ? [{ properties: p }] : [] }, box.VEHICLES)(kind, d), is = ['green', 'dashed', 'rest'].filter(k => has(f[k], p));
  if (is.length > 1) throw new Error('drawn twice: ' + is);
  return { green: 'green', dashed: 'dashed', rest: 'plain' }[is[0]] || 'hidden';
}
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
function filter(p, kind, d) {
  if (before < 0) return { green: 'open', dashed: 'unknown', hidden: 'closed' }[drawn('mvum_roads', p, kind === 'jeep' ? 'car' : kind, d)];
  if (kind === 'utv') return !NARROW.includes(p.symbol) && run(expr('atv', d), p) ? 'open' : 'closed';
  return run(expr(kind === 'jeep' || kind === 'sedan' ? 'car' : kind, d), p) ? 'open' : 'closed';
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
  return !j ? 'closed' : j.say & F.listed ? 'open' : j.say & (F.norec | F.wide | (F.doubt || 0) | (F.offseason || 0) | (F.called || 0)) ? 'unknown' : 'said nothing';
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
  const maybe = /not certain (.*)/i.exec(t);                 // a state's closed season on this route
  if (maybe) return on(maybe[1].replace(/ to /g, '-'), d) || /^all year/.test(maybe[1]) ? 'unknown' : on(t.slice(0, maybe.index).replace(/ to /g, '-'), d) ? 'open' : 'closed';
  if (/^unknown|^part of the year/.test(t)) return /For others: (?!all year)/.test(t) && !on(t.replace(/ to /g, '-'), d) ? 'closed' : 'unknown';
  if (/^not /.test(t)) return 'closed';
  const now = /^all year/.test(t) || on(t.replace(/ to /g, '-'), d);
  return !now ? 'closed' : /4x4s over 50 inches/.test(t) ? 'unknown' : 'open';
}

const DUMP = {};
const twice = new Set(), hidden = new Set(), stricter = new Set(), DAYS = [115, 520, 715, 1110, 1227], wrong = {}, routes = {}, shown = [];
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
    const idaho = /Idaho Parks lists less\. The stricter is shown/.test(raw.differ || '');      // on purpose, and the popup says so (tools/idaho_parks.py): counted, not wrong
    const off = want.has('unknown') && dated.length && !dated.includes(true);
    Object.keys(got).forEach(k => { if (off && got[k] === 'closed') hidden.add(s); else if (idaho && got[k] === 'closed' && want.has('open')) stricter.add(s); else if (!want.has(got[k])) (bad[k] = bad[k] || new Set()).add(kind + ': says ' + got[k] + ', record ' + t); });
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
console.log(asked + ' routes compared, ' + none + ' with no record of that number at the service now, ' + unlike + ' that no road of the planner carries, ' + twice.size + ' on two records that differ (either is accepted), ' + hidden.size + ' hidden for a class without dates while all the others are shut, ' + stricter.size + ' shut on some days by Idaho Parks\' list');
console.log(routes); console.log(wrong);

// ---- The kept records, and the three against each other
const recOf = (l, p) => [l === 'mvum_roads' ? 'R' : 'T', p.name || p.id || '', p.symbol + (/62 inches/.test(p.rule || '') ? '/62' : ''), p.car || '', p.motorcycle || '', p.atv || '', p.park || '', p.jeep || '', p.wide || '', [p.undated, p.differ ? 'parks' : ''].filter(Boolean).join(' '), box.VEHICLES.barred({ ...p }).bars || '', p.state_trail || '', p.state_off || ''];
let split = 0, cases = 0, seen = new Set();
function agree(l, raw, where) {
  const key = JSON.stringify([raw.symbol, raw.rule, raw.car, raw.motorcycle, raw.atv, raw.jeep, raw.wide, raw.undated, !!raw.differ, raw.state, raw.said, raw.note, raw.state_off, raw.doubt]);
  if (seen.has(key)) return;
  seen.add(key);
  const p = box.VEHICLES.settle(box.VEHICLES.barred({ ...raw })), rec = recOf(l, raw);
  ['jeep', 'utv', 'atv', 'motorcycle'].forEach(kind => DAYS.forEach(d => {
    const got = [popup(p, kind, d), filter(p, kind, d), planner(rec, kind, d)], path = planner(rec, kind, d, 'path');
    if (process.env.DUMP) (DUMP[l.slice(0, 4) + key] = DUMP[l.slice(0, 4) + key] || { l, raw, where, at: {} }).at[kind.replace('jeep', 'car') + d] = [{ open: 'green', unknown: 'dashed', closed: 'hidden' }[got[1]], got[2]];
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
  // Klawa Creek (8230): Idaho Parks' dates for ATVs share no day with the Forest Service's (tools/idaho_parks.py, mvum()). Not certain for ATVs and UTVs in the
  // Forest Service's season, never shut and never open; motorcycles, on whose dates both agree, stay listed.
  const klawa = { id: '8230', name: 'PALOUSE - OHV - KLAWA CR', symbol: '8', rule: '', motorcycle: '05/15-10/01', atv: '05/15-10/01', state: 'Vehicles 50 inches wide or less, part of the year', differ: 'The dates for ATVs share no day', doubt: 'au' };
  [['atv', 715, 'unknown'], ['atv', 1110, 'closed'], ['motorcycle', 715, 'open'], ['motorcycle', 1110, 'closed']].forEach(([kind, d, want]) => {
    const p = box.VEHICLES.settle(box.VEHICLES.barred({ ...klawa })), got = [popup(p, kind, d), filter(p, kind, d), planner(recOf('mvum_trails', klawa), kind, d)];
    if (got.some(g => g !== want)) { cases++; console.log('KEPT RECORD WRONG 8230', kind, d, 'says', got.join(', '), 'want', want); }
  });
  agree('mvum_trails', klawa, '8230');
  JSON.parse(read(ROOT, 'layers', 'areas.json')).filter(a => !only || only.includes(a.id)).forEach(a => ['mvum_roads', 'mvum_trails'].filter(l => a.files.includes(l)).forEach(l => {
    let d; try { d = layer(a.id, l); } catch (e) { console.log('not on this computer:', a.id); return; }
    d.features.forEach(f => agree(l, f.properties, a.id + ' ' + f.properties.id));
  }));
  console.log(seen.size + ' different records: popup, filter and planner differ ' + split + ' times; the kept records are wrong ' + cases + ' times');
}
// ---- Limits in a note (width, dates, one kind of machine): the ride view as js/ride.js really filters it, the planner and the popup's rows
// Kept because a review asked: a UTV on a road that BLM lists and Idaho Parks limits to 50 inches. Hidden in the ride view, so never on a route.
let limits = 0, limited = 0;
if (before < 0) {
  const words = ['BLM: ', 'State record: '].flatMap(by => [48, 50, 60, 65].map(w => by + 'Only vehicles ' + w + ' inches wide or less'))
    .concat(['State record: Closed January 1 - July 31', 'BLM: Closed December 1 - April 15', 'BLM: Closed December 1 - April 15. Only vehicles 50 inches wide or less', 'State record: Only vehicles 50 inches wide or less. Closed March 1 - May 22']);
  const lines = words.flatMap(note => [['roads_added', { open: true, kind: 'open', note }], ['roads_added', { kind: 'other', note }]]
    .concat(['ATV trail', 'UTV trail', 'All vehicles'].map(use => ['trails', { motor: true, use, note }])));
  lines.forEach(([l, raw]) => {
    const p = box.VEHICLES.barred({ ...raw }), rec = ['B', '', p.use || (p.open ? 'open' : 'road'), p.note].concat(p.bars ? [p.bars] : []);
    ['car', 'utv', 'atv', 'motorcycle'].forEach(kind => DAYS.concat(1225).forEach(d => {
      const j = box.judge(['track', {}], rec, 1, kind, d), path = box.judge(['path', {}], rec, 1, kind, d), on = drawn(l, p, kind, d);
      limited++;
      const wrong = [];
      if ((on === 'hidden') !== !j) wrong.push('ride view ' + on + ', planner ' + (j ? 'goes there' : 'keeps off'));
      if (l === 'trails' && kind !== 'car' && !path !== !j) wrong.push('planner: a track ' + (j ? 'yes' : 'no') + ', a path ' + (path ? 'yes' : 'no'));
      if (j && on !== 'green' && j.say & box.F.listed) wrong.push('ride view ' + on + ', planner says listed');
      if (kind === 'utv' && /Only vehicles (48|50) /.test(p.note) && (j || on !== 'hidden')) wrong.push('a UTV over 50 inches: ' + on + (j ? ', routed' : ''));
      const wide = l === 'trails' && kind === 'utv' ? (box.VEHICLES.rows(l, p, [{ d, text: 'that day' }]).find(x => x[1] === 'UTVs') || [])[2] : '';
      if (l === 'trails' && kind === 'utv' && /^(listed|uncertain, the records differ: ask first), only \d+ inches/.test(wide) !== !!(j && /Only vehicles/.test(p.note) && p.use !== 'ATV trail')) wrong.push('popup "' + wide + '", planner ' + (j ? 'goes there' : 'keeps off'));
      const shut = [...p.note.matchAll(/Closed (\w+) (\d+) - (\w+) (\d+)/g)].some(m => { const n = (w, x) => ('JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(w.slice(0, 3)) / 3 + 1) * 100 + +x, a = n(m[1], m[2]), b = n(m[3], m[4]); return a <= b ? d >= a && d <= b : d >= a || d <= b; });
      if (shut && (j || on !== 'hidden')) wrong.push('closed that day, and ' + on + (j ? ', routed' : ''));
      if (wrong.length && limits++ < 8) console.log('A LIMIT READ TWO WAYS', kind, d, JSON.stringify(p), wrong.join('; '));
    }));
  });
  const row = (note, d) => box.VEHICLES.rows('trails', { motor: true, use: 'ATV trail', note }, [{ d, text: 'on X' }])[1][2];
  [['BLM: Closed Dec 1 - Apr 15', 1227, 'closed on X, listed 04/16 to 11/30'], ['BLM: Closed March 1 - February 28', 1227, 'closed on X'], ['BLM: Closed January 1 - February 28. Closed November 1 - December 31', 115, 'closed on X, listed 03/01 to 10/31'],
    ['BLM: Closed March 25 - May 15 5:00AM - 9:00AM', 401, 'closed at some hours on X, listed at all hours 05/16 to 03/24'], ['BLM: Closed April 1 - May 31. Closed September 1 - October 31', 415, 'closed on X, listed 11/01 to 03/31 and 06/01 to 08/31'], ['BLM: Closed January 1 - December 31', 415, 'closed on X'], ['', 415, 'listed']]
    .forEach(([note, d, want]) => { const got = row(note, d); if (got !== want) { limits++; console.log('A ROW READ WRONG', note, d, '|', got, '| not', want); } });

  // ---- Every trail and road of every area on this computer that has a limit, a state's word or a name that says closed: popup, ride view and planner, for the four machines and a bicycle
  const recFor = (l, p) => {                    // as tools/build_routes.py writes it
    const land = /^[SPO]$/.test(p.via || '') || (l === 'trails' && p.via), end = (p.bars ? [p.bars] : []).concat(land ? ['land'] : []), none = '(Not for motor vehicles|Foot and horse only)[^/]*', noMotor = new RegExp('^' + none + '( / ' + none + ')*$').test(p.state || ''), foot = /no bicycles/.test(p.state || '') && !/no bicycles/.test(p.note || '') ? '. State record: no bicycles' : '';
    if (l === 'trails') return p.shut ? ['X', p.name || '', 'all'] : p.status === 'Closed' ? ['X', p.name || ''] : p.motor && !p.wilderness && !p.by ? ['B', p.name || '', p.use || '', ((p.note || '') + foot).replace(/^\. /, '')].concat(end) :
      !p.motor && (noMotor || foot) ? ['B', p.name || '', '', ((noMotor ? 'State record: Not for motor vehicles' : '') + foot).replace(/^\. /, '')] :
      !p.motor && !p.wilderness && !p.by && /^(BLM|State record): .*\bclos(ed|ure)\b/i.test(p.note || '') ? ['B', p.name || '', p.use || '', p.note] : null;
    return p.kind === 'closed' ? ['X', p.name || ''] : p.note ? ['B', p.name || p.id || '', p.open && !land ? 'open' : 'road', p.note + foot].concat(p.open ? end : land ? ['land'] : []) :
      p.open || land ? ['B', p.name || p.id || '', land ? 'road' : 'open', ''].concat(end) : null;
  };
  const once = new Map();
  let lines3 = 0, unlike3 = 0;
  function three(l, raw, where) {
    if (/^(CH|ON)/.test(raw.src || '')) return;
    const called = /\b(closed|abandoned|decommissioned|discontinued)\b/i.test(raw.name || '') ? raw.name : raw.name ? 'x' : '';
    if (!raw.note && !raw.state && !raw.said && called.length < 2 && !raw.motor && !raw.open) return;
    lines3++;
    const key = JSON.stringify([l, called, ...['note', 'state', 'said', 'use', 'motor', 'open', 'kind', 'via', 'by', 'shut', 'status', 'vehicle', 'wilderness', 'park'].map(k => raw[k])]);
    if (once.has(key)) { once.get(key).n++; return; }
    const seen = { n: 1, bad: [] }; once.set(key, seen);
    const p = box.VEHICLES.barred({ ...raw, name: called || undefined }), rec = recFor(l, p);
    if (!called) delete p.name;
    const flag = 1 | (p.wilderness ? 4 : 0);
    // A name that says closed is on the OpenStreetMap road too, and dress() reads it there; "(Closed in Winter)" comes as a tag from tools/build_routes.py
    const go = (cls, kind, d) => kind !== 'foot' && box.LISTS.shutName(called) ? null : !rec && box.LISTS.named(called, kind, d) ? null : box.judge([cls, {}], rec, flag, kind, d);
    ['car', 'utv', 'atv', 'motorcycle', 'bicycle'].forEach(kind => [115, 331, 401, 520, 715, 1110].forEach(d => {
      const on = drawn(l, p, kind, d), j = go('track', kind, d), path = go('path', kind, d), small = go('unclassified', kind, d), say = m => seen.bad.push(kind + ' ' + d + ': ' + m);
      if (kind === 'bicycle') {
        const there = on !== 'hidden';
        if (rec && rec[0] === 'X' && !p.shut) return;      // closed to motor vehicles only
        if (!rec && !p.wilderness && !p.by && box.VEHICLES.verdict(l, p, kind, d).why.bikes) say('closed to bicycles, and no record for the planner');
        if (rec && there !== !!j) say('ride view ' + (there ? 'shows' : 'hides') + ' it, planner ' + (j ? 'goes there' : 'keeps off'));
        if (rec && (!j !== !path || !p.wilderness && !j !== !small)) say('planner: a track, a path and a small road are not the same');
        return;
      }
      if (process.env.DUMP) (DUMP[key] = DUMP[key] || { l, raw, where, at: {} }).at[kind + d] = [on, j ? (j.say & box.F.listed ? 'L' : '') + Math.round(j.cost) + (path ? 'p' : '') : 'x'];
      const main = l === 'roads_added' && p.kind === 'main', unread = !!(j && j.say & box.F.unread), v = box.VEHICLES.limit(p.note, d, kind);
      if (rec && !main && (p.motor || l !== 'trails' || rec[3] !== 'State record: no bicycles' && /no decision on record/.test(p.note || '') && (!p.use || box.VEHICLES.uses[kind].includes(p.use)))) {      // a trail that is no motor route is not drawn in this view
        // A trail whose record names no machine is hidden for a jeep: nothing says that one fits.
        if ((on === 'hidden') !== !j && !(l === 'trails' && kind === 'car' && !p.use && on === 'hidden')) say('ride view ' + on + ', planner ' + (j ? 'goes there' : 'keeps off'));
        if (on === 'green' && (!j || !(j.say & box.F.listed) && rec.indexOf('land') < 0)) say('green, and the planner does not say listed');
        if (on !== 'green' && j && j.say & box.F.listed) say('ride view ' + on + ', planner says listed');
        if (v === 'unclear' && j && (!unread || on !== 'dashed' && on !== 'hidden' || j.cost < 6)) say('a limit nobody can read: ride view ' + on + ', planner ' + (unread ? 'says so' : 'does not say so') + ', cost ' + j.cost);
      }
      if (l === 'trails' && p.motor && p.use && !p.by && !p.via && !p.wilderness) {
        const row = { car: 'Jeeps, cars and trucks', utv: 'UTVs', atv: 'ATVs', motorcycle: 'Motorcycles' }[kind], w = (box.VEHICLES.rows(l, p, [{ d, text: 'that day' }]).find(x => x[1] === row) || [])[2] || 'not there';
        const pop = /^listed$/.test(w) ? 'listed' : /^listed, |^uncertain|^only in the state|^unconfirmed|^not listed for a UTV|^BLM.s note allows/.test(w) ? 'limit' : 'no';
        const want = pop === 'no' ? ['hidden'] : pop === 'limit' ? ['dashed'] : ['green'];
        if (!want.includes(on)) say('popup "' + w + '", ride view ' + on);
        if (/^listed$/.test(w) && v) say('popup says listed beside a limit: ' + v);
      }
    }));
    if (seen.bad.length) { unlike3++; limits++; if (unlike3 <= 12) console.log('SAID THREE WAYS', where, l, JSON.stringify(raw).slice(0, 300), seen.bad.slice(0, 3).join('; ')); }
  }
  JSON.parse(read(ROOT, 'layers', 'areas.json')).filter(a => !only || only.includes(a.id)).forEach(a => ['trails', 'roads_added'].filter(l => a.files.includes(l)).forEach(l => {
    let d; try { d = layer(a.id, l); } catch (e) { return; }
    d.features.forEach(f => three(l, f.properties, a.id));
    delete files[a.id + '/' + l];
  }));
  if (process.env.DUMP) { once.forEach((v, k) => { if (DUMP[k]) DUMP[k].n = v.n; }); fs.writeFileSync(process.env.DUMP, JSON.stringify(DUMP)); }      // every verdict, to compare two versions of the site
  // Kept because each was said two ways once (a review of 28 Dec 2026), also those that no road on the map has today
  const kept = [['trails', { motor: true, use: 'ATV trail', note: 'BLM: Listed as impassable' }, 'atv', 715, 'closed: read the limit below'], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Listed as impassable' }, 'bicycle', 715, false], ['trails', { motor: true, use: 'All vehicles', note: 'BLM: Limited, details not listed' }, 'car', 715, 'listed, with a limit: read it below'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'atv', 715, 'closed that day, by its name'], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'motorcycle', 715, 'listed'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'atv', 115, 'closed that day, by its name'], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'atv', 715, 'listed'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed)', shut: true }, 'atv', 715, undefined], ['trails', { motor: true, use: 'ATV trail' }, 'utv', 715, 'BLM lists this for ATVs; not listed for a UTV over 50 inches: ask the field office about the width'], ['trails', { motor: true, use: 'UTV trail', note: 'BLM: 50" or less' }, 'utv', 715, 'only 50 inches wide or less'],
    ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Only vehicles 50 inches wide or less' }, 'utv', 715, 'only 50 inches wide or less'], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: ATVs only' }, 'motorcycle', 715, 'not listed'],
    ['trails', { state: 'Foot and horse only: no motor vehicles, no bicycles' }, 'bicycle', 715, false], ['roads_added', { kind: 'other', state: 'Foot and horse only: no motor vehicles, no bicycles', note: 'State record: Not for motor vehicles' }, 'bicycle', 715, false],
    ['trails', { name: 'Loop (Closed)', shut: true }, 'bicycle', 715, false], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'bicycle', 115, false], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'bicycle', 715, true],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'bicycle', 715, true], ['trails', { state: 'Not for motor vehicles / Foot and horse only: no motor vehicles, no bicycles' }, 'bicycle', 715, false],
    ['trails', { motor: true, use: 'All vehicles', name: 'Loop (Closed in Winter)', note: 'BLM: Street-legal vehicles only' }, 'motorcycle', 115, 'closed that day, by its name'],
    ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 401, false], ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all motorized use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 401, true],
    ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 715, true]];
  kept.forEach(([l, p, kind, d, want]) => {
    three(l, p, 'a kept case');
    const got = kind === 'bicycle' ? drawn(l, p, kind, d) !== 'hidden' : (box.VEHICLES.rows(l, p, [{ d, text: 'on X' }]).find(x => x[1] === { car: 'Jeeps, cars and trucks', utv: 'UTVs', atv: 'ATVs', motorcycle: 'Motorcycles' }[kind]) || [])[2];
    if (got !== (typeof want === 'string' ? want.replace('that day', 'on X') : want)) { limits++; console.log('A KEPT CASE WRONG', kind, d, JSON.stringify(p), '|', got, '| not', want); }
  });
  // A 50 inch route of the Forest Service that Idaho Parks limits too: closed to a UTV over 50 inches, and no second warning that says otherwise
  const tight = box.VEHICLES.settle(box.VEHICLES.barred({ symbol: '8', rule: 'x', atv: '06/16-10/14', motorcycle: '06/16-10/14', state: 'Not for motor vehicles' }));
  if (box.VEHICLES.doubted('mvum_trails', tight) !== 'ma' || !/^06\/16 to 10\/14, only 50 inches wide or less$/.test(box.VEHICLES.words(tight).find(x => x[1] === 'UTVs')[2])) { limits++; console.log('A 50 INCH ROUTE', box.VEHICLES.doubted('mvum_trails', tight), JSON.stringify(box.VEHICLES.words(tight))); }
  // Two dates at once (Pacific and Mountain time around midnight, a wide view): what is closed on one of them is closed. December 31 and January 1, March 31 and April 1
  [['trails', { motor: true, use: 'ATV trail', note: 'BLM: Closed January 1 - April 30' }, [1231, 101], true], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Closed January 1 - April 30' }, [1230, 1231], false],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, [331, 401], true], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, [401, 402], false]].forEach(([l, p, d, shut]) => {
    const green = drawn(l, p, 'atv', d) === 'green', way = box.onDays(['track', {}], recFor(l, p), 1, 'atv', d);
    if (green === shut || !way !== shut) { limits++; console.log('TWO DATES', d, JSON.stringify(p), 'ride view', green, 'planner', !!way); }
  });
  // Four cases of an outside review of dce9d5868 (28 Dec 2026), each wrong before.
  const must = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { limits++; console.log('REVIEWED CASE WRONG', name, '|', JSON.stringify(got), '| not', JSON.stringify(want)); } };
  // 1. A Forest Service route whose own name says closed in winter, on days its record lists: dashed, used last, said. For a bicycle the name alone counts.
  const YEAR = '01/01-12/31', loop = { symbol: '1', name: 'Loop (Closed in Winter)', car: YEAR, jeep: YEAR, atv: YEAR, motorcycle: YEAR };
  ['mvum_roads', 'mvum_trails'].forEach(l => {
    const p = box.VEHICLES.settle({ ...loop });
    ['car', 'utv', 'atv', 'motorcycle'].forEach(kind => [[115, 'dashed'], [331, 'dashed'], [401, 'green'], [715, 'green'], [[331, 401], 'dashed']].forEach(([d, want]) => {
      const F = box.F;
      must(l + ' ' + kind + ' ' + d + ' ride view', drawn(l, p, kind, d), want);
      ['track', 'path'].forEach(cls => [{}, { winter: 1 }].forEach(tags => { const j = box.onDays([cls, tags], recOf(l, loop), 1, kind, [].concat(d)); must(l + ' ' + kind + ' ' + d + ' planner on a ' + cls, [!!j, !!(j && j.say & F.called), !!(j && j.cost >= 5 * box.judge([cls, {}], recOf(l, { ...loop, name: 'x' }), 1, kind, 715).cost)], [true, want === 'dashed', want === 'dashed']); }));
    }));
    [[115, false], [715, true]].forEach(([d, want]) => { must(l + ' bicycle ' + d, [drawn(l, p, 'bicycle', d) !== 'hidden', !!box.judge(['track', {}], recOf(l, loop), 1, 'bicycle', d)], [want, want]); });
    must('its popup', [box.VEHICLES.nameDiffers(p), box.VEHICLES.words(p).every(w => w[2] === 'all year, but its name says closed in winter')], ['Its name says closed in winter; the record says all year: ask the ranger district.', true]);
  });
  const summer = box.VEHICLES.settle({ ...loop, symbol: '2', car: '05/01-11/30', jeep: '05/01-11/30', atv: '05/01-11/30', motorcycle: '05/01-11/30' });
  must('name and record agree', [box.VEHICLES.nameDiffers(summer), box.VEHICLES.words(summer)[0][2]], ['', '05/01 to 11/30']);
  // 2. A planner file from before the bicycle words: "no motors" may mean no bicycles too. Last and said; a new file says which.
  [[true, [true, true]], [false, [true, false]]].forEach(([old, want]) => { const rec = ['B', 'Loop', '', 'State record: Not for motor vehicles']; rec.old = old; const j = box.judge(['path', {}], rec, 1, 'bicycle', 715); must('bicycle, old file ' + old, [!!j, !!(j && j.say & box.F.unread)], want); });
  const net = bikes => box.join([{ n: 0, e: 0, nx: [], ny: [], box: [0, 0, 1, 1], tags: [], names: [], stops: [], recs: [['B', 'Loop', '', '']], pts: new Int32Array(0), bikes }]).recs[1].old;
  must('the age of a file', [net(undefined), net(1)], [true, false]);
  // 3. Only the closing words may be taken out of a note
  ['Permit required, closed January 1 - April 30', 'Permit required and closed January 1 - April 30', 'Closed to horses, permit required January 1 - April 30'].forEach(n => must(n, [box.VEHICLES.limit('BLM: ' + n, 715, 'atv'), box.VEHICLES.limit('BLM: ' + n, 201, 'atv')], ['unclear', 'closed']));
  ['Route is closed to all use from December 1 to April 15 due to Idaho Fish & Game closures.', 'Subject to the Egin-Hamer Human Entry Winter Closure from January 1 - April 1', 'Closed January 1 - April 30'].forEach(n => must(n, [box.VEHICLES.limit('BLM: ' + n, 715, 'atv'), box.VEHICLES.limit('BLM: ' + n, 201, 'atv')], ['', 'closed']));
  // 4. BLM lists it for UTVs, Idaho Parks to 50 inches: the row never says listed where the ride view is dashed
  const pair = box.VEHICLES.barred({ motor: true, use: 'UTV trail', state: 'Vehicles 50 inches wide or less' });
  must('two records on a trail', [box.VEHICLES.rows('trails', pair, [{ d: 715, text: 'X' }]).map(x => x[2]), drawn('trails', pair, 'utv', 715) === 'dashed', drawn('trails', pair, 'atv', 715) === 'green'], [['uncertain, the records differ: ask first', 'listed', 'listed'], true, true]);
  const both = box.VEHICLES.settle(box.VEHICLES.barred({ ...loop, name: 'Loop', state: 'Vehicles 50 inches wide or less' }));
  must('two records on a Forest Service route', box.VEHICLES.words(both).map(w => w[2]), ['all year, but the records differ: ask first', 'all year, but the records differ: ask first', 'all year', 'all year']);
  // The saved file (rules() in js/files.js) says the same in cases 1, 3 and 4
  const saved = read(ROOT, 'js', 'files.js'), cut = saved.slice(saved.indexOf('  var RIDES = '), saved.indexOf('  function from_('));
  const file = vm.runInContext('(function (B, VEHICLES, LEGEND, window) {' + cut + 'return rules; })', box)({ VIA: {}, doubted: box.VEHICLES.doubted, doubtWords: () => 'Not certain', isRubicon: () => false }, box.VEHICLES, new Proxy({}, { get: () => ({ label: 'x' }) }), { BCM: { BY_NAME: 'by its name' }, ONTARIO: vm.runInNewContext(read(ROOT, 'js', 'ontario.js') + ';window.ONTARIO', { window: {} }) });
  const flagOf = (l, p, kind, d) => file(l, p, kind && { kind }, [].concat(d).map(x => ({ d: x, text: 'day ' + x }))), named2 = box.VEHICLES.settle({ ...loop });
  must('file, a name closed in winter', [flagOf('mvum_trails', named2, 'atv', 115).flag, flagOf('mvum_trails', named2, '', 115).flag, flagOf('mvum_trails', named2, 'bicycle', 115).flag, flagOf('mvum_trails', named2, 'atv', 715).flag, flagOf('mvum_trails', named2, 'atv', 715).say.some(x => /^Its name says closed in winter; the record says all year/.test(x))],
    ['its name says closed, ask first', 'its name says closed, ask first', 'closed by its name', '', true]);
  must('file, a permit', flagOf('trails', { motor: true, use: 'ATV trail', note: 'BLM: Permit required, closed January 1 - April 30', src: 'B' }, 'atv', 715).flag, 'has limits, read the notes');
  const two = flagOf('trails', { ...pair, src: 'B' }, 'utv', 715);
  must('file, two records', [two.flag, two.say.some(x => /UTVs: uncertain, the records differ/.test(x)), two.say.some(x => /UTVs: listed/.test(x))], ['not confirmed open', true, false]);
  // Six cases of the third outside review (28 Dec 2026). None of 5.1 million lines had 1, 4, 5 or 6 that day; 3 stood in 156.
  const nine = (l, raw, kind, d) => { const p = box.VEHICLES.barred({ ...raw }), forest = l[0] === 'm', rec = forest ? recOf(l, raw) : recFor(l, p); if (forest) box.VEHICLES.settle(p); return [box.VEHICLES.verdict(l, p, kind, d).v, drawn(l, p, kind, d), !!box.onDays(['track', {}], rec, 1, kind, [].concat(d))]; };
  const atvTrail = more => ({ motor: true, use: 'ATV trail', ...more }), rowOf = (raw, d, kind = 'ATVs') => box.VEHICLES.rows('trails', box.VEHICLES.barred({ ...raw }), [{ d, text: 'on X' }]).find(x => x[1] === kind)[2];
  // An "ATV trail" and a UTV over 50 inches (28 Dec 2026): each source says it in its own way. [the line, verdict, ride view, does the planner go there, the popup's row, the saved file]
  const BLM_ATV = 'BLM lists this for ATVs; not listed for a UTV over 50 inches: ask the field office about the width', ASK_ATV = 'not listed for a UTV over 50 inches: ask', NOTE_ATV = 'BLM\u2019s note allows UTVs; ask about the width', FIFTY = 'only 50 inches wide or less', IDP = 'Idaho Parks and Recreation';
  [['BLM, no word on width', {}, 'no', 'hidden', false, BLM_ATV], ['BLM, a season', { note: 'BLM: Closed December 1 - April 30' }, 'no', 'hidden', false, BLM_ATV], ['BLM, its note names UTVs', { note: 'BLM: Motorized limited to UTV or smaller' }, 'doubt', 'dashed', true, NOTE_ATV],
    ['BLM, its note names UTVs to shut them out', { note: 'BLM: No UTVs allowed' }, 'no', 'hidden', false, BLM_ATV], ['BLM names UTVs, the state has 50 inches', { note: 'BLM: Motorized limited to UTV or smaller. State record: Only vehicles 50 inches wide or less' }, 'no', 'hidden', false, FIFTY],
    ['Idaho Parks, its class has a width', { by: IDP, state: 'Vehicles 50 inches wide or less' }, 'no', 'hidden', null, FIFTY], ['Idaho Parks, silent', { by: IDP, state: 'ATV route' }, 'doubt', 'dashed', null, ASK_ATV],
    ['Ontario, silent', { src: 'ONT' }, 'doubt', 'dashed', true, ASK_ATV], ['Ontario, no motorcycles on record', { src: 'ONT', note: 'ATVs only. Closed December 1 - April 30' }, 'doubt', 'dashed', true, ASK_ATV],
    ['Minnesota, its record says no to over 50 inches', { by: 'Minnesota state trail records of 05/2020, from USGS' }, 'no', 'hidden', null, FIFTY], ['Washington, silent', { by: 'Washington State trails database' }, 'doubt', 'dashed', null, ASK_ATV]].forEach(([n, more, v, on, goes, row]) => {
    const raw = atvTrail(more), p = box.VEHICLES.barred({ ...raw }), rec = raw.by ? null : recFor('trails', p), j = rec && box.onDays(['track', {}, raw.src ? 'ON' : ''], rec, 1, 'utv', [715]);
    must('ATV trail: ' + n, [box.VEHICLES.verdict('trails', p, 'utv', 715).v, drawn('trails', p, 'utv', 715), rec ? !!j : null, rowOf(raw, 715, 'UTVs'), flagOf('trails', p, 'utv', 715).flag !== '', flagOf('trails', p, 'utv', 715).say.join(' ').includes('UTVs: ' + row), !j || !(j.say & box.F.listed) && !!(j.say & box.F.width) && j.cost >= 6], [v, on, goes, row, true, true, true]);
    must('ATV trail, for an ATV: ' + n, box.VEHICLES.verdict('trails', p, 'atv', 715).v !== 'no', true);
  });
  // A state's own list is in the planner's file only for what it takes away: its 50 inches ("N", or "B" beside a season nobody can read)
  [['N', 'Loop', '', '50'], ['N', 'Loop', '11/01-03/31', '50'], ['B', 'Loop', '', 'State record: Closed part of the year, dates not listed', '50']].forEach(rec => {
    const go = (cls, kind, flag = 1) => box.judge([cls, cls === 'path' ? { ohv: 'yes', atv: 'yes' } : {}], rec, flag, kind, 715), t = go('track', 'utv');
    must('50 inches on a state\u2019s list ' + rec, [go('path', 'utv'), !!t && !!(t.say & box.F.width) && t.cost >= 6, !!go('path', 'atv') && !(go('path', 'atv').say & box.F.width), !!go('track', 'car') && !(go('track', 'car').say & box.F.width), !(go('primary', 'utv').say & box.F.width), !!go('path', 'utv', 17)], [null, true, true, true, true, true]);
  });
  // 1. Dates in a name count like "closed in winter": a doubt where the Forest Service's record lists the day, closed everywhere else, for bicycles too
  const dated = { ...loop, name: 'Loop (Closed May 1 - October 31)' };
  [[501, 'doubt', 'dashed'], [[430, 501], 'doubt', 'dashed'], [1031, 'doubt', 'dashed'], [430, 'listed', 'green'], [1101, 'listed', 'green']].forEach(([d, v, on]) => must('dates in a name ' + d, nine('mvum_trails', dated, 'atv', d), [v, on, true]));
  must('dates in a name, its popup', [box.VEHICLES.nameDiffers(box.VEHICLES.settle({ ...dated })), box.VEHICLES.words(box.VEHICLES.settle({ ...dated }))[1][2]], ['Its name says closed 05/01 to 10/31; the record says all year: ask the ranger district.', 'all year, but its name says closed 05/01 to 10/31']);
  must('dates in a name, its file', [flagOf('mvum_trails', box.VEHICLES.settle({ ...dated }), 'atv', [430, 501]).flag, flagOf('mvum_trails', box.VEHICLES.settle({ ...dated }), 'atv', 430).flag], ['its name says closed, ask first', '']);
  ['atv', 'bicycle'].forEach(kind => [[501, false], [430, true]].forEach(([d, open]) => { const n = nine('trails', atvTrail({ name: dated.name }), kind, d); must('dates in a name on a BLM trail ' + kind + d, [n[1] !== 'hidden', n[2]], [open, open]); }));
  must('days of names', ['Loop (Closed in Winter)', 'Loop closed May - October', 'Loop (Closed 11/15-4/30)', 'Loop (Closed Nov 15 through Apr 30)', 'Dog Slaughter Trail #414 CLOSED 4/19/2024', 'Loop (Closed for Mud Season)', 'Loop (Closed)', 'Loop (Closed to ATVs)', 'Closed Creek Trail', 'Loop'].map(box.VEHICLES.nameDays),
    ['12/01-03/31', '05/01-10/31', '11/15-04/30', '11/15-04/30', YEAR, YEAR, '', '', '', '']);
  [[501, true], [430, false]].forEach(([d, shut]) => must('dates in the name of a road without a record ' + d, box.judge(['track', { winter: '05/01-10/31' }], null, 1, 'atv', d) === null, shut));
  // 2. The planner's record of a Forest Service route that another agency closes on the same track (Records.match() in tools/build_routes.py, tools/test_routes.py)
  const second = note => recOf('mvum_trails', { ...loop, name: 'Loop' }).concat(note);
  [['BLM: Closed May 1 - October 31', [[501, 'x'], [430, 'listed']]], ['BLM: Listed as impassable', [[501, 'x'], [115, 'x']]], ['BLM: Closed May 1 - October 31; permit required', [[501, 'x'], [430, 'unread']]]].forEach(([note, days]) =>
    days.forEach(([d, want]) => { const j = box.judge(['track', {}], second(note), 1, 'atv', d); must('two agencies ' + note + ' ' + d, !j ? 'x' : j.say & box.F.listed ? 'listed' : j.say & box.F.unread ? 'unread' : 'said nothing', want); }));
  must('two agencies, one for street-legal vehicles only', [115, 715].map(d => { const j = box.judge(['track', {}], second('State record: Street-legal vehicles only. Closed December 1 - April 30'), 1, 'atv', d); return !j ? 'x' : [!!(j.say & box.F.listed), !!(j.say & box.F.doubt)]; }), ['x', [false, true]]);
  must('two agencies, a bicycle', [501, 430].map(d => !!box.judge(['path', {}], second('BLM: Closed to all use from May 1 to October 31'), 1, 'bicycle', d)), [false, true]);
  // 3. After a closure, "listed" only where nothing else limits the other days
  must('days after a closure', [['BLM: Closed January 1 - April 30; permit required'], ['BLM: Closed January 1 - April 30'], ['BLM: Closed January 1 - April 30', { via: 'P' }], ['BLM: Closed January 1 - April 30', { by: 'A State', use: 'ATV trail' }]].map(([note, more]) => rowOf(atvTrail({ note, ...more }), 430)),
    ['closed on X, ask first about other days', 'closed on X, listed 05/01 to 12/31', 'closed on X, ask first about other days', 'closed on X, ask first about other days']);
  must('a width after a closure', [rowOf({ motor: true, use: 'UTV trail', note: 'BLM: Only vehicles 65 inches wide or less. Closed January 1 - April 30' }, 201, 'UTVs'), rowOf(atvTrail({ note: 'BLM: Closed January 1 - April 30' }), 201, 'UTVs')], ['closed on X, listed 05/01 to 12/31, only 65 inches wide or less', 'closed on X, ask first about other days']);
  // 4. "Closed to motor vehicles" with dates is a closure on those days, not a ban
  ['Closed to motor vehicles from January 1 - April 30', 'Closed to public motor vehicles January 1 - April 30', 'Closed to motor vehicles between 1/1 and 4/30'].slice(0, 2).forEach(n => { must(n, [201, 715].map(d => nine('trails', atvTrail({ note: 'BLM: ' + n }), 'atv', d)), [['closed', 'hidden', false], ['listed', 'green', true]]); must(n + ', bicycle', nine('trails', atvTrail({ note: 'BLM: ' + n }), 'bicycle', 201)[1], 'plain'); });
  must('closed to motor vehicles, no dates', nine('trails', atvTrail({ note: 'BLM: Closed to motor vehicles' }), 'atv', 715), ['closed', 'hidden', false]);
  must('dates that cannot be read', nine('trails', atvTrail({ note: 'BLM: Closed to motor vehicles between 1/1 and 4/30' }), 'atv', 715), ['closed', 'hidden', false]);
  // 5. A closure for motors does not bind bicycles, whatever stands beside it
  ['; ', '. ', ', ', ' and '].forEach(by => ['c', 'C'].forEach(c => { const note = 'BLM: Closed to all use from December 1 to April 15' + by + c + 'losed to all motorized use from May 1 to June 15'; must(note, [[201, 'bicycle'], [501, 'bicycle'], [501, 'atv'], [201, 'atv']].filter(x => !(c === 'C' && by === ' and ')).map(([d, k]) => nine('trails', atvTrail({ note }), k, d)[2]), c === 'C' && by === ' and ' ? [] : [false, true, false, false]); }));
  // 6. Motorcycles are not all motor vehicles
  [['Loop (Closed to motorcycles)', ['listed', 'listed', 'doubt']], ['Loop (Closed to motorcycles and ATVs)', ['listed', 'doubt', 'doubt']], ['Loop (closed to motorized public)', ['doubt', 'doubt', 'doubt']]].forEach(([name, want]) => must(name, ['car', 'atv', 'motorcycle'].map(k => nine('mvum_trails', { ...loop, name }, k, 715)[0]), want));
  // What the comparison of every real line with the site of that day showed (28 Dec 2026): each of these had become looser than before, without a reason
  [['BLM: Closed part of the year, dates not listed. Closed During Winter Conditions', ['closed', 'unclear']], ['BLM: Closed part of the year, dates not listed. Closed 12 to 05', ['closed', 'unclear']], ['BLM: Closed part of the year, dates not listed. Open Rifle Season Only - October 1 - November 30.', ['closed', 'closed']],
    ['BLM: Closed part of the year, dates not listed. Open All Big Game Rifle Season.Bike May 1 - Nov 30', ['closed', 'unclear']], ['BLM: Closed part of the year, dates not listed. Open during big game rifle season only', ['unclear', 'unclear']]].forEach(([note, want]) => must(note, [115, 715].map(d => box.VEHICLES.limit(note, d, 'atv')), want));
  // An opening for the rifle season (28 Dec 2026): closed outside its dates; inside them nobody has said who may, so dashed, last, and the restriction in words, in all four places. BLM does not list these roads as open: the rows are there too
  [['Open Rifle Season Only - October 1 - November 30.', [115, 1110]], ['Open All Big Game Rifle Season.Bike May 1 - Nov 30', [115, 1110]], ['Open during big game rifle season only', [null, 1110]]].forEach(([words, [shut, open]]) => {
    const note = 'BLM: Closed part of the year, dates not listed. ' + words, p = { kind: 'other', name: '636', note }, rec = ['B', '636', 'road', note], at = d => [drawn('roads_added', p, 'atv', d), (j => !j ? 'x' : !!(j.say & box.F.unread) && !(j.say & box.F.listed) && j.cost >= 4.5 * box.judge(['track', {}], null, 1, 'atv', d).cost)(box.judge(['track', {}], rec, 1, 'atv', d)),
      box.VEHICLES.rows('roads_added', p, [{ d, text: 'on X' }]).map(x => x[2]).filter((w, i, a) => a.indexOf(w) === i).join('|'), flagOf('roads_added', p, 'atv', d).flag];
    must(note, at(open), ['dashed', true, 'not listed as open, with a limit: read it below', 'has limits, read the notes']);
    if (shut) must(note + ' (outside)', at(shut), ['hidden', 'x', 'closed on X, ask first about other days', 'closed on day 115']);
  });
  must('a limit on a part of the road', (j => [!!(j.say & box.F.unread), j.cost >= 4.5 * box.judge(['track', {}], null, 1, 'atv', 715).cost])(box.judge(['track', {}], ['B', '', 'road', 'BLM: Closed part of the year, dates not listed'], 17, 'atv', 715)), [true, true]);
  must('an ATV trail along a part of the road, for a UTV', (j => [!!(j.say & box.F.width), j.cost >= 4.5 * box.judge(['track', {}], null, 1, 'utv', 715).cost])(box.judge(['track', {}], ['B', '', 'ATV trail', ''], 17, 'utv', 715)), [true, true]);
  must('files for a bicycle', [flagOf('mvum_trails', box.VEHICLES.settle({ ...loop, name: 'x', symbol: '2', car: '05/01-11/30', jeep: '05/01-11/30', atv: '05/01-11/30', motorcycle: '05/01-11/30' }), 'bicycle', 115), flagOf('trails', atvTrail({ note: 'BLM: Closed January 1 - April 30', src: 'B' }), 'bicycle', 115),
    flagOf('trails', atvTrail({ note: 'BLM: Closed to all motorized use from January 1 - April 30', src: 'B' }), 'bicycle', 115), flagOf('trails', { note: 'BLM: closed to motor vehicles', motor: false, src: 'B' }, 'bicycle', 715), flagOf('trails', { note: 'BLM: closed to motor vehicles', wilderness: true, src: 'B' }, '', 715)].map(x => x.flag),
    ['closed to motor vehicles on day 115', 'closed on day 115', 'closed to motor vehicles on day 115', 'closed to motor vehicles', 'no motor vehicles or bicycles']);
  must('files of a state inventory', flagOf('trails', { motor: true, by: 'Oregon Department of Forestry', status: 'Open', vehicle: 'Motorcycle', src: 'OR' }, 'motorcycle', 715).flag, 'not confirmed open');
  // Made-up combinations: each limit text, each pair of days around a month's end, each machine, name, kind of line and second record. The four places are compared with each other: the ride view's
  // own filter, what the planner does and counts, the popup's row, and the saved file. And the dates are read once more here, on their own.
  const pairs = [[131, 201], [331, 401], [414, 415], [430, 501], [831, 901], [1031, 1101], [1130, 1201], [1231, 101], [115], [520], [715]];
  const texts = ['Closed January 1 - April 30', 'Closed May 1 - October 31', 'Closed December 1 - April 15', 'Closed November 16 - April 14 due to wildlife closures', 'Permit required, closed January 1 - April 30', 'Closed January 1 - April 30 due to wildlife closures, permit required during fire closures',
    'Closed January 1 - April 30 except by permit', 'Closed January 1 - April 30; permit required', 'Only vehicles 50 inches wide or less', 'Only vehicles 65 inches wide or less', 'Only vehicles 65 inches wide or less. Closed May 1 - October 31', 'Motorcycles only', 'ATVs only', 'Street-legal vehicles only', 'Street-legal vehicles only; permit required',
    'Street-legal vehicles only. Closed January 1 - April 30', 'Limited, details not listed', 'Permit required', 'Listed as impassable', 'Closed to motor vehicles', 'Closed to motor vehicles from January 1 - April 30', 'Closed to all use from December 1 to April 15; closed to all motorized use from May 1 to June 15'];
  const notes = [''].concat(texts.flatMap(t => ['BLM: ' + t, 'State record: ' + t])), names = ['', 'Loop (Closed in Winter)', 'Loop (Closed May 1 - October 31)', 'Loop (Closed to motorcycles)', 'Loop (Closed to ATVs)', 'Loop (Closed)'], states = ['', 'Vehicles 50 inches wide or less', 'Not for motor vehicles'];
  const made = notes.flatMap(note => names.flatMap(name => states.flatMap(state => [['roads_added', { open: true, kind: 'open' }], ['roads_added', { kind: 'other' }]].concat(['Motorcycle single track', 'ATV trail', 'UTV trail', 'All vehicles'].map(use => ['trails', { motor: true, use }])).map(([l, q]) => [l, { ...q, note, name, state }]))))
    .concat(['1', '2', '3', '6', '7', '9'].flatMap(symbol => names.flatMap(name => states.flatMap(state => ['01/01-12/31', '05/01-11/30', '12/01-04/30', '01/01-04/30,06/16-12/31', ''].flatMap(when => [{}, { atv: '' }, { jeep: '' }, { motorcycle: '', atv: '' }].map(less => ['mvum_trails', { symbol, name, state, car: when, jeep: when, atv: when, motorcycle: when, ...less }]))))));
  const HARD = { closed: 5, no: 4, doubt: 3, limited: 2, listed: 1, none: 0 }, closedOn = (note, d) => [...note.matchAll(/closed (\w+) (\d+) - (\w+) (\d+)/gi)].some(m => { const n = (w, x) => ('JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(w.slice(0, 3)) / 3 + 1) * 100 + +x, a = n(m[1], m[2]), b = n(m[3], m[4]); return a <= b ? d >= a && d <= b : d >= a || d <= b; });
  let combos = 0, apart = 0;
  made.forEach(([l, raw]) => {
    Object.keys(raw).forEach(k => { if (raw[k] === '') delete raw[k]; });
    const forest = l === 'mvum_trails', rec = forest ? recOf(l, raw) : recFor(l, box.VEHICLES.barred({ ...raw })), p = box.VEHICLES.barred({ ...raw });
    if (forest) box.VEHICLES.settle(p);
    ['car', 'utv', 'atv', 'motorcycle'].forEach(kind => pairs.forEach(days => {
      combos++;
      const F = box.F, bad = [], on = drawn(l, p, kind, days), r = box.VEHICLES.verdict(l, p, kind, days), each = days.map(d => box.VEHICLES.verdict(l, p, kind, d).v), closed = !!raw.name && box.LISTS.shutName(raw.name);
      const j = closed || !rec && box.LISTS.named(raw.name, kind, days) ? null : box.onDays(['track', {}], rec, 1, kind, days), listed = !!(j && j.say & F.listed), warned = !!(j && j.say & (F.norec | F.wide | F.doubt | F.called | F.unread | F.width | F.unlisted));
      const row = (box.VEHICLES.rows(l, p, days.map(d => ({ d, text: 'on day ' + d }))).find(x => x[0] === { car: 'jeep', utv: 'utv', atv: 'atv', motorcycle: 'moto' }[kind]) || [])[2], f = file(l, p, { kind }, days.map(d => ({ d, text: 'day ' + d }))), said = f.say.join(' ');
      if (HARD[r.v] !== Math.max(...each.map(v => HARD[v]))) bad.push('not the strictest day: ' + r.v + ' of ' + each);
      if ((on === 'hidden') !== !j) bad.push('ride view ' + on + ', planner ' + (j ? 'goes there' : 'keeps off'));
      if ((on === 'green') !== listed) bad.push('ride view ' + on + ', planner counts it as ' + (listed ? 'listed' : 'not listed'));
      if (on === 'dashed' && !warned) bad.push('dashed, and the planner warns of nothing');
      if (on === 'dashed' && r.v === 'doubt' && j.cost < 6) bad.push('a doubt, and the planner does not use it last');
      if (listed && j.say & (F.doubt | F.called | F.unread | F.norec)) bad.push('the planner counts it as listed and warns');
      if (on === 'green' && f.flag) bad.push('green, and the file says ' + f.flag);
      if ((on === 'dashed' || on === 'hidden') && !f.flag) bad.push(on + ', and the name in the file says nothing');
      if (!forest && row !== undefined) {
        if ((row === 'listed') !== (on === 'green')) bad.push('row "' + row + '", ride view ' + on);
        if (/^(closed|not listed$|only (\d|if)|BLM lists this)/.test(row) !== (on === 'hidden')) bad.push('row "' + row + '", ride view ' + on);
        if (said.indexOf(': ' + row + '.') < 0) bad.push('the file does not say "' + row + '": ' + said.slice(0, 200));
      }
      if (!forest && row === undefined && on === 'dashed' && raw.open) bad.push('dashed, and no row in the popup');
      if (forest && on === 'dashed' && !/but |unknown|part of the year|4x4s/.test(row) && !(kind === 'utv' && /only 50/.test(row))) bad.push('dashed, and the row says "' + row + '"');
      if (forest && said.indexOf(': ' + row + '.') < 0 && said.indexOf('no dates and no vehicles') < 0 && !closed) bad.push('the file does not say "' + row + '"');
      if (!forest && days.some(d => closedOn(raw.note || '', d)) && on !== 'hidden') bad.push('closed on one of the days, and ' + on);
      if (!forest && /permit|details not/i.test(raw.note || '') && (listed || on === 'green' || row === 'listed')) bad.push('a permit or an unread limit is lost');
      if (bad.length && apart++ < 14) console.log('FOUR PLACES', l, kind, days.join('+'), JSON.stringify(raw), r.v, Object.keys(r.why).join(), bad.join('; '));
    }));
  });
  limits += apart;
  console.log(made.length + ' made-up lines, ' + combos + ' times a machine and one or two days: ride view, planner, popup and saved file differ ' + apart + ' times');
  // Badin Lake's winter order: the days in js/vehicles.js are those of layers/permits.json, and hold for a bicycle in the ride view and the planner alike
  const badin = JSON.parse(read(ROOT, 'layers', 'permits.json')).hikes.find(h => h.id === 'badin-lake-ohv');
  if (!badin || !/From December 15 through March 31, every year, no motor vehicles, no bicycles/.test(JSON.stringify(badin.rules)) || box.VEHICLES.badin.from !== 1215 || box.VEHICLES.badin.to !== 331) { limits++; console.log('BADIN LAKE: the order in layers/permits.json is not the one in js/vehicles.js'); }
  [[115, false], [331, false], [401, true], [715, true], [1214, true], [1215, false]].forEach(([d, open]) => {
    const p = { symbol: '7', park: 'badin', name: 'DUTCH JOHN OHV' }, ride = drawn('mvum_trails', p, 'bicycle', d) !== 'hidden', way = !!box.judge(['path', {}], ['T', p.name, '7', '', '', '', 'badin'], 1, 'bicycle', d);
    if (ride !== open || way !== open) { limits++; console.log('BADIN LAKE', d, 'ride view', ride, 'planner', way); }
  });
  console.log(lines3 + ' roads and trails with a limit or a listing, ' + once.size + ' different: popup, ride view and planner differ on ' + unlike3);
  console.log(limited + ' limits in notes: ride view, planner and popup differ ' + limits + ' times');
}
// ---- A state's trail with closed days on a Forest Service route (tools/shared_seasons.py): the three agree, the state's days are never "listed", and both records are named
let seasonal = 0;
if (before < 0) {
  const F = box.F, off = '11/01-04/30', t = (n, ok) => { if (!ok) { seasonal++; console.log('STATE SEASON', n); } }, was = split, YEAR = '01/01-12/31';
  const raws = [['12', 'Special Designation, Seasonal', '05/01-11/30'], ['12', 'Special Designation', YEAR], ['1', 'Roads open to all Vehicles', YEAR], ['2', 'Roads open to all Vehicles, Seasonal', '05/01-11/30'], ['7', 'Trails open to Vehicles 50" or less', YEAR],
    ['12', 'Trails open to Vehicles 62 inches or less wide', '04/01-11/30'], ['2', 'Roads open to all Vehicles, Seasonal', '12/01-03/31'], ['9', 'Trails open to motorcycles only', YEAR], ['2', 'Roads open to all Vehicles, Seasonal', YEAR]].flatMap(([symbol, rule, d]) => [
    { symbol, rule, atv: d, motorcycle: d }, { symbol, rule, atv: d, motorcycle: d, car: d, jeep: d }, { symbol, rule, motorcycle: d, wide: d }, { symbol, rule, atv: d }]);
  raws.forEach(r => {
    const raw = { ...r, id: 'x', state_trail: 'Stony Spur II Trail', state_off: off };
    agree('mvum_trails', raw, 'state season');
    if (/62 inches/.test(r.rule) && r.atv) t('62 inches still said to UTVs', /only 62 inches/.test(box.VEHICLES.words(box.VEHICLES.settle({ ...raw })).find(w => w[1] === 'UTVs')[2]));
    [115, 1110, 1227].forEach(d => ['jeep', 'utv', 'atv', 'motorcycle'].forEach(k => {
      const p = box.VEHICLES.settle({ ...raw }), plain = filter(box.VEHICLES.settle({ ...r }), k, d);
      t('listed on a day the state closes it: ' + k + ' ' + d + ' ' + JSON.stringify(r), popup(p, k, d) !== 'open' && filter(p, k, d) !== 'open');
      t('a day both close is no "maybe": ' + k + ' ' + d + ' ' + JSON.stringify(r), plain !== 'closed' || filter(p, k, d) === 'closed');
      if (plain === 'open') t('both named: ' + k + ' ' + d, /Forest Service lists/.test(box.VEHICLES.stateWords(p)) && /Stony Spur II Trail/.test(box.VEHICLES.stateWords(p)) && box.judge(['track', {}], recOf('mvum_trails', raw), 1, k === 'jeep' ? 'car' : k, d).say & F.offseason);
    }));
    ['jeep', 'utv', 'atv', 'motorcycle'].forEach(k => t('July 15 changes nothing: ' + k + ' ' + JSON.stringify(r), filter(box.VEHICLES.settle({ ...raw }), k, 715) === filter(box.VEHICLES.settle({ ...r }), k, 715)));
  });
  seasonal += split - was;
  console.log('a state\'s closed season on a Forest Service route: ' + (seasonal ? seasonal + ' WRONG' : 'OK'));
}
// ---- The list of the agency that runs a trail beats OpenStreetMap (OFFICIAL in tools/build_routes.py), for the vehicles it names and no others
let lists = 0;
if (before < 0) {
  const F = box.F, go = (tags, rec, kind, o = {}) => box.judge([o.cls || 'path', tags], rec, o.flag || 0, kind, o.day || 715), t = (n, ok) => { if (!ok) { lists++; console.log('OFFICIAL LIST', n); } };
  const utv = ['A', 'BW 12', 'UTV trail', 'hatfield'], atv = ['A', 'BW 12', 'ATV trail', 'hatfield'], bike = ['A', 'BW 12', 'Motorcycle single track', 'hatfield'], osm = { motor_vehicle: 'no', atv: 'yes', motorcycle: 'yes' };
  const said = j => j && j.say & F.official && !(j.say & (F.listed | F.norec | F.ground | F.width | F.doubt));
  ['atv', 'utv', 'motorcycle'].forEach(k => { t('on the list, "no" in OpenStreetMap: ' + k, said(go(osm, utv, k))); t('on a track: ' + k, said(go({ access: 'no' }, utv, k, { cls: 'track' }))); });
  t('without the list', go(osm, null, 'utv') === null);
  t('a car is not on it', go({ motor_vehicle: 'no' }, utv, 'car') === null && go({ motor_vehicle: 'no' }, utv, 'car', { cls: 'track' }) === null);
  t('a UTV on an ATV trail', go(osm, atv, 'utv') === null && go({ motor_vehicle: 'yes' }, atv, 'utv') === null);
  t('an ATV on a motorcycle trail', go(osm, bike, 'atv') === null && said(go(osm, bike, 'motorcycle')));
  t('a word for this one machine', go({ atv: 'no' }, utv, 'atv') === null && go({ ohv: 'no' }, utv, 'utv') === null);
  t('private stays private', go({ motor_vehicle: 'private' }, utv, 'utv') === null && go({ access: 'private' }, utv, 'atv') === null);
  const shut = { 'motor_vehicle:conditional': 'no @ (Dec 1-Mar 31)' };
  t('a dated closure', go(shut, utv, 'utv', { day: 115 }) === null && said(go(shut, utv, 'utv')));
  t('a dated closure over a plain "no"', go({ ...shut, motor_vehicle: 'no' }, utv, 'utv', { day: 115 }) === null);
  t('a dated closure behind "atv=yes"', go({ ...shut, atv: 'yes' }, utv, 'atv', { day: 115 }) === null && said(go({ ...shut, atv: 'yes' }, utv, 'atv')));
  t('private behind a plain "no"', go({ motor_vehicle: 'no', access: 'private' }, utv, 'utv') === null);
  t('closed to UTVs by its name', go({ ...osm, noatv: 'utv' }, utv, 'utv') === null);
  const days = { motor_vehicle: 'yes', atv: 'yes', 'utv:conditional': 'no @ (Dec 1-Mar 31)' }, open = { motor_vehicle: 'yes', atv: 'yes' };
  t('"utv=no" is for UTVs only', ['path', 'track'].every(cls => go({ ...open, noatv: 'utv' }, null, 'utv', { cls }) === null && go({ ...open, noatv: 'utv' }, null, 'atv', { cls }) && go({ ...open, noatv: 'utv' }, null, 'car', { cls: 'track' })));
  t('"utv=no" on some days', go(days, null, 'utv', { cls: 'track', day: 115 }) === null && go(days, null, 'utv', { cls: 'track' }) && go(days, null, 'atv', { cls: 'track', day: 115 }));
  const two = { ...open, 'utv:conditional': 'no @ (Jan-Mar); private @ (Jul-Aug)' };
  t('two spans of days', [[215, null], [515, 1], [715, null]].every(([d, ok]) => !!go(two, null, 'utv', { cls: 'track', day: d }) === !!ok));
  t('days it cannot read keep UTVs out, and only them', go({ ...days, 'utv:conditional': 'no @ wet' }, null, 'utv', { cls: 'track' }) === null && !(go({ ...days, 'utv:conditional': 'no @ wet' }, null, 'atv', { cls: 'track' }).say & F.season));
  t('a gate with "utv=no"', box.stopped([0, 'gate', { noatv: 'utv' }], 'utv', 715) && !box.stopped([0, 'gate', { noatv: 'utv' }], 'atv', 715));
  t('too narrow', go({ ...osm, inches: 50 }, utv, 'utv') === null);
  t('in wilderness', go(osm, utv, 'utv', { flag: 4 }) === null);
  t('a line only near the list', go(osm, utv, 'utv', { flag: 16 }) === null);
  t('a public road beside it says nothing', !(go({}, utv, 'utv', { cls: 'residential' }).say & F.official));
  t('a walker hears of the permit', go({}, utv, 'foot').say & F.official);
  const N = ['N', 'State trail', '11/01-03/31'], off = j => !!(j && j.say & F.offseason);
  t('closed season: path left out', go({ atv: 'yes' }, N, 'atv', { day: 115 }) === null && go({ atv: 'yes' }, N, 'atv') && !off(go({ atv: 'yes' }, N, 'atv')));
  t('closed season: track and small road said', off(go({}, N, 'atv', { cls: 'track', day: 115 })) && off(go({}, N, 'car', { cls: 'track', day: 115 })) && off(go({}, N, 'utv', { cls: 'unclassified', day: 1101 })) && !off(go({}, N, 'atv', { cls: 'track' })));
  t('closed season: not said to cars on streets, on highways or on foot', !off(go({}, N, 'car', { cls: 'residential', day: 115 })) && !off(go({}, N, 'atv', { cls: 'secondary', day: 115 })) && !off(go({}, N, 'foot', { day: 115 })) && go({}, N, 'foot', { day: 115 }));
  const gated = box.stopped(['x', 'gate', { access: 'private' }], 'utv', 715);
  t('a locked gate still stops', gated);
  console.log('the official list over OpenStreetMap: ' + (lists ? lists + ' WRONG' : 'OK'));
}
if (process.argv.includes('--show')) console.log(shown.slice(0, 25).join('\n'));
if (sample.length) console.log(sample.length + ' routes in the sample: ' + asked + ' compared, ' + none + ' without a record there, ' + gone + ' no longer in the files');
if (gone > sample.length / 4) console.log('TOO MANY are gone: ask for a new sample (tools/check_vehicles.py --ask)');
process.exitCode = shown.length || split || cases || limits || lists || seasonal || gone > sample.length / 4 ? 1 : 0;
