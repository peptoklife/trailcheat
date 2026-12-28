// NODE_PATH=<folder with playwright> node tools/check_map_taps.js http://localhost:4390/
// The map needs the Boise layers and the normal terrain tiles for the tilted view.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const sizes = [[375, 812], [820, 1180], [1024, 768], [1180, 820], [1440, 900]];

async function tap(page, width, height, tilted) {
  await page.evaluate(() => {
    const button = document.querySelector('.maplibregl-compact-show .maplibregl-ctrl-attrib-button');
    if (button) button.click();
  });
  const x = width === 1024 ? 560 : Math.round(width * 0.55);
  const y = await page.evaluate(([x, lower]) => {
    const canvas = BCM.map.getCanvas();
    for (let at = lower; at > innerHeight / 2; at -= 12) {
      if (document.elementFromPoint(x, at) === canvas) return at;
    }
    throw new Error('No exposed map near the bottom');
  }, [x, height - 93]);
  await page.mouse.click(x, y);
  await page.waitForSelector('#spot-title', { state: 'attached' });
  await page.waitForFunction(() => !BCM.map.isMoving());
  const rect = await page.evaluate(() => {
    const title = document.querySelector('#spot-title');
    const header = document.querySelector('#fresh').getBoundingClientRect();
    const card = title.closest('.spot-menu').getBoundingClientRect();
    const head = title.getBoundingClientRect();
    return { top: card.top, title: head.top, bottom: head.bottom, header: header.bottom, pitch: BCM.map.getPitch() };
  });
  assert.equal(rect.pitch > 40, tilted);
  assert(rect.top >= rect.header && rect.title >= rect.header && rect.bottom <= height, JSON.stringify(rect));
  console.log(width, height, tilted ? '3D' : 'flat', rect);
  await page.keyboard.press('Escape');
  await page.waitForSelector('.spot-menu', { state: 'detached' });
}

(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=metal'] });
  try {
    for (const [width, height] of sizes) {
      const page = await browser.newPage({ viewport: { width, height }, serviceWorkers: 'block' });
      await page.goto(new URL('map.html#go=boise', process.argv[2]).href);
      await page.waitForFunction(() => window.BCM?.map?.getLayer('roads-solid') &&
        document.querySelector('.area').innerText.includes('Boise'));
      const center = () => page.evaluate(() => BCM.map.jumpTo({ center: [-116.2, 43.65], zoom: 13 }));
      await center();
      await page.waitForFunction(() => BCM.held('roads_added')?.length);
      await tap(page, width, height, false);
      await center();
      await page.evaluate(() => document.querySelector('#view3d').click());
      await page.waitForFunction(() => BCM.map.getPitch() > 40 && !BCM.map.isMoving());
      await tap(page, width, height, true);
      await page.close();
    }
  } finally {
    await browser.close();
  }
})();
