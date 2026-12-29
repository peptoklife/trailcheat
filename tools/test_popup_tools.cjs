// One of the scripts that map.html loads late (type "application/x-trailcheat-tool") does not come while a popup is open: the page must live, the popup must stay, and the buttons
// of the others must be there. In a browser, for each script in turn: PLAYWRIGHT=<its folder> node tools/test_popup_tools.cjs <url>/
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright'), fs = require('fs'), path = require('path');
const url = process.argv[2], AT = '39.0600,-106.5600', sleep = ms => new Promise(r => setTimeout(r, ms));
const late = [...fs.readFileSync(path.join(__dirname, '..', 'map.html'), 'utf8').matchAll(/<script type="application\/x-trailcheat-tool" src="([^"]+)"/g)].map(m => m[1]);
let bad = 0;
const ok = (what, yes, got) => { if (!yes) bad++; console.log(yes ? 'ok  ' : 'BAD ', what, yes ? '' : JSON.stringify(got)); };
const orHang = (p, f) => Promise.race([p.evaluate(f).catch(e => String(e)), sleep(4000).then(() => 'the page hangs')]);
(async () => {
  if (!late.length) throw new Error('map.html names no late scripts');
  for (const lost of late.concat('')) {
    const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=metal'] }), c = await b.newContext({ viewport: { width: 375, height: 812 }, serviceWorkers: 'block' }), p = await c.newPage(), errs = [];
    // js/around.js is only the dial of js/stand.js: without that it stops by itself
    p.on('pageerror', e => { if (lost !== 'js/stand.js' || !/around\.js/.test(e.stack)) errs.push(e.message); });
    // Late enough that the popup is open by then
    await c.route(u => late.some(s => u.pathname.endsWith('/' + s)), async r => { await sleep(2500); return lost && new URL(r.request().url()).pathname.endsWith('/' + lost) ? r.fulfill({ status: 503, body: '' }) : r.continue(); });
    await p.addInitScript(() => {
      window.popups = 0;
      new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(n => { if (n.classList && n.classList.contains('spot-menu')) popups++; }))).observe(document, { childList: true, subtree: true });
    });
    p.goto(url + 'map#at=' + AT).catch(() => {});
    await sleep(9000);
    const look = () => orHang(p, () => ({ popups, open: document.querySelectorAll('.spot-menu').length, ready: BCM.toolsReady, buttons: [...document.querySelectorAll('.spot-menu [data-icon]')].map(x => x.dataset.icon) }));
    let s = await look(), name = lost || 'none';
    ok(name + ' missing: the page lives, one popup, written at most a few times', s.open === 1 && s.popups <= 5 && s.ready === !lost, s);
    // Every script brings its own buttons: weather.js the weather, sun.js the sun. The sun needs js/heights.js. Those of the scripts that came must be there
    if (s.buttons) ok(name + ' missing: the buttons of the others are there', (lost === 'js/weather.js' || s.buttons.includes('weather')) && (lost === 'js/sun.js' || lost === 'js/heights.js' || s.buttons.includes('sun')), s.buttons);
    if (s.open) {                       // and a popup opened after the failure
      await orHang(p, () => { popups = 0; document.querySelector('.spot-menu .maplibregl-popup-close-button').click(); });
      await Promise.race([p.mouse.click(200, 330, { button: 'right' }), sleep(4000)]);
      await sleep(2500);
      s = await look();
      ok(name + ' missing: a popup opened afterwards rests too', s.open === 1 && s.popups <= 3, s);
    }
    ok(name + ' missing: no errors in the page', !errs.length, errs);
    await Promise.race([b.close(), sleep(5000)]);
  }
  console.log(bad ? 'BAD ' + bad : 'POPUP AND LATE SCRIPTS OK');
  process.exit(bad ? 1 : 0);
})();
