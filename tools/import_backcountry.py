"""Bring a finished backcountry map (slope angle, closures, trailheads: no ski area) into ski/<slug>/ of this site.

    python3 tools/import_backcountry.py <finished page>

Not import_ski.py: this page has no runs, ratings, directions, stations, chairs, snow station, "open today" or patrol phone, and must
never get them. It uses the ski maps' style, fonts and MapLibre, and has its own code in its own folder. The big files go to the storage
(workshop/storage-files/, then tools/upload_files.py). Never edit ski/ by hand: every wording below is changed here.

It is the one map where a mistake can kill. Its rules (the owner's, 27 December 2026):
- The red avalanche line stays, and the danger sheet opens at every visit.
- No forecast is copied and none is guessed. With no signal it says so.
- No line may look like a route we recommend: each drawn way says what it is. No "safe", "easy" or "open" as our own word.
- It says that the height grid smooths small cliffs and rolls, so real slopes can be steeper.
- The rules of the ski areas and UDOT were read on the date the page gives: read them again each autumn.
"""
import argparse
import json
import math
import os
import re
import shutil
import tempfile

import import_ski as ski
import storage
from import_ski import ROOT, read, swap, write

NO_SIGNAL = "No signal: forecast not known, get it before you leave."
STEEPER = "The height grid smooths small cliffs and rolls, so real slopes can be steeper"
# Heights: the highest ground at the summit in the USGS 3D Elevation Program, the same as on the ski maps next door
HEIGHTS = {"wasatch-backcountry": {**ski.PEAKS["snowbird"], **ski.PEAKS["alta"]}}

