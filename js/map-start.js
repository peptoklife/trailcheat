// Start the area list while the map library downloads. A direct link or an
// embedded map can open elsewhere, so only warm the default road file here.
(function () {
  'use strict';
  if (window.mapStart) return;
  var start = window.mapStart = {};
  start.areas = fetch('layers/areas.json', { cache: 'no-cache' }).then(function (r) {
    if (!r.ok) return null;
    return r.json();
  }).catch(function () { return null; });
  if (window.location.hash || window.self !== window.top) return;
  try { if (localStorage.getItem('layer:roads') === '0') return; } catch (e) { return; }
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
  Promise.all([start.areas, opensElsewhere()]).then(function (results) {
    var areas = results[0];
    if (results[1] || start.claimed) return;
    var area = areas && areas.find(function (a) { return a.id === 'granite'; });
    if (!area || area.from || !area.files.includes('roads_added')) return;
    var packed = area.packed && area.packed.includes('roads_added') && area.packHashes && area.packHashes.roads_added;
    var first = packed && area.firstRoads === area.packHashes.roads_added;
    start.url = 'layers/granite/roads_added' + (first ? '.first.pack' : packed ? '.pack' : '') + '.json';
    var stop = new AbortController();
    start.stop = function () { stop.abort(); };
    start.roadStarted = performance.now();
    start.roads = fetch(start.url, { cache: 'no-cache', priority: 'high', signal: stop.signal }).catch(function () { return null; });
  }).catch(function () { /* The ordinary map loader handles unavailable browser APIs. */ });
}());
