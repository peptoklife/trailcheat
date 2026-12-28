// Stands in for the phone in tests: serves app/www as the app's own address, and does what the native plugin must do, with real files.
// Its answers are the contract for native/: keep the three (this, iPhone, Android) the same.
const http = require('http'), fs = require('fs'), path = require('path');
const TYPES = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', png: 'image/png', pbf: 'application/octet-stream' };
const NAME = /^[a-z0-9-]{1,80}$/;
exports.start = function (www, data) {
  const off = path.join(data, 'offline'), kept = path.join(data, 'kept.json');
  fs.mkdirSync(off, { recursive: true });
  const calls = { opened: [], writes: 0, breakAfter: 0 };
  const dir = (c) => { if (!NAME.test(c)) throw new Error('bad cache name ' + c); return path.join(off, c); };
  const file = (c, f) => { if (!/^[0-9a-f]{28}$/.test(f)) throw new Error('bad file name ' + f); return path.join(dir(c), f); };
  const does = {
    storeOpen() {
      const caches = {};
      for (const c of fs.readdirSync(off)) {
        for (const f of fs.readdirSync(path.join(off, c))) if (f.endsWith('.part')) fs.rmSync(path.join(off, c, f));
        const i = path.join(off, c, 'index'); caches[c] = fs.existsSync(i) ? fs.readFileSync(i, 'utf8') : '';
      }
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
    storeCommit(o) {
      const p = file(o.cache, o.file);
      if (fs.statSync(p + '.part').size !== o.size) throw new Error('size of ' + o.file);
      fs.renameSync(p + '.part', p); fs.appendFileSync(path.join(dir(o.cache), 'index'), o.line + '\n'); return {};
    },
    storeRemove(o) { const p = file(o.cache, o.file); fs.appendFileSync(path.join(dir(o.cache), 'index'), o.line + '\n'); fs.rmSync(p, { force: true }); return {}; },
    storeIndex(o) { fs.writeFileSync(path.join(dir(o.cache), 'index'), o.text); return {}; },
    storeDrop(o) { fs.rmSync(dir(o.cache), { recursive: true, force: true }); return {}; },
    storeFree() { return { free: 20e9 }; },
    keepRead() { return { text: fs.existsSync(kept) ? fs.readFileSync(kept, 'utf8') : '' }; },
    keepWrite(o) { fs.writeFileSync(kept + '.new', o.text); fs.renameSync(kept + '.new', kept); return {}; },
    open(o) { calls.opened.push(o.url); return {}; }
  };
  const server = http.createServer((q, r) => {
    const p = decodeURIComponent(q.url.split('?')[0]);
    let f = p.startsWith('/_capacitor_file_') ? p.slice(17) : path.join(www, p);
    if (p.startsWith('/_capacitor_file_') ? !path.resolve(f).startsWith(off) : !path.resolve(f).startsWith(www)) { r.writeHead(403); return r.end(); }
    if (!path.extname(p) && !p.startsWith('/_capacitor_file_')) f = path.join(www, 'index.html');       // as Capacitor's own router does
    fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TYPES[path.extname(f).slice(1)] || 'text/html', 'Cache-Control': 'no-cache' }); r.end(b); });
  });
  return new Promise((yes) => server.listen(0, '127.0.0.1', () => {
    const root = 'http://localhost:' + server.address().port;
    yes({ root, calls, stop: () => server.close(), async attach(context) {
      await context.exposeBinding('phoneCall', (_, plugin, method, o) => {
        if (plugin !== 'Trailcheat' || !does[method]) return { error: 'no such method ' + plugin + '.' + method };
        try { return { ok: does[method](o) }; } catch (e) { return { error: e.message, code: e.code }; }
      });
      await context.addInitScript(() => {
        window.Capacitor = {
          nativePromise: (p, m, o) => window.phoneCall(p, m, o).then((r) => { if (r.ok) return r.ok; const e = new Error(r.error); e.code = r.code; throw e; }),
          convertFileSrc: (f) => location.origin + '/_capacitor_file_' + f
        };
      });
    } });
  }));
};
