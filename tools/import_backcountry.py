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
HEIGHTS = {"wasatch-backcountry": {**ski.PEAKS["snowbird"], **ski.PEAKS["alta"]},
           "berthoud-pass": ski.PEAKS["winter-park"],
           # No summits of their own but knobs on a ridge that goes on up: the ground at the point itself
           "tuckerman-ravine": {"Lion Head": 5029, "Glen Boulder": 3835, "Washburn Point": 4135}}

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
    // Bytes that are no picture (cut off, or an error page sent as "200 OK") count as missing too
    function whole(b) { return !window.createImageBitmap ? b : createImageBitmap(new Blob([b], { type: 'image/webp' })).then(function (i) { var w = Math.min(i.width, i.height); if (i.close) i.close(); if (w < 256) throw new Error('not a slope picture'); return b; }); }
    maplibregl.addProtocol('shade', function (q, stop) {
      var u = q.url.slice(8), before = !!missing[u], late = setTimeout(function () { miss(u, true); }, 6000);
      return fetch(new URL(files, location.href).href + u, { signal: stop.signal }).then(function (r) { if (!r.ok) throw new Error('slope picture ' + r.status); return r.arrayBuffer(); }).then(whole)
        .then(function (b) { clearTimeout(late); miss(u, false); return { data: b }; }, function (e) { clearTimeout(late); miss(u, before || !stop.signal.aborted); throw e; });
    });
    var own = function (n) { var color = n === 'slope' || n === 'aspect'; return {""", 1),
    ("tiles: [new URL(files, location.href).href + n + '/{z}/{x}/{y}.webp']", "tiles: [(color ? 'shade://' : new URL(files, location.href).href) + n + '/{z}/{x}/{y}.webp']", 1),
    ("var color = e.sourceId === 'slope' || e.sourceId === 'aspect'; if (color ? !lost : !warned && /^(photo|topo)$/.test(e.sourceId)) { if (color) { lost = true; toast('Some slope colors did not load. Ground without color can be steep there.', true); } else { warned = true; if (!lost) toast('Part of the picture did not load.'); } }",
     "if (!warned && /^(photo|topo)$/.test(e.sourceId)) { warned = true; toast('Part of the picture did not load.'); }", 1),
    # The credits start folded (open, they took a third of a phone). OpenStreetMap's own line stays in sight beside the button
    ("customAttribution: box.dataset.credit }), 'bottom-right');", """customAttribution: box.dataset.credit }), 'bottom-right');
    (function (c) { var a = document.createElement('a'); a.className = 'osm'; a.href = 'https://www.openstreetmap.org/copyright'; a.target = '_blank'; a.rel = 'noopener'; a.textContent = '© OpenStreetMap'; c.parentNode.insertBefore(a, c.nextSibling); fold(); })(document.querySelector('.maplibregl-ctrl-attrib'));""", 1),
    ("      function shade(k) {", """      var LIMIT = { slope: 'Uncolored ground can be steep: the grid can miss steep spots, or colors may be missing.', aspect: 'These colors show the way the ground faces, not how steep it is.', none: 'Colors are off: steep ground is not marked.' };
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
# The finished pages made since 27 December 2026 (Loveland Pass and later) have most of the above in their own words. What they lack:
def also(*starts):
    """The same changes as above, picked by how their old text begins."""
    found = [c for c in CODE + WORDS if c[0].startswith(starts)]
    if len(found) != len(starts):
        raise SystemExit("a change the newer pages share with the first one is gone")
    return found


