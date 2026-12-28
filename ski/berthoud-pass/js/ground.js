/* Heights and trees for the 3D view, taken from explore.js by tools/build_backcountry.py. */
(function () {
  'use strict';
  /* ---------- trees: one small fir drawn many times. Each number set is east, north, ground, height. */
  function trees(base, about, tall) {
    var gl, prog, vao, u = {}, n = 0, at, unit, tr;
    function shader(type, text) { var s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); return s; }
    return {
      id: 'trees', type: 'custom', renderingMode: '3d',
      onAdd: function (map, g) {
        gl = g; tr = map;
        if (!(window.WebGL2RenderingContext && gl instanceof WebGL2RenderingContext)) return;          // an old phone goes without trees
        Promise.all([about, fetch(base + 'data/trees.bin').then(function (r) { if (!r.ok) throw new Error('trees ' + r.status); return r.arrayBuffer(); })]).then(function (r) {
          var b = r[0].bounds, p = maplibregl.MercatorCoordinate.fromLngLat([b[0], b[1]], 0), q = maplibregl.MercatorCoordinate.fromLngLat([b[2], b[3]], 0);
          unit = p.meterInMercatorCoordinateUnits(); at = { x: p.x, y: p.y, w: (q.x - p.x) / unit, h: (q.y - p.y) / unit, low: r[0].low };
          prog = gl.createProgram();
          gl.attachShader(prog, shader(gl.VERTEX_SHADER, '#version 300 es\nprecision highp float;layout(location=0) in vec4 c;layout(location=1) in vec4 t;uniform mat4 m;uniform vec4 box;uniform float tall;out vec3 col;void main(){float h=t.w*655.35;float r=clamp(h*.28,1.5,4.2);float g=fract(dot(floor(t.xy*65535.),vec2(.618,.414)));vec3 p=vec3(t.x*box.x+c.x*r,t.y*box.y+c.y*r,(box.z+t.z*3276.75)*tall-1.5+c.z*(h+1.5));gl_Position=m*vec4(p,1.);col=mix(vec3(.17,.27,.18),vec3(.31,.42,.27),g)*c.w*(.72+.5*c.z);}'));
          gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, '#version 300 es\nprecision mediump float;in vec3 col;out vec4 f;void main(){f=vec4(col,1.);}'));
          gl.linkProgram(prog);
          if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('trees: ' + gl.getProgramInfoLog(prog));
          ['m', 'box', 'tall'].forEach(function (k) { u[k] = gl.getUniformLocation(prog, k); });
          // Three layers of branches, each a cone, like a fir.
          var c = [], K = 6;
          [[0.06, 0.56, 1], [0.32, 0.79, 0.74], [0.6, 1, 0.46]].forEach(function (y, q) {
            for (var i = 0; i < K; i++) {
              var a = (i + q / 2) / K * 2 * Math.PI, e = a + 2 * Math.PI / K, s = 1 + 0.38 * Math.cos((a + e) / 2 + Math.PI * 0.75);          // lit from the north-west, like the slopes
              c.push(Math.cos(a) * y[2], Math.sin(a) * y[2], y[0], s, Math.cos(e) * y[2], Math.sin(e) * y[2], y[0], s, 0, 0, y[1], s * 1.12);
            }
          });
          vao = gl.createVertexArray(); gl.bindVertexArray(vao);
          gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(c), gl.STATIC_DRAW);
          gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
          gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, r[1], gl.STATIC_DRAW);
          gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_SHORT, true, 0, 0); gl.vertexAttribDivisor(1, 1);
          gl.bindVertexArray(null); gl.bindBuffer(gl.ARRAY_BUFFER, null);
          n = Math.min(Math.floor(r[1].byteLength / 8), Math.round(r[0].n * (innerWidth > 900 ? 1 : 0.45))); map.triggerRepaint();
        }).catch(function (e) { console.warn(e.message); });
      },
      render: function (g, m) {
        if (!n) return;
        var M = new Float32Array(16), i;          // put the corner of the forest at zero and count in metres, or the trees shake
        for (i = 0; i < 4; i++) { M[i] = m[i] * unit; M[4 + i] = m[4 + i] * unit; M[8 + i] = m[8 + i] * unit; M[12 + i] = m[i] * at.x + m[4 + i] * at.y + m[12 + i] - m[8 + i] * unit * tr.transform.elevation; }          // MapLibre 4.7.1 counts height from the ground at the middle of the map
        gl.useProgram(prog); gl.uniformMatrix4fv(u.m, false, M); gl.uniform4f(u.box, at.w, at.h, at.low, 0); gl.uniform1f(u.tall, tall);
        gl.disable(gl.CULL_FACE); gl.bindVertexArray(vao); gl.drawArraysInstanced(gl.TRIANGLES, 0, 54, n); gl.bindVertexArray(null);
      }
    };
  }
  /* ---------- ground heights. Tiles we do not have are worked out from a coarser one, so the ground never falls away. */
  function heights(base, have) {
    var own = {}, kept = {}, level = 0;          // level: a height to use where there is no data at all
    have.forEach(function (k) { own[k] = true; });
    function pixels(key) {
      if (!kept[key]) kept[key] = fetch(base + 'dem/' + key + '.webp').then(function (r) { if (!r.ok) throw new Error('height ' + r.status); return r.blob(); }).then(function (b) { return createImageBitmap(b, { colorSpaceConversion: 'none' }); }).then(function (im) {
        var c = document.createElement('canvas'); c.width = c.height = 512;
        var g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0);
        var d = g.getImageData(0, 0, 512, 512).data, h = new Float32Array(512 * 512);
        for (var i = 0; i < h.length; i++) h[i] = d[i * 4] * 256 + d[i * 4 + 1] + d[i * 4 + 2] / 256 - 32768;
        return h;
      }).catch(function (e) { delete kept[key]; throw e; });
      return kept[key];
    }
    // Heights the camera uses. They are all here before 3D starts, so it never flies to a spot whose ground is still loading.
    var grid = have.map(function (k) { return k.split('/').map(Number); }).filter(function (a) { return a[0] === 11 || a[0] === 12; }).sort(function (a, b) { return b[0] - a[0]; });
    var ready = Promise.all(grid.map(function (a) { return pixels(a.join('/')); })).then(function (H) {
      level = H.length ? H[H.length - 1][512 * 256 + 256] : 0;
      return function (lngLat) {
        var c = maplibregl.MercatorCoordinate.fromLngLat(lngLat);
        for (var i = 0; i < grid.length; i++) {
          var n = Math.pow(2, grid[i][0]), x = (c.x * n - grid[i][1]) * 512 - 0.5, y = (c.y * n - grid[i][2]) * 512 - 0.5;
          if (x < -0.5 || y < -0.5 || x > 511.5 || y > 511.5) continue;
          x = Math.min(510.999, Math.max(0, x)); y = Math.min(510.999, Math.max(0, y));
          var u = Math.floor(x), v = Math.floor(y), f = x - u, g = y - v, k = v * 512 + u, h = H[i];
          return (h[k] * (1 - f) + h[k + 1] * f) * (1 - g) + (h[k + 512] * (1 - f) + h[k + 513] * f) * g;
        }
        return level;
      };
    });
    function paint(at) {
      var c = document.createElement('canvas'); c.width = c.height = 512;
      var g = c.getContext('2d'), im = g.createImageData(512, 512), d = im.data;
      for (var y = 0, i = 0; y < 512; y++) for (var x = 0; x < 512; x++, i += 4) {
        var v = at(x, y) + 32768; d[i] = v >> 8; d[i + 1] = v & 255; d[i + 2] = (v - Math.floor(v)) * 256; d[i + 3] = 255;
      }
      g.putImageData(im, 0, 0);
      return new Promise(function (ok, no) { c.toBlob(function (b) { if (b) ok(b.arrayBuffer()); else no(new Error('height picture')); }, 'image/png'); });
    }
    maplibregl.addProtocol('dem', function (q) {
      var a = q.url.slice(6).split('/').map(Number), z = a[0], x = a[1], y = a[2], up = 0;
      if (own[a.join('/')]) return fetch(base + 'dem/' + a.join('/') + '.webp').then(function (r) { if (!r.ok) throw new Error('height ' + r.status); return r.arrayBuffer(); }).then(function (b) { return { data: b }; });
      while (z - up >= 9 && !own[[z - up, x >> up, y >> up].join('/')]) up++;
      if (z - up < 9) return paint(function () { return level; }).then(function (b) { return { data: b }; });
      var k = 1 << up, ox = (x % k) * 512 / k, oy = (y % k) * 512 / k;
      return pixels([z - up, x >> up, y >> up].join('/')).then(function (h) {
        return paint(function (px, py) {
          var u = Math.min(510.999, Math.max(0, ox + (px + 0.5) / k - 0.5)), v = Math.min(510.999, Math.max(0, oy + (py + 0.5) / k - 0.5)), i = Math.floor(u), j = Math.floor(v), f = u - i, g = v - j, n = j * 512 + i;
          return (h[n] * (1 - f) + h[n + 1] * f) * (1 - g) + (h[n + 512] * (1 - f) + h[n + 513] * f) * g;
        });
      }).then(function (b) { return { data: b }; });
    });
    return ready;
  }

  window.SkiGround = { trees: trees, heights: heights };
})();
