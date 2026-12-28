// The website must not notice the app: the same page with the js files of another commit (default origin/main) and with these, side by side.
// PLAYWRIGHT=<folder of playwright> node app/test/site.test.cjs [commit]
const fs = require('fs'), http = require('http'), path = require('path'), assert = require('assert'), { execFileSync } = require('child_process');
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright');
const SITE = path.join(__dirname, '..', '..'), WITH = process.argv[2] || 'origin/main';
const TYPES = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png' };
const git = (...a) => execFileSync('git', ['-C', SITE, ...a], { maxBuffer: 1e8 });
const changed = String(git('diff', '--name-only', WITH, '--', 'js', 'css', 'map.html', 'sw.js')).split('\n').filter(Boolean);
const old = Object.fromEntries(changed.map((f) => { try { return ['/' + f, git('show', WITH + ':' + f)]; } catch (e) { return ['/' + f, null]; } }));
function serve(before) {
  const s = http.createServer((q, r) => {
    let p = decodeURIComponent(q.url.split('?')[0]); if (p === '/map') p = '/map.html';
    const send = (e, b) => { if (e || !b) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYPES[path.extname(p).slice(1)] || 'application/octet-stream' }); r.end(b); };
    if (before && p in old) return send(null, old[p]);
    const f = path.join(SITE, p); if (!f.startsWith(SITE + path.sep)) return send(true);
    fs.readFile(f, send);
  });
  return new Promise((y) => s.listen(0, '127.0.0.1', () => y(s)));
}
async function look(browser, before) {
  const s = await serve(before), root = 'http://localhost:' + s.address().port, context = await browser.newContext({ viewport: { width: 375, height: 812 }, hasTouch: true, isMobile: true, permissions: ['geolocation'], geolocation: { latitude: 44.8097, longitude: -118.4175, accuracy: 5 } });
  const page = await context.newPage(), errors = [], hosts = new Set(); page.setDefaultTimeout(30000);
  page.on('pageerror', (e) => errors.push(e.message)); page.on('request', (r) => { const u = new URL(r.url()); if (/^http/.test(u.protocol) && u.origin !== root) hosts.add(u.hostname); });
  await page.goto(root + '/map#at=44.8097,-118.4175', { waitUntil: 'domcontentloaded' }); await page.waitForFunction(() => window.BCM && window.BCM.map && window.BCM.held && (window.BCM.held('roads_added') || []).length > 100);
  await page.click('#base-sat'); await page.waitForTimeout(4000);
  const sources = await page.evaluate(() => { const o = window.BCM.map.getStyle().sources; return Object.fromEntries(Object.keys(o).filter((k) => o[k].type === 'raster').map((k) => [k, o[k]])); });
  await page.evaluate(() => window.BCM.map.jumpTo({ center: [-116.2, 43.61], zoom: 17.5 })); await page.waitForTimeout(4000);
  await page.click('#tools-open'); await page.click('#tool-offline'); await page.waitForFunction(() => !document.getElementById('offline-go').disabled);
  const card = await page.textContent('.offline-card'), app = await page.evaluate(() => typeof window.TRAILCHEAT_APP), note = await page.evaluate(() => { const n = document.querySelector('.offline-note'); return n ? n.hidden : 'none'; });
  // The website's own recorder: start, three places, a wait for the clock, stop, still there after a new load, delete
  await page.click('#offline-card-close, .offline-card button[aria-label="Close"], .offline-card .close').catch(() => page.keyboard.press('Escape'));
  const track = [], say = async () => track.push(await page.evaluate(() => [document.getElementById('track-bar').hidden, document.getElementById('track-out').textContent, document.getElementById('track-stop').textContent, /^\d+:\d\d$/.test(document.getElementById('track-stop').dataset.elapsed || ''), window.BCM.lines.track().map((l) => l.length), !!localStorage.getItem('track')]));
  await page.evaluate(() => document.getElementById('tool-track').click()); await page.waitForTimeout(700);
  for (const n of [1, 2]) { await context.setGeolocation({ latitude: 44.8097 + n * 0.001, longitude: -118.4175, accuracy: 5 }); await page.waitForTimeout(700); }
  await say(); await page.evaluate(() => document.getElementById('track-stop').click()); await say();
  await page.reload({ waitUntil: 'domcontentloaded' }); await page.waitForFunction(() => window.BCM && window.BCM.held); await say();
  await page.evaluate(() => { const b = document.getElementById('track-delete'); b.click(); b.click(); }); await say();
  const at = (x) => JSON.parse(JSON.stringify(x).split(root).join('SITE'));
  await context.close(); s.close();
  return at({ sources, card: card.replace(/\d+(\.\d+)? (MB|GB)/g, 'N'), app, note, track, errors, hosts: [...hosts].sort() });
}
(async () => {
  const browser = await chromium.launch(), [was, now] = await Promise.all([look(browser, true), look(browser, false)]); await browser.close();
  let failed = 0;
  console.log('files that differ from ' + WITH + ': ' + changed.join(', '));
  for (const k of Object.keys(was)) { try { assert.deepStrictEqual(now[k], was[k]); console.log('same ' + k); } catch (e) { failed++; console.log('DIFFERENT ' + k + '\n' + e.message.slice(0, 900)); } }
  assert.deepStrictEqual(now.track[0][4], [3]); console.log('track: ' + now.track.map((x) => x[1]).join(' | '));
  console.log('errors:', now.errors.length, 'hosts:', now.hosts.join(' ')); process.exit(failed || now.errors.length || now.app !== 'undefined' ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
