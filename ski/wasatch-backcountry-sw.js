/* Keeps the site working with no signal. tools/import_ski.py fills in the version and the file list. */
'use strict';
importScripts('/js/storage.js');
var FAR = STORAGE + 'ski/wasatch-backcountry/';
var SHELL = 'shell-wasatch-backcountry-975d1b208eb6', FILES = ["/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/js/storage.js", "/ski/app/css/explore.css", "/ski/app/css/site.css", "/ski/app/fonts/Noto%20Sans%20Regular/0-255.pbf", "/ski/app/js/app.js", "/ski/wasatch-backcountry/", "/ski/wasatch-backcountry/css/backcountry.css", "/ski/wasatch-backcountry/data/dem.geojson", "/ski/wasatch-backcountry/data/lifts.geojson", "/ski/wasatch-backcountry/data/names.geojson", "/ski/wasatch-backcountry/data/places.geojson", "/ski/wasatch-backcountry/data/tiles.geojson", "/ski/wasatch-backcountry/data/tours.geojson", "/ski/wasatch-backcountry/data/trees.geojson", "/ski/wasatch-backcountry/data/zones.geojson", "/ski/wasatch-backcountry/js/backcountry.js", "/ski/wasatch-backcountry/js/ground.js", "/ski/wasatch-backcountry/manifest.webmanifest", "/vendor/maplibre-gl/maplibre-gl.css", "/vendor/maplibre-gl/maplibre-gl.js"];

self.addEventListener('install', function (ev) {
  ev.waitUntil(caches.open(SHELL).then(function (c) {
    return c.addAll(FILES.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (ev) {
  ev.waitUntil(caches.keys().then(function (ks) {
    var old = ks.filter(function (k) { return k.indexOf('shell-wasatch-backcountry-') === 0 && k !== SHELL; });
    return caches.open(SHELL).then(function (c) { return c.put('/net-first', new Response('1')); })
      .then(function () { return Promise.all(old.map(function (k) { return caches.open(k).then(function (c) { return c.match('/net-first'); }); })); })
      .then(function (marks) {
        var again = marks.some(function (m) { return !m; });
        return Promise.all(old.map(function (k) { return caches.delete(k); })).then(function () { return self.clients.claim(); })
          .then(function () { return again ? self.clients.matchAll({ type: 'window' }) : []; })
          .then(function (w) { w.forEach(function (c) { if (/^\/ski\/wasatch-backcountry\/?$/.test(new URL(c.url).pathname)) c.navigate('/ski/wasatch-backcountry').catch(function () {}); }); });
      });
  }));
});
function terrain(u, key) {
  var PRE = 'map-wasatch-backcountry-', mine = PRE + u.href.slice(FAR.length, FAR.length + 12);
  return caches.keys().then(function (ks) {
    ks = ks.filter(function (k) { return k.indexOf(PRE) === 0; });
    return Promise.all(ks.map(function (k) { return caches.open(k).then(function (c) { return c.match('/ski/wasatch-backcountry/saved.json'); }).then(function (m) { return m ? k : ''; }); })).then(function (done) {
      done = done.filter(Boolean);
      var from = done.indexOf(mine) >= 0 || !done.length ? mine : done[0];
      return ks.indexOf(from) < 0 ? undefined : caches.open(from).then(function (c) { return c.match(key); });
    });
  });
}
var fromCopy = {};                                // pages opened from the saved copy
function whole(r) {                              // all of it, not only its first bytes: a weak signal can stall half way
  if (!r.ok || !r.body || r.redirected || r.status !== 200) return r;
  return r.blob().then(function (b) { return new Response(b, { status: r.status, statusText: r.statusText, headers: r.headers }); });
}
function first(ask, copy, wait) {                  // the network's answer, or the copy when it fails or takes too long
  return new Promise(function (done) {
    var t = setTimeout(function () { done(copy()); }, wait);
    ask.then(whole).then(function (r) { clearTimeout(t); done(r.status >= 500 ? copy() : r); }, function () { clearTimeout(t); done(copy()); });
  });
}
self.addEventListener('fetch', function (ev) {
  var r = ev.request, u = new URL(r.url), far = u.href.indexOf(FAR) === 0;
  var key = far ? '/ski/wasatch-backcountry/' + u.href.slice(FAR.length).replace(/^[0-9a-f]{12}\//, '') : r, page = r.mode === 'navigate';
  if (r.method !== 'GET' || (!far && u.origin !== location.origin) || u.pathname === '/ski/wasatch-backcountry-sw.js' || /\/pack\.json$|\.pdf$/.test(u.pathname)) return;
  // Saving a map asks with no-store: that must reach the server, not an older saved copy. (Reloading a page uses other words, and must work with no signal.)
  if (r.cache === 'no-store') return;
  ev.respondWith(caches.open(SHELL).then(function (c) { return c.match(page ? '/ski/wasatch-backcountry/' : key, { ignoreSearch: true }); })
    .then(function (hit) { return hit || (far ? terrain(u, key) : caches.match(key, { ignoreSearch: true })); })
    .then(function (hit) {
      function copy() {
        if (page && ev.resultingClientId) fromCopy[ev.resultingClientId] = true;
        if (far && ev.clientId) fromCopy[ev.clientId] = true;
        return hit;
      }
      if (!hit) return fetch(r);
      if (!page && (fromCopy[ev.clientId] || u.pathname.indexOf('/vendor/') === 0)) return hit;
      return first(fetch(far ? r : new Request(r, { cache: 'no-cache' })), copy, page ? 5000 : 25000);      // a new page waits long for its own files: old ones may not fit it
    }));
});
