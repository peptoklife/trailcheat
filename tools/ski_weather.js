/* "Watch the weather" on a 3D ski map: the forecast of a day, hour by hour, falling on the mountain. tools/import_ski.py copies this into ski/app/js/.
   Nothing is asked of any server before the button is tapped. Then the top and the bottom of the ski area (never the visitor's place), rounded to about
   300 feet, go to the National Weather Service, and the number of the snow station to the USDA (js/snow.js).
   What is drawn: snow and rain as hard as the forecast says for that hour, each where the ground is above or below the snow level; the light of the sun at that
   hour, worked out here. What is only decoration: chairs, lights, clouds, the white ground. We do not know which lifts run, so nothing here may say so.
   The map itself stands still: everything that moves is on one flat canvas over it, so a phone does not draw the mountain again and again. */
(function () {
  'use strict';
  var make = window.SkiCable, box = document.getElementById('map'), go = document.getElementById('go-weather');
  if (!make || !box || !go) return;
  var HOUR = 3600000, R = Math.PI / 180, TALL = 1.5;          // TALL: how much taller than real js/explore.js draws the land
  var DAY = 48000;                                            // a day goes by in this many milliseconds
  var REST = 180000;                                          // nobody touched it for so long: stop moving, to spare the battery
  var calm = false;                                           // the visitor wants no motion: one still picture for each hour
  var cables, ground, lifts, map;
  // The lifts' own code is given the ground and the lifts when the 3D view is ready: from then on this can start.
  window.SkiCable = function (o) { ground = o.ground; lifts = o.lifts; map = o.map; cables = make(o); go.disabled = false; return cables; };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text, to) { var n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; if (to) to.appendChild(n); return n; }
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function mix(a, b, t) { return a + (b - a) * t; }

  /* ---------- the forecast */
  var asked = [], job = 0, D = null;                          // D: what is known now
  function get(url, tries, mine) {                            // their server often fails once and then answers
    if (mine !== job) return Promise.reject(new Error('closed'));
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, 15000);
    asked.push(stop);
    return fetch(url, { credentials: 'omit', signal: stop.signal }).then(function (r) {
      if (!r.ok) { var e = new Error('weather ' + r.status); e.status = r.status; throw e; }
      return r.json();
    }).then(function (d) { clearTimeout(timer); return d; }, function (e) {
      clearTimeout(timer);
      if (tries > 1 && e.status !== 404 && mine === job && navigator.onLine !== false) return new Promise(function (ok) { setTimeout(ok, 900); }).then(function () { return get(url, tries - 1, mine); });
      throw e;
    });
  }
  function hours(d) { var m = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?$/.exec(d); return m ? (+m[1] || 0) * 24 + (+m[2] || 0) + (+m[3] || 0) / 60 : 0; }
  function row(P, key) {                                      // [from, to, value] in time order. A missing value stays missing: it is never read as zero.
    return ((P[key] || {}).values || []).map(function (v) {
      var a = v.validTime.split('/'), t = Date.parse(a[0]);
      return [t, t + hours(a[1]) * HOUR, v.value];
    }).filter(function (v) { return isFinite(v[0]) && v[1] > v[0] && typeof v[2] === 'number' && isFinite(v[2]); });
  }
  function at(list, t) { for (var i = 0; i < list.length; i++) if (t >= list[i][0] && t < list[i][1]) return list[i]; return null; }
  function val(list, t) { var v = at(list, t); return v ? v[2] : null; }
  function cell(g) {
    var P = g.properties || {}, c = { made: Date.parse(P.updateTime || P.generatedAt), up: P.elevation && P.elevation.value };
    [['snow', 'snowfallAmount'], ['wet', 'quantitativePrecipitation'], ['temp', 'temperature'], ['wind', 'windSpeed'], ['gust', 'windGust'], ['from', 'windDirection'], ['cloud', 'skyCover'],
      ['level', 'snowLevel'], ['sight', 'visibility'], ['chance', 'probabilityOfPrecipitation']].forEach(function (k) { c[k[0]] = row(P, k[1]); });
    if (!c.temp.length || c.temp[c.temp.length - 1][1] < Date.now()) throw new Error('empty or old forecast');
    return c;
  }
  // The highest lift end and the lowest one
  function ends() {
    var top = null, base = null;
    lifts.forEach(function (f) {
      var p = f.properties, c = f.geometry.coordinates;
      [[p.top_ft, c[c.length - 1]], [p.bottom_ft, c[0]]].forEach(function (e) {
        if (typeof e[0] !== 'number') return;
        if (!top || e[0] > top.ft) top = { ft: e[0], at: e[1] };
        if (!base || e[0] < base.ft) base = { ft: e[0], at: e[1] };
      });
    });
    return { top: top, base: base };
  }
  function load() {
    var mine = ++job, e = ends(), snotel = document.querySelector('[data-snotel]');
    asked.forEach(function (a) { a.abort(); }); asked = [];
    D = { state: 'wait', ends: e, got: Date.now(), late: true };
    show();
    function point(p) {
      var spot = Number(p.at[1].toFixed(3)) + ',' + Number(p.at[0].toFixed(3));
      return get('https://api.weather.gov/points/' + spot, 3, mine).then(function (r) {
        var P = r.properties || {}, u = P.forecastGridData;
        if (!u || u.indexOf('https://api.weather.gov/') !== 0) { var x = new Error('no forecast'); x.status = 404; throw x; }
        return { url: u, zone: P.timeZone };
      });
    }
    var top = point(e.top);
    top.then(function (t) { return get(t.url, 3, mine).then(function (g) {
      if (mine !== job) return;
      D.top = cell(g); D.zone = t.zone || Intl.DateTimeFormat().resolvedOptions().timeZone; D.state = 'ok';
      begin();
    }); }).catch(function (x) {
      if (mine !== job) return;
      if (x.status !== 404) console.warn('weather: ' + x.message);
      D.state = x.status === 404 ? 'none' : 'bad'; show();
    });
    // The bottom may come later, or not at all: the top does not wait for it
    Promise.all([top, point(e.base)]).then(function (p) {
      if (mine !== job) throw new Error('closed');
      if (p[0].url === p[1].url) { D.one = true; return null; }
      return get(p[1].url, 3, mine).then(cell);
    }).then(function (c) { if (mine === job) { D.base = c; D.late = false; } }, function () { if (mine === job) { D.late = false; spot = 'top'; } })
      .then(function () { if (mine === job && D.state === 'ok') { show(); days(); bars(); tick(true); } });
    if (snotel && window.SnowReport) window.SnowReport(snotel.getAttribute('data-snotel'), +snotel.getAttribute('data-zone'), snotel.getAttribute('data-place')).then(function (r) {
      if (mine !== job) return;
      D.station = r; D.place = snotel.getAttribute('data-place') || name;
      winter(); if (D.state === 'ok') { bars(); about(); tick(true); } else show();
    }, function () { if (mine === job) { D.lost = true; if (D.state === 'ok') { about(); tick(true); } } });
  }

  /* ---------- days and hours, by the resort's own clock */
  var clocks = {};
  function told(t, o) { var k = D.zone + JSON.stringify(o); return (clocks[k] = clocks[k] || new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: D.zone }, o))).format(new Date(t)); }
  function midnight(t) {                                      // the start of the day that t is in: also right on the days the clocks change
    function back(x) { var p = told(x, { hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' }).split(':').map(Number); return x - ((p[0] * 60 + p[1]) * 60 + p[2]) * 1000 - x % 1000; }
    var m = back(t), day = told(t, { day: 'numeric' });
    if (told(m, { day: 'numeric' }) !== day) m += HOUR; else if (told(m, { hour: '2-digit', hourCycle: 'h23' }) !== '00') m = back(m);
    return m;
  }
  var list = [], day = 0, now = 0, spot = 'top';              // now: the moment that is shown
  function here() { return spot === 'base' && D.base || D.top; }
  function fall(c, t) {                                       // inches in the hour that starts at t: a longer period is spread evenly over its hours
    var s = at(c.snow, t), w = at(c.wet, t);
    return { snow: s ? s[2] / 25.4 / ((s[1] - s[0]) / HOUR) : null, wet: w ? w[2] / 25.4 / ((w[1] - w[0]) / HOUR) : null, span: s ? Math.round((s[1] - s[0]) / HOUR) : 0, all: s ? s[2] / 25.4 : null };
  }
  function passed(t) { return t + HOUR <= Date.now(); }       // that hour is over
  function reading(rows, t, off) { off = off || HOUR; var b = null; (rows || []).forEach(function (v) { if (Math.abs(v.t - t) <= off && (!b || Math.abs(v.t - t) < Math.abs(b.t - t))) b = v; }); return b; }
  function measured(t) {
    if (!D.station) return null;
    var a = reading(D.station.snow, t), b = a && reading(D.station.snow, a.t - 3 * HOUR, HOUR / 2), k = reading(D.station.air, t);
    return a ? { depth: a.v, rise: b ? a.v - b.v : null, temp: k ? k.v : null } : null;
  }
  function begin() {
    var t = midnight(Date.now()), last = D.top.temp[D.top.temp.length - 1][1], i, n;
    list = [];
    for (i = 0; i < 7 && (!i || t + 12 * HOUR < last); i++) { n = midnight(t + 26 * HOUR); list.push({ from: t, to: n }); t = n; }
    day = 0; now = Math.max(list[0].from, Math.min(Date.now(), list[0].to - 1));
    hour = 0; show(); days(); choose(0, now); play(!calm); fit();
  }
  function total(d) {                                         // inches from now to the end of the day. part: hours with no amount
    var sum = 0, part = 0, n = 0, t;
    for (t = d.from; t < d.to; t += HOUR) { if (passed(t)) continue; var f = fall(here(), t).snow; n++; if (f === null) part++; else sum += f; }
    return { sum: sum, part: part, n: n };
  }
  function inches(v) { return v <= 0 ? '0 in' : v < 0.1 ? 'a trace' : v.toFixed(v < 10 ? 1 : 0).replace(/\.0$/, '') + ' in'; }

  /* ---------- the sun: height and direction in degrees, as in js/sun.js of the main map */
  function sun(when, lat, lng) {
    var d = when / 864e5 - 10957.5, M = (357.5291 + 0.98560028 * d) * R, e = 23.4393 * R;
    var L = (1.9148 * Math.sin(M) + 0.02 * Math.sin(2 * M) + 0.0003 * Math.sin(3 * M)) * R + (280.459 + 0.98564736 * d) * R;
    var dec = Math.asin(Math.sin(e) * Math.sin(L)), ra = Math.atan2(Math.sin(L) * Math.cos(e), Math.cos(L));
    var h = (280.4606 + 360.98564737 * d + lng) * R - ra, f = lat * R;
    var up = Math.asin(Math.sin(f) * Math.sin(dec) + Math.cos(f) * Math.cos(dec) * Math.cos(h)) / R;
    return { up: up, az: (Math.atan2(Math.sin(h), Math.cos(h) * Math.sin(f) - Math.tan(dec) * Math.cos(f)) / R + 540) % 360 };
  }
  // By the height of the sun: the color laid over the land, and the sky at the top and lower down
  var LIGHT = [[-14, [66, 82, 132], [13, 24, 46], [27, 42, 74]], [-7, [98, 106, 160], [28, 41, 82], [88, 82, 124]], [-2, [186, 158, 180], [70, 92, 142], [232, 160, 128]],
    [3, [255, 230, 208], [118, 158, 204], [250, 212, 170]], [12, [255, 250, 243], [128, 182, 226], [214, 232, 244]], [30, [255, 255, 255], [118, 178, 228], [214, 233, 246]]];
  function light(up, cloud) {
    var i = 1, a, b, t, day = clamp((up + 6) / 12, 0, 1);
    while (i < LIGHT.length - 1 && up > LIGHT[i][0]) i++;
    a = LIGHT[i - 1]; b = LIGHT[i]; t = clamp((up - a[0]) / (b[0] - a[0]), 0, 1);
    return [1, 2, 3].map(function (k) {
      var grey = k === 1 ? [184, 196, 212] : k === 2 ? [140, 154, 170] : [196, 206, 215];
      return a[k].map(function (v, n) { var c = mix(v, b[k][n], t); return Math.round(mix(c, Math.min(c * 1.02, grey[n] * mix(0.42, 1, day)), cloud * (k === 1 ? 0.75 : 0.85))); });
    });
  }
  function rgb(c, a) { return 'rgba(' + c.join(',') + ',' + (a === undefined ? 1 : a) + ')'; }

  /* ---------- what the picture looks like at a moment */
  function scene(t) {
    var h = t - t % HOUR, c = D.top, b = D.base || D.top, m = passed(h) && measured(h), f = fall(c, h), g = fall(b, h), s = sun(t, D.ends.top.at[1], D.ends.top.at[0]);
    var o = { up: s.up, az: s.az, level: null, snow: 0, rain: 0, wind: val(c.wind, h) || 0, from: val(c.from, h) || 0, cloud: 0, fog: 0 }, cloud = val(c.cloud, h), sight = val(c.sight, h);
    if (passed(h)) {                                          // what is over: only what a station measured
      if (m && m.rise >= 1) o.snow = m.rise / 3;
      o.wind = 0; o.cloud = o.snow ? 0.8 : 0.3;
    } else {
      o.level = val(c.level, h);
      o.snow = Math.max(f.snow || 0, g.snow || 0); o.rain = Math.max(f.wet || 0, g.wet || 0);
      if (o.level === null && f.snow > 0 && g.snow === 0 && g.wet > 0 && val(b.temp, h) > 0) o.level = (D.ends.top.ft + D.ends.base.ft) * 0.1524;          // snow at the top, rain at the base, and no level given: half way
      if (o.level === null) o.level = o.snow ? -1e4 : (val(c.temp, h) || 0) > 1 ? 1e4 : -1e4;
      if (o.level < D.ends.top.ft * 0.3048 && !o.snow) o.snow = o.rain * 10;                 // a little that falls as snow, too little for an amount
      if (o.level < D.ends.base.ft * 0.3048) o.rain = 0;
      o.cloud = cloud === null ? 0.5 : Math.pow(cloud / 100, 1.6);
      if (sight !== null) o.fog = clamp((8000 - sight) / 8000, 0, 1);
    }
    o.fog = Math.max(o.fog * 0.8, clamp(o.snow / 2.2, 0, 0.6)); o.cloud = Math.max(o.cloud, clamp((o.snow + o.rain * 8) * 3, 0, 0.95));
    return o;
  }

  /* ---------- the picture: where things are on the screen. Worked out when the map has moved, not at every step. */
  var art, pen, tint, sky, W = 0, H = 0, dpr = 1, origin, unit, M, eye, lines = [], lamps = [], grid = null, GX = 9, GY = 14, tags = [];
  function flat(p) { var m = maplibregl.MercatorCoordinate.fromLngLat([p[0], p[1]], 0); return [(m.x - origin.x) / unit, (m.y - origin.y) / unit]; }
  function floor(x, y) { return ground(new maplibregl.MercatorCoordinate(origin.x + x * unit, origin.y + y * unit, 0).toLngLat()); }
  function camera(t) {
    t = t || map.transform;
    var m = t.customLayerMatrix(), i;      // as matrix() in js/cable.js
    M = [];
    for (i = 0; i < 4; i++) { M[i] = m[i] * unit; M[4 + i] = m[4 + i] * unit; M[8 + i] = m[8 + i] * unit; M[12 + i] = m[i] * origin.x + m[4 + i] * origin.y + m[12 + i] - m[8 + i] * unit * (t.elevation || 0); }
    var c = flat([t.center.lng, t.center.lat]), px = t.worldSize * unit, a = t.angle ? -t.angle : 0, p = t._pitch, d = t.cameraToCenterDistance / px;
    var F = [Math.sin(a), -Math.cos(a)], sp = Math.sin(p), cp = Math.cos(p);
    eye = { x: c[0] - F[0] * sp * d, y: c[1] - F[1] * sp * d, z: (t.elevation || 0) + cp * d, F: F, sp: sp, cp: cp, d: t.cameraToCenterDistance };
  }
  function put(p) { var w = M[3] * p[0] + M[7] * p[1] + M[11] * p[2] + M[15]; return [((M[0] * p[0] + M[4] * p[1] + M[8] * p[2] + M[12]) / w + 1) * W / 2, (1 - (M[1] * p[0] + M[5] * p[1] + M[9] * p[2] + M[13]) / w) * H / 2, w]; }
  // Does a hill stand between a spot and the eye? Longer steps where the line is high above the ground.
  function hidden(p) {
    var x = eye.x - p[0], y = eye.y - p[1], z = eye.z - p[2], len = Math.hypot(x, y, z), s = 25, i, gap;
    for (i = 0; i < 70 && s < len; i++) { gap = p[2] + 9 + z * s / len - floor(p[0] + x * s / len, p[1] + y * s / len); if (gap < 0) return true; s += Math.max(25, gap * 0.6); }
    return false;
  }
  // The height of the ground seen at a place on the screen, in real metres; the sky counts as very high
  function seen(px, py) {
    var r = px - W / 2, u = H / 2 - py, F = eye.F, x = F[0] * (eye.sp * eye.d + eye.cp * u) - F[1] * r, y = F[1] * (eye.sp * eye.d + eye.cp * u) + F[0] * r, z = -eye.cp * eye.d + eye.sp * u, len = Math.hypot(x, y, z), s = 0, i, h, gap;
    for (i = 0; i < 60; i++) { h = floor(eye.x + x * s / len, eye.y + y * s / len); gap = eye.z + z * s / len - h; if (gap < 12) return h / TALL; if (s > 40000) break; s += Math.max(20, gap * 0.7); }
    return 1e5;
  }
  function look(settled) {                                    // settled: the map stands still, so there is time to see what hills hide
    var r = box.getBoundingClientRect(), k = Math.min(devicePixelRatio || 1, slow ? 1 : 1.5), i, j;
    if (r.width !== W || r.height !== H || k !== dpr || !art.width) { W = r.width; H = r.height; dpr = k; art.width = Math.round(W * dpr); art.height = Math.round(H * dpr); }
    camera();
    if (!lines.length && cables.spans()) lines = cables.spans().map(function (L) {
      var t = L.f.properties.type || '', all = L.pts[L.pts.length - 1][3], from = L.cut ? L.cut[0] : 0, to = all - (L.cut ? L.cut[1] : 0), n, k, p, q, u, out = { f: L.f, long: to - from, kind: /tram/i.test(t) ? 'tram' : /gondola/i.test(t) ? 'cabin' : L.f.properties.seats ? 'chair' : '', at: [] };
      n = Math.max(2, Math.ceil(out.long / 60));
      for (k = 0; k <= n; k++) {
        u = from + out.long * k / n; for (j = 1; j < L.pts.length - 1 && L.pts[j][3] < u; j++);
        p = L.pts[j - 1]; q = L.pts[j]; u = (u - p[3]) / (q[3] - p[3]);
        out.at.push({ p: [mix(p[0], q[0], u), mix(p[1], q[1], u), mix(p[2], q[2], u)], s: null, off: false });
      }
      return out;
    });
    lines.forEach(function (L) { L.at.forEach(function (a) { a.s = put(a.p); if (settled) a.off = hidden(a.p); }); });
    lamps.forEach(function (a) { a.s = put(a.p); if (settled) a.off = hidden(a.p); });
    if (settled) { grid = []; for (j = 0; j < GY; j++) for (i = 0; i < GX; i++) grid.push(seen((i + 0.5) * W / GX, (j + 0.5) * H / GY)); 
      for (i = GX * (GY - 1) - 1; i >= 0; i--) grid[i] = grid[i] === 1e5 ? grid[i + GX] : Math.max(grid[i], grid[i + GX]); }          // the air over a summit is as high as the summit, also where a far valley shows behind it
    label(settled);
  }
  function label(settled) {                                   // names of the longest lifts that have room
    var top = $('wx-top').getBoundingClientRect(), m = box.getBoundingClientRect(), taken = [], most = W > 700 ? 9 : 5, n = 0;
    if (!tags.length) lines.filter(function (L) { return L.kind && L.f.properties.name; }).sort(function (a, b) { return b.long - a.long; }).slice(0, 14).forEach(function (L) {
      tags.push({ L: L, e: el('span', 'wx-lift', L.f.properties.name, $('wx-names')), w: 0, k: 0.5 });
    });
    tags.forEach(function (t) {
      if (!t.w) t.w = t.e.offsetWidth;
      function place(k) {
        var a = t.L.at[Math.round((t.L.at.length - 1) * k)], b = a && a.s; if (!b || a.off || b[2] <= 0) return null;
        var r = [b[0] - t.w / 2, b[1] - 40, b[0] + t.w / 2, b[1] - 10];
        return r[0] > 6 && r[2] < W - 6 && r[1] > top.bottom - m.top + 2 && r[3] < H - 30 && taken.every(function (q) { return r[0] > q[2] + 6 || r[2] < q[0] - 6 || r[1] > q[3] + 12 || r[3] < q[1] - 12; }) ? r : null;
      }
      var r = null;
      if (settled) { t.on = n < most && [0.5, 0.66, 0.34, 0.8, 0.2].some(function (k) { t.k = k; r = place(k); return r; }); }
      else if (t.on) { var a = t.L.at[Math.round((t.L.at.length - 1) * t.k)]; r = a.s[2] > 0 ? [a.s[0] - t.w / 2, a.s[1] - 40] : null; }
      if (settled && r) { taken.push(r); n++; }
      t.e.style.visibility = t.on && r ? 'visible' : 'hidden';
      if (r) t.e.style.transform = 'translate(' + r[0].toFixed(1) + 'px,' + r[1].toFixed(1) + 'px)';
    });
  }

  /* ---------- drawing */
  var MOST = 620, P = [], X, dots = {}, slow = false, cost = 0, frames = 0;
  function sprite(w, h, draw) { var c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d')); return c; }
  function sprites() {
    var i, z;
    for (i = 0; i < MOST; i++) { z = Math.pow(Math.random(), 2.2); P.push({ x: Math.random(), y: Math.random(), z: z, w: Math.random() * 6.28, s: 0.8 + Math.random() * 0.4 }); }          // z: 0 far away, 1 right before you
    dots.near = sprite(32, 32, function (g) { var r = g.createRadialGradient(16, 16, 0, 16, 16, 16); r.addColorStop(0, 'rgba(255,255,255,.95)'); r.addColorStop(0.35, 'rgba(255,255,255,.75)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 32, 32); });
    dots.far = sprite(16, 16, function (g) { var r = g.createRadialGradient(8, 8, 0, 8, 8, 8); r.addColorStop(0, '#fff'); r.addColorStop(0.55, 'rgba(255,255,255,.95)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 16, 16); });
    dots.puff = sprite(256, 128, function (g) {
      [[70, 74, 58], [120, 56, 54], [172, 70, 60], [128, 84, 44]].forEach(function (c) { var r = g.createRadialGradient(c[0], c[1], 0, c[0], c[1], c[2]); r.addColorStop(0, 'rgba(255,255,255,.55)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 256, 128); });
    });
    dots.lamp = sprite(64, 64, function (g) { var r = g.createRadialGradient(32, 32, 0, 32, 32, 32); r.addColorStop(0, 'rgba(255,240,200,1)'); r.addColorStop(0.12, 'rgba(255,214,130,.9)'); r.addColorStop(0.4, 'rgba(255,176,80,.28)'); r.addColorStop(1, 'rgba(255,160,60,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); });
    // A chair and a cabin, hanging from their cable: ink with a pale rim, to be seen on snow and on trees
    dots.chair = sprite(48, 60, function (g) {
      g.lineJoin = g.lineCap = 'round';
      [['#fffcf4', 11, 9], ['#16242c', 5, 0]].forEach(function (s) { g.strokeStyle = g.fillStyle = s[0]; g.lineWidth = s[1]; g.beginPath(); g.moveTo(24, 6); g.lineTo(24, 26); g.moveTo(8, 48); g.lineTo(8, 28); g.lineTo(40, 28); g.lineTo(40, 48); g.stroke(); g.lineWidth = s[2] || 1; g.beginPath(); g.rect(8, 40, 32, 9); g.fill(); g.stroke(); });
    });
    dots.cabin = sprite(48, 60, function (g) {
      g.lineJoin = g.lineCap = 'round'; g.strokeStyle = '#fffcf4'; g.lineWidth = 9; g.beginPath(); g.moveTo(24, 6); g.lineTo(24, 22); g.stroke(); g.strokeStyle = '#16242c'; g.lineWidth = 4; g.stroke();
      g.beginPath(); g.moveTo(10, 22); g.lineTo(38, 22); g.lineTo(43, 34); g.lineTo(39, 53); g.lineTo(9, 53); g.lineTo(5, 34); g.closePath(); g.strokeStyle = '#fffcf4'; g.lineWidth = 7; g.stroke(); g.fillStyle = '#1f3a2b'; g.fill(); g.fillStyle = '#bfe0ee'; g.fillRect(11, 28, 12, 11); g.fillRect(26, 28, 12, 11);
    });
  }
  function chairs(t) {
    var size = clamp(8 + (map.getZoom() - 12) * 4.5, 8, 26), k = t / 1000;
    lines.forEach(function (L) {
      if (!L.kind) return;
      var a = L.at, n = a.length - 1, m = a[n >> 1], o = a[Math.max(0, (n >> 1) - 1)], one = L.long / n, px = Math.hypot(m.s[0] - o.s[0], m.s[1] - o.s[1]) / one || 0.01;
      var gap = 40 * Math.pow(2, Math.ceil(Math.log2(Math.max(1, size * 2.6 / px / 40)))), go = clamp(13 / px, 2, 200) * k, w = L.kind === 'chair' ? size : size * 1.35;
      function hang(d, side) {
        var i = clamp(d / one, 0, n - 0.001), j = Math.floor(i), p = a[j], q = a[j + 1], u = i - j;
        if (p.off || q.off || p.s[2] <= 0 || q.s[2] <= 0) return;
        var x = mix(p.s[0], q.s[0], u), y = mix(p.s[1], q.s[1], u), dx = q.s[0] - p.s[0], dy = q.s[1] - p.s[1], len = Math.hypot(dx, dy) || 1;
        x -= dy / len * side * size * 0.42; y += dx / len * side * size * 0.42;
        if (x > -30 && y > -30 && x < W + 30 && y < H + 30) pen.drawImage(dots[L.kind === 'chair' ? 'chair' : 'cabin'], x - w / 2, y - w * 0.1, w, w * 1.25);
      }
      if (L.kind === 'tram') { var s = go * 1.4 / L.long % 2; s = s > 1 ? 2 - s : s; hang(s * L.long, 1); hang((1 - s) * L.long, -1); return; }
      for (var d = go % gap; d < L.long; d += gap) { hang(d, 1); hang(L.long - d, -1); }
    });
  }
  function weather(t, dt) {
    var a = (X.from + 180 - map.getBearing()) * R, blow = clamp(X.wind * 2.4, 0, 150) * Math.sin(a) * (0.8 + 0.2 * Math.sin(t / 2300) + 0.15 * Math.sin(t / 710)), many = slow ? 0.6 : 1, i, p, h, r, n;
    var size = clamp(Math.sqrt(W * H / 260000), 1, 1.7);
    // clouds hang at the top of the picture, where the far hills are, and come lower with bad sight
    if (X.fog > 0.02 || X.cloud > 0.25) {
      var g = pen.createLinearGradient(0, 0, 0, H), c = X.air.join(',');
      g.addColorStop(0, 'rgba(' + c + ',' + (X.fog * 0.9).toFixed(3) + ')'); g.addColorStop(0.55, 'rgba(' + c + ',' + (X.fog * 0.42).toFixed(3) + ')'); g.addColorStop(1, 'rgba(' + c + ',' + (X.fog * 0.16).toFixed(3) + ')');
      pen.fillStyle = g; pen.fillRect(0, 0, W, H);
      n = Math.max(W, 520); pen.globalAlpha = clamp(X.cloud * 0.3 + X.fog * 0.55, 0, 0.75) * mix(0.35, 1, X.day);
      for (i = 0; i < 5; i++) {
        var w = n * (0.7 + (i * 37 % 10) / 18), x = ((i * 0.37 * n + t / 1000 * (4 + i * 1.5) * (blow < 0 ? -1 : 1)) % (n + w) + n + w) % (n + w) - w;
        pen.drawImage(dots.puff, x, H * (-0.05 + 0.1 * i * (0.45 + X.fog)), w, w * 0.4);
      }
      pen.globalAlpha = 1;
    }
    var flakes = X.snow > 0.004 ? clamp(30 + 520 * Math.pow(X.snow / 1.1, 0.62), 0, MOST) * many : 0, drops = X.rain > 0.002 ? clamp(40 + 420 * Math.pow(X.rain / 0.3, 0.6), 0, MOST) * many : 0;
    n = Math.max(flakes, drops); if (n < 1) return;
    pen.lineCap = 'round'; pen.lineWidth = 1.6 * size; pen.strokeStyle = X.day > 0.4 ? 'rgba(24,52,86,.72)' : 'rgba(200,220,245,.7)'; pen.beginPath();
    for (i = 0; i < n && i < MOST; i++) {
      p = P[i];
      h = X.level === null || !grid ? 1e5 : grid[clamp(Math.floor(p.y * GY), 0, GY - 1) * GX + clamp(Math.floor(p.x * GX), 0, GX - 1)];
      var wet = X.level !== null && h < X.level + (p.s - 1) * 300;                   // around the snow level both fall
      var v = wet ? 520 + 420 * p.z : (34 + 120 * p.z) * p.s;
      p.y += v * dt / H; p.x += ((wet ? 1.6 : 0.35 + p.z) * blow + (wet ? 0 : Math.sin(t / 900 + p.w) * (5 + 13 * p.z))) * dt / W;
      if (p.y > 1.02) { p.y -= 1.04; p.x = Math.random(); }
      if (p.x < -0.03) p.x += 1.06; else if (p.x > 1.03) p.x -= 1.06;
      if (wet) { if (i < drops) { r = 9 + 13 * p.z; pen.moveTo(p.x * W, p.y * H); pen.lineTo(p.x * W - blow * 1.6 / v * r, p.y * H - r); } continue; }
      if (i >= flakes) continue;
      r = (p.z > 0.55 ? 3.2 + 11 * (p.z - 0.55) : 1.7 + 2.9 * p.z) * size;
      pen.globalAlpha = p.z > 0.8 ? 0.8 : 1; pen.drawImage(p.z > 0.55 ? dots.near : dots.far, p.x * W - r, p.y * H - r, r * 2, r * 2);
    }
    pen.globalAlpha = 1; pen.stroke();
  }
  function draw(t, dt) {
    var to = D && D.state === 'ok' ? scene(now) : { up: 25, az: 180, level: null, snow: 0, rain: 0, wind: 0, from: 0, cloud: 0.6, fog: 0.12 }, k = X && !calm ? 1 - Math.exp(-dt * 3) : 1, c, i;
    if (!X) X = {};
    ['up', 'snow', 'rain', 'cloud', 'fog', 'wind'].forEach(function (n) { X[n] = X[n] === undefined ? to[n] : mix(X[n], to[n], k); });
    X.level = to.level; X.from = to.from; X.az = to.az;
    X.day = clamp((X.up + 6) / 12, 0, 1); c = light(X.up, X.cloud); X.air = c[2];
    var key = c.join();
    if (key !== X.key) {
      X.key = key; tint.style.backgroundColor = rgb(c[0]);
      sky.style.background = 'linear-gradient(' + rgb(c[1]) + ' 0,' + rgb(c[1], 0.93) + ' 34%,' + rgb(c[2], 0.72) + ' 66%,' + rgb(c[2], 0) + ')';
      document.body.classList.toggle('wx-night', (0.3 * c[1][0] + 0.59 * c[1][1] + 0.11 * c[1][2]) < 112);
      document.body.classList.toggle('wx-dark', X.up < -3);
    }
    pen.setTransform(dpr, 0, 0, dpr, 0, 0); pen.clearRect(0, 0, W, H); pen.imageSmoothingEnabled = true;
    if (!M) return;
    if (X.day < 0.75) {
      pen.globalAlpha = clamp((0.75 - X.day) * 1.8, 0, 1); i = clamp(20 + (map.getZoom() - 12) * 14, 18, 80);
      lamps.forEach(function (a) { if (!a.off && a.s && a.s[2] > 0) pen.drawImage(dots.lamp, a.s[0] - i / 2, a.s[1] - i / 2, i, i); });
      pen.globalAlpha = 1;
    }
    chairs(t); weather(t, dt); shadows();
  }
  // The slopes are lit from where the sun is. That makes the map draw itself again, so only when the sun has moved on a good way.
  var lit = { az: -99, up: 0, t: 0 };
  function shadows(force) {
    if (!map.getLayer('shade')) return;
    var night = X.up < -4, az = night ? 335 : Math.round(X.az / 10) * 10, up = night ? -9 : Math.round(clamp(X.up, 0, 40) / 8) * 8, grey = Math.round(X.cloud * 3);
    if (!force && (performance.now() - lit.t < 1400 || az === lit.az && up === lit.up && grey === lit.grey)) return;
    lit = { az: az, up: up, grey: grey, t: performance.now() };
    map.setPaintProperty('shade', 'hillshade-illumination-direction', az);
    map.setPaintProperty('shade', 'hillshade-exaggeration', night ? 0.42 : mix(0.68, 0.45, up / 40) * mix(1, 0.72, grey / 3));
  }

  /* ---------- the clock: 30 pictures a second are enough */
  var on = false, playing = false, asleep = false, frame = 0, last = 0, touched = 0, clock = 0;
  function loop(t) {
    frame = 0;
    if (!on || document.hidden || asleep) return;
    frame = requestAnimationFrame(loop);
    if (t - last < 31) return;
    var dt = Math.min(0.1, (t - last) / 1000), a = performance.now(); last = t; clock += dt * 1000;
    if (t - touched > REST) { asleep = true; play(false); say('Resting to save your battery. Touch the picture to go on.'); return; }
    if (playing && !drag) { now += dt * 1000 / DAY * (list[day].to - list[day].from); if (now >= list[day].to) { now = list[day].to - 1; play(false); } tick(); }
    draw(clock, dt); frames++;
    cost = mix(cost, performance.now() - a, 0.05);
    if (cost > 17 && !slow && frames > 60) { slow = true; look(true); }          // a slow phone: fewer flakes, a plainer picture
  }
  function run() { touched = performance.now(); if (asleep) { asleep = false; say(''); } if (on && !calm && !frame && !document.hidden) { last = performance.now(); frame = requestAnimationFrame(loop); } else if (on && calm) draw(0, 0); }
  function play(yes) { playing = !!yes && !calm && D && D.state === 'ok'; var b = $('wx-play'); b.setAttribute('aria-label', playing ? 'Pause' : 'Play the day'); b.classList.toggle('is-on', playing); }
  function say(t) { $('wx-say').textContent = t; $('wx-say').hidden = !t; }

  /* ---------- the panel */
  var drag = false, told1 = '', hour = 0;
  function days() {
    var ul = $('wx-days'); ul.textContent = '';
    list.forEach(function (d, i) {
      var s = total(d), b = el('button', 'wx-day', '', ul); b.type = 'button';
      el('b', '', i ? told(d.from + 12 * HOUR, { weekday: 'short' }) + ' ' + told(d.from + 12 * HOUR, { day: 'numeric' }) : 'Today', b);
      el('span', s.sum >= 0.1 ? 'much' : '', s.part === s.n ? 'no amount' : s.part && s.sum < 0.1 ? 'partly known' : inches(s.sum) + (s.part ? ' or more' : '') + (i ? '' : ' to come'), b);
      b.setAttribute('aria-label', told(d.from + 12 * HOUR, { weekday: 'long', month: 'long', day: 'numeric' }) + ', ' + (s.part === s.n ? 'no snow amount in the forecast' : inches(s.sum) + ' of snow in the forecast' + (i ? '' : ' from now on') + (s.part ? ', for a part of the day only' : '')));
      b.setAttribute('aria-pressed', String(i === day));
      b.addEventListener('click', function () { choose(i, i ? d.from + 6 * HOUR : Math.min(Date.now(), d.to - 1)); if (!calm) play(true); });
    });
  }
  function choose(i, t) {
    day = i; now = t;
    Array.prototype.forEach.call($('wx-days').children, function (b, n) { b.setAttribute('aria-pressed', String(n === i)); if (n === i) b.parentNode.scrollLeft = b.offsetLeft - b.parentNode.clientWidth / 2 + b.offsetWidth / 2; });
    bars(); tick(true);
  }
  function bars() {                                           // each hour of the day: how much falls, measured hours apart, hours with no amount hatched
    var d = list[day], n = Math.round((d.to - d.from) / HOUR), NS = 'http://www.w3.org/2000/svg', svg = $('wx-bars'), stops = [], i, t, f, h;
    svg.textContent = ''; svg.setAttribute('viewBox', '0 0 ' + n * 10 + ' 36');
    function rect(x, y, w, h, cls) { var r = document.createElementNS(NS, 'rect'); r.setAttribute('x', x); r.setAttribute('y', y); r.setAttribute('width', w); r.setAttribute('height', h); r.setAttribute('class', cls); svg.appendChild(r); }
    var most = 0.5; list.forEach(function (d) { for (t = d.from; t < d.to; t += HOUR) most = Math.max(most, fall(here(), t).snow || 0); });
    for (i = 0; i < n; i++) {
      t = d.from + i * HOUR; f = fall(here(), t);
      if (passed(t)) { rect(i * 10, 33, 10, 3, measured(t) ? 'past' : 'none'); continue; }
      if (f.snow === null || !f.snow && f.wet === null) { rect(i * 10, 33, 10, 3, 'none'); continue; }
      h = f.snow > 0 ? 3 + 31 * Math.sqrt(f.snow / most) : 0;
      if (h) rect(i * 10 + 1, 36 - h, 8, h, 'snow'); else if (f.wet > 0.004) { h = 3 + 31 * Math.min(1, Math.sqrt(f.wet / 0.3)); rect(i * 10 + 1, 36 - h, 8, h, 'rain'); } else rect(i * 10 + 4, 34, 2, 2, 'dry');
    }
    for (i = 0; i <= 24; i++) stops.push(rgb(light(sun(d.from + (d.to - d.from) * i / 24, D.ends.top.at[1], D.ends.top.at[0]).up, 0)[1]) + ' ' + (i / 24 * 100).toFixed(1) + '%');
    $('wx-strip').style.background = 'linear-gradient(90deg,' + stops.join() + ')';
    var hrs = $('wx-hours'); hrs.textContent = '';
    for (i = 0; i <= n; i++) {                                 // by the clock: on the days it changes, noon is not in the middle
      var c = i === n ? 24 : +told(d.from + i * HOUR, { hour: '2-digit', hourCycle: 'h23' });
      if (c % 6 === 0) el('span', '', { 0: '12 AM', 6: '6 AM', 12: 'Noon', 18: '6 PM', 24: '12 AM' }[c], hrs).style.left = i / n * 100 + '%';
    }
    $('wx-time').max = n * 60;
  }
  function way(a) { return ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'][Math.round(a / 45) % 8]; }
  function mph(v) { return Math.round(v / 1.609344); }
  function tick(force) {
    if (!D || D.state !== 'ok') return;
    var real = Math.floor(Date.now() / HOUR), at0 = $('wx-days').scrollLeft;
    if (real !== hour) {                                      // an hour is over: what is still to come today is less. A new day: a new forecast
      if (hour && Date.now() >= list[0].to) { hour = 0; load(); return; }
      hour = real; days(); $('wx-days').scrollLeft = at0; bars(); force = true;
    }
    var d = list[day], u = (now - d.from) / (d.to - d.from), step = Math.floor((now - d.from) / 600000), key = day + ':' + step + spot, h = now - now % HOUR, c = here(), f = fall(c, h), over = passed(h), m = over && measured(h);
    $('wx-knob').style.left = (u * 100).toFixed(2) + '%';
    if (key === told1 && !force) return;
    told1 = key;
    var s = sun(now, D.ends.top.at[1], D.ends.top.at[0]), k, main, more, sub, wind = val(c.wind, h), gust = val(c.gust, h), from = val(c.from, h);
    $('wx-knob').classList.toggle('moon', s.up < -0.8);
    $('wx-clock').textContent = told(d.from + step * 600000, d.to - d.from === 24 * HOUR ? { hour: 'numeric', minute: '2-digit' } : { hour: 'numeric', minute: '2-digit', timeZoneName: 'short' });
    if (over) {                                               // no forecast for hours that are gone: only a measurement counts
      k = m ? m.temp : null;
      main = m ? Math.round(m.depth) + ' in deep' : 'Not measured';
      more = m ? (m.rise === null ? '' : m.rise >= 1 ? 'Up ' + Math.round(m.rise) + ' in in 3 hours' : m.rise <= -1 ? 'Down ' + Math.round(-m.rise) + ' in in 3 hours' : 'No change in 3 hours') : '';
      sub = m ? 'Measured, USDA station' : !document.querySelector('[data-snotel]') ? 'Over. No snow station near here.' : D.station || D.lost ? 'Over. No reading from the snow station.' : 'Over. Asking the snow station…';
    } else {
      k = val(c.temp, h); if (k !== null) k = k * 1.8 + 32;
      var chance = val(c.chance, h), wet = f.wet || 0, warm = val(c.level, h) !== null && c.up ? val(c.level, h) > c.up : k > 34;
      main = f.snow === 0 && f.wet === null ? 'No snow, rain not known' : f.snow === null ? (wet > 0.004 && !warm ? 'Snow, no amount' : wet > 0.004 ? 'Rain ' + wet.toFixed(2) + ' in an hour' : 'Snow: no amount yet') : f.snow > 0 ? f.snow < 0.1 ? 'Snow under 0.1 in' : 'Snow ' + f.snow.toFixed(1) + ' in an hour' : wet > 0.004 ? (warm ? (wet < 0.01 ? 'A little rain' : 'Rain ' + wet.toFixed(2) + ' in an hour') : 'A trace of snow') : chance >= 25 ? 'Little or nothing' : 'Dry';
      more = chance === null ? '' : 'Chance ' + Math.round(chance) + '%';
      sub = 'Forecast' + (f.snow > 0 && f.span > 1 ? ', by ' + f.span + '-hour amounts (' + inches(f.all) + ')' : '');
    }
    $('wx-temp').textContent = k === null ? '' : Math.round(k) + '°';
    $('wx-temp').setAttribute('aria-label', k === null ? 'No temperature for this hour' : Math.round(k) + ' degrees Fahrenheit');
    $('wx-main').textContent = main; $('wx-more').textContent = more;
    $('wx-wind').textContent = over ? '' : wind === null ? 'Wind: not known' : mph(wind) < 3 ? 'Almost no wind' : (from === null ? 'Wind ' : 'Wind ' + way(from) + ' ') + mph(wind) + ' mph' + (gust && mph(gust) > mph(wind) + 4 ? ', gusts ' + mph(gust) : '');
    $('wx-sub').textContent = sub;
    document.body.classList.toggle('wx-past', over);
    var q = total(d);
    $('wx-day').textContent = q.part === q.n ? (day ? 'No snow amount for this day' : 'Today is almost over') : (day ? told(d.from + 12 * HOUR, { weekday: 'long' }) + ': ' : 'Rest of today: ') + inches(q.sum) + ' of snow' + (q.part ? ', part of the day not known' : '');
    var r = $('wx-time'); r.value = Math.round((now - d.from) / 60000);
    r.setAttribute('aria-valuetext', $('wx-clock').textContent + ', ' + $('wx-temp').getAttribute('aria-label') + ', ' + main + (over ? ', measured' : ', forecast'));
    if (calm && on) draw(0, 0);
  }
  function height(c) { return c && typeof c.up === 'number' ? (Math.round(c.up * 3.28084 / 50) * 50).toLocaleString('en-US') + ' ft' : ''; }
  function show() {                                           // waiting, failed or there: a failure must never look like fine weather
    var ok = D.state === 'ok', wait = D.state === 'wait', off = navigator.onLine === false;
    document.body.classList.toggle('wx-none', !ok);
    $('wx-fail').hidden = ok; $('wx-body').hidden = !ok; $('wx-again').hidden = wait || D.state === 'none';
    $('wx-spots').hidden = !ok || !D.base;
    if (!ok) {
      $('wx-temp').textContent = ''; $('wx-temp').setAttribute('aria-label', 'No temperature'); $('wx-main').textContent = $('wx-more').textContent = $('wx-wind').textContent = ''; $('wx-for').textContent = '';
      $('wx-fail-1').textContent = wait ? 'Getting the forecast…' : D.state === 'none' ? 'The National Weather Service has no forecast for this place.' : off ? 'No signal, so no forecast.' : 'The forecast did not load.';
      $('wx-fail-2').textContent = (wait ? 'From the National Weather Service.' : 'The picture shows no weather now. That does not mean it is clear or dry up there.') + (D.station ? ' Measured: ' + D.station.main + '. ' + D.station.more + ' (USDA).' : '');
      return;
    }
    var c = here(), old = (Date.now() - c.made) / HOUR;
    $('wx-for').textContent = D.one || !D.base ? 'Forecast for ' + (height(c) || 'the top') : 'Forecast for ' + height(c);
    $('wx-src').textContent = 'National Weather Service, ' + (isFinite(c.made) ? 'made ' + told(c.made, { weekday: 'short' }) + ' ' + told(c.made, { hour: 'numeric', minute: '2-digit', timeZoneName: 'short' }) : 'time not given') + (old > 12 ? '. This forecast is ' + Math.round(old) + ' hours old.' : '');
    ['top', 'base'].forEach(function (k) { $('wx-at-' + k).setAttribute('aria-pressed', String(k === (here() === D.top ? 'top' : 'base'))); });
    about();
  }
  function about() {
    var n = $('wx-list'); n.textContent = '';
    function li(t) { el('li', '', t, n); }
    li('Forecast: National Weather Service, for squares of about 1.5 miles. ' + (D.one ? 'The top and the bottom of the ski area lie in one square, so there is one forecast.' : D.base ? 'Top: the square of the highest lift, forecast for ' + height(D.top) + '. Base: the square of the lowest lift, for ' + height(D.base) + '. The real top is at ' + D.ends.top.ft.toLocaleString('en-US') + ' ft, the lowest lift at ' + D.ends.base.ft.toLocaleString('en-US') + ' ft.' : D.late ? 'This is the forecast for the top. The one for the base is on its way.' : 'Only the forecast for the top loaded, not the one for the base.'));
    li('Snow comes as an amount for several hours, often 6. It is spread evenly over them here. In truth it comes in bursts.');
    li('“To come” counts the rest of today only. Hours that are over show no forecast. ' + (D.station ? 'They show what the USDA snow station measured (' + D.place + '): depth and temperature. Wind blows snow about, so the depth can go up or down by itself.' : document.querySelector('[data-snotel]') ? (D.lost ? 'The snow station did not answer.' : 'The snow station has not answered yet.') : 'There is no snow station near enough to show them.'));
    li('Snow falls in the picture where the ground is above the forecast snow level, rain below it.');
    li('The light follows the sun, worked out on this device. Shade from the hills is not exact.');
    li('Only decoration: the chairs, the lights, the clouds and the white ground. They do not show which lifts run or where snow lies.');
    li('Times are ' + (told(now || Date.now(), { timeZoneName: 'long' }).split(', ')[1] || 'local time') + '.');
  }

  /* ---------- on and off */
  var kept = null, name = '', moved = false;                  // moved: by the visitor, so the view is theirs
  function build() {
    name = (document.querySelector('.top h1 span') || {}).textContent || 'Ski map';
    var a = document.querySelector('#run a.btn[target]') || document.querySelector('#lists a.btn:not(.pdf)[target]') || document.querySelector('#pane-places a[href^="http"]'), avy = go.getAttribute('data-avalanche') || 'https://avalanche.org/';
    var t = el('section', '', '', $('stage')); t.id = 'wx-top'; t.setAttribute('aria-label', 'Weather at ' + name);
    t.innerHTML = '<div class="wx-left"><button id="wx-exit" type="button" aria-label="Exit weather, back to the ski map"><svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2l12 12M14 2L2 14" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg><b>Exit<i> weather</i></b></button><h2></h2><p id="wx-for"></p></div>' +
      '<div class="wx-right"><p id="wx-temp"></p><p id="wx-main"></p><p id="wx-more"></p><p id="wx-wind"></p></div>';
    t.querySelector('h2').textContent = name;
    var p = el('section', ''); p.id = 'wx-panel'; p.setAttribute('aria-label', 'Day and hour'); document.body.insertBefore(p, $('bar'));
    p.innerHTML = '<div id="wx-fail"><p id="wx-fail-1" role="status"></p><p id="wx-fail-2"></p><button id="wx-again" class="btn main" type="button" hidden>Try again</button></div>' +
      '<div id="wx-body" hidden><div id="wx-days" role="group" aria-label="Day"></div><div class="wx-row"><div class="wx-when"><p id="wx-clock"></p><p id="wx-sub"></p></div><div id="wx-spots" class="seg" role="group" aria-label="Forecast for" hidden><button id="wx-at-top" type="button">Top</button><button id="wx-at-base" type="button">Base</button></div><button id="wx-prev" class="wx-step" type="button" aria-label="One hour back">‹</button><button id="wx-next" class="wx-step" type="button" aria-label="One hour on">›</button>' +
      '<button id="wx-play" type="button"><svg viewBox="0 0 24 24" aria-hidden="true"><path class="go" d="M8 5l11 7-11 7z"/><path class="stop" d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg></button></div>' +
      '<div id="wx-slide"><svg id="wx-bars" preserveAspectRatio="none" aria-hidden="true"></svg><div id="wx-strip"><i id="wx-knob"></i></div><div id="wx-hours" aria-hidden="true"></div><input id="wx-time" type="range" min="0" max="1440" step="10" aria-label="Hour of the day"></div>' +
      '<p id="wx-day"></p><p id="wx-src"></p></div>' +
      '<div class="wx-links"><a id="wx-open" target="_blank" rel="noopener">Lifts open today ↗</a><a id="wx-avy" target="_blank" rel="noopener">Avalanches ↗</a><button id="wx-info" type="button" aria-expanded="false" aria-controls="wx-about">About this</button></div>' +
      '<p class="wx-warn">Unofficial. A weather forecast, not an avalanche or safety forecast. Follow ski patrol, ropes and signs.</p>' +
      '<div id="wx-about" hidden><button class="close" type="button" aria-label="Close">×</button><h2>What you see</h2><ul id="wx-list"></ul><p><a href="https://www.weather.gov/" target="_blank" rel="noopener">National Weather Service</a> · <a href="https://www.nrcs.usda.gov/wps/portal/wcc/home/" target="_blank" rel="noopener">USDA snow stations</a> · <a id="wx-full" target="_blank" rel="noopener">Full forecast and warnings</a></p></div>';
    if (a) $('wx-open').href = a.href; else $('wx-open').hidden = true;
    $('wx-avy').href = avy;
    tint = el('div', 'wx-tint', '', box); sky = el('div', 'wx-sky', '', box); art = el('canvas', 'wx-art', '', box); pen = art.getContext('2d'); el('div', '', '', box).id = 'wx-names'; el('p', '', '', $('stage')).id = 'wx-say'; $('wx-say').setAttribute('role', 'status'); $('wx-say').hidden = true;
    sprites();
    $('wx-exit').addEventListener('click', close);
    $('wx-again').addEventListener('click', load);
    $('wx-play').addEventListener('click', function () { if (!playing && now >= list[day].to - 60000) now = day ? list[day].from : Math.min(Date.now(), list[0].to - HOUR); play(!playing); run(); });
    [['wx-prev', -1], ['wx-next', 1]].forEach(function (b) { $(b[0]).addEventListener('click', function () { move(now - now % HOUR + b[1] * HOUR); }); });
    [['wx-at-top', 'top'], ['wx-at-base', 'base']].forEach(function (b) { $(b[0]).addEventListener('click', function () { spot = b[1]; show(); days(); bars(); tick(true); }); });
    $('wx-info').addEventListener('click', function () { more($('wx-about').hidden); });
    $('wx-about').querySelector('.close').addEventListener('click', function () { more(false); });
    var s = $('wx-slide');
    function to(e) { var r = $('wx-strip').getBoundingClientRect(), d = list[day]; move(d.from + clamp((e.clientX - r.left) / r.width, 0, 0.9999) * (d.to - d.from)); }
    s.addEventListener('pointerdown', function (e) { if (e.button) return; drag = true; try { s.setPointerCapture(e.pointerId); } catch (x) { /* a pointer that is gone */ } to(e); });
    s.addEventListener('pointermove', function (e) { if (drag) to(e); });
    ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(function (k) { s.addEventListener(k, function () { drag = false; }); });
    $('wx-time').addEventListener('input', function () { play(false); move(list[day].from + this.value * 60000); });
  }
  function more(yes) { $('wx-about').hidden = !yes; $('wx-info').setAttribute('aria-expanded', String(yes)); (yes ? $('wx-about').querySelector('.close') : $('wx-info')).focus(); }
  function move(t) { var d = list[day]; now = clamp(t, d.from, d.to - 1); if (calm) now -= now % HOUR; tick(); run(); }
  var AWAY = ['run-arrows', 'lift-arrows', 'area-names', 'run-names', 'lift-names', 'lift-signs', 'ends', 'peaks', 'places', 'topo', 'contours', 'contours-major', 'roads-case', 'roads', 'buildings', 'contour-names'];
  function paint(l, k, v) { if (!map.getLayer(l)) return; if (kept.paint[l + ' ' + k] === undefined) kept.paint[l + ' ' + k] = [l, k, map.getPaintProperty(l, k)]; map.setPaintProperty(l, k, v); }
  function winter() {                                         // white ground, when a station has measured snow, or in the winter months where none stands
    if (!on || !kept) return;
    var month = new Date().getMonth(), white = D && D.station ? D.station.depth >= 4 : month > 9 || month < 4;
    ['photo', 'far'].forEach(function (l) { paint(l, 'raster-saturation', white ? -0.8 : -0.1); paint(l, 'raster-brightness-min', white ? 0.36 : 0.05); paint(l, 'raster-contrast', white ? 0.12 : 0); });
    if (map.getLayer('wx-white')) map.setPaintProperty('wx-white', 'background-opacity', white ? 0.3 : 0);
  }
  function still() { if (on) { look(true); run(); } }
  function moving(e) { if (e && e.originalEvent) moved = true; if (on) look(false); }
  function hidePage() { if (!document.hidden && on) { if (Date.now() - D.got > HOUR) load(); run(); } }
  function keys(e) { if (e.key === 'Escape') { e.stopPropagation(); if (!$('wx-about').hidden) more(false); else close(); } }
  function noTap(e) { if (on && !e.target.closest('.maplibregl-ctrl')) e.stopPropagation(); }          // a tap turns the map, it opens no run
  function open() {
    if (on) return;
    if (!cables || !cables.spans()) return;
    calm = matchMedia('(prefers-reduced-motion: reduce)').matches; document.body.classList.toggle('wx-calm', calm);
    if (!art) build();
    var c = map.getCenter();
    kept = { hide: [], paint: {}, view: { center: [c.lng, c.lat], zoom: map.getZoom(), pitch: map.getPitch(), bearing: map.getBearing() }, flat: !map.getTerrain() };
    if (kept.flat) { $('go-3d').click(); if (!map.getTerrain()) return; }
    on = true; X = null; slow = false; cost = frames = 0; spot = 'top'; told1 = '';
    var b = box.querySelector('.maplibregl-popup-close-button'); if (b) b.click();
    AWAY.forEach(function (l) { if (map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== 'none') { kept.hide.push(l); map.setLayoutProperty(l, 'visibility', 'none'); } });
    ['photo', 'far'].forEach(function (l) { if (map.getLayoutProperty(l, 'visibility') === 'none') { map.setLayoutProperty(l, 'visibility', 'visible'); (kept.gone = kept.gone || []).push(l); } });
    if (!map.getLayer('wx-white')) map.addLayer({ id: 'wx-white', type: 'background', paint: { 'background-color': '#f4f8fc', 'background-opacity': 0 } }, map.getLayer('shade') ? 'shade' : undefined);
    paint('shade', 'hillshade-illumination-direction', 335); paint('shade', 'hillshade-exaggeration', 0.5); paint('shade', 'hillshade-shadow-color', '#1a2f4a'); lit.t = 0; lit.az = -99;
    kept.box = map.getMaxBounds();                            // a little more room to move: the numbers and the panel lie over the picture
    if (kept.box) { var s = kept.box.getSouthWest(), n = kept.box.getNorthEast(); map.setMaxBounds([[s.lng - 0.05, s.lat - 0.04], [n.lng + 0.05, n.lat + 0.04]]); }
    cables.bare(true);
    document.body.classList.add('wx-on');
    origin = maplibregl.MercatorCoordinate.fromLngLat(lifts[0].geometry.coordinates[0].slice(0, 2), 0); unit = origin.meterInMercatorCoordinateUnits();
    if (!lamps.length) window.SkiWeather.places().then(function (f) { lamps = f.map(function (q) { return q.geometry.coordinates; }).concat(lifts.map(function (q) { return q.geometry.coordinates[0]; })).map(function (q) { var x = flat(q); return { p: [x[0], x[1], floor(x[0], x[1]) + 8] }; }); if (on) still(); }).catch(function () { /* no lights, then */ });
    $('wx-full').href = 'https://forecast.weather.gov/MapClick.php?lat=' + ends().top.at[1].toFixed(3) + '&lon=' + ends().top.at[0].toFixed(3);
    map.on('move', moving); map.on('moveend', still); map.on('resize', still);
    document.addEventListener('visibilitychange', hidePage); document.addEventListener('keydown', keys, true); box.addEventListener('click', noTap, true);
    ['pointerdown', 'keydown'].forEach(function (k) { document.addEventListener(k, run); });
    moved = false; load(); winter(); fit(); run();
    $('wx-exit').focus({ preventScroll: true });
  }
  function fit() { if (!on) return; map.resize(); if (!moved) whole(); look(true); }
  // The home view of js/explore.js, then moved and zoomed until the lifts lie under the big numbers and over the panel
  function whole() {
    var ease = map.easeTo, v = null, t, i, n = kept.box, sw = n && maplibregl.MercatorCoordinate.fromLngLat(n.getSouthWest()), ne = n && maplibregl.MercatorCoordinate.fromLngLat(n.getNorthEast());
    map.easeTo = function (to) { v = to; return map; };
    try { $('home').click(); } finally { delete map.easeTo; if (map.easeTo !== ease) map.easeTo = ease; }
    if (!v) return;
    W = box.clientWidth; H = box.clientHeight;
    var pts = [], high = Math.min(H * 0.42, $('wx-top').querySelector('.wx-left').getBoundingClientRect().bottom + 14), low = H - 38, side = W > 700 ? 60 : 24, left = innerWidth > 900 && W === innerWidth ? $('wx-panel').getBoundingClientRect().right + 40 : side;
    cables.spans().forEach(function (L) { L.pts.forEach(function (p) { pts.push(p); }); });
    t = map.transform.clone(); t.lngRange = t.latRange = null; t.pitch = v.pitch; t.bearing = v.bearing; t.zoom = v.zoom; t.center = maplibregl.LngLat.convert(v.center);
    for (i = 0; i < 9; i++) {
      t.elevation = ground(t.center); camera(t);
      var b = pts.map(put).reduce(function (a, q) { return [Math.min(a[0], q[0]), Math.min(a[1], q[1]), Math.max(a[2], q[0]), Math.max(a[3], q[1])]; }, [1e9, 1e9, -1e9, -1e9]);
      t.zoom = clamp(t.zoom + clamp(Math.log2(Math.min((W - left - side) / (b[2] - b[0]), (low - high) / (b[3] - b[1]))), -0.5, 0.5), map.getMinZoom(), 15.5);
      var a = -t.angle, k = t.worldSize, x = ((b[0] + b[2]) / 2 - (left + W - side) / 2) / k, y = ((b[1] + b[3]) / 2 - (high + low) / 2) / k / Math.cos(t._pitch), m = maplibregl.MercatorCoordinate.fromLngLat(t.center), cx = m.x + x * Math.cos(a) - y * Math.sin(a), cy = m.y + x * Math.sin(a) + y * Math.cos(a);
      if (n) { cx = clamp(cx, sw.x, ne.x); cy = clamp(cy, ne.y, sw.y); }
      t.center = new maplibregl.MercatorCoordinate(cx, cy, 0).toLngLat();
    }
    map.jumpTo({ center: t.center, zoom: t.zoom, pitch: v.pitch, bearing: v.bearing });
  }
  function close() {
    if (!on) return;
    on = false; job++; asked.forEach(function (a) { a.abort(); }); asked = []; play(false); cancelAnimationFrame(frame); frame = 0; drag = asleep = false; say(''); $('wx-about').hidden = true; $('wx-info').setAttribute('aria-expanded', 'false');
    map.off('move', moving); map.off('moveend', still); map.off('resize', still);
    document.removeEventListener('visibilitychange', hidePage); document.removeEventListener('keydown', keys, true); box.removeEventListener('click', noTap, true);
    ['pointerdown', 'keydown'].forEach(function (k) { document.removeEventListener(k, run); });
    kept.hide.forEach(function (l) { map.setLayoutProperty(l, 'visibility', 'visible'); });
    (kept.gone || []).forEach(function (l) { map.setLayoutProperty(l, 'visibility', 'none'); });
    Object.keys(kept.paint).forEach(function (k) { var p = kept.paint[k]; map.setPaintProperty(p[0], p[1], p[2]); });
    if (map.getLayer('wx-white')) map.removeLayer('wx-white');
    cables.bare(false);
    document.body.classList.remove('wx-on', 'wx-night', 'wx-dark', 'wx-past', 'wx-none');
    art.width = art.height = 0; W = 0;                        // gives the picture's memory back
    map.resize(); map.stop(); if (kept.box) map.setMaxBounds(kept.box);
    if (kept.flat) { $('go-3d').click(); map.stop(); }
    map.jumpTo(kept.view);
    go.focus({ preventScroll: true });
  }
  window.SkiWeather = {
    places: function () { return fetch(box.dataset.base + 'data/places.geojson').then(function (r) { return r.json(); }).then(function (g) { return g.features.filter(function (f) { return f.geometry.type === 'Point'; }); }); },
    stats: function () { return { frames: frames, cost: cost, slow: slow, running: !!frame, now: now, day: day, look: X }; },          // for tests
    at: function (i, h) { play(false); choose(i, list[i].from + h * HOUR); X = null; run(); }
  };
  go.addEventListener('click', open);
})();
