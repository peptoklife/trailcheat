// Test the closures the trip planner goes by: "shut" in layers/permits.json (tools/shut_rules.py says what it is) against js/plan-worker.js.
//   node tools/check_shut.js [--store <folder with layers/<id>/<version>/>] [--nets <folder with <id>.json, each a routes.json>] [--rules <another permits.json>] [-v]
// First a small made-up network, always. Then every closure against the planner's own roads: one that finds none closes nothing, and fails. Squares that are
// not on this computer are named and not tested. -v: the roads each closure finds, in kilometres.
const fs = require('fs'), path = require('path'), W = require('../js/plan-worker.js'), ROOT = path.join(__dirname, '..');
const arg = n => process.argv.includes(n) ? process.argv[process.argv.indexOf(n) + 1] : null, loud = process.argv.includes('-v');
let bad = 0, good = 0;
function is(what, got, want) { if (JSON.stringify(got) === JSON.stringify(want)) good++; else { bad++; console.log('WRONG', what, '\n   got ', JSON.stringify(got), '\n   want', JSON.stringify(want)); } }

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
  is('a name that only begins the same is not meant', trip(g, A, B, place(Object.assign({}, main, { on: ['main'] }))), { ok: true, km: 10 });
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
  is('a hole in the outline is not part of it', [P(4, -3), P(0, -3)].map((to, i) => trip(g, [P(4, -1), P(0, -1)][i], to, ground([[square(-2, -6, 6, -0.1), square(3, -5, 5, -0.2)]]), '2027-01-10', 'utv').ok), [true, false]);
  is('in an outline, only the roads without a name', trip(g, A, B, ground([[square(-1.5, -1, 2, 1)]], { on: ['no name'] }), '2027-01-10', 'utv'), { ok: true, km: 10 });
  {                                      // the open road at the edge of the ground may have no name here
    const h = net([['', 0, A, P(0, 0), B]], names, [['unclassified', {}]]), here = more => place({ name: 'A park', who: 'all', shape: 1, on: ['no name'] }, Object.assign({ shape: [[square(-1.5, -1, 2, 1)]] }, more));
    is('a road without a name in an outline', trip(h, A, B, here({})).ok, false);
    is('the same road, when the place says that it is open ("clear")', trip(h, A, B, here({ clear: [[A, P(0, 0), B]] })), { ok: true, km: 10 });
  }
  const high = Object.assign({}, g, { rows: g.rows.map(r => ['tertiary'].concat(r.slice(1))), closed: null });
  is('a highway in the outline: only with every', [undefined, 1].map(every => trip(high, A, B, ground([[square(-1.5, -1, 2, 1)]], every ? { every } : {}), '2027-01-10', 'utv').around || []), [[], ['x/0']]);
  is('two outlines', trip(g, A, P(-6, -5), ground([[square(1, -1, 2, 1)], [square(-7, -4, -5, -2)]]), '2027-01-10', 'atv').ok, false);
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
  is('a day that does not exist', say('no @ (Feb 31-Mar 1)', 715, 1231), '1? 1?');
  is('hours for the whole list', say('no @ (Mar-May,Sep-Nov 18:00-08:00)', 401), '1?');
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
  is('a straight leg across it', W.solve(g, 'car', 110, [P(0.5, 2), P(0.5, -2)], [false, true], '2027-01-10', shut)[0].over, undefined);
  const c = W.cut(g, shut), sum = a => Math.round(a.len.slice(0, a.e).reduce((x, y) => x + y, 0) / 10);
  is('the cut keeps every metre', [c.e - g.e, sum(c)], [2, sum(g)]);
}
// The days
const on = (days, more) => date => W.stands(Object.assign({ days }, more), date);
is('every year, over New Year', ['2026-11-09', '2026-11-10', '2027-01-01', '2027-05-14', '2027-05-15'].map(on(['11-10', '05-14'])), ['', 'shut', 'shut', 'shut', '']);
is('every year, in summer', ['2027-05-14', '2027-05-15', '2027-09-30', '2027-10-01'].map(on(['05-15', '09-30'])), ['', 'shut', 'shut', '']);
is('through the Sunday of the first weekend in April', ['2027-04-04', '2027-04-05', '2029-04-08', '2029-04-09'].map(on(['01-01', '04-sun1'])), ['shut', '', 'shut', '']);
is('to the first Saturday of April', ['2027-04-03', '2027-04-04', '2028-04-01', '2028-04-02'].map(on(['01-01', '04-sat1'])), ['shut', '', 'shut', '']);
is('to Labor Day', ['2027-09-06', '2027-09-07', '2028-09-04', '2028-09-05'].map(on(['01-01', '09-mon1'])), ['shut', '', 'shut', '']);
is('from the day after Labor Day', ['2027-09-06', '2027-09-07', '2028-09-04', '2028-09-05', '2029-01-10'].map(on(['09-tue1', '06-14'])), ['', 'shut', '', 'shut', 'shut']);
is('every year, and longer', ['2027-05-15', '2027-05-16', '2027-08-16', '2027-08-17', '2027-12-31'].map(on(['01-01', '05-15'], { late: 1 })), ['shut', 'after', 'after', '', '']);
is('longer, over New Year', ['2028-03-02', '2028-03-03'].map(on(['11-01', '11-30'], { late: 1 })), ['after', '']);
is('once, with an end', ['2026-10-31', '2026-11-01', '2027-02-28', '2027-03-01', '2027-04-30'].map(on(['2026-11-01', '2027-02-28'])), ['', 'shut', 'shut', 'after', '']);
is('no end is known: however old it is', ['2026-12-28', '2027-12-28', '2031-07-01'].map(on(['', ''])), ['shut', 'shut', 'shut']);
is('no days at all', ['2031-07-01'].map(on(undefined)), ['shut']);
is('usually open by then', ['2027-05-30', '2027-05-31', '2029-01-01'].map(on(['', ''], { usual: '2027-05-31' })), ['shut', 'usual', 'usual']);
is('two days: closed on either is closed', W.stands({ days: ['2027-01-01', '2027-03-01'] }, ['2026-12-31', '2027-01-01']), 'shut');
is('may open on some days of the week, and single days', ['2027-01-14', '2027-01-15', '2027-01-17', '2027-01-18', '2027-01-19'].map(on(['', ''], { unsure: 'Why.', opens: { week: [5, 6, 0], also: ['2027-01-18'] } })), ['shut', 'unsure', 'unsure', 'unsure', 'shut']);
is('our day to look again: closed through it, then check first', ['2027-03-20', '2027-03-21', '2029-01-01'].map(on(['2026-12-10', ''], { look: '2027-03-20' })), ['shut', 'look', 'look']);
is('unsure, and a day to look', ['2027-03-20', '2027-03-21'].map(on(['', ''], { look: '2027-03-20', unsure: 'Why.' })), ['unsure', 'look']);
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
    if (loud) console.log(h.id + '/' + n, s.unsure ? 'unsure' : 'shut', JSON.stringify(s.days || []), s.usual || '', Object.entries(km).sort((a, b) => b[1] - a[1]).map(x => x[0] + ' ' + x[1].toFixed(1)).join('; '));
  });
});

