/* Lifts in the 3D view: cables in the air, not lines painted on the ground. tools/import_ski.py copies this into ski/app/js/.
   A lift hangs in straight spans from tower to tower. Where OpenStreetMap has the real towers (properties.towers, put there by
   tools/import_ski.py) the cable hangs from those, and they are drawn. Elsewhere a tower is put only where the ground would otherwise touch the cable.
   At both ends stands a station the cable runs into, unless a mapped building is already there (properties.housed). Its place and direction are the
   lift's own; its shape is a usual one for that kind of lift, because nobody mapped it.
   The line is as wide on screen near as far, and a chair with its riders hangs on it again and again. */
(function () {
  'use strict';
  var LINE = 4, EDGE = 1.5;                       // pixels: the red line, and the white on each side of it
  var SPACE = 170;                                // pixels between two chairs of one lift
  function shader(gl, type, text) { var s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); return s; }

  // o: map, lifts (features), ground (a place on the map to metres, as drawn), color, signs (address of the pictures)
  window.SkiCable = function (o) {
    var map = o.map, gl, prog, buf, tex, at, unit, M = new Float64Array(16), W = 1, H = 1, on = false, u = {};
    var bare = false;                             // no chairs: js/weather.js draws its own
    var rows = {}, sheetW = 512, sheetH = 0, verts = [], shown = [], asked = null;

    function plan(f) {                            // the lift seen from above, without the small kinks of a hand-drawn line
      var c = f.geometry.coordinates.map(function (p) { var m = maplibregl.MercatorCoordinate.fromLngLat([p[0], p[1]], 0); return [(m.x - at.x) / unit, (m.y - at.y) / unit]; });
      return (function thin(a, b) {
        var dx = c[b][0] - c[a][0], dy = c[b][1] - c[a][1], len = Math.hypot(dx, dy) || 1, far = 0, k = 0, i, d;
        for (i = a + 1; i < b; i++) { d = Math.abs((c[i][0] - c[a][0]) * dy - (c[i][1] - c[a][1]) * dx) / len; if (d > far) { far = d; k = i; } }
        return far > 10 ? thin(a, k).slice(0, -1).concat(thin(k, b)) : [c[a], c[b]];
      })(0, c.length - 1);
    }
    function flat(p) { var m = maplibregl.MercatorCoordinate.fromLngLat([p[0], p[1]], 0); return [(m.x - at.x) / unit, (m.y - at.y) / unit]; }
    function floor(x, y) { return o.ground(new maplibregl.MercatorCoordinate(at.x + x * unit, at.y + y * unit, 0).toLngLat()); }
    // From the real towers. How tall each one is, nobody mapped: the usual height (11 m and 7.5 m, times 1.5 as the hills are drawn), and more where the ground between two would come too close.
    function real(f) {
      var g = f.geometry.coordinates, chair = f.properties.seats, clear = chair ? 16 : 11, d = 0, i, k, pass, pts, low = [];
      pts = [g[0]].concat(f.properties.towers, [g[g.length - 1]]).map(function (p, n, all) {
        var q = flat(p), z = floor(q[0], q[1]);
        return [q[0], q[1], z + (n && n < all.length - 1 ? clear : clear * 0.45), 0, z];
      });
      for (i = 1; i < pts.length; i++) {
        var a = pts[i - 1], b = pts[i], len = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(len / 10);
        for (k = 1; k < n; k++) low.push([i, k / n, floor(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) + clear * 0.55]);
        b[3] = d += len;
      }
      for (pass = 0; pass < 6; pass++) low.forEach(function (s) {
        var a = pts[s[0] - 1], b = pts[s[0]], t = s[1], miss = s[2] - (a[2] + (b[2] - a[2]) * t), ends = [s[0] > 1 ? 1 - t : 0, s[0] < pts.length - 1 ? t : 0];
        if (miss <= 0.05 || (ends[0] ? 0 : t < 0.12) || (ends[1] ? 0 : 1 - t < 0.12)) return;      // beside a station the cable comes down: a bump there must not make the next tower a giant
        var by = miss / (ends[0] * ends[0] + ends[1] * ends[1]);
        a[2] = Math.max(a[2], Math.min(a[4] + 45, a[2] + by * ends[0])); b[2] = Math.max(b[2], Math.min(b[4] + 45, b[2] + by * ends[1]));
      });
      return { f: f, pts: pts, towers: pts.slice(1, -1), chair: chair && rows[chair] ? chair : 0 };
    }
    function hang(f) {
      if (f.properties.towers) return real(f);
      var p = plan(f), chair = f.properties.seats, clear = chair ? 11 : 1.5, pts = [], d = 0, i, k, n, len, x, y, z, hull = [];
      for (i = 1; i < p.length; i++) {
        len = Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); n = Math.max(1, Math.ceil(len / 12));
        for (k = i > 1 ? 1 : 0; k <= n; k++) {
          x = p[i - 1][0] + (p[i][0] - p[i - 1][0]) * k / n; y = p[i - 1][1] + (p[i][1] - p[i - 1][1]) * k / n;
          z = o.ground(new maplibregl.MercatorCoordinate(at.x + x * unit, at.y + y * unit, 0).toLngLat());
          pts.push([x, y, z + clear, d + len * k / n]);
        }
        d += len;
      }
      pts[0][2] -= clear * 0.55; pts[pts.length - 1][2] -= clear * 0.55;          // down to the station at both ends
      pts.forEach(function (q) {                  // a string pulled tight over the towers
        while (hull.length > 1) {
          var a = hull[hull.length - 2], b = hull[hull.length - 1];
          if ((b[2] - a[2]) * (q[3] - a[3]) <= (q[2] - a[2]) * (b[3] - a[3]) + 0.8 * (q[3] - a[3])) hull.pop(); else break;
        }
        hull.push(q);
      });
      // Few towers, long spans: leave one out when the cable still clears the ground without it.
      for (i = 1; i < hull.length - 1;) {
        var A = hull[i - 1], B = hull[i + 1], free = pts.every(function (q) {
          return q[3] <= A[3] || q[3] >= B[3] || A[2] + (B[2] - A[2]) * (q[3] - A[3]) / (B[3] - A[3]) > q[2] - clear * 0.7;
        });
        if (free) { hull.splice(i, 1); if (i > 1) i--; } else i++;
      }
      return { f: f, pts: hull, chair: chair && rows[chair] ? chair : 0 };
    }

    // Length, width and height in metres. The cable comes in at the middle of the housing.
    function kind(f) {
      var t = f.properties.type || '', n = f.properties.seats;
      if (/carpet/i.test(t)) return null;                                   // a moving carpet lies on the snow
      if (/gondola|tram/i.test(t)) return { long: 26, wide: 12, tall: 7, hall: true };
      if (n) return /high-speed/i.test(t) || n >= 8 ? { long: 21, wide: 7.5, tall: 5 } : { long: 12, wide: 5.6, tall: 3.6, open: true };
      return { long: 5.5, wide: 3.2, tall: 2.6, open: true };                             // rope tows, platters, T-bars
    }
    function stations() {
      var out = [];
      lifts.forEach(function (L) {
        var k = kind(L.f), P = L.pts, had = L.f.properties.housed || [];
        if (!k) return;
        var small = Math.max(0.5, Math.min(1, P[P.length - 1][3] / (k.long * 3)));      // a short lift gets a smaller station
        k.long *= small; k.wide *= small; k.tall *= small;
        if (P[P.length - 1][3] < k.long * 2.4) return;
        [[P[0], P[1]], [P[P.length - 1], P[P.length - 2]]].forEach(function (e, end) {
          if (had[end]) return;
          L.cut = L.cut || [0, 0]; L.cut[end] = k.long - k.wide / 2 - 1;            // the drawn cable starts at the mouth of the station
          var a = e[0], len = Math.hypot(e[1][0] - a[0], e[1][1] - a[1]) || 1, ux = (e[1][0] - a[0]) / len, uy = (e[1][1] - a[1]) / len, back = k.wide / 2, z;
          // on a slope the station stands high enough that its inner end is clear of the snow, and the cable with it
          a[2] = Math.max(a[2], floor(a[0] + ux * (k.long - back), a[1] + uy * (k.long - back)) + k.tall / 2 + (k.hall ? 1 : 2)); z = a[2];
          // s: along the cable from its end, w: to the side. Heights are true ones, turned into heights over the ground under the middle of each block, where the map seats it.
          function block(part, shape, lo, hi) {
            var ring = shape.map(function (q) { return [a[0] + ux * q[0] - uy * q[1], a[1] + uy * q[0] + ux * q[1]]; }), x = 0, y = 0, under;
            ring.forEach(function (q) { x += q[0] / ring.length; y += q[1] / ring.length; });
            under = floor(x, y);
            lo = lo === null ? 0 : Math.max(0, lo - under); hi -= under;
            if (hi - lo < 0.3) return;
            ring.push(ring[0]);
            out.push({ type: 'Feature', properties: { part: part, lo: lo, hi: hi }, geometry: { type: 'Polygon', coordinates: [ring.map(function (q) {
              var g = new maplibregl.MercatorCoordinate(at.x + q[0] * unit, at.y + q[1] * unit, 0).toLngLat(); return [g.lng, g.lat]; })] } });
          }
          function box(s0, s1, w) { return [[s0, -w], [s1, -w], [s1, w], [s0, w]]; }
          function round(grow) {                                            // the outer end is round, like the wheel in it
            var w = back + grow, q = [[k.long - back + grow, -w], [k.long - back + grow, w]], i;
            for (i = 0; i <= 6; i++) q.push([-Math.sin(Math.PI * i / 6) * w, Math.cos(Math.PI * i / 6) * w]);
            return q;
          }
          function disc(at, r) { var q = [], i; for (i = 0; i < 16; i++) q.push([at + Math.cos(Math.PI * i / 8) * r, Math.sin(Math.PI * i / 8) * r]); return q; }
          // As they look on the aerial photos: a white shell with a dark band under it. The red stripe and the dark rim are ours, to tell it from a house and from pale ground.
          var lo = z - k.tall / 2, hi = z + k.tall / 2, body = k.long - back, leg = Math.max(0.45, k.wide * 0.1), rim = Math.max(0.3, k.tall * 0.08);
          function shell(shape, from, to) {
            block('glass', shape(-0.2), from, from === null ? to - k.tall * 0.62 : from + k.tall * 0.38);
            var mid = (from === null ? to - k.tall : from) + k.tall * 0.38;
            block('stripe', shape(0.12), mid, mid + k.tall * 0.16);
            block('house', shape(0), mid + k.tall * 0.16, to);
            block('rim', shape(0.5), to, to + rim); block('roof', shape(0.05), to + rim, to + rim * 2.4);
          }
          if (k.hall) { shell(round, null, hi); return; }
          if (k.open) {                                                     // a fixed chair or a tow: the wheel lies open at the end, the motor sits behind it
            var wheel = k.wide * 0.52;
            block('leg', box(-leg * 1.3, leg * 1.3, leg * 1.3), null, z - 0.3);
            block('leg', box(body - leg * 3, body - leg, leg * 1.6), null, z);
            block('rim', disc(0, wheel), z - 0.45, z + 0.1); block('stripe', disc(0, wheel * 0.86), z + 0.1, z + 0.45); block('roof', disc(0, wheel * 0.3), z + 0.45, z + 0.9);
            shell(function (grow) { return box(wheel * 0.75 - grow, body + grow, k.wide * 0.4 + grow); }, lo, hi);
          } else {
            [0, body - k.wide * 0.35].forEach(function (s) { [-1, 1].forEach(function (e) { var w = e * k.wide * 0.26; block('leg', [[s - leg, w - leg], [s + leg, w - leg], [s + leg, w + leg], [s - leg, w + leg]], null, z); }); });
            shell(round, lo, hi);
          }
        });
      });
      return { type: 'FeatureCollection', features: out };
    }
    function short(L) {
      var P = L.pts, n = P.length - 1, all = P[n][3], cut = L.cut, out;
      if (!cut) return P;
      function on(d) { for (var j = 1; j < n && P[j][3] < d; j++); return mix(P[j - 1], P[j], (d - P[j - 1][3]) / (P[j][3] - P[j - 1][3])); }
      out = P.filter(function (p) { return p[3] > cut[0] && p[3] < all - cut[1]; });
      function mouth(d, end) { var q = on(d).slice(); q[2] = end[2]; return q; }          // it leaves the station level with the wheel, also where the lift climbs steeply
      out.unshift(cut[0] ? mouth(cut[0], P[0]) : P[0]); out.push(cut[1] ? mouth(all - cut[1], P[n]) : P[n]);
      return out;
    }
    function build3d(m) {                         // real blocks with light on them, just under the cables
      m.addSource('stations', { type: 'geojson', data: stations(), tolerance: 0, maxzoom: 17 });
      m.addLayer({ id: 'stations', type: 'fill-extrusion', source: 'stations', minzoom: 12.5, layout: { visibility: on ? 'visible' : 'none' }, paint: {
        'fill-extrusion-color': ['match', ['get', 'part'], 'leg', '#454f59', 'glass', '#2b3742', 'stripe', o.color, 'rim', '#2b3742', '#ffffff'],
        'fill-extrusion-base': ['get', 'lo'], 'fill-extrusion-height': ['get', 'hi'], 'fill-extrusion-vertical-gradient': true } }, 'cables');
    }

    var lifts = null;
    function clip(p) { return [0, 1, 2, 3].map(function (i) { return M[i] * p[0] + M[4 + i] * p[1] + M[8 + i] * p[2] + M[12 + i]; }); }
    function mix(a, b, t) { return a.map(function (v, i) { return v + (b[i] - v) * t; }); }
    function px(c) { return [(c[0] / c[3] + 1) * W / 2, (1 - c[1] / c[3]) * H / 2]; }
    function matrix(m) {                          // metres from the first lift, in double numbers, or the lines shake
      var i, up = map.transform.elevation || 0;
      for (i = 0; i < 4; i++) {
        M[i] = m[i] * unit; M[4 + i] = m[4 + i] * unit; M[8 + i] = m[8 + i] * unit;
        M[12 + i] = m[i] * at.x + m[4 + i] * at.y + m[12 + i] - m[8 + i] * unit * up;
      }
    }
    // Depth is that of a point a little nearer, so a line or a sign is not cut in half by the slope it hangs over.
    function depth(w, pull) {
      var k = Math.abs(M[7]) > Math.abs(M[11]) ? 1 : 2, a = M[k * 4 + 2] / M[k * 4 + 3], b = M[14] - a * M[15], near = w * (1 - pull);
      return (a * near + b) / near * w;
    }
    function quad(a, b, ox, oy, qx, qy, pull, t) { // a and b: middles of two opposite sides; o: half a side at a, q: at b
      function v(c, x, y, s, r) { verts.push(c[0] + x * 2 / W * c[3], c[1] - y * 2 / H * c[3], depth(c[3], pull), c[3], s, r, t[4]); }
      v(a, -ox, -oy, t[0], t[1]); v(a, ox, oy, t[2], t[1]); v(b, -qx, -qy, t[0], t[3]);
      v(b, -qx, -qy, t[0], t[3]); v(a, ox, oy, t[2], t[1]); v(b, qx, qy, t[2], t[3]);
    }
    function scale() {                            // chairs grow a little when you come close
      var s = [[11.5, 0.36], [12.5, 0.46], [14, 0.62], [16, 0.85]], z = map.getZoom(), i;
      if (z <= s[0][0]) return s[0][1];
      for (i = 1; i < s.length; i++) if (z < s[i][0]) return s[i - 1][1] + (s[i][1] - s[i - 1][1]) * (z - s[i - 1][0]) / (s[i][0] - s[i - 1][0]);
      return s[s.length - 1][1];
    }
    function spot(L, d) {                         // on the screen, so many metres up the lift
      var P = L.pts;
      for (var j = 1; j < P.length - 1 && P[j][3] < d; j++);
      return clip(mix(P[j - 1], P[j], (d - P[j - 1][3]) / (P[j][3] - P[j - 1][3])));
    }
    /* Which chairs are drawn: none over a name, a badge, a run arrow or another chair. MapLibre keeps a list of the room its own labels take
       (style.placement, looked up in version 4.7.1; a place in the argument list there: 'never' means nothing may overlap). It is asked once for each new list, so chairs do
       not flicker while the map moves. The places along a lift are fixed (halfway, then halfway again): a chair never slides along when you zoom. */
    function choose(near, size) {
      var now = map.style && map.style.placement, grid = now && now.collisionIndex && now.collisionIndex.grid, had = {}, spots = [], taken = [];
      if (bare) { shown = []; asked = null; return; }
      if (now && now === asked) return;
      shown.forEach(function (k) { had[k.id] = 1; });
      lifts.forEach(function (L, n) {
        if (!L.chair) return;
        var all = L.pts[L.pts.length - 1][3], lo = L.cut ? L.cut[0] : 0, hi = all - (L.cut ? L.cut[1] : 0);          // none inside a station
        (function put(d0, d1, deep, id) {
          var a = spot(L, d0), m = spot(L, (d0 + d1) / 2), b = spot(L, d1), room, s;
          if (m[3] > near) {
            s = px(m);
            room = Math.min(a[3] > near ? Math.hypot(px(a)[0] - s[0], px(a)[1] - s[1]) : 1e4, b[3] > near ? Math.hypot(px(b)[0] - s[0], px(b)[1] - s[1]) : 1e4);
            if (deep && room < 24) return;
            if (s[0] > -80 && s[0] < W + 80 && s[1] > -80 && s[1] < H + 80) spots.push({ L: L, d: (d0 + d1) / 2, id: n + id, deep: deep, x: s[0], y: s[1], w: rows[L.chair].w * size / 2 + 3, h: 40 * size / 2 + 3 });
          }
          if (deep < 8) { put(d0, (d0 + d1) / 2, deep + 1, id + 'a'); put((d0 + d1) / 2, d1, deep + 1, id + 'b'); }
        })(lo, hi, 0, ':');
      });
      spots.sort(function (a, b) { return (had[b.id] || 0) - (had[a.id] || 0) || a.deep - b.deep; });       // those already there stay if they can
      shown = spots.filter(function (k) {
        var free = taken.every(function (t) {
          return (Math.abs(t.x - k.x) > t.w + k.w || Math.abs(t.y - k.y) > t.h + k.h) && (t.L !== k.L || Math.hypot(t.x - k.x, t.y - k.y) >= SPACE);
        }) && !(grid && grid.hitTest(k.x - k.w + 100, k.y - k.h + 100, k.x + k.w + 100, k.y + k.h + 100, 'never'));      // the list starts 100 pixels outside the screen
        if (free) taken.push(k);
        return free;
      });
      asked = now;
    }
    function build() {
      var cam = map.transform.cameraToCenterDistance, half = LINE / 2 + EDGE, size = scale(), near = 1e-3 * cam, seen = [];
      verts = [];
      lifts.forEach(function (L) {                // towers first: the cables and chairs go over them
        (L.towers || []).forEach(function (t) {
          var top = clip(t), foot = clip([t[0], t[1], t[4]]);
          if (top[3] < near || foot[3] < near) return;
          var a = px(top), b = px(foot), tall = Math.hypot(a[0] - b[0], a[1] - b[1]), w = Math.max(1.2, Math.min(4.5, tall * 0.06)), arm = Math.max(4, Math.min(18, tall * 0.24)), l = top.slice(), r = top.slice();
          if (tall < 9 || a[0] < -60 || a[0] > W + 60) return;
          l[0] -= arm * 2 / W * l[3]; r[0] += arm * 2 / W * r[3];
          [[1.3, 0.6, 0.012], [0, 0.1, 0.014]].forEach(function (k) {            // a pale rim, then the grey: seen against trees and against snow
            var c = [k[1], (sheetH - 60) / sheetH, k[1] + 0.1, (sheetH - 30) / sheetH, 1];
            quad(top, foot, w + k[0], 0, w + k[0], 0, k[2], c);
            quad(l, r, 0, w * 0.8 + k[0], 0, w * 0.8 + k[0], k[2], c);
          });
        });
      });
      lifts.forEach(function (L) {
        var c = short(L).map(clip), i, a, b, p, q, len, nx, ny;
        for (i = 1; i < c.length; i++) {
          a = c[i - 1]; b = c[i];
          if (a[3] < near && b[3] < near) continue;
          if (a[3] < near) a = mix(a, b, (near - a[3]) / (b[3] - a[3])); else if (b[3] < near) b = mix(b, a, (near - b[3]) / (a[3] - b[3]));
          p = px(a); q = px(b); len = Math.hypot(q[0] - p[0], q[1] - p[1]); if (!len) continue;
          nx = -(q[1] - p[1]) / len * half; ny = (q[0] - p[0]) / len * half;
          quad(a, b, nx, ny, nx, ny, 10 / cam, [-half, 0, half, 0, 0]);
        }
      });
      choose(near, size);
      shown.forEach(function (k) {
        var m = spot(k.L, k.d), r = rows[k.L.chair], s;
        if (m[3] <= near) return;
        s = px(m);
        if (s[0] > -80 && s[0] < W + 80 && s[1] > -80 && s[1] < H + 80) seen.push([m, r.w * size, 40 * size, r]);
      });
      seen.sort(function (a, b) { return b[0][3] - a[0][3]; });          // far ones first
      seen.forEach(function (s) {
        var c = s[0], up = c.slice(), dn = c.slice();
        up[1] += s[2] / H * c[3]; dn[1] -= s[2] / H * c[3];
        quad(up, dn, s[1] / 2, 0, s[1] / 2, 0, Math.min(0.2, 1.2 * s[2] / cam), [0, s[3].y / sheetH, s[3].w * 2 / sheetW, (s[3].y + 80) / sheetH, 1]);
      });
    }

    // the lift under a finger, if no hill is in front of it
    function hit(p, there, most) {          // most: pixels from the finger, 16 unless a run lies right under it
      if (!on || !lifts) return null;
      var best = most || 16, found = null, g = there && maplibregl.MercatorCoordinate.fromLngLat(there, 0);
      var wall = g ? clip([(g.x - at.x) / unit, (g.y - at.y) / unit, o.ground(there)])[3] : 1e9;
      lifts.forEach(function (L) {
        var c = L.pts.map(clip), i, a, b, t, dx, dy, d;
        for (i = 1; i < c.length; i++) {
          if (c[i - 1][3] <= 0 || c[i][3] <= 0) continue;
          a = px(c[i - 1]); b = px(c[i]); dx = b[0] - a[0]; dy = b[1] - a[1];
          t = Math.max(0, Math.min(1, ((p.x - a[0]) * dx + (p.y - a[1]) * dy) / (dx * dx + dy * dy || 1)));
          d = Math.hypot(a[0] + dx * t - p.x, a[1] + dy * t - p.y);
          if (d < best && c[i - 1][3] + (c[i][3] - c[i - 1][3]) * t < wall * 1.05) { best = d; found = L.f; }
        }
      });
      return found;
    }

    function pictures() {
      var need = [];
      o.lifts.forEach(function (f) { var n = f.properties.seats; if (n && need.indexOf(n) < 0) need.push(n); });
      return Promise.all(need.map(function (n) {
        return new Promise(function (ok) { var im = new Image(); im.onload = function () { ok([n, im]); }; im.onerror = function () { ok(null); }; im.src = o.signs + 'lift-' + n + '.svg'; });
      })).then(function (all) {
        all = all.filter(Boolean); sheetH = (all.length + 1) * 84;          // the last row: the grey of the towers
        var c = document.createElement('canvas'), g = c.getContext('2d'); c.width = sheetW; c.height = sheetH;
        g.fillStyle = '#3d4650'; g.fillRect(0, sheetH - 84, sheetW / 2, 84); g.fillStyle = '#f4f6f8'; g.fillRect(sheetW / 2, sheetH - 84, sheetW / 2, 84);
        all.forEach(function (a, i) { rows[a[0]] = { w: a[1].naturalWidth, y: i * 84 }; g.drawImage(a[1], 0, i * 84, a[1].naturalWidth * 2, 80); });
        return c;
      });
    }

    return {
      id: 'cables', type: 'custom', renderingMode: '3d', hit: hit, spans: function () { return lifts; }, bare: function (yes) { bare = yes; asked = null; map.triggerRepaint(); },
      onAdd: function (m, g) {
        gl = g;
        var first = o.lifts[0].geometry.coordinates[0], rgb = [1, 3, 5].map(function (i) { return parseInt(o.color.substr(i, 2), 16) / 255; });
        at = maplibregl.MercatorCoordinate.fromLngLat([first[0], first[1]], 0); unit = at.meterInMercatorCoordinateUnits();
        prog = gl.createProgram();
        gl.attachShader(prog, shader(gl, gl.VERTEX_SHADER, 'attribute vec4 p;attribute vec3 t;varying vec3 v;void main(){v=vec3(t.xy*(t.z>.5?1.:p.w),t.z>.5?-1.:p.w);gl_Position=p;}'));
        // v is divided again here: the width of a line is in pixels, whatever its two ends are away
        gl.attachShader(prog, shader(gl, gl.FRAGMENT_SHADER, 'precision highp float;varying vec3 v;uniform sampler2D s;uniform vec3 c;void main(){vec4 o;if(v.z<0.){o=texture2D(s,v.xy);}' +
          'else{float d=abs(v.x/v.z);float a=1.-smoothstep(' + (LINE / 2 + EDGE - 0.9).toFixed(2) + ',' + (LINE / 2 + EDGE).toFixed(2) + ',d);o=vec4(mix(c,vec3(1.),smoothstep(' + (LINE / 2 - 0.4).toFixed(2) + ',' + (LINE / 2 + 0.4).toFixed(2) + ',d)),1.)*a;}' +
          'if(o.a<.05)discard;gl_FragColor=o;}'));
        gl.linkProgram(prog);
        if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.error('cables: ' + gl.getProgramInfoLog(prog)); return; }
        buf = gl.createBuffer(); u.s = gl.getUniformLocation(prog, 's'); u.c = gl.getUniformLocation(prog, 'c'); u.rgb = rgb;
        pictures().then(function (c) {
          tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
          gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, c);
          gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
          [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR); });
          [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach(function (k) { gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE); });
          lifts = o.lifts.map(hang); build3d(m); if (m.painter) m.painter.context.setDirty(); m.triggerRepaint();
        });
      },
      show: function (yes) { on = yes; asked = null; if (map.getLayer('stations')) map.setLayoutProperty('stations', 'visibility', on ? 'visible' : 'none'); map.triggerRepaint(); },
      render: function (g, m) {
        if (!on || !lifts) return;
        W = map.transform.width; H = map.transform.height; matrix(m); build();
        gl.useProgram(prog); if (gl.bindVertexArray) gl.bindVertexArray(null);
        gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.DYNAMIC_DRAW);
        var p = gl.getAttribLocation(prog, 'p'), t = gl.getAttribLocation(prog, 't');
        gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 4, gl.FLOAT, false, 28, 0);
        gl.enableVertexAttribArray(t); gl.vertexAttribPointer(t, 3, gl.FLOAT, false, 28, 16);
        gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(u.s, 0); gl.uniform3fv(u.c, u.rgb);
        gl.disable(gl.CULL_FACE); gl.drawArrays(gl.TRIANGLES, 0, verts.length / 7);
      }
    };
  };
})();