WORDS = [
    # Each border once. The pictures change color at exactly 30, 35, 40 and 45, the border itself in the steeper color
    ('25 to 30°</li>', '25 to 29°</li>', 2), ('30 to 35°</li>', '30 to 34°</li>', 2), ('35 to 40°</li>', '35 to 39°</li>', 2), ('40 to 45°</li>', '40 to 44°</li>', 2), ('over 45°</li>', '45° and over</li>', 2),
    ('stroke="#123c7c" stroke-width="2.6"/></svg><span>Ski area boundaries</span>', 'stroke="#123c7c" stroke-width="2.6" stroke-dasharray="12 3 2 3 2 3"/></svg><span>Ski area boundaries, not a way to go</span>', 1),
    ("nobody makes the snow safer for you", "nobody treats the slopes", 1),
    ("Snowbird safety page", "Snowbird’s own rules", 1), ("Brighton safety page", "Brighton’s own rules", 1), ("Town of Alta public safety", "Town of Alta: closures and interlodge", 1),
    ("<li>Trailhead parking in the canyons is closed from 10 pm to 6 am in winter.</li>", "<li>Trailhead parking in the canyons is closed from 10 pm to 6 am in winter.</li><li>From 1 November to 15 May there is no parking "
     "in the marked avalanche zones, on both sides of the road (UDOT). After large storms UDOT may close the gate to the White Pine parking.</li>", 1),
    ("says if uphill is allowed: red means no.", "says if uphill is allowed: red means no, yellow means caution.", 1),
    ("Explosives are fired above the road.</div>", f'Explosives are fired above the road.<p id="no-signal" hidden><b>{NO_SIGNAL}</b></p></div>', 1),
    ("and it does not tell you where to go.</p>", f"and it does not tell you where to go. {STEEPER} than the map shows.</p>", 1),
    ("</ul><p>Most slab avalanches start", f"</ul><p><b>{STEEPER} than their color.</b> We compared 279 random spots with finer USGS heights: the steepest few feet within 26 feet were typically 8 degrees steeper than the "
     "map says, and at one spot in ten 16 degrees or more.</p><p>Most slab avalanches start", 1),
    ("Ground without color is under 25 degrees, or its color did not load. It is not out of danger:", "Ground without color was measured under 25 degrees, or its color did not load. The colors and the number at a tap can each be several degrees wrong, "
     "and can differ from each other. Ground without color is not out of danger:", 1),
    ("From Dry Fork there is no way in through East Castle: come back in at Point Supreme.", "Alta’s rule for anyone touring in Dry Fork: no access to East Castle, re-enter the ski area by Point Supreme only.", 1),
    ("The colors and numbers are the real ones.", "The colors and numbers go by the measured shape, not the tall one.", 1),
    ("Ground flatter than 15 degrees has no color.", "Ground without color was measured flatter than 15 degrees, or its color did not load.", 1),
    ("Slope is measured over about 26 feet (8 meters) on bare ground. Cliffs, rolls and gullies can be steeper than their color.", "Slope is measured over about 26 feet (8 meters) on bare ground, from smoothed heights. Cliffs, rolls and gullies can be steeper than their color.", 1),
    ("Touring ways (OpenStreetMap, Alta) and Forest Service winter trails", "Summer trail and summer road; snowmobile trails. To find your way, not routes to follow", 1),
    ("Only a few touring lines are drawn: the ones OpenStreetMap or the Forest Service mark. We draw no line of our own.",
     "The dashed lines are not routes we recommend. They are a summer trail (White Pine), Alta’s Summer Road and two Forest Service snowmobile trails, drawn so you can tell where you are. No touring route is drawn.", 1),
    ("<li>Summer trails are not drawn.", "<li>Other summer trails are not drawn.", 1),
    ('<path d="M1 4h36" stroke="#007a87" stroke-width="3" stroke-dasharray="5 3"/><path d="M1 11h36" stroke="#6a3d9a" stroke-width="3" stroke-dasharray="5 3"/>',
     '<path d="M1 4h36" stroke="#5b4632" stroke-width="1.8" stroke-dasharray="3 3"/><path d="M1 11h36" stroke="#4a5663" stroke-width="1.8" stroke-dasharray="3 3"/>', 1),
    # What the map knows nothing about comes before the button that opens it
    ('<div class="go"><a class="btn main"', '<p><b>This map knows nothing about the snow, and it does not tell you where to go.</b> It shows the shape of the ground.</p><div class="go"><a class="btn main"', 1),
    ("<p>This map shows the shape of the ground. It knows nothing about the snow, and it does not tell you where to go. The height grid", "<p>The height grid", 1),
    ("Only the largest two areas are drawn; a tap names the smaller ones.", "The five areas UDOT has published inside this map are drawn, the smaller ones with short dashes, as in UDOT’s file of 7 December 2026.", 1),
    ('stroke-dasharray="6 3"/></svg><span>UDOT avalanche closure areas, when announced</span>', 'stroke-dasharray="6 3"/><path d="M1 12.5h36" stroke="#d0006f" stroke-width="1.8" stroke-dasharray="2 2"/></svg><span>UDOT avalanche closure areas, when announced: large, and smaller ones</span>', 1),
    ('<path d="M1 4h36" stroke="#5b4632" stroke-width="1.8" stroke-dasharray="3 3"/><path d="M1 11h36" stroke="#4a5663" stroke-width="1.8" stroke-dasharray="3 3"/>', '<path d="M1 4h36" stroke="#544b42" stroke-width="1.2" stroke-dasharray="3 3"/><path d="M1 11h36" stroke="#4b5054" stroke-width="1.2" stroke-dasharray="3 3"/>', 1),
    ("Summer trail and summer road; snowmobile trails. To find your way, not routes to follow", "Summer trail and summer road, unverified, drawn by volunteers; Forest Service snowmobile trails. Not routes to follow", 1),
    ("NW</li></ul></div></div>", """NW</li></ul><div id="note"><button id="fold" type="button" aria-expanded="true" aria-controls="over">Uncolored slopes can still be dangerous</button><p id="lost" role="alert" hidden>Some slope or facing colors did not load. Ground without color there can be steep.</p><p id="limit"></p><p>Gray past the black edge: no slope data here.</p><p>Pink: UDOT closure areas as of Dec 7, 2026. Status can change: <a href="https://cottonwoodcanyons.udot.utah.gov/avalanche-information" target="_blank" rel="noopener">ask UDOT ↗</a></p><p>Thin dashes: unverified trails, not routes.</p></div></div></div>""", 1),
]
PLACES = [("UDOT says White Pine stays open when it closes the north side. Check today’s notice.", "UDOT may close the gate to this parking after large storms, and closures change: check today’s notice.", 1)]
CODE = [
    ("files = box.dataset.files || base,", "files = box.dataset.files ? window.STORAGE + box.dataset.files : base,", 1),
    # One message for the picture (the sharpest photo is not saved), another for the colors that matter
    ("if (!warned && ['photo', 'topo', 'slope', 'aspect'].indexOf(e.sourceId) >= 0) { warned = true; toast('Part of the picture did not load. The slope colors may be missing in places.', true); }",
     "var color = e.sourceId === 'slope' || e.sourceId === 'aspect'; if (color ? !lost : !warned && /^(photo|topo)$/.test(e.sourceId)) { if (color) { lost = true; toast('Some slope colors did not load. Ground without color can be steep there.', true); } else { warned = true; if (!lost) toast('Part of the picture did not load.'); } }", 1),
    ("if (quiet) return;", "if (id === 'about') $(id).scrollTop = 0;\n    if (quiet) return;", 1),
    # The number, its warning and the color go by whole degrees: 29.6 is 29 and yellow, 30.0 is 30 and orange, as in the pictures and the key
    (".then(function (r) {\n          num.textContent", ".then(function (r) {\n          r.deg = Math.floor(r.deg); num.textContent", 1),
    ("height ? 'Reading the slope…' : ''", "height ? 'Reading the slope…' : 'The slope is still loading: tap again in a moment.'", 1),
    ("'The slope here could not be read.'", "'The slope here is not known. It can be steep.'", 1),
    ("'Under 25 degrees. Avalanches", "'Measured under 25 degrees. Avalanches", 1),
    # "Saved" only when every file is there (the mark is one more), and when this page's own worker is: the main map's may answer first
    ("return a[0] && a[1] && a[0].v === a[1].v ? caches.open(PRE + a[1].v).then(function (c) { return c.keys(); }).then(function (k) { return k.filter(function (q) { return !/\\/saved\\.json$/.test(q.url); }).length < a[1].files.length ? [null, a[1]] : a; }) : a;",
     """return caches.has(PRE + VER).then(function (yes) { return yes ? caches.open(PRE + VER) : null; }).then(function (c) {
          return c ? Promise.all([c.match(MARK).then(function (r) { return r ? r.json() : null; }), c.keys()]) : [null, []];
        }).then(function (m) {
          stale = !!a[0] && !m[0];
          return [m[0] && m[0].n && m[1].length >= m[0].n + 1 ? m[0] : null, a[1]];
        });""", 1),
    ("PRE = 'map-' + slug + '-';", "PRE = 'map-' + slug + '-', VER = files.split('/').slice(-2)[0], stale = false;", 1),
    ("drop.hidden = !a[0];", "drop.hidden = !a[0] && !stale;", 1),
    ("state.textContent = a[0] ? (old", "state.textContent = stale && !a[0] ? 'The map saved on this phone is from before an update and does not work with this page. ' + (pack ? 'Save it again before you leave.' : 'You need a signal to save it again.') : a[0] ? (old", 1),
    ("JSON.stringify({ v: pack.v })", "JSON.stringify({ v: pack.v, n: pack.files.length })", 1),
    ("Promise.race([navigator.serviceWorker.ready,", "Promise.race([mine(),", 1),
    ("    function save() {", """    function mine(until) {
      until = until > 0 ? until : Date.now() + 60000;
      return navigator.serviceWorker.getRegistration(base).then(function (r) {
        if (r && r.active && r.scope.indexOf(base.slice(0, -1)) > 0) return r;
        return new Promise(function (y) { setTimeout(y, 500); }).then(function () { if (Date.now() < until) return mine(until); throw new Error('offline part did not start'); });
      });
    }
    function save() {""", 1),
    ("location.origin + '/vendor/fonts/", "location.origin + '/ski/app/fonts/", 1),
    # The danger sheet again when the page comes back from the browser's memory, or after two hours out of sight: a new visit
    ("sheet('about', true);          // the warnings are the first thing on the page, on every visit",
     """sheet('about', true);          // the warnings are the first thing on the page, on every visit
  var left = Date.now();
  addEventListener('pageshow', function (e) { if (e.persisted) sheet('about', true); });
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) left = Date.now(); else { if (Date.now() - left > 7200000) sheet('about', true); signal(); }
  });
  // No forecast is kept or guessed. With no signal the page says that nobody knows it. Asked of the network itself, never of the saved copy.
  var asking = 0;
  function signal() {
    var n = ++asking, ask = navigator.onLine === false ? Promise.resolve(false) : Promise.race([
      fetch('/favicon.svg?signal', { cache: 'no-store' }).then(function (r) { return r.ok; }, function () { return false; }),
      new Promise(function (y) { setTimeout(function () { y(false); }, 8000); })]);
    return ask.then(function (yes) { if (n !== asking) return; $('forecast').hidden = !yes; $('forecast-none').hidden = $('no-signal').hidden = yes; });
  }
  signal(); setInterval(function () { if (!document.hidden) signal(); }, 60000);
  addEventListener('online', signal); addEventListener('offline', signal);""", 1),
    # A ski area's edge follows ridges from pass to pass: dash and dots like a border, never a solid line that could be taken for a way
    ("'line-color': '#123c7c', 'line-width': 1.7 }", "'line-color': '#123c7c', 'line-width': 1.9, 'line-dasharray': [7, 2, 1.2, 2, 1.2, 2] }", 1),
    ("filter: is('resort'), paint: { 'line-color': '#fff', 'line-width': 3.6, 'line-opacity': 0.75 }", "filter: is('resort'), paint: { 'line-color': '#fff', 'line-width': 3.4, 'line-opacity': 0.55 }", 1),
    # Never drawn where its name is not
    ("map.addLayer({ id: 'tours-case', type: 'line', source: 'tours',", "map.addLayer({ id: 'tours-case', type: 'line', source: 'tours', minzoom: 12,", 1),
    ("map.addLayer({ id: 'tours', type: 'line', source: 'tours',", "map.addLayer({ id: 'tours', type: 'line', source: 'tours', minzoom: 12,", 1),
    ("map.addLayer({ id: 'hit-tours', type: 'line', source: 'tours',", "map.addLayer({ id: 'hit-tours', type: 'line', source: 'tours', minzoom: 12,", 1),
    # Thin and earth-colored, each with its kind in its name: nothing that looks like the way to go
    ("paint: { 'line-color': '#fff', 'line-width': 5 } });", "paint: { 'line-color': '#fff', 'line-width': 2.6, 'line-opacity': 0.4 } });", 1),
    ("'line-color': ['match', ['get', 'kind'], 'usfs', '#6a3d9a', '#007a87'], 'line-width': 2.6, 'line-dasharray': [2.2, 1.2]", "'line-color': ['match', ['get', 'kind'], 'usfs', '#4a5663', '#5b4632'], 'line-width': 1.5, 'line-dasharray': [2.5, 2.5]", 1),
    ("source: 'tours', minzoom: 12, layout: along(['get', 'name'], 12, 1), paint: Object.assign({ 'text-color': ['match', ['get', 'kind'], 'usfs', '#55307d', '#005c66'] }, halo)",
     "source: 'tours', minzoom: 12, layout: along(['concat', ['get', 'name'], ' (', ['match', ['get', 'kind'], 'usfs', 'snowmobile trail', 'alta', 'summer road', 'summer trail'], ')'], 11, 1), paint: Object.assign({ 'text-color': ['match', ['get', 'kind'], 'usfs', '#3a4551', '#4a3826'] }, halo)", 1),
    ("'A Forest Service winter trail, managed for snowmobiles", "'A Forest Service snowmobile trail, managed", 1),
    ("'Alta’s Summer Road is the only uphill way Alta approves, and only while Alta says it is open.'", "'A road in summer, under snow in winter. The only uphill way Alta approves, and only while Alta says so: ask Alta first. Not a route we recommend.'", 1),
    ("'Marked as a touring way on OpenStreetMap by volunteers. It is not a recommendation.'", "'A summer trail and service road, under snow in winter. Not a route we recommend. No ski patrol, and nobody checks it for avalanche danger.'", 1),
    ("Not marked or checked for avalanche danger here.'", "Not checked for avalanche danger, and not a route we recommend.'", 1),
    # The slope and its warning are what the tap is for: they must be on the screen, not above its edge
    ("d.insertBefore(w, num.nextSibling);", "d.insertBefore(w, num.nextSibling); d.insertBefore(el('p', 'Small cliffs and rolls are smoothed away: the real slope can be steeper.'), w.nextSibling); inView();", 1),
    ("      function tourText(k) {", """      function inView(again) {          // the box can change sides while the map moves: look again after each move
        var e = open && open.getElement(); if (!e) return;
        var r = e.getBoundingClientRect(), m = box.getBoundingClientRect(), up = r.top < m.top + 6 ? r.top - m.top - 6 : r.bottom > m.bottom - 6 ? Math.min(r.bottom - m.bottom + 6, r.top - m.top - 6) : 0;
        if (Math.abs(up) < 2 || again > 3) return;
        map.once('moveend', function () { setTimeout(function () { inView((again || 0) + 1); }, 30); }); map.panBy([0, up], { duration: calm ? 0 : 300 });
      }
      function tourText(k) {""", 1),
    ("The avalanche forecast and closures do not: read them before you leave.'", "The avalanche forecast and closures of today are not saved: get them before you leave.'", 2),
    # ---- The five points of the second outside review, 27 December 2026 ----
    # 1. Past the slope pictures nothing is known: a gray veil, an edge and words, or bare photo there reads as low ground
    ("      map.addLayer({ id: 'private', type: 'fill', source: 'zones',", """      var m = tiles.map, ring = [[m[0], m[1]], [m[2], m[1]], [m[2], m[3]], [m[0], m[3]], [m[0], m[1]]], far = [[-112.6, 40], [-110.6, 40], [-110.6, 41.2], [-112.6, 41.2], [-112.6, 40]];
      var gaps = []; for (var gx = m[0] - 0.12; gx < m[2] + 0.12; gx += 0.03) for (var gy = m[1] - 0.09; gy < m[3] + 0.09; gy += 0.02) if (gx < m[0] - 0.008 || gx > m[2] + 0.008 || gy < m[1] - 0.006 || gy > m[3] + 0.006) gaps.push({ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: [gx, gy] } });
      map.addSource('cover', src({ type: 'FeatureCollection', features: [{ type: 'Feature', properties: { k: 'out' }, geometry: { type: 'Polygon', coordinates: [far, ring.slice().reverse()] } }, { type: 'Feature', properties: { k: 'edge' }, geometry: { type: 'LineString', coordinates: ring } }] }));
      map.addSource('gaps', src({ type: 'FeatureCollection', features: gaps }));
      map.addLayer({ id: 'cover', type: 'fill', source: 'cover', filter: ['==', ['get', 'k'], 'out'], paint: { 'fill-color': '#5f666b', 'fill-opacity': 0.6 } });
      map.addLayer({ id: 'cover-edge', type: 'line', source: 'cover', filter: ['==', ['get', 'k'], 'edge'], paint: { 'line-color': '#111', 'line-width': 2.4 } });
      map.addLayer({ id: 'private', type: 'fill', source: 'zones',""", 1),
    ("      map.addLayer({ id: 'udot-names',", "      map.addLayer({ id: 'cover-names', type: 'symbol', source: 'gaps', layout: { 'text-field': 'no slope data here', 'text-font': FONT, 'text-size': 12, 'text-max-width': 7, 'text-padding': 12 }, paint: { 'text-color': '#fff', 'text-halo-color': '#22282c', 'text-halo-width': 1.6 } });\n      map.addLayer({ id: 'udot-names',", 1),
    ("num.textContent = 'The slope here is not known. It can be steep.'; });", "num.textContent = 'The slope here is not known. It can be steep.'; inView(); }); else inView();", 1),
    ("        if (height) height(p).then(", """        var known = p[0] >= tiles.map[0] && p[0] <= tiles.map[2] && p[1] >= tiles.map[1] && p[1] <= tiles.map[3];
        if (!known) num.textContent = 'No slope data here. It can be steep.';
        if (height && known) height(p).then(""", 1),
    # 2. A lost slope or facing picture is said for as long as the page is open, in its own place, in every view
    # The map library says nothing when a picture answers 404, so these pictures are fetched here: one that fails, or takes over 6 seconds, is missing until it comes
    ("    var own = function (n) { return {", """    var missing = {};
    function miss(u, yes) { if (yes) missing[u] = true; else delete missing[u]; $('lost').hidden = !Object.keys(missing).length; }
    maplibregl.addProtocol('shade', function (q, stop) {
      var u = q.url.slice(8), before = !!missing[u], late = setTimeout(function () { miss(u, true); }, 6000);
      return fetch(new URL(files, location.href).href + u, { signal: stop.signal }).then(function (r) { if (!r.ok) throw new Error('slope picture ' + r.status); return r.arrayBuffer(); })
        .then(function (b) { clearTimeout(late); miss(u, false); return { data: b }; }, function (e) { clearTimeout(late); miss(u, before || !stop.signal.aborted); throw e; });
    });
    var own = function (n) { var color = n === 'slope' || n === 'aspect'; return {""", 1),
    ("tiles: [new URL(files, location.href).href + n + '/{z}/{x}/{y}.webp']", "tiles: [(color ? 'shade://' : new URL(files, location.href).href) + n + '/{z}/{x}/{y}.webp']", 1),
    ("var color = e.sourceId === 'slope' || e.sourceId === 'aspect'; if (color ? !lost : !warned && /^(photo|topo)$/.test(e.sourceId)) { if (color) { lost = true; toast('Some slope colors did not load. Ground without color can be steep there.', true); } else { warned = true; if (!lost) toast('Part of the picture did not load.'); } }",
     "if (!warned && /^(photo|topo)$/.test(e.sourceId)) { warned = true; toast('Part of the picture did not load.'); }", 1),
    # The credits start folded (open, they took a third of a phone). OpenStreetMap's own line stays in sight beside the button
    ("customAttribution: box.dataset.credit }), 'bottom-right');", """customAttribution: box.dataset.credit }), 'bottom-right');
    (function (c) { var a = document.createElement('a'); a.className = 'osm'; a.href = 'https://www.openstreetmap.org/copyright'; a.target = '_blank'; a.rel = 'noopener'; a.textContent = '© OpenStreetMap'; c.parentNode.insertBefore(a, c.nextSibling); fold(); })(document.querySelector('.maplibregl-ctrl-attrib'));""", 1),
    ("      function shade(k) {", """      var LIMIT = { slope: 'No slope color means the slope is under 25° or the data hasn’t loaded.', aspect: 'These colors show the way the ground faces, not how steep it is.', none: 'Colors are off: steep ground is not marked.' };
      function fold(yes) { $('over').classList.toggle('folded', yes); $('fold').setAttribute('aria-expanded', !yes); }
      $('fold').addEventListener('click', function () { fold($('fold').getAttribute('aria-expanded') === 'true'); });
      document.querySelector('.maplibregl-ctrl-attrib').addEventListener('toggle', function () { if (this.open && innerHeight < 700) fold(true); });          // no room for both on a short screen
      // A very short screen starts folded: the open key would push its own button off the picture. Open credits keep it folded too
      function shade(k) { var c = document.querySelector('.maplibregl-ctrl-attrib'); fold(innerHeight < 480 || innerHeight < 700 && !!(c && c.open && c.classList.contains('maplibregl-compact-show'))); $('limit').textContent = LIMIT[k];""", 1),
    # 3. All five closure areas, the smaller ones thinner, each with its name
    ("filter: ['==', ['get', 'main'], true], paint: { 'line-color': '#fff', 'line-width': 4.4, 'line-opacity': 0.8 }", "filter: is('udot'), paint: { 'line-color': '#fff', 'line-width': ['case', ['get', 'main'], 4.4, 3.4], 'line-opacity': 0.8 }", 1),
    ("      map.addLayer({ id: 'udot-line', type: 'line', source: 'zones', filter: ['==', ['get', 'main'], true],", "      map.addLayer({ id: 'udot-small', type: 'line', source: 'zones', filter: ['==', ['get', 'main'], false], paint: { 'line-color': '#d0006f', 'line-width': 1.8, 'line-dasharray': [1.2, 1.2] } });\n      map.addLayer({ id: 'udot-line', type: 'line', source: 'zones', filter: ['==', ['get', 'main'], true],", 1),
    ("minzoom: 12.5, filter: ['==', ['get', 'main'], true], layout: along(WORDS.closureLine, 11, 1)", "minzoom: 12, filter: is('udot'), layout: along(['concat', 'UDOT closure area, when announced: ', ['get', 'name']], 11, 1)", 1),
    ("['udot-case', 'udot-line', 'udot-names']", "['udot-case', 'udot-line', 'udot-small', 'udot-names']", 1),
    # 4. The few ways are duller and thinner than any closure edge, and say on the map what they are worth
    ("'line-width': 2.6, 'line-opacity': 0.4 } });", "'line-width': 2, 'line-opacity': 0.2 } });", 1),
    ("'#4a5663', '#5b4632'], 'line-width': 1.5, 'line-dasharray': [2.5, 2.5]", "'#4b5054', '#544b42'], 'line-width': 1.1, 'line-opacity': 0.8, 'line-dasharray': [3, 3]", 1),
    ("'usfs', 'snowmobile trail', 'alta', 'summer road', 'summer trail'], ')']", "'usfs', 'Forest Service snowmobile trail, unverified', 'alta', 'summer road, unverified, drawn by volunteers', 'summer trail, unverified, drawn by volunteers'], ')']", 1),
    # 5. Two places can share a name (a bus stop and a parking lot at Albion Base): found by number
    ("    data.places.features.forEach(function (f) { f.properties.icon", "    ['names', 'places'].forEach(function (k) { data[k].features.forEach(function (f, i) { f.properties.n = i; }); });\n    data.places.features.forEach(function (f) { f.properties.icon", 1),
    ("        var q = ev.point, pad = 9,", "        var t = ev.lngLat, m = tiles.map; if (t.lng < m[0] || t.lng > m[2] || t.lat < m[1] || t.lat > m[3]) return here(t);\n        var q = ev.point, pad = 9,", 1),
    ("var f = data[hit.source].features.filter(function (f) { return f.properties.name === hit.properties.name; })[0]; return tell(hit.source, f);", "return tell(hit.source, data[hit.source].features[hit.properties.n]);", 1),
]
STYLE = """
/* Trailcheat: the bar at the bottom covered the credits and the scale on a wide screen */
.x3d .stop p{margin:6px 0 0}
.x3d .maplibregl-popup{z-index:4}
#note{background:#fffffff2;border-radius:12px;padding:5px 10px;font-size:12.5px;line-height:1.25;box-sizing:border-box;width:330px;max-width:100%;box-shadow:0 2px 8px #0004}#note p{margin:2px 0}#note a{display:inline-block;padding:14px 0;margin:-13px 0;position:relative}
#fold{display:flex;align-items:center;justify-content:space-between;gap:10px;width:calc(100% + 20px);min-height:44px;margin:-5px -10px;padding:0 10px;border:0;background:none;color:#7a1010;font:inherit;font-weight:700;text-align:left}#fold:after{content:'Hide \\25B4';color:#1f3a2d;white-space:nowrap}#fold[aria-expanded=false]:after{content:'Legend \\25BE'}
#over.folded .mini,#over.folded #note p:not(#lost){display:none}
#fold:focus-visible{outline:3px solid #1f3a2d;outline-offset:-3px;border-radius:12px}
.x3d .maplibregl-ctrl-attrib.maplibregl-compact{min-height:44px;padding:0 44px 0 0;border-radius:22px;box-sizing:border-box}.x3d .maplibregl-ctrl-attrib.maplibregl-compact-show{border-radius:12px}
.x3d .maplibregl-ctrl-attrib-button{width:44px;height:44px;border-radius:22px;background-position:center;background-repeat:no-repeat}.x3d .maplibregl-ctrl-attrib-button:focus-visible{outline:3px solid #1f3a2d;outline-offset:-3px}
.x3d .maplibregl-ctrl-attrib-inner{max-height:25dvh;overflow:auto;overscroll-behavior:contain;padding:4px 0 4px 8px;box-sizing:border-box}
.x3d .maplibregl-ctrl-bottom-right .osm{position:absolute;right:10px;bottom:10px;display:flex;align-items:center;height:44px;padding:0 50px 0 12px;border-radius:22px;background:#ffffffd9;color:#1f3a2d;font-size:12.5px;white-space:nowrap;pointer-events:auto;z-index:-1}.maplibregl-compact-show+.osm{display:none}
#lost{background:#7a1010;color:#fff;font-weight:600;border-radius:8px;padding:5px 9px}
@media(min-width:901px){.x3d .maplibregl-ctrl-bottom-right,.x3d .maplibregl-ctrl-bottom-left{bottom:100px}}
"""


