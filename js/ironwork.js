/* Trailcheat: the lifts as they stand there, for "Look around": posts, straight ropes, chairs and cabins in real size.
   One file for the main map (js/ski3d.js) and the 3D ski maps (tools/import_ski.py copies it into ski/app/js/). Where each cable hangs comes from cable.js. */
(function () {
  'use strict';
  var MC = maplibregl.MercatorCoordinate, STAND_FAR = 6000, CHAIRS_FAR = 900;      // metres from the eye: towers and cables, chairs
  function rgb(c) { return [1, 3, 5].map(function (i) { return parseInt(c.substr(i, 2), 16) / 255; }); }
  // Metres from a spot of the 0 to 1 world, in double numbers, or everything shakes. MapLibre 4.7.1 counts height from the ground in the middle of the map.
  function matrix(map, m, x, y, unit) {
    var M = new Float64Array(16), up = MC.fromLngLat(map.getCenter()).meterInMercatorCoordinateUnits(), e = map.transform.elevation || 0, i;
    for (i = 0; i < 4; i++) { M[i] = m[i] * unit; M[4 + i] = m[4 + i] * unit; M[8 + i] = m[8 + i] * up; M[12 + i] = m[i] * x + m[4 + i] * y + m[12 + i] - m[8 + i] * up * e; }
    return M;
  }
  function program(gl, v, f) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(function (k) { var s = gl.createShader(k[0]); gl.shaderSource(s, '#version 300 es\n' + k[1]); gl.compileShader(s); gl.attachShader(p, s); gl.deleteShader(s); });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }
  // The ski maps draw the usual tower at 1.5x, as their hills. Here it gets its usual real height (11 m, 7.5 m without chairs), or more where the cable would come too near the ground.
  function lower(L, ground, first) {
    if (!L.towers) return;
    var P = L.pts, less = L.f.properties.seats ? 5 : 3.5, room = L.f.properties.seats ? 6 : 4;
    var at = MC.fromLngLat([first[0], first[1]]), unit = at.meterInMercatorCoordinateUnits();
    for (var i = 1; i < P.length - 1; i++) {
      var least = P[i][2] - less;
      [P[i - 1], P[i + 1]].forEach(function (o) {
        var len = Math.hypot(P[i][0] - o[0], P[i][1] - o[1]), n = Math.ceil(len / 12);
        for (var k = 1; k < n; k++) {
          var t = k / n;                                   // 0 at the other tower, 1 at this one
          if (t < 0.2) continue;
          var g = ground(new MC(at.x + (o[0] + (P[i][0] - o[0]) * t) * unit, at.y + (o[1] + (P[i][1] - o[1]) * t) * unit, 0).toLngLat());
          least = Math.max(least, (g + room - o[2] * (1 - t)) / t);
        }
      });
      P[i][2] = Math.min(P[i][2], least);
    }
  }

  // ---- Lifts as they stand there, for "Look around": posts, two straight ropes and chairs or cabins in their real size.
  // Where a thing would be thinner than a pixel or two on the screen it is drawn that wide, so far lifts can still be followed.
  // o: spans (from cable.js), first (a place [lng, lat] on the first lift: they are measured from it), ground (a place to metres), color, map;
  // and if wanted runs ([{ lines, color, edge, dash }]) with lines (metres from one line of equal height to the next)
  function make(gl, o, e) {
    var data = [], spans = o.spans, RED = rgb(o.color), GREY = [0.36, 0.41, 0.46], DARK = [0.13, 0.17, 0.2], PALE = [0.93, 0.94, 0.95];
    var at0 = MC.fromLngLat([o.first[0], o.first[1]]), unit = at0.meterInMercatorCoordinateUnits();
    var ex = (e.x - at0.x) / unit, ey = (e.y - at0.y) / unit, sun = [-0.45, -0.45, 0.77];
    function sub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
    function norm(a) { var l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; }
    function cross(a, b) { return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]; }
    function mul(a, k) { return [a[0] * k, a[1] * k, a[2] * k]; }
    function add(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
    // A corner: the point it belongs to, how far it is from that, and how many pixels a metre of it is worth at least
    function face(c, q, n, color, k) {
      var s = 0.74 + 0.34 * Math.max(-0.4, n[0] * sun[0] + n[1] * sun[1] + n[2] * sun[2]);
      [0, 1, 2, 0, 2, 3].forEach(function (i) { data.push(c[i][0], c[i][1], c[i][2], q[i][0], q[i][1], q[i][2], k, color[0] * s, color[1] * s, color[2] * s); });
    }
    function bar(a, b, r, px, color, r2) {     // a square bar from a to b
      var d = norm(sub(b, a)), v = norm(cross(d, Math.abs(d[2]) > 0.9 ? [1, 0, 0] : [0, 0, 1])), w = cross(d, v), t = (r2 || r) / r;
      [[v, w], [w, mul(v, -1)], [mul(v, -1), mul(w, -1)], [mul(w, -1), v]].forEach(function (s) {
        var p = add(mul(s[0], r), mul(s[1], -r)), q = add(mul(s[0], r), mul(s[1], r));
        face([a, a, b, b], [p, q, mul(q, t), mul(p, t)], s[0], color, px / 2 / r);
      });
    }
    function block(c, u, v, at, half, color, k) {      // a box around c + at (u: along the rope, v: to its side, up), growing as a whole from c
      var A = [u, v, [0, 0, 1]], m = add(add(mul(u, at[0]), mul(v, at[1])), [0, 0, at[2]]);
      [[0, 1, 2], [1, 2, 0], [2, 0, 1]].forEach(function (x) { [-1, 1].forEach(function (s) {
        var n = mul(A[x[0]], s), p = add(m, mul(n, half[x[0]])), a = mul(A[x[1]], half[x[1]]), b = mul(A[x[2]], half[x[2]]);
        face([c, c, c, c], [add(add(p, mul(a, -1)), mul(b, -1)), add(add(p, a), mul(b, -1)), add(add(p, a), b), add(add(p, mul(a, -1)), b)], n, color, k);
      }); });
    }
    function near(p) { return Math.hypot(p[0] - ex, p[1] - ey); }
    // A cable is never thinner than 1.7 dots, and how much that is in metres is worked out at the ends of a bar. Close by it is cut into short bars, or a rope overhead would be as thick as at its far ends.
    function rope(a, b) {
      var x = b[0] - a[0], y = b[1] - a[1], l = Math.hypot(x, y) || 1, d = ((ex - a[0]) * x + (ey - a[1]) * y) / l, was = a;
      if (d > -150 && d < l + 150 && Math.abs((ex - a[0]) * y - (ey - a[1]) * x) / l < 150) [-120, -40, -13, -4, 4, 13, 40, 120].forEach(function (s) {
        var t = (d + s) / l, p;
        if (t <= 0 || t >= 1) return;
        p = [a[0] + x * t, a[1] + y * t, a[2] + (b[2] - a[2]) * t];
        bar(was, p, 0.035, 1.7, RED);
        was = p;
      });
      bar(was, b, 0.035, 1.7, RED);
    }
    spans.forEach(function (L) {
      var P = L.pts, type = L.f.properties.type || '', seats = L.f.properties.seats, carpet = /carpet/i.test(type), cabin = /gondola|tram|cabin/i.test(type), tram = /tram/i.test(type);
      var side = seats || cabin ? 2.7 : 1.1, all = P[P.length - 1][3], i, j, end;
      if (!P.some(function (p) { return near(p) < STAND_FAR; })) return;
      if (carpet) {                        // a moving carpet: a low red belt that follows the snow
        for (i = 1; i < P.length; i++) for (var m = Math.max(1, Math.ceil((P[i][3] - P[i - 1][3]) / 10)), was = null, k0 = 0; k0 <= m; k0++) {
          var at = [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * k0 / m, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k0 / m];
          at.push(o.ground(new MC(at0.x + at[0] * unit, at0.y + at[1] * unit, 0).toLngLat()) + 0.4);
          if (was) bar(was, at, 0.4, 1.7, RED);
          was = at;
        }
        return;
      }
      function mouth(Q, d, end) { for (var j = 1; j < Q.length - 1 && Q[j][3] < d; j++); var a = Q[j - 1], b = Q[j], t = (d - a[3]) / (b[3] - a[3] || 1); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, end[2], d, a[4]]; }      // level with the wheel
      function across(i) {                 // to the side of the lift at one of its points
        var a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
        return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l, 0];
      }
      if (L.towers) for (i = 1; i < P.length - 1; i++) {
        var top = [P[i][0], P[i][1], P[i][2] + 0.4], v = across(i), u = [v[1], -v[0], 0];
        bar([P[i][0], P[i][1], P[i][4] - 2], top, seats || cabin ? 0.5 : 0.3, 1.5, GREY, seats || cabin ? 0.36 : 0.2);
        bar(add(top, mul(v, -side - 0.5)), add(top, mul(v, side + 0.5)), 0.22, 1.2, GREY);
        if (near(P[i]) < 1500) [-side, side].forEach(function (w) { var c = add([P[i][0], P[i][1], P[i][2] - 0.12], mul(v, w)); bar(add(c, mul(u, -1.7)), add(c, mul(u, 1.7)), 0.16, 1, DARK); });      // the wheels the rope runs over
      }
      // Straight from tower to tower, as on the 3D ski maps (the owner's rule, 28 Dec 2026)
      var cut = L.cut || [0, 0];
      if (L.cut) {                         // as short() in cable.js: a tower inside the station does not count
        var Q = P, last = P.length - 1, inside = Q.filter(function (p) { return p[3] > cut[0] && p[3] < all - cut[1]; });
        P = [cut[0] ? mouth(Q, cut[0], Q[0]) : Q[0]].concat(inside, [cut[1] ? mouth(Q, all - cut[1], Q[last]) : Q[last]]);
      }
      var line = P.map(function (p, i) { return { p: [p[0], p[1], p[2]], v: across(i), d: p[3] }; });
      for (i = 1; i < line.length; i++) [-side, side].forEach(function (w) { rope(add(line[i - 1].p, mul(line[i - 1].v, w)), add(line[i].p, mul(line[i].v, w))); });
      // Chairs and cabins, up on one side and down on the other. None inside a station.
      if (!seats && !cabin) return;
      var step = tram ? all * 0.45 : cabin ? 85 : seats > 4 || /high-speed/i.test(type) ? 42 : 24;
      [-side, side].forEach(function (w, down) {
        for (var d = cut[0] + step * (down ? 0.3 : 0.75) + 4; d < all - cut[1] - 4; d += step) {
          for (end = 1; end < line.length - 1 && line[end].d < d; end++);
          var a = line[end - 1], b = line[end], t = (d - a.d) / (b.d - a.d || 1), v = norm(add(mul(a.v, 1 - t), mul(b.v, t))), u = mul([v[1], -v[0], 0], down ? -1 : 1);
          var c = add([a.p[0] + (b.p[0] - a.p[0]) * t, a.p[1] + (b.p[1] - a.p[1]) * t, a.p[2] + (b.p[2] - a.p[2]) * t], mul(v, w)), far = near(c), k = 1.6;
          if (far > CHAIRS_FAR * (cabin ? 3 : 1)) continue;
          if (cabin) {
            var s = tram ? 2.2 : 1;
            block(c, u, v, [0, 0, -1.1 * s], [0.08 * s, 0.08 * s, 1.1 * s], DARK, k);
            block(c, u, v, [0, 0, -3.25 * s], [1.05 * s, 0.95 * s, 1.05 * s], RED, k);
            block(c, u, v, [0, 0, -2.95 * s], [1.08 * s, 0.98 * s, 0.42 * s], DARK, k);
            block(c, u, v, [0, 0, -2.17 * s], [0.95 * s, 0.85 * s, 0.06 * s], PALE, k);
          } else {
            var wide = (seats * 0.56 + 0.1) / 2;
            block(c, u, v, [-0.1, 0, -1.1], [0.05, 0.05, 1.1], DARK, k);
            block(c, u, v, [-0.25, 0, -2.2], [0.05, wide, 0.32], RED, k);
            block(c, u, v, [0.05, 0, -2.55], [0.28, wide, 0.05], DARK, k);
            if (far < 350) { block(c, u, v, [0.55, 0, -3.05], [0.04, wide * 0.9, 0.04], DARK, k); [-1, 1].forEach(function (q) { block(c, u, v, [0.2, q * wide, -2.35], [0.35, 0.03, 0.03], DARK, k); block(c, u, v, [0.5, q * wide * 0.85, -2.7], [0.03, 0.03, 0.36], DARK, k); }); }
          }
        }
      });
    });
    // ---- On the ground: the runs in their colors, and close by the lines of equal height. MapLibre paints lines into the picture of the ground, which is a blur from here; these stay sharp.
    var lifted = data.length / 10, layers = [];
    function strip(P, half, px, color, dash) {     // P: points on the ground [x, y, z, how the ground rises to the left, per metre]
      P.forEach(function (b, i) {
        var a = P[i - 1], ends;
        if (!i || (dash && i % 5 > 2)) return;
        ends = [a, b].map(function (p, j) {
          var q = P[i - 1 + j - 1] || p, r = P[i + j] || p, x = r[0] - q[0], y = r[1] - q[1], l = Math.hypot(x, y) || 1;
          return [-y / l * half, x / l * half, (p[3] || 0) * half];
        });
        face([a, a, b, b].map(function (p) { return [p[0], p[1], p[2]]; }), [mul(ends[0], -1), ends[0], ends[1], mul(ends[1], -1)], [0, 0, 1], color, px / 2 / half);
      });
    }
    function layer(pull) { layers.push([data.length / 10, pull]); }
    function height(x, y) { return o.ground(new MC(at0.x + x * unit, at0.y + y * unit, 0).toLngLat()); }
    if (o.runs) {
      var R = 180, S = 6, N = 2 * R / S + 1, H = [], gap = o.lines, i0 = 0, j0 = 0;
      layer(0);
      for (j0 = 0; j0 < N; j0++) for (i0 = 0; i0 < N; i0++) H.push(height(ex - R + i0 * S, ey - R + j0 * S));
      for (j0 = 0; j0 < N - 1; j0++) for (i0 = 0; i0 < N - 1; i0++) {
        var X = ex - R + i0 * S, Y = ey - R + j0 * S, c4 = [[X, Y, H[j0 * N + i0]], [X + S, Y, H[j0 * N + i0 + 1]], [X + S, Y + S, H[(j0 + 1) * N + i0 + 1]], [X, Y + S, H[(j0 + 1) * N + i0]]];
        if (Math.hypot(X + S / 2 - ex, Y + S / 2 - ey) > R) continue;
        [[0, 1, 2], [0, 2, 3]].forEach(function (T) {          // two triangles a square: a line goes in at one side and out at another
          var z = T.map(function (q) { return c4[q][2]; }), lo = Math.min(z[0], z[1], z[2]), hi = Math.max(z[0], z[1], z[2]);
          if (!isFinite(hi - lo)) return;
          for (var h = Math.ceil(lo / gap); h * gap < hi; h++) {
            var ends = [];
            [[0, 1], [1, 2], [2, 0]].forEach(function (s) {
              var a = c4[T[s[0]]], b = c4[T[s[1]]], t = (h * gap - a[2]) / (b[2] - a[2]);
              if (ends.length < 2 && b[2] !== a[2] && t >= 0 && t < 1) ends.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h * gap]);
            });
            if (ends.length === 2) strip(ends, h % 5 ? 0.05 : 0.11, h % 5 ? 1.1 : 1.8, [0.42, 0.29, 0.17]);
          }
        });
      }
      var ways = [];
      o.runs.forEach(function (r) {
        r.lines.forEach(function (line) {
          var P = [], was = null;
          function done() { if (P.length > 1) ways.push([P, r]); P = []; }
          line.forEach(function (ll) {
            var m = MC.fromLngLat(ll), p = [(m.x - at0.x) / unit, (m.y - at0.y) / unit], l, n, k;
            if (was) {
              l = Math.hypot(p[0] - was[0], p[1] - was[1]);
              n = Math.max(1, Math.ceil(l / (Math.min(near(p), near(was)) < 500 + l ? 8 : 25)));
            } else n = 1;
            for (k = was ? 1 : n; k <= n; k++) {
              var x = was ? was[0] + (p[0] - was[0]) * k / n : p[0], y = was ? was[1] + (p[1] - was[1]) * k / n : p[1], far = Math.hypot(x - ex, y - ey), z = far < 4000 ? height(x, y) : NaN, side = 0, vx, vy;
              if (!isFinite(z)) { done(); continue; }
              if (was && l && far < 800) { vx = -(p[1] - was[1]) / l; vy = (p[0] - was[0]) / l; side = (height(x + vx * 2, y + vy * 2) - height(x - vx * 2, y - vy * 2)) / 4 || 0; }
              P.push([x, y, z, side]);
            }
            was = p;
          });
          done();
        });
      });
      layer(0.002);
      ways.forEach(function (w) { strip(w[0], 1.7, 4.6, rgb(w[1].edge), w[1].dash); });
      layer(0.006);
      ways.forEach(function (w) { strip(w[0], 1.1, 2.8, rgb(w[1].color), w[1].dash); });
    }
    var n = data.length / 10, prog, ue, ub, buf = gl.createBuffer(), vao = gl.createVertexArray(), um, uf;
    prog = program(gl, 'precision highp float;layout(location=0) in vec3 c;layout(location=1) in vec4 q;layout(location=2) in vec3 k;uniform mat4 m;uniform float f;uniform vec3 e;uniform float b;out vec3 col;void main(){' +
      'float w=(m*vec4(c,1.)).w;vec3 p=c+q.xyz*clamp(q.w*w*f,1.,60.);' +
      // what lies on the ground is drawn a little nearer the eye, on the same dot of the screen: the ground is made of flat pieces and would cover it here and there
      'if(b>=0.){float d=length(p-e);p=e+(p-e)*(1.-min(.3,(1.5+.012*d)/d)-b);}gl_Position=m*vec4(p,1.);col=k;}', 'precision mediump float;in vec3 col;out vec4 f;void main(){f=vec4(col,1.);}');
    um = gl.getUniformLocation(prog, 'm'); uf = gl.getUniformLocation(prog, 'f'); ue = gl.getUniformLocation(prog, 'e'); ub = gl.getUniformLocation(prog, 'b');
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    [[0, 3, 0], [1, 4, 12], [2, 3, 28]].forEach(function (x) { gl.enableVertexAttribArray(x[0]); gl.vertexAttribPointer(x[0], x[1], gl.FLOAT, false, 40, x[2]); });
    gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
    data = null;
    return {
      eye: { x: e.x, y: e.y }, n: n,
      draw: function (m, alt) {            // alt: the eye's height now. It settles as finer ground arrives
        var M = matrix(o.map, m, at0.x, at0.y, unit);
        gl.useProgram(prog); gl.bindVertexArray(vao); gl.disable(gl.CULL_FACE);
        gl.uniformMatrix4fv(um, false, new Float32Array(M)); gl.uniform1f(uf, 2 / o.map.transform.height / Math.hypot(M[1], M[5], M[9]));
        gl.uniform3f(ue, ex, ey, alt || e.alt); gl.uniform1f(ub, -1);
        gl.drawArrays(gl.TRIANGLES, 0, lifted);
        layers.forEach(function (l, i) { gl.uniform1f(ub, l[1]); gl.drawArrays(gl.TRIANGLES, l[0], (i + 1 < layers.length ? layers[i + 1][0] : n) - l[0]); });
        gl.bindVertexArray(null);
      },
      free: function () { gl.deleteProgram(prog); gl.deleteBuffer(buf); gl.deleteVertexArray(vao); }
    };
  }

  // ---- Their names, over the nearest tower or station in sight. ground(x, y): metres at a place of the 0 to 1 world, or null
  function names(map, most) {
    var FAR = 3500, signs = document.createElement('div'), named = [];
    signs.className = 'stand-peaks'; signs.setAttribute('aria-hidden', 'true');
    map.getContainer().appendChild(signs);
    function clear() { signs.textContent = ''; named = []; }
    function seen(e, x, y, z, ground) {      // is there no ground between the eye and a point (heights at 1x)?
      var dx = x - e.x, dy = y - e.y, len = Math.hypot(dx, dy) * e.m, n = Math.min(160, Math.ceil(len / 15));
      for (var i = 1; i < n; i++) { var t = i / n, g = ground(e.x + dx * t, e.y + dy * t); if (g !== null && g > e.alt + (z - e.alt) * t) return false; }
      return true;
    }
    function think(e, spans, first, ground) {
      var o = MC.fromLngLat([first[0], first[1]]), unit = o.meterInMercatorCoordinateUnits();
      clear();
      spans.forEach(function (L) {
        var name = L.f.properties.name, best = null;
        if (!name || /carpet|conveyor/i.test(L.f.properties.type + name)) return;
        L.pts.forEach(function (p) {         // the nearest tower or station in sight, but not one right overhead
          var x = o.x + p[0] * unit, y = o.y + p[1] * unit, d = Math.hypot(x - e.x, y - e.y) * e.m, way = Math.atan2(x - e.x, e.y - y) * 180 / Math.PI;
          if (d < 40 || d > FAR || Math.abs(((way - e.head) % 360 + 540) % 360 - 180) > e.half) return;
          if ((!best || d < best.d) && seen(e, x, y, p[2], ground)) best = { d: d, x: x, y: y, z: p[2] + 1.5 };
        });
        if (!best) return;
        best.el = document.createElement('div'); best.el.className = 'stand-peak stand-lift';
        best.el.innerHTML = '<b></b><i></i>'; best.el.firstChild.textContent = 'Lift: ' + name;
        signs.appendChild(best.el);
        named.push(best);
      });
      named.sort(function (a, b) { return a.d - b.d; });
      named.forEach(function (n) { n.w = n.el.offsetWidth; });
      place(e);
    }
    function place(e) {
      var tr = map.transform, n = 0, taken = [];
      if (!e || !named.length) return;
      var card = document.getElementById('stand-bar'), c = card && !card.hidden ? card.getBoundingClientRect() : null;
      if (c && c.width) taken.push({ l: c.left, r: c.right, t: c.top, b: c.bottom });
      // The names of the summits come first (js/stand.js)
      Array.prototype.forEach.call(document.querySelectorAll('.stand-peak:not(.stand-lift)'), function (p) {
        var at = /translate\(([-\d.]+)px, ?([-\d.]+)px\)/.exec(p.style.transform);
        if (at && p.style.display !== 'none') taken.push({ l: +at[1], r: +at[1] + (p.wide || (p.wide = p.offsetWidth)), t: +at[2], b: +at[2] + 34 });
      });
      named.forEach(function (s) {
        var p = e.project(s.x, s.y, s.z), ok = false, x = 0, y = 0;
        if (p && n < most && p.x > 4 && p.x < tr.width - 4 && p.y > 40 && p.y < tr.height - 100) for (var i = 0; i < 9 && !ok; i++) {
          y = p.y - 30 - Math.floor(i / 3) * 22;
          x = Math.max(4, Math.min(tr.width - s.w - (y < 100 ? 106 : 64), p.x - [s.w / 2, 8, s.w - 8][i % 3]));
          ok = y > 4 && (y > 116 || x > 170 && x + s.w < tr.width - 170) && p.x > x && p.x < x + s.w && !taken.some(function (t) { return x < t.r + 4 && x + s.w > t.l - 4 && y < t.b + 3 && y + 18 > t.t - 3; });
        }
        s.el.style.display = ok ? '' : 'none';
        if (!ok) return;
        n++;
        taken.push({ l: x, r: x + s.w, t: y, b: y + 18 });
        s.el.style.transform = 'translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px)';
        s.el.lastChild.style.cssText = 'left:' + (p.x - x).toFixed(1) + 'px;height:' + Math.max(0, p.y - y - 18).toFixed(1) + 'px';
      });
    }
    return { think: think, place: place, clear: clear };
  }
  window.SkiIronwork = { lower: lower, make: make, names: names };
})();
