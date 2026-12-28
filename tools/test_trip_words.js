// What a trip on another day is told (js/permits.js), and which names a rule answers to, without a browser: node tools/test_trip_words.js
const fs = require('fs'), path = require('path'), vm = require('vm'), ROOT = path.join(__dirname, '..');
const J = JSON.parse(fs.readFileSync(path.join(ROOT, 'layers/permits.json')));
let bad = 0, n = 0, NOW = 0;
const ok = (what, good, x) => { n++; if (!good) { bad++; console.log('WRONG', what, '\n  ', x || '(nothing)'); } };
const base = { by: 'An agency', link: 'https://www.nps.gov/', read: '2026-12-27', area: 'x', names: ['*'], ride: 1 };
const at = (x, id, first, last, look) => ({ ...base, id, box: [x - 0.03, 39.98, x + 0.03, 40.02], rules: [['Closed', 'Shut for ' + id + '.', first, last, look].filter(v => v !== undefined)], alert: [['Alert of ' + id + '.', first, last]] });
const extra = [{ ...at(-110, 'winter', '2026-12-10', '2027-03-20', 'look'), shut: [{ name: 'Winter', who: 'all', on: ['x'], days: ['2026-12-10', ''], look: '2027-03-20', winter: 1 }] }, at(-112, 'works', '2026-12-10', '2027-03-20'), at(-114, 'summer', '2027-06-01', '2027-09-01')];
class FD extends Date { constructor(...a) { a.length ? super(...a) : super(NOW); } static now() { return NOW; } }
const G = { window: {}, Date: FD, setTimeout: () => 0, clearTimeout() {}, AbortController, URL, console, Event: class {}, document: { addEventListener() {}, dispatchEvent() {}, getElementById: () => null },
  fetch: async () => ({ ok: true, headers: { get: () => null }, json: async () => ({ ...J, count: J.hikes.length + extra.length, hikes: J.hikes.concat(extra) }) }) };
G.window.BCM = { statesAt: () => [], regionAt: () => null, bare: s => String(s || '').toLowerCase().replace(/[^a-z0-9.]+/g, ' ').trim() };
const X = vm.createContext(G), P = () => G.window.BCM.permits;
for (const f of ['js/vehicles.js', 'js/permits.js']) vm.runInContext(fs.readFileSync(path.join(ROOT, f), 'utf8') + (f.includes('vehicles') ? '\n;if (typeof VEHICLES !== "undefined") window.VEHICLES = VEHICLES;' : ''), X);
P().load().then(() => {
  const trip = (now, x, day) => { NOW = Date.parse(now + 'T19:00:00Z'); return P().trip([[[x - 0.01, 40], [x + 0.01, 40]]], 'car', day).join('|'); };
  const alerts = (now, x, day) => P().tripAlerts ? (NOW = Date.parse(now + 'T19:00:00Z'), P().tripAlerts([[[x - 0.01, 40], [x + 0.01, 40]]], 'car', day).join('|')) : null;
  let t = trip('2026-12-29', -110);
  ok('today: closed today', /closed today/i.test(t) && !/check first/i.test(t), t);
  t = trip('2026-12-29', -110, '2027-02-01');
  ok('a later day inside the closure: closed on that day alone', /closed on February 1, 2027/i.test(t) && !/today/i.test(t), t);
  t = trip('2026-12-29', -110, '2027-05-01');
  ok('after our day to look again: check first, never closed today', /check first for May 1, 2027/i.test(t) && /Shut for winter/.test(t) && !/today/i.test(t), t);
  ok('and no word of a new winter yet', !/closed again/.test(t), t);
  t = trip('2026-12-29', -110, '2027-12-10');
  ok('the next winter: count on it being closed', /count on it being closed again/i.test(t), t);
  t = trip('2026-12-29', -112, '2027-04-10');
  ok('just after a dated end: check first alone', /check first for April 10, 2027/i.test(t) && !/today/i.test(t), t);
  t = trip('2026-12-29', -112, '2027-08-10');
  ok('long after a dated end: nothing', !/works|today/i.test(t), t);
  t = trip('2026-12-29', -114, '2027-07-04');
  ok('a closure that begins later: closed on the day', /closed on July 4, 2027/i.test(t) && !/today/i.test(t), t);
  t = trip('2027-01-05', -110, '2027-01-01');
  ok('a day gone by counts as today', /closed today/i.test(t), t);
  if (alerts('2026-12-29', -112) !== null) {
    t = alerts('2026-12-29', -112, '2027-08-10'); ok('an alert that is over by then is not said', !/Alert of works/.test(t), t);
    t = alerts('2026-12-29', -114, '2027-07-04'); ok('an alert of the day is said', /Alert of summer/.test(t), t);
  }
  const has = (id, name) => { const h = J.hikes.find(r => r.id === id); return h.names.some(r => { r = G.window.BCM.bare(r); name = G.window.BCM.bare(name); return name === r || name.startsWith(r + ' '); }); };
  for (const [id, name] of [['franconia', 'Franconia Ridge Trail'], ['franconia', 'Falling Waters Trail'], ['dewa-dingmans', 'Dingmans Creek'], ['dewa-dingmans', 'Dingmans Creek Trail'], ['red-river-bridge', 'Sheltowee Trace']]) ok(id + ' answers to ' + name, has(id, name));
  const b = J.hikes.find(h => h.id === 'red-river-bridge');
  ok('Sheltowee only inside its box', b.box[2] - b.box[0] < 0.05 && b.shut.every(s => s.in && s.on.includes('sheltowee trace')));
  console.log(`trip words: ${n - bad} of ${n} right`);
  process.exit(bad ? 1 : 0);
}).catch(e => { console.log('WRONG', e); process.exit(1); });