# Terrain from the network or from a saved copy of exactly the version this page asks for. Never another version's: its colors could sit beside
# this one's numbers. So new big files make a saved map useless until it is saved again, and the page says so (look() in CODE).
WORKER = [
    ("var fromCopy = {};", """function terrain(u, key) {
  var name = 'map-SLUG-' + u.href.slice(FAR.length, FAR.length + 12);
  return caches.has(name).then(function (yes) { return yes ? caches.open(name).then(function (c) { return c.match(key); }) : undefined; });
}
var fromCopy = {};""", 1),
    ("return hit || caches.match(key, { ignoreSearch: true });", "return hit || (far ? terrain(u, key) : caches.match(key, { ignoreSearch: true }));", 1),
]


def tile(lng, lat, z):
    n = 2 ** z
    return int((lng + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    src = ap.parse_args().source
    html = read(src, "index.html")
    slug = re.search(r'data-base="/([a-z0-9-]+)/"', html)[1]
    name = re.search(r"</a><span>([^<]+)</span></h1>", html)[1]
    at, out, app = f"/ski/{slug}/", os.path.join(ROOT, "ski", slug), os.path.join(ROOT, "ski", "app")
    if read(src, "vendor/maplibre-gl/maplibre-gl.js") != read(ROOT, "vendor/maplibre-gl/maplibre-gl.js"):
        raise SystemExit("the page uses another MapLibre than this site: its 3D camera needs the very same version")

    before = os.path.join(tempfile.mkdtemp(), slug)          # the map that was here comes back when anything below stops
    worker = os.path.join(ROOT, "ski", f"{slug}-sw.js")
    kept = read(worker) if os.path.exists(worker) else None
    if os.path.exists(out):
        shutil.move(out, before)
    try:
        bring(src, html, slug, name, at, out, app)
    except BaseException:
        shutil.rmtree(out, ignore_errors=True)
        if os.path.exists(before):
            shutil.move(before, out)
        if kept:
            write(kept, worker)
        elif os.path.exists(worker):
            os.remove(worker)
        raise


def bring(src, html, slug, name, at, out, app):
    kinds = ("data", "dem", "photo", "topo", "slope", "aspect")
    for k in kinds:
        shutil.copytree(os.path.join(src, slug, k), os.path.join(out, k))
    write(swap(read(out, "data/places.geojson"), *PLACES), out, "data/places.geojson")
    names = json.loads(read(out, "data/names.geojson"))
    here = {f["properties"]["name"]: f["properties"] for f in names["features"]}
    for n, ft in HEIGHTS.get(slug, {}).items():
        if n in here:
            here[n]["ft"] = ft
    write(json.dumps(names, ensure_ascii=False, separators=(",", ":")), out, "data/names.geojson")
    os.makedirs(os.path.join(out, "js"))
    os.makedirs(os.path.join(out, "css"))
    write(read(src, "js/ground.js"), out, "js/ground.js")
    write(swap(read(src, "js/backcountry.js"), *CODE), out, "js/backcountry.js")
    write(read(src, "css/backcountry.css") + STYLE, out, "css/backcountry.css")

    # The big files go to the storage; the page keeps its small lists
    pack = json.loads(read(src, slug, "pack.json"))
    big = [n for n in storage.files_in(out) if n.split("/")[0] in kinds[1:] or n in ("data/ground.geojson", "data/trees.bin", "data/buildings.geojson")]
    far = storage.stage(out, big, "ski", slug)
    files = ["/ski" + f for f in pack["files"]]
    lost = {f[len(at):] for f in files} - set(big)
    if lost:
        raise SystemExit(f"to be saved, but not among the stored files: {sorted(lost)[:5]}")
    # A slope picture that is not there would look like gentle ground
    tiles = json.loads(read(out, "data/tiles.geojson"))
    for k in ("photo", "topo", "slope", "aspect"):
        w, s, e, n = tiles["shade" if k in ("slope", "aspect") else "map"]          # shade: the ground whose slope colors the page asks for
        w, s, e, n = w + 1e-7, s + 1e-7, e - 1e-7, n - 1e-7
        for z in range(tiles[k][0], tiles[k][1] + 1):
            (x0, y0), (x1, y1) = tile(w, n, z), tile(e, s, z)
            gone = [t for t in (f"{k}/{z}/{x}/{y}.webp" for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)) if t not in big]
            gone += [t for t in (f"{k}/{z}/{x}/{y}.webp" for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)) if at + t not in files and (k, z) != ("photo", 17)]          # the sharpest photo is for a signal only
            if gone:
                raise SystemExit(f"{len(gone)} pictures are missing or would not be saved: {gone[:4]}")
    pack = {"v": far.split("/")[2], "bytes": sum(os.path.getsize(os.path.join(out, f[len(at):])) for f in files), "files": files}
    for n in big:
        os.remove(os.path.join(out, n))
    for k in kinds[1:]:
        shutil.rmtree(os.path.join(out, k))
    write(json.dumps(pack, separators=(",", ":")), out, "pack.json")

    html = swap(html, *WORDS)
    html = swap(html, (f'data-base="/{slug}/"', f'data-base="{at}" data-files="{far}"', 1), ('"/img/favicon.svg"', '"/favicon.svg"', 1), ('"/img/icon-180.png"', '"/icons/icon-180.png"', 1),
                ('"/manifest.webmanifest"', f'"{at}manifest.webmanifest"', 1), ('"/css/backcountry.css"', f'"{at}css/backcountry.css"', 1), ('"/css/', '"/ski/app/css/', 2),
                ('<script src="/js/app.js" defer></script>', '<script src="/js/storage.js" defer></script>\n<script src="/ski/app/js/app.js" defer></script>', 1),
                ('"/js/ground.js"', f'"{at}js/ground.js"', 1), ('"/js/backcountry.js"', f'"{at}js/backcountry.js"', 1),
                ('<a href="https://awesome-ski-maps.vercel.app/">Awesome Ski Maps</a>', f'<a href="/map#go={slug}">‹ Trailcheat map</a>', 1), ('<meta name="robots" content="noindex">\n', "", 1))
    html, n = re.subn(r'(<p class="strip">Avalanche terrain\. No ski patrol\. )(<a [^>]*>[^<]*</a>)</p>', rf'\1<span id="forecast">\2</span><span id="forecast-none" hidden>{NO_SIGNAL}</span></p>', html)
    if n != 1:
        raise SystemExit("the red avalanche line has changed: look before importing")
    write(ski.way_out(html, slug), out, "index.html")
    write(json.dumps({"name": f"{name}, Trailcheat", "short_name": name, "start_url": at, "scope": f"/ski/{slug}", "display": "standalone", "background_color": "#1f3a2b", "theme_color": "#1f3a2b",
                      "icons": [{"src": f"/icons/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}, indent=1), out, "manifest.webmanifest")

    keep = [at, "/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/vendor/maplibre-gl/maplibre-gl.js", "/vendor/maplibre-gl/maplibre-gl.css", "/js/storage.js",
            "/ski/app/css/site.css", "/ski/app/css/explore.css", "/ski/app/js/app.js"]
    keep += ["/ski/app/fonts/" + n.replace(" ", "%20") for n in storage.files_in(os.path.join(app, "fonts"))]
    keep += [at + n for n in storage.files_in(out) if n not in ("index.html", "pack.json")]
    write(swap(ski.worker(read(src, "sw.js"), slug, sorted(keep), True), *((a, b.replace("SLUG", slug), n) for a, b, n in WORKER)), ROOT, "ski", f"{slug}-sw.js")
    ski.renew(slug)

    # Words and addresses that must not be there
    for n in storage.files_in(out):
        text = read(out, n)
        seen = re.sub(r'https?://[^\s"<>]+', "", text)
        bad = ski.PRIVATE.search(text) or re.search(r"""["'(]/(img|css|js(?!/storage\.js)|%s|vendor/fonts)/""" % slug, text) or re.search(r"\bsafe(r|ly|ty|st)?\b|\beas(y|ier|iest)\b", seen, re.I)
        if bad:
            raise SystemExit(f"{bad.group()!r} in ski/{slug}/{n}")
    print(f"{name}: ski/{slug}, {len(big)} big files for the storage in {far}, {pack['bytes'] / 1e6:.0f} MB to save on a phone")


if __name__ == "__main__":
    main()
