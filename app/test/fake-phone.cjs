// Stands in for the phone in tests: serves app/www as the app's own address, and does what the native plugin must do, with real files.
// Its answers are the contract for native/: keep the three (this, iPhone, Android) the same.
const http = require('http'), fs = require('fs'), path = require('path');
const TYPES = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', pbf: 'application/octet-stream' };
const NAME = /^[a-z0-9-]{1,80}$/;
exports.start = function (www, data) {
  const off = path.join(data, 'offline'), kept = path.join(data, 'kept.json');
  fs.mkdirSync(off, { recursive: true });
  const calls = { opened: [], writes: 0, fetched: 0, signal: true, awake: false, sheets: 0, asked: 0 };
  const geo = { state: 'prompt', precise: true, answer: 'denied', on: false }, track = { lines: [], on: false, since: 0 };        // set by a test
  const HOSTS = ['trailcheat.com', 'files.trailcheat.com', 'basemap.nationalmap.gov', 'imagery.nationalmap.gov', 's3.amazonaws.com'];
  const bad = (code) => { const e = new Error(code); e.code = code; return e; };
  const access = () => ({ state: geo.state, precise: geo.precise });
  const state = () => { const o = { on: track.on, lines: track.lines.length, points: track.lines.filter((l) => l[0] === '[').length, metres: 0, climb: 0 }; if (track.since) o.since = track.since; if (track.end) { o.end = track.end; o.endTime = track.endTime; } return o; };
  const ask = () => { if (geo.state === 'prompt') { calls.asked++; geo.state = geo.answer; } };
  const dir = (c) => { if (!NAME.test(c)) throw new Error('bad cache name ' + c); return path.join(off, c); };
  const file = (c, f) => { if (!/^[0-9a-f]{28}$/.test(f)) throw new Error('bad file name ' + f); return path.join(dir(c), f); };
  // One line more in an index; a line cut off by a crash must not eat it
  const add = (c, line) => { const i = path.join(dir(c), 'index'), had = fs.existsSync(i) ? fs.readFileSync(i, 'utf8') : ''; fs.appendFileSync(i, (had && !had.endsWith('\n') ? '\n' : '') + line + '\n'); };
  // Files no line names: a save or a replacement that was cut off. The list of files is read BEFORE the index, so a file saved meanwhile is safe.
  const tidy = (c, cut) => { const files = fs.readdirSync(path.join(off, c)), i = path.join(off, c, 'index'), text = fs.existsSync(i) ? fs.readFileSync(i, 'utf8') : '', named = new Set(text.match(/"f":"[0-9a-f]{28}"/g) || []);
    for (const f of files) if (f.endsWith('.part') ? cut : (/^[0-9a-f]{28}$/.test(f) && !named.has(`"f":"${f}"`))) fs.rmSync(path.join(off, c, f)); return text; };
  const does = {
    storeOpen() { if (calls.noDisk) throw bad('FILE');
      const caches = {};
      for (const c of fs.readdirSync(off)) caches[c] = tidy(c, true);
      return { path: off, caches };
    },
    storeWrite(o) {
      calls.writes++;
      if (calls.full) { const e = new Error('full'); e.code = 'ROOM'; throw e; }
      fs.mkdirSync(dir(o.cache), { recursive: true });
      const p = file(o.cache, o.file) + '.part', b = Buffer.from(o.data, 'base64');
      if (o.first) fs.writeFileSync(p, b); else fs.appendFileSync(p, b);
      return {};
    },
    async storeFetch(o) {
      const u = new URL(o.url), p = file(o.cache, o.file) + '.part';
      if (u.protocol !== 'https:' || u.port || u.username || !HOSTS.includes(u.hostname) || (u.hostname === 's3.amazonaws.com' && !u.pathname.startsWith('/elevation-tiles-prod/'))) throw bad('HOST');
      if (!calls.signal) throw new Error('no signal');
      const r = await fetch(u), b = Buffer.from(await r.arrayBuffer()), headers = {};
      for (const k of ['content-type', 'last-modified', 'etag', 'retry-after']) if (r.headers.get(k)) headers[k] = r.headers.get(k);
      if (r.status === 200 && b.length && /^image\//.test(headers['content-type'] || '')) { fs.mkdirSync(dir(o.cache), { recursive: true }); fs.writeFileSync(p, b); calls.fetched++; }
      return { status: r.status, size: b.length, headers };
    },
    storeCommit(o) {
      const p = file(o.cache, o.file);
      if (fs.statSync(p + '.part').size !== o.size) throw new Error('size of ' + o.file);
      const old = o.old && file(o.cache, o.old); fs.renameSync(p + '.part', p); if (calls.crash) throw new Error('closed here'); add(o.cache, o.line); if (old) fs.rmSync(old, { force: true }); return {};
    },
    storeRemove(o) { const p = file(o.cache, o.file); add(o.cache, o.line); fs.rmSync(p, { force: true }); return {}; },
    storeIndex(o) { fs.writeFileSync(path.join(dir(o.cache), 'index'), o.text); tidy(o.cache, false); return {}; },
    storeDrop(o) { fs.rmSync(dir(o.cache), { recursive: true, force: true }); return {}; },
    storeFree() { return { free: 20e9 }; },
    keepRead() { if (calls.unread) throw bad('FILE'); return { text: fs.existsSync(kept) ? fs.readFileSync(kept, 'utf8') : '' }; },
    keepWrite(o) { if (calls.keepFull) throw bad('ROOM'); fs.writeFileSync(kept + '.new', o.text); fs.renameSync(kept + '.new', kept); return {}; },
    open(o) { calls.opened.push(o.url); return {}; },
    awake(o) { calls.awake = o.on; return {}; },
    sheets() { calls.sheets++; return {}; },
    geoState: access,
    async geoAsk() { if (geo.slow && geo.state === 'prompt') await new Promise((y) => setTimeout(y, geo.slow)); ask(); return access(); },
    geoWatch(o) { geo.on = o.on; return {}; },
    trackStart() {
      ask();
      if (geo.state !== 'granted') throw bad('DENIED');
      if (!geo.precise) throw bad('APPROXIMATE');
      if (!track.on) { const t = Math.floor(Date.now() / 1000); track.lines.push(`{"s":${t}}`); Object.assign(track, { on: true, since: t, end: '', endTime: 0 }); }
      return state();
    },
    trackStop() { if (track.on) end('user'); return state(); },
    trackState: state,
    async trackRead(o) { const lines = track.lines.slice(o.from); if (calls.slowRead) await calls.slowRead; return { lines }; },
    trackClear() { if (calls.noClear) throw bad('FILE'); Object.assign(track, { lines: [], on: false, since: 0, end: '', endTime: 0 }); return state(); }
  };
  const end = (why) => { const t = Math.floor(Date.now() / 1000); track.lines.push(`{"x":"${why}","t":${t}}`); Object.assign(track, { on: false, end: why, endTime: t }); };
  const server = http.createServer((q, r) => {
    const p = decodeURIComponent(q.url.split('?')[0]);
    let f = p.startsWith('/_capacitor_file_') ? p.slice(17) : path.join(www, p);
    if (p.startsWith('/_capacitor_file_') ? !path.resolve(f).startsWith(off) : !path.resolve(f).startsWith(www)) { r.writeHead(403); return r.end(); }
    if (!path.extname(p) && !p.startsWith('/_capacitor_file_')) f = path.join(www, 'index.html');       // as Capacitor's own router does
    fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYPES[path.extname(f).slice(1)] || 'text/html', 'Cache-Control': 'no-cache' }); r.end(b); });
  });
  return new Promise((yes) => server.listen(0, '127.0.0.1', () => {
    const root = 'http://localhost:' + server.address().port;
    yes({ root, calls, geo, track, end, state, access, send: (page, event, d) => page.evaluate(([e, x]) => (window.phoneHears[e] || []).forEach((f) => f(x)), [event, d]), stop: () => server.close(), async attach(context) {
      await context.exposeBinding('phoneCall', async (_, plugin, method, o) => {
        if (plugin !== 'Trailcheat' || !does[method]) return { error: 'no such method ' + plugin + '.' + method };
        try { return { ok: await does[method](o) }; } catch (e) { return { error: e.message, code: e.code }; }
      });
      await context.addInitScript(() => {
        window.phoneHears = {};
        window.Capacitor = {
          addListener: (p, e, f) => { const l = window.phoneHears[e] = window.phoneHears[e] || []; l.push(f); return { remove: () => l.splice(l.indexOf(f), 1) }; },
          nativePromise: (p, m, o) => window.phoneCall(p, m, o).then((r) => { if (r.ok) return r.ok; const e = new Error(r.error); e.code = r.code; throw e; }),
          convertFileSrc: (f) => location.origin + '/_capacitor_file_' + f
        };
      });
    } });
  }));
};
