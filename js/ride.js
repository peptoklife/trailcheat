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
  var WORDS = { motorcycle: 'Dirt bike', atv: 'ATV, 50 in or less', utv: 'UTV, over 50 in', car: 'Jeep, truck or car', bicycle: 'Bicycle' };
  var ROADS = ['roads-case', 'roads-solid', 'roads-main-case', 'roads-main', 'roads-dash', 'roads-label', 'streets-label'];
  var WILD = ['trails-case', 'trails-wild', 'trails-label'], ROUTES = /^(mvr|mvt|trails)-/;
  var ASK = 'BLM: People ride here, but BLM has no decision on record yet. Check with the field office';      // tools/blm_public.py writes it
  var MONTHS = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
  function today() { var d = new Date(), t = function (n) { return (n < 10 ? '0' : '') + n; }; return d.getFullYear() + '-' + t(d.getMonth() + 1) + '-' + t(d.getDate()); }
  function dayNumber() { var p = (day.value || today()).split('-'); return +p[1] * 100 + +p[2]; }

  // "06/16-09/14" in the data, or two or three seasons, "01/01-04/30,06/16-12/31": is the day in one? Dates may run over New Year.
  function open(field, d) {
    var v = ['coalesce', ['get', field], ''];
    function season(at) {
      var n = function (a) { return ['to-number', ['slice', v, at + a, at + a + 2], 0]; };
      var from = ['+', ['*', 100, n(0)], n(3)], to = ['+', ['*', 100, n(6)], n(9)];
      return ['case', ['<=', from, to], ['all', ['>=', d, from], ['<=', d, to]], ['any', ['>=', d, from], ['<=', d, to]]];
    }
    return ['any', ['all', ['in', ['length', v], ['literal', [11, 23, 35]]], season(0)], ['all', ['in', ['length', v], ['literal', [23, 35]]], season(12)], ['all', ['==', ['length', v], 35], season(24)]];
  }
  // BLM words like "Closed March 1 - June 15". A closure for part of the day counts as closed: better left out than wrong.
  // Every closure in the note counts. Words these lines cannot read: left out, not guessed. ("Motorcycles only" is for filters(); "kinds not listed" is drawn dashed.)
  // Also for js/files.js: 'closed', 'unclear' (words it cannot read), 'width' (a UTV over 50 in: it may or may not fit) or ''. js/plan-worker.js reads them the same way.
  function closedNote(note, d, kind) {
    var shut = false, tight = false, width = { motorcycle: 0, atv: 50, utv: 51 };
    var rest = note.replace(/^(BLM|State record|Park rule): /, '').replace(/only vehicles (\d+) inches wide or less/gi, function (all, inches) {
      if (+inches < (kind in width ? width[kind] : 999)) shut = true;        // no car is known to fit
      else if (kind === 'utv') tight = true;
      return '';
    }).replace(/street-legal vehicles only(, no ATVs or UTVs)?/gi, function () {
      if (kind !== 'car') shut = true;       // a dirt bike as sold has no plate
      return '';
    }).replace(/closed (\w+) (\d+) - (\w+) (\d+)/gi, function (all, m1, d1, m2, d2) {
      var a = (MONTHS.indexOf(m1.toLowerCase()) + 1) * 100 + +d1, b = (MONTHS.indexOf(m2.toLowerCase()) + 1) * 100 + +d2;
      if (a < 100 || b < 100 || (a <= b ? d >= a && d <= b : d >= a || d <= b)) shut = true;
      return '';
    }).replace(/(motorcycles|atvs) only|motor vehicles allowed, kinds not listed|\d+(:\d+)? ?[ap]\.?m\b\.?/gi, '');
    return shut ? 'closed' : /[a-z0-9]/i.test(rest) ? 'unclear' : tight ? 'width' : '';
  }
  B.closedNote = closedNote;
  // The trail kind that holds once the note is read too: the note is the stricter of the two. For the popup and js/files.js.
  B.useFits = function (p) {
    var note = p.note || '', wide = /only vehicles (\d+) inches wide or less/i.exec(note);
    if (/motorcycles only/i.test(note) || (wide && +wide[1] < 50)) return '';
    return p.use === 'UTV trail' && (wide || /\bATVs only/i.test(note)) ? 'ATV trail' : p.use;
  };
  function limitsSeen() {                    // every BLM limit on the roads and motor trails now loaded
    var seen = {};
    (B.held('trails') || []).forEach(function (f) { var p = f.properties; if (p.motor && p.note) seen[p.note] = 1; });
    (B.held('roads_added') || []).forEach(function (f) { if (f.properties.note) seen[f.properties.note] = 1; });
    return seen;
  }
  function narrow() {                        // are routes with the Black Hills' 62 inch limit loaded?
    return (B.held('mvum_trails') || []).some(function (f) { return /62 inches/.test(f.properties.rule || ''); });
  }
  function filters() {
    var d = dayNumber(), seen = limitsSeen(), shut = [], tight = [];
    Object.keys(seen).forEach(function (n) {
      var says = closedNote(n, d, kind);
      if (says === 'closed' || says === 'unclear' || (kind !== 'motorcycle' && /motorcycles only/i.test(n)) || (kind !== 'atv' && /\bATVs only/i.test(n))) shut.push(n); else if (says) tight.push(n);
    });
    notes = Object.keys(seen).sort().join('|');
    var agency = kind === 'utv' ? ['all', ['!', ['in', ['get', 'symbol'], ['literal', B.width50]]], open('atv', d)] : open(kind, d);
    var uses = { motorcycle: ['Motorcycle single track', 'ATV trail', 'UTV trail'], atv: ['ATV trail', 'UTV trail'], utv: ['UTV trail'], car: [] }[kind];
    // Forest Service records with dates missing (stricter() in js/map.js): dashed, not green and not hidden.
    var asks = ['in', { car: 'c', motorcycle: 'm', atv: 'a', utv: 'a' }[kind], ['coalesce', ['get', 'ask'], '']], ask = kind === 'utv' ? ['all', ['!', ['in', ['get', 'symbol'], ['literal', B.width50]]], asks] : asks;
    agency = ['all', agency, ['!', asks]];
    var motor = ['all', ['==', ['get', 'motor'], true], ['!=', ['get', 'wilderness'], true], ['!', ['in', ['coalesce', ['get', 'note'], ''], ['literal', shut]]]];
    var note = ['coalesce', ['get', 'note'], ''];
    // Dashed: no machine named, or only a state's list has it (by: for information, never "listed open"). Never compare two plain
    // words in a filter (['==', 'atv', 'utv']): the map library then reads the whole filter the old way and hiking trails come through.
    var classes = { motorcycle: ['Motorcycle', 'Trials Bike'], atv: ['Quad'], utv: ['Side By Side'], car: ['4-Wheel Drive'] };
    // The Rubicon Trail (tools/riding.py): its county names no classes, so it is dashed for every machine.
    var state = ['any', ['in', ['coalesce', ['get', 'vehicle'], ''], ['literal', ['4x4 route']]], ['all', ['==', ['get', 'status'], 'Open'], ['in', ['coalesce', ['get', 'vehicle'], ''], ['literal', classes[kind]]]]];
    var maybe = ['any', state, ['all', ['!', ['has', 'use']], ['!', ['has', 'vehicle']]], ['all', ['has', 'by'], ['in', ['coalesce', ['get', 'use'], ''], ['literal', uses]]]];
    var fits = ['!', ['in', note, ['literal', tight]]];
    if (kind === 'utv') maybe.push(['==', ['get', 'use'], 'ATV trail'], ['in', note, ['literal', tight]]);
    // open: BLM's plan lists the road as open to every motor vehicle. Those are drawn green, so they leave the plain roads.
    return { roads: ['all', ['!=', ['get', 'kind'], 'closed'], ['!=', ['get', 'open'], true], ['!', ['in', note, ['literal', shut]]]], open: ['all', ['==', ['get', 'open'], true], ['==', ['get', 'kind'], 'open'], ['!', ['in', note, ['literal', shut]]], fits], agency: agency, ask: ask, blm: motor.concat([fits, ['!', ['has', 'by']], ['in', ['coalesce', ['get', 'use'], ''], ['literal', uses]]]),
      unsure: kind === 'car' ? motor.concat([state]) : ['any', motor.concat([maybe]), ['all', ['!=', ['get', 'wilderness'], true], ['==', note, ASK]]] };
  }
  var W = ['interpolate', ['linear'], ['zoom'], 9, 2, 12, 3.4, 15, 5, 18, 8], CASE = ['interpolate', ['linear'], ['zoom'], 9, 3.6, 12, 6, 15, 8, 18, 12];
  function layers() {
    ['mvum_roads', 'mvum_trails', 'trails', 'roads_added'].forEach(function (s) { B.src(s); });
    if (map.getLayer('ride-roads')) return;
    var round = { 'line-cap': 'round', 'line-join': 'round' };
    [['ride-open', 'roads_added'], ['ride-roads', 'mvum_roads'], ['ride-trails', 'mvum_trails'], ['ride-blm', 'trails']].forEach(function (l) {
      map.addLayer({ id: l[0] + '-case', type: 'line', source: l[1], layout: round, paint: { 'line-color': '#ffffff', 'line-width': CASE } });
      map.addLayer({ id: l[0], type: 'line', source: l[1], layout: round, paint: { 'line-color': OPEN, 'line-width': W } });
      map.addLayer({ id: l[0] + '-name', type: 'symbol', source: l[1], minzoom: 12, layout: { 'symbol-placement': 'line', 'text-font': B.font, 'text-size': 11,
        'text-offset': [0, 0.9], 'text-field': ['coalesce', ['get', 'name'], ['get', 'id'], ''] },
        paint: { 'text-color': '#0b3d1e', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    });
    [['ride-ask-roads', 'mvum_roads'], ['ride-ask-trails', 'mvum_trails']].forEach(function (l) {
      map.addLayer({ id: l[0] + '-case', type: 'line', source: l[1], layout: round, paint: { 'line-color': '#2b2118', 'line-width': CASE } });
      map.addLayer({ id: l[0], type: 'line', source: l[1], paint: { 'line-color': UNSURE, 'line-width': W, 'line-dasharray': [2, 1.2] } });
      map.addLayer({ id: l[0] + '-name', type: 'symbol', source: l[1], minzoom: 12, layout: { 'symbol-placement': 'line', 'text-font': B.font, 'text-size': 11,
        'text-offset': [0, 0.9], 'text-field': ['coalesce', ['get', 'name'], ['get', 'id'], ''] },
        paint: { 'text-color': '#4a3a00', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.6 } });
    });
    map.addLayer({ id: 'ride-unsure-case', type: 'line', source: 'trails', layout: round, paint: { 'line-color': '#2b2118', 'line-width': CASE } });
    map.addLayer({ id: 'ride-unsure', type: 'line', source: 'trails', paint: { 'line-color': UNSURE, 'line-width': W, 'line-dasharray': [2, 1.2] } });
  }
  function apply() {
    if (!on || !kind) return;
    var bike = kind === 'bicycle';
    if (bike) showRoutes(); else {
    layers();
    var f = filters();
    ['', '-case', '-name'].forEach(function (e) {
      B.limit('ride', 'ride-open' + e, f.open); B.limit('ride', 'ride-roads' + e, f.agency); B.limit('ride', 'ride-trails' + e, f.agency); B.limit('ride', 'ride-blm' + e, f.blm);
    });
    ['roads', 'trails'].forEach(function (s) { ['', '-case', '-name'].forEach(function (e) { B.limit('ride', 'ride-ask-' + s + e, f.ask); }); });
    B.limit('ride', 'ride-unsure', f.unsure); B.limit('ride', 'ride-unsure-case', f.unsure);
    B.layers.apply();                         // a part switched off in Layers stays off here too
    map.getLayersOrder().forEach(function (id) {
      if (id.indexOf('ride-') === 0) map.setLayoutProperty(id, 'visibility', 'visible');
      else if (ROUTES.test(id) && map.getLayoutProperty(id, 'visibility') !== 'none') { if (hid.indexOf(id) < 0) hid.push(id); map.setLayoutProperty(id, 'visibility', 'none'); }
    });
    }
    ROADS.forEach(function (id) { B.limit('ride', id, bike ? null : f.roads); });
    WILD.forEach(function (id) { B.limit('ride', id, bike ? ['!=', ['get', 'wilderness'], true] : null); });   // no bicycles in wilderness: federal law
    var p = (day.value || today()).split('-'), d = new Date(+p[0], +p[1] - 1, +p[2]);
    out.textContent = WORDS[kind] + (bike ? '' : ', ' + d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }));
    out.dataset.icon = { car: 'jeep', utv: 'utv', atv: 'atv', motorcycle: 'moto', bicycle: 'bike' }[kind];
    $('ride-short').textContent = bike ? 'Wilderness trails are hidden: no bicycles there. Check local rules for the rest.' :
      (kind === 'utv' && narrow() ? 'Many Black Hills trails take only vehicles 62 inches wide or less: tap one for its limit. ' : '') +
      'Routes listed as closed to you are hidden, and so are hiking trails. Dashed routes need confirmation. Check signs.';
    Array.prototype.forEach.call(pick.querySelectorAll('[data-ride]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-ride') === kind)); });
    $('ride-legend').hidden = false;
    $('ride-key').hidden = bike;
    $('ride-unsure-key').hidden = bike;
    B.layers.changed();
  }
  function folded(yes) {                     small = yes;   // once chosen, a small card at the top leaves the map and its buttons free
    if (yes) $('top-bars').appendChild(bar); else document.body.appendChild(bar);
    bar.classList.toggle('top-bar', yes);
    $('ride-words').hidden = yes;
    pick.hidden = yes;
    $('ride-change').hidden = !yes;
  }
  function start() {
    if (B.stand && B.stand.on()) { B.toast('Leave the standing view first.', true); return; }
    if (B.region().id !== 'US') { B.toast('There are no records of which vehicles may use the roads and trails in ' + B.region().name + '. This works in the United States only.', true); return; }
    B.only('ride');
    on = true;
    if (!day.value) day.value = today();
    bar.hidden = false;
    folded(false);
    $('ride-legend').hidden = !kind;
    if (kind) apply(); else { out.textContent = 'What are you driving?'; delete out.dataset.icon; }
  }
  function stop() {
    if (!on) return;
    on = false; kind = null; small = false;
    bar.hidden = true;
    ROADS.concat(WILD).forEach(function (id) { B.limit('ride', id, null); });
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
  B.ride = function () { return on && kind ? { kind: kind, day: day.value } : null; };
  B.bars.ride = { hide: function () { if (!small || !kind) stop(); } };      // chosen: it stays while another tool is open
  $('panel-ride').addEventListener('click', function () { $('panel-close').click(); start(); });
  $('tool-ride').addEventListener('click', function () { B.tools(false); start(); });
  pick.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ride]');
    if (!b) return;
    kind = b.getAttribute('data-ride');      B.mode = null;      // js/plan.js: a vehicle picked after the Hiking set counts
    try { apply(); folded(true); $('ride-change').focus(); } catch (err) { stop(); B.toast('The map is still loading. Try again in a moment.', true); }
  });
  day.addEventListener('change', apply);
  document.addEventListener('bcm:region', function () { if (on) { stop(); B.only(); } });      // the records are American
  $('ride-change').addEventListener('click', function () { folded(false); });
  $('ride-close').addEventListener('click', function () { stop(); B.only(); });
  var had = '';
  // Another area came in with BLM limits not seen before, or a layer was switched on: work the list out again.
  map.on('idle', function () {
    if (!on || !kind) return;
    var key = map.getLayersOrder().filter(function (id) { return ROADS.concat(WILD).indexOf(id) >= 0; }).join() + (kind === 'utv' && narrow());
    var back = kind !== 'bicycle' && map.getLayersOrder().some(function (id) { return ROUTES.test(id) && map.getLayoutProperty(id, 'visibility') !== 'none'; });
    if (back || key !== had || (kind !== 'bicycle' && Object.keys(limitsSeen()).sort().join('|') !== notes)) { had = key; apply(); }
  });
})();
