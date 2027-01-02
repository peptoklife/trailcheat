// Test the closures the trip planner goes by: "shut" in layers/permits.json (tools/shut_rules.py says what it is) against js/plan-worker.js.
//   node tools/check_shut.js [--store <folder with layers/<id>/<version>/>] [--nets <folder with <id>.json, each a routes.json>] [--rules <another permits.json>] [-v]
// First a small made-up network, always. Then every closure against the planner's own roads: one that finds none closes nothing, and fails. Squares that are
// not on this computer are named and not tested. -v: the roads each closure finds, in kilometres.
const fs = require('fs'), path = require('path'), W = require('../js/plan-worker.js'), ROOT = path.join(__dirname, '..');
const arg = n => process.argv.includes(n) ? process.argv[process.argv.indexOf(n) + 1] : null, loud = process.argv.includes('-v');
let bad = 0, good = 0;
function is(what, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) good++; else { bad++; console.log('WRONG', what, '\n   got ', JSON.stringify(got), '\n   want', JSON.stringify(want)); } }

// The highways in the outline of a closure that says nothing about them, neither "every", "spare" nor "not": { name: kilometres }. They stay open, which the writer must have meant
function highways(net, h, n) {
  const s = h.shut[n], out = {};
  if (!s.shape || s.every || s.spare || s.on || s.way) return out;
  const list = [Object.assign({}, h, { shut: [Object.assign({}, s, { every: 1 })] })], g = W.cut(Object.assign({}, net, { closed: null, closedBy: null, cutFor: null, cutNet: null }), list);
  (W.closed(g, list)[0] || { edges: [] }).edges.forEach(e => {
    if (!/^(motorway|trunk|primary|secondary|tertiary)/.test(g.rows[g.row[e]][0])) return;
    const name = g.names[g.name[e]] || 'no name';
    out[name] = (out[name] || 0) + g.len[e] / 1000;
  });
  return out;
}

// ---- A made-up network near 40 N, 110 W. Main Road runs A to B through a gap in the middle (closed), Long Way goes around it, Spur leaves the closed stretch,
//  Side Road leaves the open one, Dead End is reached only over the closed one. One unit is 0.01 degree.
function net(list, names, tags, gates) {           // gates: [place, tags]
  const nodes = [], at = {}, num = [], enc = (o, v) => { do { let b = v % 128; v = Math.floor(v / 128); o.push(v ? b + 128 : b); } while (v); }, sgn = v => v < 0 ? -v * 2 - 1 : v * 2;
  const id = p => { const k = p.join(); if (!(k in at)) { at[k] = nodes.length; nodes.push(p); } return at[k]; }, round = v => Math.round(v * 1e5);
  const edges = list.map(([n, t, ...pts]) => ({ n: names.indexOf(n), t, u: id(pts[0]), v: id(pts[pts.length - 1]), pts })).sort((a, b) => a.u - b.u);
  const box = [-110.2, 39.8, -109.8, 40.2], bn = [], be = [];
  let x = round(box[0]), y = round(box[1]), last = 0;
  nodes.forEach(p => { enc(bn, sgn(round(p[0]) - x)); enc(bn, sgn(round(p[1]) - y)); x = round(p[0]); y = round(p[1]); });
  edges.forEach(e => {
    let m = 0;
    for (let i = 1; i < e.pts.length; i++) m += Math.hypot((e.pts[i][0] - e.pts[i - 1][0]) * 85300, (e.pts[i][1] - e.pts[i - 1][1]) * 111132);
    enc(be, e.u - last); last = e.u; enc(be, sgn(e.v - e.u)); enc(be, e.t); enc(be, e.n); enc(be, 0); be.push(0); enc(be, Math.round(m)); enc(be, e.pts.length - 2);
    let a = e.pts[0];
    e.pts.slice(1, -1).forEach(p => { enc(be, sgn(round(p[0]) - round(a[0]))); enc(be, sgn(round(p[1]) - round(a[1]))); a = p; });
  });
  const b64 = a => Buffer.from(a).toString('base64');
  return W.join([W.unpack({ box, count: [nodes.length, edges.length], nodes: b64(bn), edges: b64(be), tags, names, recs: [], stops: (gates || []).map(([p, t]) => [at[p.join()], 'lift_gate', t]) })]);
}
const P = (x, y) => [-110 + x / 100, 40 + y / 100], A = P(-6, 0), B = P(6, 0), names = ['', 'Main Road (FR 0012)', 'Long Way', 'Spur', 'Side Road', 'Dead End', 'Other Road'];
const fresh = () => net([['Main Road (FR 0012)', 0, A, P(-3, 0), P(0, 0)], ['Main Road (FR 0012)', 0, P(0, 0), P(4, 0)], ['Main Road (FR 0012)', 0, P(4, 0), B], ['Long Way', 0, A, P(-6, 8), P(6, 8), B], ['Spur', 0, P(0, 0), P(0, 3)],
  ['Side Road', 0, P(4, 0), P(4, -4)], ['Dead End', 0, P(0, 0), P(0, -5)], ['Other Road', 0, P(-6, 0), P(-6, -5)]], names, [['unclassified', { access: 'yes' }]]);
