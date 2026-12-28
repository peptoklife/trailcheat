// Copies the website into app/www, the folder the app carries. The website stays the ONE source: nothing in app/www is edited by hand
// and nothing there is committed. Run it before every build: node app/copy-site.mjs
// It stops with an error when the site has changed so that a step no longer fits, instead of making a half-working app.
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const APP = dirname(fileURLToPath(import.meta.url)), SITE = dirname(APP), OUT = join(APP, 'www');
const read = (f) => readFileSync(join(SITE, f), 'utf8');
function must(ok, what) { if (!ok) throw new Error('copy-site: ' + what); }
function swap(text, from, to, what) {
  must(text.split(from).length === 2, 'expected exactly one ' + what);
  return text.replace(from, () => to);
}

const chosen = JSON.parse(readFileSync(join(APP, 'sources.json'), 'utf8'));
const HOSTS = {                                    // the servers behind each switch
  osip: ['imagery.oregonexplorer.info'],
  ada: ['gis.achdidaho.org'],
  planetary: ['planetarycomputer.microsoft.com'],
  swisstopo: ['wmts.geo.admin.ch'],
  ontario: ['ws.lioservices.lrc.gov.on.ca', 'maps-cartes.services.geo.ca', 'api.weather.gc.ca']
};
const off = {}, shut = [];
for (const k of Object.keys(HOSTS)) {
  must(typeof chosen[k] === 'boolean', 'sources.json must say true or false for ' + k);
  if (!chosen[k]) { off[k] = true; shut.push(...HOSTS[k]); }
}

rmSync(OUT, { recursive: true, force: true });
mkdirSync(join(OUT, 'layers', 'airports'), { recursive: true });
for (const d of ['js', 'css', 'vendor', 'icons', 'assets']) cpSync(join(SITE, d), join(OUT, d), { recursive: true });
cpSync(join(SITE, 'favicon.svg'), join(OUT, 'favicon.svg'));
for (const f of ['front.js', 'motion.js']) { must(!read('map.html').includes('js/' + f) && !read('sources/index.html').includes('js/' + f), f + ' is needed after all'); rmSync(join(OUT, 'js', f)); }      // the front page only

// Ski lifts in the map's 3D view are drawn by the ski maps' own code and pictures. The ski maps themselves stay on the website.
{
  const need = ['ski/app/js/cable.js', ...[1, 2, 3, 4, 6, 8].map((n) => `ski/app/img/lift-${n}.svg`)], uses = read('js/ski3d.js');
  must(uses.includes("'ski/app/js/cable.js'") && uses.includes("'ski/app/img/'"), 'js/ski3d.js asks for other files now');
  for (const f of need) { must(existsSync(join(SITE, f)), f + ' is missing'); cpSync(join(SITE, f), join(OUT, f)); }
}

// Lists for the whole country go along, so Search and the list of places work before anything was ever loaded. The layers of the areas do not (2.8 GB).
const lists = ['areas', 'names', 'towns', 'famous', 'permits', 'sizes', 'airports/index'].map((n) => 'layers/' + n + '.json');
for (const f of lists) { must(existsSync(join(SITE, f)), f + ' is missing'); cpSync(join(SITE, f), join(OUT, f)); }
const bundled = lists.concat('js/idaho-closures.json', 'js/forest-orders.json');
for (const f of bundled) must(existsSync(join(OUT, f)), f + ' is missing');

// The site's security rules (vercel.json), with the site itself added, because in the app it is another address.
const all = JSON.parse(read('vercel.json')).headers.find((h) => h.source === '/(.*)').headers;
let csp = all.find((h) => h.key === 'Content-Security-Policy').value;
csp = csp.split(';').map((s) => s.trim()).filter((s) => s && !s.startsWith('frame-ancestors')).map((s) => {
  const [name, ...from] = s.split(/\s+/);
  const kept = from.filter((f) => !shut.some((h) => f.startsWith('https://' + h)));
  if (name === 'connect-src' || name === 'img-src') kept.push('https://trailcheat.com');
  if (name === 'connect-src') kept.push('blob:');
  return [name, ...kept].join(' ');
}).join('; ');
must(!shut.some((h) => csp.includes(h)), 'a switched-off server is still allowed');

