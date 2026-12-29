// Exercise the weather panel with an advancing clock and local fixtures.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const issued = Date.parse('2026-12-28T18:00:00Z');
const hour = 3600000;
let now = issued;
const stamp = t => new Date(t).toISOString();
class Clock extends Date {
  static now() { return now; }
}

const nodes = {}, events = {};
function element() {
  return {
    children: [], attrs: {}, hidden: false,
    addEventListener(name, fn) { this[name] = fn; },
    appendChild(child) { this.children.push(child); },
    setAttribute(key, value) { this.attrs[key] = value; },
    getAttribute(key) { return this.attrs[key]; },
    set textContent(text) { this.children = []; this.text = text; },
    get textContent() { return this.text || ''; }
  };
}
const document = {
  getElementById(id) { return nodes[id] ??= element(); },
  createElement: element,
  addEventListener(name, fn) { events[name] = fn; }
};
const B = {
  map: {}, actions: [], bars: {}, only() {},
  regionAt: () => ({ id: 'US' }), units: { metric: false }
};
class Marker {
  setLngLat() { return this; }
  addTo() {}
  remove() {}
}
let covered = true;
function response(url) {
  if (url.includes('points/')) {
    return { properties: { forecast: 'https://api.weather.gov/test', timeZone: 'America/Denver' } };
  }
  if (url.includes('api.weather.gov/test')) {
    const period = {
      name: 'Today', isDaytime: true, temperature: 40, shortForecast: 'Fair',
      detailedForecast: 'High near 40. Wind 10 mph.', endTime: stamp(issued + 8 * hour)
    };
    return { properties: { generatedAt: stamp(issued), periods: [period] } };
  }
  if (url.includes('identify')) return { results: [{ attributes: { 'Service Pixel Value': '0' } }] };
  if (url.includes('citypageweather')) {
    const period = {
      period: { textForecastName: { en: 'Today' } },
      temperatures: { temperature: [{ value: { en: '5' } }] },
      textSummary: { en: 'High 5.' }
    };
    const forecastGroup = { timestamp: { en: stamp(issued - 23 * hour) }, forecasts: [period] };
    return { features: [{
      geometry: { type: 'Point', coordinates: [-81, 46] },
      properties: { name: { en: 'Test' }, forecastGroup }
    }] };
  }
  return { features: [] };
}
const context = {
  window: { BCM: B, maplibregl: { Marker } },
  document, Date: Clock, AbortController, navigator: { onLine: true },
  setTimeout, clearTimeout,
  fetch: async url => !covered && url.includes('points/')
    ? { ok: false, status: 404 }
    : { ok: true, json: async () => response(url) }
};
vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../js/weather.js'), 'utf8'), context);
const settle = () => new Promise(resolve => setImmediate(resolve));
async function open(lng, lat) {
  B.actions[0].run({ lngLat: { lng, lat } });
  await settle();
}

(async () => {
  await open(-116, 44);
  assert.match(nodes['wx-sub'].textContent, /No forecast update time/);
  assert.match(nodes['wx-detail'].textContent, /Today/);
  now += 48 * hour;
  events.visibilitychange();
  await settle();
  assert.equal(nodes['wx-detail'].textContent, '');
  assert.match(nodes['wx-out'].textContent, /did not load/);

  now = issued;
  covered = false;
  await open(-120, 49);
  assert.match(nodes['wx-sub'].textContent, /coverage is unconfirmed/);
  assert.match(nodes['wx-snow'].textContent, /coverage is unconfirmed/);

  B.regionAt = () => ({ id: 'ON' });
  await open(-81, 46);
  assert.match(nodes['wx-detail'].textContent, /Today \(as of .*Dec 27/);
  assert.match(nodes['wx-sub'].textContent, / mi /);
  B.units.metric = true;
  events['bcm:units']();
  assert.match(nodes['wx-sub'].textContent, / km /);

  B.regionAt = () => null;
  await open(-120, 52);
  assert.match(nodes['wx-sub'].textContent, /have not been checked/);
  assert.equal(nodes['wx-link'].hidden, true);
  assert.equal(nodes['wx-detail'].textContent, '');
  console.log('Forecast age, source times, Ontario units and missing coverage passed');
})().catch(error => { console.error(error); process.exitCode = 1; }).finally(() => B.bars.wx.hide());
