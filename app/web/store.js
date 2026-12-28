/* Trailcheat app: stands in for the browser's "caches", with real files. A phone may wipe a browser's storage when it runs short of
   room; files of the app stay. Same calls as the browser's own (only what js/offline.js and sw.js use), so they need no second version.
   One folder a cache. Each entry is a file, named after its address, and one line in the folder's index.
   The file is whole before its line is written: an app that is closed in the middle of a save never has a half picture.
   A new copy gets a file of its own, and the older one goes only after the new line is written: closed in between, the older one still counts. */
(function () {
  'use strict';
  var A = window.TRAILCHEAT_APP;
  A.native = function (method, options) { return window.Capacitor.nativePromise('Trailcheat', method, options || {}); };
  A.hear = function (event, f) { return window.Capacitor.addListener('Trailcheat', event, f); };
  var PIECE = 1125000;                              // bytes handed over at a time, 1.5 million characters as base64; a multiple of 3
  var byName = {}, root = '', plainFetch = window.fetch.bind(window);
  A.plainFetch = plainFetch;

  function hash(s) {                                // 106 bits of a well-known quick hash (cyrb53, two seeds)
    function one(seed) {
      var a = 0xdeadbeef ^ seed, b = 0x41c6ce57 ^ seed;
      for (var i = 0; i < s.length; i++) { var c = s.charCodeAt(i); a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677); }
      a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
      b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
      return (4294967296 * (2097151 & b) + (a >>> 0)).toString(16).padStart(14, '0');
    }
    return one(1) + one(2);
  }
  var made = 0;
  function fresh(u) { return hash(u + ' ' + Date.now() + ' ' + Math.random() + ' ' + (++made)); }       // a name no other file has
  function key(q) { var u = new URL(typeof q === 'string' ? q : q.url || String(q), window.location.href); u.hash = ''; return u.href; }
  function clean(e) {
    if (e && e.code === 'ROOM') { var full = new Error('No room left on this device'); full.name = 'QuotaExceededError'; return full; }
    return e;
  }
  function base64(blob) {
    return new Promise(function (yes, no) {
      var r = new FileReader();
      r.onload = function () { yes(String(r.result).slice(String(r.result).indexOf(',') + 1)); };
      r.onerror = function () { no(r.error); };
      r.readAsDataURL(blob);
    });
  }

  var turns = {};
  function Store(name) { this.name = name; this.has = new Map(); }
  Store.prototype.inTurn = function (work) {        // one change after another for one folder, also when it is thrown away and made again
    var next = (turns[this.name] || Promise.resolve()).then(work);
    turns[this.name] = next.catch(function () {});
    return next.catch(function (e) { throw clean(e); });
  };
  Store.prototype.match = async function (q) {
    var u = key(q), e = this.has.get(u), hit = e && await this.read(e), now = this.has.get(u);
    return hit || (now && now !== e ? this.read(now) : undefined);      // a new copy took its place while this one was read
  };
  Store.prototype.read = async function (e) {
    var r;
    try { r = await plainFetch(window.Capacitor.convertFileSrc(root + '/' + this.name + '/' + e.f)); } catch (x) { return undefined; }
    if (!r.ok) return undefined;                    // the file is gone: as if it had never been saved
    var b = await r.blob();
    if (b.size !== e.n) return undefined;
    return new Response(b.slice(0, b.size, e.h['content-type'] || ''), { status: 200, headers: e.h });
  };
  Store.prototype.put = async function (q, answer) {
    var me = this, u = key(q), h = {}, blob = await answer.blob(), f = fresh(u);
    answer.headers.forEach(function (v, k) { if (/^(content-type|x-from|last-modified|etag)$/i.test(k)) h[k.toLowerCase()] = v; });
    return this.inTurn(async function () {
      if (byName[me.name] !== me) return;           // thrown away meanwhile
      for (var i = 0; i === 0 || i < blob.size; i += PIECE) await A.native('storeWrite', { cache: me.name, file: f, data: await base64(blob.slice(i, i + PIECE)), first: i === 0 });      // piece by piece: never the whole file as text
      await me.commit(u, { f: f, n: blob.size, h: h });
    });
  };
  Store.prototype.commit = async function (u, e) {
    var was = this.has.get(u), o = { cache: this.name, file: e.f, size: e.n, line: JSON.stringify({ u: u, f: e.f, n: e.n, h: e.h }) };
    if (was && was.f !== e.f) o.old = was.f;
    await A.native('storeCommit', o);
    this.has.set(u, e);
  };
  // A map picture for a saved area, straight from its server into its file: it never passes through the page.
  // Answers like fetch; saved() writes it into the list. Used by js/offline.js.
  Store.prototype.fetch = async function (url, stop) {
    var me = this, u = key(url), f = fresh(u), d;
    try { d = await A.native('storeFetch', { url: u, cache: me.name, file: f }); } catch (e) { throw clean(e); }
    if (stop && stop.aborted) { var end = new Error('stopped'); end.name = 'AbortError'; throw end; }
    var h = new Headers(d.headers), type = h.get('content-type') || '', ok = d.status === 200;
    return { ok: ok, status: d.status, headers: h, body: { size: d.size, type: type }, saved: function () {
      return me.inTurn(async function () {
        if (byName[me.name] !== me) return;
        var keep = {};
        ['content-type', 'last-modified', 'etag'].forEach(function (k) { if (h.get(k)) keep[k] = h.get(k); });
        await me.commit(u, { f: f, n: d.size, h: keep });
      });
    } };
  };
  Store.prototype.keys = async function () { return Array.from(this.has.keys(), function (u) { return { url: u }; }); };
  Store.prototype.delete = function (q) {
    var me = this, u = key(q);
    return this.inTurn(async function () {
      var e = me.has.get(u);
      if (!e) return false;
      await A.native('storeRemove', { cache: me.name, file: e.f, line: JSON.stringify({ u: u, x: 1 }) });
      me.has.delete(u);
      return true;
    });
  };

  // Read once, when the app opens.
  var ready = A.native('storeOpen').then(function (d) {
    root = d.path;
    Object.keys(d.caches).forEach(function (name) {
      var s = byName[name] = new Store(name), lines = d.caches[name].split('\n'), n = 0;
      lines.forEach(function (l) {
        if (!l) return;
        n++;
        try { var e = JSON.parse(l); if (e.x) s.has.delete(e.u); else s.has.set(e.u, { f: e.f, n: e.n, h: e.h || {} }); } catch (x) { /* a line cut off by a crash */ }
      });
      if (n > s.has.size * 2 + 200) s.inTurn(function () {        // many old lines: write the list again
        return A.native('storeIndex', { cache: name, text: Array.from(s.has, function (p) { return JSON.stringify({ u: p[0], f: p[1].f, n: p[1].n, h: p[1].h }) + '\n'; }).join('') });
      }).catch(function () { /* next time */ });
    });
  });
  ready.catch(function (e) { if (window.console) console.warn('saved areas', e); });
  A.storeReady = ready;

  A.caches = {
    open: async function (name) { await ready; return byName[name] || (byName[name] = new Store(name)); },
    has: async function (name) { await ready; return !!byName[name]; },
    keys: async function () { await ready; return Object.keys(byName); },
    delete: async function (name) {
      await ready;
      var s = byName[name];
      if (!s) return false;
      delete byName[name];
      s.has = new Map();
      await s.inTurn(function () { return A.native('storeDrop', { cache: name }); });
      return true;
    },
    match: async function (q, o) {
      try { await ready; } catch (e) { return undefined; }        // nothing saved can be read: then it comes from its server. open() still fails, so the list never looks empty
      if (o && o.cacheName) return byName[o.cacheName] ? byName[o.cacheName].match(q) : undefined;
      var u = key(q), names = Object.keys(byName);
      for (var i = 0; i < names.length; i++) if (byName[names[i]].has.has(u)) { var hit = await byName[names[i]].match(u); if (hit) return hit; }
      return undefined;
    }
  };
})();
