      // tools/backcountry_lines.js, put into every backcountry page by tools/import_backcountry.py: no part of a trail line that can be seen is without its sign.
      // Every stretch between two buttons, boxes or ridges counts for itself. Its sign goes on the line, or on the nearest clear spot beside it; where there is no such spot, that stretch of the line is not drawn.
      var extra = '', cuts = '[]';
      function noExtra() { if (extra) { extra = ''; map.getSource('warn-now').setData({ type: 'FeatureCollection', features: [] }); } if (cuts !== '[]') { cuts = '[]'; draw([]); } }
      // The lines without the stretches that may not show, with all their signs
      function draw(out) {
        map.getSource('tours').setData({ type: 'FeatureCollection', features: tours.map(function (f, i) {
          var gone = out.filter(function (g) { return g[0] === i; }); if (!gone.length) return f;
          var c = f.geometry.coordinates, at = function (p) { var s = Math.min(Math.floor(p), c.length - 2); return between(c[s], c[s + 1], p - s); }, parts = [], from = 0;
          gone.sort(function (a, b) { return a[1] - b[1]; }).concat([[i, c.length - 1, 0]]).forEach(function (g) {
            if (g[1] > from) { var part = [at(from)]; for (var s = Math.floor(from) + 1; s < g[1]; s++) part.push(c[s]); part.push(at(g[1])); parts.push(part); }
            from = Math.max(from, g[2]);
          });
          return { type: 'Feature', properties: f.properties, geometry: { type: 'MultiLineString', coordinates: parts } };
        }).concat(all) });
      }
      // What the ground hides, for the whole picture at once: the map library's own picture of which spot lies under each pixel. null: it cannot be read now
      function hills() {
        var t = map.terrain, p = map.painter; if (!t || map.getPitch() < 5) return null;
        var gl = p.context.gl, w = Math.round(p.width / devicePixelRatio), h = Math.round(p.height / devicePixelRatio), d = new Uint8Array(w * h * 4);
        p.context.bindFramebuffer.set(t.getFramebuffer('coords').framebuffer); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); p.context.bindFramebuffer.set(null);
        var size = t._coordsTextureSize, near = 60 + 8 * 78271.5 / Math.pow(2, map.getZoom());
        return function (x, y, at) {
          var k = ((h - Math.round(y) - 1) * w + Math.round(x)) * 4, id = t.coordsIndex[255 - d[k + 3]]; if (!id || !(k >= 0 && k < d.length)) return true;
          var tile = t.sourceCache.getTileByID(id); if (!tile) return true;
          var c = tile.tileID.canonical, n = Math.pow(2, c.z) * size;
          return new maplibregl.MercatorCoordinate((c.x * size + d[k] + ((d[k + 2] >> 4) << 8)) / n, (c.y * size + d[k + 1] + ((d[k + 2] & 15) << 8)) / n).toLngLat().distanceTo(new maplibregl.LngLat(at[0], at[1])) > near;
        };
      }
      // How clearly the map library draws a sign at a spot, 0 to 1, by its own rule (calculate_visibility in MapLibre 4.7.1): just behind a ridge it draws a sign dim, farther behind not at all. null: it cannot be read now
      function clear() {
        var t = map.terrain, p = map.painter, tr = map.transform; if (!t || map.getPitch() < 5) return null;
        var gl = p.context.gl, w = Math.round(p.width / devicePixelRatio), h = Math.round(p.height / devicePixelRatio), d = new Uint8Array(w * h * 4), m = tr.modelViewProjectionMatrix;
        p.context.bindFramebuffer.set(t.getFramebuffer('depth').framebuffer); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); p.context.bindFramebuffer.set(null);
        function open(x, y, z) {
          var k = (Math.max(0, Math.min(h - 1, Math.floor((y * 0.5 + 0.5) * h))) * w + Math.max(0, Math.min(w - 1, Math.floor((x * 0.5 + 0.5) * w)))) * 4;
          var far = (d[k] / 16777216 + d[k + 1] / 65536 + d[k + 2] / 256 + d[k + 3]) / 255; return 1 - Math.max(0, Math.min(1, -(far + 0.0001 - z) * 500));
        }
        return function (at) {
          var g = new maplibregl.LngLat(at[0], at[1]), c = maplibregl.MercatorCoordinate.fromLngLat(g), v = [c.x * tr.worldSize, c.y * tr.worldSize, t.getElevationForLngLatZoom(g, tr.tileZoom), 1];
          var o = [0, 1, 2, 3].map(function (i) { return m[i] * v[0] + m[i + 4] * v[1] + m[i + 8] * v[2] + m[i + 12]; }), x = o[0] / o[3], y = o[1] / o[3], z = o[2] / o[3], one = open(x, y, z);
          return one > 0.95 ? 1 : (one + open(x, y + 0.01, z)) / 2;
        };
      }
      function everyLine() {
        if (!lines || !map.getSource('warn-now')) return;
        if (map.getLayoutProperty('tours', 'visibility') === 'none') return noExtra();          // no sign without its line either
        var moving = map.isMoving(), step = moving ? 6 : 2, W = box.clientWidth, H = box.clientHeight, m = box.getBoundingClientRect(), top = map.getCanvas(), kept = [], hid = moving ? null : hills(), sees = moving ? null : clear();
        function bright(at) { return !sees || sees(at) > 0.95; }
        function bare(x, y) {          // the map itself is on top here: no key, button or box
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = x >> 1, b = y >> 1, k = b * 4096 + a; return k in kept ? kept[k] : kept[k] = document.elementFromPoint(m.left + a * 2 + 1, m.top + b * 2 + 1) === top;
        }
        function shows(x, y) { return bare(x, y) || !moving && (bare(x - 3, y) || bare(x + 3, y) || bare(x, y - 3) || bare(x, y + 3)); }          // the line is some pixels wide
        // Room for a whole sign: its real size and 2 px more, with no key, button or box over any of it. off: signs it would lie on
        function whole(x, y, half, off) {
          for (var o = 0; off && o < off.length; o++) if (Math.abs(x - off[o].x) < half[0] + off[o].half[0] && Math.abs(y - off[o].y) < half[1] + off[o].half[1]) return false;
          var nx = Math.ceil(half[0] / 4), ny = Math.ceil(half[1] / 4);          // points 8 px apart at most
          for (var a = 0; a <= nx; a++) for (var b = 0; b <= ny; b++) if (!bare(x - half[0] + 2 * half[0] * a / nx, y - half[1] + 2 * half[1] * b / ny)) return false;
          return true;
        }
        function size(name) { var d = map.getImage(name); return [d.data.width / d.pixelRatio / 2 + 2, d.data.height / d.pixelRatio / 2 + 2]; }
        var there = {}, now = [], gone = [], small = size(signs[0]), wide = size(signs[1]), words = [], cutOff = [];
        function own(f, half) { var at = f.geometry.coordinates, q = map.project(at); return { x: q.x, y: q.y, i: f.properties.i, half: half, ok: whole(q.x, q.y, half) && !(hid && hid(q.x, q.y, at)) && bright(at) }; }
        map.queryRenderedFeatures({ layers: ['warn-text'] }).forEach(function (f) { var q = own(f, wide); words.push(q); if (!q.ok) cutOff.push(q); });
        // A small sign under a sign with words that is itself cut off cannot be read either
        words.concat(map.queryRenderedFeatures({ layers: ['warn-sign'] }).map(function (f) { var q = own(f, small); q.ok = q.ok && whole(q.x, q.y, small, cutOff); return q; }))
          .forEach(function (q) { if (q.ok) (there[q.i] = there[q.i] || []).push(q); });
        tours.forEach(function (f, i) {
          var c = f.geometry.coordinates, runs = [], run = null, gap = 0, b = map.project(c[0]);
          for (var s = 1; s < c.length; s++) {
            var a = b; b = map.project(c[s]);
            var dx = b.x - a.x, dy = b.y - a.y, t0 = 0, t1 = 1;
            [[-dx, a.x + 3], [dx, W + 3 - a.x], [-dy, a.y + 3], [dy, H + 3 - a.y]].forEach(function (e) { if (!e[0]) { if (e[1] < 0) t1 = -1; } else if (e[0] < 0) t0 = Math.max(t0, e[1] / e[0]); else t1 = Math.min(t1, e[1] / e[0]); });
            if (!(t0 <= t1)) { run = null; continue; }
            if (t0 > 0) run = null;
            for (var j = 0, n = Math.max(1, Math.ceil(Math.hypot(dx, dy) * (t1 - t0) / step)); j <= n; j++) {
              var t = t0 + (t1 - t0) * j / n, x = a.x + dx * t, y = a.y + dy * t, here = between(c[s - 1], c[s], t);
              if (shows(x, y) && !(hid && hid(Math.max(0, Math.min(W - 1, x)), Math.max(0, Math.min(H - 1, y)), here))) {
                if (bare(x, y)) { if (gap * step > 8) run = null; gap = 0; } else gap++;          // only the edge of the line looks out beside a box: that does not join the stretches before and after it
                if (!run) runs.push(run = []); run.push({ x: x, y: y, at: here, p: s - 1 + t });
              } else if (run && ++gap * step > 12) { run = null; gap = 0; }
            }
            if (t1 < 1) run = null;
          }
          runs.forEach(function (r) {
            if ((there[i] || []).some(function (q) { return r.some(function (e) { return Math.hypot(e.x - q.x, e.y - q.y) < 14; }); })) return;
            var mid = r[r.length >> 1], best = null, zoom = Math.min(18, Math.floor(map.getZoom()));
            [words, null].forEach(function (off) {          // beside the signs with words; only where there is no such spot, on top of one
              if (best) return;
              r.forEach(function (e) { var far = Math.hypot(e.x - mid.x, e.y - mid.y); if ((!best || far < best.far) && whole(e.x, e.y, small, off) && bright(e.at)) best = { far: far, at: e.at }; });
              for (var out = 6; !best && out <= 48; out += 6) for (var k = 0; k < 16 && !best; k++) [mid, r[0], r[r.length - 1]].forEach(function (e) {
                var x = e.x + out * Math.cos(k * Math.PI / 8), y = e.y + out * Math.sin(k * Math.PI / 8); if (best || !whole(x, y, small, off)) return;
                var g = map.unproject([x, y]), q = map.project(g); if (Math.hypot(q.x - x, q.y - y) < 5 && bright([g.lng, g.lat])) best = { at: [g.lng, g.lat] };
              });
            });
            if (best) now.push(mark(i, best.at), spot(i, best.at, zoom)); else if (!moving) gone.push([i, Math.max(0, r[0].p - 1e-4), Math.min(c.length - 1, r[r.length - 1].p + 1e-4)]);
          });
        });
        var key = JSON.stringify(now), cut = JSON.stringify(gone);
        if (key !== extra) { extra = key; map.getSource('warn-now').setData({ type: 'FeatureCollection', features: now }); }
        if (!moving && cut !== cuts) { cuts = cut; draw(gone); }
      }
      // A box or the key that opens, closes, fills or folds covers or uncovers lines: look again, soon and once more when it has settled
      var soonest = 0, later = 0, last = 0;
      function lookSoon() {
        clearTimeout(later); later = setTimeout(everyLine, 400);
        if (!soonest) soonest = setTimeout(function () { soonest = 0; last = Date.now(); everyLine(); }, Math.max(30, 150 - (Date.now() - last)));
      }
      new MutationObserver(lookSoon).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'hidden', 'open'] });
