/* Trailcheat: "Stand here and look around". The camera stands on one spot, a little above the ground, and
   turns in place, so the hills on the screen can be matched with the hills outside. Heights are drawn as they are (1x).
   MapLibre 4.7.1 has no such view, so this file sets its camera by hand. The version is pinned: check all of this
   again (the names that start with _, nearZ, farZ, centerPoint, coveringTiles, terrain.pointCoordinate) before moving to another one.
   The 3D ski maps use this very file, with js/around.js and js/compass.js: tools/ski_look.js there stands in for the map's own BCM. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !B.view3d || !window.maplibregl) return;
  var map = B.map, RAD = Math.PI / 180, MC = maplibregl.MercatorCoordinate;
  function $(id) { return document.getElementById(id); }

  var EYE = 5;               // metres above the ground. See CLAUDE.md for why it is not 1.7
  var NEAR = 2;              // nothing nearer than this is drawn (metres)
  var FAR = 80000;           // nor anything farther: 50 miles, or as far as a ski page has heights (B.standFar)
  var ZOOM = 15;             // detail at your feet; it falls off with distance, which keeps the downloads small
  var GRID = [208, 232];     // squares along a side of a ground piece, on a phone and elsewhere (MapLibre: 128; 232 is the most its numbers hold). Apple's graphics chips drop some big triangles that reach behind the eye, and a hole opens in the near ground. 240 views on the steepest ridges: 128 had holes up to 20 % of the picture, 176 one of 3 %, 208 none over 0.1 %
  var AXIS = -5;             // the engine cannot point its camera higher than 5 degrees below level...
  var LOW = -50;             // ...so above that the picture is slid instead, like the shift lens of a building photographer
  var STEEP = 50;            // the top edge can always look 45 degrees up (5 less than this), also on a phone held sideways, whose lens takes in little height
  var NEARER = 8;            // zoom: the hills up to eight times nearer, as in binoculars. The eye stays where it is
  var PEAKS_KM = 56;         // name summits up to 35 miles away
  var ROUND = 40075016.686;  // metres around the equator in MapLibre's sums
  var QUIET = { geolocateSource: true };   // our own movements: "My location" keeps its state

  var on = false, arriving = false, timer = null, back = null;
  var eye = null, head = 0, look = 0, fix = 0, mag = 1, cam = null, following = false, openedAt = 0;

  // ---- The bar at the bottom, and the names over the summits
  var bar = document.createElement('div');
  bar.id = 'stand-bar';
  bar.className = 'stand-bar';
  bar.setAttribute('role', 'region');
  bar.setAttribute('aria-label', 'Standing view');
  bar.hidden = true;
  bar.innerHTML = '<p id="stand-text"><span></span><span></span></p><p class="stand-small">Real heights, seen from about <span id="eye-height"></span> up. Trees may block the view.</p><p id="stand-hidden" class="stand-small" hidden></p><p id="stand-fires" class="stand-small" hidden>Active fires are not drawn in this view.</p><div class="tool-row">' +
    '<button type="button" id="stand-phone" aria-pressed="false" hidden>Turn with my phone</button></div>';
  document.body.appendChild(bar);
  function eyeHeight() { $('eye-height').textContent = B.units.height(EYE); }
  eyeHeight();
  document.addEventListener('bcm:units', function () {
    eyeHeight();
    if (on && !arriving) soon();           // the names get their new widths
  });
  var peaksBox = document.createElement('div');
  peaksBox.className = 'stand-peaks';
  peaksBox.setAttribute('aria-hidden', 'true');
  map.getContainer().appendChild(peaksBox);
  var text = $('stand-text'), phone = $('stand-phone');

  function norm(d) { return ((d % 360) + 360) % 360; }
  function turnBetween(a, b) { return norm(b - a + 180) - 180; }
  var NAMES = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
  function say() {
    text.firstChild.className = arriving ? '' : 'sr-only';      // the dial (js/around.js) shows the direction
    text.lastChild.textContent = '';
    if (arriving) { text.firstChild.textContent = 'Loading the hills around this spot…'; return; }
    var h = Math.round(norm(head)) % 360, f = Math.round(turnBetween(0, fix));
    text.firstChild.textContent = 'Looking ' + h + '° ' + NAMES[Math.round(h / 45) % 8] + '. ';
    if (following) text.lastChild.textContent = 'Turning with your phone' + (f ? ' (' + Math.abs(f) + '° ' + (f > 0 ? 'right' : 'left') + ' by hand)' : '');
  }
  function tell() { if (B.around) B.around(on ? { eye: eye, head: head, cam: cam, summits: summits, following: following } : null); }    // js/around.js

  // ---- The ground, from the height tiles the map already holds
  // Zoomed in, the map lets go of the ground near the feet: the pieces seen here before are kept until standing ends.
  var demTiles = null, kept = {};
  function close(name) {                   // within 8 km: seen again whichever way the visitor turns, so these go last
    var t = name.split('/'), n = 1 << t[0], x = t[1] / n - eye.x, y = t[2] / n - eye.y;
    return Math.hypot(Math.max(x, -x - 1 / n, 0), Math.max(y, -y - 1 / n, 0)) * eye.m < 8000;
  }
  function readTiles() {
    var names = Object.keys(kept);
    if (names.length > 160) names.filter(function (n) { return !close(n); }).concat(names.filter(close)).slice(0, names.length - 120).forEach(function (n) { delete kept[n]; });       // about 40 MB at most
    demTiles = kept;
    var cache = map.style.sourceCaches.dem;
    if (!cache) return;
    Object.keys(cache._tiles).forEach(function (k) {
      var t = cache._tiles[k], c = t.tileID.canonical;
      if (t.dem) { delete demTiles[c.z + '/' + c.x + '/' + c.y]; demTiles[c.z + '/' + c.x + '/' + c.y] = t.dem; }        // the ones in use go to the end: the oldest are let go first
    });
  }
  function ground(x, y, finest) {          // x, y in MapLibre's 0 to 1 world; metres, or null where nothing is loaded
    if (!demTiles) readTiles();
    for (var z = B.demMax || 13; z >= (finest || 6); z--) {
      var n = 1 << z, tx = Math.floor(x * n), ty = Math.floor(y * n), d = demTiles[z + '/' + tx + '/' + ty];
      if (!d) continue;
      var px = (x * n - tx) * d.dim, py = (y * n - ty) * d.dim, i = Math.floor(px), j = Math.floor(py), a = px - i, b = py - j;
      return (d.get(i, j) * (1 - a) + d.get(i + 1, j) * a) * (1 - b) + (d.get(i, j + 1) * (1 - a) + d.get(i + 1, j + 1) * a) * b;
    }
    return null;
  }

  // How high the ground stands against the sky the way the visitor looks, in degrees. Kept for a quarter of a degree. top counts the nearest 300 m too.
  var line = { key: '', up: 0, top: 0 };
  function skyline() {
    var key = Math.round(head * 4) + '/' + eye.x + '/' + eye.y + '/' + Math.round(eye.alt), best = -0.2, near = -0.2;
    if (line.key === key && demTiles) return line;
    walk(Math.sin(head * RAD), Math.cos(head * RAD), FAR, function (d, up) {
      var a = (up - drop(d)) / d;
      if (d > 300) best = Math.max(best, a); else near = Math.max(near, a);
    });
    line = { key: key, up: Math.atan(best) / RAD, top: Math.atan(Math.max(best, near)) / RAD };
    return line;
  }

  // How high the ground stands in the way of the visitor's look, the near ground too: the middle of three ways, or one rock would lift the view.
  var hill = { key: '', up: 0 };
  function rise() {
    var key = Math.round(head) + '/' + eye.x + '/' + eye.y + '/' + Math.round(eye.alt);
    if (hill.key !== key || !demTiles) hill = { key: key, up: [-12, 0, 12].map(function (a) {
      var best = -5;
      walk(Math.sin((head + a) * RAD), Math.cos((head + a) * RAD), FAR, function (d, up) { best = Math.max(best, degrees(d, up)); });
      return best;
    }).sort(function (a, b) { return a - b; })[1] };
    return hill.up;
  }
  // Where the ground ahead rises and would fill the picture, the view tilts by itself until the skyline is a third of the way down. A drag up or down by hand always wins, until the visitor stands somewhere else.
  var usual = 0, byHand = false, tilting = 0, resting = 0;                // usual: where level ground sits, as a share of the height under the middle, so that it stays there when a phone is turned sideways
  function share() { return (Math.tan((look - AXIS) * RAD) + Math.tan(AXIS * RAD)) * cam.f / cam.h; }
  function upMost(wide) { return Math.max(Math.max(wide, STEEP) + AXIS - wide / 2, rise()); }      // how far up place() lets the view go without zoom
  function level() { return Math.min(upMost(lens()), Math.atan(Math.max(usual * cam.h / cam.f - Math.tan(AXIS * RAD), Math.tan((rise() - AXIS) * RAD) - cam.h / 6 / cam.f)) / RAD + AXIS); }
  function tiltUp() {
    if (!on || arriving || byHand || mag > 1 || drag || Math.abs(level() - look) < 0.5) return;
    cancelAnimationFrame(tilting);
    var from = look, start = 0, calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    tilting = requestAnimationFrame(function step(now) {
      if (!on || arriving || byHand || mag > 1 || drag) return;
      start = start || now;
      var t = calm ? 1 : Math.min(1, (now - start) / 350);
      look = from + (level() - from) * t * (2 - t);
      if (t < 1) { turned(); tilting = requestAnimationFrame(step); } else { stale = true; place(true); soon(); }
    });
  }

  // Turning with the phone, follow() brings the tilt along. When the readings stop, the rest of the way is made here: a phone on a table sends none.
  function atRest() { clearTimeout(resting); resting = setTimeout(tiltUp, 500); }

  // ---- The camera
  function lens() {                        // a phone held upright sees too little to the sides with the map's own lens
    var el = map.getContainer(), v = 2 * Math.atan(Math.tan(27.5 * RAD) * el.clientHeight / Math.max(1, el.clientWidth)) / RAD;
    return Math.max(25, Math.min(60, v));
  }
  function place(event) {
    var tr = map.transform, h = tr.height, wide = lens(), f = 0.5 * h * mag / Math.tan(wide / 2 * RAD), fov = 2 * Math.atan(0.5 * h / f) / RAD;
    var most = Math.max(Math.max(wide, STEEP) + AXIS - fov / 2, rise());      // the highest the top edge can look is the same at every zoom. Below a slope as far as its top
    if (mag > 1) most = Math.min(most, Math.max(skyline().top + fov * 0.25, 0));      // zoomed in, the hills stay on the screen: not only sky
    look = Math.max(LOW, Math.min(most, look));
    var axis = Math.min(look, AXIS), shift = look > AXIS ? f * Math.tan((look - AXIS) * RAD) : 0;
    // Finer pictures of the hills as they come nearer. Never past the map's own limit: MapLibre would cut the number, and the camera would slide off the spot.
    var zoom = Math.min(tr.maxZoom, ZOOM + 1.5 * Math.log(mag) / Math.LN2);
    var world = 512 * Math.pow(2, zoom), out = Math.cos(axis * RAD) * f / world;
    var x = eye.x + out * Math.sin(head * RAD), y = eye.y - out * Math.cos(head * RAD);
    var center = new MC(x, y, 0).toLngLat(), scale = ROUND * Math.cos(center.lat * RAD) / world;       // metres in a pixel
    cam = { w: tr.width, h: h, f: f, axis: axis, shift: shift, fov: fov, scale: scale };
    delete map._requestedCameraState;
    map._elevationFreeze = true;           // or MapLibre stands the camera back on the ground at the middle of the screen
    tr.fov = fov;
    tr.zoom = zoom;
    tr.padding = { top: 2 * shift, bottom: 0, left: 0, right: 0 };
    tr.pitch = 90 + axis;
    tr.bearing = head;
    tr.center = center;
    tr.elevation = eye.alt + Math.sin(axis * RAD) * f * scale;
    sky();
    say();
    map.fire('move', QUIET);
    map.fire('rotate', QUIET);
    if (event) map.fire('moveend', QUIET);
    tell();
  }
  // Zoomed in, the far pieces are swapped for sharper ones, one step finer on a phone and two on a computer, but only those inside the narrow view.
  function finer(list, most) {
    var steps = Math.min(cam.w < 700 || cam.h < 500 ? 1 : 2, Math.round(Math.log(mag) / Math.LN2)), half = Math.atan(cam.w / 2 / cam.f) / RAD + 1, out = [];
    function where(t) {                    // 'near' (leave it as it is), 'in' the view, or 'out' of it
      var c = t.canonical, n = 1 << c.z, x = c.x / n + t.wrap - eye.x, y = c.y / n - eye.y, s = 1 / n;
      var far = Math.hypot(Math.max(x, -x - s, 0), Math.max(y, -y - s, 0)), a;
      if (far < s) return 'near';
      a = [[x, y], [x + s, y], [x, y + s], [x + s, y + s]].map(function (p) { return turnBetween(head, Math.atan2(p[0], -p[1]) / RAD); });
      return Math.min.apply(null, a) > half || Math.max.apply(null, a) < -half || Math.min.apply(null, a.map(Math.abs)) > 90 ? 'out' : 'in';
    }
    list.forEach(function (t) {
      var now = [t];
      for (var i = 0; i < steps; i++) {
        now = [].concat.apply([], now.map(function (q) {
          return q.overscaledZ >= most || where(q) !== 'in' ? [q] : q.children(most).filter(function (k) { return where(k) !== 'out'; });
        }));
      }
      out = out.concat(now);
    });
    return out;
  }
  // Near and far limits: MapLibre works them out from the zoom, for a camera high in the air.
  function limits(yes) {
    var tr = map.transform;
    if (!yes) { delete tr.nearZ; delete tr.farZ; delete tr.centerPoint; delete tr.coveringTiles; return; }
    // MapLibre picks its pieces by testing flat sheets, the first one at sea level: a narrow view that looks up at the hills
    // meets none of them, and nothing would be drawn. Zoomed in, or looking up so far that level is below the picture, it picks with a view that reaches 30 degrees down.
    tr.coveringTiles = function (options) {
      var own = Object.getPrototypeOf(tr).coveringTiles, was = tr.invModelViewProjectionMatrix, k, wide;
      if (!was || (mag === 1 && cam.shift <= cam.h / 2)) return own.call(tr, options);
      k = Math.max(1, (cam.shift + cam.f * Math.tan((30 + cam.axis) * RAD)) / (cam.h / 2));
      wide = was.slice();
      for (var i = 0; i < 4; i++) { wide[4 + i] = was[4 + i] * (1 + k) / 2; wide[12 + i] = was[12 + i] + was[4 + i] * (1 - k) / 2; }
      tr.invModelViewProjectionMatrix = wide;
      try { return finer(own.call(tr, options), options.maxzoom === undefined ? 16 : Math.min(16, options.maxzoom)); } finally { tr.invModelViewProjectionMatrix = was; }
    };
    // Zoomed in, the picture slides by more than MapLibre's padding allows.
    Object.defineProperty(tr, 'centerPoint', { configurable: true, get: function () { return new maplibregl.Point(tr.width / 2, tr.height / 2 + cam.shift); } });
    Object.defineProperty(tr, 'nearZ', { configurable: true, get: function () { return NEAR / cam.scale; }, set: function () {} });
    Object.defineProperty(tr, 'farZ', { configurable: true, get: function () { return FAR / cam.scale; }, set: function () {} });
  }
  function sky() {
    var y = cam.h / 2 + cam.f * Math.tan(look * RAD);              // where level is on the screen, near enough for a color
    map.getContainer().style.background = 'linear-gradient(#7fb2dc ' + Math.round(y - cam.h * 0.7) + 'px,#e6eff3 ' + Math.round(y) + 'px)';
  }
  // The three directions of the camera: ahead, right, up (east, north, up).
  function basis() {
    var b = head * RAD, e = cam.axis * RAD, s = Math.sin(b), c = Math.cos(b);
    return { a: [s * Math.cos(e), c * Math.cos(e), Math.sin(e)], r: [c, -s, 0], u: [-s * Math.sin(e), -c * Math.sin(e), Math.cos(e)] };
  }
  function toScreen(east, north, up) {
    var q = basis(), v = [east, north, up], dot = function (p) { return p[0] * v[0] + p[1] * v[1] + p[2] * v[2]; };
    var d = dot(q.a);
    return d <= 0 ? null : { x: cam.w / 2 + cam.f * dot(q.r) / d, y: cam.h / 2 + cam.shift - cam.f * dot(q.u) / d };
  }

  // Walk over the ground from the eye toward sin/cos of a heading. each(distance, height above the eye) returns true to stop.
  function walk(se, cn, limit, each) {
    for (var d = 10; d < limit; d += Math.max(12, d * 0.012)) {
      var g = ground(eye.x + se * d / eye.m, eye.y - cn * d / eye.m);
      if (g !== null && each(d, g - eye.alt)) return d;
    }
    return null;
  }
  // The ground under a point of the screen. MapLibre's own answer comes from a 16 bit picture, far too coarse from here.
  function pick(p) {
    var q = basis(), X = p.x - cam.w / 2, Y = cam.h / 2 + cam.shift - p.y, v = [0, 1, 2].map(function (i) { return cam.f * q.a[i] + X * q.r[i] + Y * q.u[i]; });
    var flat = Math.hypot(v[0], v[1]) || 1e-6, slope = v[2] / flat, se = v[0] / flat, cn = v[1] / flat, best = -9, edge = 10, last = 0;
    var d = walk(se, cn, FAR, function (at, up) {
      if (up / at > best) { best = up / at; edge = at; }
      if (up >= slope * at) return true;
      last = at;
      return false;
    });
    var hit = d !== null;
    if (hit) for (var i = 0; i < 12; i++) {
      var mid = (last + d) / 2, g = ground(eye.x + se * mid / eye.m, eye.y - cn * mid / eye.m);
      if (g !== null && g - eye.alt >= slope * mid) d = mid; else last = mid;
    } else d = edge;                       // sky: the skyline under it
    return { hit: hit, at: new MC(eye.x + se * d / eye.m, eye.y - cn * d / eye.m, 0) };
  }

  // ---- Names of the summits in view. The names are the ones search uses (layers/<area>/places.json, USGS place names).
  var lists = {}, summits = [], shown = [], stale = true, lookedAt = null, thinking = 0;
  function getJson(url) {
    return (url.indexOf(STORAGE) === 0 ? fetch(url) : fetch(url, { cache: 'no-cache' }).catch(function () { return fetch(url, { cache: 'force-cache' }); }))
      .then(function (r) { if (!r.ok) throw new Error(url); return r.json(); });
  }
  function nearSummits() {
    var here = eye, padLat = PEAKS_KM / 111, padLng = padLat / Math.cos(eye.lat * RAD);
    summits = [];
    return (B.summits ? B.summits().then(function (own) { return [own]; }) : getJson('layers/areas.json').then(function (areas) {
      return Promise.all(areas.filter(function (a) {
        return a.box[0] < here.lng + padLng && a.box[2] > here.lng - padLng && a.box[1] < here.lat + padLat && a.box[3] > here.lat - padLat;
      }).map(function (a) {
        if (!lists[a.id]) {
          lists[a.id] = getJson(layerFile(a, 'places')).then(function (all) {
            return all.filter(function (p) { return p[1] === 'Summit' && p.length === 4; });
          });
          lists[a.id].catch(function () { delete lists[a.id]; });
        }
        return lists[a.id].catch(function () { return []; });        // the names are an extra: the view works without them
      }));
    })).then(function (found) {
      if (eye !== here) return;
      var seen = {};
      [].concat.apply([], found).forEach(function (p) {
        var key = p[0] + p[2] + p[3], c = MC.fromLngLat([p[2], p[3]]), e = (c.x - eye.x) * eye.m, n = (eye.y - c.y) * eye.m, d = Math.hypot(e, n);
        if (seen[key] || d > Math.min(PEAKS_KM * 1000, FAR) || d < 150) return;
        seen[key] = true;
        summits.push({ name: p[0], c: c, d: d, e: e, n: n, az: norm(Math.atan2(e, n) / RAD) });
      });
      stale = true;
      soon();
    }).catch(function () { /* no names */ });
  }
  // The buildings that are drawn (none when their switch is off), as the map stands them. Rings in metres east and north of the eye;
  // foot and top over the eye are worked out each time, because the ground under them gets finer as its tiles arrive.
  var blocks = [], blocksFrom = null, blocksEye = null;
  function build() {
    var drawn = map.getLayer('buildings-3d') && map.getLayoutProperty('buildings-3d', 'visibility') !== 'none', from = drawn && B.held('buildings') || null;
    if (from !== blocksFrom || blocksEye !== eye) {
      blocks = []; blocksFrom = from; blocksEye = eye;
      (from || []).forEach(function (f) {
        var g = f.geometry;
        (!g ? [] : g.type === 'Polygon' ? [g.coordinates] : g.coordinates).forEach(function (rings) {
          if (!rings[0] || rings[0].length < 4) return;
          var x = 0, y = 0, n = rings[0].length - 1;
          rings = rings.map(function (ring) { return ring.map(function (c) { return MC.fromLngLat(c); }); });
          for (var i = 0; i < n; i++) { x += rings[0][i].x / n; y += rings[0][i].y / n; }       // MapLibre seats a block on the ground under its middle
          var e = (x - eye.x) * eye.m, north = (eye.y - y) * eye.m;
          rings = rings.map(function (ring) { return ring.map(function (c) { return [(c.x - eye.x) * eye.m, (eye.y - c.y) * eye.m]; }); });
          blocks.push({ x: x, y: y, e: e, n: north, b: f.properties.b || 0, h: f.properties.h, rings: rings,
            wide: Math.max.apply(null, rings[0].map(function (c) { return Math.hypot(c[0] - e, c[1] - north); })) });
        });
      });
    }
    blocks.forEach(function (b) {
      var g = ground(b.x, b.y);
      b.top = g === null ? null : g + b.h - eye.alt;
      b.foot = b.b ? g + b.b - eye.alt : -1e9;                 // the lowest block goes down into the ground
    });
  }
  // Whether a building stands in the line from the eye to a summit: se, cn the way there, slope its height over the distance, as it is drawn.
  function behindBuilding(se, cn, far, slope) {
    return blocks.some(function (b) {
      if (b.top === null || Math.abs(b.e * cn - b.n * se) > b.wide || b.e * se + b.n * cn < -b.wide) return false;       // off to the side or at the back, as nearly all are
      var at = [];                         // where the line goes in and out of the walls
      b.rings.forEach(function (ring) {
        for (var i = 1; i < ring.length; i++) {
          var p = ring[i - 1], q = ring[i], u = p[0] * cn - p[1] * se, v = q[0] * cn - q[1] * se;       // how far to the side of the line
          if (u > 0 === v > 0) continue;
          var t = u / (u - v), d = (p[0] + t * (q[0] - p[0])) * se + (p[1] + t * (q[1] - p[1])) * cn;
          if (d > 0) at.push(d);
        }
      });
      at.sort(function (m, n) { return m - n; });
      for (var i = at.length % 2; i + 1 < at.length; i += 2) {        // an odd number: the eye is inside this one, and sees out
        var a = at[i] * slope, c = Math.min(at[i + 1], far) * slope;
        if (at[i] < far && Math.min(a, c) < b.top && Math.max(a, c) > b.foot) return true;
      }
      return false;
    });
  }
  // A summit is named only when no ground and no drawn building stands in the way, counting the curve of the earth.
  function drop(d) { return d * d * 0.87 / (2 * 6371000); }
  // The top itself: the name's point can miss it by a little, so go up the slope from there. Never the highest ground around: a knob beside a ridge would get the ridge's height.
  function crest(s) {
    var most = Math.min(200, s.d * 0.05) / eye.m, step = Math.max(15, Math.min(60, s.d * 0.002)) / eye.m, x = s.c.x, y = s.c.y, top = ground(x, y);
    for (var n = 0; n < 40 && top !== null; n++) {
      var bx = x, by = y;
      for (var i = -2; i <= 2; i++) for (var j = -2; j <= 2; j++) {
        var u = x + i * step / 2, v = y + j * step / 2, g = Math.abs(u - s.c.x) > most || Math.abs(v - s.c.y) > most ? null : ground(u, v);
        if (g !== null && g > top) { top = g; bx = u; by = v; }
      }
      if (bx === x && by === y) break;
      x = bx; y = by;
    }
    return top === null ? null : { e: (x - eye.x) * eye.m, n: (eye.y - y) * eye.m, up: top - eye.alt };
  }
  function visible(s) {
    var t = crest(s), d, se, cn, angle;
    if (!t) return false;
    d = Math.hypot(t.e, t.n); se = t.e / d; cn = t.n / d;
    s.at = t;
    s.angle = angle = (t.up - drop(d)) / d;
    // Ground whose height is not here may hide it: then it is not named either. First in the big steps of walk(), then what passes in small ones: no narrow crest is stepped over.
    function clear(at, least, part) {
      for (var g, over, low = -Infinity; at < d - Math.max(10, d * 0.002); at += Math.max(least, at * part)) {
        g = ground(eye.x + se * at / eye.m, eye.y - cn * at / eye.m);
        if (g === null) return false;
        g -= eye.alt;
        if (g < low) return false;                  // a dip behind that edge: another hill
        over = (g - drop(at)) / at - angle;
        if (over <= 0.001) continue;
        // The summit's own flat top hides nothing, nor does its own round shoulder: the ground goes on up from there to the top, which is out of sight by a few points of the screen at most.
        if (!(d - at <= Math.min(500, d * 0.1) && Math.abs(g - t.up) <= 10) && !(d - at <= Math.min(500, d * 0.2) && g <= t.up && over <= 0.005)) return false;
        low = Math.max(low, Math.min(t.up - 20, g - 5));
      }
      return true;
    }
    return clear(10, 12, 0.012) && clear(1000, 20, 0.005) && !behindBuilding(se, cn, d, t.up / d);
  }
  function think() {
    thinking = 0;
    if (!on || arriving) return;
    readTiles();
    hill.key = line.key = '';              // finer or farther ground may have come: look at it anew
    settleEye();
    build();
    if (following) atRest(); else tiltUp();
    var half = Math.atan(cam.w / 2 / cam.f) / RAD + 12;
    lookedAt = head;
    stale = false;
    shown = summits.filter(function (s) { return Math.abs(turnBetween(head, s.az)) < half && visible(s); })
      .sort(function (a, b) { return b.angle - a.angle; }).slice(0, 40);
    shown.forEach(function (s) {
      if (s.el) return;
      s.el = document.createElement('div');
      s.el.className = 'stand-peak';

      s.el.innerHTML = '<b></b><span></span><i></i>';
      s.el.firstChild.textContent = s.name;

    });
    peaksBox.textContent = '';
    shown.forEach(function (s) {
      s.el.childNodes[1].textContent = B.units.distance(s.d, s.d < 16093 ? 1 : 0);
      s.el.style.display = '';
      peaksBox.appendChild(s.el);
    });
    shown.forEach(function (s) { s.w = s.el.offsetWidth; });
    measure();
    names();
    tell();
  }
  function soon() { if (!thinking) thinking = setTimeout(think, 250); }
  // What lies over the hills: no name goes under it. [left, top, right, bottom] in the picture.
  var over = [];
  function measure() {
    var m = map.getContainer().getBoundingClientRect();
    var controls = document.querySelectorAll('#back-map, #look-back, #base, #dial, #dial p, #stand-bar, #around-size, #top-bars, #toast, .maplibregl-ctrl-top-right, .maplibregl-ctrl-attrib');
    over = Array.from(controls).filter(function (el) { return getComputedStyle(el).visibility !== 'hidden'; })
      .map(function (el) { return el.getBoundingClientRect(); })
      .filter(function (r) { return r.width && r.height && r.right > m.left && r.left < m.right && r.bottom > m.top && r.top < m.bottom; })
      .map(function (r) { return [r.left - m.left, r.top - m.top, r.right - m.left, r.bottom - m.top]; });
  }
  function names() {                       // put each name over its summit, the most prominent first, none on top of another
    var taken = [], most = cam.w < 600 || cam.h < 500 ? 8 : 16, n = 0;
    shown.forEach(function (s) {
      var p = toScreen(s.at.e, s.at.n, s.at.up), ok = false, y = 0, x = 0, from, to;
      if (p && p.x > 4 && p.x < cam.w - 4 && p.y > 40 && p.y < cam.h - 24 && n < most) {
        for (var i = 0; i < 15 && !ok; i++) {                         // five rows; over the summit, then to its right, then to its left
          y = p.y - 52 - Math.floor(i / 3) * 36;
          from = 4; to = cam.w - 4;
          over.forEach(function (o) { if (y > o[3] + 4 || y + 38 < o[1]) return; if (o[0] + o[2] < cam.w) from = Math.max(from, o[2] + 6); else to = Math.min(to, o[0] - 6); });
          x = Math.max(from, Math.min(to - s.w, p.x - [s.w / 2, 8, s.w - 8][i % 3]));
          ok = y > 4 && x + s.w <= to && p.x > x && p.x < x + s.w && !taken.some(function (t) {
            return (x < t.r + 4 && x + s.w > t.l - 4 && y < t.b + 2 && y + 34 > t.t - 2) ||      // on another name
              (p.x > t.l - 3 && p.x < t.r + 3 && t.t > y && t.t < p.y) ||                       // its line would cross a name
              (t.x > x - 3 && t.x < x + s.w + 3 && y > t.t && y < t.y);                         // it would cover a line
          });
        }
      }
      s.el.style.display = ok ? '' : 'none';
      if (!ok) return;
      n++;
      taken.push({ l: x, r: x + s.w, t: y, b: y + 34, x: p.x, y: p.y });
      s.el.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
      s.el.lastChild.style.cssText = 'left:' + (p.x - x).toFixed(1) + 'px;height:' + Math.max(0, p.y - y - 34).toFixed(1) + 'px';
    });
  }

  // ---- Turning: by hand, by the arrow keys, by the phone's compass
  function turned() {
    if (Math.abs(turnBetween(openedAt, head)) > 3) B.closeSpot();     // its spot would leave the screen
    place();
    if (lookedAt === null || Math.abs(turnBetween(lookedAt, head)) > 6) soon();
  }
  // With the compass on, a drag to the side does not fight it: it is kept as a correction, so the view can be lined up
  // with a real hill and stays lined up as the phone turns.
  function turnBy(right, up) {
    if (following) fix += right;
    head = norm(head + right);
    look += up;
    if (drag) { drag.up = (drag.up || 0) + up; drag.aside = (drag.aside || 0) + right; } else if (up) byHand = true;
    if (drag && Math.abs(drag.up) > 3) byHand = true;          // a drag to the side is never quite level
    turned();
  }
  // Zoom: what is under the pointer stays under it. Without a pointer, the skyline in the middle does.
  var settling = null;
  function zoomBy(times, x, y) {
    if (!on || arriving) return;
    var to = Math.max(1, Math.min(NEARER, mag * times)), was = cam.f, now = was * to / mag;
    if (Math.abs(to - mag) < 1e-4) return;
    var r = map.getCanvas().getBoundingClientRect(), X = x === undefined ? 0 : x - r.left - cam.w / 2, Y = y === undefined ? Math.max(-cam.h / 2, Math.min(cam.h / 2, was * Math.tan((skyline().top - look) * RAD))) : cam.h / 2 - (y - r.top);
    B.closeSpot();
    mag = to;
    if (!following) head = norm(head + (Math.atan(X / was) - Math.atan(X / now)) / RAD);
    look += (Math.atan(Y / was) - Math.atan(Y / now)) / RAD;
    turned();
    clearTimeout(settling);
    settling = setTimeout(function () { if (on && !arriving) { stale = true; place(true); soon(); } }, 200);
  }
  map.getContainer().addEventListener('wheel', function (e) {
    if (!on || !map.getCanvasContainer().contains(e.target)) return;
    e.preventDefault();
    zoomBy(Math.pow(2, -Math.max(-1, Math.min(1, e.deltaY * (e.deltaMode ? 20 : 1) / 240))), e.clientX, e.clientY);
  }, { passive: false });
  // The map's own + and - buttons work here too.
  ['in', 'out'].forEach(function (n) {
    var b = map.getContainer().querySelector('.maplibregl-ctrl-zoom-' + n);
    if (b) b.parentNode.addEventListener('click', function (e) {
      if (!on || !b.contains(e.target)) return;
      e.stopPropagation(); e.preventDefault();
      zoomBy(n === 'in' ? 1.6 : 1 / 1.6);
    }, true);
  });

  var first = false;                       // the first reading of the compass is still to be followed
  function follow() {
    if (!on || arriving || !B.compass) return;
    var h = B.compass.heading(), was = following;
    following = B.compass.on() && h !== null;
    if (was !== following) { fix = 0; say(); tell(); first = following; if (following) { phoneButton(); return; } }      // phoneButton() comes back here
    if (!following || drag) return;
    var to = norm(h + fix);
    if (Math.abs(turnBetween(head, to)) < 0.05) return;
    head = to;
    cancelAnimationFrame(tilting);         // one hand on the tilt at a time
    atRest();
    if (!byHand && mag === 1) look += (level() - look) * (first ? 1 : 0.12);      // as the phone turns, the tilt follows softly. The first reading turns at once, so the tilt does too
    first = false;
    turned();
  }
  function phoneButton() {
    phone.hidden = !B.compass || !B.compass.sensor;
    var yes = !!(B.compass && B.compass.on());
    phone.setAttribute('aria-pressed', String(yes));
    phone.textContent = !yes ? 'Turn with my phone' : B.compass.heading() === null ? 'Waiting for the compass…' : 'Stop turning';
    follow();
  }
  phone.addEventListener('click', function () { B.compass.toggle(); });      // straight from the tap: iPhones insist

  var drag = null, hands = {}, apart = 0, downAt = 0, area = map.getCanvasContainer();
  // Letting go after a press and hold sends a click too, which would close the popup the hold just opened.
  area.addEventListener('click', function (e) { if (on && Date.now() - downAt > 550) e.stopPropagation(); }, true);
  area.addEventListener('pointerdown', function (e) {
    if (on && e.pointerType === 'touch' && Object.keys(hands).length === 2) return;                     // a third one, or the side of the hand: the two go on, and letting go stays no tap
    downAt = Date.now();
    if (on && e.pointerType === 'touch') {
      hands[e.pointerId] = { x: e.clientX, y: e.clientY };
      if (Object.keys(hands).length === 2) { drag = null; apart = gap(); downAt = 0; return; }      // a pinch: no longer a drag or a tap
    }
    if (Object.keys(hands).length > 1) return;
    if (!on || arriving || drag || (e.pointerType === 'mouse' && e.button !== 0)) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
  });
  function gap() {
    var k = Object.keys(hands), a = hands[k[0]], b = hands[k[1]];
    return k.length === 2 ? Math.max(20, Math.hypot(a.x - b.x, a.y - b.y)) : 0;
  }
  window.addEventListener('pointermove', function (e) {
    if (hands[e.pointerId]) {
      hands[e.pointerId] = { x: e.clientX, y: e.clientY };
      var k = Object.keys(hands), g = gap();
      if (g) {
        if (apart) zoomBy(g / apart, (hands[k[0]].x + hands[k[1]].x) / 2, (hands[k[0]].y + hands[k[1]].y) / 2);
        apart = g;
        return;
      }
    }
    if (!drag || e.pointerId !== drag.id) return;
    var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
    if (!drag.moved && Math.hypot(dx, dy) < 5) return;               // still a tap
    if (!drag.moved) { drag.moved = true; B.closeSpot(); }
    drag.x = e.clientX; drag.y = e.clientY;
    if (on && !arriving) turnBy(-dx / cam.f / RAD, dy / cam.f / RAD);          // the hill stays under the finger
  });
  ['pointerup', 'pointercancel'].forEach(function (n) {
    window.addEventListener(n, function (e) {
      var pinch = hands[e.pointerId] && Object.keys(hands).length === 2, stays;
      if (hands[e.pointerId]) apart = 0;
      delete hands[e.pointerId];
      if (pinch && on && !arriving) {      // the finger that stays goes on turning the view
        stays = Object.keys(hands)[0];
        drag = { id: +stays, x: hands[stays].x, y: hands[stays].y, moved: true };
        return;
      }
      if (!drag || e.pointerId !== drag.id) return;
      var moved = drag.moved;
      if (moved && Math.abs(drag.up || 0) > Math.abs(drag.aside || 0)) byHand = true;          // a short drag up or down counts too
      drag = null;
      if (moved && on && !arriving) { stale = true; place(true); soon(); }
      tiltUp();                            // also after a tap: it may have stopped the tilt halfway
    });
  });
  window.addEventListener('blur', function () { drag = null; hands = {}; apart = 0; });      // the finger was lifted somewhere we cannot see
  map.getCanvas().addEventListener('keydown', function (e) {
    var k = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 3], ArrowDown: [0, -3] }[e.key];
    if (on && /^[-+=_]$/.test(e.key) && !e.metaKey && !e.ctrlKey) { e.preventDefault(); zoomBy(/[+=]/.test(e.key) ? 1.25 : 0.8); return; }
    if (!on || arriving || !k) return;
    e.preventDefault();
    turnBy(k[0] / mag, k[1] / mag);
    tiltUp();
  });
  document.addEventListener('keydown', function (e) { if (on && e.key === 'Escape') leave(); });

  // ---- What the map must stop doing meanwhile, and get back afterwards
  var HANDLERS = ['dragPan', 'dragRotate', 'scrollZoom', 'boxZoom', 'doubleClickZoom', 'touchZoomRotate', 'touchPitch', 'keyboard'];
  var hidden = [], own = maplibregl.Map.prototype;
  function loud(id) {
    var l = map.getLayer(id), s = l && String(l.source);
    return !!l && (l.type === 'symbol' || l.type === 'hillshade' || s.indexOf('radar-') === 0 || (B.quiet || ['steep', 'snowdepth', 'cell', 'tax_lots', 'plss', 'plss_towns', 'fires']).indexOf(s) >= 0);
  }
  function hush(id) { own.setLayoutProperty.call(map, id, 'visibility', 'none'); if (hidden.indexOf(id) < 0) hidden.push(id); }
  // Road names lie flat on the ground and cannot be read from here, and property and section lines would cover the hills.
  // The aerial photo servers and the steepness server draw each piece on request: the far view would ask them for
  // too much, so the quick USGS photo stands in (drawBase() in js/map.js keeps the others off while B.stand.on() is true).
  // Hill shading would fetch the heights a second time.
  function calm() {
    B.applyBase();
    map.getLayersOrder().forEach(function (id) {
      if (map.getLayoutProperty(id, 'visibility') !== 'none' && loud(id)) hush(id);
    });
    // What other files switch on or off meanwhile (the next radar picture, the ride's names, the radar's wider limits) is only noted, and counts when standing ends.
    map.setLayoutProperty = function (id, name, value) {
      if (name !== 'visibility' || !loud(id)) return own.setLayoutProperty.apply(map, arguments);
      if (value !== 'none') hush(id);
      else { own.setLayoutProperty.call(map, id, name, value); hidden = hidden.filter(function (h) { return h !== id; }); }
      return map;
    };
    map.addLayer = function (layer) {
      own.addLayer.apply(map, arguments);
      if (layer.id !== 'ski3d-credit' && loud(layer.id) && map.getLayoutProperty(layer.id, 'visibility') !== 'none') hush(layer.id);       // js/ski3d.js: that one only carries a credit
      return map;
    };
    map.setMaxBounds = function (box) { back.bounds = box; return map; };
  }
  function calmOff() {
    delete map.setLayoutProperty; delete map.addLayer; delete map.setMaxBounds;
    hidden.forEach(function (id) { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', 'visible'); });
    hidden = [];
  }
  ['base-topo', 'base-sat'].forEach(function (id) { if ($(id)) $(id).addEventListener('click', function () { if (on) calm(); }); });

  function settleEye() {                   // the ground gets finer as tiles arrive: keep the eye the same height above it
    var g = ground(eye.x, eye.y);
    if (g !== null && Math.abs(g + EYE - eye.alt) > 0.2) { eye.alt = g + EYE; place(); }
  }
  function arrive() {
    if (!on || !arriving) return;
    readTiles();
    var g = ground(eye.x, eye.y, 12);
    if (g === null || eye.asking) return;
    eye.alt = g + EYE;
    if (walled()) { eye.asking = true; findView(); return; }
    open(null);
  }
  function open(view) {                    // view: { head, up } from findView(), or null for the way the map was turned
    clearTimeout(timer);
    arriving = false;
    if (view) head = view.head;
    place();
    if (view) {                            // the skyline a little above the middle
      look = view.up - Math.atan(0.14 * cam.h / 2 / cam.f) / RAD;
    } else if (document.documentElement.classList.contains('stand-big')) {      // over the big round map: level ground two thirds of the way down (the owner, 27 Dec 2026), so the hills and their names have the room under the buttons
      look = Math.atan(0.18 * cam.h / cam.f) / RAD;
    }
    place();
    usual = share();                        // after place(): never more than it allows, or the tilt would start again and again
    look = level();
    limits(true);
    map.terrain.pointCoordinate = function (p) { return pick(p).at; };
    place(true);
    phoneButton();
    if (!view) nearSummits();
    soon();
    if (!bar.contains(document.activeElement)) map.getCanvas().focus({ preventScroll: true });      // the arrow keys, + and - work at once
  }

  // ---- A hillside right in front of the visitor would be all there is to see. Then the view opens the most open way with
  // summits in it. Not when the visitor had turned the map, moved the spot while standing or has the compass on: that way was chosen.
  var WALL = 2000;                         // metres: ground nearer than this can wall the view off
  function degrees(d, up) { return Math.atan((up - drop(d)) / d) / RAD; }
  function wall(az) {                      // how high the near ground stands that way, in degrees
    var best = -5;
    walk(Math.sin(az * RAD), Math.cos(az * RAD), WALL, function (d, up) { best = Math.max(best, degrees(d, up)); });
    return best;
  }
  function chosen() { return !eye.fresh || !!(B.compass && B.compass.on() && B.compass.heading() !== null); }
  function walled() {
    var v = lens();
    return !!B.heights && !chosen() && wall(head) > Math.min(20, v * 0.65 - 2);       // 0.65: where the top edge of the first view is
  }
  var search = null;
  function findView() {
    var here = eye, H = B.heights, stop = search = new AbortController(), z = 9, reach = 45000, c = H.px(z, eye.lng, eye.lat), px = H.metresPerPx(z, eye.lat), r = reach / px + 2, far = null;
    var late = new Promise(function (ok) { setTimeout(ok, 3500); });    // slow signal: go by what is here by then
    Promise.race([Promise.all([H.block(z, c[0] - r, c[1] - r, c[0] + r, c[1] + r, stop.signal).then(function (m) { far = m; if (H.forget) H.forget(m); }, function () {}), nearSummits()]), late]).then(function () {
      var from = [Math.floor((c[0] - r) / 256), Math.floor((c[1] - r) / 256)], to = [Math.floor((c[0] + r) / 256), Math.floor((c[1] + r) / 256)];
      stop.abort();                        // what is not here by now is not waited for, and what came of it is not kept
      if (!far && H.forget && (!search || search === stop)) H.forget({ z: z, x: from[0] * 256, y: from[1] * 256, w: (to[0] - from[0] + 1) * 256, h: (to[1] - from[1] + 1) * 256 });
      if (!on || !arriving || eye !== here) return;
      open(chosen() ? null : bestView(far, c, px, reach));
    });
  }
  function bestView(far, c, px, reach) {
    var H = B.heights, v = lens(), box = map.getContainer(), STEP = 5, near = [], sky = [], i, best = null, least = 90;
    var half = Math.min(30, Math.atan(Math.tan(v / 2 * RAD) * box.clientWidth / Math.max(1, box.clientHeight)) / RAD);
    function up(az, d) {                   // degrees, from the coarse heights
      var h = far ? H.smooth(far, c[0] + Math.sin(az * RAD) * d / px, c[1] - Math.cos(az * RAD) * d / px) : -9999;
      return h < -9000 ? -90 : degrees(d, h - eye.alt);
    }
    function highest(az, to) { var most = -5; for (var d = WALL; d < to; d *= 1.02) most = Math.max(most, up(az, d)); return most; }
    for (i = 0; i < 360; i += STEP) { near.push(wall(i)); sky.push(Math.max(near[near.length - 1], highest(i, reach))); }
    var tops = !far ? [] : summits.filter(function (s) { return s.d > WALL * 1.25 && s.d < reach; }).map(function (s) {
      var top = -90;                       // a summit's point can miss the top by a little
      for (var a = -1; a <= 1; a++) for (var b = -1; b <= 1; b++) top = Math.max(top, H.near(far, c[0] + s.e / px + a, c[1] - s.n / px + b));
      return { az: s.az, up: degrees(s.d, top - eye.alt), d: s.d };
    }).filter(function (s) { return s.up > Math.max(near[Math.round(s.az / STEP) % near.length], highest(s.az, s.d * 0.93)) - 0.2; });
    function mean(az) {                    // the near ground over the width of the view
      var sum = 0, n = 0;
      near.forEach(function (w, k) { if (Math.abs(turnBetween(az, k * STEP)) <= half) { sum += w; n++; } });
      return sum / n;
    }
    var views = near.map(function (w, k) {
      var az = k * STEP, m = mean(az), peaks = 0;
      tops.forEach(function (s) { var off = Math.abs(turnBetween(az, s.az)); if (off < half) peaks += Math.max(0.5, s.up) * Math.cos(off / half * 90 * RAD); });
      least = Math.min(least, m);
      return { head: az, near: m, peaks: peaks };
    });
    if (mean(head) - least < 3) best = { head: head };                 // walled in all around: no way is better
    else views.filter(function (w) { return w.near < least + 5; }).forEach(function (w) {
      if (!best || w.peaks > best.peaks || (w.peaks === best.peaks && w.near < best.near)) best = w;
    });
    best.up = -5;
    sky.forEach(function (a, k) { if (Math.abs(turnBetween(best.head, k * STEP)) <= Math.max(half / 2, STEP)) best.up = Math.max(best.up, a); });
    return best;
  }

  function stand(lngLat) {
    B.only('stand');                       // the bars at the bottom would be in the way
    ['find', 'panel', 'tools'].forEach(function (id) { var shut = $(id + '-close'); if (shut && !$(id).hidden) shut.click(); });       // on a wide screen one can be open: its results would fly the camera off
    if (!B.inArea(lngLat)) { B.toast('That spot is outside the area this map covers.', true); return; }
    var c = MC.fromLngLat(lngLat), first = !on;
    if (B.standFar) FAR = B.standFar(c);
    if (search) search.abort();
    cancelAnimationFrame(tilting);
    if (first) {
      var m = map.getCenter();
      back = { center: [m.lng, m.lat], zoom: map.getZoom(), bearing: map.getBearing(), pitch: map.getPitch(), in3d: B.view3d.on(),
        turned: !!(B.compass && B.compass.on()), carry: B.geo._updateCamera, fov: map.transform.fov, bounds: map.getMaxBounds(), hands: HANDLERS.filter(function (n) { return map[n].isEnabled(); }) };
      map.stop();
      if (!terrain(true)) return;                                   // it has said why
      map.terrain.meshSize = window.innerWidth < 700 || window.innerHeight < 500 ? GRID[0] : GRID[1];
      head = norm(B.faces ? B.faces(lngLat, back.bearing) : back.bearing);
      on = arriving = true;                                         // arriving: a compass that is on already must not turn a view that has no spot yet
      if (B.view3d.changed) B.view3d.changed();                     // the compass button now turns the view
      HANDLERS.forEach(function (n) { map[n].disable(); });
      map.setMaxBounds(null);
      B.geo._updateCamera = function () {};                         // a new position must not carry the camera off
      document.documentElement.classList.add('standing');
      calm();
      bar.hidden = false;
      lit();
      B.toast(window.matchMedia('(pointer: coarse)').matches ? 'Drag to look around. Pinch to zoom.' : 'Drag to look around. Scroll to zoom.');
    } else { limits(false); normalCamera(); }
    eye = { lng: lngLat.lng, lat: lngLat.lat, x: c.x, y: c.y, alt: 0, m: ROUND * Math.cos(lngLat.lat * RAD),
      fresh: first && !B.faces && Math.abs(turnBetween(0, head)) < 0.5, asking: false };       // fresh: nobody chose a direction yet
    look = lens() * 0.15; fix = 0; mag = 1; byHand = false; hands = {}; kept = {}; demTiles = null; shown = []; summits = []; lookedAt = null;
    peaksBox.textContent = '';
    arriving = true;
    phoneButton();
    say();
    // Straight down on the spot until its height is in.
    // The ground's height first, where it is known already: over a camera that counts from the sea MapLibre finds a mountain, and backs off until the heights are too coarse to stand on.
    delete map._requestedCameraState;
    map.transform.elevation = map.terrain.getElevationForLngLatZoom(maplibregl.LngLat.convert(lngLat), ZOOM) || 0;
    map.jumpTo({ center: lngLat, zoom: ZOOM, pitch: 0, bearing: head }, QUIET);
    clearTimeout(timer);
    timer = setTimeout(function () {
      if (!on || !arriving) return;
      leave();
      B.toast('The heights for this spot did not load, so the map is back where it was. Check your signal and try again.', true);
    }, 20000);
    arrive();
  }
  // MapLibre 4.7.1 makes a whole new set of ground pictures at every change of the heights and leaves the old set to the browser, which can take its time: 100 MB and more on a phone.
  function terrain(yes, keep) {
    var t = map.terrain, r = map.painter.renderToTexture, ok = B.view3d.stand(yes, keep);
    if (t && map.terrain !== t) {
      if (map.terrain && r) r.destruct();                           // no terrain any more: MapLibre has done that itself
      scrap(t);
    }
    if (map.terrain && map.terrain !== t) releaseReplacedHeights(map.terrain);
    return ok;
  }
  // MapLibre 4.7.1 replaces a tile's DEM texture during terrain preparation without
  // returning the old one to its pool. Release only the displaced texture, after
  // the renderer has selected its replacement. Keep this local to the terrain.
  function releaseReplacedHeights(t) {
    var get = t.getTerrainData;
    if (!get || !t.sourceCache || !t.sourceCache.getSourceTile) return;
    t.getTerrainData = function (id) {
      var tile = this.sourceCache.getSourceTile(id, true), old = tile && tile.demTexture;
      var data = get.call(this, id);
      if (old && old !== tile.demTexture && old.texture && old.destroy) old.destroy();
      return data;
    };
  }
  function scrap(t) {
    if (t._mesh) t._mesh.destroy();
    if (t._fbo) { t._fbo.destroy(); t._fboCoordsTexture.destroy(); t._fboDepthTexture.destroy(); }
    if (t._coordsTexture) t._coordsTexture.destroy();
    ['_emptyDepthTexture', '_emptyDemTexture'].forEach(function (k) {
      if (t[k]) t[k].destroy();
      delete t[k];
    });
    ['_mesh', '_fbo', '_fboCoordsTexture', '_fboDepthTexture', '_coordsTexture'].forEach(function (k) { delete t[k]; });
  }
  // The pictures of pieces that are gone are kept for new ones, and a turn around takes hundreds: back they go once the map is at rest.
  function spare() {
    var pool = map.painter._tileTextures;
    if (on) return;
    Object.keys(pool).forEach(function (k) { pool[k].forEach(function (x) { x.destroy(); }); delete pool[k]; });
  }
  function normalCamera() {
    map._elevationFreeze = false;
    delete map._requestedCameraState;
    map.transform.padding = { top: 0, bottom: 0, left: 0, right: 0 };
    map.transform.fov = back.fov;
  }
  // Put everything back. 3D itself is the caller's: leave() ends or restores it, and js/map3d.js calls this when 3D goes off.
  function undo() {
    setTimeout(function () { B.only(); }, 0);
    on = arriving = following = false;
    drag = null; hands = {};
    if (B.compass && B.compass.on() && !back.turned) B.compass.toggle();      // switched on for this view only. In 3D the compass button has another job: nobody could switch it off there
    tell();
    clearTimeout(timer); clearTimeout(resting); clearTimeout(thinking); thinking = 0; cancelAnimationFrame(tilting);
    if (search) search.abort();
    search = null;
    B.closeSpot();
    limits(false);
    normalCamera();
    if (map.terrain) delete map.terrain.pointCoordinate;
    B.geo._updateCamera = back.carry;
    calmOff();
    map.setMaxBounds(back.bounds);
    back.hands.forEach(function (n) { map[n].enable(); });
    map.getContainer().style.background = '';
    peaksBox.textContent = '';
    clearTimeout(settling);
    shown = []; summits = []; demTiles = null; kept = {}; blocks = []; blocksFrom = blocksEye = eye = null;
    bar.hidden = true;
    lit();
    document.documentElement.classList.remove('standing');
  }
  function leave() {
    if (!on) return;
    readTiles();
    var b = back, c = MC.fromLngLat(b.center), g = ground(c.x, c.y);
    undo();
    terrain(false, b.in3d);
    map.once('idle', spare);
    if (b.in3d && g !== null) map.transform.elevation = g * map.terrain.exaggeration;
    map.jumpTo({ center: b.center, zoom: b.zoom, bearing: b.bearing, pitch: b.pitch }, QUIET);
    B.applyBase();                         // the photos, now that the camera is back: nothing is asked for the far view
    map.getCanvas().focus({ preventScroll: true });
  }

  // ---- The switch, under 3D and the compass: lit while standing, and a tap goes back to the map as it was
  function Switch() {}
  Switch.prototype.onAdd = function () {
    var box = this.box = document.createElement('div');
    box.className = 'maplibregl-ctrl view3d';
    box.innerHTML = '<button type="button" id="stand-switch"><svg viewBox="0 0 32 32" width="34" height="34" aria-hidden="true" fill="currentColor">' +
      '<circle cx="16" cy="6.5" r="4"/><path d="M16 12c-4 0-6 2-6 5v5h3v8h6v-8h3v-5c0-3-2-5-6-5z"/>' +
      '<path d="M6.5 9a11 11 0 0 0 0 12M25.5 9a11 11 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>';
    return box;
  };
  Switch.prototype.onRemove = function () { this.box.remove(); };
  map.addControl(new Switch(), 'top-right');
  var knob = $('stand-switch');
  function lit() {
    var t = on ? 'Back to the map' : 'Stand here and look around: the open spot, or the middle of the map';
    knob.setAttribute('aria-pressed', String(on));
    knob.setAttribute('aria-label', t);
    knob.title = t;
  }
  lit();
  knob.addEventListener('click', function () {
    if (on) { leave(); return; }
    var at = B.spotAt() || map.getCenter();
    B.closeSpot();
    stand(at);
  });

  document.addEventListener('bcm:layers', function () { if (on && !arriving) soon(); });         // buildings on or off: other summits are in sight
  map.on('sourcedata', function (e) {
    if (on && !arriving && e.sourceId === 'buildings' && e.sourceDataType === 'content') soon();
    if (!on || e.sourceId !== 'dem' || !e.tile || !e.tile.dem) return;
    demTiles = null;
    if (arriving) arrive(); else soon();
  });
  map.on('render', function () { if (arriving) arrive(); else if (on) names(); });
  map.on('idle', function () { if (on && !arriving && stale) soon(); });
  map.on('resize', function () { if (on && !arriving && map.getContainer().clientHeight) {      // folded away for a moment: the view waits as it was
    measure(); stale = true; place(true); soon(); tiltUp(); } });
  if (B.compass) { B.compass.turned = follow; B.compass.changed = phoneButton; }

  B.stand = {
    here: stand,
    leave: leave,
    on: function () { return on; },
    bounds: function () { return on ? back.bounds : map.getMaxBounds(); },      // js/radar.js: the map's limits, also those that wait for the end of standing. map.getMaxBounds() itself stays null meanwhile: MapLibre asks it at every new position
    ground: function (x, y) { return on ? ground(x, y) : null; },      // the ground as it is drawn there, from the finest heights that have come (0 to 1 world; metres or null)
    // For js/ski3d.js: where the eye is, and a point (0 to 1 world, metres) on the screen. Nothing while arriving.
    eye: function () {
      return !on || arriving || !cam ? null : { x: eye.x, y: eye.y, m: eye.m, alt: eye.alt, head: head, half: Math.atan(cam.w / 2 / cam.f) / RAD + 8,
        project: function (x, y, z) { return toScreen((x - eye.x) * eye.m, (eye.y - y) * eye.m, z - eye.alt); } };
    },
    turn: function (by, done) { if (!on || arriving) return; turnBy(by, 0); if (done) { stale = true; place(true); soon(); tiltUp(); } },
    // 3D was switched off, or its heights never came: back to the flat map, where the visitor was.
    dropped: function () {
      if (!on) return;
      var b = back, t = map.terrain;
      undo();
      setTimeout(function () { if (t && map.terrain !== t) scrap(t); }, 0);       // js/map3d.js takes the heights off right after this
      map.once('idle', spare);
      map.jumpTo({ center: b.center, zoom: b.zoom, bearing: 0, pitch: 0 }, QUIET);
      B.applyBase();
    },
    skyAt: function (p) { return on && (arriving || !pick(p).hit); }
  };
  map.on('click', function () { openedAt = head; });
  map.on('contextmenu', function () { openedAt = head; });
  map.on('touchstart', function () { openedAt = head; });
})();