SHADE = next(c for c in CODE if c[0].strip() == "function shade(k) {")[1].split("\n", 1)[1]          # without the first line: these pages have LIMIT
# How each visible stretch of a trail line gets its sign: a file of its own
LINE_CODE = read(ROOT, "tools/backcountry_lines.js")
# On every map, whichever list it takes
SHARED = [
    ("  function get(n) { return fetch((n === 'ground'", ski.FRESH_PAGE + "  function get(n) { return fetch((n === 'ground'", 1),
    # Never thinned: the short mark under each sign would be dropped, and the line would stand alone
    ("tours: src(data.tours)", "tours: Object.assign(src(data.tours), { tolerance: 0 })", 1),
    # What a ridge hides is worked out from a depth picture. Renewed only when the map was "idle", it stayed old for as long as one picture hung (a weak signal), and every sign was hidden while the lines showed
    ("map.on('move', function () { stale = true; }); map.on('data', function (e) { if (e.sourceId === 'dem' && e.tile) stale = true; });\n    map.on('idle', function () { if (is3d && stale) { stale = false; map.painter.terrainFacilitator.dirty = true; map.triggerRepaint(); } });",
     """var due = 0;
    function depth() {
      stale = true; if (due) return;
      due = setTimeout(function () { due = 0; if (!is3d || !stale) return; if (map.isMoving()) return depth(); stale = false; map.painter.terrainFacilitator.dirty = true; map.once('render', function () { map.fire('depth'); }); map.triggerRepaint(); }, 150);
    }
    map.on('move', depth); map.on('terrain', depth); map.on('data', function (e) { if (e.sourceId === 'dem' && e.tile) depth(); }); map.on('idle', function () { if (stale) depth(); });""", 1),
    # No map here knows today's closures: said on the map and in every popup, or a tap that names no rule reads as leave to go
    ("'Inside the ' + n + ' boundary. '", "'Inside the ' + n + ' boundary as mapped, which is approximate. '", 1),
    ("        d.appendChild(el('p', Math.abs(p[1]).toFixed(5)", "        d.appendChild(el('p', WORDS.notShown));\n        d.appendChild(el('p', Math.abs(p[1]).toFixed(5)", 1),
    # A slope picture that fails: the library would stretch the coarser one from farther out over the gap, with averaged colors. So all colors go off, with words, until every picture in view is there
    ("$('lost').hidden = !Object.keys(missing).length; }", """whole_view(); }
    var since = {}, lostNow = false, tried = 0;
    function whole_view() {
      var k = ['slope', 'aspect'].filter(function (n) { return map && map.getLayer(n) && map.getLayoutProperty(n, 'visibility') !== 'none'; })[0]; if (!k) { if (map && map.getLayer('slope')) $('lost').hidden = true; return; }
      var sc = map.style.sourceCaches[k], s = sc._source, now = Date.now(), wait = {}, bad = [], left = 0, unasked = false;
      map.transform.coveringTiles({ tileSize: s.tileSize, minzoom: s.minzoom, maxzoom: s.maxzoom, roundZoom: s.roundZoom, reparseOverscaled: s.reparseOverscaled, terrain: map.terrain }).forEach(function (id) {
        if (!s.hasTile(id)) return;
        var c = id.canonical, u = k + '/' + c.z + '/' + c.x + '/' + c.y + '.webp', e = sc._tiles[id.key]; if (e && e.state === 'loaded' && !missing[u]) return;
        if (!e) unasked = true; left++; wait[u] = since[u] || now; if (missing[u] || e && e.state === 'errored' || now - wait[u] > 3000) bad.push(id.key);
      });
      if (unasked) { map._sourcesDirty = true; map.triggerRepaint(); }          // the library has not looked for this picture since the view changed
      since = wait; if (left && (lostNow || bad.length)) { if (!lostNow) tried = now; lostNow = true; } else if (!left) lostNow = false;
      ['slope', 'aspect'].forEach(function (n) { var full = n === 'slope' ? 0.62 : 0.55, to = lostNow ? 0 : full; if (map.getPaintProperty(n, 'raster-opacity') !== to) map.setPaintProperty(n, 'raster-opacity', to); });
      $('lost').hidden = !lostNow;
      if (lostNow && now - tried > 8000) { tried = now; bad.forEach(function (key) { var e = sc._tiles[key]; if (e && e.state === 'errored') sc._reloadTile(key, 'reloading'); }); }          // the library does not ask again by itself
    }
    setInterval(function () { if (!document.hidden) whole_view(); }, 400);""", 1),
    ("'raster-opacity': 0.62, 'raster-resampling'", "'raster-opacity': 0.62, 'raster-opacity-transition': { duration: 0, delay: 0 }, 'raster-resampling'", 1),
    ("'raster-opacity': 0.55, 'raster-resampling'", "'raster-opacity': 0.55, 'raster-opacity-transition': { duration: 0, delay: 0 }, 'raster-resampling'", 1),
    # A device that cannot test a picture itself: the map library's own complaint counts, for as long as the page is open
    ("map.on('error', function (e) { if (e.sourceId === 'far') return;", "map.on('error', function (e) { if (e.sourceId === 'far') return; if (!window.createImageBitmap && /^(slope|aspect)$/.test(e.sourceId)) miss(e.sourceId, true);", 1),
    # A tap near a badge or a name answers for that point, not for the finger
    ("num.textContent = feet(ft || r.h * 3.28084) + ' high.", "num.textContent = (title && !at.finger ? 'At the marked point: ' : '') + feet(ft || r.h * 3.28084) + ' high.", 1),
    ("here(ev.lngLat, hit &&", "here(Object.assign(ev.lngLat, { finger: true }), hit &&", 1),
    ("hit && tourText(hit.properties.kind));", "hit ? tourText(hit.properties.kind).concat(beside(q, hit.properties.name)) : beside(q));", 1),
    ("'Blasting equipment', [WORDS.closure]);", "'Blasting equipment', [WORDS.closure].concat(beside(q, 'blast')));", 0),
    # A phone held upright starts folded too: the open key would hide the trail lines and their danger signs. The slope colors stay in sight (STYLE)
    ("fold(innerHeight < 480 ||", "fold(innerHeight < 480 || innerWidth < 500 ||", 1),
    # A badge or a name must not hide what else lies under the finger: a trail line's warning, or blasting equipment
    ("return tell(hit.source, data[hit.source].features[hit.properties.n]);", "return tell(hit.source, data[hit.source].features[hit.properties.n], beside(q));", 1),
    ("function tell(source, f) {", "function tell(source, f, more) {", 1),
    ("here(at, p.name, source === 'places' ?", "here(at, p.name, (more || []).concat(source === 'places' ?", 1),
    (": [KIND[p.kind] + '.'].concat(p.note || []), p.ft);", ": [KIND[p.kind] + '.'].concat(p.note || [])), p.ft);", 1),
    ("      function tourText(k) {", """      function beside(q, skip) {
        var out = [], near = function (l, by) { return map.getLayer(l) && map.getLayoutProperty(l, 'visibility') !== 'none' ? map.queryRenderedFeatures([[q.x - by, q.y - by], [q.x + by, q.y + by]], { layers: [l] }) : []; };
        if (skip !== 'blast' && near('blast', 14).length) out.push('Blasting equipment is mapped beside this spot. ' + WORDS.closure);
        near('hit-tours', 9).forEach(function (f, i, all) {
          if (all.findIndex(function (g) { return g.properties.name === f.properties.name; }) === i && f.properties.name !== skip) out.push('Beside this spot: ' + f.properties.name + '. ' + tourText(f.properties.kind).join(' '));
        });
        return out;
      }
      // The words about the trail lines stand as long as the lines do, also over a folded key
      function dashed() { if ($('dashed')) $('dashed').hidden = !$('sw-tours').checked && lines !== false; }
      if ($('sw-tours')) { $('sw-tours').addEventListener('change', function () { dashed(); setTimeout(everyLine, 0); setTimeout(everyLine, 700); }); dashed(); }
      function tourText(k) {""", 1),
    ("addEventListener('change', function (ev) { SW[k].forEach(", "addEventListener('change', function (ev) { if (k === 'tours' && !lines) return; SW[k].forEach(", 1),          # not before their signs are there
    # The lines go on past the edge of the slope pictures: a tap there must say the danger too
    ("var t = ev.lngLat, m = tiles.map; if (t.lng < m[0] || t.lng > m[2] || t.lat < m[1] || t.lat > m[3]) return here(t);\n        ", "", 1),
    ("        near('hit-tours', 9).forEach(", "        near('hit-tours', 9).concat(near('warn-text', 1), near('warn-sign', 1), near('warn-now', 1)).forEach(", 1),
    ("map.getLayoutProperty('tours', 'visibility') !== 'none' && map.queryRenderedFeatures(q, { layers: ['hit-tours'] })[0];",
     "map.getLayoutProperty('tours', 'visibility') !== 'none' && map.queryRenderedFeatures(q, { layers: ['warn-text', 'warn-sign', 'warn-now', 'hit-tours'] })[0];", 1),
    ("return [WORDS[k]];", "return [WORDS.danger, WORDS[k]];", 1),
    # Saving must not be cut off by the reload for a newer version (ski.FRESH_PAGE)
    ("busy = true; act.disabled = true;", "busy = true; act.disabled = true; document.documentElement.dataset.busy = '1';", 1), ("busy = false; act.disabled = false;", "busy = false; act.disabled = false; delete document.documentElement.dataset.busy;", 1),
    # The danger of a line comes before its name, with the way to today's forecast
    ("d = el('div'); d.appendChild(el('strong', title || 'This spot'));", """d = el('div');
        if ((lines || []).some(function (t) { return t.indexOf(WORDS.danger) >= 0; })) {
          var red = el('p', WORDS.danger + ' ', 'danger'), ask = document.querySelector('.strip a').cloneNode(true); red.appendChild($('forecast').hidden ? el('span', $('forecast-none').textContent) : ask); d.appendChild(red);
          lines = lines.map(function (t) { return t.replace(WORDS.danger, '').replace('  ', ' ').trim(); }).filter(Boolean);
        }
        d.appendChild(el('strong', title || 'This spot'));""", 1),
    # The trail lines (the owner, 27 December 2026: on, with clear danger warnings on the lines). Pieces of one trail that touch are one line
    ("    ['names', 'places'].forEach(function (k) { data[k].features.forEach(", """    data.tours = { type: 'FeatureCollection', features: joined(data.tours.features) };
    ['names', 'places'].forEach(function (k) { data[k].features.forEach(""", 1),
    ("  function sign(kinds) {", """  function joined(features) {
    var out = [], end = function (c) { return c[0].toFixed(5) + ',' + c[1].toFixed(5); };
    features.forEach(function (f) { (f.geometry.type === 'LineString' ? [f.geometry.coordinates] : f.geometry.coordinates).forEach(function (c) { out.push({ p: f.properties, c: c }); }); });
    for (var again = true; again;) {
      again = false;
      for (var i = 0; i < out.length && !again; i++) for (var j = i + 1; j < out.length && !again; j++) {
        var a = out[i], b = out[j]; if (a.p.name !== b.p.name || a.p.kind !== b.p.kind) continue;
        var a0 = end(a.c[0]), a1 = end(a.c[a.c.length - 1]), b0 = end(b.c[0]), b1 = end(b.c[b.c.length - 1]), c = a1 === b0 ? a.c.concat(b.c.slice(1)) : a1 === b1 ? a.c.concat(b.c.slice().reverse().slice(1)) : a0 === b1 ? b.c.concat(a.c.slice(1)) : a0 === b0 ? b.c.slice().reverse().concat(a.c.slice(1)) : null;
        if (c) { a.c = c; out.splice(j, 1); again = true; }
      }
    }
    return out.map(function (q, i) { return { type: 'Feature', properties: { i: i, name: q.p.name, kind: q.p.kind }, geometry: { type: 'LineString', coordinates: q.c } }; });
  }
  // The danger signs on the trail lines. Drawn here, words and all: no font and no picture has to load, so they are there with no signal too
  function danger(words) {
    var F = function (g, n) { g.font = '700 ' + n + 'px system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'; }, wide = 0;
    if (words) canvas(1, 1, function (g) { F(g, 23); wide = Math.max(g.measureText(words[0]).width, g.measureText(words[1]).width); });
    var w = words ? Math.ceil(wide) + 78 : 56, h = words ? 70 : 52, img = canvas(w, h, function (g) {
      g.lineJoin = 'round';
      if (words) { g.fillStyle = '#ffd400'; g.strokeStyle = '#111'; g.lineWidth = 5; g.beginPath(); g.roundRect(3, 3, w - 6, h - 6, 10); g.fill(); g.stroke(); g.fillStyle = '#111'; F(g, 23); g.fillText(words[0], 64, 31); g.fillText(words[1], 64, 57); g.translate(6, 10); }
      g.beginPath(); g.moveTo(28, 5); g.lineTo(51, 46); g.lineTo(5, 46); g.closePath(); g.fillStyle = words ? '#111' : '#ffd400'; g.fill(); g.lineWidth = 5; g.strokeStyle = '#111'; g.stroke();
      g.fillStyle = words ? '#ffd400' : '#111'; g.fillRect(25.5, 18, 5, 15); g.fillRect(25.5, 36, 5, 5);
    }), yellow = 0, black = 0;
    // Some browsers hand back a blank or scrambled picture: that is no warning
    for (var i = 0; i < img.data.length; i += 4) { var d = img.data; if (d[i + 3] > 200) { if (d[i] > 235 && d[i + 1] > 190 && d[i + 2] < 60) yellow++; else if (d[i] < 50 && d[i + 1] < 50 && d[i + 2] < 50) black++; } }
    if (yellow < w * h * 0.1 || black < w * h * 0.1) throw new Error('the danger sign could not be drawn');
    return img;
  }
  function sign(kinds) {""", 1),
    # Black and yellow like hazard tape: no ski run, closure or slope color looks like it. From as far out as the map goes, never without the sign
    ("map.addLayer({ id: 'tours-case', type: 'line', source: 'tours', minzoom: 12, paint: { 'line-color': '#fff', 'line-width': 2, 'line-opacity': 0.2 } });",
     "map.addLayer({ id: 'tours-case', type: 'line', source: 'tours', layout: topo, paint: { 'line-color': '#111', 'line-width': z(11, 3.6, 15, 6) } });", 1),
    ("map.addLayer({ id: 'tours', type: 'line', source: 'tours', minzoom: 12, paint: { 'line-color': ['match', ['get', 'kind'], 'usfs', '#4b5054', '#544b42'], 'line-width': 1.1, 'line-opacity': 0.8, 'line-dasharray': [3, 3] } });",
     "map.addLayer({ id: 'tours', type: 'line', source: 'tours', layout: topo, paint: { 'line-color': '#ffd400', 'line-width': z(11, 2, 15, 3.4), 'line-dasharray': [2, 1.6] } });", 1),
    ("map.addLayer({ id: 'hit-tours', type: 'line', source: 'tours', minzoom: 12,", "map.addLayer({ id: 'hit-tours', type: 'line', source: 'tours', layout: topo,", 1),
    ("tours: ['tours-case', 'tours', 'tour-names', 'hit-tours']", "tours: ['tours-case', 'tours', 'tour-names', 'hit-tours', 'warn-edge', 'warn-dot', 'warn-edge-now', 'warn-dot-now', 'warn-sign', 'warn-now', 'warn-text']", 1),
    ("      /* ---------- slope angle, facing, or neither */", """      /* ---------- the danger warning on every trail line. No warning, no line */
      var lines = null, tours = data.tours.features, signs = ['danger-sign', 'danger-words'];          // lines: null while waiting, true when shown, false when the warning cannot be drawn
      function noLines(e) {
        console.error(e); lines = false; if (!tours.length) return;
        ['tours-case', 'tours', 'tour-names', 'hit-tours', 'warn-edge', 'warn-dot', 'warn-edge-now', 'warn-dot-now', 'warn-sign', 'warn-now', 'warn-text'].forEach(function (l) { if (map.getLayer(l)) map.setLayoutProperty(l, 'visibility', 'none'); });
        if ($('sw-tours')) { $('sw-tours').checked = false; $('sw-tours').disabled = true; }
        if ($('dashed')) { $('dashed').textContent = 'The trail lines are hidden: their danger warning could not be drawn.'; $('dashed').hidden = false; }
      }
      map.setLayoutProperty('tour-names', 'visibility', 'none');
      function yesLines() {
        if (lines !== null || !signs.every(function (n) { return map.hasImage(n); }) || !map.isSourceLoaded('tours')) return;
        lines = true; if ($('sw-tours')) SW.tours.forEach(function (l) { map.setLayoutProperty(l, 'visibility', $('sw-tours').checked ? 'visible' : 'none'); });
        setTimeout(everyLine, 700);
      }
      function between(a, b, t) { return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]; }
      function mark(i, at, more) { var f = tours[i].properties; return { type: 'Feature', properties: Object.assign({ i: i, name: f.name, kind: f.kind }, more), geometry: { type: 'Point', coordinates: at } }; }
      // The mark under each sign: a stroke 6 pixels long at its zoom, drawn on the ground like the line itself, so nothing can hide it and leave the line
      function spot(i, at, zoom) { var d = 3 * 78271.5 / Math.pow(2, zoom) / 111320; return { type: 'Feature', properties: { i: i, z: zoom }, geometry: { type: 'LineString', coordinates: [[at[0] - d, at[1]], [at[0] + d, at[1]]] } }; }
      // Signs along each line for each zoom, 150 pixels apart, with words where they fit, the middle one first: a line of any length has one
      function marks() {
        var out = [];
        tours.forEach(function (f, i) {
          var c = f.geometry.coordinates, k = 111320, w = Math.cos(c[0][1] * Math.PI / 180), run = [0];
          for (var q = 1; q < c.length; q++) run.push(run[q - 1] + Math.hypot((c[q][0] - c[q - 1][0]) * k * w, (c[q][1] - c[q - 1][1]) * k));
          for (var zoom = 9; zoom <= 18; zoom++) for (var n = Math.max(1, Math.round(run[c.length - 1] / (150 * 78271.5 * w / Math.pow(2, zoom)))), j = 0; j < n; j++) {
            var at = (j + 0.5) / n * run[c.length - 1], s = 1; while (s < c.length - 1 && run[s] < at) s++;
            var here = between(c[s - 1], c[s], (at - run[s - 1]) / (run[s] - run[s - 1] || 1)); out.push(mark(i, here, { z: zoom, first: j === Math.floor(n / 2) ? 0 : 1 }), spot(i, here, zoom));
          }
        });
        return out;
      }
""" + LINE_CODE + """      var all = [];
      try {
        all = marks(); map.addImage(signs[0], danger(), { pixelRatio: 2 }); map.addImage(signs[1], danger(['AVALANCHE TERRAIN', 'Not a safe route']), { pixelRatio: 2 });
        // Lines and signs are one source, so they arrive together. The yellow mark lies on the ground with the line, in the same picture; the signs, which the map has to place first, come over it a moment later
        map.getSource('tours').setData({ type: 'FeatureCollection', features: tours.concat(all) }); ['tours-case', 'tours', 'hit-tours', 'tour-names'].forEach(function (l) { map.setFilter(l, ['all', ['==', ['geometry-type'], 'LineString'], ['!', ['has', 'z']]]); }); map.addSource('warn-now', Object.assign(src({ type: 'FeatureCollection', features: [] }), { tolerance: 0 }));
        var level = ['==', ['get', 'z'], ['max', 9, ['min', 18, ['floor', ['zoom']]]]], shape = function (g) { return ['==', ['geometry-type'], g]; }, put = { 'icon-image': signs[0], 'icon-allow-overlap': true, 'icon-ignore-placement': true };
        [['tours', '', ['all', level, shape('LineString')]], ['warn-now', '-now', shape('LineString')]].forEach(function (m) { [['warn-edge', '#111', 20], ['warn-dot', '#ffd400', 13]].forEach(function (d) { map.addLayer({ id: d[0] + m[1], type: 'line', source: m[0], filter: m[2], layout: { 'line-cap': 'round' }, paint: { 'line-color': d[1], 'line-width': d[2] } }, 'hit-tours'); }); });
        map.addLayer({ id: 'warn-sign', type: 'symbol', source: 'tours', filter: ['all', level, shape('Point')], layout: put });
        map.addLayer({ id: 'warn-text', type: 'symbol', source: 'tours', filter: ['all', level, shape('Point')], layout: { 'icon-image': signs[1], 'icon-padding': 3, 'symbol-sort-key': ['get', 'first'] } });
        map.addLayer({ id: 'warn-now', type: 'symbol', source: 'warn-now', filter: shape('Point'), layout: put });          // last, on top: it can be the only whole sign beside a cut one
        map.on('styleimagemissing', function (e) { if (signs.indexOf(e.id) >= 0) noLines(new Error('danger sign missing')); });
        map.on('sourcedata', function (e) { if (e.sourceId === 'tours') yesLines(); });
        map.on('idle', function () { yesLines(); everyLine(); }); map.on('depth', function () { setTimeout(everyLine, 100); }); map.on('moveend', lookSoon); map.on('resize', lookSoon); document.addEventListener('click', lookSoon);
        var soon = 0; map.on('move', function () { if (!soon) soon = setTimeout(function () { soon = 0; everyLine(); }, 100); });
      } catch (e) { noLines(e); }

      /* ---------- slope angle, facing, or neither */""", 1),
]
# On the line's own sign, first in the box of a tap, in the key: the owner's words were "put them on... but with clear danger warnings on the lines"
DANGER = "Danger: avalanche terrain. Not a safe route. Winter use of this line is not checked."
DANGER_MORE = {"wasatch-backcountry": " It goes through or under avalanche paths."}
SAID = re.compile(r"not (a )?safe routes?|no route is safe because it is on this map", re.I)          # the only ways the word may be used
SIGN = ('<svg viewBox="0 0 38 14" aria-hidden="true"><path d="M0 8h38" stroke="#111" stroke-width="5"/><path d="M0 8h38" stroke="#ffd400" stroke-width="2.8" stroke-dasharray="5.6 4.5"/>'
        '<path d="M19 1l7.5 12h-15z" fill="#ffd400" stroke="#111" stroke-width="1.6" stroke-linejoin="round"/><path d="M19 5v4.4M19 10.6v1.4" stroke="#111" stroke-width="1.6"/></svg><span><b class="sign">AVALANCHE TERRAIN<br>Not a safe route</b> ')
