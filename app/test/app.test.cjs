// The app's web side in WebKit, with a stand-in for the phone. Uses the real map servers, gently: one 3 x 3 mile topo save.
// PLAYWRIGHT=<folder of playwright> PLAYWRIGHT_BROWSERS_PATH=<browsers> node app/test/app.test.cjs
// Three parts that do not need each other, each with its own phone and files, run at the same time. One alone: app.test.cjs <online | saved | nothing>
const fs = require('fs'), path = require('path'), assert = require('assert');
const { webkit, devices } = require(process.env.PLAYWRIGHT || 'playwright');
const phone = require('./fake-phone.cjs');
const PARTS = ['online', 'saved', 'nothing'], part = process.argv[2];
if (!part) {
  const { spawn } = require('child_process');
  Promise.all(PARTS.map((n) => new Promise((y) => { let s = ''; const p = spawn(process.execPath, [__filename, n]); p.stdout.on('data', (d) => { s += d; }); p.stderr.on('data', (d) => { s += d; });
    p.on('close', (c) => { console.log('== ' + n + '\n' + s.trim()); y(c); }); }))).then((c) => { const bad = c.some((x) => x !== 0); console.log(bad ? 'FAILED' : 'every part passed'); process.exit(bad ? 1 : 0); });
  return;
}
if (!PARTS.includes(part)) { console.error('no part ' + part); process.exit(1); }
const www = path.join(__dirname, '..', 'www'), out = path.join(__dirname, 'out', part);
fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
const SHUT = /oregonexplorer|achdidaho|planetarycomputer|geo\.admin\.ch|lioservices|services\.geo\.ca/;
let failed = 0;
async function check(name, f) { try { const r = await f(); console.log('ok   ' + name + (r ? ': ' + r : '')); } catch (e) { failed++; console.log('FAIL ' + name + ': ' + String(e.message).replace(/\s+/g, ' ').slice(0, 900)); } }
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  const tel = await phone.start(www, path.join(out, 'data')), browser = await webkit.launch();
  async function open(hash, signal) {
    const context = await browser.newContext({ ...devices['iPhone 13'], serviceWorkers: 'block' });
    const seen = { asked: [], errors: [], through: 0 };
    await tel.attach(context);
    await context.route((u) => u.origin !== tel.root, (r) => { seen.asked.push(r.request().url()); if (seen.signal) { seen.through++; return r.continue(); } return r.abort('internetdisconnected'); });
    seen.signal = signal;
    const page = await context.newPage(); page.setDefaultTimeout(30000);
    page.on('pageerror', (e) => seen.errors.push(e.message));
    page.on('console', (m) => { if (/Content.Security|Refused/i.test(m.text())) seen.errors.push(m.text().slice(0, 200)); });
    await page.goto(tel.root + '/' + (hash || ''), { waitUntil: 'load' });
    await page.waitForFunction(() => window.BCM && window.BCM.map && window.BCM.held);
    return { context, page, seen };
  }
  const roads = (page) => page.waitForFunction(() => { const r = window.BCM.held('roads_added'); return r && r.length > 100 && r.length; }).then((h) => h.jsonValue());

  let a;
  if (part === 'online') {
  a = await open('#at=44.8097,-118.4175', true);
  await check('opens from its own files, layers from the website', async () => (await roads(a.page)) + ' roads around Granite');
  await check('no page errors, nothing refused by the security rules', async () => assert.deepStrictEqual(a.seen.errors, []));
  await check('satellite in Oregon and Boise asks no switched-off server', async () => {
    await a.page.click('#base-sat'); await wait(5000); await a.page.screenshot({ path: out + '/oregon-photo.png' });
    await a.page.evaluate(() => window.BCM.map.jumpTo({ center: [-116.2, 43.61], zoom: 17.5 })); await wait(6000); await a.page.screenshot({ path: out + '/boise-photo.png' });
    assert.deepStrictEqual(a.seen.asked.filter((u) => SHUT.test(u)), []);
    const naip = a.seen.asked.filter((u) => /USGSNAIPPlus/.test(u)).length; assert(naip > 3, 'only ' + naip + ' sharp pictures'); return naip + ' USGS NAIP pictures';
  });
  await check('Switzerland and Ontario are not offered', async () => {
    const n = await a.page.evaluate(async () => { const l = await (await fetch('layers/areas.json')).json(); return [l.length, l.filter((x) => x.states.every((s) => s === 'CH' || s === 'ON')).length, Object.keys(await (await fetch('layers/towns.json')).json()).includes('zermatt')]; });
    assert(n[0] > 400 && n[1] === 0 && !n[2], n.join()); return n[0] + ' areas';
  });
  await check('links: the sources page inside, other sites in the browser over the app', async () => {
    await a.page.evaluate(() => { const l = document.createElement('a'); l.href = 'https://www.weather.gov/'; document.body.append(l); l.click(); const s = document.createElement('a'); s.href = 'downloads.html'; document.body.append(s); s.click(); });
    await wait(300); assert.deepStrictEqual(tel.calls.opened, ['https://www.weather.gov/', 'https://trailcheat.com/downloads.html']);
    await a.page.evaluate(() => { const s = document.createElement('a'); s.href = '/sources'; document.body.append(s); s.click(); });
    await a.page.waitForURL('**/sources/index.html'); assert.match(await a.page.title(), /Sources/);
    await a.page.click('a[href="/map"]'); await a.page.waitForURL('**/index.html'); await a.page.waitForFunction(() => window.BCM && window.BCM.held);
  });
  await a.context.close();
  }

  if (part === 'saved') {
  a = await open('', true);
  await a.page.evaluate(() => { localStorage.setItem('base', 'topo'); localStorage.setItem('test-marker', 'here'); });
  await wait(900); await a.context.close();

  // ---- Save, cut off in the middle, go on
  const start = async (p) => {
    await p.click('#tools-open'); await p.click('#tool-offline');
    await p.click('.offline-card button:text-matches("^3 ×")'); await p.click('.offline-card button:text-is("Topo")');
    await p.waitForFunction(() => !document.getElementById('offline-go').disabled);
  };
  a = await open('#at=44.8097,-118.4175', true); await roads(a.page);
  await check('the app is closed in the middle of a save', async () => {
    await start(a.page); await a.page.click('#offline-go');
    await a.page.waitForFunction(() => /\d+ of \d+ pictures/.test((document.getElementById('offline-step') || {}).textContent || ''), null, { timeout: 180000 });
    await wait(2500); const t = await a.page.textContent('#offline-step'); await a.context.close(); return t;
  });
  a = await open('', true);
  await check('it goes on where it stopped, and ends whole', async () => {
    await a.page.click('#tools-open'); await a.page.click('#tool-offline'); await a.page.click('.offline-card button:text-matches("^Saved areas")');
    await a.page.click('.offline-card button:text-is("Continue")');
    await a.page.waitForFunction(() => /Saved in full/.test(document.querySelector('.offline-card').textContent), null, { timeout: 300000 });
    return a.page.textContent('.offline-item');
  });
  await a.context.close();

  // ---- Browser storage wiped, no signal at all
  a = await open('', false);
  await check('storage wiped: what the visitor made is back', async () => { await a.page.waitForFunction(() => localStorage.getItem('test-marker') === 'here' && localStorage.getItem('app-kept')); });
  await a.page.waitForLoadState('load'); await a.page.waitForFunction(() => window.BCM && window.BCM.held);
  // The app reloads itself once after it put the kept things back: WebKit reports the requests that this cuts off. Anything else, or later, is a fault.
  await wait(500); const cut = a.seen.errors.splice(0);
  await check('putting them back breaks nothing but the page it leaves', async () => { assert.deepStrictEqual(cut.filter((e) => !/due to access control checks/.test(e)), []); return cut.length + ' requests cut off'; });
  await check('no signal: opens on the saved area with its roads and pictures', async () => {
    const n = await roads(a.page); await a.page.waitForFunction(() => window.BCM.map.areTilesLoaded()); await wait(2000);
    await a.page.screenshot({ path: out + '/no-signal.png' });
    const c = await a.page.evaluate(() => [window.BCM.map.getCenter().lng, window.BCM.map.getCenter().lat, document.querySelector('.offline-note').textContent]);
    assert(Math.abs(c[0] + 118.4175) < 0.05 && Math.abs(c[1] - 44.8097) < 0.05, c.join()); assert.match(c[2], /showing saved area/); assert.strictEqual(a.seen.through, 0);
    const pic = await a.page.evaluate(async () => { const z = 14, n = 2 ** z, x = Math.floor((-118.4175 + 180) / 360 * n), l = 44.8097 * Math.PI / 180, y = Math.floor((1 - Math.asinh(Math.tan(l)) / Math.PI) / 2 * n);
      const r = await fetch(window.BCM.topoTile().replace('{z}', z).replace('{x}', x).replace('{y}', y)); const i = await createImageBitmap(await r.blob()); return [r.status, i.width]; });
    assert.deepStrictEqual(pic, [200, 256]); return n + ' roads, ' + c[2];
  });
  await check('no signal: Search finds a town, and a trip gets its road file from the saved area', async () => {
    await a.page.click('#find-open'); await a.page.fill('#find-box', 'Sumpter'); await a.page.waitForFunction(() => /Sumpter/.test(document.getElementById('find-list').textContent));
    const legs = await a.page.evaluate(async () => { const areas = (await (await fetch('layers/areas.json')).json()).filter((x) => x.id === 'granite'), w = new Worker('js/plan-worker.js');
      return new Promise((y) => { w.onmessage = (m) => y(m.data); w.postMessage({ id: 1, areas, kind: 'car', day: '', straight: [], pts: [[-118.4175, 44.8097], [-118.35, 44.78]] }); setTimeout(() => y({ late: true }), 25000); }); });
    assert(legs.legs && legs.legs[0], JSON.stringify(legs).slice(0, 200)); return 'planner answered, leg ok: ' + legs.legs[0].ok;
  });
  await check('no signal: the round map while standing has pictures', async () => {
    const got = await a.page.evaluate(() => new Promise((y) => { const i = new Image(); i.onload = () => y(i.width); i.onerror = () => y(0); const z = 14, n = 2 ** z;
      window.TRAILCHEAT_APP.image(i, window.BCM.topoTile().replace('{z}', z).replace('{x}', Math.floor((-118.4175 + 180) / 360 * n)).replace('{y}', Math.floor((1 - Math.asinh(Math.tan(44.8097 * Math.PI / 180)) / Math.PI) / 2 * n))); }));
    assert.strictEqual(got, 256);
  });
  await check('no page errors without signal', async () => assert.deepStrictEqual(a.seen.errors, []));
  await check('deleting the last area leaves no files', async () => {
    await a.page.evaluate(() => document.getElementById('find-close').click());
    await a.page.click('#tools-open'); await a.page.click('#tool-offline'); await wait(500);
    await a.page.click('.offline-card button:text-matches("^Saved areas")'); await a.page.click('.offline-item button:text-is("Delete")'); await a.page.click('.offline-item button:text-matches("again")');
    await a.page.waitForFunction(() => /Nothing is saved/.test(document.querySelector('.offline-card').textContent)); await wait(500);
    assert.deepStrictEqual(fs.readdirSync(path.join(out, 'data', 'offline')), []);
  });
  await a.context.close();

  }

  // ---- Nothing saved, no signal: never just an empty map. And with signal the line stays away.
  if (part === 'nothing') {
  a = await open('', false);
  await check('no signal and nothing saved: says so', async () => { await a.page.waitForFunction(() => { const n = document.querySelector('.offline-note'); return n && !n.hidden && /no map is saved/.test(n.textContent); }); await a.page.screenshot({ path: out + '/nothing-saved.png' }); assert.deepStrictEqual(a.seen.errors, []); });
  await a.context.close();
  a = await open('', true); await roads(a.page); await wait(1500);
  await check('with signal and nothing saved: no such line', async () => assert.strictEqual(await a.page.evaluate(() => document.querySelector('.offline-note').hidden), true));
  await a.context.close();
  // What the native side must refuse: names that lead out of the folder of the saved areas. The same list is for the iPhone and Android code.
  await check('files outside the saved areas are refused', async () => {
    a = await open('', false);
    const got = await a.page.evaluate(async () => { const n = (m, o) => window.TRAILCHEAT_APP.native(m, o).then(() => 'let through', () => 'refused'), f = '0'.repeat(28), out = [];
      for (const c of ['../x', '..', '/etc', 'a/b', '', 'A b']) { out.push(await n('storeWrite', { cache: c, file: f, data: '', first: true }), await n('storeDrop', { cache: c }), await n('storeIndex', { cache: c, text: '' })); }
      for (const x of ['../../kept.json', 'index', '', f + '/..']) out.push(await n('storeWrite', { cache: 'bcm-meta', file: x, data: '', first: true }), await n('storeRemove', { cache: 'bcm-meta', file: x, line: '{}' }));
      return out; });
    assert.deepStrictEqual(got.filter((x) => x !== 'refused'), []); await a.context.close(); return got.length + ' tries';
  });
  }
  await browser.close(); tel.stop();
  console.log(failed ? failed + ' FAILED' : 'all passed'); process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
