/* Trailcheat: a ski resort in the main map's 3D view and in "Look around": its lifts, its buildings and its trees.
   js/map3d.js loads this file when 3D opens at a resort that has a 3D ski map, and never before. The files are those of that ski map
   (ski/<name>/, the big ones in the storage: its page says where). Lifts in 3D are drawn by the ski maps' own code (ski/app/js/cable.js).
   Everything stands on the ground of THIS map (Terrain Tiles, 1.5x in 3D and 1x while standing), so the trees' own ground heights are not used.
   Trees, towers and buildings are at real height. When the resort is left, or 3D ends, all of it is given back. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !B.view3d || !B.heights || B.ski3d) return;
  var map = B.map, MC = maplibregl.MercatorCoordinate, LEGEND = window.LEGEND;
  var small = Math.min(window.innerWidth, window.innerHeight) < 600;
  var RESORTS = small ? 1 : 2;             // drawn at once: Snowbird and Alta are neighbours
  var MOST = small ? 52000 : 110000;       // trees of one resort. Its file is in random order: fewer trees are a thinner forest, not a missing one
  var NEAR = small ? 450 : 900, BUILT = small ? 6000 : 20000;      // buildings: metres from a lift, and how many pieces at most. Park City's file has the whole town, 21 MB
  var CELL = 300;                          // metres: trees are kept in squares, so that those out of sight cost nothing
  var CLEAR = 45;                          // metres around the eye without trees, or one tree would be all there is to see
  var NAMES = small ? 4 : 8, NAMES_FAR = 3500;
  var DEM = 13, WORLD = 256 * Math.pow(2, DEM);
  var STAND_FAR = 6000, CHAIRS_FAR = 900;  // metres from the eye: towers and cables, chairs

  var here = [];                           // the resorts being drawn: { s, ground, at, unit, cells, trees, lifts, stop }
  var cable = null, cableKey = '', gear = null, failed = false;

  function rgb(c) { return [1, 3, 5].map(function (i) { return parseInt(c.substr(i, 2), 16) / 255; }); }
  function standing() { return !!(B.stand && B.stand.on()); }
  function tall() { return map.terrain ? map.terrain.exaggeration : 1; }

  // ---- What may be drawn: the switches of the Layers panel, and the ski card's "Trails & roads"
  function wantTrees() { return B.layers.get('trees'); }
  function wantBuildings() { return B.layers.get('buildings'); }
  function wantLifts() { return B.layers.get('ski') && B.layers.shows('ski_lifts', {}); }
  function nameOf(s) { return s.resort || s.name; }        // as the runs and lifts of the map carry it

  // ---- The ground: the heights this map draws, for one resort, 2 bytes a spot
  function readGround(box, stop) {
    var H = B.heights, a = H.px(DEM, box[0], box[3]), b = H.px(DEM, box[2], box[1]);
    var x0 = Math.floor(a[0]) - 2, y0 = Math.floor(a[1]) - 2, x1 = Math.ceil(b[0]) + 3, y1 = Math.ceil(b[1]) + 3;
    var w = x1 - x0 + 1, h = y1 - y0 + 1, all = new Float32Array(w * h).fill(-9999);
    // Tiles that do not come (the edge of a saved area, a weak signal) are filled from the wider ones, as the map draws its own ground then
    function read(z) {
      var k = Math.pow(2, DEM - z), holes = false;
      return H.block(z, Math.floor(x0 / k), Math.floor(y0 / k), Math.ceil(x1 / k) + 1, Math.ceil(y1 / k) + 1, stop).then(function (m) {
        H.forget(m);
        for (var y = 0, i = 0; y < h; y++) for (var x = 0; x < w; x++, i++) {
          if (all[i] > -9000) continue;
          var X = (x + x0) / k - m.x, Y = (y + y0) / k - m.y, a = Math.floor(X), b = Math.floor(Y), u = X - a, v = Y - b, n = b * m.w + a;
          var p = m.a[n], q = u ? m.a[n + 1] : p, c = v ? m.a[n + m.w] : p, d = u && v ? m.a[n + m.w + 1] : u ? q : c;
          if (Math.min(p, q, c, d) < -9000) holes = true; else all[i] = (p * (1 - u) + q * u) * (1 - v) + (c * (1 - u) + d * u) * v;
        }
        return holes;
      }, function () { return true; }).then(function (more) {
        if (stop.aborted || !more) return;
        if (z <= 10) throw new Error('heights');           // a hole would drop trees and towers to the sea
        return read(z - 1);
      });
    }
    return read(DEM).then(function () {
      if (stop.aborted) return null;
      var low = 1e9, out = new Uint16Array(w * h), i;
      for (i = 0; i < all.length; i++) if (all[i] < low) low = all[i];
      for (i = 0; i < all.length; i++) out[i] = Math.round((all[i] - low) * 10);
      return { x: x0, y: y0, w: w, h: h, low: low, a: out };
    });
  }
  // Between the four closest, counted from the corner of a spot, as MapLibre draws the ground. x, y: MapLibre's 0 to 1 world
  function heightAt(g, x, y) {
    var X = x * WORLD - g.x, Y = y * WORLD - g.y;
    X = Math.max(0, Math.min(g.w - 1.001, X)); Y = Math.max(0, Math.min(g.h - 1.001, Y));
    var i = Math.floor(X), j = Math.floor(Y), u = X - i, v = Y - j, k = j * g.w + i, a = g.a;
    return g.low + ((a[k] * (1 - u) + a[k + 1] * u) * (1 - v) + (a[k + g.w] * (1 - u) + a[k + g.w + 1] * u) * v) / 10;
  }
  function holds(g, x, y) { x = x * WORLD - g.x; y = y * WORLD - g.y; return x >= 0 && y >= 0 && x < g.w - 1 && y < g.h - 1; }
  function groundAt(x, y) {                // metres, or null outside every resort here
    for (var i = 0; i < here.length; i++) if (here[i].ground && holds(here[i].ground, x, y)) return heightAt(here[i].ground, x, y);
    return null;
  }

  // ---- Loading one resort
  function get(url, stop, kind) {
    return fetch(url, { signal: stop }).then(function (r) { if (!r.ok) throw new Error(url + ' ' + r.status); return r[kind](); });
  }
  // A big file: from where the page says it is, or the copy saved with an area, which is kept under this site's address (js/offline.js)
  function big(R, files, name) {
    function ask(base) { return fetch(base + 'data/' + name, { signal: R.stop.signal }).then(function (r) { if (!r.ok) throw new Error(name + ' ' + r.status); return r; }); }
    return ask(files).catch(function (e) { if (files === R.s.at || R.stop.signal.aborted) throw e; return ask(R.s.at); });
  }
  function bring(s) {
    var c = new AbortController(), R = { s: s, stop: c, ground: null, trees: null, lifts: null };
    here.push(R);
    // Its page is the one place that says which version of the big files belongs to it. Without a signal: the saved ones, kept under this site's address.
    R.ready = get(s.at, c.signal, 'text').then(function (t) {
      var m = /data-files="(ski\/[a-z0-9-]+\/[0-9a-f]{12}\/)"/.exec(t);
      return m ? window.STORAGE + m[1] : s.at;
    }, function (e) { if (c.signal.aborted) throw e; return s.at; }).then(function (files) {
      return Promise.all([get(s.at + 'data/trees.geojson', c.signal, 'json'), get(s.at + 'data/lifts.geojson', c.signal, 'json')]).then(function (d) {
        var b = d[0].bounds.slice();
        d[1].features.forEach(function (f) { f.geometry.coordinates.forEach(function (p) { b = [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])]; }); });
        return readGround(b, c.signal).then(function (g) {
          if (c.signal.aborted) return;
          R.ground = g; R.lifts = d[1].features;
          refresh();
          buildings(R, files);
          return big(R, files, 'trees.bin').then(function (r) { return r.arrayBuffer(); }).then(function (t) { if (!c.signal.aborted) { plant(R, d[0], t); refresh(); } });
        });
      });
    }).catch(function (e) {
      if (c.signal.aborted) return;
      if (window.console) console.warn('ski3d: ' + e.message);
      lose(R); refresh();
    });
  }
  var tries = {};
  function lose(R) {                       // said on the screen; asked for again at a later move (see look()), and three times by itself: signal comes and goes in the hills
    if (R.lost) return;
    R.lost = Date.now();
    tries[R.s.id] = (tries[R.s.id] || 0) + 1;
    if (tries[R.s.id] <= 3) setTimeout(lookSoon, 11000 * tries[R.s.id]);
  }
  function drop(R) {
    R.stop.abort();
    here = here.filter(function (r) { return r !== R; });
    if (R.gl && R.buffer) R.gl.deleteBuffer(R.buffer);
    ['walls', 'roofs'].forEach(function (k) { gone('ski3d-' + k + '-' + R.s.id); });
    if (map.getSource('ski3d-built-' + R.s.id)) map.removeSource('ski3d-built-' + R.s.id);
    R.trees = R.ground = R.lifts = R.buffer = null;
  }
  function gone(id) { if (map.getLayer(id)) map.removeLayer(id); }

  // ---- Buildings: outlines with stepped roofs, as on the ski map. Never a name.
  function above() {                       // over every layer that lies on the ground: one in between would make the map draw the ground twice
    var L = map.getLayersOrder(), last = -1;
    L.forEach(function (id, i) { if (['background', 'fill', 'line', 'raster', 'hillshade'].indexOf(map.getLayer(id).type) >= 0) last = i; });
    return L[last + 1];
  }
  // The file is read piece by piece and only what stands near a lift is kept: never the whole of it in memory.
  function nearby(R, answer) {
    var spots = {}, size = NEAR / 111000, squeeze = Math.cos(R.s.box[1] * Math.PI / 180), kept = [];
    function key(x, y) { return Math.floor(x * squeeze / size) + '/' + Math.floor(y / size); }
    R.lifts.forEach(function (f) {
      f.geometry.coordinates.forEach(function (p, i, all) {
        var q = all[Math.max(0, i - 1)], n = Math.ceil(Math.hypot(p[0] - q[0], p[1] - q[1]) / size * 2) || 1;
        for (var k = 0; k < n; k++) { var x = q[0] + (p[0] - q[0]) * (k + 1) / n, y = q[1] + (p[1] - q[1]) * (k + 1) / n; (spots[key(x, y)] = spots[key(x, y)] || []).push([x, y]); }
      });
    });
    function far(p) {                      // to the nearest lift, in parts of NEAR
      var best = 9;
      for (var a = -1; a <= 1; a++) for (var b = -1; b <= 1; b++) (spots[key(p[0] + a * size / squeeze, p[1] + b * size)] || []).forEach(function (q) { best = Math.min(best, Math.hypot((p[0] - q[0]) * squeeze, p[1] - q[1]) / size); });
      return best;
    }
    function take(text) {
      var at = /"coordinates": ?\[\[\[(-?[\d.]+), ?(-?[\d.]+)/.exec(text), d = at ? far([+at[1], +at[2]]) : 9, end = text.lastIndexOf('}');
      if (d > 1) return;
      for (; end > 0; end = text.lastIndexOf('}', end - 1)) { try { kept.push([d, JSON.parse(text.slice(0, end + 1))]); return; } catch (e) { /* the end of the file hangs on the last one */ } }
    }
    return answer.then(function (r) {
      var from = r.body.getReader(), words = new TextDecoder(), rest = '', mark = /(?=\{"type": ?"Feature",)/;
      return (function more() {
        return from.read().then(function (x) {
          rest += x.done ? words.decode() : words.decode(x.value, { stream: true });
          var list = rest.split(mark);
          rest = x.done ? '' : list.pop();
          list.forEach(function (t) { if (t.indexOf('{"type"') === 0 && /"Feature",/.test(t.slice(0, 20))) take(t); });
          return x.done ? null : more();
        });
      })();
    }).then(function () {
      if (kept.length > BUILT) kept = kept.sort(function (a, b) { return a[0] - b[0]; }).slice(0, BUILT);
      R.walls = [];
      return { type: 'FeatureCollection', features: kept.map(function (k) {
        var f = k[1], b = box(f);
        if (f.properties.k === 'wall') R.walls.push(b);
        f.properties = { k: f.properties.k, lo: f.properties.lo, hi: f.properties.hi, mx: (b[0] + b[2]) / 2, my: (b[1] + b[3]) / 2 };
        return f;
      }) };
    });
  }
  // The building one stands in, or right against, is left out while standing: its walls would be all there is to see
  function box(f) {
    var b = [180, 90, -180, -90];
    f.geometry.coordinates[0].forEach(function (p) { b = [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])]; });
    return b;
  }
  function around() {
    var e = eyeAt(), pad = 4 / 111000;
    here.forEach(function (R) {
      if (!R.walls) return;
      var id = R.s.id, c = e && new MC(e.x, e.y, 0).toLngLat(), hide = c ? R.walls.filter(function (b) { return c.lng > b[0] - pad * 1.4 && c.lng < b[2] + pad * 1.4 && c.lat > b[1] - pad && c.lat < b[3] + pad; }) : [], key = hide.join(';');
      if (key === (R.hidden || '')) return;
      R.hidden = key;
      [['walls', 'wall'], ['roofs', 'roof']].forEach(function (k) {
        if (map.getLayer('ski3d-' + k[0] + '-' + id)) map.setFilter('ski3d-' + k[0] + '-' + id, ['all', ['==', ['get', 'k'], k[1]]].concat(hide.map(function (b) {
          return ['!', ['all', ['>=', ['get', 'mx'], b[0]], ['<=', ['get', 'mx'], b[2]], ['>=', ['get', 'my'], b[1]], ['<=', ['get', 'my'], b[3]]]];
        })));
      });
    });
  }
  function buildings(R, files) {
    return nearby(R, big(R, files, 'buildings.geojson')).then(function (d) { if (!R.stop.signal.aborted && B.view3d.on()) { build(R, d); show(); } })
      .catch(function (e) { if (R.stop.signal.aborted) return; if (window.console) console.warn('ski3d: ' + e.message); lose(R); say(); });
  }
  function build(R, data) {
    var src = 'ski3d-built-' + R.s.id, before = map.getLayer('ski3d-trees') ? 'ski3d-trees' : above();
    if (map.getSource(src)) return;
    map.addSource(src, { type: 'geojson', data: data, tolerance: 0, maxzoom: 17,
      attribution: 'Buildings at ski areas: © OpenStreetMap, <a href="/sources#buildings" target="_blank">USA Structures</a>' });
    [['walls', 'wall', LEGEND.building.color], ['roofs', 'roof', LEGEND.building.roof]].forEach(function (k) {
      map.addLayer({ id: 'ski3d-' + k[0] + '-' + R.s.id, type: 'fill-extrusion', source: src, minzoom: 13, filter: ['==', ['get', 'k'], k[1]],
        layout: { visibility: wantBuildings() ? 'visible' : 'none' },
        paint: { 'fill-extrusion-color': k[2], 'fill-extrusion-base': ['get', 'lo'], 'fill-extrusion-height': ['get', 'hi'], 'fill-extrusion-vertical-gradient': k[1] === 'wall' } }, before);
    });
  }

  // ---- Trees: one small fir drawn many times, as on the ski map (ski/app/js/explore.js), but on this map's ground and by squares
  function plant(R, about, file) {
    var b = about.bounds, p = MC.fromLngLat([b[0], b[1]]), q = MC.fromLngLat([b[2], b[3]]), unit = p.meterInMercatorCoordinateUnits();
    var from = new Uint16Array(file, 0, Math.floor(file.byteLength / 8) * 4), n = Math.min(from.length / 4, about.n, MOST);
    var w = (q.x - p.x) / unit, h = (q.y - p.y) / unit, cols = Math.max(1, Math.ceil(w / CELL)), rows = Math.max(1, Math.ceil(-h / CELL)), count = new Uint32Array(cols * rows + 1), cell = new Int32Array(n), i, k, c;
    var first = here.filter(function (o) { return o !== R && o.trees; })[0], F = first && first.trees, g = R.ground, low = g.low;
    for (i = 0; i < n; i++) {
      var x = from[i * 4] / 65535, y = from[i * 4 + 1] / 65535;
      // Two resorts can share a slope: its trees are drawn once
      if (F) { var fx = (p.x + x * (q.x - p.x) - F.x) / F.unit, fy = (p.y + y * (q.y - p.y) - F.y) / F.unit; if (fx > 0 && fx < F.w && fy < 0 && fy > F.h) { cell[i] = -1; R.less = first; continue; } }
      cell[i] = Math.min(rows - 1, Math.floor(y * rows)) * cols + Math.min(cols - 1, Math.floor(x * cols));
      count[cell[i] + 1]++;
    }
    for (c = 0; c < cols * rows; c++) count[c + 1] += count[c];
    var at = count.slice(), out = new Uint16Array(count[cols * rows] * 4), cells = [], min = new Float32Array(cols * rows).fill(1e9), max = new Float32Array(cols * rows).fill(-1e9);
    for (i = 0; i < n; i++) {
      if ((c = cell[i]) < 0) continue;
      var z = heightAt(g, p.x + from[i * 4] / 65535 * (q.x - p.x), p.y + from[i * 4 + 1] / 65535 * (q.y - p.y));
      k = at[c]++ * 4;
      out[k] = from[i * 4]; out[k + 1] = from[i * 4 + 1]; out[k + 2] = Math.round((z - low) * 20); out[k + 3] = from[i * 4 + 3];
      if (z < min[c]) min[c] = z; if (z > max[c]) max[c] = z;
    }
    for (c = 0; c < cols * rows; c++) if (count[c + 1] > count[c]) cells.push({ first: count[c], n: count[c + 1] - count[c],
      x: ((c % cols) + 0.5) * w / cols, y: (Math.floor(c / cols) + 0.5) * h / rows, lo: min[c], hi: max[c] + 25 });
    R.trees = { data: out, n: out.length / 4, cells: cells, x: p.x, y: p.y, unit: unit, w: w, h: h, low: low, r: Math.hypot(w / cols, h / rows) / 2 + 5 };
  }
  // Metres from a corner of the resort, in double numbers, or everything shakes. MapLibre 4.7.1 counts height from the ground in the middle of the map.
  function matrix(m, x, y, unit) {
    var M = new Float64Array(16), up = MC.fromLngLat(map.getCenter()).meterInMercatorCoordinateUnits(), e = map.transform.elevation || 0, i;
    for (i = 0; i < 4; i++) { M[i] = m[i] * unit; M[4 + i] = m[4 + i] * unit; M[8 + i] = m[8 + i] * up; M[12 + i] = m[i] * x + m[4 + i] * y + m[12 + i] - m[8 + i] * up * e; }
    return M;
  }
  function eyeAt() { return standing() && B.stand.eye ? B.stand.eye() : null; }
  function program(gl, v, f) {
    var p = gl.createProgram();
    [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]].forEach(function (k) { var s = gl.createShader(k[0]); gl.shaderSource(s, '#version 300 es\n' + k[1]); gl.compileShader(s); gl.attachShader(p, s); gl.deleteShader(s); });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    return p;
  }
  function forest() {
    var prog, shape, vao, u = {}, part = [], tint = rgb(LEGEND.tree.color), gl;
    function cones(list, K) {              // each: bottom, top, how wide
      var c = [];
      list.forEach(function (y, q) {
        for (var i = 0; i < K; i++) {
          var a = (i + q / 2) / K * 2 * Math.PI, e = a + 2 * Math.PI / K, s = 1 + 0.38 * Math.cos((a + e) / 2 + Math.PI * 0.75);          // lit from the north-west, like the slopes
          c.push(Math.cos(a) * y[2], Math.sin(a) * y[2], y[0], s, Math.cos(e) * y[2], Math.sin(e) * y[2], y[0], s, 0, 0, y[1], s * 1.12);
        }
      });
      return c;
    }
    return {
      id: 'ski3d-trees', type: 'custom', renderingMode: '3d',
      onAdd: function (m, g) {
        gl = g;
        try {
          prog = program(gl, 'precision highp float;layout(location=0) in vec4 c;layout(location=1) in vec4 t;uniform mat4 m;uniform vec4 box;uniform vec4 eye;uniform vec3 tint;out vec3 col;const vec3 HAZE=vec3(.80,.86,.90);void main(){' +
            'vec2 at=t.xy*box.xy;if(eye.z>0.&&distance(at,eye.xy)<eye.z){gl_Position=vec4(2.,2.,2.,1.);return;}' +
            'float h=t.w*655.35;float r=clamp(h*.28,1.5,4.2)*eye.w;float k=fract(dot(floor(t.xy*65535.),vec2(.618,.414)));' +
            'gl_Position=m*vec4(at+c.xy*r,(box.z+t.z*3276.75)*box.w-1.5+c.z*(h+1.5),1.);col=tint*mix(.72,1.28,k)*c.w*(.72+.5*c.z);if(eye.z>0.)col=mix(col,HAZE,min(.45,distance(at,eye.xy)/9000.));}',
          'precision mediump float;in vec3 col;out vec4 f;void main(){f=vec4(col,1.);}');
        } catch (e) { prog = null; if (window.console) console.warn('ski3d trees: ' + e.message); return; }
        ['m', 'box', 'eye', 'tint'].forEach(function (k) { u[k] = gl.getUniformLocation(prog, k); });
        // Near ones have three layers of branches; far ones, a few pixels high, are one plain cone.
        var all = [];
        [cones([[0.06, 0.56, 1], [0.32, 0.79, 0.74], [0.6, 1, 0.46]], 6), cones([[0.06, 0.62, 1], [0.4, 1, 0.66]], 4), cones([[0.06, 1, 0.9]], 3)].forEach(function (c) { part.push([all.length / 4, c.length / 4]); all = all.concat(c); });
        shape = gl.createBuffer(); vao = gl.createVertexArray();
        gl.bindVertexArray(vao);
        gl.bindBuffer(gl.ARRAY_BUFFER, shape); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(all), gl.STATIC_DRAW);
        gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
        gl.enableVertexAttribArray(1); gl.vertexAttribDivisor(1, 1);
        gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
        map.painter.context.setDirty();
      },
      onRemove: function () {
        if (prog) { gl.deleteProgram(prog); gl.deleteBuffer(shape); gl.deleteVertexArray(vao); }
        here.forEach(function (R) { if (R.buffer) { gl.deleteBuffer(R.buffer); R.buffer = null; } });
      },
      render: function (g, m) {
        if (!prog || !wantTrees() || map.getZoom() < 12) return;
        var e = eyeAt(), ex = tall(), H = map.transform.height, drawn = 0;
        if (standing() && !e) return;                      // still arriving: the camera hangs over the spot for a moment
        gl.useProgram(prog); gl.bindVertexArray(vao); gl.disable(gl.CULL_FACE); gl.uniform3fv(u.tint, tint);
        here.forEach(function (R) {
          var T = R.trees;
          if (!T) return;
          if (!R.buffer) {
            if (!T.data) return;
            R.gl = gl; R.buffer = gl.createBuffer();
            gl.bindBuffer(gl.ARRAY_BUFFER, R.buffer); gl.bufferData(gl.ARRAY_BUFFER, T.data, gl.STATIC_DRAW);
            T.data = null;                                 // the graphics card has it now
          }
          var M = matrix(m, T.x, T.y, T.unit), row = [0, 1, 3].map(function (i) { return Math.hypot(M[i], M[4 + i], M[8 + i]); }), now = null;
          gl.bindBuffer(gl.ARRAY_BUFFER, R.buffer);
          gl.uniformMatrix4fv(u.m, false, new Float32Array(M)); gl.uniform4f(u.box, T.w, T.h, T.low, ex);
          function draw() {
            if (!now) return;
            gl.uniform4f(u.eye, e ? (e.x - T.x) / T.unit : 0, e ? (e.y - T.y) / T.unit : 0, e ? CLEAR : 0, now.wide);
            gl.vertexAttribPointer(1, 4, gl.UNSIGNED_SHORT, true, 0, now.first * 8);
            gl.drawArraysInstanced(gl.TRIANGLES, part[now.k][0], part[now.k][1], now.n);
            drawn += now.n; now = null;
          }
          T.cells.forEach(function (c) {
            var z = (c.lo + c.hi) / 2 * ex, r = Math.hypot(T.r, (c.hi - c.lo) / 2 * ex);
            var x = M[0] * c.x + M[4] * c.y + M[8] * z + M[12], y = M[1] * c.x + M[5] * c.y + M[9] * z + M[13], w = M[3] * c.x + M[7] * c.y + M[11] * z + M[15];
            if (w < -r * row[2] || Math.abs(x) > w + r * (row[0] + row[2]) || Math.abs(y) > w + r * (row[1] + row[2])) { draw(); return; }      // out of sight
            // How many pixels ten metres are there. Under four, fewer and wider trees: the forest looks the same
            var px = 10 * row[1] / Math.max(1e-6, w - r * row[2] * 0.7) * H / 2, k = px < 0 || px > 26 ? 0 : px > 9 ? 1 : 2, part1 = px > 0 && px < 4 ? Math.max(0.35, px / 4) : 1, n = Math.ceil(c.n * part1);
            if (now && part1 === 1 && now.k === k && now.wide === 1 && now.first + now.n === c.first) { now.n += n; return; }
            draw();
            now = { first: c.first, n: n, k: k, wide: part1 === 1 ? 1 : Math.min(1.5, 1 / Math.sqrt(part1)) };
          });
          draw();
        });
        gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
        B.ski3d.drawn = drawn;
      }
    };
  }

  // ---- Lifts. The ski maps' own code works out where each cable hangs and which stations stand there; in 3D it draws them too.
  var code = null, turns = 0, badKey = '';
  function cableCode() {
    if (!code) code = new Promise(function (ok, no) {
      if (window.SkiCable) { ok(); return; }
      var s = document.createElement('script');
      s.src = 'ski/app/js/cable.js';
      s.onerror = function () { code = null; s.remove(); no(new Error('cable.js')); };      // asked for again at a later move
      s.onload = function () { if (window.SkiCable) ok(); else s.onerror(); };
      document.head.appendChild(s);
    });
    return code;
  }
  function hung() { var off = B.skiSummer ? B.skiSummer() : ''; return wantLifts() ? here.filter(function (R) { return R.lifts && R.ground && nameOf(R.s) !== off; }) : []; }
  function hang() {                        // one set of cables for all resorts here, made again for each height of the hills
    var lifts = [], had = {}, ex = tall(), ours = hung();
    ours.forEach(function (R) { R.lifts.forEach(function (f) { var k = f.properties.osm_id; if (k && had[k]) return; had[k] = 1; lifts.push(f); }); });
    var key = lifts.length ? ours.map(function (R) { return R.s.id; }).join() + '/' + ex : '', turn;
    if (key === cableKey) return;
    unhang();
    if (!key || key === badKey) return;    // it failed just now: the flat lines stay, see look()
    cableKey = key; turn = ++turns;
    cableCode().then(function () {
      if (turn !== turns || cableKey !== key || !B.view3d.on()) return;      // another resort or height was asked for meanwhile
      var made = [], me = { ex: ex, ready: false, gone: false, lifts: lifts, key: key, names: ours.map(function (R) { return nameOf(R.s); }) };
      function ground(p) { var c = MC.fromLngLat(p), g = groundAt(c.x, c.y); return (g === null ? map.transform.elevation / ex : g) * ex; }
      var inner = window.SkiCable({ map: map, lifts: lifts, ground: ground, color: LEGEND.skiLift.color, signs: 'ski/app/img/' });
      inner.show(true);
      me.inner = inner; me.ground = ground;
      me.layer = { id: 'ski3d-lifts', type: 'custom', renderingMode: '3d',
        onAdd: function (m, gl) {
          me.gl = gl;
          // It was written for a page it never leaves. Here what it makes is written down, to give it back, and its layers get our names.
          // Its pictures can arrive after 3D was left: from then on nothing it asks for reaches the graphics card.
          var noted = new Proxy(gl, { get: function (t, k) {
            var v = t[k];
            return typeof v !== 'function' ? v : function () {
              if (me.gone) return null;
              var r = v.apply(t, arguments);
              if (/^create/.test(k)) made.push([k.replace('create', 'delete'), r]);
              if (k === 'linkProgram' && !t.getProgramParameter(arguments[0], t.LINK_STATUS)) me.broken = 'the lifts cannot be drawn on this graphics card';
              return r;
            };
          } });
          inner.onAdd({ painter: { context: { setDirty: function () { if (!me.gone) map.painter.context.setDirty(); } } }, triggerRepaint: function () { if (!me.gone) map.triggerRepaint(); },
            addSource: function (id, o) { if (!me.gone) map.addSource('ski3d-' + id, o); },
            addLayer: function (l) {
              if (me.gone) return;
              l.id = 'ski3d-' + l.id; l.source = 'ski3d-' + l.source;
              l.layout = { visibility: wantLifts() ? 'visible' : 'none' };
              map.addLayer(l, 'ski3d-lifts');
              setTimeout(function () {
                if (me.gone) return;
                inner.spans().forEach(function (L) { lower(L, ground, lifts); });
                me.ready = true; show();
              }, 0);
            } }, noted);
          if (me.broken) setTimeout(function () { if (!me.gone) fail(me.key, new Error(me.broken)); }, 0);
        },
        onRemove: function () { me.gone = true; lifts.length = 0; made.forEach(function (x) { me.gl[x[0]](x[1]); }); made = []; if (gear) { gear.free(); gear = null; } },
        render: function (gl, m) {
          if (!me.ready || !wantLifts()) return;
          if (!standing()) { inner.render(gl, m); return; }
          var e = eyeAt();
          if (!e || ex !== 1) return;
          if (!gear || Math.hypot(gear.eye.x - e.x, gear.eye.y - e.y) > 1e-9) { if (gear) gear.free(); gear = null; try { gear = ironwork(gl, inner.spans(), e); } catch (x) { me.ready = false; setTimeout(function () { if (!me.gone) fail(me.key, x); }, 0); return; } }
          gear.draw(m);
        } };
      cable = me;
      map.addLayer(me.layer, map.getLayer('ski3d-trees') ? undefined : above());
      if (map.getLayer('ski3d-trees')) map.moveLayer('ski3d-lifts', 'ski3d-trees');
    }).catch(function (e) { if (turn === turns && cableKey === key) fail(key, e); });
  }
  function fail(key, e) {                  // no cables: the flat red lines come back, and it is said. Tried again at a later move
    if (window.console) console.warn('ski3d: ' + e.message);
    unhang();
    badKey = key; failed = Date.now();
    show();
  }
  function unhang() {
    cableKey = '';
    flatLifts([]);
    if (!cable) return;
    cable.gone = true; cable.lifts.length = 0;
    gone('ski3d-lifts'); gone('ski3d-stations');
    if (map.getSource('ski3d-stations')) map.removeSource('ski3d-stations');
    cable = null;
  }
  // The ski maps draw the usual tower at 1.5x, as their hills. Here it gets its usual real height (11 m, 7.5 m without chairs), or more where the cable would come too near the ground.
  function lower(L, ground, lifts) {
    if (!L.towers) return;
    var P = L.pts, less = L.f.properties.seats ? 5 : 3.5, room = L.f.properties.seats ? 6 : 4;
    var c = lifts[0].geometry.coordinates[0], at = MC.fromLngLat([c[0], c[1]]), unit = at.meterInMercatorCoordinateUnits();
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
  function ironwork(gl, spans, e) {
    var data = [], RED = rgb(LEGEND.skiLift.color), GREY = [0.36, 0.41, 0.46], DARK = [0.13, 0.17, 0.2], PALE = [0.93, 0.94, 0.95];
    var o = MC.fromLngLat([cable.lifts[0].geometry.coordinates[0][0], cable.lifts[0].geometry.coordinates[0][1]]), unit = o.meterInMercatorCoordinateUnits();
    var ex = (e.x - o.x) / unit, ey = (e.y - o.y) / unit, sun = [-0.45, -0.45, 0.77];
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
    spans.forEach(function (L) {
      var P = L.pts, type = L.f.properties.type || '', seats = L.f.properties.seats, carpet = /carpet/i.test(type), cabin = /gondola|tram|cabin/i.test(type), tram = /tram/i.test(type);
      var side = seats || cabin ? 2.7 : 1.1, all = P[P.length - 1][3], i, j, end;
      if (!P.some(function (p) { return near(p) < STAND_FAR; })) return;
      if (carpet) {                        // a moving carpet: a low red belt that follows the snow
        for (i = 1; i < P.length; i++) for (var m = Math.max(1, Math.ceil((P[i][3] - P[i - 1][3]) / 10)), was = null, k0 = 0; k0 <= m; k0++) {
          var at = [P[i - 1][0] + (P[i][0] - P[i - 1][0]) * k0 / m, P[i - 1][1] + (P[i][1] - P[i - 1][1]) * k0 / m];
          at.push(cable.ground(new MC(o.x + at[0] * unit, o.y + at[1] * unit, 0).toLngLat()) + 0.4);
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
      for (i = 1; i < line.length; i++) [-side, side].forEach(function (w) { bar(add(line[i - 1].p, mul(line[i - 1].v, w)), add(line[i].p, mul(line[i].v, w)), 0.035, 1.7, RED); });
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
    var n = data.length / 10, prog, buf = gl.createBuffer(), vao = gl.createVertexArray(), um, uf;
    prog = program(gl, 'precision highp float;layout(location=0) in vec3 c;layout(location=1) in vec4 q;layout(location=2) in vec3 k;uniform mat4 m;uniform float f;out vec3 col;void main(){' +
      'float w=(m*vec4(c,1.)).w;gl_Position=m*vec4(c+q.xyz*clamp(q.w*w*f,1.,60.),1.);col=k;}', 'precision mediump float;in vec3 col;out vec4 f;void main(){f=vec4(col,1.);}');
    um = gl.getUniformLocation(prog, 'm'); uf = gl.getUniformLocation(prog, 'f');
    gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
    [[0, 3, 0], [1, 4, 12], [2, 3, 28]].forEach(function (x) { gl.enableVertexAttribArray(x[0]); gl.vertexAttribPointer(x[0], x[1], gl.FLOAT, false, 40, x[2]); });
    gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
    data = null;
    return {
      eye: { x: e.x, y: e.y }, n: n,
      draw: function (m) {
        var M = matrix(m, o.x, o.y, unit);
        gl.useProgram(prog); gl.bindVertexArray(vao); gl.disable(gl.CULL_FACE);
        gl.uniformMatrix4fv(um, false, new Float32Array(M)); gl.uniform1f(uf, 2 / map.transform.height / Math.hypot(M[1], M[5], M[9]));
        gl.drawArrays(gl.TRIANGLES, 0, n); gl.bindVertexArray(null);
      },
      free: function () { gl.deleteProgram(prog); gl.deleteBuffer(buf); gl.deleteVertexArray(vao); }
    };
  }

  // ---- Names of the lifts while standing: the names on the map lie on the ground and are off there (js/stand.js)
  var signs = document.createElement('div'), named = [], thinking = 0, thought = null;
  signs.className = 'stand-peaks'; signs.setAttribute('aria-hidden', 'true');
  map.getContainer().appendChild(signs);
  var met = null;                          // the eye that around() last looked from
  function clearNames() { met = null; signs.textContent = ''; named = []; thought = null; }
  function seen(e, x, y, z) {              // is there no ground between the eye and a point (heights at 1x)?
    var dx = x - e.x, dy = y - e.y, len = Math.hypot(dx, dy) * e.m, n = Math.min(160, Math.ceil(len / 15));
    for (var i = 1; i < n; i++) { var t = i / n, g = groundAt(e.x + dx * t, e.y + dy * t); if (g !== null && g > e.alt + (z - e.alt) * t) return false; }
    return true;
  }
  function think() {
    thinking = 0;
    var e = eyeAt(), lifts = cable && cable.ready && cable.ex === 1 && wantLifts() ? cable.inner.spans() : null;
    clearNames();
    if (!e || !lifts) return;
    var o = MC.fromLngLat([cable.lifts[0].geometry.coordinates[0][0], cable.lifts[0].geometry.coordinates[0][1]]), unit = o.meterInMercatorCoordinateUnits();
    lifts.forEach(function (L) {
      var name = L.f.properties.name, best = null;
      if (!name || /carpet|conveyor/i.test(L.f.properties.type + name)) return;
      L.pts.forEach(function (p, i) {      // the nearest tower or station in sight, but not one right overhead
        var x = o.x + p[0] * unit, y = o.y + p[1] * unit, d = Math.hypot(x - e.x, y - e.y) * e.m, way = Math.atan2(x - e.x, e.y - y) * 180 / Math.PI;
        if (d < 40 || d > NAMES_FAR || Math.abs(((way - e.head) % 360 + 540) % 360 - 180) > e.half) return;
        if ((!best || d < best.d) && seen(e, x, y, p[2])) best = { d: d, x: x, y: y, z: p[2] + 1.5 };
      });
      if (!best) return;
      best.el = document.createElement('div'); best.el.className = 'stand-peak stand-lift';
      best.el.innerHTML = '<b></b><i></i>'; best.el.firstChild.textContent = 'Lift: ' + name;
      signs.appendChild(best.el);
      named.push(best);
    });
    named.sort(function (a, b) { return a.d - b.d; });
    named.forEach(function (n) { n.w = n.el.offsetWidth; });
    thought = e.head;
    placeNames();
  }
  function soon() { if (!thinking) thinking = setTimeout(think, 280); }
  function placeNames() {
    var e = eyeAt(), tr = map.transform, n = 0, taken = [];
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
      if (p && n < NAMES && p.x > 4 && p.x < tr.width - 4 && p.y > 40 && p.y < tr.height - 100) for (var i = 0; i < 9 && !ok; i++) {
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
  map.on('render', function () {
    if (!here.length || !standing()) return;
    var e = eyeAt();
    if (e && (!met || met.x !== e.x || met.y !== e.y)) { met = { x: e.x, y: e.y }; setTimeout(around, 0); }
    if (e && (thought === null || Math.abs(((e.head - thought) % 360 + 540) % 360 - 180) > 6)) soon();
    placeNames();
  });

  // ---- The flat red line of a lift whose cable hangs in the air is not drawn. It stays there for a tap.
  var FLAT = { 'ski-lift-case': 0.9, 'ski-lifts': 1 };
  function flatLifts(names) {
    var is = ['in', ['get', 'resort'], ['literal', names]];
    Object.keys(FLAT).forEach(function (id) {
      if (!map.getLayer(id)) return;
      var want = names.length ? ['case', is, 0, FLAT[id]] : FLAT[id];
      if (JSON.stringify(map.getPaintProperty(id, 'line-opacity')) !== JSON.stringify(want)) map.setPaintProperty(id, 'line-opacity', want);
    });
    B.limit('ski3d', 'ski-chairs', names.length ? ['!', is] : null);
  }
  // While standing, a run is a thin line in the snow, about 3 m wide at one's feet, not a road: the widths of the map are made for looking down
  var RUNS = {}, thin = false;
  function thinRuns(yes) {
    if (yes === thin) return;
    thin = yes;
    [['ski-runs', 0.5], ['ski-case', 0.45]].forEach(function (k) {
      if (!map.getLayer(k[0])) return;
      if (yes) RUNS[k[0]] = map.getPaintProperty(k[0], 'line-width');
      map.setPaintProperty(k[0], 'line-width', yes ? RUNS[k[0]].map(function (v, i) { return i > 3 && i % 2 === 0 ? v * k[1] : v; }) : RUNS[k[0]]);
    });
  }
  function show() {                        // follow the switches
    thinRuns(standing());
    around();
    hang();
    var lifts = wantLifts(), on = lifts && cable && cable.ready && cable.key === cableKey;      // only the cables that hang now hide a flat line, and only their own
    flatLifts(on ? cable.names : []);
    [['ski3d-stations', lifts]].concat([].concat.apply([], here.map(function (R) { return [['ski3d-walls-' + R.s.id, wantBuildings()], ['ski3d-roofs-' + R.s.id, wantBuildings()]]; })),
      [['ski3d-credit', wantTrees() && here.some(function (R) { return R.trees; })]]).forEach(function (k) {
      if (map.getLayer(k[0]) && (map.getLayoutProperty(k[0], 'visibility') !== 'none') !== !!k[1]) map.setLayoutProperty(k[0], 'visibility', k[1] ? 'visible' : 'none');
    });
    if (standing()) soon();
    say();
    map.triggerRepaint();
  }
  function say() {
    var lost = failed || here.some(function (R) { return R.lost; }), trees = wantTrees() && here.some(function (R) { return R.trees; });
    if (B.view3d.also) B.view3d.also(lost ? 'Some lifts, trees or buildings did not load' : trees ? 'Trees approximate' : '');
    var p = document.querySelector('#stand-text + .stand-small'), s = document.getElementById('stand-trees');
    if (!p) return;
    if (!s) { s = document.createElement('span'); s.id = 'stand-trees'; p.appendChild(s); }
    s.textContent = !here.length || !standing() ? '' : lost ? ' Some lifts, trees or buildings did not load here.' : trees ? ' Drawn trees are approximate; none within ' + B.units.height(CLEAR) + ' of you.' : '';
  }

  function refresh() {
    if (!B.view3d.on()) return;
    if (here.some(function (R) { return R.trees; }) && !map.getLayer('ski3d-trees')) {
      if (!map.getSource('ski3d-credit')) {
        // An empty layer: the map names the sources of what it draws, and trees are drawn by hand
        map.addSource('ski3d-credit', { type: 'geojson', data: { type: 'FeatureCollection', features: [] },
          attribution: 'Trees: <a href="/sources#trees" target="_blank">Meta and World Resources Institute</a> (CC BY 4.0), USGS, USDA NAIP' });
        map.addLayer({ id: 'ski3d-credit', type: 'symbol', source: 'ski3d-credit' });
      }
      map.addLayer(forest(), map.getLayer('ski3d-stations') ? 'ski3d-stations' : map.getLayer('ski3d-lifts') ? 'ski3d-lifts' : above());
    }
    show();
  }
  function clear() {
    thinRuns(false);
    here.slice().forEach(drop);
    unhang();
    failed = false; badKey = '';
    gone('ski3d-trees'); gone('ski3d-credit');
    if (map.getSource('ski3d-credit')) map.removeSource('ski3d-credit');
    clearNames();
    say();
  }

  // ---- Which resorts: those the middle of the map is in, or near
  var away = B.skiAway;                    // js/map3d.js
  function look() {
    if (!B.view3d.on()) { if (here.length) clear(); return; }
    var c = map.getCenter(), z = map.getZoom();
    if (map.isMoving() && !standing()) return;
    var want = z < 11.8 ? [] : B.ski.filter(function (s) { return away(s, c) < B.skiReach * (here.some(function (R) { return R.s === s; }) ? B.skiKeep : 1); }).sort(function (a, b) { return away(a, c) - away(b, c); }).slice(0, RESORTS);
    if (!want.length) { if (here.length) clear(); return; }
    var changed = false, late = Date.now() - 10000;
    here.slice().forEach(function (R) { if (want.indexOf(R.s) < 0 || R.lost && R.lost < late) { drop(R); changed = true; } });
    here.slice().forEach(function (R) { if (R.less && here.indexOf(R.less) < 0) { drop(R); changed = true; } });        // the neighbour that drew their common trees is gone: plant all of its own
    if (failed && failed < late) { failed = false; badKey = ''; }
    want.forEach(function (s) { if (!here.some(function (R) { return R.s === s; })) bring(s); });
    if (changed) refresh(); else show();
  }
  var later = 0;
  function lookSoon() { clearTimeout(later); later = setTimeout(look, 0); }
  B.ski3d = { look: look, here: function () { return here; }, drawn: 0 };
  map.on('moveend', lookSoon);
  document.addEventListener('bcm:view3d', function () { clearNames(); lookSoon(); setTimeout(function () { if (here.length) show(); }, 0); });
  document.addEventListener('bcm:layers', function () { if (here.length) show(); });
  look();
})();