CODE_NEWER = also("files = box", "PRE = ", "drop.hidden", "state.textContent = a[0]", "location.origin + '/vendor", "num.textContent = 'The slope here is not known", "customAttribution") + [
    ("'/img/favicon.svg?signal'", "'/favicon.svg?signal'", 1),
    ("r.deg = Math.round(r.deg); num.textContent", "r.deg = Math.floor(r.deg); num.textContent", 1),
    ("var u = q.url.slice(8), late =", "var u = q.url.slice(8), before = !!missing[u], late =", 1),
    ("    maplibregl.addProtocol('shade',", """    // Bytes that are no picture (cut off, or an error page sent as "200 OK") count as missing too
    function whole(b) { return !window.createImageBitmap ? b : createImageBitmap(new Blob([b], { type: 'image/webp' })).then(function (i) { var w = Math.min(i.width, i.height); if (i.close) i.close(); if (w < 256) throw new Error('not a slope picture'); return b; }); }
    maplibregl.addProtocol('shade',""", 1),
    ("return r.arrayBuffer(); })", "return r.arrayBuffer(); }).then(whole)", 1),
    # Blasting equipment is a few feet wide: its outline cannot be seen from far out, so each gets a mark that always shows, with its words
    ("      map.addLayer({ id: 'wild-names',", """      map.addSource('blast', src({ type: 'FeatureCollection', features: data.zones.features.filter(function (f) { return f.properties.kind === 'udot'; }).map(function (f) {
        var c = f.geometry.coordinates; while (typeof c[0][0] !== 'number') c = c[0];
        var n = c.length - 1, at = [0, 0]; for (var i = 0; i < n; i++) { at[0] += c[i][0] / n; at[1] += c[i][1] / n; }
        return { type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: at } };
      }) }));
      map.addLayer({ id: 'blast', type: 'circle', source: 'blast', paint: { 'circle-radius': 7, 'circle-color': '#d0006f', 'circle-stroke-color': '#fff', 'circle-stroke-width': 2 } });
      map.addLayer({ id: 'blast-names', type: 'symbol', source: 'blast', layout: { 'text-field': 'Blasting equipment: stay away', 'text-font': FONT, 'text-size': 12, 'text-offset': [0, 1], 'text-anchor': 'top', 'text-max-width': 9 }, paint: Object.assign({ 'text-color': '#a00056' }, halo) });
      map.addLayer({ id: 'wild-names',""", 1),
    ("        hit = map.getLayoutProperty('tours', 'visibility')", "        hit = map.queryRenderedFeatures([[q.x - 14, q.y - 14], [q.x + 14, q.y + 14]], { layers: ['blast'] })[0];\n        if (hit) return here(new maplibregl.LngLat(hit.geometry.coordinates[0], hit.geometry.coordinates[1]), 'Blasting equipment', [WORDS.closure]);\n        hit = map.getLayoutProperty('tours', 'visibility')", 1),
    ("if (of('udot').length) {", "if (of('udot').length && (lines || []).indexOf(WORDS.closure) < 0) {", 1),
    ("miss(u, !stop.signal.aborted)", "miss(u, before || !stop.signal.aborted)", 1),
    ("slope: 'No color: measured under 25°, or not loaded. Not out of danger.'", "slope: 'Uncolored ground can be steep: the grid can miss steep spots, or colors may be missing.'", 1),
    ("      function shade(k) { $('limit').textContent = LIMIT[k];", SHADE, 1),
    ("      function inView() {", "      function inView(again) {          // the box can change sides while the map moves: look again after each move", 1),
    ("        if (up) map.panBy([0, up],", "        if (Math.abs(up) < 2 || again > 3) return;\n        map.once('moveend', function () { setTimeout(function () { inView((again || 0) + 1); }, 30); }); map.panBy([0, up],", 1),
    ("return a[0] ? caches.open(PRE + a[0].v).then(function (c) { return c.keys(); }).then(function (k) { return k.length < (a[1] && a[0].v === a[1].v ? a[1].files.length : a[0].n || 0) + 1 ? [null, a[1]] : a; }) : a;",
     next(c for c in CODE if c[0].startswith("return a[0] && a[1]"))[1], 1),
]
SHARED_WORDS = [
    (": slope angle and closures (unofficial)</title>", ": slope angle (unofficial)</title>", 1),
    ("the way it faces and whose rules count there.</p>", "the way it faces and the land as mapped: estimates, all of them. Closures and rules can apply where a tap names none.</p>", 1),
    # Seen without a tap also when the key is folded, as it is from the start on a very short screen
    ('<p id="lost" role="alert" hidden>', '<p id="shut">Today’s closures are not shown.</p><p id="lost" role="alert" hidden>', 1),
    ("Some slope or facing colors did not load. Ground without color there can be steep.", "Slope colors could not be loaded here. All are off: ground without color can be steep.", 1),
    ( "<p>Thin dashes: unverified trails, not routes.</p>", '<p id="dashed" role="status"><span>Black and yellow lines: avalanche terrain, not safe routes. No route is safe because it is on this map.</span><b>Black-yellow lines: not safe routes.</b></p>', 0),
]
WORDS_NEWER = WORDS[:5] + [
    ('<div id="note"><p id="lost"', '<div id="note"><button id="fold" type="button" aria-expanded="true" aria-controls="over">Uncolored slopes can still be dangerous</button><p id="lost"', 1),
]
# Whom to ask about closures: in the note on the map and in every popup
NOT_SHOWN = {
    "wasatch-backcountry": "Today’s closures are not shown. UDOT can close more than the pink areas. Check UDOT, the ski areas and signs.",
    "loveland-pass": "Closures are not shown. Check CDOT, the ski areas and signs.",
    "berthoud-pass": "Closures are not shown. Check CDOT, the Forest Service and signs.",
    "teton-pass": "Closures are not shown. Check WYDOT, the Forest Service and signs.",
    "tuckerman-ravine": "Closures are not shown. Each spring the Lip closes, to skiers too. Check the avalanche center’s notices.",
}
# The same words on every map, in our own (avalanche.org, "companion rescue", read on 28 December 2026: first the danger of another avalanche, then help from outside as the group allows, then the search from below the last seen point)
RESCUE = "First look up: could another avalanche hit you? Nobody goes in while it could. When it cannot, search at once with every beacon switched to search, starting below the place where the person was last seen. Outside help is far away: if one person can be spared, that person calls for it right away: "
# What a finished page has wrong, or its source's page has moved: read on the agencies' and ski areas' own pages on 27 December 2026
# The way the first view looks (degrees from north). The few trail lines of these two maps lie on one edge, and from the south they stood under the info box or half off a phone:
# whoever sees no line thinks there is none. From that edge the lines and their signs are in front (28 Dec 2026). Test at 375 px after a change.
TURN = {"loveland-pass": 210, "teton-pass": 300}
FIXES = {
    "wasatch-backcountry": [
        ("Start a beacon search at once: help is far away. As soon as someone is free, call ", RESCUE, 1),
        ("It leads to Grizzly Gulch and Catherine Pass. Both can close for avalanche work.", "It leads to Grizzly Gulch and Catherine Pass. Both can close for avalanche work. Alta’s yes says nothing about avalanche danger: a skier has been dug out of an avalanche on that road.", 1),
        ("Uphill only with a free pass, on the marked route to the top of Sunrise, 5:30 to 10 pm. Not through the Evening Star or Summit Access East gates. On 19 December 2026 Solitude was closed for all backcountry access.",
         "On 27 December 2026 its page still said: closed for all backcountry access (posted 19 December). Uphill only with a free pass, a hi-vis armband, bright clothing and a headlamp, on the marked route to the top of Sunrise, 5:30 to 10 pm, and only when Solitude says so that day. Not through the Evening Star or Summit Access East gates.", 1),
        ("From November to May you need snow tires or 4WD in Little Cottonwood.", "When the traction law is on, in both canyons: 4WD or AWD needs M+S or snowflake (3PMSF) tires on all four wheels, two-wheel drive needs 3PMSF tires on all four. Without them, chains or other traction devices on two drive wheels. 4WD alone is not enough.", 1),
        ("<li>Alta: parking reservations", "<li>Brighton: from 18 December, a paid reservation to park along SR-190 from about a quarter mile above Willow Heights to the Guardsman road, 7 am to 1 pm on Fridays, weekends, holidays and every day of winter break (to 3 January). Fines start at $250.</li>"
         "<li>Alta: the north side of the road is by town permit only, not for visitors.</li><li>Alta: parking reservations", 1),
        ("from Friday to Sunday and on holidays, 8 am to 1 pm.", "from Friday to Sunday, on holidays and every day from 18 December to 3 January, 8 am to 1 pm.", 1),
        ("UDOT says its maps do not cover every possible closure.", "UDOT says its maps do not cover every possible closure. Its largest closure covers the whole north side of Little Cottonwood and reaches about 3,300 feet into Big Cottonwood.", 1)],
    "loveland-pass": [
        ("If no more snow threatens you, start a beacon search at once: help is far away. As soon as someone is free, call ", RESCUE, 1),
        ("Pallavicini, East Wall and Steep Gullies are always closed to uphill.", "Closed terrain is off-limits at all hours. Outside operating hours the East Wall, the Beavers and the Steep Gullies are always closed.", 1),
        ("A rescue there is run by the county sheriff, and it is slow and costly.", "Rescue may not be available and can take a long time. If somebody is hurt or missing, call 911.", 1),
        ("The lots at Arapahoe Basin are closed at night. Its uphill page has the hours.", "At Arapahoe Basin the Early Riser, High Noon and Last Chance lots are locked at 6 pm. Outside operating hours its uphill page sends people to the Admin and upper Admin lots.", 1)],
    "berthoud-pass": [
        ("If no more snow threatens you, start a beacon search at once: help is far away. As soon as someone is free, call ", RESCUE, 1),
        ("/recreation/berthoud-pass-trailhead\"", "/recreation/berthoud-pass-trailhead-cdt-access\"", 1),
        ("The Stanley slide path, on the east side of the pass, is the best known one that reaches the road.", "The Stanley slide path crosses US 40 on the south approach, southwest of the summit.", 1),
        # Always drawn: a switch could hide it while the note goes on speaking of it
        ('<input type="checkbox" id="sw-udot" checked>', "", 1),
        ("<span>Avalanche blasting equipment: stay away</span>", "<span>Avalanche blasting equipment that volunteers have mapped. There can be more: stay away</span>", 1),
        ("In the warming hut: no camping, stoves,", "In the warming hut: no camping, campfires, stoves,", 1),
        ("Going uphill needs an armband, bought in advance, from 14 December 2026. The resort’s uphill policy has the routes and hours.",
         "Uphill access starts on 14 December 2026. Read the policy and sign the waiver, then buy the armband, and wear it. The policy has the routes and hours.", 1),
        ('aria-pressed="false">Parking</button>', 'aria-pressed="false">Places</button>', 1)],
    "teton-pass": [
        ("If no more snow threatens you, start a beacon search at once: help is far away. As soon as someone is free, call ", RESCUE, 1),
        ("Leash at the developed trailheads all year. The Forest Service names Teton Pass and Trail Creek, because of traffic and crowding.",
         "At the Teton Pass parking areas a leash of 6 feet or less is required from 1 December to 1 May. The order’s map shows where.", 1),
        ("Winter range closures start on 1 December. The Teton Pass area south of WY-22 is named in the winter travel order. The closed areas are not drawn here: read the order and its map.",
         "South of WY-22 to Black Canyon, with Trail Creek and Old Pass Road, no motor vehicles are allowed, snowmobiles included (Forest Service winter guide). In the winter wildlife areas (Area C of the order) nobody may go in, on foot or on skis either, from 1 December to 1 May, 6 am, every winter, except on the routes marked by signs. The order puts Area C along the Gros Ventre, Snake and Hoback rivers and beside the elk refuge, and does not name Teton Pass. None of it is drawn here: read the order and its map (read on 28 December 2026).", 1),
        ("<li>Slide paths above the highway are not drawn: we found no open map of them. The road", "<li>Slide paths above the highway are not drawn. The road", 1),
        ("No trailers over the pass in winter, until 1 April.", "WYDOT: no trailers over the pass from 15 November through 1 April.", 1),
        ('aria-pressed="true">Passes and peaks</button>', 'aria-pressed="true">Names</button>', 1),
        ('aria-pressed="false">Parking</button>', 'aria-pressed="false">Places</button>', 1)],
    "tuckerman-ravine": [
        ("If no more snow threatens you, start a beacon search at once. As soon as someone is free, call ", RESCUE, 1),
        ("<li>Snow rangers and the avalanche center can close trails or parts of the ravine.", "<li>Each spring the Forest Service closes the Lip to skiing and riding, and the Tuckerman Ravine Trail from Lunch Rocks to the top of the Headwall to everybody, because of crevasses and holes. The dates change: read the notices.</li>"
         "<li>Little Headwall, below the bowl, hides holes and running water under the snow. People have fallen in. The avalanche center advises walking out on the trail instead.</li><li>Snow rangers and the avalanche center can close other trails or parts of the ravine.", 1),
        ("Read today’s forecast ↗</a>", "Read today’s forecast or bulletin ↗</a>", 1),
        ("<h2>Closures for avalanche work</h2>", "<h2>Closures and notices</h2>", 1),
        ("A caretaker is there mornings and evenings.", "A caretaker may be there. Do not count on it.", 1),
        ("At Hermit Lake the caretaker can help.", "A caretaker may be at Hermit Lake. Do not count on it.", 1),
        ("No ski patrol, and nobody checks it for avalanche danger.", "It says nothing about today’s danger, patrol or closures.", 1)],
}
NIGHT = '"Trailhead parking in the canyon is closed from 10 pm to 6 am in winter (UDOT)."'
UNSURE = '"We found no official word on winter parking here. Look for signs."'
BRIGHTON = '"Along SR-190 here Brighton needs a paid parking reservation from 18 December, 7 am to 1 pm on Fridays, weekends, holidays and every day of winter break (to 3 January)."'
PLACE_FIXES = {
    "wasatch-backcountry": [
        ('"name":"White Pine Trailhead","kinds":["trailhead","parking","restroom"],"text":[', '"name":"White Pine Trailhead","kinds":["trailhead","parking","restroom"],"text":["The way to White Pine Lake goes through and under several avalanche paths (Utah Avalanche Center).",', 1),
        ('"name":"Cardiff Pass Trailhead","kinds":["trailhead","parking"],"text":[', '"name":"Cardiff Pass Trailhead","kinds":["trailhead"],"text":["Avalanche paths lie above the road here, and UDOT closes this side for avalanche work.",', 1),
        ("The north side of the road is by permit in winter.", "The north side of the road is by town permit only, not for visitors.", 3),
        ("from Friday to Sunday and on holidays, 8 am to 1 pm.", "from Friday to Sunday, on holidays and every day from 18 December to 3 January, 8 am to 1 pm.", 3),
        ("Grizzly Gulch and the Summer Road start past here, where SR-210 ends.", "Grizzly Gulch and the Summer Road start past here, where SR-210 ends. Avalanches have reached both. Alta’s yes says nothing about avalanche danger.", 1),
        (f'"name":"Silver Fork Trailhead","kinds":["trailhead","parking"],"text":[{NIGHT}', f'"name":"Silver Fork Trailhead","kinds":["trailhead"],"text":[{UNSURE},{NIGHT}', 1),
        (f'"name":"Willow Heights Trailhead","kinds":["trailhead","parking"],"text":[{NIGHT}', f'"name":"Willow Heights Trailhead","kinds":["trailhead"],"text":[{UNSURE},{NIGHT}', 1),
        (f'"name":"Silver Lake Trailhead","kinds":["trailhead"],"text":[{NIGHT}', f'"name":"Silver Lake Trailhead","kinds":["trailhead"],"text":[{UNSURE},{NIGHT}', 1),
        (f'"name":"Guardsman Pass Winter Trailhead","kinds":["trailhead"],"text":[{NIGHT}', f'"name":"Guardsman Pass Winter Trailhead","kinds":["trailhead"],"text":[{BRIGHTON},{NIGHT}', 1)],
    "loveland-pass": [("Ski area lot. Closed at night: see the uphill page.", "Ski area lot. Locked at 6 pm.", 3)],
    "tuckerman-ravine": [("Shelters, a caretaker and winter outhouses.", "Shelters and winter outhouses. A caretaker may be there: do not count on it.", 1)],
}
# Left out. Jones Pass Trailhead: the Forest Service has it 3 km west, off this map. Mail Cabin: cars are left at Coal Creek.
# Pass Lake: no source says that a car may be left there in winter.
# Little Headwall: a line there looks like the way out, and people have fallen through its snow into the water below
GONE = {"loveland-pass": ("places", "Pass Lake"), "berthoud-pass": ("places", "Jones Pass Trailhead"), "teton-pass": ("places", "Mail Cabin Trailhead"), "tuckerman-ravine": ("tours", "Little Headwall")}
# The trail lines of Wasatch: the way to White Pine Lake goes under avalanche paths, one has buried a skier found on Alta's Summer Road, and the two snowmobile
# trails run through basins where people were caught
LINES = {"wasatch-backcountry": [
        ("<li>The dashed lines are", "<li>The black and yellow trail lines are", 1),
        ("No touring route is drawn.", "No touring route is drawn. No route is safe because it is on this map. Their winter use is not checked. The way to White Pine Lake goes "
         "through and under several avalanche paths (Utah Avalanche Center), and avalanches have reached Alta’s Summer Road.", 1)]}
