// NODE_PATH=<folder with playwright> node tools/check_area_cells.js http://localhost:4390/
// Serve the generated cells and the layer files at their normal addresses.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const base = process.argv[2];
const sizes = [[375, 812], [820, 1180], [1180, 820], [1440, 900]];

// Most layers live in the site's own storage: only the other servers are shut out.
const ownStorageOnly = route => route.request().url().startsWith('https://files.trailcheat.com/') ? route.continue() : route.abort();

async function open(browser, width, height) {
  const page = await browser.newPage({ viewport: { width, height }, serviceWorkers: 'block' });
  await page.route('https://**/*', ownStorageOnly);
  await page.goto(new URL('map.html', base).href);
  await page.waitForFunction(() => window.mapStart?.cells && window.BCM?.held('roads_added')?.length);
  return page;
}

async function retry(browser, width, height) {
  const page = await open(browser, width, height);
  let failed = true, full = 0;
  await page.route('**/layers/area-cells/*.json', async route => {
    if (!failed) return route.continue();
    // Leave this request unanswered until the browser cancels it.
    await page.waitForEvent('requestfailed', { predicate: r => r === route.request() }).catch(() => {});
    await route.abort().catch(() => {});
  });
  await page.route('**/layers/areas.json', route => {
    full++;
    return route.fulfill({ status: 503 });
  });
  await page.evaluate(() => BCM.map.jumpTo({ center: [-116.2, 43.6], zoom: 14 }));
  const line = page.locator('#road-status');
  await page.waitForFunction(() => {
    const status = document.querySelector('#road-status');
    return !status.hidden && status.textContent.includes('Loading');
  });
  const button = line.getByRole('button', { name: 'Try again' });
  await button.waitFor({ timeout: 22000 });
  assert.match(await line.innerText(), /did not load/);
  assert.equal(full, 1);
  assert((await button.boundingBox()).height >= 44);
  failed = false;
  await button.click();
  await page.waitForFunction(() => BCM.loaded('roads_added', { lng: -116.2, lat: 43.6 }) &&
    document.querySelector('.area').innerText.includes('Boise'));
  assert.equal(full, 1);
  await page.close();
}

async function slowDirectory(browser) {
  const page = await browser.newPage({ viewport: { width: 375, height: 812 }, serviceWorkers: 'block' });
  await page.route('https://**/*', ownStorageOnly);
  let calls = 0;
  await page.route('**/layers/areas.json', async route => {
    calls++;
    await new Promise(resolve => setTimeout(resolve, 15000));
    await route.continue();
  });
  await page.goto(new URL('map.html#go=boise', base).href);
  await page.waitForFunction(() => document.querySelector('.area')?.innerText.includes('Boise') &&
    BCM.held('roads_added')?.length, null, { timeout: 35000 });
  assert.equal(calls, 1);
  await page.close();
}

async function savedCopy(browser) {
  const page = await browser.newPage({ viewport: { width: 375, height: 812 } });
  await page.route('https://**/*', ownStorageOnly);
  await page.goto(new URL('map.html', base).href);
  await page.waitForFunction(() => window.BCM?.held('roads_added')?.length);
  await page.evaluate(async () => {
    const site = await caches.open('bcm-site-1'), layers = await caches.open('bcm-layers');
    await site.addAll(['map.html', ...Array.from(document.querySelectorAll('script[src],link[rel=stylesheet]'), el => el.src || el.href)]);
    await site.put('copy-is-whole', new Response('yes'));
    await layers.addAll(['layers/areas.json', 'layers/granite/roads_added.json']);
    await navigator.serviceWorker.register('sw.js');
    await navigator.serviceWorker.ready;
  });
  await page.waitForFunction(() => navigator.serviceWorker.controller);
  await page.context().setOffline(true);
  await page.goto(new URL('map.html#go=granite', base).href);
  await page.waitForFunction(() => window.BCM?.held('roads_added')?.length &&
    BCM.map.queryRenderedFeatures({ layers: ['roads-solid', 'roads-main'] }).length);
  assert(await page.evaluate(() => !navigator.onLine && !!navigator.serviceWorker.controller));
  await page.close();
}

async function border(browser, width, height) {
  const page = await open(browser, width, height);
  let requests = 0;
  page.on('request', r => {
    if (/\/grantspass\/(?:[a-f0-9]+\/)?roads_added(?:\.pack)?\.json$/.test(r.url())) requests++;
  });
  const pan = lng => page.evaluate(x => BCM.map.jumpTo({ center: [x, 42.42], zoom: 15 }), lng);
  await pan(-123.004);
  await page.waitForFunction(() => document.querySelector('.area').innerText.includes('Grants Pass') &&
    BCM.loaded('roads_added', { lng: -123.004, lat: 42.42 }));
  assert.equal(requests, 1);
  await pan(-122.987);
  await page.waitForFunction(() => document.querySelector('.area').innerText.includes('Medford') &&
    BCM.loaded('roads_added', { lng: -122.987, lat: 42.42 }));
  await page.route('**/grantspass/**', route => route.abort());
  await pan(-123.004);
  assert(await page.evaluate(() => BCM.loaded('roads_added', { lng: -123.004, lat: 42.42 })));
  assert.equal(requests, 1);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=metal'] });
  try {
    await slowDirectory(browser);
    console.log('15-second directory passed');
    await savedCopy(browser);
    console.log('saved directory through the offline worker passed');
    for (const [width, height] of sizes) {
      await retry(browser, width, height);
      await border(browser, width, height);
      console.log(width, height, 'cell timeout, retry and short offline pan passed');
    }
  } finally {
    await browser.close();
  }
})();
