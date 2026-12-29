// The open weather panel over hours: its own clock and timers, made-up answers. Nothing leaves the computer.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const start = Date.parse('2026-12-28T18:00:00Z'), minute = 60000, hour = 60 * minute;
const stamp = t => new Date(t).toISOString();
let failed = 0;

function panel(fault = {}) {
  let now = start, timers = [], id = 0;
  const nodes = {}, events = {}, asked = [];
  class Clock extends Date { static now() { return now + (fault.clock || 0); } }
  const element = () => ({
    children: [], attrs: {}, hidden: false,
    addEventListener(name, fn) { this[name] = fn; }, appendChild(c) { this.children.push(c); },
    setAttribute(k, v) { this.attrs[k] = v; }, getAttribute(k) { return this.attrs[k]; },
    set textContent(t) { this.children = []; this.text = t; }, get textContent() { return (this.text || '') + this.children.map(c => c.textContent).join(' '); }
  });
  const document = { hidden: false, getElementById: k => nodes[k] ??= element(), createElement: element, addEventListener(n, f) { events[n] = f; } };
  const B = { map: {}, actions: [], bars: {}, only() {}, regionAt: () => ({ id: fault.land || 'US' }), units: { metric: false } };
  const periods = () => [0, 1, 2, 3].map(i => ({ name: 'Part ' + i, startTime: stamp(start + i * 12 * hour), endTime: stamp(start + (i + 1) * 12 * hour), isDaytime: true, temperature: 40, shortForecast: 'Fair', detailedForecast: 'Fair.' }));
  function answer(url) {
    if (url.includes('points/')) return { properties: { forecast: 'https://api.weather.gov/test', timeZone: 'America/Denver' } };
    if (url.includes('api.weather.gov/test')) return { properties: { updateTime: stamp(now - 10 * minute), periods: periods() } };
    if (url.includes('identify')) return { results: [{ attributes: { 'Service Pixel Value': '0.5' } }] };
    if (url.includes('citypage')) return { features: [{ geometry: { type: 'Point', coordinates: [-81, 46] }, properties: { name: { en: 'Test' }, forecastGroup: { timestamp: { en: stamp(now - 10 * minute) }, forecasts: [{ period: { textForecastName: { en: 'Tonight' } }, textSummary: { en: 'Clear.' } }] } } }] };
    if (url.includes('weather-alerts')) return { features: [{ properties: { alert_name_en: 'snow squall warning', status_en: 'issued' } }] };
    return { features: [{ properties: { event: 'Winter Storm Warning', severity: 'Severe', ends: stamp(start + 20 * hour) } }] };
  }
  const context = {
    window: { BCM: B, maplibregl: { Marker: class { setLngLat() { return this; } addTo() {} remove() {} } } }, document, Date: Clock, AbortController, navigator: { onLine: true },
    setTimeout(fn, ms) { timers.push({ id: ++id, at: now + ms - (ms === 15 * minute ? fault.early || 0 : 0), fn }); return id; },
    clearTimeout(k) { timers = timers.filter(t => t.id !== k); },
    fetch: async url => {
      asked.push(url);
      if (fault.off) throw new Error('no signal');
      if (fault.points && url.includes('points/')) return { ok: false, status: 500 };
      return { ok: true, json: async () => answer(url) };
    }
  };
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../js/weather.js'), 'utf8'), context);
  const settle = async () => { for (let i = 0; i < 30; i++) await new Promise(r => setImmediate(r)); };
  async function pass(ms) {
    const end = now + ms;
    for (;;) {
      await settle();
      const next = timers.filter(t => t.at <= end).sort((a, b) => a.at - b.at)[0];
      if (!next) break;
      timers = timers.filter(t => t !== next); now = Math.max(now, next.at); next.fn();
    }
    now = end; await settle();
  }
  return { fault, nodes, document, asked, pass, says: k => nodes[k].hidden ? '' : nodes[k].textContent, look(yes) { document.hidden = !yes; events.visibilitychange(); },
    async open() { B.actions[0].run({ lngLat: { lng: -116, lat: 44 } }); await pass(5000); }, close() { B.bars.wx.hide(); } };
}
async function check(name, run) {
  try { await run(); console.log('ok    ' + name); } catch (e) { failed++; console.log('WRONG ' + name + '\n      ' + String(e.message).split('\n')[0]); }
}

