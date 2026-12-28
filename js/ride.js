/* Trailcheat: what are you driving? Pick it once, and a day: motor routes the Forest Service and BLM list as open to it that day turn
   green, and those they list as closed to it leave the map. Roads they say nothing about stay, in their own colors: "no record" must
   never look like "closed", nor like "open". The choice stays while other tools are used, until it is closed. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, OPEN = '#00a651', UNSURE = '#e8b500';
  function $(id) { return document.getElementById(id); }
  var bar = $('ride-bar'), day = $('ride-day'), out = $('ride-out'), pick = $('ride-pick'), on = false, kind = null, hid = [], notes = '', small = false;
  var WORDS = { motorcycle: 'Dirt bike', atv: 'ATV, 50 in or less', utv: 'UTV, over 50 in', car: 'Jeep or truck', bicycle: 'Bicycle' };
  var ROADS = ['roads-case', 'roads-solid', 'roads-main-case', 'roads-main', 'roads-dash', 'roads-label', 'streets-label'];
  var ROUTES = /^(mvr|mvt|trails)-/;
  var checkedDays = '', picked = '';
  B.daysAt = function (points, selected) { return VEHICLES.days(selected, points, B); };
  function today() { return B.daysAt([map.getCenter().toArray()])[0]; }
  function drivingDays() {
    var bounds = map.getBounds();
    return B.daysAt([map.getCenter().toArray(), bounds.getNorthWest().toArray(), bounds.getSouthEast().toArray()], on && picked);
  }
  function dayNumbers() { return drivingDays().map(VEHICLES.number); }

  // The rows of a popup or of a saved file (rows() in js/vehicles.js). given (a saved file): its days, [{ d: 1227, text: 'on Dec 27, 2026' }]; at: a tapped trail uses its own dates, whatever the
  // rest of the view; else the day picked here while this view is on, else today.
  B.vehicleRows = function (layer, p, given, at) {
    return VEHICLES.rows(layer, p, given || (at ? B.daysAt([[at.lng, at.lat]], on && picked) : drivingDays()).map(function (date) { return { d: VEHICLES.number(date), text: on && picked ? 'on ' + date : 'today' }; }));
  };
  var SOURCES = ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'];
  function records() {                       // the numbers of the records that are loaded (stamp() in js/vehicles.js)
    var seen = {};
    SOURCES.forEach(function (s) { (B.held(s) || []).forEach(function (f) { if (f.properties.vk) seen[f.properties.vk] = 1; }); });
    return Object.keys(seen).map(Number);
  }
  function loaded() { return records().join(); }
  function narrow() {                        // are routes with the Black Hills' 62 inch limit loaded?
    return (B.held('mvum_trails') || []).some(function (f) { return /62 inches/.test(f.properties.rule || ''); });
  }
  // Which lines are green, dashed, left as the map draws them or hidden: the verdict of js/vehicles.js for this machine on these days, nothing else.
  function filters() {
    var by = VEHICLES.sorted(records(), kind, dayNumbers());
    function among(list) { return ['in', ['coalesce', ['get', 'vk'], 0], ['literal', list]]; }
    notes = loaded();
    return { green: among(by.green), dashed: among(by.dashed), rest: ['!', among(by.green.concat(by.dashed, by.hidden))] };
  }
  // ---- A closure wins over a record. The parts of these lines that lie under a closure on our copies of the lists (js/closures.js, js/forest-orders.js), on the
  // day picked, are covered in red; the closures themselves are drawn above. This works with the closures layer off too. Touching counts.
  var SHUT = ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'], cuts = new WeakMap(), cutFor = '', shutWas = null, lists = '';
  function along(line, a, b) {               // does the way from a to b run with this line (within 40 degrees), or only across it?
    var k = Math.cos(a[1] * Math.PI / 180), x = (a[0] + b[0]) / 2, y = (a[1] + b[1]) / 2, vx = (b[0] - a[0]) * k, vy = b[1] - a[1];
    return line.some(function (q, i) {
      var p = line[i - 1], wx, wy;
      if (!p || B.closures.kit.metres([p, q], x, y) > 30) return false;
      wx = (q[0] - p[0]) * k; wy = q[1] - p[1];
      return Math.abs(vx * wx + vy * wy) >= 0.766 * Math.hypot(vx, vy) * Math.hypot(wx, wy);
    });
  }
  function longer(pts, i, j, m) {
    for (var d = 0, k = Math.cos(pts[i][1] * Math.PI / 180) * 111320; i < j; i++) { d += Math.hypot((pts[i + 1][0] - pts[i][0]) * k, (pts[i + 1][1] - pts[i][1]) * 110574); if (d > m) return true; }
    return false;
  }
  var ids = new WeakMap(), last = 0;
  function idOf(shape) { if (!ids.has(shape)) ids.set(shape, ++last); return ids.get(shape); }
  function under(line, all) {                // the pieces of a line that a closure covers, a step longer at both ends
    var kit = B.closures.kit, pts = kit.steps(line), hit = pts.map(function () { return 0; }), out = [];
    all.forEach(function (c) {
      var on = pts.map(function (p) {
        if (c.skip && c.skip(p)) return false;
        if (p[0] < c.box[0] || p[0] > c.box[2] || p[1] < c.box[1] || p[1] > c.box[3]) return false;
        return c.line ? kit.metres(c.line, p[0], p[1]) <= 30 : kit.inside(c.polys, p[0], p[1]) || c.polys.some(function (q) { return q.some(function (r) { return kit.metres(r, p[0], p[1]) <= 20; }); });
      });
      for (var i = 0, n; i < on.length; i += n || 1) {
        for (n = 0; on[i + n];) n++;
        if (n && (!c.line || longer(pts, i, i + n - 1, 100) || n === on.length || along(c.line, pts[Math.max(0, i - 1)], pts[Math.min(pts.length - 1, i + n)]))) for (var k = 0; k < n; k++) hit[i + k] = 1;      // a road that only crosses a closed one stays as it is
      }
    });
    for (var i = 0, n; i < hit.length; i += n || 1) {
      for (n = 0; hit[i + n];) n++;
      if (n) out.push(pts.slice(Math.max(0, i - 1), i + n + 1));
    }
    return out.filter(function (l) { return l.length > 1; });
  }
  function boxOf(lines) {
    var b = [Infinity, Infinity, -Infinity, -Infinity];
    lines.forEach(function (l) { l.forEach(function (p) { b[0] = Math.min(b[0], p[0]); b[1] = Math.min(b[1], p[1]); b[2] = Math.max(b[2], p[0]); b[3] = Math.max(b[3], p[1]); }); });
    return b;
  }
  function meet(a, b) { return a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1]; }
  function closures() {                      // the red pieces for what is loaded now
    if (!on || !kind || kind === 'bicycle' || !map.getSource('ride_shut') || !B.closures) return;
    var parks = B.closures.inView(), woods = !!B.orders && B.orders.inView();
    // The visitor's today can be the forest's yesterday or tomorrow: what is closed on either counts.
    var days = picked ? [picked] : [''];
    function both(l) { var got = days.map(function (d) { return l.closing(d); }); return got[0] && [].concat.apply([], got); }
    var a = both(B.closures), o = B.orders ? both(B.orders) : null, lost = [];
    if (parks && !a) lost.push(B.closures); if (woods && !o) lost.push(B.orders);
    lost.forEach(function (l) { l.copy().then(function (c) { if (c) closures(); else tellShut(true); }); });
    if (!lost.length) tellShut(false);
    var all = (a || []).concat(o || [], B.county ? both(B.county) : []), key = all.map(function (c) { return idOf(c.line || c.polys[0]); }).join();
    if (key !== cutFor) { cuts = new WeakMap(); cutFor = key; }
    all.forEach(function (c) { c.box = boxOf(c.line ? [c.line] : c.polys.map(function (q) { return q[0]; })); c.box = [c.box[0] - 0.0005, c.box[1] - 0.0004, c.box[2] + 0.0005, c.box[3] + 0.0004]; });
    var out = [];
    SHUT.forEach(function (s) {
      (B.held(s) || []).forEach(function (f) {
        var p = f.properties, got = cuts.get(f);
        if (!f.geometry || (s === 'trails' && !p.motor && !p.note) || (s === 'roads_added' && !p.open && !p.note)) return;
        if (!got) {
          var lines = f.geometry.type === 'LineString' ? [f.geometry.coordinates] : f.geometry.type === 'MultiLineString' ? f.geometry.coordinates : [], b = boxOf(lines), mine = all.filter(function (c) { return meet(c.box, b); });
          got = [];
          if (mine.length) lines.forEach(function (l) { got = got.concat(under(l, mine)); });
          cuts.set(f, got);
        }
        if (got.length && B.layers.shows(s, p)) out.push({ type: 'Feature', properties: Object.assign({}, p, { ride_of: s }), geometry: { type: 'MultiLineString', coordinates: got } });
      });
    });
    var now = JSON.stringify(out);
    if (now !== shutWas) { shutWas = now; map.getSource('ride_shut').setData({ type: 'FeatureCollection', features: out }); }
  }
  function tellShut(failed) {
    lists = failed ? 'The closure lists did not load, so green lines here are not checked against them. ' : '';
    if ($('ride-shut-out').textContent !== lists) $('ride-shut-out').textContent = lists;
    $('ride-shut-out').hidden = !lists;
  }
  document.addEventListener('bcm:layers', closures);
  var W = ['interpolate', ['linear'], ['zoom'], 9, 2, 12, 3.4, 15, 5, 18, 8], CASE = ['interpolate', ['linear'], ['zoom'], 9, 3.6, 12, 6, 15, 8, 18, 12];
  function layers() {
    ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'].forEach(function (s) { B.src(s); });
    if (map.getLayer('ride-roads')) return;
    // Below the closures, also those that are switched on later (js/map.js puts them above what is here).
    var after = ['closures', 'springs', 'gates', 'buildings', 'mines', 'sites', 'airports'].map(function (g) { return (B.drawn[g] || []).filter(function (id) { return map.getLayer(id); })[0]; }).filter(Boolean)[0], names = [];
    function add(l) { map.addLayer(l, after); }
    var round = { 'line-cap': 'round', 'line-join': 'round' };
    [['ride-open', 'roads_added'], ['ride-roads', 'mvum_roads'], ['ride-trails', 'mvum_trails'], ['ride-blm', 'trails']].forEach(function (l) {
      add({ id: l[0] + '-case', type: 'line', source: l[1], layout: round, paint: { 'line-color': '#ffffff', 'line-width': CASE } });
      add({ id: l[0], type: 'line', source: l[1], layout: round, paint: { 'line-color': OPEN, 'line-width': W } });
      names.push({ id: l[0] + '-name', type: 'symbol', source: l[1], minzoom: 12, layout: { 'symbol-placement': 'line', 'text-font': B.font, 'text-size': 11,
        'text-offset': [0, 0.9], 'text-field': ['coalesce', ['get', 'name'], ['get', 'id'], ''] },
        paint: { 'text-color': '#0b3d1e', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    });
    [['ride-ask-roads', 'mvum_roads'], ['ride-ask-trails', 'mvum_trails'], ['ride-ask-open', 'roads_added']].forEach(function (l) {
      add({ id: l[0] + '-case', type: 'line', source: l[1], layout: round, paint: { 'line-color': '#2b2118', 'line-width': CASE } });
      add({ id: l[0], type: 'line', source: l[1], paint: { 'line-color': UNSURE, 'line-width': W, 'line-dasharray': [2, 1.2] } });
      add({ id: l[0] + '-name', type: 'symbol', source: l[1], minzoom: 12, layout: { 'symbol-placement': 'line', 'text-font': B.font, 'text-size': 11,
        'text-offset': [0, 0.9], 'text-field': ['coalesce', ['get', 'name'], ['get', 'id'], ''] },
        paint: { 'text-color': '#4a3a00', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    });
    add({ id: 'ride-unsure-case', type: 'line', source: 'trails', layout: round, paint: { 'line-color': '#2b2118', 'line-width': CASE } });
    add({ id: 'ride-unsure', type: 'line', source: 'trails', paint: { 'line-color': UNSURE, 'line-width': W, 'line-dasharray': [2, 1.2] } });
    if (!map.getSource('ride_shut')) map.addSource('ride_shut', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
    add({ id: 'ride-shut-case', type: 'line', source: 'ride_shut', layout: round, paint: { 'line-color': '#ffffff', 'line-width': CASE } });
    add({ id: 'ride-shut', type: 'line', source: 'ride_shut', layout: round, paint: { 'line-color': window.LEGEND.orderShut.color, 'line-width': W } });
    names.forEach(add);
  }
  function routes() { return map.getLayersOrder().filter(function (id) { return ROUTES.test(id); }); }
  function apply() {
    if (!on || !kind) return;
    day.value = picked || today();
    checkedDays = drivingDays().join();
    var bike = kind === 'bicycle';
    if (!bike) layers();
    var f = filters();                        // for a bicycle the map keeps its own colors, and only what is closed to it leaves
    if (bike) showRoutes(); else {
    ['', '-case', '-name'].forEach(function (e) {
      ['open', 'roads', 'trails', 'blm'].forEach(function (s) { B.limit('ride', 'ride-' + s + e, f.green); });
      ['roads', 'trails', 'open'].forEach(function (s) { B.limit('ride', 'ride-ask-' + s + e, f.dashed); });
    });
    B.limit('ride', 'ride-unsure', f.dashed); B.limit('ride', 'ride-unsure-case', f.dashed);
    var red = ['any', f.green, f.dashed];      // only where a green or dashed line would be
    B.limit('ride', 'ride-shut', red); B.limit('ride', 'ride-shut-case', red);
    closures();
    B.layers.apply();                         // a part switched off in Layers stays off here too
    map.getLayersOrder().forEach(function (id) {
      if (id.indexOf('ride-') === 0) map.setLayoutProperty(id, 'visibility', 'visible');
      else if (ROUTES.test(id) && map.getLayoutProperty(id, 'visibility') !== 'none') { if (hid.indexOf(id) < 0) hid.push(id); map.setLayoutProperty(id, 'visibility', 'none'); }
    });
    }
    ROADS.concat(bike ? routes() : []).forEach(function (id) { B.limit('ride', id, f.rest); });
    if (!bike) routes().forEach(function (id) { B.limit('ride', id, null); });
    var p = (day.value || today()).split('-'), d = new Date(+p[0], +p[1] - 1, +p[2]);
    out.textContent = WORDS[kind] + ', ' + d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    out.dataset.icon = { car: 'jeep', utv: 'utv', atv: 'atv', motorcycle: 'moto', bicycle: 'bike' }[kind];
    $('ride-short').textContent = bike ? 'Hidden: trails in wilderness, listed for foot and horse only, closed by their own name, or closed to bicycles that day by a record we have. Check local rules for the rest.' :
      (kind === 'utv' && narrow() ? 'Many Black Hills trails take only vehicles 62 inches wide or less: tap one for its limit. ' : '') + (kind === 'car' ? 'Green is for jeeps, SUVs and pickups: tap a road to see if a low car may use it. ' : '') +
      'Red: under a closure on our lists, which do not hold every one. Routes listed as closed to you are hidden, and so are hiking trails. Dashed routes need confirmation. Check signs.';
    Array.prototype.forEach.call(pick.querySelectorAll('[data-ride]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-ride') === kind)); });
    if (!small) $('ride-legend').hidden = false;
    $('ride-key').hidden = bike;
    $('ride-unsure-key').hidden = bike;
    if (bike) tellShut(false);
    B.layers.changed();
  }
  function legend(open) {
    $('ride-legend').hidden = !open;
    $('ride-summary').hidden = open || !small || !kind;
    $('ride-summary').textContent = kind === 'bicycle' ? 'Wilderness trails are hidden. Check signs.' : 'Records only. Red: closed. Dashed: confirm. Check signs.';
    $('ride-toggle').setAttribute('aria-expanded', String(open));
    $('ride-toggle').textContent = open ? 'Hide legend' : 'Legend';
  }
  function folded(yes) {                     small = yes;   // once chosen, a small card at the top leaves the map and its buttons free
    if (yes) $('top-bars').appendChild(bar); else document.body.appendChild(bar);
    bar.classList.toggle('top-bar', yes);
    $('ride-toggle').hidden = !yes;
    legend(!yes && !!kind);
    pick.hidden = yes;
    $('ride-change').hidden = !yes;
  }
  function start() {
    if (B.stand && B.stand.on()) { B.toast('Leave the standing view first.', true); return; }
    if (B.region().id === 'ON') { B.toast('This works in the United States only. In Ontario, solid brown trails have motor use on record: tap one to see for which machines, and its pass.', true); return; }
    if (B.region().id !== 'US') { B.toast('There are no records of which vehicles may use the roads and trails in ' + B.region().name + '. This works in the United States only.', true); return; }
    B.only('ride');
    on = true;
    day.value = picked || today();
    bar.hidden = false;
    folded(false);
    $('ride-legend').hidden = !kind;
    if (kind) apply(); else { out.textContent = 'What are you driving?'; delete out.dataset.icon; }
  }
  function stop() {
    if (!on) return;
    on = false; kind = null; small = false;
    bar.hidden = true;
    ROADS.concat(routes()).forEach(function (id) { B.limit('ride', id, null); });
    showRoutes();
    ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'].forEach(function (s) { B.letGo(s); });
    B.layers.changed();
  }
  function showRoutes() {                    // our green lines away, the map's own routes back
    map.getLayersOrder().forEach(function (id) { if (id.indexOf('ride-') === 0) map.setLayoutProperty(id, 'visibility', 'none'); });
    hid.forEach(function (id) {               // only what is still switched on in Layers
      var g = B.groups.filter(function (g) { return g.id === (id.indexOf('trails') === 0 ? 'trails' : 'mvum'); })[0];
      if (map.getLayer(id) && g.on) map.setLayoutProperty(id, 'visibility', 'visible');
    });
    hid = [];
  }
  B.ride = function () { return on && kind ? { kind: kind, day: picked || today(), picked: picked } : null; };
  B.bars.ride = { hide: function () { if (!small || !kind) stop(); } };      // chosen: it stays while another tool is open
  $('panel-ride').addEventListener('click', function () { $('panel-close').click(); start(); });
  $('tool-ride').addEventListener('click', function () { B.tools(false); start(); });
  pick.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ride]');
    if (!b) return;
    kind = b.getAttribute('data-ride');      B.mode = null;      // js/plan.js: a vehicle picked after the Hiking set counts
    try { apply(); folded(true); $('ride-change').focus(); } catch (err) { stop(); B.toast('The map is still loading. Try again in a moment.', true); }
  });
  day.addEventListener('change', function () { picked = day.value; apply(); });
  document.addEventListener('bcm:region', function () { if (on) { stop(); B.only(); } });      // the records are American
  $('ride-toggle').addEventListener('click', function () { legend($('ride-legend').hidden); });
  $('ride-change').addEventListener('click', function () { folded(false); });
  $('ride-close').addEventListener('click', function () { stop(); B.only(); });
  var had = '';
  function checkDay() {
    if (on && kind && (day.value !== (picked || today()) || checkedDays !== drivingDays().join())) apply();
  }
  VEHICLES.watchDay(checkDay);
  map.on('moveend', checkDay);
  function unseen() { return loaded() !== notes; }
  document.addEventListener('bcm:held', function () {      // new lines are on their way to the map (show() in js/map.js): their limits and closures are read before they are drawn
    if (!on || !kind) return;
    try { if (unseen()) apply(); else closures(); } catch (e) { /* the map is still loading: 'idle' does it */ }
  });
  // Another area came in with BLM limits not seen before, or a layer was switched on: work the list out again.
  map.on('idle', function () {
    if (!on || !kind) return;
    checkDay();
    closures();                              // roads or lists that came in since; nothing is drawn again when nothing changed
    var key = map.getLayersOrder().filter(function (id) { return ROADS.indexOf(id) >= 0 || ROUTES.test(id); }).join() + (kind === 'utv' && narrow());
    var back = kind !== 'bicycle' && map.getLayersOrder().some(function (id) { return ROUTES.test(id) && map.getLayoutProperty(id, 'visibility') !== 'none'; });
    if (back || key !== had || loaded() !== notes) { had = key; apply(); }
  });
})();