const place = (shut, more) => [Object.assign({ id: 'x', by: 'An agency', link: 'https://www.nps.gov/', read: '2026-12-27', box: [-110.1, 39.9, -109.9, 40.1], way: [[P(-1.5, 0), P(0, 0), P(2, 0)]], shut: [].concat(shut) }, more)];
const main = { name: 'Main Road', who: 'motor', way: 1, on: ['12'], days: ['', ''] };
function trip(g, from, to, shut, date, kind) {
  const l = W.solve(g, kind || 'car', +(date || '2027-01-10').slice(5, 7) * 100 + +(date || '2027-01-10').slice(8), [from, to], [false, false], date || '2027-01-10', shut)[0];
  const o = { ok: !!l.ok, km: l.ok ? Math.round(l.metres / 1000) : 0 };
  ['why', 'around', 'inside'].forEach(k => { if (l[k]) o[k] = l[k]; });
  if (l.skirts) o.skirts = l.skirts;
  if (l.maybe && Object.keys(l.maybe).length) o.maybe = Object.keys(l.maybe);
  return o;
}
{
  const g = fresh(), shut = place(main);
  is('no closure known', trip(g, A, B, []), { ok: true, km: 10 });
  is('goes around, and says so', trip(g, A, B, shut), { ok: true, km: 28, around: ['x/0'] });
  is('begins in it: said', trip(g, P(0.5, 0), B, shut).inside, [['x/0'], []]);
  is('ends in it: said', trip(g, B, P(1, 0), shut).inside, [[], ['x/0']]);
  is('the only way there is closed', (t => [t.ok, t.why, t.around])(trip(g, A, P(0, -5), shut)), [false, 'closure', ['x/0']]);
  is('the open part of the same road', trip(g, A, P(-2, 0), shut), { ok: true, km: 3 });
  is('the open part behind it, and a side road', trip(g, B, P(4, -4), shut), { ok: true, km: 6 });
  is('up to where it begins', trip(g, B, P(2.4, 0), shut), { ok: true, km: 3 });
  is('a walker: only motors are shut out', trip(g, A, B, shut, '2027-01-10', 'foot'), { ok: true, km: 10 });
  is('everybody', trip(g, A, B, place(Object.assign({}, main, { who: 'all' })), '2027-01-10', 'foot'), { ok: true, km: 28, around: ['x/0'] });
  is('listed kinds', ['car', 'utv'].map(k => trip(g, A, B, place(Object.assign({}, main, { who: ['utv'] })), '2027-01-10', k).km), [10, 28]);
  is('another name on the same line is not meant', trip(g, A, B, place(Object.assign({}, main, { on: ['road'] }))), { ok: true, km: 10 });
  is('a name that only begins the same is not meant', trip(g, A, B, place(Object.assign({}, main, { on: ['main road north fork'] }))), { ok: true, km: 10 });
  is('the name without its word for the kind, on the line', trip(g, A, B, place(Object.assign({}, main, { on: ['main'] }))).km, 28);
  // The line of a closure catches what its names miss
  const line = (name, more) => net([['Main Road (FR 0012)', 0, A, P(-3, 0)], [name, 0, P(-3, 0), P(3, 0)], ['Main Road (FR 0012)', 0, P(3, 0), B], ['Long Way', 0, A, P(-6, 8), P(6, 8), B], ...(more || [])],
    ['', 'Main Road (FR 0012)', 'Long Way', 'Main Highway', 'South Main Drive', 'Main Trail', 'Old Main Road', 'Other Road', 'Main Rd'], [['unclassified', {}], ['path', {}], ['primary', {}]]);
  const lined = Object.assign({}, main, { on: ['Main Road'] }), far = g => trip(g, A, B, place(lined)).km;
  is('a piece of it without a name', far(line('')), 28);
  is('the same road by another form of its name', ['Main Highway', 'South Main Drive', 'Main Rd'].map(n => far(line(n))), [28, 28, 28]);
  is('a road of another name on the line stays free', ['Main Trail', 'Old Main Road', 'Other Road'].map(n => far(line(n))), [10, 10, 10]);
  is('North Main Road is not South Main Drive', trip(line('South Main Drive'), A, B, place(Object.assign({}, main, { on: ['North Main Road'] }))).km, 10);
  is('a very short closure on a long piece without a name', trip(line(''), A, B, place(lined, { way: [[P(-0.04, 0), P(0.04, 0)]] })).km, 28);
  is('every name in a label', W.calls('Chalk Creek Rd. (closed winters) (FR 0100)').filter(x => /^(chalk creek road|fr 100|100)$/.test(x)), ['chalk creek road', 'fr 100', '100']);
  is('a notice names only the road that was met', (() => { try { return require('child_process').execFileSync(process.execPath, [path.join(__dirname, 'test_notice.cjs')], { stdio: ['ignore', 'pipe', 'pipe'] }).toString().trim(); } catch (e) { return String(e.stderr).slice(0, 400); } })(), 'notice: right');
  is('line 1: the line alone decides', ['', 'Other Road'].map(n => trip(line(n), A, B, place({ name: 'Main Road', who: 'motor', way: 1, line: 1, days: ['', ''] })).km), [28, 28]);
  is('line 1: a road across it stays free', trip(net([['Spur', 0, P(0, -3), P(0, 3)]], ['', 'Spur'], [['unclassified', {}]]), P(0, -3), P(0, 3), place({ name: 'Main Road', who: 'motor', way: 1, line: 1 })).ok, true);
  const by = (y, tag) => net([['Main Road (FR 0012)', 0, A, P(-2, 0), P(2, 0), B], ['', tag, A, P(-3, y), P(3, y), B]], ['', 'Main Road (FR 0012)'], [['unclassified', {}], ['path', {}]]);
  is('a path 10 m beside the closed road is not that road', trip(by(0.009, 1), A, B, place(Object.assign({}, lined, { who: 'all' })), '2027-01-10', 'foot').ok, true);
  is('a side track that leaves it at a flat angle', (g => W.closed(g, place(lined))[0].edges.concat(W.closed(g, place(lined))[0].cuts.map(x => x[0])).every(e => g.names[g.name[e]]))(net([['Main Road (FR 0012)', 0, A, P(0, 0)], ['Main Road (FR 0012)', 0, P(0, 0), B], ['', 0, P(0, 0), P(1, 0.3), P(4, 5)]], names, [['unclassified', {}]])), true);
  const two = place([lined, { name: 'Other Road', who: 'motor', way: 1, on: ['Other Road'], days: ['', ''] }], { way: [[P(-1.5, 0), P(2, 0)], [P(-6, -1), P(-6, -5)]] });
  is('two roads in one place: a piece belongs to the one it goes on from', (g => W.closed(g, two).map(c => c.edges.length))(net([['Main Road (FR 0012)', 0, P(-1.5, 0), P(0, 0)], ['', 0, P(0, 0), P(2, 0)], ['Other Road', 0, P(-6, -1), P(-6, -5)]], names, [['unclassified', {}]])), [2, 1]);
  is('33 m without a name at the end of it, on the very line', [['12'], ['12', 'no name']].map(on => (g => W.closed(g, place([Object.assign({}, lined, { on })], { way: [[P(-1.5, 0), P(0.039, 0)]] }))[0].edges.length)(net([['Main Road (FR 0012)', 0, P(-1.5, 0), P(0, 0)], ['', 0, P(0, 0), P(0.039, 0)], ['Side Road', 0, P(0.039, 0), P(0.039, 3)]], [...names, 'Side Road'], [['unclassified', {}]]))), [2, 2]);
  is('unsure: a way round that is not six times as long comes first', trip(g, P(-6, 5), P(6, 5), place(Object.assign({}, main, { unsure: 'Why.' }))), { ok: true, km: 17 });
  is('unsure and the only way: used, and said', trip(g, A, P(0, -5), place(Object.assign({}, main, { unsure: 'Why.' }))), { ok: true, km: 11, maybe: ['x/0'] });
  is('a box instead of a line', trip(g, A, B, place({ name: 'Main Road', who: 'motor', in: [[-110.015, 39.99, -109.98, 40.01]], on: ['main road'] })), { ok: true, km: 28, around: ['x/0'] });
  {                                      // a road without a name, closed along a line, in a box, and on some days of the week
    const h = net([['', 0, A, P(0, 0), B], ['Long Way', 0, A, P(-6, 8), P(6, 8), B]], names, [['unclassified', { access: 'yes' }]]), bare = Object.assign({}, main, { on: ['no name'] });
    is('no name, along a line', trip(h, A, B, place(bare)), { ok: true, km: 28, around: ['x/0'] });
    is('no name, in a box', trip(h, A, B, place({ name: 'Here', who: 'all', in: [[-110.1, 39.99, -109.9, 40.01]], on: ['no name'] })), { ok: true, km: 28, around: ['x/0'] });
    is('no name, an open road that only crosses the line', trip(net([['', 0, P(0, -5), P(0, 0), P(0, 5)], ['Other Road', 0, A, P(0, 0), B]], names, [['unclassified', {}]]), P(0, -5), P(0, 5), place(bare)).ok, true);
    is('no name never means a road with one', trip(g, A, B, place(bare)), { ok: true, km: 10 });
    is('no name with neither is a broken entry', W.readRules({ v: 1, hikes: place({ name: 'Here', who: 'all', on: ['no name'] }) }).whole, false);
  }
  const square = (w, s, e, n) => [P(w, s), P(e, s), P(e, n), P(w, n), P(w, s)], ground = (outline, more) => place(Object.assign({ name: 'A park', who: ['atv', 'utv'], shape: 1 }, more), { shape: outline });
  is('an outline closed to some machines: every road in it, for them only', ['utv', 'motorcycle', 'car', 'foot'].map(k => trip(g, A, B, ground([[square(-1.5, -1, 2, 1)]]), '2027-01-10', k).km), [28, 10, 10, 10]);
  const main1 = name => net([[name, 0, A, P(-3, 0), P(3, 0), B], ['Long Way', 0, A, P(-6, 8), P(6, 8), B]], ['', name, 'Long Way'], [['primary', {}]]);
  is('an outline with every closes a state highway', trip(main1('State Highway 7 (AZ 7)'), A, B, ground([[square(-1.5, -1, 2, 1)]], { every: 1 }), '2027-01-10', 'utv').km, 28);
  is('but not one that the row leaves out', trip(main1('State Highway 7 (AZ 7)'), A, B, ground([[square(-1.5, -1, 2, 1)]], { every: 1, not: ['AZ 7'] }), '2027-01-10', 'utv').km, 10);
  is('"spare" changes nothing in the planner', [{}, { spare: 1 }].map(more => [main1('State Highway 7 (AZ 7)'), g].map(x => trip(x, A, B, ground([[square(-1.5, -1, 2, 1)]], more), '2027-01-10', 'utv').km)), [[10, 28], [10, 28]]);
  is('a hole in the outline is not part of it', [P(4, -3), P(0, -3)].map((to, i) => trip(g, [P(4, -1), P(0, -1)][i], to, ground([[square(-2, -6, 6, -0.1), square(3, -5, 5, -0.2)]]), '2027-01-10', 'utv').ok), [true, false]);
  is('in an outline, only the roads without a name', trip(g, A, B, ground([[square(-1.5, -1, 2, 1)]], { on: ['no name'] }), '2027-01-10', 'utv'), { ok: true, km: 10 });
  {                                      // the open road at the edge of the ground may have no name here
    const h = net([['', 0, A, P(0, 0), B]], names, [['unclassified', {}]]), here = more => place({ name: 'A park', who: 'all', shape: 1, on: ['no name'] }, Object.assign({ shape: [[square(-1.5, -1, 2, 1)]] }, more));
    is('a road without a name in an outline', trip(h, A, B, here({})).ok, false);
    is('the same road, when the place says that it is open ("clear")', trip(h, A, B, here({ clear: [[A, P(0, 0), B]] })), { ok: true, km: 10 });
  }
  const high = Object.assign({}, g, { rows: g.rows.map(r => ['tertiary'].concat(r.slice(1))), closed: null });
  is('a highway in the outline: only with every', [undefined, 1].map(every => trip(high, A, B, ground([[square(-1.5, -1, 2, 1)]], every ? { every } : {}), '2027-01-10', 'utv').around || []), [[], ['x/0']]);
  is('one that says neither is found, for the writer to decide', [{}, { every: 1 }, { spare: 1 }, { not: ['AZ 7'] }, { on: ['long way'] }].map(more => Object.keys(highways(main1('State Highway 7 (AZ 7)'), ground([[square(-1.5, -1, 2, 1)]], more)[0], 0))), [['State Highway 7 (AZ 7)'], [], [], [], []]);
  is('two outlines', trip(g, A, P(-6, -5), ground([[square(1, -1, 2, 1)], [square(-7, -4, -5, -2)]]), '2027-01-10', 'atv').ok, false);
  is('main roads in it: only where it says so', [undefined, 1].map(big => { const m = net([['Main Road', 0, A, P(0, 0), B]], ['', 'Main Road'], [['secondary', {}]]); return trip(m, A, B, ground([[square(-1.5, -1, 2, 1)]], big && { every: big }), '2027-01-10', 'car').ok && trip(m, A, B, ground([[square(-1.5, -1, 2, 1)]], Object.assign({ who: ['car'] }, big && { every: big })), '2027-01-10', 'car').ok; }), [true, false]);
  is('a box in the outline that is not meant', trip(g, A, B, ground([[square(-1.5, -1, 2, 1)]], { out: [[-110.016, 39.98, -109.97, 40.02]] }), '2027-01-10', 'utv').km, 10);
  const bare = (kind, free) => trip(net([['Track', 0, A, P(0, 0), B]], ['', 'Track'], [[kind, { access: 'yes' }]]), A, B, place({ name: 'Court order', who: 'motor', shape: 1, bare: 1 }, { shape: [[square(-1.5, -1, 2, 1)]], clear: free ? [[P(-6, 0), P(6, 0)]] : [] }), '2027-01-10', 'car').ok;
  is('bare: a track nobody has a record of, not a street, not along a road the order leaves open', [bare('track'), bare('unclassified'), bare('track', 1)], [false, true, true]);
  is('the road outside the outline stays open', trip(g, B, P(2.4, 0), ground([[square(-1.5, -1, 2, 1)]]), '2027-01-10', 'utv'), { ok: true, km: 3 });
  is('a straight leg out of it', W.solve(g, 'car', 110, [P(0.5, 0), B], [false, true], '2027-01-10', shut), [{ straight: true, inside: [['x/0'], []], over: { 'x/0': 'shut' } }]);
  is('a box around the trip\'s square only', trip(g, A, B, place(main, { box: [-90, 30, -89, 31] })), { ok: true, km: 10 });
  is('another "shut" than this reads', trip(g, A, B, place({ name: 'x', who: 'nobody', on: ['12'] })), { ok: true, km: 10 });
  is('a trip followed: on the closure', W.rejudge(g, 'car', [A, B], '2027-01-10', shut), { 'x/0': 'shut' });
  is('a trip followed: beside it', W.rejudge(g, 'car', [A, P(-6, 8), P(6, 8), B], '2027-01-10', shut), {});
  is('a trip followed: only across it', W.rejudge(g, 'car', [P(0, 3), P(0, -5)], '2027-01-10', shut), {});
  is('a trip followed: the open part', W.rejudge(g, 'car', [A, P(-2, 0)], '2027-01-10', shut), {});
  is('a long straight road across it, no point of its own inside', trip(net([['Main Road (FR 0012)', 0, P(-6, 1), P(6, 1)]], names, [['unclassified', {}]]), P(-6, 1), P(6, 1), place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.005, 39.99, -109.995, 40.02]] })).why, 'closure');
  is('a short closure at a bend', trip(g, A, P(3, 0), place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.0003, 39.99, -109.9996, 40.01]] })).around, ['x/0']);
  var no = ['track', { access: 'no' }];
  is('no other way, and OpenStreetMap marks the road "no" too, also past the closure', trip(net([['Main Road (FR 0012)', 0, A, P(-2, 0)], ['Main Road (FR 0012)', 1, P(-2, 0), P(1, 0)], ['Main Road (FR 0012)', 1, P(1, 0), P(2, 0)], ['Main Road (FR 0012)', 0, P(2, 0), B]], names, [['unclassified', {}], no]), A, B, place({ name: 'M', who: 'all', on: ['12'], in: [[-110.0235, 39.99, -109.9884, 40.01]] })).why, 'closure');
  // A winter gate mapped as "no" all year: our rule's days decide on the covered road itself, and nowhere else
  const gated = (more, t) => net([['Main Road (FR 0012)', 0, A, P(0, 0)], ...more], names, [['primary', {}]], [[P(0, 0), t || { access: 'no' }]]), on = [['Main Road (FR 0012)', 0, P(0, 0), B]];
  const winter = place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.03, 39.99, -109.97, 40.01]], days: ['11-01', '03-31'] });
  const over = (g, list, day) => W.solve(g, 'car', +day.slice(5, 7) * 100 + +day.slice(8), [A, B], [false, false], day, list)[0].ok;
  is('a gate on the covered road, July', over(gated(on), winter, '2027-07-01'), true);
  is('a gate on the covered road, January', over(gated(on), winter, '2027-01-10'), false);
  is('a gate, and no rule', over(gated(on), [], '2027-07-01'), false);
  is('a gate, and the list did not come', over(gated(on), null, '2027-07-01'), false);
  is('a gate that is locked', over(gated(on, { access: 'no', locked: 'yes' }), winter, '2027-07-01'), false);
  is('a gate where another road begins', over(gated([['Other Road', 0, P(0, 0), B]]), winter, '2027-07-01'), false);
  is('a gate where another road with the same number begins', over(net([['Main Road (FR 12)', 0, A, P(0, 0)], ['Other Road (FR 12)', 0, P(0, 0), B]], ['Main Road (FR 12)', 'Other Road (FR 12)'], [['primary', {}]], [[P(0, 0), { access: 'no' }]]), [{ ...winter[0], shut: [{ ...winter[0].shut[0], on: ['main road'] }] }], '2027-07-01'), false);
  is('a gate where another road meets the covered one', over(gated([...on, ['Side Road', 0, P(0, 0), P(4, -4)]]), winter, '2027-07-01'), false);

  // Closed seasons in OpenStreetMap's own words, on some days: 1 open, -1 shut, ? unsure
  const say = (c, ...days) => days.map(d => { const a = W.access({ motor_vehicle: 'yes', 'motor_vehicle:conditional': c }, 'car', d); return a.say + (a.odd ? '?' : ''); }).join(' ');
  is('two spans, one within a month', say('no @ (Dec 31-Jan 2, Jan 5-10)', 101, 103, 107, 1231, 701), '-1 1 -1 -1 1');
  is('a span without its month', say('no @ (Dec 31-Jan 2, 5-10)', 101, 103, 107, 701), '-1 1 -1 1');
  is('a span that cannot be read', say('no @ (Nov-Mar, snow)', 101, 701), '-1? 1?');
  is('words in brackets inside', say('no @ (Nov-Mar, snow (wet))', 101, 701), '-1? 1?');
  is('a day that does not exist: not read, so it refuses', [say('no @ (Feb 31-Mar 1)', 715, 1231), say('no @ April 01-Jun 39; Sep 01-Nov 15', 501, 801)], ['-1? -1?', '-1? -1?']);
  is('a restriction by another word, its days written another way', ['private @ (Nov 1-Feb 15; Mar 1-May 15)', 'private @ (1 Nov-15 May)', 'private @ (Nov 1st-May 15th)', 'private @ (November to May)', 'agricultural @ (1 Nov-15 May)', 'no@(Dec 1 - Mai 1)'].map(c => say(c, 115, 715)), ['-1 1', '-1 1', '-1 1', '-1 1', '-1 1', '-1 1']);
  is('days that cannot be read refuse', ['private @ (Dec 1 - spring)', 'no @ (10/15-04/01)', 'no @ (Nov 1-Easter)', 'no @ Dec 1-30/2'].map(c => say(c, 715)), ['-1?', '-1?', '-1?', '-1?']);
  is('and stay refused behind a dated yes', say('no @ (Dec 1 - spring); yes @ (May-Oct)', 715), '-1?');
  is('no days at all: said, not refused', ['no @ snow', 'no @ (>50" wide)', 'no @ (Mo-Fr 07:00-17:00)', 'private @ "school hours"'].map(c => say(c, 115)), ['1?', '1?', '1?', '1?']);
  is('"winter" and weeks', [say('no @ winter', 115, 715), say('no @ week 2-17', 1220, 115, 420, 715)], ['-1? 1?', '1? -1? -1? 1?']);
  is('long week ranges include July', ['01-52', '02-53'].map(w => say('no @ (week ' + w + ')', 715)), ['-1?', '-1?']);
  is('a winter week range still crosses New Year', say('no @ (week 48-03)', 1220, 115, 715), '-1? -1? 1?');
  is('the last day of week 17 is May 2 in some years (2027), week 1 can begin on December 29', [say('no @ week 2-17', 502, 503, 104, 1231), say('no @ (week 45-52)', 102, 1230, 715)], ['-1? 1? 1? 1?', '-1? -1? 1?']);
  is('a year-round exception is not a night restriction', ['except residents', 'unless permitted'].map(t => say('no @ (Jan-Dec ' + t + ')', 115, 715)), ['-1? -1?', '-1? -1?']);
  is('with years: over, still on, not begun, no end', ['no @ (2018 Sep 04-2018 Oct 15)', 'no @ (May 2018-Oct 2018)', 'no @ (2026-02-26 to 2026-06-03)', 'no @ ([2021] Jun 07-[2021] Sep 30)', 'no @ (2018 Sep 04-2099 Oct 15)', 'no @ (May 2098-Oct 2099)', 'no @ (2018 Sep 04+)', 'no @ (2018 Nov 12-Apr 01)'].map(c => say(c, 910)), ['1?', '1?', '1?', '1?', '-1?', '-1?', '-1?', '-1?']);
  is('two of them, one not over; and a width is no year', ['no @ (2098 Jan 1-2098 Jan 2, 2019 Jan 1-2019 Jan 2)', 'no @ (Nov 5, 2019-Nov 7, 2019)', 'no @ (width < 1200 mm)'].map(c => say(c, 910)), ['-1?', '1?', '1?']);
  is('a yes with years, or with days that do not exist, opens nothing', ['yes @ (Nov 2025-May 2026)', 'yes @ (2018 Jun 01-2099 Oct 1)', 'yes @ (Jun 1-Jun 39)', 'yes @ winter'].map(c => ['-1', '1'].indexOf(String(W.access({ motor_vehicle: 'no', 'motor_vehicle:conditional': c }, 'car', 615).say))), [0, 0, 0, 0]);
  // A closure nobody can read is a doubt, as in the popup and the ride view (js/vehicles.js): the way is used last, and said. Never "listed", never cheap.
  is('BLM\u2019s words with a year, or a day that does not exist', ['BLM: Closed March 2026 - November 2026', 'BLM: Closed March 35 - June 15'].map(n => { const j = W.judge(['track', {}], ['B', '', 'All vehicles', n], 1, 'atv', 1201); return [!!(j.say & W.F.unread), !!(j.say & W.F.listed), j.cost >= 6]; }), [[true, false, true], [true, false, true]]);
  is('hours for the whole list', say('no @ (Mar-May,Sep-Nov 18:00-08:00)', 401, 701), '-1? 1?');
  is('hours, weekdays and exceptions beside dates: the dates count all day', ['no @ (Nov 1-Mar 31 18:00-08:00)', 'no @ (Nov 1 - May 1 except Mo-Fr)', 'private @ (Nov 1-Mar 31 except residents)', 'no @ (Nov 1-Mar 31 8am-5pm)', 'no @ (Nov 1-Mar 31 Mo-Fr 07:00-17:00)', 'no @ (Nov-Mar AND weight>5)', 'no @ (Nov 1-Mar 31 sunset-sunrise)'].map(c => say(c, 115, 715)), Array(7).fill('-1? 1?'));
  is('holidays by their weekday: the week they fall in', say('no @ (Jan 1; May Mo[-1]; Jul 4; Nov Th[4])', 101, 115, 510, 526, 704, 705, 1126, 1115), '-1? 1? 1? -1? -1? 1? -1? 1?');
  is('a span from one holiday to another', say('no @ (Sep Mo[1]-May Mo[-1])', 901, 115, 531, 601, 831), '-1? -1? -1? 1? 1?');
  is('hours that fill the year are no season', say('no @ (Nov 01-Apr 30 21:00-5:00; May 01-Oct 31 22:00-5:00)', 115, 715), '1? 1?');
  is('Sundays of half a year; and opening hours, which shut nothing', [say('agricultural @ (Apr-Sep: Su,PH)', 115, 715), say('opening_hours @ (Jun-Aug 08:00-20:00)', 715)], ['1? -1?', '1?']);
  is('a condition before the dates', say('no @ (snow and Nov 1-Mar 31)', 115), '-1?');
  is('a side-by-side ban with an exception is not one for the whole year', [115, 715].map(d => W.judge(['track', { 'utv:conditional': 'private @ (Nov 1-Mar 31 except residents)' }], null, 0, 'utv', d) === null), [true, false]);
  is('and one that cannot be read is', [115, 715].map(d => W.judge(['track', { 'utv:conditional': 'no @ (18:00-08:00)' }], null, 0, 'utv', d) === null), [true, true]);
  is('the day first', say('no @ 22 Oct - 15 Jun', 1021, 1022, 615, 616), '1 -1 -1 1');
  is('only a "no" is taken', say('permissive @ 22 Oct - 15 Jun', 1101), '1?');
  is('"permit", and a dated "no"', W.access({ access: 'permit', 'access:conditional': 'no @ (Nov-May)', vehicle: 'permit' }, 'car', 110).say, -1);

  // A broken list is never "nothing closed"
  const fine = place({ name: 'M', who: 'motor', on: ['12'], days: ['', ''], in: [[-110.03, 39.99, -109.97, 40.01]] })[0], rule = { rules: [['Closed', 'Closed.']] }, whole = (...h) => { const r = W.readRules({ v: 1, count: h.length, hikes: h }); return [r.whole, r.list.length]; };
  is('a good list', whole(fine, { ...fine, shut: 'Nothing, because.' }, { box: fine.box, rules: [['Fee', 'x']] }), [true, 1]);
  is('an empty "shut"', whole(fine, { ...fine, shut: [] }), [false, 1]);
  is('an entry with only a name', whole(fine, { ...fine, shut: [{ name: 'M' }] }), [false, 1]);
  is('a line without points', whole(fine, { ...fine, way: [[]], shut: [{ ...fine.shut[0], way: 1 }] })[0], false);
  is('one entry of two is broken', whole({ ...fine, shut: [fine.shut[0], { name: 'M' }] }), [false, 1]);
  is('a list from before the closures were in it', whole(fine, { ...fine, ...rule, shut: undefined }), [false, 1]);
  is('a list that lost an entry', W.readRules({ v: 1, count: 2, hikes: [fine] }).whole, false);
  is('two places without an id: not whole, and never one key', (r => [r.whole, new Set(r.list.map(h => h.id)).size])(W.readRules({ v: 1, count: 2, hikes: [{ ...fine, id: undefined }, { ...fine, id: '' }] })), [false, 2]);
  is('closed on one of two dates: that date', (() => { W.solve(g, 'car', 110, [A, B], [false, false], ['2026-12-31', '2027-01-01'], place({ ...main, days: ['2027-01-01', ''] })); const c = W.about(g, ['2026-12-31', '2027-01-01'])['x/0']; return [c.how, c.on]; })(), ['shut', ['2027-01-01']]);
  is('no list', W.readRules(null), { whole: false, list: [] });
  is('the list of the site itself', W.readRules(JSON.parse(fs.readFileSync(path.join(ROOT, 'layers', 'permits.json')))).whole, true);
  is('a very short closure', trip(g, A, P(3, 0), place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.0101, 39.99, -110.00995, 40.01]] })).around, ['x/0']);
  is('a trip followed: 80 m of it', W.rejudge(g, 'car', [P(0.5, 0), P(0.6, 0)], '2027-01-10', shut), { 'x/0': 'shut' });
  is('a trip followed: the road beside it', W.rejudge(g, 'car', [P(-1, 0.02), P(1.5, 0.02)], '2027-01-10', shut), {});
  is('a straight leg along it', W.solve(g, 'car', 110, [P(-2, 0), P(2.5, 0)], [false, true], '2027-01-10', shut)[0].over, { 'x/0': 'shut' });
  const pair = net([['Main Road (FR 0012)', 0, P(-3, 0), P(3, 0)], ['Long Way', 0, P(-3, 0.00396), P(3, 0.00396)]], names, [['unclassified', {}]]), at = y => [P(-1, y), P(1, y)];
  is('a line between the closed road and an open one 4.4 m away', W.rejudge(pair, 'car', at(0.00297), '2027-01-10', shut), { 'x/0': 'beside' });
  is('a straight leg there', W.solve(pair, 'car', 110, at(0.00297), [false, true], '2027-01-10', shut)[0].over, { 'x/0': 'beside' });
  is('a line half a metre beside the open road, on neither', W.rejudge(pair, 'car', at(0.0035), '2027-01-10', shut), { 'x/0': 'beside' });
  is('on the open road itself, from one end of it', W.rejudge(pair, 'car', [P(-3, 0.00396), P(1, 0.0035)], '2027-01-10', shut), {});
  is('on the open road itself: nothing to say', W.rejudge(pair, 'car', at(0.00396), '2027-01-10', shut), {});
  is('on the closed road itself', W.rejudge(pair, 'car', at(0), '2027-01-10', shut), { 'x/0': 'shut' });
  const season = () => net([['Long Way', 0, P(-3, 3), P(0, 0)], ['Main Road (FR 0012)', 1, P(0, 0), P(0.0235, 0), P(1, 0)], ['Side Road', 0, P(0.5, -2), P(0.5, 2)]], names, [['unclassified', {}], ['track', { 'motor_vehicle:conditional': 'no @ (Nov 1-Mar 31)' }]]);
  is('a trip followed: 20 m of a long road that is closed by now', W.seasons(season(), 'car', [P(-1, 1), P(0, 0), P(0.0235, 0)], [701], [110]).shut.map(x => x[0]), ['Main Road (FR 0012)']);
  is('a trip followed: such a road is only crossed', W.seasons(season(), 'car', [P(0.5, -1), P(0.5, 1)], [701], [110]).shut, []);
  is('a straight leg across it', W.solve(g, 'car', 110, [P(0.5, 2), P(0.5, -2)], [false, true], '2027-01-10', shut)[0].over, undefined);
  // A closed part that is less than half of its piece of road is closed all the same: [road before it, closed, open between, closed, road after it] in metres
  const parts = (...m) => {
    const at = m.reduce((o, x) => o.concat(o[o.length - 1] + x), [0]).map(x => -110 + x / 85275.8), all = at[at.length - 1];
    const g = net([['Main Road (FR 0012)', 0, [at[0] - 0.02, 40], [at[0], 40]], ['Main Road (FR 0012)', 0, [at[0], 40], [all, 40]], ['Main Road (FR 0012)', 0, [all, 40], [all + 0.02, 40]]], names, [['unclassified', {}]]);
    return trip(g, [at[0] - 0.01, 40], [all + 0.01, 40], place({ name: 'M', who: 'motor', on: ['12'], in: at.slice(1).filter((x, i) => i % 2 === 0 && at[i + 2] !== undefined).map((x, i) => [x, 39.9, at[2 * i + 2], 40.1]) })).ok;
  };
  is('14 m closed in a piece of 40 m', parts(13, 14, 13), false);
  is('3 m closed in a piece of 31 m', parts(14, 3, 14), false);
  is('7 m closed in a piece of 35 m', parts(14, 7, 14), false);
  is('twice 25 m closed in a piece of 130 m', parts(0, 25, 80, 25, 0), false);
  is('the same in a longer piece', parts(0, 25, 80, 25, 500), false);
  is('a side road of the same name that only begins there stays open', trip(net([['Main Road (FR 0012)', 0, A, P(0, 0)], ['Main Road (FR 0012)', 0, P(0, 0), P(2, 0)], ['Spur', 0, A, P(-6, 0.6), P(0, 0.6)], ['Main Road (FR 0012)', 0, P(0, 0), P(0, 0.6)]], names, [['unclassified', {}]]), P(-6, 0.3), P(0, 0.4), place(Object.assign({}, main, { way: 1 }))).ok, true);
  // A straight line through a place that is closed to everyone, and across a road that is closed to motors only
  const cross = who => W.solve(g, 'car', 110, [P(0.5, 2), P(0.5, -2)], [false, true], '2027-01-10', place({ ...main, who }))[0].cross;
  is('a straight leg across closed roads is said', [cross('all'), cross('motor'), cross(['utv'])], [{ 'x/0': 'shut' }, { 'x/0': 'shut' }, undefined]);
  is('and through a junction of it', W.solve(g, 'car', 110, [P(0, 2), P(0, -2)], [false, true], '2027-01-10', place({ ...main, who: 'all' }))[0].cross, { 'x/0': 'shut' });
  is('a straight leg that begins on the open part and leaves it', W.solve(g, 'car', 110, [P(3, 0), P(3, 2)], [false, true], '2027-01-10', shut), [{ straight: true }]);
  const crossing = net([['Main Road (FR 0012)', 0, A, B], ['Main Road (FR 0012)', 0, P(3, -1), P(3, 1)], ['Spur', 0, P(-5, .004), P(5, .004)]], names, [['unclassified', {}]]);
  const handLine = [P(-5, .006), P(5, .006)], closed = place({ name: 'Closed', who: 'all', not: ['Spur'], days: ['', ''], in: [[-110.1, 39.9, -109.9, 40.1]] });
  const leg = W.solve(crossing, 'foot', 110, handLine, [false, true], '2027-01-10', closed)[0];
  is('a crossing wins over a nearby piece of the same closure', [leg.cross, leg.over], [{ 'x/0': 'shut' }, undefined]);
  is('the same crossing while following', W.followed(crossing, 'foot', handLine, [handLine], '2027-01-10', closed), { 'x/0': 'shut' });
  is('a trip followed: over a closed stretch of 17 m', W.rejudge(g, 'car', [P(-3, 0), P(3, 0)], '2027-01-10', place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.0101, 39.99, -110.0099, 40.01]] })), { 'x/0': 'shut' });
  is('a trip followed: over a closed stretch of 4 m', W.rejudge(g, 'car', [[-110.05996, 40], [-109.94, 40]], '2027-01-10', place({ name: 'M', who: 'motor', on: ['12'], in: [[-110.01, 39.99, -110.00995, 40.01]] })), { 'x/0': 'shut' });
  // A followed trip on another day: seasons in the roads' own records
  const summer = net([['Main Road (FR 0012)', 0, A, P(0, 0)], ['Main Road (FR 0012)', 1, P(0, 0), B], ['Side Road', 1, P(-6, 0.004), P(0, 0.004)]], names, [['unclassified', {}], ['unclassified', { 'access:conditional': 'no @ (Jul-Aug)' }]]);
  is('followed into its closed season', W.seasons(summer, 'car', [A, P(0, 0), B], [630], [701]).shut, [['Main Road (FR 0012)', 'no @ (Jul-Aug)']]);
  is('a trip of 20 m on it', W.seasons(summer, 'car', [P(1, 0), P(1.02, 0)], [630], [701]).shut.length, 1);
  is('followed on the part without a season, a closed road 4 m beside it', W.seasons(summer, 'car', [A, P(-1, 0)], [630], [701]).shut, []);
  is('a trip followed on an open road 4 m beside a closed one', W.rejudge(net([['Main Road (FR 0012)', 0, A, B], ['Other Road', 0, P(-6, 0.004), P(6, 0.004)]], names, [['unclassified', {}]]), 'car', [P(-1, 0.004), P(1, 0.004)], '2027-01-10', shut), {});
  const halves = net([['Main Road (FR 0012)', 0, A, B], ['Long Way', 1, B, A]], names, [['unclassified', { oneway: 'yes', 'access:conditional': 'no @ (Jul-Aug)' }], ['unclassified', { oneway: 'yes' }]]);
  is('a road in two halves on one line: only the half that is driven', [[B, A], [A, B]].map(l => W.seasons(halves, 'car', l, [630], [701]).shut.length), [0, 1]);
  is('a gate on the road beside it', W.seasons(net([['Main Road (FR 0012)', 0, A, B], ['Other Road', 0, P(-6, 0.002), P(0, 0.002)], ['Other Road', 0, P(0, 0.002), P(6, 0.002)]], names, [['unclassified', {}]], [[P(0, 0.002), { 'access:conditional': 'no @ (Jul-Aug)' }]]), 'car', [A, P(0, 0), B], [630], [701]).shut, []);
  is('followed the other way about: its season has begun', W.seasons(summer, 'car', [A, P(0, 0), B], [701], [901]).shut, []);
  is('followed, and the day it was planned for is not known', W.seasons(summer, 'car', [A, P(0, 0), B], undefined, [701]).shut.length, 1);
  is('a gate with a season', W.seasons(gated(on, { motor_vehicle: 'yes', 'motor_vehicle:conditional': 'no @ (Jul-Aug)' }), 'car', [A, P(0, 0), B], [630], [701]).shut, [['a gate', 'no @ (Jul-Aug)']]);
  // A dated "no" on a broader word than the one that says yes
  const day = (t, kind, ...days) => days.map(d => W.access(t, kind, d).say).join(' ');
  is('"foot=designated", and a season for everyone', day({ foot: 'designated', 'access:conditional': 'no @ (Nov 1-May 15)' }, 'foot', 110, 701), '-1 1');
  is('"motor_vehicle=yes", and a season for everyone', day({ motor_vehicle: 'yes', 'access:conditional': 'no @ (Nov-May)' }, 'car', 110, 701), '-1 1');
  is('a narrower season cannot cancel a closure for everyone', day({ foot: 'yes', 'foot:conditional': 'no @ (Dec)', 'access:conditional': 'no @ (Nov-May)' }, 'foot', 110, 1210, 701), '-1 -1 1');
  is('a summer permit does not hide the winter closure', day({ foot: 'yes', 'foot:conditional': 'permit @ (Jun 1-Sep 30)', 'access:conditional': 'no @ (Nov 1-May 15)' }, 'foot', 115, 715), '-1 1');
  is('a motor permission does not stop the search for a wider closure', day({ atv: 'yes', 'motor_vehicle:conditional': 'yes @ (May 1-Nov 30)', 'access:conditional': 'no @ (Jun 1-Aug 31)' }, 'atv', 715, 915), '-1 1');
  for (const kind of ['foot', 'bicycle']) {
    const closed = ['X', 'Closed trail', 'all'];
    for (const cls of ['path', 'track']) {
      const judge = (flag, same) => W.judge([cls, {}], closed, flag, kind, 115, same);
      is(kind + ' on a closed ' + cls, judge(0, true), null);
      is(kind + ' near a closed ' + cls, [judge(16, true), judge(0, false)].map(r => !!r && !!(r.say & 8)), [true, true]);
    }
  }
  is('a closure to February 28 holds on February 29', [day({ motor_vehicle: 'yes', 'motor_vehicle:conditional': 'no @ (Nov 1-Feb 28)' }, 'car', 229, 301), day({ motor_vehicle: 'yes', 'motor_vehicle:conditional': 'no @ (1 Nov-28 Feb)' }, 'car', 229, 301)], ['-1 1', '-1 1']);
  for (const [kind, code] of [['atv', 'N'], ['bicycle', 'C']]) {
    is(code + ' closed through February', [228, 229, 301].map(d => W.judge(['path', { atv: 'yes' }], [code, 'Trail', '11/01-02/28'], 0, kind, d) === null), [true, true, false]);
  }
  const state = require('../js/vehicles.js').settle({ symbol: '1', atv: '01/01-12/31', state_off: '11/01-02/28' });
  is('state closure and Forest Service listing disagree on leap day', [state.atv, state.ask_atv], ['03/01-10/31', '11/01-02/29']);
  is('and one that opens to February 28 does not open it', day({ motor_vehicle: 'no', 'motor_vehicle:conditional': 'yes @ (Nov 1-Feb 28)' }, 'car', 228, 229), '1 -1');
  is('BLM\u2019s words to February 28', [229, 301].map(d => !!W.judge(['track', {}], ['B', '', 'All vehicles', 'BLM: Closed December 1 - February 28'], 0, 'car', d)), [false, true]);
  is('the season is for motors, and this is a walker', day({ foot: 'yes', 'motor_vehicle:conditional': 'no @ (Nov-May)' }, 'foot', 110), '1');
  is('a dated "yes" on a broader word opens nothing', day({ foot: 'no', 'access:conditional': 'yes @ (Nov-May)' }, 'foot', 110), '-1');
  const may = place(Object.assign({}, main, { unsure: 'Why.' })), near = net([['Main Road (FR 0012)', 0, A, P(0, 0), B], ['Long Way', 0, A, P(-6, 1), P(6, 1), B]], names, [['unclassified', { access: 'yes' }]]);
  is('goes around one that may be closed, and says so', trip(near, A, B, may), { ok: true, km: 12, skirts: ['x/0'] });
  is('the same after our day to look', trip(near, A, B, place(Object.assign({}, main, { look: '2027-01-05' })), '2027-02-10'), { ok: true, km: 12, skirts: ['x/0'] });
  is('the same after its last day', trip(near, A, B, place(Object.assign({}, main, { days: ['', '2027-02-01'] })), '2027-02-10'), { ok: true, km: 12, skirts: ['x/0'] });
  is('not for whom it is not meant', trip(near, A, B, may, '2027-01-10', 'foot'), { ok: true, km: 10 });
  is('nothing to go around: not said', trip(near, A, P(-2, 0), may), { ok: true, km: 3 });
  // over a short piece of it (the trip begins behind the junction), and around the rest: both are told. Two closures of one name: one note
  const both = net([['Main Road (FR 0012)', 0, A, P(-1, 0)], ['Main Road (FR 0012)', 0, P(-1, 0), B], ['Long Way', 0, P(-1, 0), P(-1, 1), P(6, 1), B]], names, [['unclassified', { access: 'yes' }]]);
  const part = place(Object.assign({}, main, { unsure: 'Why.' }), { box: [-110.1, 39.9, -109.9, 40.1], way: [[A, P(-1, 0), P(2, 0), B]] });
  is('over a piece and around the rest: both are told', trip(both, A, B, part), { ok: true, km: 12, skirts: ['x/0'], maybe: ['x/0'] });
  {
    const src = fs.readFileSync(path.join(ROOT, 'js/plan.js'), 'utf8'), from = src.indexOf('  var shutBy = null'), to = src.indexOf('  // ---- The whole trip as one line');
    const say = (legs, by) => new Function('legs', 'by', `const notes = 0, solved = '2027-01-10', cur = {}, B = {}, out = [], el = (t, x) => { out.push(x); return {}; }, note = x => out.push(x), miles = m => m + ' m', letter = i => 'ABC'[i], dayOf = () => solved, today = () => '2026-12-28', real = () => true;
      ${src.slice(from, to).replace("solved = ''", 'unused')} shutBy = by; shutNotes(shuts()); return out;`)(legs, by);
    const c = { name: 'Elk Range', who: 'all', how: 'unsure', days: ['', ''], unsure: 'Why.', by: 'An agency', link: 'https://www.nps.gov/', read: '2026-12-28' };
    const two = say([{ ok: true, maybe: {}, skirts: ['x/0', 'x/1'] }], { 'x/0': c, 'x/1': c });
    is('two parts of one name, gone around: one note', [two.length, /^Goes around Elk Range, may be closed: ask An agency\. .*Another way may lead over it\./.test(two[0])], [1, true]);
    const rest = say([{ ok: true, maybe: { 'x/0': 500 }, skirts: ['x/0'] }], { 'x/0': c });
    is('over a piece, around the rest: said in one note', [rest.length, /500 m of this route.*goes around the rest of it/.test(rest[0])], [1, true]);
  }
  is('usually open by then: no detour', trip(near, A, B, place(Object.assign({}, main, { usual: '2027-02-01' })), '2027-02-10'), { ok: true, km: 10, maybe: ['x/0'] });
  const c = W.cut(g, shut), sum = a => Math.round(a.len.slice(0, a.e).reduce((x, y) => x + y, 0) / 10);
  is('the cut keeps every metre', [c.e - g.e, sum(c)], [2, sum(g)]);
}
// The days
const on = (days, more) => date => W.stands(Object.assign({ days }, more), date);
is('every year, over New Year', ['2026-11-09', '2026-11-10', '2027-01-01', '2027-05-14', '2027-05-15'].map(on(['11-10', '05-14'])), ['', 'shut', 'shut', 'shut', '']);
is('every year, in summer', ['2027-05-14', '2027-05-15', '2027-09-30', '2027-10-01'].map(on(['05-15', '09-30'])), ['', 'shut', 'shut', '']);
is('through the Sunday of the first weekend in April', ['2027-04-04', '2027-04-05', '2029-04-08', '2029-04-09'].map(on(['01-01', '04-sun1'])), ['shut', '', 'shut', '']);
is('to the first Saturday of April', ['2027-04-03', '2027-04-04', '2028-04-01', '2028-04-02'].map(on(['01-01', '04-sat1'])), ['shut', '', 'shut', '']);
is('to the end of February, in a leap year too', ['2028-02-28', '2028-02-29', '2028-03-01', '2027-03-01'].map(on(['11-01', '02-28'])), ['shut', 'shut', '', '']);
is('to Labor Day', ['2027-09-06', '2027-09-07', '2028-09-04', '2028-09-05'].map(on(['01-01', '09-mon1'])), ['shut', '', 'shut', '']);
is('from the day after Labor Day', ['2027-09-06', '2027-09-07', '2028-09-04', '2028-09-05', '2029-01-10'].map(on(['09-tue1', '06-14'])), ['', 'shut', '', 'shut', 'shut']);
is('every year, and longer', ['2027-05-15', '2027-05-16', '2027-08-16', '2027-08-17', '2027-12-31'].map(on(['01-01', '05-15'], { late: 1 })), ['shut', 'after', 'after', '', '']);
is('longer, over New Year', ['2028-03-02', '2028-03-03'].map(on(['11-01', '11-30'], { late: 1 })), ['after', '']);
is('once, with an end', ['2026-10-31', '2026-11-01', '2027-02-28', '2027-03-01', '2027-04-30'].map(on(['2026-11-01', '2027-02-28'])), ['', 'shut', 'shut', 'after', '']);
is('no end is known: however old it is', ['2026-12-28', '2027-12-28', '2031-07-01'].map(on(['', ''])), ['shut', 'shut', 'shut']);
is('no days at all', ['2031-07-01'].map(on(undefined)), ['shut']);
is('usually open by then, until the autumn of that year', ['2027-05-30', '2027-05-31', '2027-09-30', '2027-10-01', '2028-01-20'].map(on(['', ''], { usual: '2027-05-31' })), ['shut', 'usual', 'usual', 'shut', 'shut']);
is('two days: closed on either is closed', W.stands({ days: ['2027-01-01', '2027-03-01'] }, ['2026-12-31', '2027-01-01']), 'shut');
is('may open on some days of the week, and single days', ['2027-01-14', '2027-01-15', '2027-01-17', '2027-01-18', '2027-01-19'].map(on(['', ''], { unsure: 'Why.', opens: { week: [5, 6, 0], also: ['2027-01-18'] } })), ['shut', 'unsure', 'unsure', 'unsure', 'shut']);
is('our day to look again: closed through it, then check first', ['2027-03-20', '2027-03-21', '2029-01-01'].map(on(['2026-12-10', ''], { look: '2027-03-20' })), ['shut', 'look', 'look']);
is('unsure, and a day to look', ['2027-03-20', '2027-03-21'].map(on(['', ''], { look: '2027-03-20', unsure: 'Why.' })), ['unsure', 'look']);
is('a winter closure with a day to look: shut again from October 1 of that year', ['2027-03-20', '2027-03-21', '2027-09-30', '2027-10-01', '2027-12-10', '2029-07-01'].map(on(['2026-12-10', ''], { look: '2027-03-20', winter: 1 })), ['shut', 'look', 'look', 'shut', 'shut', 'shut']);
is('the same, unsure', ['2027-03-21', '2027-12-10'].map(on(['', ''], { look: '2027-03-20', winter: 1, unsure: 'Why.' })), ['look', 'unsure']);
is('only on some days of the week, and single days', ['2027-05-28', '2027-05-29', '2027-05-31', '2027-06-01', '2027-09-05', '2027-09-11'].map(on(['2027-05-29', '2027-09-06'], { only: { week: [6, 0], also: ['2027-05-31'] } })), ['', 'shut', 'shut', '', 'shut', 'after']);
is('unsure', ['2027-01-10'].map(on(['', ''], { unsure: 'Why.' })), ['unsure']);
is('names', ['cherry gap road', '13s77', 'fr 13s77'].map(n => W.calls('Cherry Gap Road (FR 013S77)').includes(n)), [true, true, true]);
is('"Trl" is Trail, in the closure and on the road', [W.calls('Gilliam Creek Trl').includes('gilliam creek trail'), trip(net([['Pine Trl', 0, A, B]], ['Pine Trl'], [['path', {}]]), A, B, place({ name: 'P', who: 'all', on: ['pine trail'] }), '2027-01-10', 'foot').ok,
  trip(net([['Pine Trail', 0, A, B]], ['Pine Trail'], [['path', {}]]), A, B, place({ name: 'P', who: 'all', on: ['Pine Trl'] }), '2027-01-10', 'foot').ok], [true, false, false]);
