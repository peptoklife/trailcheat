/* Keeps the site working with no signal. tools/import_ski.py fills in the version and the file list. */
'use strict';
importScripts('/js/storage.js');
var FAR = STORAGE + 'ski/black-mountain-of-maine/';
var SHELL = 'shell-black-mountain-of-maine-55d85d08f907', FILES = ["/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/js/storage.js", "/ski/app/css/explore.css", "/ski/app/css/look.css", "/ski/app/css/site.css", "/ski/app/css/weather.css", "/ski/app/fonts/Noto%20Sans%20Regular/0-255.pbf", "/ski/app/img/food.svg", "/ski/app/img/lift-1.svg", "/ski/app/img/lift-2.svg", "/ski/app/img/lift-3.svg", "/ski/app/img/lift-4.svg", "/ski/app/img/lift-6.svg", "/ski/app/img/lift-8.svg", "/ski/app/img/lift-carpet.svg", "/ski/app/img/lift-gondola.svg", "/ski/app/img/lift-ropetow.svg", "/ski/app/img/lift-tbar.svg", "/ski/app/img/patrol.svg", "/ski/app/img/restroom.svg", "/ski/app/js/app.js", "/ski/app/js/around.js", "/ski/app/js/cable.js", "/ski/app/js/compass.js", "/ski/app/js/explore.js", "/ski/app/js/extras.js", "/ski/app/js/ironwork.js", "/ski/app/js/look.js", "/ski/app/js/map.js", "/ski/app/js/near.js", "/ski/app/js/route.js", "/ski/app/js/snow.js", "/ski/app/js/stand.js", "/ski/app/js/weather.js", "/ski/app/js/words.js", "/ski/black-mountain-of-maine/", "/ski/black-mountain-of-maine/data/areas.geojson", "/ski/black-mountain-of-maine/data/dem.geojson", "/ski/black-mountain-of-maine/data/info.geojson", "/ski/black-mountain-of-maine/data/lifts.geojson", "/ski/black-mountain-of-maine/data/peaks.geojson", "/ski/black-mountain-of-maine/data/places.geojson", "/ski/black-mountain-of-maine/data/runs.geojson", "/ski/black-mountain-of-maine/data/steep.geojson", "/ski/black-mountain-of-maine/data/tiles.geojson", "/ski/black-mountain-of-maine/data/trees.geojson", "/ski/black-mountain-of-maine/manifest.webmanifest", "/vendor/maplibre-gl/maplibre-gl.css", "/vendor/maplibre-gl/maplibre-gl.js"];

var CODE = 'code-3a2bf3f0b047';
// Not waited for: the page's own files are answered only when this worker is done starting
function fresh(c) {
  var ask = new MessageChannel(), none = setTimeout(function () { c.navigate('/ski/black-mountain-of-maine').catch(function () {}); }, 4000);
  ask.port1.onmessage = function () { clearTimeout(none); };
  c.postMessage({ fresh: 'black-mountain-of-maine', code: CODE }, [ask.port2]);
}
self.addEventListener('message', function (ev) { if (ev.data && ev.data.which === 'black-mountain-of-maine' && ev.source) ev.source.postMessage({ fresh: 'black-mountain-of-maine', code: CODE }); });
self.addEventListener('install', function (ev) {
  ev.waitUntil(caches.open(SHELL).then(function (c) {
    return c.addAll(FILES.map(function (u) { return new Request(u, { cache: 'reload' }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener('activate', function (ev) {
  ev.waitUntil(caches.keys().then(function (ks) {
    var old = ks.filter(function (k) { return k.indexOf('shell-black-mountain-of-maine-') === 0 && k !== SHELL; });
    return caches.open(SHELL).then(function (c) { return c.put('/net-first', new Response('1')); })
      .then(function () { return Promise.all(old.map(function (k) { return caches.open(k).then(function (c) { return c.match('/net-first'); }); })); })
      .then(function (marks) {
        return Promise.all(old.map(function (k) { return caches.delete(k); })).then(function () { return self.clients.claim(); })
          .then(function () { return old.length ? self.clients.matchAll({ type: 'window' }) : []; })
          .then(function (w) { w.forEach(function (c) { if (/^\/ski\/black-mountain-of-maine\/?$/.test(new URL(c.url).pathname)) fresh(c); }); });
      });
  }));
});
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
  var key = far ? '/ski/black-mountain-of-maine/' + u.href.slice(FAR.length).replace(/^[0-9a-f]{12}\//, '') : r, page = r.mode === 'navigate';
  if (r.method !== 'GET' || (!far && u.origin !== location.origin) || u.pathname === '/ski/black-mountain-of-maine-sw.js' || /\/pack\.json$|\.pdf$/.test(u.pathname)) return;
  // Saving a map asks with no-store: that must reach the server, not an older saved copy. (Reloading a page uses other words, and must work with no signal.)
  if (r.cache === 'no-store') return;
  ev.respondWith(caches.open(SHELL).then(function (c) { return c.match(page ? '/ski/black-mountain-of-maine/' : key, { ignoreSearch: true }); })
    .then(function (hit) { return hit || caches.match(key, { ignoreSearch: true }); })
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
