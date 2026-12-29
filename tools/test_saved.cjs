// The planner's list of closures and where it came from (closureList() in js/plan-worker.js): with today's service worker, which hands out its saved copy without a word,
// with the coming one, which marks it, and with two requests at once. node tools/test_saved.cjs
const assert = require('node:assert/strict'), fs = require('fs'), path = require('path'), W = require('../js/plan-worker.js');
const real = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'layers', 'permits.json'))), few = real.hikes.filter(h => Array.isArray(h.shut)).slice(0, 3);
const text = n => JSON.stringify({ v: 1, count: n, hikes: few.slice(0, n) }), T0 = Date.parse('2026-12-28T12:00:00Z');
const answer = (n, head = {}, ok = true) => ({ ok, headers: { get: k => head[k] === undefined ? null : head[k] }, json: async () => JSON.parse(text(n)) }), DATE = h => new Date(T0 - h * 36e5).toUTCString();
function site(o) {                      // o: { get, head, online }, may be changed on the way
  const s = Object.assign({ online: true, t: T0, asked: 0 }, o);
  s.list = W.closureList({ url: () => 'x', now: () => s.t, online: () => s.online, fetch: async (u, q) => { const f = q.method === 'HEAD' ? s.head : s.get; if (q.method !== 'HEAD') s.asked++; const r = await f(q); if (!r) throw new Error('no signal'); return r; } });
  return s;
}
const is = async (what, s, want) => { const r = await s.list(); assert.deepEqual([r.list && r.list.length, r.saved, r.stale], want, what); return r; };
(async () => {
  const live = { get: () => answer(2, { ETag: 'W/"a"', Date: DATE(0) }), head: () => answer(2, { ETag: '"a"' }) };
  await is('from the network', site(live), [2, null, false]);
  await is('old worker, no signal at all', site({ get: () => answer(2, { ETag: '"a"' }), head: () => null, online: false }), [2, '', false]);
  await is('old worker, the phone thinks it has signal', site({ get: () => answer(2, { ETag: '"a"' }), head: () => null }), [2, '', false]);
  await is('old worker, a weak signal: the server has a newer list', site({ get: () => answer(2, { ETag: '"a"' }), head: () => answer(3, { ETag: '"b"' }) }), [2, '', false]);
  await is('no versions: an answer of days ago', site({ get: () => answer(2, { Date: DATE(50) }), head: () => answer(2) }), [2, '', false]);
  await is('no versions: an answer of now', site({ get: () => answer(2, { Date: DATE(0) }), head: () => answer(2) }), [2, null, false]);
  await is('neither version nor date', site({ get: () => answer(2), head: () => answer(2) }), [2, '', false]);
  await is('new worker: marked, with its day', site({ get: () => answer(2, { 'X-No-Signal': '1', 'X-BCM-Saved': '2026-12-20' }), head: () => null }), [2, '2026-12-20', false]);
  process.env.TZ = 'America/Denver';
  await is('saved on the evening of the 28th: the 28th, though it is the 29th in Greenwich', site({ get: () => answer(2, { 'X-No-Signal': '1', 'X-BCM-Saved': '2026-12-29', 'X-BCM-Saved-At': '2026-12-29T01:30:00.000Z' }), head: () => null }), [2, '2026-12-28', false]);
  process.env.TZ = 'Europe/Zurich';
  await is('and shortly after midnight in Zurich the new day', site({ get: () => answer(2, { 'X-No-Signal': '1', 'X-BCM-Saved': '2026-12-28', 'X-BCM-Saved-At': '2026-12-28T23:30:00.000Z' }), head: () => null }), [2, '2026-12-29', false]);
  await is('a moment that cannot be read: the plain day', site({ get: () => answer(2, { 'X-No-Signal': '1', 'X-BCM-Saved': '2026-12-20', 'X-BCM-Saved-At': 'soon' }), head: () => null }), [2, '2026-12-20', false]);
  await is('new worker: marked, without a day', site({ get: () => answer(2, { 'X-No-Signal': '1' }), head: () => null }), [2, '', false]);
  await is('nothing at all', site({ get: () => null, head: () => null }), [null, null, true]);
  // Read with signal, then gone: the list of before stays, and is said to be old. Then the signal is back
  const s = site(live); await is('first', s, [2, null, false]);
  s.t += 31 * 60000; s.get = () => answer(3, { ETag: '"0"' }); s.head = () => null; s.online = false;
  await is('an older saved copy never takes the place of a list read with signal', s, [2, null, true]);
  s.t += 2 * 60000; Object.assign(s, live, { online: true }); s.get = () => answer(3, { ETag: '"a"' });
  await is('signal again', s, [3, null, false]);
  // Plan A asked while only the saved copy was there and waits for a slow road file; the trip that is followed asks again and gets the live list
  const two = site({ get: () => answer(2, { 'X-No-Signal': '1', 'X-BCM-Saved': '2026-12-20' }), head: () => null }), a = await two.list();
  two.t += 2 * 60000; two.get = () => answer(3, { ETag: '"a"' }); two.head = () => answer(3, { ETag: '"a"' });
  const b = await two.list();
  assert.deepEqual([[a.list.length, a.saved, a.stale], [b.list.length, b.saved, b.stale]], [[2, '2026-12-20', false], [3, null, false]], 'each request keeps its own list and where it came from');
  const c = await two.list(); two.t += 31 * 60000; two.get = () => null; two.head = () => null; const d = await two.list();
  assert.deepEqual([c.stale, d.stale, d.list.length], [false, true, 3], 'and a later failure does not change it');
  console.log('saved lists: right');
})();
