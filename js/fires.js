/* Trailcheat: active fires. The national list of current wildfires (WFIGS, National Interagency Fire Center): a badge where each
   fire is, and its mapped edge where there is one. Off until switched on; nothing is asked for before that.
   The whole country is asked for every time, never the place on screen, so the server cannot learn where a visitor is looking.
   Two answers are needed (badges and edges), and each is checked against the server's own count: an error, a cut-off list or an empty
   one must never look like "no fires". A newer list that fails leaves the older one up, with its time and the word old.
   Left out: prescribed burns (two of three records on 26 Dec 2026, many of them open all year for a season of pile burning), and
   fires declared out. Fully contained fires stay until they are declared out, and the popup says so. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, L = window.LEGEND, $ = function (id) { return document.getElementById(id); };
  var SERVER = 'https://services3.arcgis.com/T4QMspbfLg3qTGWY/arcgis/rest/services/';
  var EVERY = 15 * 60000, OLD = 20 * 60000, WAIT = 25000, PAGE = 2000;
  // The edges carry the same facts as the badges under other names. offset: about 50 m, plenty for an edge that is hours or days old.
  var POINTS = { path: 'WFIGS_Incident_Locations_Current/FeatureServer/0/query', pre: '', more: '', extra: '&geometryPrecision=4' };
  var EDGES = { path: 'WFIGS_Interagency_Perimeters_Current/FeatureServer/0/query', pre: 'attr_', more: ',poly_PolygonDateTime,poly_DateCurrent',
    extra: '&geometryPrecision=4&maxAllowableOffset=0.0005' };
  var FIELDS = ['IrwinID', 'IncidentName', 'IncidentTypeCategory', 'IncidentSize', 'PercentContained', 'FireDiscoveryDateTime', 'ModifiedOnDateTime_dt', 'CpxName'];
  // data: what is drawn. t: when it came. missing: '' or what did not come with it. trouble: why the last try failed, '' after a good one.
  var on = false, job = 0, stop = null, data = null, trouble = '', busy = false, renew = null, tries = 0, warned = false;

  // ---- Asking
  function ask(kind, query, signal) {
    var p = kind.pre, where = '(' + p + "IncidentTypeCategory <> 'RX' OR " + p + 'IncidentTypeCategory IS NULL) AND ' + p + 'FireOutDateTime IS NULL';
    return fetch(SERVER + kind.path + '?where=' + encodeURIComponent(where) + query, { credentials: 'omit', cache: 'no-store', signal: signal }).then(function (r) {
      if (!r.ok) throw new Error('fires ' + r.status);
      return r.json();
    }).then(function (d) {
      if (!d || d.error) throw new Error('fires: the server sent an error');         // it does so with "200 OK"
      return d;
    });
  }
  function pages(kind, signal) {
    var fields = 'OBJECTID,' + FIELDS.map(function (f) { return kind.pre + f; }).join(',') + kind.more, all = [], seen = {};
    return (function next(n) {
      return ask(kind, '&f=geojson&outSR=4326&orderByFields=OBJECTID&outFields=' + fields + kind.extra + '&resultRecordCount=' + PAGE + '&resultOffset=' + all.length, signal).then(function (d) {
        if (!Array.isArray(d.features)) throw new Error('fires: not a list');
        var before = all.length;
        d.features.forEach(function (f) {
          var id = f.properties && f.properties.OBJECTID;
          if (id === undefined || seen[id]) return;
          seen[id] = true;
          all.push(f);
        });
        var more = d.exceededTransferLimit || (d.properties && d.properties.exceededTransferLimit);
        return more && all.length > before && n < 20 ? next(n + 1) : all;
      });
    })(1);
  }
  // One of the two lists, with "whole" only when it has as many records as the server counts. The list changes every few minutes: a second look settles it.
  function list(kind, signal, again) {
    return Promise.all([pages(kind, signal), ask(kind, '&f=json&returnCountOnly=true', signal)]).then(function (r) {
      var n = r[1].count;
      if (typeof n !== 'number') throw new Error('fires: no count');
      if (r[0].length < n && !again) return list(kind, signal, true);
      return { all: r[0], whole: r[0].length >= n };
    });
  }
  function number(v) { return typeof v === 'number' && isFinite(v) ? v : null; }
  function tidy(kind, f) {
    var p = f.properties, get = function (k) { return p[kind.pre + k]; };
    var o = { id: String(get('IrwinID') || kind.pre + p.OBJECTID), name: String(get('IncidentName') || '').trim(), complex: get('IncidentTypeCategory') === 'CX',
      acres: number(get('IncidentSize')), part: get('CpxName') || '', contained: number(get('PercentContained')),
      found: number(get('FireDiscoveryDateTime')), changed: number(get('ModifiedOnDateTime_dt')) };
    if (kind === EDGES) { o.edge = number(p.poly_PolygonDateTime); o.redrawn = number(p.poly_DateCurrent); }
    o.title = !o.name ? 'Unnamed fire' : /\b(fire|complex)\b/i.test(o.name) ? o.name : o.name + (o.complex ? ' complex' : ' fire');
    var box = [Infinity, Infinity, -Infinity, -Infinity];
    (function walk(c) {
      if (!Array.isArray(c)) return;
      if (typeof c[0] !== 'number') { c.forEach(walk); return; }
      box = [Math.min(box[0], c[0]), Math.min(box[1], c[1]), Math.max(box[2], c[0]), Math.max(box[3], c[1])];
    })(f.geometry && f.geometry.coordinates);
    return { type: 'Feature', geometry: f.geometry, properties: o, box: box };
  }
  function placed(f) { return f.box[0] <= f.box[2] && isFinite(f.box[1]); }

  function load() {
    var me = ++job;
    clearTimeout(renew);
    if (stop) stop.abort();
    if (navigator.onLine === false) { fail('signal'); return; }
    stop = new AbortController();
    var mine = stop, timer = setTimeout(function () { mine.abort(); }, WAIT);
    busy = true;
    say();
    // One list failing must not throw away the other: badges without edges still say where the fires are.
    function safe(kind) { return list(kind, mine.signal).catch(function () { return null; }); }
    Promise.all([safe(POINTS), safe(EDGES)]).then(function (r) {
      clearTimeout(timer);
      if (me !== job || !on) return;
      var pts = r[0], edges = r[1];
      if (!pts && !edges) { fail(navigator.onLine === false ? 'signal' : 'answer'); return; }
      // The country is never without a single listed fire, so an empty list is a fault at the source.
      if (pts && pts.whole && !pts.all.length) { fail('empty'); return; }
      var missing = !pts ? 'The badges did not load, so fires without a mapped edge are missing.' : !pts.whole ? 'Only part of the list came, so fires are missing.'
        : pts.all.filter(function (f) { return f.geometry; }).length < pts.all.length / 2 ? 'Most fires came without a position, so they are not drawn.'
        : !edges || !edges.whole || !edges.all.length ? 'Some or all mapped edges did not load: a badge can stand for a large fire.' : '';
      if (missing && data && !data.missing) { fail('part'); return; }        // the older list is whole: better than half a new one
      var p = pts ? pts.all.map(tidy.bind(null, POINTS)) : [], e = edges ? edges.all.map(tidy.bind(null, EDGES)) : [];
      var have = {}, lost = {};
      p.concat(e).forEach(function (f) { if (placed(f)) have[f.properties.id] = true; });
      p.concat(e).forEach(function (f) { if (!have[f.properties.id]) lost[f.properties.id] = true; });
      data = { t: Date.now(), points: p.filter(placed), edges: e.filter(placed), missing: missing, lost: Object.keys(lost).length, bare: e.filter(function (f) { return !placed(f); }).length,
        newest: p.concat(e).reduce(function (n, f) { return Math.max(n, f.properties.changed || 0); }, 0) };
      busy = false;
      draw();
      if (missing) { fail('part'); return; }
      trouble = ''; tries = 0; warned = false;
      say();
      later(EVERY);
    }).catch(function () {                    // something in the answer we cannot read: a failure like any other
      clearTimeout(timer);
      if (me === job && on) fail('answer');
    });
  }
  function fail(why) {
    busy = false;
    trouble = why;
    tries++;
    say();
    if (!warned) {
      warned = true;
      B.toast(why === 'signal' ? 'Active fires need signal. ' + (data ? 'The fires shown are from an old list.' : 'None are shown, which does not mean there are none.')
        : (data ? data.missing && why === 'part' ? 'Active fires: ' + data.missing : 'No newer list of active fires came. The one shown is old.' : 'Active fires did not load. An empty map does not mean there are none.'), true);
    }
    later(Math.min(EVERY, 60000 * Math.pow(2, tries - 1)));
  }
  function later(ms) {
    clearTimeout(renew);
    renew = setTimeout(function () { if (!on) return; if (document.hidden) { later(60000); return; } load(); }, ms);
  }

  // ---- Saying it
  function clock(t) {
    var d = new Date(t), time = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
    return d.toDateString() === new Date().toDateString() ? time : day(t) + ', ' + time;
  }
  function day(t) {
    var d = new Date(t), o = { month: 'long', day: 'numeric' };
    if (d.getFullYear() !== new Date().getFullYear()) o.year = 'numeric';
    return d.toLocaleDateString('en-US', o);
  }
  function ago(t) {
    var m = Math.max(0, Math.round((Date.now() - t) / 60000)), h = Math.round(m / 60), d = Math.round(h / 24);
    return m < 2 ? 'just now' : m < 90 ? m + ' minutes ago' : h < 36 ? h + ' hours ago' : d + ' days ago';
  }
  function old() { return !!data && ((!!trouble && !(trouble === 'part' && data.missing)) || Date.now() - data.t > OLD); }
  // The list came, but nobody has changed anything in it for a day, anywhere in the country: the source itself has stopped.
  function stuck() { return !!data && !!data.newest && Date.now() - data.newest > 24 * 3600000; }
  function inView() {
    var v = B.flatBounds(), seen = {};
    data.points.concat(data.edges).forEach(function (f) {
      if (f.box[0] <= v.getEast() && f.box[2] >= v.getWest() && f.box[1] <= v.getNorth() && f.box[3] >= v.getSouth()) seen[f.properties.id] = true;
    });
    return Object.keys(seen).length;
  }
  var WHY = { signal: 'Active fires need signal.', answer: 'The list of active fires did not load.', empty: 'The source sent an empty list for the whole country. That is a fault, not a sign that there are no fires.',
    part: 'The newest list is not whole.' };
  var now = document.createElement('div'), when = line(now), view = line(now), more = line(now), retry = document.createElement('button'), chip = document.createElement('button');
  function line(to) { var p = document.createElement('p'); p.className = 'layer-note'; to.appendChild(p); return p; }
  now.id = 'fires-now';
  now.hidden = true;
  when.setAttribute('role', 'status');
  retry.type = chip.type = 'button';
  retry.className = 'fires-retry';
  retry.textContent = 'Try again';
  now.appendChild(retry);
  chip.id = 'fires-chip';
  chip.setAttribute('aria-live', 'polite');
  chip.setAttribute('aria-atomic', 'true');
  chip.hidden = true;
  [retry, chip].forEach(function (b) { b.addEventListener('click', function () { if (!busy) { tries = 0; load(); } }); });
  $('sec-fires').insertBefore(now, $('failed-fires').nextSibling);
  $('top-bars').insertBefore(chip, $('top-bars').firstChild);

  function put(el, text) { if (el.textContent !== text) el.textContent = text; el.hidden = !text; }
  function say() {
    now.hidden = !on;
    if ($('stand-fires')) $('stand-fires').hidden = !on;
    if (!on) { chip.hidden = true; return; }
    var bad = !!trouble || old() || stuck(), n = data ? inView() : 0;
    put(when, (trouble ? WHY[trouble] + ' ' : '') + (!data ? (busy ? 'Getting the list of fires…' : 'No fires are drawn: that does not mean there are none.')
      : old() ? 'Old list: from ' + clock(data.t) + ' (' + ago(data.t) + '), NIFC.' + (busy ? ' Getting a newer one…' : '') : 'Updated ' + clock(data.t) + ', NIFC.'));
    when.classList.toggle('layer-failed', bad);
    put(view, B.region().id !== 'US' ? 'This list covers the United States only.' : !data ? '' : n ? n + (n === 1 ? ' fire' : ' fires') + (old() ? ' of that old list' : '') + ' in this view.'
      : data.missing || data.lost ? 'None of the fires that came are in this view, but ' + (data.missing ? 'the list is not whole.' : 'not all of them have a position.') : 'No fires in ' + (old() ? 'that old list' : 'this source') + ' for this view.');
    put(more, !data || B.region().id !== 'US' ? '' : [data.missing, data.lost ? data.lost + (data.lost === 1 ? ' fire has' : ' fires have') + ' no position in the source, so not drawn.' : '',
      data.bare ? data.bare + (data.bare === 1 ? ' mapped edge' : ' mapped edges') + ' came without a shape, so not drawn: a badge can stand for a large fire.' : '',
      data.newest && Date.now() - data.newest > 12 * 3600000 ? 'The newest entry in it is from ' + clock(data.newest) + ': the source may be running late.' : ''].filter(Boolean).join(' '));
    retry.hidden = !trouble;
    retry.disabled = busy;
    // On the map itself too, as long as something is wrong or not in yet: the panel is closed most of the time.
    put(chip, !bad ? (data ? '' : 'Getting active fires…') : busy ? 'Active fires: trying again…' : !data ? (trouble === 'signal' ? 'Active fires need signal' : 'Active fires did not load') + '. Fires may be missing. Tap to retry.'
      : data.missing && !old() ? 'Active fire list incomplete. Fires may be missing. Tap to retry.' : !trouble && !old() ? 'Active fire data unchanged since ' + clock(data.newest) + '. Fires may be missing. Tap to retry.' : 'Active fires: old list, ' + clock(data.t) + '. Fires may be missing. Tap to refresh.');
  }

  // ---- Drawing. 'fires-anchor' (js/map.js) keeps the place in the drawing order; the edges go right under it, the badges on top of everything.
  function draw() {
    if (!map.getLayer('fires-anchor')) return;
    var none = { type: 'FeatureCollection', features: [] };
    if (!map.getSource('fires')) {
      var credit = 'Active fires: <a href="https://data-nifc.opendata.arcgis.com/">NIFC</a>', mine = B.drawn.fires;
      map.addSource('fires', { type: 'geojson', data: none, attribution: credit });
      map.addSource('fire_points', { type: 'geojson', data: none, attribution: credit });
      if (!map.hasImage('fireSpot')) map.addImage('fireSpot', B.badge('fireSpot', 60).getContext('2d').getImageData(0, 0, 60, 60), { pixelRatio: 2 });
      map.addLayer({ id: 'fires-fill', type: 'fill', source: 'fires', paint: { 'fill-color': L.fireEdge.color, 'fill-opacity': 0.25 } }, 'fires-anchor');
      map.addLayer({ id: 'fires-line', type: 'line', source: 'fires', layout: { 'line-join': 'round' }, paint: { 'line-color': L.fireEdge.color, 'line-width': 2.5 } }, 'fires-anchor');
      map.addLayer({ id: 'fires-icon', type: 'symbol', source: 'fire_points', layout: { 'icon-image': 'fireSpot', 'icon-allow-overlap': true,
        'icon-size': ['interpolate', ['linear'], ['zoom'], 4, 0.55, 9, 0.8, 12, 1], 'symbol-sort-key': ['coalesce', ['get', 'acres'], 0],
        'text-field': ['step', ['zoom'], '', 8, ['get', 'title']], 'text-font': B.font, 'text-size': 12, 'text-offset': [0, 1.4], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 9 },
      paint: { 'text-color': '#7a1200', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.7 } });
      mine.unshift('fires-fill', 'fires-line');               // lowest first: other layers are put under the first one
      mine.push('fires-icon');
      if (!on) mine.forEach(function (id) { map.setLayoutProperty(id, 'visibility', 'none'); });
      if (B.layers) B.layers.apply();
    }
    if (!data) return;
    map.getSource('fires').setData({ type: 'FeatureCollection', features: data.edges });
    map.getSource('fire_points').setData({ type: 'FeatureCollection', features: data.points });
    raise();
  }
  // The list came but the map library could not draw it.
  map.on('error', function (e) {
    if (!on || !data || busy || !e || (e.sourceId !== 'fires' && e.sourceId !== 'fire_points')) return;
    data.missing = 'The map could not draw the list, so fires are missing.';
    trouble = 'part';                       // no hurry to ask again: the next list comes in its own time
    say();
  });
  // A layer switched on later must not cover the badges.
  function raise() {
    var order = map.getLayer('fires-icon') && map.getLayersOrder();
    if (on && order && order[order.length - 1] !== 'fires-icon') map.moveLayer('fires-icon');
  }
  document.addEventListener('bcm:layers', raise);
  document.addEventListener('bcm:region', say);

  // ---- Taps
  function inside(g, x, y) {
    return (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).some(function (rings) {
      var is = false;
      rings.forEach(function (r) {
        for (var i = 0, j = r.length - 1; i < r.length; j = i++) {
          if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) is = !is;
        }
      });
      return is;
    });
  }
  // The source can put a fire's badge and its edge miles apart (21 miles for one on 26 Dec 2026): say it, we cannot tell which is right.
  function apart(id) {
    function of(l) { return l.filter(function (f) { return f.properties.id === id; })[0]; }
    var a = data && of(data.points), b = a && of(data.edges);
    if (!b) return '';
    var x = Math.max(b.box[0] - a.box[0], 0, a.box[0] - b.box[2]) * Math.cos(a.box[1] * Math.PI / 180), y = Math.max(b.box[1] - a.box[1], 0, a.box[1] - b.box[3]);
    var miles = Math.hypot(x, y) * 69.1;
    return miles < 3 ? '' : 'the source puts its badge and its mapped edge about ' + Math.round(miles) + ' miles apart, so one of them is off';
  }
  function describe(el, head, row, p) {
    head.textContent = p.title;
    row(el, 'What', p.complex ? 'Several wildfires managed as one' : 'Wildfire on the national list of current fires');
    row(el, 'Part of', p.part);
    row(el, 'Size', typeof p.acres !== 'number' ? 'not given' : p.acres < 1 ? 'less than 1 acre' : Math.round(p.acres).toLocaleString('en-US') + (Math.round(p.acres) === 1 ? ' acre' : ' acres'));
    row(el, 'Contained', typeof p.contained !== 'number' ? 'not given' : Math.round(p.contained) + ' percent' + (p.contained >= 100 ? ', but not declared out' : ''));
    row(el, 'Found', p.found && day(p.found));
    row(el, 'Last updated', p.changed ? ago(p.changed) + ' (' + clock(p.changed) + ')' : 'not given');
    if (p.edge) row(el, 'Edge mapped', day(p.edge) + ', ' + ago(p.edge));
    else if (p.redrawn) row(el, 'Edge last changed', day(p.redrawn) + ', ' + ago(p.redrawn));
    row(el, 'Position', apart(p.id));
    row(el, 'Source', 'National Interagency Fire Center (NIFC)' + (data ? ', ' + (old() ? 'old ' : '') + 'list from ' + clock(data.t) : ''));
    row(el, 'Warning', 'The fire can have moved or grown since. Check with the local agency and follow closures.');
    var a = document.createElement('a');
    a.href = 'https://inciweb.wildfire.gov/'; a.textContent = 'InciWeb: news and closures for larger fires'; a.rel = 'noopener'; a.target = '_blank'; a.className = 'site-link';
    el.appendChild(a);
  }
  // Every popup, whatever was tapped: a road inside a fire's edge must say so. Worked out from the list itself, so it holds with the shading off too.
  function at(where, shown) {
    if (!on) return '';
    if (!data) return (busy ? 'not loaded yet' : 'did not load') + ', so unknown here';
    var c = map.project(where), id = shown && shown.title && shown.id, names = {};
    data.edges.forEach(function (f) { if (f.properties.id !== id && inside(f.geometry, where.lng, where.lat)) names[f.properties.id] = 'inside the mapped edge of ' + f.properties.title; });
    if (!(B.stand && B.stand.on())) data.points.forEach(function (f) {
      var q = f.properties.id !== id && !names[f.properties.id] && map.project(f.geometry.coordinates);
      if (q && Math.hypot(q.x - c.x, q.y - c.y) < 14) names[f.properties.id] = f.properties.title;
    });
    var found = Object.keys(names).map(function (k) { return names[k]; }), extra = found.length > 4 ? ', and ' + (found.length - 4) + ' more: zoom in' : '';
    var but = old() ? ' (old list, from ' + clock(data.t) + ')' : data.missing ? ' (the list is not whole, so there can be more)' : stuck() ? ' (the source has not changed since ' + clock(data.newest) + ')' : '';
    if (found.length) return (id ? 'also ' : '') + found.slice(0, 4).join('; ') + extra + but;
    return id ? '' : data.missing ? 'the list is not whole, so unknown here' : old() ? 'only an old list, from ' + clock(data.t) + ', so unknown here' : stuck() ? 'the source has not changed since ' + clock(data.newest) + ', so unknown here' : '';
  }

  // ---- The switch
  function turn(want) {
    if (want === on) return;
    on = want;
    if (on) { tries = 0; warned = false; draw(); load(); return; }
    job++;
    busy = false;
    trouble = '';
    if (stop) stop.abort();
    clearTimeout(renew);
    say();
  }
  map.on('moveend', function () { if (on) say(); });
  setInterval(function () { if (on && !document.hidden) say(); }, 30000);
  document.addEventListener('visibilitychange', function () {
    if (!on || document.hidden) return;
    say();
    if (!busy && (trouble || !data || Date.now() - data.t > EVERY)) load();
  });
  window.addEventListener('online', function () { if (on && !busy && (trouble || !data)) { tries = 0; load(); } });
  window.addEventListener('offline', function () { if (on) load(); });
  B.fires = { turn: turn, describe: describe, at: at };
  var g = B.groups.filter(function (x) { return x.id === 'fires'; })[0];
  if (g.on && map.getLayer('fires-anchor')) turn(true);        // left on last time, and the map was ready before this file
})();