# What every page must say or do after the changes, whichever list it took
MUST = {"js/backcountry.js": ["r.deg = Math.floor(r.deg)", "'The slope here is not known. It can be steep.'", "'No slope data here. It can be steep.'", "'Measured under 25 degrees. Avalanches", "maplibregl.addProtocol('shade'",
                              "before || !stop.signal.aborted", ".then(whole)", "WORDS.notShown", "WORDS.danger", "danger(['AVALANCHE TERRAIN', 'Not a safe route'])", "function noLines(", "function everyLine(", "!window.createImageBitmap && /^(slope|aspect)$/", "PRE + VER", "a.textContent = '© OpenStreetMap'", "function fold(yes)", "addEventListener('pageshow'", "$('forecast-none').hidden", "'no slope data here'",
                              "'Small cliffs and rolls are smoothed away: the real slope can be steeper.'", "sheet('about', true)", "'line-dasharray': [7, 2, 1.2, 2, 1.2, 2]", "The avalanche forecast and closures of today are not saved"],
        "index.html": ["25 to 29°</li>", "30 to 34°</li>", "35 to 39°</li>", "40 to 44°</li>", "45° and over</li>", STEEPER + " than the map shows.", STEEPER + " than their color.", '<p class="strip">Avalanche terrain. ',
                       '<span id="forecast-none" hidden>' + NO_SIGNAL, '<p id="no-signal" hidden><b>' + NO_SIGNAL, '<p id="lost" role="alert" hidden>', "This map knows nothing about the snow, and it does not tell you where to go.",
                       "Gray past the black edge: no slope data here.", "Ski area boundaries, not a way to go", "Ground without color was measured under 25 degrees, or its color did not load."]}
