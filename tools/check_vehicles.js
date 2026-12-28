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
const ride = read(ROOT, 'js', 'ride.js'), expr = vm.runInContext('(' + /  function open(?:On)?\(field, d\) \{[\s\S]*?\n  \}\n/.exec(ride)[0] + ')', box);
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
  return !j ? 'closed' : j.say & F.listed ? 'open' : j.say & (F.norec | F.wide | (F.doubt || 0) | (F.called || 0)) ? 'unknown' : 'said nothing';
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

const twice = new Set(), hidden = new Set(), stricter = new Set(), DAYS = [115, 520, 715, 1110], wrong = {}, routes = {}, shown = [];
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
  Object.assign(says, { '!=': a => a[0] !== a[1], concat: a => a.join('') });
  const part = (from, to) => { const i = ride.indexOf(from), j = ride.indexOf(to, i); if (i < 0 || j < 0) throw new Error('js/ride.js has no ' + from); return ride.slice(i, j); };
  // what filters() leans on, cut out of the file: the words it reads, the dates, the note's reading and the filters themselves
  const view = vm.runInContext('(function (B, VEHICLES) { var kind, dayIs, notes, on = true, picked = "", ASK = VEHICLES.ask;\n' +
    'function dayNumbers() { return [].concat(dayIs); }\n' + part('  // "06/16-09/14" in the data', '  // What a note, a name') + part('  function when(', '  function narrow') +
    part('  function filters()', '  // ---- A closure wins over a record') + part('  function forBike()', '  function routes()') +
    'return { at: function (k, d) { kind = k; dayIs = d; return k === "bicycle" ? forBike() : filters(); }, words: B.closedWords, rows: B.trailRows }; })', box);
  const has = (e, p) => !Array.isArray(e) ? e : e[0] === 'has' ? e[1] in p : e[0] === 'literal' || e[0] === 'get' ? run(e, p) : ['all', 'any', '!', 'in', '==', '!=', '<=', '>=', 'concat'].includes(e[0]) ? says[e[0]](e.slice(1).map(x => has(x, p))) : run(e, p);
  const words = ['BLM: ', 'State record: '].flatMap(by => [48, 50, 60, 65].map(w => by + 'Only vehicles ' + w + ' inches wide or less'))
    .concat(['State record: Closed January 1 - July 31', 'BLM: Closed December 1 - April 15', 'BLM: Closed December 1 - April 15. Only vehicles 50 inches wide or less', 'State record: Only vehicles 50 inches wide or less. Closed March 1 - May 22']);
  const lines = words.flatMap(note => [['roads_added', { open: true, kind: 'open', note }], ['roads_added', { kind: 'other', note }]]
    .concat(['ATV trail', 'UTV trail', 'All vehicles'].map(use => ['trails', { motor: true, use, note }])));
  lines.forEach(([l, raw]) => {
    const p = box.VEHICLES.barred({ ...raw }), rec = ['B', '', p.use || (p.open ? 'open' : 'road'), p.note].concat(p.bars ? [p.bars] : []);
    if (p.open) rec[2] = 'road';                // as tools/build_routes.py writes a road with a note
    const B = { width50: NARROW, held: n => n === l ? [{ properties: p }] : [] }, site = view(B, box.VEHICLES);
    ['car', 'utv', 'atv', 'motorcycle'].forEach(kind => DAYS.concat(1225).forEach(d => {
      const f = site.at(kind, d), j = box.judge(['track', {}], rec, 1, kind, d), path = box.judge(['path', {}], rec, 1, kind, d);
      const on = l === 'trails' ? (has(f.blm, p) ? 'green' : has(f.unsure, p) ? 'dashed' : 'hidden') : has(f.open, p) ? 'green' : has(f.askOpen, p) ? 'dashed' : has(f.roads, p) ? 'plain' : 'hidden';
      limited++;
      const wrong = [];
      if ((on === 'hidden') !== !j) wrong.push('ride view ' + on + ', planner ' + (j ? 'goes there' : 'keeps off'));
      if (l === 'trails' && kind !== 'car' && !path !== !j) wrong.push('planner: a track ' + (j ? 'yes' : 'no') + ', a path ' + (path ? 'yes' : 'no'));
      if (j && on !== 'green' && j.say & box.F.listed) wrong.push('ride view ' + on + ', planner says listed');
      if (kind === 'utv' && /Only vehicles (48|50) /.test(p.note) && (j || on !== 'hidden')) wrong.push('a UTV over 50 inches: ' + on + (j ? ', routed' : ''));
      const wide = l === 'trails' && kind === 'utv' ? (site.rows(p, 'listed', { day: d, text: 'that day' }).find(x => x[1] === 'UTVs') || [])[2] : '';
      if (l === 'trails' && kind === 'utv' && /^(listed|uncertain, the records differ: ask first), only \d+ inches/.test(wide) !== !!(j && /Only vehicles/.test(p.note) && p.use !== 'ATV trail')) wrong.push('popup "' + wide + '", planner ' + (j ? 'goes there' : 'keeps off'));
      const shut = [...p.note.matchAll(/Closed (\w+) (\d+) - (\w+) (\d+)/g)].some(m => { const n = (w, x) => ('JanFebMarAprMayJunJulAugSepOctNovDec'.indexOf(w.slice(0, 3)) / 3 + 1) * 100 + +x, a = n(m[1], m[2]), b = n(m[3], m[4]); return a <= b ? d >= a && d <= b : d >= a || d <= b; });
      const row = site.words(p.note, { day: d, text: 'that day' });
      if (shut !== /^closed on that day, listed \d\d\/\d\d to \d\d\/\d\d$/.test(row) || !shut && row) wrong.push('popup row "' + row + '" on a day that is ' + (shut ? 'closed' : 'open'));
      if (wrong.length && limits++ < 8) console.log('A LIMIT READ TWO WAYS', kind, d, JSON.stringify(p), wrong.join('; '));
    }));
  });
  const row = (note, d) => view({ width50: NARROW, held: () => [] }, box.VEHICLES).words(note, { day: d, text: 'X' });
  [['BLM: Closed Dec 1 - Apr 15', 1227, 'closed on X, listed 04/16 to 11/30'], ['BLM: Closed March 1 - February 28', 1227, 'closed on X'], ['BLM: Closed January 1 - February 28. Closed November 1 - December 31', 115, 'closed on X, listed 03/01 to 10/31'],
    ['BLM: Closed March 25 - May 15 5:00AM - 9:00AM', 401, 'closed at some hours on X, listed at all hours 05/16 to 03/24'], ['BLM: Closed April 1 - May 31. Closed September 1 - October 31', 415, 'closed on X, listed 11/01 to 03/31 and 06/01 to 08/31'], ['BLM: Closed January 1 - December 31', 415, 'closed on X'], ['', 415, '']]
    .forEach(([note, d, want]) => { const got = row(note, d); if (got !== want) { limits++; console.log('A ROW READ WRONG', note, d, '|', got, '| not', want); } });

  // ---- Every trail and road of every area on this computer that has a limit, a state's word or a name that says closed: popup, ride view and planner, for the four machines and a bicycle
  const recFor = (l, p) => {                    // as tools/build_routes.py writes it
    const land = /^[SPO]$/.test(p.via || '') || (l === 'trails' && p.via), end = (p.bars ? [p.bars] : []).concat(land ? ['land'] : []), none = '(Not for motor vehicles|Foot and horse only)[^/]*', noMotor = new RegExp('^' + none + '( / ' + none + ')*$').test(p.state || ''), foot = /no bicycles/.test(p.state || '') && !/no bicycles/.test(p.note || '') ? '. State record: no bicycles' : '';
    if (l === 'trails') return p.shut ? ['X', p.name || '', 'all'] : p.status === 'Closed' ? ['X', p.name || ''] : p.motor && !p.wilderness && !p.by ? ['B', p.name || '', p.use || '', ((p.note || '') + foot).replace(/^\. /, '')].concat(end) :
      !p.motor && (noMotor || foot) ? ['B', p.name || '', '', ((noMotor ? 'State record: Not for motor vehicles' : '') + foot).replace(/^\. /, '')] :
      !p.motor && !p.wilderness && !p.by && /^(BLM|State record): .*\bclos(ed|ure)\b/i.test(p.note || '') ? ['B', p.name || '', p.use || '', p.note] : null;
    return p.kind === 'closed' ? ['X', p.name || ''] : p.note ? ['B', p.name || p.id || '', 'road', p.note + foot].concat(p.open ? end : land ? ['land'] : []) :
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
    const B = { width50: NARROW, held: n => n === l ? [{ properties: p }] : [] }, site = view(B, box.VEHICLES), flag = 1 | (p.wilderness ? 4 : 0);
    // A name that says closed is on the OpenStreetMap road too, and dress() reads it there; "(Closed in Winter)" comes as a tag from tools/build_routes.py
    const go = (cls, kind, d) => kind !== 'foot' && box.LISTS.shutName(called) ? null : !rec && box.LISTS.named(called, kind, d) ? null : box.judge([cls, {}], rec, flag, kind, d);
    ['car', 'utv', 'atv', 'motorcycle', 'bicycle'].forEach(kind => [115, 331, 401, 520, 715, 1110].forEach(d => {
      const f = site.at(kind, d), j = go('track', kind, d), path = go('path', kind, d), small = go('unclassified', kind, d), say = m => seen.bad.push(kind + ' ' + d + ': ' + m);
      if (kind === 'bicycle') {
        const there = has(l === 'trails' ? f.trails : f.roads, p);
        if (rec && rec[0] === 'X' && !p.shut) return;      // closed to motor vehicles only
        if (!rec && !p.wilderness && !p.by && box.VEHICLES.noBikes(p, d)) say('closed to bicycles, and no record for the planner');
        if (rec && there !== !!j) say('ride view ' + (there ? 'shows' : 'hides') + ' it, planner ' + (j ? 'goes there' : 'keeps off'));
        if (rec && (!j !== !path || !p.wilderness && !j !== !small)) say('planner: a track, a path and a small road are not the same');
        return;
      }
      const on = l === 'trails' ? (has(f.blm, p) ? 'green' : has(f.unsure, p) ? 'dashed' : 'hidden') : has(f.open, p) ? 'green' : has(f.askOpen, p) ? 'dashed' : has(f.roads, p) ? 'plain' : 'hidden';
      const main = l === 'roads_added' && p.kind === 'main', unread = !!(j && j.say & box.F.unread), v = box.VEHICLES.limit(p.note, d, kind);
      if (rec && !main && (p.motor || l !== 'trails' || rec[3] !== 'State record: no bicycles' && /no decision on record/.test(p.note || '') && (!p.use || box.VEHICLES.uses[kind].includes(p.use)))) {      // a trail that is no motor route is not drawn in this view
        // A trail whose record names no machine is hidden for a jeep: nothing says that one fits.
        if ((on === 'hidden') !== !j && !(l === 'trails' && kind === 'car' && !p.use && on === 'hidden')) say('ride view ' + on + ', planner ' + (j ? 'goes there' : 'keeps off'));
        if (on === 'green' && (!j || !(j.say & box.F.listed) && rec.indexOf('land') < 0)) say('green, and the planner does not say listed');
        if (on !== 'green' && j && j.say & box.F.listed) say('ride view ' + on + ', planner says listed');
        if (v === 'unclear' && j && (!unread || on !== 'dashed' && on !== 'hidden' || j.cost < 6)) say('a limit nobody can read: ride view ' + on + ', planner ' + (unread ? 'says so' : 'does not say so') + ', cost ' + j.cost);
      }
      if (l === 'trails' && p.motor && p.use && !p.by && !p.via && !p.wilderness) {
        const row = { car: 'Jeeps, cars and trucks', utv: 'UTVs', atv: 'ATVs', motorcycle: 'Motorcycles' }[kind], w = (site.rows(p, 'listed', { day: d, text: 'that day' }).find(x => x[1] === row) || [])[2] || 'not there';
        const pop = /^listed$/.test(w) ? 'listed' : /^listed, |^uncertain|^only in the state|ask about width/.test(w) ? 'limit' : w === 'listed if street legal' ? 'street' : 'no';
        const want = pop === 'no' || pop === 'street' ? ['hidden'] : pop === 'limit' ? ['dashed'] : ['green'];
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
  // Kept because each was said two ways once (a review of 28 Dec 2026), also those that no road on the map has today
  const kept = [['trails', { motor: true, use: 'ATV trail', note: 'BLM: Listed as impassable' }, 'atv', 715, 'closed: read the limit below'], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Listed as impassable' }, 'bicycle', 715, false], ['trails', { motor: true, use: 'All vehicles', note: 'BLM: Limited, details not listed' }, 'car', 715, 'listed, with a limit: read it below'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'atv', 715, 'closed that day, by its name'], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'motorcycle', 715, 'listed'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'atv', 115, 'closed that day, by its name'], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'atv', 715, 'listed'],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed)', shut: true }, 'atv', 715, undefined], ['trails', { motor: true, use: 'ATV trail' }, 'utv', 715, 'not listed, ask about width'], ['trails', { motor: true, use: 'UTV trail', note: 'BLM: 50" or less' }, 'utv', 715, 'only 50 inches wide or less'],
    ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Only vehicles 50 inches wide or less' }, 'utv', 715, 'only 50 inches wide or less'], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: ATVs only' }, 'motorcycle', 715, 'not listed'],
    ['trails', { state: 'Foot and horse only: no motor vehicles, no bicycles' }, 'bicycle', 715, false], ['roads_added', { kind: 'other', state: 'Foot and horse only: no motor vehicles, no bicycles', note: 'State record: Not for motor vehicles' }, 'bicycle', 715, false],
    ['trails', { name: 'Loop (Closed)', shut: true }, 'bicycle', 715, false], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'bicycle', 115, false], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, 'bicycle', 715, true],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed to ATVs)' }, 'bicycle', 715, true], ['trails', { state: 'Not for motor vehicles / Foot and horse only: no motor vehicles, no bicycles' }, 'bicycle', 715, false],
    ['trails', { motor: true, use: 'All vehicles', name: 'Loop (Closed in Winter)', note: 'BLM: Street-legal vehicles only' }, 'motorcycle', 115, 'closed that day, by its name'],
    ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 401, false], ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all motorized use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 401, true],
    ['roads_added', { kind: 'other', note: 'BLM: Route is closed to all use from December 1 to April 15 due to Idaho Fish & Game closures.' }, 'bicycle', 715, true]];
  kept.forEach(([l, p, kind, d, want]) => {
    three(l, p, 'a kept case');
    const site = view({ width50: NARROW, held: n => n === l ? [{ properties: p }] : [] }, box.VEHICLES), f = site.at(kind, d);
    const got = kind === 'bicycle' ? has(l === 'trails' ? f.trails : f.roads, p) : (site.rows(p, 'listed', { day: d, text: 'X' }).find(x => x[1] === { car: 'Jeeps, cars and trucks', utv: 'UTVs', atv: 'ATVs', motorcycle: 'Motorcycles' }[kind]) || [])[2];
    if (got !== (typeof want === 'string' ? want.replace('that day', 'on X') : want)) { limits++; console.log('A KEPT CASE WRONG', kind, d, JSON.stringify(p), '|', got, '| not', want); }
  });
  // A 50 inch route of the Forest Service that Idaho Parks limits too: closed to a UTV over 50 inches, and no second warning that says otherwise
  const tight = box.VEHICLES.settle(box.VEHICLES.barred({ symbol: '8', rule: 'x', atv: '06/16-10/14', motorcycle: '06/16-10/14', state: 'Not for motor vehicles' }));
  if (box.VEHICLES.doubted('mvum_trails', tight) !== 'ma' || !/^06\/16 to 10\/14, only 50 inches wide or less$/.test(box.VEHICLES.words(tight).find(x => x[1] === 'UTVs')[2])) { limits++; console.log('A 50 INCH ROUTE', box.VEHICLES.doubted('mvum_trails', tight), JSON.stringify(box.VEHICLES.words(tight))); }
  // Two dates at once (Pacific and Mountain time around midnight, a wide view): what is closed on one of them is closed. December 31 and January 1, March 31 and April 1
  [['trails', { motor: true, use: 'ATV trail', note: 'BLM: Closed January 1 - April 30' }, [1231, 101], true], ['trails', { motor: true, use: 'ATV trail', note: 'BLM: Closed January 1 - April 30' }, [1230, 1231], false],
    ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, [331, 401], true], ['trails', { motor: true, use: 'ATV trail', name: 'Loop (Closed in Winter)' }, [401, 402], false]].forEach(([l, p, d, shut]) => {
    const f = view({ width50: NARROW, held: n => n === l ? [{ properties: p }] : [] }, box.VEHICLES).at('atv', d), way = box.onDays(['track', {}], recFor(l, p), 1, 'atv', d);
    if (!has(f.blm, p) !== shut || !way !== shut) { limits++; console.log('TWO DATES', d, JSON.stringify(p), 'ride view', has(f.blm, p), 'planner', !!way); }
  });
  // Four cases of an outside review of dce9d5868 (28 Dec 2026), each wrong before.
  const must = (name, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { limits++; console.log('REVIEWED CASE WRONG', name, '|', JSON.stringify(got), '| not', JSON.stringify(want)); } };
  // 1. A Forest Service route whose own name says closed in winter, on days its record lists: dashed, used last, said. For a bicycle the name alone counts.
  const YEAR = '01/01-12/31', loop = { symbol: '1', name: 'Loop (Closed in Winter)', car: YEAR, jeep: YEAR, atv: YEAR, motorcycle: YEAR };
  ['mvum_roads', 'mvum_trails'].forEach(l => {
    const p = box.VEHICLES.settle({ ...loop }), at = view({ width50: NARROW, held: n => n === l ? [{ properties: p }] : [] }, box.VEHICLES);
    ['car', 'utv', 'atv', 'motorcycle'].forEach(kind => [[115, 'dashed'], [331, 'dashed'], [401, 'green'], [715, 'green'], [[331, 401], 'dashed']].forEach(([d, want]) => {
      const f = at.at(kind, d), F = box.F;
      must(l + ' ' + kind + ' ' + d + ' ride view', has(f.agency, p) ? 'green' : has(f.ask, p) ? 'dashed' : 'hidden', want);
      ['track', 'path'].forEach(cls => [{}, { winter: 1 }].forEach(tags => { const j = box.onDays([cls, tags], recOf(l, loop), 1, kind, [].concat(d)); must(l + ' ' + kind + ' ' + d + ' planner on a ' + cls, [!!j, !!(j && j.say & F.called), !!(j && j.cost >= 5 * box.judge([cls, {}], recOf(l, { ...loop, name: 'x' }), 1, kind, 715).cost)], [true, want === 'dashed', want === 'dashed']); }));
    }));
    [[115, false], [715, true]].forEach(([d, want]) => { must(l + ' bicycle ' + d, [has(at.at('bicycle', d).mvum, p), !!box.judge(['track', {}], recOf(l, loop), 1, 'bicycle', d)], [want, want]); });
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
  const pair = box.VEHICLES.barred({ motor: true, use: 'UTV trail', state: 'Vehicles 50 inches wide or less' }), ps = view({ width50: NARROW, held: n => n === 'trails' ? [{ properties: pair }] : [] }, box.VEHICLES);
  must('two records on a trail', [ps.rows(pair, 'listed', { day: 715, text: 'X' }).map(x => x[2]), has(ps.at('utv', 715).unsure, pair), has(ps.at('atv', 715).blm, pair)], [['uncertain, the records differ: ask first', 'listed', 'listed'], true, true]);
  const both = box.VEHICLES.settle(box.VEHICLES.barred({ ...loop, name: 'Loop', state: 'Vehicles 50 inches wide or less' }));
  must('two records on a Forest Service route', box.VEHICLES.words(both).map(w => w[2]), ['all year, but the records differ: ask first', 'all year, but the records differ: ask first', 'all year', 'all year']);
  // The saved file (rules() in js/files.js) says the same in cases 1, 3 and 4
  const saved = read(ROOT, 'js', 'files.js'), cut = saved.slice(saved.indexOf('  var RIDES = '), saved.indexOf('  function from_('));
  const file = vm.runInContext('(function (B, VEHICLES, LEGEND) {' + cut + 'return rules; })', box)({ width50: NARROW, VIA: {}, doubted: box.VEHICLES.doubted, doubtWords: () => 'Not certain', isRubicon: () => false, closedWords: () => '',
    trailRows: (p, yes, g) => box.VEHICLES.trail(p, g.day, 'on ' + g.text, yes) }, box.VEHICLES, new Proxy({}, { get: () => ({ label: 'x' }) }));
  const flagOf = (l, p, kind, d) => file(l, p, kind && { kind }, d, 'that day'), named2 = box.VEHICLES.settle({ ...loop });
  must('file, a name closed in winter', [flagOf('mvum_trails', named2, 'atv', 115).flag, flagOf('mvum_trails', named2, '', 115).flag, flagOf('mvum_trails', named2, 'bicycle', 115).flag, flagOf('mvum_trails', named2, 'atv', 715).flag, flagOf('mvum_trails', named2, 'atv', 715).say.some(x => /^Its name says closed in winter; the record says all year/.test(x))],
    ['its name says closed, ask first', 'its name says closed, ask first', 'closed by its name', '', true]);
  must('file, a permit', flagOf('trails', { motor: true, use: 'ATV trail', note: 'BLM: Permit required, closed January 1 - April 30', src: 'B' }, 'atv', 715).flag, 'has limits, read the notes');
  const two = flagOf('trails', { ...pair, src: 'B' }, 'utv', 715);
  must('file, two records', [two.flag, two.say.some(x => /UTVs: uncertain, the records differ/.test(x)), two.say.some(x => /UTVs: listed/.test(x))], ['not confirmed open', true, false]);
  // Badin Lake's winter order: the days in js/vehicles.js are those of layers/permits.json, and hold for a bicycle in the ride view and the planner alike
  const badin = JSON.parse(read(ROOT, 'layers', 'permits.json')).hikes.find(h => h.id === 'badin-lake-ohv');
  if (!badin || !/From December 15 through March 31, every year, no motor vehicles, no bicycles/.test(JSON.stringify(badin.rules)) || box.VEHICLES.badin.from !== 1215 || box.VEHICLES.badin.to !== 331) { limits++; console.log('BADIN LAKE: the order in layers/permits.json is not the one in js/vehicles.js'); }
  [[115, false], [331, false], [401, true], [715, true], [1214, true], [1215, false]].forEach(([d, open]) => {
    const p = { symbol: '7', park: 'badin', name: 'DUTCH JOHN OHV' }, ride = has(view({ width50: NARROW, held: () => [] }, box.VEHICLES).at('bicycle', d).mvum, p), way = !!box.judge(['path', {}], ['T', p.name, '7', '', '', '', 'badin'], 1, 'bicycle', d);
    if (ride !== open || way !== open) { limits++; console.log('BADIN LAKE', d, 'ride view', ride, 'planner', way); }
  });
  console.log(lines3 + ' roads and trails with a limit or a listing, ' + once.size + ' different: popup, ride view and planner differ on ' + unlike3);
  console.log(limited + ' limits in notes: ride view, planner and popup differ ' + limits + ' times');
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
process.exitCode = shown.length || split || cases || limits || lists || gone > sample.length / 4 ? 1 : 0;