// ---- Real trips: [what, squares, kind, day, from, to, the closure, what must come]. off: not on the closed road; on: over it, and said
const TRIPS = [
  ['Lee Vining to Crane Flat in winter', ['yosemite'], 'car', '2027-01-10', [-119.13, 37.945], [-119.8, 37.752], 'tioga-pass/0', 'off'],
  ['Lee Vining to Crane Flat in July', ['yosemite'], 'car', '2027-07-10', [-119.13, 37.945], [-119.8, 37.752], 'tioga-pass/0', 'off'],
  ['Yosemite Valley to Union Point on foot', ['yosemite'], 'foot', '2027-05-10', [-119.6014, 37.7335], [-119.5875, 37.7345], 'four-mile/0', 'off'],
  ['The lower Four Mile Trail stays open', ['yosemite'], 'foot', '2027-05-10', [-119.6014, 37.7335], [-119.5948, 37.7322], 'four-mile/0', 'free'],
  ['Happy Isles to the top of Vernal Fall', ['yosemite'], 'foot', '2027-01-10', [-119.5585, 37.7325], [-119.5437, 37.7275], 'mist-trail/0', 'off'],
  ['Newcomb\'s Ranch to Big Pines', ['sangabriels'], 'car', '2027-03-01', [-117.997, 34.344], [-117.69, 34.379], 'angeles-crest-highway/0', 'off'],
  ['Estes Park side to Grand Lake over Trail Ridge, January', ['fraser', 'northpark'], 'car', '2027-01-10', [-105.583, 40.394], [-105.85, 40.38], 'trail-ridge-road/0', 'off'],
  ['Estes Park side to Grand Lake over Trail Ridge, July', ['fraser', 'northpark'], 'car', '2027-07-15', [-105.583, 40.394], [-105.85, 40.38], 'trail-ridge-road/0', 'off'],
  ['Newhalem to Mazama over the North Cascades, January', ['winthrop', 'mazama', 'stehekin', 'rosslake'], 'car', '2027-01-10', [-121.245, 48.674], [-120.4, 48.592], 'north-cascades-highway/0', 'off'],
  ['Newhalem to Mazama over the North Cascades, July', ['winthrop', 'mazama', 'stehekin', 'rosslake'], 'car', '2027-07-15', [-121.245, 48.674], [-120.4, 48.592], 'north-cascades-highway/0', 'off'],
  ['Aspen to Twin Lakes, January', ['roaringfork'], 'car', '2027-01-10', [-106.805, 39.18], [-106.384, 39.082], 'independence-pass/0', 'off'],
  ['Aspen to Twin Lakes, July', ['roaringfork'], 'car', '2027-07-15', [-106.805, 39.18], [-106.384, 39.082], 'independence-pass/0', 'off'],
  ['West Glacier to St. Mary, January', ['glacier', 'browning'], 'car', '2027-01-10', [-113.875, 48.616], [-113.438, 48.747], 'going-to-the-sun-road/0', 'off'],
  ['West Glacier to St. Mary, July', ['glacier', 'browning'], 'car', '2027-07-15', [-113.875, 48.616], [-113.438, 48.747], 'going-to-the-sun-road/0', 'off'],
  ['Cooke City over Beartooth Pass, January', ['beartooth', 'cody'], 'car', '2027-01-10', [-109.933, 45.02], [-109.4069, 45.0429], 'beartooth-highway/0', 'off'],
  ['Cooke City over Beartooth Pass, July', ['beartooth', 'cody'], 'car', '2027-07-15', [-109.933, 45.02], [-109.4069, 45.0429], 'cooke-city-pilot-creek/0', 'off'],
  ['West Yellowstone to Old Faithful, winter', ['islandpark', 'oldfaithful', 'mammoth', 'ashton'], 'car', '2027-01-10', [-111.11, 44.659], [-110.83, 44.46], 'yellowstone-west/0', 'off'],
  ['West Yellowstone to Old Faithful, summer', ['islandpark', 'oldfaithful', 'mammoth', 'ashton'], 'car', '2027-07-15', [-111.11, 44.659], [-110.83, 44.46], 'yellowstone-west/0', 'on'],
  ['Taggart Lake to Signal Mountain, winter', ['jackson'], 'car', '2027-01-10', [-110.7324, 43.6933], [-110.6109, 43.8408], 'teton-park-road/0', 'off'],
  ['Taggart Lake to Signal Mountain, summer', ['jackson'], 'car', '2027-07-15', [-110.7324, 43.6933], [-110.6109, 43.8408], 'teton-park-road/0', 'free'],
  ['Rim Drive at Crater Lake, winter', ['craterlake'], 'car', '2027-01-10', [-122.1516, 42.9661], [-122.03, 42.92], 'crater-lake-rim/0', 'off'],
  ['Rim Drive at Crater Lake, summer', ['craterlake'], 'car', '2027-07-20', [-122.1516, 42.9661], [-122.03, 42.92], 'crater-lake-rim/0', 'off'],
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
  ['Tunnel Ridge Road by car, the next December: check first', ['redrivergorge'], 'car', '2027-12-10', [-83.6539, 37.79812], [-83.6838, 37.81212], 'red-river-winter-roads/3', 'on'],
  ['Tunnel Ridge Road on foot in the winter', ['redrivergorge'], 'foot', '2027-01-10', [-83.6539, 37.79812], [-83.6838, 37.81212], 'red-river-winter-roads/3', 'free'],
  ['Fish Creek Wash in Anza-Borrego, UTV', ['ocotillowells'], 'utv', '2027-01-10', [-116.2126, 33.0040], [-116.23, 33.025], 'anza-borrego/0', 'off'],
  ['Fish Creek Wash in Anza-Borrego, dirt bike', ['ocotillowells'], 'motorcycle', '2027-01-10', [-116.2126, 33.0040], [-116.23, 33.025], 'anza-borrego/0', 'free'],
  ['Pumpkin Patch Trail in Ocotillo Wells, UTV', ['ocotillowells'], 'utv', '2027-01-10', [-116.08999, 33.20625], [-116.0866, 33.21786], 'anza-borrego/0', 'free'],
  ['Red Rock State Park on foot', ['jerome', 'sedona'], 'foot', '2026-12-28', [-111.83218, 34.81244], [-111.83073, 34.80874], 'red-rock-state-park/0', 'off'],
  ['Slide Rock State Park by bicycle', ['sedona'], 'bicycle', '2026-12-28', [-111.7527, 34.9430], [-111.7539, 34.9474], 'slide-rock-state-park/0', 'off']
];
TRIPS.forEach(([what, squares, kind, date, from, to, key, want]) => {
  const list = areas.filter(a => squares.includes(a.id)), h = rules.filter(r => r.id === key.split('/')[0]);
  if (list.length < squares.length || !h.length || !list.every(a => file(a))) { console.log('not tested:', what); return; }
  const l = W.solve(roads(list).g, kind, +date.slice(5, 7) * 100 + +date.slice(8), [from, to], [false, false], date, rules)[0];
  const said = l.around || [], held = (l.inside || []).flat(), maybe = Object.keys(l.maybe || {});
  const ok = want === 'off' ? said.concat(held).includes(key) && !maybe.includes(key) : want === 'on' ? l.ok && maybe.includes(key) : l.ok && !said.concat(held, maybe).includes(key);
  if (loud || !ok) console.log(ok ? 'right' : 'WRONG', what, want, JSON.stringify({ ok: l.ok, why: l.why, km: l.metres && Math.round(l.metres / 100) / 10, around: said, inside: held, maybe }));
  if (ok) good++; else bad++;
});
GATES.filter(x => !KNOWN.some(k => k[0] === x[0] && Math.abs(k[1] - x[1]) + Math.abs(k[2] - x[2]) < 0.001)).forEach(x => { bad++; console.log('WRONG a gate gives way that nobody has looked at:', x.join(' ')); });
console.log(GATES.length, 'winter gates give way to a closure’s own days');
if (away.size) console.log('Not tested, their roads are not here:', [...away].sort().join(', '));
console.log(`${rules.length} places, ${rules.reduce((n, h) => n + h.shut.length, 0)} closures, ${tried} tried here, ${found} find their roads. ${bad ? bad + ' WRONG' : tried ? 'Right' : 'Only the made-up network was tested'}`);
process.exit(bad ? 1 : 0);
