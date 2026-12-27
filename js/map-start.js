// Start the area list while the map library downloads. A direct link or an
// embedded map can open elsewhere, so only warm the default road file here.
(function () {
  'use strict';
  var start = window.mapStart = {};
  start.areas = fetch('layers/areas.json', { cache: 'no-cache' }).then(function (r) {
    if (!r.ok) return null;
    return r.json();
  }).catch(function () { return null; });
  if (window.location.hash || window.self !== window.top) return;
  try { if (localStorage.getItem('layer:roads') === '0') return; } catch (e) { return; }
  start.areas.then(function (areas) {
    var area = areas && areas.find(function (a) { return a.id === 'granite'; });
    if (!area || area.from || !area.files.includes('roads_added')) return;
    var packed = area.packed && area.packed.includes('roads_added') && area.packHashes && area.packHashes.roads_added;
    start.url = 'layers/granite/roads_added' + (packed ? '.pack' : '') + '.json';
    start.roads = fetch(start.url, { cache: 'no-cache', priority: 'high' }).catch(function () { return null; });
  });
}());
