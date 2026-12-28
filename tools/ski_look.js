/* "Look around" on the 3D ski maps: stand on a spot and turn, with the lifts, trees and buildings in their real size.
   tools/import_ski.py copies this into ski/app/js/. The camera, the dial, the round map and the compass are the main map's own files
   (js/stand.js, js/around.js, js/compass.js, js/ironwork.js), loaded at the first tap and never before. They talk to a map called BCM: this file is that BCM.
   Everything comes from the page's own files, so it works in a saved map. All that is made for standing is given back on leaving. */
(function () {
  'use strict';
  var CLEAR = 45;                          // metres around the eye without trees, or one tree would be all there is to see
  var W = window.SkiWords, FT = 3.28084, MC = maplibregl.MercatorCoordinate;
  var small = Math.min(innerWidth, innerHeight) < 600;
  var MOST = small ? 40000 : 110000;       // trees drawn while standing. Their file is in random order: a thinner forest, not a missing one
  var MAN = '<svg viewBox="0 0 32 32" width="30" height="30" aria-hidden="true" fill="currentColor"><circle cx="16" cy="6.5" r="4"/><path d="M16 12c-4 0-6 2-6 5v5h3v8h6v-8h3v-5c0-3-2-5-6-5z"/>' +
    '<path d="M6.5 9a11 11 0 0 0 0 12M25.5 9a11 11 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>';
  // The round map and the dial: the same as in the main map's map.html
  var PARTS = '<div id="dial" class="dial" aria-hidden="true" hidden><svg viewBox="0 0 88 88"></svg><p><b></b><span></span></p></div>' +
    '<div id="around" class="around" role="group" aria-label="Small map around you: ahead is up" hidden><div id="around-disc" class="around-disc">' +
    '<svg viewBox="-50 -50 100 100" aria-hidden="true"><path id="around-wedge"/><circle r="4.5"/></svg><small>Runs and lifts</small></div><div class="view3d">' +
    '<button type="button" id="around-in" aria-label="Small map: zoom in"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button>' +
    '<button type="button" id="around-out" aria-label="Small map: zoom out"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button>' +
    '<button type="button" id="around-hide" aria-label="Hide round map">Hide</button></div></div>' +
    '<button type="button" id="around-size" aria-label="Round map size. Drag to resize, or use the arrow keys. Double-click for the usual size." title="Drag to resize"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 5h6v6M11 19H5v-6M19 5 5 19"/></svg></button>' +
    '<button type="button" id="around-show" class="btn" hidden>Show round map</button>';

  var make = window.SkiCable;              // cable.js itself: weather.js, which loads after this file, puts its own in front of it
  // o: map, geo, data, base, files, tiles, toast, sheet, closePopup, spot (the open bubble's place, or null), explore (js/explore.js: its 3D view)
  window.SkiLook = function (o) {
    var map = o.map, E = o.explore, root = document.documentElement, on = false, asked = null, spans = null, gear = null, names = null, dem = null, kept = null, thought = null;
    var first = o.data.lifts.features.length ? o.data.lifts.features[0].geometry.coordinates[0] : null;
    function eye() { return on && B.stand ? B.stand.eye() : null; }

    // ---- The button, under + and - ; and the way back
    function Knob() {}
    Knob.prototype.onAdd = function () {
      var box = this.box = document.createElement('div'); box.className = 'maplibregl-ctrl maplibregl-ctrl-group look-go';
      box.innerHTML = '<button type="button" id="go-look" title="Look around from the open spot, or from the middle of the map" aria-label="Look around from the open spot, or from the middle of the map">' + MAN + '</button>';
      return box;
    };
    Knob.prototype.onRemove = function () { this.box.remove(); };
    map.addControl(new Knob(), 'top-right');
    document.getElementById('go-look').addEventListener('click', function () { go(o.spot() || map.getCenter()); });
    var back = document.createElement('button');
    back.type = 'button'; back.id = 'look-back'; back.textContent = '‹ Back to the map'; back.hidden = true;
    back.addEventListener('click', function () { B.stand.leave(); });
    document.body.appendChild(back);

    function script(name) {
      return new Promise(function (ok, no) {
        var s = document.createElement('script'); s.src = '/ski/app/js/' + name + '.js'; s.onload = ok;
        s.onerror = function () { s.remove(); no(new Error(name)); };
        document.head.appendChild(s);
      });
    }
    function load() {                       // in this order: each finds what the one before it made
      if (!asked) asked = fetch(o.base + 'data/dem.geojson').then(function (r) { if (!r.ok) throw new Error('dem'); return r.json(); }).then(function (have) {
        dem = have.map(function (k) { return k.split('/').map(Number); });
        if (!document.getElementById('around')) { var d = document.createElement('div'); d.innerHTML = PARTS; while (d.firstChild) document.body.appendChild(d.firstChild); }
        window.BCM = B;
        return ['ironwork', 'compass', 'stand', 'around'].reduce(function (p, n) { return p.then(function () { return done[n] || script(n).then(function () { done[n] = true; }); }); }, Promise.resolve());
      }).catch(function (e) { asked = null; throw e; });
      return asked;
    }
    var land = o.tiles.bounds, edge = [MC.fromLngLat([land[0], land[3]]), MC.fromLngLat([land[2], land[1]])];
    land = [edge[0].x, edge[0].y, edge[1].x, edge[1].y];
    var done = {}, going = false, turned = false, box = map.getMaxBounds();
    map.on('rotatestart', function (e) { if (!on && e.originalEvent) turned = true; });
    function free() { if (on) return; delete root.dataset.looking; if (!root.dataset.saving) delete root.dataset.busy; }
    function go(at) {
      if (!E.ready()) { o.toast('The 3D view is still loading.'); return; }
      if (going || on) return;                // a second tap while the files load
      going = true; root.dataset.busy = root.dataset.looking = '1';                          // a new version of the page waits (its worker asks)
      at = maplibregl.LngLat.convert(at);
      load().then(function () {
        going = false;
        if (!document.body.classList.contains('wx-on')) B.stand.here(at);        // the weather was opened meanwhile
        free();
      }).catch(function (e) { going = false; free(); console.error(e); o.toast('Look around could not load. Check your signal and try again.'); });
    }

    // ---- What the page stops doing meanwhile, and gets back
    var THIN = ['runs-case', 'runs', 'runs-dash', 'runs-route', 'steep', 'way', 'way-edge', 'pick', 'pick-edge'];       // a run is a line in the snow there, not a road: the widths are made for looking down
    function begin(address) {
      kept = { widths: {}, sky: map.getSky(), hash: map._hash };
      root.dataset.busy = '1';
      kept.sheet = ['find', 'dir', 'save', 'list', 'run', 'about'].filter(function (id) { var s = document.getElementById(id); return s && !s.hidden; })[0] || null;
      o.closePopup(); o.sheet(null, true);
      if (kept.hash) kept.hash.getHashString = function (s) { return function () { return s; }; }(address);       // the address must not follow the eye
      map.setSky(undefined);
      THIN.forEach(function (l) {
        if (!map.getLayer(l)) return;
        var w = kept.widths[l] = map.getPaintProperty(l, 'line-width');
        if (Array.isArray(w)) map.setPaintProperty(l, 'line-width', w.map(function (v, i) { return i > 3 && i % 2 === 0 ? v * 0.5 : v; }));
      });
      // The runs: sharp strips on the slope (js/ironwork.js) in place of the lines in the picture of the ground. Colored by steepness they stay lines.
      if (!map.getLayer('steep') || map.getLayoutProperty('steep', 'visibility') === 'none') {
        kept.runs = o.data.runs.features.map(function (f) {
          var g = f.geometry, c = f.properties.color;
          return { lines: g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : [], color: o.colors[c] || o.colors.black, edge: { expert: '#111111', route: '#ffd600' }[c] || '#ffffff', dash: f.properties.on_resort_map !== true || c === 'route' };
        });
        kept.hidden = ['runs-case', 'runs', 'runs-dash', 'runs-route'].filter(function (l) { return map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== 'none'; });
        kept.hidden.forEach(function (l) { map.setLayoutProperty(l, 'visibility', 'none'); });
      }
      on = true; back.hidden = false;
      lifts();
    }
    function end() {
      on = false; back.hidden = true;
      if (B.compass && B.compass.on()) B.compass.toggle();          // the page has its own compass
      free();
      ['look-lifts', 'look-stations'].forEach(function (l) { if (map.getLayer(l)) map.removeLayer(l); });
      if (map.getSource('look-stations')) map.removeSource('look-stations');
      spans = null; thought = null; clearTimeout(thinking); thinking = 0;
      if (names) names.clear();
      ['walls', 'roofs'].forEach(function (l) { if (kept.filter && kept.filter[l] && map.getLayer(l)) map.setFilter(l, kept.filter[l]); });
      (kept.hidden || []).forEach(function (l) { map.setLayoutProperty(l, 'visibility', 'visible'); });
      Object.keys(kept.widths).forEach(function (l) { map.setPaintProperty(l, 'line-width', kept.widths[l]); });
      map.setSky(kept.sky);
      if (kept.hash) delete kept.hash.getHashString;
      o.sheet(kept.sheet, true);
      kept = null;
    }

    // ---- The lifts at real height. cable.js works out where each hangs and which stations stand there; nothing of it reaches the graphics card here.
    function lifts() {
      if (!first) return;
      var mine = kept, nothing = new Proxy({}, { get: function () { return function () { return 1; }; } });
      function ground(p) { return E.real(p); }
      var c = make({ map: map, lifts: o.data.lifts.features, ground: ground, color: W.lift.line, signs: '/ski/app/img/' });
      c.onAdd({ addSource: function (id, s) { if (on && kept === mine) map.addSource('look-stations', s); },
        addLayer: function (l) {
          if (!on || kept !== mine) return;
          l.id = l.source = 'look-stations'; l.layout = { visibility: 'visible' };
          map.addLayer(l, 'trees');
          setTimeout(function () {
            if (!on || kept !== mine) return;
            var S = c.spans(); S.forEach(function (L) { window.SkiIronwork.lower(L, ground, first); }); spans = S;
            map.addLayer(iron(), 'trees'); soon();
          }, 0);
        }, triggerRepaint: function () {} }, nothing);
    }
    // The page's own heights are coarse (14 m apart), and the ground near the eye is drawn from finer ones: what lies on it must ask those, and again when finer ones have come.
    var RING = [8, 25, 60, 120, 250, 600], marks = null;
    function drawn(p) { var c = MC.fromLngLat(p), g = B.stand.ground(c.x, c.y); return g === null ? E.real(p) : g; }
    function sample(e) {
      var out = [], u = new MC(e.x, e.y, 0).meterInMercatorCoordinateUnits();
      RING.forEach(function (d) { for (var a = 0; a < 8; a++) out.push(drawn(new MC(e.x + Math.cos(a * Math.PI / 4) * d * u, e.y + Math.sin(a * Math.PI / 4) * d * u, 0).toLngLat())); });
      return out;
    }
    map.on('idle', function () {
      var e = on && gear && eye();
      if (!e || !marks) return;
      if (sample(e).some(function (h, i) { return Math.abs(h - marks[i]) > 0.3 + RING[i >> 3] * 0.006; })) { marks = null; map.triggerRepaint(); }
    });
    function iron() {
      var card;
      return { id: 'look-lifts', type: 'custom', renderingMode: '3d',
        onAdd: function (m, gl) { card = gl; },
        onRemove: function () { if (gear) gear.free(); gear = null; },
        render: function (gl, m) {
          var e = eye();
          if (!e || !spans) return;
          if (!gear || gear.eye.x !== e.x || gear.eye.y !== e.y || !marks) {
            if (gear) gear.free();
            gear = null; marks = sample(e);
            try { gear = window.SkiIronwork.make(card, { spans: spans, first: first, ground: drawn, color: W.lift.line, map: map, runs: kept.runs, lines: W.eu ? 5 : 20 / FT }, e); }
            catch (x) { console.error(x); spans = null; o.toast('The lifts cannot be drawn on this device.'); return; }
          }
          gear.draw(m, e.alt);
        } };
    }
    // The building one stands in, or right against, is left out: its walls would be all there is to see
    var met = null;
    function around(e) {
      var at = new MC(e.x, e.y, 0).toLngLat();
      kept.filter = kept.filter || {};
      ['walls', 'roofs'].forEach(function (l) {
        if (!map.getLayer(l)) return;
        var f = kept.filter[l] = kept.filter[l] || map.getFilter(l);
        map.setFilter(l, ['all', f, ['>', ['distance', { type: 'Point', coordinates: [at.lng, at.lat] }], 5]]);
      });
    }
    var thinking = 0;
    function soon() { if (!thinking) thinking = setTimeout(function () {
      thinking = 0;
      var e = eye();
      if (!e || !spans) return;
      if (!names) names = window.SkiIronwork.names(map, small ? 4 : 8);
      names.think(e, spans, first, function (x, y) { return E.real(new MC(x, y, 0).toLngLat()); });
      thought = e.head;
    }, 280); }
    map.on('render', function () {
      var e = on && eye();
      if (!e) return;
      if (!met || met.x !== e.x || met.y !== e.y || met.k !== kept) { met = { x: e.x, y: e.y, k: kept }; thought = null; setTimeout(function () { var n = eye(); if (n) { words(); around(n); } }, 0); }
      if (thought === null || Math.abs(((e.head - thought) % 360 + 540) % 360 - 180) > 6) soon();
      if (names) names.place(e);
    });
    function words() {
      var p = document.querySelector('#stand-text + .stand-small'), s = document.getElementById('look-trees');
      if (p && !s) { s = document.createElement('span'); s.id = 'look-trees'; p.appendChild(s); }
      if (s) s.textContent = ' Drawn trees are approximate; none within ' + B.units.height(CLEAR) + ' of you.' + (kept && kept.runs ? ' Thin brown lines near you: every ' + B.units.height(W.eu ? 5 : 20 / FT) + ' of height.' : '');
    }
    // A button in a bubble that moves the map or opens a panel: back to the map first, then it does its work
    document.addEventListener('click', function (e) { if (on && e.target.closest && e.target.closest('.maplibregl-popup .btn:not(.look-here)')) B.stand.leave(); }, true);
    function show(m) { return W.eu ? Math.round(m) + ' m' : Math.round(m * FT) + ' ft'; }

    // ---- The main map's BCM, as far as the standing view needs it
    var B = {
      map: map, geo: o.geo, toast: function (t, stay) { o.toast(t, stay); },
      only: function () {}, applyBase: function () {}, held: function (n) { return o.data[n] && o.data[n].features; },
      closeSpot: function () { o.closePopup(); }, spotAt: function () { return o.spot(); },
      inArea: function (at) { return box.contains(at); },            // kept from before: while standing the map has no limits
      units: { height: show, distance: function (m) { return W.way(m); } },
      demMax: 14, quiet: [],
      // The way to look at first: as the visitor turned the map, or else the way with the least ground in front, which on a mountain is down the valley
      faces: function (at, bearing) {
        var c = MC.fromLngLat(at), m = c.meterInMercatorCoordinateUnits(), here = E.real(at), best = bearing, least = Infinity;
        if (turned || here === null || isNaN(here)) return bearing;
        for (var az = 0; az < 360; az += 15) {
          var s = Math.sin(az * Math.PI / 180), k = Math.cos(az * Math.PI / 180), up = -1;
          [40, 80, 150, 300, 600, 1200].forEach(function (d) { up = Math.max(up, (E.real(new MC(c.x + s * d * m, c.y - k * d * m, 0).toLngLat()) - here - 5) / d); });
          if (up < least - 0.005) { least = up; best = az; }
        }
        return best;
      },
      standFar: function (c) {               // no farther than the page has heights: past them the ground is a flat guess
        var z = Math.min.apply(null, dem.map(function (k) { return k[0]; })), n = Math.pow(2, z), T = dem.filter(function (k) { return k[0] === z; }), x = T.map(function (k) { return k[1]; }), y = T.map(function (k) { return k[2]; });
        var a = Math.min(c.x * n - Math.min.apply(null, x), Math.max.apply(null, x) + 1 - c.x * n, c.y * n - Math.min.apply(null, y), Math.max.apply(null, y) + 1 - c.y * n);
        return Math.max(4000, Math.min(80000, a / n / c.meterInMercatorCoordinateUnits()));
      },
      summits: function () {
        return fetch(o.base + 'data/peaks.geojson').then(function (r) { return r.json(); }).then(function (g) {
          return g.features.map(function (f) { return [f.properties.name, 'Summit', f.geometry.coordinates[0], f.geometry.coordinates[1]]; });
        });
      },
      // Which way is open, from the near ground alone (findView() in stand.js)
      heights: { px: function () { return [0, 0]; }, metresPerPx: function () { return 1; }, block: function () { return Promise.reject(new Error('none')); } },
      view3d: {
        on: function () { return E.on(); }, northUp: function () { map.easeTo({ bearing: 0 }); }, birdsEye: function () {}, changed: null,
        stand: function (yes, keep) {
          if (yes) { var address = map._hash ? map._hash.getHashString() : ''; if (!E.stand(true)) return false; begin(address); return true; }        // read before: from the flat map, 3D takes "flat" out of it
          end(); E.stand(false, keep); return true;
        }
      },
      // The round map: this page's topo pictures, its runs and its lifts
      topoTile: function () { return new URL(o.files, location.href).href + 'topo/{z}/{x}/{y}.webp'; },
      aroundZoom: [o.tiles.topo[0], Math.max(13.4, Math.min(o.tiles.topo[1] + 1, Math.log(1 / Math.max(land[2] - land[0], land[3] - land[1])) / Math.LN2)), o.tiles.topo[1] + 1, o.tiles.topo[1]],      // farthest, first (a small hill fills the map), nearest, and the finest pictures there are
      aroundHas: function (x, y, s) { return x < land[2] && x + s > land[0] && y < land[3] && y + s > land[1]; },      // no picture is asked for past the page's own
      groups: [{ id: 'ski', on: true }], layers: { shows: function () { return true; } },
      aroundLines: [['ski', 'runs', function (p) { return [o.colors[p.color] || '#111111', 2.2]; }, '#ffffff'], ['ski', 'lifts', function () { return [W.lift.line, 2.4]; }, '#ffffff']]
    };
    // The phone took the graphics away: trees and lifts do not come back by themselves. The address is still the one from before standing, so the page starts again there.
    map.on('webglcontextrestored', function () { gear = null; });
    map.on('webglcontextlost', function () {
      if (!on) return;
      if (root.dataset.saving) o.toast('3D ran out of memory. Wait until the map is saved, then reload the page.', true); else location.reload();
    });
    E.watch(function () { var e = eye(); return e ? { x: e.x, y: e.y, clear: CLEAR, most: MOST } : null; });
    return {
      on: function () { return on; },
      sky: function (p) { return on && B.stand.skyAt(p); },
      offer: function (box, at) {            // the button in a tapped spot's bubble
        if (!E.ready()) return;
        var b = document.createElement('button'); b.type = 'button'; b.className = 'btn look-here'; b.textContent = 'Look around here';
        b.addEventListener('click', function () { if (on) B.stand.here(maplibregl.LngLat.convert(at)); else go(at); }); box.appendChild(b);
        if (!on) requestAnimationFrame(function () {      // a long bubble on a small phone: its last button must not lie under the credits
          var p = box.closest('.maplibregl-popup'), r = p && p.getBoundingClientRect(), m = map.getContainer().getBoundingClientRect(), low = r && r.bottom - (m.bottom - 34);
          if (low > 0 && r.height) map.panBy([0, Math.min(low, Math.max(0, r.top - m.top - 8))], { duration: 200 });
        });
      }
    };
  };
})();
