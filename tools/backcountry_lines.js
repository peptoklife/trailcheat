      // tools/backcountry_lines.js, put into every backcountry page by tools/import_backcountry.py: no part of a trail line that can be seen is without its sign.
      // Every stretch between two buttons, boxes or ridges counts for itself. Its sign goes on the line, or on the nearest clear spot beside it; where there is no such spot, that stretch of the line is not drawn.
      var extra = '', cuts = '[]', SIGNS = ['warn-sign', 'warn-text'];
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
      function everyLine() {
        if (!lines || !map.getSource('warn-now')) return;
        if (map.getLayoutProperty('tours', 'visibility') === 'none') return noExtra();          // no sign without its line either
        var moving = map.isMoving(), step = moving ? 6 : 2, W = box.clientWidth, H = box.clientHeight, m = box.getBoundingClientRect(), top = map.getCanvas(), kept = [], hid = moving ? null : hills();
        function bare(x, y) {          // the map itself is on top here: no key, button or box
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = x >> 1, b = y >> 1, k = b * 4096 + a; return k in kept ? kept[k] : kept[k] = document.elementFromPoint(m.left + a * 2 + 1, m.top + b * 2 + 1) === top;
        }
        function shows(x, y) { return bare(x, y) || !moving && (bare(x - 3, y) || bare(x + 3, y) || bare(x, y - 3) || bare(x, y + 3)); }          // the line is some pixels wide
        function room(x, y) { for (var a = -10; a <= 10; a += 10) for (var b = -10; b <= 10; b += 10) if (!bare(x + a, y + b)) return false; return true; }          // for a sign
        var there = {}, now = [], gone = [];
        map.queryRenderedFeatures({ layers: SIGNS }).forEach(function (f) {
          var at = f.geometry.coordinates, q = map.project(at); if (room(q.x, q.y) && !(hid && hid(q.x, q.y, at))) (there[f.properties.i] = there[f.properties.i] || []).push(q);
        });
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
            r.forEach(function (e) { var far = Math.hypot(e.x - mid.x, e.y - mid.y); if ((!best || far < best.far) && room(e.x, e.y)) best = { far: far, at: e.at }; });
            for (var out = 6; !best && out <= 48; out += 6) for (var k = 0; k < 16 && !best; k++) [mid, r[0], r[r.length - 1]].forEach(function (e) {
              var x = e.x + out * Math.cos(k * Math.PI / 8), y = e.y + out * Math.sin(k * Math.PI / 8); if (best || !room(x, y)) return;
              var g = map.unproject([x, y]), q = map.project(g); if (Math.hypot(q.x - x, q.y - y) < 5) best = { at: [g.lng, g.lat] };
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
