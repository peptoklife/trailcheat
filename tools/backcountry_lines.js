      // tools/backcountry_lines.js, put into every backcountry page by tools/import_backcountry.py: no part of a trail line that can be seen is without its sign.
      // The signs are drawn by this page itself, on a picture of its own that lies right over the map and under every button and box. The lines are never cut:
      // every stretch between two buttons, boxes or ridges gets its own sign: on it, a smaller one on it, beside it, or on the nearest free place, with a thin black and white line that leads to it (never yellow: it must not look like a trail).
      var placed = [], over = null, pen = null, plates = [], EDGE = 6, ROOM = [[14, 13], null];          // ROOM: half the size of the small sign and of the one with words
      function overlay(small, words) {
        over = document.createElement('canvas'); pen = over.getContext('2d'); if (!pen) throw new Error('no picture for the danger signs');
        over.id = 'signs'; over.setAttribute('aria-hidden', 'true'); over.style.cssText = 'position:absolute;left:0;top:0;pointer-events:none';
        plates = [small, words].map(function (d) { var c = document.createElement('canvas'); c.width = d.width; c.height = d.height; c.getContext('2d').putImageData(d, 0, 0); return c; });
        ROOM = plates.map(function (c) { return [c.width / 4, c.height / 4]; });
        map.getCanvas().insertAdjacentElement('afterend', over);
      }
      // The signs where they belong now: with every picture of the map, so they move with their lines
      function show() {
        if (!over) return;
        var W = box.clientWidth, H = box.clientHeight, r = window.devicePixelRatio || 1;
        if (over.width !== Math.round(W * r) || over.height !== Math.round(H * r)) { over.width = Math.round(W * r); over.height = Math.round(H * r); over.style.width = W + 'px'; over.style.height = H + 'px'; }
        pen.setTransform(r, 0, 0, r, 0, 0); pen.imageSmoothingQuality = 'high'; pen.clearRect(0, 0, W, H);
        if (lines !== true) return;
        placed.forEach(function (g) { var q = map.project(g.at); g.lx = q.x; g.ly = q.y; g.x = q.x + g.dx; g.y = q.y + g.dy; });
        placed.forEach(function (g) { if (g.to) { g.x = g.to.x; g.y = g.to.y; } });
        [[4.4, '#fff'], [1.8, '#111']].forEach(function (s) {          // the line that leads from a stretch to its sign
          pen.lineWidth = s[0]; pen.strokeStyle = pen.fillStyle = s[1]; pen.lineCap = 'round';
          placed.forEach(function (g) { if (!g.lead) return; pen.beginPath(); pen.moveTo(g.lx, g.ly); pen.lineTo(g.x, g.y); pen.stroke(); pen.beginPath(); pen.arc(g.lx, g.ly, s[0], 0, 7); pen.fill(); });
        });
        placed.forEach(function (g) { if (g.kind !== null) pen.drawImage(plates[g.kind], Math.round((g.x - g.half[0]) * r) / r, Math.round((g.y - g.half[1]) * r) / r, g.half[0] * 2, g.half[1] * 2); });
        over._at = placed;          // for the sign check
      }
      // The sign, or the line that leads to it, under a finger
      function signAt(q, by) {
        by = by || 1; if (lines !== true || map.getLayoutProperty('tours', 'visibility') === 'none') return [];
        return placed.filter(function (g) {
          if (g.kind !== null && Math.abs(q.x - g.x) <= g.half[0] + by && Math.abs(q.y - g.y) <= g.half[1] + by) return true;
          if (!g.lead) return false;
          var x = g.x - g.lx, y = g.y - g.ly, t = Math.max(0, Math.min(1, ((q.x - g.lx) * x + (q.y - g.ly) * y) / (x * x + y * y || 1))); return Math.hypot(q.x - g.lx - t * x, q.y - g.ly - t * y) <= by + 5;
        }).map(function (g) { return { properties: tours[g.i].properties }; });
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
        if (lines !== true || !over) return;
        try { look(); show(); proof(); } catch (e) { noLines(e); }          // no sign, no line
      }
      // A browser that hands back an empty picture shows no warning
      function proof() {
        if (map.isMoving()) return;
        var g = placed.filter(function (g) { return g.kind !== null && g.x > 20 && g.y > 20 && g.x < box.clientWidth - 20 && g.y < box.clientHeight - 20; })[0]; if (!g) return;
        var r = over.width / box.clientWidth, d = pen.getImageData(Math.round((g.x - 12) * r), Math.round((g.y - 11) * r), Math.round(24 * r), Math.round(22 * r)).data, ink = 0;
        for (var i = 0; i < d.length; i += 4) if (d[i + 3] > 200) ink++;
        if (ink < d.length / 4 * 0.2) throw new Error('the danger signs are not drawn');
      }
      // A sheet that covers nearly all of the map leaves only slits between the buttons: then the small row of slope colors, and a popup left open behind the sheet, give their place to a sign, until the sheet closes (the key repeats those colors)
      var tucked = false;
      // The picture of the signs over every button and box, while one of them has no other place. It takes no taps
      function above(on) {
        var up = over.parentNode === document.body;
        if (on) { var m = box.getBoundingClientRect(); over.style.position = 'fixed'; over.style.left = m.left + 'px'; over.style.top = m.top + 'px'; over.style.zIndex = '2147483647'; if (!up) document.body.appendChild(over); }
        else if (up) { over.style.position = 'absolute'; over.style.left = over.style.top = '0'; over.style.zIndex = ''; map.getCanvas().insertAdjacentElement('afterend', over); }
      }
      function sheet() { return Array.prototype.some.call(document.querySelectorAll('.sheet'), function (e) { return !e.hidden && e.offsetHeight > 0; }); }
      function tuck(on) { tucked = on; document.querySelectorAll('.mini,.maplibregl-popup').forEach(function (e) { e.style.visibility = on ? 'hidden' : ''; }); }
      function look() {
        if (tucked && !sheet()) tuck(false);
        if (map.getLayoutProperty('tours', 'visibility') === 'none') { placed = []; above(false); return; }          // no sign without its line either
        var moving = map.isMoving(), step = moving ? 3 : 2, W = box.clientWidth, H = box.clientHeight, m = box.getBoundingClientRect(), top = map.getCanvas(), kept = [], wide = [], hid = hills(), fine = false;          // fine: the room is looked for in steps of 2 px, for the slits a sheet leaves
        function bare(x, y) {          // the map itself is on top here: no key, button or box
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = Math.min(W - 1, Math.round(x)), b = Math.min(H - 1, Math.round(y)), k = b * 4096 + a; return k in kept ? kept[k] : kept[k] = document.elementFromPoint(m.left + a + 0.5, m.top + b + 0.5) === top;          // to the pixel: a slit between two buttons is 8 px wide
        }
        function clear(x, y) {          // the same in steps of 4 px, for the room of a sign
          if (x < 0 || y < 0 || x >= W || y >= H) return false;
          var a = x >> 2, b = y >> 2, k = b * 4096 + a; return k in wide ? wide[k] : wide[k] = document.elementFromPoint(m.left + a * 4 + 2, m.top + b * 4 + 2) === top;
        }
        function shows(x, y) { return bare(x, y) || !moving && (bare(x - 3, y) || bare(x + 3, y) || bare(x, y - 3) || bare(x, y + 3)); }          // the line is some pixels wide
        function behind(x, y, at, here) {          // behind a ridge: only when the ground 2 px to every side says so too. here: this very spot alone
          return !!hid && (here ? [[0, 0]] : [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]]).every(function (d) { return hid(Math.max(0, Math.min(W - 1, x + d[0])), Math.max(0, Math.min(H - 1, y + d[1])), at); });
        }
        // Room for a whole sign and 6 px more on every side, with no key, button or box over any of it, and no other sign
        function whole(x, y, half, others) {
          for (var o = 0; o < others.length; o++) if (others[o].kind !== null && Math.abs(x - others[o].x) < half[0] + others[o].half[0] + 2 && Math.abs(y - others[o].y) < half[1] + others[o].half[1] + 2) return false;
          var w = half[0] + EDGE + (fine ? 1 : 2), h = half[1] + EDGE + (fine ? 1 : 2), nx = Math.ceil(w / (fine ? 2 : 4)), ny = Math.ceil(h / (fine ? 2 : 4));          // 2 px more, for the steps of 4
          if (x - w + 2 < 0 || y - h + 2 < 0 || x + w - 2 > W || y + h - 2 > H) return false;
          for (var a = 0; a <= nx; a++) for (var b = 0; b <= ny; b++) if (!(fine ? bare : clear)(Math.max(0, Math.min(W - 1, x - w + 2 * w * a / nx)), Math.max(0, Math.min(H - 1, y - h + 2 * h * b / ny)))) return false;
          return true;
        }
        var all = [];
        tours.forEach(function (f, i) {
          var c = f.geometry.coordinates, runs = [], run = null, gap = 0, b = map.project(c[0]), far = 0, lx = b.x, ly = b.y;
          for (var s = 1; s < c.length; s++) {
            var a = b; b = map.project(c[s]);
            var dx = b.x - a.x, dy = b.y - a.y, t0 = 0, t1 = 1;
            [[-dx, a.x + 3], [dx, W + 3 - a.x], [-dy, a.y + 3], [dy, H + 3 - a.y]].forEach(function (e) { if (!e[0]) { if (e[1] < 0) t1 = -1; } else if (e[0] < 0) t0 = Math.max(t0, e[1] / e[0]); else t1 = Math.min(t1, e[1] / e[0]); });
            if (!(t0 <= t1)) { run = null; continue; }
            if (t0 > 0) run = null;
            for (var j = 0, n = Math.max(1, Math.ceil(Math.hypot(dx, dy) * (t1 - t0) / step)); j <= n; j++) {
              var t = t0 + (t1 - t0) * j / n, x = a.x + dx * t, y = a.y + dy * t, here = between(c[s - 1], c[s], t);
              if (shows(x, y) && !behind(x, y, here)) {
                if (bare(x, y)) { if (gap * step > 8) run = null; gap = 0; } else gap++;          // only the edge of the line looks out beside a box: that does not join the stretches before and after it
                if (!run) runs.push(run = []); far += Math.hypot(x - lx, y - ly); lx = x; ly = y; run.push({ x: x, y: y, at: here, p: s - 1 + t, open: bare(x, y) && !behind(x, y, here, true), far: far });
              } else if (run && ++gap * step > 12) { run = null; gap = 0; }
            }
            if (t1 < 1) run = null;
          }
          // Each piece in the open gets a sign of its own, never hung on a spot under a button, past the edge or behind a ridge. A piece is cut wherever 8 px or more are not in the open; what only looks out
          // at an edge counts when it is 6 px long or no other piece is there
          runs.forEach(function (r) {
            var cut = [], piece = null;
            r.forEach(function (e, n) { if (!piece || piece.open !== e.open || e.far - r[n - 1].far > 5) { piece = []; piece.open = e.open; cut.push(piece); } piece.push(e); });
            var open = cut.filter(function (c) { return c.open; }), all1 = [];
            cut.forEach(function (c) {
              var before = all1[all1.length - 1];
              if (c.open && before && before.open && c[0].far - before[before.length - 1].far < 8) c.forEach(function (e) { before.push(e); });
              else if (c.open || c.length > 2 || !open.length && c.length === Math.max.apply(null, cut.map(function (q) { return q.length; }))) all1.push(c);
            });
            all1.forEach(function (c) { all.push({ i: i, r: c, size: c.length * step }); });
          });
        });
        function sized(k, by) { return [ROOM[k][0] * by, ROOM[k][1] * by]; }
        // The true spot on the line under a point of the screen: in 3D the middle of a long piece is not the middle of its picture
        function spot(i, e) {
          var c = tours[i].geometry.coordinates, k = Math.min(c.length - 2, Math.floor(e.p)), a = map.project(c[k]), b = map.project(c[k + 1]), dx = b.x - a.x, dy = b.y - a.y, lo = 0, hi = 1, at = e.at;
          if (Math.hypot(dx, dy) < 20) return at;
          for (var n = 0; n < 12; n++) { var t = (lo + hi) / 2, q; at = between(c[k], c[k + 1], t); q = map.project(at); if ((q.x - e.x) * dx + (q.y - e.y) * dy > 0) hi = t; else lo = t; }
          return at;
        }
        function put(run, e, x, y, k, half) { return { i: run.i, at: spot(run.i, e), lx: e.x, ly: e.y, dx: x - e.x, dy: y - e.y, x: x, y: y, kind: k, half: half, lead: Math.hypot(x - e.x, y - e.y) > 15 }; }
        // A sign of this very trail: a tap on it gives this trail's details. Another trail's sign counts only with a line that leads to it
        function has(run, others) { return others.some(function (g) { return g.kind !== null && g.i === run.i && run.r.some(function (e) { return Math.hypot(e.x - g.x, e.y - g.y) < 14; }) || g.run === run; }); }
        // The first place on a stretch with room, looked for from one spot of it outward
        function on(run, from, k, half, others, most) {
          for (var d = 0, n = run.r.length; d < n && d * step <= most; d++) for (var s = d ? -1 : 1; s <= 1; s += 2) { var e = run.r[from + s * d]; if (e && whole(e.x, e.y, half, others)) return put(run, e, e.x, e.y, k, half); }
          return null;
        }
        // words: signs with words too. extra: more than one sign on a long stretch. by: how big the small ones are
        function plan(words, extra, by) {
          var out = [], half = sized(0, by), poor = 0, none = false;
          if (moving && words) placed.forEach(function (g) {          // while the map moves a sign stays where it is for as long as it can
            if (g.kind === null) return;
            var q = map.project(g.at), x = q.x + g.dx, y = q.y + g.dy;
            var run = all.filter(function (a) { return a.i === g.i && a.r.some(function (e) { return Math.hypot(e.x - q.x, e.y - q.y) < 8; }); })[0];
            if (run && whole(x, y, g.half, out) && !out.some(function (o) { return o.i === g.i && Math.hypot(o.x - x, o.y - y) < 80; })) out.push({ i: g.i, at: g.at, lx: q.x, ly: q.y, dx: g.dx, dy: g.dy, x: x, y: y, kind: g.kind, half: g.half, lead: g.lead, run: g.lead ? run : null });
          });
          else if (words) all.forEach(function (run) { if (run.size < 60) return; var g = on(run, run.r.length >> 1, 1, ROOM[1], out, run.size / 3); if (g && run.r.some(function (e) { return Math.abs(e.x - g.x) > g.half[0] + 8 || Math.abs(e.y - g.y) > g.half[1] + 8; })) out.push(g);          // never a sign that hides the whole of its line
          });
          if (extra) all.forEach(function (run) {
            for (var n = Math.round(run.size / 150), j = 0; j < n; j++) {
              var from = Math.floor((j + 0.5) / n * run.r.length), e = run.r[from]; if (out.some(function (g) { return g.i === run.i && Math.hypot(g.x - e.x, g.y - e.y) < 75 + (g.kind ? 50 : 0); })) continue;
              var g = on(run, from, 0, half, out, 60); if (g) out.push(g);
            }
          });
          all.forEach(function (run) {
            if (has(run, out)) return;
            var mid = run.r.length >> 1, g = on(run, mid, 0, half, out, 1e9) || on(run, mid, 0, sized(0, 0.75), out, 1e9), ends = [run.r[mid], run.r[0], run.r[run.r.length - 1]];
            for (var far = 20; !g && far <= 48; far += 7) for (var k = 0; k < 16 && !g; k++) ends.forEach(function (e) { var x = e.x + far * Math.cos(k * Math.PI / 8), y = e.y + far * Math.sin(k * Math.PI / 8); if (!g && whole(x, y, half, out)) g = put(run, e, x, y, 0, half); });
            if (!g) {          // the nearest free place anywhere
              var spots = []; for (var x = 24; x < W - 20; x += 12) for (var y = fine ? 14 : 24; y < H - (fine ? 14 : 20); y += fine ? 3 : 12) spots.push([Math.hypot(x - ends[0].x, y - ends[0].y), x, y]);
              spots.sort(function (a, b) { return a[0] - b[0]; });
              for (var s = 0; s < spots.length && !g; s++) if (whole(spots[s][1], spots[s][2], half, out)) g = put(run, ends[0], spots[s][1], spots[s][2], 0, half);
              // Several slits beside one another, as between buttons, share a sign that is about as near: each has its own line to it. The same where no place is free on the whole map
              var far2 = function (o) { return Math.hypot(o.x - ends[0].x, o.y - ends[0].y); }, near = out.filter(function (o) { return o.kind !== null; }).sort(function (a, b) { return far2(a) - far2(b); })[0];
              if (near && (!g || far2(near) < far2(g) + 60)) { if (!g) poor++; g = put(run, ends[0], near.x, near.y, null, [0, 0]); g.lead = true; g.to = near; }
              else if (!g) {          // not one free place on the whole map: the sign lies over the buttons and boxes then (above), never under them
                poor++; none = true; var hf = sized(0, 0.75); g = put(run, ends[0], Math.max(hf[0] + 2, Math.min(W - hf[0] - 2, ends[0].x)), Math.max(hf[1] + 2, Math.min(H - hf[1] - 2, ends[0].y)), 0, hf);
              }
            }
            g.run = run; out.push(g);
          });
          return { out: out, poor: poor, none: none };
        }
        var got = plan(true, true, 1);
        if (got.poor) got = plan(false, false, 1);
        if (got.poor) got = plan(false, false, 0.75);
        if (got.poor) { fine = true; got = plan(false, false, 0.75); if (got.poor) got = plan(false, false, 0.65); }
        if (got.poor && !tucked && sheet()) { tuck(true); look(); return; }
        placed = got.out;
        above(got.none);
      }
      // A box or the key that opens, closes, fills or folds covers or uncovers lines: look again, soon and once more when it has settled
      var soonest = 0, later = 0, last = 0;
      function lookSoon() {
        clearTimeout(later); later = setTimeout(everyLine, 400);
        if (!soonest) soonest = setTimeout(function () { soonest = 0; last = Date.now(); everyLine(); }, Math.max(30, 150 - (Date.now() - last)));
      }
      new MutationObserver(lookSoon).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class', 'hidden', 'open'] });
