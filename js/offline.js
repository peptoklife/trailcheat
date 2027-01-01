/* Trailcheat: save a piece of the live map in this browser, so the map, its layers and the 3D view open there
   with no signal. Nothing is asked for until the visitor taps Save, and everything stays on the device.

   Saved: USGS topo, USGS imagery, the 3D heights, the layer files and the site's own files. NOT saved: the sharper Oregon
   (OSIP) photo, whose service states no license and has tile export switched off, and USGS NAIP Plus, whose
   server makes each picture on request and refuses bursts. sw.js serves the saved copy; the cache names are listed there. */
(function () {
  'use strict';
  var B = window.BCM, tools = document.querySelector('.tools-body'), corridor = window.TripCorridor;
  if (!B || !B.map || !tools) return;
  var map = B.map;
  function $(id) { return document.getElementById(id); }

  // ---- Limits, so that saving never floods the public servers
  var SIZES = [3, 6, 12];            // miles on a side: the sizes of the PDF sheets
  var FINEST = 16;                   // the finest zoom USGS publishes for both base maps (about 5.5 ft a dot here)
  var MOST_PICTURES = 6500;          // one area; 12 x 12 miles of both maps is about 6,000
  var MOST_AREAS = 5;
  // How far past the box, in km, each wider view reaches: the far hills for "Stand here and look around" (js/stand.js).
  var REACH = { 9: 80, 10: 56, 11: 28, 12: 12 };
  var AT_ONCE = 4, GAP = 40;         // 4 requests at a time, and never more than 25 a second
  var TRIES = 4, GIVE_UP = 25;       // tries for one file; failures in a row before stopping altogether
  // Measured 26 Dec 2026 on two saves, in KB a picture: zoom 7 to 13, 14 and 15, 16. Only used for the estimate.
  var KB = { topo: [26, 19, 12], sat: [21, 27, 29], dem: [103] };
  // MB of one layer file, and of the site's own files, for when layers/sizes.json does not say. On the high side on purpose.
  var GUESS = { names: 5.5, towns: 0.6, roads_added: 8, tax_lots: 5, creeks: 3, other: 0.4 }, SITE_MB = 2.5;

  var ROOT = new URL('.', window.location.href).href;
  var OURS = { 'X-BCM-Save': '1' };  // tells sw.js to stay out of the way; only ever sent to this site
  var FONT = 'vendor/fonts/Noto%20Sans%20Regular/0-255.pbf';
  var CAN = 'serviceWorker' in navigator && 'caches' in window && window.isSecureContext;

  // ---- The list of saved areas. Kept beside the pictures, so the browser clears both or neither.
  var list = [], layersAt = 0;
  // Leave space for the final progress record even when a picture or layer
  // fills the cache. Release it before writing the result, including on error.
  var reserve = ROOT + 'saving-room';
  async function readList() {
    if (!(await caches.has('bcm-meta'))) return;
    var r = await (await caches.open('bcm-meta')).match(ROOT + 'saved-areas');
    if (!r) return;
    var d = await r.json();
    list = d.areas || []; layersAt = d.layersAt || 0;
  }
  async function writeList() {
    await (await caches.open('bcm-meta')).put(ROOT + 'saved-areas', new Response(JSON.stringify({ areas: list, layersAt: layersAt })));
  }

  // ---- What an area needs
  function boxOf(c, miles) {
    var lat = miles * 1609.344 / 2 / 111132, lng = miles * 1609.344 / 2 / (111320 * Math.cos(c.lat * Math.PI / 180));
    return [c.lng - lng, c.lat - lat, c.lng + lng, c.lat + lat];
  }
  function tileX(lng, z) { return Math.floor((lng + 180) / 360 * Math.pow(2, z)); }
  function tileY(lat, z) { return Math.floor((1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * Math.pow(2, z)); }
  // The addresses must be letter for letter what the map asks for, so they come from the map itself.
  function template(kind) {
    return kind === 'dem' ? B.view3d.heights : map.getStyle().sources[kind === 'sat' ? 'satquick' : 'topo'].tiles[0];
  }
  function pictures(box, bases) {
    var out = [];
    // The round map in Look around always uses topo. For satellite-only
    // saves cover the square and its immediate edge, without the wider views.
    var roundOnly = bases.indexOf('topo') < 0;
    var kinds = roundOnly ? bases.concat('topo', 'dem') : bases.concat('dem');
    kinds.forEach(function (kind) {
      var round = roundOnly && kind === 'topo';
      var t = template(kind), last = kind === 'dem' ? 13 : FINEST;
      for (var z = round ? 8 : 7; z <= last; z++) {
        var ring = round || z <= 12 ? 1 : 0;       // wider views a little past the edge, so the map does not stop dead there
        var up = round ? 0 : (REACH[z] || 0) / 111.132, side = up / Math.cos(box[1] * Math.PI / 180);
        var x0 = Math.min(tileX(box[0], z) - ring, tileX(box[0] - side, z)), x1 = Math.max(tileX(box[2], z) + ring, tileX(box[2] + side, z));
        var y0 = Math.min(tileY(box[3], z) - ring, tileY(box[3] + up, z)), y1 = Math.max(tileY(box[1], z) + ring, tileY(box[1] - up, z));
        for (var x = x0; x <= x1; x++)
          for (var y = y0; y <= y1; y++)
            out.push({ z: z, kind: kind, url: t.replace('{z}', z).replace('{x}', x).replace('{y}', y) });
      }
    });
    return out.sort(function (a, b) { return a.z - b.z; });      // wide views first: a part-saved area is still a map
  }
  var AREAS = null, AIRPORTS = 'layers/airports/index.json';
  var tripBands = new WeakMap();
  function tripBand(rec) {
    if (!tripBands.has(rec)) tripBands.set(rec, corridor.band(rec.line));
    return tripBands.get(rec);
  }
  function picturesFor(rec) {
    return rec.trip ? corridor.pictures(tripBand(rec), rec.zoom, MOST_PICTURES, template, tileX, tileY, REACH) : pictures(rec.box, rec.bases);
  }
  function contains(rec, box) {
    return rec.trip ? corridor.covers(tripBand(rec), box) :
      rec.box[0] <= box[2] && rec.box[2] >= box[0] && rec.box[1] <= box[3] && rec.box[3] >= box[1];
  }
  var directoryPending = null;
  function areas() {
    if (AREAS) return Promise.resolve(AREAS);
    if (!directoryPending) directoryPending = readAreas().finally(function () { directoryPending = null; });
    return directoryPending;
  }
  async function readAreas() {
    // A save always needs the whole list, including areas beyond this view.
    var got = await B.readJSON('layers/areas.json');
    if (!Array.isArray(got)) throw new Error('areas');
    // A save without the airport list could silently miss a terminal.
    var a = (await B.readJSON(AIRPORTS)).airports;
    if (!Array.isArray(a)) throw new Error('airports');
    airports = a;
    AREAS = got;
    return AREAS;
  }
  var indexes = new WeakMap();
  function gridFor(all) {
    if (!indexes.has(all)) indexes.set(all, B.indexAreas(all));
    return indexes.get(all);
  }
  function areasIn(all, box) {
    var grid = gridFor(all), selected = new Set();
    grid.query(box).forEach(function (a) {
      if (a.box[0] >= box[2] || a.box[2] <= box[0] || a.box[1] >= box[3] || a.box[3] <= box[1]) return;
      selected.add(a);
      if (a.beside && grid.byId.has(a.beside)) selected.add(grid.byId.get(a.beside));
    });
    return Array.from(selected);
  }
  var airports = [];
  var NAMES = 'layers/names.json', TOWNS = 'layers/towns.json', FAMOUS = 'layers/famous.json', WEIGHTS = 'layers/sizes.json', PERMITS = 'layers/permits.json', BORDERS = 'layers/borders.json';
  // Labels can come from neighboring places, airports, orders and ski files.
  // Save the seven small extra ranges once, including on renewal.
  var ranges = [256, 512, 768, 5120, 5376, 5632, 8192];
  function glyphFile(start) {
    return FONT.replace('0-255', start + '-' + (start + 255));
  }
  var SKI_FILES = ['lifts.geojson', 'trees.geojson', 'trees.bin', 'buildings.geojson'];
  var skiFrom = {};                         // where a resort's page says its big files are: asked once a visit
  function layerFiles(all, recs) {
    var out = ['layers/areas.json'];
    // Search: the landmarks of every area, and every name within about 35 miles (also the summits named in the standing view)
    out.push(NAMES, TOWNS, FAMOUS, WEIGHTS, AIRPORTS, PERMITS, BORDERS);
    airports.forEach(function (a) {              // the terminal of an airport in the saved square (js/airports.js)
      if (recs.some(function (r) { return contains(r, a.box); })) out.push('layers/airports/' + a.id + '.json');
    });
    var grid = gridFor(all), places = new Set(), layers = new Set();
    recs.forEach(function (r) {
      var route = r.trip && tripBand(r);
      var box = [r.box[0] - 0.75, r.box[1] - 0.51, r.box[2] + 0.75, r.box[3] + 0.51];
      grid.query(box).forEach(function (a) {
        if (a.box[0] >= box[2] || a.box[2] <= box[0] || a.box[1] >= box[3] || a.box[3] <= box[1]) return;
        if (!route || corridor.covers(route, [a.box[0] - 0.75, a.box[1] - 0.51, a.box[2] + 0.75, a.box[3] + 0.51])) places.add(a.id);
      });
      r.layers.forEach(function (id) {
        if (grid.byId.has(id)) layers.add(id);
        else all.forEach(function (a) { if (a.was && a.was.indexOf(id) >= 0) layers.add(a.id); });      // the square that took over its ground
      });
    });
    places.forEach(function (id) { out.push('layers/' + id + '/places.json'); });
    layers.forEach(function (id) {
      grid.byId.get(id).files.forEach(function (f) { if (f !== 'places') out.push('layers/' + id + '/' + f + '.json'); });
    });
    // A ski resort that 3D draws from somewhere in the saved square (the same measure, js/map3d.js): its lifts, trees and buildings for 3D (js/ski3d.js), usually 1 to 4 MB
    (B.ski || []).forEach(function (s) {
      if (recs.some(function (r) { return r.trip ? tripBand(r).segments.some(function (seg) { return B.skiTouches(s, seg.box); }) : B.skiTouches(s, r.box); })) SKI_FILES.forEach(function (f) { out.push(s.at + 'data/' + f); });
    });
    ranges.forEach(function (start) { out.push(glyphFile(start)); });
    return out;
  }
  // What each file takes once it is stored (tools/build_sizes.py), and what is stored already. Read when the card opens.
  // Never from Content-Length: that is the size sent, and the files are sent packed and stored unpacked.
  var weights = null, held = {}, siteHeld = false;
  async function readWeights() {
    try {
      var r = await timed(ROOT + WEIGHTS, 8000, { cache: 'no-cache' }), d = r.ok && JSON.parse(await r.body.text());
      if (d && d.v === 1 && d.site > 0 && d.files && Array.isArray(d.kinds) && d.areas) { weights = d; weights.files.sizes = r.body.size; }
    } catch (e) { /* the estimate is then a cautious guess, and says so */ }
  }
  async function readHeld() {
    var have = {}, whole = false, names = await caches.keys();
    if (names.indexOf('bcm-layers') >= 0) (await (await caches.open('bcm-layers')).keys()).forEach(function (k) { have[k.url] = true; });
    for (var i = 0; i < names.length; i++) {
      if (names[i].indexOf('bcm-site-') === 0 && await (await caches.open(names[i])).match(ROOT + 'copy-is-whole')) whole = true;
    }
    held = have; siteHeld = whole;
  }
  var SKI_BYTES = { 'lifts.geojson': 25000, 'trees.geojson': 100, 'trees.bin': 1040000, 'buildings.geojson': 1500000 };      // measured on 72 ski maps, 27 Dec 2026: buildings 8 KB to 3 MB, and these in MB
  var SKI_BIG = { 'beaver-creek': 4.1, 'big-sky': 6.0, 'breckenridge': 8.5, 'deer-valley': 12.6, 'heavenly': 9.8, 'mammoth-mountain': 11.0, 'northstar': 3.1, 'okemo': 3.2, 'palisades-tahoe': 3.3, 'park-city': 21.5, 'rotarun': 3.5, 'snowmass': 3.7, 'steamboat': 5.2, 'sun-valley-bald-mountain': 8.1, 'sun-valley-dollar-mountain': 9.3, 'telluride': 5.8, 'vail': 3.6 };
  function weightOf(file) {                 // bytes, or null when the list does not say
    if (file.indexOf('vendor/fonts/') === 0) return 140000;
    if (file.indexOf('ski/') === 0) { var hill = file.split('/'); return hill[3] === 'buildings.geojson' && SKI_BIG[hill[1]] * 1e6 || SKI_BYTES[hill[3]]; }
    var name = file.slice(7, -5), p = name.split('/');
    var n = !weights ? null : p.length < 2 || p[0] === 'airports' ? weights.files[name] : (weights.areas[p[0]] || [])[weights.kinds.indexOf(p[1])];
    return n > 0 ? n : null;
  }

  // Layer files are always kept under their address on this site, also those that come from the storage (js/storage.js), so an
  // area saved before its files moved, or before the storage moved, still opens. X-From says which version the copy is.
  async function saveLayer(lc, all, f, job, renewing) {
    // Pin the exact directory used to choose these files, even across a release.
    if (f.indexOf('vendor/fonts/') === 0 && await lc.match(ROOT + f)) return true;
    if (f === 'layers/areas.json') {
      await lc.put(ROOT + f, new Response(JSON.stringify(all), { headers: { 'Content-Type': 'application/json' } }));
      return true;
    }
    // An area can be deleted while its files are renewed: they are not fetched any more then, and not put back
    function unwanted() { return renewing && f.indexOf('ski/') === 0 && layerFiles(all, list).indexOf(f) < 0; }
    if (unwanted()) return false;
    var hill = /^(ski\/[a-z0-9-]+\/)data\/(trees\.bin|buildings\.geojson)$/.exec(f), far = '';
    if (hill) {
      if (!skiFrom[hill[1]]) {
        var page = await get(ROOT + hill[1], job, true);
        if (!page) return false;
        skiFrom[hill[1]] = (/data-files="(ski\/[a-z0-9-]+\/[0-9a-f]{12}\/)"/.exec(await page.body.text()) || [0, 'here'])[1];
      }
      if (skiFrom[hill[1]] !== 'here') far = STORAGE + skiFrom[hill[1]] + 'data/' + hill[2];
    }
    var m = /^layers\/([^/]+)\/(.+)\.json$/.exec(f), a = m && all.filter(function (o) { return o.id === m[1]; })[0];
    var from = far || (a && a.from ? layerFile(a, m[2]) : ''), had = from && await lc.match(ROOT + f);
    if (had && had.headers.get('X-From') === from) return true;
    if (unwanted()) return false;
    var r = await get(from || ROOT + f, job, true);
    if (renewing && !list.length) return false;       // the last saved area was deleted meanwhile: do not bring its files back
    if (r && unwanted()) return false;
    if (r) await put(lc, ROOT + f, r, from);
    if (r && unwanted()) await lc.delete(ROOT + f);
    return !!r;
  }

  // Keep the old list for an earlier edition. For the local reader, save
  // every piece touching a saved square and publish its dated index last.
  async function savePermitCells(lc, all, records, work) {
    var api = window.PermitCells;
    if (!api || !records.length) return true;
    var r = await timed(ROOT + api.index, 15000, { headers: OURS, cache: 'no-cache' }, work.stop.signal);
    if (r.status === 404) return true;
    if (!r.ok || r.headers.get('X-No-Signal')) return false;
    var index = JSON.parse(await r.body.text());
    var boxes = records.map(function (rec) { return rec.box; });
    var ids = new Set();
    records.forEach(function (rec) { rec.layers.forEach(function (id) { ids.add(id); }); });
    all.forEach(function (a) { if (ids.has(a.id)) boxes.push(a.box); });
    var files = api.files(index, { boxes: boxes, pad: 0.1 });
    var good = true;
    await each(files, async function (f) {
      if (await lc.match(ROOT + f)) return;
      var part = await get(ROOT + f, work, true);
      if (!part || part.headers.get('X-No-Signal')) { good = false; return; }
      await put(lc, ROOT + f, part);
    });
    if (!good || work.stop.signal.aborted || !list.length) return false;
    await put(lc, ROOT + api.index, r);
    return true;
  }

  // ---- Fetching, gently
  function sleep(ms, stop) {
    return new Promise(function (resolve) {
      function wake() {
        clearTimeout(timer);
        stop.removeEventListener('abort', wake);
        resolve();
      }
      var timer = setTimeout(wake, ms);
      stop.addEventListener('abort', wake);
      if (stop.aborted) wake();
    });
  }
  function timed(url, ms, options, stop) {
    var c = new AbortController(), t = setTimeout(function () { c.abort(); }, ms), end = function () { c.abort(); };
    if (stop) stop.addEventListener('abort', end);
    return fetch(url, Object.assign({ signal: c.signal }, options)).then(async function (r) {
      return { ok: r.ok, status: r.status, headers: r.headers, body: await r.blob() };
    }).finally(function () { clearTimeout(t); if (stop) stop.removeEventListener('abort', end); });
  }
  function signal() {
    return timed(ROOT + 'favicon.svg?check', 6000, { headers: OURS, cache: 'no-store' }).then(function (r) { return r.ok; }, function () { return false; });
  }
  function stopped() { var e = new Error('stopped'); e.name = 'AbortError'; return e; }
  var nextStart = 0;
  async function get(url, job, own) {
    // Match the worker's saved-picture lookup before reserving a network slot.
    // The caller still writes an independent copy in the destination area.
    if (!own && !job.stop.signal.aborted) {
      try {
        var hit = await caches.match(url, { ignoreVary: true });
        if (hit && hit.status === 200) {
          var body = await hit.blob();
          if (!job.stop.signal.aborted && body.size && /^image\//.test(body.type)) {
            return { ok: true, status: hit.status, headers: hit.headers, body: body };
          }
        }
      } catch (e) { /* A cache read failure takes the normal fetch path. */ }
    }
    for (var n = 1; ; n++) {
      // Recheck after waking so delayed timers cannot send a burst.
      while (nextStart > performance.now()) {
        if (job.stop.signal.aborted) throw stopped();
        await sleep(Math.ceil(nextStart - performance.now()), job.stop.signal);
      }
      if (job.stop.signal.aborted) throw stopped();
      nextStart = performance.now() + GAP;
      var r = null;
      try { r = await timed(url, 60000, !own ? {} : url.indexOf(ROOT) === 0 ? { headers: OURS, cache: 'no-cache' } : { cache: 'no-store' }, job.stop.signal); } catch (e) { /* below */ }
      if (job.stop.signal.aborted) throw stopped();
      if (r && r.ok && r.body.size && (own || /^image\//.test(r.body.type))) { job.fails = 0; return r; }
      if (!(await signal())) {           // no signal: wait for it, and do not count this try
        job.waiting = true; job.tell();
        while (!(await signal())) { if (job.stop.signal.aborted) throw stopped(); await sleep(4000, job.stop.signal); }
        job.waiting = false; job.tell();
        n--;
        await sleep(1000, job.stop.signal);
        continue;
      }
      if (++job.fails >= GIVE_UP) { job.refused = true; job.stop.abort(); throw stopped(); }
      if (n >= TRIES) return null;
      var ask = r && parseInt(r.headers.get('Retry-After'), 10);
      await sleep(ask > 0 ? Math.min(ask, 60) * 1000 : Math.pow(3, n - 1) * 1000 * (0.7 + Math.random() * 0.6), job.stop.signal);
    }
  }
  // Runs work over a list, a few at a time. One error stops the rest.
  async function each(items, work) {
    var i = 0, broke = null;
    async function worker() {
      while (i < items.length && !broke) { try { await work(items[i++]); } catch (e) { broke = broke || e; } }
    }
    await Promise.all(Array.apply(null, Array(AT_ONCE)).map(worker));
    if (broke) throw broke;
  }
  function put(cache, url, r, from) {
    var h = from ? { 'X-From': from } : {};
    r.headers.forEach(function (v, k) { if (!/^(content-encoding|content-length|vary|set-cookie|age)$/i.test(k)) h[k] = v; });
    // Stamp the list when its download succeeds, even when other files fail.
    if (url === ROOT + PERMITS || window.PermitCells && url === ROOT + window.PermitCells.index) h['X-BCM-Saved'] = new Date().toISOString().slice(0, 10);
    return cache.put(url, new Response(r.body, { headers: h }));
  }

  // ---- The site's own files, as one whole copy: a half-made copy is never used, and a new one replaces the old at once.
  function sparing() {                       // the browser says: save data, a phone network, or slow. Most say nothing
    var n = navigator.connection;
    return !!n && (n.saveData === true || n.type === 'cellular' || /2g|3g/.test(n.effectiveType || ''));
  }
  // A phone that only ever has cell data must not keep one old copy for good: after 14 days it is renewed all the same, tried once a day.
  // Never with data saving switched on. The day stands in the copy itself: the number in its name can lie ahead after a wrong clock.
  async function overdue(old, name) {
    if (navigator.connection && navigator.connection.saveData === true) return false;
    var now = Date.now(), made = Number(await (await old.match(ROOT + 'copy-is-whole')).text()) || Number(name.slice(9)) || 0, age = now - made;
    if (age >= 0 && age < 14 * 86400000) return false;
    var meta = await caches.open('bcm-meta'), last = await meta.match(ROOT + 'last-renewal-try'), since = last ? now - Number(await last.text()) : -1;
    if (since >= 0 && since < 86400000) return false;
    await meta.put(ROOT + 'last-renewal-try', new Response(String(now)));
    return true;
  }
  async function copySite(job) {
    // CacheStorage lists caches in creation order. A clock correction can
    // otherwise leave an older copy permanently ahead of its replacement.
    var previous = (await caches.keys()).filter(function (n) { return n.indexOf('bcm-site-') === 0; }).reverse();
    var stamp = previous.reduce(function (latest, n) {
      return Math.max(latest, (Number(n.slice(9)) || 0) + 1);
    }, Date.now());
    var name = 'bcm-site-' + stamp, c = await caches.open(name), files = [FONT, 'assets/globe-land.json', 'assets/overview-states.json', 'js/search-first.json', 'js/medical-records.json', 'js/plan-worker.js', 'js/pack-worker.js', 'js/ski3d.js', 'js/ironwork.js', 'ski/app/js/cable.js'].concat([1, 2, 3, 4, 6, 8].map(function (n) { return 'ski/app/img/lift-' + n + '.svg'; })), seen = {};
    // The closure lists (about 950 KB) only for a saved area where they say something.
    var lists = [['js/idaho-closures.json', B.closures], ['js/forest-orders.json', B.orders]].filter(function (l) {
      return !l[1] || list.concat(job.rec || []).some(function (r) { return l[1].covers([r.box[0] - 0.3, r.box[1] - 0.3, r.box[2] + 0.3, r.box[3] + 0.3]); });
    }).map(function (l) { return ROOT + l[0]; });
    try {
      // On a metered connection keep a complete previous edition, including
      // the readers for its lists. New readers can require additional regions.
      if (!job.rec && sparing() && lists.length) {
        for (var j = 0; j < previous.length; j++) {
          var old = await caches.open(previous[j]);
          if (!(await old.match(ROOT + 'copy-is-whole'))) continue;
          if ((await Promise.all(lists.map(function (u) { return old.match(u); }))).every(Boolean) && !(await overdue(old, previous[j]))) {
            await caches.delete(name);
            return;
          }
          break;
        }
      }
      var pages = ['map.html', 'index.html', 'downloads.html'];
      for (var i = 0; i < pages.length; i++) {
        var r = await get(ROOT + pages[i], job, true);
        if (!r) throw new Error('site');
        await put(c, ROOT + pages[i], r);
        // The pages say which files they need, so a script added later is not forgotten here.
        new DOMParser().parseFromString(await r.body.text(), 'text/html').querySelectorAll('script[src], link[href], img[src]')
          .forEach(function (n) { files.push(n.getAttribute('src') || n.getAttribute('href')); });
      }
      files = files.map(function (f) { return new URL(f, ROOT).href; }).filter(function (u) { return u.indexOf(ROOT) === 0 && !seen[u] && (seen[u] = true); });
      files = files.concat(lists);
      await each(files, async function (u) {
        var f = await get(u, job, true);
        if (!f) throw new Error('site');
        await put(c, u, f);
      });
      if (job.stop.signal.aborted) throw stopped();
      // Older planners reject a marked closure list. Only mark editions
      // written with the reader that understands the saved date.
      await c.put(ROOT + 'saved-closure-reader', new Response('yes'));
      await c.put(ROOT + 'copy-is-whole', new Response(String(Date.now())));
    } catch (e) { await caches.delete(name); throw e; }
    // A page or its worker may still be reading the old edition.
    var meta = await caches.open('bcm-meta'), pins = new Set();
    await Promise.all((await meta.keys()).filter(function (k) {
      return k.url.indexOf(ROOT + 'copy-for/') === 0;
    }).map(async function (k) {
      var marker = await meta.match(k);
      if (marker) pins.add(await marker.text());
    }));
    await Promise.all(previous.filter(function (n) { return !pins.has(n); }).map(function (n) { return caches.delete(n); }));
  }
  function newJob(tell) { return { stop: new AbortController(), fails: 0, waiting: false, refused: false, tell: tell || function () {} }; }

  // ---- Saving
  var job = null, renewal = null;
  B.savingMap = function () { return !!job; };
  async function count(rec) {               // counted from what is really there, never from memory
    var have = {}, keys = await (await caches.open('bcm-area-' + rec.id)).keys(), all = picturesFor(rec);
    if (!all) throw new Error('Trip exceeds the picture limit');
    keys.forEach(function (k) { have[k.url] = true; });
    rec.total = all.length;
    return all.filter(function (p) { return !have[p.url]; });
  }
  async function save(rec) {
    var lock = null;
    job = newJob(draw);
    document.dispatchEvent(new Event('bcm:saving-map'));
    job.rec = rec; job.done = 0; job.all = 0; job.step = 'Getting ready'; job.began = Date.now();
    show('saving');
    await stopRenewal();
    try { lock = await navigator.wakeLock.request('screen'); } catch (e) { /* not on this phone, or it said no */ }
    rec.problem = '';
    rec.whole = false;
    rec.date = Date.now();
    try {
      if (navigator.storage && navigator.storage.persist) await navigator.storage.persist().catch(function () {});
      await (await caches.open('bcm-meta')).put(reserve, new Response(new Uint8Array(65536)));
      if (list.indexOf(rec) < 0) list.push(rec);
      await writeList();
      await navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' });
      await navigator.serviceWorker.ready;
      watch();
      job.step = 'Saving the site and its layers'; draw();
      await copySite(job);
      AREAS = null;
      var all = await areas(), lc = await caches.open('bcm-layers'), files = layerFiles(all, [rec]), lost = 0;
      var lists = {};
      lists[NAMES] = 'place names';
      lists[TOWNS] = 'towns';
      lists[FAMOUS] = 'landmarks';
      lists[WEIGHTS] = 'download sizes';
      rec.missingLists = [];
      job.all = files.length;
      await each(files, async function (f) {
        if (await saveLayer(lc, all, f, job)) { job.done++; draw(); }
        else if (lists[f]) rec.missingLists.push(lists[f]);
        else lost++;
      });
      if (!await savePermitCells(lc, all, list, job)) lost++;
      if (!layersAt) layersAt = Date.now();
      rec.layersLost = lost;
      if (!rec.trip) rec.name = await nameOf(rec) || rec.name;
      var cache = await caches.open('bcm-area-' + rec.id), left = await count(rec);
      job.step = 'pictures'; job.all = rec.total; job.done = rec.total - left.length; job.start = job.done; job.began = Date.now(); draw();
      await each(left, async function (p) {
        var r = await get(p.url, job, false);
        if (!r) return;
        await put(cache, p.url, r);
        rec.bytes += r.body.size;
        job.done++;
        if (job.done % 100 === 0) await writeList();
        draw();
      });
    } catch (e) {
      if (e.name === 'QuotaExceededError' || /quota/i.test(e.message)) rec.problem = 'room';
      else if (job.refused) rec.problem = 'refused';
      else if (e.name === 'AbortError') rec.problem = 'stopped';
      else { rec.problem = 'failed'; if (window.console) console.warn(e); }
      job.stop.abort();
    }
    try {
      await (await caches.open('bcm-meta')).delete(reserve);
      rec.missing = (await count(rec)).length;
      rec.date = Date.now();
      rec.whole = !rec.problem && !rec.missing && !rec.layersLost && !rec.missingLists.length;
      await writeList();
    } catch (e) { rec.whole = false; rec.problem = rec.problem || 'room'; }
    if (lock) lock.release().catch(function () {});
    job = null;
    show('list');
    B.toast(rec.whole ? 'Saved. ' + (rec.trip ? 'This trip' : 'This area') + ' now opens with no signal. Try it once in airplane mode before you go.' : 'Not everything was saved: ' + state(rec), !rec.whole);
  }
  async function nameOf(rec) {              // the nearest town, looked up in the files just saved
    var best = null, c = [(rec.box[0] + rec.box[2]) / 2, (rec.box[1] + rec.box[3]) / 2], lc = await caches.open('bcm-layers');
    for (var i = 0; i < rec.layers.length; i++) {
      var r = await lc.match(ROOT + 'layers/' + rec.layers[i] + '/places.json');
      (r ? await r.json() : []).forEach(function (p) {
        if (p[1] !== 'Town or place' || p.length !== 4) return;
        var d = Math.pow((p[2] - c[0]) * 0.71, 2) + Math.pow(p[3] - c[1], 2);
        if (!best || d < best.d) best = { d: d, n: p[0] };
      });
    }
    return best && 'Near ' + best.n;
  }
  async function remove(rec) {
    await stopRenewal();
    await caches.delete('bcm-area-' + rec.id);
    var remaining = list.filter(function (r) { return r !== rec; });
    if (!remaining.length) {                     // nothing saved: leave nothing behind, the worker included
      var names = await caches.keys();
      await Promise.all(names.filter(function (n) { return /^bcm-/.test(n); }).map(function (n) { return caches.delete(n); }));
      var reg = await navigator.serviceWorker.getRegistration(ROOT);
      if (reg) await reg.unregister();
      list = remaining;
      layersAt = 0;
      return;
    }
    var lc = await caches.open('bcm-layers'), all = await lc.match(ROOT + 'layers/areas.json');
    // A partial save can fill the layer cache before it gets any pictures.
    // Free its unshared files before writing the shorter list.
    if (all) {
      var fields = await lc.match(ROOT + AIRPORTS);
      if (fields && !airports.length) airports = (await fields.json()).airports || [];
      var directory = await all.json();
      var keep = layerFiles(directory, remaining).map(function (f) { return ROOT + f; });
      if (window.PermitCells && remaining.length) {
        var api = window.PermitCells, stored = await lc.match(ROOT + api.index);
        if (stored) {
          keep.push(ROOT + api.index);
          var boxes = remaining.map(function (rec) { return rec.box; });
          directory.forEach(function (a) {
            if (remaining.some(function (rec) { return rec.layers.indexOf(a.id) >= 0; })) boxes.push(a.box);
          });
          api.files(await stored.json(), { boxes: boxes, pad: 0.1 }).forEach(function (f) { keep.push(ROOT + f); });
        }
      }
      await Promise.all((await lc.keys()).filter(function (k) { return keep.indexOf(k.url) < 0; }).map(function (k) { return lc.delete(k); }));
    }
    list = remaining;
    try { await writeList(); }
    catch (e) { list.push(rec); throw e; }
  }
  // With signal, the saved copy of the site is renewed at each visit and the layers every 3 days. Unchanged files cost a few bytes.
  async function renew() {
    if (job || !list.length || !online || !(await navigator.serviceWorker.getRegistration(ROOT))) return;
    if (job || !list.length || renewal) return;
    var quiet = newJob();
    renewal = quiet;
    quiet.done = refresh(quiet);
    try { await quiet.done; }
    finally { renewal = null; }
  }
  async function stopRenewal() {
    if (!renewal) return;
    renewal.stop.abort();
    await renewal.done;
  }
  async function refresh(quiet) {
    try {
      await copySite(quiet);
      if (quiet.stop.signal.aborted) return;
      var age = Date.now() - layersAt;
      if (age >= 0 && age < 3 * 86400000) return;
      AREAS = null;
      var lc = await caches.open('bcm-layers');
      var all = await areas();
      var renewed = true;
      await each(layerFiles(all, list), async function (f) {
        if (list.length && !(await saveLayer(lc, all, f, quiet, true))) renewed = false;
      });
      if (list.length && renewed && !quiet.stop.signal.aborted) renewed = await savePermitCells(lc, all, list, quiet);
      if (list.length && renewed && !quiet.stop.signal.aborted) { layersAt = Date.now(); await writeList(); }
    } catch (e) { /* the copy already saved still works */ }
  }

  // ---- The card: choose, saving, list
  function el(tag, text, cls, parent) {
    var n = document.createElement(tag);
    if (text) n.textContent = text;
    if (cls) n.className = cls;
    if (parent) parent.appendChild(n);
    return n;
  }
  function btn(text, act, parent, pressed) {
    var b = el('button', text, '', parent);
    b.type = 'button';
    if (pressed !== undefined) b.setAttribute('aria-pressed', String(pressed));
    b.addEventListener('click', act);
    return b;
  }
  el('h3', 'Offline', '', tools);
  var openRow = el('div', '', 'tool-row', tools);
  btn('Save this area for offline', openCard, openRow).id = 'tool-offline';
  // After the layer sets, so it shows without scrolling on a phone.
  var sets = tools.querySelector('.tool-row');
  tools.insertBefore(openRow.previousSibling, sets.nextSibling);
  tools.insertBefore(openRow, sets.nextSibling.nextSibling);

  var card = el('section', '', 'tools offline-card', document.body);
  card.setAttribute('aria-label', 'Save this area for offline');
  card.hidden = true;
  var view = '', miles = 6, wish = 6, bases = ['topo', 'sat'], center = null, room = null, weighed = false;
  var IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  var HOME = navigator.standalone === true || window.matchMedia('(display-mode: standalone)').matches;

  function mb(bytes) { var m = bytes / 1e6; return (m < 10 ? Math.max(0.1, m).toFixed(1) : String(Math.round(m))) + ' MB'; }
  function kinds(b) { return b.length > 1 ? 'topo and satellite' : b[0] === 'sat' ? 'satellite' : 'topo'; }
  // bytes: what this save adds. room: what must be free for it, which is more once something is saved, because a new copy of the
  // site is made whole before the old one goes. Pictures count in full even where another saved area has them: each area keeps its own.
  function estimate() {
    var box = boxOf(center, miles), all = pictures(box, bases), bytes = 0, grow = 0, sure = !!weights;
    all.forEach(function (p) { bytes += KB[p.kind][p.z < 14 ? 0 : p.z < 16 ? 1 : 2] * 1000; });
    var near = AREAS ? areasIn(AREAS, box) : [], site = weights ? weights.site : SITE_MB * 1e6;
    if (AREAS) layerFiles(AREAS, [{ box: box, layers: near.map(function (a) { return a.id; }) }]).forEach(function (f) {
      var n = weightOf(f);
      if (held[ROOT + f]) { grow += (n || 0) * 0.25; return; }  // already here for another area, but a newer copy can be bigger
      if (n === null) { sure = false; n = (GUESS[f.slice(7, -5).split('/').pop()] || GUESS.other) * 1e6; }
      bytes += n;
    });
    if (!siteHeld) bytes += site;
    return { box: box, count: all.length, bytes: bytes, room: bytes + grow + (siteHeld ? site : 0), near: near, sure: sure };
  }
  function minutes(s) { return s < 50 ? 'under a minute' : s < 90 ? 'about a minute' : 'about ' + Math.round(s / 60) + ' minutes'; }

  async function openCard() {
    $('tools-close').click();
    if (!CAN) { B.toast('This browser cannot save the map. A private window cannot either. The Downloads page has maps that work offline.', true); return; }
    if (job) { show('saving'); return; }
    // swisstopo's terms: data for offline use comes from its downloads, not from its picture service
    if (B.region().id !== 'US') { if (list.length) show('list'); B.toast('Saving for offline does not work in ' + B.region().name + ' yet.', true); return; }
    aim();
    B.closeSpot();                          // the popup would lie on the box
    await pick();
  }
  // Where the box starts: on the trail, road or place last tapped or found while that spot is on the screen (js/map.js keeps it in
  // B.tapped), whole if it fits. Otherwise the middle of the map as it is now, never where the box was the last time.
  function aim() {
    var t = B.tapped, box = t && t.box;
    center = map.getCenter();
    miles = wish;                           // the size the visitor picked; a longer trail widens it for this time only
    if (!t || !map.getBounds().contains(t.lngLat)) return;
    center = t.lngLat;
    var lines = t.source && B.line && B.line.whole ? B.line.whole(t.source, t.props, [t.lngLat.lng, t.lngLat.lat]) : [];
    if (lines.length) {
      box = [180, 90, -180, -90];
      lines.forEach(function (l) { l.forEach(function (p) { box = [Math.min(box[0], p[0]), Math.min(box[1], p[1]), Math.max(box[2], p[0]), Math.max(box[3], p[1])]; }); });
    }
    if (!box) return;
    var lat = (box[1] + box[3]) / 2, side = Math.max((box[2] - box[0]) * 111320 * Math.cos(lat * Math.PI / 180), (box[3] - box[1]) * 111132) / 1609.344 * 1.1;
    var fits = SIZES.filter(function (n) { return n >= side; })[0];
    if (!fits) return;                      // longer than the biggest box: the part that was tapped
    center = new maplibregl.LngLat((box[0] + box[2]) / 2, lat);
    miles = Math.max(wish, fits);
  }
  async function readRoom() { try { room = await navigator.storage.estimate(); } catch (e) { room = null; } }
  var openingCenter = null, opening = 0;
  async function pick() {
    var request = ++opening;
    openingCenter = center || map.getCenter();
    weighed = false;
    show('choose');
    await Promise.all([
      areas().catch(function () { /* start() says so */ }),
      weights ? null : readWeights(),
      readHeld().catch(function () { held = {}; siteHeld = false; }),
      readRoom()
    ]);
    if (request !== opening || view !== 'choose') return;
    weighed = true;
    size();
    // The estimate can change the height of the card. Reframe the original
    // point in the space left by the finished card unless the visitor moved it.
    if (openingCenter && view === 'choose') {
      center = openingCenter;
      openingCenter = null;
      frame();
    }
  }
  function close() {
    opening++;
    card.hidden = true; view = ''; openingCenter = null;
    drawBoxes();
    if (tripCard) {
      tripCard = null;
      B.only();
      if (!$('plan-offline').disabled) $('plan-offline').focus({ preventScroll: true });
    } else $('tools-open').focus();
  }
  card.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });

  function show(what) {
    var fresh = view !== what;
    view = what;
    card.hidden = false;
    card.setAttribute('aria-label', what === 'trip' ? 'Save this trip for offline' : what === 'list' ? 'Saved maps' : 'Save this area for offline');
    card.textContent = '';
    var head = el('div', '', 'panel-head', card);
    el('h2', what === 'list' ? 'Saved maps' : what === 'saving' ? 'Saving' : what === 'trip' ? 'Save this trip for offline' : 'Save this area for offline', '', head);
    var x = btn('✕', close, head);
    x.className = 'icon-btn';
    x.setAttribute('aria-label', what === 'saving' ? 'Hide (saving goes on)' : 'Close');
    var body = el('div', '', 'tools-body', card);
    ({ choose: choose, saving: saving, list: showList, trip: showTrip })[what](body);
    if (what === 'choose' && fresh) frame();
    drawBoxes();
    if (fresh) x.focus();
  }

  function squareSize(n) {
    var side = B.units.metric ? (n * 1.609344).toFixed(1) : n;
    return side + ' × ' + side + (B.units.metric ? ' km' : ' mi');
  }
  document.addEventListener('bcm:units', function () {
    if (!card.hidden && (view === 'choose' || view === 'list')) show(view);
  });
  function choose(body) {
    if (!center) center = map.getCenter();
    el('p', IOS && !HOME ? 'Move the map to place the box.' : 'Move the map to place the box. What is inside it is saved on this device, with every layer and the 3D heights.', 'hint', body);
    var row = el('div', '', 'tool-row pick', body);
    SIZES.forEach(function (n) { btn(squareSize(n), function () { miles = wish = n; show('choose'); frame(); }, row, miles === n); });
    row = el('div', '', 'tool-row pick', body);
    [['Topo', ['topo']], ['Satellite', ['sat']], ['Both', ['topo', 'sat']]].forEach(function (d) {
      btn(d[0], function () { bases = d[1]; show('choose'); }, row, kinds(bases) === kinds(d[1]));
    });
    el('p', '', 'offline-size', body).id = 'offline-size';
    if (IOS && !HOME) {
      el('p', 'iPhone and iPad: first add this map to your Home Screen (Share, then Add to Home Screen) and save from there. ' +
        'Safari can delete saved maps after 7 days of use without opening this site, and the two do not share what they saved.', 'offline-warn', body);
    }
    row = el('div', '', 'tool-row', body);
    var go = btn('Save', start, row); go.className = 'go'; go.id = 'offline-go';
    if (list.length) btn('Saved areas (' + list.length + ')', function () { show('list'); }, row);
    var more = el('details', '', 'offline-more', body);
    el('summary', 'Good to know', '', more);
    ['Save on Wi-Fi, and keep this page open until it says it is saved.',
      'The satellite pictures saved are USGS imagery, softer than the Oregon and Idaho photos you see with signal.',
      'Steep ground shading, snow depth, active fires, weather and web links still need signal.',
      'Your browser can clear saved maps if the device runs short of room. For a trip that matters, carry a PDF from Downloads too.'
    ].forEach(function (t) { el('p', t, 'hint', more); });
    size();
  }
  function size() {
    var n = $('offline-size');
    if (!n || view !== 'choose') return;
    $('offline-go').disabled = !weighed || !AREAS;
    if (!weighed) { n.textContent = 'Working out the size…'; return; }
    if (!AREAS) {
      n.textContent = 'The list of layers or airports did not load. Close this card and reopen it to try again.';
      return;
    }
    var e = estimate();
    n.textContent = 'About ' + mb(e.bytes) + ', ' + minutes(Math.max(e.count / 20, e.bytes / 1.5e6)) + ' on good Wi-Fi (' + e.count.toLocaleString('en-US') + ' pictures).' +
      (AREAS && !e.sure ? ' This is a rough guess on the high side: the list of file sizes did not load.' : '') +
      (AREAS && !e.near.length ? ' There are no roads or trails on this map here, only the base map.' : '');
  }
  function start() {
    if (!weighed) return;                   // a moment after opening: the size is not known yet
    if (B.region().id !== 'US') { B.toast('Move the map back to the US to save an area offline.', true); return; }
    var e = estimate();
    if (navigator.onLine === false) { B.toast('Saving needs signal. Try again on Wi-Fi.', true); return; }
    if (!AREAS) { B.toast('The list of layers did not load. Check your signal, close this and open it again.', true); return; }
    if (list.length >= MOST_AREAS) { B.toast(MOST_AREAS + ' areas is the most this map keeps. Delete one first.', true); return; }
    if (e.count > MOST_PICTURES) { B.toast('That area is too big. Choose a smaller one.', true); return; }
    if (room && room.quota && room.quota - (room.usage || 0) < e.room * 1.2) {
      B.toast('This browser has room for about ' + mb(Math.max(0, room.quota - (room.usage || 0))) + ' more. Choose a smaller area or free some space.', true);
      return;
    }
    save({ id: Date.now().toString(36), name: e.near.length ? e.near[0].name : 'Saved area', box: e.box, miles: miles, bases: bases.slice(),
      layers: e.near.map(function (a) { return a.id; }), bytes: 0, total: e.count, missing: e.count, whole: false, date: Date.now() });
  }

  var tripCard = null;
  function showTrip(body) {
    var rec = tripCard;
    el('p', rec.name + ' · 1 mile on each side of the route.', 'hint', body);
    el('p', 'Topo, satellite, heights, routes and rules. The map stays on this device.', 'hint', body);
    if (!rec.ready) { el('p', 'Checking the size…', 'hint', body); return; }
    var pics = picturesFor(rec);
    if (!pics) {
      el('p', 'This trip needs more than 6,500 pictures at zoom ' + rec.zoom + '. No part has been saved.', 'offline-bad', body);
      if (rec.zoom > 13) btn('Use fewer zoom levels', function () { rec.zoom--; show('trip'); }, body);
      else el('p', 'Even the widest view exceeds the limit. Save a shorter trip.', 'hint', body);
      return;
    }
    var bytes = pics.reduce(function (n, p) { return n + 1000 * KB[p.kind][p.kind === 'dem' || p.z < 14 ? 0 : p.z < 16 ? 1 : 2]; }, 0);
    layerFiles(AREAS, [rec]).forEach(function (f) {
      if (!held[ROOT + f]) bytes += weightOf(f) || (GUESS[f.split('/').pop().replace('.json', '')] || GUESS.other) * 1e6;
    });
    var site = weights ? weights.site : SITE_MB * 1e6;
    if (!siteHeld) bytes += site;
    el('p', 'About ' + mb(bytes) + ' · ' + pics.length.toLocaleString('en-US') + ' pictures · zoom 7–' + rec.zoom + '.', 'offline-size', body);
    if (rec.zoom < FINEST) el('p', 'The closest views will need a signal.', 'hint', body);
    var row = el('div', '', 'tool-row', body);
    if (rec.zoom > 13) btn('Less detail', function () { rec.zoom--; show('trip'); }, row);
    if (rec.zoom < FINEST) btn('More detail', function () { rec.zoom++; show('trip'); }, row);
    btn('Save trip', function () {
      if (job || navigator.onLine === false) { B.toast('Saving needs a connection and an idle downloader.', true); return; }
      if (list.length >= MOST_AREAS) { B.toast('Delete a saved map first. This device keeps up to five.', true); return; }
      if (room && room.quota && room.quota - (room.usage || 0) < (bytes + (siteHeld ? site : 0)) * 1.2) {
        B.toast('There is not enough space. Try less detail or free some room.', true); return;
      }
      rec.total = rec.missing = pics.length;
      save(rec);
    }, row);
  }
  B.saveTripOffline = async function (id, name, line) {
    if (!CAN || !corridor || B.region().id !== 'US') { B.toast('Offline trip maps need a supported browser and a US route.', true); return; }
    if (job) { show('saving'); return; }
    if (list.some(function (r) { return r.trip === id; })) { show('list'); B.toast('This trip already has a saved map. Delete it first to save a new route.'); return; }
    if (!Array.isArray(line) || line.length < 2 || line.some(function (p) {
      return !Array.isArray(p) || !Number.isFinite(p[0]) || !Number.isFinite(p[1]) || Math.abs(p[0]) > 180 || Math.abs(p[1]) > 85;
    })) { B.toast('The whole route is needed to save this trip.', true); return; }
    var route = corridor.band(line);
    var rec = tripCard = { id: Date.now().toString(36), trip: id, name: name, line: line, box: route.box,
      bases: ['topo', 'sat'], zoom: FINEST, layers: [], bytes: 0, whole: false, date: Date.now() };
    B.only('offline');
    show('trip');
    try {
      var data = await Promise.all([areas(), readWeights(), readHeld(), readRoom()]);
      if (tripCard !== rec || view !== 'trip') return;
      var near = areasIn(data[0], route.box).filter(function (a) { return corridor.covers(route, a.box); });
      var chosen = new Set();
      near.forEach(function (a) { chosen.add(a.id); if (a.beside) chosen.add(a.beside); });
      rec.layers = Array.from(chosen);
      rec.ready = true;
      show('trip');
    } catch (e) {
      if (tripCard === rec) { close(); B.toast('Could not check the offline size. Check your signal and try again.', true); }
    }
  };
  B.tripMap = function (id) { return list.find(function (r) { return r.trip === id; }); };
  B.removeTripMap = function (id) {
    var rec = B.tripMap(id);
    if (!rec || job) return Promise.resolve(false);
    return remove(rec).then(function () { note(); drawBoxes(); return true; });
  };
  function saving(body) {
    el('p', '', 'offline-size', body).id = 'offline-step';
    var bar = el('progress', '', '', body);
    bar.id = 'offline-bar';
    bar.setAttribute('aria-label', 'Saving');
    el('p', 'Keep this page open and in front. You can go on using the map.', 'hint', body);
    var row = el('div', '', 'tool-row', body);
    btn('Cancel', function () { if (job) job.stop.abort(); this.disabled = true; this.textContent = 'Stopping…'; }, row);
    draw();
  }
  function draw() {
    var s = $('offline-step'), bar = $('offline-bar');
    if (!job || !s) return;
    var pics = job.step === 'pictures', took = (Date.now() - job.began) / 1000, n = job.done - (job.start || 0);
    if (job.all) { bar.max = job.all; bar.value = job.done; } else bar.removeAttribute('value');
    s.textContent = job.waiting ? 'Waiting for signal. It goes on by itself.' : !pics ? job.step + '…' :
      job.done.toLocaleString('en-US') + ' of ' + job.all.toLocaleString('en-US') + ' pictures, ' + mb(job.rec.bytes) +
      (n > 40 && took > 4 ? '. Left: ' + minutes((job.all - job.done) * took / n) + '.' : '.');
  }

  function state(rec) {
    if (rec.missing == null) return 'Save interrupted. Tap Continue to check what is missing.';
    var n = rec.missing.toLocaleString('en-US'), most = 'Saved except ' + n + ' picture' + (rec.missing === 1 ? '' : 's');
    if (rec.whole) return 'Saved in full';
    if (rec.missing === rec.total) return 'No pictures saved yet' + (rec.problem === 'room' ? ': this device or browser ran out of room.' : '.');
    if (rec.problem === 'room') return most + ': this device or browser ran out of room.';
    if (rec.problem === 'refused') return most + ': a map server stopped answering. Try again later.';
    if (rec.missingLists && rec.missingLists.length) {
      return (rec.missing ? most + '. ' : '') + 'Missing: ' + rec.missingLists.join(', ') + '. Tap Continue.';
    }
    if (rec.missing) return most + '.';
    return 'Pictures saved, but some of the site or its layers are not. Tap Continue.';
  }
  function showList(body) {
    if (!list.length) el('p', 'Nothing is saved on this device.', 'hint', body);
    list.forEach(function (rec) {
      var d = el('div', '', 'offline-item', body);
      el('h3', rec.name + ', ' + (rec.trip ? '1 mile each side · zoom ' + rec.zoom : squareSize(rec.miles)), '', d);
      el('p', kinds(rec.bases).replace(/^./, function (c) { return c.toUpperCase(); }) + ', ' + mb(rec.bytes) + ' of pictures, ' +
        new Date(rec.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }), '', d);
      el('p', state(rec), rec.whole ? 'offline-ok' : 'offline-bad', d);
      var row = el('div', '', 'tool-row', d), sure = null;
      btn('Show', function () { close(); goTo(rec); }, row);
      if (!rec.whole) btn('Continue', function () { if (!job) save(rec); }, row);
      var del = btn('Delete', function () {
        if (job) { B.toast('Wait until saving has finished, or cancel it first.', true); return; }
        if (!sure) { del.textContent = 'Tap again to delete'; sure = setTimeout(function () { sure = null; del.textContent = 'Delete'; }, 4000); return; }
        clearTimeout(sure);
        del.disabled = true;
        remove(rec).catch(function () { B.toast('That did not delete. Try again.', true); }).then(function () { if (view === 'list') show('list'); note(); });
      }, row);
    });
    btn('Save another area', function () { center = null; pick(); }, el('div', '', 'tool-row', body)).disabled = !!job;
  }

  // ---- The box on the map
  function middle() {              // the middle of the map that the card leaves free
    var m = map.getContainer().getBoundingClientRect(), c = card.getBoundingClientRect();
    var wide = c.left - m.left > 300;                     // beside the map on wide screens, under it on phones
    return { x: wide ? (c.left - m.left) / 2 : m.width / 2, y: (wide ? m.height : c.top - m.top) / 2, w: wide ? c.left - m.left : m.width,
      h: wide ? m.height : c.top - m.top, all: m };
  }
  function frame() {
    var p = middle(), across = miles * 1609.344 / (Math.max(120, Math.min(p.w, p.h)) * 0.8);
    var z = Math.log2(40075016.7 * Math.cos(center.lat * Math.PI / 180) / 512 / across);
    map.easeTo({ center: center, zoom: Math.max(8, z), offset: [p.x - p.all.width / 2, p.y - p.all.height / 2], duration: 400 });
  }
  map.on('move', function () {
    if (view !== 'choose' || !card.offsetHeight) return;
    var p = middle();
    center = map.unproject([p.x, p.y]);
    drawBoxes();
  });
  map.on('moveend', function () { size(); note(); });
  function ring(b) { return [[b[0], b[1]], [b[2], b[1]], [b[2], b[3]], [b[0], b[3]], [b[0], b[1]]]; }
  function drawBoxes() {
    var feats = [];
    if (!online || view === 'list' || view === 'choose' || view === 'saving') {
      list.forEach(function (r) { feats.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: r.trip ? r.line : ring(r.box) } }); });
    }
    if (view === 'trip' && tripCard) feats.push({ type: 'Feature', properties: { pick: true }, geometry: { type: 'LineString', coordinates: tripCard.line } });
    if (view === 'choose' && center) feats.push({ type: 'Feature', properties: { pick: true }, geometry: { type: 'LineString', coordinates: ring(boxOf(center, miles)) } });
    var data = { type: 'FeatureCollection', features: feats }, s = map.getSource('offline-box');
    if (s) { s.setData(data); return; }
    if (!feats.length) return;
    try {
      map.addSource('offline-box', { type: 'geojson', data: data });
      map.addLayer({ id: 'offline-case', type: 'line', source: 'offline-box', paint: { 'line-color': '#ffffff', 'line-width': 6 } });
      map.addLayer({ id: 'offline-dash', type: 'line', source: 'offline-box', filter: ['!', ['has', 'pick']],
        paint: { 'line-color': '#111827', 'line-width': 2.5, 'line-dasharray': [3, 2] } });
      map.addLayer({ id: 'offline-pick', type: 'line', source: 'offline-box', filter: ['has', 'pick'], paint: { 'line-color': '#111827', 'line-width': 3 } });
    } catch (e) { map.once('style.load', drawBoxes); }
  }
  function goTo(rec) {
    if (rec.trip) {
      var first = rec.line[0];
      B.toRegion({ lng: first[0], lat: first[1] });
      map.jumpTo({ center: first, zoom: Math.min(13, rec.zoom) });
      return;
    }
    B.toRegion({ lng: (rec.box[0] + rec.box[2]) / 2, lat: (rec.box[1] + rec.box[3]) / 2 });
    map.fitBounds([[rec.box[0], rec.box[1]], [rec.box[2], rec.box[3]]], { padding: 24, duration: 0 });
  }

  // ---- With no signal: say so, and say where the saved map is
  var online = true, wasOff = false, poll = null;
  var bar = el('div', '', 'offline-note', map.getContainer()), words = el('span', '', '', bar), act = btn('', null, bar), doIt = null;
  bar.hidden = true;
  bar.setAttribute('role', 'status');
  act.addEventListener('click', function () { if (doIt) doIt(); });
  function saysThis(text, button, f) {
    if (words.textContent !== text) words.textContent = text;
    act.hidden = !button;
    act.textContent = button || '';
    doIt = f || null;
  }
  function areaAt(c) {
    var here = list.filter(function (r) { return contains(r, [c.lng, c.lat, c.lng, c.lat]); });
    var b = shownBase();
    return here.filter(function (r) { return r.bases.indexOf(b) >= 0; })[0] || here[0];
  }
  function shownBase() { return $('base-sat').getAttribute('aria-pressed') === 'true' ? 'sat' : 'topo'; }
  function note() {
    bar.hidden = online ? !wasOff : !list.length;
    if (bar.hidden) return;
    if (online) {
      var recording = !$('track-bar').hidden && $('track-stop').textContent === 'Stop';
      if (recording) saysThis('Signal is back. After you stop your track, reload the page for the full map.');
      else saysThis('Signal is back.', 'Load the full map', function () { window.location.reload(); });
      return;
    }
    var rec = areaAt(map.getCenter()), b = shownBase();
    if (!rec) saysThis('Offline: this spot is not saved', 'Go to saved area', function () { goTo(list[list.length - 1]); });
    else if (rec.bases.indexOf(b) < 0) saysThis('Offline: ' + (b === 'sat' ? 'satellite' : 'topo') + ' was not saved here', b === 'sat' ? 'Show topo' : 'Show satellite', function () { $(b === 'sat' ? 'base-topo' : 'base-sat').click(); });
    else saysThis('Offline: showing saved ' + (rec.trip ? 'trip' : 'area') + (rec.whole ? (rec.trip ? ', within a mile of the route' : ', inside the dashed box') : '. ' + state(rec)));
  }
  async function look() {
    if (!list.length && !wasOff) return;
    var was = online;
    online = await signal();
    var w = navigator.serviceWorker.controller;
    if (w) w.postMessage({ signal: online });
    if (!online) wasOff = true;
    if (was !== online) drawBoxes();
    note();
    clearTimeout(poll);
    if (!online) poll = setTimeout(look, 10000);
  }
  ['base-topo', 'base-sat'].forEach(function (id) { $(id).addEventListener('click', note); });

  var watching = false;
  function watch() {
    if (watching) return;
    watching = true;
    window.addEventListener('online', look);
    window.addEventListener('offline', look);
    navigator.serviceWorker.addEventListener('message', function (e) { if (e.data === 'no-signal' && online) look(); });
  }

  if (!CAN) return;
  B.actions.push({ icon: 'map', label: 'Save area offline', show: function () { return B.region().id === 'US'; },
    run: openCard });
  // Initial layout and a resized map can generate move events before the saved list is read.
  var moved = /^#(go|at|trip)=/.test(location.hash);
  map.on('movestart', function (event) {
    if (event.originalEvent || event.geolocateSource) {
      moved = true;
      openingCenter = null;
    }
  });
  // A search, a button or a list also moves the map, without such an event: whoever has touched the page decides where it stays.
  ['pointerdown', 'keydown'].forEach(function (n) { document.addEventListener(n, function () { moved = true; }, { capture: true, once: true, passive: true }); });
  readList().then(async function () {
    if (!list.length) return;               // most visitors: nothing saved, nothing more to do
    watch();
    await look();
    if (!online && !moved && !areaAt(map.getCenter())) {
      var rec = list[list.length - 1];
      goTo(rec);
      if (rec.bases.indexOf(shownBase()) < 0) $(rec.bases[0] === 'sat' ? 'base-sat' : 'base-topo').click();
    }
    setTimeout(renew, 8000);
  }).catch(function (e) { if (window.console) console.warn(e); });
})();
