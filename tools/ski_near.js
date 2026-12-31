/* Opens a ski map on the person using it: 100 yards around them, in 3D (asked for by the owner, 31 Dec 2026; the pages are listed in NEAR in tools/import_ski.py).
   Plus and minus zoom around them and the map goes on following. Dragging the map lets go; the location button brings it back to 100 yards.
   A link to a run or a view is never changed. The position stays on the device, and is kept out of the page's address while the map follows.
   It leans on inner names of MapLibre 4.7.1 (_updateCamera, _watchState, _hash): look here again before changing the version. */
(function () {
  'use strict';
  var AROUND = 91.44, WAIT = 12000;                  // 100 yards in metres; how long the 3D view may take before the flat map is used
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches, linked = /[#&](v|run)=/.test(location.hash), born = Date.now();
  var tick = setInterval(function () {
    var map = window.skiMap;
    if (!map || document.getElementById('map').dataset.ready !== 'true') return;
    clearInterval(tick);
    var geo = map._controls.filter(function (c) { return c instanceof maplibregl.GeolocateControl; })[0];
    try { arrows(map); } catch (e) { console.error(e); }          // the usual arrows stay
    if (geo) start(map, geo);
  }, 100);

  /* Arrows that stay put (asked for by the owner, 31 Dec 2026): downhill on every run, uphill on every lift, one each 45 m of ground.
     Farther out only every second, fourth ... is drawn. Zooming in adds arrows between them: none ever moves or goes away.
     The source goes to zoom 18, so no tile is ever stretched: MapLibre 4.7.1 takes a wrong height for a stretched one after zooming out.
     Each lies on a short line of its own that touches no edge of a map tile (see "Arrows on the 3D ski maps" in CLAUDE.md). */
  function arrows(map) {
    var STEP = 45, out = [];
    function metres(a, b) { return Math.hypot((a[0] - b[0]) * 111320 * Math.cos(a[1] * Math.PI / 180), (a[1] - b[1]) * 111320); }
    function tile(p) { var n = 262144, r = p[1] * Math.PI / 180; return Math.floor((p[0] + 180) / 360 * n) + '/' + Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n); }
    function along(f, kind) {
      var c = f.geometry.coordinates, d = [0], i, k;
      for (i = 1; i < c.length; i++) d.push(d[i - 1] + metres(c[i - 1], c[i]));
      var all = d[d.length - 1];
      if (all < 25) return;
      function at(m) {
        m = Math.max(0, Math.min(all, m));
        for (var j = 1; j < c.length - 1 && d[j] < m; j++);
        var u = d[j] > d[j - 1] ? (m - d[j - 1]) / (d[j] - d[j - 1]) : 0;
        return [c[j - 1][0] + (c[j][0] - c[j - 1][0]) * u, c[j - 1][1] + (c[j][1] - c[j - 1][1]) * u];
      }
      function put(m, z) {
        for (var n = 0; n < 9; n++) {                // where it belongs, or up to 20 m along when a tile ends there
          var q = m + (n % 2 ? 5 : -5) * Math.ceil(n / 2), p = at(q), a = at(q - 6), b = at(q + 6), w = metres(a, b);
          if (q < 0 || q > all || w < 1) continue;
          var x = (b[0] - a[0]) / w * 10, y = (b[1] - a[1]) / w * 10;
          if (tile([p[0] - x * 1.1, p[1] - y * 1.1]) !== tile([p[0] + x * 1.1, p[1] + y * 1.1])) continue;
          out.push({ type: 'Feature', properties: { color: kind, z: z }, geometry: { type: 'LineString', coordinates: [[p[0] - x, p[1] - y], [p[0] + x, p[1] + y]] } });
          return;
        }
      }
      var most = Math.floor((all / 2 - 8) / STEP);
      for (k = -most; k <= most; k++) {
        var z = 16, n = Math.abs(k);
        if (!n) z = all > 700 ? 12 : all > 250 ? 13 : 15; else while (z > 12 && n % 2 === 0) { n /= 2; z--; }
        put(all / 2 + k * STEP, z);
      }
    }
    var runs = map.getSource('runs')._data.features, lifts = map.getSource('lifts')._data.features;
    runs.forEach(function (f) { if (f.properties.arrow === true) along(f, f.properties.color); });
    lifts.forEach(function (f) { along(f, 'lift'); });
    map.addSource('arrows-fixed', { type: 'geojson', data: { type: 'FeatureCollection', features: out }, maxzoom: 18, tolerance: 0 });
    var after = map.getStyle().layers.map(function (l) { return l.id; }), size = map.getLayoutProperty('run-arrows', 'icon-size');
    var next = after[after.indexOf('lift-arrows') + 1];
    ['run-arrows', 'lift-arrows'].forEach(function (id) {
      var lift = id === 'lift-arrows', shown = map.getLayoutProperty(lift ? 'run-arrows' : id, 'visibility') || 'visible';
      map.removeLayer(id);
      map.addLayer({ id: id, type: 'symbol', source: 'arrows-fixed', minzoom: 11.5, filter: ['all', [lift ? '==' : '!=', ['get', 'color'], 'lift'], ['>=', ['zoom'], ['get', 'z']]],
        layout: { visibility: shown, 'symbol-placement': 'line-center', 'icon-image': ['concat', 'arrow-', ['get', 'color']], 'icon-size': size, 'icon-rotation-alignment': 'map', 'icon-pitch-alignment': 'viewport', 'icon-allow-overlap': true, 'icon-ignore-placement': true } }, next);
      if (!lift) map.moveLayer(id, next);
    });
    // In 3D the cable hangs over the ground: the arrows of a lift go up to it
    function lifted() { map.setPaintProperty('lift-arrows', 'icon-translate', map.getTerrain() ? ['interpolate', ['exponential', 2], ['zoom'], 11.5, ['literal', [0, -0.4]], 18.5, ['literal', [0, -51]]] : [0, 0]); }
    lifted(); map.on('terrain', function () { setTimeout(lifted, 0); });
  }

  function start(map, geo) {
    var here = null, want = null, busy = false, ours = false;
    function standing() { return document.documentElement.classList.contains('standing'); }
    function held() { return geo._watchState === 'ACTIVE_LOCK'; }
    function metres(a, b) { var k = 111320; return Math.hypot((a.lng - b.lng) * k * Math.cos(a.lat * Math.PI / 180), (a.lat - b.lat) * k); }
    function close(lat) {                            // the zoom that shows 100 yards to each side
      var box = map.getContainer(), px = Math.min(box.clientWidth, box.clientHeight);
      return Math.min(map.getMaxZoom(), Math.log2(px * 40075016.7 * Math.cos(lat * Math.PI / 180) / (512 * 2 * AROUND)));
    }
    // The most slanted view in which no hill stands between the camera and the person
    function slant(at, zoom, bearing) {
      if (!map.getTerrain()) return 0;
      var far = 1.5 * map.getContainer().clientHeight * 40075016.7 * Math.cos(at.lat * Math.PI / 180) / (512 * Math.pow(2, zoom)), a = bearing * Math.PI / 180;
      var low = map.queryTerrainElevation(at) || 0, tries = [60, 52, 44, 36, 28, 20, 10], i, t, p, d, clear;
      for (i = 0; i < tries.length; i++) {
        p = tries[i] * Math.PI / 180; clear = true;
        for (t = 0.04; t <= 1 && clear; t += 0.04) {
          d = far * Math.sin(p) * t;
          var g = map.queryTerrainElevation(new maplibregl.LngLat(at.lng - d * Math.sin(a) / (111320 * Math.cos(at.lat * Math.PI / 180)), at.lat - d * Math.cos(a) / 111320));
          if (g !== null && g - low + 3 > far * Math.cos(p) * t) clear = false;
        }
        if (clear) return tries[i];
      }
      return 0;
    }
    function aim(ms) {
      var bearing = map.getTerrain() ? map.getBearing() : 0;
      map.easeTo({ center: here, zoom: want, bearing: bearing, pitch: slant(here, want, bearing), duration: calm ? 0 : ms }, { geolocateSource: true });
    }
    geo._updateCamera = function (p) {
      var at = new maplibregl.LngLat(p.coords.longitude, p.coords.latitude), first = want === null;
      if (standing()) return;
      if (first) want = close(at.lat); else if (here && metres(here, at) < 3) return;        // standing still: small jumps of the GPS do not move the map
      here = at;
      aim(first ? 1200 : 700);
    };
    // Let go (dragged, a run opened, switched off): the next time it takes hold it is 100 yards again
    geo.on('trackuserlocationend', function () { if (!ours) want = null; });
    // Nowhere near this mountain: say it once and stop asking, the whole map stays
    geo.on('outofmaxbounds', function () { if (!here) setTimeout(function () { if (geo._watchState !== 'OFF') geo.trigger(); }, 0); });

    // Plus and minus around the person. MapLibre's own would let go of them.
    map.getContainer().addEventListener('click', function (ev) {
      var b = ev.target.closest && ev.target.closest('.maplibregl-ctrl-zoom-in, .maplibregl-ctrl-zoom-out');
      if (!b || !held() || want === null || standing()) return;
      ev.stopImmediatePropagation(); ev.preventDefault();
      want = Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), want + (b.classList.contains('maplibregl-ctrl-zoom-in') ? 1 : -1)));
      aim(300);
    }, true);

    // The 3D view came late, or was switched: hold on to the person
    map.on('terrain', function () {
      if (!held() || want === null) return;
      ours = true;
      setTimeout(function () { ours = false; if (geo._watchState === 'BACKGROUND') { here = null; geo.trigger(); } }, 0);
    });

    if (map._hash) {
      var type = Object.getPrototypeOf(map._hash), was = type.getHashString;
      type.getHashString = function () {
        if (!held()) return was.apply(this, arguments);
        var left = location.hash.slice(1).split('&').filter(function (x) { return x && x.slice(0, 2) !== 'v='; });
        return left.length ? '#' + left.join('&') : '';
      };
    }

    // By itself only when nobody has begun to use the map
    if (linked) return;
    map.on('movestart', function (ev) { if (ev.originalEvent && ev.originalEvent.type !== 'resize') busy = true; });
    document.addEventListener('click', function (ev) { if (ev.target.closest && ev.target.closest('#map, #bar, #over, aside')) busy = true; }, true);
    var wait = setInterval(function () {
      if (!busy && !map.getTerrain() && Date.now() - born < WAIT && !/[#&]flat=/.test(location.hash)) return;
      clearInterval(wait);
      if (!busy && !standing() && geo._watchState === 'OFF') setTimeout(function () { geo.trigger(); }, 0);
    }, 100);
  }
})();
