/* Trailcheat: the Tools sheet. Record a track, measure a distance, save your markers as a file, show a GPX or KML
   track from another app, and switch the layers to suit a rider, a hiker or a hunter.
   Everything here happens on the visitor's device: nothing is uploaded, no file leaves the phone. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map;
  function $(id) { return document.getElementById(id); }
  var sheet = $('tools'), open = $('tools-open');
  if (!sheet || !open) return;

  function show(on) {
    sheet.hidden = !on;
    open.setAttribute('aria-expanded', on ? 'true' : 'false');
    if (on) $('tools-close').focus();
  }
  B.tools = show;
  open.addEventListener('click', function () { show(sheet.hidden); });
  $('tools-close').addEventListener('click', function () { show(false); open.focus(); });
  sheet.addEventListener('keydown', function (e) { if (e.key === 'Escape') { show(false); open.focus(); } });

  // ---- Presets: one tap sets the layer switches -------------------------------
  var BASIC = ['roads', 'land', 'wilderness', 'water', 'sites', 'buildings', 'trees', 'ski', 'closures', 'airports'];
  var PRESETS = {
    rider: BASIC.concat(['mvum', 'trails', 'gates']),
    hiker: BASIC.concat(['trails', 'springs']),
    hunter: BASIC.concat(['mvum', 'trails', 'lots', 'hunting', 'burns', 'gates', 'springs', 'plss']),
    winter: BASIC.concat(['snow', 'snowdepth']),
    all: null
  };
  Object.keys(PRESETS).forEach(function (k) {
    var b = $('preset-' + k);
    if (!b) return;
    b.addEventListener('click', function () {
      B.groups.forEach(function (g) {
        var on = PRESETS[k] ? PRESETS[k].indexOf(g.id) >= 0 : ['steep', 'snowdepth', 'radar', 'fires', 'cell'].indexOf(g.id) < 0;
        B.setGroup(g.id, on);
        if (on) B.layers.all(g.id);          // a set shows the whole layer, whatever part of it was switched off
      });
      B.mode = k === 'hiker' ? 'foot' : null;      // js/plan.js: a new trip starts on foot
      B.toast('Layers set for: ' + b.textContent + '. Change any of them under Layers.');
      show(false);
    });
  });

  // ---- Measure ---------------------------------------------------------------
  var pts = [], measuring = false, bar = $('measure-bar'), out = $('measure-out');
  function metres(a, b) {
    var R = 6371008.8, r = Math.PI / 180, dLat = (b[1] - a[1]) * r, dLng = (b[0] - a[0]) * r;
    var h = Math.sin(dLat / 2) * Math.sin(dLat / 2) + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLng / 2) * Math.sin(dLng / 2);
    return 2 * R * Math.asin(Math.sqrt(h));
  }
  function bearing(a, b) {
    var r = Math.PI / 180, y = Math.sin((b[0] - a[0]) * r) * Math.cos(b[1] * r);
    var x = Math.cos(a[1] * r) * Math.sin(b[1] * r) - Math.sin(a[1] * r) * Math.cos(b[1] * r) * Math.cos((b[0] - a[0]) * r);
    return (Math.atan2(y, x) / r + 360) % 360;
  }
  B.math = { metres: metres, bearing: bearing };
  function draw() {
    var src = map.getSource('measure');
    var data = { type: 'FeatureCollection', features: pts.map(function (p) { return { type: 'Feature', geometry: { type: 'Point', coordinates: p }, properties: {} }; }) };
    if (pts.length > 1) data.features.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: pts }, properties: {} });
    if (src) src.setData(data);
    var m = 0;
    for (var i = 1; i < pts.length; i++) m += metres(pts[i - 1], pts[i]);
    if (!pts.length) { out.textContent = 'Tap the map to start a line.'; return; }
    if (pts.length === 1) { out.textContent = 'Tap the next point.'; return; }
    var miles = m / 1609.344, last = bearing(pts[pts.length - 2], pts[pts.length - 1]);
    if (B.units.metric) {
      out.textContent = B.units.distance(m, 2) + ', straight lines. Last leg heads ' + Math.round(last) + '° true.';
      return;
    }
    out.textContent = (miles < 0.2 ? Math.round(m * 3.28084) + ' ft' : miles.toFixed(2) + ' mi') + ' (' +
      (m < 1000 ? Math.round(m) + ' m' : (m / 1000).toFixed(2) + ' km') + '), straight lines. Last leg heads ' + Math.round(last) + '° true.';
  }
  B.lines.measure = function () { return pts; };
  B.bars.measure = { hide: function () { if (measuring) setMeasuring(false); } };
  function setMeasuring(on) {
    if (on) B.only('measure');
    measuring = on;
    B.measuring = on;            // map.js leaves taps alone while this is set
    bar.hidden = !on;
    map.getCanvas().style.cursor = on ? 'crosshair' : '';
    if (on && !map.getSource('measure')) {
      map.addSource('measure', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
      map.addLayer({ id: 'measure-case', type: 'line', source: 'measure', paint: { 'line-color': '#ffffff', 'line-width': 6 } });
      map.addLayer({ id: 'measure-line', type: 'line', source: 'measure', paint: { 'line-color': '#111827', 'line-width': 3, 'line-dasharray': [2, 1.2] } });
      map.addLayer({ id: 'measure-pt', type: 'circle', source: 'measure', filter: ['==', ['geometry-type'], 'Point'],
        paint: { 'circle-radius': 5, 'circle-color': '#111827', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
    }
    if (!on) pts = [];
    draw();
  }
  map.on('click', function (e) {
    if (!measuring) return;
    pts.push([e.lngLat.lng, e.lngLat.lat]);
    draw();
  });
  $('tool-measure').addEventListener('click', function () {
    show(false);
    try { setMeasuring(true); } catch (e) { setMeasuring(false); B.toast('The map is still loading. Try again in a moment.', true); }
  });
  $('measure-undo').addEventListener('click', function () { pts.pop(); draw(); });
  $('measure-clear').addEventListener('click', function () { pts = []; draw(); });
  $('measure-done').addEventListener('click', function () { B.only(); open.focus(); });

  // ---- Files out: the visitor's own markers (js/files.js asks GPX or KML and writes them) ------
  $('tool-gpx-out').addEventListener('click', function () {
    var marks = B.marks();
    if (!marks.length) { B.toast('No markers yet. Press and hold the map, then "Drop a marker here".', true); return; }
    show(false);
    B.saveAs({ file: 'markers', name: 'Trailcheat markers', title: 'Save ' + (marks.length === 1 ? 'your marker' : 'your ' + marks.length + ' markers'),
      points: marks.map(function (m, i) { return { at: [+m.lng, +m.lat], name: m.name || 'Marker ' + (i + 1) }; }) });
  });

  // ---- Record my track ------------------------------------------------------
  // Off until the visitor starts it. Points are kept in this browser only and never sent. A web page cannot
  // follow a phone whose screen is locked, so the screen is kept on while recording and the page says so.
  var trk = { on: false, watch: null, lock: null, pending: null, segs: [], held: 0, unsaved: false, waiting: false }, tbar = $('track-bar'), tout = $('track-out');
  function store(k, v) {
    try { if (v === null) window.localStorage.removeItem(k); else window.localStorage.setItem(k, v); return true; } catch (e) { return false; }
  }
  try {
    trk.segs = JSON.parse(window.localStorage.getItem('track') || '[]').filter(function (s) {
      return Array.isArray(s) && s.every(function (p) { return Array.isArray(p) && isFinite(p[0]) && isFinite(p[1]); });
    });
  } catch (e) { trk.segs = []; }
  B.lines.track = function () { return trk.segs.filter(function (s) { return s.length > 1; }).map(function (s) { return s.map(function (p) { return [p[0], p[1]]; }); }); };
  function count() { return trk.segs.reduce(function (n, s) { return n + s.length; }, 0); }
  function saveTrack() {
    var failed = !store('track', JSON.stringify(trk.segs));
    if (failed && !trk.unsaved) B.toast('This browser has no room to save more track. Save it to a file now.', true);
    trk.unsaved = failed;
    trk.held = 0;
  }
  function drawTrack() {
    var data = { type: 'FeatureCollection', features: trk.segs.filter(function (s) { return s.length > 1; }).map(function (s) {
      return { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: s.map(function (p) { return [p[0], p[1]]; }) } };
    }) };
    if (map.getSource('track')) map.getSource('track').setData(data);
    else try {                    // not isStyleLoaded(): that waits for map pictures, which a weak signal never finishes
      map.addSource('track', { type: 'geojson', data: data });
      map.addLayer({ id: 'track-case', type: 'line', source: 'track', paint: { 'line-color': '#ffffff', 'line-width': 7 } });
      map.addLayer({ id: 'track-line', type: 'line', source: 'track', paint: { 'line-color': '#1565c0', 'line-width': 4 } });
    } catch (e) { map.once('style.load', drawTrack); return; }
    var m = 0;
    trk.segs.forEach(function (s) { for (var i = 1; i < s.length; i++) m += metres(s[i - 1], s[i]); });
    var status = trk.on ? (trk.waiting ? 'Waiting for location: ' : 'Recording: ') :
      (trk.unsaved ? 'Track in memory: ' : 'Track saved on this device: ');
    tout.textContent = status + B.units.distance(m, 2) + ', ' + count() + (count() === 1 ? ' point.' : ' points.') +
      (trk.unsaved ? ' Could not save the latest points. Save to a file before leaving.' : '') +
      (trk.on ? ' Keep this page open. Your phone may pause location updates when the screen locks or you switch apps.' : '');
    if (!trk.on) $('track-stop').textContent = 'Keep recording';
    tbar.hidden = !trk.on && !count();
  }
  document.addEventListener('bcm:units', function () {
    if (measuring) draw();
    if (!tbar.hidden) drawTrack();
  });
  function awake() {
    if (!trk.on || !navigator.wakeLock || document.visibilityState !== 'visible') return;
    if (trk.pending || trk.lock && !trk.lock.released) return;
    var request = trk.pending = navigator.wakeLock.request('screen');
    request.then(function (l) {
      if (trk.pending !== request || !trk.on || document.visibilityState !== 'visible') { l.release(); return; }
      trk.pending = null;
      trk.lock = l;
    }, function () { if (trk.pending === request) trk.pending = null; });
  }
  var trackClock;
  if ($('phone-record')) $('phone-record').addEventListener('click', startTrack);
  function stopTrack() {
    clearInterval(trackClock);
    delete $('track-stop').dataset.elapsed;
    trk.on = false;
    trk.pending = null;
    if (trk.watch !== null) navigator.geolocation.clearWatch(trk.watch);
    trk.watch = null;
    if (trk.lock) { trk.lock.release(); trk.lock = null; }
    trk.segs = trk.segs.filter(function (s) { return s.length; });
    saveTrack();
    drawTrack();
  }
  function startTrack() {
    if (trk.on) return;
    if (!navigator.geolocation) { B.toast('This device does not share its location with web pages.', true); return; }
    trk.on = true;
    $('track-stop').textContent = 'Stop';
    $('track-stop').dataset.elapsed = '0:00';
    var started = Date.now();
    trackClock = setInterval(function () {
      var seconds = Math.floor((Date.now() - started) / 1000);
      // A suspended location watch can stop without sending an error.
      if (document.visibilityState === 'visible' && Date.now() - trk.lastRead >= 60000) {
        watchTrack();
        drawTrack();
      }
      $('track-stop').dataset.elapsed = Math.floor(seconds / 60) + ':' + String(seconds % 60).padStart(2, '0');
    }, 1000);
    trk.segs.push([]);
    trk.seen = 0;
    watchTrack();
    awake();
    drawTrack();
  }
  function watchTrack() {
    if (!trk.on || document.visibilityState !== 'visible') return;
    if (trk.watch !== null) navigator.geolocation.clearWatch(trk.watch);
    trk.waiting = true;
    trk.lastRead = Date.now();
    var id = trk.watch = navigator.geolocation.watchPosition(function (g) {
      if (!trk.on || trk.watch !== id || !trk.segs.length) return;                       // a late answer after Stop or Delete
      var c = g.coords, seg = trk.segs[trk.segs.length - 1], last = seg[seg.length - 1];
      if (c.accuracy > 60) return;                                   // too rough to draw
      var resumed = trk.waiting;
      trk.waiting = false;
      trk.lastRead = Date.now();
      var p = [+c.longitude.toFixed(6), +c.latitude.toFixed(6), Math.round(g.timestamp / 1000), c.altitude === null ? null : Math.round(c.altitude)];
      var seen = trk.seen;                                           // the last good position, also one that was not kept: a long stop is not a gap
      trk.seen = p[2];
      if (last && metres(last, p) < Math.max(6, c.accuracy / 3)) {
        if (resumed) drawTrack();
        return;
      }
      if (last && p[2] - seen > 300 && metres(last, p) > 100) { trk.segs.push([p]); } else seg.push(p);     // a gap is not drawn as a straight line
      if (document.visibilityState !== 'visible' || seg.length <= 4 || ++trk.held >= 5) saveTrack();
      drawTrack();
    }, function (e) {
      if (!trk.on || trk.watch !== id) return;
      if (e.code === 1) { stopTrack(); B.toast('Location is turned off for this site. Allow it in your browser settings to record.', true); }
      else {
        trk.waiting = true;
        if (e.code === 3) watchTrack();
        drawTrack();
      }
    }, { enableHighAccuracy: true, maximumAge: 2000, timeout: 60000 });
  }
  document.addEventListener('visibilitychange', function () {
    if (!trk.on) return;
    if (document.visibilityState === 'visible') {
      watchTrack();
      awake();
    } else {
      trk.pending = null;
      if (trk.lock) { trk.lock.release(); trk.lock = null; }
      // Keep accepting positions while the browser still supplies them.
      saveTrack();
    }
    drawTrack();
  });
  window.addEventListener('pagehide', function () { if (trk.on) saveTrack(); });
  $('tool-track').addEventListener('click', function () { show(false); startTrack(); });
  $('track-stop').addEventListener('click', function () { if (trk.on) stopTrack(); else startTrack(); });
  $('track-save').addEventListener('click', function () {
    if (!B.lines.track().length) { B.toast('No track yet: move a little first.', true); return; }
    B.saveAs({ file: 'track', name: 'Trailcheat track', title: 'Save your track', words: 'GPX keeps the time of each point. KML does not.', tracks: [{ name: 'Trailcheat track',
      segs: trk.segs.filter(function (s) { return s.length; }).map(function (s) { return s.map(function (p) { return [p[0], p[1], p[3], p[2]]; }); }) }] });
  });
  var sure = null;
  $('track-delete').addEventListener('click', function () {
    var b = this;
    if (!sure) {                                                     // a second tap within 4 seconds deletes
      b.textContent = 'Tap again to delete';
      sure = setTimeout(function () { sure = null; b.textContent = 'Delete'; }, 4000);
      return;
    }
    clearTimeout(sure); sure = null; b.textContent = 'Delete';
    if (trk.on) stopTrack();
    trk.segs = [];
    trk.unsaved = false;
    store('track', null);
    drawTrack();
  });
  if (count()) drawTrack();

  // ---- GPX or KML in: show a track or waypoints from another app, on this device only --
  var file = $('tool-gpx-file'), shownLines = [];
  B.lines.gpx = function () { return shownLines; };
  $('tool-gpx-in').addEventListener('click', function () { file.click(); });
  file.addEventListener('change', function () {
    var f = file.files && file.files[0];
    if (!f) return;
    if (f.size > 20e6) { B.toast('That file is over 20 MB: too big to show.', true); file.value = ''; return; }
    var reader = new FileReader();
    reader.onload = function () {
      var text = String(reader.result);
      if (/^PK/.test(text)) { B.toast('That is a zipped file (KMZ, perhaps). Save it as KML or GPX in the other app, then open that.', true); return; }
      // Neither format needs its own document type: a file that brings one could blow itself up while it is read
      var doc = /<!(DOCTYPE|ENTITY)/i.test(text) ? null : new DOMParser().parseFromString(text, 'application/xml');
      if (!doc || doc.getElementsByTagName('parsererror').length) { B.toast('That file could not be read as GPX or KML.', true); return; }
      var feats = [], box = [180, 90, -180, -90];
      function pt(lng, lat) {
        var decimal = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i;
        if (!decimal.test(String(lng).trim()) || !decimal.test(String(lat).trim())) return null;
        var p = [Number(lng), Number(lat)];
        if (Math.abs(p[1]) > 85.051129 || Math.abs(p[0]) > 180) return null;
        return p;
      }
      function extend(p) {
        box = [Math.min(box[0], p[0]), Math.min(box[1], p[1]), Math.max(box[2], p[0]), Math.max(box[3], p[1])];
      }
      function line(c) {
        var run = [];                        // a point that cannot be read is a gap: nothing is drawn across it
        c.concat(null).forEach(function (p) {
          if (p) { run.push(p); return; }
          if (run.length > 1) {
            run.forEach(extend);
            feats.push({ type: 'Feature', geometry: { type: 'LineString', coordinates: run }, properties: {} });
          }
          run = [];
        });
      }
      function point(p, holder) {
        var n = elements(holder, 'name')[0];
        if (p) extend(p);
        if (p) feats.push({ type: 'Feature', geometry: { type: 'Point', coordinates: p }, properties: { name: n ? n.textContent.slice(0, 80) : '' } });
      }
      function each(list, act, most) { for (var i = 0; i < list.length && i < (most || Infinity); i++) act(list[i]); }
      function gpx(nodes) { var c = []; each(nodes, function (n) { c.push(pt(n.getAttribute('lon'), n.getAttribute('lat'))); }); line(c); }
      function elements(el, name) { return el.getElementsByTagNameNS('*', name); }
      function coords(el) {                  // "lng,lat,height lng,lat,height"
        var n = elements(el, 'coordinates')[0];
        return (n ? n.textContent : '').trim().split(/\s+/).map(function (s) { var c = s.split(','); return pt(c[0], c[1]); });
      }
      if (doc.documentElement.localName === 'kml') {      // lines and points only: pictures, styles and links to other files are never opened
        each(elements(doc, 'LineString'), function (n) { line(coords(n)); });
        each(elements(doc, 'Track'), function (n) { var c = []; each(elements(n, 'coord'), function (q) { var v = q.textContent.trim().split(/\s+/); c.push(pt(v[0], v[1])); }); line(c); });
        var left = 2000;
        each(elements(doc, 'Placemark'), function (n) { each(elements(n, 'Point'), function (q) { if (left-- > 0) point(coords(q)[0], n); }); });
      } else {
        each(elements(doc, 'trkseg'), function (n) { gpx(elements(n, 'trkpt')); });
        each(elements(doc, 'rte'), function (n) { gpx(elements(n, 'rtept')); });
        each(elements(doc, 'wpt'), function (n) { point(pt(n.getAttribute('lon'), n.getAttribute('lat')), n); }, 2000);
      }
      if (!feats.length) { B.toast('No track, route or waypoint found in that file.', true); return; }
      var data = { type: 'FeatureCollection', features: feats };
      if (map.getSource('gpx')) map.getSource('gpx').setData(data);
      else {
        map.addSource('gpx', { type: 'geojson', data: data });
        map.addLayer({ id: 'gpx-case', type: 'line', source: 'gpx', paint: { 'line-color': '#ffffff', 'line-width': 7 } });
        map.addLayer({ id: 'gpx-line', type: 'line', source: 'gpx', paint: { 'line-color': '#c026d3', 'line-width': 4 } });
        map.addLayer({ id: 'gpx-pt', type: 'circle', source: 'gpx', filter: ['==', ['geometry-type'], 'Point'],
          paint: { 'circle-radius': 6, 'circle-color': '#c026d3', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
        map.addLayer({ id: 'gpx-name', type: 'symbol', source: 'gpx', filter: ['==', ['geometry-type'], 'Point'], minzoom: 11,
          layout: { 'text-field': ['get', 'name'], 'text-font': B.font, 'text-size': 11.5, 'text-offset': [0, 1], 'text-anchor': 'top', 'text-optional': true },
          paint: { 'text-color': '#581c87', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
      }
      $('tool-gpx-clear').hidden = false;
      shownLines = feats.filter(function (f) { return f.geometry.type === 'LineString'; }).map(function (f) { return f.geometry.coordinates; });
      $('tool-gpx-climb').hidden = !shownLines.length;
      B.toRegion({ lng: (box[0] + box[2]) / 2, lat: (box[1] + box[3]) / 2 });
      map.fitBounds([[box[0], box[1]], [box[2], box[3]]], { padding: 60, maxZoom: 15 });
      show(false);
      B.toast('Showing ' + f.name.slice(0, 40) + ' in purple. It stays on this device and is gone when you close the page.');
    };
    reader.onerror = function () { B.toast('That file could not be opened.', true); };
    reader.readAsText(f);
    file.value = '';
  });
  $('tool-gpx-clear').addEventListener('click', function () {
    if (map.getSource('gpx')) map.getSource('gpx').setData({ type: 'FeatureCollection', features: [] });
    $('tool-gpx-clear').hidden = $('tool-gpx-climb').hidden = true;
    shownLines = [];
  });
})();
