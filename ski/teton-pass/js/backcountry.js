/* A backcountry map: ground, slope angle, names and zones. No runs, no ratings, no directions. Made by tools/build_backcountry.py.
   js/ground.js (heights and trees) is cut out of js/explore.js by that tool, so both pages share it. */
(function () {
  'use strict';
  var $ = function (id) { return document.getElementById(id); };
  var box = $('map'), base = box.dataset.base, files = box.dataset.files ? window.STORAGE + box.dataset.files : base, slug = base.split('/').filter(Boolean).pop();
  var FONT = ['Noto Sans Regular'], calm = matchMedia('(prefers-reduced-motion: reduce)').matches, wideScreen = function () { return innerWidth > 900; };
  var FACE = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
  var KIND = { peak: 'Peak', pass: 'Pass', ridge: 'Ridge', cliff: 'Cliffs', bowl: 'Basin or bowl', gulch: 'Fork or gulch', couloir: 'Couloir', lake: 'Lake', creek: 'Creek', area: 'Open ground', road: 'Road', gully: 'Gully' };
  var START = { trailhead: 'Trailhead', parking: 'Parking', bus: 'Bus stop', restroom: 'Restrooms', hut: 'Hut or shelter' };
  // Words that differ from map to map (resorts/<slug>/bc.py). What is not given there is as for the Wasatch map.
  var WORDS = Object.assign({
    closureLine: 'UDOT closure area, when announced:', closure: 'UDOT may close this ground for avalanche work with explosives: {names}. Check before you go.',
    usfsShort: 'Forest Service snowmobile trail, unverified', altaShort: 'summer road, unverified, drawn by volunteers', osmShort: 'summer trail, unverified, drawn by volunteers',      // the kind of a drawn way, written after its name
    private: 'Private land. Ask the owner, and follow signs.',
    first: 'Sugarloaf Pass', second: ['Catherine Pass', 'Twin Lakes Pass', 'Cardiff Pass', 'Sugarloaf Mountain', 'Mount Superior', 'Flagstaff Mountain'],
    usfs: 'A Forest Service snowmobile trail, managed from 1 December to 15 April. Not checked for avalanche danger, and not a route we recommend.', alta: 'A road in summer, under snow in winter. The only uphill way Alta approves, and only while Alta says so: ask Alta first. Not a route we recommend.', osm: 'A summer trail and service road, under snow in winter. Not a route we recommend. No ski patrol, and nobody checks it for avalanche danger.'
  }, JSON.parse(box.dataset.words || '{}'));
  var lasting = '', TALL = 1.5, map, ground = null, height = null, is3d = false, trip = null, open = null, toastTimer;
  function el(tag, text, cls) { var e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; }
  function feet(v) { return Math.round(v).toLocaleString('en-US') + ' ft'; }
  function toast(t, stay) { clearTimeout(toastTimer); $('toast').textContent = t; $('toast').hidden = false; if (!stay) toastTimer = setTimeout(function () { if (lasting) $('toast').textContent = lasting; else $('toast').hidden = true; }, 6000); else lasting = t; }

  /* ---------- sheets: one at a time. Beside a wide map there is always one open. */
  var SHEETS = ['about', 'list', 'save', 'find'], shown = null;
  function sheet(id, quiet) {
    var was = shown;
    if (!id && wideScreen()) id = 'about';
    shown = id;
    SHEETS.forEach(function (s) { $(s).hidden = s !== id; if ($('go-' + s)) $('go-' + s).setAttribute('aria-expanded', String(s === id)); });
    document.body.classList.toggle('sheeted', !!id);
    if (id === 'about') $(id).scrollTop = 0;
    if (quiet) return;
    if (id) $(id).querySelector('.close').focus(); else if (was) $('go-' + was).focus();
  }
  SHEETS.forEach(function (s) {
    $('go-' + s).addEventListener('click', function () { sheet(shown === s ? null : s); });
    $(s).querySelector('.close').addEventListener('click', function () { sheet(null); });
  });
  $('to-map').addEventListener('click', function () { sheet(null, true); setTimeout(fold, 7000); });
  function fold() { var c = document.querySelector('.maplibregl-ctrl-attrib.maplibregl-compact-show'); if (c) { c.classList.remove('maplibregl-compact-show'); c.removeAttribute('open'); } }          // the credits fold up behind their own button
  if (wideScreen()) setTimeout(fold, 15000);
  document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && shown) sheet(null); });
  sheet('about', true);          // the warnings are the first thing on the page, on every visit
  var left = Date.now();
  addEventListener('pageshow', function (e) { if (e.persisted) sheet('about', true); });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) left = Date.now(); else { if (Date.now() - left > 7200000) sheet('about', true); signal(); }
  });
  // No forecast is kept or guessed. With no signal the page says that nobody knows it. Asked of the network itself, never of the saved copy.
  var asking = 0;
  function signal() {
    var n = ++asking, ask = navigator.onLine === false ? Promise.resolve(false) : Promise.race([
      fetch('/favicon.svg?signal', { cache: 'no-store' }).then(function (r) { return r.ok; }, function () { return false; }),
      new Promise(function (y) { setTimeout(function () { y(false); }, 8000); })]);
    return ask.then(function (yes) { if (n !== asking) return; $('forecast').hidden = !yes; $('forecast-none').hidden = $('no-signal').hidden = yes; });
  }
  signal(); setInterval(function () { if (!document.hidden) signal(); }, 60000);
  addEventListener('online', signal); addEventListener('offline', signal);

  /* A newer version of this page: its worker asks which code runs here. While <html data-busy> is set (saving, looking around, directions), the reload waits */
  (function () {
    var me = document.documentElement.dataset, sw = navigator.serviceWorker, KEY = 'fresh-' + slug, waiting = false, latest = '';
    function say(words) {
      var p = document.getElementById('older');
      if (!p) { p = document.createElement('p'); p.id = 'older'; p.setAttribute('role', 'alert'); addEventListener('click', function () { setTimeout(place, 50); }); }
      p.textContent = words; place(p);
    }
    function place(p) {          // where it is seen: at the top of an open sheet, or under the red line
      p = p && p.id === 'older' ? p : document.getElementById('older'); var sheet = document.querySelector('.sheet:not([hidden])'), strip = document.querySelector('.strip');
      if (sheet) { if (sheet.firstChild !== p) sheet.insertBefore(p, sheet.firstChild); } else if (strip) { if (strip.nextSibling !== p) strip.parentNode.insertBefore(p, strip.nextSibling); } else document.body.insertBefore(p, document.body.firstChild);
    }
    function tried(v) { try { if (v) sessionStorage.setItem(KEY, v); return sessionStorage.getItem(KEY); } catch (e) { return v ? null : me.code; } }          // no memory: never reload in a circle
    function newer(words) {          // unless this very page is the newest one: only its copy for no signal is behind then
      var over = false, end = setTimeout(done, 10000);
      function done(t) { if (over) return; over = true; clearTimeout(end); if (!t || t.indexOf('data-code="' + me.code + '"') < 0) say(words); }
      fetch('/ski/' + slug, { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(done, function () { done(); });
    }
    function renew(code) {
      latest = code;          // while the page is busy a second new version may come: the last one counts
      if (code === me.code) return;
      if (tried() === code) return newer('A newer version of this map is out, but it could not be loaded. Words and warnings here may be old. Close this page and open it again with a signal.');
      if (me.busy) { say('A newer version of this map is ready. It loads when you are done here.'); if (!waiting) { waiting = true; setTimeout(function () { waiting = false; renew(latest); }, 1000); } return; }
      if (tried(code) !== code) return say('A newer version of this map is ready. Reload this page.');
      say('Loading a newer version of this map.'); location.reload();
    }
    if (!sw || !me.code) return;
    if (tried() === me.code) try { sessionStorage.removeItem(KEY); } catch (e) {}
    sw.addEventListener('message', function (e) { var d = e.data || {}; if (d.fresh !== slug) return; if (e.ports[0]) e.ports[0].postMessage(me.code); renew(d.code); });
    if (sw.startMessages) sw.startMessages();
    function watch(r) {
      if (!r) return;
      function installing() {
        var w = r.installing; if (!w || !r.active) return;
        var slow = setTimeout(no, 60000);
        function no() { newer('A newer version of this map may be out, but it has not loaded. Words and warnings here may be old. Open it with a good signal.'); }
        w.addEventListener('statechange', function () { if (w.state === 'installing') return; clearTimeout(slow); if (w.state === 'redundant') no(); });
      }
      installing(); r.addEventListener('updatefound', installing);
      function ask() {          // a page left open for days asks again when it is looked at. After a reload that brought the old page again it asks its worker too; never otherwise: a page just come from the network may be newer than its worker
        if (document.hidden) return;
        r.update().catch(function () {}); var t = tried(); if (r.active && t && t !== me.code) r.active.postMessage({ which: slug });
      }
      ask();
      document.addEventListener('visibilitychange', ask); addEventListener('online', ask);
    }
    (function find(n) { sw.getRegistration('/ski/' + slug).then(function (r) { if (r && r.scope.slice(-slug.length) === slug) watch(r); else if (n) setTimeout(function () { find(n - 1); }, 1000); }); })(60);
  })();
  function get(n) { return fetch((n === 'ground' ? files : base) + 'data/' + n + '.geojson').then(function (r) { if (!r.ok) throw new Error(n + ' ' + r.status); return r.json(); }); }
  if (!window.maplibregl) { toast('The map could not load. Check your signal and reload.', true); return; }
  Promise.all(['tiles', 'names', 'zones', 'lifts', 'tours', 'places'].map(get)).then(function (a) { start(a[0], { names: a[1], zones: a[2], lifts: a[3], tours: a[4], places: a[5] }); })
    .catch(function (e) { console.error(e); toast('The map could not load. Check your signal and reload.', true); });

  function canvas(w, h, draw) { var c = document.createElement('canvas'); c.width = w; c.height = h; var g = c.getContext('2d'); draw(g); return g.getImageData(0, 0, w, h); }
  // A square sign with a letter or a small picture. Pictures are plain shapes, so nothing has to load.
  var SIGN = {
    parking: ['#1f4fa8', function (g) { g.font = '700 34px system-ui, sans-serif'; g.textAlign = 'center'; g.fillText('P', 24, 36); }],
    bus: ['#5b2a86', function (g) { g.beginPath(); g.roundRect(11, 10, 26, 24, 4); g.fill(); g.fillRect(14, 34, 5, 5); g.fillRect(29, 34, 5, 5); g.fillStyle = '#5b2a86'; g.fillRect(14, 14, 20, 9); g.beginPath(); g.arc(17, 29, 2, 0, 7); g.arc(31, 29, 2, 0, 7); g.fill(); }],
    trailhead: ['#2f5d33', function (g) { g.lineWidth = 4; g.strokeStyle = '#fff'; g.lineCap = 'round'; g.beginPath(); g.moveTo(12, 38); g.bezierCurveTo(34, 32, 10, 24, 30, 18); g.stroke(); g.beginPath(); g.moveTo(30, 18); g.lineTo(30, 8); g.stroke(); g.beginPath(); g.moveTo(30, 7); g.lineTo(41, 11); g.lineTo(30, 16); g.fill(); }],
    hut: ['#7a4a1e', function (g) { g.beginPath(); g.moveTo(24, 9); g.lineTo(41, 25); g.lineTo(36, 25); g.lineTo(36, 38); g.lineTo(12, 38); g.lineTo(12, 25); g.lineTo(7, 25); g.closePath(); g.fill(); g.fillStyle = '#7a4a1e'; g.fillRect(20, 28, 8, 10); }],
    restroom: ['#0a5a6e', function (g) { g.font = '700 21px system-ui, sans-serif'; g.textAlign = 'center'; g.fillText('WC', 24, 32); }]
  };
  function joined(features) {
    var out = [], end = function (c) { return c[0].toFixed(5) + ',' + c[1].toFixed(5); };
    features.forEach(function (f) { (f.geometry.type === 'LineString' ? [f.geometry.coordinates] : f.geometry.coordinates).forEach(function (c) { out.push({ p: f.properties, c: c }); }); });
    for (var again = true; again;) {
      again = false;
      for (var i = 0; i < out.length && !again; i++) for (var j = i + 1; j < out.length && !again; j++) {
        var a = out[i], b = out[j]; if (a.p.name !== b.p.name || a.p.kind !== b.p.kind) continue;
        var a0 = end(a.c[0]), a1 = end(a.c[a.c.length - 1]), b0 = end(b.c[0]), b1 = end(b.c[b.c.length - 1]), c = a1 === b0 ? a.c.concat(b.c.slice(1)) : a1 === b1 ? a.c.concat(b.c.slice().reverse().slice(1)) : a0 === b1 ? b.c.concat(a.c.slice(1)) : a0 === b0 ? b.c.slice().reverse().concat(a.c.slice(1)) : null;
        if (c) { a.c = c; out.splice(j, 1); again = true; }
      }
    }
    return out.map(function (q, i) { return { type: 'Feature', properties: { i: i, name: q.p.name, kind: q.p.kind }, geometry: { type: 'LineString', coordinates: q.c } }; });
  }
  // The danger signs on the trail lines. Drawn here, words and all: no font and no picture has to load, so they are there with no signal too
  function danger(words) {
    var F = function (g, n) { g.font = '700 ' + n + 'px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'; }, wide = 0;
    if (words) canvas(1, 1, function (g) { F(g, 23); wide = Math.max(g.measureText(words[0]).width, g.measureText(words[1]).width); });
    var w = words ? Math.ceil(wide) + 78 : 56, h = words ? 70 : 52, img = canvas(w, h, function (g) {
      g.lineJoin = 'round';
      if (words) { g.fillStyle = '#ffd400'; g.strokeStyle = '#111'; g.lineWidth = 5; g.beginPath(); g.roundRect(3, 3, w - 6, h - 6, 10); g.fill(); g.stroke(); g.fillStyle = '#111'; F(g, 23); g.fillText(words[0], 64, 31); g.fillText(words[1], 64, 57); g.translate(6, 10); }
      g.beginPath(); g.moveTo(28, 5); g.lineTo(51, 46); g.lineTo(5, 46); g.closePath(); g.fillStyle = words ? '#111' : '#ffd400'; g.fill(); g.lineWidth = 5; g.strokeStyle = '#111'; g.stroke();
      g.fillStyle = words ? '#ffd400' : '#111'; g.fillRect(25.5, 18, 5, 15); g.fillRect(25.5, 36, 5, 5);
    }), yellow = 0, black = 0;
    // Some browsers hand back a blank or scrambled picture: that is no warning
    for (var i = 0; i < img.data.length; i += 4) { var d = img.data; if (d[i + 3] > 200) { if (d[i] > 235 && d[i + 1] > 190 && d[i + 2] < 60) yellow++; else if (d[i] < 50 && d[i + 1] < 50 && d[i + 2] < 50) black++; } }
    if (yellow < w * h * 0.1 || black < w * h * 0.1) throw new Error('the danger sign could not be drawn');
    return img;
  }
  function sign(kinds) {
    return canvas(kinds.length * 52 - 4, 48, function (g) {
      kinds.forEach(function (k, i) { g.save(); g.translate(i * 52, 0); g.fillStyle = '#fff'; g.beginPath(); g.roundRect(0, 0, 48, 48, 11); g.fill(); g.fillStyle = SIGN[k][0]; g.beginPath(); g.roundRect(3, 3, 42, 42, 9); g.fill(); g.fillStyle = '#fff'; SIGN[k][1](g); g.restore(); });
    });
  }
  function inside(p, geo) {          // is the spot in this zone? Holes count.
    return (geo.type === 'Polygon' ? [geo.coordinates] : geo.type === 'MultiPolygon' ? geo.coordinates : []).some(function (poly) {
      return poly.reduce(function (on, ring) {
        for (var i = 0, j = ring.length - 1; i < ring.length; j = i++) { var a = ring[i], b = ring[j]; if ((a[1] > p[1]) !== (b[1] > p[1]) && p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]) on = !on; }
        return on;
      }, false);
    });
  }

  function start(tiles, data) {
    var b = tiles.map, all = new maplibregl.LngLatBounds([b[0], b[1]], [b[2], b[3]]), src = function (d) { return { type: 'geojson', data: d }; };
    var missing = {};
    function miss(u, yes) { if (yes) missing[u] = true; else delete missing[u]; whole_view(); }
    var since = {}, lostNow = false, tried = 0;
    function whole_view() {
      var k = ['slope', 'aspect'].filter(function (n) { return map && map.getLayer(n) && map.getLayoutProperty(n, 'visibility') !== 'none'; })[0]; if (!k) { if (map && map.getLayer('slope')) $('lost').hidden = true; return; }
      var sc = map.style.sourceCaches[k], s = sc._source, now = Date.now(), wait = {}, bad = [], left = 0, unasked = false;
      map.transform.coveringTiles({ tileSize: s.tileSize, minzoom: s.minzoom, maxzoom: s.maxzoom, roundZoom: s.roundZoom, reparseOverscaled: s.reparseOverscaled, terrain: map.terrain }).forEach(function (id) {
        if (!s.hasTile(id)) return;
        var c = id.canonical, u = k + '/' + c.z + '/' + c.x + '/' + c.y + '.webp', e = sc._tiles[id.key]; if (e && e.state === 'loaded' && !missing[u]) return;
        if (!e) unasked = true; left++; wait[u] = since[u] || now; if (missing[u] || e && e.state === 'errored' || now - wait[u] > 3000) bad.push(id.key);
      });
      if (unasked) { map._sourcesDirty = true; map.triggerRepaint(); }          // the library has not looked for this picture since the view changed
      since = wait; if (left && (lostNow || bad.length)) { if (!lostNow) tried = now; lostNow = true; } else if (!left) lostNow = false;
      ['slope', 'aspect'].forEach(function (n) { var full = n === 'slope' ? 0.62 : 0.55, to = lostNow ? 0 : full; if (map.getPaintProperty(n, 'raster-opacity') !== to) map.setPaintProperty(n, 'raster-opacity', to); });
      $('lost').hidden = !lostNow;
      if (lostNow && now - tried > 8000) { tried = now; bad.forEach(function (key) { var e = sc._tiles[key]; if (e && e.state === 'errored') sc._reloadTile(key, 'reloading'); }); }          // the library does not ask again by itself
    }
    setInterval(function () { if (!document.hidden) whole_view(); }, 400);
    // Bytes that are no picture (cut off, or an error page sent as "200 OK") count as missing too
    function whole(b) { return !window.createImageBitmap ? b : createImageBitmap(new Blob([b], { type: 'image/webp' })).then(function (i) { var w = Math.min(i.width, i.height); if (i.close) i.close(); if (w < 256) throw new Error('not a slope picture'); return b; }); }
    maplibregl.addProtocol('shade', function (q, stop) {
      var u = q.url.slice(8), before = !!missing[u], late = setTimeout(function () { miss(u, true); }, 6000);
      return fetch(new URL(files, location.href).href + u, { signal: stop.signal }).then(function (r) { if (!r.ok) throw new Error('slope picture ' + r.status); return r.arrayBuffer(); }).then(whole)
        .then(function (b) { clearTimeout(late); miss(u, false); return { data: b }; }, function (e) { clearTimeout(late); miss(u, before || !stop.signal.aborted); throw e; });
    });
    var own = function (n) { var color = n === 'slope' || n === 'aspect'; return { type: 'raster', tiles: [(color ? 'shade://' : new URL(files, location.href).href) + n + '/{z}/{x}/{y}.webp'], tileSize: 256, minzoom: tiles[n][0], maxzoom: tiles[n][1], bounds: (n === 'slope' || n === 'aspect') && tiles.shade || tiles.bounds }; };
    data.tours = { type: 'FeatureCollection', features: joined(data.tours.features) };
    ['names', 'places'].forEach(function (k) { data[k].features.forEach(function (f, i) { f.properties.n = i; }); });
    data.places.features.forEach(function (f) { f.properties.icon = f.properties.kinds.join('-'); });
    map = window.skiMap = new maplibregl.Map({
      container: 'map', hash: 'v', bounds: all, fitBoundsOptions: { padding: 10 }, minZoom: 10.5, maxZoom: 18, maxBounds: [[b[0] - 0.07, b[1] - 0.05], [b[2] + 0.07, b[3] + 0.05]],
      maxPitch: 70, attributionControl: false,
      style: { version: 8, glyphs: location.origin + '/ski/app/fonts/{fontstack}/{range}.pbf',
        sources: { far: { type: 'raster', tiles: ['https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}'], tileSize: 256, maxzoom: 16 }, photo: own('photo'), topo: own('topo'), slope: own('slope'), aspect: own('aspect'),
          ground: src({ type: 'FeatureCollection', features: [] }), names: src(data.names), zones: src(data.zones), lifts: src(data.lifts), tours: Object.assign(src(data.tours), { tolerance: 0 }), places: src(data.places) },
        layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#eef1ee' } }, { id: 'far', type: 'raster', source: 'far', paint: { 'raster-brightness-min': 0.4 } }, { id: 'photo', type: 'raster', source: 'photo' }, { id: 'topo', type: 'raster', source: 'topo', layout: { visibility: 'none' } }] }
    });
    map.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: box.dataset.credit }), 'bottom-right');
    (function (c) { var a = document.createElement('a'); a.className = 'osm'; a.href = 'https://www.openstreetmap.org/copyright'; a.target = '_blank'; a.rel = 'noopener'; a.textContent = '© OpenStreetMap'; c.parentNode.insertBefore(a, c.nextSibling); fold(); })(document.querySelector('.maplibregl-ctrl-attrib'));
    map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');
    var geo = new maplibregl.GeolocateControl({ positionOptions: { enableHighAccuracy: true }, trackUserLocation: true });
    geo.on('error', function (e) { toast(e.code === 1 ? 'Location is turned off for this site.' : 'Your location could not be found.'); });
    geo.on('outofmaxbounds', function () { toast('You are outside this map.'); });
    map.addControl(geo, 'top-right'); map.addControl(new maplibregl.ScaleControl({ unit: 'imperial', maxWidth: 100 }), 'bottom-left');
    var warned = false, lost = false;
    map.on('error', function (e) { if (e.sourceId === 'far') return; if (!window.createImageBitmap && /^(slope|aspect)$/.test(e.sourceId)) miss(e.sourceId, true); console.error(e.error || e); if (!warned && /^(photo|topo)$/.test(e.sourceId)) { warned = true; toast('Part of the picture did not load.'); } });

    map.once('style.load', function () {
      var halo = { 'text-halo-color': '#fff', 'text-halo-width': 1.8 }, is = function (k) { return ['==', ['get', 'kind'], k]; }, z = function (a, p, c, q) { return ['interpolate', ['linear'], ['zoom'], a, p, c, q]; }, topo = { visibility: 'none' }, gk = function (k) { return ['==', ['get', 'k'], k]; };
      data.places.features.forEach(function (f) { if (!map.hasImage(f.properties.icon)) map.addImage(f.properties.icon, sign(f.properties.kinds), { pixelRatio: 2 }); });
      [['peak', '#17271d', function (g) { g.moveTo(16, 3); g.lineTo(30, 28); g.lineTo(2, 28); g.closePath(); }], ['pass', '#17271d', function (g) { g.moveTo(6, 4); g.quadraticCurveTo(18, 16, 6, 28); g.moveTo(26, 4); g.quadraticCurveTo(14, 16, 26, 28); }]].forEach(function (x) {
        map.addImage(x[0], canvas(32, 32, function (g) { g.beginPath(); x[2](g); g.lineJoin = g.lineCap = 'round'; g.strokeStyle = '#fff'; g.lineWidth = x[0] === 'pass' ? 9 : 4; g.stroke(); if (x[0] === 'pass') { g.strokeStyle = x[1]; g.lineWidth = 4.5; g.stroke(); } else { g.fillStyle = x[1]; g.fill(); } }), { pixelRatio: 2 });
      });
      map.addLayer({ id: 'contours', type: 'line', source: 'ground', minzoom: 13, filter: gk('minor'), layout: topo, paint: { 'line-color': '#9a7b58', 'line-opacity': 0.35, 'line-width': 0.7 } });
      map.addLayer({ id: 'contours-major', type: 'line', source: 'ground', filter: gk('major'), layout: topo, paint: { 'line-color': '#8a6a45', 'line-opacity': 0.6, 'line-width': z(12, 0.6, 16, 1.4) } });
      map.addLayer({ id: 'roads-case', type: 'line', source: 'ground', filter: gk('road'), layout: topo, paint: { 'line-color': '#7c858c', 'line-width': z(12, 1.8, 17, 9) } });
      map.addLayer({ id: 'roads', type: 'line', source: 'ground', filter: gk('road'), layout: topo, paint: { 'line-color': '#eceff1', 'line-width': z(12, 0.8, 17, 6.5) } });
      map.addLayer({ id: 'contour-names', type: 'symbol', source: 'ground', minzoom: 13.5, filter: gk('major'), layout: { visibility: 'none', 'symbol-placement': 'line', 'symbol-spacing': 420, 'text-field': ['concat', ['number-format', ['get', 'ft'], { locale: 'en-US' }], ' ft'], 'text-font': FONT, 'text-size': 11 }, paint: Object.assign({ 'text-color': '#7a5a36' }, halo) });
      map.addLayer({ id: 'slope', type: 'raster', source: 'slope', paint: { 'raster-opacity': 0.62, 'raster-opacity-transition': { duration: 0, delay: 0 }, 'raster-resampling': 'nearest', 'raster-fade-duration': 0 } });
      map.addLayer({ id: 'aspect', type: 'raster', source: 'aspect', layout: { visibility: 'none' }, paint: { 'raster-opacity': 0.55, 'raster-opacity-transition': { duration: 0, delay: 0 }, 'raster-resampling': 'nearest', 'raster-fade-duration': 0 } });
      var m = tiles.map, ring = [[m[0], m[1]], [m[2], m[1]], [m[2], m[3]], [m[0], m[3]], [m[0], m[1]]], far = [[m[0] - 1, m[1] - 0.6], [m[2] + 1, m[1] - 0.6], [m[2] + 1, m[3] + 0.6], [m[0] - 1, m[3] + 0.6], [m[0] - 1, m[1] - 0.6]];
      var gaps = []; for (var gx = m[0] - 0.12; gx < m[2] + 0.12; gx += 0.03) for (var gy = m[1] - 0.09; gy < m[3] + 0.09; gy += 0.02) if (gx < m[0] - 0.008 || gx > m[2] + 0.008 || gy < m[1] - 0.006 || gy > m[3] + 0.006) gaps.push({ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [gx, gy] } });
      map.addSource('cover', src({ type: 'FeatureCollection', features: [{ type: 'Feature', properties: { k: 'out' }, geometry: { type: 'Polygon', coordinates: [far, ring.slice().reverse()] } }, { type: 'Feature', properties: { k: 'edge' }, geometry: { type: 'LineString', coordinates: ring } }] }));
      map.addSource('gaps', src({ type: 'FeatureCollection', features: gaps }));
      map.addLayer({ id: 'cover', type: 'fill', source: 'cover', filter: ['==', ['get', 'k'], 'out'], paint: { 'fill-color': '#5f666b', 'fill-opacity': 0.6 } });
      map.addLayer({ id: 'cover-edge', type: 'line', source: 'cover', filter: ['==', ['get', 'k'], 'edge'], paint: { 'line-color': '#111', 'line-width': 2.4 } });
      map.addLayer({ id: 'private', type: 'fill', source: 'zones', filter: is('private'), paint: { 'fill-color': '#ffffff', 'fill-opacity': 0.2 } });
      map.addLayer({ id: 'private-line', type: 'line', source: 'zones', filter: is('private'), paint: { 'line-color': '#5a4632', 'line-width': 0.9, 'line-opacity': 0.8, 'line-dasharray': [2, 2] } });
      map.addLayer({ id: 'wild-line', type: 'line', source: 'zones', filter: is('wild'), paint: { 'line-color': '#0d6b3a', 'line-width': 2.4, 'line-dasharray': [5, 1.5, 1, 1.5] } });
      map.addLayer({ id: 'udot-case', type: 'line', source: 'zones', filter: is('udot'), paint: { 'line-color': '#fff', 'line-width': ['case', ['get', 'main'], 4.4, 3.4], 'line-opacity': 0.8 } });
      map.addLayer({ id: 'udot-small', type: 'line', source: 'zones', filter: ['==', ['get', 'main'], false], paint: { 'line-color': '#d0006f', 'line-width': 1.8, 'line-dasharray': [1.2, 1.2] } });
      map.addLayer({ id: 'udot-line', type: 'line', source: 'zones', filter: ['==', ['get', 'main'], true], paint: { 'line-color': '#d0006f', 'line-width': 2.2, 'line-dasharray': [3, 1.6] } });
      map.addLayer({ id: 'resort-case', type: 'line', source: 'zones', filter: is('resort'), paint: { 'line-color': '#fff', 'line-width': 3.4, 'line-opacity': 0.55 } });
      map.addLayer({ id: 'resort-line', type: 'line', source: 'zones', filter: is('resort'), paint: { 'line-color': '#123c7c', 'line-width': 1.9, 'line-dasharray': [7, 2, 1.2, 2, 1.2, 2] } });
      map.addLayer({ id: 'lift-lines', type: 'line', source: 'lifts', paint: { 'line-color': '#3c454b', 'line-width': z(12, 0.8, 16, 1.8), 'line-opacity': 0.75 } });
      map.addLayer({ id: 'tours-case', type: 'line', source: 'tours', layout: topo, paint: { 'line-color': '#111', 'line-width': z(11, 3.6, 15, 6) } });
      map.addLayer({ id: 'tours', type: 'line', source: 'tours', layout: topo, paint: { 'line-color': '#ffd400', 'line-width': z(11, 2, 15, 3.4), 'line-dasharray': [2, 1.6] } });
      map.addLayer({ id: 'hit-tours', type: 'line', source: 'tours', layout: topo, paint: { 'line-color': '#000', 'line-opacity': 0, 'line-width': 24 } });
      var along = function (field, size, away) { return { 'symbol-placement': 'line', 'text-field': field, 'text-font': FONT, 'text-size': size, 'text-offset': [0, away], 'text-max-angle': 35, 'symbol-spacing': 420, 'text-padding': 6 }; };
      map.addLayer({ id: 'cover-names', type: 'symbol', source: 'gaps', layout: { 'text-field': 'no slope data here', 'text-font': FONT, 'text-size': 12, 'text-max-width': 7, 'text-padding': 12 }, paint: { 'text-color': '#fff', 'text-halo-color': '#22282c', 'text-halo-width': 1.6 } });
      map.addLayer({ id: 'udot-names', type: 'symbol', source: 'zones', minzoom: 12, filter: is('udot'), layout: along(/:$/.test(WORDS.closureLine) ? ['concat', WORDS.closureLine + ' ', ['get', 'name']] : WORDS.closureLine, 11, 1), paint: Object.assign({ 'text-color': '#a00056' }, halo) });
      map.addSource('blast', src({ type: 'FeatureCollection', features: data.zones.features.filter(function (f) { return f.properties.kind === 'udot'; }).map(function (f) {
        var c = f.geometry.coordinates; while (typeof c[0][0] !== 'number') c = c[0];
        var n = c.length - 1, at = [0, 0]; for (var i = 0; i < n; i++) { at[0] += c[i][0] / n; at[1] += c[i][1] / n; }
        return { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: at } };
      }) }));
      map.addLayer({ id: 'blast', type: 'circle', source: 'blast', paint: { 'circle-radius': 7, 'circle-color': '#d0006f', 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
      map.addLayer({ id: 'blast-names', type: 'symbol', source: 'blast', layout: { 'text-field': 'Blasting equipment: stay away', 'text-font': FONT, 'text-size': 12, 'text-offset': [0, 1], 'text-anchor': 'top', 'text-max-width': 9 }, paint: Object.assign({ 'text-color': '#a00056' }, halo) });
      map.addLayer({ id: 'wild-names', type: 'symbol', source: 'zones', minzoom: 12, filter: is('wild'), layout: along(['get', 'name'], 11.5, 1), paint: Object.assign({ 'text-color': '#0b5a31' }, halo) });
      map.addLayer({ id: 'resort-names', type: 'symbol', source: 'zones', minzoom: 11.5, filter: is('resort'), layout: along(['concat', ['get', 'name'], ' boundary'], 12, 1), paint: Object.assign({ 'text-color': '#123c7c' }, halo) });
      map.addLayer({ id: 'tour-names', type: 'symbol', source: 'tours', minzoom: 12, layout: along(['concat', ['get', 'name'], ' (', ['match', ['get', 'kind'], 'usfs', WORDS.usfsShort, 'alta', WORDS.altaShort, WORDS.osmShort], ')'], 11, 1), paint: Object.assign({ 'text-color': ['match', ['get', 'kind'], 'usfs', '#3a4551', '#4a3826'] }, halo) });
      map.addLayer({ id: 'lift-names', type: 'symbol', source: 'lifts', minzoom: 14, filter: ['!=', ['get', 'name'], ''], layout: along(['get', 'name'], 11, 0.9), paint: Object.assign({ 'text-color': '#3c454b' }, halo) });
      map.addLayer({ id: 'places', type: 'symbol', source: 'places', minzoom: 11.5, layout: { 'icon-image': ['get', 'icon'], 'icon-size': z(12, 0.55, 15, 0.95), 'icon-padding': 1, 'symbol-sort-key': ['match', ['at', 0, ['get', 'kinds']], 'trailhead', 0, 'parking', 1, 'bus', 2, 3], 'text-field': ['step', ['zoom'], '', 14, ['get', 'name']], 'text-font': FONT, 'text-size': 12, 'text-variable-anchor': ['left', 'right', 'top', 'bottom'], 'text-radial-offset': 2.2, 'text-max-width': 11, 'text-optional': true }, paint: Object.assign({ 'text-color': '#12306b' }, halo) });
      var italic = ['match', ['get', 'kind'], ['lake', 'creek'], '#0c4f8a', '#22301f'];
      map.addLayer({ id: 'names-area', type: 'symbol', source: 'names', minzoom: 12, filter: ['all', ['!=', ['get', 'kind'], 'peak'], ['!=', ['get', 'kind'], 'pass']], layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': z(12, 11.5, 16, 15), 'text-letter-spacing': 0.06, 'text-max-width': 9, 'text-padding': 4 }, paint: Object.assign({ 'text-color': italic }, halo) });
      ['peak', 'pass'].forEach(function (k) {
        map.addLayer({ id: 'names-' + k, type: 'symbol', source: 'names', minzoom: k === 'pass' ? 10.5 : 11.3, filter: is(k), layout: { 'symbol-sort-key': ['match', ['get', 'name'], WORDS.first, 0, WORDS.second, 1, 2], 'icon-image': k, 'icon-size': z(11, 0.7, 15, 1), 'text-field': ['step', ['zoom'], ['get', 'name'], 12.6, ['concat', ['get', 'name'], '\n', ['number-format', ['get', 'ft'], { locale: 'en-US' }], ' ft']], 'text-font': FONT, 'text-size': z(11, k === 'pass' ? 12.5 : 11.5, 16, 15), 'text-variable-anchor': k === 'pass' ? ['left', 'right', 'bottom', 'top'] : ['bottom', 'top', 'right', 'left'], 'text-radial-offset': 0.9, 'text-justify': 'auto', 'text-max-width': 9, 'text-padding': 3 }, paint: Object.assign({ 'text-color': '#0d1f14' }, { 'text-halo-color': '#fff', 'text-halo-width': 2.2 }) });
      });

      /* ---------- the danger warning on every trail line. No warning, no line */
      var lines = null, tours = data.tours.features;          // lines: null while waiting, true when shown, false when the warning cannot be drawn
      function noLines(e) {
        console.error(e); lines = false; placed = []; try { show(); } catch (x) { over.hidden = true; } if (!tours.length) return;
        ['tours-case', 'tours', 'tour-names', 'hit-tours'].forEach(function (l) { if (map.getLayer(l)) map.setLayoutProperty(l, 'visibility', 'none'); });
        if ($('sw-tours')) { $('sw-tours').checked = false; $('sw-tours').disabled = true; }
        if ($('dashed')) { $('dashed').textContent = 'The trail lines are hidden: their danger warning could not be drawn.'; $('dashed').hidden = false; }
      }
      map.setLayoutProperty('tour-names', 'visibility', 'none');
      function yesLines() {
        if (lines !== null || !over || !map.isSourceLoaded('tours')) return;
        lines = true; if ($('sw-tours')) SW.tours.forEach(function (l) { map.setLayoutProperty(l, 'visibility', $('sw-tours').checked ? 'visible' : 'none'); });
        everyLine(); map.once('render', everyLine); setTimeout(everyLine, 300); setTimeout(everyLine, 700);
      }
      function between(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
      // tools/backcountry_lines.js, put into every backcountry page by tools/import_backcountry.py: no part of a trail line that can be seen is without its sign.
      // The signs are drawn by this page itself, on a picture of its own that lies right over the map and under every button and box. The lines are never cut:
      // every stretch between two buttons, boxes or ridges gets its own sign: on it, a smaller one on it, beside it, or on the nearest free place, with a thin black and white line that leads to it (never yellow: it must not look like a trail).
      var placed = [], over = null, pen = null, plates = [], EDGE = 6, ROOM = [[14, 13], null];          // ROOM: half the size of the small sign and of the one with words
      function overlay(small, words) {
        over = document.createElement('canvas'); pen = over.getContext('2d'); if (!pen) throw new Error('no picture for the danger signs');
        over.id = 'signs'; over.setAttribute('aria-hidden', 'true'); over.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none';
        plates = [small, words].map(function (d) { var c = document.createElement('canvas'); c.width = d.width; c.height = d.height; c.getContext('2d').putImageData(d, 0, 0); return c; });
        ROOM = plates.map(function (c) { return [c.width / 4, c.height / 4]; });
        map.getCanvas().insertAdjacentElement('afterend', over);
      }
      // The signs where they belong now: with every picture of the map, so they move with their lines
      function show() {
        if (!over) return;
        var W = box.clientWidth, H = box.clientHeight, r = window.devicePixelRatio || 1;
        if (over.width !== Math.round(W * r) || over.height !== Math.round(H * r)) { over.width = Math.round(W * r); over.height = Math.round(H * r); over.style.width = W + 'px'; over.style.height = H + 'px'; }
        pen.setTransform(r, 0, 0, r, 0, 0); pen.imageSmoothingQuality = 'high'; pen.clearRect(0, 0, W, H);
        if (lines !== true) return;
        placed.forEach(function (g) { var q = map.project(g.at); g.lx = q.x; g.ly = q.y; g.x = q.x + g.dx; g.y = q.y + g.dy; });
        placed.forEach(function (g) { if (g.to) { g.x = g.to.x; g.y = g.to.y; } });
        [[4.4, '#fff'], [1.8, '#111']].forEach(function (s) {          // the line that leads from a stretch to its sign
          pen.lineWidth = s[0]; pen.strokeStyle = pen.fillStyle = s[1]; pen.lineCap = 'round';
          placed.forEach(function (g) { if (!g.lead) return; pen.beginPath(); pen.moveTo(g.lx, g.ly); pen.lineTo(g.x, g.y); pen.stroke(); pen.beginPath(); pen.arc(g.lx, g.ly, s[0], 0, 7); pen.fill(); });
        });
        placed.forEach(function (g) { if (g.kind !== null) pen.drawImage(plates[g.kind], Math.round((g.x - g.half[0]) * r) / r, Math.round((g.y - g.half[1]) * r) / r, g.half[0] * 2, g.half[1] * 2); });
        over._at = placed;          // for the sign check
      }
      // The sign, or the line that leads to it, under a finger
      function signAt(q, by) {
        by = by || 1; if (lines !== true || map.getLayoutProperty('tours', 'visibility') === 'none') return [];
        return placed.filter(function (g) {
          if (g.kind !== null && Math.abs(q.x - g.x) <= g.half[0] + by && Math.abs(q.y - g.y) <= g.half[1] + by) return true;
          if (!g.lead) return false;
          var x = g.x - g.lx, y = g.y - g.ly, t = Math.max(0, Math.min(1, ((q.x - g.lx) * x + (q.y - g.ly) * y) / (x * x + y * y || 1))); return Math.hypot(q.x - g.lx - t * x, q.y - g.ly - t * y) <= by + 5;
        }).map(function (g) { return { properties: tours[g.i].properties }; });
      }
      // What the ground hides, for the whole picture at once: the map library's own picture of which spot lies under each pixel. null: it cannot be read now
      function hills() {
        var t = map.terrain, p = map.painter; if (!t || map.getPitch() < 5) return null;
        var gl = p.context.gl, w = Math.round(p.width / devicePixelRatio), h = Math.round(p.height / devicePixelRatio), d = new Uint8Array(w * h * 4);
        p.context.bindFramebuffer.set(t.getFramebuffer('coords').framebuffer); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); p.context.bindFramebuffer.set(null);
        var size = t._coordsTextureSize, near = 60 + 8 * 78271.5 / Math.pow(2, map.getZoom());
        return function (x, y, at) {
          var k = ((h - Math.round(y) - 1) * w + Math.round(x)) * 4, id = t.coordsIndex[255 - d[k + 3]]; if (!id || !(k >= 0 && k < d.length)) return true;
          var tile = t.sourceCache.getTileByID(id); if (!tile) return true;
          var c = tile.tileID.canonical, n = Math.pow(2, c.z) * size;
          return new maplibregl.MercatorCoordinate((c.x * size + d[k] + ((d[k + 2] >> 4) << 8)) / n, (c.y * size + d[k + 1] + ((d[k + 2] & 15) << 8)) / n).toLngLat().distanceTo(new maplibregl.LngLat(at[0], at[1])) > near;
        };
      }
      function everyLine() {
        if (lines !== true || !over) return;
        try { look(); show(); proof(); } catch (e) { noLines(e); }          // no sign, no line
      }
      // A browser that hands back an empty picture shows no warning
      function proof() {
        if (map.isMoving()) return;
        var g = placed.filter(function (g) { return g.kind !== null && g.x > 20 && g.y > 20 && g.x < box.clientWidth - 20 && g.y < box.clientHeight - 20; })[0]; if (!g) return;
        var r = over.width / box.clientWidth, d = pen.getImageData(Math.round((g.x - 12) * r), Math.round((g.y - 11) * r), Math.round(24 * r), Math.round(22 * r)).data, ink = 0;
        for (var i = 0; i < d.length; i += 4) if (d[i + 3] > 200) ink++;
        if (ink < d.length / 4 * 0.2) throw new Error('the danger signs are not drawn');
      }
      // A sheet that covers nearly all of the map leaves only slits between the buttons: then the small row of slope colors, and a popup left open behind the sheet, give their place to a sign, until the sheet closes (the key repeats those colors)
      var tucked = false;
      // The picture of the signs over every button and box, while one of them has no other place. It takes no taps
      function above(on) {
        var up = over.parentNode === document.body;
        if (on) { var m = box.getBoundingClientRect(); over.style.position = 'fixed'; over.style.left = m.left + 'px'; over.style.top = m.top + 'px'; over.style.zIndex = '2147483647'; if (!up) document.body.appendChild(over); }
        else if (up) { over.style.position = 'absolute'; over.style.left = over.style.top = '0'; over.style.zIndex = ''; map.getCanvas().insertAdjacentElement('afterend', over); }
      }
      function sheet() { return Array.prototype.some.call(document.querySelectorAll('.sheet'), function (e) { return !e.hidden && e.offsetHeight > 0; }); }
      function tuck(on) { tucked = on; document.querySelectorAll('.mini,.maplibregl-popup').forEach(function (e) { e.style.visibility = on ? 'hidden' : ''; }); }
      function look() {
        if (tucked && !sheet()) tuck(false);
        if (map.getLayoutProperty('tours', 'visibility') === 'none') { placed = []; above(false); return; }          // no sign without its line either
        var moving = map.isMoving(), step = moving ? 3 : 2, W = box.clientWidth, H = box.clientHeight, m = box.getBoundingClientRect(), top = map.getCanvas(), kept = [], wide = [], hid = hills(), fine = false;          // fine: the room is looked for in steps of 2 px, for the slits a sheet leaves
        function bare(x, y) {          // the map itself is on top here: no key, button or box
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = Math.min(W - 1, Math.round(x)), b = Math.min(H - 1, Math.round(y)), k = b * 4096 + a; return k in kept ? kept[k] : kept[k] = document.elementFromPoint(m.left + a + 0.5, m.top + b + 0.5) === top;          // to the pixel: a slit between two buttons is 8 px wide
        }
        function clear(x, y) {          // the same in steps of 4 px, for the room of a sign
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = x >> 2, b = y >> 2, k = b * 4096 + a; return k in wide ? wide[k] : wide[k] = document.elementFromPoint(m.left + a * 4 + 2, m.top + b * 4 + 2) === top;
        }
        function shows(x, y) { return bare(x, y) || !moving && (bare(x - 3, y) || bare(x + 3, y) || bare(x, y - 3) || bare(x, y + 3)); }          // the line is some pixels wide
        function behind(x, y, at, here) {          // behind a ridge: only when the ground 2 px to every side says so too. here: this very spot alone
          return !!hid && (here ? [[0, 0]] : [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]]).every(function (d) { return hid(Math.max(0, Math.min(W - 1, x + d[0])), Math.max(0, Math.min(H - 1, y + d[1])), at); });
        }
        // Room for a whole sign and 6 px more on every side, with no key, button or box over any of it, and no other sign
        function whole(x, y, half, others) {
          for (var o = 0; o < others.length; o++) if (others[o].kind !== null && Math.abs(x - others[o].x) < half[0] + others[o].half[0] + 2 && Math.abs(y - others[o].y) < half[1] + others[o].half[1] + 2) return false;
          var w = half[0] + EDGE + (fine ? 1 : 2), h = half[1] + EDGE + (fine ? 1 : 2), nx = Math.ceil(w / (fine ? 2 : 4)), ny = Math.ceil(h / (fine ? 2 : 4));          // 2 px more, for the steps of 4
          if (x - w + 2 < 0 || y - h + 2 < 0 || x + w - 2 > W || y + h - 2 > H) return false;
          for (var a = 0; a <= nx; a++) for (var b = 0; b <= ny; b++) if (!(fine ? bare : clear)(Math.max(0, Math.min(W - 1, x - w + 2 * w * a / nx)), Math.max(0, Math.min(H - 1, y - h + 2 * h * b / ny)))) return false;
          return true;
        }
        var all = [];
        tours.forEach(function (f, i) {
          var c = f.geometry.coordinates, runs = [], run = null, gap = 0, b = map.project(c[0]), far = 0, lx = b.x, ly = b.y;
          for (var s = 1; s < c.length; s++) {
            var a = b; b = map.project(c[s]);
            var dx = b.x - a.x, dy = b.y - a.y, t0 = 0, t1 = 1;
            [[-dx, a.x + 3], [dx, W + 3 - a.x], [-dy, a.y + 3], [dy, H + 3 - a.y]].forEach(function (e) { if (!e[0]) { if (e[1] < 0) t1 = -1; } else if (e[0] < 0) t0 = Math.max(t0, e[1] / e[0]); else t1 = Math.min(t1, e[1] / e[0]); });
            if (!(t0 <= t1)) { run = null; continue; }
            if (t0 > 0) run = null;
            for (var j = 0, n = Math.max(1, Math.ceil(Math.hypot(dx, dy) * (t1 - t0) / step)); j <= n; j++) {
              var t = t0 + (t1 - t0) * j / n, x = a.x + dx * t, y = a.y + dy * t, here = between(c[s - 1], c[s], t);
              if (shows(x, y) && !behind(x, y, here)) {
                if (bare(x, y)) { if (gap * step > 8) run = null; gap = 0; } else gap++;          // only the edge of the line looks out beside a box: that does not join the stretches before and after it
                if (!run) runs.push(run = []); far += Math.hypot(x - lx, y - ly); lx = x; ly = y; run.push({ x: x, y: y, at: here, p: s - 1 + t, open: bare(x, y) && !behind(x, y, here, true), far: far });
              } else if (run && ++gap * step > 12) { run = null; gap = 0; }
            }
            if (t1 < 1) run = null;
          }
          // Each piece in the open gets a sign of its own, never hung on a spot under a button, past the edge or behind a ridge. A piece is cut wherever 8 px or more are not in the open; what only looks out
          // at an edge counts when it is 6 px long or no other piece is there
          runs.forEach(function (r) {
            var cut = [], piece = null;
            r.forEach(function (e, n) { if (!piece || piece.open !== e.open || e.far - r[n - 1].far > 5) { piece = []; piece.open = e.open; cut.push(piece); } piece.push(e); });
            var open = cut.filter(function (c) { return c.open; }), all1 = [];
            cut.forEach(function (c) {
              var before = all1[all1.length - 1];
              if (c.open && before && before.open && c[0].far - before[before.length - 1].far < 8) c.forEach(function (e) { before.push(e); });
              else if (c.open || c.length > 2 || !open.length && c.length === Math.max.apply(null, cut.map(function (q) { return q.length; }))) all1.push(c);
            });
            all1.forEach(function (c) { all.push({ i: i, r: c, size: c.length * step }); });
          });
        });
        function sized(k, by) { return [ROOM[k][0] * by, ROOM[k][1] * by]; }
        // The true spot on the line under a point of the screen: in 3D the middle of a long piece is not the middle of its picture
        function spot(i, e) {
          var c = tours[i].geometry.coordinates, k = Math.min(c.length - 2, Math.floor(e.p)), a = map.project(c[k]), b = map.project(c[k + 1]), dx = b.x - a.x, dy = b.y - a.y, lo = 0, hi = 1, at = e.at;
          if (Math.hypot(dx, dy) < 20) return at;
          for (var n = 0; n < 12; n++) { var t = (lo + hi) / 2, q; at = between(c[k], c[k + 1], t); q = map.project(at); if ((q.x - e.x) * dx + (q.y - e.y) * dy > 0) hi = t; else lo = t; }
          return at;
        }
        function put(run, e, x, y, k, half) { return { i: run.i, at: spot(run.i, e), lx: e.x, ly: e.y, dx: x - e.x, dy: y - e.y, x: x, y: y, kind: k, half: half, lead: Math.hypot(x - e.x, y - e.y) > 15 }; }
        // A sign of this very trail: a tap on it gives this trail's details. Another trail's sign counts only with a line that leads to it
        function has(run, others) { return others.some(function (g) { return g.kind !== null && g.i === run.i && run.r.some(function (e) { return Math.hypot(e.x - g.x, e.y - g.y) < 14; }) || g.run === run; }); }
        // The first place on a stretch with room, looked for from one spot of it outward
        function on(run, from, k, half, others, most) {
          for (var d = 0, n = run.r.length; d < n && d * step <= most; d++) for (var s = d ? -1 : 1; s <= 1; s += 2) { var e = run.r[from + s * d]; if (e && whole(e.x, e.y, half, others)) return put(run, e, e.x, e.y, k, half); }
          return null;
        }
        // words: signs with words too. extra: more than one sign on a long stretch. by: how big the small ones are
        function plan(words, extra, by) {
          var out = [], half = sized(0, by), poor = 0, none = false;
          if (moving && words) placed.forEach(function (g) {          // while the map moves a sign stays where it is for as long as it can
            if (g.kind === null) return;
            var q = map.project(g.at), x = q.x + g.dx, y = q.y + g.dy;
            var run = all.filter(function (a) { return a.i === g.i && a.r.some(function (e) { return Math.hypot(e.x - q.x, e.y - q.y) < 8; }); })[0];
            if (run && whole(x, y, g.half, out) && !out.some(function (o) { return o.i === g.i && Math.hypot(o.x - x, o.y - y) < 80; })) out.push({ i: g.i, at: g.at, lx: q.x, ly: q.y, dx: g.dx, dy: g.dy, x: x, y: y, kind: g.kind, half: g.half, lead: g.lead, run: g.lead ? run : null });
          });
          else if (words) all.forEach(function (run) { if (run.size < 60) return; var g = on(run, run.r.length >> 1, 1, ROOM[1], out, run.size / 3); if (g && run.r.some(function (e) { return Math.abs(e.x - g.x) > g.half[0] + 8 || Math.abs(e.y - g.y) > g.half[1] + 8; })) out.push(g);          // never a sign that hides the whole of its line
          });
          if (extra) all.forEach(function (run) {
            for (var n = Math.round(run.size / 150), j = 0; j < n; j++) {
              var from = Math.floor((j + 0.5) / n * run.r.length), e = run.r[from]; if (out.some(function (g) { return g.i === run.i && Math.hypot(g.x - e.x, g.y - e.y) < 75 + (g.kind ? 50 : 0); })) continue;
              var g = on(run, from, 0, half, out, 60); if (g) out.push(g);
            }
          });
          all.forEach(function (run) {
            if (has(run, out)) return;
            var mid = run.r.length >> 1, g = on(run, mid, 0, half, out, 1e9) || on(run, mid, 0, sized(0, 0.75), out, 1e9), ends = [run.r[mid], run.r[0], run.r[run.r.length - 1]];
            for (var far = 20; !g && far <= 48; far += 7) for (var k = 0; k < 16 && !g; k++) ends.forEach(function (e) { var x = e.x + far * Math.cos(k * Math.PI / 8), y = e.y + far * Math.sin(k * Math.PI / 8); if (!g && whole(x, y, half, out)) g = put(run, e, x, y, 0, half); });
            if (!g) {          // the nearest free place anywhere
              var spots = []; for (var x = 24; x < W - 20; x += 12) for (var y = fine ? 14 : 24; y < H - (fine ? 14 : 20); y += fine ? 3 : 12) spots.push([Math.hypot(x - ends[0].x, y - ends[0].y), x, y]);
              spots.sort(function (a, b) { return a[0] - b[0]; });
              for (var s = 0; s < spots.length && !g; s++) if (whole(spots[s][1], spots[s][2], half, out)) g = put(run, ends[0], spots[s][1], spots[s][2], 0, half);
              // Several slits beside one another, as between buttons, share a sign that is about as near: each has its own line to it. The same where no place is free on the whole map
              var far2 = function (o) { return Math.hypot(o.x - ends[0].x, o.y - ends[0].y); }, near = out.filter(function (o) { return o.kind !== null; }).sort(function (a, b) { return far2(a) - far2(b); })[0];
              if (near && (!g || far2(near) < far2(g) + 60)) { if (!g) poor++; g = put(run, ends[0], near.x, near.y, null, [0, 0]); g.lead = true; g.to = near; }
              else if (!g) {          // not one free place on the whole map: the sign lies over the buttons and boxes then (above), never under them
                poor++; none = true; var hf = sized(0, 0.75); g = put(run, ends[0], Math.max(hf[0] + 2, Math.min(W - hf[0] - 2, ends[0].x)), Math.max(hf[1] + 2, Math.min(H - hf[1] - 2, ends[0].y)), 0, hf);
              }
            }
            g.run = run; out.push(g);
          });
          return { out: out, poor: poor, none: none };
        }
        var got = plan(true, true, 1);
        if (got.poor) got = plan(false, false, 1);
        if (got.poor) got = plan(false, false, 0.75);
        if (got.poor) { fine = true; got = plan(false, false, 0.75); if (got.poor) got = plan(false, false, 0.65); }
        if (got.poor && !tucked && sheet()) { tuck(true); look(); return; }
        placed = got.out;
        above(got.none);
      }
      // A box or the key that opens, closes, fills or folds covers or uncovers lines: look again, soon and once more when it has settled
      var soonest = 0, later = 0, last = 0;
      function lookSoon() {
        clearTimeout(later); later = setTimeout(everyLine, 400);
        if (!soonest) soonest = setTimeout(function () { soonest = 0; last = Date.now(); everyLine(); }, Math.max(30, 150 - (Date.now() - last)));
      }
      new MutationObserver(lookSoon).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'hidden', 'open'] });
      try {
        overlay(danger(), danger(['AVALANCHE TERRAIN', 'Not a safe route'])); map.on('render', function () { try { show(); } catch (e) { noLines(e); } });
        map.on('sourcedata', function (e) { if (e.sourceId === 'tours') yesLines(); });
        map.on('idle', function () { yesLines(); everyLine(); }); map.on('depth', function () { setTimeout(everyLine, 100); }); map.on('moveend', lookSoon); map.on('resize', lookSoon); document.addEventListener('click', lookSoon);
        var soon = 0; map.on('move', function () { if (!soon) soon = setTimeout(function () { var t = Date.now(); everyLine(); setTimeout(function () { soon = 0; }, Math.min(100, Date.now() - t)); }, 40); });
      } catch (e) { noLines(e); }

      /* ---------- slope angle, facing, or neither */
      var LIMIT = { slope: 'Uncolored ground can be steep: the grid can miss steep spots, or colors may be missing.', aspect: 'These colors show the way the ground faces, not how steep it is.', none: 'Colors are off: steep ground is not marked.' };
      function fold(yes) { $('over').classList.toggle('folded', yes); $('fold').setAttribute('aria-expanded', !yes); }
      $('fold').addEventListener('click', function () { fold($('fold').getAttribute('aria-expanded') === 'true'); });
      document.querySelector('.maplibregl-ctrl-attrib').addEventListener('toggle', function () { if (this.open && innerHeight < 700) fold(true); });          // no room for both on a short screen
      // A very short screen starts folded: the open key would push its own button off the picture. Open credits keep it folded too
      function shade(k) { var c = document.querySelector('.maplibregl-ctrl-attrib'); fold(innerHeight < 480 || innerWidth < 500 || innerHeight < 700 && !!(c && c.open && c.classList.contains('maplibregl-compact-show'))); $('limit').textContent = LIMIT[k]; ['slope', 'aspect', 'none'].forEach(function (n) { $('by-' + n).setAttribute('aria-pressed', String(n === k)); if (map.getLayer(n)) map.setLayoutProperty(n, 'visibility', n === k ? 'visible' : 'none'); $('mini-' + n) && ($('mini-' + n).hidden = n !== k); }); }
      ['slope', 'aspect', 'none'].forEach(function (k) { $('by-' + k).addEventListener('click', function () { shade(k); }); }); shade('slope');
      /* ---------- photo or topo */
      var bg = 'photo', have = false;
      function background(k) {
        bg = k; ['photo', 'far'].forEach(function (l) { map.setLayoutProperty(l, 'visibility', k === 'photo' ? 'visible' : 'none'); });
        ['topo', 'contours', 'contours-major', 'contour-names', 'roads-case', 'roads'].forEach(function (l) { map.setLayoutProperty(l, 'visibility', k === 'topo' ? 'visible' : 'none'); });
        $('bg').querySelector('span').textContent = k === 'photo' ? 'Topo' : 'Photo';
        if (k === 'topo' && !have) { have = true; get('ground').then(function (g) { map.getSource('ground').setData(g); }).catch(function (e) { have = false; console.error(e); }); }
      }
      $('bg').addEventListener('click', function () { background(bg === 'photo' ? 'topo' : 'photo'); });
      /* ---------- switches in the key */
      var SW = { resorts: ['resort-case', 'resort-line', 'resort-names'], lifts: ['lift-lines', 'lift-names'], udot: ['udot-case', 'udot-line', 'udot-small', 'udot-names'], wild: ['wild-line', 'wild-names'], priv: ['private', 'private-line'], tours: ['tours-case', 'tours', 'tour-names', 'hit-tours'], places: ['places'], names: ['names-area', 'names-peak', 'names-pass'] };
      Object.keys(SW).filter(function (k) { return $('sw-' + k); }).forEach(function (k) { $('sw-' + k).addEventListener('change', function (ev) { if (k === 'tours' && !lines) return; SW[k].forEach(function (l) { map.setLayoutProperty(l, 'visibility', ev.target.checked ? 'visible' : 'none'); }); }); });

      /* ---------- a tap: what is here, how steep, which way it faces, whose rules */
      function here(at, title, lines, ft) {
        if (open) open.remove();
        var p = [at.lng, at.lat], d = el('div');
        // In every box, whatever was tapped or found: first the danger, with the way to today's forecast
        var line = (lines || []).some(function (t) { return t.indexOf(WORDS.danger) >= 0; });
        var red = el('p', (line ? WORDS.danger : 'Danger: avalanche terrain. No route is safe because it is on this map.') + ' ', 'danger'), ask = document.querySelector('.strip a').cloneNode(true); red.appendChild($('forecast').hidden ? el('span', $('forecast-none').textContent) : ask); d.appendChild(red);
        if (line) lines = lines.map(function (t) { return t.replace(WORDS.danger, '').replace('  ', ' ').trim(); }).filter(Boolean);
        d.appendChild(el('strong', title || 'This spot'));
        var num = el('p', height ? 'Reading the slope…' : 'The slope is still loading: tap again in a moment.', 'slope'); d.appendChild(num);
        (lines || []).forEach(function (t) { d.appendChild(el('p', t)); });
        var In = data.zones.features.filter(function (f) { return inside(p, f.geometry); }), of = function (k) { return In.filter(function (f) { return f.properties.kind === k; }).map(function (f) { return f.properties.name; }); };
        of('resort').forEach(function (n) { d.appendChild(el('p', 'Inside the ' + n + ' boundary as mapped, which is approximate. ' + n + '’s own uphill rules and closures count here.')); });
        if (of('udot').length && (lines || []).indexOf(WORDS.closure) < 0) { d.appendChild(el('p', WORDS.closure.replace('{names}', of('udot').join('; ')))); }
        if (of('wild').length) d.appendChild(el('p', of('wild')[0] + '.'));
        if (of('private').length) d.appendChild(el('p', WORDS.private));
        d.appendChild(el('p', WORDS.notShown));
        d.appendChild(el('p', Math.abs(p[1]).toFixed(5) + ', ' + p[0].toFixed(5), 'fine'));
        open = new maplibregl.Popup({ maxWidth: '290px' }).setLngLat(at).setDOMContent(d).addTo(map);
        var known = p[0] >= tiles.map[0] && p[0] <= tiles.map[2] && p[1] >= tiles.map[1] && p[1] <= tiles.map[3];
        if (!known) num.textContent = 'No slope data here. It can be steep.';
        if (height && known) height(p).then(function (r) {
          r.deg = Math.floor(r.deg); num.textContent = (title && !at.finger ? 'At the marked point: ' : '') + feet(ft || r.h * 3.28084) + ' high. About ' + Math.round(r.deg) + '° steep' + (r.deg >= 15 ? ', faces ' + FACE[Math.round(r.face / 45) % 8] : '') + '.';
          var w = el('p', r.deg >= 45 ? 'Very steep: avalanches, cliffs and long falls.' : r.deg >= 30 ? 'Steep enough to avalanche.' : r.deg >= 25 ? 'Close to the angle where most slab avalanches start, and the map can be some degrees wrong.' : 'Measured under 25 degrees. Avalanches from steeper ground above can still run out onto it.', 'risk'); d.insertBefore(w, num.nextSibling); d.insertBefore(el('p', 'Small cliffs and rolls are smoothed away: the real slope can be steeper.'), w.nextSibling); inView();
        }).catch(function () { num.textContent = 'The slope here is not known. It can be steep.'; inView(); }); else inView();
      }
      map.on('click', function (ev) {
        var q = ev.point, pad = 9, hit = map.queryRenderedFeatures([[q.x - pad, q.y - pad], [q.x + pad, q.y + pad]], { layers: ['places', 'names-pass', 'names-peak', 'names-area'].filter(function (l) { return map.getLayoutProperty(l, 'visibility') !== 'none'; }) })[0];
        if (hit) { return tell(hit.source, data[hit.source].features[hit.properties.n], beside(q)); }
        hit = map.queryRenderedFeatures([[q.x - 14, q.y - 14], [q.x + 14, q.y + 14]], { layers: ['blast'] })[0];
        if (hit) return here(new maplibregl.LngLat(hit.geometry.coordinates[0], hit.geometry.coordinates[1]), 'Blasting equipment', [WORDS.closure].concat(beside(q, 'blast')));
        hit = map.getLayoutProperty('tours', 'visibility') !== 'none' && (signAt(q)[0] || map.queryRenderedFeatures(q, { layers: ['hit-tours'] })[0]);
        here(Object.assign(ev.lngLat, { finger: true }), hit && hit.properties.name, hit ? tourText(hit.properties.kind).concat(beside(q, hit.properties.name)) : beside(q));
      });
      function inView(again) {          // the box can change sides while the map moves: look again after each move
        var e = open && open.getElement(); if (!e) return;
        var r = e.getBoundingClientRect(), m = box.getBoundingClientRect(), up = r.top < m.top + 6 ? r.top - m.top - 6 : r.bottom > m.bottom - 6 ? Math.min(r.bottom - m.bottom + 6, r.top - m.top - 6) : 0;
        if (Math.abs(up) < 2 || again > 3) return;
        map.once('moveend', function () { setTimeout(function () { inView((again || 0) + 1); }, 30); }); map.panBy([0, up], { duration: calm ? 0 : 300 });
      }
      function beside(q, skip) {
        var out = [], near = function (l, by) { return map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== 'none' ? map.queryRenderedFeatures([[q.x - by, q.y - by], [q.x + by, q.y + by]], { layers: [l] }) : []; };
        if (skip !== 'blast' && near('blast', 14).length) out.push('Blasting equipment is mapped beside this spot. ' + WORDS.closure);
        near('hit-tours', 9).concat(signAt(q)).forEach(function (f, i, all) {
          if (all.findIndex(function (g) { return g.properties.name === f.properties.name; }) === i && f.properties.name !== skip) out.push('Beside this spot: ' + f.properties.name + '. ' + tourText(f.properties.kind).join(' '));
        });
        return out;
      }
      // The words about the trail lines stand as long as the lines do, also over a folded key
      function dashed() { if ($('dashed')) $('dashed').hidden = !$('sw-tours').checked && lines !== false; }
      if ($('sw-tours')) { $('sw-tours').addEventListener('change', function () { dashed(); setTimeout(everyLine, 0); setTimeout(everyLine, 700); }); dashed(); }
      function tourText(k) {
        return [WORDS.danger, WORDS[k]];
      }
      function tell(source, f, more) {
        var p = f.properties, at = new maplibregl.LngLat(f.geometry.coordinates[0], f.geometry.coordinates[1]);
        here(at, p.name, (more || []).concat(source === 'places' ? [p.kinds.map(function (k, i) { return i ? START[k].toLowerCase() : START[k]; }).join(', ') + '.'].concat(p.text) : [KIND[p.kind] + '.'].concat(p.note || [])), p.ft);
        return at;
      }
      function goTo(source, f) {
        var at = f.geometry.coordinates; if (!wideScreen()) sheet(null, true);
        fly({ center: at, zoom: 14.6, pitch: is3d ? 58 : 0, bearing: map.getBearing(), duration: calm ? 0 : 900 }, box.clientHeight * (is3d ? 0.12 : 0.2)); tell(source, f);
      }

      /* ---------- lists and search */
      var items = [];
      function row(source, f) {
        var p = f.properties, li = el('li'), bt = el('button', '', 'row'), t = el('span'); bt.type = 'button';
        t.appendChild(el('strong', p.name)); t.appendChild(el('small', source === 'places' ? p.kinds.map(function (k) { return START[k]; }).join(', ') : KIND[p.kind] + (p.ft ? ', ' + feet(p.ft) : ''))); bt.appendChild(t);
        bt.addEventListener('click', function () { goTo(source, f); }); li.appendChild(bt); return li;
      }
      var ORDER = Object.keys(KIND);
      data.names.features.slice().sort(function (a, b) { return ORDER.indexOf(a.properties.kind) - ORDER.indexOf(b.properties.kind) || a.properties.name.localeCompare(b.properties.name); }).sort(function (a, b) { return (b.properties.kind === 'pass') - (a.properties.kind === 'pass'); }).forEach(function (f) { items.push(['names', f]); $('names-list').appendChild(row('names', f)); });
      data.places.features.forEach(function (f) { items.push(['places', f]); $('places-list').appendChild(row('places', f)); });
      ['names', 'places'].forEach(function (t) { $('tab-' + t).addEventListener('click', function () { ['names', 'places'].forEach(function (x) { $('tab-' + x).setAttribute('aria-pressed', String(x === t)); $('pane-' + x).hidden = x !== t; }); }); });
      var plain = function (s) { return s.toLowerCase().replace(/[^a-z0-9]/g, ''); };
      $('q').addEventListener('input', function () {
        var q = plain($('q').value), ul = $('hits'); ul.textContent = ''; $('lists').hidden = !!q; if (!q) return;
        var found = items.filter(function (i) { return plain(i[1].properties.name).indexOf(q) >= 0; }).slice(0, 12); found.forEach(function (i) { ul.appendChild(row(i[0], i[1])); }); if (!found.length) ul.appendChild(el('li', 'Nothing found.'));
      });
      box.dataset.ready = 'true';
      ground3d(tiles, data, goTo);
    });

    /* ---------- 3D. MapLibre 4.7.1 drops the ground height when code moves a 3D map: put it back at every step (the same fix as in explore.js). */
    var lift = map._elevateCameraIfInsideTerrain, stale = true;
    map._elevateCameraIfInsideTerrain = function (t) {
      if (ground && is3d && !map.handlers._terrainMovement) { var k = trip ? Math.min(1, (performance.now() - trip.t) / Math.max(1, trip.ms)) : 1, h = ground(t.center); t.elevation = k < 1 ? trip.h + (trip.to - trip.h) * k * k * (3 - 2 * k) : h; }
      var r = lift.call(map, t); r.elevation = t.elevation; return r;
    };
    map.on('moveend', function () { trip = null; if (is3d) { map._elevationFreeze = false; map.triggerRepaint(); } });
    var due = 0;
    function depth() {
      stale = true; if (due) return;
      due = setTimeout(function () { due = 0; if (!is3d || !stale) return; if (map.isMoving()) return depth(); stale = false; map.painter.terrainFacilitator.dirty = true; map.once('render', function () { map.fire('depth'); }); map.triggerRepaint(); }, 150);
    }
    map.on('move', depth); map.on('terrain', depth); map.on('data', function (e) { if (e.sourceId === 'dem' && e.tile) depth(); }); map.on('idle', function () { if (stale) depth(); });
  }
  function fly(to, up) {
    var w = maplibregl.MercatorCoordinate.fromLngLat(to.center), t = to.bearing * Math.PI / 180, d = (up || 0) / (512 * Math.pow(2, to.zoom)) / Math.cos(to.pitch * Math.PI / 180);
    to.center = new maplibregl.MercatorCoordinate(w.x - Math.sin(t) * d, w.y + Math.cos(t) * d, 0).toLngLat();
    if (is3d && to.duration) trip = { t: performance.now(), ms: to.duration, h: map.transform.elevation, to: ground(to.center) };
    map.easeTo(to);
  }
  function mark(k, v) {
    var p = location.hash.slice(1).split('&').filter(function (x) { return x && x.split('=')[0] !== k; }); if (v) p.push(k + '=' + v);
    history.replaceState(history.state, '', location.pathname + location.search + (p.length ? '#' + p.join('&') : ''));
  }
  var CAME = /[#&]v=/.test(location.hash), FLAT = /[#&]flat=1/.test(location.hash);
  function home(ms) {
    var turn = is3d ? +box.dataset.turn : 0, c = map.cameraForBounds(JSON.parse(box.dataset.home), { padding: 16, bearing: turn });
    fly({ center: c.center, zoom: c.zoom + (is3d ? 0.25 : 0), pitch: is3d ? 56 : 0, bearing: turn, duration: calm ? 0 : ms }, is3d ? 30 : 0);
  }
  function tilt(on, quiet) {
    is3d = on; map.setTerrain(on ? { source: 'dem', exaggeration: TALL } : null);
    if (on && map.terrain) { map.terrain.meshSize = wideScreen() ? 232 : 176; map.terrain.getElevationForLngLatZoom = ground; }
    map.touchPitch[on ? 'enable' : 'disable'](); map.setMaxPitch(on ? 70 : 0);
    $('go-3d').querySelector('span').textContent = on ? 'Flat' : '3D'; $('go-3d').setAttribute('aria-label', on ? 'Switch to the flat map' : 'Switch to the 3D view');
    ['shade', 'trees', 'walls', 'roofs'].forEach(function (l) { map.setLayoutProperty(l, 'visibility', on ? 'visible' : 'none'); });
    mark('flat', on ? null : '1');
    if (!quiet) map.easeTo(on ? { pitch: 58, duration: calm ? 0 : 900 } : { pitch: 0, bearing: 0, duration: calm ? 0 : 500 });
  }
  function ground3d(tiles) {
    var ok = false;
    get('dem').then(function (have) {
      height = reader(have);
      return window.SkiGround.heights(files, have);
    }).then(function (g) {
      ground = function (p) { return g(p) * TALL; };
      ['dem', 'shade'].forEach(function (s) { map.addSource(s, { type: 'raster-dem', tiles: ['dem://{z}/{x}/{y}'], tileSize: 512, encoding: 'terrarium', minzoom: 9, maxzoom: 14 }); });
      map.addLayer({ id: 'shade', type: 'hillshade', source: 'shade', paint: { 'hillshade-exaggeration': 0.35, 'hillshade-shadow-color': '#0b1a26', 'hillshade-highlight-color': '#fff6e0', 'hillshade-accent-color': '#16242c', 'hillshade-illumination-anchor': 'map' } }, 'slope');
      map.addLayer(window.SkiGround.trees(files, get('trees'), TALL), 'udot-names');
      map.addSource('built', { type: 'geojson', data: files + 'data/buildings.geojson', tolerance: 0, maxzoom: 17 });
      [['walls', 'wall', '#e3bd86'], ['roofs', 'roof', '#7a4a35']].forEach(function (b) { map.addLayer({ id: b[0], type: 'fill-extrusion', source: 'built', minzoom: 13, filter: ['==', ['get', 'k'], b[1]], paint: { 'fill-extrusion-color': b[2], 'fill-extrusion-base': ['get', 'lo'], 'fill-extrusion-height': ['get', 'hi'], 'fill-extrusion-vertical-gradient': b[1] === 'wall' } }, 'udot-names'); });
      map.setSky({ 'sky-color': '#7fb2dd', 'horizon-color': '#e8f0f6', 'fog-color': '#e8f0f6', 'sky-horizon-blend': 0.6, 'horizon-fog-blend': 0.6, 'fog-ground-blend': 0.8 });
      ok = true; tilt(!FLAT, true); if (!CAME) home(0); box.dataset.ready3d = 'true';
    }).catch(function (e) { console.error(e); toast('The 3D view could not load. The flat map still works.'); });
    $('go-3d').addEventListener('click', function () { if (ok) tilt(!is3d); else toast('The 3D view is still loading.'); });
    $('home').addEventListener('click', function () { home(700); });
  }
  // Height, slope and facing at one spot, from the finest height tiles: the same 8 metre step as the colors.
  function reader(have) {
    var kept = {}, own = {}; have.forEach(function (k) { own[k] = true; });
    function tile(k) {
      if (!own[k]) return Promise.reject(new Error('no heights here'));
      if (!kept[k]) kept[k] = fetch(files + 'dem/' + k + '.webp').then(function (r) { if (!r.ok) throw new Error('height ' + r.status); return r.blob(); }).then(function (b) { return createImageBitmap(b, { colorSpaceConversion: 'none' }); }).then(function (im) { var c = document.createElement('canvas'); c.width = c.height = 512; var g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0); return g.getImageData(0, 0, 512, 512).data; }).catch(function (e) { delete kept[k]; throw e; });
      return kept[k];
    }
    function at(X, Y) {          // in height pixels of zoom 14
      var i = Math.floor(X), j = Math.floor(Y), u = X - i, v = Y - j;
      return Promise.all([[0, 0], [1, 0], [0, 1], [1, 1]].map(function (o) { var x = i + o[0], y = j + o[1], tx = Math.floor(x / 512), ty = Math.floor(y / 512); return tile('14/' + tx + '/' + ty).then(function (d) { var n = ((y - ty * 512) * 512 + x - tx * 512) * 4; return d[n] * 256 + d[n + 1] + d[n + 2] / 256 - 32768; }); })).then(function (h) { return (h[0] * (1 - u) + h[1] * u) * (1 - v) + (h[2] * (1 - u) + h[3] * u) * v; });
    }
    return function (p) {
      var c = maplibregl.MercatorCoordinate.fromLngLat(p), n = 512 * 16384, m = 1 / (c.meterInMercatorCoordinateUnits() * n), s = 4 / m, X = c.x * n - 0.5, Y = c.y * n - 0.5;
      return Promise.all([at(X, Y), at(X - s, Y), at(X + s, Y), at(X, Y - s), at(X, Y + s)]).then(function (h) { var e = (h[2] - h[1]) / 8, no = (h[3] - h[4]) / 8; return { h: h[0], deg: Math.atan(Math.hypot(e, no)) * 180 / Math.PI, face: (Math.atan2(-e, -no) * 180 / Math.PI + 360) % 360 }; });
    };
  }

  /* ---------- keeping the map for no signal, and sharing the view */
  (function () {
    var state = $('save-state'), act = $('save-now'), drop = $('save-drop'), pack = null, busy = false, MARK = base + 'saved.json', PRE = 'map-' + slug + '-', VER = files.split('/').slice(-2)[0], stale = false;
    var ios = /iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1), standalone = navigator.standalone === true || matchMedia('(display-mode: standalone)').matches;
    function mb(b) { return Math.max(1, Math.round(b / 1e6)) + ' MB'; }
    function look() {
      if (!('caches' in window) || !('serviceWorker' in navigator)) { state.textContent = 'This browser cannot save maps. Try Safari on iPhone or Chrome on Android.'; act.hidden = true; return Promise.resolve(); }
      return Promise.all([caches.match(MARK).then(function (r) { return r ? r.json() : null; }), fetch(base + 'pack.json').then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; })]).then(function (a) {          // a phone may have cleared some of the saved files: count them
        return caches.has(PRE + VER).then(function (yes) { return yes ? caches.open(PRE + VER) : null; }).then(function (c) {
          return c ? Promise.all([c.match(MARK).then(function (r) { return r ? r.json() : null; }), c.keys()]) : [null, []];
        }).then(function (m) {
          stale = !!a[0] && !m[0];
          return [m[0] && m[0].n && m[1].length >= m[0].n + 1 ? m[0] : null, a[1]];
        });
      }).then(function (a) {
        pack = a[1]; var old = a[0] && pack && a[0].v !== pack.v;
        $('go-save').querySelector('span').textContent = a[0] ? 'Saved' : 'Save'; drop.hidden = !a[0] && !stale; act.hidden = !pack || !!(a[0] && !old);
        act.textContent = old ? 'Update the saved map (' + mb(pack.bytes) + ')' : pack ? 'Save this map (' + mb(pack.bytes) + ')' : '';
        state.textContent = stale && !a[0] ? 'The map saved on this phone is from before an update and does not work with this page. ' + (pack ? 'Save it again before you leave.' : 'You need a signal to save it again.') : a[0] ? (old ? 'Saved on this phone. A newer map is ready.' : 'Saved. The map works with no signal. The avalanche forecast and closures of today are not saved: get them before you leave.') : pack ? 'Save it at home. The map then works with no signal. The avalanche forecast and closures of today are not saved: get them before you leave.' : 'You need a signal to save this map.';
        $('ios').hidden = !(ios && !standalone);
      });
    }
    function mine(until) {
      until = until > 0 ? until : Date.now() + 60000;
      return navigator.serviceWorker.getRegistration(base).then(function (r) {
        if (r && r.active && (r.scope.indexOf(base.slice(0, -1)) > 0 || base.split('/').length === 3)) return r;          // a page of its own at /<map>/ has one worker for all; under /ski/ the main map's may answer first
        return new Promise(function (y) { setTimeout(y, 500); }).then(function () { if (Date.now() < until) return mine(until); throw new Error('offline part did not start'); });
      });
    }
    function save() {
      if (busy || !pack) return; busy = true; act.disabled = true; document.documentElement.dataset.busy = '1';
      var bar = $('save-bar'), done = 0, bad = 0, name = PRE + pack.v, list = pack.files.slice(), cache; bar.hidden = false; bar.value = 0; state.textContent = 'Saving. Keep this page open.';
      if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
      function one() {
        var u = list.shift(); if (!u) return Promise.resolve();
        return cache.match(u).then(function (hit) { if (hit) return; return fetch(files === base ? u : u.replace(base, files.replace(/[^/]+\/$/, pack.v + '/')), { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(u + ' ' + r.status); return cache.put(u, r); }); })
          .catch(function (e) { bad++; console.error(e); if (e && e.name === 'QuotaExceededError') list = []; }).then(function () { done++; bar.value = done / pack.files.length; return one(); });
      }
      Promise.race([mine(), new Promise(function (y, no) { setTimeout(function () { no(new Error('offline part did not start')); }, 60000); })]).then(function () { return caches.open(name); }).then(function (c) { cache = c; return Promise.all([1, 2, 3, 4].map(one)); })
        .then(function () { if (bad || done < pack.files.length) throw new Error('some files'); return cache.put(MARK, new Response(JSON.stringify({ v: pack.v, n: pack.files.length }), { headers: { 'Content-Type': 'application/json' } })); })
        .then(function () { return caches.keys(); }).then(function (ks) { return Promise.all(ks.filter(function (k) { return k.indexOf(PRE) === 0 && k !== name; }).map(function (k) { return caches.delete(k); })); })
        .then(look, function () { state.textContent = 'Not everything was saved. Check your signal and free space, then tap again to finish.'; act.textContent = 'Finish saving'; }).then(function () { busy = false; act.disabled = false; delete document.documentElement.dataset.busy; bar.hidden = true; });
    }
    act.addEventListener('click', save);
    drop.addEventListener('click', function () { if (busy) return; caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k.indexOf(PRE) === 0; }).map(function (k) { return caches.delete(k); })); }).then(look); });
    $('go-save').addEventListener('click', function () { if (!busy) look(); }); look();
    $('share').addEventListener('click', function () {
      var d = { title: document.title, url: location.href };
      if (navigator.share) navigator.share(d).catch(function () {});
      else if (navigator.clipboard) navigator.clipboard.writeText(d.url).then(function () { toast('Link copied. It opens the map at this spot.'); }, function () { toast('Copy the address from the top of your browser.'); });
      else toast('Copy the address from the top of your browser.');
    });
  })();
})();
