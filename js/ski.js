/* Over a ski area: a card with the way into its 3D map and its PDF, and a choice of what to look at.
   Ski runs, summer trails and roads share the same hillside, so by default only the ones in season are drawn there.
   Only lines that lie inside the ski area are left out; main roads and everything outside it stay as they are.
   Nothing is stored: the choice is forgotten when the page closes. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.ski) return;
  var map = B.map, $ = function (id) { return document.getElementById(id); };
  var bar = $('ski-bar'), out = $('ski-name'), pdf = $('ski-pdf'), key = $('ski-key'), more = $('ski-more'), fold = $('ski-fold');
  var month = new Date().getMonth(), show = month >= 10 || month <= 3 ? 'ski' : 'summer';       // November to April
  var shut = {}, back = $('ski-back');              // ski areas whose box the visitor closed
  var here = null, bare = false, PAD = 0.012;       // bare: its runs are not drawn on this map (no map area there yet)
  var SUMMER = ['roads', 'mvum', 'trails'];

  function covers(s) {
    var c = map.getCenter(), x = s.box;
    return map.getZoom() >= 11.2 && c.lng > x[0] && c.lng < x[2] && c.lat > x[1] && c.lat < x[3];
  }
  function off(s) {                               // how far the middle of the map is from the middle of a ski area
    var c = map.getCenter(), x = s.box;
    return Math.hypot((c.lng - (x[0] + x[2]) / 2) * Math.cos(c.lat * Math.PI / 180), c.lat - (x[1] + x[3]) / 2);
  }
  function ring(s) {
    var x = s.box, w = x[0] - PAD, a = x[1] - PAD, e = x[2] + PAD, n = x[3] + PAD;
    return { type: 'Polygon', coordinates: [[[w, a], [e, a], [e, n], [w, n], [w, a]]] };
  }
  B.skiSummer = function () { return here && !bare && !shut[here.id] && show === 'summer' ? here.resort || here.name : ''; };      // js/ski3d.js: the resort whose lifts are hidden
  function both(id, extra) { B.limit('ski', id, extra); }      // the layer's own filter, with ours added
  function draw() {
    var inside = here && ring(here), plain = !here || bare || shut[here.id], noSummer = !plain && show === 'ski', noSki = !plain && show === 'summer';
    SUMMER.forEach(function (g) {
      B.drawn[g].forEach(function (id) {
        if (map.getLayer(id)) both(id, noSummer ? ['any', ['==', ['get', 'kind'], 'main'], ['!', ['within', inside]]] : null);
      });
    });
    B.drawn.ski.forEach(function (id) {
      if (id !== 'ski-icon' && id !== 'backcountry-icon' && map.getLayer(id)) both(id, noSki ? ['!=', ['get', 'resort'], here.resort || here.name] : null);
    });
  }
  var asked = {};
  function snow() {                               // the snow station at the resort, or NOAA's estimate where there is none, asked at most every half hour
    var s = here, p = $('ski-snow');
    p.hidden = true;
    if (!bare && show === 'summer' || !s.snotel && !window.SnowEstimate) return;      // an older saved snow.js has no estimate
    var a = asked[s.id];
    if (!a || Date.now() - a.t > 1800000) a = asked[s.id] = { t: Date.now(), get: s.snotel ? window.SnowReport(s.snotel, s.zone, s.station) : window.SnowEstimate((s.box[0] + s.box[2]) / 2, (s.box[1] + s.box[3]) / 2) };
    a.get.then(function (r) {
      if (here !== s || !bare && show === 'summer') return;
      if (r.format) r.format();
      p.textContent = '';
      var b = document.createElement('strong'), l = document.createElement('a');
      b.textContent = r.main; p.appendChild(b); p.appendChild(document.createTextNode('. ' + r.more + '. '));
      if (s.report) { l.href = s.report; l.target = '_blank'; l.rel = 'noopener'; l.textContent = 'What is open'; p.appendChild(l); }
      p.hidden = false;
    }, function () {
      delete asked[s.id];
      if (here !== s || !bare && show === 'summer') return;
      p.textContent = s.snotel ? 'USDA snow station: no current reading.' : 'NOAA snow estimate did not load.';
      p.hidden = false;
    });
  }
  document.addEventListener('bcm:units', function () {
    if (here && !$('ski-snow').hidden) snow();
  });
  var priv = null;                                // a private ski area says so first
  function closedFirst() {
    if (priv) priv.hidden = !here.closed;
    if (!here.closed) return;
    if (!priv) {
      priv = document.createElement('p');
      priv.className = 'first-word';
      bar.insertBefore(priv, bar.querySelector('.ski-open'));
    }
    priv.textContent = here.closed;
  }
  var beyond = null;                              // the link to a backcountry map beside this ski area
  function wild() {
    var b = (B.backcountry || []).filter(function (b) { return b.beside.indexOf(here.id) >= 0; })[0];
    if (beyond) beyond.hidden = !b;
    if (!b) return;
    if (!beyond) {
      beyond = document.createElement('a');
      beyond.className = 'ski-beyond';
      beyond.target = '_top';
      $('ski-snow').parentNode.insertBefore(beyond, $('ski-snow').nextSibling);
    }
    beyond.href = b.at;
    beyond.textContent = 'Backcountry map: avalanche terrain';
  }
  function words() {
    closedFirst(); snow(); wild();
    out.textContent = here.name;
    $('ski-3d').href = here.at;
    pdf.hidden = !here.pdf;
    if (here.pdf) { pdf.href = here.pdf; pdf.textContent = 'PDF map (' + here.mb + ' MB)'; }
    Array.prototype.forEach.call(bar.querySelectorAll('[data-show]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-show') === show)); });
    key.textContent = '';
    bar.querySelector('.ski-show').hidden = fold.hidden = bare;
    folded(!bare && closed);
    if (bare) {
      $('ski-note').textContent = 'Runs, lifts and directions are on the 3D ski map. They are not drawn on this map yet. Unofficial: follow ski patrol, ropes and signs.';
      return;
    }
    var L = show === 'summer' ? [] : ['skiLift', 'skiEasy', 'skiMore', 'skiMost', 'skiExpert'];
    if (show !== 'ski') L = L.concat(['trailOther', 'roadOther']);
    L.forEach(function (k) {
      var li = document.createElement('li'), t = document.createElement('span');
      li.appendChild(B.sample(k));
      t.textContent = { skiLift: 'Lift: the chair shows how many ride', skiEasy: 'Easiest run', skiMore: 'More difficult', skiMost: 'Most difficult', skiExpert: 'Experts only', trailOther: 'Summer trail', roadOther: 'Road' }[k];
      li.appendChild(t);
      key.appendChild(li);
    });
    $('ski-note').textContent = show === 'ski' ? 'Arrows point downhill. Most summer trails and small roads are hidden here. Unofficial: follow ski patrol, ropes and signs.' :
      show === 'summer' ? 'Ski runs and lifts are hidden here.' : 'Everything at once: ski runs have arrows, summer trails are green dashes.';
  }
  // Fitting a spot card can push the centre beyond the ski area. Keep
  // that card through idle and dismissal, until the next map move.
  var kept = null;
  map.on('movestart', function (event) { kept = event.spotPan ? here : null; });
  function look() {
    var now = kept || B.ski.filter(covers).sort(function (a, b) { return off(a) - off(b); })[0] || null;      // neighbours can overlap
    var none = !!now && !B.skiDrawn(now);
    if (now !== here || none !== bare) {
      here = now; bare = none;
      box();
      B.layers.changed();
    }
    draw();
  }
  function box() {                                // closed: a small button stays, and nothing is left out of the map
    var gone = !!here && !!shut[here.id];
    bar.hidden = !here || gone;
    if (back) back.hidden = !gone;
    if (gone) back.textContent = here.name + ' ski map';
    else if (here) words();
  }
  function close(yes) {
    if (!here) return;
    shut[here.id] = yes;
    box(); draw();
    B.layers.changed();
    (yes ? back : $('ski-close')).focus({ preventScroll: true });
  }
  if (back && $('ski-close')) {                   // while a new version goes live the page can still be the older one
    $('ski-close').addEventListener('click', function () { close(true); });
    back.addEventListener('click', function () { close(false); });
  }
  bar.addEventListener('click', function (e) {
    var b = e.target.closest('[data-show]');
    if (!b) return;
    show = b.getAttribute('data-show');
    if (show !== 'summer') turnOn(['ski']);
    if (show !== 'ski') turnOn(['trails', 'roads']);
    B.closeSpot();
    words(); draw();
    B.layers.changed();
  });
  function turnOn(ids) {                           // asked for by name, so it must appear even if its switch was off
    B.groups.forEach(function (g) { if (ids.indexOf(g.id) >= 0 && !g.on) B.setGroup(g.id, true); });
  }
  var closed = window.innerWidth < 700 || B.embed;  // on a phone the map keeps the room
  function folded(yes) {
    more.hidden = yes;
    fold.textContent = yes ? 'Show key' : 'Hide key';
    fold.setAttribute('aria-expanded', String(!yes));
  }
  fold.addEventListener('click', function () { closed = !more.hidden; folded(closed); });
  folded(closed);
  map.on('moveend', look);
  document.addEventListener('bcm:areas', look);
  map.on('idle', look);                            // a layer switched on late gets the same treatment
  look();
})();