const config = 'window.TRAILCHEAT_APP = ' + JSON.stringify({ off, shut, bundled, site: 'https://trailcheat.com/' }) + ';\n';
// sw.js, word for word, as a function: the app answers requests by the same rules as the website's offline worker, without a service worker.
const sw = read('sw.js');
must(sw.includes("importScripts('js/storage.js')") && sw.includes("self.addEventListener('fetch'"), 'sw.js looks different');
writeFileSync(join(OUT, 'js', 'app.js'), config +
  '\n// ---- sw.js of the website, unchanged\nwindow.TRAILCHEAT_APP.rules = function (self, caches, fetch, importScripts) {\n' + sw + '\n};\n\n' +
  readFileSync(join(APP, 'web', 'store.js'), 'utf8') + '\n' + readFileSync(join(APP, 'web', 'app.js'), 'utf8'));
cpSync(join(APP, 'web', 'worker.js'), join(OUT, 'js', 'app-worker.js'));
cpSync(join(APP, 'web', 'app.css'), join(OUT, 'css', 'app.css'));
// The trip planner's worker asks the page for its files (web/worker.js), so saved areas work there too.
writeFileSync(join(OUT, 'js', 'plan-worker.js'), "importScripts('app-worker.js');\n" + read('js/plan-worker.js'));

const head = '<meta charset="utf-8">';
function page(from, to, up) {
  let t = read(from);
  t = swap(t, head, head + '\n<meta http-equiv="Content-Security-Policy" content="' + csp + '">\n' +
    `<script src="${up}js/storage.js"></script>\n<script src="${up}js/app.js"></script>`, 'charset line in ' + from);
  t = swap(t, '</head>', `<link rel="stylesheet" href="${up}css/app.css">\n</head>`, 'end of head in ' + from);
  t = t.replace(/<link rel="manifest"[^>]*>\n?/, '').replace(/<script type="application\/ld\+json">[\s\S]*?<\/script>\n?/g, '');
  must(!/<script(?![^>]*\bsrc=)/.test(t), 'a script inside ' + from + ' would be blocked');
  mkdirSync(dirname(join(OUT, to)), { recursive: true });
  writeFileSync(join(OUT, to), t);
}
page('map.html', 'index.html', '');
page('sources/index.html', 'sources/index.html', '/');
// The page in the app names what the app uses (Apple 5.2.2): sources that are switched off go out of it.
{
  const f = join(OUT, 'sources', 'index.html');
  let t = readFileSync(f, 'utf8');
  const cut = (from, to, what) => { const a = t.indexOf(from), b = t.indexOf(to, a + 1); must(a > 0 && b > a, 'Sources: ' + what + ' not found'); t = t.slice(0, a) + t.slice(b); };
  const entry = (id) => cut(`  <section class="source" id="${id}">`, t.indexOf('  <section class="source"', t.indexOf(`id="${id}"`)) < 0 ? '</main>' : '  <section class="source"', id);
  const country = (id) => { cut(`  <h2 id="${id}">`, '  <h2 id="', id); cut(`    <a href="#${id}">`, '\n', id + ' link'); };
  if (off.osip) entry('osip');
  if (off.ada) entry('ada');
  if (off.ontario) country('ontario-canada');
  if (off.swisstopo) country('switzerland');
  if (off.planetary) {
    t = swap(t, 'https://planetarycomputer.microsoft.com/dataset/naip', 'https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer', 'link to the NAIP photo');
    t = swap(t, 'The sharp satellite photo outside Oregon, served by Microsoft Planetary Computer, with the US Geological Survey&#x27;s copy (NAIP Plus) as backup.', 'The sharp satellite photo, served by the US Geological Survey (NAIP Plus).', 'use of the NAIP photo');
    t = swap(t, ' Microsoft&#x27;s server has terms of its own. <a href="https://planetarycomputer.microsoft.com/terms" target="_blank" rel="noopener">Read the terms</a>', ' <a href="https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map" target="_blank" rel="noopener">Read the terms</a>', 'terms of the NAIP photo');
    t = swap(t, '<dd>USDA NAIP</dd>', '<dd>USGS, USDA, The National Map: Orthoimagery</dd>', 'credit of the NAIP photo');
  }
  must(!shut.some((h) => t.includes('https://' + h)), 'Sources still names a switched-off server');
  writeFileSync(f, t);
}

let bytes = 0, count = 0;
(function walk(d) {
  for (const n of readdirSync(d)) { const p = join(d, n), s = statSync(p); if (s.isDirectory()) walk(p); else { bytes += s.size; count++; must(s.size > 0 || /\.pbf$/.test(n), relative(OUT, p) + ' is empty'); } }
})(OUT);
console.log(`app/www: ${count} files, ${(bytes / 1e6).toFixed(1)} MB. Switched off: ${Object.keys(off).join(', ') || 'nothing'}.`);