STYLE = """
/* Trailcheat: the bar at the bottom covered the credits and the scale on a wide screen */
.x3d .stop p{margin:6px 0 0}
.x3d .maplibregl-popup{z-index:4}
#note{background:#fffffff2;border-radius:12px;padding:5px 10px;font-size:12.5px;line-height:1.25;box-sizing:border-box;width:330px;max-width:100%;box-shadow:0 2px 8px #0004}#note p{margin:2px 0}#note a{display:inline-block;padding:14px 0;margin:-13px 0;position:relative}
#fold{display:flex;align-items:center;justify-content:space-between;gap:10px;width:calc(100% + 20px);min-height:44px;margin:-5px -10px;padding:0 10px;border:0;background:none;color:#7a1010;font:inherit;font-weight:700;text-align:left}#fold:after{content:'Hide \\25B4';color:#1f3a2d;white-space:nowrap}#fold[aria-expanded=false]:after{content:'Legend \\25BE'}
#over.folded #note p:not(#lost):not(#shut):not(#dashed),#over:not(.folded) #shut,#dashed b{display:none}
@media(max-width:400px) and (max-height:420px){#over.folded #note{font-size:11.5px;line-height:1.2;padding-bottom:2px}#over.folded #note p{margin:1px 0}#over.folded #dashed span{display:none}#over.folded #dashed b{display:inline;font-weight:400}}
/* A low window: the warnings come first, the buttons after them. A very low one scrolls: header, warnings, then the rest */
@media(max-height:559px){#over.folded .mini{display:none}}@media(max-height:479px){#over.folded{align-items:flex-start}#over.folded #note{order:-1}}@media(max-width:400px) and (max-height:420px){#home{display:none}}
@media(max-height:359px){body.mapview{height:360px;overflow:visible}}
#fold:focus-visible{outline:3px solid #1f3a2d;outline-offset:-3px;border-radius:12px}
.x3d .maplibregl-ctrl-attrib.maplibregl-compact{min-height:44px;padding:0 44px 0 0;border-radius:22px;box-sizing:border-box}.x3d .maplibregl-ctrl-attrib.maplibregl-compact-show{border-radius:12px}
.x3d .maplibregl-ctrl-attrib-button{width:44px;height:44px;border-radius:22px;background-position:center;background-repeat:no-repeat}.x3d .maplibregl-ctrl-attrib-button:focus-visible{outline:3px solid #1f3a2d;outline-offset:-3px}
.x3d .maplibregl-ctrl-attrib-inner{max-height:25dvh;overflow:auto;overscroll-behavior:contain;padding:4px 0 4px 8px;box-sizing:border-box}
.x3d .maplibregl-ctrl-bottom-right .osm{position:absolute;right:10px;bottom:10px;display:flex;align-items:center;height:44px;padding:0 50px 0 12px;border-radius:22px;background:#ffffffd9;color:#1f3a2d;font-size:12.5px;white-space:nowrap;pointer-events:auto;z-index:-1}.maplibregl-compact-show+.osm{display:none}
#older{margin:4px 8px;flex:none}.sheet #older{margin:0 40px 8px 0}
/* the point of a box covers the line under it: the check for signs must see that */
.x3d .maplibregl-popup-tip{pointer-events:auto}
#lost,#older,.x3d .danger{background:#7a1010;color:#fff;font-weight:600;border-radius:8px;padding:5px 9px}.x3d .danger{margin:0 14px 6px 0}.x3d .danger a{color:#fff;display:inline-block;padding:4px 0}
.x3d .sign{display:inline-block;margin:0 4px 2px 0;padding:1px 7px;border:2px solid #111;border-radius:5px;background:#ffd400;color:#111;font-size:11px;line-height:1.3}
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
    newer = "function inView()" in read(src, "js/backcountry.js")          # it already has most of the changes
    if not newer:
        write(swap(read(out, "data/places.geojson"), *PLACES), out, "data/places.geojson")
    names = json.loads(read(out, "data/names.geojson"))
    here = {f["properties"]["name"]: f["properties"] for f in names["features"]}
    for n, ft in HEIGHTS.get(slug, {}).items():
        if n in here:
            here[n]["ft"] = ft
    write(json.dumps(names, ensure_ascii=False, separators=(",", ":")), out, "data/names.geojson")
    if slug in PLACE_FIXES:
        write(swap(read(out, "data/places.geojson"), *PLACE_FIXES[slug]), out, "data/places.geojson")
    if slug in GONE:
        kind, name_gone = GONE[slug]
        held = json.loads(read(out, f"data/{kind}.geojson"))
        left = [f for f in held["features"] if f["properties"]["name"] != name_gone]
        if len(left) != len(held["features"]) - 1:
            raise SystemExit(f"{name_gone} is not in {kind}.geojson once: look at GONE")
        write(json.dumps({**held, "features": left}, ensure_ascii=False, separators=(",", ":")), out, f"data/{kind}.geojson")
    os.makedirs(os.path.join(out, "js"))
    os.makedirs(os.path.join(out, "css"))
    write(read(src, "js/ground.js"), out, "js/ground.js")
    write(swap(read(src, "js/backcountry.js"), *(CODE_NEWER if newer else CODE), *SHARED), out, "js/backcountry.js")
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

    html = swap(html, *(WORDS_NEWER if newer else WORDS), *SHARED_WORDS, *FIXES.get(slug, []), *LINES.get(slug, []))
    if slug in TURN:
        html = swap(html, ('data-turn="0"', f'data-turn="{TURN[slug]}"', 1))
    about_lines = re.search(r'<p id="dashed".*?</p>', html)          # right under the heading: at the end it could run off a small screen
    if about_lines:
        html = swap(html.replace(about_lines[0], ""), ('<p id="limit">', about_lines[0] + '<p id="limit">', 1))
    # The sample in the key is drawn like the line, its warning included
    html, n = re.subn(r'(<li><label><input type="checkbox" id="sw-tours" checked>)<svg.*?</svg><span>', lambda m: m[1] + SIGN, html)
    if n != (1 if json.loads(read(out, "data/tours.geojson"))["features"] else 0):
        raise SystemExit("the switch of the trail lines must be there once, and on, where there are lines")
    say = NOT_SHOWN[slug]          # a new map must have its own words here
    if ' data-words="' not in html:
        html = swap(html, (' data-credit="', ' data-words="{}" data-credit="', 1))
    html = swap(html, ("<p>Gray past the black edge: no slope data here.</p>", f"<p>{say}</p><p>Gray past the black edge: no slope data here.</p>", 1), ('data-words="{', f'data-words="{{&quot;notShown&quot;: &quot;{say}&quot;, &quot;danger&quot;: &quot;{DANGER + DANGER_MORE.get(slug, "")}&quot;, ', 1), ("&quot;, }", "&quot;}", 0))
    html = swap(html, ('<html lang="en"', '<html lang="en" data-code=""', 1))          # the version of the code this page runs: ski.renew() fills it in
    html = swap(html, (f'data-base="/{slug}/"', f'data-base="{at}" data-files="{far}"', 1), ('"/img/favicon.svg"', '"/favicon.svg"', 1), ('"/img/icon-180.png"', '"/icons/icon-180.png"', 1),
                ('"/manifest.webmanifest"', f'"{at}manifest.webmanifest"', 1), ('"/css/backcountry.css"', f'"{at}css/backcountry.css"', 1), ('"/css/', '"/ski/app/css/', 2),
                ('<script src="/js/app.js" defer></script>', '<script src="/js/storage.js" defer></script>\n<script src="/ski/app/js/app.js" defer></script>', 1),
                ('"/js/ground.js"', f'"{at}js/ground.js"', 1), ('"/js/backcountry.js"', f'"{at}js/backcountry.js"', 1),
                ('<a href="https://awesome-ski-maps.vercel.app/">Awesome Ski Maps</a>', f'<a href="/map#go={slug}">‹ Trailcheat map</a>', 1), ('<meta name="robots" content="noindex">\n', "", 1))
    html, n = (html, 1) if newer else re.subn(r'(<p class="strip">Avalanche terrain\. No ski patrol\. )(<a [^>]*>[^<]*</a>)</p>', rf'\1<span id="forecast">\2</span><span id="forecast-none" hidden>{NO_SIGNAL}</span></p>', html)
    if n != 1:
        raise SystemExit("the red avalanche line has changed: look before importing")
    write(ski.way_out(html, slug), out, "index.html")
    write(json.dumps({"name": f"{name}, Trailcheat", "short_name": name, "start_url": at, "scope": f"/ski/{slug}", "display": "standalone", "background_color": "#1f3a2b", "theme_color": "#1f3a2b",
                      "icons": [{"src": f"/icons/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}, indent=1), out, "manifest.webmanifest")

    keep = [at, "/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png", "/vendor/maplibre-gl/maplibre-gl.js", "/vendor/maplibre-gl/maplibre-gl.css", "/js/storage.js",
            "/ski/app/css/site.css", "/ski/app/css/explore.css", "/ski/app/js/app.js"]
    keep += ["/ski/app/fonts/" + n.replace(" ", "%20") for n in storage.files_in(os.path.join(app, "fonts"))]
    keep += [at + n for n in storage.files_in(out) if n not in ("index.html", "pack.json")]
    write(swap(ski.worker(read(src, "sw.js"), slug, sorted(keep), True), *((a, b.replace("SLUG", slug), n) for a, b, n in WORKER), *ski.fresh_worker(slug)), ROOT, "ski", f"{slug}-sw.js")
    ski.renew(slug)

    for n, texts in MUST.items():
        gone = [t for t in texts if t not in read(out, n) and not (t.startswith("Ski area boundaries") and 'id="sw-resorts"' not in read(out, n))]
        if gone:
            raise SystemExit(f"ski/{slug}/{n} lacks {gone}")
    # Words and addresses that must not be there
    for n in storage.files_in(out):
        text = read(out, n)
        seen = SAID.sub("", re.sub(r'https?://[^\s"<>]+', "", text))
        bad = ski.PRIVATE.search(text) or re.search(r"""["'(]/(img|css|js(?!/storage\.js)|%s|vendor/fonts)/""" % slug, text) or re.search(r"\bsafe(r|ly|ty|st)?\b|\beas(y|ier|iest)\b", seen, re.I)
        if bad:
            raise SystemExit(f"{bad.group()!r} in ski/{slug}/{n}")
    print(f"{name}: ski/{slug}, {len(big)} big files for the storage in {far}, {pack['bytes'] / 1e6:.0f} MB to save on a phone")


if __name__ == "__main__":
    main()
