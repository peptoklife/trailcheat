// Local fixtures only. The station clock is eight hours behind UTC.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.join(__dirname, '..');
const hour = 3600000;
let now = Date.parse('2026-12-28T20:00:00Z');
class Clock extends Date {
  static now() { return now; }
}
let payload;
const window = { AbortController };
const context = {
  window, AbortController, Date: Clock, setTimeout, clearTimeout,
  document: { addEventListener() {} },
  fetch: async () => ({ ok: true, json: async () => payload })
};
vm.runInNewContext(fs.readFileSync(path.join(root, 'js/snow.js'), 'utf8'), context);

function report(...values) {
  payload = [{ data: [{ stationElement: { elementCode: 'SNWD' }, values }] }];
  return window.SnowReport('fixture', -8, 'Station');
}

(async () => {
  for (const date of ['2026-12-28 11:30', '2026-12-28T11:30:00', '2026-12-28T19:30:00Z', '2026-12-28T11:30:00-08:00']) {
    const r = await report({ date, value: 12 });
    assert.equal(r.at.toISOString(), '2026-12-28T19:30:00.000Z');
    assert.equal(r.old, false);
    assert.match(r.more, /:30/);
  }
  const old = await report({ date: '2026-12-23 11:00:00', value: 0 });
  assert.match(old.main, /^Last reading: 0 in/);
  assert.match(old.more, /Dec 23/);
  assert.equal(old.old, true);
  const mixed = await report({ date: '2026-12-28 11:00', value: 8 }, { date: 'bad', value: 0 });
  assert.equal(mixed.depth, 8);
  now += 25 * hour;
  mixed.format();
  assert.match(mixed.main, /^Last reading:/);
  for (const date of [null, undefined, 'bad', '2026-02-29 12:00', '2026-12-32 12:00', '2027-01-05 12:00']) {
    await assert.rejects(report({ date, value: 0 }), /No current reading/);
  }
  payload = { results: [{ attributes: { 'Service Pixel Value': '0' } }] };
  const estimate = await window.SnowEstimate(-116, 44);
  assert.match(estimate.more, /latest map NOAA has published/);
  payload = { results: [] };
  await assert.rejects(window.SnowEstimate(-116, 44), /no snow estimate/);
  console.log('Snow readings, freshness and missing estimates passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