(async () => {
  await check('the forecast server fails: the snow line still answers', async () => {
    const p = panel({ points: true }); await p.open();
    assert.match(p.says('wx-snow'), /Snow on the ground: about 20 in/);
  });
  await check('no signal at all: snow depth and warnings say that they did not load', async () => {
    const p = panel({ off: true }); await p.open(); await p.pass(minute);
    assert.match(p.says('wx-snow'), /did not load/); assert.match(p.says('wx-warn'), /did not load/);
  });
  for (const land of ['US', 'ON']) await check(land + ': signal lost after opening: forecast and warning stay, with their time, and come back new', async () => {
    const p = panel({ land }); await p.open();
    p.fault.off = true; await p.pass(40 * minute);
    assert.match(p.says('wx-warn'), /warning/i); assert.doesNotMatch(p.says('wx-warn'), /did not load/);
    assert.notEqual(p.says('wx-list'), ''); assert.match(p.says('wx-out'), /Last checked .*Dec 28.*could not be renewed/);
    p.fault.off = false; await p.pass(16 * minute);
    assert.doesNotMatch(p.says('wx-out'), /renewed/); assert.notEqual(p.says('wx-list'), '');
  });
  await check('no signal for two days: an ended forecast does not stay', async () => {
    const p = panel(); await p.open(); p.fault.off = true; await p.pass(13 * hour);
    assert.doesNotMatch(p.says('wx-list'), /Part 0/); assert.match(p.says('wx-list'), /Part 1/);
    await p.pass(40 * hour); assert.equal(p.says('wx-list'), ''); assert.match(p.says('wx-out'), /did not load/);
  });
  await check('a timer one millisecond early does not end the renewals', async () => {
    const p = panel({ early: 1 }); await p.open(); const n = p.asked.length; await p.pass(2 * hour);
    assert.ok(p.asked.length > n + 20, 'asked ' + (p.asked.length - n));
  });
  await check('open for four hours: at most five requests each quarter of an hour; hidden or closed: none', async () => {
    const p = panel(); await p.open(); let n = p.asked.length; await p.pass(4 * hour);
    assert.ok(p.asked.length - n <= 16 * 5 && p.asked.length - n >= 15 * 4, 'asked ' + (p.asked.length - n));
    p.look(false); await p.pass(minute); n = p.asked.length; await p.pass(6 * hour); assert.equal(p.asked.length, n);
    p.look(true); await p.pass(1000); assert.ok(p.asked.length > n && p.asked.length <= n + 5);
    n = p.asked.length; for (let i = 0; i < 20; i++) { p.look(false); p.look(true); } await p.pass(1000); assert.equal(p.asked.length, n);
    p.close(); await p.pass(6 * hour); assert.equal(p.asked.length, n);
  });
  await check('the day picked stays picked when the forecast is renewed', async () => {
    const p = panel(); await p.open(); p.nodes['wx-list'].children[2].click(); await p.pass(16 * minute);
    assert.match(p.says('wx-detail'), /Part 2/);
  });
  for (const land of ['US', 'ON']) await check(land + ': a phone clock 20 minutes slow does not make a new forecast old', async () => {
    const p = panel({ land, clock: -20 * minute }); await p.open();
    assert.notEqual(p.says('wx-list'), ''); assert.doesNotMatch(p.says('wx-sub'), /day old/);
  });
  process.exitCode = failed ? 1 : 0;
})();
