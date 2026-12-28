/* Trailcheat: airports. A badge and a line in Search for every airport with airline service on this map and, close in, its terminal: outlines,
   gates, security, baggage claim, restrooms, food, parking, rental cars and the drop-off and pick-up roads. The layers are in js/map.js.

   From OpenStreetMap (tools/fetch_airports.py), as files of this site: layers/airports/index.json is small and has every airport,
   layers/airports/<code>.json is asked for only when that airport is on screen, and let go when it has left.
   What must stay: gates are drawn only where the tool found enough of them against the airport's own list, and the popup says how many;
   what is not mapped is named, so an empty floor never reads as "none here"; the level is said where it is on record; every popup links to
   the airport's own page (its terminal map is its own work: linked, never copied) and says that gates change. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, LEGEND = window.LEGEND, FROM = 13, INDEX = 'layers/airports/index.json';
  var ICON = { gate: 'airGate', security: 'airSecurity', bags: 'airBags', toilet: 'airToilet', food: 'airFood', parking: 'airParking', rental: 'airRental', curb: 'airCurb' };
  var MISSING = [['security', 'security'], ['bags', 'baggage claim'], ['toilet', 'restrooms'], ['food', 'food'], ['parking', 'parking'], ['rental', 'rental cars'], ['dropoff', 'the drop-off road'], ['pickup', 'the pick-up road']];
  // held: airport -> its features, 'asked' or 'failed'. wanted: a link or Search asked for an airport before the list was here.
  var on = false, all = null, asking = false, copied = '', held = {}, tried = {}, wanted = '', triedList = 0;

  function get(url) {
    return fetch(url, { cache: 'no-cache' }).catch(function () { return fetch(url, { cache: 'force-cache' }); })
      .then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }
  function idle() { return B.embed && document.documentElement.classList.contains('embed-idle'); }      // the front page's window, not tapped yet
  function list() {
    if (all || asking || Date.now() - triedList < 15000) return;
    asking = true;
    triedList = Date.now();
    get(INDEX).then(function (d) {
      if (!d || !Array.isArray(d.airports)) throw new Error('airports');      // with no signal sw.js answers with an empty layer
      all = d.airports;
      copied = d.copied || '';
      failed(false);
      draw();
      document.dispatchEvent(new CustomEvent('bcm:airports'));
      if (wanted) { var a = byId(wanted); wanted = ''; if (a) go(a, true); }
      look();
    }).catch(function () { failed(true); wanted = ''; }).then(function () { asking = false; });
  }
  function failed(yes) { var n = document.getElementById('failed-airports'); if (n) n.hidden = !yes; }
  function byId(id) { return (all || []).filter(function (a) { return a.id === id; })[0]; }

  // ---- Drawing
  function put(source, features) {
    var s = map.getSource(source);
    if (s) s.setData({ type: 'FeatureCollection', features: features });
  }
  function draw() {
    put('airports', (all || []).map(function (a) {
      return { type: 'Feature', properties: { id: a.id, code: a.code, name: a.name }, geometry: { type: 'Point', coordinates: a.at } };
    }));
    terminals();
  }
  function terminals() {
    var shapes = [], spots = [];
    Object.keys(held).forEach(function (id) {
      if (!Array.isArray(held[id])) return;
      held[id].forEach(function (f) { (f.properties.icon ? spots : shapes).push(f); });
    });
    put('airport_shapes', shapes);
    put('airport_spots', spots);
  }
  function look() {
    if (!on || idle()) return;
    if (!all) { list(); return; }
    var v = B.flatBounds(), close = map.getZoom() >= FROM, gone = false;
    all.forEach(function (a) {
      var seen = close && a.box[0] < v.getEast() && a.box[2] > v.getWest() && a.box[1] < v.getNorth() && a.box[3] > v.getSouth();
      if (!seen) { if (held[a.id]) { gone = gone || Array.isArray(held[a.id]); delete held[a.id]; } return; }
      if (held[a.id] && !(held[a.id] === 'failed' && Date.now() - tried[a.id].at > 15000)) return;
      held[a.id] = 'asked';
      var mine = tried[a.id] = {}, now = Date.now();      // each try its own: an older answer must not speak for a newer one
      mine.at = now;
      get('layers/airports/' + a.id + '.json').then(function (d) {
        if (!d || d.id !== a.id || !Array.isArray(d.features)) throw new Error(a.id);
        if (held[a.id] !== 'asked' || tried[a.id] !== mine) return;           // left while it was on its way
        d.features.forEach(function (f) {
          f.properties.air = a.id;
          if (ICON[f.properties.kind]) f.properties.icon = ICON[f.properties.kind];
        });
        held[a.id] = d.features;
        terminals();
      }).catch(function () {
        if (held[a.id] !== 'asked' || tried[a.id] !== mine) return;
        if (!on) { delete held[a.id]; return; }                // switched off meanwhile: no word about it, and asked for again when it is on
        held[a.id] = 'failed';
        B.toast('The terminal of ' + a.name + ' did not load, so the map is missing it. Move the map to try again.', true);
      });
    });
    if (gone) terminals();
  }

  // ---- The popup
  function link(el, a) {
    if (!/^https:\/\//.test(a.page || '')) return;
    var n = document.createElement('a');
    n.href = a.page; n.textContent = a.map ? 'Official terminal map' : 'Official airport page'; n.rel = 'noopener'; n.target = '_blank'; n.className = 'site-link';
    el.appendChild(n);
  }
  function gatesOf(a) {
    if (!a.gates) return 'Not shown: too few of them are mapped, or the airport’s own list was not found to compare with. ' + (a.page ? 'Use the airport’s own page.' : 'Use the signs.');
    return a.gates + ' gate names are mapped here. The airport ' + (a.named ? 'names ' : 'says it has ') + a.says + (a.has < a.says ? ', so some are missing here.' : '. Some may be missing or renamed.');
  }
  function describe(el, h, row, p, source) {
    var a = byId(p.air || p.id), whole = source !== 'airport_spots';
    if (!a) { h.textContent = p.name || 'Airport'; return; }
    if (whole) {
      h.textContent = a.name + ' (' + a.code + ')';
      if (source === 'airport_shapes' && p.name) row(el, 'Building', p.name);
      row(el, 'Gates', gatesOf(a));
      var not = MISSING.filter(function (m) { return !a[m[0]]; }).map(function (m) { return m[1]; });
      row(el, 'Not on this map yet', not.join(', '));
      if (held[a.id] === 'failed') row(el, 'Warning', 'The terminal did not load. Check your signal and move the map.');
    } else {
      h.textContent = p.kind === 'gate' ? 'Gate ' + p.name : p.name || LEGEND[p.icon].label;
      if (p.kind !== 'gate' && p.name) row(el, 'What', LEGEND[p.icon].label);
      row(el, 'Airport', a.name + ' (' + a.code + ')');
      if (['parking', 'curb'].indexOf(p.kind) < 0) row(el, 'Level', p.level ? p.level + ' in OpenStreetMap. The signs may count the floors differently.' : 'not known. Follow the signs.');
    }
    link(el, a);
    row(el, 'Note', 'Gates change: check your airline or the signs.' + (p.kind === 'parking' || p.kind === 'curb' ? ' Lots and roads change too.' : ''));
    var day = /^(\d{4})-(\d\d)-(\d\d)$/.exec(copied);
    row(el, 'From', '© OpenStreetMap contributors' + (day ? ', copied ' + new Date(+day[1], day[2] - 1, +day[3]).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }) : ''));
    if (source === 'airports' && map.getZoom() < 14) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'copy air-go';
      b.textContent = 'Show the terminal';
      b.addEventListener('click', function () { B.closeSpot(); go(a); });
      el.appendChild(b);
    }
  }
  function card(a) {
    var el = document.createElement('div'), h = document.createElement('h3');
    el.className = 'pop';
    el.appendChild(h);
    describe(el, h, function (parent, k, v) {
      if (!v) return;
      var p = document.createElement('p'), s = document.createElement('strong');
      s.textContent = k + ': ';
      p.appendChild(s);
      p.appendChild(document.createTextNode(v));
      parent.appendChild(p);
    }, { id: a.id }, 'airport_shapes');
    el._source = 'airports';
    el._props = { id: a.id, name: a.name };
    return el;
  }

  // ---- Search and links
  function go(a, direct) {
    if (!on) B.setGroup('airports', true);
    B.goAirport(a, function () { return card(a); }, direct);
  }
  function match(text) {
    if (!all) { list(); return []; }
    var words = text.toLowerCase().replace(/[.,()'’]/g, ' ').split(/[\s\/-]+/).filter(Boolean);
    if (!words.length || text.trim().length < 3) return [];
    var asked = words.some(function (w) { return /^(airports?|terminals?|gates?)$/.test(w); });
    var rest = words.filter(function (w) { return !/^(airports?|terminals?|gates?|the)$/.test(w); });
    if (!rest.length) return [];
    var other = B.bare(text).split(' ').filter(function (w) { return w && !/^(airports?|terminals?|gates?|the)$/.test(w); });
    return all.map(function (a) {
      var names = (a.name + ' ' + a.town + ' ' + a.code + ' ' + a.state).toLowerCase().replace(/[.,()'’]/g, ' ').split(/[\s\/-]+/), code = rest.length === 1 && rest[0] === a.id;
      var hit = rest.every(function (w) { return names.some(function (n) { return n.indexOf(w) === 0; }); });
      if (!hit && other.length) { names = B.bare(a.name + ' ' + a.town).split(' '); hit = other.every(function (w) { return names.some(function (n) { return n.indexOf(w) === 0; }); }); }      // Saint George is St. George, Montréal Montreal
      return hit ? { airport: a, sure: code || asked } : null;
    }).filter(Boolean).slice(0, 8);
  }

  B.airports = {
    turn: function (yes) { on = yes; if (on) { if (all) draw(); look(); } },
    describe: describe, match: match, go: go,
    link: function (id) {                                     // map#go=boi
      if (!/^[a-z0-9]{3}$/.test(id)) return;
      if (byId(id)) go(byId(id), true); else { wanted = id; list(); }
    }
  };
  map.on('moveend', look);
  map.on('movestart', function (e) { if (e.originalEvent) wanted = ''; });      // the visitor went on by hand: a late list must not pull the map away
  // The front page's window was tapped: the map takes its new size first, or an airport outside the small window would be let go and asked for again.
  var slept = idle();
  if (B.embed) new MutationObserver(function () {
    if (idle() === slept) return;
    slept = !slept;
    if (!slept) { map.resize(); look(); }
  }).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  if (map.getSource('airports')) B.airports.turn(B.groups.filter(function (g) { return g.id === 'airports'; })[0].on);      // the map was ready before this file
  ['pointerdown', 'keydown', 'wheel'].forEach(function (n) { document.addEventListener(n, function () { wanted = ''; }, { capture: true, passive: true }); });      // a search picked meanwhile wins
  if (B.airportLink) { B.airports.link(B.airportLink); delete B.airportLink; }
})();
