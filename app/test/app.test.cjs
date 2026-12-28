// The app's web side in WebKit, with a stand-in for the phone. Uses the real map servers, gently: one 3 x 3 mile topo save.
// PLAYWRIGHT=<folder of playwright> PLAYWRIGHT_BROWSERS_PATH=<browsers> node app/test/app.test.cjs
// Five parts that do not need each other, each with its own phone and files, run at the same time. One alone: app.test.cjs <online | saved | nothing | phone | cut>
const fs = require('fs'), path = require('path'), assert = require('assert');
const { webkit, devices } = require(process.env.PLAYWRIGHT || 'playwright');
const phone = require('./fake-phone.cjs');
const PARTS = ['online', 'saved', 'nothing', 'phone', 'cut'], part = process.argv[2];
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
// Waits until something is so, up to 15 seconds: a cloud machine is slow. The assert after it says what is wrong.
const until = async (f) => { for (let i = 0; i < 150; i++) { try { if (f()) return; } catch (e) { /* not yet */ } await wait(100); } };

(async () => {
  const tel = await phone.start(www, path.join(out, 'data')), browser = await webkit.launch();
  async function open(hash, signal, as) {
    const context = await browser.newContext({ ...devices['iPhone 13'], ...as, serviceWorkers: 'block' });
    tel.calls.signal = signal;
    const seen = { asked: [], errors: [], through: 0 };
    await tel.attach(context);
    await context.route((u) => u.origin !== tel.root, (r) => { seen.asked.push(r.request().url()); if (seen.signal) { seen.through++; return r.continue(); } return r.abort('internetdisconnected'); });
    seen.signal = signal;
    const page = await context.newPage(); page.setDefaultTimeout(30000);
    page.on('pageerror', (e) => seen.errors.push(e.message));
    page.on('console', (m) => { if (/Content.Security|Refused/i.test(m.text())) seen.errors.push(m.text().slice(0, 200)); });
    // A new page has no storage: the app puts back what the phone's file holds and loads itself again, once. Nothing may be asked before that second load.
    const kept = path.join(out, 'data', 'kept.json'), twice = !tel.calls.unread && fs.existsSync(kept) && Object.keys(JSON.parse(fs.readFileSync(kept, 'utf8'))).length > 0;
    await page.addInitScript(() => { window.second = !!localStorage.getItem('app-kept'); });
    await page.goto(tel.root + '/' + (hash || ''), { waitUntil: 'load' });
    await page.waitForFunction((two) => (window.second || !two) && window.BCM && window.BCM.map && window.BCM.held && document.readyState === 'complete', twice);
    return { context, page, seen };
  }
  // WebKit says "due to access control checks" of a request that was cut off with its page, too. So each such address is asked again: a server that lets the app in was only cut off.
  async function real(errors) {
    const bad = [];
    for (const e of errors) {
      const m = /(?:https?:)?\/{1,2}([\w.-]+(?::\d+)?\/[^\s'"]*)/.exec(e), u = m ? (m[1].startsWith('localhost') ? 'http://' : 'https://') + m[1] : '';      // WebKit writes "/trailcheat.com/..."
      if (!/due to access control checks/.test(e)) bad.push(e);
      else if (!u.startsWith(tel.root + '/')) {
        const r = u && await fetch(u, { headers: { Origin: tel.root }, signal: AbortSignal.timeout(20000) }).catch((x) => ({ headers: new Map(), status: x.message }));
        if (!r || !['*', tel.root].includes(r.headers.get('access-control-allow-origin'))) bad.push(e + ' (asked again: ' + (r ? r.status : 'no address') + ')');
      }
    }
    return bad;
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
  await check('3D at a ski resort: lifts, trees and buildings, by code from inside the app', async () => {
    const got = []; a.page.on('response', (r) => { if (/ski\//.test(r.url())) got.push(r.status() + ' ' + r.url()); });
    await a.page.click('#base-topo'); await a.page.evaluate(() => window.BCM.map.jumpTo({ center: [-116.09, 43.767], zoom: 14 })); await a.page.evaluate(() => document.querySelectorAll('.maplibregl-popup-close-button').forEach((b) => b.click())); await a.page.click('#view3d');
    await a.page.waitForFunction(() => window.BCM.map.getLayer('ski3d-lifts') && window.BCM.map.getSource('ski3d-built-bogus-basin') && window.BCM.ski3d && window.BCM.ski3d.drawn, null, { timeout: 90000 });
    await wait(4000); await a.page.screenshot({ path: out + '/ski-3d.png' });
    assert.deepStrictEqual(got.filter((x) => !x.startsWith('200')), []); assert.deepStrictEqual(got.filter((x) => /\.js/.test(x) && x.indexOf(tel.root) < 0), [], 'code from the network');
    assert(got.some((x) => x.includes(tel.root + '/ski/app/js/cable.js')), 'cable.js not from the app'); assert.deepStrictEqual(await real(a.seen.errors), []); return got.length + ' files';
  });
  await check('links: the sources page inside, other sites in the browser over the app', async () => {
    await a.page.evaluate(() => { const l = document.createElement('a'); l.href = 'https://www.weather.gov/'; document.body.append(l); l.click(); const s = document.createElement('a'); s.href = 'downloads.html'; document.body.append(s); s.click(); });
    await until(() => tel.calls.opened.length >= 2); assert.deepStrictEqual(tel.calls.opened, ['https://www.weather.gov/', 'https://trailcheat.com/downloads.html']);
    await a.page.evaluate(() => { const s = document.createElement('a'); s.href = '/sources'; document.body.append(s); s.click(); });
    await a.page.waitForURL('**/sources/index.html'); assert.match(await a.page.title(), /Sources/); const said = await a.page.evaluate(() => document.querySelector('main').innerText);
    assert(!/Planetary|OSIP|Ada County Highway|swisstopo|Ontario/.test(said), 'names a source the app does not use'); assert.match(said, /NAIP Plus/);
    await a.page.click('a[href="/map"]'); await a.page.waitForURL('**/index.html'); await a.page.waitForFunction(() => window.BCM && window.BCM.held);
  });
  await a.context.close();
  a = await open('#at=44.8097,-118.4175', true);
  await check("a slow answer to the phone's question: no complaint meanwhile", async () => {
    Object.assign(tel.geo, { answer: 'granted', slow: 34000 }); await a.page.waitForFunction(() => window.BCM.map.style._loaded); await a.page.click('#locate'); await wait(32500);
    assert.deepStrictEqual(await a.page.evaluate(() => [document.getElementById('toast').hidden || document.getElementById('toast').textContent, window.TRAILCHEAT_APP.asking()]), [true, true]);
    await wait(2500); assert.strictEqual(await a.page.evaluate(() => window.TRAILCHEAT_APP.asking()), true, 'time to look after a late answer'); await tel.send(a.page, 'position', { lat: 44.8097, lon: -118.4175, accuracy: 5, time: Date.now() }); await a.page.waitForFunction(() => /Following me/.test(document.getElementById('locate').textContent), null, { timeout: 8000 });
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
  await check('pictures went straight into their files, not through the page', async () => { assert(tel.calls.fetched > 50, 'only ' + tel.calls.fetched); assert(tel.calls.writes < tel.calls.fetched, tel.calls.writes + ' writes'); return tel.calls.fetched + ' pictures, ' + tel.calls.writes + ' other pieces'; });
  await a.context.close();

  // ---- Browser storage wiped, no signal at all
  a = await open('', false);
  await check('storage wiped: what the visitor made is back', async () => { await a.page.waitForFunction(() => localStorage.getItem('test-marker') === 'here' && localStorage.getItem('app-kept')); });
  await a.page.waitForLoadState('load'); await a.page.waitForFunction(() => window.BCM && window.BCM.held);
  // The app reloads itself once after it put the kept things back: WebKit reports the requests that this cuts off. Anything else, or later, is a fault.
  await wait(500); const cut = a.seen.errors.splice(0);
  await check('putting them back breaks nothing but the page it leaves', async () => { assert.deepStrictEqual(await real(cut), []); return cut.length + ' requests cut off'; });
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
  await check("no signal: a saved ski resort's files are found", async () => {
    const got = await a.page.evaluate(async () => { const at = new URL('ski/bogus-basin/data/trees.bin', location.href).href, c = await caches.open('bcm-layers');
      await c.put(at, new Response(new Blob([new Uint8Array([1, 0, 255, 7])]))); const r = await fetch(at), b = Array.from(new Uint8Array(await r.arrayBuffer())); await c.delete(at); return b; });
    assert.deepStrictEqual(got, [1, 0, 255, 7]);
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
  await check('no signal: Search still finds an airport from the list the app came with', async () => {
    a = await open('', false);
    const n = await a.page.evaluate(async () => { const d = await (await fetch('layers/airports/index.json')).json(); return (d.airports || []).length; }); await a.context.close(); assert(n > 20, n + ' airports'); return n + ' airports';
  });
  await check('files outside the saved areas are refused', async () => {
    a = await open('', false);
    const got = await a.page.evaluate(async () => { const n = (m, o) => window.TRAILCHEAT_APP.native(m, o).then(() => 'let through', () => 'refused'), f = '0'.repeat(28), out = [];
      for (const c of ['../x', '..', '/etc', 'a/b', '', 'A b']) { out.push(await n('storeWrite', { cache: c, file: f, data: '', first: true }), await n('storeDrop', { cache: c }), await n('storeIndex', { cache: c, text: '' })); }
      for (const x of ['../../kept.json', 'index', '', f + '/..']) out.push(await n('storeWrite', { cache: 'bcm-meta', file: x, data: '', first: true }), await n('storeRemove', { cache: 'bcm-meta', file: x, line: '{}' }));
      return out; });
    assert.deepStrictEqual(got.filter((x) => x !== 'refused'), []); await a.context.close(); return got.length + ' tries';
  });
  }
  // ---- Closed at the worst moment
  if (part === 'cut') {
  const get = (p) => p.evaluate(async () => { const c = await caches.open('bcm-meta'), r = await c.match('saved-areas'); return r ? r.text() : 'nothing'; });
  const put = (p, t) => p.evaluate(async (x) => { const c = await caches.open('bcm-meta'); return c.put('saved-areas', new Response(x)).then(() => 'saved', () => 'cut'); }, t);
  const dir = path.join(out, 'data', 'offline', 'bcm-meta'), again = async () => { await a.context.close(); a = await open('', false); };
  a = await open('', false);
  await check('closed while a newer copy takes the place of an older one: the older one still counts', async () => {
    assert.strictEqual(await put(a.page, '["one"]'), 'saved'); tel.calls.crash = true; assert.strictEqual(await put(a.page, '["one","two, longer"]'), 'cut'); tel.calls.crash = false;
    await again(); assert.strictEqual(await get(a.page), '["one"]'); assert.strictEqual(fs.readdirSync(dir).length, 2);
    assert.strictEqual(await put(a.page, '["one","two"]'), 'saved'); await again(); assert.strictEqual(await get(a.page), '["one","two"]'); assert.strictEqual(fs.readdirSync(dir).length, 2);
  });
  await check('half a line at the end of the list does not eat the next one', async () => {
    fs.appendFileSync(path.join(dir, 'index'), '{"u":"http://x/saved-ar'); await again(); assert.strictEqual(await get(a.page), '["one","two"]');
    await put(a.page, '["three"]'); await again(); assert.strictEqual(await get(a.page), '["three"]');
  });
  await check('what is written while the app is being left is in the file at once', async () => {
    await wait(700); await a.page.evaluate(() => { window.addEventListener('pagehide', () => localStorage.setItem('last-bit', 'here')); window.dispatchEvent(new Event('pagehide')); }); await wait(150);
    assert.strictEqual(JSON.parse(fs.readFileSync(path.join(out, 'data', 'kept.json'), 'utf8'))['last-bit'], 'here');
  });
  await check('a full phone: what was deleted does not come back, and it is said once', async () => {
    const kept = path.join(out, 'data', 'kept.json'), file = () => JSON.parse(fs.readFileSync(kept, 'utf8'));
    await a.page.evaluate(() => { localStorage.setItem('gone', 'marker'); localStorage.setItem('stays', '1'); }); await until(() => file().gone && file().stays); assert.strictEqual(file().gone, 'marker');
    await a.page.waitForFunction(() => window.BCM.map.style && window.BCM.map.style._loaded);
    tel.calls.keepFull = true; await a.page.evaluate(() => { localStorage.removeItem('gone'); localStorage.setItem('trip', 'new'); });
    await a.page.waitForFunction(() => /No room left on this phone: your last change/.test(document.body.innerText)); assert.strictEqual(file().gone, 'marker');
    tel.calls.keepFull = false; await a.page.reload(); await a.page.waitForFunction(() => window.BCM && window.BCM.map); await wait(700);      // opened again, nothing changed since
    assert.strictEqual(file().gone, undefined); assert.strictEqual(file().trip, 'new'); assert(!('app-owed' in file())); assert.strictEqual(await a.page.evaluate(() => localStorage.getItem('app-owed')), null);
  });
  await check('a kept file that cannot be read is never written over', async () => {
    const kept = path.join(out, 'data', 'kept.json'), was = fs.readFileSync(kept, 'utf8');
    tel.calls.unread = true; await a.page.evaluate(() => localStorage.clear()); await wait(700); fs.writeFileSync(kept, was);
    await again(); await a.page.evaluate(() => localStorage.setItem('new', '1')); await wait(900); assert.strictEqual(fs.readFileSync(kept, 'utf8'), was);
    tel.calls.unread = false; await again(); await a.page.waitForFunction(() => localStorage.getItem('last-bit') === 'here');
  });
  await check('the list of saved maps cannot be read: the map opens all the same, and nothing is lost', async () => {
    const list = fs.readFileSync(path.join(dir, 'index'), 'utf8');
    tel.calls.noDisk = true; await again(); await a.page.waitForFunction(() => window.BCM.map.style && window.BCM.map.style._loaded); await wait(500);      // no signal in this part, so no roads
    assert.strictEqual(fs.readFileSync(path.join(dir, 'index'), 'utf8'), list); assert.deepStrictEqual(await real(a.seen.errors.splice(0)), []);      // those were cut off with the page before
    await a.context.close(); a = await open('', true);                                    // the disk still fails, but there is signal: the map's pictures come from their servers
    assert.deepStrictEqual(await a.page.evaluate(() => Promise.all(['basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/10/368/175', 's3.amazonaws.com/elevation-tiles-prod/terrarium/10/175/368.png'].map((u) => fetch('https://' + u).then((r) => r.status, String)))), [200, 200]);
    tel.calls.noDisk = false; await again(); assert.strictEqual(await get(a.page), '["three"]');
  });
  await check('license texts open over the app, never instead of it', async () => {
    const url = a.page.url(), n = tel.calls.opened.length;
    await a.page.evaluate(() => { const l = document.createElement('a'); l.href = '/vendor/maplibre-gl/LICENSE.txt'; document.body.appendChild(l); l.click(); l.remove(); }); await until(() => tel.calls.opened.length > n);
    assert.strictEqual(a.page.url(), url); assert.deepStrictEqual(tel.calls.opened.slice(n), ['https://trailcheat.com/vendor/maplibre-gl/LICENSE.txt']);
    tel.calls.opened.length = n;
  });
  await check('a PDF map opens over the app, never instead of it', async () => {
    await a.page.evaluate(() => { const l = document.createElement('a'); l.href = 'https://github.com/peptoklife/trailcheat/releases/download/maps-v4/x.pdf'; l.download = ''; document.body.append(l); l.click(); }); await until(() => tel.calls.opened.length);
    assert.deepStrictEqual(tel.calls.opened, ['https://github.com/peptoklife/trailcheat/releases/download/maps-v4/x.pdf']); assert(a.page.url().startsWith(tel.root));
  });
  await a.context.close();
  }
  // ---- Location, the track, PDF maps and opened files: the phone's own parts
  if (part === 'phone') {
  const at = (n) => ({ lat: 44.8097 + n * 0.001, lon: -118.4175, accuracy: 5, altitude: 1400, time: Date.now() }), T = Math.floor(Date.now() / 1000);
  const point = (n) => tel.track.lines.push(`[-118.417500,${(44.8097 + n * 0.001).toFixed(6)},${T + n},1400]`);
  const says = (p, re) => p.waitForFunction((s) => new RegExp(s).test(document.body.innerText), re.source, { timeout: 15000 });
  tel.geo.answer = 'granted';
  a = await open('', true); await a.page.waitForFunction(() => window.BCM.map.style._loaded);
  await check('the app opens without a question for the location', async () => { await wait(1500); assert.strictEqual(tel.calls.asked, 0); assert.strictEqual(tel.geo.on, false); });
  await check('one question for the location, however many ask', async () => {
    const p = a.page.evaluate(() => Promise.all([1, 2, 3].map(() => new Promise((y, n) => navigator.geolocation.getCurrentPosition((g) => y(g.coords.latitude), (e) => n(new Error('code ' + e.code)), { timeout: 20000 })))));
    await until(() => tel.geo.on); assert.strictEqual(tel.geo.on, true); await tel.send(a.page, 'position', at(0)); assert.deepStrictEqual(await p, [44.8097, 44.8097, 44.8097]);
    assert.strictEqual(tel.calls.asked, 1); assert.strictEqual(await a.page.evaluate(async () => (await navigator.permissions.query({ name: 'geolocation' })).state), 'granted');
  });
  await check('location turned off in Settings while following: said once, and the phone stops looking', async () => {
    await a.page.evaluate(() => { window.codes = []; navigator.geolocation.watchPosition(() => window.codes.push(0), (e) => window.codes.push(e.code)); }); await until(() => tel.geo.on);
    await tel.send(a.page, 'position', at(1)); await tel.send(a.page, 'lost', {}); tel.geo.state = 'denied'; await tel.send(a.page, 'access', tel.access()); await tel.send(a.page, 'position', at(2)); await wait(300);
    await until(() => !tel.geo.on); assert.deepStrictEqual((await a.page.evaluate(() => window.codes)).slice(-3), [0, 2, 1]); assert.strictEqual(tel.geo.on, false);
  });
  await check('no message sends anybody to a browser', async () => {
    const shown = await a.page.evaluate(() => ['Location is blocked. Allow location for this site in your browser settings, then try again.', 'No location yet. Check that location is switched on for your browser, then try again.', 'Copied.'].map((t) => { window.BCM.toast(t, true); return document.getElementById('toast').textContent; }));
    assert.match(shown[0], /^Location is off for Trailcheat/); assert.match(shown[1], /^No location yet.*Settings/); assert.strictEqual(shown[2], 'Copied.');
    for (const f of fs.readdirSync(path.join(www, 'js'))) for (const m of fs.readFileSync(path.join(www, 'js', f), 'utf8').matchAll(/'([^'\n]*your browser[^'\n]*)'/g)) if (/ocation/.test(m[1])) assert.doesNotMatch(await a.page.evaluate((t) => window.TRAILCHEAT_APP.words(t), m[1]), /browser|this site/, f);
  });
  await check('the first recording is explained first, and Cancel starts nothing', async () => {
    await a.page.click('#tools-open'); await a.page.click('#tool-track'); await a.page.waitForSelector('.app-ask[open]'); await a.page.screenshot({ path: out + '/record.png' }); assert.match(await a.page.textContent('.app-ask'), /even with the screen off/);
    for (const b of await a.page.locator('.app-ask button').all()) assert((await b.boundingBox()).height >= 44); await a.page.click('.app-ask button[value=no]'); await wait(300); assert.strictEqual(tel.track.on, false); assert.strictEqual(await a.page.locator('.app-ask').count(), 0);
  });
  await check('recording without permission says how to allow it', async () => { await a.page.click('#tools-open'); await a.page.click('#tool-track'); await a.page.click('.app-ask button[value=yes]'); await says(a.page, /Location is off for Trailcheat/); assert.strictEqual(tel.track.on, false); });
  await check('approximate location: no track, and it says why', async () => { Object.assign(tel.geo, { state: 'granted', precise: false }); await a.page.click('#tools-open'); await a.page.click('#tool-track'); await says(a.page, /needs your exact location/); tel.geo.precise = true; });
  await check('the phone records, the page shows it', async () => {
    await a.page.click('#tools-open'); await a.page.click('#tool-track'); await says(a.page, /goes on with the screen locked/);
    for (let n = 0; n < 4; n++) { point(n); if (n % 2) await tel.send(a.page, 'track', tel.state()); } await says(a.page, /4 points/); assert.strictEqual(await a.page.textContent('#track-stop'), 'Stop');
  });
  await check('the system throws the page away in the middle: nothing lost, nothing twice', async () => {
    point(4); point(5); await a.page.reload(); await a.page.waitForFunction(() => window.BCM && window.BCM.held); await says(a.page, /Recording: .* 6 points/);
    point(6); await Promise.all([1, 2, 3].map(() => tel.send(a.page, 'track', tel.state()))); await says(a.page, /7 points/); await wait(300); assert.match(await a.page.textContent('#track-out'), /, 7 points/);
    assert.strictEqual(await a.page.evaluate(() => window.BCM.lines.track()[0].length), 7);
  });
  await check('stop, and go on in a new piece', async () => {
    await a.page.click('#track-stop'); await says(a.page, /Track saved on this device/); assert.strictEqual(tel.track.end, 'user'); await a.page.click('#track-stop'); await says(a.page, /Recording:/); point(20); point(21); await tel.send(a.page, 'track', tel.state());
    await says(a.page, /9 points/); assert.deepStrictEqual(await a.page.evaluate(() => window.BCM.lines.track().map((s) => s.length)), [7, 2]);
  });
  await check('app closed while recording: said once, and the track is kept', async () => {
    tel.end('closed'); await a.page.reload(); await a.page.waitForFunction(() => window.BCM && window.BCM.held); await says(a.page, /ended when the app was closed/); await says(a.page, /9 points/); await a.page.screenshot({ path: out + '/ended.png' });
    await wait(500); await a.page.reload(); await a.page.waitForFunction(() => window.BCM && window.BCM.held); await says(a.page, /9 points/); assert(!/ended when the app was closed/.test(await a.page.evaluate(() => document.body.innerText)));
  });
  await check('delete that fails is said, and one during a slow reading leaves nothing behind', async () => {
    const twice = () => a.page.evaluate(() => { const b = document.getElementById('track-delete'); b.click(); b.click(); });
    tel.calls.noClear = true; await twice(); await says(a.page, /The track could not be deleted/); assert(tel.track.lines.length > 0); tel.calls.noClear = false;
    let go; tel.calls.slowRead = new Promise((y) => { go = y; }); point(30); point(31); await tel.send(a.page, 'track', {}); await wait(200); await twice(); await wait(300); go(); tel.calls.slowRead = null;
    await a.page.waitForFunction(() => document.getElementById('track-bar').hidden); await until(() => !tel.track.lines.length); assert.strictEqual(tel.track.lines.length, 0);
    assert.deepStrictEqual(await a.page.evaluate(() => [document.getElementById('track-bar').hidden, window.BCM.lines.track().length]), [true, 0]);
    tel.track.lines.push(`{"s":${T}}`); point(1); point(2); await tel.send(a.page, 'track', {}); await a.page.waitForFunction(() => !document.getElementById('track-bar').hidden);      // a track again, for the next check
  });
  await check('delete takes the track off the phone', async () => { await a.page.click('#track-delete'); await a.page.click('#track-delete'); await a.page.waitForFunction(() => document.getElementById('track-bar').hidden); assert.strictEqual(tel.track.lines.length, 0); });
  await check('PDF maps opens the phone\'s own viewer; the button is big enough', async () => {
    await a.page.click('#tools-open'); const b = await a.page.locator('#tool-pdf').boundingBox(); assert(b.height >= 44, b.height + ' px'); await a.page.screenshot({ path: out + '/tools.png' }); await a.page.click('#tool-pdf'); await wait(200); assert.strictEqual(tel.calls.sheets, 1); await a.page.keyboard.press('Escape');
  });
  await check('a GPX file from Mail shows; one that is too big says so', async () => {
    await tel.send(a.page, 'file', { name: 'ride.gpx', text: '<gpx><trk><trkseg><trkpt lat="44.8" lon="-118.4"/><trkpt lat="44.81" lon="-118.41"/></trkseg></trk></gpx>' }); await says(a.page, /Showing ride.gpx/); assert.strictEqual(await a.page.evaluate(() => window.BCM.lines.gpx().length), 1);
    await tel.send(a.page, 'file', { name: 'big.gpx', problem: 'big' }); await says(a.page, /over 20 MB/);
  });
  await check('the status bar height comes late: the buttons still sit under the top bar', async () => {
    const at = () => a.page.evaluate(() => [document.documentElement.style.getPropertyValue('--end'), document.getElementById('base').getBoundingClientRect().top, document.querySelector('#tools-open').getBoundingClientRect().bottom]);
    const was = await at(); await a.page.addStyleTag({ content: ':root { --inset: 59px !important } #app-inset { height: 59px !important }' }); await wait(400);
    const now = await at(); assert(parseFloat(now[0]) >= parseFloat(was[0]) + 58 && now[1] > now[2], JSON.stringify([was, now])); await a.page.reload(); await a.page.waitForFunction(() => window.BCM && window.BCM.held);
  });
  await check('the screen stays on only while something holds it', async () => {
    const got = await a.page.evaluate(async () => { window.l1 = await navigator.wakeLock.request('screen'); window.l2 = await navigator.wakeLock.request('screen'); await window.l1.release(); await window.l1.release(); return window.l2.released; }); assert.strictEqual(got, false); assert.strictEqual(tel.calls.awake, true);
    await a.page.evaluate(() => window.l2.release()); assert.strictEqual(tel.calls.awake, false);
  });
  await check('no page errors', async () => assert.deepStrictEqual(await real(a.seen.errors), []));
  await a.context.close();
  for (const [w, h] of [[820, 1180], [1180, 820]]) await check('iPad ' + w + ' x ' + h, async () => {
    a = await open('#at=44.8097,-118.4175', true, { viewport: { width: w, height: h }, userAgent: devices['iPad Pro 11'].userAgent }); await roads(a.page); await a.page.click('#tools-open'); await wait(1500); await a.page.screenshot({ path: `${out}/ipad-${w}.png` });
    const b = await a.page.locator('#tool-pdf').boundingBox(); assert(b && b.x >= 0 && b.x + b.width <= w && b.height >= 44, JSON.stringify(b)); await a.context.close();
  });
  }
  await browser.close(); tel.stop();
  console.log(failed ? failed + ' FAILED' : 'all passed'); process.exit(failed ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
