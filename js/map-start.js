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
  start.areas = fetch('layers/areas.json', { cache: 'no-cache' }).then(function (r) {
    if (!r.ok) return null;
    return r.json();
  }).catch(function () { return null; });
  if (window.location.hash || window.self !== window.top || navigator.onLine === false) return;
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
  // On a plain opening, the preview can travel alongside the directory.
  // The directory still decides whether its version is usable.
  var previewUrl = 'layers/granite/roads_added.first.pack.json';
  var stop = new AbortController();
  function request(url) {
    start.roadStarted = performance.now();
    return fetch(url, { cache: 'no-cache', priority: 'high', signal: stop.signal }).catch(function () { return null; });
  }
  opensElsewhere().then(function (elsewhere) {
    if (elsewhere || start.claimed) return;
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
      if (first && window.firstPaint && window.unpackPreview) {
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
    });
  }).catch(function () { /* The ordinary map loader handles unavailable browser APIs. */ });
}());
