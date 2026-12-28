/* Keeps the site working with no signal. tools/import_ski.py fills in the version and the file list. */
'use strict';
importScripts('/js/storage.js');
var FAR = STORAGE + 'ski/tuckerman-ravine/';
var SHELL = 'shell-tuckerman-ravine-45365cf5a960', FILES = ["/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/js/storage.js", "/ski/app/css/explore.css", "/ski/app/css/site.css", "/ski/app/fonts/Noto%20Sans%20Regular/0-255.pbf", "/ski/app/js/app.js", "/ski/tuckerman-ravine/", "/ski/tuckerman-ravine/css/backcountry.css", "/ski/tuckerman-ravine/data/dem.geojson", "/ski/tuckerman-ravine/data/lifts.geojson", "/ski/tuckerman-ravine/data/names.geojson", "/ski/tuckerman-ravine/data/places.geojson", "/ski/tuckerman-ravine/data/tiles.geojson", "/ski/tuckerman-ravine/data/tours.geojson", "/ski/tuckerman-ravine/data/trees.geojson", "/ski/tuckerman-ravine/data/zones.geojson", "/ski/tuckerman-ravine/js/backcountry.js", "/ski/tuckerman-ravine/js/ground.js", "/ski/tuckerman-ravine/manifest.webmanifest", "/vendor/maplibre-gl/maplibre-gl.css", "/vendor/maplibre-gl/maplibre-gl.js"];

var CODE = 'code-4eef5c7cc62c';
// Not waited for: the page's own files are answered only when this worker is done starting
function fresh(c) {
  var ask = new MessageChannel(), none = setTimeout(function () { c.navigate('/ski/tuckerman-ravine').catch(function () {}); }, 4000);
  ask.port1.onmessage = function () { clearTimeout(none); };
  c.postMessage({ fresh: 'tuckerman-ravine', code: CODE }, [ask.port2]);
}
self.addEventListener('message', function (ev) { if (ev.data && ev.data.which === 'tuckerman-ravine' && ev.source) ev.source.postMessage({ fresh: 'tuckerman-ravine', code: CODE }); });
self.addEventListener('install', function (ev) {
  ev.waitUntil(caches.open(SHELL).then(function (c) {
    return c.addAll(FILES.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (ev) {
  ev.waitUntil(caches.keys().then(function (ks) {
    var old = ks.filter(function (k) { return k.indexOf('shell-tuckerman-ravine-') === 0 && k !== SHELL; });
    return caches.open(SHELL).then(function (c) { return c.put('/net-first', new Response('1')); })
      .then(function () { return Promise.all(old.map(function (k) { return caches.open(k).then(function (c) { return c.match('/net-first'); }); })); })
      .then(function (marks) {
        return Promise.all(old.map(function (k) { return caches.delete(k); })).then(function () { return self.clients.claim(); })
          .then(function () { return old.length ? self.clients.matchAll({ type: 'window' }) : []; })
          .then(function (w) { w.forEach(function (c) { if (/^\/ski\/tuckerman-ravine\/?$/.test(new URL(c.url).pathname)) fresh(c); }); });
      });
  }));
});
function terrain(u, key) {
  var name = 'map-tuckerman-ravine-' + u.href.slice(FAR.length, FAR.length + 12);
  return caches.has(name).then(function (yes) { return yes ? caches.open(name).then(function (c) { return c.match(key); }) : undefined; });
}
var fromCopy = {};                                // pages opened from the saved copy
function whole(r) {                              // all of it, not only its first bytes: a weak signal can stall half way
  if (!r.ok || !r.body || r.redirected || r.status !== 200) return r;
  return r.blob().then(function (b) { return new Response(b, { status: r.status, statusText: r.statusText, headers: r.headers }); });
}
var waiting = {}, same = {};                      // same: pages from the network that are the saved one, letter for letter. waiting: what such a page still waits for: once one file has taken too long, all its others come from the copy at once
function first(ask, copy, wait, who) {             // the network's answer, or the copy when it fails or takes too long
  return new Promise(function (done) {
    var list = who ? waiting[who] = waiting[who] || [] : [], t = setTimeout(function () { if (who) fromCopy[who] = true; list.slice().forEach(function (f) { f(); }); }, wait);
    function end() { clearTimeout(t); list.splice(list.indexOf(give), 1); if (who && !list.length && waiting[who] === list) delete waiting[who]; }
    function give() { end(); done(copy()); }
    list.push(give);
    ask.then(whole).then(function (r) { if (list.indexOf(give) < 0) return; if (r.status >= 500) give(); else { end(); done(r); } }, function () { if (list.indexOf(give) >= 0) give(); });
  });
}
self.addEventListener('fetch', function (ev) {
  var r = ev.request, u = new URL(r.url), far = u.href.indexOf(FAR) === 0;
  var key = far ? '/ski/tuckerman-ravine/' + u.href.slice(FAR.length).replace(/^[0-9a-f]{12}\//, '') : r, page = r.mode === 'navigate';
  if (r.method !== 'GET' || (!far && u.origin !== location.origin) || u.pathname === '/ski/tuckerman-ravine-sw.js' || /\/pack\.json$|\.pdf$/.test(u.pathname)) return;
  // Saving a map asks with no-store: that must reach the server, not an older saved copy. (Reloading a page uses other words, and must work with no signal.)
  if (r.cache === 'no-store') return;
  ev.respondWith(caches.open(SHELL).then(function (c) { return c.match(page ? '/ski/tuckerman-ravine/' : key, { ignoreSearch: true }); })
    .then(function (hit) { return hit || (far ? terrain(u, key) : caches.match(key, { ignoreSearch: true })); })
    .then(function (hit) {
      function copy() {
        if (page && ev.resultingClientId) fromCopy[ev.resultingClientId] = true;
        return hit;
      }
      function alike(r) {          // a newer page than the saved one never gets the old files early. Only pages that carry the code of their files: without it a page can look the same and its files be newer
        if (!page || !ev.resultingClientId || fromCopy[ev.resultingClientId]) return r;
        return Promise.all([r.clone().text(), hit.clone().text()]).then(function (t) { if (t[0] === t[1] && / data-code="/.test(t[0])) { if (Object.keys(same).length > 20) same = {}; same[ev.resultingClientId] = true; } return r; }, function () { return r; });
      }
      if (!hit) return fetch(r);
      if (!page && (fromCopy[ev.clientId] || u.pathname.indexOf('/vendor/') === 0)) return hit;
      return first(fetch(far ? r : new Request(r, { cache: 'no-cache' })), copy, page ? 5000 : 25000, same[ev.clientId] ? ev.clientId : '').then(alike);      // a new page waits long for its own files: old ones may not fit it
    }));
});
