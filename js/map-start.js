// Start the area list while the map library downloads. A direct link or an
// embedded map can open elsewhere, so only warm the default road file here.
(function () {
  'use strict';
  // Even if the map script itself failed to arrive, leave a way to retry.
  function checkStartup() {
    var status = document.getElementById('map-startup');
    if (!status) return;
    if (window.BCM && window.BCM.map) {
      status.remove();
      return;
    }
    status.classList.add('failed');
    status.querySelector('span').textContent = 'The map could not load. Check your signal and try again.';
    var retry = status.querySelector('button');
    retry.hidden = false;
    retry.addEventListener('click', function () { window.location.reload(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', checkStartup, { once: true });
  else checkStartup();
  if (window.mapStart) return;
  var start = window.mapStart = {};
  function read(url) {
    // Include the body in the deadline: headers can arrive while the body stalls.
    var stop = new AbortController();
    var timer = setTimeout(function () { stop.abort(); }, 9000);
    return fetch(url, { cache: 'no-cache', signal: stop.signal }).then(function (r) {
      if (!r.ok) throw new Error('Directory unavailable');
      return r.json();
    }).finally(function () { clearTimeout(timer); });
  }
  // The full directory can be large, and a saved copy may take ten seconds
  // to arrive. Allow a slow transfer to finish as long as bytes keep coming.
  async function directory(cache) {
    var stop = new AbortController(), timer;
    function progress() {
      clearTimeout(timer);
      timer = setTimeout(function () { stop.abort(); }, 20000);
    }
    progress();
    try {
      var response = await fetch('layers/areas.json', { cache: cache, signal: stop.signal });
      if (!response.ok) throw new Error('Directory unavailable');
      if (!response.body || !response.body.getReader) return await response.json();
      var reader = response.body.getReader(), decoder = new TextDecoder(), text = '';
      for (;;) {
        var part = await reader.read();
        if (part.done) break;
        if (part.value.length) progress();
        text += decoder.decode(part.value, { stream: true });
      }
      return JSON.parse(text + decoder.decode());
    } finally {
      clearTimeout(timer);
    }
  }
  start.readDirectory = function () {
    return directory('no-cache').catch(function (error) {
      if (error.name !== 'AbortError' && !(error instanceof TypeError)) throw error;
      return directory('force-cache');
    });
  };
  function full() {
    return start.readDirectory().catch(function () { return null; });
  }
  function openCells(index) {
    if (!index || index.v !== 1 || !index.cells || !Array.isArray(index.start) || !index.start.length ||
        !Array.isArray(index.files) || !Array.isArray(index.cellStates)) throw new Error('Bad directory');
    var rows = new Map(), loaded = new Set([index.home]), pending = new Map();
    function add(list) {
      if (!Array.isArray(list)) throw new Error('Bad cell');
      list.forEach(function (row) {
        if (!Number.isInteger(row[0]) || !row[1] || !row[1].id || !Array.isArray(row[1].box) ||
            !Array.isArray(row[1].files)) throw new Error('Bad area');
        if (!rows.has(row[0])) rows.set(row[0], row[1]);
      });
    }
    function entries() {
      return Array.from(rows.keys()).sort(function (a, b) { return a - b; }).map(function (i) { return rows.get(i); });
    }
    add(index.start);
    start.cells = {
      files: index.files,
      cellStates: index.cellStates,
      missing: function (box) {
        var out = [];
        for (var x = Math.floor(box[0] / 2); x <= Math.floor(box[2] / 2); x++) {
          for (var y = Math.floor(box[1] / 2); y <= Math.floor(box[3] / 2); y++) {
            var key = x * 1000 + y;
            if (index.cells[key] && !loaded.has(key)) out.push(key);
          }
        }
        return out;
      },
      load: function (keys, update) {
        return Promise.all(keys.map(function (key) {
          if (!pending.has(key)) {
            var url = 'layers/area-cells/' + key + '-' + index.cells[key] + '.json';
            pending.set(key, read(url).then(function (list) {
              add(list);
              loaded.add(key);
              update(entries());
            }).finally(function () { pending.delete(key); }));
          }
          return pending.get(key);
        }));
      }
    };
    return entries();
  }
  var embedded = window.self !== window.top;
  if (window.location.hash || navigator.onLine === false || window.TRAILCHEAT_APP) {
    start.areas = full();
    return;
  }
  var warm = false;
  try { warm = localStorage.getItem('layer:roads') !== '0'; } catch (e) { /* storage unavailable */ }
  async function opensElsewhere() {
    if (navigator.permissions) {
      var permission = await navigator.permissions.query({ name: 'geolocation' });
      if (permission.state === 'granted') return true;
    }
    if (window.caches) {
      var saved = await caches.match(new URL('saved-areas', location.href), { cacheName: 'bcm-meta' });
      if (saved && (await saved.json()).areas.length) return true;
    }
    return false;
  }
  // On a plain opening, the preview can travel alongside the directory.
  // The directory still decides whether its version is usable.
  var previewUrl = 'layers/granite/roads_added.first.pack.json';
  var stop = new AbortController();
  function request(url) {
    start.roadStarted = performance.now();
    return fetch(url, { cache: 'no-cache', priority: 'high', signal: stop.signal }).catch(function () { return null; });
  }
  var elsewhere = opensElsewhere().catch(function () { return true; });
  start.areas = elsewhere.then(function (outside) {
    return outside ? full() : read('layers/area-cells.json').then(openCells).catch(full);
  });
  elsewhere.then(function (outside) {
    if (outside || embedded || !warm || start.claimed) return;
    var early = request(previewUrl);
    return start.areas.then(function (areas) {
      var area = areas && areas.find(function (a) { return a.id === 'granite'; });
      if (!area || area.from || !area.files.includes('roads_added') || start.claimed) {
        stop.abort();
        return;
      }
      var packed = area.packed && area.packed.includes('roads_added') && area.packHashes && area.packHashes.roads_added;
      var first = packed && area.firstRoads === area.packHashes.roads_added;
      start.url = 'layers/granite/roads_added' + (first ? '.first.pack' : packed ? '.pack' : '') + '.json';
      start.stop = function () { stop.abort(); };
      start.roads = first ? early : request(start.url);
      if (!first) return;
      // The smaller directory can arrive before either preview script.
      function prepare() {
        if (!window.firstPaint || !window.unpackPreview || start.claimed) return;
        document.removeEventListener('load', prepare, true);
        var body = early.then(function (response) {
          if (!response || !response.ok || response.headers.get('X-No-Signal')) throw new Error('No preview');
          return response.text();
        });
        var timeout = setTimeout(start.stop, Math.max(0, start.roadStarted + 8000 - performance.now()));
        start.preview = body.then(function (text) {
          return window.unpackPreview(text, 'granite/roads_added.first', area.firstRoads);
        }).catch(function () { return null; }).finally(function () { clearTimeout(timeout); });
        window.firstPaint(start.preview);
      }
      if (!window.firstPaint || !window.unpackPreview) {
        document.addEventListener('load', prepare, true);
        document.addEventListener('DOMContentLoaded', function () {
          document.removeEventListener('load', prepare, true);
        }, { once: true });
      } else prepare();
    });
  }).catch(function () { /* The ordinary map loader handles unavailable browser APIs. */ });
}());
