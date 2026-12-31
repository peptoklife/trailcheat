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
    if (geo) start(map, geo);
  }, 100);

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
