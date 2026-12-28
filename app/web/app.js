/* Trailcheat app: what the website's code finds different inside the app. Runs before everything else on the page.
   1. Requests: the site's own files come from inside the app; layers and lists from trailcheat.com; saved areas from files, by the rules of sw.js.
   2. What a visitor made (markers, tracks, trips, choices) is copied from the browser's storage to a file, because a phone may wipe that storage.
   3. Links: other websites open in a browser over the app. */
(function () {
  'use strict';
  var A = window.TRAILCHEAT_APP, plain = A.plainFetch, ROOT = new URL('/', window.location.href).href;
  var CONTENT = ROOT + '_capacitor_';

  // ---- 1. Requests
  // Lists of the site that change without a new app. Code never comes from the network: it changes only with a new version of the app.
  function live(path) { return /^layers\/[^?#]+\.json$/.test(path) || /^js\/(idaho-closures|forest-orders)\.json$/.test(path) || path === 'favicon.svg?check'; }
  function pathOf(url) { return url.indexOf(ROOT) === 0 && url.indexOf(CONTENT) !== 0 ? url.slice(ROOT.length) : null; }
  function net(q, o) {                               // to the real network, under the address the file has on the website
    var r = typeof q === 'string' || q instanceof URL ? null : q, url = new URL(r ? r.url : String(q), ROOT).href, path = pathOf(url);
    o = o || {};
    if (path === null || !live(path)) return plain(q, o);
    return plain(A.site + path, { signal: o.signal || (r && r.signal) || undefined, cache: o.cache || (r && r.cache) || 'default', credentials: 'omit' });
  }
  // The website's offline rules (sw.js), given what a service worker would have.
  var told = [], heard = { fetch: [], message: [] };
  A.rules({
    registration: { scope: ROOT, unregister: function () {} }, skipWaiting: function () {},
    clients: { claim: function () {}, matchAll: function () { return Promise.resolve([{ postMessage: function (d) { told.forEach(function (f) { f({ data: d }); }); } }]); } },
    addEventListener: function (name, f) { if (heard[name]) heard[name].push(f); }
  }, A.caches, net, function () { /* js/storage.js is on the page already */ });
  function byRules(req) {
    var answer = null;
    heard.fetch.forEach(function (f) { f({ request: req, clientId: 'app', respondWith: function (p) { answer = Promise.resolve(p); } }); });
    return answer || net(req);
  }
  // Countries whose pictures are switched off: their areas are not offered either.
  var gone = [A.off.swisstopo && 'CH', A.off.ontario && 'ON'].filter(Boolean), goneAreas = null;
  function leftOut(a) { return (a.states || []).length > 0 && a.states.every(function (s) { return gone.indexOf(s) >= 0; }); }
  async function trim(path, r) {
    if (!gone.length || !r.ok || !/^layers\/(areas|names|towns|famous)\.json$/.test(path)) return r;
    var d = JSON.parse(await r.text());
    if (path === 'layers/areas.json') { goneAreas = d.filter(leftOut).map(function (a) { return a.id; }); d = d.filter(function (a) { return !leftOut(a); }); }
    else {
      if (!goneAreas) await window.fetch('layers/areas.json');
      (goneAreas || []).forEach(function (id) { delete d[id]; });
    }
    return new Response(JSON.stringify(d), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
  function dead(e) { return e && e.name === 'AbortError'; }
  async function answer(path, req) {
    var r = null, broke = null;
    try { r = await byRules(req); } catch (e) { broke = e; }
    if (path === null) { if (broke) throw broke; if (r.type === 'error') throw new TypeError('no answer'); return r; }
    if ((!r || !r.ok) && !dead(broke) && A.bundled.indexOf(path) >= 0) r = await plain(ROOT + path);       // no signal, never saved: the list the app came with
    if (!r) throw broke;
    if (r.type === 'error') throw new TypeError('no answer');
    return trim(path, r);
  }
  window.fetch = function (q, o) {
    var req, url;
    try { url = new URL(typeof q === 'string' || q instanceof URL ? String(q) : q.url, window.location.href); } catch (e) { return plain(q, o); }
    if (A.shut.indexOf(url.hostname) >= 0) return Promise.resolve(new Response('', { status: 404 }));      // switched off in app/sources.json
    url.hash = '';
    var path = pathOf(url.href), own = path !== null && live(path);
    if ((o && o.method && o.method !== 'GET') || (typeof q === 'object' && q.method && q.method !== 'GET')) return plain(q, o);
    if (path !== null && !own || !/^(https?|capacitor):$/.test(url.protocol) || url.href.indexOf(CONTENT) === 0) return plain(q, o);
    try { req = new Request(typeof q === 'string' || q instanceof URL ? url.href : q, o); } catch (e) { return plain(q, o); }
    return answer(own ? path : null, req);
  };
  // For pictures drawn with <img>, which do not pass through fetch (js/around.js)
  A.image = function (img, url) {
    window.fetch(url).then(function (r) { if (!r.ok) throw 0; return r.blob(); }).then(function (b) {
      var at = URL.createObjectURL(b), done = function () { URL.revokeObjectURL(at); };
      img.addEventListener('load', done, { once: true }); img.addEventListener('error', done, { once: true });
      img.src = at;
    }).catch(function () { if (img.onerror) img.onerror(); });
  };
  // The planner's worker asks for its files here (web/worker.js).
  var Plain = window.Worker;
  window.Worker = function (url, o) {
    var w = new Plain(url, o);
    if (!/(^|\/)plan-worker\.js$/.test(String(url))) return w;
    w.addEventListener('message', function (e) {
      var d = e.data;
      if (!d || !d.trailAsk) return;
      e.stopImmediatePropagation();
      window.fetch(d.url).then(function (r) { return r.arrayBuffer().then(function (b) { w.postMessage({ trailAnswer: d.trailAsk, status: r.status, body: b }, [b]); }); })
        .catch(function () { w.postMessage({ trailAnswer: d.trailAsk, failed: true }); });
    });
    return w;
  };
  window.Worker.prototype = Plain.prototype;

  // What js/offline.js looks for before it offers to save
  function own(on, name, value) { try { Object.defineProperty(on, name, { value: value, configurable: true }); } catch (e) { if (window.console) console.warn(name, e); } }
  own(window, 'caches', A.caches);
  var reg = { unregister: function () { return Promise.resolve(true); } };
  own(navigator, 'serviceWorker', {
    register: function () { return Promise.resolve(reg); }, getRegistration: function () { return Promise.resolve(reg); }, ready: Promise.resolve(reg),
    controller: { postMessage: function (d) { heard.message.forEach(function (f) { f({ data: d }); }); } },
    addEventListener: function (name, f) { if (name === 'message') told.push(f); }
  });
  own(navigator, 'storage', {
    persist: function () { return Promise.resolve(true); },
    estimate: function () { return A.native('storeFree').then(function (d) { return { usage: 0, quota: d.free }; }); }
  });

  // ---- 2. Markers, tracks, trips and choices, kept in a file too
  var KEPT = 'app-kept', timer = 0, box = window.localStorage, set = Storage.prototype.setItem, drop = Storage.prototype.removeItem, holding = true;
  function keep() {
    clearTimeout(timer); timer = 0;
    if (holding) return;
    var all = {};
    for (var i = 0; i < box.length; i++) { var k = box.key(i); if (k !== KEPT) all[k] = box.getItem(k); }
    A.native('keepWrite', { text: JSON.stringify(all) }).catch(function (e) { if (window.console) console.warn('not kept', e); });
  }
  function soon() { if (!timer) timer = setTimeout(keep, 400); }
  Storage.prototype.setItem = function (k, v) { set.call(this, k, v); if (this === box) soon(); };
  Storage.prototype.removeItem = function (k) { drop.call(this, k); if (this === box) soon(); };
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden' && timer) keep(); });
  // The mark is in the browser's storage: gone means the storage was wiped (or the app is new), and the file has what was there.
  if (box.getItem(KEPT)) holding = false;
  else A.native('keepRead').then(function (d) {
    var had = d.text ? JSON.parse(d.text) : {}, names = Object.keys(had);
    names.forEach(function (k) { set.call(box, k, had[k]); });
    set.call(box, KEPT, '1');
    holding = false;
    if (names.length) window.location.reload(); else soon();
  }).catch(function (e) { if (window.console) console.warn('kept file', e); });      // unreadable: never written over, and tried again next time

  // ---- 3. Links
  A.open = function (url) { return A.native('open', { url: url }); };
  var PAGES = { '': 'index.html', 'map': 'index.html', 'map.html': 'index.html', 'index.html': 'index.html', 'sources': 'sources/index.html', 'sources/': 'sources/index.html' };
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]');
    if (!a || a.hasAttribute('download') || a.getAttribute('href').charAt(0) === '#') return;
    var u = new URL(a.href, window.location.href), path = pathOf(u.href.split(/[?#]/)[0]);
    if (u.protocol === 'blob:') return;
    if (path !== null && Object.prototype.hasOwnProperty.call(PAGES, path)) { e.preventDefault(); window.location.href = ROOT + PAGES[path] + u.hash; return; }
    if (path !== null && /^vendor\//.test(path)) return;
    if (path !== null) u = new URL(path + u.hash, A.site);
    if (!/^https?:$/.test(u.protocol)) return;       // sms: and the like: the phone knows what to do
    e.preventDefault();
    A.open(u.href).catch(function () { if (window.BCM && window.BCM.toast) window.BCM.toast('That page did not open.', true); });
  });
})();
