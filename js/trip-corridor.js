/* A trip's one-mile band, calculated entirely on the device. The same
   test chooses the pictures, the area files and the offline status. */
(function () {
  'use strict';
  var MILE = 1609.344, RAD = Math.PI / 180;
  function band(line) {
    var segments = [], box = [180, 90, -180, -90];
    for (var i = 1; i < line.length; i++) {
      var a = line[i - 1], b = line[i], lat = Math.max(Math.abs(a[1]), Math.abs(b[1]));
      var x = 111320 * Math.cos(lat * RAD), y = 111132;
      var bounds = [Math.min(a[0], b[0]) - MILE / x, Math.min(a[1], b[1]) - MILE / y,
        Math.max(a[0], b[0]) + MILE / x, Math.max(a[1], b[1]) + MILE / y];
      segments.push({ a: a, b: b, x: x, y: y, box: bounds });
      box = [Math.min(box[0], bounds[0]), Math.min(box[1], bounds[1]), Math.max(box[2], bounds[2]), Math.max(box[3], bounds[3])];
    }
    return { box: box, segments: segments };
  }
  // A line touches the rounded band if it crosses the rectangle, an end
  // lies close to the rectangle, or a corner lies close to the line.
  function touches(s, box, width) {
    var dx = (s.b[0] - s.a[0]) * s.x, dy = (s.b[1] - s.a[1]) * s.y;
    var l = (box[0] - s.a[0]) * s.x, r = (box[2] - s.a[0]) * s.x;
    var a = (box[1] - s.a[1]) * s.y, b = (box[3] - s.a[1]) * s.y;
    function end(x, y) {
      return Math.hypot(Math.max(l - x, 0, x - r), Math.max(a - y, 0, y - b)) <= width;
    }
    if (end(0, 0) || end(dx, dy)) return true;
    var len = dx * dx + dy * dy;
    if (!len) return false;
    function corner(x, y) {
      var t = Math.max(0, Math.min(1, (x * dx + y * dy) / len));
      return Math.hypot(x - t * dx, y - t * dy) <= width;
    }
    if (corner(l, a) || corner(l, b) || corner(r, a) || corner(r, b)) return true;
    var lo = 0, hi = 1;
    if (dx) { lo = Math.max(lo, Math.min(l / dx, r / dx)); hi = Math.min(hi, Math.max(l / dx, r / dx)); }
    else if (l > 0 || r < 0) return false;
    if (dy) { lo = Math.max(lo, Math.min(a / dy, b / dy)); hi = Math.min(hi, Math.max(a / dy, b / dy)); }
    else if (a > 0 || b < 0) return false;
    return lo <= hi;
  }
  function covers(route, box) {
    return route.segments.some(function (s) {
      return s.box[0] <= box[2] && s.box[2] >= box[0] && s.box[1] <= box[3] && s.box[3] >= box[1] && touches(s, box, MILE);
    });
  }
  function pictures(route, zoom, limit, template, tileX, tileY, reach) {
    var out = [], used = new Set(), urls = { topo: template('topo'), sat: template('sat'), dem: template('dem') };
    function latitude(y, n) { return Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) / RAD; }
    for (var z = 7; z <= zoom; z++) {
      var n = Math.pow(2, z), kinds = z <= 13 ? ['topo', 'sat', 'dem'] : ['topo', 'sat'];
      var width = MILE + (reach[z] || 0) * 1000;
      for (var i = 0; i < route.segments.length; i++) {
        var s = route.segments[i], up = width / s.y, side = width / s.x;
        var left = Math.max(0, tileX(Math.min(s.a[0], s.b[0]) - side, z));
        var right = Math.min(n - 1, tileX(Math.max(s.a[0], s.b[0]) + side, z));
        var top = Math.max(0, tileY(Math.max(s.a[1], s.b[1]) + up, z));
        var bottom = Math.min(n - 1, tileY(Math.min(s.a[1], s.b[1]) - up, z));
        for (var x = left; x <= right; x++) for (var y = top; y <= bottom; y++) {
          var key = z + '/' + x + '/' + y;
          if (used.has(key)) continue;
          var tile = [x * 360 / n - 180, latitude(y + 1, n), (x + 1) * 360 / n - 180, latitude(y, n)];
          if (!touches(s, tile, width)) continue;
          used.add(key);
          kinds.forEach(function (kind) {
            out.push({ z: z, kind: kind, url: urls[kind].replace('{z}', z).replace('{x}', x).replace('{y}', y) });
          });
          if (out.length > limit) return null;       // never hand a partial list to the saver
        }
      }
    }
    return out;
  }
  window.TripCorridor = { band: band, covers: covers, pictures: pictures };
})();