is('numbers', [W.calls('FR 0178').includes('178'), W.calls('Kents Lake Road (Fr 137)').includes('137'), W.calls('CA 180').includes('180')], [true, true, false]);
console.log(`made-up network and days: ${good} right, ${bad} wrong`);

// ---- Every closure against the planner's roads
const read = f => JSON.parse(fs.readFileSync(f)), rules = read(arg('--rules') || path.join(ROOT, 'layers/permits.json')).hikes.filter(h => Array.isArray(h.shut));
const areas = read(path.join(ROOT, 'layers/areas.json')).filter(a => a.files.includes('routes')), away = new Set();
function file(a) {
  const tries = [path.join(ROOT, 'layers', a.id, 'routes.json')];
  if (a.from && arg('--store')) tries.unshift(path.join(arg('--store'), a.from, 'routes.json'));
  if (arg('--nets')) tries.unshift(path.join(arg('--nets'), a.id + '.json'));
  return tries.find(f => fs.existsSync(f));
}
const held = {};
function roads(list) {                  // the network of these squares, or null when one of them is not here
  const gone = list.filter(a => !file(a));
  gone.forEach(a => away.add(a.id));
  const have = list.filter(a => file(a)), key = have.map(a => a.id).sort().join();
  if (!held[key]) { Object.keys(held).forEach(k => delete held[k]); held[key] = have.length ? W.join(have.map(a => W.unpack(read(file(a))))) : null; }
  return { g: held[key], all: !gone.length };
}
// The winter gates that give way to a closure's own days. Each was looked at: a new one needs that too, before it is added here.
const GATES = [], KNOWN = [['north-cascades-highway', -120.58907, 48.59871], ['north-cascades-highway', -121.06111, 48.72807]];
// Outlines with a highway inside that nobody has read about yet: said each time, no fault. Take a place off once its row has "every", "spare" or "not"
const UNREAD = [];
let found = 0, tried = 0;
rules.sort((a, b) => a.area < b.area ? -1 : 1).forEach(h => {
  const near = areas.filter(a => a.box[0] < h.box[2] && a.box[2] > h.box[0] && a.box[1] < h.box[3] && a.box[3] > h.box[1]), { g, all } = roads(near), list = [h];
  if (!g) return;
  const net = W.cut(g, list), c = W.closed(net, list);
  net.known = true;
  W.givesWay(net, 'car').forEach(at => { if (!GATES.some(x => Math.abs(x[1] - at[0]) + Math.abs(x[2] - at[1]) < 0.0005)) GATES.push([h.id, ...at]); });
  h.shut.forEach((s, n) => {
    tried++;
    const hit = c.find(x => x.key === h.id + '/' + n), km = {};
    (hit ? hit.edges : []).forEach(e => { const k = net.names[net.name[e]] || '(no name)'; km[k] = (km[k] || 0) + net.len[e] / 1000; });
    if (Object.keys(km).length) found++; else if (all) { bad++; console.log('WRONG', h.id, n, s.name, 'finds no road or trail of the planner'); }
    const open = Object.entries(highways(g, h, n));
    if (open.length) {
      const wait = UNREAD.includes(h.id);
      if (!wait) bad++;
      console.log(wait ? 'Not decided yet:' : 'WRONG', h.id + '/' + n, s.name, 'holds a highway, and the row does not say whether it is closed. "every": 1 closes them all, "spare": 1 looked at and all stay open, "not" names roads that stay open, small ones of that name too:', open.map(x => x[0] + ' ' + x[1].toFixed(2) + ' km').join('; '));
    }
    if (loud && s.way && s.on && !s.line) {      // roads of quite another name along the line: should the row name them?
      const all = new Set(h.shut.flatMap(x => x.on || []).flatMap(W.calls)), more = {}, had = new Set(hit ? hit.edges : []);
      (W.closed(Object.assign({}, net, { closed: null, closedBy: null }), [Object.assign({}, h, { shut: [Object.assign({}, s, { line: 1, on: undefined })] })])[0] || { edges: [] }).edges.forEach(e => {
        const k = net.names[net.name[e]]; if (k && !had.has(e) && !W.calls(k).some(x => all.has(x))) more[k] = (more[k] || 0) + net.len[e] / 1000;
      });
      const far = Object.entries(more).filter(x => x[1] > 0.1);
      if (far.length) console.log('  other names along the line of', h.id + '/' + n + ':', far.map(x => x[0] + ' ' + x[1].toFixed(1)).join('; '));
    }
    if (loud) console.log(h.id + '/' + n, s.unsure ? 'unsure' : 'shut', JSON.stringify(s.days || []), s.usual || '', Object.entries(km).sort((a, b) => b[1] - a[1]).map(x => x[0] + ' ' + x[1].toFixed(1)).join('; '));
  });
});

