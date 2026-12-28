/* Trailcheat app: what the website's code finds different inside the app. Runs before everything else on the page.
   1. Requests: the site's own files come from inside the app; layers and lists from trailcheat.com; saved areas from files, by the rules of sw.js.
   2. What a visitor made (markers, tracks, trips, choices) is copied from the browser's storage to a file, because a phone may wipe that storage.
   3. Links: other websites open in a browser over the app.
   4. Location, the track and the screen: the phone's own, so there is one question for all and the track goes on with the screen off.
   5. PDF maps, and GPX or KML files opened from Files or Mail. */
(function () {
  'use strict';
  var A = window.TRAILCHEAT_APP, plain = A.plainFetch, ROOT = new URL('/', window.location.href).href;
  var CONTENT = ROOT + '_capacitor_';

  // ---- 1. Requests
  // Lists of the site that change without a new app. Code never comes from the network: it changes only with a new version of the app.
  // A ski resort in the map's 3D view (js/ski3d.js): its lifts, trees and buildings, and its page, read as text only for where the big files are.
  var SKI = /^ski\/[a-z0-9-]+\/(data\/(lifts\.geojson|trees\.geojson|trees\.bin|buildings\.geojson))?$/;
  function live(path) { return /^layers\/[^?#]+\.json$/.test(path) || /^js\/(idaho-closures|forest-orders)\.json$/.test(path) || path === 'favicon.svg?check' || SKI.test(path); }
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
    if ((!r || !r.ok || r.headers.get('X-No-Signal')) && !dead(broke) && A.bundled.indexOf(path) >= 0) r = await plain(ROOT + path);       // no signal, never saved: the list the app came with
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
  var KEPT = 'app-kept', OWED = 'app-owed', change = 0, told2 = false, timer = 0, box = window.localStorage, set = Storage.prototype.setItem, drop = Storage.prototype.removeItem, holding = true;
  function keep() {
    clearTimeout(timer); timer = 0;
    if (holding) return;
    var all = {};
    for (var i = 0; i < box.length; i++) { var k = box.key(i); if (k !== KEPT && k !== OWED) all[k] = box.getItem(k); }
    var mine = change;
    A.native('keepWrite', { text: JSON.stringify(all) }).then(function () { told2 = false; if (mine === change) drop.call(box, OWED); }, function (e) {
      if (window.console) console.warn('not kept', e);
      if (told2) return;                             // said once, not at every change
      told2 = true;
      whenMap(function () { window.BCM.toast((e && e.code === 'ROOM' ? 'No room left on this phone: your' : 'Your') + ' last change is not safely saved yet. Trailcheat will try again.', true); });
    });
  }
  // The file is behind until a write of the newest state succeeded. The mark outlives the app, so the next start writes again.
  function owe() { change++; try { if (!box.getItem(OWED)) set.call(box, OWED, '1'); } catch (e) { /* no room for the mark: the write itself still follows */ } }
  // On the way out there is no time to wait: js/tools.js and others write their last bit just then.
  var leaving = false, asked2 = false;
  function soon() {
    if (!leaving && document.visibilityState !== 'hidden') { if (!timer) timer = setTimeout(keep, 400); return; }
    if (!asked2) { asked2 = true; Promise.resolve().then(function () { asked2 = false; keep(); }); }
  }
  Storage.prototype.setItem = function (k, v) { set.call(this, k, v); if (this === box) { owe(); soon(); } };
  Storage.prototype.removeItem = function (k) { drop.call(this, k); if (this === box) { owe(); soon(); } };
  document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden' ? timer : box.getItem(OWED)) keep(); });
  window.addEventListener('pagehide', function () { leaving = true; if (timer) keep(); });
  window.addEventListener('pageshow', function () { leaving = false; });
  // The mark is in the browser's storage: gone means the storage was wiped (or the app is new), and the file has what was there.
  if (box.getItem(KEPT)) { holding = false; if (box.getItem(OWED)) keep(); }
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
    if (!a || a.getAttribute('href').charAt(0) === '#') return;
    var u = new URL(a.href, window.location.href), path = pathOf(u.href.split(/[?#]/)[0]);
    if (u.protocol === 'blob:' || u.protocol === 'data:') return;       // a file made on the phone
    if (path !== null && Object.prototype.hasOwnProperty.call(PAGES, path)) { e.preventDefault(); window.location.href = ROOT + PAGES[path] + u.hash; return; }
    if (path !== null) u = new URL(path + u.search + u.hash, A.site);
    if (!/^https?:$/.test(u.protocol)) return;       // sms: and the like: the phone knows what to do
    e.preventDefault();
    A.open(u.href).catch(function () { if (window.BCM && window.BCM.toast) window.BCM.toast('That page did not open.', true); });
  });

  // ---- 4. Location: the phone's own service, asked through the native part. The browser's is never used, so nobody is asked twice.
  var NO = { 1: 'Location is off for Trailcheat', 2: 'No position now', 3: 'No position in time' };
  var last = null, watchers = {}, number = 0, open = 0, answered = 0, running = false, access = null, status = new EventTarget();
  status.onchange = null;
  Object.defineProperty(status, 'state', { get: function () { return access || 'prompt'; } });
  function fault(code) { return { code: code, message: NO[code], PERMISSION_DENIED: 1, POSITION_UNAVAILABLE: 2, TIMEOUT: 3 }; }
  function orNull(v) { return v === undefined ? null : v; }
  function run() {
    var want = access === 'granted' && Object.keys(watchers).length > 0;
    if (want !== running) { running = want; A.native('geoWatch', { on: want }).catch(function () { running = !want; }); }
  }
  function took(d) {
    var was = access;
    access = d.state;
    if (was !== null && was !== access) { var e = new Event('change'); status.dispatchEvent(e); if (status.onchange) status.onchange(e); }
    if (access === 'denied') Object.keys(watchers).forEach(function (id) { var w = watchers[id]; drop1(id); if (w.no) w.no(fault(1)); });
    run();
  }
  function drop1(id) { if (watchers[id]) { clearTimeout(watchers[id].timer); delete watchers[id]; } }
  function follow(yes, no, o, once) {
    var id = ++number, w = watchers[id] = { yes: yes, no: no, once: once }, max = o && o.timeout;
    function wait() { if (max > 0 && max < 1e9) w.timer = setTimeout(function () { if (watchers[id] !== w) return; if (once) drop1(id); run(); if (w.no) w.no(fault(3)); }, max); }
    (access === 'granted' ? Promise.resolve({ state: access }) : question()).then(function (d) {
      if (watchers[id] !== w) return;
      took(d);
      if (watchers[id] !== w) return;
      wait();                                      // the time to answer the phone's question does not count
      if (last && Date.now() - last.timestamp <= Math.max(1000, (o && o.maximumAge) || 0)) setTimeout(function () { if (watchers[id] === w) give(id, last); }, 0);
    }).catch(function () { if (watchers[id] === w) { drop1(id); if (w.no) w.no(fault(2)); } });
    return id;
  }
  function question() { function shut() { open--; answered = Date.now(); } open++; var q = A.native('geoAsk'); q.then(shut, shut); return q; }
  // Still open, or answered only now: the phone gets the same time to look as if it had been asked at once
  A.asking = function () { return open > 0 || Date.now() - answered < 25000; };
  // The website's messages send people to the settings of their browser. Here it is the phone.
  A.words = function (text) {
    if (!/ocation/.test(text) || !/your browser/.test(text)) return text;
    return /^No location yet/.test(text) ? 'No location yet. Check that Location Services is on in Settings, then try again.' : 'Location is off for Trailcheat. Allow it in Settings, then try again.';
  };
  function give(id, p) { var w = watchers[id]; clearTimeout(w.timer); if (w.once) { drop1(id); run(); } w.yes(p); }
  own(navigator, 'geolocation', {
    getCurrentPosition: function (yes, no, o) { follow(yes, no, o, true); },
    watchPosition: function (yes, no, o) { return follow(yes, no, o, false); },
    clearWatch: function (id) { drop1(id); run(); }
  });
  A.hear('position', function (d) {
    last = { timestamp: d.time, coords: { latitude: d.lat, longitude: d.lon, accuracy: d.accuracy, altitude: orNull(d.altitude), altitudeAccuracy: orNull(d.altitudeAccuracy), heading: orNull(d.heading), speed: orNull(d.speed) } };
    Object.keys(watchers).forEach(function (id) { if (watchers[id]) give(id, last); });
  });
  A.hear('lost', function () { Object.keys(watchers).forEach(function (id) { var w = watchers[id]; if (w && !w.once && w.no) w.no(fault(2)); }); });
  A.hear('access', took);
  // A page that was loaded again: the phone may still run for the old one.
  var known = A.native('geoWatch', { on: false }).then(function () { return A.native('geoState'); }).then(function (d) { if (access === null) took(d); });
  known.catch(function (e) { if (window.console) console.warn('location', e); });
  // The app opens without a question. Where the phone already said yes, the map opens where the person is.
  A.located = function (f) { known.then(function () { if (access === 'granted') f(); }).catch(function () {}); };
  var asked = navigator.permissions && navigator.permissions.query.bind(navigator.permissions);
  own(navigator, 'permissions', { query: function (q) { return q && q.name === 'geolocation' ? known.then(function () { return status; }) : asked ? asked(q) : Promise.reject(new TypeError('not known')); } });

  // The screen stays on while somebody holds it (following a trip, saving an area)
  var held = 0;
  function light() { return A.native('awake', { on: held > 0 }); }
  own(navigator, 'wakeLock', { request: function () {
    held++;
    var l = new EventTarget();
    l.released = false; l.type = 'screen';
    l.release = function () { if (l.released) return Promise.resolve(); l.released = true; held--; return light().then(function () { l.dispatchEvent(new Event('release')); }); };
    return light().then(function () { return l; }, function (e) { held--; l.released = true; throw e; });
  } });
  light().catch(function () {});

  // The track: the phone's file is the truth. This reads only the lines it has not seen.
  var WHY = { DENIED: 'Location is off for Trailcheat. Allow it in Settings, Privacy, Location Services to record.', APPROXIMATE: 'A track needs your exact location. Turn on Precise Location for Trailcheat in Settings.',
    ROOM: 'No room left on this phone to record a track.', BUSY: 'One moment: the phone is still being asked.',
    STOPPED: 'Recording was not started.', FILE: 'The track on this phone could not be read, so nothing was changed. Close the app, open it again and try once more.' };
  var ENDED = { closed: 'Recording ended when the app was closed. What was recorded until then is kept.', permission: 'Recording ended: location was turned off for Trailcheat.',
    approximate: 'Recording ended: exact location was turned off for Trailcheat.', room: 'Recording ended: no room left on this phone. Save the track to a file.' };
  var segs = [], seen = 0, shows = null, reading = Promise.resolve();
  function inTurn(work) {                          // one after another: two readings at once would count lines twice, and one under way must not bring back a deleted track
    var next = reading.then(work);
    reading = next.catch(function (e) { if (window.console) console.warn('track', e); });
    return next;
  }
  function refresh() {
    return inTurn(async function () {
      var s = await A.native('trackState');
      if (s.lines < seen) { segs = []; seen = 0; }
      if (s.lines > seen) {
        var d = await A.native('trackRead', { from: seen });
        d.lines.forEach(function (l) { var p = JSON.parse(l); seen++; if (Array.isArray(p)) segs[segs.length - 1].push(p); else if (p.s) segs.push([]); });
      }
      var said = '', mark = s.end + ' ' + s.endTime;
      if (!s.on && ENDED[s.end] && box.getItem('track-ended') !== mark) { said = ENDED[s.end]; box.setItem('track-ended', mark); }
      if (shows) shows({ on: s.on, since: s.since, segs: segs, said: said });
    });
  }
  // Before the first recording: what it does, in words, and the person starts it (or not).
  function explain() {
    if (box.getItem('track-told')) return Promise.resolve(true);
    return new Promise(function (yes) {
      var d = document.createElement('dialog');
      d.className = 'app-ask'; d.setAttribute('aria-labelledby', 'app-ask-title');
      d.innerHTML = '<h2 id="app-ask-title">Record my track?</h2><p>Trailcheat uses your location to record your route in the background, even with the screen off. This uses battery. Swiping the app away stops recording.</p>' +
        '<p>The track stays on this device.</p><div><button type="button" value="no">Cancel</button><button type="button" value="yes">Start recording</button></div>';
      d.addEventListener('click', function (e) { if (e.target.value) d.close(e.target.value); });
      d.addEventListener('close', function () { var ok = d.returnValue === 'yes'; d.remove(); if (ok) box.setItem('track-told', '1'); yes(ok); });
      document.body.appendChild(d); d.showModal();
    });
  }
  A.track = {
    start: function () { return explain().then(function (ok) { return ok ? begin() : refresh(); }); },
    stop: function () { return A.native('trackStop').then(refresh); },
    clear: function () {
      return inTurn(function () { return A.native('trackClear').then(function () { segs = []; seen = 0; }); })
        .catch(function () { window.BCM.toast('The track could not be deleted. Try again.', true); }).then(refresh);
    },
    follow: function (f) { shows = f; refresh(); }
  };
  function begin() { return A.native('trackStart').then(refresh, function (e) { throw new Error(WHY[e.code] || 'Recording did not start. Try again.'); }); }
  A.hear('track', refresh);

  // The phone tells the height of its status bar a moment late, and again when it is turned. The buttons under the top bar are placed by it (js/map-controls.js).
  ready2(function () {
    var bar = document.createElement('div');
    bar.id = 'app-inset'; bar.setAttribute('aria-hidden', 'true'); document.body.appendChild(bar);
    if (window.ResizeObserver) new ResizeObserver(function () { window.dispatchEvent(new Event('resize')); }).observe(bar);
  });

  // ---- 5. PDF maps, and files opened from Files or Mail
  function ready2(f) { if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', f); else f(); }
  ready2(function () {
    var at = document.getElementById('tool-gpx-in');
    if (!at) return;
    var b = document.createElement('button');
    b.type = 'button'; b.id = 'tool-pdf'; b.textContent = 'PDF maps';
    b.insertAdjacentHTML('afterbegin', '<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"><path d="M14 2H5v20h14V7zM14 2v5h5M8 13h8M8 17h5"/></svg>');
    b.addEventListener('click', function () { A.native('sheets').catch(function () { window.BCM.toast('PDF maps did not open. Try again.', true); }); });
    at.parentNode.insertBefore(b, at);
  });
  function whenMap(f, n) { var m = window.BCM && window.BCM.held && window.BCM.map; if (m && m.style && m.style._loaded) f(); else if ((n || 0) < 120) setTimeout(function () { whenMap(f, (n || 0) + 1); }, 250); }
  A.hear('file', function (d) {
    whenMap(function () {
      if (d.problem) { window.BCM.toast(d.problem === 'big' ? 'That file is over 20 MB: too big to show.' : 'That file could not be read.', true); return; }
      var input = document.getElementById('tool-gpx-file'), t = new DataTransfer();        // the same way as a file picked under Tools
      if (!input) return;
      t.items.add(new File([d.text], d.name)); input.files = t.files; input.dispatchEvent(new Event('change'));
    });
  });
})();
