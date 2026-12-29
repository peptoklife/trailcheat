/* The page and the planning worker share a small directory. Each piece has
   an immutable name and its own validation, so one failure stays local. */
(function (root) {
  'use strict';
  var path = 'layers/permit-cells/', hash = /^[a-f0-9]{64}$/;
  function box(b) {
    return Array.isArray(b) && b.length === 4 && b.every(Number.isFinite) && b[0] <= b[2] && b[1] <= b[3];
  }
  function checked(d) {
    if (!d || d.v !== 1 || !hash.test(d.revision) || !Array.isArray(d.cells) || !d.cells.length ||
        !Array.isArray(d.aliases) || !d.states || !Object.keys(d.states).length) throw new Error('Incomplete rule index');
    if (!d.aliases.every(function (a) {
      return Array.isArray(a) && typeof a[0] === 'string' && Array.isArray(a[1]) &&
        a[1].every(function (p) { return Array.isArray(p) && typeof p[0] === 'string' && Number.isFinite(p[1]) && Number.isFinite(p[2]); });
    })) throw new Error('Bad rule aliases');
    var ids = new Set(), count = 0;
    d.cells.forEach(function (c) {
      if (!Array.isArray(c) || !hash.test(c[0]) || ids.has(c[0]) || c[1] !== null && !box(c[1]) ||
          !Number.isSafeInteger(c[2]) || c[2] < 1 || !Array.isArray(c[3])) throw new Error('Bad rule index');
      ids.add(c[0]);
      count += c[2];
    });
    if (count !== d.count) throw new Error('Incomplete rule index');
    return d;
  }
  function needed(index, scope) {
    if (!scope) return index.cells;
    var pad = scope.pad === undefined ? 0.003 : scope.pad;
    return index.cells.filter(function (cell) {
      if (!cell[1] || scope.area && cell[3].indexOf(scope.area) >= 0) return true;
      var b = cell[1];
      return scope.boxes.some(function (q) {
        return q[0] <= b[2] + pad && q[2] >= b[0] - pad && q[1] <= b[3] + pad && q[3] >= b[1] - pad;
      });
    });
  }
  function lines(paths) {
    var boxes = [];
    paths.forEach(function (line) {
      var prev;
      line.forEach(function (p) {
        var q = prev || p;
        boxes.push([Math.min(q[0], p[0]), Math.min(q[1], p[1]), Math.max(q[0], p[0]), Math.max(q[1], p[1])]);
        prev = p;
      });
    });
    return { boxes: boxes };
  }
  function point(at, props) {
    var x = at.lng, y = at.lat, scope = { boxes: [[x, y, x, y]] };
    if (props && box(props.box)) scope.boxes.push(props.box);
    if (props && props.area) scope.area = props.area;
    return scope;
  }
  function request(url, cache) {
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, 15000);
    var pending = fetch(url, { cache: cache, signal: stop.signal });
    pending.then(function () { clearTimeout(timer); }, function () { clearTimeout(timer); });
    return pending;
  }
  function create(base, validate) {
    var index = null, pending = null, held = new Map(), requests = new Map(), saved = null;
    function directory() {
      if (index) return Promise.resolve(index);
      if (pending) return pending;
      pending = request(base + path + 'index.json', 'no-cache').then(function (r) {
        // Older sites and previously saved maps have only the original list.
        if (r.status === 404 || r.headers.get('X-No-Signal')) return null;
        if (!r.ok) throw new Error('Rule index unavailable');
        var day = r.headers.get('X-BCM-Saved');
        if (day !== null) saved = /^\d{4}-\d\d-\d\d$/.test(day) ? day : '';
        return r.json().then(function (d) { index = checked(d); return index; });
      }, function () { return null; });
      pending.then(function () { pending = null; }, function () { pending = null; });
      return pending;
    }
    function decode(bytes, c, directory) {
      var id = c[0];
      return crypto.subtle.digest('SHA-256', bytes).then(function (digest) {
        var key = Array.from(new Uint8Array(digest), function (v) { return v.toString(16).padStart(2, '0'); }).join('');
        if (key !== id) throw new Error('Wrong rule piece');
        var data = JSON.parse(new TextDecoder().decode(bytes));
        if (data.v !== 1 || data.count !== c[2] || !Array.isArray(data.rows) || data.rows.length !== c[2] ||
            !data.rows.every(function (row) { return Array.isArray(row) && Number.isSafeInteger(row[0]) &&
              row[0] >= 0 && row[0] < directory.count && validate(row[1]); })) throw new Error('Incomplete rule piece');
        return data.rows;
      });
    }
    function piece(c) {
      var id = c[0];
      if (held.has(id)) return Promise.resolve(held.get(id));
      if (requests.has(id)) return requests.get(id);
      var task = request(base + path + id + '.json', 'force-cache').then(function (r) {
        if (!r.ok || r.headers.get('X-No-Signal')) throw new Error('Rules unavailable here');
        return r.arrayBuffer();
      }).then(function (bytes) { return decode(bytes, c, index); }).then(function (rows) {
        held.set(id, rows);
        return rows;
      });
      requests.set(id, task);
      task.then(function () { requests.delete(id); }, function () { requests.delete(id); });
      return task;
    }
    function ready(scope) {
      return !!index && needed(index, scope).every(function (c) { return held.has(c[0]); });
    }
    function read(scope) {
      return directory().then(function (d) {
        if (!d) return null;
        return collect(d, scope, piece);
      });
    }
    function collect(d, scope, get) {
      var cells = needed(d, scope), groups = [], next = 0;
      function take() {
        if (next >= cells.length) return;
        return get(cells[next++]).then(function (rows) { groups.push(rows); return take(); });
      }
      return Promise.all([take(), take(), take(), take()]).then(function () {
        return [].concat.apply([], groups).sort(function (a, b) { return a[0] - b[0]; }).map(function (r) { return r[1]; });
      });
    }
    // A live page may have a newer index than the saved map. Read one
    // complete edition from the device, never a mixture of old and new rows.
    async function readSaved(scope) {
      if (typeof caches === 'undefined') return null;
      var cache = await caches.open('bcm-layers');
      var r = await cache.match(base + path + 'index.json');
      if (!r) return null;
      var d = checked(await r.json()), day = r.headers.get('X-BCM-Saved');
      var rows = await collect(d, scope, async function (c) {
        var part = await cache.match(base + path + c[0] + '.json');
        if (!part) throw new Error('No saved rule piece');
        return decode(await part.arrayBuffer(), c, d);
      });
      var ids = new Set(needed(d, scope).map(function (c) { return c[0]; }));
      return { rows: rows, states: d.states, covers: function (next) {
        return needed(d, next).every(function (c) { return ids.has(c[0]); });
      }, day: /^\d{4}-\d\d-\d\d$/.test(day) ? day : '' };
    }
    function loaded() {
      var rows = [];
      held.forEach(function (group) { rows = rows.concat(group); });
      return rows.sort(function (a, b) { return a[0] - b[0]; }).map(function (r) { return r[1]; });
    }
    return { directory: directory, read: read, readSaved: readSaved, ready: ready, loaded: loaded, saved: function () { return saved; } };
  }
  function files(index, scope) {
    return needed(checked(index), scope).map(function (c) { return path + c[0] + '.json'; });
  }
  root.PermitCells = { create: create, point: point, lines: lines, files: files, index: path + 'index.json' };
})(typeof self === 'undefined' ? window : self);