// ---- Real trips: [what, squares, kind, day, from, to, the closure, what must come]. off: not on the closed road; on: over it, and said; round: around one that may be closed, and said
const TRIPS = [
  ['Lee Vining to Crane Flat in winter', ['yosemite'], 'car', '2027-01-10', [-119.13, 37.945], [-119.8, 37.752], 'tioga-pass/0', 'off'],
  ['Lee Vining to Crane Flat in July', ['yosemite'], 'car', '2027-07-10', [-119.13, 37.945], [-119.8, 37.752], 'tioga-pass/0', 'on'],
  ['Yosemite Valley to Union Point on foot', ['yosemite'], 'foot', '2027-05-10', [-119.6014, 37.7335], [-119.5875, 37.7345], 'four-mile/0', 'off'],
  ['The lower Four Mile Trail stays open', ['yosemite'], 'foot', '2027-05-10', [-119.6014, 37.7335], [-119.5948, 37.7322], 'four-mile/0', 'free'],
  ['Happy Isles to the top of Vernal Fall', ['yosemite'], 'foot', '2027-01-10', [-119.5585, 37.7325], [-119.5437, 37.7275], 'mist-trail/0', 'off'],
  ['Happy Isles to the steps of the Mist Trail, August', ['yosemite'], 'foot', '2027-08-10', [-119.5585, 37.7325], [-119.54462, 37.72666], 'mist-trail/0', 'on'],
  ['Clark Point to the top of Nevada Fall, January', ['yosemite'], 'foot', '2027-01-10', [-119.5449, 37.725], [-119.5354, 37.7224], 'jmt-nevada-fall/0', 'off'],
  ['Happy Isles to Clark Point, January', ['yosemite'], 'foot', '2027-01-10', [-119.5585, 37.7325], [-119.5449, 37.725], 'jmt-nevada-fall/0', 'free'],
  ['Nevada Fall to the Panorama Trail, January', ['yosemite'], 'foot', '2027-01-10', [-119.53309, 37.72463], [-119.5354, 37.7224], 'jmt-nevada-fall/0', 'free'],
  ['Clark Point to the middle of the closed piece, August', ['yosemite'], 'foot', '2027-08-10', [-119.5449, 37.725], [-119.5411, 37.72256], 'jmt-nevada-fall/0', 'on'],
  ['Newcomb\'s Ranch to Big Pines', ['sangabriels'], 'car', '2027-03-01', [-117.997, 34.344], [-117.69, 34.379], 'angeles-crest-highway/0', 'off'],
  ['Estes Park side to Grand Lake over Trail Ridge, January', ['fraser', 'northpark'], 'car', '2027-01-10', [-105.583, 40.394], [-105.85, 40.38], 'trail-ridge-road/0', 'off'],
  ['Estes Park side to Grand Lake over Trail Ridge, July', ['fraser', 'northpark'], 'car', '2027-07-15', [-105.583, 40.394], [-105.85, 40.38], 'trail-ridge-road/0', 'on'],
  ['Newhalem to Mazama over the North Cascades, January', ['winthrop', 'mazama', 'stehekin', 'rosslake'], 'car', '2027-01-10', [-121.245, 48.674], [-120.4, 48.592], 'north-cascades-highway/0', 'off'],
  ['Newhalem to Mazama over the North Cascades, July', ['winthrop', 'mazama', 'stehekin', 'rosslake'], 'car', '2027-07-15', [-121.245, 48.674], [-120.4, 48.592], 'north-cascades-highway/0', 'on'],
  ['Aspen to Twin Lakes, January', ['roaringfork'], 'car', '2027-01-10', [-106.805, 39.18], [-106.384, 39.082], 'independence-pass/0', 'off'],
  ['Aspen to Twin Lakes, July', ['roaringfork'], 'car', '2027-07-15', [-106.805, 39.18], [-106.384, 39.082], 'independence-pass/0', 'on'],
  ['West Glacier to St. Mary, January', ['glacier', 'browning'], 'car', '2027-01-10', [-113.875, 48.616], [-113.438, 48.747], 'going-to-the-sun-road/0', 'off'],
  ['West Glacier to St. Mary, July', ['glacier', 'browning'], 'car', '2027-07-15', [-113.875, 48.616], [-113.438, 48.747], 'going-to-the-sun-road/0', 'on'],
  ['Cooke City over Beartooth Pass, January', ['beartooth', 'cody'], 'car', '2027-01-10', [-109.933, 45.02], [-109.4069, 45.0429], 'beartooth-highway/0', 'off'],
  ['Cooke City over Beartooth Pass, July', ['beartooth', 'cody'], 'car', '2027-07-15', [-109.933, 45.02], [-109.4069, 45.0429], 'cooke-city-pilot-creek/0', 'on'],
  ['West Yellowstone to Old Faithful, winter', ['islandpark', 'oldfaithful', 'mammoth', 'ashton'], 'car', '2027-01-10', [-111.11, 44.659], [-110.83, 44.46], 'yellowstone-west/0', 'off'],
  ['West Yellowstone to Old Faithful, summer', ['islandpark', 'oldfaithful', 'mammoth', 'ashton'], 'car', '2027-07-15', [-111.11, 44.659], [-110.83, 44.46], 'yellowstone-west/0', 'on'],
  ['Taggart Lake to Signal Mountain, winter', ['jackson'], 'car', '2027-01-10', [-110.7324, 43.6933], [-110.6109, 43.8408], 'teton-park-road/0', 'off'],
  ['Taggart Lake to Signal Mountain, summer', ['jackson'], 'car', '2027-07-15', [-110.7324, 43.6933], [-110.6109, 43.8408], 'teton-park-road/0', 'free'],
  ['Rim Drive at Crater Lake, winter', ['craterlake'], 'car', '2027-01-10', [-122.1516, 42.9661], [-122.03, 42.92], 'crater-lake-rim/0', 'off'],
  ['Rim Drive at Crater Lake, summer', ['craterlake'], 'car', '2027-07-20', [-122.1516, 42.9661], [-122.03, 42.92], 'crater-lake-rim/0', 'on'],
  ['Tuscobia Trail in Price County, winter', ['clamlake'], 'atv', '2027-01-10', [-90.66, 45.907], [-90.46, 45.933], 'tuscobia-price/0', 'off'],
  ['Tuscobia Trail in Price County, summer', ['clamlake'], 'atv', '2027-07-15', [-90.66, 45.907], [-90.46, 45.933], 'tuscobia-price/0', 'free'],
  ['Brighton to Park City in January', ['parkcity', 'saltlakecity'], 'car', '2027-01-10', [-111.583, 40.603], [-111.499, 40.622], 'guardsman-pass/0', 'off'],
  ['Kitchen Creek Road below its gate stays open', ['cuyamaca'], 'car', '2027-03-01', [-116.45, 32.745], [-116.45, 32.755], 'kitchen-creek-road/0', 'free'],
  ['Mud Springs trails by bicycle, April 16', ['moab'], 'bicycle', '2027-04-16', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails by bicycle, July 18', ['moab'], 'bicycle', '2027-07-18', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails on foot, April 16', ['moab'], 'foot', '2027-04-16', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails on foot, August 1', ['moab'], 'foot', '2027-08-01', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails on foot, October 1', ['moab'], 'foot', '2027-10-01', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails by bicycle, August 1', ['moab'], 'bicycle', '2027-08-01', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['Mud Springs trails by bicycle, October 1', ['moab'], 'bicycle', '2027-10-01', [-109.41005, 38.43555], [-109.42004, 38.43297], 'mud-springs/0', 'off'],
  ['The road to the Confluence by car', ['moab'], 'car', '2026-12-28', [-109.86205, 38.15896], [-109.86854, 38.1784], 'confluence-road-damage/0', 'off'],
  ['Elephant Hill\'s loop beside it stays open', ['moab'], 'car', '2026-12-28', [-109.86205, 38.15896], [-109.84255, 38.15186], 'confluence-road-damage/0', 'free'],
  ['Colorado River Overlook Road by car', ['moab'], 'car', '2026-12-28', [-109.76053, 38.17504], [-109.78536, 38.19401], 'overlook-road-washout/0', 'off'],
  ['Colorado River Overlook Road by bicycle', ['moab'], 'bicycle', '2026-12-28', [-109.76053, 38.17504], [-109.78536, 38.19401], 'overlook-road-washout/0', 'free'],
  ['Highway 128 through the works on foot', ['moab'], 'foot', '2026-12-28', [-109.57461, 38.60272], [-109.53, 38.6117], 'river-road-works/0', 'off'],
  ['Highway 128 through the works by car', ['moab'], 'car', '2026-12-28', [-109.57461, 38.60272], [-109.53, 38.6117], 'river-road-works/0', 'free'],
  ['Route 615 on foot: used last, ask first', ['dingmans'], 'foot', '2026-12-29', [-74.9525, 41.1068], [-74.94176, 41.11732], 'dewa-615/1', 'on'],
  ['Route 615 by bicycle: used last, ask first', ['dingmans'], 'bicycle', '2026-12-29', [-74.9525, 41.1068], [-74.94176, 41.11732], 'dewa-615/1', 'on'],
  ['Route 615 by car', ['dingmans'], 'car', '2026-12-29', [-74.9525, 41.1068], [-74.94176, 41.11732], 'dewa-615/0', 'off'],
  ['Tunnel Ridge Road by car, the winter that is closed', ['redrivergorge'], 'car', '2027-01-10', [-83.6539, 37.79812], [-83.6838, 37.81212], 'red-river-winter-roads/3', 'off'],
  ['Tunnel Ridge Road by car, the next December: shut again', ['redrivergorge'], 'car', '2027-12-10', [-83.6539, 37.79812], [-83.6838, 37.81212], 'red-river-winter-roads/3', 'off'],
  ['Tunnel Ridge Road on foot in the winter', ['redrivergorge'], 'foot', '2027-01-10', [-83.6539, 37.79812], [-83.6838, 37.81212], 'red-river-winter-roads/3', 'free'],
  ['Fish Creek Wash in Anza-Borrego, UTV', ['ocotillowells'], 'utv', '2027-01-10', [-116.2126, 33.0040], [-116.23, 33.025], 'anza-borrego/0', 'off'],
  ['Fish Creek Wash in Anza-Borrego, dirt bike', ['ocotillowells'], 'motorcycle', '2027-01-10', [-116.2126, 33.0040], [-116.23, 33.025], 'anza-borrego/0', 'free'],
  ['Pumpkin Patch Trail in Ocotillo Wells, UTV', ['ocotillowells'], 'utv', '2027-01-10', [-116.08999, 33.20625], [-116.0866, 33.21786], 'anza-borrego/0', 'free'],
  ['Red Rock State Park on foot', ['jerome', 'sedona'], 'foot', '2026-12-28', [-111.83218, 34.81244], [-111.83073, 34.80874], 'red-rock-state-park/0', 'off'],
  ['Slide Rock State Park by bicycle', ['sedona'], 'bicycle', '2026-12-28', [-111.7527, 34.9430], [-111.7539, 34.9474], 'slide-rock-state-park/0', 'off'],
  ['Sugarland Mountain Trail to Huskey Gap: around, and said', ['maggievalley'], 'foot', '2027-01-10', [-83.58052, 35.67174], [-83.54872, 35.65382], 'sugarland-mountain-trail/0', 'round'],
  ['Crescent Meadow by car on a Saturday in July: shuttle only, said', ['kingscanyon'], 'car', '2027-07-10', [-118.7736, 36.5627], [-118.7502, 36.5543], 'moro-rock-road/1', 'on'],
  ['Crescent Meadow by car on a Tuesday in July', ['kingscanyon'], 'car', '2027-07-13', [-118.7736, 36.5627], [-118.7502, 36.5543], 'moro-rock-road/1', 'free'],
  ['Crescent Meadow by car in January', ['kingscanyon'], 'car', '2027-01-12', [-118.7736, 36.5627], [-118.7502, 36.5543], 'moro-rock-road/0', 'off'],
  ['Kebler Pass by car in July', ['paonia'], 'car', '2027-07-10', [-107.27, 38.92472], [-107.02525, 38.86679], 'kebler-pass/1', 'on'],
  ['Kebler Pass by car the next December: shut again', ['paonia'], 'car', '2027-12-10', [-107.27, 38.92472], [-107.02525, 38.86679], 'kebler-pass/0', 'off'],
  ['Imogene Pass by UTV the next December: shut again', ['animas'], 'utv', '2027-12-10', [-107.7453, 37.9754], [-107.7899, 37.9393], 'black-bear-imogene/0', 'off'],
  ['Staircase by car the next December: shut again', ['hoodsport'], 'car', '2027-12-10', [-123.33094, 47.51619], [-123.34123, 47.52494], 'staircase-road/0', 'off'],
  ['White Rim by car', ['moab'], 'car', '2027-05-10', [-109.9986, 38.4754], [-109.96, 38.36], 'canyonlands-no-ohv/0', 'free'],
  ['Grand View Point Road, an ATV', ['moab'], 'atv', '2027-05-10', [-109.82, 38.46], [-109.8569, 38.3121], 'canyonlands-no-ohv/0', 'no way'],      // the park rule on the roads themselves refuses it first
  ['Grand View Point Road by car', ['moab'], 'car', '2027-05-10', [-109.82, 38.46], [-109.8569, 38.3121], 'canyonlands-no-ohv/0', 'free'],
  ['Hell\'s Revenge in a UTV, far from the park', ['moab'], 'utv', '2027-05-10', [-109.5226, 38.5753], [-109.5336, 38.5888], 'canyonlands-no-ohv/0', 'free'],
  ['A BLM track without a record in tortoise habitat, dirt bike', ['rasor', 'stoddardvalley'], 'motorcycle', '2027-01-10', [-116.44382, 35.15813], [-116.40372, 35.172], 'west-mojave-tortoise/0', 'off'],
  ['The same on foot', ['rasor', 'stoddardvalley'], 'foot', '2027-01-10', [-116.44382, 35.15813], [-116.40372, 35.172], 'west-mojave-tortoise/0', 'free'],
  ['A track beside it on other land', ['rasor', 'stoddardvalley'], 'motorcycle', '2027-01-10', [-116.55733, 34.77984], [-116.59544, 34.77997], 'west-mojave-tortoise/0', 'free'],
  ['Mickelson Trail through the works, January', ['custersd'], 'foot', '2027-01-10', [-103.60577, 43.73611], [-103.60548, 43.69544], 'mickelson-works/0', 'off'],
  ['Mickelson Trail through the works, May: around, and said', ['custersd'], 'foot', '2027-05-10', [-103.60577, 43.73611], [-103.60548, 43.69544], 'mickelson-works/0', 'round'],
  ['Mickelson Trail north of the works', ['custersd'], 'bicycle', '2027-01-10', [-103.60577, 43.73611], [-103.6032, 43.7265], 'mickelson-works/0', 'free'],
  ['Needles Highway by car, January: over its end, and said', ['custersd'], 'car', '2027-01-10', [-103.45721, 43.76784], [-103.55802, 43.84122], 'needles-highway/0', 'on'],
  ['Needles Highway on foot, January', ['custersd'], 'foot', '2027-01-10', [-103.45026, 43.77843], [-103.45039, 43.78186], 'needles-highway/0', 'free'],
  ['Happy Isles to the top of Vernal Fall, August: up the steps', ['yosemite'], 'foot', '2027-08-10', [-119.5585, 37.7325], [-119.5437, 37.7275], 'mist-trail/0', 'on']
];
TRIPS.forEach(([what, squares, kind, date, from, to, key, want]) => {
  const list = areas.filter(a => squares.includes(a.id)), h = rules.filter(r => r.id === key.split('/')[0]);
  if (list.length < squares.length || !h.length || !list.every(a => file(a))) { console.log('not tested:', what); return; }
  const l = W.solve(roads(list).g, kind, +date.slice(5, 7) * 100 + +date.slice(8), [from, to], [false, false], date, rules)[0];
  const said = l.around || [], held = (l.inside || []).flat(), maybe = Object.keys(l.maybe || {}), skirts = l.skirts || [];
  const ok = want === 'round' ? l.ok && skirts.includes(key) && !maybe.includes(key) : want === 'off' ? said.concat(held).includes(key) && !maybe.includes(key) : want === 'no way' ? !l.ok && l.why === 'shut': want === 'on' ? l.ok && maybe.includes(key) : l.ok && !said.concat(held, maybe, skirts).includes(key);
  if (loud || !ok) console.log(ok ? 'right' : 'WRONG', what, want, JSON.stringify({ ok: l.ok, why: l.why, km: l.metres && Math.round(l.metres / 100) / 10, around: said, inside: held, maybe, skirts }));
  if (ok) good++; else bad++;
});
GATES.filter(x => !KNOWN.some(k => k[0] === x[0] && Math.abs(k[1] - x[1]) + Math.abs(k[2] - x[2]) < 0.001)).forEach(x => { bad++; console.log('WRONG a gate gives way that nobody has looked at:', x.join(' ')); });
console.log(GATES.length, 'winter gates give way to a closure’s own days');
if (away.size) console.log('Not tested, their roads are not here:', [...away].sort().join(', '));
console.log(`${rules.length} places, ${rules.reduce((n, h) => n + h.shut.length, 0)} closures, ${tried} tried here, ${found} find their roads. ${bad ? bad + ' WRONG' : tried ? 'Right' : 'Only the made-up network was tested'}`);
process.exit(bad ? 1 : 0);
