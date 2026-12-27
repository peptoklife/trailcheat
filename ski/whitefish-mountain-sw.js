/* Keeps the site working with no signal. tools/import_ski.py fills in the version and the file list. */
'use strict';
importScripts('/js/storage.js');
var FAR = STORAGE + 'ski/whitefish-mountain/';
var SHELL = 'shell-whitefish-mountain-018bdd8b6347', FILES = ["/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/js/storage.js", "/ski/app/css/explore.css", "/ski/app/css/site.css", "/ski/app/fonts/Noto%20Sans%20Regular/0-255.pbf", "/ski/app/img/food.svg", "/ski/app/img/lift-1.svg", "/ski/app/img/lift-2.svg", "/ski/app/img/lift-3.svg", "/ski/app/img/lift-4.svg", "/ski/app/img/lift-6.svg", "/ski/app/img/lift-8.svg", "/ski/app/img/lift-carpet.svg", "/ski/app/img/lift-gondola.svg", "/ski/app/img/lift-ropetow.svg", "/ski/app/img/lift-tbar.svg", "/ski/app/img/patrol.svg", "/ski/app/img/restroom.svg", "/ski/app/js/app.js", "/ski/app/js/cable.js", "/ski/app/js/explore.js", "/ski/app/js/extras.js", "/ski/app/js/map.js", "/ski/app/js/route.js", "/ski/app/js/snow.js", "/ski/app/js/words.js", "/ski/whitefish-mountain/", "/ski/whitefish-mountain/data/areas.geojson", "/ski/whitefish-mountain/data/dem.geojson", "/ski/whitefish-mountain/data/info.geojson", "/ski/whitefish-mountain/data/lifts.geojson", "/ski/whitefish-mountain/data/peaks.geojson", "/ski/whitefish-mountain/data/places.geojson", "/ski/whitefish-mountain/data/runs.geojson", "/ski/whitefish-mountain/data/steep.geojson", "/ski/whitefish-mountain/data/tiles.geojson", "/ski/whitefish-mountain/data/trees.geojson", "/ski/whitefish-mountain/manifest.webmanifest", "/vendor/maplibre-gl/maplibre-gl.css", "/vendor/maplibre-gl/maplibre-gl.js"];

self.addEventListener('install', function (ev) {
  ev.waitUntil(caches.open(SHELL).then(function (c) {
    return c.addAll(FILES.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (ev) {
  ev.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf('shell-whitefish-mountain-') === 0 && k !== SHELL; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener('fetch', function (ev) {
  var r = ev.request, u = new URL(r.url), far = u.href.indexOf(FAR) === 0;
  var key = far ? '/ski/whitefish-mountain/' + u.href.slice(FAR.length).replace(/^[0-9a-f]{12}\//, '') : r;
  if (r.method !== 'GET' || (!far && u.origin !== location.origin) || u.pathname === '/ski/whitefish-mountain-sw.js' || /\/pack\.json$|\.pdf$/.test(u.pathname)) return;
  // Saving a map asks with no-store: that must reach the server, not an older saved copy. (Reloading a page uses other words, and must work with no signal.)
  if (r.cache === 'no-store') return;
  ev.respondWith(caches.open(SHELL).then(function (c) { return c.match(r.mode === 'navigate' ? '/ski/whitefish-mountain/' : key, { ignoreSearch: true }); })
    .then(function (hit) { return hit || caches.match(key, { ignoreSearch: true }); })
    .then(function (hit) {
      return hit || fetch(r).catch(function (e) {
        if (r.mode === 'navigate') return caches.match('/ski/whitefish-mountain/').then(function (h) { if (h) return h; throw e; });
        throw e;
      });
    }));
});
