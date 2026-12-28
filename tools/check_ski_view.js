// Does the first view of each 3D ski map show the whole ski area? Counts the lift bottoms and tops that ground hides, or that are off the picture.
// NODE_PATH=<folder with playwright> node tools/check_ski_view.js http://localhost:4600/ 375x667[,820x1180,...] [slug ...]     (no slug: every map in ski/)
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const base = process.argv[2], sizes = process.argv[3].split(',').map(s => s.split('x').map(Number)), ski = path.join(__dirname, '..', 'ski');
const slugs = process.argv.length > 4 ? process.argv.slice(4) : fs.readdirSync(ski).filter(d => fs.existsSync(path.join(ski, d, 'index.html')));
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=metal'].concat(process.env.RESOLVE ? ['--host-resolver-rules=' + process.env.RESOLVE] : []) });
  const todo = slugs.flatMap(s => sizes.map(z => [s, z])); let bad = 0;
  await Promise.all([0, 1, 2].map(async () => {
    while (todo.length) {
      const [s, [w, h]] = todo.shift(), p = await b.newPage({ viewport: { width: w, height: h } });
      try {
        await p.goto(base + 'ski/' + s, { timeout: 60000 });
        await p.waitForFunction(() => window.skiMap && skiMap.style && skiMap.getLayer('walls'), null, { timeout: 90000, polling: 250 }).catch(() => { throw new Error('no 3D layer within 90 s'); });
        await p.waitForFunction(() => !skiMap.isMoving() && skiMap.areTilesLoaded(), null, { timeout: 90000, polling: 250 }).catch(() => { throw new Error('3D is there, but pictures or movement did not end within 90 s'); });
        await p.waitForTimeout(1500);
        const r = await p.evaluate(async () => {
          const m = skiMap, t = m.transform, floor = (x, y) => m.terrain.getElevationForLngLatZoom({ lng: x, lat: y }, 14), cam = t.getCameraPosition(), box = m.getCanvas().getBoundingClientRect();
          const lifts = (await fetch(document.getElementById('map').dataset.base + 'data/lifts.geojson').then(r => r.json())).features, hidden = [], off = [], under = []; let n = 0;
          for (const f of lifts) for (const [q, k] of [[f.geometry.coordinates[0], 'bottom'], [f.geometry.coordinates.at(-1), 'top']]) {
            n++; const z = floor(q[0], q[1]) + 12, name = f.properties.name + ' ' + k; let covered = false;           // 12 m: about the height of a station and its sign
            for (let i = 1; i < 600 && !covered; i++) { const u = i / 600, g = floor(q[0] + (cam.lngLat.lng - q[0]) * u, q[1] + (cam.lngLat.lat - q[1]) * u); covered = g > z + (cam.altitude - z) * u; }
            if (covered) hidden.push(name);
            const at = m.project([q[0], q[1]]); if (at.x < 0 || at.y < 0 || at.x > box.width || at.y > box.height) off.push(name);
            else { const e = document.elementFromPoint(box.left + at.x, box.top + at.y); if (e && !e.contains(m.getCanvas()) && e !== m.getCanvas()) under.push(name); }
          }
          return { n, hidden, off, under, pitch: Math.round(m.getPitch()), turn: Math.round(m.getBearing()), zoom: +m.getZoom().toFixed(2) };
        });
        if (r.hidden.length || r.off.length || r.under.length) bad++;
        console.log(`${r.hidden.length || r.off.length || r.under.length ? 'LOOK' : 'ok  '} ${s} ${w}x${h}: ${r.hidden.length} of ${r.n} lift ends hidden, ${r.off.length} off the picture, ${r.under.length} under a button (tilt ${r.pitch}, turn ${r.turn}, zoom ${r.zoom}) ${[...r.hidden, ...r.off.map(x => x + ' (off)'), ...r.under.map(x => x + ' (button)')].join(', ')}`);
        if (process.env.SHOTS) await p.screenshot({ path: `${process.env.SHOTS}/${s}-${w}x${h}.png` });
      } catch (e) { bad++; // a browser that draws no frames never loads a map: that says nothing about the page
        const n = await p.evaluate(() => { window.__n = 0; (function f() { window.__n++; requestAnimationFrame(f); })(); return new Promise(r => setTimeout(() => r(window.__n), 2000)); }).catch(() => 'unknown');
        console.log(`FAIL ${s} ${w}x${h}: ${e.message.slice(0, 120)} (${n} frames drawn in 2 s)`); }
      await p.close();
    }
  }));
  console.log(bad ? bad + ' to look at' : 'all show the whole ski area'); await b.close(); process.exitCode = bad ? 1 : 0;
})();
