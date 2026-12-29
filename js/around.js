/* Trailcheat: for the standing view (js/stand.js) only. A dial at the top right, and a small round map: on both,
   up is the way the visitor looks. They follow the view itself, whatever turned it (a finger, a key, the phone).
   The small map is a plain picture, drawn north up and turned by the browser: a second MapLibre would need a second
   graphics context, which a phone short of memory may take from the big map. It is made when standing starts
   and thrown away when it ends. It asks USGS for at most nine topo pictures at a time (more when a computer's user drags it bigger), never finer than zoom 16,
   by the same addresses as the map, so it works inside a saved area. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, RAD = Math.PI / 180, SVG = 'http://www.w3.org/2000/svg', MIN = B.aroundZoom ? B.aroundZoom[0] : 8, MAX = B.aroundZoom ? B.aroundZoom[2] : 16, LINES_FROM = 11.5;      // aroundZoom, aroundLines: a ski page's own (tools/ski_look.js)
  var NAMES = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
  function $(id) { return document.getElementById(id); }
  var bar = $('stand-bar'), dial = $('dial'), box = $('around'), disc = $('around-disc'), wedge = $('around-wedge');
  var show = $('around-show'), hide = $('around-hide'), more = $('around-in'), less = $('around-out');
  bar.appendChild(box);
  bar.querySelector('.tool-row').appendChild(show);
  var grip = $('around-size');
  bar.appendChild(grip);
  var cover = null;                                // where the + and - lie over the round map on a phone: [left, top] from its middle
  var view = null, frame = 0, ground = null, over = null, side = 0, dots = 1, half = 0;
  var zoom = B.aroundZoom ? B.aroundZoom[1] : 10, small = false;                    // 5 miles to the edge on a phone: far enough for the nearest summits. Kept until the page is closed, never stored

  // ---- The dial
  var face = dial.querySelector('svg'), rose, letters = [];
  function put(parent, tag, a) {
    var n = document.createElementNS(SVG, tag);
    Object.keys(a).forEach(function (k) { n.setAttribute(k, a[k]); });
    return parent.appendChild(n);
  }
  (function () {
    var ticks = '';
    for (var a = 15; a < 360; a += 15) {
      var s = Math.sin(a * RAD), c = -Math.cos(a * RAD), r = a % 45 ? 37.5 : 34.5;
      ticks += 'M' + (44 + 41 * s).toFixed(2) + ' ' + (44 + 41 * c).toFixed(2) + 'L' + (44 + r * s).toFixed(2) + ' ' + (44 + r * c).toFixed(2);
    }
    rose = put(face, 'g', {});
    put(rose, 'path', { d: ticks });
    put(rose, 'path', { 'class': 'north', d: 'M44 2.5 48.500 11h-9z' });
    ['N', 'E', 'S', 'W'].forEach(function (t, i) {
      var n = put(face, 'text', i ? {} : { 'class': 'north' });
      n.textContent = t;
      letters.push(n);
    });
    put(face, 'path', { 'class': 'ahead', d: 'M44 9 38.500-1h11z' });
  })();
  function turnDial(head) {
    var h = Math.round(head) % 360;
    rose.setAttribute('transform', 'rotate(' + (-head).toFixed(2) + ' 44 44)');
    letters.forEach(function (n, i) {              // the letters go round but stay upright
      var a = (i * 90 - head) * RAD;
      n.setAttribute('x', (44 + 27.5 * Math.sin(a)).toFixed(2));
      n.setAttribute('y', (44 - 27.5 * Math.cos(a)).toFixed(2));
      n.setAttribute('dy', '.36em');
    });
    dial.querySelector('b').textContent = NAMES[Math.round(h / 45) % 8];
    dial.querySelector('span').textContent = h + '°';
  }

  // ---- The topo pictures
  var tiles = {}, wait = 0;
  function dropTiles() {
    clearTimeout(wait);
    wait = 0;
    Object.keys(tiles).forEach(function (k) { forget(k); });
  }
  function forget(k) {
    var t = tiles[k];
    t.img.onload = t.img.onerror = null;
    if (!t.ok) t.img.removeAttribute('src');       // stops asking
    delete tiles[k];
  }
  function ask(z, x, y, wanted) {
    var n = 1 << z, k;
    x = ((x % n) + n) % n;
    if (y < 0 || y >= n || (B.aroundHas && !B.aroundHas(x / n, y / n, 1 / n))) return;
    k = z + '/' + x + '/' + y;
    wanted[k] = true;
    var t = tiles[k];
    if (t && t.bad && Date.now() - t.bad > 20000) { forget(k); t = null; }
    if (t) {                                       // not there (no signal, not saved): the wider picture stands in
      if (t.bad && z > MIN) ask(z - 1, x >> 1, y >> 1, wanted);
      return;
    }
    t = tiles[k] = { z: z, x: x, y: y, img: new Image(), ok: false, bad: 0 };
    t.img.crossOrigin = 'anonymous';               // as MapLibre asks, so the browser keeps one copy for both
    t.img.onload = function () { t.ok = true; paint(); };
    t.img.onerror = function () { t.bad = Date.now(); request(); };
    t.img.src = B.topoTile().replace('{z}', z).replace('{x}', x).replace('{y}', y);
  }
  function level() { return Math.max(MIN, Math.min(B.aroundZoom ? B.aroundZoom[3] : MAX, Math.round(zoom))); }
  function request() {
    clearTimeout(wait);
    wait = setTimeout(function () {                // a pinch passes through several zooms: ask only where it stops
      if (!ground) return;
      var z = level(), n = 1 << z, r = side / 2 / (256 * Math.pow(2, zoom)), wanted = {};
      for (var x = Math.floor((view.eye.x - r) * n); x <= Math.floor((view.eye.x + r) * n); x++)
        for (var y = Math.floor((view.eye.y - r) * n); y <= Math.floor((view.eye.y + r) * n); y++) ask(z, x, y, wanted);
      var keys = Object.keys(tiles);
      keys.forEach(function (k, i) { if (!wanted[k] && (!tiles[k].ok || i < keys.length - 40)) forget(k); });
      paint();
    }, 180);
  }

  // ---- Our own roads and trails, in the colors of the legend, only where their switches are on
  var L = {}, near = {}, KM = 12;
  Object.keys(window.LEGEND || {}).forEach(function (k) { L[k] = window.LEGEND[k].color; });
  var LINES = B.aroundLines || [
    ['roads', 'roads_added', function (p) {
      return { closed: [L.roadClosed, 1.2, 1], unclear: [L.roadUnclear, 1.2, 1], open: [L.roadOpen, 1.2], main: [L.roadMain, 2.6] }[p.kind] || [L.roadOther, 1.2];
    }, '#2b2118'],
    ['mvum', 'mvum_roads', function (p) { return [/^[34]$/.test(p.symbol) ? L.mvumHighway : /^1[12]$/.test(p.symbol) ? L.mvumSpecial : L.mvumAll, 2, p.seasonal]; }, '#241a10'],
    ['mvum', 'mvum_trails', function (p) {
      return [/^[56]$/.test(p.symbol) ? L.mvumAll : /^([78]|1[67])$/.test(p.symbol) ? L.mvumTrail50 : /^(9|10)$/.test(p.symbol) ? L.mvumMoto : L.mvumSpecial, 2, p.seasonal];
    }, '#241a10'],
    ['trails', 'trails', function (p) {
      var swiss = { 'Hiking trail': [L.trailHiking, 2.2], 'Mountain hiking trail': [L.trailMountain, 2.2], 'Alpine hiking trail': [L.trailAlpine, 2.6, 1], 'Via ferrata': [L.trailFerrata, 2.4, 1], Path: [L.trailUnsigned, 1.5, 1] }[p.use];
      if (swiss) return swiss;
      return p.shut ? [L.trailShut, 1.5, 1] : p.wilderness ? [L.trailWilderness, 2] : p.motor ? p.unsure || p.about === B.BY_NAME ? [L.trailMotorName, 1.8, 1] : [L.trailMotor, 1.8] : [L.trailOther, 1.5, 1];
    }, '#fff']
  ];
  function close(name, style) {                    // the lines around the visitor, from what the big map holds
    var all = B.held(name), n = near[name];
    if (!all || !all.length) return [];
    if (n && n.all === all && n.eye === view.eye) return n.lines;
    var e = view.eye, dy = KM / 111, dx = dy / Math.cos(e.lat * RAD), out = [];
    all.forEach(function (f) {
      var g = f.geometry;
      if (!g || !B.layers.shows(name, f.properties || {})) return;      // its part is switched off (js/layers.js)
      (g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : []).forEach(function (c) {
        if (!c.some(function (p) { return Math.abs(p[0] - e.lng) < dx && Math.abs(p[1] - e.lat) < dy; })) return;
        var at = [];
        c.forEach(function (p) {
          var s = Math.sin(p[1] * RAD);
          at.push(p[0] / 360 + 0.5 - e.x, 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI) - e.y);
        });
        out.push({ at: at, s: style(f.properties || {}) });
      });
    });
    near[name] = { all: all, eye: e, lines: out };
    return out;
  }
  // "What are you driving?" and the ski card hide or recolor lines. The small map cannot follow that, so it leaves its own out.
  function thinned() {
    return ['ride-bar', 'ski-bar'].some(function (id) { return $(id) && !$(id).hidden; });
  }
  function lines(g, world) {
    if (zoom < LINES_FROM || thinned()) return;
    g.lineJoin = 'round';
    LINES.forEach(function (d) {
      if (!B.groups.some(function (x) { return x.id === d[0] && x.on; })) return;
      var by = {};
      close(d[1], d[2]).forEach(function (l) { (by[l.s.join()] = by[l.s.join()] || { s: l.s, all: [] }).all.push(l.at); });
      Object.keys(by).forEach(function (k) {
        var s = by[k].s, w = s[1] * Math.max(0.7, Math.min(2, Math.pow(1.35, zoom - 13)));
        g.beginPath();
        by[k].all.forEach(function (at) {
          for (var i = 0; i < at.length; i += 2) g[i ? 'lineTo' : 'moveTo'](at[i] * world, at[i + 1] * world);
        });
        g.setLineDash([]);
        g.lineWidth = w + 1.4; g.strokeStyle = d[3]; g.globalAlpha = 0.65; g.stroke();
        g.setLineDash(s[2] ? [w * 3, w * 1.6] : []);
        g.lineWidth = w; g.strokeStyle = s[0]; g.globalAlpha = 1; g.stroke();
      });
    });
    g.setLineDash([]);
  }

  // ---- Drawing. The ground is painted only when the zoom or a picture changes; turning only turns the canvas.
  function paint() {
    if (!ground) return;
    var g = ground.getContext('2d'), world = 256 * Math.pow(2, zoom), z = level();
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, ground.width, ground.height);
    g.setTransform(dots, 0, 0, dots, side / 2 * dots, side / 2 * dots);
    // wider pictures first, then finer ones left from before, and the right ones on top
    function rank(t) { return t.z === z ? 99 : t.z < z ? t.z : 60 - t.z; }
    Object.keys(tiles).map(function (k) { return tiles[k]; }).filter(function (t) { return t.ok && t.z <= z + 2; })
      .sort(function (a, b) { return rank(a) - rank(b); }).forEach(function (t) {
        var s = world / (1 << t.z), x = t.x * s - view.eye.x * world, y = t.y * s - view.eye.y * world;
        if (x < side / 2 && y < side / 2 && x + s > -side / 2 && y + s > -side / 2) g.drawImage(t.img, x, y, s + 0.3, s + 0.3);
      });
    lines(g, world);
  }
  // Summits: marks, and names that stay upright. The three nearest come first, then the ones ahead, then the rest by distance.
  // A name keeps its side of the mark as the view turns, until something more important needs the place. It never lies on another name,
  // on the mark of a more important summit or on the visitor's dot. It keeps off lesser marks too, but only where it has the choice.
  function names() {
    var g = over.getContext('2d'), r = side / 2, s = Math.sin(view.head * RAD), c = Math.cos(view.head * RAD), taken = [];
    var px = 256 * Math.pow(2, zoom) / view.eye.m;                                                 // pixels in a metre
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, over.width, over.height);
    g.setTransform(dots, 0, 0, dots, r * dots, r * dots);
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
    var big = side > 240 ? 1 : 0;                    // the big round map on a phone: names to read in the sun
    g.font = '700 ' + (big ? 13 : 11) + 'px ' + window.getComputedStyle(document.body).fontFamily;
    var step = 13 + 3 * big, h = step / 2, dot = 8.5 + (root.classList.contains('stand-big') ? 1 : side / 100);      // half the height of a name; the dot with its white ring
    function aside(p) { return Math.cos((p.az - view.head) * RAD) < Math.cos(half) ? 1 : 0; }
    var peaks = view.summits.filter(function (p) { return p.d * px < r - 9; }).sort(function (a, b) { return a.d - b.d; });
    peaks = peaks.slice(0, 3).concat(peaks.slice(3).sort(function (a, b) { return aside(a) - aside(b) || a.d - b.d; })).slice(0, 30).map(function (p) {
      return { p: p, x: (p.e * c - p.n * s) * px, y: -(p.e * s + p.n * c) * px, w: g.measureText(p.name).width / 2 + 2 };
    });
    peaks.forEach(function (q) {
      g.beginPath(); g.moveTo(q.x, q.y - 5); g.lineTo(q.x + 5, q.y + 4); g.lineTo(q.x - 5, q.y + 4); g.closePath();
      g.lineWidth = 2.5; g.strokeStyle = '#fff'; g.stroke(); g.fillStyle = '#7a3412'; g.fill();
    });
    // Where a name would lie on one side of its mark, [across, down], or null where the circle has no room for it.
    function where(q, way) {
      var v = { over: q.y - step, under: q.y + step, over2: q.y - 2 * step, under2: q.y + 2 * step }[way], at = q.x, most;
      if (v === undefined) v = q.y + (/up$/.test(way) ? -0.6 : /down$/.test(way) ? 0.6 : 0) * step;
      if (/^right/.test(way)) at += q.w + 7;
      if (/^left/.test(way)) at -= q.w + 7;
      if (way === 'inward') {                        // a long name near the top or the foot of the circle: as far out as it fits
        v = (q.y < 0 ? -1 : 1) * (Math.sqrt(Math.max(0, (r - 2) * (r - 2) - q.w * q.w)) - h);
        if (Math.abs(v) > Math.abs(q.y) - h || Math.abs(v - q.y) > 3 * step) return null;
      }
      most = Math.sqrt(Math.max(0, (r - 2) * (r - 2) - Math.pow(Math.abs(v) + h, 2))) - q.w + 0.01;      // the circle is narrow at its top
      if (most < 0 || v > r - 28 || (/^(right|left)/.test(way) && Math.abs(at) > most)) return null;
      return [Math.max(-most, Math.min(most, at)), v];
    }
    function free(q, i, way, gap, lesser) {
      var t = where(q, way);
      if (!t || Math.hypot(Math.max(0, Math.abs(t[0]) - q.w), Math.max(0, Math.abs(t[1]) - h)) < dot + gap / 3) return null;
      if (cover && t[0] + q.w > cover[0] && t[1] + h > cover[1]) return null;
      function hits(x, y, w, tall) { return Math.abs(x - t[0]) < w + q.w + gap && Math.abs(y - t[1]) < tall + h + gap; }
      if (taken.some(function (n) { return hits(n[0], n[1], n[2], h - 0.5); })) return null;
      return peaks.some(function (m, k) { return k !== i && (k < i || lesser) && hits(m.x, m.y, 5, 4); }) ? null : t;
    }
    var WAYS = ['over', 'under', 'right', 'left', 'right up', 'left up', 'right down', 'left down', 'over2', 'under2', 'inward'];
    peaks.forEach(function (q, i) {
      var t = q.p.way && free(q, i, q.p.way, q.p.said ? 0 : 3, false);      // the side it had. A name that was gone needs a little more room to come back, or it would blink
      [true, false].forEach(function (lesser) {
        for (var k = 0; k < WAYS.length && !t; k++) if ((t = free(q, i, WAYS[k], 3, lesser))) q.p.way = WAYS[k];
      });
      q.p.said = !!t;
      if (!t) return;
      taken.push([t[0], t[1], q.w]);
      g.lineWidth = 3 + big; g.strokeText(q.p.name, t[0], t[1]); g.fillStyle = '#183d35'; g.fillText(q.p.name, t[0], t[1]);
    });
  }
  function draw() {
    frame = 0;
    if (!view) return;
    turnDial(view.head);
    if (!ground) return;
    ground.style.transform = 'rotate(' + (-view.head).toFixed(2) + 'deg)';
    // The view's edges, laid on the ground, half way up the screen. Looking down, they stand wider apart.
    var k = view.cam, a = half = Math.atan2(k.w / 2, k.f * Math.cos(k.axis * RAD) - k.shift * Math.sin(k.axis * RAD)), x = (50 * Math.sin(a)).toFixed(2), y = (-50 * Math.cos(a)).toFixed(2);
    wedge.setAttribute('d', 'M0 0L-' + x + ' ' + y + 'A50 50 0 0 1 ' + x + ' ' + y + 'Z');
    names();
  }
  function soon() { if (!frame) frame = window.requestAnimationFrame(draw); }

  // ---- Making it and throwing it away
  function make() {
    ground = document.createElement('canvas');
    over = document.createElement('canvas');
    disc.insertBefore(ground, disc.firstChild);
    disc.insertBefore(over, disc.lastElementChild);                  // over the wedge
    fit();
  }
  function fit() {
    if (!ground) return;
    side = disc.clientWidth;
    disc.querySelector('circle').setAttribute('r', (750 / Math.max(1, side)).toFixed(2));      // the same dot on a small and a big map
    dots = Math.min(2, window.devicePixelRatio || 1);
    [ground, over].forEach(function (c) { c.width = c.height = Math.round(side * dots); });
    var d = disc.getBoundingClientRect(), b = more.getBoundingClientRect();
    cover = b.left < d.right && b.top < d.bottom ? [b.left - d.left - side / 2, b.top - d.top - side / 2] : null;
    request(); paint(); soon();
  }
  function unmake() {
    stopTurn();
    if (!ground) return;
    dropTiles();
    [ground, over].forEach(function (c) { c.width = c.height = 0; c.remove(); });      // iPhones free the memory only at size 0
    ground = over = null;
    fingers = {};
  }
  function arrange() {
    box.hidden = !view || small;
    show.hidden = !small;
    bar.classList.toggle('with-map', !box.hidden);
    if (box.hidden) unmake(); else if (!ground) make();
    tall();
    steps();
  }
  // A phone held upright: the round map takes the lower half, and the view of the hills ends where its card starts.
  var upright = window.matchMedia('(max-width: 699px) and (min-height: 520px) and (orientation: portrait)'), root = document.documentElement;
  function tall() {
    var yes = !!view && !small && upright.matches, was = root.classList.contains('stand-big');
    root.classList.toggle('stand-big', yes);
    if (yes) root.style.setProperty('--stand-h', Math.max(0, bar.offsetHeight - 14) + 'px');      // the hills reach under its round corners
    if (yes || was) map.resize();
    if (view && yes !== was) fit();
  }
  new ResizeObserver(function () { if (view) tall(); }).observe(bar);
  upright.addEventListener('change', tall);
  function steps() { more.disabled = zoom >= MAX; less.disabled = zoom <= MIN; }

  // On a wide screen the corner of the card can be dragged to make the map bigger or smaller (the owner's ask, 27 Dec 2026).
  // The size is kept on the device; css/map-controls.css (--round) keeps it inside the window. Double-click: the usual size.
  var held = null, LEAST = 180;             // smaller, and the corner would lie over the zoom button
  function resizeTo(px) {
    if (px) root.style.setProperty('--round', Math.round(Math.max(LEAST, Math.min(1400, px))) + 'px');
    else root.style.removeProperty('--round');
    if (ground && disc.clientWidth !== side) fit();
  }
  function keepSize() {
    var set = root.style.getPropertyValue('--round');
    if (set && view) resizeTo(disc.clientWidth);         // not bigger than the window let it be
    try {
      if (set) localStorage.setItem('round-size', String(disc.clientWidth)); else localStorage.removeItem('round-size');
    } catch (e) { /* storage is off: the size lasts until the page is closed */ }
  }
  try { var size = parseInt(localStorage.getItem('round-size'), 10); if (size) resizeTo(size); } catch (e) { /* the usual size */ }
  grip.addEventListener('pointerdown', function (e) {
    if (e.button || held) return;
    e.preventDefault();
    grip.focus({ preventScroll: true });
    grip.setPointerCapture(e.pointerId);
    held = { id: e.pointerId, x: e.clientX, y: e.clientY, side: disc.clientWidth, moved: false };
  });
  grip.addEventListener('pointermove', function (e) {
    if (!held || e.pointerId !== held.id) return;
    var right = e.clientX - held.x, up = held.y - e.clientY, by = Math.abs(right) > Math.abs(up) ? right : up;
    if (!held.moved && Math.abs(by) < 3) return;
    held.moved = true;
    resizeTo(held.side + by);
  });
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(function (n) {
    grip.addEventListener(n, function (e) {
      if (!held || e.pointerId !== held.id) return;
      if (held.moved) keepSize();
      held = null;
    });
  });
  grip.addEventListener('dblclick', function () { resizeTo(0); keepSize(); });
  grip.addEventListener('keydown', function (e) {
    var by = { ArrowUp: 40, ArrowRight: 40, ArrowDown: -40, ArrowLeft: -40 }[e.key];
    if (!by) return;
    e.preventDefault(); e.stopPropagation();       // the arrow keys turn the view otherwise
    resizeTo(disc.clientWidth + by); keepSize();
  });

  // js/stand.js calls this at each change of its view, and with null when standing ends.
  B.around = function (now) {
    var was = view;
    view = now;
    dial.hidden = !now;
    if (!now) { near = {}; window.cancelAnimationFrame(frame); frame = 0; }
    if (!now !== !was) arrange();
    else if (now && was.eye !== now.eye) { near = {}; stopTurn(); request(); paint(); }
    if (now) soon();
  };

  // ---- Zoom, a finger that spins the map and the view with it, and a tap that turns the view that way
  function zoomTo(z) {
    z = Math.max(MIN, Math.min(MAX, z));
    if (z === zoom) return;
    zoom = z;
    steps(); request(); paint(); soon();
  }
  more.addEventListener('click', function () { zoomTo(Math.floor(zoom + 1.01)); });
  less.addEventListener('click', function () { zoomTo(Math.ceil(zoom - 1.01)); });
  hide.addEventListener('click', function () { small = true; arrange(); show.focus({ preventScroll: true }); });
  show.addEventListener('click', function () { small = false; arrange(); hide.focus({ preventScroll: true }); });
  disc.addEventListener('wheel', function (e) {
    e.preventDefault();
    zoomTo(zoom - Math.max(-1, Math.min(1, e.deltaY * (e.deltaMode ? 20 : 1) / 240)));
  }, { passive: false });

  var fingers = {}, tap = null, apart = 0, angle = null, spun = false, turning = 0;
  function gap() {
    var k = Object.keys(fingers);
    return k.length === 2 ? Math.max(10, Math.hypot(fingers[k[0]].x - fingers[k[1]].x, fingers[k[0]].y - fingers[k[1]].y)) : 0;
  }
  // The way the fingers point, clockwise in degrees: one finger seen from the middle of the map, or the line between two.
  function heading() {
    var k = Object.keys(fingers), a = fingers[k[0]], b = fingers[k[1]], r;
    if (!a) return null;
    if (!b) { r = disc.getBoundingClientRect(); b = a; a = { x: r.left + r.width / 2, y: r.top + r.height / 2 }; }
    return Math.hypot(b.x - a.x, b.y - a.y) < 16 ? null : Math.atan2(b.y - a.y, b.x - a.x) / RAD;      // on the middle: no direction
  }
  function spin() {
    if (tap) return;                               // still a tap: when it becomes a drag, the turn counts from where the finger landed
    var was = angle, by;
    angle = heading();
    if (was === null || angle === null || !view) return;
    by = ((angle - was + 540) % 360) - 180;
    if (!by) return;
    spun = true;
    B.stand.turn(-by);                             // the ground follows the finger, so the visitor turns the other way
  }
  disc.addEventListener('pointerdown', function (e) {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    if (Object.keys(fingers).length > 1) return;
    fingers[e.pointerId] = { x: e.clientX, y: e.clientY };
    disc.setPointerCapture(e.pointerId);
    tap = Object.keys(fingers).length === 1 ? { x: e.clientX, y: e.clientY } : null;
    apart = gap(); angle = heading();
    stopTurn();
  });
  disc.addEventListener('pointermove', function (e) {
    if (!fingers[e.pointerId]) return;
    fingers[e.pointerId] = { x: e.clientX, y: e.clientY };
    if (tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) > 8) tap = null;
    var now = gap();
    if (now && apart) zoomTo(zoom + Math.log(now / apart) / Math.LN2);
    apart = now;
    spin();
  });
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(function (n) {
    disc.addEventListener(n, function (e) {
      if (!fingers[e.pointerId]) return;
      delete fingers[e.pointerId];
      apart = 0; angle = heading();                // the finger that stays goes on from where it is
      if (n === 'pointerup' && tap && Math.hypot(e.clientX - tap.x, e.clientY - tap.y) <= 8) toward(e.clientX, e.clientY);
      tap = null;
      if (spun && !Object.keys(fingers).length) { spun = false; if (view) B.stand.turn(0, true); }
    });
  });
  window.addEventListener('blur', function () { fingers = {}; tap = null; apart = 0; angle = null; spun = false; });      // the finger was lifted somewhere we cannot see
  function toward(x, y) {
    var r = disc.getBoundingClientRect(), dx = x - r.left - r.width / 2, dy = r.top + r.height / 2 - y;
    if (!view || Math.hypot(dx, dy) < 12) return;                    // on the visitor: no direction
    if (view.following) { B.toast('The view is turning with your phone. Tap “Stop turning” first.'); return; }
    var by = Math.atan2(dx, dy) / RAD, done = 0, from = 0;
    stopTurn();
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) { B.stand.turn(by, true); return; }
    turning = window.requestAnimationFrame(function step(t) {
      from = from || t;
      var p = Math.min(1, (t - from) / (250 + Math.abs(by) * 4)), to = by * p * p * (3 - 2 * p);
      turning = p < 1 ? window.requestAnimationFrame(step) : 0;
      B.stand.turn(to - done, p === 1);
      done = to;
    });
  }
  function stopTurn() { window.cancelAnimationFrame(turning); turning = 0; }
  map.getCanvasContainer().addEventListener('pointerdown', stopTurn);        // a hand on the view wins
  document.addEventListener('keydown', stopTurn);

  window.addEventListener('resize', fit);
  window.addEventListener('online', function () { if (ground) request(); });
  document.addEventListener('bcm:layers', function () { near = {}; paint(); });
  // Roads that load after the visitor arrived.
  map.on('idle', function () {
    if (ground && LINES.some(function (d) { var h = B.held(d[1]); return h && h.length && (!near[d[1]] || near[d[1]].all !== h); })) paint();
  });
})();
